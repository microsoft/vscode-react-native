"""Cursor's side of the adlc guard hooks: read its payload, build a Call, write its reply.

Cursor sends JSON on stdin. ``preToolUse`` wraps the tool's arguments in ``tool_input``;
``beforeShellExecution`` and ``beforeReadFile`` put ``command`` / ``file_path`` at the top level; every
payload carries ``workspace_roots``. Edits may nest (``tool_input.edit``, ``tool_input.edits[]``) and name
their file under several field names. Cursor needs an explicit reply on stdout with exit 0:
``{"permission": "allow"}``, or ``{"permission": "deny", "user_message", "agent_message"}``.

Fail mode: ``preToolUse`` is wired with ``failClosed: true`` (a crash or timeout blocks the edit);
``beforeShellExecution`` and ``beforeReadFile`` are not, so there a crash or timeout lets the call through.
The entry points therefore decide crashes themselves, as for Claude Code: deny on protected paths, else allow;
and a guard still running after WATCHDOG_SEC, before Cursor's 10-second timeout, denies itself (read_input).
"""

import json
import os
import sys
import threading
from typing import Any, NoReturn
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

from policy import resolve

from adapters import stdio
from adapters.base import Call, Decision, PayloadTooLarge
from adapters.stdio import write_shape_log

__all__ = [
    "DEBUG_LOG",
    "PATH_FIELDS",
    "allow",
    "deny",
    "edit_calls",
    "edited_text",
    "field",
    "list_edits",
    "log_shape",
    "named_paths",
    "nodes",
    "own_path",
    "own_paths",
    "project_root",
    "read_call",
    "read_input",
    "reply",
    "shell_call",
    "written_text",
]

# Payload fields that name the file a Cursor tool reads or edits (a superset of Claude Code's).
PATH_FIELDS = ("file_path", "path", "notebook_path", "target_file", "filePath", "uri", "target_notebook")

# Fields that hold text an edit writes.
TEXT_FIELDS = ("content", "contents", "new_string", "new_source")

# Where hooks append diagnostics, relative to the project root (the Cursor kit's location).
DEBUG_LOG = ".ainative/hooks/hook-debug.log"

# The most payload objects one walk visits; a larger payload is an error (the crash policy decides).
MAX_NODES = 10_000

# Seconds a guard may run before it denies itself: below the 10-second timeout the kit wires for Cursor, which
# lets a shell command or read through when its hook times out.
WATCHDOG_SEC = 7.0

# One reply per process: the watchdog and a normal reply never both print. A normal reply holds the lock
# only while it prints and marks the process as answered; the watchdog prints only if nothing has.
REPLY_LOCK = threading.Lock()
REPLIED = threading.Event()


def read_input() -> dict:
    """The payload (stdio.read_input), with a watchdog armed for the guards. The formatter (format_file.py) is
    not a guard and gets no watchdog."""
    if os.path.basename(sys.argv[0]).startswith("guard_"):
        seconds = float(os.environ.get("ADLC_HOOK_WATCHDOG") or WATCHDOG_SEC)
        timer = threading.Timer(seconds, timed_out)
        timer.daemon = True
        timer.start()
    return stdio.read_input()


def timed_out() -> None:
    """The watchdog fired: deny from its thread and end the process (sys.exit would end only the thread),
    unless the guard has already answered."""
    with REPLY_LOCK:
        if REPLIED.is_set():
            return
        print(json.dumps(deny_body("the check took too long to finish, so it cannot allow the call")))
        sys.stdout.flush()
        os._exit(0)


def deny_body(reason: str) -> dict:
    msg = f"Blocked by AI-native guardrail: {reason}"
    return {"permission": "deny", "user_message": msg, "agent_message": msg}


def print_reply(body: dict) -> None:
    """Print the guard's answer and mark the process as answered, so the watchdog stays silent."""
    with REPLY_LOCK:
        REPLIED.set()
        print(json.dumps(body))
        sys.stdout.flush()


def field(data: dict, *names: str) -> Any:
    """First non-empty value for any of names, looked up in tool_input then top level."""
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    for src in (ti, data):
        for n in names:
            v = src.get(n)
            if v:
                return v
    return None


def project_root(data: dict) -> str:
    """The workspace root: the payload's workspace_roots, else CURSOR_PROJECT_DIR, else the process cwd."""
    roots = data.get("workspace_roots")
    if isinstance(roots, list) and roots and isinstance(roots[0], str) and roots[0]:
        return roots[0]
    return os.environ.get("CURSOR_PROJECT_DIR") or os.getcwd()


def deny(reason: str) -> NoReturn:
    """Block the action and tell the user and the agent why."""
    print_reply(deny_body(reason))
    sys.exit(0)


def allow() -> NoReturn:
    """Let the action proceed: Cursor needs an explicit reply."""
    print_reply({"permission": "allow"})
    sys.exit(0)


