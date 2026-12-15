"""Claude Code's side of the adlc guard hooks: read its payload, build a Call, write its reply.

Claude Code sends JSON on stdin: ``{session_id, cwd, hook_event_name, tool_name, tool_input, ...}``;
calls made inside a subagent also carry ``agent_id`` and ``agent_type``.
To block a PreToolUse call, print a ``hookSpecificOutput`` deny decision (see ``deny``); to let it
proceed, print nothing and exit 0 (see ``allow``). A hook that crashes or times out blocks the call
(hooks.json: ``onFailure: block``), so the entry points decide crashes themselves.
"""

import json
import os
import sys
from typing import Any, NoReturn

from policy import resolve

from adapters.base import Call, Decision

# Re-exported: _common.py and the tests import these from here.
from adapters.stdio import INPUT_INFO, decode_payload, read_input, shape, write_shape_log  # noqa: F401

# Payload fields that name the file a tool reads or edits.
PATH_FIELDS = ("file_path", "path", "notebook_path")


# Where hooks append diagnostics, relative to the project root.
DEBUG_LOG = ".claude/adlc-hook-debug.log"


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
    """The project root: CLAUDE_PROJECT_DIR, else the payload's cwd, else the process cwd."""
    return os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()


def agent_type(data: dict) -> str | None:
    """The calling subagent's type without its plugin namespace (``adlc:test-writer`` -> ``test-writer``),
    or None for the main session."""
    value = data.get("agent_type")
    if not value or not isinstance(value, str):
        return None
    return value.rpartition(":")[2]


def deny(reason: str, event: str = "PreToolUse") -> NoReturn:
    """Block the action and tell Claude and the user why."""
    msg = f"Blocked by AI-native guardrail: {reason}"
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": event,
                    "permissionDecision": "deny",
                    "permissionDecisionReason": msg,
                }
            }
        )
    )
    sys.exit(0)


def allow() -> NoReturn:
    """Let the action proceed: Claude Code treats empty output with exit 0 as no objection."""
    sys.exit(0)


def own_path(node):
    """The path a payload object names for itself, or ""."""
    for name in PATH_FIELDS:
        value = node.get(name)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def list_edits(data):
    """Every edited file as ``(path, edit)``, where ``edit`` is shaped like a tool_input for that one file.

    Every entry of ``edits`` counts toward the enclosing file, because a tool may apply all entries to
    it whatever path an entry names. An entry that names its own path is also judged against that path,
    so an edit list spanning several files is checked per file.
    """
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else data
    parent = {k: v for k, v in ti.items() if k != "edits"}
    parent["edits"] = []
    found = [(field(data, *PATH_FIELDS) or "", parent)]
    for e in ti.get("edits") or []:
        if not isinstance(e, dict):
            continue
        parent["edits"].append(e)
        if own_path(e):
            found.append((own_path(e), e))
    return found


def written_text(edit):
    """All text one edit would write, including the replacements and contents of its nested edits."""
    keys = ("content", "contents", "new_string", "new_source")
    parts = [str(edit.get(k, "")) for k in keys]
    for e in edit.get("edits") or []:
        if isinstance(e, dict):
            parts += [str(e.get(k, "")) for k in keys]
    return "\n".join(parts)


def edited_text(path, edit):
    """The file as it would read after this edit: the full new content, or the replacements applied in memory.
    Catches value-only edits such as replacing "draft" with "approved" in `status: draft`."""
    for key in ("content", "contents"):
        if isinstance(edit.get(key), str):
            return edit[key]
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        text = ""
    edits = [e for e in edit.get("edits") or [] if isinstance(e, dict)]
    if "old_string" in edit:
        edits.insert(0, edit)
    for e in edits:
        old, new = str(e.get("old_string", "")), str(e.get("new_string", ""))
        if old:
            text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


def log_shape(data, root, error=None):
    """Append the payload's shape (never its values) to DEBUG_LOG under the project root, keeping 20."""
    write_shape_log(os.path.join(root, *DEBUG_LOG.split("/")), data, error)


def named_paths(data):
    """Every path the payload names, at the top level or in a list of edits; never raises."""
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else data
    paths = [field(data, *PATH_FIELDS)]
    if isinstance(ti.get("edits"), list):
        paths += [own_path(e) for e in ti["edits"] if isinstance(e, dict)]
    return [str(p) for p in paths if p]


# --- Payload -> Call, Decision -> reply ---------------------------------------------------------------------
def read_call(data: dict) -> Call:
    """A Read, Grep or Glob payload. Grep's `glob` and Glob's `pattern` are the file-name glob."""
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    glob = ti.get("pattern") if data.get("tool_name") == "Glob" else ti.get("glob")
    path = field(data, *PATH_FIELDS)
    return Call(kind="read", root=project_root(data), paths=[path] if path else [], glob=glob)


def edit_calls(data: dict) -> list[Call]:
    """An edit payload as one Call per edited file (list_edits); an entry without a path carries only text.

    Nothing is read from an edit until the policy checks it, in order, as before M1: a malformed later edit
    that crashes must not stop an earlier edit from being denied (the crash handler allows ordinary paths).
    """
    root, agent = project_root(data), agent_type(data)
    return [
        Call(
            kind="write",
            root=root,
            paths=[path] if path else [],
            written_text_fn=lambda edit=edit: written_text(edit),
            edited_text_fn=lambda path=path, edit=edit: edited_text(resolve(path, root), edit),
            agent_type=agent,
        )
        for path, edit in list_edits(data)
    ]


def shell_call(data: dict) -> Call:
    """A Bash payload."""
    return Call(kind="shell", root=project_root(data), command=field(data, "command") or "")


def reply(decision: Decision) -> NoReturn:
    """Print Claude Code's answer for a decision and exit."""
    if decision.allowed:
        allow()
    deny(decision.reason)
