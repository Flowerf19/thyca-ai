"""Loopback memory stats HTTP — memory-usage-stats GOAL-003/004."""
from __future__ import annotations

import json
import threading
from datetime import datetime
from html.parser import HTMLParser
from io import StringIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import pytest

from thyca.app.cli import Cli, build_parser
from thyca.bots.card import BotCard
from thyca.bots.registry import BotRegistry
from thyca.memories.archived import ArchiveError
from thyca.memories.facade import MemoryFacade
from thyca.serve import ServeError, default_webui, make_server
from thyca.serve.static import safe_file

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
WEBUI = default_webui()


def _url(httpd, path: str) -> str:
    port = httpd.server_address[1]
    return f"http://127.0.0.1:{port}{path}"


def _fresh_now() -> datetime:
    """Wall-clock now: leaves the entry's TTL ahead of the real clock.

    A hardcoded past date goes stale — the endpoint refreshes the index with
    the real clock, which purges anything whose TTL already ran out.
    """
    return datetime.now(TZ).replace(second=0, microsecond=0)


def _start(tmp_path: Path, facade: MemoryFacade | None = None):
    memory = facade or MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    httpd = make_server(host="127.0.0.1", port=0, webui=WEBUI, facade=memory)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, thread, memory


def _stop(httpd, thread: threading.Thread) -> None:
    httpd.shutdown()
    thread.join(timeout=2)
    httpd.server_close()


def test_rejects_non_loopback(tmp_path: Path) -> None:
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    try:
        make_server(host="0.0.0.0", port=0, webui=WEBUI, facade=facade)
    except ServeError as exc:
        assert "loopback" in str(exc)
    else:
        raise AssertionError("expected refuse")


def test_stats_json_and_static(tmp_path: Path) -> None:
    httpd, thread, facade = _start(tmp_path)
    try:
        sid = facade.remember("cafe", "likes ca phe den enough")
        facade.get(memory_id=sid)
        with urlopen(_url(httpd, "/api/memory/stats"), timeout=2) as response:
            assert response.headers.get_content_type() == "application/json"
            assert "no-store" in (response.headers.get("Cache-Control") or "")
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["bot_id"] is None
        assert payload["total"] == 1
        assert payload["used"] == 1
        assert payload["unused"] == 0
        assert payload["searched"] == 0
        assert payload["untouched"] == 0
        assert payload["leaves"][0]["get_count"] == 1
        assert payload["leaves"][0]["search_count"] == 0
        with urlopen(_url(httpd, "/ui/memories/"), timeout=2) as response:
            html = response.read().decode("utf-8")
        assert 'id="thyca-page-host"' in html
        assert 'src="../memories/js/memories.js"' in html
        assert 'src="js/memories.js"' not in html
        assert 'src="../share/router.js"' in html
        assert "../share/shell.js" in html
        assert "../share/dock.css" in html and "../share/team.css" in html
        assert "../share/app-shell.css" not in html
        assert 'class="session-item" type="button" data-view=' not in html
        assert 'id="dock"' in html and 'id="team-bot-list"' in html
        with urlopen(_url(httpd, "/ui/share/team.js"), timeout=2) as response:
            assert "javascript" in response.headers.get_content_type()
            assert b"$('#team-bot-list')" in response.read()
        with urlopen(_url(httpd, "/ui/memories/js/memories.js"), timeout=2) as response:
            assert "javascript" in response.headers.get_content_type()
            memory_js = response.read()
        assert 'id="memory-stats"' in html
        assert 'id="memory-leaves"' in html
        assert 'id="memory-search"' in html
        assert b'data-act="reinforce"' in memory_js
        assert b'data-act="edit"' in memory_js
        assert b'data-act="forget"' in memory_js
        assert b"/api/memory/stats?bot_id=" in memory_js
        assert b"'/api/memory/update'" in memory_js
        assert b"'/api/memory/reinforce'" in memory_js
        assert b"'/api/memory/forget'" in memory_js
        assert 'id="memory-bot"' not in html and b'id="memory-bot"' not in memory_js
        assert 'id="memory-kind"' in html
        assert 'id="memory-use"' not in html and 'id="memory-reload"' not in html
        assert 'id="memory-scope"' not in html
        assert b"memory-scope" not in memory_js and b"fillScope" not in memory_js
        assert b"ctx.highlightBot(memState.scope)" in memory_js
        assert b"'?bot=' + encodeURIComponent" in memory_js
        assert b'LEAF_PAGE = 60' in memory_js
        assert b'mem-pager' in memory_js
        with urlopen(_url(httpd, "/ui/share/data.js"), timeout=2) as response:
            shared_data = response.read()
        assert b"getJson('/api/bots')" in shared_data
        mapping = memory_js.decode("utf-8")
        assert "filteredLeaves" in mapping
        assert "stats.expiring" in mapping
        assert "suggest_removal" in mapping
    finally:
        _stop(httpd, thread)


