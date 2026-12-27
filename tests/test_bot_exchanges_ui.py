"""Bot<->bot exchange UI: groups hide A2A rows + DM group entries + thread modal.

Render layer only (node harness): the exchanges/thread endpoints are
covered by tests/test_bot_exchanges.py. Click dispatch cannot run here
(the harness stubs addEventListener); the entry buttons carry the
partner hook the app click path reads, and the modal is exercised by
calling openExchangeModal directly.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

_TUI_TAIL = """return {
  fmtTime,
  renderTranscript, renderExchangeGroups, openExchangeModal,
  normalizeBot, getBot, bots, groups,
  setConversation: v => { currentConversation = v; },
};"""

_SCRIPT = r"""
import { installDom, loadScripts, CHAT_CHAIN } from './tests/webui_dom.mjs';
const doc = installDom();
const ui = loadScripts(CHAT_CHAIN, TAIL);
const result = {};

ui.bots.push(ui.normalizeBot({ id: 'thyca', name: 'Thyca', role: 'bạn', agent_status: { state: 'idle' } }, 0));
ui.bots.push(ui.normalizeBot({ id: 'helper', name: 'Helper', role: 'giúp việc', agent_status: { state: 'idle' } }, 0));

// Room (group): A2A bus/result rows never render inline — no exchange
// entry and no plain exchange bubble; only the ordinary reply shows.
const bus1 = { role: 'assistant', content: 'làm giúp mình',
  meta: { bot_id: 'thyca', kind: 'message', bus_event: true, trace_id: 't1', span_id: 'sp1', recipient: 'helper' } };
const res1 = { role: 'assistant', content: 'xong',
  meta: { bot_id: 'helper', kind: 'result', trace_id: 't1', parent_span_id: 'sp1', span_id: 'sp2' } };
const bus2 = { role: 'assistant', content: 'old way',
  meta: { bot_id: 'helper', kind: 'message', bus_event: true, trace_id: 't2', span_id: 'sp3' } };
const res2 = { role: 'assistant', content: 'ok',
  meta: { bot_id: 'thyca', kind: 'result', trace_id: 't2', parent_span_id: 'sp3', span_id: 'sp4' } };
const lone = { role: 'assistant', content: 'chờ đã',
  meta: { bot_id: 'thyca', kind: 'message', bus_event: true, trace_id: 't3', span_id: 'sp5', recipient: 'ghost' } };
doc.querySelector('#message-list').innerHTML = ui.renderTranscript({ messages: [
  { role: 'user', content: 'bắt đầu' }, bus1, res1, bus2, res2,
  { role: 'assistant', content: 'việc thường', meta: { bot_id: 'thyca' } },
  lone,
] });
const folds = [...doc.querySelectorAll('#message-list .peer-exchange')];
result.room = {
  folds: folds.length,
  bubbles: doc.querySelectorAll('#message-list .message-assistant').length,
};

// DM: group entries render per partner with the hook the modal opener reads.
globalThis.fetch = async (url, opts = {}) => {
  if (String(url).endsWith('/api/bots/thyca/exchanges')) {
    return { ok: true, json: async () => ({ exchanges: [
      { partner: 'helper', count: 4, last_ts: '2026-10-26T10:03:00Z' },
    ] }) };
  }
  throw new Error('unexpected fetch ' + url);
};
ui.setConversation('dm-thyca');
doc.querySelector('#message-list').innerHTML = ui.renderTranscript({
  kind: 'dm', bot_id: 'thyca', messages: [
    { role: 'user', content: 'trước', ts: '2026-10-26T09:00:00Z' },
    { role: 'assistant', content: 'sau', ts: '2026-10-26T11:00:00Z', meta: { bot_id: 'thyca' } },
  ] });
