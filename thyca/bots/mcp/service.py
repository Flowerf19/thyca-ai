"""Per-bot MCP runtime service: config convergence, Vault hooks, and bot MCP state."""
from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, TextIO

from thyca.bots.mcp.config import (
    BotMcpError,
    bot_mcp_to_public_dict,
    list_all_bot_mcp,
    parse_bot_mcp_payload,
    read_bot_mcp,
    write_bot_mcp,
)
from thyca.bots.mcp.proposals import BotMcpProposals
from thyca.bots.mcp.requests import McpRequestStore
from thyca.bots.registry import BotRegistry
from thyca.configs import McpServerCfg
from thyca.tools.mcp import MCPManager
from thyca.vault import VaultService


class BotMcpService:
    def __init__(
        self,
        *,
        root: Path,
        bots: BotRegistry,
        vault: VaultService,
        stderr: TextIO,
        requests: McpRequestStore,
        mcp: MCPManager,
        submit: Callable[..., Any],
        loop: asyncio.AbstractEventLoop,
        mcp_lock: threading.Lock,
        stopped: Callable[[], bool],
        refresh_mcp_registry: Callable[[Any, list[str]], None],
    ) -> None:
        self._root = root
        self._bots = bots
        self._vault = vault
        self._stderr = stderr
        self._mcp_requests = requests
        self._mcp = mcp
        self._submit = submit
        self._loop = loop
        self._mcp_lock = mcp_lock
        self._is_stopped = stopped
        self._refresh_mcp_registry = refresh_mcp_registry
        self._mcp_op_lock = threading.Lock()
        self.proposals = BotMcpProposals(self)

    def _all_bot_mcp_configs(self) -> dict[str, dict[str, McpServerCfg]]:
        bot_ids = [
            doc.card.bot_id
            for doc in self._bots.list()
            if doc.ok and doc.card is not None
        ]
        return list_all_bot_mcp(self._root, bot_ids)

    def _run_on_mcp_loop(self, coro) -> None:
        if self._is_stopped() or not self._loop.is_running():
            coro.close()
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is self._loop:
            self._loop.create_task(coro)
            return
        asyncio.run_coroutine_threadsafe(coro, self._loop).result(timeout=15)

    def _bot_server_statuses(self, bot_id: str) -> dict[str, dict[str, object]]:
        fn = getattr(self._mcp, "bot_server_statuses", None)
        if callable(fn):
            return fn(bot_id)
        return {}

    def sync_bot_mcp(self) -> None:
        """Converge all per-bot MCP servers against ``bots/*/mcp.json`` and the Vault."""
        if self._is_stopped() or not self._loop.is_running():
            return
        sync_bot = getattr(self._mcp, "sync_bot_servers", None)
        if not callable(sync_bot):
            return
        bot_configs = self._all_bot_mcp_configs()
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is self._loop:
            async def _async_sync() -> None:
                diags, removed = await sync_bot(bot_configs, vault=self._vault)
                self._refresh_mcp_registry(diags, removed)

            self._loop.create_task(_async_sync())
            return
        with self._mcp_lock:
            diags, removed = self._submit(sync_bot(bot_configs, vault=self._vault))
            self._refresh_mcp_registry(diags, removed)

    def _on_vault_lock(self, reason: str) -> None:
        stop_fn = getattr(self._mcp, "stop_vault_dependent_servers", None)
        if callable(stop_fn):
            self._run_on_mcp_loop(stop_fn(reason))

    def _on_vault_unlock(self) -> None:
        self.sync_bot_mcp()

    def _on_vault_key_revoked(
        self, _owner_bot_id: str, _key_id: str, _grantees: list[str]
    ) -> None:
        self.sync_bot_mcp()

    def _on_vault_grant_revoked(
        self, _owner_bot_id: str, _key_id: str, _grantee_bot_id: str
    ) -> None:
        self.sync_bot_mcp()

    def _on_vault_bot_key_updated(self, bot_ids: list[str]) -> None:
        if self._is_stopped() or not self._loop.is_running():
            return
        configs = self._all_bot_mcp_configs()
        if any(
            bid in configs or bool(self._bot_server_statuses(bid))
            for bid in bot_ids
        ):
            self.sync_bot_mcp()

    def _cancel_bot_mcp_requests(self, bot_id: str) -> None:
        with self._mcp_op_lock:
            self._mcp_requests.cancel_for_bot(bot_id)

    async def _stop_bot_mcp_on_delete(self, bot_id: str) -> None:
        await asyncio.to_thread(self._cancel_bot_mcp_requests, bot_id)
        if self._is_stopped() or not self._loop.is_running():
            return
        stop_fn = getattr(self._mcp, "stop_bot_servers", None)
        if not callable(stop_fn):
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is self._loop:
            removed = await stop_fn(bot_id, reason="bot_deleted", drop=True)
            self._refresh_mcp_registry([], removed)
            return
        with self._mcp_lock:
            removed = self._submit(
                stop_fn(bot_id, reason="bot_deleted", drop=True)
            )
            self._refresh_mcp_registry([], removed)

    def bot_mcp(self, bot_id: str) -> dict:
        """Return one bot's per-bot MCP config (handles intact, raw env masked), live status, and proposal states."""
        self._bots.require(bot_id)
        servers = read_bot_mcp(self._root, bot_id)
        pending, states = self._mcp_requests.list_for_proposer(bot_id)
        return {
            "bot_id": bot_id,
            "mcpServers": bot_mcp_to_public_dict(servers),
            "statuses": self._bot_server_statuses(bot_id),
            "pending_requests": pending,
            "request_states": states,
        }

    def update_bot_mcp(
        self, bot_id: str, payload: dict, *, allow_secret_move: bool = False
    ) -> dict:
        """Replace one bot's ``bots/<bot_id>/mcp.json`` and converge its MCP processes."""
        with self._mcp_op_lock:
            self._bots.require(bot_id)
            if not isinstance(payload, dict) or "mcpServers" not in payload:
                raise BotMcpError("payload must include mcpServers")
            existing = read_bot_mcp(self._root, bot_id)
            parsed = parse_bot_mcp_payload(
                payload["mcpServers"], existing, allow_secret_move=allow_secret_move
            )
            saved = write_bot_mcp(self._root, bot_id, parsed)
        self.sync_bot_mcp()
        return {
            "bot_id": bot_id,
            "mcpServers": bot_mcp_to_public_dict(saved),
            "statuses": self._bot_server_statuses(bot_id),
        }
