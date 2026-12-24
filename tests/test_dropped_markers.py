"""Banned markers: dropped modules, files, and legacy anatomy stay gone.

One consolidated absence contract (each marker covered exactly once):
dead live-copy modules, removed standalone assets, retired UI anatomy,
superseded tool names, and removed Python APIs. Positive behavior for the
replacements lives in the suites that execute them (Node harnesses,
serve/API tests); this file only pins that the old shapes never return.
"""
from __future__ import annotations

import re
from pathlib import Path

import thyca.configs.schema as schema
from thyca.conversations.runtime.store import ConversationStore

ROOT = Path(__file__).resolve().parents[1]
WEBUI = ROOT / "thyca" / "webui"
UI = WEBUI / "ui"

CHAT_JS = UI / "chat" / "js" / "chat.js"
APP_JS = UI / "chat" / "js" / "app.js"
DATA_JS = UI / "chat" / "js" / "data.js"
SHARED_DATA_JS = UI / "share" / "data.js"
TEAM_JS = UI / "share" / "team.js"
TEAM_CSS = UI / "share" / "team.css"
BASE_CSS = UI / "share" / "base.css"
CHAT_CSS = UI / "chat" / "chatcss" / "chat.css"
DASH_JS = UI / "dashboard" / "js" / "dashboard.js"
INDEX_HTML = UI / "chat" / "index.html"


def _sources() -> dict[str, str]:
    return {
        "team.js": TEAM_JS.read_text(encoding="utf-8"),
        "chat.js": CHAT_JS.read_text(encoding="utf-8"),
        "app.js": APP_JS.read_text(encoding="utf-8"),
        "chat/data.js": DATA_JS.read_text(encoding="utf-8"),
        "share/data.js": SHARED_DATA_JS.read_text(encoding="utf-8"),
        "index.html": INDEX_HTML.read_text(encoding="utf-8"),
        "chat.css": CHAT_CSS.read_text(encoding="utf-8"),
        "team.css": TEAM_CSS.read_text(encoding="utf-8"),
        "base.css": BASE_CSS.read_text(encoding="utf-8"),
        "dashboard.js": DASH_JS.read_text(encoding="utf-8"),
    }


def test_dropped_live_copy_modules_are_gone() -> None:
    for rel in (
        "backend/staff",
        "staff",
        "backend/chat-ambient.js",
        "ui/chat/js/chat-ambient.js",
    ):
        assert not (WEBUI / rel).exists(), rel
    src = _sources()
    assert "ambientLineForEvent" not in src["chat.js"]


def test_retired_team_and_kit_anatomy_is_gone() -> None:
    banned = ["team-strip", "team-message", "team-exchange", "team-dossier",
              "team-bot-flap", "team-card-box", "team-nav-back", "conversation-item",
              "kit.css", "botLookFor", "BOT_LOOK_TINTS", "tintVar",
              "splitExchange", "delegation-tree", "runGuardedStages", "teamArticleFor",
              "openRename", "openDelete", "submitRename", "submitDelete",
              "rename-dialog", "delete-dialog", "rename-form", "delete-form",
              "rename-id", "delete-id", "renameStatus", "deleteStatus",
              "state.saving", "deleteId", "patchJson", "deleteJson",
              "refreshTeamBots", "onBotDeleted",
              "onBotRosterChanged", "onSessionsChanged",
              "Tools used:", "screen-shell", "pick-shell", "is-picking",
              "conversation-rename", "unread"]

    visible = "\n".join(_sources().values())
    assert not re.search(r"\brefreshBotDrawer\b", visible)
    for marker in banned:
        assert marker not in visible, marker
    assert "team-bot-flap" not in _sources()["chat.css"]
    assert ".conversation-action" not in _sources()["team.css"]


def test_retired_drawer_and_flat_avatars_are_gone() -> None:
    """The bar, the team dialog and the 2.5D planets replaced the two bot wings,
    the page drawer and the flat avatars: no file, class or global of theirs is left."""
    for rel in ("share/sidebar.js", "share/sidebar.css", "share/avatars/solar"):
        assert not (UI / rel).exists(), rel
    blob = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(UI.rglob("*"))
        if path.is_file() and path.suffix in {".js", ".css", ".html"} and "vendor" not in path.parts
    )
    for marker in ("chat-sidebar", "nav-sidebar", "sidebar-toggle", "sidebar-footer", "nav-toggle",
                   "mobile-overlay", "mobile-open", "menu-button", "header-status-label", "team-bot-list-right",
                   "task-pocket", "solar-avatar", "SolarAvatar", "SolarExpressions", "triggerComic", "triggerA2A",
                   "isSolarMotionPaused", "ThycaGroupSpeaker"):
        assert marker not in blob, marker


def test_superseded_tool_and_journal_shapes_are_gone() -> None:

    src = _sources()
    for marker in ('id="context-nudge"', 'id="context-meter"',
                   'id="context-focus"', "Gọn phiên"):
        assert marker not in src["index.html"], marker
    blob = "\n".join(
        path.read_text(encoding="utf-8")
        for path in UI.rglob("*")
        if path.is_file() and path.suffix in {".js", ".html"}
    )
    for marker in ("sumLastTurnUsage", "lastTurnTools", "renderComposerMeter",
                   'id="meter"', 'id="tool-meter"'):
        assert marker not in blob, marker
    for copy in ("Đang trả lời lượt trước", "Phiên đang trả lời",
                 "SESSION_BUSY_STATUS"):
        assert copy not in src["chat.js"], copy
    for gone in ("Chi phí theo phiên", "cost-conversations", "aggregateSessions",
                 "renderSessions", "NO_SESSION_KEY", "modelTurnCoverage",
                 "estimatedCostSplit", "priceRates"):
        assert gone not in src["dashboard.js"], gone
    assert not re.search(r"conversation-body", src["chat.js"] + src["share/data.js"])


def test_legacy_pager_styles_are_gone() -> None:
    for path in sorted(UI.rglob("*.css")):
        css = path.read_text(encoding="utf-8")
        assert ".journal-pager" not in css, path.name
        assert ".conversation-pager" not in css, path.name
        assert ".screen-button" not in css, path.name


def test_removed_python_apis_stay_gone() -> None:

    assert not hasattr(schema, "_dict_section")
    for key in ("model", "mcpServers", "pricing", "input", "cache", "output"):
        assert key not in schema._LABELS
    assert not hasattr(ConversationStore, "read")
