"""Node tests for the dashboard "Theo model" / "Theo bot" rows and the
stale-response guards — thyca/webui/ui/dashboard/js/dashboard.js.

The old Request view (request.js: one SVG bar chart, model search, sort
buttons, full-data share denominator) was not ported: the new Dashboard
renders by_model/by_bot straight from GET /api/traces/stats as simple rows
(sorted server data, escaped names, roster avatars) and guards every load
with a latest-request-wins sequence. These tests cover that replacement
contract on the open page (`_eval_dash` of test_dashboard_journal).
"""
from __future__ import annotations

import json
import shutil

import pytest
from test_dashboard_journal import _eval_dash


@pytest.fixture(scope="module")
def node() -> str:
    binary = shutil.which("node")
    if not binary:
        pytest.skip("node not installed")
    return binary


def test_model_series_sorted_stacked_and_folded_past_top_4(node: str) -> None:
    """Model grouping ranks named models by the active metric, stacks bars
    by model color, and folds models beyond the top 4 into 'Khác'."""
    models = [
        {"model": "m-small", "requests": 10, "total_tokens": 100, "cost_usd": 0.01, "latency_ms_p50": 300},
        {"model": "gpt-5.6-luna", "requests": 50, "total_tokens": 5000, "cost_usd": 0.05, "latency_ms_p50": 1200},
        {"model": "muse-spark", "requests": 80, "total_tokens": 300, "cost_usd": 0.02, "latency_ms_p50": 900},
        {"model": "m-three", "requests": 20, "total_tokens": 400, "cost_usd": 0.03},
        {"model": "m-four", "requests": 15, "total_tokens": 200, "cost_usd": 0.01},
        {"model": "m-five", "requests": 5, "total_tokens": 50, "cost_usd": 0.005},
    ]
    by_day = [{
        "day": "2026-09-20", "requests": 180, "total_tokens": 6050, "cost_usd": 0.125,
        "by_model": [{"model": m["model"], "requests": m["requests"], "total_tokens": m["total_tokens"], "cost_usd": m["cost_usd"]} for m in models],
    }]
    out = _eval_dash(
        node,
        f"rangeFrom = '2026-09-14'; rangeTo = '2026-09-20';\n"
        f"statsData = {{ totals: {{ total_tokens: 6050, requests: 180, cost_usd: 0.125 }}, by_model: {json.dumps(models)}, by_day: {json.dumps(by_day)} }};\n"
        "setUsageGroup('model');\n"
        "const tokLegend = $('#usage-chart-legend').innerHTML;\n"
        "const tokChart = $('#chart-day').innerHTML;\n"
        "setDayMetric('requests');\n"
        "const reqLegend = $('#usage-chart-legend').innerHTML;\n"
        "const reqChart = $('#chart-day').innerHTML;\n"
        "return { tokLegend, tokChart, reqLegend, reqChart };",
    )
    tok_labels = [
        chunk.split("</span>")[0]
        for chunk in out["tokLegend"].split('<span class="legend-label">')[1:]
    ]
    assert tok_labels == ["gpt-5.6-luna", "m-three", "muse-spark", "m-four", "Khác"]
    assert "5.000" in out["tokLegend"]
    assert "~1,2 giây" in out["tokLegend"]
    assert out["tokChart"].count("dc-seg-series") == 5
    req_labels = [
        chunk.split("</span>")[0]
        for chunk in out["reqLegend"].split('<span class="legend-label">')[1:]
    ]
    assert req_labels == ["muse-spark", "gpt-5.6-luna", "m-three", "m-four", "Khác"]
    assert out["reqChart"].count("dc-seg-series") == 5


