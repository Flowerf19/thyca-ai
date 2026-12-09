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

3. Configure the MCP server under the owning bot's Profile → **MCP riêng** (`bots/<bot_id>/mcp.json`, isolated per bot) to use Vault handles (`{{key:<key_id>}}`) in `env`. Use `~/.thyca/config.json` only for shared MCP servers that do not require secret handles (Vault handles are resolved for per-bot MCP servers). Reference secrets using opaque Vault handles in `env`:

```json
"mcpServers": {
  "weather": {
    "command": "python3",
    "args": ["/absolute/path/to/weather.py"],
    "env": { "OPENWEATHER_API_KEY": "{{key:openweather_key}}" }
  }
}
```

Server name: `[A-Za-z0-9_-]+` only. Per-bot MCP servers hot-sync automatically when saved or when the Vault unlocks, and stop automatically when the Vault locks or the key is revoked. After sync the owning bot sees `weather__forecast` (other bots cannot see or invoke it).

Do not put secrets in the script. Child stderr goes to the terminal, not into tool
results. Tools only — no resources/HTTP transport.