await ui.renderExchangeGroups({ kind: 'dm', bot_id: 'thyca' });
const groups = [...doc.querySelectorAll('#message-list [data-exchange-partner]')];
result.dm = {
  groups: groups.map(g => [g.getAttribute('data-exchange-partner'), g.getAttribute('aria-label')]),
  owners: groups.map(g => g.getAttribute('data-exchange-owner')),
  paint: groups.map(g => g.getAttribute('style') || ''),
  times: groups.map(g => [g.querySelector('time')?.textContent ?? null,
                          g.querySelector('time')?.getAttribute('datetime') ?? null]),
  expectedTime: ui.fmtTime('2026-10-26T10:03:00Z'),
  // The entry slots in at the partner's last exchange time (10:03),
  // between the 09:00 and 11:00 messages -- not forced to the end.
  order: [...doc.querySelector('#message-list').children].map(
    el => el.getAttribute('data-exchange-partner') || el.textContent.trim().slice(0, 12)),
};

await Promise.all([
  ui.renderExchangeGroups({ kind: 'dm', bot_id: 'thyca' }),
  ui.renderExchangeGroups({ kind: 'dm', bot_id: 'thyca' }),
]);
result.dmConcurrentCount = doc.querySelectorAll('#message-list [data-exchange-partner]').length;

// A partner whose latest exchange is newer than every message still
// lands at the very end, like a normal newest message.
globalThis.fetch = async (url, opts = {}) => {
  if (String(url).endsWith('/api/bots/thyca/exchanges')) {
    return { ok: true, json: async () => ({ exchanges: [
      { partner: 'helper', count: 5, last_ts: '2026-10-26T12:00:00Z' },
    ] }) };
  }
  throw new Error('unexpected fetch ' + url);
};
doc.querySelector('#message-list').innerHTML = ui.renderTranscript({
  kind: 'dm', bot_id: 'thyca', messages: [
    { role: 'user', content: 'trước', ts: '2026-10-26T09:00:00Z' },
    { role: 'assistant', content: 'sau', ts: '2026-10-26T11:00:00Z', meta: { bot_id: 'thyca' } },
  ] });
await ui.renderExchangeGroups({ kind: 'dm', bot_id: 'thyca' });
result.dmNewest = {
  order: [...doc.querySelector('#message-list').children].map(
    el => el.getAttribute('data-exchange-partner') || el.textContent.trim().slice(0, 12)),
};

// Several partners after the last message stand like the messages: oldest first.
globalThis.fetch = async (url) => {
  if (String(url).endsWith('/api/bots/thyca/exchanges')) {
    return { ok: true, json: async () => ({ exchanges: [
      { partner: 'helper', count: 5, last_ts: '2026-10-26T12:30:00Z' },
      { partner: 'coder', count: 2, last_ts: '2026-10-26T12:10:00Z' },
      { partner: 'scrum', count: 2, last_ts: '2026-10-26T10:00:00Z' },
      { partner: 'tinker', count: 1, last_ts: '2026-10-26T09:30:00Z' },
    ] }) };
  }
  throw new Error('unexpected fetch ' + url);
};
await ui.renderExchangeGroups({ kind: 'dm', bot_id: 'thyca' });
result.dmSeveral = [...doc.querySelector('#message-list').children].map(
  el => el.getAttribute('data-exchange-partner') || 'message');

// Perspective switch: the helper's DM shows exactly the reciprocal entry
// (owner helper, partner thyca) with the partner palette; the self-partner
// row is defensively skipped and no stale entry survives the switch.
globalThis.fetch = async (url, opts = {}) => {
  if (String(url).endsWith('/api/bots/helper/exchanges')) {
    return { ok: true, json: async () => ({ exchanges: [
      { partner: 'thyca', count: 3, last_ts: '2026-10-26T10:05:00Z' },
      { partner: 'helper', count: 9, last_ts: '2026-10-26T10:06:00Z' },
    ] }) };
  }
  if (String(url).endsWith('/api/bots/thyca/exchanges')) {
    return { ok: true, json: async () => ({ exchanges: [
      { partner: 'helper', count: 4, last_ts: '2026-10-26T10:03:00Z' },
    ] }) };
  }
  throw new Error('unexpected fetch ' + url);
};
doc.querySelector('#message-list').innerHTML = ui.renderTranscript({
  kind: 'dm', bot_id: 'helper', messages: [
    { role: 'user', content: 'trước', ts: '2026-10-26T09:00:00Z' },
  ] });