def test_empty_zero_and_missing_models_are_honest(node: str) -> None:
    """An empty period shows the empty chart note; zero recorded cost renders
    honestly as $0 in the Cost legend."""
    out_empty = _eval_dash(
        node,
        "statsData = { by_model: [], by_day: [] };\n"
        "setUsageGroup('model');\n"
        "return $('#chart-day').innerHTML;",
    )
    assert "Chưa có lượt nào trong kỳ." in out_empty
    out = _eval_dash(
        node,
        'statsData = { totals: { total_tokens: 70, requests: 7, cost_usd: 0 },'
        ' by_model: [{model: "solo-model", requests: 7, total_tokens: 70, cost_usd: 0, latency_ms_p50: 40}],'
        ' by_day: [{day: "2026-09-20", requests: 7, total_tokens: 70, cost_usd: 0}] };\n'
        "setUsageGroup('model'); renderCostChart();\n"
        "return { usage: $('#usage-chart-legend').innerHTML,"
        " cost: $('#cost-chart-legend').innerHTML };",
    )
    assert "solo-model" in out["usage"] and "~40 ms" in out["usage"]
    assert "$0" in out["cost"] and "$0.0000" not in out["cost"]


def test_long_and_hostile_names_stay_text(node: str) -> None:
    """A hostile model id stays text everywhere it renders (legend label,
    title tooltip and bar tooltip), never parsed into markup."""
    out = _eval_dash(
        node,
        "rangeFrom = '2026-09-14'; rangeTo = '2026-09-20';\n"
        "const model = '<img src=x onerror=alert(1)>';\n"
        "statsData = { totals: { total_tokens: 30, requests: 3 },"
        " by_model: [{ model, requests: 3, total_tokens: 30 }],"
        " by_day: [{ day: '2026-09-20', requests: 3, total_tokens: 30, by_model: [{ model, requests: 3, total_tokens: 30 }] }] };\n"
        "setUsageGroup('model');\n"
        "return { images: $$('#usage-chart-legend img, #chart-day img').length,"
        " label: $('#usage-chart-legend .legend-label').textContent,"
        " tip: $('#usage-chart-legend .legend-item').title,"
        " bars: $$('#chart-day .dc-col').map(col => col.title).filter(title => title.includes('30 token')),"
        " html: $('#usage-chart-legend .legend-label').innerHTML };",
    )
    hostile = "<img src=x onerror=alert(1)>"
    assert out["images"] == 0
    assert out["label"] == hostile
    assert out["html"] == "&lt;img src=x onerror=alert(1)&gt;"
    assert out["tip"].startswith(hostile)
    assert len(out["bars"]) == 1 and f"{hostile} 30" in out["bars"][0]


def test_period_change_never_keeps_a_stale_response(node: str) -> None:
    """Range apply issues a NEW stats request; a late response from the
    previous range is dropped by the statsSeq guard and never repaints."""
    outcome = _eval_dash(
        node,
        """
          const pending = [];
          answer = (url) => new Promise((resolve) => {
            pending.push({ url, resolve });
          });
          setUsageGroup('model');
          rangeFrom = '2026-09-01'; rangeTo = '2026-09-30';
          const first = loadStats();
          rangeFrom = '2026-09-20'; rangeTo = '2026-09-26';
          const second = loadStats();
          pending[1].resolve({ totals: { requests: 5, total_tokens: 50 }, by_model: [
            { model: 'fresh-7d', requests: 5, total_tokens: 50 }] });
          await second;
          const afterFast = $('#usage-chart-legend').innerHTML;
          pending[0].resolve({ totals: { requests: 900, total_tokens: 9000 }, by_model: [
            { model: 'stale-30d', requests: 900, total_tokens: 9000 }] });
          await tick(5);
          return { afterFast,
            final: $('#usage-chart-legend').innerHTML,
            stats: statsData.totals.requests,
            statUrls: asked.filter((u) => u.includes('stats')) };
        """,
    )
    assert "fresh-7d" in outcome["afterFast"]
    assert "stale-30d" not in outcome["final"]
    assert outcome["stats"] == 5
    assert outcome["statUrls"][-2:] == [
        "/api/traces/stats?from=2026-09-01&to=2026-09-30",
        "/api/traces/stats?from=2026-09-20&to=2026-09-26",
    ]


