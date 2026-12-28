"""Shared theme tokens: ui/share/base.css owns the only :root palette. Thirteen page
colours follow the bot in charge (share/theme.js mixes them from its planet) and
the values written in base.css are thyca's own, so the first paint already fits.
The single SPA entry (ui/chat/index.html) links the shared stack — fonts.css,
base.css, dock.css, team.css, the avatar sheets, plus markdown.css and its own
sheet; the router loads app-shell.css and each page sheet on demand for
non-chat workspaces."""
from __future__ import annotations

import re
from pathlib import Path

from test_team_frontend import _run

from thyca.bots.card import AVATAR_VARIANTS

ROOT = Path(__file__).resolve().parents[1]
WEBUI = ROOT / "thyca" / "webui"
UI = WEBUI / "ui"
BASE_CSS = UI / "share" / "base.css"
APP_SHELL_CSS = UI / "share" / "app-shell.css"
DOCK_CSS = UI / "share" / "dock.css"
TEAM_CSS = UI / "share" / "team.css"
MARKDOWN_CSS = UI / "share" / "markdown.css"
SHELL_JS = UI / "share" / "shell.js"

SHARED_LINKS = (
    "../share/fonts.css",
    "../share/base.css",
    "../share/dock.css",
    "../share/team.css",
    "../share/avatars/avatars.css",
    "../share/avatars/studio.css",
)


PAGE_ROLES = ("sky", "sheet", "raised", "bubble", "chip", "line", "ink", "muted", "name", "edge", "fill", "press", "label")


def _block(css: str, selector: str) -> str:
    match = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    return match.group(1) if match else ""


def _tokens(block: str) -> dict[str, str]:
    return dict(re.findall(r"--([\w-]+):([^;]+)", block))


def test_base_tokens_define_the_page_palette(node: str) -> None:
    """:root holds the thirteen page colours, the type scale and the two font
    families; what it says for them is exactly what the theme formula makes of
    thyca's own planet, in light and in dark, so nothing jumps when scripts load."""
    css = BASE_CSS.read_text(encoding="utf-8")
    light, dark = _tokens(_block(css, ":root")), _tokens(_block(css, 'html[data-theme="dark"]'))
    made = _run(node, "const sun = planetColor('sun'); return { light: AgentTheme.themeOf(sun, 'light'), dark: AgentTheme.themeOf(sun, 'dark') };")
    assert set(made["light"]) == set(made["dark"]) == set(PAGE_ROLES)
    assert {role: light.get(role) for role in PAGE_ROLES} == made["light"]
    assert {role: dark.get(role, light[role]) for role in PAGE_ROLES} == made["dark"]
    for token in ("fs-2xs", "fs-xs", "fs-sm", "fs-md", "fs-lg", "fs-xl", "fs-2xl", "control", "sheet-w", "side", "page-pad", "focus-ring", "series-0", "night"):
        assert token in light, token
    assert light["serif"].startswith("'Thyca Serif'") and light["sans"].startswith("'Thyca Sans'")
    for sheet in UI.rglob("*.css"):
        assert "oklch" not in sheet.read_text(encoding="utf-8"), sheet.name


def test_unified_type_scale_and_heading_rules() -> None:
    """All WebUI stylesheets share one 7-step --fs-* scale and canonical
    h1-h4 rules in base.css, with zero hardcoded px font sizes outside
    base.css :root and no rem font overrides in markdown.css."""
    base = BASE_CSS.read_text(encoding="utf-8")
    for tag in ("h1{", "h2{", "h3{", "h4{"):
        assert tag in base, tag

    root_block = _block(base, ":root")
    px_font_re = re.compile(r"(?:^|[;{])\s*(?:font-size\s*:\s*[^;}]*?\dpx|font\s*:\s*[^;}]*?\dpx)")
    heading_re = re.compile(r"(?:^|[\s,>~+])h[1-6](?:$|[\s,.#:[>+~])")
    heading_font_re = re.compile(r"(?:^|[;{])\s*font(?:-size)?\s*:")
    for sheet in sorted(UI.rglob("*.css")):
        text = sheet.read_text(encoding="utf-8")
        if sheet == BASE_CSS:
            text = text.replace(root_block, "", 1)
        hits = px_font_re.findall(text)
        assert not hits, f"{sheet.name} has hardcoded px font declarations: {hits}"
        if sheet != BASE_CSS:
            for m in re.finditer(r"([^{}]*)\{([^}]*)\}", text):
                sel, body = m.group(1), m.group(2)
                if heading_re.search(sel) and heading_font_re.search(body):
                    raise AssertionError(f"{sheet.name} overrides heading font on {sel.strip()!r}")

    md = MARKDOWN_CSS.read_text(encoding="utf-8")
    assert not re.search(r"font(?:-size)?\s*:[^;}]*rem", md)


