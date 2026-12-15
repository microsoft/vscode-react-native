#!/usr/bin/env python3
"""CI gate: a PR that changes source code must link an approved spec and design with a PASS
verification, or declare itself a bugfix/chore. An approved spec or design names approved_by (a role) and
approved_on (YYYY-MM-DD). If the spec names a `work_item`, that work item must be linked to the PR. Every
AC-n in the spec must be named by one of the feature's own tests (any language, ac_trace.py).
A release PR (the integration branch into the release branch, as SPEC_GATE_RELEASE_FLOW="<integration>:<release>"
names them; pipeline.yml sets it from the target branch's .azuredevops/ainative-branches.txt with branch_flow.py,
default AINative_Develop:main, never from the PR's wrapper) passes: it carries only changes
that passed this gate in their own PRs.
Usage: check_spec_gate.py <pr-body-file> <changed-files-file> [<linked-work-items-file>]"""

import datetime
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ac_trace import trace  # noqa: E402

NON_CODE = re.compile(
    r"^(specs/|docs/|\.azuredevops/|\.github/|extras/|\.claude/|\.cursor/|\.agents/|tools/|README|AGENTS\.md|CLAUDE\.md|\.mcp)"
)
APPROVED = re.compile(r"^status:\s*approved\b", re.IGNORECASE | re.MULTILINE)
PASS = re.compile(r"^verdict:\s*PASS\b", re.MULTILINE)
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def field(meta, name):
    """A front-matter value without its trailing # comment or quotes ("" when absent or empty)."""
    m = re.search(rf"^{name}:[ \t]*([^#\n]*)", meta, re.MULTILINE)
    return m.group(1).strip().strip("\"'") if m else ""


def is_date(value):
    """True for a real calendar date written YYYY-MM-DD (2026-02-30 and 2026-13-01 are not)."""
    if not ISO_DATE.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def approval_errors(path, meta):
    """An approved artifact must say who approved it (a role) and when (improvement log rows 9 and 10)."""
    errors = []
    if not field(meta, "approved_by"):
        errors.append(f"{path} is approved without approved_by (who approved it, as a role)")
    if not is_date(field(meta, "approved_on")):
        errors.append(f"{path} approved_on is not a date (YYYY-MM-DD)")
    return errors


def front_matter(path):
    """The leading --- front-matter block of a file ("" if none); body text never counts as metadata."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    return text[3:end] if end > 0 else ""


def release_pr():
    """"<source> -> <target>" when this PR merges the integration branch into the release branch named by
    SPEC_GATE_RELEASE_FLOW ("<integration>:<release>"), else None. The branches come from the build's
    System.PullRequest variables; a PR from any other branch, or the other way round, is gated as usual.
    A source branch is only a name: a fork can have a branch named like the integration branch. So the PR must
    also come from this repo, which the pipeline states as SPEC_GATE_FROM_FORK="false" (any other value, or
    none, is gated)."""
    if os.environ.get("SPEC_GATE_FROM_FORK", "").strip().lower() != "false":
        return None
    integration, _, release = os.environ.get("SPEC_GATE_RELEASE_FLOW", "").strip().partition(":")
    source = os.environ.get("SYSTEM_PULLREQUEST_SOURCEBRANCH", "").strip().removeprefix("refs/heads/")
    target = os.environ.get("SYSTEM_PULLREQUEST_TARGETBRANCH", "").strip().removeprefix("refs/heads/")
    if integration.strip() and release.strip() and (source, target) == (integration.strip(), release.strip()):
        return f"{source} -> {target}"
    return None


def main():
    if any(arg in ("-h", "--help") for arg in sys.argv[1:]):
        print(__doc__)
        return 0
    if not 3 <= len(sys.argv) <= 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    body = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8", errors="ignore")
    changed = [l.strip() for l in pathlib.Path(sys.argv[2]).read_text().splitlines() if l.strip()]
    code = [f for f in changed if not NON_CODE.match(f)]
    if not code:
        print("No source changes; spec gate not required.")
        return 0
    release = release_pr()
    if release:
        print(f"Release PR ({release}): every change in it passed the spec gate in its own PR; gate not required.")
        return 0
    if re.search(r"Spec folder:\**\s*`?(bugfix|chore)`?", body, re.IGNORECASE):
        print("Declared bugfix/chore; spec gate skipped.")
        return 0
    m = re.search(r"specs/(\d+-[a-z0-9-]+)", body)  # <id> = Boards work item id (or demo brief number)
    if not m:
        print(
            "::error::PR changes source code but links no spec folder (specs/<id>-slug/) and is not marked bugfix/chore."
        )
        return 1
    folder = pathlib.Path("specs") / m.group(1)
    errors = []
    for name in ("spec.md", "design.md"):
        p = folder / name
        if not p.exists():
            errors.append(f"{p} is missing")
        elif not APPROVED.search(front_matter(p)):
            errors.append(f"{p} is not approved (status: approved)")
        else:
            errors += approval_errors(p, front_matter(p))
    linked = set()
    if len(sys.argv) > 3 and pathlib.Path(sys.argv[3]).exists():
        linked = {l.strip() for l in pathlib.Path(sys.argv[3]).read_text().splitlines() if l.strip()}
    spec = folder / "spec.md"
    if spec.exists():
        wi = re.search(r"^work_item:\s*#?(\d+)", front_matter(spec), re.MULTILINE)
        if wi and len(sys.argv) > 3 and wi.group(1) not in linked:
            errors.append(f"spec work item #{wi.group(1)} is not linked to this PR")
        rows, missing = trace(str(folder), ".")
        if not rows:
            errors.append(f"{spec} declares no acceptance criteria (expected '- **AC-1** — Given …')")
        if missing:
            errors.append(
                "no test names " + ", ".join(f"AC-{n}" for n in missing) + " (see tools/ac_trace.py)"
            )
        for n, _found, unmet in rows:
            if unmet:
                errors.append(f"AC-{n} has no test under " + ", ".join(unmet) + " (design.md Tests in)")
    v = folder / "verification.md"
    if not v.exists() or not PASS.search(front_matter(v)):
        errors.append(f"{v} missing or verdict is not PASS (run /verify)")
    for e in errors:
        print(f"::error::{e}")
    if not errors:
        print(f"Spec gate passed for {folder}.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
