#!/usr/bin/env python3
"""Coverage gate for every stack (stdlib only). Sums line coverage across one or more reports and fails
below a minimum. Report paths may be globs (`**` allowed). Formats are detected from the content:
  Cobertura XML (Python coverage.py, C# coverlet) - <coverage lines-valid lines-covered>
  JaCoCo XML (Java/Kotlin)                        - report-level <counter type="LINE">
  LCOV (TypeScript, Rust cargo-llvm-cov)          - LF:/LH: records
  Go cover profile (go test -coverprofile)        - statements per block
Usage: coverage_gate.py --min <percent> <report> [<report> ...]    (--min 0 disables the gate)"""

import argparse
import glob
import sys
import xml.etree.ElementTree as ET


def cobertura(root):
    """(covered, valid) lines from a Cobertura root element."""
    if root.get("lines-valid") is not None:
        return int(root.get("lines-covered", 0)), int(root.get("lines-valid"))
    lines = root.iter("line")
    hits = [int(line.get("hits", 0)) for line in lines]
    return sum(1 for h in hits if h > 0), len(hits)


def jacoco(root):
    """(covered, valid) lines from the report-level LINE counter of a JaCoCo root element."""
    for counter in root.findall("counter"):
        if counter.get("type") == "LINE":
            covered, missed = int(counter.get("covered", 0)), int(counter.get("missed", 0))
            return covered, covered + missed
    raise ValueError("JaCoCo report has no report-level LINE counter")


def lcov(text):
    """(covered, valid) lines summed over LCOV LH:/LF: records."""
    hit = found = 0
    for line in text.splitlines():
        if line.startswith("LH:"):
            hit += int(line[3:])
        elif line.startswith("LF:"):
            found += int(line[3:])
    return hit, found


def go_profile(text):
    """(covered, valid) statements from a Go cover profile; a block listed twice counts once."""
    blocks = {}
    for line in text.splitlines()[1:]:
        if not line.strip():
            continue
        block, stmts, count = line.rsplit(" ", 2)
        prev = blocks.get(block, (int(stmts), False))
        blocks[block] = (prev[0], prev[1] or int(count) > 0)
    return sum(s for s, hit in blocks.values() if hit), sum(s for s, _ in blocks.values())


def measure(path):
    """(covered, valid) for one report file, detecting its format."""
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    stripped = text.lstrip()
    if stripped.startswith("mode:"):
        return go_profile(text)
    if stripped.startswith("<"):
        root = ET.fromstring(text)
        if root.tag == "coverage":
            return cobertura(root)
        if root.tag == "report":
            return jacoco(root)
        raise ValueError(f"{path}: unknown XML coverage format <{root.tag}>")
    if "LF:" in text or "SF:" in text:
        return lcov(text)
    raise ValueError(f"{path}: unknown coverage format")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min", type=float, required=True, help="minimum line coverage in percent; 0 disables")
    ap.add_argument("reports", nargs="+")
    args = ap.parse_args()
    if args.min <= 0:
        print("Coverage gate disabled (--min 0).")
        return 0
    paths = sorted({p for pattern in args.reports for p in glob.glob(pattern, recursive=True)})
    if not paths:
        print(f"::error::No coverage report found for {' '.join(args.reports)}. "
              "Make the test run emit one (see docs/stacks/<stack>.md, 'Coverage').")
        return 1
    covered = valid = 0
    for path in paths:
        c, v = measure(path)
        print(f"  {path}: {c}/{v}")
        covered, valid = covered + c, valid + v
    if valid == 0:
        print("::error::Coverage reports contain no measurable lines.")
        return 1
    pct = 100.0 * covered / valid
    print(f"Line coverage {pct:.1f}% ({covered}/{valid}), minimum {args.min:g}%")
    if covered * 100 < args.min * valid:
        print(f"::error::Line coverage {pct:.1f}% is below the {args.min:g}% minimum.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