def test_spa_entry_links_the_shared_stylesheets() -> None:
    """The single entry links the shared stack and loads the planet engine, then
    the cat element, then everything that draws cats; the router loads app-shell
    plus each page sheet."""
    chat = (UI / "chat" / "index.html").read_text(encoding="utf-8")
    for href in SHARED_LINKS:
        assert f'href="{href}"' in chat, href
    assert 'href="../share/markdown.css"' in chat
    assert 'href="chatcss/chat.css"' in chat
    assert "../share/app-shell.css" not in chat
    engine = [f"../share/avatars/planets/{name}.js" for name in (
        "kit", "globe", "body", "weather", "wind", "features", "planets",
        "expressions", "effects", "comet", "engine", "scenes", "director",
    )]
    assert {path.name for path in (UI / "share" / "avatars" / "planets").iterdir()} == {src.rsplit("/", 1)[1] for src in engine}
    positions = [chat.index(f'src="{src}"') for src in [
        "../share/util.js", "../share/theme.js", *engine, "../share/shell.js",
        "../share/avatars/planet-cat.js", "../share/avatars/avatars.js", "../share/avatars/idle.js",
        "../share/dock.js", "../share/team.js", "../share/work.js", "../share/avatars/studio.js", "../share/router.js",
    ]]
    assert positions == sorted(positions)
    router = (UI / "share" / "router.js").read_text(encoding="utf-8")
    assert "styleLink('/ui/share/app-shell.css', 'app-shell')" in router
    assert "styleLink(entry.stylesheet, page)" in router
    for page in ("dashboard", "memories", "profile", "provider"):
        js = (UI / page / "js" / f"{page}.js").read_text(encoding="utf-8")
        assert f"stylesheet: '/ui/{page}/" in js, page
    assert 'src="../share/settings-dialog.js"' not in chat


def test_one_sky_and_one_sheet_span_every_page() -> None:
    """The whole frame is two flat colours: the sky behind the bots and the sheet
    every page lies on. Pages bring no background of their own, and the UI draws
    with SVG and CSS only — no picture file, no gradient as a surface."""
    base = BASE_CSS.read_text(encoding="utf-8")
    assert "background:var(--sky)" in _block(base, ".app") and "background:var(--sky)" in _block(base, "body")
    assert "background:var(--sheet)" in _block(base, ".sheet")
    assert "background" not in _block(base, ".workspace")
    for sheet in sorted(UI.rglob("*.css")):
        text = sheet.read_text(encoding="utf-8")
        if sheet.name != "fonts.css":
            assert "url(" not in text, sheet.name
        for rule in re.findall(r"(?:^|[;{])background(?:-image)?:([^;}]*)", text):
            assert "conic-gradient" not in rule and "repeating-" not in rule, (sheet.name, rule)
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text):
            if re.search(r"(?:^|;)background(?:-image)?:[^;]*gradient", body):
                assert ".star-badge" in selector, (sheet.name, selector)
    chat = (UI / "chat" / "index.html").read_text(encoding="utf-8")
    assert "<img" not in chat and "<iframe" not in chat
    assert 'class="ornament"' not in chat and 'class="staff"' not in chat


def test_decoration_preference_drives_the_shared_artwork() -> None:
    """The saved 'show decorations' preference drives the dotted paths behind the
    bots and behind the vault gate, via html[data-ornaments='off'] and
    applyPrefs() in shell.js."""
    assert 'html[data-ornaments="off"] .dock-path{display:none}' in DOCK_CSS.read_text(encoding="utf-8")
    assert 'html[data-ornaments="off"] .gate-orbit{display:none}' in (UI / "share" / "router.css").read_text(encoding="utf-8")
    shell_js = SHELL_JS.read_text(encoding="utf-8")
    assert "thyca.ui.preferences" in shell_js
    assert "function applyPrefs" in shell_js
    assert "ornaments: normalized.ornaments ? 'on' : 'off'" in shell_js


