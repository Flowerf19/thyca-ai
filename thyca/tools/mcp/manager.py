from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

from mcp.types import Tool

from thyca.configs import McpServerCfg
from thyca.core.protocol import ToolResult
from thyca.memories.identity import current_bot_id
from thyca.tools.mcp.catalog import (
    StartupDiagnostic,
    format_mcp_status,
    join_text_blocks,
    model_name,
    summarize_error,
    tool_error,
    tool_names,
    validate_tools,
)
from thyca.tools.mcp.process import MCPProcess, ProcessFactory, default_process
from thyca.tools.registry import ToolSpec
from thyca.vault import VaultError, has_handles, resolve_handles, scrub_secrets

if TYPE_CHECKING:
    from thyca.vault import VaultService

_ServerStatus = Literal["connecting", "live", "failed"]


@dataclass
class ServerEntry:
    cfg: McpServerCfg
    status: _ServerStatus = "connecting"
    last_tools: list[Tool] | None = None
    error: str | None = None
    proc: MCPProcess | None = None
    task: asyncio.Task[None] | None = None
    tool_diags: list[StartupDiagnostic] = field(default_factory=list)
    settled: bool = True
    owner_bot_id: str | None = None
    raw_cfg: McpServerCfg | None = None
    uses_vault: bool = False
    waiting_reason: str | None = None
    scrub_map: dict[str, str] = field(default_factory=dict)


def freeze_cfg(cfg: McpServerCfg) -> McpServerCfg:
    return McpServerCfg(cfg.command, list(cfg.args), dict(cfg.env))


