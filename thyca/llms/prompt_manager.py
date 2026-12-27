from __future__ import annotations

import re
from collections.abc import Collection
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from thyca.memories.active import ActiveSnapshot

_PROMPTS_DIR = Path(__file__).resolve().parents[1] / "seeds" / "prompts"
_TEMPLATE_NAMES = frozenset({"soul", "identity", "user"})
_STUB_SOUL = frozenset({"", "# Soul"})
_STUB_IDENTITY = frozenset({"", "# Identity"})
_STUB_USER = frozenset({"", "# User"})
_RULE_MARKER = re.compile(r"^\[(needs|needs-none) ([^\]]+)\] (.*)$")


class PromptManager:
    def __init__(self, thyca_dir: Path | str | None = None) -> None:
        self._thyca_dir = Path(thyca_dir) if thyca_dir is not None else None

    def _rules_root(self) -> str:
        if self._thyca_dir is None:
            return "~/.thyca"
        resolved = self._thyca_dir.expanduser().resolve()
        default = (Path.home() / ".thyca").resolve()
        return "~/.thyca" if resolved == default else str(resolved)

    def build(self, hot: ActiveSnapshot) -> str:
        soul = hot.soul.strip()
        identity = hot.identity.strip()
        user = hot.user.strip()
        parts = []
        if identity not in _STUB_IDENTITY:
            parts.append(_section("identity", identity))
        if soul not in _STUB_SOUL:
            parts.append(_section("role", soul))
        if user not in _STUB_USER:
            parts.append(_section("user", hot.user))
        if hot.bot_user.strip() and hot.bot_user.strip() != "# User":
            parts.append(_section("bot_user", hot.bot_user))
        if getattr(hot, "channel_brief", ""):
            parts.append(_section("channel", hot.channel_brief))
        if getattr(hot, "private_followup", ""):
            parts.append(_section("private_followup", hot.private_followup))
        if hot.skills:
            parts.append(_section("skills", hot.skills))
        if getattr(hot, "mcp_status", ""):
            parts.append(_section("mcp_status", hot.mcp_status))
        if hot.team:
            parts.append(_section("team", hot.team))
        parts.append(_section("rules", self.rules_section(hot.tool_names)))
        return "\n".join(parts)

    def live_section(self, hot: ActiveSnapshot) -> str:
        """Per-turn sections sent at the end of the newest user message on the wire only."""
        parts = [_section("today", hot.today)]
        if hot.today_elsewhere:
            parts.append(_section("today_elsewhere", hot.today_elsewhere))
        if hot.tasks:
            parts.append(_section("open_tasks", hot.tasks))
        if hot.memory_tasks:
            parts.append(_section("memory_tasks", hot.memory_tasks))
        if hot.recalled:
            parts.append(_section("recalled", hot.recalled))
        if hot.context_budget:
            parts.append(_section("context_budget", hot.context_budget))
        return "\n".join(parts)

    def rules_section(self, tool_names: Collection[str] | None = None) -> str:
        text = (_PROMPTS_DIR / "rules.md").read_text(encoding="utf-8").rstrip("\n")
        root = self._rules_root()
        if root != "~/.thyca":
            text = text.replace("~/.thyca", root)
        tools = None if tool_names is None else set(tool_names)
        lines: list[str] = []
        for line in text.splitlines():
            match = _RULE_MARKER.match(line)
            if match is None:
                lines.append(line)
                continue
            mode, raw_names, body = match.groups()
            names = {name.strip() for name in raw_names.split("|") if name.strip()}
            if tools is None or (bool(tools & names) if mode == "needs" else not tools & names):
                lines.append(body)
        return "\n".join(lines)

    def template(self, name: str) -> str:
        key = name.strip().lower()
        if key not in _TEMPLATE_NAMES:
            raise ValueError(f"unknown prompt template: {name!r}")
        return (_PROMPTS_DIR / f"{key}.md").read_text(encoding="utf-8")


def _section(name: str, body: str) -> str:
    return f"<{name}>\n{body}\n</{name}>"
