#!/usr/bin/env python3
"""Protect secrets, human-approved specs and the test-writer's scope.

PreToolUse hook for Write, Edit, MultiEdit and NotebookEdit; with --read, for Read, Grep and Glob.
With --tool cursor: Cursor's preToolUse, and beforeReadFile with --read.
The rules are policy.check_write and policy.check_read; the adapter (adapters/claude.py, adapters/cursor.py)
reads the tool's payload and writes its reply.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adapters import claude, registry  # noqa: E402
from adapters.base import PayloadTooLarge  # noqa: E402
from adapters.claude import (  # noqa: E402
    edited_text,
    list_edits,
    log_shape,
    named_paths,
    own_path,
    shape,
    written_text,
)
from policy import (  # noqa: E402
    SECRET_CONTENT,
    SECRET_SAMPLES,
    TEST_PATH,
    check_read,
    check_write,
    crash_is_protected,
    expand_braces,
    gated_view,
    glob_regex,
    is_secret_glob,
    is_secret_path,
    secret_view,
    views,
)

# Kept importable from here for tests and readers of the old single-file hook.
__all__ = [
    "SECRET_CONTENT",
    "SECRET_SAMPLES",
    "TEST_PATH",
    "check",
    "edited_text",
    "expand_braces",
    "gated_view",
    "glob_regex",
    "is_secret_glob",
    "is_secret_path",
    "list_edits",
    "log_shape",
    "main",
    "named_paths",
    "own_path",
    "secret_view",
    "shape",
    "views",
    "written_text",
]


def check(data, read_only, adapter=claude):
    """Apply every rule to one payload; deny or allow (both exit)."""
    if read_only:
        adapter.reply(check_read(adapter.read_call(data)))
    calls = adapter.edit_calls(data)
    if not any(call.paths for call in calls):
        # Edit tools always name their file, so a pathless edit is malformed and cannot be checked (policy
        # denies it). Record the payload's shape (never its values) so a new path field can be mapped.
        adapter.log_shape(data, adapter.project_root(data))
    adapter.reply(check_write(calls))


def main():
    """Run the guard; an unexpected error denies on protected paths and is logged and allowed elsewhere."""
    adapter = registry.for_argv(sys.argv[1:])
    read_only = "--read" in sys.argv
    data = adapter.read_input()
    try:
        check(data, read_only, adapter)
    except PayloadTooLarge as e:
        try:
            adapter.log_shape(data, adapter.project_root(data), error=type(e).__name__)
        except Exception:  # noqa: BLE001, S110 - the log is best effort; the deny below must always be sent
            pass
        adapter.deny(str(e))
    except Exception as e:  # noqa: BLE001 - a crashing hook would fail open, so decide explicitly
        name = type(e).__name__
        try:
            root = adapter.project_root(data)
            protected = crash_is_protected(adapter.named_paths(data), root)
            if not protected:
                adapter.log_shape(data, root, error=name)
        except Exception:  # noqa: BLE001 - an error while deciding a crash must not fail open either
            protected = True
        if protected:
            adapter.deny(f"guard error on protected file: {name}")
        adapter.allow()


if __name__ == "__main__":
    main()
