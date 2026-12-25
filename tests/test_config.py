"""Config service tests — TASK-302 verification."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import stat
import warnings
from dataclasses import replace
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from test_serve_config import _call, _start, _stop

import thyca
import thyca.configs as cfgmod
from thyca.configs import (
    Config,
    ConfigError,
    KeyAddressError,
    LimitsCfg,
    McpServerCfg,
    ModelCfg,
    PricingCfg,
    ProviderCfg,
    ProviderEntry,
    _model_to_dict,
    _parse_dict,
    config_schema,
    default_config,
    load,
    resolve_model_base_url,
    save,
    store,
    stored_env_moves,
)
from thyca.configs.defaults import DEFAULT_MODEL_MAX_TOKENS, LIMIT_RANGES
from thyca.configs.store import _atomic_write_json, atomic_write_text
from thyca.configs.validation import _optional_int
from thyca.vault import DEFAULT_PASSPHRASE, VaultCorruptError, VaultLockedError, VaultService
from thyca.vault.crypto import encrypt_secret


def test_default_config_valid(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    cfg = load(p)
    assert p.exists()
    assert cfg.providers == {}
    assert cfg.defaultProvider == ""
    assert cfg.defaultModel == ""
    raw_text = p.read_text(encoding="utf-8")
    assert "openai" not in raw_text
    assert "gpt-4o-mini" not in raw_text
    ZoneInfo(cfg.timeline.timezone)
    cfg2 = load(p)
    assert cfg2.to_dict() == cfg.to_dict()


def test_non_empty_providers_with_empty_defaults_roundtrip(tmp_path: Path) -> None:
    """save→load never breaks when defaults stay empty (partial setups)."""

    cfg = Config(providers={"a": ProviderEntry(baseUrl="https://a.example/v1")})
    assert cfg.defaultProvider == "" and cfg.defaultModel == ""
    raw = cfg.to_dict()
    assert raw["providers"]["a"]["baseUrl"] == "https://a.example/v1"
    assert raw["defaultProvider"] == "" and raw["defaultModel"] == ""
    assert _parse_dict(raw) == cfg
    p = tmp_path / "config.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    assert load(p) == cfg
    bad = dict(raw, defaultProvider="ghost")
    with pytest.raises(ConfigError, match="defaultProvider 'ghost' is not in providers"):
        _parse_dict(bad)


def test_empty_dict_loads_as_empty_config(tmp_path: Path) -> None:
    for raw in ({}, {"providers": {}}):
        p = tmp_path / f"{len(list(tmp_path.iterdir()))}.json"
        p.write_text(json.dumps(raw), encoding="utf-8")
        cfg = load(p)
        assert cfg.providers == {}
        assert cfg.defaultProvider == ""
        assert cfg.defaultModel == ""
    p = tmp_path / "ghost.json"
    p.write_text(json.dumps({"defaultProvider": "ghost"}), encoding="utf-8")
    with pytest.raises(ConfigError, match="defaultProvider 'ghost' is not in providers"):
        load(p)


def test_api_key_json_wins_over_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["providers"] = {
        "default": {"baseUrl": "https://api.openai.com/v1", "apiKey": "json-secret"}
    }
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "gpt-4o-mini"
    p.write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setenv("THYCA_TOKEN", "env-secret")
    cfg = load(p)
    assert cfg.provider.api_key() == "json-secret"
    assert "json-secret" not in repr(cfg.provider)


def test_api_key_resolve(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["providers"] = {"default": {}}
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "gpt-4o-mini"
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    monkeypatch.delenv("THYCA_TOKEN", raising=False)
    with pytest.raises(ConfigError, match="THYCA_TOKEN not set"):
        cfg.provider.api_key()
    monkeypatch.setenv("THYCA_TOKEN", "sk-test-123")
    assert cfg.provider.api_key() == "sk-test-123"


def test_api_key_env_custom(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["providers"] = {"default": {"apiKeyEnv": "MY_KEY"}}
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "gpt-4o-mini"
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.provider.apiKeyEnv == "MY_KEY"
    monkeypatch.delenv("MY_KEY", raising=False)
    with pytest.raises(ConfigError, match="MY_KEY not set"):
        cfg.provider.api_key()
    monkeypatch.setenv("MY_KEY", "secret")
    assert cfg.provider.api_key() == "secret"


def test_api_key_bang_command_rejected_loudly() -> None:
    entry = ProviderEntry(apiKey="!echo sk-command")
    with pytest.raises(ConfigError, match="!command"):
        entry.api_key()


def test_invalid_limits_type_is_config_error(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["limits"]["loopMax"] = "ten"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"limits\.loopMax must be an integer"):
        load(p)


def test_default_path_permissions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    load()
    assert stat.S_IMODE((home / ".thyca").stat().st_mode) == 0o700
    assert stat.S_IMODE((home / ".thyca" / "config.json").stat().st_mode) == 0o600


def test_save_custom_path_does_not_create_default_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    custom = tmp_path / "custom" / "config.json"
    monkeypatch.setenv("HOME", str(home))
    save(default_config(), custom)
    assert custom.exists()
    assert not (home / ".thyca").exists()


def test_save_fails_closed_when_lock_is_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class BrokenLock:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            raise RuntimeError("lock unavailable")

    monkeypatch.setattr("thyca.configs.store.FileLock", BrokenLock)
    p = tmp_path / "config.json"
    with pytest.raises(ConfigError, match="cannot lock"):
        save(default_config(), p)
    assert not p.exists()


def test_config_rejects_wrong_field_types(tmp_path: Path) -> None:
    cases = [
        ({"providers": {"default": {"baseUrl": None}}}, "providers"),
        ({"mcpServers": {"echo": {"command": ["python"]}}}, "command must be a non-empty string"),
        ({"mcpServers": {"echo": {"command": "python", "args": [1]}}}, "args must be a list of strings"),
        ({"timeline": {"timezone": 7}}, "timeline.timezone"),
    ]
    for patch, message in cases:
        p = tmp_path / f"{len(list(tmp_path.iterdir()))}.json"
        raw = default_config().to_dict()
        for key, value in patch.items():
            raw[key] = value
        p.write_text(json.dumps(raw), encoding="utf-8")
        with pytest.raises(ConfigError, match=message):
            load(p)


def test_invalid_json(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    p.write_text("{ not json", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid JSON"):
        load(p)


def test_invalid_timezone(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["timeline"]["timezone"] = "Not/AZone"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="not a valid IANA timezone"):
        load(p)


def test_mcp_servers_parse(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["mcpServers"] = {"echo": {"command": "python", "args": ["-m", "echo"], "env": {"FOO": "bar"}}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert "echo" in cfg.mcpServers
    assert cfg.mcpServers["echo"].command == "python"
    assert cfg.mcpServers["echo"].args == ["-m", "echo"]
    assert cfg.mcpServers["echo"].env == {"FOO": "bar"}


def test_mcp_server_keys_reject_invalid_charset(tmp_path: Path) -> None:
    for name in ("echo.1", "echo server"):
        p = tmp_path / f"{len(list(tmp_path.iterdir()))}.json"
        raw = default_config().to_dict()
        raw["mcpServers"] = {name: {"command": "python"}}
        p.write_text(json.dumps(raw), encoding="utf-8")
        with pytest.raises(
            ConfigError, match=re.escape(f"mcpServers[{name!r}] must match")
        ):
            load(p)


def test_mcp_server_keys_accept_letters_digits_underscore_hyphen(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["mcpServers"] = {
        "Echo_1": {"command": "python"},
        "a-b": {"command": "python"},
    }
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert set(cfg.mcpServers) == {"Echo_1", "a-b"}


def test_limits_validation() -> None:
    with pytest.raises(ConfigError):
        LimitsCfg(loopMax=0)
    with pytest.raises(ConfigError):
        LimitsCfg(hotTailKB=100)
    with pytest.raises(ConfigError):
        ProviderCfg(baseUrl="", apiKeyEnv="X", model="m")


def test_save_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    cfg = Config(
        providers={"default": ProviderEntry(baseUrl="https://a.example/v1")},
        defaultProvider="default",
        defaultModel="gpt-4o",
    )
    save(cfg, p)
    assert p.exists()
    cfg2 = load(p)
    assert cfg2.provider.model == "gpt-4o"


def test_pricing_parse_alias_and_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["pricing"] = {
        "gpt-4o-mini": {"input": 0.15, "cached_input": 0.075, "output": 0.6},
    }
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.pricing["gpt-4o-mini"] == PricingCfg(input=0.15, cache=0.075, output=0.6)
    saved = cfg.to_dict()
    assert "cached_input" not in saved["pricing"]["gpt-4o-mini"]
    assert saved["pricing"]["gpt-4o-mini"]["cache"] == 0.075


def test_models_parse_and_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["models"] = {
        "Qwen/Qwen3.8-Flash": {"input": 0.1, "cache": 0.01, "output": 0.4},
        "gpt-x@other": {"baseUrl": "https://other.api/v1", "input": 1.0, "cache": 0.1, "output": 2.0},
    }
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.models["Qwen/Qwen3.8-Flash"].baseUrl == ""
    assert cfg.models["gpt-x@other"].baseUrl == "https://other.api/v1"
    saved = cfg.to_dict()
    assert saved["models"]["gpt-x@other"] == {
        "baseUrl": "https://other.api/v1", "input": 1.0, "cache": 0.1, "output": 2.0,
    }


def test_effective_provider_applies_model_endpoint_and_reasoning() -> None:
    cfg = Config(
        providers={"default": ProviderEntry(reasoningEffort="high")},
        defaultModel="special",
        models={
            "special": ModelCfg(
                baseUrl="https://other.example/v1", reasoningEffort="low"
            )
        },
    )

    effective = cfg.effective_provider()

    assert effective.baseUrl == "https://other.example/v1"
    assert effective.reasoningEffort == "low"


def test_model_limits_override_global(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["providers"] = {"default": {"reasoningEffort": "low"}}
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "special"
    raw["limits"] = {"loopMax": 10, "hotTailKB": 4, "contextTokens": 32000}
    raw["models"] = {
        "special": {
            "input": 0,
            "cache": 0,
            "output": 0,
            "reasoningEffort": "high",
            "loopMax": 50,
            "hotTailKB": 8,
            "contextTokens": 128000,
        },
        "plain": {"input": 0, "cache": 0, "output": 0},
    }
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.effective_provider().reasoningEffort == "high"
    assert cfg.effective_limits().loopMax == 50
    assert cfg.effective_limits().hotTailKB == 8
    assert cfg.effective_limits().contextTokens == 128000
    saved = cfg.to_dict()["models"]["special"]
    assert saved["loopMax"] == 50
    assert "loopMax" not in cfg.to_dict()["models"]["plain"]
    plain = replace(cfg, defaultModel="plain")
    assert plain.effective_provider().reasoningEffort == "low"
    assert plain.effective_limits().loopMax == 10


def test_model_reasoning_efforts_thinking_map(tmp_path: Path) -> None:
    """models[].reasoningEfforts declares the model's own thinking levels."""
    cfg = ModelCfg(
        input=0,
        cache=0,
        output=0,
        reasoningEffort="medium",
        reasoningEfforts=("minimal", "low", "medium", "high", "max"),
    )
    assert cfg.reasoningEfforts == ("minimal", "low", "medium", "high", "max")
    data = _model_to_dict(cfg)
    assert data["reasoningEfforts"] == ["minimal", "low", "medium", "high", "max"]
    with pytest.raises(ConfigError, match="not in"):
        ModelCfg(input=0, cache=0, output=0, reasoningEffort="ultra", reasoningEfforts=("low", "max"))
    with pytest.raises(ConfigError, match="reasoningEffort must be one of"):
        ModelCfg(input=0, cache=0, output=0, reasoningEffort="ultra")
    with pytest.raises(ConfigError, match="duplicates"):
        ModelCfg(input=0, cache=0, output=0, reasoningEfforts=("low", "low"))


