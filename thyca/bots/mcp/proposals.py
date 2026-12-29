"""Per-bot MCP proposals: validate, approve with bundled shares, and deny."""
from __future__ import annotations

from typing import TYPE_CHECKING

from thyca.bots.mcp.config import (
    _SERVER_NAME_RE,
    BotMcpError,
    bot_mcp_to_public_dict,
    mcp_path,
    read_bot_mcp,
    write_bot_mcp,
)
from thyca.bots.mcp.requests import McpRequest
from thyca.configs import McpServerCfg
from thyca.vault import (
    SecretGrant,
    VaultLockedError,
    extract_handles,
    format_handle,
    target_matches,
)
from thyca.vault.service import MAX_TTL_SECONDS

if TYPE_CHECKING:
    from thyca.bots.mcp.service import BotMcpService


class BotMcpProposals:
    def __init__(self, service: BotMcpService) -> None:
        self._service = service
        self._root = service._root
        self._bots = service._bots
        self._vault = service._vault
        self._mcp_requests = service._mcp_requests
        self._mcp_op_lock = service._mcp_op_lock
        self._bot_server_statuses = service._bot_server_statuses
        self._stderr = service._stderr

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
                    self._service.sync_bot_mcp()
                except Exception as exc:
                    print(
                        f"warning: sync_bot_mcp failed after rollback of {request_id}: {type(exc).__name__}",
                        file=self._stderr,
                    )
            raise

        sync_error: str | None = None
        try:
            self._service.sync_bot_mcp()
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
