"""Policy seam: every submit passes policy.check() first.

Default allow-all; ``thyca/bots/policy.py`` holds the rules of the bots.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from typing import Protocol

from thyca.core.protocol import ToolCall


class PolicyDenied(Exception):
    """Raised by Policy.check to refuse a tool call."""


class Grant(Protocol):
    """Object carried from ``Policy.approve`` into the guarded tool execution."""

    def __call__(self) -> AbstractContextManager[None]: ...


class Policy:
    """Entry hook; the default allows every call."""

    def check(self, call: ToolCall) -> None:
        """Approve the call, or raise PolicyDenied with the reason."""

    async def approve(self, call: ToolCall) -> Grant | None:
        """Ask for user confirmation when required; raise PolicyDenied to refuse."""
