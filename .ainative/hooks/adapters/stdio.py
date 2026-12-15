"""Shared by every adapter: read a hook payload from stdin, and log its shape (never its values)."""

import json
import os
import sys
from typing import Any

# How the last payload was read (byte count, encoding, parse error) - for diagnostics, never contents.
INPUT_INFO: dict[str, Any] = {}


def decode_payload(raw: bytes) -> tuple[str, str]:
    """(text, encoding) for stdin bytes that may carry a UTF-8 BOM or be UTF-16 (seen on Windows)."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16"), "utf-16"
    if len(raw) >= 2 and raw[1:2] == b"\x00":
        return raw.decode("utf-16-le"), "utf-16-le"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="replace"), "utf-8-sig"
    return raw.decode("utf-8", errors="replace"), "utf-8"


def read_input() -> dict:
    """Parse the hook payload from stdin; never crash on empty or bad input, but record why it failed in
    INPUT_INFO (stdin_bytes, encoding, parse_error) so the failure can be written to DEBUG_LOG."""
    INPUT_INFO.clear()
    try:
        raw = sys.stdin.buffer.read()
    except (OSError, ValueError) as e:
        INPUT_INFO.update(stdin_bytes=None, parse_error=f"cannot read stdin: {e}")
        return {}
    INPUT_INFO["stdin_bytes"] = len(raw)
    try:
        text, INPUT_INFO["encoding"] = decode_payload(raw)
    except UnicodeDecodeError as e:
        INPUT_INFO["parse_error"] = f"cannot decode: {e.reason} at byte {e.start}"
        return {}
    if not text.strip():
        INPUT_INFO["parse_error"] = "empty payload"
        return {}
    try:
        data = json.loads(text)
    except ValueError as e:
        INPUT_INFO["parse_error"] = f"invalid JSON: {e.msg} at char {e.pos}"
        return {}
    if not isinstance(data, dict):
        INPUT_INFO["parse_error"] = f"payload is a JSON {type(data).__name__}, not an object"
        return {}
    return data


def shape(value, depth=0):
    """The structure of a payload without its contents: key names, types and string lengths only."""
    if isinstance(value, dict):
        return {k: shape(v, depth + 1) for k, v in value.items()} if depth < 3 else "dict"
    if isinstance(value, list):
        return (
            [shape(value[0], depth + 1), f"len={len(value)}"]
            if value and depth < 3
            else f"list len={len(value)}"
        )
    if isinstance(value, str):
        return f"str len={len(value)}"
    return type(value).__name__


def write_shape_log(path: str, data: dict, error: str | None = None) -> None:
    """Append data's shape (never its values) to the log at path, keeping the last 20 entries."""
    entry = json.dumps(
        {
            "tool_name": data.get("tool_name"),
            "hook_event_name": data.get("hook_event_name"),
            "shape": shape(data),
            **INPUT_INFO,
            **({"error": error} if error else {}),
        },
        sort_keys=True,
    )
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()[-19:]
    except (OSError, ValueError):  # ValueError: a path the OS cannot name (a NUL in it)
        lines = []
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines + [entry]) + "\n")
    except (OSError, ValueError) as e:
        print(f"guard_files: could not write {path}: {e}", file=sys.stderr)
