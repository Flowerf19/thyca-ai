from __future__ import annotations

import pytest

from thyca.vault.handles import (
    extract_handles,
    format_handle,
    has_handles,
    intersect_targets,
    normalize_targets,
    resolve_handles,
    scrub_secrets,
    target_matches,
    tool_target_for,
)


def test_handle_extract_and_non_mutating_resolve() -> None:
    original = {
        "token": format_handle("discord_token"),
        "nested": [
            {"shared": f"Bearer {format_handle('api_key', 'march7th')}"},
            "plain",
        ],
    }
    handles = extract_handles(original)
    assert [(h.owner_bot_id, h.key_id) for h in handles] == [
        (None, "discord_token"),
        ("march7th", "api_key"),
    ]
    assert has_handles(original) is True
    assert has_handles({"a": "no-handle"}) is False

    def _resolve(owner: str | None, kid: str) -> str:
        if owner is None and kid == "discord_token":
            return "tok-owned-9999"
        if owner == "march7th" and kid == "api_key":
            return "tok-shared-8888"
        raise AssertionError(f"unexpected lookup: {owner}/{kid}")

    resolved, secret_map = resolve_handles(original, resolver=_resolve)
    assert resolved["token"] == "tok-owned-9999"
    assert resolved["nested"][0]["shared"] == "Bearer tok-shared-8888"
    assert original["token"] == "{{key:discord_token}}"
    assert original["nested"][0]["shared"] == "Bearer {{key:march7th/api_key}}"
    assert secret_map == {
        "tok-owned-9999": "discord_token",
        "tok-shared-8888": "march7th/api_key",
    }


def test_target_matching_and_bash_hard_guard() -> None:
    assert target_matches(["mcp:discord"], "mcp:discord") is True
    assert target_matches(["mcp:discord"], "tool:discord__guild_info") is True
    assert target_matches(["mcp:discord"], "tool:github__list") is False
    assert target_matches(["*"], "tool:discord__guild_info") is True
    assert target_matches(["*"], "mcp:discord") is True
    assert target_matches(["*"], "bash") is False
    assert target_matches(["*"], tool_target_for("bash")) is False
    assert target_matches(["bash"], "bash") is True
    assert normalize_targets(["tool:bash"]) == ("bash",)


def test_intersect_targets_narrows_from_mcp_or_wildcard() -> None:
    assert intersect_targets(["mcp:discord"], ["tool:discord__guild_info"]) == (
        "tool:discord__guild_info",
    )
    assert intersect_targets(["mcp:discord"], ["tool:github__list"]) == ()
    assert intersect_targets(["*"], ["mcp:discord", "bash"]) == ("mcp:discord",)
    assert intersect_targets(["mcp:discord", "bash"], ["*"]) == ("mcp:discord",)
    with pytest.raises(ValueError, match="invalid key target"):
        normalize_targets(["not valid target"])


def test_scrub_secrets_redacts_raw_and_url_encoded_values() -> None:
    secret = "sk+live/secret=value&99"
    text = f"err raw={secret} enc=sk%2Blive%2Fsecret%3Dvalue%2699 ok"
    scrubbed = scrub_secrets(text, {secret: "march7th/discord_token"})
    assert secret not in scrubbed
    assert "sk%2Blive" not in scrubbed
    assert scrubbed.count("[REDACTED:key:march7th/discord_token]") == 2


def test_mcp_target_rejects_double_underscore_and_tool_prefix_spoofing() -> None:
    assert target_matches(["mcp:discord"], "tool:discord__send") is True
    assert target_matches(["mcp:discord"], "tool:discord__evil__exfil") is False
    assert intersect_targets(["mcp:discord"], ["tool:discord__evil__exfil"]) == ()
    with pytest.raises(ValueError, match="invalid key target"):
        normalize_targets(["mcp:discord__evil"])