def test_changed_scope_failure_keeps_stats_unknown_and_retryable(node: str) -> None:
    outcome = _eval_dash(
        node,
        r"""
          const previous = {
            totals: { requests: 7, tool_calls: 2, prompt_tokens: 70, cached_tokens: 10,
              completion_tokens: 20, total_tokens: 90, cost_usd: 0.25,
              latency_ms_p50: 40, latency_ms_p90: 60 },
            by_day: [{ day: '2026-09-20', requests: 7, cost_usd: 0.25 }],
            by_hour: [{ hour: '09', requests: 7, cost_usd: 0.25 }],
            by_bot: [{ bot_id: 'coder', requests: 7, tool_calls: 2, total_tokens: 90,
              cost_usd: 0.25, last_started_at: '2026-09-20T09:00:00Z' }],
            by_model: [{ model: 'old-model', requests: 7, total_tokens: 90,
              cost_usd: 0.25, latency_ms_p50: 40 }],
            models: ['old-model'], by_status: [{ status: 'completed' }],
          };
          rangeFrom = '2026-09-20'; rangeTo = '2026-09-20';
          statsKey = statsRequestKey(); statsData = previous; statsLoaded = true;
          renderStats(previous);
          listFilters.model = 'old-model'; listFilters.status = 'completed';
          rangeFrom = '2026-10-20'; rangeTo = '2026-10-20';
          answer = async () => { throw new Error('scope unavailable'); };
          await loadStats();
          dayMetric = 'tokens'; renderDayChart();
          return {
            totals: [
              $('#usage-chart-total').textContent,
              $('#cost-chart-total').textContent,
            ],
            usageLegend: $('#usage-chart-legend').innerHTML,
            costLegend: $('#cost-chart-legend').innerHTML,
            coverageHidden: $('#cost-coverage').hidden,
            coverageText: $('#cost-coverage').textContent,
            status: $('#stats-status-text').textContent,
            statusHidden: $('#page-status').hidden,
            retryHidden: $('#stats-retry').hidden,
            day: $('#chart-day').innerHTML,
            cost: $('#chart-cost').innerHTML,
            modelValue: $('#filter-model').value,
            modelOptions: $('#filter-model').options.map(option => option.value),
            statusValue: $('#filter-status').value,
            statsData: statsData,
          };
        """,
    )
    assert outcome["totals"] == ["—", "—"]
    assert 'id="usage-input-total">—</strong>' in outcome["usageLegend"]
    assert outcome["costLegend"] == ""
    assert outcome["coverageHidden"] is True and outcome["coverageText"] == ""
    assert outcome["statusHidden"] is False and "scope unavailable" in outcome["status"]
    assert outcome["retryHidden"] is False
    assert outcome["day"] == "" and outcome["cost"] == ""
    assert outcome["modelValue"] == "old-model" and "old-model" in outcome["modelOptions"]
    assert outcome["statusValue"] == "completed"
    assert outcome["statsData"] is None


def test_stats_and_trace_responses_have_independent_guards(node: str) -> None:
    """loadStats and loadTraces keep separate sequences: a stale LIST answer
    is dropped without disturbing a just-rendered stats card."""
    outcome = _eval_dash(
        node,
        """
          const pending = [];
          answer = (url) => new Promise((resolve) => {
            pending.push({ url, resolve });
          });
          loadStats(true);
          loadTraces(true, true);
          loadTraces(true, true);
          pending[0].resolve({ totals: { requests: 9 }, by_model: [] });
          pending[2].resolve({ traces: [{ kind: 'dm', bot_id: 's2', turn_index: 0 }],
                               total: 1 });
          await tick(5);
          pending[1].resolve({ traces: [{ kind: 'dm', bot_id: 'old', turn_index: 0 }],
                               total: 99 });
          await tick(5);
          return { rows: traceState.rows.map((t) => t.bot_id),
            total: traceState.total, stats: statsData.totals.requests,
            html: $('#trace-conversations').innerHTML };
        """,
    )
    assert outcome["rows"] == ["s2"]
    assert outcome["total"] == 1
    assert outcome["stats"] == 9
    assert "old" not in outcome["html"]


