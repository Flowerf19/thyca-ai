"""HTTP routing for the loopback webui server (split from server.py).

Only dispatch (regex to endpoint) plus the handler's JSON/static plumbing
lives here. Config/onboarding/provider endpoints live in ``config_api``,
static file helpers in ``static``, DM/group conversation endpoints in
``conversations_api`` — all take the handler duck-typed, so this module
never grows endpoint logic back.
"""
from __future__ import annotations

import json
import re
import sys
import traceback
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, urlparse

from thyca.bots.card import _NAME_RE, NAME_MAX
from thyca.bots.registry import BotRegistry, RegistryError
from thyca.bots.timeline import TraceExecutionError
from thyca.conversations.runtime import ConversationCorrupt, ConversationNotFound
from thyca.conversations.store.contracts import ConversationStoreError
from thyca.core.conversation import ConversationRef
from thyca.memories.facade import MemoryFacade
from thyca.serve import command_approval_api, config_api, vault_api
from thyca.serve.bot_settings_api import bot_settings_get, bot_settings_post
from thyca.serve.conversations_api import (
    bot_dm,
    bot_exchange_thread,
    bot_exchanges,
    bot_work,
    bots_list,
    conversation_list,
    dm_compact,
    dm_operations,
    dm_private_followup,
    dm_tasks,
    dm_turn,
    dm_turn_cancel,
    dm_turn_follow,
    dm_turn_stream,
    group_bots,
    group_compact,
    group_create,
    group_delete,
    group_detail,
    group_operations,
    group_rename,
    group_tasks,
    group_turn,
    group_turn_cancel,
    group_turn_follow,
    group_turn_stream,
)
from thyca.serve.errors import _with_json
from thyca.serve.memory import memory_endpoint
from thyca.serve.request_guard import refusal
from thyca.serve.static import content_type, safe_file
from thyca.serve.trace_api import (
    trace_detail_payload_ref,
    trace_list_payload,
    trace_stats_payload,
)
from thyca.vault import VaultService

if TYPE_CHECKING:
    from thyca.app.chat_app import ChatApp

