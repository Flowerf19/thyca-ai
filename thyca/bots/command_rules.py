"""Stored per-bot "always allow" command rules (``bots/<bot_id>/command_rules.json``).

Rules match the exact ``command`` string and the exact ``cwd``. Only the user
writes or removes them through HTTP; bots never touch the file (C10).
"""
from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from filelock import FileLock

from thyca.bots.settings import SettingsError, _check_bot_id, _real_bot_dir
from thyca.configs import atomic_write_text

COMMAND_RULES_FILENAME = "command_rules.json"

_PROCESS_LOCK = threading.Lock()


class CommandRulesError(RuntimeError):
    """Stored command rules could not be read, validated, or written."""


class UnknownBotError(CommandRulesError):
    """The target bot does not exist or has no real bot directory."""


def command_rules_path(root: Path, bot_id: str) -> Path:
    _check_bot_id(bot_id)
    return Path(root) / "bots" / bot_id / COMMAND_RULES_FILENAME


def _bot_dir(root: Path, bot_id: str) -> Path:
    try:
        _check_bot_id(bot_id)
        return _real_bot_dir(root, bot_id)
    except (SettingsError, ValueError) as exc:
        raise UnknownBotError("bot not found") from exc


def _validate_entry(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict) or set(raw) != {"command", "cwd", "created_at"}:
        raise CommandRulesError("command rules file is malformed")
    if not all(isinstance(raw[k], str) for k in ("command", "cwd", "created_at")):
        raise CommandRulesError("command rules file is malformed")
    return {"command": raw["command"], "cwd": raw["cwd"], "created_at": raw["created_at"]}


def _read_unlocked(bot_dir: Path) -> list[dict[str, str]]:
    target = bot_dir / COMMAND_RULES_FILENAME
    try:
        if target.is_symlink():
            raise CommandRulesError("command rules file is unavailable")
        if not target.exists():
            return []
        if not target.is_file():
            raise CommandRulesError("command rules file is unavailable")
        text = target.read_text(encoding="utf-8")
    except CommandRulesError:
        raise
    except (OSError, UnicodeDecodeError) as exc:
        raise CommandRulesError("command rules file is unavailable") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CommandRulesError("command rules file is malformed") from exc
    if not isinstance(data, dict) or set(data) != {"allow"} or not isinstance(data["allow"], list):
        raise CommandRulesError("command rules file is malformed")
    return [_validate_entry(item) for item in data["allow"]]


def _write_unlocked(bot_dir: Path, rules: list[dict[str, str]]) -> None:
    target = bot_dir / COMMAND_RULES_FILENAME
    try:
        if target.is_symlink():
            raise CommandRulesError("command rules file is unavailable")
        text = json.dumps({"allow": rules}, ensure_ascii=False, indent=2) + "\n"
        atomic_write_text(target, text, mode=0o600)
    except CommandRulesError:
        raise
    except Exception as exc:
        raise CommandRulesError("cannot save command rules") from exc


def _locked(root: Path, bot_id: str):
    @contextmanager
    def _guard():
        bot_dir = _bot_dir(root, bot_id)
        lock_path = bot_dir / f"{COMMAND_RULES_FILENAME}.lock"
        with _PROCESS_LOCK:
            try:
                if lock_path.is_symlink():
                    raise CommandRulesError("command rules file is unavailable")
                lock = FileLock(str(lock_path), timeout=5)
                lock.acquire()
            except CommandRulesError:
                raise
            except Exception as exc:
                raise CommandRulesError("command rules store is unavailable") from exc
            try:
                yield bot_dir
            finally:
                lock.release()

    return _guard()


def read_command_rules(root: Path, bot_id: str) -> list[dict[str, str]]:
    """Return the stored rules; 404 for unknown bot, error for unreadable file."""
    with _locked(root, bot_id) as bot_dir:
        return _read_unlocked(bot_dir)


def is_command_allowed(root: Path, bot_id: str, command: str, cwd: str) -> bool:
    """True when an exact ``(command, cwd)`` rule exists; corrupt files never allow."""
    try:
        rules = read_command_rules(root, bot_id)
    except CommandRulesError:
        return False
    return any(r["command"] == command and r["cwd"] == cwd for r in rules)


def add_command_rule(root: Path, bot_id: str, command: str, cwd: str) -> list[dict[str, str]]:
    """Insert ``(command, cwd)`` if absent; refuse to overwrite a malformed file."""
    if not isinstance(command, str) or not isinstance(cwd, str):
        raise CommandRulesError("command and cwd must be strings")
    with _locked(root, bot_id) as bot_dir:
        rules = _read_unlocked(bot_dir)
        if not any(r["command"] == command and r["cwd"] == cwd for r in rules):
            created_at = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
            rules.append({"command": command, "cwd": cwd, "created_at": created_at})
            _write_unlocked(bot_dir, rules)
        return rules


def remove_command_rule(root: Path, bot_id: str, command: str, cwd: str) -> list[dict[str, str]]:
    """Remove the exact ``(command, cwd)`` pair; raise when no such rule exists."""
    with _locked(root, bot_id) as bot_dir:
        rules = _read_unlocked(bot_dir)
        remaining = [r for r in rules if not (r["command"] == command and r["cwd"] == cwd)]
        if len(remaining) == len(rules):
            raise LookupError("rule not found")
        _write_unlocked(bot_dir, remaining)
        return remaining
