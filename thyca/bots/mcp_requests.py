"""Pending per-bot MCP approval request store (``<root>/mcp_requests.json``, mode 0600).

Bots never write ``bots/<bot_id>/mcp.json`` directly. Instead, a bot submits an
immutable proposal here and posts an ``mcp_approval`` card in its DM. Only an
explicit user approval via the loopback HTTP endpoint applies the proposal (and
any bundled Vault key share grants) atomically.
"""
from __future__ import annotations

import json
import secrets
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from thyca.bots.mcp_config import _SERVER_NAME_RE, BotMcpError, _parse_servers
from thyca.bots.settings import _check_bot_id
from thyca.configs import atomic_write_text
from thyca.vault import has_handles

MCP_REQUESTS_FILENAME = "mcp_requests.json"
MCP_ACTIONS = frozenset({"upsert", "remove"})
MCP_REQUEST_STATUSES = frozenset({"waiting", "approved", "denied", "cancelled"})


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class McpRequest:
    """One immutable per-bot MCP proposal awaiting or resolved by the user."""

    request_id: str
    proposer_bot_id: str
    target_bot_id: str
    action: str
    server_name: str
    command: str
    args: tuple[str, ...]
    env: dict[str, str]
    bundled_shares: tuple[dict[str, object], ...]
    reason: str
    origin_window: str
    dm_window: str
    status: str
    created_at: str
    resolved_at: str | None = None
    result_summary: dict[str, object] | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "request_id": self.request_id,
            "proposer_bot_id": self.proposer_bot_id,
            "target_bot_id": self.target_bot_id,
            "action": self.action,
            "server_name": self.server_name,
            "command": self.command,
            "args": list(self.args),
            "env": dict(self.env),
            "bundled_shares": [dict(item) for item in self.bundled_shares],
            "reason": self.reason,
            "origin_window": self.origin_window,
            "dm_window": self.dm_window,
            "status": self.status,
            "created_at": self.created_at,
            "resolved_at": self.resolved_at,
            "result_summary": dict(self.result_summary) if self.result_summary is not None else None,
        }

    def to_public_dict(self) -> dict[str, object]:
        """Public wire view: preserve ``{{key:...}}`` handles and mask raw env values."""
        data = self.to_dict()
        data["env"] = {
            k: (v if (not v or has_handles(v)) else "")
            for k, v in self.env.items()
        }
        return data

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> McpRequest:
        return cls(
            request_id=str(raw["request_id"]),
            proposer_bot_id=str(raw["proposer_bot_id"]),
            target_bot_id=str(raw["target_bot_id"]),
            action=str(raw["action"]),
            server_name=str(raw["server_name"]),
            command=str(raw.get("command") or ""),
            args=tuple(str(a) for a in (raw.get("args") or ())),
            env={str(k): str(v) for k, v in (raw.get("env") or {}).items()},
            bundled_shares=tuple(dict(item) for item in (raw.get("bundled_shares") or ())),
            reason=str(raw.get("reason") or ""),
            origin_window=str(raw.get("origin_window") or ""),
            dm_window=str(raw.get("dm_window") or ""),
            status=str(raw.get("status") or "waiting"),
            created_at=str(raw.get("created_at") or ""),
            resolved_at=str(raw["resolved_at"]) if raw.get("resolved_at") is not None else None,
            result_summary=dict(raw["result_summary"]) if isinstance(raw.get("result_summary"), dict) else None,
        )


