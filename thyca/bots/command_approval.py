"""In-memory approval requests for ``bash`` and command-level changes (C1-C8).

Cards live only in memory. Answers arrive on HTTP threads: under the registry
lock one answer claims the request, any "always" rule is saved while other
answers and the timeout are blocked out, and then the bot's future is resolved
on its asyncio loop.
"""
from __future__ import annotations

import asyncio
import threading
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from thyca.bots.command_rules import CommandRulesError, add_command_rule, remove_command_rule

if TYPE_CHECKING:
    from thyca.bots.card import BotCard

APPROVAL_TIMEOUT_S = 600

COMMAND_LEVEL_ORDER = {"deny": 0, "ask": 1, "allow": 2}

BASH_APPROVAL_NOTE = (
    "Commands need the user's approval before they run, unless already allowed. "
    "Keep each command clear and avoid needless ones. In scheduled runs, commands "
    "that are not already allowed are refused."
)

DENIED_MESSAGE = (
    "not run: the user denied this command. Do not retry it or work around it; "
    "ask the user what they prefer."
)
DENIED_CHANGE_MESSAGE = (
    "not run: the user denied this change. Do not retry it or work around it; "
    "ask the user what they prefer."
)
EXPIRED_MESSAGE = "not run: no answer to the approval request."
CANNOT_ASK_MESSAGE = (
    "not run: this command needs approval and nobody can approve it here. Report it to the user."
)
CANNOT_ASK_CHANGE_MESSAGE = (
    "not run: this change needs approval and nobody can approve it here. Report it to the user."
)
UNREADABLE_MESSAGE = (
    "not run: the command has a character that cannot be shown to the user. Write it without it."
)
CARD_CHANGED_MESSAGE = (
    "not run: the bot's card changed while the question was open. Ask again."
)

DECISION_TO_OUTCOME = {"once": "once", "always": "always", "deny": "denied"}


class CommandRefused(RuntimeError):
    """A card write would raise the command level further than the user agreed to."""


def raises_command_level(from_level: str, to_level: str, *, new_bot: bool) -> bool:
    """Whether a change needs the user's yes; a new bot may always start at ``ask``."""
    base = "ask" if new_bot else from_level
    return COMMAND_LEVEL_ORDER[to_level] > COMMAND_LEVEL_ORDER[base]


@dataclass(frozen=True)
class CommandGrant:
    """What the user agreed to for one call, checked again when the card is written."""

    agreed: tuple[str, str] | None = None

    @contextmanager
    def __call__(self) -> Iterator[None]:
        from thyca.bots.context import bind_command_grant, reset_command_grant  # noqa: PLC0415 -- reason: local import avoids cycle

        token = bind_command_grant(self)
        try:
            yield
        finally:
            reset_command_grant(token)

    def check_write(self, before: BotCard | None, after: BotCard) -> None:
        from_level = command_level_of(before) if before is not None else "deny"
        to_level = command_level_of(after)
        if (
            raises_command_level(from_level, to_level, new_bot=before is None)
            and (from_level, to_level) != self.agreed
        ):
            raise CommandRefused(CARD_CHANGED_MESSAGE)


class ApprovalError(RuntimeError):
    """Base class for approval HTTP errors."""


class ApprovalNotFound(ApprovalError):
    """No open request with that id for that bot."""


class ApprovalInvalid(ApprovalError):
    """Bad decision or decision not in the request's choices."""


class ApprovalSaveFailed(ApprovalError):
    """An "always" rule could not be saved; nothing runs and card stays open."""


@dataclass(frozen=True)
class ApprovalRequested:
    TYPE: ClassVar[str] = "approval.requested"
    request_id: str
    bot_id: str
    kind: str
    choices: tuple[str, ...]
    command: str | None = None
    cwd: str | None = None
    tool: str | None = None
    target_bot_id: str | None = None
    from_level: str | None = None
    to_level: str | None = None

    @property
    def type(self) -> str:
        return self.TYPE

    def to_dict(self) -> dict:
        out: dict[str, Any] = {
            "type": self.TYPE,
            "request_id": self.request_id,
            "bot_id": self.bot_id,
            "kind": self.kind,
        }
        if self.kind == "command":
            out["command"] = self.command
            out["cwd"] = self.cwd
        else:
            out["tool"] = self.tool
            out["target_bot_id"] = self.target_bot_id
            out["from_level"] = self.from_level
            out["to_level"] = self.to_level
        out["choices"] = list(self.choices)
        return out


