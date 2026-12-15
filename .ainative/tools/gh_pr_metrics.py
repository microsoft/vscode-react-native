#!/usr/bin/env python3
"""PR quality metrics from GitHub (stdlib only), for /retro and docs/metrics.md; the GitHub port of the
Azure DevOps pr_metrics.py in the kit, with the same columns and summary line.

For each PR into the target branch it reports: type (feature / bugfix / chore, from the PR's "Spec folder:"
line), rework pushes, the final AI-review verdict with its blocker and major counts, human comment threads, and
hours from open to merge. Then one summary line.

Usage:
  gh_pr_metrics.py --repo owner/name [--target AINative_Develop] [--since YYYY-MM-DD] [--status completed|all]
Auth: GH_TOKEN or GITHUB_TOKEN, else `gh auth token` (after `gh auth login`). The token is sent only to
api.github.com, through gh_pr.call (no redirect is followed).

Where GitHub differs from Azure DevOps:
- Rework pushes: the commits the AI review reviewed, after the first. The workflow reviews every push, so this
  counts pushes as Azure DevOps iterations do; a PR the review never ran on counts 0.
- Human threads: comments and reviews written by people (account type User): issue comments, review summaries
  with text, and the first comment of each line-comment thread. Replies are not new threads.
- "completed" means merged; a PR closed without merging is left out, as an abandoned one is in Azure DevOps.
"""
import argparse
import os
import re
import statistics
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gh_pr  # noqa: E402

HEADER = ("| Merged | PR | Title | Type | Rework pushes | AI verdict | Blockers | Majors | Human threads | Hours open |\n"
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
BRANCH = re.compile(r"[A-Za-z0-9._/-]+")
REVIEWED = re.compile(r"_Reviewed commit: `([0-9a-f]{40})`_")
MAX_PAGES = 100


def pr_type(description):
    """feature, bugfix, chore or unknown, from the PR description's "Spec folder:" line."""
    m = re.search(r"Spec folder:\**\s*`?(specs/\d+-|bugfix|chore)", description or "", re.IGNORECASE)
    if not m:
        return "unknown"
    return "feature" if m.group(1).lower().startswith("specs/") else m.group(1).lower()


def parse_time(value):
    """Datetime from a GitHub timestamp such as 2026-09-01T08:00:00Z."""
    return datetime.strptime(value[:19], "%Y-%m-%dT%H:%M:%S")


def by_person(item):
    """Written by a person: GitHub's account type, not a name, so an App or the workflow token never counts."""
    return (item.get("user") or {}).get("type") == "User"


def ai_reviews(comments):
    """The workflow's AI-review comments (gh_pr's rule: MARKER and posted by the workflow token)."""
    return [c for c in comments if (c.get("body") or "").startswith(gh_pr.MARKER) and gh_pr._by_bot(c)]


def rework_pushes(comments):
    """Pushes after the first: the distinct commits the AI review reviewed, less one."""
    commits = {m.group(1) for c in ai_reviews(comments) for m in [REVIEWED.search(c.get("body") or "")] if m}
    return max(len(commits) - 1, 0)


def human_threads(comments, reviews, review_comments):
    """Issue comments, review summaries with text, and line-comment threads opened by people."""
    return (sum(1 for c in comments if by_person(c))
            + sum(1 for r in reviews if by_person(r) and (r.get("body") or "").strip())
            + sum(1 for c in review_comments if by_person(c) and not c.get("in_reply_to_id")))


def build_row(pr, comments, reviews, review_comments):
    """One metrics row for a PR from its JSON, its issue comments, its reviews and its line comments."""
    text = gh_pr.latest_review(comments)
    verdict, counts = gh_pr.review_result(text) if text else ("none", {"blocker": 0, "major": 0})
    closed = pr.get("merged_at") or pr.get("closed_at")
    hours = None
    if closed:
        hours = round((parse_time(closed) - parse_time(pr["created_at"])).total_seconds() / 3600, 1)
    return {
        "pr": pr["number"],
        "title": pr.get("title", ""),
        "type": pr_type(pr.get("body")),
        "closed": closed[:10] if closed else "open",
        "rework": rework_pushes(comments),
        "verdict": verdict or "missing",
        "blockers": counts["blocker"],
        "majors": counts["major"],
        "human_threads": human_threads(comments, reviews, review_comments),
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
    """A GitHub token from the environment or the signed-in gh CLI."""
    for name in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        sys.exit(f"No GitHub token: set GH_TOKEN or run `gh auth login` first ({e}).")
    value = out.stdout.strip()
    if not value:
        sys.exit("No GitHub token: `gh auth token` printed nothing; run `gh auth login` first.")
    return value


def pages(path, max_pages=MAX_PAGES):
    """Every item of a paged list endpoint (100 per page). Raises RuntimeError rather than return part of it."""
    found = []
    sep = "&" if "?" in path else "?"
    for page in range(1, max_pages + 1):
        batch = gh_pr.call("GET", f"{path}{sep}per_page=100&page={page}")
        found.extend(batch)
        if len(batch) < 100:
            return found
    raise RuntimeError(f"{path} has more than {max_pages * 100} items; not reading a partial list")


def wanted(pr, args):
    """The PR is in the report: merged (or any, with --status all) on or after --since."""
    if args.status == "completed" and not pr.get("merged_at"):
        return False
    when = pr.get("merged_at") or pr.get("closed_at") or pr["created_at"]
    return not args.since or when[:10] >= args.since


def fetch_rows(args):
    """Metrics rows for the PRs matching args, newest first."""
    state = "closed" if args.status == "completed" else "all"
    base = f"/repos/{args.repo}"
    pulls = pages(f"{base}/pulls?state={state}&base={args.target}&sort=created&direction=desc")
    rows = []
    for pr in pulls:
        if not wanted(pr, args):
            continue
        n = pr["number"]
        rows.append(build_row(pr, pages(f"{base}/issues/{n}/comments"), pages(f"{base}/pulls/{n}/reviews"),
                              pages(f"{base}/pulls/{n}/comments")))
    return rows


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="owner/name on github.com")
    ap.add_argument("--target", default="AINative_Develop", help="target branch (default AINative_Develop)")
    ap.add_argument("--since", help="only PRs merged (or opened, if still open) on or after YYYY-MM-DD")
    ap.add_argument("--status", choices=("completed", "all"), default="completed")
    args = ap.parse_args(argv)
    # Both go into the API path, so they are checked rather than quoted.
    if not REPO.fullmatch(args.repo):
        ap.error(f"--repo must be owner/name, got {args.repo!r}")
    if not BRANCH.fullmatch(args.target) or ".." in args.target:
        ap.error(f"--target is not a branch name: {args.target!r}")
    if args.since and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.since):
        ap.error(f"--since must be YYYY-MM-DD, got {args.since!r}")
    return args


def main(argv=None):
    args = parse_args(argv)
    os.environ["GH_TOKEN"] = token()  # gh_pr.call reads it, and sends it only to api.github.com
    rows = fetch_rows(args)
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
