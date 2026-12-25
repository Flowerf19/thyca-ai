"""HTTP endpoints for Vault lifecycle, per-bot Keyring/Share/Key Box, and per-bot MCP."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from thyca.bots.mcp_config import (
    BotMcpError,
    BotMcpSecretMoveError,
    bot_mcp_to_public_dict,
    parse_bot_mcp_payload,
    read_bot_mcp,
    write_bot_mcp,
)
from thyca.bots.mcp_requests import McpRequestStore
from thyca.bots.registry import BotRegistry, RegistryError
from thyca.serve.errors import _with_json
from thyca.serve.secret_move import _key_may_move
from thyca.vault import (
    KeyAccessDeniedError,
    KeyExpiredError,
    KeyNotFoundError,
    KeyTargetDeniedError,
    VaultAuthError,
    VaultCorruptError,
    VaultError,
    VaultLockedError,
    VaultService,
)


def _vault_error_status(exc: VaultError) -> int:
    if isinstance(exc, VaultLockedError):
        return 423
    if isinstance(exc, VaultAuthError):
        return 401
    if isinstance(exc, KeyNotFoundError):
        return 404
    if isinstance(exc, (KeyAccessDeniedError, KeyTargetDeniedError)):
        return 403
    if isinstance(exc, KeyExpiredError):
        return 410
    if isinstance(exc, VaultCorruptError):
        return 500
    return 400


def _send_vault_error(handler: Any, exc: VaultError) -> None:
    handler._json(_vault_error_status(exc), {"error": str(exc), "code": exc.code})


def _require_bot(root: Path, bot_id: str) -> None:
    BotRegistry(root).require(bot_id)


def _read_optional_json(handler: Any) -> dict | None:
    try:
        raw = handler._read_body()
    except ValueError as exc:
        handler._json(400, {"error": str(exc)})
        return None
    if not raw.strip():
        return {}
    try:
        import json  # noqa: PLC0415 -- reason: local parse for optional-body lock endpoint

        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        handler._json(400, {"error": "invalid json"})
        return None
    if not isinstance(payload, dict):
        handler._json(400, {"error": "invalid json"})
        return None
    return payload


def vault_status_get(handler: Any, vault: VaultService) -> None:
    try:
        handler._json(200, vault.status().to_dict())
    except VaultError as exc:
        _send_vault_error(handler, exc)


def vault_unlock_post(handler: Any, vault: VaultService) -> None:
    def run(payload: dict) -> None:
        passphrase = payload.get("passphrase")
        try:
            status = vault.unlock(passphrase, wait_listeners=False)
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, status.to_dict())

    _with_json(handler, run)


def vault_lock_post(handler: Any, vault: VaultService) -> None:
    payload = _read_optional_json(handler)
    if payload is None:
        return
    try:
        vault.lock(reason="manual")
        status = vault.status()
    except VaultError as exc:
        _send_vault_error(handler, exc)
        return
    handler._json(200, status.to_dict())


def vault_passphrase_post(handler: Any, vault: VaultService) -> None:
    def run(payload: dict) -> None:
        current = payload.get("current_passphrase")
        new_pass = payload.get("new_passphrase")
        try:
            status = vault.change_passphrase(current, new_pass)
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, status.to_dict())

    _with_json(handler, run)


def vault_settings_post(handler: Any, vault: VaultService) -> None:
    def run(payload: dict) -> None:
        if "auto_lock_s" not in payload and "autoLockS" not in payload:
            handler._json(400, {"error": "auto_lock_s is required"})
            return
        raw = payload["auto_lock_s"] if "auto_lock_s" in payload else payload["autoLockS"]
        try:
            status = vault.update_settings(auto_lock_s=raw)
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, status.to_dict())

    _with_json(handler, run)


def vault_reset_post(handler: Any, vault: VaultService) -> None:
    def run(payload: dict) -> None:
        if payload.get("confirm") != "RESET_VAULT":
            handler._json(
                400,
                {"error": "reset requires confirm == 'RESET_VAULT'", "code": "vault_error"},
            )
            return
        try:
            status = vault.reset()
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, status.to_dict())

    _with_json(handler, run)


def bot_keys_get(handler: Any, root: Path, vault: VaultService, bot_id: str) -> None:
    try:
        _require_bot(root, bot_id)
        data = vault.list_bot_keys(bot_id)
    except RegistryError as exc:
        handler._json(404, {"error": str(exc)})
        return
    except VaultError as exc:
        _send_vault_error(handler, exc)
        return
    handler._json(200, data)


def bot_keys_post(handler: Any, root: Path, vault: VaultService, bot_id: str) -> None:
    def run(payload: dict) -> None:
        try:
            _require_bot(root, bot_id)
            key_id = payload.get("key_id")
            value = payload.get("value")
            targets = payload.get("targets")
            if not isinstance(targets, list):
                raise VaultError("targets must be a list of strings")
            stored = vault.put_bot_key(
                bot_id,
                key_id,
                value,
                label=str(payload.get("label") or ""),
                targets=targets,
                storage=str(payload.get("storage") or "vault"),
                ttl_mode=str(payload.get("ttl_mode") or "persistent"),
                ttl_seconds=payload.get("ttl_seconds"),
            )
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except ValueError as exc:
            handler._json(400, {"error": str(exc), "code": "vault_error"})
            return
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, stored)

    _with_json(handler, run)


def bot_key_delete(
    handler: Any, root: Path, vault: VaultService, bot_id: str, key_id: str
) -> None:
    try:
        _require_bot(root, bot_id)
        deleted = vault.delete_bot_key(bot_id, key_id)
    except RegistryError as exc:
        handler._json(404, {"error": str(exc)})
        return
    except VaultError as exc:
        _send_vault_error(handler, exc)
        return
    handler._json(
        200,
        {"ok": True, "deleted": deleted, "owner_bot_id": bot_id, "key_id": key_id},
    )


def bot_key_grants_post(
    handler: Any, root: Path, vault: VaultService, owner_bot_id: str, key_id: str
) -> None:
    def run(payload: dict) -> None:
        grantee = payload.get("grantee_bot_id")
        targets = payload.get("targets")
        try:
            _require_bot(root, owner_bot_id)
            if not isinstance(grantee, str) or not grantee:
                raise VaultError("grantee_bot_id is required")
            _require_bot(root, grantee)
            if not isinstance(targets, list):
                raise VaultError("targets must be a list of strings")
            grant = vault.grant_share(
                owner_bot_id,
                key_id,
                grantee,
                targets=targets,
                ttl_seconds=payload.get("ttl_seconds"),
                granted_by="user",
            )
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except ValueError as exc:
            handler._json(400, {"error": str(exc), "code": "vault_error"})
            return
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, grant)

    _with_json(handler, run)


def bot_key_grant_delete(
    handler: Any,
    root: Path,
    vault: VaultService,
    owner_bot_id: str,
    key_id: str,
    grantee_bot_id: str,
) -> None:
    try:
        _require_bot(root, owner_bot_id)
        revoked = vault.revoke_share(owner_bot_id, key_id, grantee_bot_id)
    except RegistryError as exc:
        handler._json(404, {"error": str(exc)})
        return
    except VaultError as exc:
        _send_vault_error(handler, exc)
        return
    handler._json(
        200,
        {
            "ok": True,
            "revoked": revoked,
            "owner_bot_id": owner_bot_id,
            "key_id": key_id,
            "grantee_bot_id": grantee_bot_id,
        },
    )


def bot_key_fulfill_post(
    handler: Any, root: Path, vault: VaultService, bot_id: str
) -> None:
    def run(payload: dict) -> None:
        request_id = payload.get("request_id")
        value = payload.get("value")
        targets = payload.get("targets")
        try:
            _require_bot(root, bot_id)
            if not isinstance(request_id, str) or not request_id:
                raise VaultError("request_id is required")
            if targets is not None and not isinstance(targets, list):
                raise VaultError("targets must be a list of strings")
            result = vault.fulfill_key_request(
                bot_id=bot_id,
                request_id=request_id,
                value=value,
                targets=targets,
                storage=str(payload.get("storage") or "vault"),
                ttl_mode=str(payload.get("ttl_mode") or "persistent"),
                ttl_seconds=payload.get("ttl_seconds"),
            )
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except ValueError as exc:
            handler._json(400, {"error": str(exc), "code": "vault_error"})
            return
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, result)

    _with_json(handler, run)


def bot_key_deny_post(
    handler: Any, root: Path, vault: VaultService, bot_id: str
) -> None:
    def run(payload: dict) -> None:
        request_id = payload.get("request_id")
        try:
            _require_bot(root, bot_id)
            if not isinstance(request_id, str) or not request_id:
                raise VaultError("request_id is required")
            resolved = vault.deny_key_request(bot_id=bot_id, request_id=request_id)
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(
            200,
            {
                "ok": True,
                "request_id": resolved.request_id,
                "bot_id": resolved.bot_id,
                "key_id": resolved.key_id,
                "status": resolved.status,
            },
        )

    _with_json(handler, run)


def bot_share_approve_post(
    handler: Any, root: Path, vault: VaultService, owner_bot_id: str
) -> None:
    def run(payload: dict) -> None:
        request_id = payload.get("request_id")
        targets = payload.get("targets")
        try:
            _require_bot(root, owner_bot_id)
            if not isinstance(request_id, str) or not request_id:
                raise VaultError("request_id is required")
            if targets is not None and not isinstance(targets, list):
                raise VaultError("targets must be a list of strings")
            result = vault.approve_share_request(
                owner_bot_id=owner_bot_id,
                request_id=request_id,
                targets=targets,
                ttl_seconds=payload.get("ttl_seconds"),
            )
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except ValueError as exc:
            handler._json(400, {"error": str(exc), "code": "vault_error"})
            return
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(200, result)

    _with_json(handler, run)


def bot_share_deny_post(
    handler: Any, root: Path, vault: VaultService, owner_bot_id: str
) -> None:
    def run(payload: dict) -> None:
        request_id = payload.get("request_id")
        try:
            _require_bot(root, owner_bot_id)
            if not isinstance(request_id, str) or not request_id:
                raise VaultError("request_id is required")
            resolved = vault.deny_share_request(
                owner_bot_id=owner_bot_id, request_id=request_id
            )
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        handler._json(
            200,
            {
                "ok": True,
                "request_id": resolved.request_id,
                "owner_bot_id": resolved.owner_bot_id,
                "key_id": resolved.key_id,
                "grantee_bot_id": resolved.grantee_bot_id,
                "status": resolved.status,
            },
        )

    _with_json(handler, run)


def bot_mcp_get(handler: Any, root: Path, chat: Any, bot_id: str) -> None:
    try:
        if chat is not None and callable(getattr(chat, "bot_mcp", None)):
            payload = chat.bot_mcp(bot_id)
        else:
            _require_bot(root, bot_id)
            servers = read_bot_mcp(root, bot_id)
            pending, states = McpRequestStore(root).list_for_proposer(bot_id)
            payload = {
                "bot_id": bot_id,
                "mcpServers": bot_mcp_to_public_dict(servers),
                "statuses": {},
                "pending_requests": pending,
                "request_states": states,
            }
    except RegistryError as exc:
        handler._json(404, {"error": str(exc)})
        return
    except BotMcpError as exc:
        handler._json(400, {"error": str(exc)})
        return
    handler._json(200, payload)


def _mcp_move_password_ok(
    handler: Any, vault: VaultService | None, passphrase: object
) -> bool:
    if vault is not None:
        try:
            locked = vault.is_locked()
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return False
        if locked:
            handler._json(423, {
                "code": "vault_locked",
                "error": "két bí mật đang khóa; mở khóa két trước khi lưu cấu hình",
            })
            return False
    return _key_may_move(handler, vault, passphrase, mcp_only=True)


def bot_mcp_post(
    handler: Any,
    root: Path,
    chat: Any,
    bot_id: str,
    vault: VaultService | None = None,
) -> None:
    def run(payload: dict) -> None:
        try:
            if chat is not None and callable(getattr(chat, "update_bot_mcp", None)):
                try:
                    result = chat.update_bot_mcp(bot_id, payload)
                except BotMcpSecretMoveError:
                    if not _mcp_move_password_ok(
                        handler, vault, payload.get("passphrase")
                    ):
                        return
                    result = chat.update_bot_mcp(
                        bot_id, payload, allow_secret_move=True
                    )
            else:
                _require_bot(root, bot_id)
                if "mcpServers" not in payload:
                    raise BotMcpError("payload must include mcpServers")
                existing = read_bot_mcp(root, bot_id)
                try:
                    parsed = parse_bot_mcp_payload(payload["mcpServers"], existing)
                except BotMcpSecretMoveError:
                    if not _mcp_move_password_ok(
                        handler, vault, payload.get("passphrase")
                    ):
                        return
                    parsed = parse_bot_mcp_payload(
                        payload["mcpServers"], existing, allow_secret_move=True
                    )
                saved = write_bot_mcp(root, bot_id, parsed)
                result = {
                    "bot_id": bot_id,
                    "mcpServers": bot_mcp_to_public_dict(saved),
                    "statuses": {},
                }
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except BotMcpError as exc:
            handler._json(400, {"error": str(exc)})
            return
        handler._json(200, result)

    _with_json(handler, run)


def bot_mcp_approve_post(handler: Any, chat: Any, proposer_bot_id: str) -> None:
    def run(payload: dict) -> None:
        request_id = payload.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            handler._json(400, {"error": "request_id is required"})
            return
        if chat is None or not callable(getattr(chat, "approve_bot_mcp_request", None)):
            handler._json(503, {"error": "mcp approval unavailable"})
            return
        has_ttl = "ttl_seconds" in payload
        try:
            result = chat.approve_bot_mcp_request(
                proposer_bot_id,
                request_id.strip(),
                ttl_seconds=payload.get("ttl_seconds"),
                override_ttl=has_ttl,
            )
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except VaultError as exc:
            _send_vault_error(handler, exc)
            return
        except BotMcpError as exc:
            msg = str(exc)
            status = 404 if msg.startswith("unknown MCP request:") else 400
            handler._json(status, {"error": msg})
            return
        handler._json(200, result)

    _with_json(handler, run)


def bot_mcp_deny_post(handler: Any, chat: Any, proposer_bot_id: str) -> None:
    def run(payload: dict) -> None:
        request_id = payload.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            handler._json(400, {"error": "request_id is required"})
            return
        if chat is None or not callable(getattr(chat, "deny_bot_mcp_request", None)):
            handler._json(503, {"error": "mcp approval unavailable"})
            return
        try:
            result = chat.deny_bot_mcp_request(proposer_bot_id, request_id.strip())
        except RegistryError as exc:
            handler._json(404, {"error": str(exc)})
            return
        except BotMcpError as exc:
            msg = str(exc)
            status = 404 if msg.startswith("unknown MCP request:") else 400
            handler._json(status, {"error": msg})
            return
        handler._json(200, result)

    _with_json(handler, run)