class McpRequestStore:
    """Thread-safe, symlink-checked JSON store for per-bot MCP approval requests."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)
        self._path = self._root / MCP_REQUESTS_FILENAME
        self._lock = threading.Lock()

    def _read_all_unlocked(self) -> dict[str, dict[str, Any]]:
        target = self._path
        try:
            if target.is_symlink():
                raise BotMcpError("mcp requests store unavailable")
            if not target.exists():
                return {}
            if not target.is_file():
                raise BotMcpError("mcp requests store unavailable")
            raw = target.read_text(encoding="utf-8")
        except BotMcpError:
            raise
        except (OSError, UnicodeDecodeError) as exc:
            raise BotMcpError("mcp requests store unavailable") from exc
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BotMcpError("mcp requests store invalid JSON") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("requests"), dict):
            raise BotMcpError("mcp requests store invalid structure")
        return {
            str(k): dict(v)
            for k, v in payload["requests"].items()
            if isinstance(v, dict)
        }

    def _write_all_unlocked(self, records: dict[str, dict[str, Any]]) -> None:
        target = self._path
        try:
            if target.is_symlink():
                raise BotMcpError("mcp requests store unavailable")
            text = json.dumps({"requests": records}, ensure_ascii=False, indent=2) + "\n"
            atomic_write_text(target, text, mode=0o600)
        except BotMcpError:
            raise
        except Exception as exc:
            raise BotMcpError("cannot save mcp requests store") from exc

    def create(
        self,
        *,
        proposer_bot_id: str,
        target_bot_id: str,
        action: str,
        server_name: str,
        command: str = "",
        args: list[str] | tuple[str, ...] = (),
        env: dict[str, str] | None = None,
        bundled_shares: list[dict[str, object]] | tuple[dict[str, object], ...] = (),
        reason: str,
        origin_window: str,
        dm_window: str,
    ) -> McpRequest:
        """Validate and persist a new waiting MCP proposal."""
        _check_bot_id(proposer_bot_id)
        _check_bot_id(target_bot_id)
        if action not in MCP_ACTIONS:
            raise BotMcpError(f"invalid action: {action!r}")
        if not isinstance(server_name, str) or not _SERVER_NAME_RE.fullmatch(server_name) or "__" in server_name:
            raise BotMcpError(f"invalid MCP server name: {server_name!r}")
        clean_reason = str(reason or "").strip()[:500]
        if not clean_reason:
            raise BotMcpError("reason is required")

        norm_command = ""
        norm_args: tuple[str, ...] = ()
        norm_env: dict[str, str] = {}
        if action == "upsert":
            parsed = _parse_servers(
                {
                    server_name: {
                        "command": command,
                        "args": list(args),
                        "env": dict(env or {}),
                    }
                }
            )[server_name]
            norm_command = parsed.command
            norm_args = tuple(parsed.args)
            norm_env = dict(parsed.env)

        req = McpRequest(
            request_id=f"mcp-{secrets.token_hex(6)}",
            proposer_bot_id=proposer_bot_id,
            target_bot_id=target_bot_id,
            action=action,
            server_name=server_name,
            command=norm_command,
            args=norm_args,
            env=norm_env,
            bundled_shares=tuple(dict(item) for item in bundled_shares),
            reason=clean_reason,
            origin_window=str(origin_window or ""),
            dm_window=str(dm_window or ""),
            status="waiting",
            created_at=_utc_now_iso(),
        )
        with self._lock:
            records = self._read_all_unlocked()
            records[req.request_id] = req.to_dict()
            self._write_all_unlocked(records)
        return req

    def get(self, request_id: str) -> McpRequest | None:
        if not isinstance(request_id, str) or not request_id.strip():
            return None
        with self._lock:
            records = self._read_all_unlocked()
        raw = records.get(request_id.strip())
        return McpRequest.from_dict(raw) if raw is not None else None

    def resolve(
        self,
        request_id: str,
        *,
        proposer_bot_id: str,
        status: str,
        result_summary: dict[str, object] | None = None,
    ) -> McpRequest:
        """Transition a waiting proposal owned by ``proposer_bot_id`` to a terminal status."""
        if status not in MCP_REQUEST_STATUSES or status == "waiting":
            raise BotMcpError(f"invalid resolution status: {status!r}")
        with self._lock:
            records = self._read_all_unlocked()
            raw = records.get(request_id)
            if raw is None:
                raise BotMcpError(f"unknown MCP request: {request_id}")
            req = McpRequest.from_dict(raw)
            if req.proposer_bot_id != proposer_bot_id:
                raise BotMcpError(f"MCP request {request_id} does not belong to {proposer_bot_id}")
            if req.status != "waiting":
                raise BotMcpError(f"MCP request {request_id} is already {req.status}")
            updated = McpRequest(
                request_id=req.request_id,
                proposer_bot_id=req.proposer_bot_id,
                target_bot_id=req.target_bot_id,
                action=req.action,
                server_name=req.server_name,
                command=req.command,
                args=req.args,
                env=dict(req.env),
                bundled_shares=req.bundled_shares,
                reason=req.reason,
                origin_window=req.origin_window,
                dm_window=req.dm_window,
                status=status,
                created_at=req.created_at,
                resolved_at=_utc_now_iso(),
                result_summary=dict(result_summary) if result_summary is not None else None,
            )
            records[request_id] = updated.to_dict()
            self._write_all_unlocked(records)
        return updated

    def update_result_summary(
        self, request_id: str, result_summary: dict[str, object]
    ) -> None:
        """Update the persisted result summary of an already-resolved request."""
        with self._lock:
            records = self._read_all_unlocked()
            raw = records.get(request_id)
            if raw is None:
                return
            raw["result_summary"] = dict(result_summary)
            records[request_id] = raw
            self._write_all_unlocked(records)

    def cancel(self, request_id: str) -> bool:
        with self._lock:
            records = self._read_all_unlocked()
            raw = records.get(request_id)
            if raw is None or raw.get("status") != "waiting":
                return False
            raw["status"] = "cancelled"
            raw["resolved_at"] = _utc_now_iso()
            records[request_id] = raw
            self._write_all_unlocked(records)
        return True

    def cancel_for_bot(self, bot_id: str) -> int:
        with self._lock:
            records = self._read_all_unlocked()
            count = 0
            now = _utc_now_iso()
            for raw in records.values():
                if raw.get("status") != "waiting":
                    continue
                if raw.get("proposer_bot_id") == bot_id or raw.get("target_bot_id") == bot_id:
                    raw["status"] = "cancelled"
                    raw["resolved_at"] = now
                    count += 1
            if count:
                self._write_all_unlocked(records)
        return count

    def list_for_proposer(
        self, proposer_bot_id: str
    ) -> tuple[list[dict[str, object]], dict[str, dict[str, object]]]:
        """Return ``(pending_requests, request_states)`` for DM card hydration."""
        with self._lock:
            records = self._read_all_unlocked()
        pending: list[dict[str, object]] = []
        states: dict[str, dict[str, object]] = {}
        for raw in records.values():
            if raw.get("proposer_bot_id") != proposer_bot_id:
                continue
            req = McpRequest.from_dict(raw)
            states[req.request_id] = {
                "status": req.status,
                "result": req.result_summary,
                "target_bot_id": req.target_bot_id,
                "server_name": req.server_name,
                "action": req.action,
                "bundled_shares": [dict(item) for item in req.bundled_shares],
            }
            if req.status == "waiting":
                pending.append(req.to_public_dict())
        return pending, states
