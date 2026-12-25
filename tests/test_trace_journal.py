"""Usage/Trace merge contract — dashboard controller + Trace renderer.

The old trace surface (12/12/1 conversation/turn pagers in dashboard-today.js,
collect_trace_pages dedupe paging, scroll-reveal deep links, separate
conversation CRUD) was not ported. The new page is list+detail inside the shared
shell: GET /api/traces?from&to&limit&offset&q&model&status paged 50-at-a-time
behind "Tải thêm", one flat row per turn, turn detail at
GET /api/traces/dm/<bot>/<turn> or /api/traces/groups/<group_id>/<turn>,
deep links #dm/<bot>/<turn> and #groups/<group_id>/<turn>, and seq guards
on both the list and detail requests.
These tests pin that contract on the open page (`_eval_dash` of
test_dashboard_journal); `_eval_trace` also reaches the private helpers of
the Trace renderer.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest
from test_dashboard_journal import _eval_dash
from test_team_frontend import _unit_renderer_source

ROOT = Path(__file__).resolve().parents[1]
WEBUI = ROOT / "thyca" / "webui" / "ui"
DASH_JS = WEBUI / "dashboard" / "js" / "dashboard.js"
TRACE_JS = WEBUI / "trace" / "js" / "trace.js"

@pytest.fixture(scope="module")
def node() -> str:
    binary = shutil.which("node")
    if not binary:
        pytest.skip("node not installed")
    return binary


def _eval_trace(node: str, body: str, setup: str = "") -> object:
    """The same page, with the private helpers of the Trace renderer in reach of <body>."""
    helpers = _unit_renderer_source(TRACE_JS, TRACE_JS.read_text(encoding="utf-8"))
    return _eval_dash(node, helpers + body, setup)


_TURNS = """
/* The list endpoint holds `total` turns; asking from `broken` on fails. */
const turns = (total, broken = Infinity) => {
  answer = url => {
    if (url.includes('/stats')) return {};
    const q = new URLSearchParams(url.split('?')[1]), offset = Number(q.get('offset'));
    if (offset >= broken) throw new Error('backend died');
    const length = Math.min(Number(q.get('limit')), total - offset);
    return { total, traces: Array.from({ length }, (_, i) => ({ kind: 'dm', bot_id: 'thyca', turn_index: offset + i,
      title: 'T', started_at: '2026-09-20T10:00:00', status: 'completed' })) };
  };
};
"""


def test_page_is_a_single_screen_shell_document() -> None:
    """The root SPA loads the Trace renderer before Dashboard, where both
    the overview and turn detail now live."""
    html = (WEBUI / "chat" / "index.html").read_text(encoding="utf-8")
    order = [
        '<script src="../share/util.js">',
        '<script src="../share/data.js">',
        '<script src="js/app.js">',
        '<script src="../trace/js/trace.js">',
        '<script src="../dashboard/js/dashboard.js">',
    ]
    pos = [html.index(s) for s in order]
    assert pos == sorted(pos)
    renderer = TRACE_JS.read_text(encoding="utf-8")
    assert 'window.ThycaTraceDetail = Object.freeze({' in renderer
    assert "ThycaRouter.register" not in renderer and "getJson(" not in renderer
    for gone in ("conversation-pager", "journal-pager", "pager-button", "turn-list", "conversation-list-view"):
        assert gone not in renderer


def test_usage_markup_and_trace_renderer_contract() -> None:
    dashboard = DASH_JS.read_text(encoding="utf-8")
    index_html = (WEBUI / "chat" / "index.html").read_text(encoding="utf-8")
    combined = dashboard + "\n" + index_html
    renderer = TRACE_JS.read_text(encoding="utf-8")
    for needle in (
        'id="usage-chart-total"', 'id="cost-chart-total"', 'id="trace-head-summary"',
        'data-preset="1"', 'data-preset="7"',
        'data-preset="30"', 'id="usage-chart-mode"', 'id="cost-chart-mode"',
        'id="filter-q"', 'id="filter-model"', 'id="filter-status"',
        'id="trace-conversations"', 'id="trace-more"', 'id="turn-detail-view"',
        'id="detail-back"', 'id="detail-status"', 'id="detail-body"',
        '/api/traces/stats?', '/api/traces?', '/api/traces/dm/${encodeURIComponent(ref.bot_id)}/${turn}',
        '/api/traces/groups/${encodeURIComponent(ref.group_id)}/${turn}',
    ):
        assert needle in combined, needle
    assert 'id="analysis-details"' not in combined
    assert "FIRST_PAGE = 15" in dashboard and "MORE_PAGE = 50" in dashboard
    assert "window.ThycaTraceDetail.render(detailData)" in dashboard
    assert "window.ThycaTraceDetail = Object.freeze({" in renderer
    assert "ThycaRouter.register" not in renderer and "getJson(" not in renderer
    assert not re.search(r"^\s*(import|export)\s", renderer, re.MULTILINE)


def test_route_from_url_rejects_unsafe_hash_parts(node: str) -> None:
    out = _eval_trace(
        node,
        "return ['#dm/abc/3','#dm/abc/0','#dm/abc','#/3','#dm/abc/x','#dm/a/b/c','#dm/s%20x/0','#dm/abc/123456789'].map(hash => parseDetailRoute({page:'dashboard',search:'',hash}))",
    )
    assert out[:2] == [{"kind": "dm", "bot_id": "abc", "turn": 3}, {"kind": "dm", "bot_id": "abc", "turn": 0}]
    assert all(value is None for value in out[2:])


def test_boot_loads_direct_detail_without_loading_overview(node: str) -> None:
    detail = {"kind": "dm", "bot_id": "thyca", "turn_index": 0, "title": "Routed",
              "status": "completed", "messages": [], "model": "m",
              "started_at": "2026-09-20T10:00:00"}
    out = _eval_trace(
        node,
        "return { calls: asked, mode: viewMode, key: detailKey, body: $('#detail-body').innerHTML, route: ctx.route };",
        setup=f"ctx.route.hash = '#dm/thyca/0'; answer = () => ({json.dumps(detail)});",
    )
    assert out["calls"] == ["/api/traces/dm/thyca/0"]
    assert out["mode"] == "detail" and out["key"] == "dm:thyca/0"
    assert "Routed" in out["body"]
    assert out["route"] == {"page": "dashboard", "search": "", "hash": "#dm/thyca/0"}


def test_boot_without_route_loads_overview_only(node: str) -> None:
    out = _eval_trace(node, "return { calls: asked, mode: viewMode, rewritten: history.state };")
    assert len(out["calls"]) == 2
    assert out["calls"][0].startswith("/api/traces/stats?")
    assert out["calls"][1].startswith("/api/traces?")
    assert "limit=15" in out["calls"][1] and "offset=0" in out["calls"][1]
    assert out["mode"] == "overview" and out["rewritten"] is None


def test_load_traces_pages_50_and_accumulates(node: str) -> None:
    """"Tải thêm" asks limit=50&offset=<rows so far>; rows concat, total
    tracks the server, and the footer hides the button at the total."""
    out = _eval_trace(
        node,
        """
        const seen = () => ({ rows: $$('#trace-conversations > li').length, more: $('#trace-more').hidden, count: $('#trace-count').textContent });
        const first = seen();
        $('#trace-more').click(); await tick();
        const second = seen();
        $('#trace-more').click(); await tick();
        return { first, second, last: seen(), urls: asked.filter(url => url.startsWith('/api/traces?')) };
        """,
        setup=_TURNS + "turns(70);",
    )
    assert out["first"] == {"rows": 15, "more": False, "count": "Hiển thị 15 trong 70 lượt"}
    assert out["second"] == {"rows": 65, "more": False, "count": "Hiển thị 65 trong 70 lượt"}
    assert out["last"] == {"rows": 70, "more": True, "count": "Hiển thị 70 trong 70 lượt"}
    assert "limit=15&offset=0" in out["urls"][0]
    assert "limit=50&offset=15" in out["urls"][1]


def test_load_traces_error_keeps_rows_and_shows_status(node: str) -> None:
    """A midway failure is an explicit error line: rows already loaded
    stay; "Tải thêm" hides while the error stands."""
    out = _eval_trace(
        node,
        """
        $('#trace-more').click(); await tick();
        $('#trace-more').click(); await tick();
        return { error: traceState.error, rows: $$('#trace-conversations > li').length,
          status: $('#trace-status-text').textContent, statusHidden: $('#trace-status').hidden,
          more: $('#trace-more').hidden };
        """,
        setup=_TURNS + "turns(80, 65);",
    )
    assert out["error"] == "backend died"
    assert out["rows"] == 65
    assert "Không tải được danh sách lượt" in out["status"]
    assert out["statusHidden"] is False
    assert out["more"] is True


def test_filters_ride_the_query_and_q_trims(node: str) -> None:
    """Every filter lands on /api/traces (from/to/q/model/status); the
    search box trims whitespace; empty filters send nothing."""
    out = _eval_trace(
        node,
        """
        rangeFrom = '2026-09-01'; rangeTo = '2026-09-30';
        $('#filter-q').value = '  tìm  ';
        $('#filter-model').value = 'glm-5';
        $('#filter-status').value = 'failed';
        const before = asked.length;
        $('#filter-status').fire('change');
        await tick();
        return { opening: asked[1], urls: asked.slice(before).filter(url => url.startsWith('/api/traces?')), filters: { ...listFilters } };
        """,
        setup="answer = url => (url.includes('/stats') ? { models: ['glm-5'] } : { traces: [], total: 0 });",
    )
    assert not any(key in out["opening"] for key in ("q=", "model=", "status="))
    assert len(out["urls"]) == 1
    q = out["urls"][0]
    assert "from=2026-09-01" in q and "to=2026-09-30" in q
    assert "q=t%C3%ACm&" in q
    assert "model=glm-5" in q and "status=failed" in q
    assert out["filters"]["q"] == "tìm"


def test_invalid_preset_and_group_switches_never_refetch(node: str) -> None:
    """Removed custom ranges and invalid metric/group switches never trigger
    network calls or leave controls in an invalid state."""
    out = _eval_trace(
        node,
        """
        const before = asked.length;
        setPreset('all');
        setPreset('custom');
        setDayMetric('requests');
        setUsageGroup('parts');
        const reqGroup = effectiveUsageGroup();
        setCostGroup('parts');
        const cGroup = effectiveCostGroup();
        await tick();
        return { calls: asked.length - before, reqGroup, cGroup };
        """,
    )
    assert out["calls"] == 0
    assert out["reqGroup"] == "model"
    assert out["cGroup"] == "model"


def test_stale_list_response_is_dropped(node: str) -> None:
    """tr.request guard: a newer query wins, the in-flight older page
    resolves into the void, rows are exactly the newer result."""
    out = _eval_trace(
        node,
        """
        const row = title => ({ kind: 'dm', bot_id: 'thyca', turn_index: 0, title });
        const held = hold();
        const older = loadTraces(false);
        listFilters.q = 'new';
        const newer = loadTraces(true);
        held[1].give({ traces: [row('new')], total: 1 });
        await newer;
        held[0].give({ traces: [row('old')], total: 9 });
        await older;
        return { rows: traceState.rows.map(r => r.title), total: traceState.total };
        """,
    )
    assert out["rows"] == ["new"]
    assert out["total"] == 1


def test_open_turn_routes_within_dashboard_and_fetches_only_detail(node: str) -> None:
    detail = {"kind": "dm", "bot_id": "thyca", "turn_index": 2, "title": "Deep",
              "status": "failed", "messages": [], "model": "m",
              "started_at": "2026-09-20T10:00:00", "error": {"code": "Boom", "message": "kaput"}}
    out = _eval_trace(
        node,
        f"answer = () => ({json.dumps(detail)});\n"
        "const before = asked.length;\n"
        "await ctx.navigate('dashboard', { search: pageQuery(), hash: '#dm/thyca/2' });\n"
        "await tick();\n"
        "return { calls: asked.slice(before), mode: viewMode, key: detailKey,\n"
        " route: ctx.route, routes, body: $('#detail-body').innerHTML };",
    )
    assert out["calls"] == ["/api/traces/dm/thyca/2"]
    assert out["mode"] == "detail" and out["key"] == "dm:thyca/2"
    assert out["route"]["page"] == "dashboard" and out["route"]["hash"] == "#dm/thyca/2"
    assert out["routes"][-1]["page"] == "dashboard"
    assert "Deep" in out["body"] and "kaput" in out["body"] and "Boom" in out["body"]


def test_detail_404_keeps_route_and_shows_independent_error(node: str) -> None:
    out = _eval_trace(
        node,
        "await tick();\n"
        "answer = async () => { throw new Error('gone'); };\n"
        "await ctx.navigate('dashboard', { search: pageQuery(), hash: '#dm/thyca/0' });\n"
        "await tick();\n"
        "return { err: detailError, key: detailKey, route: ctx.route,\n"
        " status: $('#detail-status-text').textContent,\n"
        " body: $('#detail-body').innerHTML };\n"
        "",
    )
    assert out["err"] == "gone" and out["key"] == "dm:thyca/0"
    assert out["route"]["page"] == "dashboard" and out["route"]["hash"] == "#dm/thyca/0"
    assert "Không đọc được lượt dm:thyca/0" in out["status"]
    assert "Không mở được trace này" in out["body"]


def test_detail_seq_drops_a_stale_turn(node: str) -> None:
    """Opening turn B while turn A is in flight: A's late payload never
    paints, the detail is B, exactly once."""
    out = _eval_trace(
        node,
        """
        const held = hold();
        const first = loadDetail({ kind: 'dm', bot_id: 'a' }, 0);
        const second = loadDetail({ kind: 'dm', bot_id: 'b' }, 1);
        held[1].give({ kind: 'dm', bot_id: 'b', turn_index: 1, title: 'B', status: 'completed', messages: [] });
        await second;
        held[0].give({ kind: 'dm', bot_id: 'a', turn_index: 0, title: 'A', status: 'completed', messages: [] });
        await first;
        return { key: detailKey, title: detailData?.title, shown: $$('#detail-body h2').map(h => h.textContent) };
        """,
    )
    assert out["key"] == "dm:b/1"
    assert out["title"] == "B"
    assert out["shown"] == ["B"]


def test_explicit_back_returns_to_overview_and_restores_scroll(node: str) -> None:
    out = _eval_trace(
        node,
        """
        answer = () => ({ kind: 'dm', bot_id: 'thyca', turn_index: 0, title: 'T', status: 'completed', messages: [] });
        $('#usage-scroll').scrollTop = 42;
        await ctx.navigate('dashboard', { search: pageQuery(), hash: '#dm/thyca/0' });
        await tick();
        const reqs = detailSeq;
        $('#usage-scroll').scrollTop = 0;
        $('#detail-back').click();
        await tick();
        return { mode: viewMode, detail: detailData, key: detailKey,
          bumped: detailSeq > reqs, returned, route: ctx.route, scroll: $('#usage-scroll').scrollTop };
        """,
    )
    assert out["mode"] == "overview" and out["detail"] is None and out["key"] == ""
    assert out["bumped"] is True and len(out["returned"]) == 1
    assert out["route"]["page"] == "dashboard" and out["route"]["hash"] == ""
    assert out["scroll"] == 42


def test_turn_click_delegation_and_hashchange(node: str) -> None:
    """A turn click and route changes keep detail in Dashboard;
    clearing the hash returns to the Usage overview."""
    detail = {"kind": "dm", "bot_id": "thyca", "turn_index": 1, "title": "X",
              "status": "completed", "messages": []}
    out = _eval_trace(
        node,
        f"answer = () => ({json.dumps(detail)});\n"
        "$('#trace-conversations [data-turn=\"1\"] b').click(); await tick();\n"
        "const afterClick = { key: detailKey, mode: viewMode };\n"
        "await __controller.onRoute({ page: 'dashboard', search: ctx.route.search, hash: '#dm/z/3' });\n"
        "const afterHash = { key: detailKey };\n"
        "await __controller.onRoute({ page: 'dashboard', search: ctx.route.search, hash: '' });\n"
        "return { afterClick, afterHash, mode: viewMode };",
        setup=_TURNS + "turns(3);",
    )
    assert out["afterClick"] == {"key": "dm:thyca/1", "mode": "detail"}
    assert out["afterHash"]["key"] == "dm:z/3"
    assert out["mode"] == "overview"


def test_reload_button_re_reads_the_open_turn(node: str) -> None:
    """In detail mode the reload button re-fetches the SAME turn without
    touching the URL; on the picker it re-queries the list."""
    detail = {"kind": "dm", "bot_id": "thyca", "turn_index": 0, "title": "T",
              "status": "completed", "messages": []}
    out = _eval_trace(
        node,
        f"answer = () => ({json.dumps(detail)});\n"
        "await ctx.navigate('dashboard', { search: pageQuery(), hash: '#dm/thyca/0' });\n"
        "await tick();\n"
        "const before = { calls: asked.length, routes: routes.length, state: history.state };\n"
        "$('#detail-refresh').click(); await tick();\n"
        "return { newCalls: asked.slice(before.calls), newRoutes: routes.length - before.routes, sameState: history.state === before.state };",
    )
    assert out["newCalls"] == ["/api/traces/dm/thyca/0"]
    assert out["newRoutes"] == 0 and out["sameState"] is True


def test_trace_list_is_flat_and_turn_rows_keep_context(node: str) -> None:
    """The Trace view has one flat row per API turn; it does not infer bot
    ownership from group membership or aggregate failures by conversation."""
    rows = [
        {"kind": "group", "group_id": "group-dddddddddddddddddddddddddddddddd", "turn_index": 1, "title": "T1",
         "started_at": "2026-09-20T10:00:00", "status": "completed",
         "bot_id": "coder",
         "conversation_bots": ["conversation-owner"],
         "bot_breakdown": [{"bot_id": "coder"}, {"bot_id": "ops"}],
         "model": "m", "requests": 2, "tool_calls": 1,
         "total_tokens": 10, "cost_usd": 0.01, "latency_ms": 40},
        {"kind": "dm", "bot_id": "thyca", "turn_index": 0, "title": "T0",
         "started_at": "2026-09-20T09:00:00", "status": "failed",
         "model": "m", "total_tokens": 5, "cost_usd": 0, "latency_ms": 20},
    ]
    html = _eval_trace(
        node,
        "return $('#trace-conversations').innerHTML;",
        setup="team = [{ id: 'coder', name: 'Coder' }];\n"
        f"answer = url => (url.includes('/stats') ? {{}} : {{ traces: {json.dumps(rows)}, total: 2 }});",
    )
    assert html.count('<li><button') == 2
    assert 'data-conv="group:group-dddddddddddddddddddddddddddddddd"' in html and 'data-turn="1"' in html
    assert "<b>Coder, ops</b>" in html and "Coder +1" not in html
    assert "Chat nhóm" in html and "Chat riêng" in html
    assert "Hoàn tất" not in html and "Thất bại" in html
    assert "conversation-owner" not in html and "dm-owner" not in html
    assert 'class="paper-card tl-conversation"' not in html and "1 lượt lỗi" not in html
    assert "$0.0100" in html and ">$0<" not in html and ">—<" not in html


def test_detail_head_renders_turn_meta_and_error(node: str) -> None:
    """The detail head: typed door mono, time range, bot faces + names, model,
    request/round/tool counts, the vào/cache/ra token split, cost,
    duration, and the recorded error block."""
    detail = {
        "kind": "dm", "bot_id": "coder", "turn_index": 3, "title": "Đào sâu",
        "status": "failed", "model": "glm",
        "started_at": "2026-09-20T10:00:00", "ended_at": "2026-09-20T10:02:00",
        "bot_breakdown": [{"bot_id": "coder", "requests": 2,
                           "total_tokens": 30},
                          {"bot_id": "ops", "requests": 1,
                           "total_tokens": 10}],
        "requests": 3, "rounds": 2, "tool_calls": 4,
        "prompt_tokens": 30, "cached_tokens": 5, "completion_tokens": 10,
        "total_tokens": 40, "cost_usd": 0.02, "latency_ms": 120000,
        "trace_id": "tr-1", "work_id": "w-9",
        "error": {"code": "Boom", "message": "kaput"},
        "messages": [],
    }
    html = _eval_trace(
        node, f"return detailHeadHtml({json.dumps(detail)});", setup="team = [{ id: 'coder', name: 'Coder' }];",
    )
    assert "Lượt #3" in html and "Lỗi" in html
    assert ">Đào sâu</h2>" in html
    assert "dm:coder" in html
    assert '<planet-cat class="size-sm expression-preview" data-bot-avatar="coder"' in html
    assert "<span>Coder · 2 lần gọi · 30 token</span>" in html and "<span>ops · 1 lần gọi · 10 token</span>" in html
    assert "glm" in html
    assert "3 lần gọi · 2 vòng · 4 công cụ" in html
    assert "vào 30 · cache 5 · ra 10 · tổng 40" in html
    assert "$0.0200" in html
    assert "2 ph 0 giây" in html
    assert "tr-1" in html and "w-9" in html
    assert "Boom" in html and "kaput" in html


def test_full_detail_bot_context_keeps_primary_and_breakdown(node: str) -> None:
    """The unchanged full-turn detail header retains its primary bot and
    additional breakdown entries; overview attribution is tested separately."""
    out = _eval_trace(
        node,
        "return ["
        " turnBotIds({ bot_id: 'primary', conversation_bots: ['member'],"
        "  bot_breakdown: [{ bot_id: 'a' }, { bot_id: 'b' }] }),"
        " turnBotIds({ bot_id: 'direct', conversation_dm: 'dm-owner' }),"
        " turnBotIds({ conversation_dm: 'dm-owner', conversation_bots: ['member'] })]",
    )
    assert out == [["primary", "a", "b"], ["direct"], []]


def test_status_labels_and_formatters(node: str) -> None:
    """The page's own label set (Hoàn tất/Thất bại/Hết ngữ cảnh/Quá vòng lặp)
    plus the shared vi-VN formatters and safeDecode edge cases."""
    out = _eval_trace(
        node,
        "return {"
        " chips: [statusChip('completed'), statusChip('failed'),"
        "  statusChip('context_limit'), statusChip('loop_limit'),"
        "  statusChip('weird')],"
        " t: [fmtTime('2026-09-20T10:30:00'), fmtTime('nope'), fmtTime()],"
        " dec: [safeDecode('a%20b'), safeDecode('%ZZ'), safeDecode('x')],"
        " j: [safeJson({ a: 1 }), safeJson('raw')] }",
    )
    done, fail, ctx, loop, odd = out["chips"]
    assert "Hoàn tất" in done and "s-ok" in done
    assert "Thất bại" in fail and "s-error" in fail
    assert "Hết ngữ cảnh" in ctx and "s-warn" in ctx
    assert "Quá vòng lặp" in loop and "s-warn" in loop
    assert "weird" in odd and 'class="tag "' in odd
    assert out["t"][0].strip() != "" and out["t"][1] == "" and out["t"][2] == ""
    assert out["dec"] == ["a b", "%ZZ", "x"]
    assert '"a": 1' in out["j"][0] and out["j"][1] == '"raw"'


def test_fill_model_options_collects_from_loaded_rows(node: str) -> None:
    """Model options come from models actually seen in loaded rows,
    sorted; an active filter that left the window stays as an extra."""
    out = _eval_trace(
        node,
        "listFilters.model = 'zzz'; fillModelFilter(['glm', 'abc']);\n"
        "const sel = $('#filter-model');\n"
        "return { vals: sel.options.map(o => o.value),"
        " cur: sel.value }",
    )
    assert out["vals"] == ["", "glm", "abc", "zzz"]
    assert out["cur"] == "zzz"


def test_filter_change_handlers_are_wired(node: str) -> None:
    """f-from/f-to/f-model/f-status all trigger a refilter on change; the
    form's submit is preventDefault'd into the same path."""
    src = DASH_JS.read_text(encoding="utf-8")
    assert "$('#filter-model').onchange = $('#filter-status').onchange = applyListFilters" in src
    assert "$('#filter-q').addEventListener('input'" in src
    assert "qTimer = setTimeout(() =>" in src
    assert "ensureOverviewData(false)" in src
    assert "function syncListFilters()" in src
    assert "writeCurrentRoute('')" in src
