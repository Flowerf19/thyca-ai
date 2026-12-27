from __future__ import annotations

from dataclasses import replace

from thyca.conversations.runtime.wire import is_group_reading, is_sidecar_message
from thyca.core.protocol import Message
from thyca.llms.prompt_manager import PromptManager
from thyca.memories.active import ActiveSnapshot

from .stage import Stage


def _is_compaction_marker(message: Message) -> bool:
    return message.role == "system" and (message.content or "").startswith(
        "[compaction: "
    )


class Assemble:
    def __init__(self, prompts: PromptManager | None = None) -> None:
        self._prompts = prompts or PromptManager()

    def assemble(self, stage: Stage, user_msg: str, *, append_user: bool = True) -> None:
        if append_user and not isinstance(user_msg, str):
            raise ValueError("user_msg must be a string")
        markers = [
            message
            for message in stage.messages
            if _is_compaction_marker(message) and not is_sidecar_message(message)
        ]
        messages = [
            message
            for message in stage.messages
            if message.role != "system" and not is_sidecar_message(message)
        ]
        insert_at = 0
        if isinstance(stage.hot, ActiveSnapshot):
            messages.insert(0, Message(role="system", content=self._prompts.build(stage.hot)))
            insert_at = 1
        messages[insert_at:insert_at] = markers
        if append_user:
            messages.append(Message(role="user", content=user_msg))
        stage.messages = messages

    def attach_live(self, stage: Stage) -> None:
        """Put the per-turn live sections on the newest user message in the wire copy.

        INVARIANT: call only after that message was persisted: the sections are
        never part of the saved conversation."""
        if not isinstance(stage.hot, ActiveSnapshot):
            return
        section = self._prompts.live_section(stage.hot)
        if not section:
            return
        for index in range(len(stage.messages) - 1, -1, -1):
            message = stage.messages[index]
            if message.role == "user" and not is_group_reading(message):
                stage.messages[index] = replace(
                    message, content=f"{message.content}\n{section}")
                return
