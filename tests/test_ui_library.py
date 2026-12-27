"""One small file for each interface part, and the chat cards built from them.

Rules L1 to L5 and the key card of ``.agents/decisions/2026-12-27-ui-library.md``.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
from test_team_frontend import _run

UI = Path(__file__).resolve().parents[1] / "thyca" / "webui" / "ui"
PARTS = UI / "share" / "ui"
INDEX = UI / "chat" / "index.html"

_KIT = r"""
Object.assign(globalThis, {
  posts: [],
  fail: null,
  start() {
    bots.length = 0;
    bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true, agent_status: { state: 'idle' } }, { id: 'coder', name: 'Coder', agent_status: { state: 'idle' } }]));
    currentConversation = 'dm:thyca'; selectedBot = 'thyca';
    installFetch((url, options) => {
      if (options.method === 'POST') {
        if (/turn\/stream$/.test(url)) return { body: streamOf([]) };
        posts.push([url, JSON.parse(options.body)]);
        if (fail) return { ok: false, status: 400, json: async () => ({ error: fail }) };
        return { ok: true };
      }
      return { conversations: [], groups: [], bots: [], messages: [], exchanges: [] };
    });
  },
  show(card) {
    $('#message-list').innerHTML = renderTranscript({ kind: 'dm', bot_id: 'thyca', messages: [{ role: 'assistant', content: '', ts: '2026-12-27T05:00:00Z', meta: { kind: 'card', bot_id: 'thyca', card } }] });
    return $('#message-list .user-card');
  },
  KEY: { type: 'key_box', request_id: 'r1', bot_id: 'thyca', key_id: 'usda', label: 'USDA <b>key</b>', reason: 'Tra dinh dưỡng', targets: ['mcp:usda'] },
  SHARE: { type: 'key_share_approval', request_id: 'r2', owner_bot_id: 'thyca', key_id: 'usda', grantee_bot_id: 'coder', targets: ['mcp:usda'], ttl_seconds: 3600, reason: '' },
  MCP: { type: 'mcp_approval', request_id: 'r3', proposer_bot_id: 'thyca', target_bot_id: 'coder', action: 'upsert', server_name: 'usda', command: 'npx', args: ['-y', 'usda-mcp'], env: { KEY: '{{key:usda}}' }, bundled_shares: [{ handle: '{{key:thyca/usda}}', targets: ['mcp:usda'], ttl_seconds: 7200 }], reason: '' },
  submit(form) { form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); return tick(10); },
  press(button) { button.click(); return tick(10); },
  shut: card => $$('input, select, button', card).filter(control => control.disabled).length,
});
start();
"""


def _app(body: str) -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return _run(node, body, via="app", setup=_KIT)


def _scripts() -> dict[str, str]:
    return {
        path.relative_to(UI).as_posix(): path.read_text(encoding="utf-8")
        for path in UI.rglob("*.js") if "vendor" not in path.parts
    }


def test_l1_l3_every_part_is_loaded_by_the_one_page() -> None:
    html = INDEX.read_text(encoding="utf-8")
    parts = sorted(path.name for path in PARTS.iterdir())
    assert {"field.css", "field.js", "secret-field.css", "secret-field.js", "status.css", "status.js",
            "fold.css", "duration.js", "form-request.js"} <= set(parts)
    for name in parts:
        tag = f'href="../share/ui/{name}"' if name.endswith(".css") else f'src="../share/ui/{name}"'
        assert html.count(tag) == 1, name
    for name in parts:
        if name.endswith(".css"):
            assert html.index(f'"../share/ui/{name}"') < html.index('"chatcss/chat.css"'), name


def test_l1_a_part_stays_small() -> None:
    for path in PARTS.iterdir():
        assert len(path.read_text(encoding="utf-8").splitlines()) <= 80, path.name


def test_l2_the_look_of_a_field_is_written_only_in_its_file() -> None:
    owners = {"\n.field input": set(), "\n.secret-field{": set(), "\n.fold>summary{": set()}
    for path in UI.rglob("*.css"):
        text = "\n" + path.read_text(encoding="utf-8")
        for selector, found in owners.items():
            if selector in text:
                found.add(path.name)
    assert owners == {
        "\n.field input": {"field.css"}, "\n.secret-field{": {"secret-field.css"}, "\n.fold>summary{": {"fold.css"}}


def test_l4_repeated_behaviour_is_written_once() -> None:
    scripts = _scripts()
    assert [name for name, text in scripts.items() if re.search(r"['\"`]Ẩn['\"`]", text)] == ["share/ui/secret-field.js"]
    assert [name for name, text in scripts.items() if "15 phút" in text] == ["share/ui/duration.js"]


def test_l5_each_card_has_its_own_file() -> None:
    cards = {path.name for path in (UI / "chat" / "js" / "cards").iterdir()}
    assert {"question.js", "error.js", "key.js", "key-share.js", "mcp.js"} <= cards
    assert "user-card" not in (UI / "chat" / "js" / "chat.js").read_text(encoding="utf-8")


def test_the_key_card_asks_for_the_key_and_still_says_what_it_is_for() -> None:
    out = _app(r"""
        const card = show(KEY), more = $('details', card), line = () => $('summary', more).textContent.replace(/\s+/g, ' ').trim();
        const first = { title: $('h3', card).textContent, bold: $$('b', card).length, open: more.open, line: line(),
            outside: $$('input, select', card).filter(el => !more.contains(el)).length,
            inside: $$('input, select', more).length, code: more.textContent.includes('{{key:usda}}'), head: $('header', card).textContent.includes('{{') };
        $('[data-key-targets]', card).value = 'mcp:usda, tool:web_fetch';
        $('[data-key-targets]', card).dispatchEvent(new Event('input', { bubbles: true }));
        $('[data-key-storage]', card).value = 'ram';
        $('[data-key-storage]', card).dispatchEvent(new Event('change', { bubbles: true }));
        $('[data-key-ttl]', card).value = '3600';
        $('[data-key-ttl]', card).dispatchEvent(new Event('change', { bubbles: true }));
        return { first, changed: line(), text: card.textContent };
    """)
    assert out["first"] == {
        "title": "USDA <b>key</b>", "bold": 0, "open": False,
        "line": "Tùy chọn Dùng cho mcp:usda · Lưu trong két · Không giới hạn",
        "outside": 1, "inside": 3, "code": True, "head": False,
    }
    assert out["changed"] == "Tùy chọn Dùng cho mcp:usda, tool:web_fetch · Chỉ giữ tạm · 1 giờ"
    for word in ("targets", "TTL", "secrets.db", "RAM"):
        assert word not in out["text"], word


def test_the_key_card_sends_what_it_shows_and_never_keeps_the_key() -> None:
    out = _app(r"""
        let card = show(KEY);
        const eye = $('.secret-field button', card), box = $('[data-key-value]', card), look = () => [box.type, eye.textContent, eye.getAttribute('aria-pressed')];
        const seen = [look()]; eye.click(); seen.push(look()); eye.click(); seen.push(look());
        await submit($('form', card));
        const empty = { posts: posts.length, status: $('[role=status]', card).textContent, hidden: $('[role=status]', card).hidden };
        box.value = 'SECRET'; $('[data-key-targets]', card).value = ' ';
        await submit($('form', card));
        const noTarget = { posts: posts.length, open: $('details', card).open, status: $('[role=status]', card).textContent };
        fail = 'két đang khóa'; box.value = 'SECRET'; eye.click(); $('[data-key-targets]', card).value = 'mcp:usda';
        await submit($('form', card));
        const failed = { status: $('[role=status]', card).textContent, shut: shut(card), value: box.value, type: box.type, eye: eye.textContent };
        fail = null; box.value = 'SECRET'; $('[data-key-ttl]', card).value = '3600';
        await submit($('form', card));
        const done = $('#message-list .user-card').textContent.replace(/\s+/g, ' ').trim();
        card = show({ ...KEY, request_id: 'r9' });
        await press($('[data-key-deny]', card));
        return { seen, empty, noTarget, failed, posts, done, denied: $('#message-list .user-card').textContent.trim(), kept: document.body.innerHTML.includes('SECRET') };
    """)
    assert out["seen"] == [["password", "Hiện", "false"], ["text", "Ẩn", "true"], ["password", "Hiện", "false"]]
    assert out["empty"]["posts"] == 0 and out["empty"]["hidden"] is False and out["empty"]["status"]
    assert out["noTarget"]["posts"] == 0 and out["noTarget"]["open"] is True and out["noTarget"]["status"]
    assert out["failed"] == {"status": "két đang khóa", "shut": 0, "value": "", "type": "password", "eye": "Hiện"}
    sent = {"request_id": "r1", "value": "SECRET", "targets": ["mcp:usda"], "storage": "vault"}
    assert out["posts"] == [
        ["/api/bots/thyca/keys/fulfill", {**sent, "ttl_mode": "persistent", "ttl_seconds": None}],
        ["/api/bots/thyca/keys/fulfill", {**sent, "ttl_mode": "fixed", "ttl_seconds": 3600}],
        ["/api/bots/thyca/keys/deny", {"request_id": "r9"}],
    ]
    assert "Đã lưu chìa khóa" in out["done"] and "Đã từ chối" in out["denied"]
    assert out["kept"] is False


def test_the_share_card_and_the_mcp_card_keep_their_scope_in_view_and_send_the_same() -> None:
    out = _app(r"""
        const word = el => el.textContent.replace(/\s+/g, ' ').trim();
        let card = show(SHARE);
        const share = { folds: $$('details', card).length, targets: $('[data-share-targets]', card).value, ttl: $('[data-share-ttl]', card).value };
        await submit($('form', card)); share.done = word($('#message-list .user-card'));
        card = show({ ...SHARE, request_id: 'r4' }); await press($('[data-share-deny]', card)); share.denied = word($('#message-list .user-card'));
        card = show(MCP);
        const mcp = { folds: $$('details', card).length, text: word(card), ttl: $('[data-mcp-ttl]', card).value };
        fail = 'không chạy được'; await submit($('form', card)); mcp.failed = [$('[role=status]', card).textContent, shut(card)];
        fail = null; await submit($('form', card)); mcp.done = word($('#message-list .user-card'));
        card = show({ ...MCP, request_id: 'r5', action: 'remove', bundled_shares: [] }); await press($('[data-mcp-deny]', card)); mcp.denied = word($('#message-list .user-card'));
        return { share, mcp, posts };
    """)
    assert out["share"]["folds"] == 0 and out["share"]["targets"] == "mcp:usda" and out["share"]["ttl"] == "3600"
    assert "Đã chia sẻ" in out["share"]["done"] and "Đã từ chối" in out["share"]["denied"]
    assert out["mcp"]["folds"] == 0 and out["mcp"]["ttl"] == "7200"
    assert "npx -y usda-mcp" in out["mcp"]["text"] and "KEY={{key:usda}}" in out["mcp"]["text"]
    assert out["mcp"]["failed"] == ["không chạy được", 0]
    assert "Đã phê duyệt" in out["mcp"]["done"] and "Đã từ chối" in out["mcp"]["denied"]
    assert out["posts"] == [
        ["/api/bots/thyca/keys/share/approve", {"request_id": "r2", "targets": ["mcp:usda"], "ttl_seconds": 3600}],
        ["/api/bots/thyca/keys/share/deny", {"request_id": "r4"}],
        ["/api/bots/thyca/mcp/approve", {"request_id": "r3", "ttl_seconds": 7200}],
        ["/api/bots/thyca/mcp/approve", {"request_id": "r3", "ttl_seconds": 7200}],
        ["/api/bots/thyca/mcp/deny", {"request_id": "r5"}],
    ]