def to_path(value: str) -> str:
    """A path field as a file path: a ``file:`` URI becomes its local path, and any other URI
    (``vscode-remote://host/x``) its unquoted path part, so the path rules see the file it names. A Windows
    drive letter (``C:/x``) is not a URI scheme. Never raises: a value it cannot parse is returned as is."""
    try:
        parsed = urlparse(value)
        if len(parsed.scheme) < 2:
            return value
        if parsed.scheme.lower() == "file":
            path = url2pathname(parsed.path) if os.name == "nt" else unquote(parsed.path)
            return (f"//{parsed.netloc}{path}" if parsed.netloc not in ("", "localhost") else path) or value
        return unquote(parsed.path) or value
    except (ValueError, OSError):
        return value


def own_paths(node: dict) -> list[str]:
    """Every path a payload object names for itself, under any PATH_FIELDS name: each as converted by
    to_path and, when that differs, as written too. A tool might use any field and either reading, so each
    is judged."""
    found: list[str] = []
    for name in PATH_FIELDS:
        value = node.get(name)
        if isinstance(value, str) and value.strip():
            for path in (to_path(value), value):
                if path not in found:
                    found.append(path)
    return found


def own_path(node: dict) -> str:
    """The first path a payload object names for itself, or ""."""
    paths = own_paths(node)
    return paths[0] if paths else ""


def nodes(value: Any, strict: bool = True) -> list[dict]:
    """Every object in value, value itself first, parents before children. Text values are not walked.

    More than MAX_NODES objects raises PayloadTooLarge when strict (the entry points deny it), else stops.
    """
    found: list[dict] = []
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            if len(found) >= MAX_NODES:
                if strict:
                    raise PayloadTooLarge(f"payload has more than {MAX_NODES} objects; cannot check it")
                break
            found.append(item)
            stack.extend(reversed(list(item.values())))
        elif isinstance(item, list):
            stack.extend(reversed(item))
    return found


def list_edits(data: dict) -> list[tuple[str, dict]]:
    """Every edited file as ``(path, edit)``: the tool_input (or the payload, when it has none) for the file
    it names, then every nested object that names its own file.

    Everything nested counts toward the enclosing file too, because a tool may apply it there whatever path it
    names; an object that names its own path is also judged against that path. A tool_input that names no file
    still carries all the text, so secret content is checked when only nested edits have paths.
    """
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else data
    found = [(path, ti) for path in own_paths(ti)] or [("", ti)]
    found += [(path, node) for node in nodes(ti)[1:] for path in own_paths(node)]
    return found


def written_text(edit: dict) -> str:
    """All text one edit would write, including that of every object nested in it."""
    return "\n".join(
        node[key] for node in nodes(edit) for key in TEXT_FIELDS if isinstance(node.get(key), str)
    )


def edited_text(path: str, edit: dict) -> str:
    """The file as it would read after this edit: the full new content, or every replacement in the edit and
    the objects nested in it applied in memory. Catches value-only edits such as "draft" -> "approved"."""
    for key in ("content", "contents"):
        if isinstance(edit.get(key), str):
            return edit[key]
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        text = ""
    for node in nodes(edit):
        if "old_string" not in node:
            continue
        old, new = str(node.get("old_string", "")), str(node.get("new_string", ""))
        if old:
            text = text.replace(old, new) if node.get("replace_all") else text.replace(old, new, 1)
    return text


def log_shape(data: dict, root: str, error: str | None = None) -> None:
    """Append the payload's shape (never its values) to DEBUG_LOG under the project root, keeping 20."""
    write_shape_log(os.path.join(root, *DEBUG_LOG.split("/")), data, error)


def named_paths(data: dict) -> list[str]:
    """Every path the payload names, anywhere in it; never raises (the crash handler uses it)."""
    return [path for node in nodes(data, strict=False) for path in own_paths(node)]


# --- Payload -> Call, Decision -> reply ---------------------------------------------------------------------
def read_call(data: dict) -> Call:
    """A beforeReadFile payload: every path it names is read. Cursor sends no search glob."""
    paths = [path for node in nodes(data) for path in own_paths(node)]
    return Call(kind="read", root=project_root(data), paths=paths)


def edit_calls(data: dict) -> list[Call]:
    """An edit payload as one Call per edited file (list_edits); an edit without a path carries only text.

    Nothing is read from an edit until the policy checks it, in order, so a malformed later edit cannot stop
    an earlier one from being denied.
    """
    root = project_root(data)
    return [
        Call(
            kind="write",
            root=root,
            paths=[path] if path else [],
            written_text_fn=lambda edit=edit: written_text(edit),
            edited_text_fn=lambda path=path, edit=edit: edited_text(resolve(path, root), edit),
        )
        for path, edit in list_edits(data)
    ]


def shell_call(data: dict) -> Call:
    """A beforeShellExecution payload (command at the top level, or in tool_input)."""
    return Call(kind="shell", root=project_root(data), command=field(data, "command") or "")


def reply(decision: Decision) -> NoReturn:
    """Print Cursor's answer for a decision and exit."""
    if decision.allowed:
        allow()
    deny(decision.reason)
