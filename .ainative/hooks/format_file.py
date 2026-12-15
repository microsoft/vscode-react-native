#!/usr/bin/env python3
"""Auto-format a file after an agent edits it. Never blocks: always exits 0 and prints nothing.

Claude Code: PostToolUse on Edit, Write and MultiEdit. With --tool cursor: Cursor's afterFileEdit.
Which formatter runs is format_rules.format_plan: a tool already installed in the file's module, the
repo or on PATH, and only for files inside the project. Off unless AINATIVE_FORMAT_ON_EDIT=on (turned_on).
"""

import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adapters import registry  # noqa: E402
from format_rules import format_plan, inside_project  # noqa: E402
from policy import resolve  # noqa: E402


def python_ruff():
    """[python, -m, ruff] when ruff is installed as a module of this interpreter, else None."""
    try:
        subprocess.run(
            [sys.executable, "-m", "ruff", "--version"], capture_output=True, check=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return [sys.executable, "-m", "ruff"]


def turned_on(environ=os.environ):
    """True when a person turned the formatter on for this machine: AINATIVE_FORMAT_ON_EDIT=on (or 1, true,
    yes). Off otherwise: it runs installed tools and the configs and code they load, which agents may edit
    (format_rules), so it runs after an agent's edit only where someone chose that (AI review of PR 1338)."""
    return environ.get("AINATIVE_FORMAT_ON_EDIT", "").strip().lower() in {"on", "1", "true", "yes"}


def main():
    if not turned_on():
        return
    adapter = registry.for_argv(sys.argv[1:])
    data = adapter.read_input()
    root = adapter.project_root(data)
    # Every file the edit names: a path field, or each file in a patch (Copilot's apply_patch).
    done = set()
    for named in adapter.named_paths(data):
        path = os.path.normpath(resolve(named, root))
        if path in done or not os.path.isfile(path) or not inside_project(path, root):
            continue
        done.add(path)
        for cmd, cwd in format_plan(path, root, shutil.which, python_ruff):
            try:
                subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=50)
            except (OSError, subprocess.SubprocessError):
                pass


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001, S110 - formatting is best effort and must never block an edit
        pass
    sys.exit(0)
