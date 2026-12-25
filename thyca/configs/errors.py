"""Shared error type for the config package."""
from __future__ import annotations


class ConfigError(RuntimeError):
    """Config is malformed, unavailable, or cannot be written safely."""


class KeyAddressError(ConfigError):
    """Stored provider key is used at an address it was not saved for."""

    def __init__(
        self,
        message: str = (
            "Địa chỉ của nhà cung cấp đã khác lúc lưu key. Mở menu, vào Provider, "
            "nhập mật khẩu két hoặc nhập lại API key"
        ),
    ) -> None:
        super().__init__(message)
