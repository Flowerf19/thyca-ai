# Thyca

Thyca is a personal assistant that runs on your own Linux machine. It is a **team of bots**: Thyca manages the team, and you add bots for different roles. Each bot has its own persona and memory, learns from what you share, and can chat, write code, read documents, search the web, and run commands on your machine.

**Version: 0.88.0.dev4** (development build, not yet a stable release)

## Live Demo

https://github.com/user-attachments/assets/7d088d87-e77f-4e6a-9da4-abecad159c7f

*Live walkthrough on local Thyca `0.88.0.dev4` (redesigned workbench & 2.5D bot avatars): teach `@searcher` a daily AI news workflow saved via `memory_note` and verified in Journal, trigger it with one message in the `Discord News` group room where `searcher` verifies fresh news (Tavily MCP) and hands off directly via `bot_send` to `march7th` (Discord MCP), inspect the `searcher ⇄ march7th` exchange modal, tour Profile, Expression Studio, Provider, Usage/Cost, Dark Mode, and multi-bot Traces, and verify the live post in Discord.*

## What you can do

- **Chat with the team.** Pick a bot in the sidebar, or type `@bot-name` in the composer to hand a message to another bot. Bots show what they are doing while they work, and bot-to-bot exchanges can be opened directly from the thread.
- **Talk to several bots at once.** Group conversations bring multiple bots into one room; groups can be named, pinned, and opened from the same sidebar as bots.
- **Give each bot its own model & limits.** Choose a per-bot model, reasoning level, and advanced runtime limits (`loopMax`, `hotTailKB`, `contextTokens`, `softTimeoutS`) in Profile; leave them empty to follow the shared default.
- **Let Thyca remember.** Bots write memories when asked (`memory_note`, `memory_task`) or during context compaction to a daily journal you can browse, search, and filter on the Journal screen.
- **Multi-provider & full trace visibility.** Connect OpenAI Chat/Responses, Anthropic Messages, or Google Gemini on the Provider screen, and inspect token usage, cost, latency, and per-turn tool traces on the Usage screen.

## Quick start

You need Linux, Python 3.14+, and an API key for OpenAI, Anthropic, Google Gemini, or any OpenAI-compatible provider.

```bash
curl -LsSf https://raw.githubusercontent.com/Flowerf19/thyca-ai/main/install.sh | sh
thyca --serve
```

Then open http://127.0.0.1:19502/ in your browser. On first run, Thyca walks you through adding a provider (base URL + API key), loading its model list, and picking a default model.

To upgrade later: `uv tool upgrade thyca-ai`, or run `install.sh` again.

## Command line

```bash
thyca -p "your question"                    # one quick turn with the default bot
thyca --bot <bot_id> -p "your question"     # one turn with a specific bot
thyca --group <group_id> -p "your question" # one turn in a group conversation
thyca                                       # interactive chat (REPL)
```

Add `--model <id>` to override the model for a single run.

## Your data stays local

Everything runs on your machine: the web UI is served on loopback only (`127.0.0.1`), conversations live in a local SQLite database, and long-term memory is Markdown under `~/.thyca`. API keys are stored locally and never sent back to the browser after saving.

## From source

```bash
uv sync
uv run thyca --serve --daemon
uv run pytest -q
```

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Nguyễn Hoà (Flowerf19).
