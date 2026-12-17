---
name: create-mcp-tool
description: Add a new capability as an MCP stdio server (FastMCP child process). Use when thyca needs an API or capability it lacks (HTTP, search, weather) and no existing tool or skill covers it.
---

# Create an MCP stdio tool

Thyca is an MCP **client**. New capabilities are child processes, not builtins.

1. Write a FastMCP script in the workspace (not under `~/.thyca`):

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("weather", log_level="WARNING")

@mcp.tool()
def forecast(city: str) -> str:
    return "..."

if __name__ == "__main__":
    mcp.run()
```

2. If the MCP server needs an API key or token, call `request_key` first so the user stores it safely in the Vault (e.g., `key_id="openweather_key"`, `targets=["mcp:weather"]`). Never put raw secrets in scripts or JSON.

3. Attach the per-bot MCP server via `propose_mcp` (NEVER edit `bots/<bot_id>/mcp.json` directly — `PathGuard` and `BotPolicy` block file/bash access for every bot including `thyca`). Use `list_mcp` to inspect existing masked configs and live statuses:
   - **Self-bot MCP:** call `propose_mcp(server_name="weather", command="python3", args=["/absolute/path/to/weather.py"], env={"OPENWEATHER_API_KEY": "{{key:openweather_key}}"}, reason="...")`.
   - **Thyca attaching MCP to another team bot using Thyca's Vault key (1-click bundled share):** call `propose_mcp(bot_id="web-researcher", server_name="tavily", command="...", args=["..."], env={"TAVILY_API_KEY": "{{key:thyca/tavily_api_key}}"}, reason="...")`. Missing share grants for `mcp:<server_name>` are bundled automatically into the same DM approval card so the user approves key sharing + MCP activation in one click (no manual Profile JSON paste needed).
   - Use `~/.thyca/config.json` only for shared global MCP servers that do not require secret handles (Vault handles are resolved only for per-bot MCP servers).

Server name: `[A-Za-z0-9_-]+` only (no `__`). Per-bot MCP servers hot-sync automatically on approval, Profile save, or Vault unlock, and stop automatically when the Vault locks or a key/grant is revoked. After sync the owning bot sees `weather__forecast` (other bots cannot see or invoke it).

Do not put secrets in the script. Child stderr goes to the terminal, not into tool
results. Tools only — no resources/HTTP transport.