@dataclass(frozen=True)
class ApprovalClosed:
    outcome: str
    request_id: str
    bot_id: str
    TYPE: ClassVar[str] = "approval.closed"

    @property
    def type(self) -> str:
        return self.TYPE

    def to_dict(self) -> dict:
        return {
            "type": self.TYPE,
            "request_id": self.request_id,
            "bot_id": self.bot_id,
            "outcome": self.outcome,
        }


def command_level_of(card: BotCard) -> str:
    """Real command level of a card: ``deny`` when bash is denied/hidden/absent."""
    if card.bash == "deny" or "bash" in card.hidden_tools:
        return "deny"
    has_bash = (not card.tools or "bash" in card.tools) if card.system else "bash" in card.tools
    return card.bash if has_bash else "deny"


@dataclass
class _Pending:
    event: ApprovalRequested
    event_sink: Any
    root: Path
    status_tracker: Any
    span_id: str
    loop: asyncio.AbstractEventLoop
    future: asyncio.Future
    deadline: float
    timer: asyncio.TimerHandle | None = None
    claimed: bool = False


class CommandApprovals:
    """Thread-safe registry of open approval cards and their loop futures.

    INVARIANT: whoever takes a request out of ``_requests`` finishes it, so
    every request has exactly one outcome.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[str, _Pending] = {}

    async def ask(
        self,
        event: ApprovalRequested,
        *,
        event_sink: Any,
        root: Path,
        status_tracker: Any,
        span_id: str,
    ) -> str:
        loop = asyncio.get_running_loop()
        req = _Pending(
            event=event,
            event_sink=event_sink,
            root=root,
            status_tracker=status_tracker,
            span_id=span_id,
            loop=loop,
            future=loop.create_future(),
            deadline=loop.time() + APPROVAL_TIMEOUT_S,
        )
        with self._lock:
            self._requests[event.request_id] = req
        status_tracker.note_approval_opened(event.bot_id, span_id)
        req.timer = loop.call_at(req.deadline, self._expire, req)
        try:
            if not _emit(event_sink, event):
                self._cancel(req)
            return await req.future
        except asyncio.CancelledError:
            self._cancel(req)
            raise

    def answer(self, bot_id: str, request_id: str, decision: str) -> str:
        if decision not in DECISION_TO_OUTCOME:
            raise ApprovalInvalid("decision must be once, always, or deny")
        with self._lock:
            req = self._requests.get(request_id)
            if req is None or req.event.bot_id != bot_id or req.claimed:
                raise ApprovalNotFound("approval request not found")
            if decision not in req.event.choices:
                raise ApprovalInvalid("decision is not a choice of this request")
            req.claimed = True
        rule = (req.root, bot_id, req.event.command or "", req.event.cwd or "")
        added = False
        if decision == "always":
            try:
                added = add_command_rule(*rule)
            except Exception as exc:
                self._reopen(req)
                raise ApprovalSaveFailed("could not save always rule") from exc
        if not self._take(req):
            if added:
                with suppress(LookupError, CommandRulesError):
                    remove_command_rule(*rule)
            raise ApprovalNotFound("approval request not found")
        outcome = DECISION_TO_OUTCOME[decision]
        self._finish_from_thread(req, outcome)
        return outcome

    def cancel_all(self) -> None:
        with self._lock:
            open_requests = list(self._requests.values())
            self._requests.clear()
        for req in open_requests:
            self._finish_from_thread(req, "cancelled")

    def _take(self, req: _Pending) -> bool:
        with self._lock:
            return self._requests.pop(req.event.request_id, None) is not None

    def _reopen(self, req: _Pending) -> None:
        with self._lock:
            req.claimed = False
        if req.loop.time() >= req.deadline:
            with suppress(RuntimeError):
                req.loop.call_soon_threadsafe(self._expire, req)

    def _expire(self, req: _Pending) -> None:
        with self._lock:
            if req.claimed or self._requests.pop(req.event.request_id, None) is None:
                return
        self._finish(req, "expired")

    def _cancel(self, req: _Pending) -> None:
        if self._take(req):
            self._finish(req, "cancelled")

    def _finish_from_thread(self, req: _Pending, outcome: str) -> None:
        with suppress(RuntimeError):
            req.loop.call_soon_threadsafe(self._finish, req, outcome)

    def _finish(self, req: _Pending, outcome: str) -> None:
        if req.timer is not None:
            req.timer.cancel()
        req.status_tracker.note_approval_closed(req.event.bot_id, req.span_id)
        _emit(req.event_sink, ApprovalClosed(
            outcome=outcome, request_id=req.event.request_id, bot_id=req.event.bot_id,
        ))
        if not req.future.done():
            req.future.set_result(outcome)


def _emit(sink: Any, event: Any) -> bool:
    try:
        sink(event)
    except Exception:
        return False
    return True
