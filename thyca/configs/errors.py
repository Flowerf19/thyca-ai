"""Shared error type for the config package."""
from __future__ import annotations


class ConfigError(RuntimeError):
    """Config is malformed, unavailable, or cannot be written safely."""


class ProviderKeyError(ConfigError):
    """A stored provider key cannot be used now; the text is safe to show the user."""

    code: str = "provider_key_error"


class KeyLockedError(ProviderKeyError):
    """The provider key is in the vault and the vault is locked."""

    code = "vault_locked"

    def __init__(
        self,
        message: str = (
            "Két bảo mật đang khóa nên chưa dùng được API key. Tải lại trang, "
            "nhập mật khẩu két để mở khóa rồi gửi lại"
        ),
    ) -> None:
        super().__init__(message)


class KeyAddressError(ProviderKeyError):
    """Stored provider key is used at an address it was not saved for."""

    code = "key_address_changed"

    def __init__(
        self,
        message: str = (
            "Địa chỉ của nhà cung cấp đã khác lúc lưu key. Mở menu, vào Provider, "
            "nhập mật khẩu két hoặc nhập lại API key"
        ),
    ) -> None:
        super().__init__(message)
