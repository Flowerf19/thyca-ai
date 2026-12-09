"""Opaque key handles, target matching, argument resolution, and output scrubbing.

Handles take two forms:
- Owned key: ``{{key:<key_id>}}``
- Shared key: ``{{key:<owner_bot_id>/<key_id>}}``

Resolution always builds fresh containers and never mutates the caller's
``ToolCall.arguments`` so persisted transcripts and traces retain only handles.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

BOT_ID_PATTERN = r"[a-z0-9]+(?:-[a-z0-9]+)*"
KEY_ID_PATTERN = r"[a-z0-9][a-z0-9_.-]{0,63}"
BOT_ID_RE = re.compile(rf"^{BOT_ID_PATTERN}$")
KEY_ID_RE = re.compile(rf"^{KEY_ID_PATTERN}$")
TARGET_RE = re.compile(r"^(?:mcp:[A-Za-z0-9_-]+|tool:[A-Za-z0-9_-]+|bash|\*)$")

KEY_HANDLE_RE = re.compile(
    rf"\{{\{{key:(?:({BOT_ID_PATTERN})/)?({KEY_ID_PATTERN})\}}\}}"
)


@dataclass(frozen=True)
class HandleRef:
    """One parsed ``{{key:...}}`` handle occurrence."""

    owner_bot_id: str | None
    key_id: str
    raw: str

    @property
    def label(self) -> str:
        if self.owner_bot_id:
            return f"{self.owner_bot_id}/{self.key_id}"
        return self.key_id


def format_handle(key_id: str, owner_bot_id: str | None = None) -> str:
    """Render canonical opaque handle text."""
    if owner_bot_id:
        return f"{{{{key:{owner_bot_id}/{key_id}}}}}"
    return f"{{{{key:{key_id}}}}}"


def extract_handles(value: object) -> list[HandleRef]:
    """Return every handle found recursively in ``value`` in traversal order."""
    found: list[HandleRef] = []

    def _walk(item: object) -> None:
        if isinstance(item, str):
            found.extend(
                HandleRef(
                    owner_bot_id=match.group(1),
                    key_id=match.group(2),
                    raw=match.group(0),
                )
                for match in KEY_HANDLE_RE.finditer(item)
            )
        elif isinstance(item, dict):
            for entry in item.values():
                _walk(entry)
        elif isinstance(item, (list, tuple)):
            for entry in item:
                _walk(entry)

    _walk(value)
    return found


def has_handles(value: object) -> bool:
    """True when ``value`` contains at least one ``{{key:...}}`` handle."""
    return bool(extract_handles(value))


def normalize_target(raw: str) -> str:
    """Validate and normalize a single target rule."""
    if not isinstance(raw, str):
        raise ValueError("target must be a string")
    cleaned = raw.strip()
    if cleaned == "tool:bash":
        cleaned = "bash"
    if not TARGET_RE.fullmatch(cleaned):
        raise ValueError(f"invalid key target: {raw!r}")
    if cleaned.startswith("mcp:") and "__" in cleaned[4:]:
        raise ValueError(f"invalid key target: {raw!r}")
    return cleaned


def normalize_targets(targets: Iterable[str]) -> tuple[str, ...]:
    """Validate and deduplicate target rules preserving order."""
    if isinstance(targets, str):
        raise ValueError("targets must be a list of target strings")
    out: list[str] = []
    for item in targets:
        cleaned = normalize_target(item)
        if cleaned not in out:
            out.append(cleaned)
    return tuple(out)


def tool_target_for(tool_name: str) -> str:
    """Map a tool name to its canonical gateway target identifier."""
    if tool_name == "bash":
        return "bash"
    return f"tool:{tool_name}"


def _rule_covers_target(rule: str, target: str) -> bool:
    """True when a single allowed rule covers ``target``."""
    target = normalize_target(target)
    if target == "bash":
        # SECURITY: wildcard '*' never grants bash access; bash requires an explicit 'bash' rule.
        return rule == "bash"
    if rule == "*":
        return True
    if rule == target:
        return True
    if rule.startswith("mcp:") and target.startswith("tool:"):
        server = rule[4:]
        tool = target[5:]
        head, sep, tail = tool.partition("__")
        return bool(sep and tail and head == server and "__" not in tail)
    return False


def target_matches(allowed_targets: Iterable[str], target: str) -> bool:
    """True when at least one rule in ``allowed_targets`` permits ``target``."""
    norm_target = normalize_target(target)
    return any(_rule_covers_target(rule, norm_target) for rule in allowed_targets)


def intersect_targets(
    secret_targets: Iterable[str], grant_targets: Iterable[str]
) -> tuple[str, ...]:
    """Compute effective target rules for a share grant (``secret ∩ grant``).

    Narrowing is supported across ``*`` -> ``mcp:<srv>`` -> ``tool:<srv>__<fn>``:
    a rule from either side survives if it is covered by at least one rule on
    the other side, keeping the more specific rule.
    """
    sec = normalize_targets(secret_targets)
    grt = normalize_targets(grant_targets)
    effective: list[str] = []
    for candidate in grt:
        if candidate == "*":
            for s_rule in sec:
                if s_rule != "bash" and s_rule not in effective:
                    effective.append(s_rule)
            continue
        if target_matches(sec, candidate) and candidate not in effective:
            effective.append(candidate)
    for candidate in sec:
        if candidate == "*":
            continue
        if target_matches(grt, candidate) and candidate not in effective:
            effective.append(candidate)
    return tuple(effective)


def resolve_handles(
    value: Any,
    *,
    resolver: Callable[[str | None, str], str],
) -> tuple[Any, dict[str, str]]:
    """Return a deep copy of ``value`` with all handles replaced by resolved values.

    Also returns ``{resolved_secret: handle_label}`` for downstream output
    scrubbing. Original containers are never mutated.
    """
    resolved_secrets: dict[str, str] = {}

    def _replace_str(text: str) -> str:
        if "{{key:" not in text:
            return text

        def _sub(match: re.Match[str]) -> str:
            owner = match.group(1)
            key_id = match.group(2)
            secret = resolver(owner, key_id)
            label = f"{owner}/{key_id}" if owner else key_id
            if secret:
                resolved_secrets[secret] = label
            return secret

        return KEY_HANDLE_RE.sub(_sub, text)

    def _walk(item: Any) -> Any:
        if isinstance(item, str):
            return _replace_str(item)
        if isinstance(item, dict):
            return {k: _walk(v) for k, v in item.items()}
        if isinstance(item, list):
            return [_walk(v) for v in item]
        if isinstance(item, tuple):
            return tuple(_walk(v) for v in item)
        return item

    return _walk(value), resolved_secrets


def scrub_secrets(text: str, secrets_map: Mapping[str, str]) -> str:
    """Redact resolved secrets (raw, stripped, and URL-encoded forms) from text."""
    if not text or not secrets_map:
        return text
    variants: list[tuple[str, str]] = []
    seen: set[str] = set()
    for secret, label in secrets_map.items():
        if not secret:
            continue
        token = f"[REDACTED:key:{label}]"
        candidates = [secret]
        stripped = secret.strip()
        if stripped and stripped != secret:
            candidates.append(stripped)
        encoded = quote(secret, safe="")
        if encoded and encoded != secret:
            candidates.append(encoded)
        for cand in candidates:
            if len(cand) >= 4 and cand not in seen:
                seen.add(cand)
                variants.append((cand, token))
    variants.sort(key=lambda pair: len(pair[0]), reverse=True)
    result = text
    for needle, replacement in variants:
        if needle in result:
            result = result.replace(needle, replacement)
    return result
