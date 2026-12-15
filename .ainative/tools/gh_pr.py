#!/usr/bin/env python3
"""Small GitHub PR helper for the reusable workflow (stdlib only); the GitHub port of AINativePipelines' ado_pr.py.

Runs inside a pull_request workflow run and uses the job's GITHUB_TOKEN.
  gh_pr.py description            -> prints the PR description
  gh_pr.py workitems              -> prints the issue numbers the PR closes or names (#n in the body), one per line
  gh_pr.py comment <file.md>      -> adds the review as a new PR comment that starts with MARKER and names the
                                     reviewed commit (one per run, so each review is a signal)
  gh_pr.py verdict <file.md>      -> exits 1 if the AI review has a blocker or no verdict line (no network)
  gh_pr.py status <file.md>       -> posts commit status ai-native/ai-review on the PR head (failure on a blocker,
                                     else success); exits 0 after posting, 1 if no verdict line (posts state error)

Required env for description / workitems / comment / status (map in YAML from the event, never inline in a script):
GH_TOKEN, GITHUB_REPOSITORY (owner/name), PR_NUMBER. status and comment also read PR_HEAD_SHA, the reviewed commit.
Optional env for status: GITHUB_SERVER_URL and GITHUB_RUN_ID link the status to the run.
The job needs `pull-requests: write` to comment and `statuses: write` to post the status. The token is sent only to
api.github.com: a GitHub Enterprise Server host is not supported (design section 1, out of scope).
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"
MARKER = "<!-- ai-native-review -->"
SEVERITIES = ("blocker", "major", "minor", "nit")
VERDICT = re.compile(r"\*\*Verdict:\*\*\s*(APPROVE|CHANGES REQUESTED)", re.IGNORECASE)
# The identity GITHUB_TOKEN posts as. "[bot]" logins belong to GitHub Apps only; no person can register one.
BOT_LOGIN = "github-actions[bot]"
ISSUE_REF = re.compile(r"(?<![\w/])#(\d+)\b")
CLOSING = """query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) { closingIssuesReferences(first: 50) { nodes { number } } }
  }
}"""


def review_result(text):
    """Parse an AI review: return (verdict or None, {severity: count}) from its verdict line and
    the findings table rows whose first cell is a severity."""
    m = VERDICT.search(text)
    verdict = m.group(1).upper() if m else None
    counts = dict.fromkeys(SEVERITIES, 0)
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and cells:
            sev = cells[0].strip("*").strip().lower()
            if sev in counts:
                counts[sev] += 1
    return verdict, counts


def verdict(path):
    """Exit 1 when the review at path has no verdict line or reports a blocker."""
    result, counts = review_result(open(path, encoding="utf-8").read())
    summary = ", ".join(f"{n} {s}" for s, n in counts.items())
    print(f"AI review verdict: {result or 'missing'} ({summary})")
    if result is None:
        print("::error::The AI review has no '**Verdict:** APPROVE|CHANGES REQUESTED' line; see its output above.")
        sys.exit(1)
    if counts["blocker"]:
        print(f"::error::The AI review found {counts['blocker']} blocker(s); fix them or answer them in the PR.")
        sys.exit(1)


def repo():
    value = os.environ["GITHUB_REPOSITORY"].strip()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", value):
        raise ValueError(f"GITHUB_REPOSITORY is not owner/name: {value!r}")
    return value


def pr_number():
    value = os.environ["PR_NUMBER"].strip()
    if not value.isdigit():
        raise ValueError(f"PR_NUMBER is not a number: {value!r}")
    return value


def head_sha():
    value = os.environ.get("PR_HEAD_SHA", "").strip()
    return value if re.fullmatch(r"[0-9a-f]{40}", value) else ""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: a 3xx becomes an HTTPError, so no request leaves api.github.com."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def call(method, path, body=None):
    """One GitHub REST or GraphQL call; path is relative to api.github.com, so the token goes nowhere else.
    Redirects are refused, and the token is an unredirected header as well, so a redirect cannot carry it on."""
    if not path.startswith("/"):
        raise ValueError(f"not an API path: {path!r}")
    req = urllib.request.Request(API + path, method=method)
    req.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    with OPENER.open(req, data=data, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def pull():
    return call("GET", f"/repos/{repo()}/pulls/{pr_number()}")


def description():
    print(pull().get("body") or "")


def linked_issues(body, closing):
    """Issue numbers the PR links: closingIssuesReferences plus every #n in the body, sorted, no duplicates."""
    return sorted({int(n) for n in closing} | {int(n) for n in ISSUE_REF.findall(body or "")})


