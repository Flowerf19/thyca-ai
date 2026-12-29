---
status: accepted
created: 2026-12-29
last_updated: 2026-12-29
---

# Decision — a bot that asks first waits for the user before it runs a command

## Decision

The user settled the design on 2026-12-29 ("chốt.") and approved the work the same day ("oke triển khai đi"). Issue THY-2.

| Rule | Promise |
|---|---|
| C1 | A bot at `bash: ask` that calls `bash` with a command that is not already allowed must ask. `allow` does not ask. `deny` refuses as before. |
| C2 | The command card has three answers: run once, always allow, do not run. |
| C3 | "Always" matches only the exact command text, in the same working directory, for the same bot. It is saved before the command runs; when saving fails, nothing runs, the card says so and keeps waiting. |
| C4 | A question is asked only in a turn that the user started and that has a chat stream to show the card. A scheduled turn, and a private exchange that comes from a group, refuse and report. A command that is already always allowed still runs there. |
| C5 | No answer within 10 minutes is a refusal. |
| C6 | When the turn is stopped or Thyca shuts down, the card is void and nothing runs. |
| C7 | Within one turn, the exact command that the user has just denied is refused at once, without a new card. |
| C8 | `bot_create` and `bot_edit_card` ask when they raise what a bot may do with commands. The card has two answers, agree or not; there is no "always". C4 to C7 hold here too, also when Thyca itself is at `allow`. |
| C9 | A bot at `ask` reads in the description of `bash` that commands need approval, and is told why a command did not run. |
| C10 | No bot, Thyca included, reads or changes the file of allowed commands with file tools or `bash`. The user sees and removes allowed commands in the bot's profile. |

What a bot may do with commands is its real level, not the `bash` field alone: a bot without the `bash` tool is at `deny`, whatever the field says. The order is `deny`, `ask`, `allow`.

Allowed commands are stored in `bots/<bot_id>/command_rules.json`. Open cards live in memory only.

## Accepted risks

- A bot can change a script that is always allowed with `write` and then run the new content without a question. The card warns about it.
- Every program on this machine can call Thyca's API, so a bot at `allow` could answer the card of another bot. It already has all the rights of the user; closing this needs a sandbox.
- C10 stops the file tools and a plain `bash` command. A bot at `allow` can still reach the file of allowed commands with a disguised `bash` command. It already has all the rights of the user. Accepted by the user on 2026-12-29.
- A bot is busy while its card is open.
