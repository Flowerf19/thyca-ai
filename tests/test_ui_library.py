"""One small file for each interface part, and the chat cards built from them.

Rules L1 to L5 and the key card of ``.agents/decisions/2026-12-27-ui-library.md``.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import threading
from pathlib import Path

import pytest
from conftest import chromium_binary
from seeded_config import seeded_config
from test_provider_frontend import _config, _mock_fetch
from test_team_frontend import _run
from test_webui_setup_gate_source_e2e import _browser_e2e

from thyca.app.chat_app import ChatApp
from thyca.configs import load, save
from thyca.memories.facade import MemoryFacade
from thyca.serve.server import default_webui, make_server
from thyca.vault import VaultService

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "thyca" / "webui" / "ui"
CHECK = ROOT / "scripts" / "checks" / "check-ui-parts.sh"
PARTS = UI / "share" / "ui"
INDEX = UI / "chat" / "index.html"

_KIT = r"""
Object.assign(globalThis, {
  posts: [],
  fail: null,
  reply: {},
  held: null,
  start() {
    bots.length = 0;
    bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true, agent_status: { state: 'idle' } }, { id: 'coder', name: 'Coder', agent_status: { state: 'idle' } }]));
    currentConversation = 'dm:thyca'; selectedBot = 'thyca';
    installFetch((url, options) => {
      if (options.method === 'POST') {
        if (/turn\/stream$/.test(url)) return { body: streamOf([]) };
        posts.push([url, JSON.parse(options.body)]);
        if (fail) return { ok: false, status: 400, json: async () => ({ error: fail }) };
        return { ok: true, status: 200, json: async () => { await held; return reply; } };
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
            "fold.css", "duration.js", "form-request.js", "button.css", "note.css", "tag.css", "card.css", "notice.css"} <= set(parts)
    for name in parts:
        tag = f'href="../share/ui/{name}"' if name.endswith(".css") else f'src="../share/ui/{name}"'
        assert html.count(tag) == 1, name
    for name in parts:
        if name.endswith(".css"):
            assert html.index(f'"../share/ui/{name}"') < html.index('"chatcss/chat.css"'), name


def test_l1_a_part_stays_small() -> None:
    for path in PARTS.iterdir():
        assert len(path.read_text(encoding="utf-8").splitlines()) <= 80, path.name


LOOKS = {
    ".field input": "field.css", ".field select": "field.css", ".select-box": "field.css",
    ".secret-field": "secret-field.css", ".fold>summary": "fold.css",
    ".primary-action": "button.css", ".quiet-button": "button.css", ".icon-button": "button.css",
    ".status": "status.css", ".status-line": "status.css", ".page-status": "status.css",
    ".hint": "note.css", ".empty-note": "note.css", ".tag": "tag.css", ".paper-card": "card.css",
    ".notice": "notice.css",
}


def _style_rules() -> list[tuple[str, str, str]]:
    found = []
    for path in sorted(UI.rglob("*.css")):
        text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
        for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text):
            found += [(path.name, one.strip(), body) for one in re.split(r",(?![^(]*\))", selectors)]
    return found


@pytest.mark.parametrize(("selector", "home"), sorted(LOOKS.items()))
def test_l2_the_look_of_a_part_is_written_only_in_its_file(selector: str, home: str) -> None:
    assert {name for name, one, _ in _style_rules() if one == selector} == {home}


def test_l2_no_page_keeps_its_own_name_for_a_part() -> None:
    old = re.compile(r"\.(vault-(?:feedback|error|danger-btn)|(?:discovery|form|save)-status|field-hint|group-name-hint|card-option-note)\b")
    assert [(name, one) for name, one, _ in _style_rules() if old.search(one)] == []
    markup = {"chat/index.html": INDEX.read_text(encoding="utf-8"), **_scripts()}
    names = r"vault-feedback|vault-error|vault-danger-btn|discovery-status|form-status|save-status|field-hint|group-name-hint|card-option-note"
    used = re.compile(rf"""(?:class=|className\s*=\s*)["'`][^"'`]*\b(?:{names})\b""")
    assert [(name, hit) for name, text in markup.items() for hit in used.findall(text)] == []


def test_a_state_written_by_a_script_is_inside_the_class_attribute() -> None:
    outside = re.compile(r"""class="[^"]*"\$\{[^}]*['"`] ?(?:is|s|on)-[a-z]+['"`]""")
    assert [(name, hit) for name, text in _scripts().items() for hit in outside.findall(text)] == []


def test_every_select_has_the_same_arrow() -> None:
    markup = {"chat/index.html": INDEX.read_text(encoding="utf-8"), **_scripts()}
    bare = [
        (name, text[hit.start():hit.start() + 60])
        for name, text in markup.items() for hit in re.finditer(r"<select\b", text)
        if not re.search(r'<span class="select-box">\s*$', text[:hit.start()])
    ]
    assert bare == []
    selects = INDEX.read_text(encoding="utf-8")
    assert selects.count('<span class="select-box">') == selects.count("<select")
    arrows = re.findall(r'</select><svg class="icon" aria-hidden="true"><use href="#(i-[a-z]+)"/></svg></span>', selects)
    assert arrows == ["i-chevron"] * selects.count("<select")


def test_every_password_can_be_shown_and_hidden() -> None:
    html = INDEX.read_text(encoding="utf-8")
    for tag in re.finditer(r'<input [^>]*type="password"[^>]*>', html):
        assert html[:tag.start()].endswith('<div class="secret-field">'), tag.group()
        assert re.match(r'<button type="button"[^>]*aria-pressed="false"[^>]*>Hiện</button></div>', html[tag.end():]), tag.group()


VAULT_PASSWORDS = r"""
(async () => {
  const wait = async (ready, label) => {
    for (let i = 0; i < 400; i++) { if (ready()) return; await new Promise(r => setTimeout(r, 25)); }
    throw new Error('timeout ' + label);
  };
  const el = id => document.getElementById(id), ids = ['vault-cur-pass', 'vault-new-pass', 'vault-confirm-pass'];
  const types = () => ids.map(id => el(id).type);
  const change = async (values, said) => {
    ids.forEach((id, i) => { el(id).value = values[i]; });
    el('vault-new-pass').closest('.secret-field').querySelector('button').click();
    const open = types();
    el('vault-pass-submit').click();
    await wait(() => el('vault-pass-status').textContent.includes(said), said);
    return { open, types: types(), left: ids.map(id => el(id).value), tone: el('vault-pass-status').className, hidden: el('vault-pass-status').hidden };
  };
  let out;
  try {
    await wait(() => window.ThycaRouter?.setupState() === 'ready', 'ready');
    el('vault-open-btn').click();
    await wait(() => el('vault-dialog').open, 'dialog');
    const button = el('vault-new-pass').closest('.secret-field').querySelector('button');
    const first = types(); button.click();
    const shown = { types: types(), text: button.textContent, pressed: button.getAttribute('aria-pressed') };
    el('vault-dialog').close(); await wait(() => el('vault-new-pass').type === 'password', 'hidden on close');
    const closed = { types: types(), text: button.textContent };
    el('vault-open-btn').click(); await wait(() => el('vault-dialog').open, 'dialog again');
    out = {
      passed: true, first, shown, closed,
      differ: await change(['thyca', 'one', 'two'], 'không khớp'),
      wrong: await change(['nope', 'new secret', 'new secret'], 'chưa đúng'),
      done: await change(['thyca', 'new secret', 'new secret'], 'Đã đổi'),
    };
    el('vault-dialog').close();
    const key = '{"type":"key_box","request_id":"r1","bot_id":"thyca","key_id":"usda","label":"USDA","reason":"","targets":["mcp:usda","tool:web_fetch","mcp:discord"]}';
    document.querySelector('#message-list').innerHTML = renderTranscript({ kind: 'dm', bot_id: 'thyca', messages: [{ role: 'assistant', content: '', ts: '2026-12-27T05:00:00Z', meta: { kind: 'card', bot_id: 'thyca', card: JSON.parse(key) } }] });
    const title = document.querySelector('.card-key-box .fold-title');
    out.title = [1280, 330].map(width => { document.querySelector('#message-list').style.width = `${width}px`; return Math.round(title.getBoundingClientRect().height); });
    document.querySelector('#message-list').style.width = '';
    const options = document.querySelector('.card-key-box details'); options.open = true; options.scrollIntoView({ block: 'center' });
    await new Promise(r => setTimeout(r, 200));
    const arrow = options.querySelector('.select-box>svg').getBoundingClientRect();
    out.underArrow = document.elementFromPoint(arrow.x + arrow.width / 2, arrow.y + arrow.height / 2).tagName;
    el('group-dialog').showModal();
    out.group = { name: el('group-name').labels[0].textContent.trim(), holdsButton: el('group-name').labels[0].contains(document.querySelector('#group-form [type=submit]')) };
    el('group-dialog').close();
    el('vault-open-btn').click(); el('vault-lock-now').click();
    await wait(() => !el('vault-unlock-gate').hidden, 'gate');
    const gate = el('vault-passphrase'); gate.value = 'new secret'; el('vault-passphrase-toggle').click();
    const open = gate.type; el('vault-unlock-form').requestSubmit();
    await wait(() => el('vault-unlock-gate').hidden, 'unlocked');
    out.gate = [open, gate.type, gate.value];
  } catch (error) { out = { passed: false, error: String(error) }; }
  document.body.dataset.sourceE2eResult = JSON.stringify(out);
})();
"""


def test_a_vault_password_can_be_shown_and_is_hidden_after_the_change(tmp_path: Path) -> None:
    chrome = chromium_binary()
    if chrome is None:
        pytest.skip("Chromium not installed")
    vault = VaultService(tmp_path, kdf_params={"n": 1024, "r": 8, "p": 1, "dklen": 32})
    vault.unlock("thyca")
    save(seeded_config(), tmp_path / "config.json", vault=vault)
    app = ChatApp(tmp_path, load(tmp_path / "config.json", vault=vault), vault=vault)
    httpd = make_server(host="127.0.0.1", port=0, webui=default_webui(), facade=MemoryFacade(tmp_path),
                        chat=app, config_file=tmp_path / "config.json", vault=vault)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        out = _browser_e2e(chrome, f"http://127.0.0.1:{httpd.server_port}/", tmp_path / "chrome", VAULT_PASSWORDS, None)
    finally:
        httpd.shutdown()
        httpd.server_close()
        app.shutdown()
    masked = ["password"] * 3
    assert out.get("passed") is True, out
    assert out["first"] == masked
    assert out["shown"] == {"types": ["password", "text", "password"], "text": "Ẩn", "pressed": "true"}
    assert out["closed"] == {"types": masked, "text": "Hiện"}
    for step, tone in (("differ", "s-error"), ("wrong", "s-error"), ("done", "s-ok")):
        assert out[step] == {"open": ["password", "text", "password"], "types": masked, "left": ["", "", ""],
                             "tone": f"status {tone}", "hidden": False}, step
    assert out["underArrow"] == "SELECT", "a click on the arrow opens the list"
    assert max(out["title"]) < 40, "the title of the options stays on one line"
    assert out["group"]["name"].startswith("Tên nhóm") and out["group"]["holdsButton"] is False
    assert out["gate"] == ["text", "password", ""]
    vault.lock(reason="test")
    vault.unlock("new secret")


def test_the_name_of_a_group_is_a_field_with_a_label() -> None:
    html = INDEX.read_text(encoding="utf-8")
    assert re.search(r'<label class="field" for="group-name"><span>[^<]+</span><input [^>]*id="group-name"[^>]*><small class="hint">[^<]+</small></label>', html)


def test_a_corner_is_a_step_of_the_scale() -> None:
    base = (UI / "share" / "base.css").read_text(encoding="utf-8")
    steps = {"xs": 6, "sm": 10, "md": 14, "lg": 18, "xl": 22, "2xl": 26, "full": 999}
    for name, size in steps.items():
        assert re.search(rf"--r-{name}:{size}px[;}}]", base), name
    allowed = {f"var(--r-{name})" for name in steps} | {"0", "50%", "inherit"}
    odd = [
        (name, one, value) for name, one, body in _style_rules()
        for value in re.findall(r"border-radius:([^;}]+)", body)
        if " " not in value.strip() and value.strip() not in allowed
    ]
    assert odd == []


def test_a_tinted_message_is_a_notice() -> None:
    gone = re.compile(r"\.(spa-error|setup-notice-error|vault-banner-warn|ownership-warning|legacy-url-warning|tl-error-line|work-failed)\b")
    tinted = [
        (name, one) for name, one, body in _style_rules()
        if gone.search(one) and re.search(r"background|border-radius|font-size", body)
    ]
    assert tinted == []
    for name, one, body in _style_rules():
        if one == ".page-status":
            assert "background" not in body and "border-radius" not in body, name


def _check(ui: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", str(CHECK), str(ui)], capture_output=True, text=True, timeout=30, check=False)


def test_l6_the_check_passes_here_and_is_a_step_of_tier_1() -> None:
    done = _check(UI)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "check-ui-parts.sh" in (ROOT / "scripts" / "checks" / "check-tier1.sh").read_text(encoding="utf-8")


CSS, JS = "profile/profilecss/profile.css", "profile/js/profile.js"
ARROW = '<svg class="icon" aria-hidden="true"><use href="#i-chevron"/></svg></span>'


@pytest.mark.parametrize(("file", "added", "named"), [
    (CSS, ".quiet-button{padding:3px}", ".quiet-button"),
    (CSS, ".x,.tag{color:var(--ink)}", ".tag"),
    (CSS, "@container workspace (max-width:760px){\n.field input{padding:0}\n}", ".field input"),
    (CSS, ".field textarea{padding:0}", ".field textarea"),
    (CSS, ".inline-field{padding:0}", ".inline-field"),
    (CSS, ".checkbox-row{gap:1px;color:var(--ink)}", ".checkbox-row"),
    (CSS, ".fold{border:0}", ".fold"),
    (CSS, ".fold > summary{padding:0}", ".fold>summary"),
    (CSS, ".quiet-button:hover{background:var(--chip)}", ".quiet-button"),
    (CSS, ".secret-field button{background:var(--chip)}", ".secret-field button"),
    (CSS, ".field>span{color:var(--ink)}", ".field>span"),
    (CSS, ".x .select-box>svg{color:var(--ink)}", ".select-box>svg"),
    (CSS, ".tag.s-ok{color:var(--ink)}", ".tag"),
    (CSS, ".x .quiet-button{background:var(--chip)}", ".quiet-button"),
    (CSS, ".x:hover .tag:not(.s-ok){border-color:var(--line)}", ".tag"),
    (CSS, ".x{border-radius:13px}", "13px"),
    (CSS, ".x{border-radius:13px 13px}", "13px"),
    (CSS, ".x{border-radius:13px !important}", "13px"),
    (CSS, ".x{border-radius:calc(var(--r-md) - 1px)}", "calc("),
    (CSS, ".x{border-top-left-radius:3px}", "3px"),
    (JS, "const extra = `<i style=\"border-radius:13px\"></i>`;", "13px"),
    (JS, "const extra = `<select id=\"x\"></select>`;", "<select"),
    (JS, "const extra = `<span class=\"select-box\"><select></select></span>`;", "<select"),
    (JS, "const extra = '<input type=\"password\">';", "password"),
    (JS, "const extra = '<input type=password>';", "password"),
    (JS, "const extra = `<div class=\"secret-field\"><input type=\"password\"></div>`;", "password"),
])
def test_l6_the_check_names_the_file_the_cause_and_the_fix(tmp_path: Path, file: str, added: str, named: str) -> None:
    ui = tmp_path / "ui"
    shutil.copytree(UI, ui)
    with (ui / file).open("a", encoding="utf-8") as target:
        target.write("\n" + added + "\n")
    done = _check(ui)
    assert done.returncode == 1
    lines = [line for line in done.stderr.splitlines() if file in line]
    assert len(lines) == 1, done.stderr
    assert named in lines[0] and "root cause:" in lines[0] and "fix:" in lines[0]


@pytest.mark.parametrize(("file", "added"), [
    (CSS, ".x .tag{order:2;margin-left:auto;padding-inline:4px;font-size:var(--fs-xs)}"),
    (CSS, ".tag{order:2}"),
    (CSS, ".x{border-radius:var(--r-md)!important}"),
    (CSS, ".x{border-radius:0px}"),
    (CSS, ".x .fold input{background:var(--chip)}"),
    (JS, "/* a <select in a comment\n   and an <input type=password> */"),
    ("chat/index.html", "<!-- a <select in a comment -->"),
    (CSS, ".x{border-radius:var(--r-lg) var(--r-lg) 5px var(--r-lg)}"),
    (JS, "// SAFETY: a <select in a comment is not markup"),
    (JS, f"const extra = `<span class=\"select-box is-wide\"><select></select>{ARROW}`;"),
])
def test_l6_the_check_lets_a_page_place_a_part(tmp_path: Path, file: str, added: str) -> None:
    ui = tmp_path / "vendor" / "ui"
    shutil.copytree(UI, ui)
    with (ui / file).open("a", encoding="utf-8") as target:
        target.write("\n" + added + "\n")
    done = _check(ui)
    assert done.returncode == 0, done.stderr


def test_l6_the_check_fails_when_there_is_nothing_to_read(tmp_path: Path) -> None:
    (tmp_path / "empty").mkdir()
    for ui in (tmp_path / "missing", tmp_path / "empty"):
        done = _check(ui)
        assert done.returncode == 1 and "root cause:" in done.stderr and "fix:" in done.stderr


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
        const empty = { posts: posts.length, status: $('[role=status]', card).textContent, hidden: $('[role=status]', card).hidden, tone: $('[role=status]', card).className };
        box.value = 'SECRET'; $('[data-key-targets]', card).value = ' ';
        await submit($('form', card));
        const noTarget = { focus: document.activeElement === $('[data-key-targets]', card), posts: posts.length, open: $('details', card).open, status: $('[role=status]', card).textContent };
        fail = 'két đang khóa'; box.value = 'SECRET'; eye.click(); $('[data-key-targets]', card).value = 'mcp:usda';
        await submit($('form', card));
        const failed = { status: $('[role=status]', card).textContent, shut: shut(card), value: box.value, type: box.type, eye: eye.textContent };
        fail = null; box.value = 'SECRET'; $('[data-key-ttl]', card).value = '3600'; $('[data-key-storage]', card).value = 'ram';
        let go; held = new Promise(resolve => { go = resolve; });
        await submit($('form', card));
        const during = [shut(card), $$('input, select, button', card).length];
        $('[data-key-deny]', card).click(); go(); held = null; await tick(10);
        const done = $('#message-list .user-card').textContent.replace(/\s+/g, ' ').trim();
        card = show({ ...KEY, request_id: 'r9' });
        const typed = $('[data-key-value]', card); typed.value = 'SECRET'; $('.secret-field button', card).click();
        await press($('[data-key-deny]', card));
        const cleared = [typed.value, typed.type];
        return { during, cleared, seen, empty, noTarget, failed, posts, done, denied: $('#message-list .user-card').textContent.trim(), kept: document.body.innerHTML.includes('SECRET') };
    """)
    assert out["seen"] == [["password", "Hiện", "false"], ["text", "Ẩn", "true"], ["password", "Hiện", "false"]]
    assert out["empty"]["posts"] == 0 and out["empty"]["hidden"] is False and out["empty"]["status"]
    assert out["empty"]["tone"] == "status s-error" and out["noTarget"]["focus"] is True
    assert out["noTarget"]["posts"] == 0 and out["noTarget"]["open"] is True and out["noTarget"]["status"]
    assert out["failed"] == {"status": "két đang khóa", "shut": 0, "value": "", "type": "password", "eye": "Hiện"}
    sent = {"request_id": "r1", "value": "SECRET", "targets": ["mcp:usda"], "storage": "vault"}
    assert out["posts"] == [
        ["/api/bots/thyca/keys/fulfill", {**sent, "ttl_mode": "persistent", "ttl_seconds": None}],
        ["/api/bots/thyca/keys/fulfill", {**sent, "storage": "ram", "ttl_mode": "fixed", "ttl_seconds": 3600}],
        ["/api/bots/thyca/keys/deny", {"request_id": "r9"}],
    ]
    assert "Đã lưu chìa khóa" in out["done"] and "Đã từ chối" in out["denied"]
    assert out["kept"] is False
    assert out["during"] == [7, 7], "nothing can be sent twice while the first request runs"
    assert out["cleared"] == ["", "password"]


def test_an_mcp_without_shared_keys_sends_no_time_and_its_state_is_shown_as_text() -> None:
    out = _app(r"""
        const card = show({ ...MCP, bundled_shares: [] });
        reply = { server_status: { live: false, status: '<i>odd</i>' } };
        await submit($('form', card));
        const done = $('#message-list .user-card');
        return { posts, text: done.textContent, marks: $$('i', done).length };
    """)
    assert out["posts"] == [["/api/bots/thyca/mcp/approve", {"request_id": "r3"}]]
    assert "Đã lưu (<i>odd</i>)" in out["text"] and out["marks"] == 0


def test_words_of_a_bot_are_text_in_the_options_and_in_a_list() -> None:
    out = _app(r"""
        const card = show({ ...KEY, targets: ['<i>mcp</i>'] });
        const list = document.createElement('div');
        list.innerHTML = selectField('<i>Nơi</i>', [{ value: '"><i>', label: '<i>két</i>' }]);
        return { marks: $$('i', card).length + $$('i', list).length, line: $('summary', card).textContent, option: $('option', list).textContent };
    """)
    assert out["marks"] == 0
    assert "<i>mcp</i>" in out["line"] and out["option"] == "<i>két</i>"


def test_a_message_has_a_tint_for_each_tone() -> None:
    rules = {one: body for name, one, body in _style_rules() if name in ("notice.css", "status.css")}
    for tone, colour in (("ok", "ok"), ("warn", "warn"), ("error", "danger")):
        assert f"background:var(--{colour}-bg)" in rules[f".notice.s-{tone}"]
        assert f"color:var(--{colour}-ink)" in rules[f".status.s-{tone}"]
    scripts = _scripts()
    assert "work-failed notice s-error" in scripts["share/work.js"]
    assert "'setup-notice notice s-error'" in scripts["share/router.js"] and "'spa-error notice s-error'" in scripts["share/router.js"]


def test_the_show_button_says_which_password_it_shows() -> None:
    out = _app(r"""
        const card = show(KEY), button = $('.secret-field button', card), box = $('[data-key-value]', card);
        const seen = [button.getAttribute('aria-label')]; button.click(); seen.push(button.getAttribute('aria-label')); button.click(); seen.push(button.getAttribute('aria-label'));
        return { seen, box: box.getAttribute('aria-label') };
    """)
    assert out == {"seen": ["Hiện API key hoặc token", "Ẩn API key hoặc token", "Hiện API key hoặc token"], "box": "API key hoặc token"}
    html = INDEX.read_text(encoding="utf-8")
    names = re.findall(r'<button [^>]*data-secret-toggle[^>]*aria-label="([^"]+)"', html)
    assert len(names) == len(set(names)) == html.count("data-secret-toggle") == 4


def test_the_vault_password_of_a_connection_is_hidden_when_the_field_or_the_page_is_left() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    out = _run(node, f"""
        {_mock_fetch(_config(), models=["owned-alpha"])}
        await __controller.ready; await tick(10);
        const pass = $('#pv-pass'), type = (id, value) => {{ $(id).value = value; $(id).dispatchEvent(new Event('input')); }};
        const move = to => {{ type('#pv-base-url', to); pass.value = 'mock-pass'; setSecretShown(pass, true); return pass.type; }};
        const seen = [], look = () => seen.push([pass.type, pass.value]);
        const key = $('#pv-key'), keyButton = $('#pv-key-toggle');
        key.focus(); keyButton.click(); const blur = [key.type]; key.blur(); await tick(10); blur.push(key.type);
        fillConnection('alpha'); renderAll(); chooseModel('owned-alpha');
        seen.push(move('https://other.invalid/v1'));
        __controller.onLeave(); look();
        move('https://other.invalid/v1'); type('#pv-base-url', 'https://alpha.invalid/v1'); look();
        move('https://other.invalid/v1'); openNewConnection(); look();
        fillConnection('alpha'); renderAll(); chooseModel('owned-alpha'); move('https://other.invalid/v1');
        await verifyQuick(); chooseModel('owned-alpha'); setSecretShown(pass, true); await submitEditor(null); look();
        return {{ seen, blur, saveLine: $('#save-status').hidden }};
    """, via="provider")
    assert out["blur"] == ["text", "password"] and out["saveLine"] is False
    assert out["seen"][0] == "text"
    assert out["seen"][1] == ["password", "mock-pass"]
    assert out["seen"][2:] == [["password", ""]] * 3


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
