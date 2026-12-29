"""Loopback chat facade for room conversations and workspace turns."""
from __future__ import annotations

import asyncio
import re
import sys
import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import TextIO
from zoneinfo import ZoneInfo

from thyca.agents.act import Act
from thyca.agents.events import EventSink
from thyca.agents.think import LLMPort
from thyca.app.a2a_delivery import A2ADeliveryDeps, A2ADeliveryService
from thyca.app.background_jobs import BackgroundJobsDeps, BackgroundJobsService
from thyca.app.bot_operations import BotOperationsDeps, BotOperationsService
from thyca.app.bot_posting import BotPostingDeps, BotPostingService
from thyca.app.bot_settings import get_bot_settings
from thyca.app.bot_settings import update_bot_settings as _update
from thyca.app.conversation_admin import ConversationAdminDeps, ConversationAdminService
from thyca.app.private_followups import PrivateFollowupService
from thyca.app.toolchain import (
    build_tool_gateway,
    build_tool_registry,
    install_mcp_specs,
    report_spawn_diags,
)
from thyca.app.turns.event import current_channel_event
from thyca.app.turns.loop import _CANCEL_WAIT_S, TurnCancelled, _LoopTurns
from thyca.app.turns.options import (
    InvalidTurnOption,
    InvalidTurnText,
    _clean_turn_text,
    note_turn_route,
    resolve_bot_cfg,
    resolve_bot_provider,
)
from thyca.app.turns.workspace import WorkspaceTurnService
from thyca.app.webui_channel import WebUIChannelAdapter, WebUIOutboundAdapter
from thyca.bots.admin_tools import AdminDeps, register_admin_tools
from thyca.bots.admin_tools.skill_share import register_skill_share_tools
from thyca.bots.bus import Bus, new_span_id, new_trace_id
from thyca.bots.channel_tools import register_channel_tools
from thyca.bots.channels import ChannelActionService, ChannelRegistry
from thyca.bots.command_approval import CommandApprovals
from thyca.bots.context import BotTurnScope
from thyca.bots.exchanges import collect_exchange_rooms, pair_thread, partners_for
from thyca.bots.key_tools import register_key_tools
from thyca.bots.mcp.config import (
    _SERVER_NAME_RE,
    BotMcpError,
    bot_mcp_to_public_dict,
    list_all_bot_mcp,
    mcp_path,
    parse_bot_mcp_payload,
    read_bot_mcp,
    write_bot_mcp,
)
from thyca.bots.mcp.requests import McpRequest, McpRequestStore
from thyca.bots.mcp.tools import register_mcp_tools
from thyca.bots.policy import BotPolicy
from thyca.bots.private_followups import PrivateFollowupStore
from thyca.bots.registry import BotRegistry
from thyca.bots.room_context import fingerprint as _fp
from thyca.bots.room_context import public_room_messages as _prm
from thyca.bots.room_context import room_delta
from thyca.bots.runtime import BotRuntime, filtered_tool_schemas
from thyca.bots.settings import SettingsError
from thyca.bots.status import AgentStatusTracker, workspace_status
from thyca.configs import Config, ConfigError, McpServerCfg, ProviderKeyError, load
from thyca.configs.coordination import CoordinationError, hold
from thyca.conversations.runtime import ConversationManager, ConversationRuntime
from thyca.conversations.runtime.models import is_blank
from thyca.conversations.runtime.store import ConversationStore
from thyca.conversations.store.admin import AdminStore
from thyca.conversations.store.contracts import ConversationStoreError
from thyca.conversations.store.read_adapter import (
    assemble_history,
    summary_for,
)
from thyca.conversations.store.runtime import (
    RuntimeReadIntent,
    ensure_runtime_store,
    require_no_legacy_conversations,
    runtime_reader_for,
)
from thyca.core.channel import WORK_REF_RE
from thyca.core.protocol import Message
from thyca.llms.llm_base import LLMError
from thyca.llms.llm_factory import ConnectFactory
from thyca.memories.active import ActiveMemory
from thyca.memories.facade import MemoryFacade
from thyca.serve.turn_state import TurnHub, TurnState
from thyca.skills.sharing import SharingService
from thyca.tools.gateway.background import BackgroundProcs
from thyca.tools.mcp import MCPManager, ProcessFactory
from thyca.tools.task_store import TaskStore
from thyca.vault import (
    SecretGrant,
    VaultLockedError,
    VaultService,
    extract_handles,
    format_handle,
    target_matches,
)
from thyca.vault.service import MAX_TTL_SECONDS

__all__ = [
    "ChatApp",
    "ConversationIdle",
    "InvalidTurnOption",
    "InvalidTurnText",
    "TurnCancelled",
    "TurnInFlight",
]


class ConversationIdle(Exception):
    """Cancel arrived while this conversation had no turn in flight."""


class TurnInFlight(Exception):
    """Cancel wait expired while the turn was still running."""