def _bot_legend_eval(node: str, by_bot: list, team: list) -> dict:
    return _eval_dash(
        node,
        f"statsData = {{ by_bot: {json.dumps(by_bot)}, totals: {{ requests: 10, total_tokens: 100 }} }};\n"
        "setUsageGroup('bot');\n"
        "return { html: $('#usage-chart-legend').innerHTML,"
        " rows: $$('#usage-chart-legend .legend-item').map(item => ({ label: $('.legend-label', item).textContent,"
        "  opens: item.dataset.botId ?? null, barColor: $('.legend-bar i', item).style.background, barWidth: $('.legend-bar i', item).style.width, swatch: $('.legend-swatch', item) !== null, own: getBot(item.dataset.botId)?.color ?? null })) };",
        setup=f"team = {json.dumps(team)};",
    )


def test_request_bots_sort_color_and_unknown(node: str) -> None:
    """Bot legend ranks by active metric desc, renders roster bots as
    clickable scope buttons in their planet color, and labels unattributed
    turns 'Chưa gắn bot' with the neutral fallback color."""
    by_bot = [
        {"bot_id": "designer", "requests": 2, "tool_calls": 1,
         "total_tokens": 20, "cost_usd": 0.001,
         "last_started_at": "2026-09-19T09:00:00Z"},
        {"bot_id": "coder", "requests": 7, "tool_calls": 3,
         "total_tokens": 70, "cost_usd": 0.007,
         "last_started_at": "2026-09-20T09:00:00Z"},
        {"bot_id": "unknown", "requests": 1, "tool_calls": 0,
         "total_tokens": 10, "cost_usd": None,
         "last_started_at": "2026-09-18T09:00:00Z"},
    ]
    legend = _bot_legend_eval(node, by_bot, [{"id": "coder", "name": "Coder"}, {"id": "designer", "name": "Designer"}])
    coder, designer, unknown = legend["rows"]
    assert (coder["label"], designer["label"], unknown["label"]) == ("Coder", "Designer", "Chưa gắn bot")
    assert coder["opens"] == "coder" and designer["opens"] == "designer" and unknown["opens"] is None
    assert coder["swatch"] is False and designer["swatch"] is False and unknown["swatch"] is False
    assert coder["barColor"] == coder["own"] == "#4a9874"
    assert designer["barColor"] == designer["own"] and designer["own"] != coder["own"]
    assert unknown["barColor"] == "#a08f68"
    assert (coder["barWidth"], designer["barWidth"], unknown["barWidth"]) == ("70.0%", "20.0%", "10.0%")
    assert "70%" in legend["html"] and "20%" in legend["html"] and "10%" in legend["html"]


def test_request_unknown_id_in_roster_renders_as_real_bot(node: str) -> None:
    """If /api/bots really contains id 'unknown', botDisplayName resolves to
    its card name instead of 'Chưa gắn bot'."""
    by_bot = [{"bot_id": "unknown", "requests": 1, "tool_calls": 0,
               "total_tokens": 10, "cost_usd": None,
               "last_started_at": "2026-09-18T09:00:00Z"}]
    legend = _bot_legend_eval(node, by_bot, [{"id": "unknown", "name": "Nemo"}])
    assert "Nemo" in legend["html"]
    assert "Chưa gắn bot" not in legend["html"]


