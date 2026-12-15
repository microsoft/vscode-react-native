#!/usr/bin/env python3
"""Map each acceptance criterion (AC-n) in a spec to the tests that name it, in any language.

A test proves AC-n when its test file mentions the ID in any common naming style:
test_ac1_x (Python/PHP), Ac1_X (C#), ac1_x() (Java/Rust/C/C++), TestAC1_X (Go),
it("AC-1 x") (JS/TS), test_ac1_x (Swift). Kotlin may use @DisplayName("AC-1 …").
When design.md lists directories in the "Tests in" column, each directory must contain
such a test. One directory, or an empty cell, keeps the old rule (any test in the repo
is enough when the cell is empty). Files marked "ai-native-kit: self-test" never count.
A feature's own tests are the test files its tasks.md names on "Files:" and "Test first:" lines, plus files a
"Tests in" cell names. When there are any, only they prove the feature's ACs; a test elsewhere naming the same
AC belongs to another feature and is reported separately. When tasks.md names no test file, any test counts.
Usage: ac_trace.py specs/<id>-slug [--root <repo>]   -> Markdown table; exit 1 if an AC has no test.
"""

import os
import re
import sys

KIT_SELF_TEST = "ai-native-kit: self-test"
# An AC is declared at the start of a line, plain or bold, optionally after a list marker, number or heading:
# "- AC-1 …", "- **AC-1** …", "### AC-2: …", "1. AC-3 …". A mid-sentence mention ("extends AC-9") is not.
SPEC_AC = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+|#{1,6}\s+)?\**AC-(\d+)\b", re.MULTILINE)
TEST_AC = re.compile(r"(?<![A-Za-z])[Aa][Cc][-_ ]?(\d+)(?!\d)|(?<=[a-z])AC[-_ ]?(\d+)(?!\d)")
SKIP_DIRS = {
    ".git",
    "node_modules",
    "bin",
    "obj",
    "target",
    "vendor",
    "dist",
    "build",
    ".venv",
    "specs",
    "docs",
}
TEST_FILE = re.compile(
    r"(^test_.*\.py$|_test\.py$"  # Python
    r"|Tests?\.cs$"  # C#
    r"|\.(test|spec)\.[cm]?[jt]sx?$"  # JS / TS
    r"|Tests?\.(java|kt)$"  # Java / Kotlin
    r"|_test\.go$"  # Go
    r"|_test\.(c|cc|cpp|cxx)$|Tests?\.(c|cc|cpp|cxx)$"  # C / C++
    r"|Tests?\.php$"  # PHP
    r"|Tests?\.swift$)"  # Swift
)
TEST_DIRS = re.compile(r"(^|/)(tests?|__tests__|src/test)/|Tests?/")
TEST_DIR_EXT = {
    ".rs",
    ".cs",
    ".java",
    ".kt",
    ".py",
    ".ts",
    ".js",
    ".c",
    ".cc",
    ".cpp",
    ".cxx",
    ".php",
    ".swift",
}
TESTS_IN = re.compile(r"^AC-(\d+)\b", re.IGNORECASE)
EMPTY_CELL = {"", "-", "—", "n/a", "any"}
# A task field line in tasks.md ("  - Files: …"); a nested line ("    - python: … in `x`") keeps the field above it.
TASK_FIELD = re.compile(r"^\s*[-*+]\s+([A-Za-z][A-Za-z ]*?)\s*:")
TASK_HEADER = re.compile(r"^\s*[-*+]\s+\[[ xX]\]")
SCOPE_FIELDS = {"files", "test first"}
BACKTICKED = re.compile(r"`([^`]+)`")


def spec_acs(spec_dir):
    """Return the AC numbers declared in <spec_dir>/spec.md, in order."""
    with open(os.path.join(spec_dir, "spec.md"), encoding="utf-8") as f:
        seen = []
        for n in SPEC_AC.findall(f.read()):
            if int(n) not in seen:
                seen.append(int(n))
        return seen