def test_narrow_frame_gives_the_bar_its_own_row() -> None:
    """At <=760px the bots get a row of their own under the buttons, the sheet uses
    the full width and dialogs rise from the bottom edge. The version stays in
    the menu and on the vault gate."""
    base = BASE_CSS.read_text(encoding="utf-8")
    narrow = base.split("@media(max-width:760px){", 1)[1].split("\n}", 1)[0]
    assert "width:100%" in _block(narrow, ".sheet")
    assert "margin:auto 0 0" in _block(narrow, ".screen-dialog")
    assert "background:var(--sheet)" in _block(base, ".screen-dialog")
    dock = DOCK_CSS.read_text(encoding="utf-8")
    bar = dock.split("@media(max-width:760px){", 1)[1].split("\n}", 1)[0]
    assert "grid-column:1/-1;grid-row:2" in _block(bar, ".dock")
    assert "minmax(0,1fr) auto" in _block(base.split("@media(max-width:1040px){", 1)[1], ".sky")
    chat = (UI / "chat" / "index.html").read_text(encoding="utf-8")
    menu, gate = chat.split('id="menu" popover', 1)[1].split("</div>", 1)[0], chat.split('id="vault-unlock-gate"', 1)[1]
    for place in (menu, gate):
        assert 'class="version-brand"' in place and 'class="version-tag"' in place
    assert 'class="wordmark"' not in chat


def test_responsive_fluid_scale_guards() -> None:
    """The bar gets lower on short screens, long lists wrap or scroll inside
    their own box, and rules for small sizes come after the ones they change."""
    dock = DOCK_CSS.read_text(encoding="utf-8")
    heights = [int(px) for px in re.findall(r":root\{--dock:(\d+)px", dock)]
    assert heights == [150, 98, 80, 96]
    assert "@media(max-width:760px) and (max-height:480px){:root{--dock:80px}}" in dock
    assert "@media(min-width:761px) and (max-height:600px){:root{--dock:96px" in dock

    avatars = (UI / "share" / "avatars" / "avatars.css").read_text(encoding="utf-8")
    assert "width:var(--cat,110px)" in _block(avatars, "planet-cat") and "@media" not in avatars

    memories = (UI / "memories" / "memoriescss" / "memories.css").read_text(encoding="utf-8")
    assert ".mem-sid" not in memories and "#memory-reload" not in memories
    assert "var(--danger-ink)" in memories
    app = APP_SHELL_CSS.read_text(encoding="utf-8")
    for row in (".chip-list", ".filter-row", ".page-head", ".inline-row"):
        assert "flex-wrap:wrap" in _block(app, row), row

    dashboard = (UI / "dashboard" / "dashboardcss" / "dashboard.css").read_text(encoding="utf-8")
    assert -1 < dashboard.find("\n.day-chart{") < dashboard.find("\n.day-chart.is-hourly{gap:2px}") < dashboard.find("@container workspace")
    assert ".analysis-panels" not in dashboard and ".cost-analysis" not in dashboard

    studio = (UI / "share" / "avatars" / "studio.css").read_text(encoding="utf-8")
    assert "flex-wrap:wrap" in _block(studio, ".group-preview-members")
    assert studio.rfind("@media(max-width:760px){") > studio.find(".expression-grid,.scene-grid{")

    chat_css = (UI / "chat" / "chatcss" / "chat.css").read_text(encoding="utf-8")
    assert "scrollbar-gutter:stable both-edges" in _block(chat_css, ".conversation-scroll")
    assert "calc(var(--perch)*.74)" in _block(chat_css, ".conversation-scroll")
    mention = _block(chat_css, ".mention-popup")
    assert "width:min(340px,100% - 24px)" in mention and "max-height:" in mention and "overflow-y:auto" in mention


def test_current_page_and_selected_bot_marks() -> None:
    """Selection never leans on colour alone: the page in the menu is bolder and
    filled, the chosen bot is framed in the panel and simply bigger on the bar,
    with no halo and no dashed ring."""
    base = BASE_CSS.read_text(encoding="utf-8")
    current = _block(base, ".page-links .is-current")
    assert "background:var(--chip)" in current and "font-weight:600" in current
    router = (UI / "share" / "router.js").read_text(encoding="utf-8")
    assert "link.classList.toggle('is-current', active);" in router and "link.setAttribute('aria-current', 'page');" in router
    team = TEAM_CSS.read_text(encoding="utf-8")
    assert "border-color:var(--name)" in _block(team, '.bot-card[data-selected="true"] .bot-select')
    dock = DOCK_CSS.read_text(encoding="utf-8")
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", dock):
        if "data-selected" in selector or ".star-body" in selector:
            assert not re.search(r"box-shadow|drop-shadow|dashed|radial-gradient|outline", body), selector.strip()


