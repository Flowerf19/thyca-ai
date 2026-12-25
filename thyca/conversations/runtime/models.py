from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from thyca.core.protocol import Message


def is_blank(conversation: ConversationRuntime) -> bool:
    from thyca.conversations.runtime.wire import is_group_reading  # noqa: PLC0415 -- reason: break circular import with conversations.runtime.wire

    return not any(
        item.role == "user"
        and not is_group_reading(item)
        and item.content
        and item.content.strip()
        for item in conversation.messages
    )


@dataclass
class ConversationRuntime:
    conversation_id: str
    path: Path
    messages: list[Message]
    bots: list[str] | None = None
    dm_bot: str | None = None
    title: str | None = None
