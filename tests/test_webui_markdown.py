"""Chat markdown: GFM tables and safe HTML via marked (ui/share/markdown.js),
plus structure/behavior checks for the rebuilt pages that render it.

The page scripts are classic scripts ('use strict', shared globals), so the
behavior tests run them on the shared page runner instead of importing them."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from test_dashboard_journal import _eval_dash
from test_team_frontend import _run
from test_trace_journal import _eval_trace

ROOT = Path(__file__).resolve().parents[1]
WEBUI = ROOT / "thyca" / "webui"
UI = WEBUI / "ui"
MARKDOWN_JS = UI / "share" / "markdown.js"
MARKDOWN_CSS = UI / "share" / "markdown.css"
MARKED_ESM = UI / "share" / "vendor" / "marked.esm.js"
CHAT_JS = UI / "chat" / "js" / "chat.js"
CHAT_CSS = UI / "chat" / "chatcss" / "chat.css"
DASH_JS = UI / "dashboard" / "js" / "dashboard.js"
DASH_CSS = UI / "dashboard" / "dashboardcss" / "dashboard.css"
TRACE_JS = UI / "trace" / "js" / "trace.js"


def _render(src: str) -> str:
    """ui/share/markdown.js is still ESM — it just publishes window.formatMarkdown
    instead of exporting the symbol."""
    script = f"""
    globalThis.window = globalThis;
    await import({json.dumps(MARKDOWN_JS.as_uri())});
    process.stdout.write(window.formatMarkdown({json.dumps(src)}));
    """
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def test_table_renders_cells() -> None:
    html = _render("| Phần | Ý nghĩa |\n|---|---|\n| `u` | timestamp |\n| c | CDR |")
    assert '<div class="md-table-wrap"><table>' in html
    assert "<th>Phần</th>" in html
    assert "<code>u</code>" in html
    assert "<td>CDR</td>" in html


def test_heading_fence_and_break() -> None:
    html = _render("## Title\n\nline one\nline two\n\n```\necho hi\n```")
    assert "<h2>Title</h2>" in html
    assert "<br>" in html
    assert "<pre>" in html
    assert "echo hi" in html


def test_escapes_raw_html_and_unsafe_url() -> None:
    html = _render("click <script>alert(1)</script> [x](javascript:alert(1))")
    assert "<script>" not in html
    assert "javascript:" not in html
    assert "&lt;script&gt;" in html
    assert ">x</a>" not in html


def test_chat_js_uses_formatter() -> None:
    """Assistant replies render through the shared sanitizer: every markdown
    page loads share/markdown.js as a module and calls window.formatMarkdown
    (with an escaped-paragraph fallback while the module evaluates)."""
    chat = CHAT_JS.read_text(encoding="utf-8")
    assert "window.formatMarkdown(text)" in chat
    assert "contentHtml(m.content)" in chat
    entry = (UI / "chat" / "index.html").read_text(encoding="utf-8")
    assert '<script type="module" src="../share/markdown.js">' in entry
    css = MARKDOWN_CSS.read_text(encoding="utf-8")
    assert ".md-table-wrap" in css
    assert MARKED_ESM.is_file()


def test_ui_classic_scripts_parse() -> None:
    """The old mapper modules are gone — page logic lives in classic scripts
    now. They can't be import-checked, but every one must parse, and the one
    remaining module (share/markdown.js) must still import clean in Node."""
    bad = []
    for js in sorted(UI.rglob("*.js")):
        if "vendor/" in js.as_posix() or js == MARKDOWN_JS:
            continue
        src = js.read_text(encoding="utf-8")
        assert not src.lstrip().startswith(("import ", "export ")), js.name
        result = subprocess.run(
            ["node", "--check", str(js)],
            capture_output=True, text=True,
        )
        if result.returncode:
            bad.append(f"{js.relative_to(UI)}: {result.stderr.splitlines()[0]}")
    assert not bad, bad
    script = f"""
    globalThis.window = globalThis;
    await import({json.dumps(MARKDOWN_JS.as_uri())});
    if (typeof window.formatMarkdown !== 'function') throw new Error('no formatter');
    process.stdout.write('markdown-module-ok');
    """
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        check=True, capture_output=True, text=True,
    )
    assert result.stdout == "markdown-module-ok"


_DASH_SETUP = r"""
const STATS = {
  totals: { requests: 12, tool_calls: 3, prompt_tokens: 1000, cached_tokens: 100,
            completion_tokens: 200, total_tokens: 1200, cost_usd: 1.2345,
            latency_ms_p50: 800, latency_ms_p90: 2100 },
  by_day: [{ day: '2026-09-14', requests: 4, cost_usd: 0.5 },
           { day: '2026-09-15', requests: 0, cost_usd: null }],
  by_hour: [{ hour: '09', requests: 2, cost_usd: 0.1 }],
  by_bot: [
    { bot_id: 'coder', requests: 9, tool_calls: 2, total_tokens: 900,
      cost_usd: 0.9, last_started_at: '2026-09-14T09:00:00Z' },
    { bot_id: 'ghost', requests: 3, tool_calls: 1, total_tokens: 300,
      cost_usd: null, last_started_at: '2026-09-13T09:00:00Z' },
  ],
  by_model: [
    { model: 'cheap-model', requests: 2, total_tokens: 100, cost_usd: 0.02,
      latency_ms_p50: 300, last_started_at: '2026-09-14T09:00:00Z' },
    { model: 'big-model', requests: 8, total_tokens: 5000, cost_usd: null,
      latency_ms_p50: 900, last_started_at: '2026-09-13T09:00:00Z' },
    { model: 'mid-model', requests: 5, total_tokens: 2000, cost_usd: 1.5,
      latency_ms_p50: 500, last_started_at: '2026-09-12T09:00:00Z' },
  ],
  models: ['big-model', 'mid-model', 'cheap-model'],
  by_status: [{ status: 'completed', requests: 10 }],
};
const TRACES = { traces: [{
    kind: 'dm', turn_index: 2, title: 'Phiên A',
    started_at: '2026-09-14T10:00:00Z', status: 'completed', bot_id: 'coder',
    model: 'mid-model', requests: 2, tool_calls: 1, total_tokens: 300,
    cost_usd: 0.05, latency_ms: 900,
  }], total: 1 };
