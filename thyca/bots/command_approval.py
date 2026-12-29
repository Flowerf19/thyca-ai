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

from thyca.bots.command_rules import add_command_rule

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
CARD_CHANGED_MESSAGE = (
    "not run: the bot's card changed while the question was open. Ask again."
)

DECISION_TO_OUTCOME = {"once": "once", "always": "always", "deny": "denied"}
DECISIONS = frozenset(DECISION_TO_OUTCOME)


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
    request_id: str
    bot_id: str
    choices: tuple[str, ...]
    event_sink: Any
    root: Path | None
    command: str | None
    cwd: str | None
    loop: asyncio.AbstractEventLoop
    future: asyncio.Future
    claimed: bool = False
    timer: asyncio.TimerHandle | None = None
    deadline: float = 0.0
    span_id: str | None = None
    status_tracker: Any = None


class CommandApprovals:
    """Thread-safe registry of open approval cards and their loop futures."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[str, _Pending] = {}

    async def ask(
        self,
        *,
        bot_id: str,
        event: ApprovalRequested,
        event_sink: Any,
        root: Path | None = None,
        command: str | None = None,
        cwd: str | None = None,
        status_tracker: Any = None,
        span_id: str | None = None,
    ) -> str:
        loop = asyncio.get_running_loop()
        req = _Pending(
            request_id=event.request_id,
            bot_id=bot_id,
            choices=event.choices,
            event_sink=event_sink,
            root=root,
            command=command,
            cwd=cwd,
            loop=loop,
            future=loop.create_future(),
            span_id=span_id,
            status_tracker=status_tracker,
        )
        with self._lock:
            self._requests[event.request_id] = req
        if status_tracker is not None and span_id is not None:
            status_tracker.note_approval_opened(bot_id, span_id)
        req.deadline = loop.time() + APPROVAL_TIMEOUT_S
        req.timer = loop.call_later(APPROVAL_TIMEOUT_S, self._on_timeout, req)
        try:
            if not _emit(event_sink, event):
                self._close_on_loop(req, "cancelled")
                return "unavailable"
            return await req.future
        except asyncio.CancelledError:
            self._close_on_loop(req, "cancelled")
            raise

    def answer(self, bot_id: str, request_id: str, decision: object) -> str:
        if not isinstance(decision, str) or decision not in DECISIONS:
            raise ApprovalInvalid("decision must be once, always, or deny")
        if not isinstance(request_id, str) or not request_id:
            raise ApprovalNotFound("approval request not found")
        with self._lock:
            req = self._requests.get(request_id)
            if req is None or req.bot_id != bot_id or req.claimed:
                raise ApprovalNotFound("approval request not found")
            if decision not in req.choices:
                raise ApprovalInvalid("decision is not a choice of this request")
            req.claimed = True

        if decision == "always":
            try:
                add_command_rule(Path(req.root), bot_id, req.command or "", req.cwd or "")
            except Exception as exc:
                expire_now = False
                with self._lock:
                    if self._requests.get(request_id) is req:
                        req.claimed = False
                        expire_now = req.loop.time() >= req.deadline
                if expire_now:
                    with suppress(RuntimeError):
                        req.loop.call_soon_threadsafe(self._on_timeout, req)
                raise ApprovalSaveFailed("could not save always rule") from exc

        outcome = DECISION_TO_OUTCOME[decision]
        with self._lock:
            self._requests.pop(request_id, None)
        self._deliver(req, outcome)
        return outcome

    def cancel_for_span(self, span_id: str) -> None:
        for req in self._take_requests(lambda r: r.span_id == span_id):
            self._deliver(req, "cancelled")

    def cancel_all(self) -> None:
        for req in self._take_requests(lambda _r: True):
            self._deliver(req, "cancelled")

    def _take_requests(self, match) -> list[_Pending]:
        taken: list[_Pending] = []
        with self._lock:
            for rid, req in list(self._requests.items()):
                if not req.claimed and match(req):
                    req.claimed = True
                    del self._requests[rid]
                    taken.append(req)
        return taken

    def _on_timeout(self, req: _Pending) -> None:
        with self._lock:
            if self._requests.get(req.request_id) is not req:
                return
            if req.claimed:
                return
            req.claimed = True
            del self._requests[req.request_id]
        self._finish_on_loop(req, "expired")

    def _deliver(self, req: _Pending, outcome: str) -> None:
        with suppress(RuntimeError):
            req.loop.call_soon_threadsafe(self._finish_on_loop, req, outcome)

    def _finish_on_loop(self, req: _Pending, outcome: str) -> None:
        if req.timer is not None:
            req.timer.cancel()
        if req.status_tracker is not None and req.span_id is not None:
            req.status_tracker.note_approval_closed(req.bot_id, req.span_id)
        _emit(req.event_sink, ApprovalClosed(
            outcome=outcome, request_id=req.request_id, bot_id=req.bot_id,
        ))
        if not req.future.done():
            req.future.set_result(outcome)

    def _close_on_loop(self, req: _Pending, outcome: str) -> bool:
        with self._lock:
            req.claimed = True
            popped = self._requests.pop(req.request_id, None)
        if popped is None:
            return False
        self._finish_on_loop(req, outcome)
        return True


def _emit(sink: Any, event: Any) -> bool:
    if sink is None:
        return False
    try:
        sink(event)
    except Exception:
        return False
    return True
