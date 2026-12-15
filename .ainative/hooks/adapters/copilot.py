"""GitHub Copilot's side of the adlc guard hooks: read its payload, build a Call, write its reply.

The kit wires Copilot's hooks under PascalCase event names (``.github/hooks/ainative.json``), which selects
Copilot's Claude-compatible payload: ``{hook_event_name, session_id, timestamp, cwd, tool_name, tool_input}``
with Claude tool names (``bash`` and ``powershell`` -> ``Bash``, ``view`` -> ``Read``, ``create`` ->
``Write``, ``edit``/``str_replace_editor``/``apply_patch`` -> ``Edit``). The docs map tool names, not argument
names, so ``tool_input`` may keep Copilot's own (``path``, ``file_text``, ``old_str``, ``new_str``, a patch in
``input``): this adapter reads those as well as Claude's (docs/capabilities/copilot.md). Recorded from the
Copilot CLI (tests/adapters/copilot/fixtures/recorded/): apply_patch sends its patch as ``tool_input``
itself, a bare string, and Grep and Glob name the file or folder they search in ``paths``.

Reply: a deny prints ``permissionDecision: "deny"`` with its reason (top level, and in Claude's
``hookSpecificOutput`` form) and exits 2, which Copilot documents as a deny whatever stdout says. An allow
prints nothing and exits 0: "no decision", so Copilot's own permission flow still applies.

Fail mode: a hook that errors or exits non-zero denies; a timeout lets the call through, so a guard denies
itself after WATCHDOG_SEC (read_input). The entry points decide crashes they catch themselves, as for Claude
Code: deny on protected paths, else allow.
"""

import json
import os
import re
import sys
import threading
from typing import Any, NoReturn

from policy import resolve

from adapters import stdio
from adapters.base import Call, Decision
from adapters.stdio import write_shape_log

# Seconds a guard may run before it denies: the wired timeoutSec is 10 and includes Python's start-up.
WATCHDOG_SEC = 7.0

# Payload fields that name the file a tool reads or edits: Claude's names and Copilot's (Grep and Glob search
# the files or folders in ``paths``, a string or a list).
PATH_FIELDS = ("file_path", "path", "notebook_path", "filePath", "paths")

# Fields that hold text an edit writes, and the (old, new) pairs of a replacement.
TEXT_FIELDS = ("content", "contents", "file_text", "new_string", "new_str", "new_source")
REPLACEMENTS = (("old_string", "new_string"), ("old_str", "new_str"))

# Fields that may hold an apply_patch patch.
PATCH_FIELDS = ("input", "patch")
# Headers are matched on the stripped line, as apply_patch reads them. A line that holds a header marker the
# guard does not read as a header (MARKER) makes the patch unjudgeable: it becomes an edit without a path.
PATCH_HEADER = re.compile(r"^\*\*\* (Add|Update|Delete) File: (.+?)\s*$")
PATCH_MOVE = re.compile(r"^\*\*\* Move to: (.+?)\s*$")
MARKER = re.compile(r"\*\*\*\s*((Add|Update|Delete)\s*File|Move\s*to)\s*:", re.IGNORECASE)
# Work limits, so a crafted patch cannot run the check into Copilot's timeout (which lets the call through):
# past them the patch cannot be judged and the crash policy decides (deny on a protected path).
PATCH_CAP = 1024 * 1024  # characters in a patch
FILE_CAP = 4 * 1024 * 1024  # characters read from a patched file
COMPARE_BUDGET = 2_000_000  # line comparisons placing one section's hunks
# A unified diff's range header (`@@ -1,3 +1,3 @@`) names no file line.
UNIFIED_RANGE = re.compile(r"^-\d+(,\d+)? \+\d+(,\d+)? @@")

# Where hooks append diagnostics, relative to the project root (as for Cursor: the vendored hooks' folder).
DEBUG_LOG = ".ainative/hooks/hook-debug.log"


