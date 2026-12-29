---
status: done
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

## Folders
`thyca/bots/` has 29 files side by side and `thyca/app/` has 13. A folder is made only for three or more files that do one job together, and only where this branch needs it.

| Folder | State | Holds |
|---|---|---|
| `thyca/bots/mcp/` | new | `mcp_config.py`, `mcp_requests.py`, `mcp_tools.py` move in as `config.py`, `requests.py`, `tools.py`; the MCP part of `ChatApp` joins as `service.py` and `proposals.py` |
| `thyca/app/turns/` | new | `loop_turns.py`, `turn_event.py`, `turn_options.py`, `workspace_turns.py` move in as `loop.py`, `event.py`, `options.py`, `workspace.py`; `ChatApp._run_bot_turn` joins as `bot.py` |
| `thyca/bots/runtime/` | new, from `runtime.py` | the parts of the runtime; `from thyca.bots.runtime import BotRuntime` stays valid, as with `thyca/conversations/runtime/` |
| `thyca/webui/ui/profile/js/` | exists | the parts of `profile.js` |

No folder for: `command_approval.py` + `command_rules.py` and `key_tools.py` + `channel_tools.py` (two files each), `serve/` (one file for each API already). `workspace*.py` + `timeline.py` do belong together, but this branch does not split them; that is a later step.

## Steps
Moving files and cutting code never share a commit.

| # | Work | Lines, about |
|---|---|---|
| 1 | Move the files into `bots/mcp/` and `app/turns/`, turn `runtime.py` into `bots/runtime/`; change the imports only | 0 changed |
| 2 | `ChatApp`: per-bot MCP (config, proposals, approve/deny, sync, vault hooks) to `bots/mcp/service.py`, `proposals.py` | 560 |
| 3 | `ChatApp._run_bot_turn` and its room cursor helpers to `app/turns/bot.py` | 240 |
| 4 | `BotTurnResult` and the functions that add up a turn to `bots/runtime/result.py` | 140 |
| 5 | `BotRuntime._run_bot_turn_detailed` (556 lines, one function) into parts of `bots/runtime/`: open the conversation, build the context, flush before compaction, run and close | 560 |
| 6 | `profile.js`: bot settings form, editors of the shared files, the bot's keys/MCP/allowed commands to `settings.js`, `editor.js`, `access.js` | 900 |

Sizes after: `chat_app.py` 962 lines (from 1613), `bots/runtime/runner.py` 822 (from 1332), `profile.js` 387 (from 1394). The first two stay above the first estimate (850 and 650): what is left would need too many values passed back and forth.

Step 5 has the highest risk: the order of cancel, error and cleanup must stay. It comes after the easy steps and gets its own independent review. Step 2 needs one too, because it moves key sharing and its rollback.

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
