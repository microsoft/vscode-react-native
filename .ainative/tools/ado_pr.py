#!/usr/bin/env python3
"""Small Azure DevOps PR helper for pipelines (stdlib only).

Runs inside a build-validation pipeline and uses the job access token.
  ado_pr.py description            -> prints the PR description
  ado_pr.py workitems              -> prints linked work item IDs, one per line
  ado_pr.py comment <file.md>      -> adds the review as a new comment in the ONE AI-review thread (created on the
                                      first run), naming the reviewed commit; reopens the thread unless a full
                                      APPROVE (a partial review, with files left out, also reopens it)
  ado_pr.py verdict <file.md>      -> exits 1 if the AI review has a blocker or no verdict line (no network)
  ado_pr.py status <file.md>       -> posts PR status ai-native/ai-review (failed on a blocker, else succeeded;
                                      a partial review says so in the description); exits 0 after posting, 1 if no
                                      verdict line (posts state error)

Required env for description / workitems / comment / status (map in YAML): SYSTEM_ACCESSTOKEN, SYSTEM_COLLECTIONURI, SYSTEM_TEAMPROJECT,
BUILD_REPOSITORY_ID, SYSTEM_PULLREQUEST_PULLREQUESTID.
The project's Build Service identity needs "Contribute to pull requests" on the repo to comment and to post the status.
Optional env for status: BUILD_BUILDID (with SYSTEM_COLLECTIONURI / SYSTEM_TEAMPROJECT) links the status to the build.
Optional env for comment: SYSTEM_PULLREQUEST_SOURCECOMMITID (set by Azure Pipelines on PR builds) names the reviewed
commit; without it the comment says "unknown".
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "api-version=7.1"
MARKER = "<!-- ai-native-review -->"
SEVERITIES = ("blocker", "major", "minor", "nit")
# At the start of a line, so a file name quoted in the review (ai_review.py footer) cannot supply a verdict.
VERDICT = re.compile(r"(?m)^[ \t>-]*\*\*Verdict:\*\*\s*(APPROVE|CHANGES REQUESTED)", re.IGNORECASE)
# Written by ai_review.py under the model's text when changed files were left out of the input (kit PR 1276).
PARTIAL = re.compile(r"(?m)^\*\*Partial review:\*\*")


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


def is_partial(text):
    """True when the review says it is partial: changed files were left out and a human must check them."""
    return bool(PARTIAL.search(text))


def verdict(path):
    """Exit 1 when the review at path has no verdict line or reports a blocker."""
    result, counts = review_result(open(path, encoding="utf-8").read())
    summary = ", ".join(f"{n} {s}" for s, n in counts.items())
    print(f"AI review verdict: {result or 'missing'} ({summary})")
    if result is None:
        print("##[error]The AI review has no '**Verdict:** APPROVE|CHANGES REQUESTED' line; see its output above.")
        sys.exit(1)
    if counts["blocker"]:
        print(f"##[error]The AI review found {counts['blocker']} blocker(s); fix them or answer them in the PR thread.")
        sys.exit(1)


def build_url():
    """Return the build results URL from the pipeline environment, or None when it is not available."""
    org = os.environ.get("SYSTEM_COLLECTIONURI", "").rstrip("/")
    proj = os.environ.get("SYSTEM_TEAMPROJECT", "")
    build = os.environ.get("BUILD_BUILDID", "")
    if not (org and proj and build):
        return None
    return f"{org}/{urllib.parse.quote(proj)}/_build/results?buildId={build}"


def status(path):
    """Post the ai-native/ai-review PR status: failed on a blocker, else succeeded; findings never fail the build.
    A partial review says so in the description. Exit 1 only when the review has no verdict line (an error status is
    still posted)."""
    review = open(path, encoding="utf-8").read()
    result, counts = review_result(review)
    summary = ", ".join(f"{n} {s}" for s, n in counts.items())
    if result is None:
        state, text = "error", f"missing verdict ({summary})"
    else:
        partial = ", partial: files left out, see the thread" if is_partial(review) else ""
        state, text = ("failed" if counts["blocker"] else "succeeded"), f"{result}{partial} ({summary})"
    body = {"state": state, "description": text[:200], "context": {"genre": "ai-native", "name": "ai-review"}}
    url = build_url()
    if url:
        body["targetUrl"] = url
    try:
        call("POST", f"{base()}/statuses?{API}", body)
    except urllib.error.HTTPError as e:
        hint = ""
        if e.code in (401, 403):
            hint = (" The project's Build Service identity needs 'Contribute to pull requests' = Allow on this repo "
                    "(Project settings > Repositories > <repo> > Security).")
        print(f"##[error]Could not post the ai-native/ai-review status to the PR: HTTP {e.code}.{hint}")
        sys.exit(1)
    print(f"Posted ai-native/ai-review status {state}: {text}")
    if result is None:
        print("##[error]The AI review has no '**Verdict:** APPROVE|CHANGES REQUESTED' line; see its output above.")
        sys.exit(1)


def base():
    org = os.environ["SYSTEM_COLLECTIONURI"].rstrip("/")
    proj = urllib.parse.quote(os.environ["SYSTEM_TEAMPROJECT"])
    repo = os.environ["BUILD_REPOSITORY_ID"]
    pr = os.environ["SYSTEM_PULLREQUEST_PULLREQUESTID"]
    return f"{org}/{proj}/_apis/git/repositories/{repo}/pullRequests/{pr}"


def call(method, url, body=None):
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", "Bearer " + os.environ["SYSTEM_ACCESSTOKEN"])
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, data=data, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def description():
    print(call("GET", f"{base()}?{API}").get("description", ""))


def workitems():
    for wi in call("GET", f"{base()}/workitems?{API}").get("value", []):
        print(wi.get("id"))


def comment(path):
    """Create or update the AI-review thread; exit 1 with a clear message if Azure DevOps refuses."""
    try:
        post_review(path)
    except urllib.error.HTTPError as e:
        hint = ""
        if e.code in (401, 403):
            hint = (" The project's Build Service identity needs 'Contribute to pull requests' = Allow on this repo "
                    "(Project settings > Repositories > <repo> > Security).")
        print(f"##[error]Could not post the AI review to the PR: HTTP {e.code}.{hint}")
        sys.exit(1)


def _by_build_service(comment):
    """True when the comment's author is a Build Service identity (the pipeline). Only its descriptor proves that:
    "svc." + base64url("<collection id>:Build:<project or collection id>"), a service subject no person can hold.
    A display name is editable, so "Build Service" in it proves nothing; a comment without an author is not trusted."""
    descriptor = (comment.get("author") or {}).get("descriptor") or ""
    if not descriptor.startswith("svc."):
        return False
    encoded = descriptor[len("svc."):]
    try:
        subject = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode("utf-8")
    except ValueError:
        return False
    parts = subject.split(":")
    return len(parts) == 3 and parts[1] == "Build"


def ai_thread(threads):
    """The AI-review thread: the one whose first comment starts with MARKER and was posted by the build service,
    or None. A person can open a thread starting with MARKER, but not as the build service."""
    for t in threads:
        comments = t.get("comments") or []
        if comments and (comments[0].get("content") or "").startswith(MARKER) and _by_build_service(comments[0]):
            return t
    return None


def latest_review(threads):
    """Text of the newest review in the AI-review thread (each run adds one), or None when there is none.
    Only comments by the thread's own author (the build service) count: anyone can reply in the thread, and a
    reply that starts with MARKER must not pass for a review."""
    t = ai_thread(threads)
    if t is None:
        return None
    owner = (t["comments"][0].get("author") or {}).get("id")
    reviews = [c for c in t["comments"] if (c.get("content") or "").startswith(MARKER)
               and (c.get("author") or {}).get("id") == owner]
    return max(reviews, key=lambda c: c.get("id", 0))["content"]


def post_review(path):
    """Add this run's review to the AI-review thread as a new comment that names the reviewed commit.
    Editing the old comment sent no signal and left triage replies answering a review that no longer existed."""
    with open(path, encoding="utf-8") as f:
        body = f.read()
    commit = os.environ.get("SYSTEM_PULLREQUEST_SOURCECOMMITID", "").strip()
    reviewed = f"`{commit}`" if commit and not commit.startswith("$(") else "unknown"
    text = f"{MARKER}\n_Reviewed commit: {reviewed}_\n\n{body}"[:150000]
    t = ai_thread(call("GET", f"{base()}/threads?{API}").get("value", []))
    if t is not None:
        root = t["comments"][0]["id"]
        call("POST", f"{base()}/threads/{t['id']}/comments?{API}",
             {"parentCommentId": root, "content": text, "commentType": 1})
        # A partial APPROVE names files a human must check, so it needs an answer like a request for changes.
        if review_result(body)[0] == "APPROVE" and not is_partial(body):
            print(f"Added a review to AI review thread {t['id']}")
            return
        # A human may have resolved the previous review; new findings must need an answer again.
        call("PATCH", f"{base()}/threads/{t['id']}?{API}", {"status": "active"})
        print(f"Added a review to AI review thread {t['id']} and set it active")
        return
    t = call("POST", f"{base()}/threads?{API}",
             {"comments": [{"parentCommentId": 0, "content": text, "commentType": 1}], "status": 1})
    print(f"Created AI review thread {t.get('id')}")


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