_BOT = r"([a-z0-9]+(?:-[a-z0-9]+)*)"
_KEY_ID = r"([a-z0-9][a-z0-9_.-]{0,63})"
_GROUP = r"(group-[0-9a-f]{32})"
_TRACE_RE = re.compile(r"^/api/traces$")
_TRACE_STATS_RE = re.compile(r"^/api/traces/stats$")
_TRACE_DM_DETAIL_RE = re.compile(rf"^/api/traces/dm/{_BOT}/(\d+)$")
_TRACE_GROUP_DETAIL_RE = re.compile(rf"^/api/traces/groups/{_GROUP}/(\d+)$")
_BOT_DM_RE = re.compile(rf"^/api/bots/{_BOT}/dm$")
_DM_OPERATIONS_RE = re.compile(rf"^/api/bots/{_BOT}/dm/operations$")
_DM_TASKS_RE = re.compile(rf"^/api/bots/{_BOT}/dm/tasks$")
_DM_TURN_RE = re.compile(rf"^/api/bots/{_BOT}/dm/turn$")
_DM_TURN_STREAM_RE = re.compile(rf"^/api/bots/{_BOT}/dm/turn/stream$")
_DM_TURN_CANCEL_RE = re.compile(rf"^/api/bots/{_BOT}/dm/turn/cancel$")
_DM_COMPACT_RE = re.compile(rf"^/api/bots/{_BOT}/dm/compact$")
_DM_PF_RE = re.compile(rf"^/api/bots/{_BOT}/dm/private-followup$")
_GROUP_RE = re.compile(rf"^/api/groups/{_GROUP}$")
_GROUP_BOTS_RE = re.compile(rf"^/api/groups/{_GROUP}/bots$")
_GROUP_TITLE_RE = re.compile(rf"^/api/groups/{_GROUP}/title$")
_GROUP_TURN_RE = re.compile(rf"^/api/groups/{_GROUP}/turn$")
_GROUP_TURN_STREAM_RE = re.compile(rf"^/api/groups/{_GROUP}/turn/stream$")
_GROUP_TURN_CANCEL_RE = re.compile(rf"^/api/groups/{_GROUP}/turn/cancel$")
_GROUP_COMPACT_RE = re.compile(rf"^/api/groups/{_GROUP}/compact$")
_GROUP_OPERATIONS_RE = re.compile(rf"^/api/bots/{_BOT}/groups/{_GROUP}/operations$")
_GROUP_TASKS_RE = re.compile(rf"^/api/bots/{_BOT}/groups/{_GROUP}/tasks$")
_BOT_WORK_RE = re.compile(rf"^/api/bots/{_BOT}/work$")
_BOT_EXCHANGES_RE = re.compile(rf"^/api/bots/{_BOT}/exchanges$")
_BOT_EXCHANGE_THREAD_RE = re.compile(
    rf"^/api/bots/{_BOT}/exchanges/{_BOT}$"
)
_BOT_SETTINGS_RE = re.compile(rf"^/api/bots/{_BOT}/settings$")
_BOT_KEYS_RE = re.compile(rf"^/api/bots/{_BOT}/keys$")
_BOT_KEY_RE = re.compile(rf"^/api/bots/{_BOT}/keys/{_KEY_ID}$")
_BOT_KEY_GRANTS_RE = re.compile(rf"^/api/bots/{_BOT}/keys/{_KEY_ID}/grants$")
_BOT_KEY_GRANT_RE = re.compile(rf"^/api/bots/{_BOT}/keys/{_KEY_ID}/grants/{_BOT}$")
_BOT_KEY_FULFILL_RE = re.compile(rf"^/api/bots/{_BOT}/keys/fulfill$")
_BOT_KEY_DENY_RE = re.compile(rf"^/api/bots/{_BOT}/keys/deny$")
_BOT_SHARE_APPROVE_RE = re.compile(rf"^/api/bots/{_BOT}/keys/share/approve$")
_BOT_SHARE_DENY_RE = re.compile(rf"^/api/bots/{_BOT}/keys/share/deny$")
_BOT_MCP_RE = re.compile(rf"^/api/bots/{_BOT}/mcp$")
_BOT_MCP_APPROVE_RE = re.compile(rf"^/api/bots/{_BOT}/mcp/approve$")
_BOT_MCP_DENY_RE = re.compile(rf"^/api/bots/{_BOT}/mcp/deny$")
_BOT_COMMAND_APPROVAL_RE = re.compile(rf"^/api/bots/{_BOT}/commands/approval$")
_BOT_COMMAND_RULES_RE = re.compile(rf"^/api/bots/{_BOT}/commands/rules$")
def _body_cap() -> int:
    from thyca.app.turns.options import TEXT_MAX  # noqa: PLC0415 -- reason: serve/ lazy app import boundary

    return TEXT_MAX * 12 + 4096