ui.setConversation('dm-helper');
await ui.renderExchangeGroups({ kind: 'dm', bot_id: 'helper' });
const swap = [...doc.querySelectorAll('#message-list [data-exchange-partner]')];
result.dmSwap = {
  entries: swap.map(g => [g.getAttribute('data-exchange-owner'), g.getAttribute('data-exchange-partner')]),
  labels: swap.map(g => [g.getAttribute('aria-label'), g.querySelector('strong')?.textContent ?? null]),
  paint: swap.map(g => g.getAttribute('style') || ''),
};

// DM-origin rows stay hidden in the DM transcript: no inline collapse
// and no plain bubbles — the grouped entry + modal own the DM view.
doc.querySelector('#message-list').innerHTML = ui.renderTranscript({
  kind: 'dm', bot_id: 'thyca', messages: [
    { role: 'user', content: 'chào' }, bus1, res1,
    { role: 'assistant', content: 'việc thường', meta: { bot_id: 'thyca' } },
  ] });
await ui.renderExchangeGroups({ kind: 'dm', bot_id: 'thyca' });
result.dmHidden = {
  folds: doc.querySelectorAll('#message-list .peer-exchange').length,
  bubbles: doc.querySelectorAll('#message-list .message-assistant').length,
  groups: [...doc.querySelectorAll('#message-list [data-exchange-partner]')]
    .map(g => g.getAttribute('data-exchange-partner')),
};

// Modal: header A ⇄ B, bubbles per author side, closes cleanly.
globalThis.fetch = async (url, opts = {}) => {
  if (String(url).includes('/exchanges/')) {
    return { ok: true, json: async () => ({ messages: [
      { sender: 'thyca', partner: 'helper', author: 'thyca', kind: 'message', content: 'làm giúp', ts: '2026-10-26T10:00:00Z', trace_id: 't1', span_id: 'sp1' },
      { sender: 'thyca', partner: 'helper', author: 'helper', kind: 'result', content: 'xong', ts: '2026-10-26T10:01:00Z', trace_id: 't1', span_id: 'sp2' },
    ] }) };
  }
  throw new Error('unexpected fetch ' + url);
};
const dialog = doc.querySelector('#exchange-modal');
const modalBody = doc.querySelector('#exchange-modal-body');
if (dialog) { dialog.scrollHeight = 900; dialog.scrollTop = 0; }
if (modalBody) { modalBody.scrollHeight = 900; modalBody.scrollTop = 0; }
await ui.openExchangeModal('thyca', 'helper');
result.modal = {
  open: !!dialog?.open,
  title: dialog?.querySelector('#exchange-modal-title')?.textContent ?? null,
  dialogScrollTop: dialog?.scrollTop ?? null,
  bodyScrollTop: modalBody?.scrollTop ?? null,
  rows: [...(dialog?.querySelectorAll('.exchange-row') ?? [])].map(
    r => [r.className, r.querySelector('header span')?.textContent ?? null,
          r.querySelector('.exchange-bubble')?.textContent ?? null]),
};
dialog?.close();
result.modalClosed = !dialog?.open;

