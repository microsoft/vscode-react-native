"""What a guard check needs from any tool (Call) and what it answers (Decision). Pure: no I/O."""

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Call:
    """One tool call as the policy sees it, whatever tool sent it.

    kind: "read", "write" or "shell". paths: the files read or edited (a write Call names at most one).
    command: the shell command. written_text: all text an edit writes, or written_text_fn to compute it when
    the edit is checked (text(), so a malformed later edit cannot crash before an earlier one is judged).
    edited_text_fn: the file as it would read after the edit (called only when needed: it may read the file).
    glob: a search's file-name glob. agent_type: the calling subagent's type without its namespace, or None.
    root: the project root.
    """

    kind: str
    root: str
    paths: list[str] = field(default_factory=list)
    command: str = ""
    written_text: str = ""
    written_text_fn: Callable[[], str] | None = None
    edited_text_fn: Callable[[], str] = str
    glob: object = None
    agent_type: str | None = None

    def text(self) -> str:
        """All text the edit writes."""
        return self.written_text_fn() if self.written_text_fn else self.written_text


@dataclass(frozen=True)
class Decision:
    """Allowed, or refused with a reason the adapter shows to the agent and the user."""

    allowed: bool
    reason: str | None = None


class PayloadTooLarge(ValueError):
    """The payload holds more than an adapter will walk. The entry points always deny it: what was not walked
    was not checked, so the crash policy (which allows ordinary paths) must not apply."""


ALLOW = Decision(True)


def denied(reason: str) -> Decision:
    return Decision(False, reason)