team = [{ id: 'coder', name: 'Coder', role: 'dev' }, { id: 'researcher', name: 'Researcher', role: 'research' }];
answer = url => (url.startsWith('/api/traces/stats') ? STATS : TRACES);
"""

def test_dashboard_renders_stats_models_and_paged_rows(node: str) -> None:
    """Usage renders unified stacked charts with model/bot legends, auto-switches
    to 24-hour bars on a 1-day range, keeps unpriced models as '—' in Cost,
    and renders flat paged Trace rows."""
    out = _eval_dash(node, """
        rangeFrom = '2026-09-14'; rangeTo = '2026-09-15';
        const legend = () => $('#usage-chart-legend').innerHTML;
        setUsageGroup('model');
        const modelLegend = legend();
        setUsageGroup('bot');
        const botLegend = legend();
        setDayMetric('requests');
        renderCostChart();
        const chartDay = $('#chart-day').innerHTML;
        rangeTo = '2026-09-14';
        const chartCost = $('#chart-cost').innerHTML, costLegend = $('#cost-chart-legend').innerHTML;
        renderDayChart();
        return {
            usageTotal: $('#usage-chart-total').textContent, costTotal: $('#cost-chart-total').textContent,
            modelLegend, botLegend, costLegend, chartDay, chartCost, chartHour: $('#chart-day').innerHTML,
            traceRows: $('#trace-conversations').innerHTML,
            filterModel: $$('#filter-model option').map(option => option.textContent), gets: asked,
        };
    """, _DASH_SETUP)

    assert out["usageTotal"] != "—"
    assert out["costTotal"] == "$1.23"

    assert out["modelLegend"].index("big-model") < out["modelLegend"].index("mid-model")
    assert out["modelLegend"].index("mid-model") < out["modelLegend"].index("cheap-model")
    assert "—" in out["costLegend"]
    assert "$1.50" in out["costLegend"]

    assert "Coder" in out["botLegend"]
    assert "ghost" in out["botLegend"]
    assert 'data-bot-id="coder"' in out["botLegend"]

    assert 'aria-label="Lần gọi AI theo ngày"' in out["chartDay"] and "dc-bar" in out["chartDay"]
    assert "dc-bar" in out["chartCost"] and "Chi phí" in out["chartCost"]
    assert "$0.5000" in out["chartCost"] and "is-unavailable" in out["chartCost"]
    assert 'class="day-chart is-hourly"' in out["chartHour"] and out["chartHour"].count('class="dc-col') == 24
    assert "Tất cả model" in out["filterModel"]
    assert "big-model" in out["filterModel"]

    assert 'class="tl-turn"' in out["traceRows"]
    assert 'data-conv="dm:coder" data-turn="2"' in out["traceRows"]
    assert 'class="tl-conversation"' not in out["traceRows"]

    stats_url = next(u for u in out["gets"] if u.startswith("/api/traces/stats"))
    assert "from=" in stats_url and "to=" in stats_url
    traces_url = next(u for u in out["gets"] if u.startswith("/api/traces?"))
    assert "limit=15" in traces_url and "offset=0" in traces_url
    assert not any(u.startswith("/api/traces/dm/") for u in out["gets"])


def test_dashboard_page_structure() -> None:
    """The rebuilt Sử dụng page has route-persisted views, 1/7/30-day presets
    on one horizontal bar, unified stacked charts on Usage and Cost with
    inline legends, and Trace filters."""
    js = DASH_JS.read_text(encoding="utf-8")
    css = DASH_CSS.read_text(encoding="utf-8")
    entry = (UI / "chat" / "index.html").read_text(encoding="utf-8")

    assert 'src="../dashboard/js/dashboard.js"' in entry

    for marker in ('data-preset="1"', 'data-preset="7"', 'data-preset="30"',
                   'id="usage-chart-total"', 'id="cost-chart-total"',
                   'id="usage-chart-legend"', 'id="cost-chart-legend"'):
        assert marker in entry, marker
    for gone in ('id="stat-grid"', 'id="range-custom-toggle"', 'id="range-custom-bar"',
                 'data-preset="all"', 'id="analysis-details"', 'id="rows-bot"',
                 'id="rows-model"', 'id="chart-hour"'):
        assert gone not in entry, gone

    assert "let dayMetric = 'tokens'" in js
    assert 'id="usage-chart-mode"' in entry and 'id="cost-chart-mode"' in entry
    assert 'id="usage-chart-footer"' in entry and 'id="cost-chart-footer"' in entry
    assert 'id="chart-cost"' in entry
    dash_tpl = entry.split('<template id="tpl-dashboard">', 1)[1].split("</template>", 1)[0]
    assert dash_tpl.index('id="chart-day"') < dash_tpl.index('id="usage-chart-footer"')
    assert dash_tpl.index('id="chart-cost"') < dash_tpl.index('id="cost-chart-footer"')
    assert all(dash_tpl.count(f'data-usage-view="{view}"') == 1 for view in ("usage", "cost", "trace"))
    assert "dc-col" in js and "dc-bar" in js and "dc-seg-series" in js
    assert ".day-chart" in css and ".dc-bar" in css and ".chart-legend" in css and ".chart-footer" in css

    assert 'id="filter-model"' in dash_tpl and 'id="filter-status"' in dash_tpl
    assert "q.set('offset', offset)" in js
    assert "const offset = reset ? 0 : (offsetOverride ?? traceState.rows.length)" in js
    assert "q.set('limit', reset ? FIRST_PAGE : MORE_PAGE)" in js
    assert "#trace-more').onclick" in js and "loadTraces(false)" in js


def _block(css: str, selector: str) -> str:
    match = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert match, selector
    return match.group(1)


def re_block(css: str, selector: str, *needles: str) -> bool:
    return all(n in _block(css, selector) for n in needles)


_TRACE_SETUP = r"""
const TURN = {
  kind: 'dm', turn_index: 1, title: 'Phiên A', bot_id: 'coder',
  model: 'mid-model', requests: 2, rounds: 1, tool_calls: 1,
  prompt_tokens: 100, cached_tokens: 10, completion_tokens: 40,
  total_tokens: 140, cost_usd: 0.01, latency_ms: 900,
  started_at: '2026-09-14T10:05:00Z', ended_at: '2026-09-14T10:05:06Z',
  status: 'completed',
  bot_breakdown: [{ bot_id: 'coder', requests: 2, total_tokens: 140 }],
  messages: [
    { role: 'user', content: 'Xin chào', ts: '2026-09-14T10:05:00Z', meta: {} },
    { role: 'assistant', content: '**Chào** bạn', ts: '2026-09-14T10:05:01Z',
      meta: { bot_id: 'coder', model: 'mid-model' },
      tool_calls: [{ id: 'call-1', skill: 'bash', name: 'bash',
                     arguments: { cmd: 'ls' } }] },
    { role: 'tool', tool_call_id: 'call-1', content: 'file.txt',
      ts: '2026-09-14T10:05:02Z', meta: {} },
  ],
};
globalThis.TURN = TURN;
team = [{ id: 'coder', name: 'Coder', role: 'dev' }];
window.formatMarkdown = s => '<md>' + s + '</md>';
"""


def test_trace_detail_renderer_renders_turn_content(node: str) -> None:
    """The retained detail renderer preserves markdown and numbered tool
    steps without owning a route, list, or API request."""
    detail = _eval_trace(node, "return ThycaTraceDetail.render(TURN);", _TRACE_SETUP)
    assert "tl-detail-line" in detail and "Lượt #1" in detail
    assert "Coder" in detail
    assert "tl-body markdown-body" in detail
    assert "<md>**Chào** bạn</md>" in detail
    assert "tl-step-num" in detail and ">01</span>" in detail
    assert ">Input</p>" in detail and ">Output</p>" in detail
    assert "file.txt" in detail


def test_trace_page_structure() -> None:
    """Static contract: the SPA entry mounts the detail renderer, both
    deep-link forms parse, and its typography mirrors the chat bubbles
    it replays."""
    js = TRACE_JS.read_text(encoding="utf-8")
    entry = (UI / "chat" / "index.html").read_text(encoding="utf-8")
    chat = CHAT_CSS.read_text(encoding="utf-8")

    assert 'src="../trace/js/trace.js"' in entry
    assert '<script type="module" src="../share/markdown.js">' in entry

    assert "window.ThycaTraceDetail" in js and "render(detail)" in js
    assert "ThycaRouter.register" not in js and "getJson(" not in js
    assert "window.formatMarkdown(text)" in js
    assert "contentHtml(m.content)" in js
    assert "tl-body markdown-body" in js
    dashboard_css = DASH_CSS.read_text(encoding="utf-8")

    for replayed, spoken, needles in (
        (".tl-user", ".message-user", ("border-radius:18px 18px 5px 18px", "background:var(--bubble)", "padding:11px 16px 8px")),
        (".tl-byline", ".message-byline", ("color:var(--name)", "font-weight:600")),
    ):
        assert re_block(dashboard_css, replayed, *needles), replayed
        assert re_block(chat, spoken, *needles), spoken
    for sheet, words in ((dashboard_css, ".tl-body"), (chat, ".live-copy")):
        assert "font-family" not in _block(sheet, words) and "color" not in _block(sheet, words), words
    assert "var(--mono)" in _block(dashboard_css, ".tl-code")
    assert "ui-monospace" in _block((UI / "share" / "base.css").read_text(encoding="utf-8"), ":root")


_MEM_SETUP = r"""
const STATS = {
  bot_id: null, total: 3, used: 2, unused: 1, searched: 1, untouched: 1,
  expiring: [], suggest_removal: [],
  leaves: [
    { chunk_id: 'a', conversation_id: 's1', heading: '## 09:30 — Trang một',
      snippet: '- Nội dung một', timeline_day: '2026-09-19',
      get_count: 1, search_count: 0, bots: ['coder'] },
    { chunk_id: 'b', conversation_id: 's2', heading: '## 10:00 — Trang hai',
      snippet: '- Nội dung hai', timeline_day: '2026-09-21',
      get_count: 4, search_count: 1, bots: ['coder'] },
    { chunk_id: 'c', conversation_id: 's3', heading: '## 11:00 — Trang ba',
      snippet: '- Nội dung ba', timeline_day: '2026-09-21',
      get_count: 0, search_count: 2, bots: ['researcher'] },
  ],
};
installFetch(url => ({ '/api/memory/stats': STATS, '/api/bots': { bots: [{ id: 'coder', name: 'Coder' }, { id: 'researcher', name: 'Researcher' }] } }[url] ?? {}));
"""

def test_memories_groups_leaves_by_day_and_filters(node: str) -> None:
    """The leaf list replaces the old view picker: payload order is kept
    inside day groups sorted newest-first, and the toolbar search filters
    across title/snippet/conversation instead of re-sorting."""
    out = _run(node, """
        await __controller.ready; await tick();
        const leavesHtml = $('#memory-leaves').innerHTML, count = $('#memory-count').textContent;
        $('#memory-search').value = 'hai';
        $('#memory-search').fire('input');
        return {
            stats: $('#memory-stats').innerHTML, count, countAfter: $('#memory-count').textContent,
            leavesHtml, filteredHtml: $('#memory-leaves').innerHTML,
        };
    """, via="memories", setup=_MEM_SETUP)

    assert "Tất cả" in out["stats"]
    assert out["count"] == "3 lá"

    html = out["leavesHtml"]
    assert html.count('class="mem-day"') == 2
    assert ' open>' not in html
    assert "mem-sid" not in html
    day21, day19 = html.index("21/9/2026"), html.index("19/9/2026")
    assert day21 < day19
    assert html.index("Trang hai") < html.index("Trang ba") < day19
    for title in ("Trang một", "Trang hai", "Trang ba"):
        assert title in html

    assert "Trang hai" in out["filteredHtml"]
    assert ' open>' in out["filteredHtml"]
    assert "Trang một" not in out["filteredHtml"]
    assert out["countAfter"] == "1/3 lá"


def test_team_panel_lists_bots_and_groups_on_every_page(node: str) -> None:
    """The one team panel holds the roster as bot cards and the shared
    conversations as group cards, whichever page is open. Card actions go
    through the router, which leads back into the chat page where needed."""
    out = _run(node, """
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }]));
        groups.push({ id: 'g1', title: 'Nhóm A', subtitle: '1 người bạn', bots: ['coder'] });
        renderTeam();
        $('#team-bot-list [data-action="select"]').click();
        $('#team-bot-list [data-action="group-open"]').click();
        return { page: ThycaRouter.page, panel: $('#team-bot-list').closest('dialog').id, cards: $$('#team-bot-list .bot-card').map(card => card.className), create: Boolean($('#team-shared-create')), asked: ThycaRouter.dispatched };
    """, via="dashboard")
    assert out == {
        "page": "dashboard", "panel": "team-dialog", "cards": ["bot-card", "bot-card group-card chat-only"], "create": True,
        "asked": [["selectBot", "coder"], ["loadConversation", "group:g1", "coder"]],
    }
