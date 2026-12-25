# Thyca

Thyca is a personal assistant that runs on your own Linux machine. It is a **team of bots**: Thyca manages the team, and you add bots for different roles. Each bot has its own persona and memory, learns from what you share, and can chat, write code, read documents, search the web, and run commands on your machine.

**Version: 0.90.0.dev0** (development build, not yet a stable release)

## Live Demo

https://github.com/user-attachments/assets/091a6c1b-6d43-46ff-a8f1-ea4e18052258

*Live walkthrough on local Thyca `0.90.0.dev0`, recorded before the current 2.5D interface: teach `@searcher` a daily AI news workflow saved via `memory_note` and verified in Journal, trigger it with one message in the `Discord News` group room where bots take their seats in the group (1-bot-1-place presence) and talk to each other via A2A, approve per-bot MCP configs with 1-click DM cards + bundled Vault key shares, inspect the capped 3-latest-message exchange modal, tour Profile, Planet Studio, Provider, Usage/Cost, Dark Mode, and multi-bot Traces.*

## What you can do

- **Chat with a Solar System team (up to 9 bots + Thyca).** Thyca is the Sun and up to 9 child bots take the 9 planets (`mercury`..`pluto`): light 2.5D cat characters with rings, moons, moods, and little scenes they play when idle. The whole team stands on one bar on top of every page. Click a bot to talk to it, or `@mention` it in the composer: it grows, the others look at it, and the page wears its colour. Bots that talk to each other look at each other, and the exchange modal shows the 3 most recent messages.
- **Talk to several bots at once.** In a group conversation the members stand out on the bar and whoever speaks is the biggest; a bot is in one place at a time. Groups can be named, pinned, and opened from the same team panel as bots.
- **See what a bot has on its plate.** Opposite the team button, the `Việc` button lists the open tasks of the bot you are talking to, its schedule with the next run, and what it finished lately.
- **Encrypted Vault, Key Box & 1-click per-bot MCP.** Secrets live in an encrypted local SQLite vault (`secrets.db`) unlocked at startup. Bots request keys via DM Key Box cards, share use-only grants, and attach isolated per-bot MCP servers via 1-click `mcp_approval` DM cards (`propose_mcp`, `list_mcp`) that automatically bundle missing key shares.
- **Give each bot its own model, limits & planet.** Choose a per-bot model, reasoning level, advanced runtime limits (`loopMax`, `hotTailKB`, `contextTokens`, `softTimeoutS`), keys/MCP servers, and change its planet, ring, and moons in Planet Studio from Profile.
- **Let Thyca remember.** Bots write memories when asked (`memory_note`, `memory_task`) or during context compaction to a daily journal you can browse, search, and filter on the Journal screen.
- **Multi-provider & full trace visibility.** Connect OpenAI Chat/Responses, Anthropic Messages, or Google Gemini on the Provider screen, and inspect token usage, cost, latency, and per-turn tool traces on the Usage screen.

## Quick start

You need Linux, Python 3.14+, and an API key for OpenAI, Anthropic, Google Gemini, or any OpenAI-compatible provider.

```bash
curl -LsSf https://raw.githubusercontent.com/Flowerf19/thyca-ai/main/install.sh | sh
thyca serve
```

Then open http://127.0.0.1:19502/ in your browser. On first run, Thyca walks you through adding a provider (base URL + API key), loading its model list, and picking a default model.

To manage or upgrade Thyca:

```bash
thyca serve                     # start WebUI in the background (default)
thyca serve --foreground        # run WebUI attached to the terminal
thyca stop                      # stop the background WebUI server
thyca update                    # upgrade thyca-ai via uv
thyca help                      # list commands and options
```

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

**Change the vault password first.** New installs start with a public default password. Until you change it (menu → vault), any program on your computer, including a bot allowed to run commands, can open your saved keys. Lock the vault or stop Thyca when you are not using it, and only allow `bash` for bots you trust.

## From source

```bash
uv sync
uv run thyca serve
uv run pytest -q
```

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Nguyễn Hoà (Flowerf19).