def is_test_file(rel, path):
    """True when a repo-relative path looks like a test file for one of the supported stacks."""
    name = os.path.basename(rel)
    if TEST_FILE.search(name):
        return True
    ext = os.path.splitext(name)[1]
    if ext in TEST_DIR_EXT and TEST_DIRS.search(rel):
        return True
    if ext == ".rs":
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                return "#[test]" in f.read()
        except OSError:
            return False
    return False


def test_references(root):
    """Return {ac_number: ["file:line", ...]} for every AC ID mentioned in test files under root."""
    refs = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root).replace("\\", "/")
            if not is_test_file(rel, path):
                continue
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            except OSError:
                continue
            if KIT_SELF_TEST in text[:1000]:
                continue
            lines = text.splitlines()
            for i, line in enumerate(lines, 1):
                for a, b in TEST_AC.findall(line):
                    refs.setdefault(int(a or b), []).append(f"{rel}:{i}")
    return refs


def _cells(line):
    """Split one markdown table row into stripped cells."""
    return [c.strip().strip("`") for c in line.strip().strip("|").split("|")]


def _prefix(cell):
    """Turn a Tests-in cell fragment into a repo-relative directory prefix, or ''."""
    text = re.sub(r"\s*\([^)]*\)\s*", "", cell).strip().strip("`")
    if text.lower() in EMPTY_CELL:
        return ""
    text = text.replace("\\", "/").lstrip("./")
    if not text.endswith("/"):
        text += "/"
    return text


def required_locations(spec_dir):
    """Return {ac_number: [directory prefixes]} from design.md's Tests in column.

    An empty cell, a missing column, or a missing design.md means the AC is proved by
    any test in the repo. Each listed directory must contain its own test.
    """
    path = os.path.join(spec_dir, "design.md")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    col = None
    start = 0
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = [c.lower() for c in _cells(line)]
        if "tests in" in cells and any(c == "ac" or c.startswith("ac ") for c in cells):
            col = cells.index("tests in")
            start = i + 1
            break
    if col is None:
        return {}
    required = {}
    for line in lines[start:]:
        if not line.strip().startswith("|"):
            break
        cells = _cells(line)
        if not cells or re.match(r"^:?-+:?$", cells[0]):
            continue
        match = TESTS_IN.match(cells[0])
        if not match or len(cells) <= col:
            continue
        prefixes = [p for p in (_prefix(part) for part in re.split(r"[,;]", cells[col])) if p]
        if prefixes:
            required[int(match.group(1))] = prefixes
    return required


def _under(ref, prefix):
    """True when a file:line reference sits in prefix."""
    path = ref.split(":", 1)[0]
    return path == prefix.rstrip("/") or path.startswith(prefix)


def _test_path(root, text, named_test=False):
    """A repo-relative test file path from a backticked token, or None when it does not name a test file.

    The file need not exist: a named test that was never written or was deleted still belongs to the feature,
    so the scope stays on and its ACs stay uncovered instead of falling back to every test in the repo. With
    ``named_test`` (a Test first line) any source file counts, so a Rust source whose inline tests are found only
    by reading its ``#[test]`` stays in scope when it is missing."""
    rel = text.strip().replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    if not rel or " " in rel:
        return None
    if named_test and os.path.splitext(rel)[1] in TEST_DIR_EXT:
        return rel
    return rel if is_test_file(rel, os.path.join(root, rel)) else None


def missing_test_files(spec_dir, root="."):
    """The feature's named test files that do not exist (sorted)."""
    return sorted(rel for rel in feature_test_files(spec_dir, root) if not os.path.isfile(os.path.join(root, rel)))


