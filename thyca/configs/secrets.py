"""API-key resolution and secret-preserving config payload merge helpers.

Provider secrets live encrypted in ``secrets.db`` (managed by
:class:`thyca.vault.VaultService`) or in environment variables — never in
``config.json``.
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from thyca.vault import VaultCorruptError, VaultError
from thyca.vault.handles import has_handles

from .errors import ConfigError, KeyLockedError

if TYPE_CHECKING:
    from thyca.vault import VaultService

    from .mcp import McpServerCfg
    from .root import Config


def _resolve_api_key(apiKey: str | None, apiKeyEnv: str, *, locked: bool = False) -> str:
    """Shared secret resolution for ProviderCfg/ProviderEntry.

    ``locked`` says that the vault holds a key it cannot hand out now; the
    environment variable still comes first.
    """
    if apiKey:
        if apiKey.startswith("!"):
            raise ConfigError(
                "provider.apiKey '!command' is no longer supported — "
                f"save the key in the vault (secrets.db) or export {apiKeyEnv}"
            )
        return apiKey
    value = os.environ.get(apiKeyEnv, "")
    if not value:
        if locked:
            raise KeyLockedError()
        raise ConfigError(
            f"{apiKeyEnv} not set — export {apiKeyEnv} "
            "or save the key in the vault (secrets.db)"
        )
    return value


def readable_provider_key(
    vault: VaultService, pid: str
) -> tuple[str, tuple[str, ...] | None] | None:
    """Stored key binding, or None after one stderr line when the row cannot be read."""
    try:
        return vault.bound_provider_key(pid)
    except VaultCorruptError:
        print(
            f"provider {pid}: its key cannot be read and must be typed again",
            file=sys.stderr,
            flush=True,
        )
        return None


def merge_vault_keys(config: Config, vault: VaultService) -> Config:
    """Overlay unlocked vault provider keys and their address bindings.

    Legacy unbound records are bound once here to their current addresses (or to
    no address when their provider is gone) and persisted in the vault. A locked
    vault only marks the providers whose key it holds.
    """
    if vault.is_locked():
        return _mark_locked_keys(config, vault)
    providers = dict(config.providers)
    changed = False
    for pid in vault.provider_key_presence():
        bound = readable_provider_key(vault, pid)
        if bound is None:
            continue
        key, addresses = bound
        if addresses is None:
            addresses = tuple(_addresses(config, pid)) if pid in config.providers else ()
            vault.put_provider_key(pid, key, addresses=addresses)
        if pid in config.providers and key:
            entry = providers[pid]
            providers[pid] = replace(entry, apiKey=key, keyAddresses=addresses)
            changed = True
    return replace(config, providers=providers) if changed else config


def _mark_locked_keys(config: Config, vault: VaultService) -> Config:
    try:
        stored = vault.provider_key_presence()
    except VaultError:
        return config
    return replace(config, providers={
        pid: replace(entry, keyLocked=True) if pid in stored else entry
        for pid, entry in config.providers.items()
    })


def merge_saved_keys(payload: dict, config: Config) -> dict:
    """Fill empty/omitted providers[id].apiKey in a settings payload from the
    stored config, so a save that never saw a secret keeps it.

    Keys never cross providers: an unknown id with an empty key merges to None
    (env fallback at call time), never to another provider's secret."""
    providers = payload.get("providers")
    if not isinstance(providers, dict):
        return payload
    merged = dict(providers)
    for pid, entry in providers.items():
        if not isinstance(entry, dict):
            continue
        if entry.get("apiKey") not in ("", None):
            continue
        stored = config.providers.get(pid)
        updated = dict(entry)
        updated["apiKey"] = stored.apiKey if stored is not None else None
        merged[pid] = updated
    payload = dict(payload)
    payload["providers"] = merged
    return payload


def same_address(left: str, right: str) -> bool:
    """Whether two base URLs name the same place on the same machine."""
    return _address(left) == _address(right)


def _address(url: str) -> tuple:
    clean = url.strip()
    try:
        parts = urlsplit(clean)
        port = parts.port or {"http": 80, "https": 443}.get(parts.scheme)
    except ValueError:
        return (clean,)
    return (parts.scheme, parts.username, parts.password, parts.hostname, port,
            parts.path.rstrip("/"), parts.query, parts.fragment)


