#!/usr/bin/env python3
"""PR quality metrics from Azure DevOps (stdlib only), for /retro and docs/metrics.md.

For each PR into the target branch it reports: type (feature / bugfix / chore, from the PR's
"Spec folder:" line), rework pushes (iterations after the first), the final AI-review verdict with its
blocker and major counts, human comment threads, and hours from open to merge. Then one summary line.

Usage:
  pr_metrics.py --org https://dev.azure.com/<org> --project "<project>" --repo <repo>
                [--target AINative_Develop] [--since YYYY-MM-DD] [--status completed|all]
  pr_metrics.py --host github --repo owner/name [--target ...] [--since ...] [--status ...]
Auth: SYSTEM_ACCESSTOKEN or ADO_TOKEN, else `az account get-access-token` (after `az login`).
With --host github it runs gh_pr_metrics.py (pinned from ainative-pipelines): same columns, a GitHub token
(GH_TOKEN, GITHUB_TOKEN or `gh auth token`) sent only to api.github.com."""

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ado_pr import MARKER, latest_review, review_result  # noqa: E402

API = "api-version=7.1"
ADO_RESOURCE = "499b84ac-1321-427f-aa17-267ca6975798"  # Azure DevOps application ID for Entra tokens
HEADER = ("| Merged | PR | Title | Type | Rework pushes | AI verdict | Blockers | Majors | Human threads | Hours open |\n"
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")


# The pull-request list API cuts descriptions at about this many characters (improvement log row 24).
LIST_DESCRIPTION_LIMIT = 400


def full_description(pr, fetch):
    """The PR's description, fetched by id (``fetch(pid)`` -> PR JSON) when the list entry may be cut short:
    as long as the list limit, or without a Spec folder line."""
    text = pr.get("description") or ""
    if len(text) < LIST_DESCRIPTION_LIMIT and pr_type(text) != "unknown":
        return text
    return (fetch(pr["pullRequestId"]) or {}).get("description") or text


def pr_type(description):
    """feature, bugfix, chore or unknown, from the PR description's "Spec folder:" line."""
    m = re.search(r"Spec folder:\**\s*`?(specs/\d+-|bugfix|chore)", description or "", re.IGNORECASE)
    if not m:
        return "unknown"
    return "feature" if m.group(1).lower().startswith("specs/") else m.group(1).lower()


def parse_time(value):
    """Datetime from an ADO timestamp such as 2026-09-01T08:00:00.1234567Z (fraction ignored)."""
    return datetime.strptime(value[:19], "%Y-%m-%dT%H:%M:%S")


def is_human(thread):
    """A live text thread written by a person, not the build service, the AI review or the system."""
    comments = thread.get("comments") or []
    if thread.get("isDeleted") or not comments:
        return False
    first = comments[0]
    author = (first.get("author") or {}).get("displayName", "")
    return (first.get("commentType") == "text" and "Build Service" not in author
            and not (first.get("content") or "").startswith(MARKER))


def build_row(pr, iterations, threads):
    """One metrics row for a PR from its JSON, its iterations and its comment threads."""
    # Each AI-review run adds a comment to the one AI thread; the newest one is the current verdict.
    ai = latest_review(threads)
    verdict, counts = review_result(ai) if ai else ("none", {"blocker": 0, "major": 0})
    closed = pr.get("closedDate")
    hours = None
    if closed:
        hours = round((parse_time(closed) - parse_time(pr["creationDate"])).total_seconds() / 3600, 1)
    return {
        "pr": pr["pullRequestId"],
        "title": pr.get("title", ""),
        "type": pr_type(pr.get("description")),
        "closed": closed[:10] if closed else "open",
        "rework": max(len(iterations) - 1, 0),
        "verdict": verdict or "missing",
        "blockers": counts["blocker"],
        "majors": counts["major"],
        "human_threads": sum(1 for t in threads if is_human(t)),
        "hours": hours,
    }


def format_row(r):
    """A Markdown table row for docs/metrics.md."""
    title = r["title"].replace("|", "/")
    hours = "" if r["hours"] is None else f"{r['hours']:g}"
    return (f"| {r['closed']} | {r['pr']} | {title} | {r['type']} | {r['rework']} | {r['verdict']} "
            f"| {r['blockers']} | {r['majors']} | {r['human_threads']} | {hours} |")


def summary(rows):
    """One line: PR count, average rework, share of final AI approvals, average human threads, median hours."""
    n = len(rows)
    reviewed = [r for r in rows if r["verdict"] not in ("none", "missing")]
    approved = sum(1 for r in reviewed if r["verdict"] == "APPROVE")
    hours = [r["hours"] for r in rows if r["hours"] is not None]
    approve = f"{round(100 * approved / len(reviewed))}% of {len(reviewed)} reviewed" if reviewed else "no reviews"
    median = f"{statistics.median(hours):.1f}" if hours else "n/a"
    return (f"PRs: {n}; avg rework pushes: {sum(r['rework'] for r in rows) / n:.1f}; final AI APPROVE: {approve}"
            f"; avg human threads: {sum(r['human_threads'] for r in rows) / n:.1f}"
            f"; median hours open to merged: {median}")


def token():
    """An Azure DevOps bearer token from the environment or the signed-in Azure CLI."""
    for name in ("SYSTEM_ACCESSTOKEN", "ADO_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    try:
        out = subprocess.run(["az", "account", "get-access-token", "--resource", ADO_RESOURCE,
                              "--query", "accessToken", "-o", "tsv"],
                             capture_output=True, text=True, check=True, shell=os.name == "nt")
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"No Azure DevOps token: set ADO_TOKEN or run `az login` first ({e}).")


def get(url, bearer):
    req = urllib.request.Request(url)
    req.add_header("Authorization", "Bearer " + bearer)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def fetch_rows(args, bearer):
    """Metrics rows for the PRs matching args, newest first."""
    base = f"{args.org.rstrip('/')}/{urllib.parse.quote(args.project)}/_apis/git/repositories/{args.repo}"
    status = "completed" if args.status == "completed" else "all"
    rows, skip = [], 0
    while True:
        query = urllib.parse.urlencode({"searchCriteria.status": status,
                                        "searchCriteria.targetRefName": f"refs/heads/{args.target}",
                                        "$top": 100, "$skip": skip})
        page = get(f"{base}/pullrequests?{query}&{API}", bearer).get("value", [])
        for pr in page:
            if args.since and (pr.get("closedDate") or pr["creationDate"])[:10] < args.since:
                continue
            pid = pr["pullRequestId"]
            iterations = get(f"{base}/pullRequests/{pid}/iterations?{API}", bearer).get("value", [])
            threads = get(f"{base}/pullRequests/{pid}/threads?{API}", bearer).get("value", [])
            pr = {**pr, "description": full_description(pr, lambda n: get(f"{base}/pullrequests/{n}?{API}", bearer))}
            rows.append(build_row(pr, iterations, threads))
        if len(page) < 100:
            return rows
        skip += 100


def github_args(argv):
    """argv without its `--host github` (or `--host=github`), or None when argv does not name GitHub. Only the
    exact spelling counts: anything else stays for argparse, which accepts --host ado only."""
    for i, arg in enumerate(argv):
        if arg == "--":
            return None
        if arg == "--host=github":
            return argv[:i] + argv[i + 1:]
        if arg == "--host" and i + 1 < len(argv) and argv[i + 1] == "github":
            return argv[:i] + argv[i + 2:]
    return None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    rest = github_args(argv)
    if rest is not None:
        import gh_pr_metrics
        return gh_pr_metrics.main(rest)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", choices=("ado",), default="ado", help="ado (default) or github")
    ap.add_argument("--org", required=True, help="https://dev.azure.com/<org>")
    ap.add_argument("--project", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--target", default="AINative_Develop", help="target branch (default AINative_Develop)")
    ap.add_argument("--since", help="only PRs merged (or opened, if still open) on or after YYYY-MM-DD")
    ap.add_argument("--status", choices=("completed", "all"), default="completed")
    args = ap.parse_args(argv)
    rows = fetch_rows(args, token())
    if not rows:
        print("No matching pull requests.")
        return 0
    print(HEADER)
    for r in rows:
        print(format_row(r))
    print()
    print(summary(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