def test_scoped_memory_stats(tmp_path: Path) -> None:

    registry = BotRegistry(tmp_path)
    registry.create(BotCard(bot_id="coder", name="Coder", role="C",
                            description="D", persona="P"))
    registry.create(BotCard(bot_id="researcher", name="Researcher", role="R",
                            description="D", persona="P"))
    httpd, thread, facade = _start(tmp_path)
    try:
        now = _fresh_now()
        facade.remember("Own", "coder private note", bots=["coder"], now=now)
        facade.remember("Other", "researcher private note", bots=["researcher"], now=now)
        facade.remember("Team", "shared note", bots=["team"], now=now)
        scoped_stats = json.loads(urlopen(_url(httpd, "/api/memory/stats?bot_id=coder"), timeout=2)
                                  .read().decode("utf-8"))
        assert scoped_stats["bot_id"] == "coder"
        assert scoped_stats["total"] == 1
        global_stats = json.loads(urlopen(_url(httpd, "/api/memory/stats"), timeout=2)
                                  .read().decode("utf-8"))
        assert global_stats["bot_id"] is None
        assert global_stats["total"] == 3

        for path in (
            "/api/memory/stats?bot_id=",
            "/api/memory/stats?bot_id=not_a_bot",
            "/api/memory/stats?bot_id=coder&bot_id=coder",
            "/api/memory/stats?unexpected=1",
        ):
            try:
                urlopen(_url(httpd, path), timeout=2)
            except HTTPError as exc:
                assert exc.code == 404 if "=missing" in path else 400, path
            else:
                raise AssertionError(f"expected scoped request rejection: {path}")
    finally:
        _stop(httpd, thread)


def test_forget_endpoint(tmp_path: Path) -> None:
    httpd, thread, facade = _start(tmp_path)
    try:
        now = datetime(2026, 8, 10, 10, 0, tzinfo=TZ)
        sid = facade.remember("cafe", "likes ca phe den enough", now=now)
        assert facade.stats(now=now).total == 1
        payload = json.dumps({"memory_id": sid}).encode("utf-8")
        request = Request(
            _url(httpd, "/api/memory/forget"),
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=2) as response:
            body = json.loads(response.read().decode("utf-8"))
        assert body == {"ok": True}
        assert facade.stats(now=now).total == 0
        try:
            urlopen(
                Request(
                    _url(httpd, "/api/memory/forget"),
                    data=b'{"memory_id":"memory#ffffffff"}',
                    method="POST",
                    headers={"Content-Type": "application/json"},
                ),
                timeout=2,
            )
        except HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("expected 404")
    finally:
        _stop(httpd, thread)


