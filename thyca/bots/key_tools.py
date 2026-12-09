"""Per-bot Key Box and Owner/Share tools: ``request_key``, ``list_keys``, ``share_key``.

Identity comes strictly from the bound turn context (``BotTurnContext`` /
``current_bot_id``), never from model arguments. Secrets never enter chat
messages, transcripts, or tool return values: agents receive only opaque
handles (``{{key:<key_id>}}`` or ``{{key:<owner>/<key_id>}}``).
"""
from __future__ import annotations

import json

from thyca.bots.context import current_bot_turn_context
from thyca.memories.identity import current_bot_id
from thyca.tools.registry import ToolRegistry, ToolSpec
from thyca.vault import VaultError, format_handle, normalize_targets

GROUP_KEY_WAIT_STATUS = "Đang chờ cấp chìa khóa."
GROUP_SHARE_WAIT_STATUS = "Đang chờ duyệt chia sẻ chìa khóa."


def _sender_and_room() -> tuple[str | None, str]:
    ctx = current_bot_turn_context()
    sender = ctx.sender_id if ctx is not None else current_bot_id()
    room = ctx.room_id if ctx is not None else ""
    return sender, room


def register_key_tools(registry: ToolRegistry, deps) -> None:
    """Register ``request_key``, ``list_keys``, and ``share_key``."""
    for spec in (_request_key_spec(deps), _list_keys_spec(deps), _share_key_spec(deps)):
        if registry.get(spec.name) is None:
            registry.register(spec)