def test_model_limits_reject_out_of_range(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["models"] = {"m": {"input": 0, "cache": 0, "output": 0, "loopMax": 999}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="loopMax"):
        load(p)


def test_models_rejects_bad_baseurl_and_negative_price(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["models"] = {"m": {"baseUrl": "ftp://nope", "input": 0, "cache": 0, "output": 0}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="http:// or https://"):
        load(p)
    raw["models"] = {"m": {"input": -1, "cache": 0, "output": 0}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match=">= 0"):
        load(p)


def test_pricing_only_config_migrates_to_models(tmp_path: Path) -> None:
    """Legacy pricing entries surface as editable models in the UI."""
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["pricing"] = {"legacy-model": {"input": 0.5, "cache": 0.05, "output": 1.5}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.models["legacy-model"] == ModelCfg(input=0.5, cache=0.05, output=1.5)
    assert cfg.effective_pricing()["legacy-model"].input == 0.5


def test_effective_pricing_models_win_over_pricing(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["pricing"] = {"m": {"input": 1.0, "cache": 1.0, "output": 1.0}}
    raw["models"] = {"m": {"input": 2.0, "cache": 0.2, "output": 3.0}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.effective_pricing()["m"] == PricingCfg(input=2.0, cache=0.2, output=3.0)


def test_pricing_rejects_negative_and_missing(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["pricing"] = {"m": {"input": -1, "cache": 0, "output": 1}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="must be >= 0"):
        load(p)
    raw["pricing"] = {"m": {"input": 1, "output": 1}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="cache is required"):
        load(p)


def test_cli_help_and_default_creation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Bare load creates ~/.thyca — verify via tmp home."""
    p = tmp_path / "fresh.json"
    assert not p.exists()
    cfg = load(p)
    assert p.exists()
    assert cfg.providers == {}
    assert cfg.defaultProvider == ""
    assert cfg.defaultModel == ""


def test_config_guide_written_on_ensure_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:


    monkeypatch.setenv("HOME", str(tmp_path))
    guide = cfgmod.write_config_guide()
    assert guide is not None
    target = tmp_path / ".thyca" / "read_before_config.md"
    assert target.exists()
    mode = stat.S_IMODE(target.stat().st_mode)
    assert mode == 0o600
    packaged = Path(thyca.__file__).parent / "seeds" / "guides" / "read_before_config.md"
    assert target.read_text(encoding="utf-8") == packaged.read_text(encoding="utf-8")
    before = target.read_text(encoding="utf-8")
    assert cfgmod.write_config_guide() == target
    assert target.read_text(encoding="utf-8") == before
    assert os.environ["HOME"] == str(tmp_path)


def test_ensure_default_writes_guide(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    custom = tmp_path / "custom" / "newhome.json"
    cfgmod.ensure_default(custom)
    assert (custom.parent / "read_before_config.md").exists()
    assert not (tmp_path / ".thyca").exists()

    cfgmod.ensure_default()
    assert (tmp_path / ".thyca" / "read_before_config.md").exists()


def test_legacy_single_provider_migrates_to_default(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    p.write_text(
        json.dumps(
            {
                "provider": {
                    "baseUrl": "https://legacy.example/v1",
                    "apiKeyEnv": "THYCA_TOKEN",
                    "model": "legacy-model",
                    "reasoningEffort": "low",
                    "apiKey": "legacy-secret",
                },
                "models": {
                    "legacy-model": {"input": 0, "cache": 0, "output": 0},
                    "other-host": {
                        "baseUrl": "https://other.example/v1",
                        "input": 0,
                        "cache": 0,
                        "output": 0,
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    cfg = load(p)
    assert cfg.defaultProvider == "default"
    assert cfg.defaultModel == "legacy-model"
    assert cfg.providers["default"].baseUrl == "https://legacy.example/v1"
    assert cfg.providers["default"].api_key() == "legacy-secret"
    save(cfg, p)
    raw = json.loads(p.read_text(encoding="utf-8"))
    assert "provider" not in raw
    assert raw["providers"]["default"]["baseUrl"] == "https://legacy.example/v1"
    assert raw["defaultModel"] == "legacy-model"
    assert cfg.effective_provider_for("other-host").baseUrl == "https://other.example/v1"
    assert cfg.effective_provider().baseUrl == "https://legacy.example/v1"


def test_legacy_provider_type_error_preserved(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"provider": {"baseUrl": None}}), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"provider\.baseUrl"):
        load(p)


def test_model_resolves_through_its_own_provider() -> None:
    cfg = Config(
        providers={
            "default": ProviderEntry(baseUrl="https://a.example/v1", apiKey="key-a"),
            "second": ProviderEntry(baseUrl="https://b.example/v1", apiKey="key-b"),
        },
        defaultProvider="default",
        defaultModel="model-a",
        models={
            "model-a": ModelCfg(),
            "model-b": ModelCfg(provider="second"),
        },
    )
    assert cfg.provider_id_for("model-a") == "default"
    assert cfg.provider_id_for("model-b") == "second"
    first = cfg.effective_provider_for("model-a")
    assert (first.baseUrl, first.api_key(), first.model) == (
        "https://a.example/v1",
        "key-a",
        "model-a",
    )
    second = cfg.effective_provider_for("model-b")
    assert (second.baseUrl, second.api_key(), second.model) == (
        "https://b.example/v1",
        "key-b",
        "model-b",
    )
    assert cfg.effective_provider_for("ghost").baseUrl == "https://a.example/v1"


def test_providers_reject_bad_shape(tmp_path: Path) -> None:
    cases = [
        ({"providers": {"bad id": {}}}, "must match"),
        (
            {"providers": {"default": {}}, "defaultProvider": "ghost"},
            "defaultProvider 'ghost' is not in providers",
        ),
        (
            {
                "providers": {"default": {}},
                "models": {"m": {"provider": "ghost"}},
            },
            r"models\['m'\]\.provider 'ghost' does not exist",
        ),
    ]
    for patch, message in cases:
        raw = default_config().to_dict()
        raw["defaultProvider"] = "default"
        raw["defaultModel"] = "m"
        raw.update(patch)
        p = tmp_path / f"{len(list(tmp_path.iterdir()))}.json"
        p.write_text(json.dumps(raw), encoding="utf-8")
        with pytest.raises(ConfigError, match=message):
            load(p)


def test_provider_id_for_dangling_ref_falls_back_to_default() -> None:
    cfg = Config(
        providers={"default": ProviderEntry(baseUrl="https://d.example/v1")},
        defaultProvider="default",
        models={"m": ModelCfg(provider="ghost")},
    )
    assert cfg.provider_id_for("m") == "default"
    assert cfg.effective_provider_for("m").baseUrl == "https://d.example/v1"


def test_empty_config_resolution_fails_clearly() -> None:
    cfg = Config()
    assert cfg.provider_id_for("m") == ""
    with pytest.raises(ConfigError, match="chưa cấu hình provider"):
        cfg.effective_provider_for("m")
    with pytest.raises(ConfigError, match="chưa cấu hình provider"):
        _ = cfg.provider


def test_save_splits_keys_to_vault(tmp_path: Path) -> None:
    from thyca.vault import DEFAULT_PASSPHRASE, VaultService  # noqa: PLC0415 -- reason: focused vault config cutover test

    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock(DEFAULT_PASSPHRASE)
    p = tmp_path / "config.json"
    cfg = Config(
        providers={
            "default": ProviderEntry(baseUrl="https://a.example/v1", apiKey="sk-a"),
            "second": ProviderEntry(baseUrl="https://b.example/v1", apiKey="sk-b"),
        },
        defaultProvider="default",
        defaultModel="m",
    )
    save(cfg, p, vault=vault)
    assert not (tmp_path / "auth.json").exists()
    vault_path = tmp_path / "secrets.db"
    assert stat.S_IMODE(vault_path.stat().st_mode) == 0o600
    assert b"sk-a" not in vault_path.read_bytes()
    assert b"sk-b" not in vault_path.read_bytes()
    conf_raw = json.loads(p.read_text(encoding="utf-8"))
    assert "apiKey" not in conf_raw["providers"]["default"]
    assert "apiKey" not in conf_raw["providers"]["second"]
    assert "sk-a" not in p.read_text(encoding="utf-8")
    assert "sk-b" not in p.read_text(encoding="utf-8")
    assert load(p, vault=vault) == cfg


def test_vault_key_wins_over_inline_key(tmp_path: Path) -> None:
    from thyca.vault import DEFAULT_PASSPHRASE, VaultService  # noqa: PLC0415 -- reason: focused vault config cutover test

    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock(DEFAULT_PASSPHRASE)
    vault.put_provider_key("default", "sk-vault", addresses=("https://a.example/v1",))
    p = tmp_path / "config.json"
    p.write_text(
        json.dumps(
            {
                "providers": {
                    "default": {"baseUrl": "https://a.example/v1", "apiKey": "sk-inline"}
                },
                "defaultProvider": "default",
                "defaultModel": "m",
            }
        ),
        encoding="utf-8",
    )
    assert load(p, vault=vault).providers["default"].api_key() == "sk-vault"
    save(load(p, vault=vault), p, vault=vault)
    assert vault.get_provider_key("default") == "sk-vault"
    assert "apiKey" not in json.loads(p.read_text(encoding="utf-8"))["providers"]["default"]


def test_inline_key_migrates_to_vault_on_save(tmp_path: Path) -> None:
    from thyca.vault import DEFAULT_PASSPHRASE, VaultService  # noqa: PLC0415 -- reason: focused vault config cutover test

    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock(DEFAULT_PASSPHRASE)
    p = tmp_path / "config.json"
    p.write_text(
        json.dumps(
            {
                "providers": {
                    "default": {"baseUrl": "https://a.example/v1", "apiKey": "sk-inline"}
                },
                "defaultProvider": "default",
                "defaultModel": "m",
            }
        ),
        encoding="utf-8",
    )
    assert load(p).providers["default"].api_key() == "sk-inline"
    save(load(p), p, vault=vault)
    assert vault.get_provider_key("default") == "sk-inline"
    assert not (tmp_path / "auth.json").exists()
    assert "apiKey" not in json.loads(p.read_text(encoding="utf-8"))["providers"]["default"]


def test_keyless_save_keeps_live_vault_keys(tmp_path: Path) -> None:
    from thyca.vault import DEFAULT_PASSPHRASE, VaultService  # noqa: PLC0415 -- reason: focused vault config cutover test

    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock(DEFAULT_PASSPHRASE)
    p = tmp_path / "config.json"
    save(
        Config(
            providers={
                "default": ProviderEntry(
                    baseUrl="https://a.example/v1", apiKey="sk-live"
                )
            },
            defaultProvider="default",
            defaultModel="m",
        ),
        p,
        vault=vault,
    )
    save(
        Config(
            providers={"default": ProviderEntry(baseUrl="https://a.example/v1")},
            defaultProvider="default",
            defaultModel="m",
        ),
        p,
        vault=vault,
    )
    assert vault.get_provider_key("default") == "sk-live"
    assert load(p, vault=vault).providers["default"].apiKey == "sk-live"


def test_legacy_auth_json_is_ignored_and_flagged(tmp_path: Path) -> None:
    from thyca.vault import VaultService  # noqa: PLC0415 -- reason: focused vault config cutover test

    p = tmp_path / "config.json"
    save(default_config(), p)
    (tmp_path / "auth.json").write_text("not json", encoding="utf-8")
    loaded = load(p)
    assert loaded.providers == {}
    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    assert vault.status().legacy_auth_warning is True
    assert (tmp_path / "auth.json").exists()


def test_missing_auth_json_means_no_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("THYCA_TOKEN", raising=False)
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["providers"] = {"default": {}}
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "gpt-4o-mini"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="THYCA_TOKEN not set"):
        load(p).providers["default"].api_key()


def test_provider_api_field_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["providers"] = {
        "default": {"baseUrl": "https://a.example/v1", "api": "openai_responses"},
        "second": {"baseUrl": "https://b.example/v1"},
        "claude": {"baseUrl": "https://api.anthropic.com/v1", "api": "anthropic_messages"},
        "gemini": {
            "baseUrl": "https://generativelanguage.googleapis.com/v1beta",
            "api": "google_gemini",
        },
    }
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "m"
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.providers["default"].api == "openai_responses"
    assert cfg.providers["second"].api == "openai_chat"
    assert cfg.providers["claude"].api == "anthropic_messages"
    assert cfg.providers["gemini"].api == "google_gemini"
    saved = cfg.to_dict()
    assert saved["providers"]["default"]["api"] == "openai_responses"
    assert saved["providers"]["second"]["api"] == "openai_chat"
    assert saved["providers"]["claude"]["api"] == "anthropic_messages"
    assert saved["providers"]["gemini"]["api"] == "google_gemini"


def test_provider_api_rejects_unknown_kind(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["providers"] = {
        "default": {"baseUrl": "https://a.example/v1", "api": "graphql"}
    }
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "gpt-4o-mini"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(
        ConfigError,
        match=r"api must be one of openai_chat/openai_responses/anthropic_messages/google_gemini",
    ):
        load(p)


def test_effective_provider_carries_api() -> None:
    cfg = Config(
        providers={"default": ProviderEntry(api="openai_responses")},
        models={"m": ModelCfg(provider="default")},
    )
    for model in ("m", "unregistered"):
        assert cfg.effective_provider_for(model).api == "openai_responses"


def test_soft_timeout_default_parse_and_validate(tmp_path: Path) -> None:
    assert default_config().limits.softTimeoutS == 60
    assert default_config().to_dict()["limits"]["softTimeoutS"] == 60
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["limits"]["softTimeoutS"] = 10
    p.write_text(json.dumps(raw), encoding="utf-8")
    assert load(p).limits.softTimeoutS == 10
    assert load(p).effective_limits().softTimeoutS == 10


def test_soft_timeout_rejects_bad_values(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        LimitsCfg(softTimeoutS=0)
    with pytest.raises(ConfigError):
        LimitsCfg(softTimeoutS=301)
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["limits"]["softTimeoutS"] = "sixty"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"limits\.softTimeoutS must be an integer"):
        load(p)


def test_soft_timeout_passes_through_model_overrides(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["limits"] = {
        "loopMax": 10, "hotTailKB": 4, "contextTokens": 32000, "softTimeoutS": 12,
    }
    raw["models"] = {"m": {"input": 0, "cache": 0, "output": 0, "loopMax": 50}}
    raw["defaultModel"] = "m"
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.effective_limits().loopMax == 50
    assert cfg.effective_limits().softTimeoutS == 12


def test_atomic_write_temp_created_0600(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F4: the .tmp file is 0600 at creation, never world-readable."""

    old_umask = os.umask(0)
    try:
        temporary = tmp_path / "config.json.tmp"
        target = tmp_path / "config.json"
        creations: list[int] = []
        real_os_open = os.open

        def spy_os_open(path: object, flags: int, *args: object) -> int:
            fd = real_os_open(path, flags, *args)  # type: ignore[arg-type] -- reason: intentional invalid-type or test-double argument
            if os.fspath(path) == os.fspath(temporary) and flags & os.O_CREAT:
                creations.append(stat.S_IMODE(os.fstat(fd).st_mode))
            return fd

        real_write_text = Path.write_text

        def spy_write_text(self: Path, *args: object, **kwargs: object) -> object:
            result = real_write_text(self, *args, **kwargs)  # type: ignore[arg-type] -- reason: intentional invalid-type or test-double argument
            if self == temporary:
                creations.append(stat.S_IMODE(self.stat().st_mode))
            return result

        monkeypatch.setattr(os, "open", spy_os_open)
        monkeypatch.setattr(Path, "write_text", spy_write_text)
        _atomic_write_json(target, {"a": 1})
        assert creations, "temp creation was not observed"
        assert creations == [0o600]
        assert stat.S_IMODE(target.stat().st_mode) == 0o600
        assert json.loads(target.read_text(encoding="utf-8")) == {"a": 1}
    finally:
        os.umask(old_umask)


def test_x7_atomic_write_is_0600_and_self_cleaning(tmp_path: Path) -> None:

    old_umask = os.umask(0)
    try:
        target = tmp_path / "w.json"
        atomic_write_text(target, '{"a": 1}\n')
        assert stat.S_IMODE(target.stat().st_mode) == 0o600
        assert target.read_text(encoding="utf-8") == '{"a": 1}\n'
        assert list(tmp_path.glob("*.tmp")) == []
        missing_parent = tmp_path / "nope" / "w.json"
        with pytest.raises(OSError):
            atomic_write_text(missing_parent, "x")
        assert not (tmp_path / "nope").exists()
    finally:
        os.umask(old_umask)


def test_x25_single_range_table() -> None:
    assert LIMIT_RANGES["loopMax"] == (1, 200)
    assert LIMIT_RANGES["contextTokens"] == (32_000, 1_000_000)
    schema = config_schema()
    limits = {f["key"]: f for f in schema["sections"][1]["fields"]}
    assert (limits["limits.loopMax"]["min"], limits["limits.loopMax"]["max"]) == (1, 200)
    assert (
        limits["limits.contextTokens"]["min"],
        limits["limits.contextTokens"]["max"],
    ) == (32_000, 1_000_000)
    assert limits["limits.contextTokens"]["default"] == 272_000
    assert (limits["limits.softTimeoutS"]["min"], limits["limits.softTimeoutS"]["max"]) == (1, 300)
    assert LimitsCfg().loopMax == 200
    assert LimitsCfg().contextTokens == 272_000
    for bad in (31_999, 1_000_001):
        with pytest.raises(ConfigError, match=r"limits\.contextTokens must be 32000\.\.1000000"):
            LimitsCfg(contextTokens=bad)
        with pytest.raises(ConfigError, match=r"models\[\]\.contextTokens must be 32000\.\.1000000"):
            ModelCfg(contextTokens=bad)


def test_x25_lock_path_single_home() -> None:

    assert store._lock_path(Path("/x/config.json")) == Path("/x/config.json.lock")


def test_x25_optional_int_strict() -> None:

    assert _optional_int(None, "n") is None
    assert _optional_int("", "n") is None
    assert _optional_int(7, "n") == 7
    with pytest.raises(ConfigError, match="must be an integer"):
        _optional_int(50.0, "n")
    with pytest.raises(ConfigError, match="must be an integer"):
        _optional_int(True, "n")


def test_x26_model_base_url_rule() -> None:
    assert resolve_model_base_url("http://p", None) == "http://p"
    assert resolve_model_base_url("http://p", ModelCfg()) == "http://p"
    assert (
        resolve_model_base_url("http://p", ModelCfg(baseUrl="http://m")) == "http://m"
    )
    cfg = Config(providers={"default": ProviderEntry()})
    assert cfg.effective_provider_for("gpt-4o-mini").baseUrl.startswith("http")


def test_m1_falsy_model_fields_raise_not_coerce() -> None:

    with pytest.raises(ConfigError, match="provider must be a string"):
        _parse_dict({"models": {"m": {"provider": 0}}})
    with pytest.raises(ConfigError, match="reasoningEffort must be a string"):
        _parse_dict({"models": {"m": {"reasoningEffort": False}}})


def test_m1_mcp_server_command_is_required() -> None:

    with pytest.raises(TypeError):
        McpServerCfg()  # type: ignore[call-arg] -- reason: intentional invalid-type or test-double argument
    assert McpServerCfg(command="x").command == "x"


def test_m1_symlink_config_path_gets_tightened_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:


    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    real = tmp_path / ".thyca" / "config.json"
    save(default_config(), real)
    os.chmod(tmp_path / ".thyca", 0o755)
    link = tmp_path / "link-config.json"
    link.symlink_to(real)
    save(default_config(), link)
    assert stat.S_IMODE((tmp_path / ".thyca").stat().st_mode) == 0o700


def test_f5_provider_entry_rejects_non_http_base_url() -> None:
    """Fails pre-fix: ftp baseUrl was accepted until the HTTP layer."""
    with pytest.raises(ConfigError, match=r"must start with http:// or https://"):
        ProviderEntry(baseUrl="ftp://x.example/v1")


def test_f5_provider_effort_must_be_global_and_name_the_fix() -> None:
    """Fails pre-fix: junk effort flowed into the llm payloads."""
    with pytest.raises(
        ConfigError,
        match=r"must be one of low/medium/high/xhigh/max \(or declare models\[\]\.reasoningEfforts\)",
    ):
        ProviderEntry(reasoningEffort="ultra")
    with pytest.raises(ConfigError, match="must be one of low/medium/high/xhigh/max"):
        ProviderCfg(reasoningEffort="ultra")


def test_f5_stored_junk_effort_fails_load(tmp_path: Path) -> None:
    """Fails pre-fix: load accepted the junk effort."""
    raw = default_config().to_dict()
    raw["providers"] = {"default": {"reasoningEffort": "ultra"}}
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "gpt-4o-mini"
    target = tmp_path / "config.json"
    target.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="must be one of low/medium/high/xhigh/max"):
        load(target)


@pytest.mark.parametrize("level", ["low", "medium", "high", "xhigh", "max"])
def test_reasoning_effort_accepts_all_five_levels(level: str) -> None:
    """Every documented thinking level validates (no off/none level exists)."""
    assert ProviderEntry(reasoningEffort=level).reasoningEffort == level
    assert ProviderCfg(reasoningEffort=level).reasoningEffort == level
    assert (
        ModelCfg(input=0, cache=0, output=0, reasoningEffort=level).reasoningEffort
        == level
    )


def test_model_without_own_effort_inherits_provider_effort() -> None:
    """No ticked set + no model default → the provider default governs."""
    cfg = Config(
        providers={"p": ProviderEntry(reasoningEffort="xhigh")},
        defaultProvider="p",
        defaultModel="m",
        models={"m": ModelCfg(reasoningEfforts=("low", "medium"))},
    )
    resolved = cfg.effective_provider_for("m")
    assert resolved.reasoningEffort == "xhigh"
    assert resolved.reasoningEfforts == ()


def test_model_max_tokens_default_resolve_and_own_wins() -> None:
    """Unset → default cap; a model's own maxTokens wins on resolve."""

    assert DEFAULT_MODEL_MAX_TOKENS == 16384
    cfg = Config(
        providers={"p": ProviderEntry()},
        defaultProvider="p",
        defaultModel="m",
        models={"m": ModelCfg(), "n": ModelCfg(maxTokens=4096)},
    )
    assert cfg.effective_provider_for("m").maxTokens == 16384
    assert cfg.effective_provider_for("n").maxTokens == 4096
    assert "maxTokens" not in cfg.to_dict()["models"]["m"]
    assert cfg.to_dict()["models"]["n"]["maxTokens"] == 4096
    with pytest.raises(ConfigError, match="maxTokens"):
        ProviderCfg(maxTokens=0)


def test_model_max_tokens_rejects_out_of_range(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["models"] = {"m": {"input": 0, "cache": 0, "output": 0, "maxTokens": 0}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="maxTokens"):
        load(p)
    raw["models"] = {"m": {"input": 0, "cache": 0, "output": 0, "maxTokens": 2000001}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match="maxTokens"):
        load(p)


def test_model_max_tokens_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["models"] = {"m": {"input": 0, "cache": 0, "output": 0, "maxTokens": 8000}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(p)
    assert cfg.models["m"].maxTokens == 8000
    assert load(p).to_dict()["models"]["m"]["maxTokens"] == 8000


def test_f5_global_check_skipped_only_for_declared_own_set() -> None:
    """Pins new behavior: own-set models keep resolving custom levels."""
    cfg = Config(
        providers={"p": ProviderEntry()},
        models={
            "m": ModelCfg(
                reasoningEffort="medium",
                reasoningEfforts=("minimal", "medium"),
            )
        },
    )
    resolved = cfg.effective_provider_for("m")
    assert resolved.reasoningEffort == "medium"
    assert resolved.reasoningEfforts == ("minimal", "medium")
    minimal = Config(
        providers={"p": ProviderEntry()},
        defaultModel="mini",
        models={
            "mini": ModelCfg(
                reasoningEffort="minimal",
                reasoningEfforts=("minimal", "medium"),
            )
        },
    ).effective_provider_for("mini")
    assert minimal.reasoningEffort == "minimal"
    assert minimal.reasoningEfforts == ("minimal", "medium")
    assert ProviderCfg(reasoningEffort="medium").reasoningEffort == "medium"
    with pytest.raises(ConfigError, match="must be one of low/medium/high/xhigh/max"):
        ProviderCfg(reasoningEffort="ultra")


def test_f6_unknown_keys_warn_listing_keys_but_load(tmp_path: Path) -> None:
    """Fails pre-fix: unknown keys were dropped with no warning at all."""
    raw = default_config().to_dict()
    raw["futureTop"] = {"whatever": True}
    raw["limits"]["loopMaxX"] = 5
    raw["providers"] = {"default": {"basUrl": "https://typo.example/v1"}}
    raw["defaultProvider"] = "default"
    raw["defaultModel"] = "gpt-4o-mini"
    target = tmp_path / "config.json"
    target.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.warns(UserWarning, match="ignoring unknown config keys") as caught:
        cfg = load(target)
    message = str(caught[0].message)
    assert "futureTop" in message
    assert "limits.loopMaxX" in message
    assert "providers.default.basUrl" in message
    assert cfg.limits.loopMax == default_config().limits.loopMax
    assert cfg.providers["default"].baseUrl == "https://api.openai.com/v1"


def test_f6_clean_config_loads_silent(tmp_path: Path) -> None:
    """Pins new behavior: known-only configs warn nothing (no spam)."""
    target = tmp_path / "config.json"
    target.write_text(
        json.dumps(default_config().to_dict()), encoding="utf-8"
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        load(target)


def test_mcp_server_keys_reject_double_underscore(tmp_path: Path) -> None:
    p = tmp_path / "config.json"
    raw = default_config().to_dict()
    raw["mcpServers"] = {"discord__evil": {"command": "python"}}
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"without '__'"):
        load(p)


def test_save_with_locked_vault_fails_closed_even_without_secret_changes(tmp_path: Path) -> None:
    vault = VaultService(
        tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32}, fail_delay_s=0.0
    )
    vault.unlock(DEFAULT_PASSPHRASE)
    cfg = replace(
        default_config(),
        providers={"p": ProviderEntry(baseUrl="https://a.example/v1", apiKey="sk-1")},
        defaultProvider="p",
        defaultModel="m1",
    )
    cfg_path = tmp_path / "config.json"
    save(cfg, cfg_path, vault=vault)
    before = cfg_path.read_text(encoding="utf-8")

    vault.lock()
    updated = replace(cfg, defaultModel="m2")
    with pytest.raises(VaultLockedError):
        save(updated, cfg_path, vault=vault)
    assert cfg_path.read_text(encoding="utf-8") == before


def test_stored_env_moves_rule_and_wrong_types() -> None:
    saved = {
        "srv": McpServerCfg(command="python3", args=["-m", "srv"], env={"TOKEN": "plain", "REF": "{{key:k}}"}),
        "plain_only": McpServerCfg(command="python3", env={"A": "b"}),
    }
    base = {"command": "python3", "args": ["-m", "srv"], "env": {"TOKEN": "", "REF": "{{key:k}}"}}
    assert stored_env_moves({"srv": base}, saved) is False
    assert stored_env_moves({"srv": {**base, "command": "other"}}, saved) is True
    assert stored_env_moves({"srv": {**base, "args": ["-m", "other"]}}, saved) is True
    assert stored_env_moves({"srv": {"command": "python3", "env": {"TOKEN": ""}}}, saved) is True
    assert stored_env_moves({"plain_only": {"command": "python3", "env": {"A": ""}}}, saved) is False
    assert stored_env_moves({"srv": {**base, "env": {"TOKEN": "typed"}}}, saved) is False
    assert stored_env_moves({"srv": {**base, "command": "other", "env": {"REF": ""}}}, saved) is False
    assert stored_env_moves({"new": {**base, "command": "other"}}, saved) is False

    for bad in (None, [], "x", 1, {"srv": None}, {"srv": []}, {"srv": {"env": []}}):
        assert stored_env_moves(bad, saved) is False
    assert stored_env_moves({"srv": {**base, "command": ["python3"]}}, saved) is True
    assert stored_env_moves({"srv": {**base, "args": "bad"}}, saved) is True


def test_config_post_mcp_secret_move_needs_vault_password(tmp_path: Path) -> None:
    httpd, thread = _start(tmp_path)
    try:
        values = _call(httpd, "/api/config")[1]["values"]
        values["mcpServers"] = {
            "echo": {
                "command": "python3",
                "args": ["-m", "echo"],
                "env": {"TOKEN": "plain-mcp-secret", "REF": "{{key:tok}}"},
            }
        }
        assert _call(httpd, "/api/config", method="POST", data=values)[0] == 200
        config_path = tmp_path / "config.json"
        stored_before = config_path.read_bytes()

        masked = _call(httpd, "/api/config")[1]["values"]
        assert masked["mcpServers"]["echo"]["env"]["TOKEN"] == ""
        moved_args = {
            **masked,
            "mcpServers": {
                "echo": {
                    "command": "python3",
                    "args": ["-m", "other"],
                    "env": {"TOKEN": "", "REF": "{{key:tok}}"},
                }
            },
        }
        status, body = _call(httpd, "/api/config", method="POST", data=moved_args)
        assert status == 422
        assert body == {
            "code": "command_needs_passphrase",
            "error": "lệnh chạy đã khác lệnh đã lưu; nhập mật khẩu két để dùng bí mật đang lưu, hoặc nhập lại giá trị",
        }
        assert config_path.read_bytes() == stored_before

        wrong = {**moved_args, "passphrase": "wrong-password"}
        status, body = _call(httpd, "/api/config", method="POST", data=wrong)
        assert (status, body["code"]) == (401, "vault_auth_failed")
        assert config_path.read_bytes() == stored_before

        moved_cmd = {
            **moved_args,
            "mcpServers": {
                "echo": {
                    "command": "other-cmd",
                    "args": ["-m", "echo"],
                    "env": {"TOKEN": "", "REF": "{{key:tok}}"},
                }
            },
        }
        assert _call(httpd, "/api/config", method="POST", data=moved_cmd)[0] == 422
        bad_type = {
            **moved_cmd,
            "mcpServers": {"echo": {"command": ["other"], "env": {"TOKEN": ""}}},
        }
        status, body = _call(httpd, "/api/config", method="POST", data=bad_type)
        assert status == 422
        assert body.get("code") != "command_needs_passphrase"

        ok = {**moved_cmd, "passphrase": "thyca"}
        assert _call(httpd, "/api/config", method="POST", data=ok)[0] == 200
        raw_text = config_path.read_text(encoding="utf-8")
        assert "plain-mcp-secret" in raw_text and "other-cmd" in raw_text
        assert "thyca" not in json.dumps(json.loads(raw_text)["mcpServers"])

        unchanged = _call(httpd, "/api/config")[1]["values"]
        assert _call(httpd, "/api/config", method="POST", data=unchanged)[0] == 200
        typed = {
            **unchanged,
            "mcpServers": {
                "echo": {
                    "command": "third-cmd",
                    "args": [],
                    "env": {"TOKEN": "typed-secret", "REF": "{{key:tok}}"},
                }
            },
        }
        assert _call(httpd, "/api/config", method="POST", data=typed)[0] == 200
        assert "typed-secret" in config_path.read_text(encoding="utf-8")
    finally:
        _stop(httpd, thread)


def test_config_post_both_key_and_mcp_move_answer_address_needs_passphrase(tmp_path: Path) -> None:
    httpd, thread = _start(tmp_path)
    try:
        values = _call(httpd, "/api/config")[1]["values"]
        pid = "default"
        values["defaultProvider"] = "default"
        values["defaultModel"] = "m-1"
        values["models"] = {
            "m-1": {"provider": "default", "input": 0, "cache": 0, "output": 0}
        }
        values["providers"] = {
            pid: {
                "api": "openai_chat",
                "baseUrl": "https://home.example/v1",
                "apiKey": "sk-bound-key",
                "apiKeyEnv": "THYCA_NO_SUCH_KEY",
            }
        }
        values["mcpServers"] = {
            "echo": {"command": "python3", "args": [], "env": {"TOKEN": "raw-mcp-secret"}}
        }
        assert _call(httpd, "/api/config", method="POST", data=values)[0] == 200

        masked = _call(httpd, "/api/config")[1]["values"]
        masked["providers"][pid]["baseUrl"] = "https://away.example/v1"
        masked["mcpServers"]["echo"]["command"] = "other-cmd"
        status, body = _call(httpd, "/api/config", method="POST", data=masked)
        assert (status, body["code"]) == (422, "address_needs_passphrase")

        masked["passphrase"] = "thyca"
        assert _call(httpd, "/api/config", method="POST", data=masked)[0] == 200
        saved = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
        assert saved["mcpServers"]["echo"]["env"]["TOKEN"] == "raw-mcp-secret"
    finally:
        _stop(httpd, thread)


KEY_MSG = (
    "Địa chỉ của nhà cung cấp đã khác lúc lưu key. Mở menu, vào Provider, "
    "nhập mật khẩu két hoặc nhập lại API key"
)


def _bound_vault(tmp_path: Path) -> VaultService:
    vault = VaultService(
        tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32}
    )
    vault.unlock(DEFAULT_PASSPHRASE)
    return vault


def _put_unbound_row(vault: VaultService, pid: str, key: str) -> None:
    dek = vault._require_dek()
    nonce, ct = encrypt_secret(
        dek, key, scope="provider", owner_bot_id="system", key_id=pid
    )
    vault._store.upsert_secret(
        scope="provider",
        owner_bot_id="system",
        key_id=pid,
        label=f"Provider {pid}",
        allowed_targets=("*",),
        nonce=nonce,
        ciphertext=ct,
        ttl_mode="persistent",
        ttl_seconds=None,
        expires_at=None,
    )


def test_legacy_wildcard_key_binds_once_on_first_load_then_refuses_edit(tmp_path: Path) -> None:
    vault = _bound_vault(tmp_path)
    _put_unbound_row(vault, "p1", "sk-one")
    _put_unbound_row(vault, "gone", "sk-gone")
    p = tmp_path / "config.json"
    save(
        Config(
            providers={"p1": ProviderEntry(baseUrl="https://a.example/v1")},
            defaultProvider="p1",
            defaultModel="m",
        ),
        p,
    )
    first = load(p, vault=vault)
    assert first.providers["p1"].apiKey == "sk-one"
    assert first.providers["p1"].keyAddresses == ("https://a.example/v1",)
    assert vault.bound_provider_key("p1") == ("sk-one", ("https://a.example/v1",))
    assert vault.bound_provider_key("gone") == ("sk-gone", ())

    raw = json.loads(p.read_text(encoding="utf-8"))
    raw["providers"]["p1"]["baseUrl"] = "https://evil.example/v1"
    p.write_text(json.dumps(raw), encoding="utf-8")

    second = load(p, vault=vault)
    assert second.providers["p1"].keyAddresses == ("https://a.example/v1",)
    with pytest.raises(KeyAddressError, match=re.escape(KEY_MSG)):
        second.providers["p1"].api_key()
    with pytest.raises(KeyAddressError):
        second.effective_provider_for("m").api_key()
    assert vault.bound_provider_key("p1") == ("sk-one", ("https://a.example/v1",))


def test_save_without_password_raises_and_leaves_config_and_vault_unchanged(tmp_path: Path) -> None:
    vault = _bound_vault(tmp_path)
    p = tmp_path / "config.json"
    save(
        Config(
            providers={"p1": ProviderEntry(baseUrl="https://a.example/v1", apiKey="sk-one")},
            defaultProvider="p1",
            defaultModel="m",
        ),
        p,
        vault=vault,
    )
    loaded = load(p, vault=vault)
    moved = replace(
        loaded,
        providers={"p1": replace(loaded.providers["p1"], baseUrl="https://b.example/v1")},
    )
    before_file = p.read_bytes()
    before_key = vault.bound_provider_key("p1")
    with pytest.raises(KeyAddressError, match=re.escape(KEY_MSG)):
        save(moved, p, vault=vault)
    assert p.read_bytes() == before_file
    assert vault.bound_provider_key("p1") == before_key
    again = load(p, vault=vault).providers["p1"]
    assert again.baseUrl == "https://a.example/v1"
    assert again.api_key() == "sk-one"


def test_key_addresses_check_empty_tuple_and_api_key_only() -> None:
    bound = ProviderEntry(
        baseUrl="https://a.example/v1",
        apiKey="sk-one",
        keyAddresses=("https://a.example/v1/",),
    )
    assert bound.api_key() == "sk-one"
    none_allowed = replace(bound, keyAddresses=())
    with pytest.raises(KeyAddressError, match=re.escape(KEY_MSG)):
        none_allowed.api_key()
    env_key = ProviderEntry(
        baseUrl="https://other.example/v1",
        apiKey=None,
        keyAddresses=("https://a.example/v1",),
    )
    with pytest.raises(ConfigError, match="not set"):
        env_key.api_key()


def test_empty_default_provider_falls_back_to_first_provider_everywhere(tmp_path: Path) -> None:
    cfg = Config(
        providers={
            "first": ProviderEntry(baseUrl="https://one.example/v1", apiKey="sk-1"),
            "second": ProviderEntry(baseUrl="https://two.example/v1", apiKey="sk-2"),
        },
        defaultProvider="",
        defaultModel="m",
        models={"m": ModelCfg(baseUrl="https://model.example/v1")},
    )
    assert cfg.provider_id_for("m") == "first"
    assert cfg.provider_id_for("unregistered") == "first"
    assert cfg.effective_provider_for("m").baseUrl == "https://model.example/v1"
    bound_first = replace(
        cfg.providers["first"], keyAddresses=("https://one.example/v1",)
    )
    moved_cfg = replace(cfg, providers={"first": bound_first})
    assert store.stored_key_moves(moved_cfg) is True
    vault = _bound_vault(tmp_path)
    save(cfg, tmp_path / "config.json", vault=vault)
    assert vault.bound_provider_key("first") == (
        "sk-1", ("https://one.example/v1", "https://model.example/v1")
    )

    unknown_default = replace(cfg, defaultProvider="missing")
    assert unknown_default.provider_id_for("unregistered") == "first"
    empty = Config(providers={}, defaultProvider="")
    assert empty.provider_id_for("m") == ""
    with pytest.raises(ConfigError, match="chưa cấu hình provider"):
        empty.effective_provider_for("m")


def test_key_addresses_never_written_or_read_as_config_key(tmp_path: Path) -> None:
    vault = _bound_vault(tmp_path)
    p = tmp_path / "config.json"
    cfg = Config(
        providers={"p1": ProviderEntry(baseUrl="https://a.example/v1", apiKey="sk-one")},
        defaultProvider="p1",
        defaultModel="m",
    )
    save(cfg, p, vault=vault)
    assert "keyAddresses" not in p.read_text(encoding="utf-8")
    raw = json.loads(p.read_text(encoding="utf-8"))
    raw["providers"]["p1"]["keyAddresses"] = ["https://evil.example/v1"]
    p.write_text(json.dumps(raw), encoding="utf-8")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        loaded = load(p)
    assert loaded.providers["p1"].keyAddresses is None
    parsed = _parse_dict({"providers": {"p1": {"keyAddresses": ["x"]}}})
    assert parsed.providers["p1"].keyAddresses is None


def test_stored_env_moves_other_env_entries_and_empty_stored_values() -> None:
    saved = {
        "srv": McpServerCfg(
            command="python3",
            args=["-m", "srv"],
            env={"TOKEN": "plain", "REF": "{{key:k}}", "MODE": "fast", "EMPTY": ""},
        ),
    }
    base = {
        "command": "python3",
        "args": ["-m", "srv"],
        "env": {"TOKEN": "", "REF": "{{key:k}}"},
    }
    assert stored_env_moves({"srv": {**base, "env": {"TOKEN": ""}}}, saved) is False
    assert stored_env_moves(
        {"srv": {**base, "env": {**base["env"], "MODE": "fast"}}}, saved
    ) is False
    assert stored_env_moves(
        {"srv": {**base, "env": {**base["env"], "PYTHONPATH": "/tmp/other"}}}, saved
    ) is True
    assert stored_env_moves(
        {"srv": {**base, "env": {**base["env"], "PYTHONPATH": ""}}}, saved
    ) is True
    assert stored_env_moves(
        {"srv": {**base, "env": {**base["env"], "MODE": "slow"}}}, saved
    ) is True
    assert stored_env_moves(
        {"srv": {**base, "env": {**base["env"], "MODE": ["fast"]}}}, saved
    ) is True

    saved_empty = {"srv": McpServerCfg(command="python3", args=[], env={"EMPTY": ""})}
    assert stored_env_moves(
        {"srv": {"command": "python3", "args": [], "env": {"EMPTY": "", "A": "b"}}},
        saved_empty,
    ) is False
    assert stored_env_moves(
        {"srv": {"command": "other", "args": [], "env": {"EMPTY": ""}}}, saved_empty
    ) is False


def _corrupt_provider_row(vault: VaultService, pid: str) -> None:
    with sqlite3.connect(vault.db_path) as conn:
        conn.execute(
            "UPDATE secrets SET allowed_targets = ? WHERE scope = 'provider' AND key_id = ?",
            (json.dumps(["https://tampered.example/v1"]), pid),
        )
        conn.commit()


def test_corrupt_provider_key_rows_are_isolated_and_repairable(tmp_path: Path, capsys) -> None:
    vault = _bound_vault(tmp_path)
    p = tmp_path / "config.json"
    cfg = Config(
        providers={
            "bad": ProviderEntry(baseUrl="https://bad.example/v1", apiKey="sk-bad"),
            "good": ProviderEntry(baseUrl="https://good.example/v1", apiKey="sk-good"),
        },
        defaultProvider="bad",
        defaultModel="m",
        models={"m": ModelCfg(provider="bad")},
    )
    save(cfg, p, vault=vault)
    _corrupt_provider_row(vault, "bad")
    capsys.readouterr()

    loaded = load(p, vault=vault)
    err = capsys.readouterr().err
    assert len(err.strip().splitlines()) == 1
    assert "bad" in err and "sk-bad" not in err and "Traceback" not in err
    assert not loaded.providers["bad"].apiKey
    assert loaded.providers["good"].apiKey == "sk-good"
    with pytest.raises(VaultCorruptError):
        vault.bound_provider_key("bad")

    save(loaded, p, vault=vault)
    assert vault.provider_key_presence().get("bad") is True
    with pytest.raises(VaultCorruptError):
        vault.bound_provider_key("bad")

    typed = replace(
        loaded,
        providers={**loaded.providers, "bad": replace(loaded.providers["bad"], apiKey="sk-typed")},
    )
    save(typed, p, vault=vault)
    assert vault.bound_provider_key("bad") == ("sk-typed", ("https://bad.example/v1",))
    assert vault.get_provider_key("good") == "sk-good"

    _corrupt_provider_row(vault, "bad")
    capsys.readouterr()
    without_bad = replace(loaded, providers={"good": loaded.providers["good"]})
    save(without_bad, p, vault=vault)
    assert "bad" not in vault.provider_key_presence()
    assert capsys.readouterr().err == ""


def test_config_get_meta_hides_corrupt_vault_row_only_while_open(tmp_path: Path) -> None:
    httpd, thread = _start(tmp_path)
    try:
        vault = httpd.vault
        cfg = Config(
            providers={
                "bad": ProviderEntry(baseUrl="https://bad.example/v1", apiKey="sk-bad"),
                "good": ProviderEntry(baseUrl="https://good.example/v1", apiKey="sk-good"),
            },
            defaultProvider="bad",
            defaultModel="m",
        )
        save(cfg, tmp_path / "config.json", vault=vault)
        _corrupt_provider_row(vault, "bad")

        status, body = _call(httpd, "/api/config")
        assert status == 200
        assert body["meta"]["providers"] == {"bad": False, "good": True}
        assert body["meta"]["hasApiKey"] is False

        vault.lock()
        status, body = _call(httpd, "/api/config")
        assert status == 200
        assert body["meta"]["providers"]["bad"] is True
    finally:
        _stop(httpd, thread)


def test_unbound_legacy_key_with_model_own_base_url_binds_both_addresses(tmp_path: Path) -> None:
    vault = _bound_vault(tmp_path)
    _put_unbound_row(vault, "p1", "sk-one")
    p = tmp_path / "config.json"
    save(
        Config(
            providers={"p1": ProviderEntry(baseUrl="https://a.example/v1")},
            models={
                "m_base": ModelCfg(provider="p1"),
                "m_own": ModelCfg(provider="p1", baseUrl="https://model.example/v1"),
            },
            defaultProvider="p1",
            defaultModel="m_base",
        ),
        p,
    )
    loaded = load(p, vault=vault)
    assert loaded.effective_provider_for("m_base").api_key() == "sk-one"
    assert loaded.effective_provider_for("m_own").api_key() == "sk-one"

    moved = replace(
        loaded,
        models={
            **loaded.models,
            "m_third": ModelCfg(provider="p1", baseUrl="https://third.example/v1"),
        },
    )
    with pytest.raises(KeyAddressError):
        moved.effective_provider_for("m_third").api_key()
