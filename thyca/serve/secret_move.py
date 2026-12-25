"""Shared passphrase gate for moving stored secrets to a new destination."""
from __future__ import annotations

from typing import TYPE_CHECKING

from thyca.vault import VaultAuthError, VaultError

if TYPE_CHECKING:
    from thyca.vault import VaultService


def _key_may_move(
    handler,
    vault: VaultService | None,
    passphrase: object,
    *,
    mcp_only: bool = False,
) -> bool:
    """Whether stored secrets may move; when not, the answer is already sent.

    SECURITY: only the vault passphrase of this very request opens the way."""
    if vault is None or passphrase in (None, ""):
        if mcp_only:
            handler._json(422, {
                "code": "command_needs_passphrase",
                "error": (
                    "lệnh chạy đã khác lệnh đã lưu; nhập mật khẩu két để dùng bí mật đang lưu, "
                    "hoặc nhập lại giá trị"
                ),
            })
        else:
            handler._json(422, {
                "code": "address_needs_passphrase",
                "error": "địa chỉ khác địa chỉ đã lưu; nhập mật khẩu két để dùng key đang lưu, hoặc nhập lại API key",
            })
        return False
    try:
        action = "move_mcp_secret" if mcp_only else "move_provider_key"
        vault.confirm_passphrase(passphrase, action)
    except VaultAuthError as exc:
        handler._json(401, {"code": exc.code, "error": "mật khẩu két không đúng"})
        return False
    except VaultError as exc:
        handler._json(503, {"code": exc.code, "error": "vault unavailable"})
        return False
    return True
