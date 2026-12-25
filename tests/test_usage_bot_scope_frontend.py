"""Focused Usage dashboard scope/view behavior tests."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from test_dashboard_journal import _eval_dash


@pytest.fixture(scope="module")
def node() -> str:
    binary = shutil.which("node")
    if not binary:
        pytest.skip("node not installed")
    return binary


def test_bot_selection_is_stable_and_preserves_content_view(node: str) -> None:
    out = _eval_dash(
        node,
        "__controller.selectBot('coder'); const first = { ...ctx.route };"
        "ctx.route.hash = '#s/0'; activeView = 'trace'; __controller.selectBot('coder'); const sameId = { ...ctx.route };"
        "__controller.loadConversation('group', 'coder');"
        "return { first, sameId, route: ctx.route, botScope, activeView };",
        "ctx.route.search = '?range=all&view=cost';"
    )
    assert out["first"]["search"] == "?bot=coder&range=all&view=cost"
    assert out["sameId"]["hash"] == ""
    assert out["route"]["page"] == "dashboard"
    assert out["route"]["search"] == "?bot=coder&range=all&view=trace"
    assert out["botScope"] == "coder" and out["activeView"] == "trace"


def test_content_view_is_excluded_from_authoritative_request_keys(node: str) -> None:
    out = _eval_dash(
        node,
        "readRoute({ page: 'dashboard', search: '?bot=coder&from=2026-09-01&to=2026-09-30&view=usage', hash: '' });"
        "const usage = [statsRequestKey(), listRequestKey()];"
        "readRoute({ page: 'dashboard', search: '?bot=coder&from=2026-09-01&to=2026-09-30&view=cost', hash: '' });"
        "const cost = [statsRequestKey(), listRequestKey()];"
        "return { usage, cost, activeView }",
    )
    assert out["usage"] == out["cost"]
    assert out["activeView"] == "cost"


def test_bot_group_controls_hide_when_scoped_and_unknown_is_informational(node: str) -> None:
    out = _eval_dash(
        node,
        "statsData = { totals: { total_tokens: 3, cost_usd: 0.3 }, by_bot: [{ bot_id: 'coder', total_tokens: 2, cost_usd: 0.1 },"
        "{ bot_id: 'unknown', total_tokens: 1, cost_usd: 0.2 }] };"
        "setUsageGroup('bot'); setCostGroup('bot');"
        "const overviewUsage = $('#usage-chart-legend').innerHTML;"
        "const overviewCost = $('#cost-chart-legend').innerHTML;"
        "botScope = 'coder'; updateViewShell(); renderDayChart(); renderCostChart();"
        "return { costToggleHidden: $('#cost-chart-mode').hidden,"
        " usageModeValues: $('#usage-chart-mode').options.map(o => o.value),"
        " usageGroup: effectiveUsageGroup(), costGroup: effectiveCostGroup(),"
        " overviewUsage, overviewCost }",
    )
    assert out["costToggleHidden"] is True
    assert out["usageModeValues"] == ["tokens:parts", "tokens:model", "requests:model"]
    assert out["usageGroup"] == "parts"
    assert out["costGroup"] == "model"
    assert 'data-action="select-bot" data-bot-id="unknown"' not in out["overviewCost"]
    assert 'data-action="select-bot" data-bot-id="unknown"' not in out["overviewUsage"]


def test_explicit_bot_contribution_and_full_turn_context_are_distinguished(node: str) -> None:
    turn = {"conversation_id": "s", "turn_index": 0, "bot_breakdown": [{"bot_id": "coder"}],
            "messages": [{"role": "user", "content": "full canonical turn"}]}
    out = _eval_dash(
        node,
        "botScope = 'coder'; const contribution = botContributionHtml({ bot_breakdown: [{ bot_id: 'coder',"
        " requests: 1, tool_calls: 1, prompt_tokens: 10, cached_tokens: 2, completion_tokens: 3,"
        " total_tokens: 13, cost_usd: 0.1, latency_ms: null }] });"
        f"detailData = {json.dumps(turn)};"
        "detailLoading = false; renderDetail();"
        "return { contribution, detail: $('#detail-body').innerHTML };",
        "team = [{ id: 'coder', name: 'Coder' }];",
    )
    assert "Đóng góp của Coder" in out["contribution"]
    assert "toàn bộ lượt" in out["detail"] and "Đóng góp của Coder" in out["detail"]
    assert "full canonical turn" in out["detail"]


def test_dashboard_structure_and_scope_lifecycle_guards() -> None:

    root = Path(__file__).resolve().parents[1]
    source = (root / "thyca/webui/ui/dashboard/js/dashboard.js").read_text(encoding="utf-8")
    css = (root / "thyca/webui/ui/dashboard/dashboardcss/dashboard.css").read_text(encoding="utf-8")
    assert "usage-overview-scope" not in source
    assert "usage-overview-scope" not in css
    assert "ctx.navigate('dashboard', { search: pageQuery(view), hash: '' })" in source
    assert "actionLabel: (_id, name) => `Xem sử dụng của ${name}`," in source
    shell = (root / "thyca/webui/ui/share/app-shell.css").read_text(encoding="utf-8")
    page = (root / "thyca/webui/ui/chat/index.html").read_text(encoding="utf-8")
    assert ".page-scroll{height:100%;overflow:auto;" in shell
    assert ".page-inner{display:grid;grid-template-columns:minmax(0,1fr);" in shell
    assert '<div class="page-inner" id="usage-overview">' in page
    assert ".usage-view-panel{display:grid;grid-template-columns:minmax(0,1fr);" in css
    assert "repeat(7,minmax(0,1fr))" not in css


def test_scope_stays_in_url_requests_and_highlight_and_bar_click_clears_it(node: str) -> None:
    out = _eval_dash(
        node,
        "ThycaRouter.dispatch = (action, id) => { if (action === 'selectBot') __controller.selectBot(id); };\n"
        "const snap = () => ({ scopeChip: $('#usage-scope'), botScope, highlighted: ThycaRouter.highlighted,"
        " search: ctx.route.search, stats: asked.filter(url => url.includes('/stats')).at(-1) });\n"
        "const scoped = snap();\n"
        "__dock.hooks.onPick('coder'); await tick();\n"
        "const cleared = { ...snap(), totals: $('#trace-head-summary').textContent };\n"
        "__controller.selectBot('unknown-bot'); await tick();\n"
        "const unknown = { botScope, search: ctx.route.search, scopeChip: $('#usage-scope') };\n"
        "return { scoped, cleared, unknown };",
        "team = [{ id: 'coder', name: 'Coder', role: 'Lập trình' }];"
        "ctx.route.search = '?bot=coder&range=all&view=trace';"
        "answer = url => (url.includes('/stats') ? { totals: { conversations: 4, turns: 12 } } : { traces: [], total: 0 });",
    )
    assert out["scoped"] == {
        "scopeChip": None, "botScope": "coder", "highlighted": "coder",
        "search": "?bot=coder&range=all&view=trace",
        "stats": "/api/traces/stats?bot_id=coder",
    }
    assert out["cleared"] == {
        "scopeChip": None, "botScope": "", "highlighted": "",
        "search": "?range=all&view=trace",
        "stats": "/api/traces/stats?", "totals": "4 phiên · 12 lượt",
    }
    assert out["unknown"]["botScope"] == "unknown-bot"
    assert "bot=unknown-bot" in out["unknown"]["search"]
    assert out["unknown"]["scopeChip"] is None