def test_update_and_reinforce_endpoints(tmp_path: Path) -> None:
    httpd, thread, facade = _start(tmp_path)
    try:
        now = _fresh_now()
        sid = facade.remember("cafe", "likes ca phe den enough", now=now)
        update = json.dumps({"memory_id": sid, "topic": "tra"}).encode("utf-8")
        request = Request(
            _url(httpd, "/api/memory/update"),
            data=update,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=2) as response:
            body = json.loads(response.read().decode("utf-8"))
        assert body == {"ok": True}
        text = facade.get(memory_id=sid, now=now)
        assert "tra" in text
        assert "likes ca phe den enough" in text
        reinforce = json.dumps({"memory_id": sid}).encode("utf-8")
        request = Request(
            _url(httpd, "/api/memory/reinforce"),
            data=reinforce,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=2) as response:
            body = json.loads(response.read().decode("utf-8"))
        assert body["ok"] is True
        assert body["expires_at"]
        try:
            urlopen(
                Request(
                    _url(httpd, "/api/memory/update"),
                    data=b"{}",
                    method="POST",
                    headers={"Content-Type": "application/json"},
                ),
                timeout=2,
            )
        except HTTPError as exc:
            assert exc.code == 400
        else:
            raise AssertionError("expected 400")
    finally:
        _stop(httpd, thread)


def test_post_and_traversal_rejected(tmp_path: Path) -> None:
    httpd, thread, _facade = _start(tmp_path)
    try:
        try:
            urlopen(Request(_url(httpd, "/api/memory/stats"), method="POST", data=b"{}",
                            headers={"Content-Type": "application/json"}), timeout=2)
        except HTTPError as exc:
            assert exc.code == 405
        else:
            raise AssertionError("expected 405")
        try:
            urlopen(_url(httpd, "/../pyproject.toml"), timeout=2)
        except HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("expected 404")
    finally:
        _stop(httpd, thread)


def test_stats_error_is_503(tmp_path: Path) -> None:
    class Boom:
        def stats(self, now=None):
            raise RuntimeError("sqlite down")

    httpd, thread, _ = _start(tmp_path, facade=Boom())  # type: ignore[arg-type] -- reason: intentional invalid-type or test-double argument
    try:
        try:
            urlopen(_url(httpd, "/api/memory/stats"), timeout=2)
        except HTTPError as exc:
            assert exc.code == 503
            body = json.loads(exc.read().decode("utf-8"))
            assert body == {"error": "memory stats unavailable"}
            assert "sqlite" not in str(body)
        else:
            raise AssertionError("expected 503")
    finally:
        _stop(httpd, thread)


def test_default_webui_has_index() -> None:
    assert WEBUI.name == "webui"
    assert (WEBUI / "ui/chat/index.html").is_file()
    for name in (
        "ui/chat/js/app.js",
        "ui/chat/js/chat.js",
        "ui/chat/js/data.js",
        "ui/memories/js/memories.js",
        "ui/profile/js/profile.js",
        "ui/trace/js/trace.js",
        "ui/provider/js/provider.js",
        "ui/dashboard/js/dashboard.js",
        "ui/share/data.js",
        "ui/share/shell.js",
        "ui/share/shell-app.js",
        "ui/share/dock.js",
        "ui/share/team.js",
        "ui/share/theme.js",
        "ui/share/util.js",
        "ui/share/avatars/avatars.js",
        "ui/share/avatars/planet-cat.js",
        "ui/share/avatars/planets/engine.js",
        "ui/share/avatars/idle.js",
        "ui/share/avatars/studio.js",
    ):
        assert (WEBUI / name).is_file(), name
    raw = (WEBUI / "ui" / "memories" / "js" / "memories.js").read_text(encoding="utf-8")
    assert "'/api/memory/update'" in raw
    assert "'/api/memory/reinforce'" in raw
    assert "'/api/memory/forget'" in raw
    assert "canonical" not in raw
    profile = "\n".join((WEBUI / "ui" / "profile" / "js" / name).read_text(encoding="utf-8") for name in ("profile.js", "settings.js", "editor.js", "access.js"))
    assert "postJson('/api/memory/canonical'" in profile


