"""ToolGateway: the single execution front door for every tool call.

Fast handlers resolve inline (no retained entry); handlers still running
past the soft window keep going as tracked Executions under exec<N> ids.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from contextlib import nullcontext
from typing import TYPE_CHECKING

from thyca.core.protocol import RESULT_CAP_BYTES, ToolCall, ToolResult
from thyca.memories.identity import current_bot_id
from thyca.tools.gateway.execution import (
    PAGE_DEFAULT_LIMIT,
    PROC,
    TASK,
    Detached,
    ExecIds,
    Execution,
    bind_execution,
    cap_reply,
    current_private_span,
    parse_limit,
    parse_offset,
    parse_wait,
    require_id,
    reset_execution,
    unknown_id,
)
from thyca.tools.gateway.policy import Grant, Policy, PolicyDenied
from thyca.tools.memory_tools import current_chat_conversation
from thyca.tools.registry import ToolSpec
from thyca.vault import VaultError, has_handles, resolve_handles, scrub_secrets, tool_target_for

if TYPE_CHECKING:
    from thyca.tools.gateway.background import BackgroundProcs
    from thyca.tools.registry import ToolRegistry
    from thyca.tools.task_store import TaskStore
    from thyca.vault import VaultService

_SOFT_TIMEOUT_S = 60
_SETTLE_GRACE_S = 5.0
_STOP_GRACE_S = 2.0
_RETAIN_CAP = 200


class ToolGateway:
    """Submit every ToolCall here; owns locks, caps, soft-timeout, tracking."""

    def __init__(
        self,
        registry: ToolRegistry,
        tasks: TaskStore,
        background: BackgroundProcs | None = None,
        result_cap: int = RESULT_CAP_BYTES,
        soft_timeout_s: int = _SOFT_TIMEOUT_S,
        policy: Policy | None = None,
        vault: VaultService | None = None,
        spec_override: Callable[[str | None, str], ToolSpec | None] | None = None,
        first_id: int = 1,
    ) -> None:
        self._registry = registry
        self._tasks = tasks
        self._background = background
        self._result_cap = result_cap
        self._soft_timeout_s = soft_timeout_s
        self._policy = policy or Policy()
        self._vault = vault
        self._spec_override = spec_override
        self._ids = ExecIds(first_id)
        self._executions: dict[str, Execution] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._lock_guard = asyncio.Lock()

    @property
    def executions(self) -> dict[str, Execution]:
        """Tracked executions by exec id (read-only view for tests/probes)."""
        return self._executions

    def set_soft_timeout_s(self, value: int) -> None:
        """Refresh the soft window from current config (called at turn start)."""
        self._soft_timeout_s = value

    async def submit(self, call: ToolCall) -> ToolResult:
        try:
            self._policy.check(call)
        except PolicyDenied as exc:
            return _result(call, str(exc) or "denied by policy", is_error=True)
        if call.parse_error is not None:
            return _result(call, str(call.parse_error), is_error=True)
        spec = (
            self._spec_override(current_bot_id(), call.name)
            if self._spec_override is not None
            else None
        )
        if spec is None:
            spec = self._registry.get(call.name)
        if spec is None:
            return _result(call, f"unknown tool: {call.name}", is_error=True)
        invalid = self._registry.validate_args(spec, call.arguments)
        if invalid is not None:
            return _result(call, invalid, is_error=True)
        grant: Grant | None = None
        try:
            grant = await self._policy.approve(call)
        except PolicyDenied as exc:
            return _result(call, str(exc) or "denied by policy", is_error=True)

        key = spec.resource_key(call.arguments) if spec.resource_key is not None else None
        if key is None and not spec.parallel_safe:
            key = f"tool:{spec.name}"

        if key is None:
            return await self._run(spec, call, grant)
        lock = await self._lock_for(key)
        async with lock:
            return await self._run(spec, call, grant)

    async def read(
        self, id: str, wait: object = 0, offset: object = None, limit: object = None
    ) -> ToolResult:
        """Status + output for one tracked execution: delta for procs, paging by lines."""
        wait_s = parse_wait(wait)
        off = parse_offset(offset)
        lim = parse_limit(limit)
        execution = self._lookup(id)
        page = {} if off is None and lim is None else {
            "offset": off or 0, "limit": lim or PAGE_DEFAULT_LIMIT
        }
        if execution.kind == PROC and execution.proc is not None:
            assert self._background is not None
            text = await self._background.read(execution.proc.id, wait_s, **page)
            text = scrub_secrets(text, execution.scrub_map)
            return ToolResult(
                tool_call_id=id, name="tool_read", content=text,
                is_error=execution.error, exec_ref=id,
            )
        assert execution.entry is not None
        result = await self._tasks.read(execution.entry.id, wait_s, **page)
        content = scrub_secrets(result.content, execution.scrub_map)
        return ToolResult(
            tool_call_id=id, name="tool_read", content=content,
            is_error=result.is_error, exec_ref=id,
        )

    async def kill(self, id: str) -> str:
        """Terminate one tracked execution; tracked executions only."""
        execution = self._lookup(id)
        if execution.status != "running":
            return f"{id} already {execution.status}"
        if execution.kind == PROC and execution.proc is not None:
            assert self._background is not None
            await self._background.kill(execution.proc.id)
        else:
            assert execution.entry is not None
            await self._tasks.kill(execution.entry.id)
        execution.finish(error=True)
        return f"killed {id}"

    async def shutdown(self) -> None:
        """Cancel tracked tasks → kill procs → settle. Replaces scattered cleanup."""
        victims = [
            e.entry.task
            for e in list(self._executions.values())
            if e.status == "running" and e.kind == TASK and e.entry is not None
        ]
        for task in victims:
            task.cancel()
        if self._background is not None:
            await self._background.kill_all()
        if victims:
            await asyncio.wait(victims, timeout=_SETTLE_GRACE_S)
        self._executions.clear()

    def _prepare_args(self, spec: ToolSpec, call: ToolCall) -> tuple[dict, dict[str, str]]:
        if not spec.resolve_key_handles or not has_handles(call.arguments):
            return dict(call.arguments), {}
        if self._vault is None:
            raise VaultError("key handles require an active vault")
        actor = current_bot_id() or "thyca"
        target = tool_target_for(call.name)

        def _resolve(owner: str | None, key_id: str) -> str:
            assert self._vault is not None
            return self._vault.resolve_bot_key(
                actor, owner_bot_id=owner, key_id=key_id, target=target
            )

        resolved, secret_map = resolve_handles(call.arguments, resolver=_resolve)
        return resolved, secret_map

    async def _run(
        self, spec: ToolSpec, call: ToolCall, grant: Grant | None = None
    ) -> ToolResult:
        guard = grant() if grant is not None else nullcontext()
        with guard:
            try:
                resolved_args, secret_map = self._prepare_args(spec, call)
            except VaultError as exc:
                return _result(call, f"{exc.code}: {exc}", is_error=True)
            execution = Execution(
                self._ids.next(), spec.name, TASK,
                owner=current_bot_id(), conversation_id=current_chat_conversation(),
                private_span=current_private_span(),
            )
            execution.scrub_map = secret_map
            self._executions[execution.id] = execution
            try:
                return await self._track(spec, call, execution, resolved_args)
            except asyncio.CancelledError:
                self._drop(execution)
                raise
            except Exception as exc:
                self._drop(execution)
                return _result(call, scrub_secrets(str(exc), secret_map), is_error=True)

    async def _track(
        self,
        spec: ToolSpec,
        call: ToolCall,
        execution: Execution,
        resolved_args: dict,
    ) -> ToolResult:
        """Run the handler with a soft timeout: past it, the handler keeps
        running as a tracked execution and a synthetic result goes back now.
        The call's resource lock (if any) is released as soon as this returns,
        so same-key calls may overlap the tail of a tracked execution.
        A handler without a soft timeout is stopped together with its caller."""
        token = bind_execution(execution)
        try:
            task = asyncio.create_task(spec.handler(resolved_args))
            entry = self._tasks.track(task, id=execution.id)
            execution.entry = entry
            if spec.soft_timeout:
                try:
                    await asyncio.wait_for(entry.done.wait(), self._soft_timeout_s)
                except TimeoutError:
                    if task.done():
                        if not task.cancelled() and task.exception() is not None:
                            raise task.exception() from None
                        if not task.cancelled():
                            raw = task.result()
                            if isinstance(raw, Detached):
                                return self._retain_detached(call, execution, raw)
                            return self._settle_inline(call, execution, raw)
                    execution.exposed = True
                    entry.exposed = True
                    self._evict_settled()
                    task.add_done_callback(lambda t, e=execution: self._settle_task(e, t))
                    return ToolResult(
                        tool_call_id=call.id,
                        name=call.name,
                        content=(
                            f"still running: {execution.id}\n"
                            f"{call.name} is still executing; poll the result with "
                            "tool_read. It keeps running even if this turn is cancelled."
                        ),
                        is_error=False,
                        exec_ref=execution.id,
                    )
            else:
                try:
                    await entry.done.wait()
                except asyncio.CancelledError:
                    task.cancel()
                    await asyncio.wait({task}, timeout=_STOP_GRACE_S)
                    raise
            raw = task.result()
            if isinstance(raw, Detached):
                return self._retain_detached(call, execution, raw)
            return self._settle_inline(call, execution, raw)
        finally:
            reset_execution(token)

    def _retain_detached(
        self, call: ToolCall, execution: Execution, raw: Detached
    ) -> ToolResult:
        self._tasks.untrack(execution.id)
        execution.entry = None
        execution.attach_proc(raw.entry)
        execution.exposed = True
        self._evict_settled()
        if raw.entry.task is not None:
            raw.entry.task.add_done_callback(lambda t, e=execution: self._settle_proc(e))
        msg = scrub_secrets(raw.message, execution.scrub_map)
        return _result(call, self._cap(msg, execution.id), is_error=False, exec_ref=execution.id)

    def _settle_inline(
        self, call: ToolCall, execution: Execution, raw: object
    ) -> ToolResult:
        """Result of a handler that finished inside the soft window. A clipped
        one keeps its full text under its exec id; any other is dropped."""
        if isinstance(raw, ToolResult):
            content = scrub_secrets(raw.content, execution.scrub_map)
            is_error = raw.is_error
            if raw.exec_ref is not None:
                self._drop(execution)
                exec_ref = raw.exec_ref if raw.exec_ref in self._executions else None
                return _result(call, content, is_error=is_error, exec_ref=exec_ref)
        elif isinstance(raw, str):
            content = scrub_secrets(raw, execution.scrub_map)
            is_error = False
        else:
            self._drop(execution)
            return _result(call, "handler must return str or ToolResult", is_error=True)
        if len(content.encode("utf-8")) <= self._result_cap:
            self._drop(execution)
            return _result(call, content, is_error=is_error)
        self._retain_clipped(execution, content, is_error=is_error)
        return _result(
            call, self._cap(content, execution.id),
            is_error=is_error, exec_ref=execution.id,
        )

    def _retain_clipped(
        self, execution: Execution, content: str, *, is_error: bool
    ) -> None:
        """SECURITY: ``content`` must already be scrubbed; it is stored as is."""
        if execution.proc is not None and self._background is not None:
            self._background.drop(execution.proc.id)
            execution.proc = None
        execution.kind = TASK
        execution.entry = self._tasks.keep(execution.id, content, is_error=is_error)
        execution.exposed = True
        execution.scrub_map = {}
        execution.finish(error=is_error)
        self._evict_settled()

    def _settle_task(self, execution: Execution, task: asyncio.Task) -> None:
        entry = execution.entry
        error = task.cancelled() or (entry is not None and entry.is_error)
        execution.finish(error=error)

    def _settle_proc(self, execution: Execution) -> None:
        entry = execution.proc
        execution.finish(error=entry is not None and entry.killed)

    def _evict_settled(self) -> None:
        """Drop oldest settled executions past the cap, with engine state."""
        overflow = len(self._executions) - _RETAIN_CAP
        if overflow <= 0:
            return
        settled = [e for e in self._executions.values() if e.status != "running"]
        settled.sort(key=lambda e: (e.finished or e.started, e.id))
        for victim in settled[:overflow]:
            self._drop(victim)

    def _drop(self, execution: Execution) -> None:
        self._executions.pop(execution.id, None)
        self._tasks.untrack(execution.id)
        if execution.proc is not None and self._background is not None:
            execution.proc.kill()
            self._background.drop(execution.proc.id)

    def _lookup(self, id: str) -> Execution:
        # SECURITY: a child bot reads or kills only its own executions of this conversation and private span.
        execution = self._executions.get(id)
        caller = current_bot_id()
        if caller is not None and caller != "thyca":
            here = (caller, current_chat_conversation(), current_private_span())
            own = sorted(
                eid
                for eid, item in self._executions.items()
                if (item.owner, item.conversation_id, item.private_span) == here
            )
            if id not in own:
                raise unknown_id("execution", id, own)
            return execution
        if execution is None:
            raise unknown_id("execution", id, sorted(self._executions))
        return execution

    async def _lock_for(self, key: str) -> asyncio.Lock:
        async with self._lock_guard:
            lock = self._locks.get(key)
            if lock is not None:
                self._locks[key] = self._locks.pop(key)
                return lock
            self._evict_locks()
            lock = asyncio.Lock()
            self._locks[key] = lock
            return lock

    def _evict_locks(self) -> None:
        """Drop oldest unlocked keys past the cap (LRU). A held lock is never
        evicted: recreating it mid-hold would run two same-key calls
        concurrently and break mutual exclusion. Residual: a lock fetched
        but not yet acquired can be evicted under 200+ key churn (accepted:
        theoretical, needs adversarial interleave)."""
        overflow = len(self._locks) - _RETAIN_CAP + 1
        if overflow <= 0:
            return
        for key in list(self._locks):
            if overflow <= 0:
                break
            if self._locks[key].locked():
                continue
            del self._locks[key]
            overflow -= 1

    def _cap(self, content: str, eid: str) -> str:
        more = f'read more: tool_read id="{eid}" offset/limit'
        return cap_reply(content, self._result_cap, more=more)


def _result(
    call: ToolCall, content: str, *, is_error: bool, exec_ref: str | None = None
) -> ToolResult:
    return ToolResult(
        tool_call_id=call.id,
        name=call.name,
        content=content,
        is_error=is_error,
        exec_ref=exec_ref,
    )


def tool_read_spec(gateway: ToolGateway | None) -> ToolSpec:
    """The one poll tool: progress/logs for any tracked exec id."""

    async def handler(args: dict) -> ToolResult:
        if gateway is None:
            raise ValueError("no gateway in this context")
        eid = require_id(args)
        return await gateway.read(eid, args.get("wait"), args.get("offset"), args.get("limit"))

    return ToolSpec(
        name="tool_read",
        description=(
            "Read the status and output of a tracked tool execution (id exec<N>): "
            "a tool call that moved to background after the soft timeout "
            "('still running: exec<N>') or a bash process started with "
            "background:true ('started: exec<N>'). Each read returns only new "
            "output since the last check; offset/limit page the retained output "
            "by lines. Positional paging never moves the temporal delta cursor: "
            "a later plain read may repeat already-paged bytes. A result that was "
            "clipped for length is kept under the exec id in its marker. "
            "wait: seconds to wait "
            "for completion before replying (0..60, default 0)."
        ),
        parameters={
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "wait": {"type": "integer"},
                "offset": {"type": "integer"},
                "limit": {"type": "integer"},
            },
            "required": ["id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=True,
        soft_timeout=False,
    )


def tool_kill_spec(gateway: ToolGateway | None) -> ToolSpec:
    async def handler(args: dict) -> str:
        if gateway is None:
            raise ValueError("no gateway in this context")
        return await gateway.kill(require_id(args))

    return ToolSpec(
        name="tool_kill",
        description=(
            "Terminate one tracked execution (id exec<N>) that is still running: "
            "kills its process group (bash) or cancels its task. Tracked "
            "executions only; finished ids report their status."
        ),
        parameters={
            "type": "object",
            "properties": {
                "id": {"type": "string"},
            },
            "required": ["id"],
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=True,
    )
