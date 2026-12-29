"""Tool schema filtering for one bot card."""
from __future__ import annotations

from thyca.bots.card import BASELINE_BOT_TOOLS, BotCard
from thyca.bots.command_approval import BASH_APPROVAL_NOTE, command_level_of

ADMIN_TOOL_PREFIX = "bot_"

MEMORY_READ_TOOLS = frozenset({"memory_search", "memory_get"})
MEMORY_WRITE_TOOLS = frozenset({"memory_note", "memory_task", "memory_forget"})

PEER_TOOL_NAMES = frozenset({"bot_send", "bot_fetch", "task_open", "message_user", "ask_user", "report_error"})


def denied_tools(card: BotCard) -> frozenset[str]:
    """Every tool that the card forbids by name, whoever the bot is."""
    denied = set(card.hidden_tools)
    if not card.memory.read:
        denied |= MEMORY_READ_TOOLS
    if not card.memory.write:
        denied |= MEMORY_WRITE_TOOLS
    if card.bash == "deny":
        denied.add("bash")
    return frozenset(denied)


def filtered_tool_schemas(
    schemas: list[dict] | None,
    card: BotCard,
    *,
    owned_mcp_tools: frozenset[str] = frozenset(),
    foreign_mcp_tools: frozenset[str] = frozenset(),
    bot_mcp_schemas: dict[str, dict] | None = None,
) -> list[dict] | None:
    """Apply the card's allowlist + hidden_tools + per-bot MCP isolation.

    Rules (master §2): ``hidden_tools`` wins over ``tools``; per-bot MCP
    tools belonging exclusively to other bots (``foreign_mcp_tools``) are
    hidden from every bot including Thyca; child bots never see ``bot_*``
    admin tools (``bot_send`` is the one exception); ``memory{read,write}``
    and ``bash: deny`` drop their tool families.
    """
    if schemas is None:
        return None
    names = {schema.get("function", {}).get("name") for schema in schemas}
    keep: set[str] = set(names) - denied_tools(card) - set(foreign_mcp_tools)
    if not card.system:
        keep = {
            name
            for name in keep
            if name in PEER_TOOL_NAMES or not str(name).startswith(ADMIN_TOOL_PREFIX)
        }
        keep &= set(card.tools) | set(BASELINE_BOT_TOOLS) | set(owned_mcp_tools)
    elif card.tools:
        keep &= set(card.tools) | {"tool_read", "tool_kill"} | set(owned_mcp_tools)
    overrides = bot_mcp_schemas or {}
    out: list[dict] = []
    for schema in schemas:
        name = schema.get("function", {}).get("name")
        if name not in keep:
            continue
        if name == "bash" and command_level_of(card) == "ask":
            function = dict(schema.get("function") or {})
            desc = function.get("description", "")
            function["description"] = f"{desc}\n\n{BASH_APPROVAL_NOTE}" if desc else BASH_APPROVAL_NOTE
            out.append({**schema, "function": function})
        else:
            out.append(overrides.get(name, schema))
    return out

