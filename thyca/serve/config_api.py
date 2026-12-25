"""Config/onboarding/provider endpoints (split from server.py).

Functions take the handler duck-typed (``_json`` / ``_read_json``) plus the
config file path, so this module never imports the handler class.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets as _secrets
import sys
import traceback
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from thyca import __version__
from thyca.bots.registry import BotRegistry
from thyca.configs import (
    DEFAULT_PROVIDER_API,
    PROVIDER_APIS,
    ConfigError,
    KeyAddressError,
    _parse_dict,
    atomic_write_text,
    bind_stored_keys,
    config_path,
    config_schema,
    load,
    merge_saved_keys,
    merge_saved_mcp_env,
    moved_key_providers,
    readable_provider_key,
    resolve_model_base_url,
    same_address,
    save,
    stored_env_moves,
    stored_key_moves,
)
from thyca.configs.coordination import CoordinationError, hold
from thyca.serve.errors import _with_json
from thyca.serve.secret_move import _key_may_move
from thyca.vault import VaultCorruptError, VaultError, VaultLockedError
from thyca.vault.handles import has_handles

if TYPE_CHECKING:
    from thyca.vault import VaultService


def _config_values(cfg) -> dict:
    """Config as UI values; provider API keys and raw MCP env values never leave the server."""
    values = cfg.to_dict()
    providers = values.get("providers")
    if isinstance(providers, dict):
        for entry in providers.values():
            if isinstance(entry, dict):
                entry["apiKey"] = ""
    servers = values.get("mcpServers")
    if isinstance(servers, dict):
        for server in servers.values():
            env = server.get("env") if isinstance(server, dict) else None
            if isinstance(env, dict):
                for key, val in list(env.items()):
                    if isinstance(val, str) and val and not has_handles(val):
                        env[key] = ""
    return values


def _config_meta(cfg, vault: VaultService | None = None) -> dict:
    """Non-secret status the settings panel can show (validity via verify)."""
    presence = vault.provider_key_presence() if vault is not None else {}
    unlocked = vault is not None and not vault.is_locked()
    stored = {
        pid: bool(entry.apiKey) or (
            bool(presence.get(pid))
            and (not unlocked or readable_provider_key(vault, pid) is not None)
        )
        for pid, entry in cfg.providers.items()
    }
    return {
        "hasApiKey": bool(stored.get(cfg.defaultProvider, False)),
        "providers": stored,
    }


def _parse_config_payload(payload: dict, cfg):

    return _parse_dict(merge_saved_mcp_env(merge_saved_keys(payload, cfg), cfg))


def _load_config(config_file: Path | None, *, vault: VaultService | None = None):
    try:
        return load(config_file, vault=vault) if config_file else load(vault=vault)
    except (ConfigError, VaultCorruptError):
        return None


def config_status(
    handler,
    config_file: Path | None,
    vault: VaultService | None = None,
) -> None:
    from thyca.app.onboarding import provider_ready  # noqa: PLC0415 -- reason: serve/ lazy app import boundary

    vault_info: dict | None = None
    locked = False
    if vault is not None:
        try:
            st = vault.status()
            vault_info = st.to_dict()
            locked = st.locked
        except VaultError:
            handler._json(503, {"error": "vault unavailable"})
            return
    if locked:
        ready = False
    else:
        cfg = _load_config(config_file, vault=vault)
        ready = cfg is not None and provider_ready(cfg)
    body: dict = {"ready": ready, "version": __version__}
    if vault_info is not None:
        body["vault"] = vault_info
    handler._json(200, body)


def config_get(
    handler,
    config_file: Path | None,
    vault: VaultService | None = None,
) -> None:
    """Config snapshot: values, metadata, and revision read atomically.

    The whole snapshot is taken under the coordination lock so a POST
    cannot slip in between the values read and the revision read (which
    would pair stale values with a current revision and defeat the
    conditional write). A snapshot whose revision cannot be established
    fails closed instead of sending values clients would then save back
    unconditionally.
    """

    root = _config_root(config_file)
    try:
        with hold(root):
            cfg = _load_config(config_file, vault=vault)
            if cfg is None:
                handler._json(503, {"error": "config unavailable"})
                return
            revision = _config_revision(config_file, root, vault=vault)
            if revision is None:
                handler._json(503, {"error": "config unavailable"})
                return
            meta = _config_meta(cfg, vault=vault)
            handler._json(200, {
                "schema": config_schema(),
                "values": _config_values(cfg),
                "meta": meta,
                "movedAddresses": moved_key_providers(cfg),
                "revision": revision,
            })
    except (CoordinationError, VaultError) as exc:
        handler._json(503, {"error": str(exc)})


def _config_root(config_file: Path | None) -> Path:
    """Thyca data dir owning ``config.json`` (bot inventory lives here)."""
    if config_file is not None:
        return config_file.parent
    return config_path().parent


def _decode_key(data: bytes) -> bytes | None:
    """32 key bytes from hex text, else None (corrupt/unusable)."""
    if len(data) != 64:
        return None
    try:
        raw = bytes.fromhex(data.decode("ascii"))
    except (UnicodeDecodeError, ValueError):
        return None
    return raw if len(raw) == 32 else None


def _revision_key(root: Path) -> bytes | None:
    """Opaque machine-local HMAC key for config revisions.

    Published atomically via tmp-file + fsync + rename at 0600, so an
    interruption during first creation can never leave a torn key at the
    final path: a crash leaves at most tmp litter and the next call
    retries creation. Concurrent first uses in any process converge
    through the atomic publish (a lost create race simply reads the
    winner). A present-but-invalid file fails closed — delete it to
    recover — rather than weakening the scheme. Reads/writes of this
    file never take other locks; callers hold coordination across use.
    """

    path = root / "config_revision.key"
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except FileNotFoundError:
        pass
    except OSError:
        return None
    else:
        return _decode_key(data)
    try:
        atomic_write_text(path, _secrets.token_hex(32), mode=0o600)
    except FileExistsError:
        pass
    except OSError:
        return None
    try:
        with open(path, "rb") as handle:
            return _decode_key(handle.read())
    except OSError:
        return None


def _read_bytes_or_missing(path: Path) -> tuple[bytes | None, bool]:
    """Raw file bytes, distinguishing absent from unreadable.

    Returns ``(data, unreadable)``: missing files yield ``(None, False)``
    (auth state legitimately starts empty); any other read failure yields
    ``(None, True)`` so callers fail closed instead of hashing a lie.
    """
    try:
        return path.read_bytes(), False
    except FileNotFoundError:
        return None, False
    except OSError:
        return None, True


def _config_revision(
    config_file: Path | None,
    root: Path,
    vault: VaultService | None = None,
) -> str | None:
    """Opaque revision covering config content plus effective vault revision.

    HMAC-SHA256 over ``config.json`` bytes plus the monotonic vault revision
    with a machine-local key, so key-only edits change the revision while the
    value itself reveals nothing about any secret (no unsalted digests).
    """

    key = _revision_key(root)
    if key is None:
        return None
    target = config_file if config_file is not None else config_path()
    config_bytes, bad_config = _read_bytes_or_missing(target)
    if bad_config or config_bytes is None:
        return None
    vault_rev_bytes = b""
    if vault is not None:
        try:
            vault_rev_bytes = str(vault.revision()).encode("ascii")
        except VaultError:
            return None
    return hmac.new(key, config_bytes + b"\x00" + vault_rev_bytes,
                      hashlib.sha256).hexdigest()


def _model_references(root: Path, removed: list[str]) -> tuple[dict[str, list[str]], bool]:
    """Explicit bot references to ``removed`` models.

    Returns ``(references, unreadable)``. ``references`` maps each removed
    model id to the sorted bot ids explicitly configured to it (a bot set
    to ``"default"`` inherits the global default and is never counted).
    ``unreadable`` is True when the inventory cannot be established — a
    missing/unparsable card or settings file must never silently prove
    “unused”. Paused and system bots count like any other bot; only real
    bot directories are scanned (registry semantics via ``list()``).
    """


    wanted = set(removed)
    refs = {model: [] for model in removed}
    if not os.path.isdir(Path(root) / "bots"):
        try:
            os.stat(Path(root) / "bots")
        except FileNotFoundError:
            return refs, False
        except OSError:
            return refs, True
        return refs, True
    try:
        docs = BotRegistry(root).list()
    except Exception:
        return refs, True
    for doc in docs:
        if not doc.ok or doc.card is None:
            return refs, True
        model = doc.card.model
        if model is not None and model.id != "default" and model.id in wanted:
            refs[model.id].append(doc.card.bot_id)
    for model in refs:
        refs[model].sort()
    return refs, False


def _check_model_removal(root: Path, removed: list[str]) -> tuple[int, dict] | None:
    """Blocking verdict for removing ``removed`` models, or None to proceed.

    Fail closed: unreadable inventory blocks with a generic 503 that asks
    the user to resolve the bot configuration and retry (never suggesting
    removal, never leaking paths). Referenced models block with 409 naming
    the affected bots so the user can move them first.
    """
    refs, unreadable = _model_references(root, removed)
    if unreadable:
        return 503, {
            "error": (
                "không kiểm tra được bot đang dùng model; "
                "kiểm tra lại cấu hình bot rồi thử lại"
            )
        }
    blocking = {model: bots for model, bots in refs.items() if bots}
    if not blocking:
        return None
    parts = []
    for model in sorted(blocking):
        names = blocking[model]
        shown = ", ".join(names[:5])
        if len(names) > 5:
            shown += f" và {len(names) - 5} bot khác"
        parts.append(f"{model} (bot: {shown})")
    return 409, {
        "code": "model_in_use",
        "error": "không thể xóa model đang được bot sử dụng: " + "; ".join(parts),
        "referencedBy": {model: blocking[model] for model in sorted(blocking)},
    }


def _apply_config_post(
    handler,
    config_file: Path | None,
    root: Path,
    payload: dict,
    vault: VaultService | None = None,
) -> None:
    if "providers" in payload and not isinstance(payload["providers"], dict):
        handler._json(422, {"error": "providers must be an object"})
        return
    if vault is not None and vault.is_locked():
        handler._json(423, {
            "code": "vault_locked",
            "error": "két bí mật đang khóa; mở khóa két trước khi lưu cấu hình",
        })
        return
    passphrase = payload.pop("passphrase", None)
    base_revision = payload.pop("baseRevision", None)
    if base_revision is not None:
        current = _config_revision(config_file, root, vault=vault)
        if current is None:
            handler._json(503, {"error": "config unavailable"})
            return
        if current != base_revision:
            handler._json(409, {
                "code": "config_changed",
                "error": (
                    "cấu hình đã thay đổi ở nơi khác; tải lại "
                    "rồi thử lại"
                ),
            })
            return
    cfg = _load_config(config_file, vault=vault)
    if cfg is None:
        handler._json(503, {"error": "config unavailable"})
        return
    try:
        updated = _parse_config_payload(payload, cfg)
    except ConfigError as exc:
        handler._json(422, {"error": str(exc)})
        return
    updated = bind_stored_keys(payload, cfg, updated)
    key_moves = stored_key_moves(updated)
    mcp_moves = stored_env_moves(payload.get("mcpServers"), cfg.mcpServers)
    if key_moves or mcp_moves:
        if not _key_may_move(
            handler, vault, passphrase, mcp_only=mcp_moves and not key_moves
        ):
            return
        if key_moves:
            updated = replace(
                updated,
                providers={
                    pid: replace(entry, keyAddresses=None)
                    for pid, entry in updated.providers.items()
                },
            )
    removed = [name for name in cfg.models if name not in updated.models]
    if removed:
        verdict = _check_model_removal(root, removed)
        if verdict is not None:
            status, body = verdict
            handler._json(status, body)
            return
    old_default = cfg.defaultModel or ""
    if old_default and old_default in removed:
        handler._json(422, {
            "error": (
                "không thể xóa model mặc định: chọn model mặc định "
                "khác trước, rồi xóa"
            )
        })
        return
    try:
        save(updated, config_file, vault=vault) if config_file else save(updated, vault=vault)
    except VaultLockedError:
        handler._json(423, {
            "code": "vault_locked",
            "error": "két bí mật đang khóa; mở khóa két trước khi lưu cấu hình",
        })
        return
    except ConfigError as exc:
        handler._json(422, {"error": str(exc)})
        return
    except Exception:
        traceback.print_exc(file=sys.stderr)
        handler._json(503, {"error": "config unavailable"})
        return
    from thyca.app.onboarding import provider_ready  # noqa: PLC0415 -- reason: serve/ lazy app import boundary

    handler._json(200, {"ok": True, "ready": provider_ready(updated)})


def config_post(
    handler,
    config_file: Path | None,
    vault: VaultService | None = None,
) -> None:
    """Full config replacement, guarded against locked vault and unsafe model removal.

    The whole load-check-save runs under the model coordination lock so a
    bot model assignment cannot slip in between the reference check and
    the save (lock order: coordination → config file → vault → per-bot).
    """

    def run(payload: dict) -> None:
        root = _config_root(config_file)
        try:
            with hold(root):
                _apply_config_post(handler, config_file, root, payload, vault=vault)
        except CoordinationError as exc:
            handler._json(503, {"error": str(exc)})

    _with_json(handler, run)


def onboarding_verify(
    handler,
    config_file: Path | None,
    vault: VaultService | None = None,
) -> None:
    def run(payload: dict) -> None:
        base_url = payload.get("baseUrl")
        if not isinstance(base_url, str) or not base_url.strip():
            handler._json(400, {"error": "invalid baseUrl"})
            return
        provider_id = payload.get("providerId")
        if provider_id is not None and (
            not isinstance(provider_id, str) or not provider_id.strip()
        ):
            handler._json(400, {"error": "invalid providerId"})
            return
        raw_api = payload.get("api")
        if raw_api is not None and (
            not isinstance(raw_api, str) or raw_api.strip() not in PROVIDER_APIS
        ):
            handler._json(400, {"error": "invalid api"})
            return
        resolved_api = raw_api.strip() if isinstance(raw_api, str) else ""
        api_key = payload.get("apiKey")
        if not isinstance(api_key, str) or not api_key.strip():
            if vault is not None and vault.is_locked():
                handler._json(423, {
                    "code": "vault_locked",
                    "error": "két bí mật đang khóa; mở khóa két trước khi kiểm tra",
                })
                return
            cfg = _load_config(config_file, vault=vault)
            if cfg is None:
                handler._json(503, {"error": "config unavailable"})
                return
            entry = cfg.providers.get(
                provider_id.strip() if provider_id else cfg.provider_id_for(cfg.defaultModel)
            )
            if entry is None and not provider_id:
                handler._json(422, {"error": "chưa có API key"})
                return
            if entry is None:
                handler._json(404, {"error": "provider not found"})
                return
            try:
                api_key = replace(entry, keyAddresses=None).api_key()
            except ConfigError:
                handler._json(422, {"error": "chưa có API key"})
                return
            allowed = (
                entry.keyAddresses if entry.keyAddresses is not None else (entry.baseUrl,)
            )
            matched = next(
                (address for address in allowed if same_address(base_url, address)),
                None,
            )
            if matched is not None:
                base_url = matched
            elif not _key_may_move(handler, vault, payload.get("passphrase")):
                return
            resolved_api = resolved_api or entry.api
        if not resolved_api:
            resolved_api = DEFAULT_PROVIDER_API
        from thyca.app.onboarding import ProviderProbeError, validate_provider  # noqa: PLC0415 -- reason: serve/ lazy app import boundary

        try:
            models = validate_provider(base_url.strip(), api_key, api=resolved_api)
        except ProviderProbeError as exc:
            handler._json(422, {"error": str(exc)})
            return
        handler._json(200, {"models": models, "apiKeyOk": True})

    _with_json(handler, run)


def providers_test(
    handler,
    config_file: Path | None,
    vault: VaultService | None = None,
) -> None:
    def run(payload: dict) -> None:
        if vault is not None and vault.is_locked():
            handler._json(423, {
                "code": "vault_locked",
                "error": "két bí mật đang khóa; mở khóa két trước khi kiểm tra",
            })
            return
        cfg = _load_config(config_file, vault=vault)
        if cfg is None:
            handler._json(503, {"error": "config unavailable"})
            return
        provider_id = payload.get("providerId", cfg.defaultProvider)
        if not isinstance(provider_id, str) or not provider_id.strip():
            handler._json(400, {"error": "invalid providerId"})
            return
        provider_id = provider_id.strip()
        entry = cfg.providers.get(provider_id)
        if entry is None:
            handler._json(404, {"error": "provider not found"})
            return
        raw_model = payload.get("model")
        model = cfg.defaultModel if raw_model is None else raw_model
        if not isinstance(model, str) or not model.strip():
            handler._json(400, {"error": "invalid model"})
            return
        model = model.strip()
        base_url = resolve_model_base_url(entry.baseUrl, cfg.models.get(model))
        try:
            key = replace(entry, baseUrl=base_url).api_key()
        except KeyAddressError as exc:
            handler._json(422, {"code": "address_needs_passphrase", "error": str(exc)})
            return
        except ConfigError:
            print(
                f"provider test provider={provider_id} model={model} "
                "ok=false error=no api key",
                file=sys.stderr,
                flush=True,
            )
            handler._json(422, {"error": "chưa có API key"})
            return
        from thyca.app.onboarding import ProviderProbeError, test_provider_api  # noqa: PLC0415 -- reason: serve/ lazy app import boundary

        try:
            result = test_provider_api(entry.api, base_url, key, model)
        except ProviderProbeError as exc:
            print(
                f"provider test provider={provider_id} model={model} "
                f"ok=false error={exc}",
                file=sys.stderr,
                flush=True,
            )
            handler._json(422, {"error": str(exc)})
            return
        print(
            f"provider test provider={provider_id} model={result['model']} "
            f"ok=true latency_ms={result['latency_ms']}",
            file=sys.stderr,
            flush=True,
        )
        handler._json(
            200,
            {
                "ok": True,
                "providerId": provider_id,
                "model": result["model"],
                "latencyMs": result["latency_ms"],
            },
        )

    _with_json(handler, run)
