"""Navigation lives in the shared shell: SHELL_PAGES in ui/share/util.js fills
the page menu of the one document, and the router marks the open page. The old
navigation.js memory-scope submenu (lazy /api/bots fetch, thyca:memory-scope
events, ?bot_id= links) is gone: bot scoping happens through the shared cats +
the ?bot= URL param inside the memories page, covered by
test_webui_memory_edit.py."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
from test_team_frontend import _run

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "thyca" / "webui" / "ui"
INDEX_HTML = UI / "chat" / "index.html"
SHELL_JS = UI / "share" / "shell.js"
MEM_JS = UI / "memories" / "js" / "memories.js"
SHELL_PAGES = ("memories", "profile", "provider", "dashboard")


def test_page_menu_links_every_page() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    links = _run(node, "return $$('#page-links a').map(a => [a.dataset.pageLink, a.getAttribute('href'), $('span', a).textContent, $('use', a).getAttribute('href')]);")
    assert [(page, label) for page, _href, label, _icon in links] == [
        ("chat", "Trò chuyện"), ("memories", "Nhật ký"), ("profile", "Hồ sơ"), ("provider", "Provider"), ("dashboard", "Sử dụng")]
    symbols = set(re.findall(r'<symbol id="([^"]+)"', INDEX_HTML.read_text(encoding="utf-8")))
    for page, href, _label, icon in links:
        assert href == f"../{page}/index.html"
        assert icon.removeprefix("#") in symbols


def test_router_marks_the_link_of_the_open_page() -> None:
    """The menu and any other page link follow the router, on every page change."""
    router = (UI / "share" / "router.js").read_text(encoding="utf-8")
    mark = router[router.index("function syncNavChrome(entry) {"):]
    mark = mark[:mark.index("\n  }\n")]
    assert "document.querySelectorAll('[data-page-link]')" in mark
    assert "link.classList.toggle('is-current', active)" in mark
    assert "link.setAttribute('aria-current', 'page')" in mark
    assert "link.removeAttribute('aria-current')" in mark


def test_every_shell_page_registers_its_own_id() -> None:
    """Each workspace module registers its own router id so the menu
    marks the right link; the links themselves come from util.js."""
    for page in SHELL_PAGES:
        js = (UI / page / "js" / f"{page}.js").read_text(encoding="utf-8")
        assert f"ThycaRouter.register('{page}'" in js, page
    chat = INDEX_HTML.read_text(encoding="utf-8")
    assert "emitShell" not in chat
    assert '<nav class="page-links" id="page-links" aria-label="Điều hướng"></nav>' in chat
    assert 'src="../share/util.js"' in chat


def test_scope_navigation_flows_through_the_cats_and_url() -> None:
    """The submenu contract died with navigation.js: nothing in the shared
    shell fetches a roster for a 'Nhật ký' flyout or emits thyca:memory-scope.
    Scope is now cat clicks -> selectBot() -> ?bot= deep link ->
    stats?bot_id=; the toolbar selects are client-side kind/use filters."""
    shell = SHELL_JS.read_text(encoding="utf-8")
    assert "memory-scope" not in shell
    assert "thyca:memory-scope" not in shell
    assert "?bot_id=" not in shell
    assert "submenu" not in shell

    js = MEM_JS.read_text(encoding="utf-8")
    html = INDEX_HTML.read_text(encoding="utf-8")
    tpl = html.split('<template id="tpl-memories">', 1)[1].split("</template>", 1)[0]
    assert 'id="memory-bot"' not in js and 'id="memory-bot"' not in tpl
    assert 'id="memory-use"' not in js and 'id="memory-use"' not in tpl
    assert 'id="memory-reload"' not in js and 'id="memory-reload"' not in tpl
    for marker in ('id="memory-stats"', 'id="memory-kind"', 'id="memory-search"'):
        assert marker in tpl, marker
    assert 'id="memory-scope"' not in tpl and "memory-scope" not in js and "fillScope" not in js
    assert "document.querySelector('#tpl-memories').innerHTML" in js
    assert "function selectBot(id)" in js
    assert "'?bot=' + encodeURIComponent" in js
    assert "ctx.updateRoute({ search: q })" in js
    assert "new URLSearchParams(ctx.route.search)" in js
    assert "/api/memory/stats?bot_id=${encodeURIComponent(scope)}" in js
    assert "ctx.highlightBot(memState.scope)" in js
    team = (UI / "share" / "team.js").read_text(encoding="utf-8")
    assert "ThycaRouter.dispatch('selectBot', id)" in team