def workitems():
    owner, name = repo().split("/")
    data = call("POST", "/graphql",
                {"query": CLOSING, "variables": {"owner": owner, "name": name, "number": int(pr_number())}})
    if data.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    nodes = (((data.get("data") or {}).get("repository") or {}).get("pullRequest") or {}) \
        .get("closingIssuesReferences", {}).get("nodes", [])
    for number in linked_issues(pull().get("body"), [n["number"] for n in nodes]):
        print(number)


def _by_bot(comment):
    """True when the comment was posted by the workflow's GITHUB_TOKEN. A display name is not involved: the login
    and the account type come from GitHub, and a "[bot]" login cannot be a person's."""
    user = comment.get("user") or {}
    return user.get("login") == BOT_LOGIN and user.get("type") == "Bot"


def latest_review(comments):
    """Text of the newest AI review among the PR's issue comments, or None. Only a comment that starts with MARKER
    and was posted by the workflow counts: anyone can write a comment that starts with MARKER."""
    reviews = [c for c in comments if (c.get("body") or "").startswith(MARKER) and _by_bot(c)]
    if not reviews:
        return None
    return max(reviews, key=lambda c: (c.get("created_at") or "", c.get("id", 0)))["body"]


MAX_PAGES = 100


def comments(max_pages=MAX_PAGES):
    """Every issue comment on the PR, oldest first (100 per page). Raises RuntimeError rather than return part of
    the history: GitHub lists the newest comments last, so a cut list would hide the newest review."""
    found = []
    for page in range(1, max_pages + 1):
        batch = call("GET", f"/repos/{repo()}/issues/{pr_number()}/comments?per_page=100&page={page}")
        found.extend(batch)
        if len(batch) < 100:
            return found
    raise RuntimeError(f"the PR has more than {max_pages * 100} comments; not reading a partial history")


def _hint(code, permission):
    if code in (401, 403):
        return f" The workflow job needs `permissions: {permission}: write`."
    return ""


def comment(path):
    """Add this run's review as a new PR comment naming the reviewed commit; exit 1 if GitHub refuses."""
    with open(path, encoding="utf-8") as f:
        body = f.read()
    commit = head_sha()
    reviewed = f"`{commit}`" if commit else "unknown"
    # GitHub caps a comment at 65536 characters.
    text = f"{MARKER}\n_Reviewed commit: {reviewed}_\n\n{body}"[:65000]
    try:
        made = call("POST", f"/repos/{repo()}/issues/{pr_number()}/comments", {"body": text})
    except urllib.error.HTTPError as e:
        print(f"::error::Could not post the AI review to the PR: HTTP {e.code}.{_hint(e.code, 'pull-requests')}")
        sys.exit(1)
    print(f"Posted AI review comment {made.get('id')}")


def run_url():
    server = os.environ.get("GITHUB_SERVER_URL", "").rstrip("/")
    run = os.environ.get("GITHUB_RUN_ID", "").strip()
    if not (server.startswith("https://") and run.isdigit()):
        return None
    return f"{server}/{repo()}/actions/runs/{run}"


def status(path):
    """Post the ai-native/ai-review commit status: failure on a blocker, else success; findings never fail the run.
    Exit 1 only when the review has no verdict line (an error status is still posted)."""
    result, counts = review_result(open(path, encoding="utf-8").read())
    summary = ", ".join(f"{n} {s}" for s, n in counts.items())
    if result is None:
        state, text = "error", f"missing verdict ({summary})"
    else:
        state, text = ("failure" if counts["blocker"] else "success"), f"{result} ({summary})"
    sha = head_sha()
    if not sha:
        print("::error::PR_HEAD_SHA is not a commit SHA; cannot post the ai-native/ai-review status.")
        sys.exit(1)
    body = {"state": state, "description": text[:140], "context": "ai-native/ai-review"}
    url = run_url()
    if url:
        body["target_url"] = url
    try:
        call("POST", f"/repos/{repo()}/statuses/{sha}", body)
    except urllib.error.HTTPError as e:
        print(f"::error::Could not post the ai-native/ai-review status: HTTP {e.code}.{_hint(e.code, 'statuses')}")
        sys.exit(1)
    print(f"Posted ai-native/ai-review status {state}: {text}")
    if result is None:
        print("::error::The AI review has no '**Verdict:** APPROVE|CHANGES REQUESTED' line; see its output above.")
        sys.exit(1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "description":
        description()
    elif cmd == "workitems":
        workitems()
    elif cmd == "comment" and len(sys.argv) > 2:
        comment(sys.argv[2])
    elif cmd == "verdict" and len(sys.argv) > 2:
        verdict(sys.argv[2])
    elif cmd == "status" and len(sys.argv) > 2:
        status(sys.argv[2])
    else:
        sys.exit(__doc__)