def feature_test_files(spec_dir, root="."):
    """The test files that belong to this feature: those tasks.md names on Files and Test first lines (never
    Boundary lines, which name files a task must not touch) and those a design.md Tests in cell names."""
    tokens = []
    path = os.path.join(spec_dir, "tasks.md")
    if os.path.isfile(path):
        field = None
        with open(path, encoding="utf-8") as f:
            for line in f:
                match = TASK_FIELD.match(line)
                if TASK_HEADER.match(line):
                    field = None
                elif match and match.group(1).lower() in SCOPE_FIELDS | {"boundary", "covers", "after", "owner", "note"}:
                    field = match.group(1).lower()
                if field in SCOPE_FIELDS:
                    tokens += [(t, field == "test first") for t in BACKTICKED.findall(line)]
    for prefixes in required_locations(spec_dir).values():
        tokens += [(p.rstrip("/"), False) for p in prefixes]
    return {rel for rel in (_test_path(root, t, named) for t, named in tokens) if rel}


def _split_references(spec_dir, root):
    """(own, foreign) {ac: [refs]}; with no feature test files every reference is the feature's own."""
    refs = test_references(root)
    scope = feature_test_files(spec_dir, root)
    if not scope:
        return refs, {}
    own, foreign = {}, {}
    for n, found in refs.items():
        for ref in found:
            (own if ref.split(":", 1)[0] in scope else foreign).setdefault(n, []).append(ref)
    return own, foreign


def foreign_references(spec_dir, root="."):
    """{ac: [refs]} of tests outside this feature's test files that name one of its ACs (empty when unscoped)."""
    acs = set(spec_acs(spec_dir))
    return {n: sorted(set(r)) for n, r in _split_references(spec_dir, root)[1].items() if n in acs}


def trace(spec_dir, root="."):
    """Return (rows, missing).

    rows are (ac, [refs], [unmet prefixes]) per spec AC, counting only the feature's own tests.
    missing lists ACs with no such test. An AC that has tests, but not under a
    directory required by design.md, is unmet rather than missing.
    """
    refs = _split_references(spec_dir, root)[0]
    required = required_locations(spec_dir)
    rows = []
    missing = []
    for n in spec_acs(spec_dir):
        found = sorted(set(refs.get(n, [])))
        unmet = [p for p in required.get(n, []) if not any(_under(ref, p) for ref in found)]
        rows.append((n, found, unmet))
        if not found:
            missing.append(n)
    return rows, missing


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    root = argv[argv.index("--root") + 1] if "--root" in argv else "."
    rows, missing = trace(argv[0], root)
    if not rows:
        print(
            f"{argv[0]}/spec.md declares no acceptance criteria (expected lines like '- **AC-1** — Given …')."
        )
        return 1
    scope = feature_test_files(argv[0], root)
    foreign = foreign_references(argv[0], root)
    if scope:
        print(f"Scoped to the {len(scope)} test file(s) this feature's tasks.md and design.md name.")
        gone = missing_test_files(argv[0], root)
        if gone:
            print("Named but missing: " + ", ".join(gone))
        print()
        print("| AC | Test(s) | Other features' tests |\n| --- | --- | --- |")
    else:
        print("Not scoped: tasks.md names no test file, so any test in the repo counts.\n")
        print("| AC | Test(s) |\n| --- | --- |")
    unmet_count = 0
    for n, found, unmet in rows:
        where = ", ".join(found) if found else "**missing**"
        if unmet:
            unmet_count += 1
            where += " — **missing under** " + ", ".join(unmet)
        others = f" {', '.join(foreign.get(n, [])) or '—'} |" if scope else ""
        print(f"| AC-{n} | {where} |{others}")
    if missing:
        print(f"\n{len(missing)} AC(s) without a test: " + ", ".join(f"AC-{n}" for n in missing))
    if unmet_count:
        print(f"\n{unmet_count} AC(s) missing a test in a directory required by design.md.")
    if missing or unmet_count:
        return 1
    print(f"\nAll {len(rows)} AC(s) have the tests design.md requires.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
