"""Trace detail rendering — thyca/webui/ui/trace/js/trace.js.

The old trace-data.js helpers (toolsFromDetail, toolBatchesFromDetail,
activityStepsFromDetail, groupToolCalls, tokenCost, selectedModelConfig)
were not ported: the new Trace page renders the execution journal straight
from ``detail.messages`` — one numbered ``.tl-step`` per tool call matched
to its result by tool_call_id, orphan results as their own step, conversation
cards via sessionGroups/sessionCardHtml, and no client-side pricing. These
tests cover that replacement contract through the private helpers of the
renderer (`_eval_trace` of test_trace_journal).
"""
from __future__ import annotations

import json
import shutil

import pytest
from test_dashboard_journal import _eval_dash
from test_trace_journal import _eval_trace


@pytest.fixture(scope="module")
def node() -> str:
    binary = shutil.which("node")
    if not binary:
        pytest.skip("node not installed")
    return binary


def test_skill_call_keeps_raw_name_and_skill(node: str) -> None:
    """A skill load keeps its skill id as the step title with the raw tool
    name demoted to the meta line; a plain call shows its own name."""
    call = {"id": "c1", "name": "read", "skill": "codereview",
            "arguments": {"path": "SKILL.md"}}
    res = {"role": "tool", "tool_call_id": "c1", "content": "out1",
           "meta": {"latency_ms": 120}}
    html = _eval_trace(
        node,
        f"return "
        f" stepHtml(1, {json.dumps(call)}, {json.dumps(res)})"
        f" + '|' + stepHtml(2, {{id: 'c2', name: 'read',"
        "   arguments: {path: 'notes.md'}},"
        f"  {{role: 'tool', tool_call_id: 'c2', content: 'out2',"
        "   meta: {latency_ms: 5}})",
    )
    skill_step, plain_step = html.split("|")
    assert '<p class="tl-step-title">codereview' in skill_step
    assert "tool read" in skill_step
    assert "120 ms" in skill_step
    assert "c1" in skill_step
    assert "&quot;path&quot;: &quot;SKILL.md&quot;" in skill_step
    assert "out1" in skill_step
    assert '<p class="tl-step-title">read' in plain_step
    assert "tool read" not in plain_step
    assert "5 ms" in plain_step


def test_tool_batches_preserve_parallel_assistant_calls(node: str) -> None:
    """Calls stay under the assistant round that issued them: two assistant
    messages render two step lists, first-seen order kept per list."""
    detail = {
        "messages": [
            {"role": "user", "content": "go"},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "c1", "name": "memory_recent"},
                {"id": "c2", "name": "bash"},
            ]},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "c3", "name": "read"},
            ]},
        ]
    }
    html = _eval_trace(node, f"return timelineHtml({json.dumps(detail)})")
    lists = html.split('<ol class="tl-steps">')[1:]
    assert len(lists) == 2
    first_titles = [
        p.split('<p class="tl-step-title">')[1].split("<")[0]
        for p in lists[0].split('<li class="tl-step')[1:]
    ]
    assert first_titles == ["memory_recent", "bash"]
    assert '<p class="tl-step-title">read' in lists[1]


def test_activity_steps_keep_real_message_order(node: str) -> None:
    """The journal order is the real message order: user bubble, an
    assistant item per response (content + its tool steps), the naming
    sidecar as a quiet meta line."""
    detail = {
        "messages": [
            {"role": "user", "content": "go"},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": "c1", "name": "bash"},
                {"id": "c2", "name": "bash"},
            ], "meta": {"latency_ms": 40}},
            {"role": "tool", "tool_call_id": "c1", "content": "a",
             "meta": {"latency_ms": 10}},
            {"role": "tool", "tool_call_id": "c2", "content": "b",
             "meta": {"latency_ms": 20}},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": "c3", "name": "bash"},
                {"id": "c4", "name": "bash"},
            ], "meta": {"latency_ms": 50}},
            {"role": "assistant", "content": "Đặt tên",
             "meta": {"kind": "naming"}},
            {"role": "assistant", "content": "done",
             "meta": {"latency_ms": 12}},
        ]
    }
    html = _eval_trace(node, f"return timelineHtml({json.dumps(detail)})")
    order = [
        html.index("tl-item-user"),
        html.index(">bash<"),
        html.index(">done<") if ">done<" in html else html.index("done"),
    ]
    assert order[0] < order[1] < order[2]
    assert html.count('class="tl-step-num"') == 4
    assert "01" in html and "04" in html
    assert "Đổi tên phiên" in html
    assert "tl-meta" in html


