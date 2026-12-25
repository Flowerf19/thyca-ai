"""API-key resolution and secret-preserving config payload merge helpers.

Provider secrets live encrypted in ``secrets.db`` (managed by
:class:`thyca.vault.VaultService`) or in environment variables — never in
``config.json``.
"""
from __future__ import annotations

import os
from dataclasses import replace
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from thyca.vault.handles import has_handles

from .errors import ConfigError

if TYPE_CHECKING:
    from thyca.vault import VaultService

    from .root import Config


def _resolve_api_key(apiKey: str | None, apiKeyEnv: str) -> str:
    """Shared secret resolution for ProviderCfg/ProviderEntry."""
    if apiKey:
        if apiKey.startswith("!"):
            raise ConfigError(
                "provider.apiKey '!command' is no longer supported — "
                f"save the key in the vault (secrets.db) or export {apiKeyEnv}"
            )
        return apiKey
    value = os.environ.get(apiKeyEnv, "")
    if not value:
        raise ConfigError(
            f"{apiKeyEnv} not set — export {apiKeyEnv} "
            "or save the key in the vault (secrets.db)"
        )
    return value


def merge_vault_keys(config: Config, vault: VaultService) -> Config:
    """Overlay unlocked vault provider keys onto in-memory config entries."""
    if vault.is_locked():
        return config
    providers = dict(config.providers)
    changed = False
    for pid, entry in providers.items():
        key = vault.get_provider_key(pid)
        if key and entry.apiKey != key:
            providers[pid] = replace(entry, apiKey=key)
            changed = True
    return replace(config, providers=providers) if changed else config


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


def stored_key_moves(payload: dict, saved: Config, updated: Config) -> bool:
    """Whether a stored key would go to an address that its provider did not have.

    A key typed in the same settings payload takes the place of the stored one,
    and a model's own address counts as well."""
    for pid, entry in updated.providers.items():
        stored = saved.providers.get(pid)
        if "providers" in payload:
            typed = (payload["providers"].get(pid) or {}).get("apiKey")
        else:
            typed = entry.apiKey
        if stored is None or not stored.apiKey or typed:
            continue
        known = _addresses(saved, pid)
        if any(not any(same_address(url, old) for old in known)
               for url in _addresses(updated, pid)):
            return True
    return False


def _addresses(config: Config, provider_id: str) -> list[str]:
    own = [model.baseUrl for name, model in config.models.items()
           if model.baseUrl and config.provider_id_for(name) == provider_id]
    return [config.providers[provider_id].baseUrl, *own]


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
