"""Config package for the single Thyca config file (``~/.thyca/config.json``).

Layout (SOLID split of the old single module):

- :mod:`errors`, :mod:`defaults`, :mod:`validation`, :mod:`secrets` — shared kernel
- :mod:`providers`, :mod:`mcp`, :mod:`pricing`, :mod:`models`, :mod:`timeline`,
  :mod:`limits` — one entity per file
- :mod:`root` — the ``Config`` aggregate (wire form + resolution policy)
- :mod:`parsing` — raw-dict parsing and legacy migration
- :mod:`store` — file I/O (load / atomic save / defaults / guide)

Import-compatible with the old ``thyca/configs.py``: ``from thyca.configs import
Config, load, save, ...`` keeps working.
"""
from __future__ import annotations

from .defaults import (
    ANTHROPIC_BASE_URL,
    DEFAULT_LIMITS_CONTEXT_TOKENS,
    DEFAULT_LIMITS_CONTEXT_TOKENS_MAX,
    DEFAULT_LIMITS_HOT_TAIL_KB,
    DEFAULT_LIMITS_LOOP_MAX,
    DEFAULT_LIMITS_SOFT_TIMEOUT_S,
    DEFAULT_PROVIDER_API,
    DEFAULT_PROVIDER_API_KEY_ENV,
    DEFAULT_PROVIDER_BASE_URL,
    DEFAULT_PROVIDER_ID,
    DEFAULT_PROVIDER_MODEL,
    DEFAULT_PROVIDER_REASONING_EFFORT,
    DEFAULT_TIMELINE_TIMEZONE,
    GOOGLE_GEMINI_BASE_URL,
    PROVIDER_APIS,
    REASONING_EFFORTS,
)
from .errors import ConfigError, KeyAddressError, KeyLockedError, ProviderKeyError
from .limits import LimitsCfg
from .mcp import McpServerCfg
from .models import ModelCfg, _model_to_dict
from .parsing import _parse_dict
from .pricing import PricingCfg
from .providers import ProviderCfg, ProviderEntry
from .root import Config, resolve_model_base_url
from .schema import config_schema
from .secrets import (
    bind_stored_keys,
    merge_saved_keys,
    merge_saved_mcp_env,
    merge_vault_keys,
    moved_key_providers,
    readable_provider_key,
    same_address,
    stored_env_moves,
    stored_key_moves,
)
from .store import (
    GUIDE_NAME,
    FileLock,
    atomic_write_text,
    config_path,
    default_config,
    ensure_default,
    ensure_thyca_dir,
    load,
    save,
    write_config_guide,
)
from .timeline import TimelineCfg

__all__ = [
    "ANTHROPIC_BASE_URL",
    "DEFAULT_LIMITS_CONTEXT_TOKENS",
    "DEFAULT_LIMITS_CONTEXT_TOKENS_MAX",
    "DEFAULT_LIMITS_HOT_TAIL_KB",
    "DEFAULT_LIMITS_LOOP_MAX",
    "DEFAULT_LIMITS_SOFT_TIMEOUT_S",
    "DEFAULT_PROVIDER_API",
    "DEFAULT_PROVIDER_API_KEY_ENV",
    "DEFAULT_PROVIDER_BASE_URL",
    "DEFAULT_PROVIDER_ID",
    "DEFAULT_PROVIDER_MODEL",
    "DEFAULT_PROVIDER_REASONING_EFFORT",
    "DEFAULT_TIMELINE_TIMEZONE",
    "GOOGLE_GEMINI_BASE_URL",
    "GUIDE_NAME",
    "PROVIDER_APIS",
    "REASONING_EFFORTS",
    "Config",
    "ConfigError",
    "FileLock",
    "KeyAddressError",
    "KeyLockedError",
    "LimitsCfg",
    "McpServerCfg",
    "ModelCfg",
    "PricingCfg",
    "ProviderCfg",
    "ProviderEntry",
    "ProviderKeyError",
    "TimelineCfg",
    "_model_to_dict",
    "_parse_dict",
    "atomic_write_text",
    "bind_stored_keys",
    "config_path",
    "config_schema",
    "default_config",
    "ensure_default",
    "ensure_thyca_dir",
    "load",
    "merge_saved_keys",
    "merge_saved_mcp_env",
    "merge_vault_keys",
    "moved_key_providers",
    "readable_provider_key",
    "resolve_model_base_url",
    "same_address",
    "save",
    "stored_env_moves",
    "stored_key_moves",
    "write_config_guide",
]