def test_inline_fields_share_one_surface_and_focus() -> None:
    """Search/scope inputs share one surface and one focus treatment, visible in
    high-contrast mode as well — the memories toolbar's #memory-search is an
    .inline-field."""
    sheet = (UI / "share" / "ui" / "field.css").read_text(encoding="utf-8")
    field = _block(sheet, ".field input,.field select,.field textarea,.inline-field")
    assert "background:var(--raised)" in field and "border:1.5px solid var(--edge)" in field
    focus = _block(sheet, ".field :is(input,select,textarea):focus,.inline-field:focus")
    assert "outline:2px solid transparent" in focus
    assert "border-color:var(--name)" in focus and "var(--focus-ring)" in focus
    for sheet in sorted(UI.rglob("*.css")):
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", sheet.read_text(encoding="utf-8")):
            if re.search(r"outline:(?:0|none)", body):
                assert selector.strip() in {"h1:focus-visible,.workspace:focus-visible", ".composer textarea"}, (sheet.name, selector)
    assert "outline:2px solid transparent" in _block((UI / "chat" / "chatcss" / "chat.css").read_text(encoding="utf-8"), ".composer:focus-within")
    index_html = (UI / "chat" / "index.html").read_text(encoding="utf-8")
    assert 'class="inline-field" id="memory-search"' in index_html


def test_trace_code_follows_the_page_theme() -> None:
    """Trace payload code sits on a page colour, so it follows bot and mode;
    failed tool output gets the error tokens instead of a manual theme swap."""
    css = (UI / "dashboard" / "dashboardcss" / "dashboard.css").read_text(encoding="utf-8")
    base = BASE_CSS.read_text(encoding="utf-8")
    root, dark = _tokens(_block(base, ":root")), _tokens(_block(base, 'html[data-theme="dark"]'))
    code = _block(css, ".tl-code")
    assert "background:var(--chip)" in code and "var(--mono)" in code
    err = _block(css, ".tl-code.tl-code-err")
    assert "background:var(--danger-bg)" in err and "color:var(--danger-ink)" in err
    assert (root["danger-bg"], root["danger-ink"]) == ("#fceee9", "#a23d28")
    assert (dark["danger-bg"], dark["danger-ink"]) == ("#331d19", "#f29b8a")
    assert root["mono"].startswith("ui-monospace")
    md = MARKDOWN_CSS.read_text(encoding="utf-8")
    assert ".md-table-wrap" in md
    assert "var(--mono)" in md


def test_no_hardcoded_hex_colors_in_workspace_stylesheets() -> None:
    """De-hardcoding guardrail: only ui/share/base.css may define raw hex color
    literals, so every bot's colours and both modes reach the whole page."""
    hex_re = re.compile(r"#[0-9a-fA-F]{3,8}\b")
    violations: list[str] = []
    for sheet in sorted(UI.rglob("*.css")):
        if sheet == BASE_CSS:
            continue
        text = sheet.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), 1):
            hits = hex_re.findall(line)
            if hits:
                rel = sheet.relative_to(ROOT)
                violations.append(f"{rel}:{lineno} contains raw hex {hits}")
    assert not violations, (
        "Workspace stylesheet contains hardcoded hex colors instead of semantic tokens.\n"
        f"Violations: {violations}\n"
        "Fix: Replace hardcoded hex colors with semantic tokens from thyca/webui/ui/share/base.css "
        "(--sheet, --raised, --chip, --ink, --muted, --name, --edge, --danger-*, etc.)."
    )


def test_dark_mode_tokens_and_theme_toggle_present() -> None:
    """The dark block answers every colour the light one names, except the few that
    are the same by day and by night, and the switch sits in the menu and on the
    vault gate."""
    base = BASE_CSS.read_text(encoding="utf-8")
    root, dark = _tokens(_block(base, ":root")), _block(base, 'html[data-theme="dark"]')
    assert dark, "Missing html[data-theme=\"dark\"] block in base.css"
    colours = {name for name, value in root.items() if value.startswith("#")}
    assert colours - set(_tokens(dark)) == {"night", "night-star", "night-ink"}
    assert "color-scheme:dark" in dark
    html = (UI / "chat" / "index.html").read_text(encoding="utf-8")
    shell = SHELL_JS.read_text(encoding="utf-8")
    assert 'data-theme="light"' in html
    assert html.count('role="switch" aria-checked="false"') >= 2
    assert 'id="theme-toggle"' in html.split('id="menu" popover', 1)[1].split("</div>", 1)[0]
    assert 'id="vault-gate-theme-toggle"' in html
    assert 'id="studio-open"' not in html and 'id="studio-open"' not in shell
    assert 'id="pv-key-toggle"' in html
    assert "theme: 'light'" in shell and "function syncThemeChrome()" in shell


