---
status: accepted
created: 2026-12-25
last_updated: 2026-12-25
---

# Decision — a bot remembers what it read in a group

## Decision

`bot-workspace-channels.md` promises each bot the recent public history of its window. Only the unread part reached the prompt, for one turn, and was gone afterwards. The user approved on 2026-12-25 ("ok chốt") that a bot keeps the group messages it has read in its own log of that group. This replaces the line of that plan which kept them out of the log. One subject per bot, one log per bot and the line between private chats and groups stay as they are.

`tests/test_group_memory.py` checks each rule through a real app. Whoever changes a rule changes this table first, with the user's word.

| Rule | Promise |
|---|---|
| G1 | What a bot read in a group, it still knows in its next turns there, also after a restart. |
| G2 | A group message reaches a bot once. It is not repeated in later turns, after a failed turn, or after the group was shortened. |
| G3 | When the bot's log is shortened, the summary is made from the group messages too, and they are not presented as the user's words to the bot. |
| G4 | The memory job does not take the words of others in the group for words of the user. |
| G5 | A private chat never shows up in a group, nor the group's messages in a private chat. |
| G6 | The kept messages do not appear in the group chat a second time and do not count as turns. |

Old tool results stay in the log until 80 % of the limit is reached, as before.
