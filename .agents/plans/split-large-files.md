---
status: draft
---
# Split the large files

## Goal
`chat_app.py`, `bots/runtime.py` and `profile.js` are long and change the most (41, 37 and 29 commits since 2026-10-01). Give each separate job its own file. The app behaves exactly as before.

## Rules
- Move code; do not rewrite it. No change in behavior, texts, HTTP routes or stored data.
- One step is one commit, and the full suite passes after each step.
- No forwarding shims. Callers and tests move to the new place in the same commit. The public methods of `ChatApp` stay, because `serve/` calls them; that is how the five existing services work.
- A test changes only where it names a moved file or name. What it expects stays.
- 500 lines is a sign to look, not a target. A file with one job may stay longer.

## Steps

| # | From | To | Lines moved, about |
|---|---|---|---|
| 1 | `ChatApp`: per-bot MCP (config, proposals, approve/deny, sync, vault hooks) | `thyca/app/bot_mcp/service.py`, `proposals.py` | 560 |
| 2 | `ChatApp._run_bot_turn` and its room cursor helpers | `thyca/app/bot_turns/service.py` | 240 |
| 3 | `runtime.py`: `BotTurnResult` and the functions that add up a turn | `thyca/bots/turn_result.py` | 140 |
| 4 | `BotRuntime._run_bot_turn_detailed` (556 lines, one function) | `thyca/bots/turn/`: open the conversation, build the context, flush before compaction, run and close | 560 |
| 5 | `profile.js`: bot settings form; editors of the shared files; the bot's keys, MCP and allowed commands | `profile/js/settings.js`, `editor.js`, `access.js` | 900 |

Expected sizes after: `chat_app.py` about 850, `runtime.py` about 650, `profile.js` about 500.

Step 4 has the highest risk: the order of cancel, error and cleanup must stay. It comes after the easy steps and gets its own independent review. Step 1 needs one too, because it moves key sharing and its rollback.

## Not in this branch
- `vault/service.py` and `vault/store.py`: long, but one job each, and they hold keys.
- `scripts/record-demo.py` and the old test files.
- The other files between 500 and 1115 lines: look again after this branch.

## Checks
- Tier 1 passes with 0 errors after each step.
- Full suite after each step, with the same number of tests as before the step.
- Every moved function is compared with the old one by its syntax tree; each difference is explained in the commit.
- Live run at the end: approve and deny an MCP proposal with a shared key, a failed approval that rolls back, a chat turn, a stop, a group turn, and the profile page in a browser.

## Base
The branch starts from `main` after PR #37. Its first commit splits `tests/test_command_approval.py`; it was pushed three minutes after that PR was merged.