globalThis.fetch = async (url, opts = {}) => {
  if (String(url).includes('/exchanges/')) {
    return { ok: true, json: async () => ({ messages: [
      { sender: 'thyca', partner: 'helper', author: 'thyca', kind: 'message', content: 'tin 1', ts: '2026-10-26T10:00:00Z' },
      { sender: 'thyca', partner: 'helper', author: 'helper', kind: 'result', content: 'tin 2', ts: '2026-10-26T10:01:00Z' },
      { sender: 'thyca', partner: 'helper', author: 'thyca', kind: 'message', content: 'tin 3', ts: '2026-10-26T10:02:00Z' },
      { sender: 'thyca', partner: 'helper', author: 'helper', kind: 'result', content: 'tin 4', ts: '2026-10-26T10:03:00Z' },
      { sender: 'thyca', partner: 'helper', author: 'thyca', kind: 'message', content: 'tin 5', ts: '2026-10-26T10:04:00Z' },
    ] }) };
  }
  throw new Error('unexpected fetch ' + url);
};
await ui.openExchangeModal('thyca', 'helper');
result.modalCapped = {
  rows: [...(dialog?.querySelectorAll('.exchange-row .exchange-bubble') ?? [])].map(el => el.textContent.trim()),
  note: dialog?.querySelector('.exchange-hidden-note')?.textContent ?? null,
};
dialog?.close();
console.log(JSON.stringify(result));
"""


@pytest.fixture(scope="module")
def node() -> str:
    binary = shutil.which("node")
    if binary is None:
        pytest.skip("node not installed")
    return binary


@pytest.fixture(scope="module")
def exchange_ui(node: str) -> dict:
    script = _SCRIPT.replace("TAIL", json.dumps(_TUI_TAIL))
    result = subprocess.run(
        [node, "--input-type=module", "-e", script],
        check=True, capture_output=True, text=True, cwd=ROOT,
    )
    return json.loads(result.stdout)


def test_room_hides_a2a_exchange_rows(exchange_ui: dict) -> None:
    room = exchange_ui["room"]
    assert room["folds"] == 0
    assert room["bubbles"] == 1


def test_dm_renders_group_entry_with_partner_hook(exchange_ui: dict) -> None:
    assert exchange_ui["dm"]["groups"] == [
        ["helper", "4 tin nhắn với Helper"],
    ]
    assert exchange_ui["dm"]["owners"] == ["thyca"]
    assert exchange_ui["dm"]["paint"] == [""]
    assert exchange_ui["dmConcurrentCount"] == 1


def test_dm_exchange_perspective_switches_without_planet_tint(exchange_ui: dict) -> None:
    """Switching DM owner renders exactly the reciprocal entry using default
    theme colors (no inline planet tint), skips self-partner, and leaves no stale entry."""
    swap = exchange_ui["dmSwap"]
    assert swap["entries"] == [["helper", "thyca"]]
    assert swap["labels"] == [["3 tin nhắn với Thyca", "3 tin nhắn"]]
    assert swap["paint"] == [""]


def test_dm_group_entry_shows_last_exchange_time(exchange_ui: dict) -> None:
    assert exchange_ui["dm"]["times"] == [
        [exchange_ui["dm"]["expectedTime"], "2026-10-26T10:03:00Z"]
    ]


def test_dm_group_entry_sits_at_its_last_exchange_time(exchange_ui: dict) -> None:
    """The DM exchange entry behaves like a normal message: it sits at
    the partner's last_ts in the transcript and only reaches the end
    when the exchange is actually the newest activity."""
    order = exchange_ui["dm"]["order"]
    assert order[0].startswith("trước")
    assert order[1] == "helper"
    assert order[2].startswith("Thyca")
    newest = exchange_ui["dmNewest"]["order"]
    assert newest[-1] == "helper"


def test_dm_group_entries_stand_oldest_first_like_the_messages(exchange_ui: dict) -> None:
    assert exchange_ui["dmSeveral"] == ["message", "tinker", "scrum", "message", "coder", "helper"]


def test_dm_hides_exchange_rows_behind_group_entry(exchange_ui: dict) -> None:
    hidden = exchange_ui["dmHidden"]
    assert hidden["folds"] == 0
    assert hidden["bubbles"] == 1
    assert hidden["groups"] == ["helper"]


def test_modal_shows_both_sides_and_closes(exchange_ui: dict) -> None:
    modal = exchange_ui["modal"]
    assert modal["open"] is True
    assert "Thyca" in modal["title"] and "Helper" in modal["title"]
    assert [r[1] for r in modal["rows"]] == ["Thyca", "Helper"]
    assert [r[2] for r in modal["rows"]] == ["làm giúp", "xong"]
    assert any("is-owner" in r[0] for r in modal["rows"])
    assert any("is-partner" in r[0] for r in modal["rows"])
    assert modal["dialogScrollTop"] == 900
    assert modal["bodyScrollTop"] == 900
    assert exchange_ui["modalClosed"] is True


def test_modal_caps_ui_to_three_latest_a2a_messages(exchange_ui: dict) -> None:
    capped = exchange_ui["modalCapped"]
    assert capped["rows"] == ["tin 3", "tin 4", "tin 5"]
    assert capped["note"] is not None
    assert "3 tin gần nhất" in capped["note"]
    assert "ẩn 2 tin cũ hơn" in capped["note"]