def _request_key_spec(deps) -> ToolSpec:
    async def handler(args: dict) -> str:
        sender, origin = _sender_and_room()
        if not sender:
            return "denied: request_key requires an in-flight bot turn"
        vault = getattr(deps, "vault", None)
        if vault is None:
            return "request_key failed: vault unavailable"
        key_id = args.get("key_id")
        label = args.get("label") or key_id
        reason = args.get("reason")
        raw_targets = args.get("targets")
        if not isinstance(key_id, str) or not key_id.strip():
            return "missing argument: key_id"
        if not isinstance(reason, str) or not reason.strip():
            return "missing argument: reason"
        if not isinstance(raw_targets, list) or not raw_targets:
            return "invalid argument: targets (need non-empty list, e.g. ['mcp:discord'])"
        try:
            targets = normalize_targets(raw_targets)
        except ValueError as exc:
            return f"invalid argument: {exc}"

        cli_prompt = getattr(deps, "cli_key_prompt", None)
        if callable(cli_prompt):
            prompted = cli_prompt(
                bot_id=sender,
                key_id=key_id.strip(),
                label=str(label).strip(),
                reason=reason.strip(),
                targets=targets,
            )
            if prompted is not None:
                if prompted.get("denied"):
                    return json.dumps(
                        {"ok": False, "status": "denied", "key_id": key_id.strip()},
                        ensure_ascii=False,
                    )
                try:
                    stored = vault.put_bot_key(
                        sender,
                        key_id.strip(),
                        str(prompted["value"]),
                        label=str(label).strip(),
                        targets=prompted.get("targets") or targets,
                        storage=str(prompted.get("storage", "vault")),
                        ttl_mode=str(prompted.get("ttl_mode", "persistent")),
                        ttl_seconds=prompted.get("ttl_seconds"),
                    )
                except (VaultError, ValueError) as exc:
                    return f"request_key failed: {exc}"
                return json.dumps(
                    {
                        "ok": True,
                        "status": "fulfilled",
                        "key_id": stored["key_id"],
                        "handle": stored["handle"],
                        "targets": stored["targets"],
                        "storage": stored["storage"],
                    },
                    ensure_ascii=False,
                )

        if deps.dm_resolve is None or deps.dm_card_post is None:
            return "request_key failed: Key Box DM card delivery is unavailable here"
        dm_id = deps.dm_resolve(sender)
        if not dm_id:
            return "request_key failed: could not resolve own DM"
        try:
            req = vault.create_key_request(
                bot_id=sender,
                key_id=key_id.strip(),
                label=str(label).strip(),
                reason=reason.strip(),
                suggested_targets=targets,
                origin_window=origin or dm_id,
                dm_window=dm_id,
            )
        except (VaultError, ValueError) as exc:
            return f"request_key failed: {exc}"

        card = {
            "type": "key_box",
            "request_id": req.request_id,
            "bot_id": sender,
            "key_id": req.key_id,
            "label": req.label,
            "reason": req.reason,
            "targets": list(req.suggested_targets),
            "title": f"Cấp chìa khóa: {req.label}",
        }
        try:
            posted = deps.dm_card_post(sender, card)
        except Exception as exc:
            vault.cancel_key_request(req.request_id)
            return f"request_key failed: card delivery error: {type(exc).__name__}"
        if not isinstance(posted, dict) or posted.get("ok") is not True:
            vault.cancel_key_request(req.request_id)
            return f"request_key failed: card delivery refused: {posted}"
        if origin and origin != dm_id and deps.room_post is not None:
            try:
                deps.room_post(sender, GROUP_KEY_WAIT_STATUS, origin)
            except Exception:
                pass
        return json.dumps(
            {
                "ok": True,
                "request_id": req.request_id,
                "key_id": req.key_id,
                "handle": format_handle(req.key_id),
                "status": "waiting",
                "waiting_for_user": True,
            },
            ensure_ascii=False,
        )

    return ToolSpec(
        name="request_key",
        description=(
            "Open a secure Key Box in YOUR OWN private DM so the user can enter "
            "an API key or token that you own. Never ask the user to paste raw keys "
            "into plain chat. Give key_id (lowercase slug like 'discord_token'), "
            "label, reason, and allowed targets (e.g. ['mcp:discord'] or ['tool:github__list']). "
            "After the user submits the Key Box, pass the opaque handle {{key:<key_id>}} "
            "into tool arguments; ToolGateway unlocks it on your behalf. After calling "
            "this tool, end your turn briefly while waiting for the user."
        ),
        parameters={
            "type": "object",
            "properties": {
                "key_id": {"type": "string"},
                "label": {"type": "string"},
                "reason": {"type": "string"},
                "targets": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["key_id", "reason", "targets"],
            "additionalProperties": False,
        },
        handler=handler,
    )


def _list_keys_spec(deps) -> ToolSpec:
    async def handler(_args: dict) -> str:
        sender, _ = _sender_and_room()
        if not sender:
            return "denied: list_keys requires an in-flight bot turn"
        vault = getattr(deps, "vault", None)
        if vault is None:
            return "list_keys failed: vault unavailable"
        try:
            listing = vault.list_bot_keys(sender)
        except VaultError as exc:
            return f"list_keys failed: {exc}"
        return json.dumps(listing, ensure_ascii=False)

    return ToolSpec(
        name="list_keys",
        description=(
            "List metadata and opaque handles for keys you OWN ({{key:<key_id>}}) "
            "and keys SHARED with you ({{key:<owner>/<key_id>}}), including allowed "
            "targets and expiry. Never returns raw secret values."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        handler=handler,
        parallel_safe=True,
    )


def _share_key_spec(deps) -> ToolSpec:
    async def handler(args: dict) -> str:
        sender, origin = _sender_and_room()
        if not sender:
            return "denied: share_key requires an in-flight bot turn"
        vault = getattr(deps, "vault", None)
        if vault is None:
            return "share_key failed: vault unavailable"
        key_id = args.get("key_id")
        grantee = args.get("grantee_bot_id")
        reason = args.get("reason")
        raw_targets = args.get("targets")
        ttl_seconds = args.get("ttl_seconds")
        if not isinstance(key_id, str) or not key_id.strip():
            return "missing argument: key_id"
        if not isinstance(grantee, str) or not grantee.strip():
            return "missing argument: grantee_bot_id"
        if not isinstance(reason, str) or not reason.strip():
            return "missing argument: reason"
        if not isinstance(raw_targets, list) or not raw_targets:
            return "invalid argument: targets (need non-empty list)"
        grantee_clean = grantee.strip()
        if deps.bots is not None and not deps.bots.exists(grantee_clean):
            return f"share_key failed: unknown bot {grantee_clean!r}"
        if deps.dm_resolve is None or deps.dm_card_post is None:
            return "share_key failed: DM approval card delivery is unavailable here"
        dm_id = deps.dm_resolve(sender)
        if not dm_id:
            return "share_key failed: could not resolve own DM"
        try:
            targets = normalize_targets(raw_targets)
            req = vault.create_share_request(
                owner_bot_id=sender,
                key_id=key_id.strip(),
                grantee_bot_id=grantee_clean,
                proposed_targets=targets,
                proposed_ttl_s=ttl_seconds,
                reason=reason.strip(),
                origin_window=origin or dm_id,
                dm_window=dm_id,
            )
        except (VaultError, ValueError) as exc:
            return f"share_key failed: {exc}"

        card = {
            "type": "key_share_approval",
            "request_id": req.request_id,
            "owner_bot_id": sender,
            "key_id": req.key_id,
            "grantee_bot_id": req.grantee_bot_id,
            "targets": list(req.proposed_targets),
            "ttl_seconds": req.proposed_ttl_s,
            "reason": req.reason,
            "title": f"Cho phép chia sẻ chìa khóa {req.key_id} cho {req.grantee_bot_id}?",
        }
        try:
            posted = deps.dm_card_post(sender, card)
        except Exception as exc:
            vault.cancel_share_request(req.request_id)
            return f"share_key failed: card delivery error: {type(exc).__name__}"
        if not isinstance(posted, dict) or posted.get("ok") is not True:
            vault.cancel_share_request(req.request_id)
            return f"share_key failed: card delivery refused: {posted}"
        if origin and origin != dm_id and deps.room_post is not None:
            try:
                deps.room_post(sender, GROUP_SHARE_WAIT_STATUS, origin)
            except Exception:
                pass
        return json.dumps(
            {
                "ok": True,
                "request_id": req.request_id,
                "owner_bot_id": sender,
                "key_id": req.key_id,
                "grantee_bot_id": req.grantee_bot_id,
                "shared_handle": format_handle(req.key_id, sender),
                "status": "waiting",
                "waiting_for_user": True,
            },
            ensure_ascii=False,
        )

    return ToolSpec(
        name="share_key",
        description=(
            "Propose sharing use-only access to ONE of YOUR OWN keys with another "
            "team bot. Only the owner of a key can propose sharing it (grantees "
            "cannot re-share). Sends an approval card to the user in your DM; "
            "no access is granted until the user explicitly approves. Once approved, "
            "the grantee uses handle {{key:<your_bot_id>/<key_id>}} within the "
            "approved targets."
        ),
        parameters={
            "type": "object",
            "properties": {
                "key_id": {"type": "string"},
                "grantee_bot_id": {"type": "string"},
                "targets": {"type": "array", "items": {"type": "string"}},
                "reason": {"type": "string"},
                "ttl_seconds": {"type": "integer"},
            },
            "required": ["key_id", "grantee_bot_id", "targets", "reason"],
            "additionalProperties": False,
        },
        handler=handler,
    )