def tool_input(data: dict) -> dict:
    """The payload's tool_input as an object. apply_patch sends its patch as tool_input itself, a bare string:
    it reads as ``{"input": <patch>}``, the field a patch is otherwise found in, so each file in it is judged.
    Any other value reads as an empty object (an edit without a path, so it is denied)."""
    ti = data.get("tool_input")
    if isinstance(ti, str):
        return {"input": ti}
    return ti if isinstance(ti, dict) else {}


def field(data: dict, *names: str) -> Any:
    """First non-empty value for any of names, looked up in tool_input then top level."""
    for src in (tool_input(data), data):
        for n in names:
            v = src.get(n)
            if v:
                return v
    return None


def project_root(data: dict) -> str:
    """The project root: the payload's cwd (the repo root, where Copilot runs repository hooks), else the
    process cwd."""
    cwd = data.get("cwd")
    return cwd if isinstance(cwd, str) and cwd else os.getcwd()


def read_input() -> dict:
    """The payload (stdio.read_input), with a watchdog armed for the guards: Copilot lets a call through when
    a hook times out, so a check still running after WATCHDOG_SEC (a slow content pattern, a huge brace
    glob) denies instead. The formatter (format_file.py) is not a guard and gets no watchdog."""
    if os.path.basename(sys.argv[0]).startswith("guard_"):
        seconds = float(os.environ.get("ADLC_HOOK_WATCHDOG") or WATCHDOG_SEC)
        timer = threading.Timer(seconds, timed_out)
        timer.daemon = True
        timer.start()
    return stdio.read_input()


def timed_out() -> None:
    """The watchdog fired: deny from its thread and end the process (sys.exit would end only the thread)."""
    print_deny("the check took too long to finish, so it cannot allow the call")
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(2)


def payload_paths(data: dict) -> list[str]:
    """Every distinct path the payload names for itself, in tool_input and at the top level: both are judged,
    so a path at one level cannot hide one at the other."""
    found = own_paths(tool_input(data))
    return found + [p for p in own_paths(data) if p not in found]


def print_deny(reason: str) -> None:
    msg = f"Blocked by AI-native guardrail: {reason}"
    print(
        json.dumps(
            {
                "permissionDecision": "deny",
                "permissionDecisionReason": msg,
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": msg,
                },
            }
        )
    )
    print(msg, file=sys.stderr)


def deny(reason: str) -> NoReturn:
    """Block the action and tell Copilot and the user why."""
    print_deny(reason)
    sys.exit(2)


def allow() -> NoReturn:
    """No objection: print nothing, so Copilot's own permission flow decides (never an automatic approval)."""
    sys.exit(0)


def own_paths(node: dict) -> list[str]:
    """Every distinct path a payload object names for itself, in PATH_FIELDS order. All are judged: a payload
    naming two files (`path` and `file_path`) cannot pass one off while the tool edits the other."""
    found: list[str] = []
    for name in PATH_FIELDS:
        value = node.get(name)
        for item in value if isinstance(value, list) else [value]:
            if isinstance(item, str) and item.strip() and item not in found:
                found.append(item)
    return found


def patch_text(ti: dict) -> str:
    for name in PATCH_FIELDS:
        value = ti.get(name)
        if isinstance(value, str) and "*** " in value:
            return value
    return ""


def patch_sections(patch: str) -> list[dict]:
    """An apply_patch patch as one section per file: ``{kind, path, move_to, lines}``, where kind is Add,
    Update or Delete and lines are the section's body (hunk headers and +/-/space lines). A patch the guard
    cannot read as apply_patch does (over PATCH_CAP, or a header marker it does not parse as a header) gives a
    section of kind Invalid, which list_edits turns into an edit without a path (denied)."""
    if len(patch) > PATCH_CAP:
        return [{"kind": "Invalid", "path": "", "move_to": "", "lines": []}]
    sections: list[dict] = []
    for line in patch.splitlines():
        stripped = line.strip()
        header = PATCH_HEADER.match(stripped)
        move = PATCH_MOVE.match(stripped)
        if header:
            sections.append({"kind": header.group(1), "path": header.group(2), "move_to": "", "lines": []})
        elif sections and move and not sections[-1]["lines"]:
            sections[-1]["move_to"] = move.group(1)
        elif MARKER.search(line):
            return [*sections, {"kind": "Invalid", "path": "", "move_to": "", "lines": []}]
        elif sections and not stripped.startswith("*** "):
            sections[-1]["lines"].append(line)
    return sections


