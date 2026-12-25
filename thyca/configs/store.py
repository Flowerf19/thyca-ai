"""Config-file I/O: load, atomic locked save, defaults, and the agent guide.

This module owns ``~/.thyca/config.json`` access. Other services receive a
config slice, and secrets resolve at call time (see :mod:`secrets`).
"""
from __future__ import annotations

import json
import os
import warnings
from pathlib import Path
from typing import Any

from filelock import FileLock
from filelock import Timeout as FileLockTimeout

from thyca.vault import VaultLockedError, VaultService

from .errors import ConfigError, KeyAddressError
from .parsing import _parse_dict, _unknown_keys
from .root import Config
from .secrets import _addresses, merge_vault_keys, readable_provider_key, stored_key_moves
from .timeline import TimelineCfg, _system_timezone

GUIDE_NAME = "read_before_config.md"


def config_path() -> Path:
    return Path.home() / ".thyca" / "config.json"


def _lock_path(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".lock")


def default_config() -> Config:
    """Defaults for a fresh config; timezone follows the host system."""
    return Config(timeline=TimelineCfg(timezone=_system_timezone()))


def write_config_guide(directory: Path | None = None) -> Path | None:
    """Copy the packaged agent config guide into the config directory (best effort).

    Returns the written path, or None when the guide is not packaged
    (source checkout) or cannot be written.
    """
    packaged = Path(__file__).resolve().parents[1] / "seeds" / "guides" / GUIDE_NAME
    if not packaged.is_file():
        return None
    try:
        if directory is None or directory.resolve() == config_path().parent.resolve():
            target_dir = ensure_thyca_dir()
        else:
            directory.mkdir(parents=True, exist_ok=True)
            target_dir = directory
        target = target_dir / GUIDE_NAME
        if not target.exists():
            target.write_text(packaged.read_text(encoding="utf-8"), encoding="utf-8")
            target.chmod(0o600)
        return target
    except OSError:
        return None


def ensure_thyca_dir() -> Path:
    """Ensure ``~/.thyca`` exists with mode 0700.

    Both ``mkdir`` and ``chmod`` failures are wrapped as :class:`ConfigError`
    (intentional tightening vs old code that only wrapped ``chmod``).
    """
    directory = config_path().parent
    try:
        directory.mkdir(parents=True, exist_ok=True)
        directory.chmod(0o700)
    except OSError as error:
        raise ConfigError(f"cannot secure {directory} with mode 0700: {error}") from error
    return directory


def load(path: Path | None = None, *, vault: VaultService | None = None) -> Config:
    """Load a config, creating its default file if it is missing.

    When an unlocked ``vault`` is supplied, encrypted provider keys from
    ``secrets.db`` are merged into the returned in-memory ``Config``.
    """
    target = path or config_path()
    if not target.exists():
        return ensure_default(target)
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ConfigError(f"config.json is not valid JSON: {error} ({target})") from error
    except OSError as error:
        raise ConfigError(f"cannot read {target}: {error}") from error
    if not isinstance(raw, dict):
        raise ConfigError(f"config.json must be a JSON object, got {type(raw).__name__}")
    config = _parse_dict(raw)
    unknown = _unknown_keys(raw)
    if unknown:
        warnings.warn(
            f"ignoring unknown config keys: {', '.join(unknown)}",
            stacklevel=2,
        )
    if vault is not None:
        return merge_vault_keys(config, vault)
    return config


def ensure_default(path: Path | None = None) -> Config:
    target = path or config_path()
    if target.exists():
        return load(target)
    config = default_config()
    save(config, target)
    write_config_guide(target.parent)
    return config


def save(
    config: Config | None = None,
    path: Path | None = None,
    *,
    vault: VaultService | None = None,
    **kwargs: Any,
) -> None:
    """Write ``config.json`` atomically under a lock; never writes secrets to JSON.

    When ``vault`` is supplied, provider API keys are encrypted into
    ``secrets.db`` (raising ``VaultLockedError`` if the vault is locked) and
    keys for removed providers are pruned.
    """
    if "cfg" in kwargs:
        if config is not None:
            raise TypeError("save() got multiple values for config/cfg")
        warnings.warn("save(cfg=...) is deprecated, use save(config=...)", DeprecationWarning, stacklevel=2)
        config = kwargs.pop("cfg")
    if kwargs:
        raise TypeError(f"save() got unexpected keyword arguments: {', '.join(kwargs)}")
    if config is None:
        raise TypeError("save() missing required argument: 'config'")
    if stored_key_moves(config):
        raise KeyAddressError()
    target = path or config_path()
    temporary = _tmp_path(target)
    lock_path = _lock_path(target)

    try:
        if target.resolve() == config_path().resolve():
            ensure_thyca_dir()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(lock_path), timeout=5):
            if vault is not None:
                if vault.is_locked():
                    raise VaultLockedError("vault is locked; unlock before saving config")
                existing_ids = set(vault.provider_key_presence())
                for pid, entry in config.providers.items():
                    if not entry.apiKey:
                        continue
                    desired = _addresses(config, pid)
                    current = readable_provider_key(vault, pid)
                    if (
                        current is None
                        or current[0] != entry.apiKey
                        or current[1] is None
                        or set(current[1]) != set(desired)
                    ):
                        vault.put_provider_key(
                            pid, entry.apiKey, addresses=desired
                        )
                for removed_pid in existing_ids - set(config.providers):
                    vault.delete_provider_key(removed_pid)
            _atomic_write_json(target, config.to_dict())
    except FileLockTimeout as error:
        raise ConfigError(f"timed out waiting for config lock: {lock_path}") from error
    except ConfigError:
        raise
    except OSError as error:
        raise ConfigError(f"cannot write {target}: {error}") from error
    except RuntimeError as error:
        if type(error).__name__ in ("VaultLockedError", "VaultError", "VaultAuthError", "VaultCorruptError"):
            raise
        raise ConfigError(f"cannot lock {target}: {error}") from error
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def _tmp_path(target: Path) -> Path:
    return target.with_name(target.name + ".tmp")


def atomic_write_text(target: Path, text: str, *, mode: int = 0o600) -> None:
    """Atomically replace ``target`` with ``text``: stale tmp unlinked, fresh
    tmp created 0600 (O_EXCL defeats the umask window), fsynced, replaced.

    The one atomic write for config + memory: every caller already holds its
    lock, so unlink-then-O_EXCL is safe. fsync lands the bytes before the
    rename; the post-replace chmod keeps pre-existing wider targets tight."""
    temporary = _tmp_path(target)
    temporary.unlink(missing_ok=True)
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            os.fchmod(handle.fileno(), mode)
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(target)
    except BaseException:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    target.chmod(mode)


def _atomic_write_json(target: Path, payload: dict[str, Any]) -> None:
    atomic_write_text(target, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
