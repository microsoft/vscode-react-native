#!/usr/bin/env python3
"""Block destructive or secret-leaking shell commands.

PreToolUse hook for Bash; with --tool cursor, Cursor's beforeShellExecution. Shell writes to approved specs
are blocked here because they bypass guard_files.py. The rules are policy.check_shell (the parsing is in
shell_parse.py); the adapter (adapters/claude.py, adapters/cursor.py) reads the tool's payload and writes its
reply.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adapters import claude, registry  # noqa: E402
from policy import (  # noqa: E402
    RULES,
    check_shell,
    git_config_override,
    git_reads,
    http_delete,
    secret_object,
    shell_crash_is_protected,
    spec_write_reason,
    unresolved_secret,
)
from shell_parse import git_runs, join_continuations, segments, tokenize, without_git_globals  # noqa: E402

# Kept importable from here for tests and readers of the old single-file hook.
__all__ = [
    "RULES",
    "check",
    "git_config_override",
    "git_reads",
    "git_runs",
    "http_delete",
    "join_continuations",
    "main",
    "secret_object",
    "segments",
    "spec_write_reason",
    "tokenize",
    "unresolved_secret",
    "without_git_globals",
]


def check(data, adapter=claude):
    """Apply every rule to one command; deny or allow (both exit)."""
    adapter.reply(check_shell(adapter.shell_call(data)))


def main():
    """Run the guard; an unexpected error denies when the command touches specs or secrets, else allows."""
    adapter = registry.for_argv(sys.argv[1:])
    data = adapter.read_input()
    try:
        check(data, adapter)
    except Exception as e:  # noqa: BLE001 - a crashing hook would fail open, so decide explicitly
        try:
            protected = shell_crash_is_protected(adapter.field(data, "command"))
        except Exception:  # noqa: BLE001 - an error while deciding a crash must not fail open either
            protected = True
        if protected:
            adapter.deny(f"guard error: {type(e).__name__}")
        adapter.allow()


if __name__ == "__main__":
    main()