def apply_hunks(text: str, lines: list[str]) -> str:
    """text with an Update section's hunks applied, line by line and in order, as apply_patch applies them:
    a hunk's ``@@ <line>`` header names a file line it comes after, and its old lines are searched from there.
    A hunk is applied only where it fits exactly one place; one that fits nowhere, fits several places, or
    only adds lines with no header to place them raises ValueError, so the entry point's crash policy decides
    (deny on a protected path): where apply_patch would put it cannot be known, so the result cannot be
    judged."""
    hunks: list[tuple[str, list[str]]] = [("", [])]
    for line in lines:
        if line.startswith("@@"):
            context = line[2:].strip()
            hunks.append(("" if UNIFIED_RANGE.match(context) else context, []))
        else:
            hunks[-1][1].append(line)
    file = text.split(chr(10))
    start, budget = 0, COMPARE_BUDGET
    for context, body in hunks:
        old = [ln[1:] for ln in body if ln[:1] in (" ", "-")]
        new = [ln[1:] for ln in body if ln[:1] in (" ", "+")]
        if old == new:
            continue
        if context:
            anchors = [i for i in range(start, len(file)) if file[i].strip() == context]
            if len(anchors) != 1:
                raise ValueError("patch hunk header does not name exactly one line of the file")
            start = anchors[0] + 1
        elif not old:
            raise ValueError("patch hunk only adds lines and names no place for them")
        if not old:
            file[start:start] = new
            start += len(new)
            continue
        matches = []
        for i in range(start, len(file) - len(old) + 1):
            if file[i] != old[0]:
                continue
            budget -= len(old)
            if budget < 0:
                raise ValueError("patch hunks take too long to place")
            if file[i : i + len(old)] == old:
                matches.append(i)
        if len(matches) != 1:
            raise ValueError("patch hunk does not fit exactly one place in the file")
        file[matches[0] : matches[0] + len(old)] = new
        start = matches[0] + len(new)
    return chr(10).join(file)


def list_edits(data: dict) -> list[tuple[str, dict]]:
    """Every edited file as ``(path, edit)``, as the Claude adapter does. An apply_patch patch gives one edit
    per file section, and a moved file two: the file it leaves (deleted) and the one it becomes. Every path
    the payload names for itself is an edit too, beside a patch: one field cannot hide another."""
    ti = tool_input(data) or data
    parent = {k: v for k, v in ti.items() if k != "edits"}
    parent["edits"] = []
    found: list[tuple[str, dict]] = []
    patch = patch_text(ti)
    sections = patch_sections(patch) if patch else []
    if any(section["kind"] == "Invalid" for section in sections):
        return [("", parent)]  # the call's only edit has no path, so it is denied (policy.NO_PATH)
    for section in sections:
        if section["move_to"]:
            source = resolve(section["path"], project_root(data))
            found.append((section["path"], {"_patch": {**section, "kind": "Delete"}}))
            found.append((section["move_to"], {"_patch": {**section, "source": source}}))
        else:
            found.append((section["path"], {"_patch": section}))
    found += [(path, parent) for path in payload_paths(data)]
    if not found:
        found.append(("", parent))
    for e in ti.get("edits") or []:
        if not isinstance(e, dict):
            continue
        parent["edits"].append(e)
        found += [(path, e) for path in own_paths(e)]
    return found