def _memory_bot_scope(facade: MemoryFacade, query: str) -> tuple[int, str | None]:
    """Validate the optional memory scope before any scoped data is read."""
    try:
        params = parse_qsl(query, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        return 400, None
    if not params:
        return 200, None
    if len(params) != 1 or params[0][0] != "bot_id":
        return 400, None
    bot_id = params[0][1]
    if (not bot_id or len(bot_id) > NAME_MAX or not _NAME_RE.fullmatch(bot_id)):
        return 400, None
    try:
        BotRegistry(facade.thyca_dir).require(bot_id)
    except RegistryError:
        return 404, None
    return 200, bot_id


def make_handler(
    webui: Path,
    facade: MemoryFacade,
    chat: ChatApp | None,
    config_file: Path | None = None,
    vault: VaultService | None = None,
) -> type[BaseHTTPRequestHandler]:
    vault_root = (
        config_file.parent
        if config_file is not None
        else getattr(facade, "thyca_dir", None)
    )
    vault_svc = (
        vault
        if vault is not None
        else getattr(chat, "vault", None)
        if chat is not None
        else (VaultService(vault_root) if vault_root is not None else None)
    )

    class Handler(BaseHTTPRequestHandler):
        def parse_request(self) -> bool:
            if not super().parse_request():
                return False
            # SECURITY: the one check before every route and method; the unread body dies with the connection.
            refused = refusal(self.command, self.headers, self.server.server_address[1])
            if refused is None:
                return True
            self.close_connection = True
            status, error = refused
            self._json(status, {"error": error})
            return False

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if path == "/api/memory/stats":
                status, bot_id = _memory_bot_scope(facade, parsed.query)
                if status != 200:
                    self._json(status, {"error": "invalid memory scope" if status == 400 else "unknown bot"})
                    return
                self._stats(bot_id)
                return
            if path == "/api/config/status":
                config_api.config_status(self, config_file, vault=vault_svc)
                return
            if path == "/api/config":
                config_api.config_get(self, config_file, vault=vault_svc)
                return
            if path == "/api/vault/status":
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.vault_status_get(self, vault_svc)
                return
            if path == "/api/conversations":
                conversation_list(self, chat, parsed.query)
                return
            if path == "/api/bots":
                bots_list(self, chat)
                return
            match = _DM_OPERATIONS_RE.fullmatch(path)
            if match:
                dm_operations(self, chat, match.group(1), parsed.query)
                return
            match = _DM_TASKS_RE.fullmatch(path)
            if match:
                dm_tasks(self, chat, match.group(1), parsed.query)
                return
            match = _GROUP_OPERATIONS_RE.fullmatch(path)
            if match:
                group_operations(self, chat, match.group(1), match.group(2), parsed.query)
                return
            match = _GROUP_TASKS_RE.fullmatch(path)
            if match:
                group_tasks(self, chat, match.group(1), match.group(2), parsed.query)
                return
            match = _BOT_WORK_RE.fullmatch(path)
            if match:
                bot_work(self, chat, match.group(1), parsed.query)
                return
            match = _BOT_DM_RE.fullmatch(path)
            if match:
                bot_dm(self, chat, match.group(1))
                return
            match = _BOT_EXCHANGE_THREAD_RE.fullmatch(path)
            if match:
                bot_exchange_thread(self, chat, match.group(1), match.group(2))
                return
            match = _BOT_EXCHANGES_RE.fullmatch(path)
            if match:
                bot_exchanges(self, chat, match.group(1))
                return
            match = _BOT_SETTINGS_RE.fullmatch(path)
            if match:
                bot_settings_get(self, chat, match.group(1))
                return
            match = _BOT_KEYS_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_keys_get(self, vault_svc.root, vault_svc, match.group(1))
                return
            match = _BOT_MCP_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_mcp_get(self, vault_svc.root, chat, match.group(1))
                return
            match = _BOT_COMMAND_RULES_RE.fullmatch(path)
            if match:
                command_approval_api.command_rules_get(self, Path(facade.thyca_dir), match.group(1))
                return
            if _TRACE_STATS_RE.fullmatch(path):
                self._trace_stats(parsed.query)
                return
            if _TRACE_RE.fullmatch(path):
                self._trace_list(parsed.query)
                return
            match = _TRACE_DM_DETAIL_RE.fullmatch(path)
            if match:
                self._trace_detail(ConversationRef.dm(match.group(1)), match.group(2))
                return
            match = _TRACE_GROUP_DETAIL_RE.fullmatch(path)
            if match:
                self._trace_detail(ConversationRef.group(match.group(1)), match.group(2))
                return
            match = _GROUP_RE.fullmatch(path)
            if match:
                group_detail(self, chat, match.group(1))
                return
            match = _DM_TURN_STREAM_RE.fullmatch(path)
            if match:
                dm_turn_follow(self, chat, match.group(1))
                return
            match = _GROUP_TURN_STREAM_RE.fullmatch(path)
            if match:
                group_turn_follow(self, chat, match.group(1))
                return
            if path.startswith("/api/conversations"):
                self._json(404, {"error": "conversation not found"})
                return
            if path.startswith("/api/traces"):
                self._json(404, {"error": "trace not found"})
                return
            self._static(path)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            if path == "/api/memory/forget":
                self._memory_post("forget")
                return
            if path == "/api/config":
                config_api.config_post(self, config_file, vault=vault_svc)
                return
            if path == "/api/onboarding/verify":
                config_api.onboarding_verify(self, config_file, vault=vault_svc)
                return
            if path == "/api/providers/test":
                config_api.providers_test(self, config_file, vault=vault_svc)
                return
            if path in (
                "/api/vault/unlock",
                "/api/vault/lock",
                "/api/vault/passphrase",
                "/api/vault/settings",
                "/api/vault/reset",
            ):
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                if path == "/api/vault/unlock":
                    vault_api.vault_unlock_post(self, vault_svc)
                elif path == "/api/vault/lock":
                    vault_api.vault_lock_post(self, vault_svc)
                elif path == "/api/vault/passphrase":
                    vault_api.vault_passphrase_post(self, vault_svc)
                elif path == "/api/vault/settings":
                    vault_api.vault_settings_post(self, vault_svc)
                else:
                    vault_api.vault_reset_post(self, vault_svc)
                return
            if path == "/api/memory/reinforce":
                self._memory_post("reinforce")
                return
            if path == "/api/memory/update":
                self._memory_post("update")
                return
            if path == "/api/memory/canonical":
                self._memory_post("canonical")
                return
            if path == "/api/groups":
                group_create(self, chat)
                return
            match = _GROUP_BOTS_RE.fullmatch(path)
            if match:
                group_bots(self, chat, match.group(1))
                return
            match = _GROUP_TITLE_RE.fullmatch(path)
            if match:
                group_rename(self, chat, match.group(1))
                return
            match = _BOT_SETTINGS_RE.fullmatch(path)
            if match:
                bot_settings_post(self, chat, match.group(1))
                return
            match = _BOT_KEY_FULFILL_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_key_fulfill_post(
                    self, vault_svc.root, vault_svc, match.group(1)
                )
                return
            match = _BOT_KEY_DENY_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_key_deny_post(
                    self, vault_svc.root, vault_svc, match.group(1)
                )
                return
            match = _BOT_SHARE_APPROVE_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_share_approve_post(
                    self, vault_svc.root, vault_svc, match.group(1)
                )
                return
            match = _BOT_SHARE_DENY_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_share_deny_post(
                    self, vault_svc.root, vault_svc, match.group(1)
                )
                return
            match = _BOT_KEY_GRANTS_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_key_grants_post(
                    self, vault_svc.root, vault_svc, match.group(1), match.group(2)
                )
                return
            match = _BOT_KEYS_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_keys_post(
                    self, vault_svc.root, vault_svc, match.group(1)
                )
                return
            match = _BOT_COMMAND_APPROVAL_RE.fullmatch(path)
            if match:
                command_approval_api.command_approval_post(self, chat, Path(facade.thyca_dir), match.group(1))
                return
            match = _BOT_MCP_APPROVE_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_mcp_approve_post(self, chat, match.group(1))
                return
            match = _BOT_MCP_DENY_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_mcp_deny_post(self, chat, match.group(1))
                return
            match = _BOT_MCP_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_mcp_post(
                    self, vault_svc.root, chat, match.group(1), vault=vault_svc
                )
                return
            match = _DM_TURN_RE.fullmatch(path)
            if match:
                dm_turn(self, chat, match.group(1))
                return
            match = _DM_TURN_STREAM_RE.fullmatch(path)
            if match:
                dm_turn_stream(self, chat, match.group(1))
                return
            match = _DM_TURN_CANCEL_RE.fullmatch(path)
            if match:
                dm_turn_cancel(self, chat, match.group(1))
                return
            match = _DM_COMPACT_RE.fullmatch(path)
            if match:
                dm_compact(self, chat, match.group(1))
                return
            match = _DM_PF_RE.fullmatch(path)
            if match:
                dm_private_followup(self, chat, match.group(1))
                return
            match = _GROUP_TURN_RE.fullmatch(path)
            if match:
                group_turn(self, chat, match.group(1))
                return
            match = _GROUP_TURN_STREAM_RE.fullmatch(path)
            if match:
                group_turn_stream(self, chat, match.group(1))
                return
            match = _GROUP_TURN_CANCEL_RE.fullmatch(path)
            if match:
                group_turn_cancel(self, chat, match.group(1))
                return
            match = _GROUP_COMPACT_RE.fullmatch(path)
            if match:
                group_compact(self, chat, match.group(1))
                return
            if path.startswith("/api/conversations"):
                self._json(404, {"error": "conversation not found"})
                return
            if path.startswith("/api/traces"):
                self._json(404, {"error": "trace not found"})
                return
            self._send(405, b"method not allowed", "text/plain; charset=utf-8")

        def do_DELETE(self) -> None:
            path = urlparse(self.path).path
            match = _BOT_KEY_GRANT_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_key_grant_delete(
                    self,
                    vault_svc.root,
                    vault_svc,
                    match.group(1),
                    match.group(2),
                    match.group(3),
                )
                return
            match = _BOT_KEY_RE.fullmatch(path)
            if match:
                if vault_svc is None:
                    self._json(503, {"error": "vault unavailable"})
                    return
                vault_api.bot_key_delete(
                    self, vault_svc.root, vault_svc, match.group(1), match.group(2)
                )
                return
            if path.startswith("/api/conversations"):
                self._json(404, {"error": "conversation not found"})
                return
            match = _BOT_COMMAND_RULES_RE.fullmatch(path)
            if match:
                command_approval_api.command_rules_delete(self, Path(facade.thyca_dir), match.group(1))
                return
            if path.startswith("/api/bots/"):
                self._json(404, {"error": "bot not found"})
                return
            match = _GROUP_RE.fullmatch(path)
            if match:
                group_delete(self, chat, match.group(1))
                return
            self._json(404, {"error": "conversation not found"})

        def log_message(self, format: str, *args: object) -> None:
            return

        def _memory_post(self, kind: str) -> None:
            def run(payload: dict) -> None:
                status, body = memory_endpoint(facade, kind, payload)
                self._json(status, body)

            _with_json(self, run)

        def _stats(self, bot_id: str | None = None) -> None:
            try:
                stats = facade.stats() if bot_id is None else facade.stats(bot_id=bot_id)
                payload = asdict(stats)
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            except Exception:
                traceback.print_exc(file=sys.stderr)
                body = json.dumps({"error": "memory stats unavailable"}).encode("utf-8")
                self._send(503, body, "application/json; charset=utf-8")
                return
            self._send(200, body, "application/json; charset=utf-8")

        def _trace_stats(self, query: str) -> None:
            app = self._chat()
            if app is None:
                return
            try:
                self._json(200, trace_stats_payload(app, query))
            except Exception:
                traceback.print_exc(file=sys.stderr)
                self._json(503, {"error": "trace unavailable"})

        def _trace_list(self, query: str) -> None:
            app = self._chat()
            if app is None:
                return
            try:
                self._json(200, trace_list_payload(app, query))
            except Exception:
                traceback.print_exc(file=sys.stderr)
                self._json(503, {"error": "trace unavailable"})

        def _trace_detail(self, ref: ConversationRef, turn_index: str) -> None:
            app = self._chat()
            if app is None:
                return
            idx = int(turn_index)

            try:
                self._json(200, trace_detail_payload_ref(app, ref, idx))
            except ConversationNotFound:
                self._json(404, {"error": "conversation not found"})
            except ConversationCorrupt:
                self._json(503, {"error": "conversation unreadable"})
            except ConversationStoreError as exc:
                if getattr(exc, "scope", "global") == "local":
                    self._json(404, {"error": "conversation not found"})
                else:
                    self._json(503, {"error": "conversation unavailable"})
            except TraceExecutionError:
                self._json(503, {"error": "trace unavailable"})
            except ValueError:
                self._json(404, {"error": "trace not found"})
            except Exception:
                traceback.print_exc(file=sys.stderr)
                self._json(503, {"error": "trace unavailable"})

        def _stream_headers(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-transform")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()

        def _chat(self) -> ChatApp | None:
            if chat is None:
                self._json(404, {"error": "chat unavailable"})
                return None
            return chat

        def _read_json(self) -> dict:
            raw = self._read_body()
            if not raw.strip():
                raise ValueError("empty body")
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("invalid json") from exc
            if not isinstance(payload, dict):
                raise ValueError("invalid json")
            return payload

        def _read_body(self) -> bytes:
            raw_len = self.headers.get("Content-Length", "0")
            try:
                length = int(raw_len)
            except ValueError as exc:
                raise ValueError("invalid length") from exc
            if length < 0 or length > _body_cap():
                raise ValueError("invalid length")
            return self.rfile.read(length) if length else b""

        def _static(self, url_path: str) -> None:
            target = safe_file(webui, url_path)
            if target is None:
                self._send(404, b"not found", "text/plain; charset=utf-8")
                return
            data = target.read_bytes()
            self._send(200, data, content_type(target))

        def _json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                return

    return Handler