class MCPManager:
    def __init__(self, process_factory: ProcessFactory | None = None) -> None:
        self._factory = process_factory or default_process
        self._entries: dict[str, ServerEntry] = {}
        self._bot_entries: dict[tuple[str, str], ServerEntry] = {}
        self._bot_op_lock: asyncio.Lock | None = None
        self._bot_op_loop: asyncio.AbstractEventLoop | None = None

    def _get_bot_op_lock(self) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        if self._bot_op_lock is None or self._bot_op_loop is not loop:
            self._bot_op_lock = asyncio.Lock()
            self._bot_op_loop = loop
        return self._bot_op_lock

    @property
    def _live(self) -> list[tuple[MCPProcess, list[Tool]]]:
        """Live processes for tests and legacy callers."""
        return [
            (entry.proc, list(entry.last_tools or []))
            for entry in self._entries.values()
            if entry.status == "live" and entry.proc is not None
        ]

    @property
    def _configs(self) -> dict[str, McpServerCfg]:
        return {name: entry.cfg for name, entry in self._entries.items()}

    @property
    def _failed(self) -> dict[str, str]:
        return self.failed_servers()

    def _entry_for_call(self, server: str) -> tuple[ServerEntry | None, bool]:
        """Resolve the owning entry for ``server`` given ``current_bot_id()``.

        Returns ``(entry, foreign_denied)``. Per-bot entries win for their owner;
        global entries serve everyone else; servers owned strictly by other bots
        fail closed.
        """
        caller = current_bot_id()
        if caller is not None:
            owned = self._bot_entries.get((caller, server))
            if owned is not None:
                return owned, False
        global_entry = self._entries.get(server)
        if global_entry is not None:
            return global_entry, False
        if any(srv == server for _owner, srv in self._bot_entries):
            return None, True
        return None, False

    def _binding_handler(self, server: str, tool_name: str):
        async def handler(args: dict) -> ToolResult:
            entry, foreign_denied = self._entry_for_call(server)
            if foreign_denied:
                return ToolResult(
                    tool_call_id="mcp",
                    name=tool_name,
                    content=f"denied: MCP server {server!r} belongs to another bot",
                    is_error=True,
                )
            if entry is not None and entry.status == "connecting" and entry.task is not None:
                try:
                    await entry.task
                except Exception:
                    pass
                entry, foreign_denied = self._entry_for_call(server)
                if foreign_denied:
                    return ToolResult(
                        tool_call_id="mcp",
                        name=tool_name,
                        content=f"denied: MCP server {server!r} belongs to another bot",
                        is_error=True,
                    )
            if entry is None or entry.status != "live" or entry.proc is None:
                reason = (
                    entry.error
                    if entry is not None and entry.error
                    else "startup failed"
                )
                return ToolResult(
                    tool_call_id="mcp",
                    name=tool_name,
                    content=f"MCP server {server!r} unavailable: {reason}",
                    is_error=True,
                )
            try:
                result = await entry.proc.call(tool_name, args)
            except Exception as exc:
                msg = summarize_error(exc)
                if entry.scrub_map:
                    msg = scrub_secrets(msg, entry.scrub_map)
                return ToolResult(
                    tool_call_id="mcp",
                    name=tool_name,
                    content=f"MCP tool {tool_name} failed: {msg}",
                    is_error=True,
                )
            content = join_text_blocks(list(result.content or []))
            if entry.scrub_map:
                content = scrub_secrets(content, entry.scrub_map)
            return ToolResult(
                tool_call_id="mcp",
                name=tool_name,
                content=content,
                is_error=bool(result.isError),
            )

        return handler

    def _spec_for(self, server: str, tool: Tool) -> ToolSpec | None:
        if tool_error(server, tool) is not None:
            return None

        def _resource_key(_args: dict, name: str = server) -> str:
            caller = current_bot_id()
            if caller is not None and (caller, name) in self._bot_entries:
                return f"mcp:{caller}:{name}"
            return f"mcp:{name}"

        return ToolSpec(
            name=model_name(server, tool.name),
            description=tool.description or tool.name,
            parameters=tool.inputSchema,
            handler=self._binding_handler(server, tool.name),
            parallel_safe=False,
            resource_key=_resource_key,
        )

    def _canonical_tools(
        self, seen: set[str]
    ) -> Iterator[tuple[str, Tool, ToolSpec | None, str | None]]:
        """Yield ``(server, tool, spec, error)`` across global and per-bot servers."""
        for server, entry in self._entries.items():
            tools = entry.last_tools
            if not tools:
                continue
            for tool in tools:
                error = tool_error(server, tool, seen)
                if error is not None:
                    yield server, tool, None, error
                    continue
                spec = self._spec_for(server, tool)
                assert spec is not None
                seen.add(spec.name)
                yield server, tool, spec, None
        for (_owner, server), entry in self._bot_entries.items():
            tools = entry.last_tools
            if not tools:
                continue
            for tool in tools:
                if tool_error(server, tool) is not None:
                    continue
                mname = model_name(server, tool.name)
                if mname in seen:
                    continue
                spec = self._spec_for(server, tool)
                if spec is None:
                    continue
                seen.add(spec.name)
                yield server, tool, spec, None

    async def _aclose_proc(self, proc: MCPProcess | None) -> None:
        if proc is None:
            return
        try:
            await proc.aclose()
        except Exception:
            pass

    async def _cancel_task(self, task: asyncio.Task[None] | None) -> None:
        if task is None or task.done():
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            current = asyncio.current_task()
            if current is not None and current.cancelling():
                raise
        except Exception:
            pass

    async def _connect(self, name: str, entry: ServerEntry) -> None:
        proc = self._factory(name, entry.cfg)
        try:
            tools = await proc.start()
        except Exception as exc:
            await self._aclose_proc(proc)
            if self._entries.get(name) is not entry:
                return
            entry.proc = None
            entry.status = "failed"
            entry.error = summarize_error(exc)
            entry.tool_diags = []
            return
        if self._entries.get(name) is not entry:
            await self._aclose_proc(proc)
            return
        entry.proc = proc
        entry.last_tools = list(tools)
        entry.status = "live"
        entry.error = None
        seen: set[str] = set()
        for other, other_entry in self._entries.items():
            if other == name or not other_entry.last_tools:
                continue
            for tool in other_entry.last_tools:
                if tool_error(other, tool, seen) is None:
                    seen.add(model_name(other, tool.name))
        entry.tool_diags = validate_tools(name, tools, seen)

    async def _connect_bot(self, key: tuple[str, str], entry: ServerEntry) -> None:
        bot_id, server = key
        proc = self._factory(f"{bot_id}:{server}", entry.cfg)
        try:
            tools = await proc.start()
        except Exception as exc:
            await self._aclose_proc(proc)
            if self._bot_entries.get(key) is not entry:
                return
            err_text = summarize_error(exc)
            if entry.scrub_map:
                err_text = scrub_secrets(err_text, entry.scrub_map)
            entry.proc = None
            entry.status = "failed"
            entry.error = err_text
            entry.tool_diags = []
            return
        if self._bot_entries.get(key) is not entry or entry.waiting_reason is not None:
            await self._aclose_proc(proc)
            return
        entry.proc = proc
        entry.last_tools = list(tools)
        entry.status = "live"
        entry.error = None
        entry.waiting_reason = None
        entry.tool_diags = validate_tools(server, tools, set())

    def _start_connect(self, name: str, entry: ServerEntry) -> None:
        entry.status = "connecting"
        entry.error = None
        entry.settled = False
        entry.tool_diags = []
        entry.task = asyncio.create_task(
            self._connect(name, entry), name=f"mcp-connect:{name}"
        )

    def _start_connect_bot(self, key: tuple[str, str], entry: ServerEntry) -> None:
        bot_id, server = key
        entry.status = "connecting"
        entry.error = None
        entry.waiting_reason = None
        entry.settled = False
        entry.tool_diags = []
        entry.task = asyncio.create_task(
            self._connect_bot(key, entry), name=f"mcp-connect:{bot_id}:{server}"
        )

    async def schedule(self, servers: dict[str, McpServerCfg]) -> list[str]:
        """Converge desired global servers and start connects in parallel."""
        removed: list[str] = []
        desired = {name: freeze_cfg(cfg) for name, cfg in servers.items()}

        for name in list(self._entries):
            if name in desired:
                continue
            entry = self._entries.pop(name)
            await self._cancel_task(entry.task)
            await self._aclose_proc(entry.proc)
            removed.extend(tool_names(name, entry.last_tools))

        for name, cfg in desired.items():
            entry = self._entries.get(name)
            if entry is not None and entry.cfg == cfg:
                if entry.status == "live":
                    continue
                if entry.status == "connecting" and entry.task is not None:
                    continue
                await self._cancel_task(entry.task)
                await self._aclose_proc(entry.proc)
                entry.proc = None
                entry.task = None
                self._start_connect(name, entry)
                continue

            if entry is not None:
                await self._cancel_task(entry.task)
                await self._aclose_proc(entry.proc)
                entry.cfg = cfg
                entry.proc = None
                entry.task = None
                self._start_connect(name, entry)
                continue

            entry = ServerEntry(cfg=cfg, raw_cfg=cfg)
            self._entries[name] = entry
            self._start_connect(name, entry)

        return self._prune_unreferenced_names(removed)

    def _resolve_bot_cfg(
        self,
        bot_id: str,
        server: str,
        raw_cfg: McpServerCfg,
        vault: VaultService | None,
    ) -> tuple[McpServerCfg | None, dict[str, str], str | None, str | None]:
        """Resolve ``{{key:...}}`` handles in a per-bot MCP server's env."""
        if not has_handles(raw_cfg.env):
            return freeze_cfg(raw_cfg), {}, None, None
        if vault is None:
            return None, {}, "vault_unavailable", "vault unavailable for MCP key handles"
        target = f"mcp:{server}"
        try:
            resolved_env, secret_map = resolve_handles(
                raw_cfg.env,
                resolver=lambda owner, kid: vault.resolve_bot_key(
                    bot_id, owner_bot_id=owner, key_id=kid, target=target
                ),
            )
        except VaultError as exc:
            return None, {}, exc.code, f"{exc.code}: {exc}"
        resolved_cfg = McpServerCfg(raw_cfg.command, list(raw_cfg.args), dict(resolved_env))
        return resolved_cfg, secret_map, None, None

    async def schedule_bot_servers(
        self,
        bot_configs: dict[str, dict[str, McpServerCfg]],
        vault: VaultService | None = None,
    ) -> list[str]:
        """Converge per-bot MCP servers, resolving Vault handles per owner."""
        async with self._get_bot_op_lock():
            removed: list[str] = []
            desired: dict[tuple[str, str], McpServerCfg] = {}
            for bot_id, servers in bot_configs.items():
                for server_name, cfg in servers.items():
                    desired[(bot_id, server_name)] = freeze_cfg(cfg)

            for key in list(self._bot_entries):
                if key in desired:
                    continue
                entry = self._bot_entries.pop(key)
                await self._cancel_task(entry.task)
                await self._aclose_proc(entry.proc)
                entry.scrub_map.clear()
                removed.extend(tool_names(key[1], entry.last_tools))

            for key, raw_cfg in desired.items():
                bot_id, server = key
                uses_vault = has_handles(raw_cfg.env)
                resolved_cfg, secret_map, wait_reason, wait_err = self._resolve_bot_cfg(
                    bot_id, server, raw_cfg, vault
                )
                entry = self._bot_entries.get(key)
                if resolved_cfg is None:
                    if entry is not None:
                        await self._cancel_task(entry.task)
                        await self._aclose_proc(entry.proc)
                        entry.proc = None
                        entry.task = None
                        entry.cfg = raw_cfg
                        entry.raw_cfg = raw_cfg
                        entry.uses_vault = uses_vault
                        entry.status = "failed"
                        entry.waiting_reason = wait_reason
                        entry.error = wait_err
                        entry.scrub_map = {}
                        entry.settled = True
                    else:
                        self._bot_entries[key] = ServerEntry(
                            cfg=raw_cfg,
                            raw_cfg=raw_cfg,
                            owner_bot_id=bot_id,
                            uses_vault=uses_vault,
                            status="failed",
                            waiting_reason=wait_reason,
                            error=wait_err,
                            settled=True,
                        )
                    continue

                if entry is not None and entry.cfg == resolved_cfg:
                    entry.raw_cfg = raw_cfg
                    entry.uses_vault = uses_vault
                    entry.scrub_map = secret_map
                    if entry.status == "live":
                        continue
                    if entry.status == "connecting" and entry.task is not None:
                        continue
                    await self._cancel_task(entry.task)
                    await self._aclose_proc(entry.proc)
                    entry.proc = None
                    entry.task = None
                    if uses_vault and (vault is None or vault.is_locked()):
                        entry.cfg = raw_cfg
                        entry.scrub_map = {}
                        entry.status = "failed"
                        entry.waiting_reason = "vault_locked"
                        entry.error = "vault_locked: vault locked"
                        entry.settled = True
                        continue
                    self._start_connect_bot(key, entry)
                    continue

                if entry is not None:
                    await self._cancel_task(entry.task)
                    await self._aclose_proc(entry.proc)
                    entry.proc = None
                    entry.task = None
                    if uses_vault and (vault is None or vault.is_locked()):
                        entry.cfg = raw_cfg
                        entry.raw_cfg = raw_cfg
                        entry.uses_vault = uses_vault
                        entry.scrub_map = {}
                        entry.status = "failed"
                        entry.waiting_reason = "vault_locked"
                        entry.error = "vault_locked: vault locked"
                        entry.settled = True
                        continue
                    entry.cfg = resolved_cfg
                    entry.raw_cfg = raw_cfg
                    entry.uses_vault = uses_vault
                    entry.scrub_map = secret_map
                    self._start_connect_bot(key, entry)
                    continue

                if uses_vault and (vault is None or vault.is_locked()):
                    self._bot_entries[key] = ServerEntry(
                        cfg=raw_cfg,
                        raw_cfg=raw_cfg,
                        owner_bot_id=bot_id,
                        uses_vault=uses_vault,
                        status="failed",
                        waiting_reason="vault_locked",
                        error="vault_locked: vault locked",
                        settled=True,
                    )
                    continue

                entry = ServerEntry(
                    cfg=resolved_cfg,
                    raw_cfg=raw_cfg,
                    owner_bot_id=bot_id,
                    uses_vault=uses_vault,
                    scrub_map=secret_map,
                )
                self._bot_entries[key] = entry
                self._start_connect_bot(key, entry)

            return self._prune_unreferenced_names(removed)

    def _active_tool_name_set(self) -> set[str]:
        active: set[str] = set()
        for server, entry in self._entries.items():
            active.update(tool_names(server, entry.last_tools))
        for (_owner, server), entry in self._bot_entries.items():
            active.update(tool_names(server, entry.last_tools))
        return active

    def _prune_unreferenced_names(self, candidates: list[str]) -> list[str]:
        still_live = self._active_tool_name_set()
        return sorted({name for name in candidates if name not in still_live})

    async def settle(self) -> list[StartupDiagnostic]:
        """Await pending connects across global and per-bot servers."""
        pending = [
            entry.task
            for entry in (*self._entries.values(), *self._bot_entries.values())
            if entry.task is not None and not entry.task.done()
        ]
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

        diags: list[StartupDiagnostic] = []
        for name, entry in self._entries.items():
            if entry.settled:
                continue
            entry.settled = True
            entry.task = None
            if entry.status == "live":
                diags.append(StartupDiagnostic(name, True, ""))
                diags.extend(entry.tool_diags)
            elif entry.status == "failed":
                diags.append(
                    StartupDiagnostic(name, False, entry.error or "startup failed")
                )
        for (bot_id, server), entry in self._bot_entries.items():
            if entry.settled:
                continue
            entry.settled = True
            entry.task = None
            label = f"{bot_id}:{server}"
            if entry.status == "live":
                diags.append(StartupDiagnostic(label, True, ""))
                diags.extend(entry.tool_diags)
            elif entry.status == "failed":
                diags.append(
                    StartupDiagnostic(label, False, entry.error or "startup failed")
                )
        return diags

    async def spawn_all(self, servers: dict[str, McpServerCfg]) -> list[StartupDiagnostic]:
        """schedule + settle (compat wrapper for tests and one-shot callers)."""
        await self.schedule(servers)
        return await self.settle()

    async def sync(
        self, servers: dict[str, McpServerCfg]
    ) -> tuple[list[StartupDiagnostic], list[str]]:
        """Converge global ``servers``: schedule parallel connects, then settle."""
        before = {
            name: set(tool_names(name, entry.last_tools))
            for name, entry in self._entries.items()
        }
        removed = await self.schedule(servers)
        diags = await self.settle()
        for name, entry in self._entries.items():
            if entry.status != "live" or name not in before:
                continue
            stale = before[name] - set(tool_names(name, entry.last_tools))
            removed.extend(sorted(stale))
        return diags, self._prune_unreferenced_names(removed)

    async def sync_bot_servers(
        self,
        bot_configs: dict[str, dict[str, McpServerCfg]],
        vault: VaultService | None = None,
    ) -> tuple[list[StartupDiagnostic], list[str]]:
        """Converge all per-bot MCP servers and settle pending connects."""
        before = {
            key: set(tool_names(key[1], entry.last_tools))
            for key, entry in self._bot_entries.items()
        }
        removed = await self.schedule_bot_servers(bot_configs, vault)
        diags = await self.settle()
        for key, entry in self._bot_entries.items():
            if entry.status != "live" or key not in before:
                continue
            stale = before[key] - set(tool_names(key[1], entry.last_tools))
            removed.extend(sorted(stale))
        return diags, self._prune_unreferenced_names(removed)

    async def stop_vault_dependent_servers(self, reason: str = "vault_locked") -> list[str]:
        """Immediately kill every per-bot MCP process whose env came from the Vault."""
        async with self._get_bot_op_lock():
            stopped: list[str] = []
            for (bot_id, server), entry in list(self._bot_entries.items()):
                if not entry.uses_vault:
                    continue
                entry.waiting_reason = "vault_locked"
                await self._cancel_task(entry.task)
                await self._aclose_proc(entry.proc)
                entry.proc = None
                entry.task = None
                entry.cfg = entry.raw_cfg or entry.cfg
                entry.scrub_map.clear()
                entry.status = "failed"
                entry.waiting_reason = "vault_locked"
                entry.error = f"vault_locked: vault locked ({reason})"
                entry.settled = True
                stopped.append(f"{bot_id}:{server}")
            return stopped

    async def stop_bot_servers(
        self, bot_id: str, *, reason: str = "key_revoked", drop: bool = False
    ) -> list[str]:
        """Stop all per-bot MCP servers owned by ``bot_id`` (optionally dropping entries)."""
        async with self._get_bot_op_lock():
            removed_tools: list[str] = []
            for key in [k for k in self._bot_entries if k[0] == bot_id]:
                entry = self._bot_entries.pop(key) if drop else self._bot_entries[key]
                if not drop:
                    entry.waiting_reason = reason
                await self._cancel_task(entry.task)
                await self._aclose_proc(entry.proc)
                entry.proc = None
                entry.task = None
                entry.cfg = entry.raw_cfg or entry.cfg
                entry.scrub_map.clear()
                if drop:
                    removed_tools.extend(tool_names(key[1], entry.last_tools))
                else:
                    entry.status = "failed"
                    entry.waiting_reason = reason
                    entry.error = f"{reason}: credentials revoked or expired"
                    entry.settled = True
            return self._prune_unreferenced_names(removed_tools) if drop else []

    def tool_visibility_for(self, bot_id: str) -> tuple[frozenset[str], frozenset[str]]:
        """Return ``(owned_tools, foreign_only_tools)`` for ``bot_id``.

        ``owned_tools`` are tools from per-bot MCP servers owned by ``bot_id``.
        ``foreign_only_tools`` are tools that exist ONLY on other bots' per-bot
        servers (neither global nor owned by ``bot_id``) and must be hidden and
        policy-denied for ``bot_id``.
        """
        global_names: set[str] = set()
        for server, entry in self._entries.items():
            global_names.update(tool_names(server, entry.last_tools))
        owned: set[str] = set()
        other: set[str] = set()
        for (owner, server), entry in self._bot_entries.items():
            names = tool_names(server, entry.last_tools)
            if owner == bot_id:
                owned.update(names)
            else:
                other.update(names)
        foreign_only = other - owned - global_names
        return frozenset(owned), frozenset(foreign_only)

    def bot_server_statuses(self, bot_id: str) -> dict[str, dict[str, object]]:
        """Non-secret runtime status of each per-bot MCP server owned by ``bot_id``."""
        out: dict[str, dict[str, object]] = {}
        for (owner, server), entry in self._bot_entries.items():
            if owner != bot_id:
                continue
            out[server] = {
                "status": entry.waiting_reason or entry.status,
                "live": entry.status == "live" and entry.proc is not None,
                "usesVault": entry.uses_vault,
                "error": entry.error,
                "toolCount": len(entry.last_tools or []),
            }
        return out

    def failed_servers(self) -> dict[str, str]:
        """Cold-start failures only (no ``last_tools`` catalog for stubs)."""
        return {
            name: entry.error
            for name, entry in self._entries.items()
            if entry.status == "failed"
            and entry.last_tools is None
            and entry.error
        }

    def prompt_summary(self) -> str:
        """Format cold MCP failures for prompt injection (empty when stubs cover)."""
        return format_mcp_status(self.failed_servers())

    def tool_specs(self) -> list[ToolSpec]:
        seen: set[str] = set()
        return [
            spec
            for _server, _tool, spec, _error in self._canonical_tools(seen)
            if spec is not None
        ]

    def tool_spec_for_bot(
        self, bot_id: str | None, model_tool_name: str
    ) -> ToolSpec | None:
        """Return the owning bot's exact per-bot MCP ``ToolSpec`` when present."""
        if not bot_id or "__" not in model_tool_name:
            return None
        server, _, raw_tool = model_tool_name.partition("__")
        entry = self._bot_entries.get((bot_id, server))
        if entry is None or not entry.last_tools:
            return None
        for tool in entry.last_tools:
            if tool.name == raw_tool:
                return self._spec_for(server, tool)
        return None

    def schemas_for_bot(self, bot_id: str) -> dict[str, dict]:
        """Return OpenAI tool schemas keyed by tool name for ``bot_id``'s own MCP servers."""
        out: dict[str, dict] = {}
        for (owner, server), entry in self._bot_entries.items():
            if owner != bot_id or not entry.last_tools:
                continue
            for tool in entry.last_tools:
                spec = self._spec_for(server, tool)
                if spec is None:
                    continue
                out[spec.name] = {
                    "type": "function",
                    "function": {
                        "name": spec.name,
                        "description": spec.description,
                        "parameters": spec.parameters,
                    },
                }
        return out

    async def shutdown(self) -> None:
        async with self._get_bot_op_lock():
            entries, self._entries = self._entries, {}
            bot_entries, self._bot_entries = self._bot_entries, {}
            for entry in (*entries.values(), *bot_entries.values()):
                await self._cancel_task(entry.task)
                await self._aclose_proc(entry.proc)
                entry.scrub_map.clear()