def written_text(edit: dict) -> str:
    """All text one edit would write: contents, replacements, nested edits and a patch's added lines."""
    parts = [str(edit.get(k, "")) for k in TEXT_FIELDS]
    for e in edit.get("edits") or []:
        if isinstance(e, dict):
            parts += [str(e.get(k, "")) for k in TEXT_FIELDS]
    if "_patch" in edit:
        parts.append("\n".join(ln[1:] for ln in edit["_patch"]["lines"] if ln.startswith("+")))
    return "\n".join(p for p in parts if p)


def edited_text(path: str, edit: dict) -> str:
    """The file as it would read after this edit: the full new content, the replacements applied in memory,
    an insert (str_replace_editor's ``insert``: new_str after line insert_line), or a patch section applied
    (an added file is its + lines, a deleted one is empty). An edit command that is not modelled
    (``undo_edit``) raises ValueError, so the crash policy decides (deny on a protected path)."""
    for key in ("content", "contents", "file_text"):
        if isinstance(edit.get(key), str):
            return edit[key]
    command = edit.get("command")
    if command not in (None, "", "create", "str_replace", "insert"):
        raise ValueError(f"edit command {command!r} cannot be judged")
    section = edit.get("_patch")
    if section and section["kind"] == "Add":
        return "\n".join(ln[1:] for ln in section["lines"] if ln.startswith("+")) + "\n"
    if section and section["kind"] == "Delete":
        return ""
    try:
        with open(section.get("source", path) if section else path, encoding="utf-8", errors="replace") as f:
            text = f.read(FILE_CAP + 1)
    except OSError:
        text = ""
    if section:
        if len(text) > FILE_CAP:
            raise ValueError("patched file is too large to judge")
        return apply_hunks(text, section["lines"])
    if command == "insert" or "insert_line" in edit:
        lines = text.split("\n")
        at = int(edit.get("insert_line") or 0)
        if not 0 <= at <= len(lines):
            raise ValueError("insert_line is outside the file")
        return "\n".join([*lines[:at], str(edit.get("new_str", "")), *lines[at:]])
    edits = [e for e in edit.get("edits") or [] if isinstance(e, dict)]
    if any(old in edit for old, _ in REPLACEMENTS):
        edits.insert(0, edit)
    for e in edits:
        for old_key, new_key in REPLACEMENTS:
            old, new = str(e.get(old_key, "")), str(e.get(new_key, ""))
            if old:
                text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


def log_shape(data, root, error=None):
    """Append the payload's shape (never its values) to DEBUG_LOG under the project root, keeping 20."""
    write_shape_log(os.path.join(root, *DEBUG_LOG.split("/")), data, error)


def named_paths(data) -> list[str]:
    """Every path the payload names, at the top level, in a list of edits or in a patch; never raises."""
    try:
        return [p for p, _ in list_edits(data) if p] or [str(p) for p in [field(data, *PATH_FIELDS)] if p]
    except Exception:  # noqa: BLE001 - the crash policy calls this on a payload that already failed
        value = field(data, *PATH_FIELDS)
        return [str(value)] if value else []


# --- Payload -> Call, Decision -> reply ---------------------------------------------------------------------
def read_call(data: dict) -> Call:
    """A Read, Grep or Glob payload. Grep's `glob` and Glob's `pattern` are the file-name glob."""
    ti = tool_input(data)
    glob = ti.get("pattern") if data.get("tool_name") in ("Glob", "glob") else ti.get("glob")
    return Call(kind="read", root=project_root(data), paths=payload_paths(data), glob=glob)


def edit_calls(data: dict) -> list[Call]:
    """An edit payload as one Call per edited file; an entry without a path carries only text. Nothing is
    read from an edit until the policy checks it, in order (see the Claude adapter)."""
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
    """A Bash payload (Copilot's bash and powershell tools)."""
    return Call(kind="shell", root=project_root(data), command=field(data, "command") or "")


def reply(decision: Decision) -> NoReturn:
    """Print Copilot's answer for a decision and exit."""
    if decision.allowed:
        allow()
    deny(decision.reason)