def moved_key_providers(updated: Config) -> list[str]:
    """Sorted ids of providers whose addresses fall outside their key binding."""
    moved = []
    for pid, entry in updated.providers.items():
        if entry.keyAddresses is None:
            continue
        if any(
            not any(same_address(url, allowed) for allowed in entry.keyAddresses)
            for url in _addresses(updated, pid)
        ):
            moved.append(pid)
    return sorted(moved)


def stored_key_moves(updated: Config) -> bool:
    """Whether a bound stored key would go to an address it was not saved for."""
    return bool(moved_key_providers(updated))


def bind_stored_keys(payload: dict, saved: Config, updated: Config) -> Config:
    """Carry saved key bindings onto a parsed POST payload for untyped keys."""
    providers = dict(updated.providers)
    raw_providers = payload.get("providers")
    for pid, entry in providers.items():
        stored = saved.providers.get(pid)
        if "providers" in payload:
            raw_entry = (
                raw_providers.get(pid)
                if isinstance(raw_providers, dict) else None
            )
            typed = raw_entry.get("apiKey") if isinstance(raw_entry, dict) else None
        else:
            typed = entry.apiKey
        if stored is None or not stored.apiKey or typed:
            providers[pid] = replace(entry, keyAddresses=None)
            continue
        addresses = (
            stored.keyAddresses if stored.keyAddresses is not None
            else tuple(_addresses(saved, pid))
        )
        providers[pid] = replace(entry, keyAddresses=addresses)
    return replace(updated, providers=providers)


def _addresses(config: Config, provider_id: str) -> list[str]:
    own = [model.baseUrl for name, model in config.models.items()
           if model.baseUrl and config.provider_id_for(name) == provider_id]
    return list(dict.fromkeys([config.providers[provider_id].baseUrl, *own]))


def stored_env_moves(servers: object, saved: dict[str, McpServerCfg]) -> bool:
    """Whether masked env values from ``saved`` would go to a changed command, args, or env.

    Only a non-empty plain stored value counts as filled from the store. Beside a
    filled value, another env entry is a change when it is new or its value differs
    from the stored one; an unchanged value or handle and a removed key are not."""
    if not isinstance(servers, dict):
        return False
    for name, entry in servers.items():
        if not isinstance(name, str) or not isinstance(entry, dict):
            continue
        stored = saved.get(name)
        raw_env = entry.get("env")
        if stored is None or not isinstance(raw_env, dict):
            continue
        filled = {
            key
            for key, value in raw_env.items()
            if isinstance(key, str)
            and value == ""
            and key in stored.env
            and stored.env[key] != ""
            and not has_handles(stored.env[key])
        }
        if not filled:
            continue
        if (
            entry.get("command") != stored.command
            or entry.get("args", []) != stored.args
            or any(
                key not in stored.env or stored.env[key] != value
                for key, value in raw_env.items()
                if key not in filled
            )
        ):
            return True
    return False


def merge_saved_mcp_env(payload: dict, config: Config) -> dict:
    """Restore masked ``mcpServers[name].env[k]`` values when a client echoes ``""``."""
    servers = payload.get("mcpServers")
    if not isinstance(servers, dict):
        return payload
    merged_servers = dict(servers)
    changed = False
    for name, entry in servers.items():
        if not isinstance(entry, dict):
            continue
        raw_env = entry.get("env")
        stored_srv = config.mcpServers.get(name)
        if not isinstance(raw_env, dict) or stored_srv is None:
            continue
        next_env = dict(raw_env)
        env_changed = False
        for key, value in raw_env.items():
            if value == "" and key in stored_srv.env and not has_handles(stored_srv.env[key]):
                next_env[key] = stored_srv.env[key]
                env_changed = True
        if env_changed:
            updated = dict(entry)
            updated["env"] = next_env
            merged_servers[name] = updated
            changed = True
    if not changed:
        return payload
    out = dict(payload)
    out["mcpServers"] = merged_servers
    return out
