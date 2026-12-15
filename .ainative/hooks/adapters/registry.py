"""Which adapter an entry point uses: ``--tool NAME`` on its command line."""

import importlib
import sys

TOOLS = ("claude", "cursor", "copilot")


def tool_name(argv: list[str]) -> str:
    """The tool named by ``--tool NAME`` or ``--tool=NAME`` in argv; "claude" when there is none."""
    for i, arg in enumerate(argv):
        if arg == "--tool":
            return argv[i + 1] if i + 1 < len(argv) else ""
        if arg.startswith("--tool="):
            return arg.partition("=")[2]
    return "claude"


def for_argv(argv: list[str]):
    """The adapter module for argv. An unknown tool exits 2 with a message on stderr: the hook is miswired,
    and no reply format is known to answer in (Claude Code blocks on exit 2)."""
    tool = tool_name(argv)
    if tool not in TOOLS:
        print(f"adlc guard: unknown --tool {tool!r} (expected one of {', '.join(TOOLS)})", file=sys.stderr)
        sys.exit(2)
    return importlib.import_module(f"adapters.{tool}")
