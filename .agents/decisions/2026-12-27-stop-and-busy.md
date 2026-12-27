---
status: accepted
created: 2026-12-27
last_updated: 2026-12-27
---

# Decision — what a stop reaches, and what the user sees when a bot is busy

## Decision

The user approved this on 2026-12-27: S1 to S3 with "oke sửa nhé" and "chờ review rồi làm cả thể", B1 to B4 with the second message.

| Rule | Promise |
|---|---|
| S1 | A stop, by the user or by the 10-minute limit, reaches every bot that is working for the stopped call. |
| S2 | No answer to a stopped call is written later into the chat. |
| S3 | A question that the other bot had not started is taken back: that bot never sees it, and it does not appear later in the chat. |
| B1 | When the user writes to a bot that is busy with other work, the page says so until the bot starts on the message. It does not say that the bot is reading the message. |
| B2 | When a bot waits for another bot that is busy with other work, the page says who waits for whom, until the other bot starts. |
| B3 | Past the 10-minute limit the asking bot is told whether the other bot was busy and never started, or started and did not finish. |
| B4 | The asking bot is not told "busy" while it waits: it waits quietly, so that it does not ask again. |