def test_profile_screen_renders_markdown() -> None:
    """Hồ sơ is its own screen: "Hồ sơ của <bot>" for one bot, "Hồ sơ chung"
    for everyone — the shared side renders the canonical files as markdown
    cards, a bot its settings and a read-only TWIN.md card.

    The root app serves the Chat document and mounts Profile into its retained
    workspace. The factory owns the tab/doc markup, markdown pipeline, and
    page-local edit dialog; util.js owns shared route links."""
    script = "\n".join((WEBUI / "ui" / "profile" / "js" / name).read_text(encoding="utf-8") for name in ("profile.js", "settings.js", "editor.js", "access.js"))
    css = (WEBUI / "ui" / "profile" / "profilecss" / "profile.css").read_text(encoding="utf-8")
    util = (WEBUI / "ui" / "share" / "util.js").read_text(encoding="utf-8")
    base_css = (WEBUI / "ui" / "share" / "base.css").read_text(encoding="utf-8")
    memories = (WEBUI / "ui" / "memories" / "js" / "memories.js").read_text(encoding="utf-8")

    assert "['profile', 'Hồ sơ', '../profile/index.html', 'nav-profile']" in util
    app = (WEBUI / "ui" / "chat" / "index.html").read_text(encoding="utf-8")
    assert 'src="../profile/js/profile.js"' in app
    assert "../share/shell.js" in app
    assert 'id="profile-root"' in app
    assert "`Hồ sơ của ${b.name}`" in script and "'Hồ sơ chung'" in script
    assert "sharedBotId" not in script
    assert "state.tab" in script
    assert 'id="edit-dialog"' not in script
    assert 'id="profile-doc-tabs"' in script
    assert "profile-section-grid" in script and "profile-column" in script
    assert 'id="edit-form"' in script and 'id="edit-preview"' in script
    assert ".profile-section-grid" in css and ".profile-bot{" in css
    assert ".profile-inline-editor" in css and "#edit-content" in css
    assert "../share/markdown.js" in app
    assert "window.formatMarkdown" in script
    assert "contentHtml(file.content)" in script
    assert "selectCanonical" in script
    assert "postJson('/api/memory/canonical'" in script
    assert "/api/memory/canonical" not in memories

    show_body = script[script.index("function showTab") : script.index("async function loadFiles")]
    assert "renderContent();" in show_body
    assert "'?bot=' + encodeURIComponent" in show_body
    assert "scrollIntoView" in show_body
    load_body = script[script.index("async function loadFiles") : script.index("function setBusy")]
    assert "selectCanonical(stats.files)" in load_body
    assert "renderContent();" in load_body
    assert "setStatus(el.status, '');" in load_body
    assert "function decodeHash()" in script
    assert "try { return decodeURIComponent" in script
    assert "onRoute(route)" in script
    assert "showShared('file-' + hash)" in script

    assert '<textarea id="edit-content" spellcheck="false"></textarea>' in script
    assert 'confirm(`Xoá trắng nội dung “${name}”?`)' in script

    assert 'id="profile-content" aria-live' not in script

    assert "max-width: 75%;" not in css
    assert "\n[hidden]{display:none!important}" in base_css
    assert "node.hidden = !text" in script

    assert 'class="paper-card profile-doc"' in script
    assert 'data-edit="' in script
    assert ".profile-doc" in css
    assert 'class="profile-bot"' in script
    assert '<h2 title="TWIN.md">Tính cách</h2>' in script and "Chỉ đọc. Bot tự cập nhật qua chat." in script
    assert "session-body" not in script


