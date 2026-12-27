---
status: accepted
created: 2026-12-26
last_updated: 2026-12-26
---

# Decision — where the changing parts of a prompt stand, and what a bot is told about tools

## Decision

The user approved this on 2026-12-26 ("chốt"), in answer to a proposal with these two steps. It extends `2026-12-25-context-sent.md`: what was sent once stays as it was.

| Rule | Promise |
|---|---|
| P1 | The notes of today, the index of other notes, open tasks, memory tasks and recalled notes never stand in the system prompt. They are sent at the end of the newest user message, before `<context_budget>`. |
| P2 | They are never saved in the conversation. |
| P3 | A new note or task leaves everything before the previous user message as it was. |
| P4 | The rules name a tool for changing files, running commands or reading files only to a bot that has it. A bot that cannot edit `USER.md` is told to use `memory_note` for a lasting fact about the user. |
| P5 | Every child bot gets `tool_read` by default, to read a result that is late or clipped. It reads only results of its own calls in the same conversation: a result from a private talk stays unknown in a group, also when that private talk began inside the group (`Execution.private_span`). `tool_read` itself is never moved to the background. |
| P6 | `bot_send` and `bot_delegate` say that an answer can take several minutes, and to tell a waiting person first. `bot_create` names every default tool. |

`tests/test_prompt_parts.py` checks them. P5 follows the user's correction of the same day ("bot con vẫn dùng tool read đc nếu thấy cần thiết"). Asking another bot does not need `tool_read`: those calls wait by themselves. The ask and report tools stay default; compaction and its limits are unchanged.