def test_workspace_uses_container_queries_and_cqi_tokens() -> None:
    """Workspaces declare a named inline-size container so inner widths,
    padding, and multi-column grids adapt to the sheet they lie on via
    cqi + @container workspace, whatever the window around it does."""
    base = BASE_CSS.read_text(encoding="utf-8")
    root = _tokens(_block(base, ":root"))
    ws_rule = _block(base, ".workspace")
    assert "container-type:inline-size" in ws_rule and "container-name:workspace" in ws_rule
    for token in ("side", "page-pad"):
        assert "cqi" in root[token] and "vw" not in root[token], (
            f"Workspace token --{token} depends on vw instead of cqi: {root[token]}. "
            "Fix: express workspace content widths/padding with cqi relative to .workspace."
        )
    vw_re = re.compile(r"[0-9.]vw\b")
    workspace_sheets = (
        UI / "share" / "app-shell.css",
        UI / "chat" / "chatcss" / "chat.css",
        UI / "profile" / "profilecss" / "profile.css",
        UI / "memories" / "memoriescss" / "memories.css",
        UI / "dashboard" / "dashboardcss" / "dashboard.css",
        UI / "provider" / "providercss" / "provider.css",
    )
    for sheet in workspace_sheets:
        text = sheet.read_text(encoding="utf-8")
        rel = sheet.relative_to(ROOT)
        assert "@container workspace" in text, (
            f"{rel} is missing @container workspace responsive rules. "
            "Fix: migrate inner workspace @media(max-width) rules to @container workspace."
        )
        assert not vw_re.search(text), (
            f"{rel} still uses viewport vw units inside a workspace sheet. "
            "Fix: replace vw padding/widths with cqi."
        )


def test_page_transitions_use_view_transition_and_unified_workspace_surface() -> None:
    """SPA page swaps use View Transitions scoped to the visible workspace with a
    CSS fade fallback; the sheet under all pages stays, so only content fades."""
    router_css = (UI / "share" / "router.css").read_text(encoding="utf-8")
    router_js = (UI / "share" / "router.js").read_text(encoding="utf-8")
    for sheet in UI.rglob("*.css"):
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", sheet.read_text(encoding="utf-8")):
            if re.search(r"\.(?:chat-|app-)?workspace$", selector.strip()):
                assert "background" not in body, (sheet.name, selector)
    assert "view-transition-name:workspace" in router_css
    assert "::view-transition-old(workspace)" in router_css
    assert "::view-transition-new(workspace)" in router_css
    assert ".workspace.page-entering" in router_css
    assert "@keyframes page-in" in router_css and "@keyframes page-out" in router_css
    assert "prefers-reduced-motion:reduce" in router_css
    assert "startViewTransition" in router_js
    assert "preloadStyles" in router_js and "activateStyles" in router_js


def test_backend_and_webui_avatars_cutover_cleanly_to_solar_planets() -> None:
    """Backend AVATAR_VARIANTS and frontend SOLAR_PLANET_IDS stay 1:1 on the
    10 Solar System bodies with zero legacy note-avatar names or markCtmDirty stubs."""
    avatars_js = (UI / "share" / "avatars" / "avatars.js").read_text(encoding="utf-8")
    data_js = (UI / "share" / "data.js").read_text(encoding="utf-8")
    assert AVATAR_VARIANTS == (
        "sun", "mercury", "venus", "earth", "mars",
        "jupiter", "saturn", "uranus", "neptune", "pluto",
    )
    for planet in AVATAR_VARIANTS:
        assert f"'{planet}'" in avatars_js
    assert "b.avatar && b.avatar !== 'sun'" in avatars_js
    assert "avatar: card.avatar || null" in data_js

    for rel in (
        "share/avatars/avatars.js",
        "share/shell-app.js",
        "share/team.js",
    ):
        assert "markCtmDirty" not in (UI / rel).read_text(encoding="utf-8"), rel

    card_py = (ROOT / "thyca" / "bots" / "card.py").read_text(encoding="utf-8")
    lifecycle_py = (ROOT / "thyca" / "bots" / "admin_tools" / "lifecycle.py").read_text(encoding="utf-8")
    for legacy in ("single-flag", "double-flag", "fermata"):
        assert legacy not in card_py and legacy not in lifecycle_py