def test_index_html_parses() -> None:
    """Single SPA entry: ui/chat/index.html parses and mounts every page
    module; each module registers its workspace with the router (Trace
    stays Dashboard's load-once detail renderer, not a route)."""
    raw = (WEBUI / "ui" / "chat" / "index.html").read_text(encoding="utf-8")
    HTMLParser().feed(raw)
    for script in ("js/app.js", "js/chat.js", "js/data.js"):
        assert f'src="{script}"' in raw
    for asset in ("../share/util.js", "../share/data.js", "../share/dock.css", "../share/team.css"):
        assert asset in raw
    for page in ("dashboard", "memories", "profile", "provider"):
        assert f'src="../{page}/js/{page}.js"' in raw, page
    assert 'src="../trace/js/trace.js"' in raw
    assert 'src="../share/settings-dialog.js"' not in raw
    for page in ("dashboard", "memories", "profile", "provider"):
        js = (WEBUI / "ui" / page / "js" / f"{page}.js").read_text(encoding="utf-8")
        assert f"ThycaRouter.register('{page}'" in js, page
    trace = (WEBUI / "ui" / "trace" / "js" / "trace.js").read_text(encoding="utf-8")
    assert "window.ThycaTraceDetail" in trace
    assert "ThycaRouter.register" not in trace


def test_cli_serve_flag_conflicts(tmp_path: Path) -> None:
    args = build_parser("serve").parse_args([])
    assert not args.foreground
    assert args.port == 19502
    out, err = StringIO(), StringIO()
    cli = Cli(thyca_dir=tmp_path, stdout=out, stderr=err)
    assert cli.main(["serve", "-p", "hi"]) == 2
    assert "unrecognized arguments" in err.getvalue()
    assert cli.main(["serve", "--port", "0"]) == 2


def test_canonical_write_endpoint(tmp_path_factory) -> None:
    facade = MemoryFacade(tmp_path_factory.mktemp("canon"), timezone_name="Asia/Ho_Chi_Minh")
    facade.write_canonical("USER.md", "# User\n\nTên: Hòa\n")
    assert (facade.thyca_dir / "USER.md").read_text(encoding="utf-8").startswith("# User")
    with pytest.raises(ArchiveError):
        facade.write_canonical("../evil.md", "x")
    with pytest.raises(ArchiveError):
        facade.write_canonical("MEMORY.md", "x")


def test_null_byte_path_is_404_not_dropped(tmp_path: Path) -> None:

    assert safe_file(WEBUI, "/%00") is None
    assert safe_file(WEBUI, "/\x00") is None
    httpd, thread, _ = _start(tmp_path)
    try:
        try:
            urlopen(_url(httpd, "/%00"), timeout=2)
        except HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("expected 404 for null-byte path")
    finally:
        _stop(httpd, thread)


def test_stats_endpoint_merges_multichunk_and_returns_full_text(tmp_path: Path) -> None:
    httpd, thread, facade = _start(tmp_path)
    try:
        now = _fresh_now()
        long_summary = (
            "Đoạn mở đầu rất dài vượt ngưỡng tách chunk "
            + ("chi tiết kỹ thuật " * 55)
            + "MID_TOKEN."
        )
        sid = facade.remember(
            "Ghi chú nhiều đoạn",
            long_summary,
            content="Phần kết thúc cuối cùng sau hơn một nghìn ký tự. " + ("nội dung mở rộng " * 30) + "END_TOKEN_HTTP.",
            now=now,
        )
        assert len([c for c in facade._today_chunks(now) if c.memory_id == sid]) >= 2
        with urlopen(_url(httpd, "/api/memory/stats"), timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["total"] == 1
        assert len(payload["leaves"]) == 1
        leaf = payload["leaves"][0]
        assert leaf["memory_id"] == sid
        assert leaf["chunk_id"] == f"{sid}#1"
        assert "MID_TOKEN" in leaf["snippet"]
        assert "END_TOKEN_HTTP" in leaf["snippet"]
        assert len(leaf["snippet"]) > 900
        for field_name in (
            "chunk_id",
            "memory_id",
            "heading",
            "snippet",
            "timeline_day",
            "get_count",
            "search_count",
            "expires_at",
            "is_today",
            "bots",
            "kind",
            "task",
            "status",
            "habit",
        ):
            assert field_name in leaf, field_name
    finally:
        _stop(httpd, thread)