def test_string_arguments_render_raw_with_parse_flag(node: str) -> None:
    """Arguments arrive as recorded (dict, or the raw string when the model
    emitted unparseable JSON): the input block prints them verbatim and
    parse_error is flagged — nothing crashes on a string payload."""
    detail = {
        "messages": [
            {"role": "assistant", "content": None,
             "tool_calls": [{"id": "c1", "name": "bash",
                             "arguments": "{bad json",
                             "parse_error": "invalid json"}]},
        ]
    }
    html = _eval_trace(node, f"return timelineHtml({json.dumps(detail)})")
    assert "Lỗi cú pháp" in html
    assert "invalid json" in html
    assert "{bad json" in html
    assert "Parse error" in html


def test_step_input_shows_arguments_json(node: str) -> None:
    """The step's Input block is the recorded arguments as pretty JSON —
    the tool's real input is always inspectable."""
    call = {"id": "c1", "name": "memory_recent", "arguments": {"limit": 3}}
    html = _eval_trace(
        node,
        f"return stepHtml(1, {json.dumps(call)}, null)",
    )
    assert '<p class="tl-io-label">Input</p>' in html
    assert "&quot;limit&quot;: 3" in html


def test_missing_tool_name_falls_back_to_tool(node: str) -> None:
    html = _eval_trace(
        node,
        "return stepHtml(1, {id: 'c1'}, null)",
    )
    assert '<p class="tl-step-title">tool' in html


def test_step_output_distinguishes_missing_empty_zero_false(node: str) -> None:
    """Missing result = the placeholder; empty string = '(trống)'; a
    recorded 0/false renders verbatim — the falsy trap stays closed."""
    out = _eval_trace(
        node,
        "return ["
        " stepHtml(1, {id:'c1',name:'bash'}, null),"
        " stepHtml(2, {id:'c2',name:'bash'}, {role:'tool',tool_call_id:'c2',content:''}),"
        " stepHtml(3, {id:'c3',name:'bash'}, {role:'tool',tool_call_id:'c3',content:0}),"
        " stepHtml(4, {id:'c4',name:'bash'}, {role:'tool',tool_call_id:'c4',content:false})"
        "]",
    )
    missing, empty, zero, falsey = out
    assert "Chưa ghi nhận output." in missing
    assert "(trống)" in empty
    assert ">0</pre>" in zero
    assert ">false</pre>" in falsey


def test_recorded_tool_error_flag_marks_the_step(node: str) -> None:
    """meta.is_error on the result marks the step s-error with the 'Thực
    thi lỗi' flag and the error-tinted code surface."""
    call = {"id": "c1", "name": "bash"}
    res = {"role": "tool", "tool_call_id": "c1", "content": "boom",
           "meta": {"is_error": True, "latency_ms": 9}}
    html = _eval_trace(
        node,
        f"return stepHtml(1, {json.dumps(call)}, {json.dumps(res)})",
    )
    assert 'tl-step s-error' in html
    assert "Thực thi lỗi" in html
    assert "tl-code-err" in html
    assert "boom" in html
    assert "9 ms" in html


def test_missing_latency_absent_but_zero_stays_zero(node: str) -> None:
    """A result without latency_ms shows no duration (never a fake 0 ms —
    Number(null) === 0), while a recorded 0 prints '0 ms'."""
    out = _eval_trace(
        node,
        "return ["
        " stepHtml(1, {id:'c1',name:'bash'},"
        "  {role:'tool',tool_call_id:'c1',content:'ok',meta:{latency_ms:0}}),"
        " stepHtml(2, {id:'c2',name:'bash'},"
        "  {role:'tool',tool_call_id:'c2',content:'ok',meta:{}})]",
    )
    zero, missing = out
    assert "0 ms" in zero
    assert " ms" not in missing
    assert "c1" in zero and "c2" in missing