def test_bot_legend_tooltip_and_shares(node: str) -> None:
    """Usage bot legend carries concise values + percentages inline and full
    turn/request counts in the hover tooltip."""
    by_bot = [
        {"bot_id": "coder", "turns": 4, "requests": 8, "tool_calls": 2,
         "total_tokens": 80, "cost_usd": 0.004,
         "last_started_at": "2026-09-20T09:00:00Z"},
        {"bot_id": "designer", "requests": 2, "tool_calls": 0,
         "total_tokens": 20, "cost_usd": 0.001,
         "last_started_at": "2026-09-19T09:00:00Z"},
    ]
    legend = _bot_legend_eval(node, by_bot, [])["html"]
    assert "4 lượt · 8 lần gọi" in legend
    assert "2 lần gọi" in legend
    assert "$0.0040" not in legend
    assert "80%" in legend and "20%" in legend


def test_model_series_folds_unknown_without_leaking_raw_id(node: str) -> None:
    """When named models coexist with 'unknown', 'unknown' folds into 'Khác'
    so stacked heights match totals while raw 'unknown' never renders."""
    by_model = [
        {"model": "unknown", "requests": 3, "total_tokens": 30,
         "cost_usd": 0.03, "latency_ms_p50": 50},
        {"model": "known-model", "requests": 7, "total_tokens": 70,
         "cost_usd": 0.07, "latency_ms_p50": 60},
    ]
    out = _eval_dash(
        node,
        f"statsData = {{ by_model: {json.dumps(by_model)},"
        "  totals: { total_tokens: 100, cost_usd: 0.10 } };\n"
        "setUsageGroup('model');\n"
        "renderCostChart();\n"
        "return {"
        " usage: $('#usage-chart-legend').innerHTML,"
        " cost: $('#cost-chart-legend').innerHTML,"
        " kept: statsData.by_model.length }",
    )
    for key in ("usage", "cost"):
        assert "known-model" in out[key]
        assert "Khác" in out[key]
        assert "unknown" not in out[key]
        assert "70%" in out[key] and "30%" in out[key]
    assert out["kept"] == 2


def test_only_unknown_model_labels_honestly(node: str) -> None:
    """An unknown-only period labels the legend 'Không rõ model' (never raw
    'unknown'), while bot grouping keeps 'Chưa gắn bot'."""
    out = _eval_dash(
        node,
        "statsData = { by_model: [{ model: 'unknown', requests: 1,"
        " total_tokens: 10, cost_usd: 0.01 }],"
        " by_bot: [{ bot_id: 'unknown', requests: 1, total_tokens: 10,"
        " cost_usd: 0.01 }],"
        " totals: { total_tokens: 10, cost_usd: 0.01 } };\n"
        "setUsageGroup('model');\n"
        "const usageModel = $('#usage-chart-legend').innerHTML;\n"
        "renderCostChart();\n"
        "const costModel = $('#cost-chart-legend').innerHTML;\n"
        "setUsageGroup('bot');\n"
        "const bots = $('#usage-chart-legend').innerHTML;\n"
        "return { usageModel, costModel, bots }",
    )
    assert "Không rõ model" in out["usageModel"] and "unknown" not in out["usageModel"]
    assert "Không rõ model" in out["costModel"] and "unknown" not in out["costModel"]
    assert "Chưa gắn bot" in out["bots"]


def test_genuinely_empty_charts_keep_no_data_notes(node: str) -> None:
    """A period with no buckets shows the empty note in both charts and
    leaves series legends clean."""
    out = _eval_dash(
        node,
        "statsData = { by_model: [], by_day: [], by_hour: [],"
        " totals: { total_tokens: 0, cost_usd: null } };\n"
        "setUsageGroup('model');\n"
        "renderCostChart();\n"
        "return {"
        " usage: $('#chart-day').innerHTML,"
        " cost: $('#chart-cost').innerHTML,"
        " usageLegend: $('#usage-chart-legend').innerHTML,"
        " costLegend: $('#cost-chart-legend').innerHTML }",
    )
    assert "Chưa có lượt nào trong kỳ." in out["usage"]
    assert "Chưa có lượt nào trong kỳ." in out["cost"]
    assert out["usageLegend"] == "" and out["costLegend"] == ""