class ChatApp:
    def __init__(
        self,
        root: Path,
        cfg: Config,
        connect: LLMPort | None = None,
        mcp_factory: ProcessFactory | None = None,
        stderr: TextIO | None = None,
        vault: VaultService | None = None,
    ) -> None:
        self._root = root
        self._stderr = stderr if stderr is not None else sys.stderr
        self._vault = vault if vault is not None else VaultService(root)
        self._vault.ensure_initialized()

        require_no_legacy_conversations(Path(root))
        ensure_runtime_store(Path(root))
        self._config_file = root / "config.json"
        self._cfg = cfg
        if self._config_file.exists():
            self._cfg = self._current_cfg()
        self._injected_connect = connect
        self._connect = connect
        self._conversations = ConversationManager(
            root / "sessions",
            limits=self._cfg.effective_limits(),
            timezone_name=cfg.timeline.timezone,
        )
        self._memory_facade = MemoryFacade(root, timezone_name=cfg.timeline.timezone)
        self._memory = ActiveMemory(
            root,
            tail_kb=self._cfg.effective_limits().hotTailKB,
            timezone_name=cfg.timeline.timezone,
            on_day_close=self._on_day_close,
        )
        self.skills_root = self._memory.skills_store.root
        self._zone = ZoneInfo(cfg.timeline.timezone)
        self._state = self._memory.open_session(datetime.now(self._zone))
        self._tasks = TaskStore()
        self._background = BackgroundProcs()
        self._registry = build_tool_registry(
            root, cfg, self._background, facade=self._memory_facade
        )
        self._command_approvals = CommandApprovals()
        self._gateway = build_tool_gateway(
            self._registry,
            self._tasks,
            self._background,
            soft_timeout_s=cfg.effective_limits().softTimeoutS,
            policy=BotPolicy(),
            vault=self._vault,
            spec_override=self._tool_spec_for_bot,
        )
        self._bots = BotRegistry(root)
        self._bots.ensure_thyca()
        self._bus = Bus()
        for _doc in self._bots.list():
            if _doc.ok and _doc.card is not None:
                self._bus.register(_doc.card.bot_id)
        self._agent_status = AgentStatusTracker()
        self._runtime = BotRuntime(
            root, self._bots, self._bus, status_tracker=self._agent_status
        )
        self._runtime.memory_flush = self._flush_bot_memory
        self._runtime.memory_searcher = self._search_bot_memory
        self._runtime.memory_task_catalog = self._memory_task_rows
        self._webui = WebUIChannelAdapter()
        self._turn_service = WorkspaceTurnService(
            self, self._runtime.workspaces
        )

        self._posting = BotPostingService(BotPostingDeps(
            root=self._root,
            conversations=self._conversations,
            bots=self._bots,
            current_cfg=self._current_cfg,
            bot_dm=self.bot_dm,
            agent_status=self._agent_status,
        ))
        self._mcp_requests = McpRequestStore(self._root)
        _deps = AdminDeps(
            self._bots, self._runtime, self.job_facade,
            dm_post=self._posting.post_bot_dm_message,
            card_post=self._posting.post_bot_card,
            room_post=self._posting.post_bot_room_message,
            dm_resolve=lambda bid: self.bot_dm(bid)["conversation_id"],
            room_bots=self.room_bots,
            room_dm_owner=self._room_dm_owner,
            prune_groups_for_bot=lambda bid: self._conversations_admin.prune_bot_from_groups(bid),
            delete_group=lambda gid: self._conversations_admin.delete_group(gid),
            vault=self._vault,
            stop_bot_mcp=self._stop_bot_mcp_on_delete,
            bot_mcp_list=self.bot_mcp,
            propose_bot_mcp=self.propose_bot_mcp,
            cancel_bot_mcp_request=self._mcp_requests.cancel,
        )
        _deps.dm_card_post = self._posting.post_bot_dm_card
        register_admin_tools(self._registry, _deps)
        register_skill_share_tools(self._registry, SharingService(root))

        register_channel_tools(self._registry, _deps)
        register_key_tools(self._registry, _deps)
        register_mcp_tools(self._registry, _deps)
        self._admin_deps = _deps

        self._channel_registry = ChannelRegistry()
        self._channel_registry.register(WebUIOutboundAdapter(
            dm_post=self._posting.post_bot_dm_message,
            dm_card_post=self._posting.post_bot_dm_card,
            room_post=self._posting.post_bot_room_message,
            card_post=self._posting.post_bot_card,
            conversation_for=lambda sid: self._conversations.store.load(sid),
        ))
        self._channel_actions = ChannelActionService(self._channel_registry)
        _deps.channel_actions = self._channel_actions
        self._mcp = (
            MCPManager() if mcp_factory is None else MCPManager(process_factory=mcp_factory)
        )
        self._loop = asyncio.new_event_loop()
        self._ready = threading.Event()
        self._thread = threading.Thread(
            target=self._run_loop, name="thyca-mcp-loop", daemon=True
        )
        self._turns = TurnState()
        self._loop_turns = _LoopTurns(self._loop, self._turns)
        self._claim_lock = threading.Lock()
        self._dm_lock = threading.Lock()
        self._mcp_lock = threading.Lock()
        self._mcp_op_lock = threading.Lock()
        self._tools_lock = threading.Lock()
        self._stopped = False
        self._thread.start()
        try:
            if not self._ready.wait(timeout=5):
                raise RuntimeError("mcp loop thread failed to start")
            self._submit(self._mcp.schedule(cfg.mcpServers))
            schedule_bot = getattr(self._mcp, "schedule_bot_servers", None)
            if callable(schedule_bot):
                self._submit(
                    schedule_bot(self._all_bot_mcp_configs(), vault=self._vault)
                )
            self._tools = self._registry.to_openai_schema()
            self._mcp_status = ""
            self._act = Act(self._gateway, skills_root=root / "skills")
            self._vault.subscribe_lock(self._on_vault_lock)
            self._vault.subscribe_unlock(self._on_vault_unlock)
            self._vault.subscribe_key_revoked(self._on_vault_key_revoked)
            self._vault.subscribe_grant_revoked(self._on_vault_grant_revoked)
            self._vault.subscribe_bot_key_updated(self._on_vault_bot_key_updated)
        except BaseException:
            self.shutdown()
            raise

        self._delivery = A2ADeliveryService(A2ADeliveryDeps(
            root=self._root,
            conversations_store=self._conversations.store,
            window_for=self._webui.window_for,
            bots=self._bots,
            bus=self._bus,
            runtime=self._runtime,
            injected_connect=self._injected_connect,
            display_meta=self._posting.display_meta,
            room_dm_owner=self._room_dm_owner,
            room_delta_for=self._room_delta_for,
            room_bots=self.room_bots,
        ))
        self._runtime.deliverer = self._delivery.deliver_envelope

        self._background_jobs = BackgroundJobsService(BackgroundJobsDeps(
            root=self._root,
            conversations=self._conversations,
            bots=self._bots,
            runtime=self._runtime,
            turns=self._turns,
            window_for=self._webui.window_for,
            current_cfg=self._current_cfg,
            construction_cfg=self._cfg,
            submit=self._submit,
            bot_dm=self.bot_dm,
            post_bot_dm_message=self.post_bot_dm_message,
            injected_connect=self._injected_connect,
            facade=self._memory_facade,
        ))
        self._runtime.task_mentions = self._background_jobs.task_mentions

        self._conversations_admin = ConversationAdminService(ConversationAdminDeps(
            root=self._root,
            conversations=self._conversations,
            bots=self._bots,
            runtime=self._runtime,
            turns=self._turns,
            memory=self._memory,
            agent_status=self._agent_status,
            window_for=self._webui.window_for,
            current_cfg=self._current_cfg,
            set_timezone=self._set_timezone,
            sync_mcp=self._sync_mcp,
            detail_fn=self._detail,
            flush_memory=self._flush_bot_memory,
            overhead_fn=self._overhead_tokens,
            submit=self._submit,
            dm_lock=self._dm_lock,
            claim_lock=self._claim_lock,
            injected_connect=self._injected_connect,
        ))
        self._ops = BotOperationsService(BotOperationsDeps(
            root=self._root,
            conversations=self._conversations,
            window_for=self._webui.window_for,
            bots=self._bots,
            memory=self._memory,
            state=self._state,
            tools_fn=lambda: self._tools,
            workspaces_store=self._runtime.workspaces.store,
            current_cfg=self._current_cfg,
            memory_task_rows=self._memory_task_rows,
            owned_tasks=self._background_jobs.owned_tasks,
            resolve_responder=self._resolve_responder,
            pending_relevant=self._runtime._pending_relevant,
            turns=self._turns,
            agent_status=self._agent_status,
            skills_root=self.skills_root,
            mcp_visibility=self._tool_visibility_for,
        ))

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.call_soon(self._ready.set)
        self._loop.run_forever()

    def _submit(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result()

    def list_payload(self) -> dict:

        intent = RuntimeReadIntent("runtime-list")
        admin = AdminStore(self._root)
        summaries: list[dict] = []
        offset = 0
        while True:
            items, has_more = admin.list(limit=200, offset=offset)
            if not items:
                break
            for row in items:
                actor = runtime_reader_for(row.ref, tuple(row.participants))
                try:
                    conv = assemble_history(
                        self._root, row.ref, actor, intent=intent
                    )
                except ConversationStoreError as exc:
                    if getattr(exc, "scope", "global") == "local":
                        continue
                    raise
                probe = ConversationRuntime(
                    row.ref.id,
                    self._conversations.store.path_for(row.ref.id),
                    list(conv.messages),
                    bots=list(conv.participants),
                    dm_bot=row.ref.id if row.ref.kind == "dm" else None,
                )
                _explicit_group = (
                    row.ref.kind == "group" and len(conv.participants) >= 2
                )
                if not (not is_blank(probe) or _explicit_group):
                    continue
                summaries.append(summary_for(conv, row.created_at))
            if not has_more:
                break
            offset += 200
        return {"model": self._current_cfg().defaultModel, "conversations": summaries}

    def _read_mcp_status(self) -> str:
        fn = getattr(self._mcp, "prompt_summary", None)
        return str(fn()) if callable(fn) else ""

    def _all_bot_mcp_configs(self) -> dict[str, dict[str, McpServerCfg]]:
        bot_ids = [
            doc.card.bot_id
            for doc in self._bots.list()
            if doc.ok and doc.card is not None
        ]
        return list_all_bot_mcp(self._root, bot_ids)

    def _run_on_mcp_loop(self, coro) -> None:
        if self._stopped or not self._loop.is_running():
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

    def _refresh_mcp_registry(self, diags, removed: list[str]) -> None:
        report_spawn_diags(diags, err=self._stderr)
        with self._tools_lock:
            for name in removed:
                self._registry.unregister(name)
            install_mcp_specs(self._registry, self._mcp, err=self._stderr)
            self._tools = self._registry.to_openai_schema()
            self._mcp_status = self._read_mcp_status()

    def _tool_spec_for_bot(self, bot_id: str | None, tool_name: str):
        mcp = getattr(self, "_mcp", None)
        fn = getattr(mcp, "tool_spec_for_bot", None) if mcp is not None else None
        if callable(fn):
            return fn(bot_id, tool_name)
        return None

    def _schemas_for_bot(self, bot_id: str) -> dict[str, dict]:
        mcp = getattr(self, "_mcp", None)
        fn = getattr(mcp, "schemas_for_bot", None) if mcp is not None else None
        if callable(fn):
            return fn(bot_id)
        return {}

    def _tool_visibility_for(self, bot_id: str) -> tuple[frozenset[str], frozenset[str]]:
        fn = getattr(self._mcp, "tool_visibility_for", None)
        if callable(fn):
            return fn(bot_id)
        return frozenset(), frozenset()

    def _bot_server_statuses(self, bot_id: str) -> dict[str, dict[str, object]]:
        fn = getattr(self._mcp, "bot_server_statuses", None)
        if callable(fn):
            return fn(bot_id)
        return {}

    def sync_bot_mcp(self) -> None:
        """Converge all per-bot MCP servers against ``bots/*/mcp.json`` and the Vault."""
        if self._stopped or not self._loop.is_running():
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
        if self._stopped or not self._loop.is_running():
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
        if self._stopped or not self._loop.is_running():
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

    def _set_timezone(self, name: str) -> None:
        """Every clock of the app follows the time zone of the present config."""
        self._memory.timezone_name = name
        self._memory_facade.set_timezone(name)
        self._zone = ZoneInfo(name)

    def _sync_mcp(self, turn_cfg: Config) -> None:
        """Converge global and per-bot MCP servers to current config and Vault state."""
        bot_configs = self._all_bot_mcp_configs()
        sync_bot = getattr(self._mcp, "sync_bot_servers", None)
        with self._mcp_lock:
            g_diags, g_removed = self._submit(self._mcp.sync(turn_cfg.mcpServers))
            if callable(sync_bot):
                b_diags, b_removed = self._submit(
                    sync_bot(bot_configs, vault=self._vault)
                )
            else:
                b_diags, b_removed = [], []
            self._refresh_mcp_registry(
                [*g_diags, *b_diags], [*g_removed, *b_removed]
            )

    @property
    def vault(self) -> VaultService:
        return self._vault

    def _current_cfg(self) -> Config:
        """Re-read the config file each turn so settings changes apply
        without restarting the server (reasoningEffort, model, ...)."""
        try:
            return load(self._config_file, vault=self._vault)
        except ConfigError:
            return self._cfg

    def bots_list(self) -> list[dict]:
        """Public card list for GET /api/bots (contract §6).

        Static card fields come from the registry; ``agent_status`` is
        the live runtime snapshot merged in here (never stored on the
        card itself)."""
        cards = self._bots.public_list()
        paused = {
            card["id"]: card["status"] == "paused" for card in cards
        }
        self._agent_status.retain(paused.keys())
        statuses = self._agent_status.snapshot_all(paused)

        pf_store = PrivateFollowupStore(self._root)

        for card in cards:
            snap = statuses.get(
                card["id"],
                self._agent_status.snapshot(
                    card["id"], paused=paused.get(card["id"], False)
                ),
            )
            pending = pf_store.active(card["id"])
            card["agent_status"] = workspace_status(
                snap, pending=pending, channel="webui")
            doc = self._bots.get(card["id"])
            if doc is not None and doc.ok and doc.card is not None:
                card["persona"] = (doc.card.persona or "").strip()
                card["memory"] = {
                    "read": doc.card.memory.read,
                    "write": doc.card.memory.write,
                }
                owned_mcp, foreign_mcp = self._tool_visibility_for(card["id"])
                card["tools"] = [
                    {
                        "name": (s.get("function") or {}).get("name", ""),
                        "description": (s.get("function") or {}).get("description", ""),
                    }
                    for s in filtered_tool_schemas(
                        self._tools,
                        doc.card,
                        owned_mcp_tools=owned_mcp,
                        foreign_mcp_tools=foreign_mcp,
                        bot_mcp_schemas=self._schemas_for_bot(card["id"]),
                    )
                    or []
                ]
        return cards

    def bot_settings(self, bot_id: str) -> dict:
        """One bot's model settings + resolved effective connection."""

        return get_bot_settings(self._bots, self._current_cfg(), bot_id)

    def update_bot_settings(self, bot_id: str, payload: dict) -> dict:
        """Full-replacement update of one bot's model settings.

        Holds the model coordination lock across the fresh config load,
        membership validation, and settings write, so a concurrent model
        deletion cannot slip in between (lock order: coordination →
        per-bot). The config is loaded strictly here: unlike the
        read-only ``_current_cfg()`` fallback, an unreadable config
        fails the mutation closed instead of validating against a stale
        snapshot. Contention fails closed as 503 via ``SettingsError``.
        """

        try:
            with hold(self._root):
                try:
                    cfg = load(self._config_file, vault=self._vault)
                except ConfigError:
                    raise SettingsError("bot settings unavailable") from None
                return _update(self._bots, cfg, bot_id, payload)
        except CoordinationError:
            raise SettingsError("bot settings unavailable") from None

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

    def propose_bot_mcp(
        self,
        *,
        proposer_bot_id: str,
        target_bot_id: str,
        action: str,
        server_name: str,
        command: str = "",
        args: list[str] | tuple[str, ...] = (),
        env: dict[str, str] | None = None,
        reason: str,
        origin_window: str,
        dm_window: str,
        share_ttl_seconds: int | None = None,
    ) -> McpRequest:
        """Validate a per-bot MCP proposal and auto-detect any bundled proposer key shares."""
        self._bots.require(proposer_bot_id)
        self._bots.require(target_bot_id)
        if (
            not isinstance(server_name, str)
            or not _SERVER_NAME_RE.fullmatch(server_name)
            or "__" in server_name
        ):
            raise BotMcpError(f"invalid MCP server name: {server_name!r}")
        if action == "remove":
            existing = read_bot_mcp(self._root, target_bot_id)
            if server_name not in existing:
                raise BotMcpError(
                    f"MCP server {server_name!r} is not configured for {target_bot_id}"
                )
        if share_ttl_seconds is not None and (
            isinstance(share_ttl_seconds, bool)
            or not isinstance(share_ttl_seconds, int)
            or not 1 <= share_ttl_seconds <= MAX_TTL_SECONDS
        ):
            raise BotMcpError("share_ttl_seconds must be a positive integer")

        bundled_shares: list[dict[str, object]] = []
        if action == "upsert" and target_bot_id != proposer_bot_id and env:
            handles = extract_handles(env)
            if handles:
                proposer_keys = self._vault.list_bot_keys(proposer_bot_id)
                target_keys = self._vault.list_bot_keys(target_bot_id)
                owned_by_proposer = {
                    str(item["key_id"]): item
                    for item in (proposer_keys.get("owned") or [])
                    if isinstance(item, dict)
                }
                owned_by_target = {
                    str(item["key_id"]): item
                    for item in (target_keys.get("owned") or [])
                    if isinstance(item, dict)
                }
                shared_to_target = {
                    (str(item["owner_bot_id"]), str(item["key_id"])): item
                    for item in (target_keys.get("shared") or [])
                    if isinstance(item, dict)
                }
                needed_target = f"mcp:{server_name}"
                seen_shares: set[tuple[str, str]] = set()
                for href in handles:
                    if href.owner_bot_id is None:
                        if href.key_id in owned_by_target:
                            continue
                        if href.key_id in owned_by_proposer:
                            raise BotMcpError(
                                f"key {href.key_id!r} belongs to {proposer_bot_id!r}, not {target_bot_id!r}; "
                                f"pass {format_handle(href.key_id, proposer_bot_id)} in env to bundle sharing"
                            )
                        continue
                    if href.owner_bot_id != proposer_bot_id:
                        continue
                    pair = (proposer_bot_id, href.key_id)
                    if pair in seen_shares:
                        continue
                    seen_shares.add(pair)
                    owned = owned_by_proposer.get(href.key_id)
                    if owned is None or owned.get("expired"):
                        raise BotMcpError(
                            f"cannot bundle share: {proposer_bot_id!r} does not own active key {href.key_id!r}"
                        )
                    allowed = owned.get("targets") or []
                    if not target_matches(allowed, needed_target):
                        raise BotMcpError(
                            f"key {proposer_bot_id}/{href.key_id} does not allow target {needed_target!r}"
                        )
                    existing_share = shared_to_target.get(pair)
                    if existing_share is not None and target_matches(
                        existing_share.get("targets") or [], needed_target
                    ):
                        continue
                    bundled_shares.append(
                        {
                            "owner_bot_id": proposer_bot_id,
                            "key_id": href.key_id,
                            "grantee_bot_id": target_bot_id,
                            "handle": format_handle(href.key_id, proposer_bot_id),
                            "targets": [needed_target],
                            "ttl_seconds": share_ttl_seconds,
                        }
                    )

        return self._mcp_requests.create(
            proposer_bot_id=proposer_bot_id,
            target_bot_id=target_bot_id,
            action=action,
            server_name=server_name,
            command=command,
            args=args,
            env=env,
            bundled_shares=bundled_shares,
            reason=reason,
            origin_window=origin_window,
            dm_window=dm_window,
        )

    def approve_bot_mcp_request(
        self,
        proposer_bot_id: str,
        request_id: str,
        *,
        ttl_seconds: int | None = None,
        override_ttl: bool = False,
    ) -> dict:
        """Apply an approved per-bot MCP proposal (and any bundled Vault key shares) atomically."""
        if ttl_seconds is not None and (
            isinstance(ttl_seconds, bool)
            or not isinstance(ttl_seconds, int)
            or not 1 <= ttl_seconds <= MAX_TTL_SECONDS
        ):
            raise BotMcpError("ttl_seconds must be a positive integer")

        needs_rollback_sync = False
        try:
            with self._mcp_op_lock:
                self._bots.require(proposer_bot_id)
                req = self._mcp_requests.get(request_id)
                if req is None or req.proposer_bot_id != proposer_bot_id:
                    raise BotMcpError(f"unknown MCP request: {request_id}")
                if req.status != "waiting":
                    raise BotMcpError(f"MCP request {request_id} is already {req.status}")
                self._bots.require(req.target_bot_id)

                if req.bundled_shares and self._vault.is_locked():
                    raise VaultLockedError("vault is locked")

                needed_target = f"mcp:{req.server_name}"
                owned_by_proposer: dict[str, dict[str, object]] = {}
                if req.bundled_shares:
                    proposer_keys = self._vault.list_bot_keys(req.proposer_bot_id)
                    owned_by_proposer = {
                        str(item["key_id"]): item
                        for item in (proposer_keys.get("owned") or [])
                        if isinstance(item, dict)
                    }

                validated_shares: list[tuple[str, str, str, list[str], int | None]] = []
                for item in req.bundled_shares:
                    owner = str(item.get("owner_bot_id") or "")
                    key_id = str(item.get("key_id") or "")
                    grantee = str(item.get("grantee_bot_id") or "")
                    targets = [str(t) for t in (item.get("targets") or [])]
                    if (
                        owner != req.proposer_bot_id
                        or grantee != req.target_bot_id
                        or targets != [needed_target]
                    ):
                        raise BotMcpError("invalid bundled share specification")
                    owned = owned_by_proposer.get(key_id)
                    if owned is None or owned.get("expired"):
                        raise BotMcpError(
                            f"cannot bundle share: {owner!r} does not own active key {key_id!r}"
                        )
                    if not target_matches(owned.get("targets") or [], needed_target):
                        raise BotMcpError(
                            f"key {owner}/{key_id} does not allow target {needed_target!r}"
                        )
                    raw_ttl = ttl_seconds if override_ttl else (
                        ttl_seconds if ttl_seconds is not None else item.get("ttl_seconds")
                    )
                    if raw_ttl is not None and (
                        isinstance(raw_ttl, bool)
                        or not isinstance(raw_ttl, int)
                        or not 1 <= raw_ttl <= MAX_TTL_SECONDS
                    ):
                        raise BotMcpError("ttl_seconds must be a positive integer")
                    validated_shares.append((owner, key_id, grantee, targets, raw_ttl))

                existing = read_bot_mcp(self._root, req.target_bot_id)
                target_mcp_file = mcp_path(self._root, req.target_bot_id)
                had_mcp_file = target_mcp_file.exists()
                applied_shares: list[dict[str, object]] = []
                share_rollback: list[tuple[str, str, str, SecretGrant | None]] = []
                mcp_written = False
                try:
                    for owner, key_id, grantee, targets, chosen_ttl in validated_shares:
                        prior = self._vault.get_share(owner, key_id, grantee)
                        if prior is not None and all(
                            target_matches(prior.allowed_targets, t) for t in targets
                        ):
                            applied_shares.append(
                                {
                                    "owner_bot_id": owner,
                                    "key_id": key_id,
                                    "grantee_bot_id": grantee,
                                    "handle": format_handle(key_id, owner),
                                    "targets": targets,
                                    "already_granted": True,
                                }
                            )
                            continue
                        merged_targets = list(targets)
                        if prior is not None:
                            for old_t in prior.allowed_targets:
                                if old_t not in merged_targets:
                                    merged_targets.append(old_t)
                        grant = self._vault.grant_share(
                            owner,
                            key_id,
                            grantee,
                            targets=merged_targets,
                            ttl_seconds=chosen_ttl,
                            cap_expires_at=prior.expires_at if prior is not None else None,
                            granted_by="user",
                            notify=False,
                        )
                        share_rollback.append((owner, key_id, grantee, prior))
                        applied_shares.append(grant)

                    next_servers = dict(existing)
                    if req.action == "upsert":
                        next_servers[req.server_name] = McpServerCfg(
                            command=req.command,
                            args=list(req.args),
                            env=dict(req.env),
                        )
                        saved = write_bot_mcp(self._root, req.target_bot_id, next_servers)
                        mcp_written = True
                    else:
                        next_servers.pop(req.server_name, None)
                        if had_mcp_file or req.server_name in existing:
                            saved = write_bot_mcp(self._root, req.target_bot_id, next_servers)
                            mcp_written = True
                        else:
                            saved = {}

                    resolved = self._mcp_requests.resolve(
                        request_id,
                        proposer_bot_id=proposer_bot_id,
                        status="approved",
                        result_summary={
                            "action": req.action,
                            "server_name": req.server_name,
                            "target_bot_id": req.target_bot_id,
                            "server_status": None,
                            "bundled_shares_count": len(applied_shares),
                        },
                    )
                except BaseException:
                    if mcp_written:
                        try:
                            if had_mcp_file:
                                write_bot_mcp(self._root, req.target_bot_id, existing)
                            elif target_mcp_file.exists() and not target_mcp_file.is_symlink():
                                target_mcp_file.unlink()
                        except Exception as exc:
                            print(
                                f"warning: failed to roll back mcp.json for {req.target_bot_id}: {type(exc).__name__}",
                                file=self._stderr,
                            )
                    if share_rollback:
                        needs_rollback_sync = True
                    for owner, key_id, grantee, prior in reversed(share_rollback):
                        try:
                            if prior is None:
                                self._vault.revoke_share(owner, key_id, grantee, notify=False)
                            else:
                                self._vault.restore_share(prior, notify=False)
                        except Exception as exc:
                            print(
                                f"warning: failed to roll back bundled share {owner}/{key_id} -> {grantee}: {type(exc).__name__}",
                                file=self._stderr,
                            )
                    raise
        except BaseException:
            if needs_rollback_sync:
                try:
                    self.sync_bot_mcp()
                except Exception as exc:
                    print(
                        f"warning: sync_bot_mcp failed after rollback of {request_id}: {type(exc).__name__}",
                        file=self._stderr,
                    )
            raise

        sync_error: str | None = None
        try:
            self.sync_bot_mcp()
        except Exception as exc:
            sync_error = type(exc).__name__
            print(
                f"warning: sync_bot_mcp failed after approving {request_id}: {sync_error}",
                file=self._stderr,
            )
        statuses = self._bot_server_statuses(req.target_bot_id)
        server_status = statuses.get(req.server_name)
        if sync_error is not None and server_status is None:
            server_status = {"status": "error", "live": False, "error": sync_error}
        result_summary = {
            "action": req.action,
            "server_name": req.server_name,
            "target_bot_id": req.target_bot_id,
            "server_status": server_status,
            "bundled_shares_count": len(applied_shares),
        }
        try:
            self._mcp_requests.update_result_summary(request_id, result_summary)
        except Exception as exc:
            print(
                f"warning: failed to persist server_status for {request_id}: {type(exc).__name__}",
                file=self._stderr,
            )
        return {
            "ok": True,
            "request_id": resolved.request_id,
            "status": resolved.status,
            "proposer_bot_id": resolved.proposer_bot_id,
            "target_bot_id": resolved.target_bot_id,
            "server_name": resolved.server_name,
            "action": resolved.action,
            "bundled_shares": applied_shares,
            "server_status": server_status,
            "mcpServers": bot_mcp_to_public_dict(saved),
            "statuses": statuses,
        }

    def deny_bot_mcp_request(self, proposer_bot_id: str, request_id: str) -> dict:
        """Mark a pending per-bot MCP proposal as denied without changing config or grants."""
        with self._mcp_op_lock:
            self._bots.require(proposer_bot_id)
            req = self._mcp_requests.get(request_id)
            if req is None or req.proposer_bot_id != proposer_bot_id:
                raise BotMcpError(f"unknown MCP request: {request_id}")
            resolved = self._mcp_requests.resolve(
                request_id,
                proposer_bot_id=proposer_bot_id,
                status="denied",
            )
        return {
            "ok": True,
            "request_id": resolved.request_id,
            "status": resolved.status,
            "proposer_bot_id": resolved.proposer_bot_id,
            "target_bot_id": resolved.target_bot_id,
            "server_name": resolved.server_name,
            "action": resolved.action,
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

    def bot_dm(self, bot_id: str) -> dict:
        """The bot's fixed DM conversation (CBE-5): find-or-create, marked.

        Exactly one DM per bot; unknown bots raise RegistryError.
        Implementation lives in the conversation-admin service.
        """
        return self._conversations_admin.bot_dm(bot_id)

    async def _flush_bot_memory(self, bot_id: str, messages, turn_cfg,
                                room_id: str | None = None) -> None:
        """Extract memories from a bot transcript about to compact (CBE-4).

        Implementation lives in the background-jobs service; installed as
        a BotRuntime hook. Best-effort: the runtime guards failures.
        """
        return await self._background_jobs._flush_bot_memory(
            bot_id, messages, turn_cfg, room_id=room_id
        )

    def _search_bot_memory(self, text: str, bot_id: str) -> list[str]:
        """Bounded memory hits for a bot, read as the bot itself (CBE-4)."""
        return self._background_jobs._search_bot_memory(text, bot_id)

    def _memory_task_rows(self, bot_id: str) -> list:
        """Raw open-task catalog rows for one bot (WS-3 projection)."""
        return self._background_jobs._memory_task_rows(bot_id)

    def job_facade(self):
        """Memory facade for the sidecar job (extract/candidates/promote)."""
        return self._background_jobs.job_facade()

    def _on_day_close(self, _closed: str) -> None:
        try:
            self._memory_facade._ensure_indexed()
        except Exception:
            pass

    def sweep_idle_conversations(self, idle_s: int = 900) -> dict:
        """Sweep idle canonical bot timelines once, under their workspace lease."""
        return self._background_jobs.sweep_idle_conversations(idle_s=idle_s)

    def send_due_reminders(self) -> dict:
        """Post the task reminders whose time has come in Thyca's private chat."""
        return self._background_jobs.send_due_reminders()

    def aggregate_team_profiles(self) -> dict:
        """Merge what the bots newly know about the user into the shared profile."""
        return self._background_jobs.aggregate_team_profiles()

    def get_payload(self, conversation_id: str) -> dict:
        return self._conversations_admin.get_payload(conversation_id)

    def delete_conversation(self, conversation_id: str) -> None:
        """Drop the notebook. Memory leaves written from it are left alone."""
        return self._conversations_admin.delete_conversation(conversation_id)

    def compact_conversation(
        self,
        conversation_id: str,
        model: str | None = None,
        instructions: str | None = None,
    ) -> dict:
        """Compact each participating bot's existing canonical context.

        The room remains a read model. Implementation lives in the
        conversation-admin service.
        """
        return self._conversations_admin.compact_conversation(
            conversation_id, model=model, instructions=instructions
        )

    async def _compact_async(
        self,
        conversations: ConversationManager,
        room_id: str,
        turn_cfg: Config,
        instructions: str | None,
        *,
        bot_id: str,
    ) -> dict:
        return await self._conversations_admin._compact_async(
            conversations, room_id, turn_cfg, instructions, bot_id=bot_id
        )

    def default_model(self) -> str:
        """Default model id (for failure logs when the turn omits model)."""
        return self._current_cfg().defaultModel

    def provider_id_for(self, model: str | None) -> str:
        """Provider id a turn resolves through (for failure logs)."""
        cfg = self._current_cfg()
        return cfg.provider_id_for(model or cfg.defaultModel)

    def running_conversations(self) -> dict[str, str]:
        """Snapshot of conversation_id -> started_at for turns in flight."""
        return self._turns.snapshot()

    def follow_hub(self, conversation_id: str) -> TurnHub | None:
        """Hub for an in-flight turn, or None if this conversation is idle.

        Raises the usual conversation errors when the notebook does not exist or
        cannot be read, so a follower GET can 404/503 instead of "idle".
        """
        hub = self._turns.hub(conversation_id)
        if hub is not None:
            return hub
        self._conversations.store.load(conversation_id)
        return None

    def create(self, bots: list[str] | None = None, title: str | None = None) -> dict:
        return self._conversations_admin.create(bots, title=title)

    def rename_group(self, conversation_id: str, title: str | None = None) -> dict:
        return self._conversations_admin.rename_group(conversation_id, title)

    def room_bots(self, conversation_id: str) -> list[str]:
        """Participant list of a room; legacy rooms read as Thyca alone."""
        return self._conversations_admin.room_bots(conversation_id)

    def _exchange_rooms(self) -> list[list]:
        """Shareable room transcripts for exchange pairing.

        Collection lives in :mod:`thyca.bots.exchanges` next to the
        pairing rule; pairing filters by the involved pair so unrelated
        pairs never surface."""

        return collect_exchange_rooms(self._conversations.list_conversations())

    def dm_exchange_partners(self, bot_id: str) -> list[dict]:
        """Bots this bot exchanged messages with, newest pair first.

        Each item: ``{partner, count, last_ts}``. Unknown bots raise
        :class:`RegistryError` (404 at the serve layer, like ``bot_dm``)."""

        self._bots.require(bot_id)
        return partners_for(bot_id, self._exchange_rooms())

    def dm_exchange_thread(self, bot_id: str, partner_id: str) -> list[dict]:
        """Every recorded message between two bots, oldest first.

        Items carry ``sender/kind/content/ts/trace_id/span_id``. The
        partner need not be a registered bot (deleted bots still read
        by id); an unknown base bot raises :class:`RegistryError`."""

        self._bots.require(bot_id)
        return pair_thread(bot_id, partner_id, self._exchange_rooms())

    def set_room_bots(self, conversation_id: str, bot_id: str, action: str) -> list[str]:
        """Add/remove one bot from a room. Returns the new participant list."""
        return self._conversations_admin.set_room_bots(conversation_id, bot_id, action)

    def turn(
        self,
        conversation_id: str,
        text: str = "",
        event_sink: EventSink | None = None,
        model: str | None = None,
        effort: str | None = None,
        retry: bool = False,
        diagnostic_sink: Callable[[dict], None] | None = None,
    ) -> dict:
        _clean_turn_text(text, retry=retry)
        conversation = self._conversations.store.load(conversation_id)
        window = self._webui.window_for(conversation)
        event = self._webui.event_for(conversation, text)
        return self._turn_service.run(
            event,
            window=window,
            event_sink=event_sink,
            model=model,
            effort=effort,
            retry=retry,
            diagnostic_sink=diagnostic_sink,
        )

    def scheduled_turn(self, bot_id: str, text: str) -> dict:
        """Scheduler entry: system-actor turn in the bot's fixed DM."""
        return self._turn_service.run_system(bot_id, text)

    def cancel(self, conversation_id: str) -> None:

        with self._claim_lock:
            running = self._turns.hub(conversation_id) is not None
            if running:
                self._loop_turns.request_cancel(conversation_id)
        if not running:
            if PrivateFollowupService(self).cancel_window(conversation_id):
                return
            self._conversations.store.load(conversation_id)
            raise ConversationIdle()
        deadline = time.monotonic() + _CANCEL_WAIT_S
        while time.monotonic() < deadline:
            if self._turns.hub(conversation_id) is None:
                PrivateFollowupService(self).cancel_window(conversation_id)
                return
            time.sleep(0.05)
        raise TurnInFlight("turn still in flight")

    @staticmethod
    def _resolve_responder(
        bots: list[str], text: str, paused: frozenset[str] | set[str] = frozenset()
    ) -> str:
        """Who answers this room turn: @mention wins, else the room.

        A ``@<bot-id>`` mention names the responder inside a shared room;
        a 1-1 room is answered by its only bot; otherwise the first
        participant (the default room's Thyca) answers. Paused bots are
        skipped: a paused mention falls through to the next active
        participant instead of running a paused bot."""
        active = [bot for bot in bots if bot not in paused]
        for mention in re.findall(r"@([a-z0-9]+(?:-[a-z0-9]+)*)", text):
            if mention in active:
                return mention
        return active[0] if active else (bots[0] if bots else "thyca")

    def _room_cursor(self, bot_id: str, room_id: str) -> tuple[int, str] | None:
        """This bot's room-context cursor (truth lives in the registry)."""
        try:
            return self._runtime.room_cursor(bot_id, room_id)
        except Exception:
            return None

    def _room_delta_for(self, bot_id: str, room_id: str,
                        room_messages: list) -> tuple[str, tuple[int, str] | None]:
        """Unread public room text + next cursor for one bot (phase 2A)."""

        return room_delta(room_messages, bot_id, self._room_cursor(bot_id, room_id))

    async def _run_bot_turn(
        self,
        conversation_id: str,
        text: str,
        event_sink: EventSink | None = None,
        *,
        turn_cfg: Config,
        effort: str | None,
        retry: bool,
        bot_id: str,
        model_override: str | None = None,
        diagnostic_sink: Callable[[dict], None] | None = None,
    ) -> dict:
        """Run one bot turn and record it into the room transcript.

        The bot thinks in its private (bot x room) conversation; the room only
        ever gains rows written here by the app layer (user row + the
        bot's reply + fresh bus events), each stamped with
        ``bot_id/kind/trace_id`` (contract §6/BE-6)."""
        card = self._bots.require(bot_id)
        operation_cfg = turn_cfg
        turn_cfg = resolve_bot_cfg(
            operation_cfg, card, model_override=model_override
        )
        conversations = ConversationManager(
            limits=turn_cfg.effective_limits(),
            timezone_name=turn_cfg.timeline.timezone,
            store=self._conversations.store,
        )
        conversations.load(conversation_id)
        room_row_exists = retry and conversations.truncate_to_last_user(actor=bot_id)
        if retry and not room_row_exists:
            raise InvalidTurnOption("no user")
        prior = list(conversations.current.messages)
        asked = None
        asked_index = None
        log_has_question = False
        if retry:
            asked_index = next(
                (
                    index for index in range(len(prior) - 1, -1, -1)
                    if prior[index].role == "user"
                ),
                None,
            )
            if asked_index is not None:
                asked = prior[asked_index]
                log_has_question = self._runtime.has_question(
                    bot_id, conversation_id, asked
                )
        new_turn = not retry or (
            room_row_exists and asked is not None and not log_has_question
        )
        runtime_text = (
            asked.content
            if (retry and new_turn and asked is not None)
            else text
        )
        provider = resolve_bot_provider(turn_cfg, card, effort_override=effort)
        connect = self._injected_connect or ConnectFactory.create(
            provider.api, provider
        )
        owns = self._injected_connect is None
        room_context, room_cursor, room_after = "", None, None
        current_msg = None
        is_dm = self._room_dm_owner(conversation_id) is not None
        if new_turn and not room_row_exists:

            _ev = current_channel_event()
            _row_meta = None
            if _ev is not None:
                _row_meta = {
                    "event_id": _ev.event_id,
                    "channel_id": _ev.channel_id,
                    "window_id": _ev.window_id,
                    "actor_kind": _ev.actor.kind,
                }
                _wr = getattr(_ev, "work_ref", None)
                if isinstance(_wr, str) and WORK_REF_RE.fullmatch(_wr):
                    _row_meta["work_id"] = _wr
            current_msg = Message(
                role="user", content=text,
                meta=_row_meta or None)
        if not is_dm:
            try:

                if new_turn and retry and asked_index is not None:
                    delta_prior = prior[:asked_index]
                    current_row = asked
                else:
                    delta_prior = prior
                    current_row = current_msg
                room_context, room_cursor = self._room_delta_for(
                    bot_id, conversation_id, delta_prior)
                if (
                    current_row is not None
                    and current_row.content
                    and current_row.content.strip()
                ):
                    room_after = (
                        len(_prm(delta_prior, bot_id)) + 1,
                        _fp({"ts": current_row.ts, "speaker": "user",
                             "content": current_row.content}),
                    )
                else:
                    room_after = room_cursor
            except Exception:
                room_context, room_cursor, room_after = "", None, None
        try:
            scope = BotTurnScope(
                store=self._conversations.store,
                act=self._act,
                tools=self._tools,
                memory=self._memory,
                state=self._state,
                zone=self._zone,
                injected_connect=connect,
                mcp_status=self._mcp_status,
                mcp_visibility=self._tool_visibility_for,
                mcp_schemas=self._schemas_for_bot,
                command_approvals=self._command_approvals,
            )
            trace_id = new_trace_id()
            span_id = new_span_id()
            if new_turn and not room_row_exists:
                early_room = ConversationManager(
                    limits=turn_cfg.effective_limits(),
                    timezone_name=turn_cfg.timeline.timezone,
                    store=self._conversations.store,
                )
                early_room.load(conversation_id)
                early_room.append(
                    current_msg
                    if current_msg is not None
                    else Message(role="user", content=text),
                    actor=bot_id,
                )
                self._posting.consume_dm_pending(
                    bot_id, conversation_id, room=early_room)
            try:
                result = await self._runtime.run_bot_turn_detailed(
                    scope=scope,
                    card=card,
                    room_id=conversation_id,
                    text=runtime_text,
                    turn_cfg=operation_cfg,
                    event_sink=event_sink,
                    trace_id=trace_id,
                    span_id=span_id,
                    room_text=room_context,
                    room_cursor_after=room_after,
                    workspace_claimed=True,
                    retry=retry and not new_turn,
                    model_override=model_override,
                    effort=effort,
                    diagnostic_sink=diagnostic_sink,
                )
                reply = result.reply
            except asyncio.CancelledError:
                raise
            except ProviderKeyError as exc:
                note_turn_route(exc, turn_cfg)
                try:
                    conversations.load(conversation_id)
                    conversations.mark_turn_error(exc.code, str(exc), actor=bot_id)
                except Exception:
                    pass
                raise
            except LLMError as exc:
                note_turn_route(exc, turn_cfg)
                try:
                    conversations.load(conversation_id)
                    conversations.mark_turn_error("llm_error", str(exc), actor=bot_id)
                except Exception:
                    pass
                raise
            except Exception as exc:
                note_turn_route(exc, turn_cfg)
                try:
                    conversations.load(conversation_id)
                    conversations.mark_turn_error("chat_unavailable", "chat unavailable", actor=bot_id)
                except Exception:
                    pass
                raise
            room = ConversationManager(
                limits=turn_cfg.effective_limits(),
                timezone_name=turn_cfg.timeline.timezone,
                store=self._conversations.store,
            )
            room.load(conversation_id)
            self._record_bus_events(room, conversation_id)
            room.append(
                Message(
                    role="assistant",
                    content=reply,
                    meta=result.room_meta(
                        kind="message", trace_id=trace_id, parent_span_id=None
                    ),
                ),
                actor=bot_id,
            )
            landed = self._detail(room.current, turn_cfg, running=False)
            return {**landed, "reply": reply}
        finally:
            if owns:
                close = getattr(connect, "aclose", None)
                if close is not None:
                    await close()

    def _room_dm_owner(self, conversation_id: str) -> str | None:
        """Bot id if *conversation_id* is that bot's fixed DM, else None."""
        for conversation in self._conversations.list_conversations():
            if conversation.conversation_id == conversation_id:
                return conversation.dm_bot
        return None

    def post_bot_dm_message(self, bot_id: str, text: str,
                            current_room_id: str = "", meta: dict | None = None) -> dict:
        """Post *text* into *bot_id*'s own DM under its own name.

        The ``message_user`` tool's landing path: implementation lives
        in the posting service.
        """
        return self._posting.post_bot_dm_message(
            bot_id, text, current_room_id=current_room_id, meta=meta
        )

    def post_bot_dm_card(self, bot_id: str, card: dict) -> dict:
        """Post a structured card into the bot's OWN DM window."""
        return self._posting.post_bot_dm_card(bot_id, card)

    def post_bot_room_message(self, bot_id: str, text: str,
                              room_id: str, meta: dict | None = None) -> dict:
        """Post a plain status row into a room the bot participates in."""
        return self._posting.post_bot_room_message(
            bot_id, text, room_id, meta=meta
        )

    def post_bot_card(self, bot_id: str, card: dict,
                      current_room_id: str = "", content: str = "") -> dict:
        """Post a structured question/error card into the current room."""
        return self._posting.post_bot_card(
            bot_id, card, current_room_id=current_room_id, content=content
        )

    async def _deliver_envelope(self, envelope, ctx, on_start=None) -> str:
        """A2A delivery: run the recipient bot's own turn, record it.

        Installed as ``BotRuntime.deliverer`` (see the delivery service).
        """
        return await self._delivery.deliver_envelope(envelope, ctx, on_start=on_start)

    async def _deliver_envelope_claimed(self, envelope, ctx) -> str:
        return await self._delivery.deliver_envelope_claimed(envelope, ctx)

    def _record_bus_events(self, room: ConversationManager, conversation_id: str) -> None:
        """Append fresh A2A bus envelopes for *this room* to its transcript.

        Implementation lives in the delivery service; the turn path calls
        through here.
        """
        return self._delivery.record_bus_events(room, conversation_id)

    def shutdown(self) -> None:

        if self._stopped:
            return
        self._stopped = True
        try:
            self._command_approvals.cancel_all()
        except Exception:
            pass
        try:
            if self._loop.is_running():
                self._submit(self._gateway.shutdown())
                self._submit(self._mcp.shutdown())
        except Exception:
            pass
        finally:
            if self._loop.is_running():
                self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=5)
            try:
                self._vault.lock(reason="shutdown")
            except Exception as exc:
                print(
                    f"vault shutdown lock failed: {type(exc).__name__}",
                    file=self._stderr,
                )

    def trace_store(self) -> ConversationStore:
        """ConversationRuntime store for read-only scan surfaces (e.g. /api/traces)."""
        return self._conversations.store

    def trace_execution_messages(
        self, conversation_id: str, bot_id: str, span_id: str
    ) -> list[Message]:
        """Read canonical execution rows for a trusted room/bot/span tuple."""
        return self._ops.trace_execution_messages(conversation_id, bot_id, span_id)

    def bot_room_tasks(self, conversation_id: str, bot_id: str) -> dict:
        """Live task list for exactly one room participant (read-only)."""
        return self._ops.room_tasks(conversation_id, bot_id)

    def bot_work(self, bot_id: str) -> dict:
        """One bot's open work, schedule, and latest closed tasks (read-only)."""
        return self._ops.bot_work(bot_id)

    def bot_operations(
        self, conversation_id: str, bot_id: str, *,
        model: str | None = None, effort: str | None = None,
    ) -> dict:
        """Read operational data for exactly one room participant.

        Model/context describe the selected next-turn configuration, not a
        guess at an in-flight provider request. Actual historical usage and
        costs come from original canonical events, including retries.
        """
        return self._ops.bot_operations(
            conversation_id, bot_id, model=model, effort=effort
        )

    def _workspace_conversation(self, room: ConversationRuntime, bot_id: str, cfg: Config) -> ConversationRuntime | None:
        """Read an existing canonical context without creating its binding."""
        return self._ops._workspace_conversation(room, bot_id, cfg)

    def _overhead_tokens(
        self, conversation_id: str, *, turn_cfg: Config, bot_id: str,
        strict: bool = False,
    ) -> tuple[int, int]:
        """Estimate shared hot/tool overhead, excluding query-only inputs.

        The meter cannot know the next user text, mailbox batch, or
        query-specific post-compaction recall; those are omitted rather than
        fabricated. Runtime and meter use the same prepared-input composer.
        """
        return self._ops._overhead_tokens(
            conversation_id, turn_cfg=turn_cfg, bot_id=bot_id, strict=strict
        )

    def _context_usage(self, conversation: ConversationRuntime, cfg: Config) -> dict:
        return self._ops._context_usage(conversation, cfg)

    def _detail(
        self, conversation: ConversationRuntime, cfg: Config, *, running: bool | None = None
    ) -> dict:
        """ConversationRuntime payload with this app's in-flight answer filled in."""
        return self._ops._detail(conversation, cfg, running=running)