def test_orphan_tool_result_gets_its_own_step(node: str) -> None:
    """A tool result with no matching call renders as its own numbered
    step ('Kết quả tool' + call id) — never dropped silently."""
    detail = {
        "messages": [
            {"role": "assistant", "content": "hi"},
            {"role": "tool", "tool_call_id": "ghost", "content": "late out",
             "meta": {"latency_ms": 3, "is_error": True}},
        ]
    }
    html = _eval_trace(node, f"return timelineHtml({json.dumps(detail)})")
    assert "Kết quả tool" in html
    assert "Thực thi lỗi" in html
    assert "call ghost" in html
    assert "late out" in html


def test_flat_trace_rows_keep_order_and_chat_kind(node: str) -> None:
    """The list preserves API row order without conversation cards or group
    failure summaries, while retaining the private/group context label."""
    rows = [
        {"kind": "group", "group_id": "group-eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee", "turn_index": 2, "title": "Nhóm",
         "started_at": "2026-09-08T10:02:00", "status": "failed",
         "conversation_bots": ["a", "b"]},
        {"kind": "group", "group_id": "group-eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee", "turn_index": 0, "title": "Nhóm",
         "started_at": "2026-09-08T10:00:00", "status": "completed",
         "conversation_bots": ["a", "b"]},
        {"kind": "dm", "bot_id": "a", "turn_index": 0, "title": "DM",
         "started_at": "2026-09-07T09:00:00", "status": "completed"},
    ]
    html = _eval_dash(
        node,
        f"traceState.rows = {json.dumps(rows)}; traceState.total = 3;\n"
        "renderTraceTable(); return $('#trace-conversations').innerHTML",
    )
    assert html.count('<li><button') == 3
    assert html.index('data-turn="2"') < html.index('data-turn="0"') < html.index('data-conv="dm:a"')
    assert 'Chat nhóm' in html and 'Chat riêng' in html
    assert 'class="tl-conversation"' not in html and 'lượt lỗi' not in html


def test_trace_row_attribution_ignores_dm_and_conversation_members(node: str) -> None:
    """Only explicit breakdown or direct turn bot_id identifies a bot;
    DM owner and conversation participant lists do not attribute a turn."""
    out = _eval_dash(
        node,
        "return ["
        " turnBotIds({ conversation_kind: 'dm', conversation_dm: 'owner', conversation_bots: ['member'] }),"
        " turnBotIds({ bot_id: 'direct', conversation_bots: ['member'] }),"
        " turnBotIds({ bot_id: 'primary', bot_breakdown: [{ bot_id: 'own' }] })]",
    )
    assert out == [[], ['direct'], ['own']]


def test_first_user_and_final_assistant_render_in_order(node: str) -> None:
    """The first user message and the final assistant reply both land in
    the timeline, in order — the journal needs no separate IO block."""
    detail = {
        "messages": [
            {"role": "assistant", "content": "first assistant"},
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "  "},
            {"role": "assistant", "content": "final answer"},
        ]
    }
    html = _eval_trace(node, f"return timelineHtml({json.dumps(detail)})")
    assert "hello" in html and "first assistant" in html
    assert "final answer" in html
    assert html.index("hello") < html.index("final answer")
    assert html.count("tl-item-assistant") == 3


def test_empty_or_missing_messages(node: str) -> None:
    """A turn that recorded no messages renders the explicit empty note —
    never a blank page or a crash."""
    for expr in ("timelineHtml({})", "timelineHtml({messages: []})",
                 "timelineHtml({messages: null})"):
        html = _eval_trace(node, f"return {expr}")
        assert "Lượt này không ghi message nào" in html


def test_reasoning_folds_encrypted_and_text_parts(node: str) -> None:
    """reasoning + reasoning_details collapse into one 'Suy nghĩ' fold;
    encrypted parts keep a marker, text/summary parts join verbatim."""
    detail = {
        "messages": [
            {"role": "assistant", "content": "answer",
             "reasoning": "thought one",
             "reasoning_details": [
                 {"type": "reasoning.text", "text": "thought two"},
                 {"type": "reasoning.summary", "summary": "recap"},
                 {"type": "reasoning.encrypted"},
             ]},
        ]
    }
    html = _eval_trace(node, f"return timelineHtml({json.dumps(detail)})")
    assert '<details class="tl-reason"><summary>Suy nghĩ</summary>' in html
    assert "thought one" in html and "thought two" in html and "recap" in html
    assert "(đoạn suy nghĩ đã mã hoá)" in html
