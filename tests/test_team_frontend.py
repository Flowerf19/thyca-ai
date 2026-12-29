"""Node tests for the WebUI frontend (thyca/webui/ui/*).

The UI ships *classic* scripts that share one global scope, no ES modules.
`webui_dom.mjs` parses the real index.html into a small DOM and runs the
scripts in the order that page loads them, so markup builders, the team
panel, the chat turn loop and the page scripts meet the same nodes and the
same globals as in the browser. Each test body then runs in that scope.

`via` picks what is loaded:
  chat      = everything up to stage.js                (shared chrome, team, turn stream)
  app       = chat + app.js, with the chat page booted (composer)
  provider|memories|dashboard|profile = chat + that page, mounted from its template

Drawing is left out: `Planet25D.mount` and `Dock.create` are replaced by
recorders (`__cats`, `__dock`), so a test reads what the page asks them to do.
What they draw is tested in a real browser by test_webui_planets_e2e.py.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEBUI = ROOT / "thyca" / "webui"
UI = WEBUI / "ui"
SHARE = UI / "share"
CHAT_DIR = UI / "chat"

SHELL_JS = SHARE / "shell.js"
APP_JS = CHAT_DIR / "js" / "app.js"
ROUTER_JS = SHARE / "router.js"
PROVIDER_JS = UI / "provider" / "js" / "provider.js"
MEMORIES_JS = UI / "memories" / "js" / "memories.js"
DASHBOARD_JS = UI / "dashboard" / "js" / "dashboard.js"
TRACE_JS = UI / "trace" / "js" / "trace.js"
PROFILE_JS = UI / "profile" / "js" / "profile.js"
PROFILE_SETTINGS_JS = UI / "profile" / "js" / "settings.js"
PROFILE_EDITOR_JS = UI / "profile" / "js" / "editor.js"
PROFILE_ACCESS_JS = UI / "profile" / "js" / "access.js"

BASE_CSS = SHARE / "base.css"
DOCK_CSS = SHARE / "dock.css"
TEAM_CSS = SHARE / "team.css"
AVATARS_CSS = SHARE / "avatars" / "avatars.css"
STUDIO_CSS = SHARE / "avatars" / "studio.css"
CHAT_CSS = CHAT_DIR / "chatcss" / "chat.css"

INDEX_HTML = CHAT_DIR / "index.html"
WEBUI_DOM = ROOT / "tests" / "webui_dom.mjs"


_PAGES = {
    "provider": (PROVIDER_JS,),
    "memories": (MEMORIES_JS,),
    "dashboard": (TRACE_JS, DASHBOARD_JS),
    "profile": (PROFILE_SETTINGS_JS, PROFILE_EDITOR_JS, PROFILE_ACCESS_JS, PROFILE_JS),
}

_RUNNER = r"""
import { installDom, mountPage, runScripts, inPage, sleep, CHAT_CHAIN } from __DOM__;
const { page, app, scripts, setup, body } = __TEST__;

installDom();
const view = page ? mountPage(page) : document.querySelector('#chat-workspace');
ThycaRouter.page = page || 'chat';
Object.assign(globalThis, {
  tick: sleep,
  /* Cards become bots the way the roster loads them. */
  roster: cards => cards.map(normalizeBot),
  /* One turn stream: every event is its own NDJSON chunk. */
  streamOf(events) {
    const chunks = events.map(event => new TextEncoder().encode(JSON.stringify(event) + '\n'));
    return { getReader: () => ({ read: async () => (chunks.length ? { done: false, value: chunks.shift() } : { done: true }) }) };
  },
  /* Answers fetch from a handler and returns the list of calls; a plain value becomes a 200 JSON answer. */
  installFetch(handler) {
    const calls = [];
    globalThis.fetch = async (url, options) => {
      calls.push([String(url), options || null]);
      const res = await handler(String(url), options || {});
      if (res instanceof Error) throw res;
      return typeof res?.json === 'function' ? res : { ok: true, status: 200, json: async () => res ?? {}, body: res?.body };
    };
    return calls;
  },
  ctx: {
    root: view,
    get shellReady() { return bootShell(); },
    route: { page, search: '', hash: '' },
    navigate(name, parts = {}) { this.lastNavigation = { page: name, ...parts }; },
    updateRoute(parts = {}) { Object.assign(this.route, parts); history.replaceState({ thycaSpa: { ...this.route } }, '', '/'); },
    returnTo(parts = {}) { this.lastReturn = parts; },
    highlightBot(id) { ThycaRouter.highlighted = id || ''; },
    isActive: () => true,
    onRoute() {},
  },
});
installFetch(() => ({}));
runScripts(CHAT_CHAIN);
await inPage(setup, 'test setup');
runScripts(scripts);
if (app) { globalThis.__controller = ThycaRouter.pages.chat.mount(ctx); await __controller.ready; }
const value = await inPage(body, 'test body');
process.stdout.write(JSON.stringify(value === undefined ? null : value) + '\n', () => process.exit(0));
"""


def _unit_factory_source(path: Path, source: str) -> str:
    """Expose a retained factory's unchanged body to legacy helper-level tests.

    Browser integration tests execute the actual registration/factory. This
    narrow extractor preserves existing unit coverage of page helpers; fail
    loudly if the production wrapper shape changes unexpectedly.
    """
    if path.parent.name != 'js' or path.parent.parent.name not in {'dashboard', 'memories', 'profile', 'provider', 'settings', 'trace'} or path.name != f'{path.parent.parent.name}.js':
        return source
    page = path.parent.parent.name
    if page == 'trace':
        return source
    marker = f"ThycaRouter.register('{page}', {{"
    if source.count(marker) != 1 or source.count('mount(ctx) {') != 1 or not source.rstrip().endswith('} });'):
        raise AssertionError(f'unrecognized retained factory wrapper: {path}')
    start = source.index('mount(ctx) {') + len('mount(ctx) {')
    end = source.rfind('\n} });')
    body = source[start:end]
    tail = re.search(r"\n\s*const ready = boot\(\);\n\s*return \{ ready,[\s\S]*?\};\s*$", body)
    if not tail:
        raise AssertionError(f'unrecognized retained factory mount tail: {path}')
    controller_tail = tail.group(0).replace('return { ready,', 'const controller = { ready,', 1)
    if controller_tail == tail.group(0):
        raise AssertionError(f'unrecognized retained factory controller tail: {path}')
    functions = set(re.findall(r"^(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", body, re.MULTILINE))
    variables = set(re.findall(r"^(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?:=|,)", body, re.MULTILINE))
    mutable = set(re.findall(r"^let\s+([A-Za-z_$][\w$]*)\b", body, re.MULTILINE))
    for kind, declaration in re.findall(r"^(const|let|var)\s+([^;\n]+);", body, re.MULTILINE):
        names = re.findall(r"(?:^|,)\s*([A-Za-z_$][\w$]*)\s*=", declaration)
        variables.update(names)
        if kind == 'let':
            mutable.update(names)
    for names in re.findall(r"^const \{ ([\w$, ]+) \} = \w+;$", body, re.MULTILINE):
        variables.update(names.split(', '))
    excluded = {'ctx', 'root', '$', '$$', 'selectedBot'}
    functions.difference_update(excluded)
    variables.difference_update(excluded)
    function_exports = ', '.join(f'{name}: {name}' for name in sorted(functions - {'boot'}))
    variable_exports = '\n'.join(
        f"Object.defineProperty(globalThis, {name!r}, {{ configurable: true, get: () => {name}"
        + (f", set: value => {name} = value" if name in mutable else '')
        + " });" for name in sorted(variables)
    )
    boot_export = "globalThis.boot = (...args) => { ctx.route.search = location.search || ''; ctx.route.hash = location.hash || ''; return boot(...args); };"
    return '(function(){\n' + body[:tail.start()] + controller_tail + f'\nglobalThis.__controller = controller;\nglobalThis.__spaUnit = Object.assign(globalThis.__spaUnit || {{}}, {{{function_exports}}});\nObject.assign(globalThis, globalThis.__spaUnit);\n{variable_exports}\n{boot_export}\n}})();\n'


def _unit_renderer_source(path: Path, source: str) -> str:
    """Expose private helpers from the load-once Trace renderer in test evals only."""
    if path.parent.name != 'js' or path.parent.parent.name != 'trace':
        return source
    start_marker = '(function () {'
    end_marker = '})();'
    if source.count(start_marker) != 1 or source.count('window.ThycaTraceDetail = Object.freeze({') != 1 or not source.rstrip().endswith(end_marker):
        raise AssertionError(f'unrecognized trace renderer wrapper: {path}')
    start = source.index(start_marker) + len(start_marker)
    end = source.rfind(end_marker)
    return source[start:end]


def _run(node: str, body: str, via: str = "chat", timeout: int = 30, setup: str = ""):
    """Evaluate <body> as an async function in the page's own scope after its scripts load.

    <setup> runs the same way, before the script of the page or app: it picks the route and the answers it starts with.
    """
    page = via if via in _PAGES else ""
    test = {
        "page": page,
        "app": via == "app",
        "scripts": [
            {"file": f.relative_to(ROOT).as_posix(), "source": _unit_factory_source(f, f.read_text(encoding="utf-8"))}
            for f in (_PAGES[page] if page else (APP_JS,) if via == "app" else ())
        ],
        "setup": setup,
        "body": body,
    }
    script = _RUNNER.replace("__DOM__", json.dumps(WEBUI_DOM.as_uri())).replace("__TEST__", json.dumps(test))
    result = subprocess.run(
        [node, "--input-type=module"], input=script, capture_output=True, text=True, timeout=timeout,
    )
    assert result.returncode == 0, result.stderr[-4000:]
    out = result.stdout.strip().splitlines()
    return json.loads(out[-1]) if out else None


@pytest.fixture(scope="session")
def node() -> str:
    for candidate in ("/usr/bin/node", "/usr/local/bin/node", shutil.which("node")):
        if candidate and Path(candidate).exists():
            return candidate
    pytest.skip("node binary not found")


def test_bot_color_derives_strictly_from_planet_ignoring_legacy_tint_storage(node: str) -> None:
    """Bot accent colors always derive from the bot's Solar planet (never from
    legacy thyca.tint.* localStorage overrides from the removed color picker)."""
    out = _run(node, """
        localStorage.clear();
        const a = normalizeBot({ id: 'thyca', system: true, tint: 'accent' }, 0);
        const b = normalizeBot({ id: 'coder', tint: 'botanical' }, 3);
        const c = normalizeBot({ id: 'researcher', tint: 'mystery' }, 6);
        localStorage.setItem('thyca.tint.coder', '#ff69b4');
        const earthWithLegacyTint = normalizeBot({ id: 'coder', avatar: 'earth', tint: 'accent' }, 0);
        return {
            aPlanet: a.planet, aColor: a.color,
            bPlanet: b.planet, bColor: b.color,
            cPlanet: c.planet, cColor: c.color,
            earthColor: earthWithLegacyTint.color,
            sameIdStable: normalizeBot({ id: 'coder', tint: 'ink' }, 9).color === b.color,
            distinct: new Set(SOLAR_PLANETS.map(p => p.color)).size,
        };
    """)
    assert out["aPlanet"] == "sun" and out["aColor"] == "#cb8900"
    assert out["bPlanet"] == "earth" and out["bColor"] == "#4a9874"
    assert out["cPlanet"] == "saturn" and out["cColor"] == "#9e9454"
    assert out["earthColor"] == "#4a9874"
    assert out["sameIdStable"] is True
    assert out["distinct"] == 10


def test_theme_of_gives_every_page_role(node: str) -> None:
    """themeOf turns one bot colour into the 13 colour roles that the page CSS
    reads, in both modes; paletteStyle serializes them as inline custom
    properties and paint writes the same ones on an element."""
    out = _run(node, """
        const light = AgentTheme.themeOf('#6f7f57', 'light'), dark = AgentTheme.themeOf('#6f7f57', 'dark');
        const el = document.createElement('div');
        paint(el, { palette: dark });
        return {
            light, dark, style: paletteStyle({ palette: light }),
            painted: Object.fromEntries(Object.keys(dark).map(role => [role, el.style.getPropertyValue('--' + role)])),
            same: AgentTheme.themeOf('#6f7f57', 'light') === light,
        };
    """)
    roles = {"sky", "sheet", "raised", "bubble", "chip", "line", "ink", "muted", "name", "edge", "fill", "press", "label"}
    assert set(out["light"]) == roles and set(out["dark"]) == roles
    for theme in (out["light"], out["dark"]):
        assert all(re.fullmatch(r"#[0-9a-f]{6}", color) for color in theme.values())
    assert out["light"]["sky"] != out["dark"]["sky"]
    assert out["style"] == ";".join(f"--{role}:{color}" for role, color in out["light"].items())
    assert out["painted"] == out["dark"]
    assert out["same"] is True


def test_normalize_bot_maps_card_and_agent_status(node: str) -> None:
    """normalizeBot keeps the card fields the drawer/cards read and derives
    state from agent_status (running -> working, paused -> offline)."""
    out = _run(node, """
        localStorage.clear();
        const b = normalizeBot({
            id: 'coder', name: 'Coder', role: 'Dev', description: 'x',
            tint: 'ink', system: true,
            status: 'idle',
            agent_status: { state: 'running', current_action: 'đang build', since: new Date(Date.now() - 5000).toISOString() },
            skills: ['bash', 'edit'],
            tools: [{ name: 't1', description: 'd1' }, 't2'],
            persona: 'p', memory: { read: true, write: false },
            model: { id: 'm1', thinking: 'high' }, bash: 'ask', schedule: 'daily',
        }, 1);
        const paused = normalizeBot({ id: 'p', status: 'paused' }, 0);
        const bare = normalizeBot({ id: 'bare' }, 0);
        return { b, pausedState: paused.state, bareState: bare.state, bareName: bare.name,
                 bareTools: bare.tools, bareCaps: bare.capabilities,
                 ownTheme: JSON.stringify(b.palette) === JSON.stringify(AgentTheme.themeOf(b.color, 'light')) };
    """)
    b = out["b"]
    assert b["id"] == "coder" and b["name"] == "Coder" and b["role"] == "Dev"
    assert b["state"] == "working"
    assert b["summary"] == "đang build"
    assert b["elapsed"] >= 4
    assert b["capabilities"] == [["bash", ""], ["edit", ""]]
    assert b["tools"] == [{"name": "t1", "description": "d1"}, {"name": "t2", "description": ""}]
    assert b["model"] == {"id": "m1", "thinking": "high"}
    assert b["bash"] == "ask" and b["schedule"] == "daily"
    assert b["system"] is True and b["persona"] == "p"
    assert b["memory"] == {"read": True, "write": False}
    assert b["conversations"] == [] and b["favorite"] is True and b["liveCalls"] == []
    assert out["ownTheme"] is True
    assert out["pausedState"] == "offline"
    assert out["bareState"] == "idle"
    assert out["bareName"] == "bare"
    assert out["bareTools"] == [] and out["bareCaps"] == []


def test_load_roster_tolerates_missing_backend(node: str) -> None:
    """loadRoster normalizes {bots:[...]} and picks a default selectedBot; an
    empty/absent list leaves the roster empty."""
    out = _run(node, """
        installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', name: 'A' }, { id: 'b' }] } : {});
        await loadRoster();
        const first = bots.map(x => [x.id, x.name, x.state]);
        const sel = selectedBot;
        installFetch(() => ({}));
        await loadRoster();
        return { first, sel, afterEmpty: bots.length };
    """)
    assert out["first"] == [["a", "A", "idle"], ["b", "b", "idle"]]
    assert out["sel"] == "a"
    assert out["afterEmpty"] == 0


def test_get_json_errors_carry_status_and_body(node: str) -> None:
    """Non-2xx responses reject with err.status, the body's error text,
    and the full body on err.data so callers can branch on typed codes."""
    out = _run(node, """
        installFetch(() => ({ ok: false, status: 422, json: async () => ({ error: 'bad input' }) }));
        const err = await getJson('/api/x').then(() => null).catch(e => ({ message: e.message, status: e.status, data: e.data }));
        installFetch(() => ({ ok: false, status: 409, json: async () => ({ code: 'model_in_use', error: 'busy', referencedBy: { m: ['b'] } }) }));
        const typed = await getJson('/api/y').then(() => null).catch(e => ({ code: e.data?.code, refs: e.data?.referencedBy }));
        return { err, typed };
    """)
    assert out["err"] == {"message": "bad input", "status": 422, "data": {"error": "bad input"}}
    assert out["typed"] == {"code": "model_in_use", "refs": {"m": ["b"]}}


def test_refresh_conversations_partitions_groups_and_rows(node: str) -> None:
    """kind:'group' conversations feed the shared group list (members filtered
    to live bots); a bot's row lists its DM plus every group whose bot list
    mentions them, keyed dm:<bot> / group:<group_id>."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca' }, { id: 'coder' }]));
        installFetch((url) => url === '/api/conversations' ? { conversations: [
            { group_id: 'group-11111111111111111111111111111111', kind: 'group', bots: ['thyca', 'coder', 'ghost'], turns: 5, updated_at: new Date().toISOString() },
            { bot_id: 'coder', kind: 'dm', turns: 2, updated_at: new Date().toISOString() },
        ] } : {});
        await refreshConversations();
        return {
            groups: groups.map(g => [g.id, g.title, g.bots, g.subtitle]),
            thyca: bots[0].conversations.map(s => s[0]),
            coder: bots[1].conversations.map(s => s[0]),
            coderLabels: bots[1].conversations.map(s => s[1]),
        };
    """)
    assert out["groups"] == [["group-11111111111111111111111111111111", "Nhóm chưa đặt tên", ["thyca", "coder"], "2 người bạn · 5 lượt"]]
    assert set(out["coderLabels"]) == {"Nhóm chưa đặt tên", "coder"}
    assert set(out["thyca"]) == {"group:group-11111111111111111111111111111111"}
    assert set(out["coder"]) == {"group:group-11111111111111111111111111111111", "dm:coder"}


def test_conversation_row_day_labels_and_turn_count(node: str) -> None:
    """conversationRow -> [typed key, identity label, day + ' · N lượt']; days are
    Hôm nay / Hôm qua / d-m / ''. A group shows 'Nhóm chưa đặt tên', a DM its
    bot name (falling back to the bot id), even when empty."""
    out = _run(node, """
        const mk = (daysAgo, extra) => {
            const d = new Date(Date.now() - daysAgo * 864e5);
            return conversationRow({ kind: 'group', group_id: 'group-11111111111111111111111111111111', updated_at: d.toISOString(), ...extra });
        };
        return {
            today: mk(0, { turns: 3 }),
            yesterday: mk(1, {}),
            old: mk(40, {}),
            missing: conversationRow({ kind: 'dm', bot_id: 'x' }),
        };
    """)
    assert out["today"] == ["group:group-11111111111111111111111111111111", "Nhóm chưa đặt tên", "Hôm nay · 3 lượt"]
    assert out["yesterday"][0] == "group:group-11111111111111111111111111111111" and out["yesterday"][1] == "Nhóm chưa đặt tên"
    assert out["yesterday"][2].startswith("Hôm qua")
    assert out["old"][2] == "" or re.match(r"\d+/\d+", out["old"][2])
    assert out["missing"] == ["dm:x", "x", ""]


def test_sync_roster_patches_in_place_and_respects_running_bots(node: str) -> None:
    """syncRoster patches card fields in place, adds new bots, drops removed
    ones, and the panel and the dock follow the new roster."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }]));
        bots[1].state = 'working'; bots[1].summary = 'đang chạy'; bots[1].elapsed = 42;
        runs.set('s1', { botId: 'b', conversationId: 's1', node: null, timers: [], tools: [] });
        renderTeam();
        installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', name: 'A2', role: 'R' }, { id: 'c', name: 'C' }] }
            : url === '/api/conversations' ? { conversations: [] } : {});
        await syncRoster();
        return {
            ids: bots.map(x => x.id),
            a: { name: bots[0].name, role: bots[0].role },
            cards: $$('#team-bot-list .bot-card').map(el => [el.dataset.botId, $('.bot-name', el).textContent, $('.bot-role', el).textContent]),
            dock: __dock.last.team.map(x => [x.id, x.name]),
            count: $('.bot-count').textContent,
        };
    """)
    assert out["ids"] == ["a", "c"]
    assert out["a"] == {"name": "A2", "role": "R"}
    assert out["cards"] == [["a", "A2", "R"], ["c", "C", ""]]
    assert out["dock"] == [["a", "A2"], ["c", "C"]]
    assert out["count"] == "2 người bạn"


def test_sync_roster_keeps_live_state_when_bot_has_run(node: str) -> None:
    """botHasRun() shields state/summary/elapsed from roster patches while the
    client still owns the turn."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }]));
        bots[0].state = 'working'; bots[0].summary = 'đang build'; bots[0].elapsed = 30;
        runs.set('s1', { botId: 'a', conversationId: 's1', node: null, timers: [], tools: [] });
        installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', agent_status: { state: 'idle', current_action: 'rest' } }] }
            : url === '/api/conversations' ? { conversations: [] } : {});
        await syncRoster();
        return { state: bots[0].state, summary: bots[0].summary, elapsed: bots[0].elapsed };
    """)
    assert out == {"state": "working", "summary": "đang build", "elapsed": 30}


def test_avatar_markup_contract(node: str) -> None:
    """avatar(b) names a planet-cat element: who, planet, ring and moons, state
    and look are data attributes. The drawing itself is left to the engine, so
    the markup holds no SVG and stays hidden from screen readers."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }, { id: 'researcher', name: 'Researcher' }]));
        const read = html => { const el = document.createElement('div'); el.innerHTML = html; const cat = el.firstElementChild; return { ...cat.attrs, inside: cat.innerHTML, tag: cat.tag }; };
        return {
            coder: read(avatar(bots[0])),
            saturn: read(avatar(bots[1], 'thinking', 'size-xl', { live: true, face: 'left' })),
            sizes: Object.fromEntries(['size-xs', 'size-sm', 'size-pick', 'size-md', 'size-xl'].map(size => [size, read(avatar(bots[0], 'idle', 'expression-preview ' + size))['data-variant']])),
        };
    """)
    assert out["coder"] == {
        "tag": "planet-cat", "inside": "", "class": "size-md",
        "data-bot-avatar": "coder", "data-planet": "earth",
        "data-ring-pref": "off", "data-moons-pref": "on",
        "data-state": "idle", "data-expression": "idle", "data-away": "false",
        "data-variant": "compact", "data-still": "true", "aria-hidden": "true",
    }
    saturn = out["saturn"]
    assert saturn["data-planet"] == "saturn" and saturn["data-ring-pref"] == "on" and saturn["data-moons-pref"] == "on"
    assert saturn["data-state"] == "thinking" and saturn["data-variant"] == "hero"
    assert saturn["data-still"] == "false" and saturn["data-peer-face"] == "left"
    assert out["sizes"] == {"size-xs": "mini", "size-sm": "mini", "size-pick": "mini", "size-md": "compact", "size-xl": "hero"}


def test_avatar_body_is_id_stable_and_expression_follows_mention(node: str) -> None:
    """The Solar planet is picked deterministically from the immutable id;
    thyca/coder/researcher keep distinct bodies; a mentioned bot renders
    data-expression=mention without changing state."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', system: true }, { id: 'coder' }, { id: 'researcher' }, { id: 'someone-new' }]));
        const again = roster([{ id: 'someone-new' }])[0];
        const listening = avatar(bots[1], 'listening');
        bots[1].mentioned = true;
        const mentioned = avatar(bots[1]);
        bots[1].state = 'error';
        return {
            planets: bots.map(planetFor),
            stable: again.planet === bots[3].planet && avatar(bots[0]) === avatar(bots[0]),
            listening, mentioned, failed: avatar(bots[1]),
        };
    """)
    assert out["planets"][:3] == ["sun", "earth", "saturn"]
    assert out["stable"] is True
    assert 'data-state="waiting"' in out["listening"]
    assert 'data-expression="mention"' in out["mentioned"] and 'data-state="idle"' in out["mentioned"]
    assert 'data-expression="error"' in out["failed"]


def test_states_table_labels_cover_the_lifecycle(node: str) -> None:
    """states[] carries the Vietnamese labels cards/headers show per state, and
    every name another part of the app may send maps onto one of them."""
    out = _run(node, """
        return { labels: Object.fromEntries(Object.entries(states).map(([k, v]) => [k, v[1]])),
                 aliases: internalStateAliases, unknown: normalizeState('no-such-state') };
    """)
    labels = out["labels"]
    for st, label in {
        "idle": "Sẵn sàng", "waiting": "Chờ bạn", "thinking": "Đang suy nghĩ",
        "writing": "Đang viết", "working": "Đang làm việc", "done": "Đã hoàn tất",
        "error": "Có lỗi xảy ra", "offline": "Mất kết nối", "mention": "Bạn gọi mình?",
        "confused": "Cần làm rõ", "group": "Đang phối hợp",
    }.items():
        assert labels[st] == label
    assert out["aliases"]["listening"] == "waiting" and out["aliases"]["resting"] == "idle"
    assert set(out["aliases"].values()) <= set(labels)
    assert out["unknown"] == "idle"


def test_set_state_drives_summary_orbit_and_done_timer(node: str) -> None:
    """setState applies only caller-supplied summaries (no fabricated state
    text), resets the orbit clock on change, and 'done' auto-returns to
    idle after the 1.6s beat."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }]));
        const b = bots[0];
        setState('a', 'thinking');
        const thinking = { state: b.state, summary: b.summary, label: states[b.state][1] };
        setState('a', 'done');
        const doneAt = { state: b.state, summary: b.summary };
        await tick(1700);
        return { thinking, doneAt, after: b.state };
    """)
    assert out["thinking"]["state"] == "thinking"
    assert out["thinking"]["summary"] == ""
    assert out["doneAt"]["state"] == "done"
    assert out["doneAt"]["summary"] == ""
    assert out["after"] == "idle"


def test_set_state_error_cancels_run_and_announces(node: str) -> None:
    """error/offline cancel the bot's in-flight turn token and announce the
    failure in Vietnamese."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const calls = [];
        globalThis.cancelTurn = (t, m, b) => calls.push([t.conversationId, m, b]);
        runs.set('s9', { botId: 'a', conversationId: 's9', node: null, timers: [], tools: [] });
        setState('a', 'error');
        return {
            state: bots[0].state,
            calls,
            announced: $('#announcer').textContent,
        };
    """)
    assert out["state"] == "error"
    assert out["calls"] == [["s9", "Lượt trả lời gặp lỗi. Bạn có thể thử lại.", "gặp lỗi"]]
    assert "Alpha" in out["announced"] and "lỗi" in out["announced"]


def test_mention_flags_the_bot_for_half_a_second(node: str) -> None:
    """mentionBot shows the called look in the panel, on the dock and in the
    page's cats for 500ms without touching the state; bots that are offline or
    in error stay as they are."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }]));
        renderTeam();
        const look = () => ({ mentioned: bots[0].mentioned, state: bots[0].state, expression: expressionFor(bots[0]), cat: $('#bot-a planet-cat').dataset.expression, dock: __dock.last.team[0].mood });
        const called = mentionBot('a');
        const during = look(), said = $('#announcer').textContent;
        await tick(600);
        bots[1].state = 'offline';
        return { called, during, said, after: look(), offline: mentionBot('b'), ghost: mentionBot('nobody') };
    """)
    assert out["called"] is True
    assert out["during"] == {"mentioned": True, "state": "idle", "expression": "mention", "cat": "mention", "dock": "mention"}
    assert out["said"] == "A: Bạn gọi mình?"
    assert out["after"] == {"mentioned": False, "state": "idle", "expression": "idle", "cat": "idle", "dock": "idle"}
    assert out["offline"] is False and out["ghost"] is False


def test_front_cat_follows_the_draft_message(node: str) -> None:
    """While a message is typed the cat on the composer looks along the text:
    its gaze moves right as the draft grows and stops at the edge. In an empty
    conversation the big greeting cat does it instead."""
    out = _run(node, _CHAT_SEED + r"""
        loadedConversation = currentConversation;
        $('#message-list').innerHTML = assistantMessage('coder', '<p>x</p>', '08:00');
        syncStage();
        const small = __cats.at(-1);
        watchTyping('xin');
        watchTyping('x'.repeat(30));
        watchTyping('x'.repeat(500));
        $('#message-list').innerHTML = '';
        syncStage();
        const big = __cats.at(-1);
        watchTyping('y'.repeat(30));
        return { small: small.calls('look'), smallAt: small.element.id, big: big.calls('look'), bigAt: big.element.id, variant: big.options.variant };
    """)
    assert out["smallAt"] == "perch-seat" and out["bigAt"] == "hello-body" and out["variant"] == "hero"
    xs = [x for x, _ in out["small"]]
    assert xs == sorted(xs) and xs[0] < 0 < xs[1] < xs[2] == 1
    assert len(out["big"]) == 1 and out["big"][0] == out["small"][1]


def test_every_state_has_its_own_look(node: str) -> None:
    """The engine knows a look for every state and every extra mood of the
    studio; a failure, sleep and a call each keep a look of their own."""
    out = _run(node, r"""
        return {
            map: Object.fromEntries(Object.keys(states).map(id => [id, EXPRESSIONS.resolve(id)])),
            moods: MOODS.map(id => [id, EXPRESSIONS.resolve(id)]),
            known: Object.keys(EXPRESSIONS.LIST),
        };
    """)
    assert out["map"] == {
        "idle": "happy", "waiting": "calm", "thinking": "thinking", "writing": "focused",
        "working": "smug", "done": "excited", "error": "error", "offline": "sleep",
        "mention": "alert", "confused": "confused", "group": "hype",
    }
    assert set(out["map"].values()) <= set(out["known"])
    assert all(mood == look and look in out["known"] for mood, look in out["moods"])


def test_idle_shows_follow_the_switches_and_free_bots(node: str) -> None:
    """Shows never touch a bot's state. The dock may only use bots that are
    idle, not being called and not in a working group; the menu switch and the
    studio boxes set the same option, which is kept on this device."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }, { id: 'b' }, { id: 'c' }, { id: 'd' }]));
        groups.push({ id: 'g1', title: 'Nhóm', bots: ['c'], subtitle: '' });
        renderTeam();
        const free = () => Object.fromEntries(__dock.last.team.map(x => [x.id, x.free]));
        const before = free();
        mentionBot('b');
        setState('d', 'thinking');
        setGroupActivity('g1', 'c');
        const during = free();
        ThycaShell.playScene('comet');
        const switches = () => ({ menu: $('#menu-shows').getAttribute('aria-checked'), auto: $('#comic-auto-toggle').checked, captions: $('#comic-captions-toggle').checked, dock: __dock.calls('setAuto').at(-1)[0], kept: JSON.parse(localStorage.getItem('thyca.solar.idle')) });
        const start = switches();
        $('#menu-shows').click();
        const off = switches();
        $('#comic-auto-toggle').click();
        $('#comic-captions-toggle').click();
        const back = switches();
        setIdleOptions({ autoComic: 'yes', nonsense: true });
        return { before, during, played: __dock.calls('play'), state: bots[0].state, start, off, back, ignored: switches(), options: ThycaShell.getIdleOptions(), hook: __dock.hooks.captions() };
    """)
    assert out["before"] == {"a": True, "b": True, "c": True, "d": True}
    assert out["during"] == {"a": True, "b": False, "c": False, "d": False}
    assert out["played"] == [["comet"]] and out["state"] == "idle"
    assert out["start"] == {"menu": "true", "auto": True, "captions": True, "dock": True, "kept": None}
    assert out["off"] == {"menu": "false", "auto": False, "captions": True, "dock": False, "kept": {"autoComic": False, "captions": True}}
    assert out["back"] == {"menu": "true", "auto": True, "captions": False, "dock": True, "kept": {"autoComic": True, "captions": False}}
    assert out["ignored"] == out["back"]
    assert out["options"] == {"autoComic": True, "captions": False} and out["hook"] is False


def test_card_markup_anatomy(node: str) -> None:
    """card(b) is one button with the cat, name, role and status, plus the pin
    and info buttons beside it, so no button sits inside another."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder', role: 'Dev',
                              agent_status: { state: 'thinking' } }]));
        selectedBot = 'coder';
        bots[0].favorite = true;
        renderTeam();
        const el = $('#bot-coder'), select = $('.bot-select', el);
        return {
            data: { ...el.dataset, id: el.dataset.botId }, attrs: el.attrs, style: el.getAttribute('style'), theme: paletteStyle(bots[0]),
            children: el.children.map(x => [x.tag, x.className]),
            select: { type: select.type, action: select.dataset.action, label: select.getAttribute('aria-label'), current: select.getAttribute('aria-current') },
            cat: { ...$('.card-view planet-cat', select).attrs },
            words: ['.bot-name', '.bot-role', '.info-label'].map(s => $(s, select).textContent),
            pill: $('.pill-slot', el).innerHTML,
            tools: $$('.card-tool', el).map(x => [x.dataset.action, x.type, x.getAttribute('aria-label'), x.getAttribute('aria-pressed')]),
            nested: $$('button button', el).length,
        };
    """)
    attrs = out["attrs"]
    assert attrs["class"] == "bot-card" and attrs["id"] == "bot-coder" and attrs["data-bot-id"] == "coder"
    assert attrs["data-planet"] == "earth" and attrs["data-state"] == "thinking"
    assert attrs["data-selected"] == "true" and attrs["data-away"] == "false"
    assert out["style"] == out["theme"]
    assert out["children"] == [
        ["button", "bot-select"], ["span", "pill-slot"],
        ["button", "card-tool favorite"], ["button", "card-tool info-button"],
    ]
    assert out["select"] == {"type": "button", "action": "select", "label": "Trò chuyện với Coder · Đang suy nghĩ", "current": "true"}
    assert out["cat"]["data-bot-avatar"] == "coder" and out["cat"]["data-state"] == "thinking" and out["cat"]["data-variant"] == "compact"
    assert out["words"] == ["Coder", "Dev", "Đang suy nghĩ"]
    assert out["pill"] == ""
    assert out["tools"] == [["favorite", "button", "Bỏ ghim Coder", "true"], ["info", "button", "Thông tin Coder", None]]
    assert out["nested"] == 0


def test_render_team_and_group_rows_markup(node: str) -> None:
    """renderTeam fills the team panel with one card per bot in roster order and
    a group card with its members, and puts the group in the left side column as a chip."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        renderTeam();
        const team = $$('#team-bot-list .bot-card').map(el => el.dataset.botId || el.dataset.group), noChip = [$$('#group-chips p').length, Boolean($('#group-chips p')?.textContent.trim()), $$('#group-chips .group-chip').length];
        groups.push({ id: 'g1', title: 'Nhóm A', bots: ['thyca', 'coder'], subtitle: '2 người bạn · 4 lượt' });
        renderTeam();
        const group = $('.group-card'), chip = $('.group-chip');
        return {
            team, noChip, all: $$('#team-bot-list .bot-card').map(el => el.dataset.botId || el.dataset.group),
            group: { ...group.attrs, lineup: $('.group-lineup', group).dataset.groupStage, members: $$('.group-slot', group).map(x => x.dataset.memberId), words: ['.bot-name', '.bot-role', '.group-meta'].map(s => $(s, group).textContent), open: $('.bot-select', group).dataset.action },
            chip: { id: chip.dataset.groupId, label: chip.getAttribute('aria-label'), words: [...chip.children].find(el => el.tag === 'span' && !el.classList.contains('group-cluster'))?.textContent, cluster: { ...$('.group-cluster', chip).dataset, count: $('.group-cluster', chip).dataset.count, shown: $('.group-cluster', chip).dataset.shown }, cats: $$('planet-cat', chip).map(x => x.dataset.botAvatar) },
            dock: __dock.last.team.map(x => x.id),
        };
    """)
    assert out["team"] == ["thyca", "coder"] and out["noChip"] == [1, True, 0]
    assert out["all"] == ["thyca", "coder", "g1"]
    group, chip = out["group"], out["chip"]
    assert group["class"] == "bot-card group-card chat-only" and group["data-group"] == "g1"
    assert group["lineup"] == "g1" and group["members"] == ["thyca", "coder"] and group["open"] == "group-open"
    assert group["words"] == ["Nhóm A", "2 người bạn · 4 lượt", "Sẵn sàng"]
    assert chip["id"] == "g1" and chip["label"] == "Mở nhóm Nhóm A" and chip["words"] == "Nhóm A"
    assert chip["cluster"] == {"count": "2", "shown": "2"} and chip["cats"] == ["thyca", "coder"]
    assert out["dock"] == ["thyca", "coder"]


def test_pinned_bots_render_first_stable(node: str) -> None:
    """Display order is pinned-first (system Thyca always pinned), stable inside
    pinned and unpinned bots, in the panel and on the dock; the underlying
    `bots` array order never changes."""
    out = _run(node, """
        localStorage.clear();
        localStorage.setItem('thyca.favorites', JSON.stringify(['helper']));
        bots.length = 0;
        bots.push(...roster([
            { id: 'a', name: 'A' },
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'helper', name: 'Helper' },
            { id: 'b', name: 'B' },
        ]));
        renderTeam();
        return { cards: $$('#team-bot-list .bot-card').map(el => el.dataset.botId), dock: __dock.last.team.map(x => x.id), roster: bots.map(b => b.id) };
    """)
    assert out["cards"] == ["thyca", "helper", "a", "b"]
    assert out["dock"] == ["thyca", "helper", "a", "b"]
    assert out["roster"] == ["a", "thyca", "helper", "b"]


def test_star_click_pins_card_to_top_in_place(node: str) -> None:
    """Starring moves the existing card node into the pinned group immediately
    (same node, no full rerender) and the dock with it; unstarring restores its
    stable slot; `bots` order is untouched."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }]));
        renderTeam();
        const list = $('#team-bot-list'), nodes = { a: $('#bot-a'), b: $('#bot-b') };
        const star = id => $(`#bot-${id} .favorite`).click();
        const read = () => ({ order: list.children.map(el => el.dataset.botId), same: $('#bot-a') === nodes.a && $('#bot-b') === nodes.b, toast: $('#toast').textContent,
                              pressed: $('#bot-b .favorite').getAttribute('aria-pressed'), label: $('#bot-b .favorite').getAttribute('aria-label'), dock: __dock.last.team.map(x => x.id), roster: bots.map(x => x.id) });
        const initial = read();
        star('b');
        const afterPin = read();
        star('b');
        const afterUnpin = read();
        star('a'); star('b');
        return { initial, afterPin, afterUnpin, bothPinned: read(), kept: JSON.parse(localStorage.getItem('thyca.favorites')) };
    """)
    assert out["initial"]["order"] == ["a", "b"] and out["initial"]["pressed"] == "false"
    pin = out["afterPin"]
    assert pin["order"] == ["b", "a"] and pin["dock"] == ["b", "a"] and pin["same"] is True
    assert pin["toast"] == "Đã ghim Beta lên đầu." and pin["roster"] == ["a", "b"]
    assert pin["pressed"] == "true" and pin["label"] == "Bỏ ghim Beta"
    unpin = out["afterUnpin"]
    assert unpin["order"] == ["a", "b"] and unpin["dock"] == ["a", "b"] and unpin["same"] is True
    assert unpin["toast"] == "Đã bỏ ghim Beta." and unpin["roster"] == ["a", "b"]
    assert unpin["pressed"] == "false" and unpin["label"] == "Ghim Beta lên đầu"
    assert out["bothPinned"]["order"] == ["a", "b"] and out["bothPinned"]["same"] is True
    assert out["kept"] == ["a", "b"]


def test_update_card_patches_state_and_preview(node: str) -> None:
    """updateCard rewrites the card in place: state/selected attrs, labels,
    live-only activity line with its count, elapsed time. Fabricated summaries never
    paint the activity line."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha', role: 'Dev' }]));
        const b = bots[0];
        renderTeam();
        const el = $('#bot-a'), cat = $('planet-cat', el);
        currentConversation = 'dm:a';
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c1', conversation: 'dm:a' });
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c2', conversation: 'dm:a' });
        b.state = 'working'; b.elapsed = 12; selectedBot = 'a';
        const read = () => { updateCard(b); return { state: el.dataset.state, selected: el.dataset.selected, label: $('.bot-select', el).getAttribute('aria-label'), role: $('.bot-role', el).textContent, doing: $('.info-label', el).textContent, more: $$('.live-more', el).length, cat: [cat.dataset.state, cat.dataset.expression], same: $('#bot-a') === el && $('planet-cat', el) === cat }; };
        const working = read();
        b.elapsed = 83;
        const later = read().doing;
        clearLiveCalls(b, 'dm:a');
        b.state = 'thinking'; b.summary = 'something fabricated'; b.elapsed = 0;
        const generic = read();
        b.state = 'idle'; b.summary = 'Khoảng lặng êm.'; b.elapsed = 40;
        return { working, later, generic, idle: read(), html: el.innerHTML };
    """)
    assert out["working"] == {
        "state": "working", "selected": "true", "label": "Trò chuyện với Alpha · Đang làm việc", "role": "Dev",
        "doing": "bash ×2 · 12 giây", "more": 0, "cat": ["working", "working"], "same": True,
    }
    assert out["later"] == "bash ×2 · 1:23"
    assert out["generic"]["doing"] == "Đang suy nghĩ" and out["generic"]["cat"] == ["thinking", "thinking"]
    assert out["idle"]["doing"] == "Sẵn sàng" and out["idle"]["same"] is True
    assert "fabricated" not in out["html"] and "Khoảng lặng" not in out["html"]


def test_card_answers_every_state_and_only_opens_on_a_click(node: str) -> None:
    """Every state has its label on the card and on the cat, and none of them
    opens anything by itself: only a click on the card asks the router for the
    bot, and it closes the panel first."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0], el = () => $('#bot-a');
        renderTeam();
        openTeam();
        const seen = {};
        for (const st of ['idle', 'waiting', 'thinking', 'writing', 'working', 'done', 'error', 'offline', 'confused']) {
            b.state = st; b.summary = 'muc tieu X';
            updateCard(b);
            seen[st] = { state: el().dataset.state, label: $('.info-label', el()).textContent, expected: states[st][1], cat: $('planet-cat', el()).dataset.state, summary: el().innerHTML.includes('muc tieu X') };
        }
        const quiet = { asked: ThycaRouter.dispatched.length, dialogs: $$('dialog[open]').map(d => d.id) };
        $('.bot-select', el()).click();
        return { seen, quiet, asked: ThycaRouter.dispatched, open: $('#team-dialog').open };
    """)
    for st, seen in out["seen"].items():
        assert seen["state"] == st and seen["cat"] == st, st
        assert seen["label"] == seen["expected"] != "", st
        assert seen["summary"] is False, st
    assert out["quiet"] == {"asked": 0, "dialogs": ["team-dialog"]}
    assert out["asked"] == [["selectBot", "a"]] and out["open"] is False


def test_live_preview_groups_and_legacy_finish(node: str) -> None:
    """The compact preview shows only live tool/skill calls for the exact
    window: up to two kind+name groups with xN, +extra for the rest. One
    finish removes only a unique match; ambiguous or unknown legacy finishes
    remove nothing, and tool vs skill stays distinct."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        currentConversation = 's1';
        // Two concurrent same-name calls, one tool one skill, plus others.
        liveCallStarted(b, { kind: 'tool', name: 'read', call_id: 'c1', conversation: 's1' });
        liveCallStarted(b, { kind: 'skill', name: 'read', call_id: 'c1', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c2', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'edit', call_id: 'c3', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'other', call_id: 'd1', conversation: 's-other' });
        const groups = livePreviewGroups(b, 's1');
        const preview = previewLine(b);
        const extra = livePreviewGroups(b, currentChatWindow()).extra;
        // One finish removes one colliding call; out-of-order second clears it.
        const ambiguous = liveCallFinished(b, 'c1');
        const r1 = liveCallFinished(b, 'c1', {kind: 'tool', conversation: 's1'});
        const afterOne = livePreviewGroups(b, 's1');
        const rUnknown = liveCallFinished(b, 'nope');
        liveCallFinished(b, 'c1', {kind: 'skill', conversation: 's1'});
        const afterTwo = livePreviewGroups(b, 's1');
        // Other-window calls never leak into this window's preview.
        const leaked = livePreviewGroups(b, 's1').shown.some(g => g.name === 'other');
        // Skill rows keep their kind prefix from actual event semantics.
        liveCallStarted(b, { kind: 'skill', name: 'fetch', call_id: 's9', conversation: 's1' });
        const skillPreview = previewLine(b);
        return { groups, preview, extra, ambiguous, r1kind: r1 && r1.kind,
                 afterOne: afterOne.shown.map(g => [g.kind, g.name, g.active]),
                 afterOneTotal: afterOne.total,
                 unknown: rUnknown, afterTwo: afterTwo.shown.map(g => [g.kind, g.name, g.active]),
                 afterTwoTotal: afterTwo.total,
                 leaked, windowCalls: liveCallsForWindow(b, 's1').length,
                 skillPreview };
    """)
    assert out["groups"]["total"] == 4
    assert len(out["groups"]["shown"]) == 2 and out["extra"] == 2
    assert "edit" in out["preview"] and "bash" in out["preview"]
    assert out["ambiguous"] is None
    assert out["r1kind"] == "tool"
    assert out["unknown"] is None
    assert out["leaked"] is False
    assert out["afterOneTotal"] == 3
    assert out["afterTwoTotal"] == 2
    kinds = {(k, n) for k, n, _ in out["afterTwo"]}
    assert kinds == {("tool", "bash"), ("tool", "edit")}
    assert out["windowCalls"] == 3
    assert "skill fetch" in out["skillPreview"]


def test_finish_association_is_window_and_name_exact(node: str) -> None:
    """Same public call id in two windows stays per-window, and a same-id
    different-name finish removes only its own call — out of order, with
    unknown names removing nothing."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        liveCallStarted(b, { kind: 'tool', name: 'read', call_id: 'c1', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'write', call_id: 'c1', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'write', call_id: 'c1', conversation: 's2' });
        // Out of order: the write finish in s1 removes only s1's write.
        const r1 = liveCallFinished(b, 'c1', { kind: 'tool', name: 'write', conversation: 's1' });
        const s1 = (b.liveCalls || []).filter(f => f.conversation === 's1').map(f => f.name);
        const s2 = (b.liveCalls || []).filter(f => f.conversation === 's2').map(f => f.name);
        // A named finish with no match removes nothing.
        const rUnknown = liveCallFinished(b, 'c1', { kind: 'tool', name: 'nope', conversation: 's1' });
        liveCallFinished(b, 'c1', { kind: 'tool', name: 'read', conversation: 's1' });
        const s1After = (b.liveCalls || []).filter(f => f.conversation === 's1').length;
        return { r1: r1 && r1.name, s1, s2, rUnknown, s1After,
                 s2Intact: (b.liveCalls || []).filter(f => f.conversation === 's2').map(f => f.name) };
    """)
    assert out["r1"] == "write"
    assert out["s1"] == ["read"] and out["s2"] == ["write"]
    assert out["rUnknown"] is None
    assert out["s1After"] == 0 and out["s2Intact"] == ["write"]


def test_follow_running_turn_reentry_keeps_single_subscription(node: str) -> None:
    """Re-entry retains one stream and restores deltas received off-screen."""
    out = _run(node, _CHAT_SEED + """
        let release;
        const gate = new Promise(res => { release = res; });
        let hits = 0;
        installFetch((url) => {
            if (url === '/api/bots/coder/dm/turn/stream') {
                hits++;
                return gate.then(() => ({ ok: true, status: 200, body: streamOf([]) }));
            }
            return {};
        });
        currentConversation = 'dm:coder';
        followRunningTurn('dm:coder');
        const first = runs.get('dm:coder');
        handleStreamEvent(first, { type: 'tool.started', name: 'bash', call_id: 'c1' });
        handleStreamEvent(first, { type: 'llm.content', delta: 'before' });
        currentConversation = 'dm:thyca';
        $('#message-list').innerHTML = '';
        handleStreamEvent(first, { type: 'llm.content', delta: ' away' });
        currentConversation = 'dm:coder';
        followRunningTurn('dm:coder');
        const same = runs.get('dm:coder') === first;
        const text = $('.stream-text', first.node).textContent;
        handleStreamEvent(first, { type: 'llm.content', delta: ' after' });
        const finalText = $('.stream-text', first.node).textContent;
        const ids = getBot('coder').liveCalls.map(f => f.call_id);
        const nodes = $('#message-list').children.length;
        release(); await tick(20);
        return { hits, same, text, finalText, ids, nodes, drained: runs.size === 0 };
    """)
    assert out == {"hits": 1, "same": True, "text": "before away",
                   "finalText": "before away after", "ids": ["c1"],
                   "nodes": 1, "drained": True}


def test_live_more_opens_separate_full_list(node: str) -> None:
    """The "+N việc" button opens the full live list: every kind and name with
    its count, skills told apart from tools, and focus returns to the button."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        renderTeam();
        currentConversation = 'dm:a';
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c1', conversation: 'dm:a' });
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c2', conversation: 'dm:a' });
        liveCallStarted(b, { kind: 'skill', name: 'read', call_id: 'c3', conversation: 'dm:a' });
        liveCallStarted(b, { kind: 'tool', name: 'edit', call_id: 'c4', conversation: 'dm:a' });
        b.state = 'working';
        updateCard(b);
        const more = $('#bot-a .live-more'), dialog = $('#live-list-dialog');
        more.focus();
        more.click();
        const shown = { open: dialog.open, sub: $('#live-list-sub').textContent, rows: $$('#live-list-rows li').map(li => li.textContent) };
        $('.dialog-close', dialog).focus();
        $('.dialog-close', dialog).click();
        const back = document.activeElement === more;
        clearLiveCalls(b, 'dm:a');
        openLiveList('a');
        return { label: more.textContent, says: more.getAttribute('aria-label'), shown, closed: !$('.live-more'), back, empty: $$('#live-list-rows li').map(li => li.textContent), asked: ThycaRouter.dispatched.length };
    """)
    assert out["label"] == "+1 việc" and out["says"] == "Xem toàn bộ 3 việc đang chạy của Alpha"
    assert out["shown"]["open"] is True and out["shown"]["sub"] == "Alpha · 3 nhóm việc"
    assert out["shown"]["rows"] == ["bash×2", "skill read", "edit"]
    assert out["back"] is True
    assert out["empty"] == ["Không có việc nào đang chạy."]
    assert out["asked"] == 0


def test_live_calls_never_cross_windows(node: str) -> None:
    """Live calls from another window never surface on the card, the dock or
    the live list; with no window (non-chat page) all stay empty."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        renderTeam();
        currentConversation = 'dm:a';
        b.state = 'working';
        for (const name of ['secret', 'hidden', 'private']) liveCallStarted(b, { kind: 'tool', name, call_id: name, conversation: 'dm:other' });
        const read = () => { updateCard(b); openLiveList('a'); return [previewLine(b), livePreviewGroups(b, currentChatWindow()).extra, $('.info-label', $('#bot-a')).textContent, $$('.live-more').length, $$('#live-list-rows li').map(li => li.textContent)]; };
        const here = read();
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c1', conversation: 'dm:a' });
        const own = read();
        ThycaRouter.page = 'memories';
        return { here, own, away: read(), there: liveCallsForWindow(b, 'dm:other').length };
    """)
    empty = ["", 0, "Đang làm việc", 0, ["Không có việc nào đang chạy."]]
    assert out["here"] == empty
    assert out["own"] == ["bash", 0, "bash", 0, ["bash"]]
    assert out["away"] == empty
    assert out["there"] == 3


def test_ui_never_asks_for_the_task_list() -> None:
    """Cards show live calls only. The old task pocket is gone, and the top bar
    reads a bot's work from its own address (test_webui_work.py)."""
    for script in UI.rglob("*.js"):
        assert not re.search(r"/tasks\b|\bopenBot\(|taskCache", script.read_text(encoding="utf-8")), script


def test_set_group_activity_syncs_members_and_meta(node: str) -> None:
    """setGroupActivity(group, speaker) puts the speaker forward in the group
    card, the chip and the dock, and rewrites the status; invalid input is
    rejected and null clears it all."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        groups.push({ id: 'g1', title: 'Nhóm', bots: ['thyca', 'coder'], subtitle: '2 người bạn' });
        currentConversation = groupKey('g1');
        renderTeam();
        const read = () => { const row = $('.group-card'); return {
            slots: Object.fromEntries($$('.group-slot', row).map(x => [x.dataset.memberId, x.className])),
            looks: Object.fromEntries($$('.group-slot planet-cat', row).map(x => [x.dataset.botAvatar, x.dataset.state])),
            meta: $('.group-meta', row).textContent, coordinating: row.dataset.coordinating, chip: $('.group-chip').dataset.coordinating,
            dock: { speaker: __dock.last.speaker, moods: __dock.last.team.map(x => x.mood) }, now: $('#now').lastElementChild.textContent }; };
        const bad = [setGroupActivity('nope'), setGroupActivity('g1', 'ghost')];
        const before = read(), ok = setGroupActivity('g1', 'coder'), during = read(), info = ThycaShell.getGroupActivity();
        setGroupActivity(null);
        bots[1].state = 'offline';
        return { bad, before, ok, during, info: [info.groupId, info.speaker, typeof info.startedAt], after: read(), cleared: activeGroup === null, asleep: setGroupActivity('g1', 'coder') };
    """)
    rest = {
        "slots": {"thyca": "group-slot", "coder": "group-slot"}, "looks": {"thyca": "idle", "coder": "idle"},
        "meta": "Sẵn sàng", "coordinating": "false", "chip": "false",
        "dock": {"speaker": None, "moods": ["idle", "idle"]}, "now": "Sẵn sàng",
    }
    assert out["bad"] == [False, False] and out["before"] == rest
    assert out["ok"] is True and out["info"] == ["g1", "coder", "number"]
    assert out["during"] == {
        "slots": {"thyca": "group-slot is-listener", "coder": "group-slot is-speaker"},
        "looks": {"thyca": "idle", "coder": "group"},
        "meta": "Coder đang nói", "coordinating": "true", "chip": "true",
        "dock": {"speaker": "coder", "moods": ["group", "group"]}, "now": "Coder đang nói",
    }
    assert out["after"] == rest and out["cleared"] is True
    assert out["asleep"] is False


def test_team_list_click_delegates_card_actions(node: str) -> None:
    """The team panel handles its buttons in one place: open a bot, pin it, show
    its drawer. Only opening a bot leaves the panel."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        renderTeam();
        openTeam();
        $('#bot-a .favorite').click();
        $('#bot-a .info-button').click();
        const inside = { asked: ThycaRouter.dispatched.length, team: $('#team-dialog').open, drawer: $('#bot-drawer').open, title: $('#bot-drawer-name').textContent };
        $('#bot-a .bot-select').click();
        return { inside, asked: ThycaRouter.dispatched, team: $('#team-dialog').open, fav: bots[0].favorite, aria: $('#bot-a .favorite').getAttribute('aria-pressed'), toast: $('#toast').textContent,
                 stored: JSON.parse(localStorage.getItem('thyca.favorites')) };
    """)
    assert out["inside"] == {"asked": 0, "team": True, "drawer": True, "title": "Thông tin bot"}
    assert out["asked"] == [["selectBot", "a"]] and out["team"] is False
    assert out["fav"] is True and out["aria"] == "true"
    assert "Alpha" in out["toast"]
    assert out["stored"] == ["a"]


def test_bot_shape_preference_normalizes_and_overrides(node: str) -> None:
    """localStorage `thyca.planet.<id>`, `thyca.ring.<id>`, and `thyca.moons.<id>`
    override Solar planet defaults; invalid values fall back deterministically."""
    out = _run(node, """
        localStorage.clear();
        localStorage.setItem('thyca.planet.coder', 'saturn');
        localStorage.setItem('thyca.planet.thyca', 'jupiter');
        localStorage.setItem('thyca.ring.thyca', 'on');
        localStorage.setItem('thyca.moons.coder', 'off');
        localStorage.setItem('thyca.planet.bogus', 'krypton');
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', system: true }, { id: 'coder' }, { id: 'bogus' }]));
        const [t, c, x] = bots;
        return {
            thyca: t.planet, thycaRing: t.ringEnabled,
            coder: c.planet, coderRing: c.ringEnabled, coderMoons: c.moonsEnabled,
            bogus: x.planet,
            coderHtml: avatar(c),
        };
    """)
    assert out["thyca"] == "jupiter" and out["thycaRing"] is True
    assert out["coder"] == "saturn" and out["coderRing"] is True and out["coderMoons"] is False
    assert out["bogus"] in ("sun", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto")
    assert 'data-planet="saturn"' in out["coderHtml"]
    assert 'data-moons-pref="off"' in out["coderHtml"]


def test_set_bot_shape_patches_avatars_in_place(node: str) -> None:
    """setBotPlanet/setBotRing/setBotMoons validate, persist on this device and
    patch every cat of the bot on the page without replacing the nodes; the
    dock and the bot's colours follow."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }]));
        groups.push({ id: 'g1', title: 'Nhóm', bots: ['coder'], subtitle: '' });
        renderTeam();
        const b = bots[0], own = $('#bot-coder planet-cat');
        const bad = [ThycaShell.setBotPlanet('coder', 'deathstar'), ThycaShell.setBotPlanet('ghost', 'mars'), ThycaShell.setBotPlanet('coder', ''), ThycaShell.setBotRing('coder', true)];
        const storedBefore = localStorage.getItem('thyca.planet.coder');
        const ok = [ThycaShell.setBotPlanet('coder', 'saturn'), ThycaShell.setBotRing('coder', false), ThycaShell.setBotMoons('coder', false)];
        const { id, planet, ring, moons } = __dock.last.team[0];
        const cats = () => $$('planet-cat[data-bot-avatar="coder"]').map(el => [el.closest('.group-chip') ? 'chip' : el.closest('.group-card') ? 'group' : 'card', el.dataset.planet, el.dataset.ringPref, el.dataset.moonsPref, el.dataset.state]);
        const atHome = cats(), same = $('#bot-coder planet-cat') === own;
        currentConversation = groupKey('g1');
        renderTeam();
        return {
            bad, storedBefore, ok, same, atHome, inGroup: cats(),
            stored: ['planet', 'ring', 'moons'].map(key => localStorage.getItem(`thyca.${key}.coder`)),
            bot: [b.planet, b.color, b.palette === AgentTheme.themeOf('#9e9454', 'light')],
            dock: { id, planet, ring, moons },
        };
    """)
    assert out["bad"] == [False, False, False, False], "the Earth takes no ring"
    assert out["storedBefore"] is None
    assert out["ok"] == [True, True, True] and out["same"] is True
    assert out["stored"] == ["saturn", "off", "off"]
    assert out["bot"] == ["saturn", "#9e9454", True]
    assert out["atHome"] == [["chip", "saturn", "off", "off", "idle"], ["card", "saturn", "off", "off", "idle"]]
    assert sorted(out["inGroup"]) == [[place, "saturn", "off", "off", "idle"] for place in ("card", "chip", "group")]
    assert out["dock"] == {"id": "coder", "planet": "saturn", "ring": False, "moons": False}


def test_expression_studio_shape_picker(node: str) -> None:
    """The studio offers the 10 planets, a tile for every state and extra mood,
    and every scene; picking Saturn is kept and turns its ring switch on. A
    scene whose cast is missing cannot be picked."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }]));
        __dock.unable.add('comet');
        openExpressionStudio('coder');
        const all = (box, key) => $$(`#${box} button`).map(el => el.dataset[key]);
        const read = () => ({ pressed: $$('#planet-picker [aria-pressed="true"]').map(el => el.dataset.planetChoice), ring: [$('#studio-ring-toggle').checked, $('#studio-ring-toggle').disabled], moons: [$('#studio-moons-toggle').checked, $('#studio-moons-toggle').disabled], portrait: $('#lab-portrait planet-cat').dataset.planet, name: $('#lab-bot-name').textContent });
        const lists = { planets: all('planet-picker', 'planetChoice'), states: [...all('expression-grid', 'expression'), ...all('expression-extras', 'expression')], moods: all('expression-moods', 'mood'), scenes: all('scene-grid', 'scene'), off: $$('#scene-grid button[disabled]').map(el => el.dataset.scene) };
        const before = read();
        $('#planet-picker [data-planet-choice="saturn"]').click();
        const after = read();
        $('#studio-ring-toggle').click();
        const bare = read();
        $('#scene-tab').click();
        const tab = [$('#lifecycle-panel').hidden, $('#scene-panel').hidden];
        $('#scene-grid [data-scene="yawn"]').click();
        return { lists, before, after, bare, tab, stored: [localStorage.getItem('thyca.planet.coder'), localStorage.getItem('thyca.ring.coder')], known: Object.keys(SCENES), open: $('#expressions-dialog').open, played: __dock.calls('play') };
    """)
    lists = out["lists"]
    assert lists["planets"] == ["sun", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
    assert lists["states"] == ["idle", "waiting", "thinking", "writing", "working", "done", "error", "offline", "mention", "confused", "group"]
    assert lists["moods"] == ["love", "cold", "scared", "angry", "dizzy", "yawn"]
    assert lists["scenes"] == out["known"] and len(lists["scenes"]) == 14 and lists["off"] == ["comet"]
    assert out["before"] == {"pressed": ["earth"], "ring": [False, True], "moons": [True, False], "portrait": "earth", "name": "Coder · Trái Đất"}
    assert out["after"] == {"pressed": ["saturn"], "ring": [True, False], "moons": [True, False], "portrait": "saturn", "name": "Coder · Sao Thổ"}
    assert out["bare"]["ring"] == [False, False]
    assert out["stored"] == ["saturn", "off"]
    assert out["tab"] == [True, False]
    assert out["open"] is False and out["played"] == [["yawn"]]


def test_studio_never_disturbs_a_running_turn(node: str) -> None:
    """The studio shows looks on the bot's own cat. It asks to stop the running
    answer first, and closing it returns the bot to rest only when the studio
    itself had changed the state."""
    out = _run(node, _CHAT_SEED + r"""
        openExpressionStudio('coder');
        $('#expression-grid [data-expression="thinking"]').click();
        const staged = [bots[1].state, $('#lab-state').textContent, $('#lab-stop').hidden];
        $('#expressions-dialog').close();
        const rested = bots[1].state;
        openExpressionStudio('coder');
        $('#expression-moods [data-mood="love"]').click();
        const mood = [bots[1].state, $('#lab-portrait planet-cat').dataset.expression, $('#lab-state').textContent, $$('#expressions-dialog [aria-pressed="true"]').filter(el => el.classList.contains('expression-tile')).map(el => el.dataset.mood)];
        runs.set('dm:coder', { botId: 'coder', conversationId: 'dm:coder', node: null, timers: [], tools: [] });
        run = runs.get('dm:coder');
        setState('coder', 'working');
        $('#expression-grid [data-expression="done"]').click();
        const refused = [bots[1].state, $('#toast').textContent];
        $('#expressions-dialog').close();
        return { staged, rested, mood, refused, still: bots[1].state };
    """)
    assert out["staged"] == ["thinking", "Đang suy nghĩ", True]
    assert out["rested"] == "idle"
    assert out["mood"] == ["idle", "love", "Yêu thích", ["love"]]
    assert out["refused"][0] == "working" and "Dừng lượt trả lời" in out["refused"][1]
    assert out["still"] == "working"


def test_expression_dialog_markup() -> None:
    """The page ships one studio: planet picker, ring and moon switches, tiles
    for states and moods, the group preview and the scene list."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    studio = html.split('id="expressions-dialog"', 1)[1].split("</dialog>", 1)[0]
    for did in ("studio-title", "expression-bot", "planet-picker", "studio-ring-toggle", "studio-moons-toggle",
                "work-tab", "scene-tab", "lifecycle-panel", "scene-panel", "expression-grid", "expression-extras",
                "expression-moods", "scene-grid", "group-preview", "group-preview-members", "lab-portrait",
                "lab-play", "lab-replay", "lab-stop", "comic-auto-toggle", "comic-captions-toggle"):
        assert studio.count(f'id="{did}"') == 1 == html.count(f'id="{did}"'), did
    css = STUDIO_CSS.read_text(encoding="utf-8")
    assert ".planet-picker{" in css and ".expression-tile{" in css


def test_system_bot_star_is_permanent(node: str) -> None:
    """Thyca is the main bot: normalizeBot stars it by default, its card
    renders the star disabled with the system label, and a favorite click
    (or a stale stored preference) can never unstar it. Other bots keep
    their stored star state across normalization."""
    out = _run(node, """
        localStorage.clear();
        localStorage.setItem('thyca.favorites', JSON.stringify(['helper']));
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'helper', name: 'Helper' },
            { id: 'other', name: 'Other' },
        ]));
        renderTeam();
        const star = id => { const el = $(`#bot-${id} .favorite`); return [el.disabled, el.getAttribute('aria-pressed'), el.getAttribute('aria-label')]; };
        const before = ['thyca', 'helper', 'other'].map(star);
        $('#bot-thyca .favorite').click();
        updateCards();
        return { before, after: star('thyca'), favorites: bots.map(b => b.favorite), stored: JSON.parse(localStorage.getItem('thyca.favorites')) };
    """)
    system = [True, "true", "Bot hệ thống Thyca — luôn được ghim"]
    assert out["before"] == [system, [False, "true", "Bỏ ghim Helper"], [False, "false", "Ghim Other lên đầu"]]
    assert out["after"] == system
    assert out["favorites"] == [True, True, False]
    assert out["stored"] == ["helper"]


def test_group_list_click_loads_conversation(node: str) -> None:
    """Clicking a group in the panel or its chip opens the group conversation
    with its first member that is awake; an empty group opens nothing."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca' }, { id: 'coder' }]));
        const id = 'group-11111111111111111111111111111111';
        groups.push({ id, title: 'Hội thoại chung', bots: ['coder', 'thyca'], subtitle: 'x' }, { id: 'g-empty', title: 'Trống', bots: [], subtitle: '' });
        renderTeam();
        openTeam();
        $(`[data-group="${id}"] .bot-select`).click();
        const open = $('#team-dialog').open;
        bots[1].state = 'offline';
        $(`.group-chip[data-group-id="${id}"]`).click();
        $('[data-group="g-empty"] .bot-select').click();
        return { asked: ThycaRouter.dispatched, open };
    """)
    key = "group:group-11111111111111111111111111111111"
    assert out["asked"] == [["loadConversation", key, "coder"], ["loadConversation", key, "thyca"]]
    assert out["open"] is False


def test_shared_picker_opens_prefilled_group_dialog(node: str) -> None:
    """#team-shared-create fills #group-options with a checked row per bot and
    shows the dialog."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A', role: 'R1' }, { id: 'b', name: 'B', role: 'R2' }]));
        $('#team-shared-create').click();
        return { open: $('#group-dialog').open, rows: $$('#group-options label.check-row').map(row => { const box = $('input[name=bots]', row); return [box.value, box.checked, $('planet-cat', row).dataset.botAvatar, $('b', row).textContent, $('small', row).textContent]; }) };
    """)
    assert out["open"] is True
    assert out["rows"] == [["a", True, "a", "A", "R1"], ["b", True, "b", "B", "R2"]]


def test_group_form_submit_creates_and_opens_group(node: str) -> None:
    """The group form requires >=2 members and a non-blank name; it POSTs the
    picked bots with the trimmed title, refreshes conversations, opens the new
    group and confirms via toast. A blank name is refused."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }, { id: 'b' }, { id: 'c' }]));
        const opened = [], id = 'group-11111111111111111111111111111111';
        globalThis.loadConversation = async (key, bot) => opened.push([key, bot]);
        const calls = installFetch((url, opts) => {
            if (url === '/api/groups' && opts.method === 'POST') return { group_id: id, kind: 'group' };
            if (url === '/api/conversations') return { conversations: [{ group_id: id, kind: 'group', title: 'Dọn trang', bots: ['a', 'b'] }] };
            return {};
        });
        const posted = () => calls.filter(([url]) => url === '/api/groups').map(([, options]) => JSON.parse(options.body));
        const form = $('#group-form'), box = who => $(`#group-options input[value="${who}"]`), send = () => Promise.all(form.requestSubmit().results);
        $('#group-new').click();
        box('b').click(); box('c').click();
        $('#group-name').value = 'Dọn trang';
        await send();
        const tooFew = { toast: $('#toast').textContent, posted: posted().length, open: $('#group-dialog').open };
        box('b').click();
        $('#group-name').value = '   ';
        await send();
        const blank = { toast: $('#toast').textContent, posted: posted().length, open: $('#group-dialog').open, focus: document.activeElement.id };
        $('#group-name').value = '  Dọn trang  ';
        await send();
        const named = { opened: [...opened], dialogs: $$('dialog[open]').length, toast: $('#toast').textContent, groups: groups.map(g => g.id), card: Boolean($(`[data-group="${id}"]`)), required: $('#group-name').getAttribute('required') !== null };
        $('#group-new').click();
        const again = $$('#group-options input').map(el => el.checked);
        return { tooFew, blank, named, again, posted: posted(), resetName: $('#group-name').value };
    """)
    key = "group:group-11111111111111111111111111111111"
    assert "ít nhất hai bot" in out["tooFew"]["toast"]
    assert out["tooFew"]["posted"] == 0 and out["tooFew"]["open"] is True
    assert out["blank"] == {"toast": "Đặt tên cho nhóm trước đã.", "posted": 0, "open": True, "focus": "group-name"}
    assert out["named"] == {
        "opened": [[key, "a"]], "dialogs": 0, "toast": "Đã tạo nhóm Dọn trang.",
        "groups": ["group-11111111111111111111111111111111"], "card": True, "required": True,
    }
    assert out["again"] == [True, True, True] and out["resetName"] == ""
    assert out["posted"] == [{"bots": ["a", "b"], "title": "Dọn trang"}]

def test_open_info_renders_identity_and_conversation_index(node: str) -> None:
    """openInfo fills the drawer with who the bot is, its facts/tools/context
    plus the bot's conversation list, in the bot's own colours."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha', role: 'Lead' }]));
        bots[0].conversations = [['s1', 'Phiên 1', 'Hôm nay · 2 lượt'], ['s2', 'Phiên 2', '']];
        openInfo('a');
        const body = $('#bot-drawer-body');
        return {
            open: $('#bot-drawer').open, name: $('#bot-drawer-name').textContent, sub: $('#bot-drawer-subtitle').textContent,
            who: [$('.info-lockup h3', body).textContent, $('.info-lockup p', body).textContent, $('.info-lockup planet-cat', body).dataset.still],
            titles: $$('.info-section-title', body).map(el => el.textContent),
            sessions: $$('.info-session', body).map(el => [el.dataset.conversation, el.dataset.bot, el.firstElementChild.textContent, el.lastElementChild.textContent]),
            facts: Boolean($('.capabilities', body)), meter: Boolean($('.ctx-meter[data-drawer-context]', body)),
            painted: $('#bot-drawer').style.getPropertyValue('--fill') === bots[0].palette.fill,
        };
    """)
    assert out["open"] is True and out["name"] == "Thông tin bot" and out["sub"] == "Lead"
    assert out["who"] == ["Alpha", "Sẵn sàng", "false"]
    assert out["titles"] == ["Công cụ đang dùng", "Ngữ cảnh", "Những cuộc trò chuyện"]
    assert out["sessions"] == [["s1", "a", "Phiên 1", "Hôm nay · 2 lượt"], ["s2", "a", "Phiên 2", ""]]
    assert out["facts"] is True and out["meter"] is True and out["painted"] is True


def test_capabilities_facts_are_honest_when_empty(node: str) -> None:
    """Empty tool lists render 'Không có công cụ nào.'; missing facts are
    dropped; model/bash/memory/system render as Vietnamese labels."""
    out = _run(node, r"""
        bots.length = 0;
        const full = normalizeBot({
            id: 'a', role: 'Lead', system: true, bash: 'ask',
            model: { id: 'm1', thinking: 'high' }, schedule: '30 8 * * 1',
            memory: { read: true, write: true },
            skills: ['search'], tools: [{ name: 'bash', description: 'run' }],
        }, 0);
        const bare = normalizeBot({ id: 'b' }, 1);
        return { full: capabilitiesHtml(full), bare: capabilitiesHtml(bare) };
    """)
    full = out["full"]
    for needle in ("search", "Vai trò", "Lead", "m1 · suy nghĩ high",
                   "Hỏi trước khi chạy lệnh", "đọc + ghi", "Thứ Hai lúc 8:30", "Bot hệ thống",
                   'class="tool-chip"', "bash"):
        assert needle in full
    bare = out["bare"]
    assert "Không có công cụ nào." in bare
    assert "Vai trò" not in bare and "Model" not in bare
    assert "Bot tùy chỉnh" in bare


def test_drawer_context_meter_fills_and_bands(node: str) -> None:
    """fillDrawerContext reads dm + operations and paints the ctx-bar band:
    ok < 80%, warn >= 80%, danger >= 95%, with a token title."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }]));
        openInfo('a', true);                                   // builds the meter slot
        installFetch((url) =>
            url === '/api/bots/a/dm' ? { kind: 'dm', bot_id: 'a' }
            : url === '/api/bots/a/dm/operations' ? { context: { ratio: 0.83, estimated_tokens: 8300, context_tokens: 10000 } }
            : {});
        await fillDrawerContext(bots[0]);
        const slot = $('#bot-drawer-body [data-drawer-context]');
        const bar = slot.querySelector('.ctx-bar');
        return { cls: bar.className, width: bar.style.width || bar.attributes.style, title: slot.title };
    """)
    assert out["cls"] == "ctx-bar ctx-warn"
    assert out["width"] == "83%"
    assert "8.300 / 10.000 token" in out["title"] and "83%" in out["title"]


def test_drawer_context_drops_stale_slot_and_survives_errors(node: str) -> None:
    """The document.contains(slot) guard keeps a replaced drawer body from
    being painted; fetch failures leave the meter empty rather than lying."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }]));
        openInfo('a', true);
        const slot = $('#bot-drawer-body [data-drawer-context]');
        slot.remove();                                          // detached before answers land
        installFetch((url) =>
            url === '/api/bots/a/dm' ? { kind: 'dm', bot_id: 'a' }
            : url === '/api/bots/a/dm/operations' ? { context: { ratio: 0.5 } } : {});
        await fillDrawerContext(bots[0]);                       // must not throw
        const staleSafe = slot.querySelector('.ctx-bar').className === 'ctx-bar';
        // failure path: dm fetch rejects -> silent catch, meter stays empty
        const body = $('#bot-drawer-body');
        body.innerHTML = capabilitiesHtml(bots[0]);
        const slot2 = $('#bot-drawer-body [data-drawer-context]');
        globalThis.fetch = async () => ({ ok: false, status: 500, json: async () => ({ error: 'x' }) });
        await fillDrawerContext(bots[0]);
        return { staleSafe, afterError: slot2.querySelector('.ctx-bar').className };
    """)
    assert out["staleSafe"] is True
    assert out["afterError"] == "ctx-bar"


def test_drawer_buttons_route_and_leave_the_panel(node: str) -> None:
    """A conversation in the drawer asks the open page for it, the profile
    button goes to that bot's profile; both close the drawer and the panel."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a b', name: 'A' }]));
        bots[0].conversations = [['s1', 'Phiên 1', 'x']];
        renderTeam();
        const press = selector => { openTeam(); openInfo('a b'); $(selector, $('#bot-drawer-body')).click(); return $$('dialog[open]').length; };
        const open = [press('.info-session'), press('.info-profile-btn')];
        return { open, asked: ThycaRouter.dispatched, went: ThycaRouter.navigated };
    """)
    assert out["open"] == [0, 0]
    assert out["asked"] == [["loadConversation", "s1", "a b"]]
    assert out["went"] == [["profile", {"search": "?bot=a%20b", "hash": ""}]]


def test_shell_markup_top_bar_menu_and_dialogs(node: str) -> None:
    """The page has one bar on top (team, now, dock, work button and menu), two
    side columns beside the sheet for groups and work, and the menu holds the
    pages, the vault, the two switches and the version."""
    out = _run(node, r"""
        const attrs = (selector, ...names) => names.map(name => $(selector).getAttribute(name));
        return {
            bar: $('header.sky').children.map(el => el.id || el.className), start: $('.sky-start').children.map(el => el.id), end: $$('.sky-tools>*,.sky-end>[id]').map(el => el.id),
            work: [...attrs('#work-open', 'type', 'aria-haspopup'), $('#work-open').hidden],
            side: [$('#group-side').contains($('#group-chips')), $('#group-side').contains($('#group-latest')), $('#group-side').contains($('#group-new')), $('#work-side').contains($('#work-side-body'))],
            team: attrs('#team-open', 'type', 'aria-haspopup'), menu: attrs('#menu-open', 'type', 'popovertarget', 'aria-label'), dock: attrs('#dock', 'aria-label'),
            links: $$('#page-links a').map(el => [el.dataset.pageLink, el.textContent, el.getAttribute('href')]), pages: SHELL_PAGES.map(p => p[0]),
            rows: $$('#menu .menu-row').map(el => [el.id, el.getAttribute('role'), el.textContent.trim()]), popover: $('#menu').hasAttribute('popover'),
            version: $('#menu .version').textContent, host: $('#thyca-page-host').tag,
            dialogs: $$('dialog').map(el => [el.id, Boolean($('.dialog-close', el)), Boolean($('#' + el.getAttribute('aria-labelledby')))]),
            closes: $$('.dialog-close').every(el => el.type === 'button' && el.getAttribute('aria-label') === 'Đóng'),
            live: [attrs('#announcer', 'aria-live'), attrs('#toast', 'role')],
        };
    """)
    assert out["bar"] == ["sky-start", "now", "dock", "sky-end"] and out["start"] == ["team-open"]
    assert out["end"] == ["work-open", "menu-open"] and out["work"] == ["button", "dialog", True] and out["side"] == [True] * 4
    assert out["team"] == ["button", "dialog"] and out["menu"] == ["button", "menu", "Mở điều hướng"]
    assert out["dock"] == ["Bot trong đội"] and out["host"] == "main"
    assert out["pages"] == ["chat", "memories", "profile", "provider", "dashboard"]
    assert [link[:2] for link in out["links"]] == [
        ["chat", "Trò chuyện"], ["memories", "Nhật ký"], ["profile", "Hồ sơ"], ["provider", "Provider"], ["dashboard", "Sử dụng"],
    ]
    assert all(link[2] == f"../{link[0]}/index.html" for link in out["links"])
    assert out["rows"] == [["vault-open-btn", None, "Két bảo mật"], ["theme-toggle", "switch", "Giao diện tối"], ["menu-shows", "switch", "Diễn khi rảnh"]]
    assert out["popover"] is True and out["version"] == "thycav0.91.0.dev0"
    assert {d[0] for d in out["dialogs"]} == {
        "vault-dialog", "expressions-dialog", "bot-drawer", "exchange-modal", "group-dialog", "team-dialog", "live-list-dialog",
        "work-dialog",
    }
    assert all(close and titled for _, close, titled in out["dialogs"]) and out["closes"] is True
    assert out["live"] == [["polite"], ["status"]]
    html = INDEX_HTML.read_text(encoding="utf-8")
    for gone in ("chat-sidebar", "nav-sidebar", "sidebar-toggle", "nav-toggle", "rail-avatar-list", "mobile-overlay",
                 "wing-footer", "run-demo", "settings-dialog", "prototype-badge", "splitter", "work-chips"):
        assert gone not in html, gone

def test_boot_shell_fills_the_shared_dom(node: str) -> None:
    """bootShell loads the roster once and shows it in the panel, on the dock,
    in the count and in the studio's bot list; a conversation list that fails
    to load does not stop it."""
    out = _run(node, """
        const calls = installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }] }
            : new Error('no conversations'));
        await bootShell();
        return { urls: calls.map(c => c[0]), cards: $$('#team-bot-list .bot-card').map(el => el.dataset.botId), count: $('.bot-count').textContent,
                 dock: __dock.last.team.map(x => x.name), studio: $('#expression-bot').options.map(o => [o.value, o.textContent]), now: $('#now').children.map(el => el.textContent) };
    """)
    assert out["urls"] == ["/api/bots", "/api/conversations"]
    assert out["cards"] == ["a", "b"] and out["count"] == "2 người bạn"
    assert out["dock"] == ["Alpha", "Beta"]
    assert out["studio"] == [["a", "Alpha"], ["b", "Beta"]]
    assert out["now"] == ["Alpha", ""]


def test_picking_a_bot_asks_the_open_page(node: str) -> None:
    """A cat on the dock opens its bot through the router. The chosen one again
    plays its own scene on the chat page and clears the filter on any other
    page; while setup is not finished nothing happens."""
    out = _run(node, """
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }]));
        currentConversation = 'dm:a'; selectedBot = 'a';
        renderTeam();
        const pick = __dock.hooks.onPick, seen = {};
        pick('b');
        pick('a');
        seen.chat = { asked: [...ThycaRouter.dispatched], played: __dock.calls('perform'), view: [__dock.last.chosen, __dock.last.performs] };
        ThycaRouter.dispatched.length = 0;
        Object.assign(ThycaRouter, { page: 'memories', highlighted: 'a' });
        syncDock();
        seen.view = [__dock.last.chosen, __dock.last.performs];
        pick('a');
        pick('b');
        renderTeam();
        openTeam();
        $('#bot-a .bot-select').click();
        ThycaRouter.setup = 'required';
        pick('b');
        openTeam();
        return { ...seen, page: { asked: ThycaRouter.dispatched, played: __dock.calls('perform').length }, locked: $('#team-dialog').open };
    """)
    assert out["chat"] == {"asked": [["selectBot", "b"]], "played": [["a"]], "view": [["a"], True]}
    assert out["view"] == [["a"], False]
    assert out["page"] == {"asked": [["selectBot", ""], ["selectBot", "b"], ["selectBot", ""]], "played": 1}
    assert out["locked"] is False


def test_handle_event_maps_lifecycle_and_respects_guards(node: str) -> None:
    """handleEvent maps backend event types to seal states; offline blocks all
    but connection.restored, error blocks resuming llm/tool events."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }]));
        const b = bots[0];
        const seq = [];
        for (const t of ['turn.accepted', 'llm.started', 'tool.started', 'llm.content', 'turn.completed']) {
            handleEvent('a', t, { delta: 'x' });
            seq.push(b.state);
        }
        setState('a', 'idle', '', 0);
        b.state = 'offline';
        const blocked = [handleEvent('a', 'llm.started'), handleEvent('a', 'connection.restored'), b.state];
        b.state = 'error';
        const gated = handleEvent('a', 'llm.content', { delta: 'x' });
        const errorMention = handleEvent('a', 'bot.mentioned');
        b.state = 'idle';
        const mentioned = handleEvent('a', 'bot.mentioned');
        const unknown = handleEvent('a', 'no.such');
        return { seq, blocked, gated, errorMention, mentioned, unknown };
    """)
    assert out["seq"] == ["waiting", "thinking", "working", "writing", "done"]
    assert out["blocked"] == [False, True, "idle"]
    assert out["gated"] is False
    assert out["errorMention"] is False
    assert out["mentioned"] is True
    assert out["unknown"] is False


def test_reduced_motion_and_shell_adapter(node: str) -> None:
    """The reduce-motion preference stops page and cat motion together and is
    kept; ThycaShell exposes the shared planet/state adapter surface."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', avatar: 'mars', tint: 'accent' }]));
        renderTeam();
        const motion = () => [motionPaused, document.body.classList.contains('motion-paused'), Kit.Motion.still, JSON.parse(localStorage.getItem('thyca.ui.preferences'))?.reduceMotion ?? null];
        const start = motion();
        setPrefs({ reduceMotion: true });
        const on = motion();
        setPrefs({ reduceMotion: false });
        const off = motion();
        const planetOk = ThycaShell.setBotPlanet('a', 'earth');
        const planetBad = ThycaShell.setBotPlanet('a', 'nibiru');
        return {
            start, on, off,
            surface: Object.keys(ThycaShell).sort(),
            planetOk, planetBad,
            storedPlanet: localStorage.getItem('thyca.planet.a'),
            painted: bots[0].color,
            state0: ThycaShell.getState()[0],
        };
    """)
    assert out["start"] == [False, False, False, None]
    assert out["on"] == [True, True, True, True]
    assert out["off"] == [False, False, False, False]
    assert out["surface"] == sorted([
        "setState", "mention", "handleEvent", "setGroupActivity", "setPeerExchange", "setIdleOptions", "setBotPlanet",
        "setBotRing", "setBotMoons", "getIdleOptions", "playScene", "setTheme", "getTheme", "getPeerExchange", "getState", "getGroupActivity",
    ])
    assert out["planetOk"] is True and out["planetBad"] is False
    assert out["storedPlanet"] == "earth" and out["painted"] == "#4a9874"
    assert out["state0"] == {"id": "a", "state": "idle", "expression": "idle", "color": "#4a9874", "planet": "earth", "ringEnabled": False, "moonsEnabled": True, "elapsed": 0}


_CHAT_SEED = """
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        renderTeam();
        currentConversation = 'dm:coder'; selectedBot = 'coder';
"""

_APP_SEED = "await tick();" + _CHAT_SEED


def test_send_turn_streams_and_finishes(node: str) -> None:
    """sendTurn posts the turn, echoes the user message, drives the running
    node through the stream phases and re-renders the transcript on
    turn.completed — the bot lands on done. Sending opens nothing by itself;
    live calls clear at the terminal event."""
    out = _run(node, _CHAT_SEED + """
        installFetch((url, opts) => {
            if (url === '/api/bots/coder/dm/turn/stream' && opts.method === 'POST') {
                return { ok: true, status: 200, body: streamOf([
                    { type: 'turn.accepted' },
                    { type: 'llm.started' },
                    { type: 'tool.started', name: 'bash', call_id: 'c1' },
                    { type: 'tool.finished', name: 'bash', call_id: 'c1' },
                    { type: 'llm.content', delta: 'Chào ' },
                    { type: 'llm.content', delta: 'bạn!' },
                    { type: 'llm.finished' },
                    { type: 'turn.completed', detail: {
                        title: 'Chào',
                        messages: [
                            { role: 'user', content: 'hi', ts: 1 },
                            { role: 'assistant', content: 'Chào bạn!', ts: 2, meta: { bot_id: 'coder' } },
                        ] },
                    },
                ]) };
            }
            if (url === '/api/conversations') return { conversations: [] };
            return {};
        });
        const ok = await sendTurn('hi', 'coder');
        const list = $('#message-list');
        return {
            ok,
            state: bots[1].state,
            live: (bots[1].liveCalls || []).map(f => [f.kind, f.name, f.call_id]),
            preview: previewLine(bots[1]),
            opened: [$$('dialog[open]').length, ThycaRouter.dispatched.length],
            runsEmpty: runs.size === 0,
            html: list.innerHTML,
            children: list.children.length,
            announced: $('#announcer').textContent,
            busyOff: $('#send-message').hidden === false && $('#stop-button').hidden === true,
        };
    """)
    assert out["ok"] is True
    assert out["state"] == "done"
    assert out["runsEmpty"] is True
    assert out["live"] == []
    assert out["preview"] == ""
    assert out["opened"] == [0, 0]
    assert 'class="message-user"' in out["html"] and "<p>hi</p>" in out["html"]
    assert 'class="message-assistant"' in out["html"] and "Coder" in out["html"]
    assert "Chào" in out["html"]
    assert "Coder" in out["announced"] and "hoàn tất" in out["announced"]
    assert out["busyOff"] is True


def test_send_turn_guards_busy_offline_and_missing(node: str) -> None:
    """sendTurn refuses when a run is in-flight, the conversation is empty, or the
    bot is offline (toasting instead); an unknown bot id falls back to the
    first roster entry — sendTurn's contract is getBot(botId) || bots[0]."""
    out = _run(node, _CHAT_SEED + """
        runs.set('dm:coder', { botId: 'coder', conversationId: 'dm:coder', node: null, timers: [], tools: [] });
        const busyGuard = await sendTurn('x', 'coder');
        runs.clear();
        const noSession = await (async () => { currentConversation = ''; const r = await sendTurn('x'); currentConversation = 'dm:coder'; return r; })();
        const fallback = await sendTurn('x', 'ghost');       // routes to bots[0]
        runs.clear();
        bots[1].state = 'offline';
        const offline = await sendTurn('x', 'coder');
        return { busyGuard, noSession, fallback, fallbackBot: bots[0].id,
                 offline, toast: $('#toast').textContent };
    """)
    assert out == {
        "busyGuard": False, "noSession": False,
        "fallback": True, "fallbackBot": "thyca",
        "offline": False, "toast": "Coder đang offline. Khôi phục kết nối trước khi gửi.",
    }


def test_stream_events_drive_live_calls_and_stream_text(node: str) -> None:
    """handleStreamEvent maps tool/skill started/finished onto the live-call
    identity (kind from event semantics, FIFO finish, skill distinct from
    tool) and llm.content onto the live stream-text node; thinking deltas
    change state only and never invent preview rows."""
    out = _run(node, _CHAT_SEED + """
        const list = $('#message-list');
        const node = document.createElement('article');
        node.innerHTML = '<header class="message-byline"><span>Coder</span><time>x</time></header><div class="live-copy"><p class="live-message">…</p></div>';
        list.appendChild(node);
        const token = { botId: 'coder', conversationId: 'dm:coder', node, timers: [], tools: [], start: Date.now(), phase: 'waiting' };
        runs.set('dm:coder', token);
        for (const ev of [
            { type: 'llm.started' }, { type: 'llm.thinking' }, { type: 'llm.finished' },
            { type: 'llm.thinking' },                       // no preview row: thinking is not a task
            { type: 'tool.started', name: 'bash', call_id: 'c1' },
            { type: 'skill.started', name: 'bash', call_id: 'c1' },
            { type: 'tool.started', name: 'bash', call_id: 'c2' },
            { type: 'tool.finished', name: 'bash', call_id: 'c9' },  // unknown: removes nothing
            { type: 'tool.finished', name: 'bash', call_id: 'c1' },  // FIFO: first colliding call
            { type: 'llm.content', delta: 'Chữ ' }, { type: 'llm.content', delta: 'đang chảy' },
        ]) handleStreamEvent(token, ev);
        const b = bots[1];
        return {
            phase: token.phase,
            state: b.state,
            live: (b.liveCalls || []).map(f => [f.kind, f.name, f.call_id]),
            preview: previewLine(b),
            groups: livePreviewGroups(b, 'dm:coder'),
            byline: $('.message-byline time', node).textContent,
            stream: $('.stream-text', node).textContent,
            caret: node.querySelectorAll('.streaming-caret').length,
            tokenTools: token.tools,
        };
    """)
    assert out["phase"] == "writing" and out["state"] == "writing"
    remaining = {(k, n, c) for k, n, c in out["live"]}
    assert remaining == {("skill", "bash", "c1"), ("tool", "bash", "c2")}
    assert out["groups"]["total"] == 2
    assert "bash" in out["preview"]
    assert out["byline"] == "đang viết"
    assert out["stream"] == "Chữ đang chảy"
    assert out["tokenTools"] == ["bash", "bash", "bash"]


def test_stream_events_insert_paragraph_break_between_llm_rounds(node: str) -> None:
    out = _run(node, _CHAT_SEED + """
        const list = $('#message-list');
        const node = document.createElement('article');
        node.innerHTML = '<header class="message-byline"><span>Coder</span><time>x</time></header><div class="live-copy"><p class="live-message">…</p></div>';
        list.appendChild(node);
        const token = { botId: 'coder', conversationId: 'dm:coder', node, timers: [], tools: [], start: Date.now(), phase: 'waiting' };
        runs.set('dm:coder', token);
        for (const ev of [
            { type: 'llm.started' },
            { type: 'llm.content', delta: 'Đang kiểm tra...' },
            { type: 'llm.finished' },
            { type: 'tool.started', name: 'bash', call_id: 'c1' },
            { type: 'tool.finished', name: 'bash', call_id: 'c1' },
            { type: 'llm.started' },
            { type: 'llm.content', delta: 'Xong rồi.' },
        ]) handleStreamEvent(token, ev);
        return {
            mdBuf: token.mdBuf,
            needRoundBreak: !!token.needRoundBreak,
        };
    """)
    assert out["mdBuf"] == "Đang kiểm tra...\n\nXong rồi."
    assert out["needRoundBreak"] is False


def test_turn_terminal_events_cancel_and_fail(node: str) -> None:
    """turn.cancelled leaves an interruption note + 'đã dừng' byline and lands
    the bot on idle; turn.failed lands on error with the server message."""
    out = _run(node, _CHAT_SEED + """
        const mk = () => {
            const node = document.createElement('article');
            node.innerHTML = '<header class="message-byline"><time>x</time></header><div class="live-copy"><span class="streaming-caret"></span></div>';
            $('#message-list').appendChild(node);
            return { botId: 'coder', conversationId: 'dm:coder', node, timers: [], tools: [], start: Date.now(), phase: 'writing' };
        };
        installFetch((url) => url === '/api/conversations' ? { conversations: [] } : {});
        const t1 = mk(); runs.set('dm:coder', t1);
        handleStreamEvent(t1, { type: 'turn.cancelled' });
        const cancelled = {
            state: bots[1].state, byline: $('.message-byline time', t1.node).textContent,
            note: $('.stream-interruption', t1.node).textContent,
            caret: t1.node.querySelectorAll('.streaming-caret').length, runs: runs.size,
        };
        const t2 = mk(); runs.set('dm:coder', t2);
        handleStreamEvent(t2, { type: 'turn.failed', message: 'model chết' });
        return { cancelled, failed: { state: bots[1].state, note: $('.stream-interruption', t2.node).textContent } };
    """)
    c = out["cancelled"]
    assert c == {
        "state": "idle", "byline": "đã dừng",
        "note": "Đã dừng lượt trả lời.", "caret": 0, "runs": 0,
    }
    assert out["failed"]["state"] == "error"
    assert out["failed"]["note"] == "model chết"


def test_send_turn_http_error_cancels_and_marks_error(node: str) -> None:
    """A non-2xx stream response surfaces as a cancelled turn, an error seal
    and a 'gặp lỗi' interruption note."""
    out = _run(node, _CHAT_SEED + """
        installFetch((url, opts) =>
            url === '/api/bots/coder/dm/turn/stream'
                ? { ok: false, status: 503, json: async () => ({ error: 'bận' }) }
                : url === '/api/conversations' ? { conversations: [] } : {});
        await sendTurn('hi', 'coder');
        const node = $('#message-list').children.at(-1);
        return {
            state: bots[1].state,
            note: node ? $('.stream-interruption', node).textContent : '',
            runs: runs.size,
        };
    """)
    assert out["state"] == "error"
    assert "Lượt trả lời gặp lỗi" in out["note"] and "bận" in out["note"]
    assert out["runs"] == 0


def test_stop_run_posts_cancel_and_falls_back_locally(node: str) -> None:
    """stopRun POSTs turn/cancel; when the request fails it cancels locally
    with the 'đã dừng' copy."""
    out = _run(node, _CHAT_SEED + """
        const node = document.createElement('article');
        node.innerHTML = '<header class="message-byline"><time>x</time></header><div class="live-copy"></div>';
        $('#message-list').appendChild(node);
        const token = { botId: 'coder', conversationId: 'dm:coder', node, timers: [], tools: [], start: Date.now(), phase: 'thinking' };
        runs.set('dm:coder', token);
        const calls = installFetch((url, opts) => {
            if (url.endsWith('/turn/cancel')) return {};
            if (url === '/api/conversations') return { conversations: [] };
            return {};
        });
        const ok = await stopRun();
        const posted = calls.filter(c => c[0].endsWith('/turn/cancel')).length;
        // failure path -> local cancel
        runs.set('dm:coder', token);
        globalThis.fetch = async () => { throw new Error('mất mạng'); };
        await stopRun();
        return { ok, posted, byline: $('.message-byline time', node).textContent, state: bots[1].state };
    """)
    assert out["ok"] is True and out["posted"] == 1
    assert out["byline"] == "đã dừng" and out["state"] == "idle"


def test_follow_running_turn_rejoins_inflight(node: str) -> None:
    """followRunningTurn appends a 'đang chạy' node, GETs the stream replay and
    finishes the turn when the journal ends."""
    out = _run(node, _CHAT_SEED + """
        installFetch((url) => {
            if (url === '/api/bots/coder/dm/turn/stream') {
                return { ok: true, status: 200, body: streamOf([
                    { type: 'llm.content', delta: 'đang chạy giữa chừng' },
                    { type: 'turn.completed', detail: { title: 'X', messages: [{ role: 'assistant', content: 'done', ts: 2, meta: { bot_id: 'coder' } }] } },
                ]) };
            }
            if (url === '/api/conversations') return { conversations: [] };
            return {};
        });
        followRunningTurn('dm:coder');
        await tick(30);
        return {
            state: bots[1].state,
            html: $('#message-list').innerHTML,
            runsEmpty: runs.size === 0,
        };
    """)
    assert out["state"] == "done"
    assert "message-assistant" in out["html"] and "done" in out["html"]
    assert out["runsEmpty"] is True


def test_open_conversation_divider_shows_bot_description(node: str) -> None:
    """Opening a DM replaces the transcript's generic day divider with the
    bot's own description; groups and description-less bots keep the
    default new-day line."""
    out = _run(node, _CHAT_SEED + """
        getBot('coder').description = 'Coder chuyên viết và sửa code.';
        installFetch((url) => {
            if (url === '/api/bots/coder/dm') return { kind: 'dm', bot_id: 'coder', messages: [] };
            if (url === '/api/bots/thyca/dm') return { kind: 'dm', bot_id: 'thyca', messages: [] };
            if (url === '/api/groups/group-aaa') return { kind: 'group', group_id: 'group-aaa', messages: [] };
            if (url === '/api/conversations') return { conversations: [] };
            return {};
        });
        await loadConversation('dm:coder');
        const dmDivider = document.querySelector('.day-divider').textContent;
        await selectBot('thyca');
        const plainDivider = document.querySelector('.day-divider').textContent;
        await loadConversation('group:group-aaa');
        const groupDivider = document.querySelector('.day-divider').textContent;
        return { dmDivider, plainDivider, groupDivider };
    """)
    assert out["dmDivider"] == "Coder chuyên viết và sửa code."
    assert out["plainDivider"] == "Hôm nay, một khởi đầu mới"
    assert out["groupDivider"] == "Hôm nay, một khởi đầu mới"


def test_load_conversation_renders_and_drops_stale_answers(node: str) -> None:
    """loadConversation renders header identity + transcript; switching mid-flight
    makes the stale answer a no-op; running details rejoin the stream."""
    out = _run(node, _CHAT_SEED + """
        let resolveDetail;
        const GID = 'group-11111111111111111111111111111111', GID2 = 'group-' + '2'.repeat(32);
        const calls = installFetch((url) => {
            if (url === '/api/bots/coder/dm') return new Promise(r => { resolveDetail = () => r({ ok: true, status: 200, json: async () => ({ kind: 'dm', bot_id: 'coder', messages: [{ role: 'assistant', content: 'cũ', ts: 1 }] }) }); });
            if (url === '/api/groups/' + GID) return { group_id: GID, kind: 'group', messages: [], running: false };
            if (url === '/api/groups/' + GID2) return { group_id: GID2, kind: 'group', messages: [], running: true };
            if (url === '/api/groups/' + GID2 + '/turn/stream') return { ok: true, status: 200, body: streamOf([{ type: 'turn.completed', detail: { messages: [] } }]) };
            if (url === '/api/conversations') return { conversations: [] };
            return {};
        });
        const followed = [];
        globalThis.followRunningTurn = (id) => followed.push(id);
        // stale guard
        const p = loadConversation('dm:coder');
        currentConversation = 'dm:thyca';
        resolveDetail();
        await p;
        const staleKept = $('#message-list').innerHTML === '';
        // normal render: group eyebrow + transcript
        await loadConversation('group:' + GID);
        const group = { title: $('#chat-title').textContent, eyebrow: $('#conversation-eyebrow').textContent };
        // running -> follow
        await loadConversation('group:' + GID2);
        return { staleKept, group, followed, requests: calls.filter(c => c[0].startsWith('/api/')).map(c => c[0]) };
    """)
    assert out["staleKept"] is True
    assert out["group"] == {"title": "Nhóm chưa đặt tên", "eyebrow": "Nhóm chưa đặt tên"}
    assert out["followed"] == ["group:" + "group-" + "2" * 32]


_SLOW_DM = """
        const say = (bot, text) => ({ kind: 'dm', bot_id: bot, messages: [{ role: 'assistant', content: text, ts: 1, meta: { bot_id: bot } }] });
        const waiting = {};
        installFetch(url => {
            const dm = url.match(/^\\/api\\/bots\\/(\\w+)\\/dm$/);
            if (dm && slow.has(dm[1])) return new Promise(done => { waiting[dm[1]] = () => done(say(dm[1], 'phòng ' + dm[1])); });
            if (dm) return say(dm[1], 'phòng ' + dm[1]);
            if (url === '/api/conversations') return { conversations: [] };
            return {};
        });
        const shown = () => ({ conversation: currentConversation, text: $('#message-list').textContent });
"""


@pytest.mark.parametrize("back", [
    "selectBot('coder')",
    "loadConversation('dm:coder')",
    "__controller.onRoute({ search: '?bot=coder', hash: '' })",
])
def test_going_back_before_the_other_talk_arrives_keeps_the_open_talk(node: str, back: str) -> None:
    """Open A, choose B, return to A before B has loaded: B's late answer must not replace A."""
    out = _run(node, _APP_SEED + "const slow = new Set(['thyca']);" + _SLOW_DM + f"""
        currentConversation = ''; await selectBot('coder');
        const leaving = selectBot('thyca');
        await tick();
        await {back};
        waiting.thyca();
        await leaving; await tick();
        return shown();
    """, via="app")
    assert out["conversation"] == "dm:coder"
    assert "phòng coder" in out["text"] and "phòng thyca" not in out["text"]


def test_a_turn_that_ends_after_leaving_does_not_paint_over_the_new_talk(node: str) -> None:
    """The finished turn reloads its own talk; if the user moved on meanwhile, the open talk stays."""
    out = _run(node, _APP_SEED + "const slow = new Set();" + _SLOW_DM + """
        currentConversation = ''; await selectBot('thyca');
        const token = { botId: 'thyca', conversationId: 'dm:thyca', node: document.createElement('article'), participants: new Set(['thyca']), timers: [], tools: [] };
        runs.set('dm:thyca', token);
        slow.add('thyca');
        const ending = finishTurn(token);
        await tick();
        await selectBot('coder');
        waiting.thyca();
        await ending; await tick();
        return shown();
    """, via="app")
    assert out["conversation"] == "dm:coder"
    assert "phòng coder" in out["text"] and "phòng thyca" not in out["text"]


def test_select_bot_resolves_dm_get_only(node: str) -> None:
    """selectBot opens the fixed DM via GET /api/bots/<id>/dm — never a POST —
    then paints header identity, eyebrow and transcript; failures toast."""
    out = _run(node, _CHAT_SEED + """
        currentConversation = ''; selectedBot = 'thyca';
        const calls = installFetch((url, opts) => {
            if (url === '/api/bots/thyca/dm') return { kind: 'dm', bot_id: 'thyca', messages: [{ role: 'assistant', content: 'xin chào', ts: 1 }] };
            if (url === '/api/conversations') return { conversations: [] };
            return {};
        });
        await selectBot('thyca');
        const ok = {
            conversation: currentConversation, sel: selectedBot,
            title: $('#chat-title').textContent, eyebrow: $('#conversation-eyebrow').textContent,
            transcript: $('#message-list').innerHTML.includes('xin chào'),
            urls: calls.map(c => c[0]),
        };
        globalThis.fetch = async () => { throw new Error('mất kết nối'); };
        await selectBot('coder');
        return { ok, error: $('#toast').textContent };
    """)
    ok = out["ok"]
    assert ok["conversation"] == "dm:thyca" and ok["sel"] == "thyca"
    assert ok["title"] == "Thyca" and ok["eyebrow"] == "Sổ trò chuyện · Thyca"
    assert ok["transcript"] is True
    assert ok["urls"] == ["/api/bots/thyca/dm", "/api/bots/thyca/exchanges", "/api/bots/thyca/work"]
    assert "Không mở được phiên với Coder" in out["error"]


def test_select_bot_returns_to_dm_from_group_when_same_bot_selected(node: str) -> None:
    out = _run(node, _CHAT_SEED + """
        currentConversation = 'group:g1';
        selectedBot = 'thyca';
        const calls = installFetch(url => {
            if (url === '/api/bots/thyca/dm') return { kind: 'dm', bot_id: 'thyca', messages: [{ role: 'assistant', content: 'quay lại DM', ts: 2 }] };
            return { exchanges: [] };
        });
        await selectBot('thyca');
        return {
            conversation: currentConversation,
            title: $('#chat-title').textContent,
            urls: calls.map(c => c[0]),
        };
    """)
    assert out["conversation"] == "dm:thyca"
    assert out["title"] == "Thyca"
    assert out["urls"] == ["/api/bots/thyca/dm", "/api/bots/thyca/exchanges", "/api/bots/thyca/work"]


def test_render_transcript_skips_sidecars_and_attributes_bots(node: str) -> None:
    """renderTranscript keeps user + assistant rows, drops system/tool roles
    and compaction meta, attributes assistants via meta.bot_id then
    detail.bot_id, and folds tool calls into the usage pill."""
    out = _run(node, _CHAT_SEED + """
        const detail = {
            kind: 'dm', bot_id: 'coder',
            messages: [
                { role: 'system', content: 'sys' },
                { role: 'tool', content: 'tool out' },
                { role: 'user', content: 'làm ơn' },
                { role: 'assistant', content: 'a1', meta: { bot_id: 'thyca' } },
                { role: 'assistant', content: 'a2', meta: { kind: 'compaction' } },
                { role: 'assistant', content: 'a4', tool_calls: [{ name: 'bash' }, { skill: 'edit' }] },
                { role: 'assistant', content: 'a5', meta: { bot_id: 'ghost' } },
            ],
        };
        const html = renderTranscript(detail);
        return { html,
                 assistantCount: (html.match(/message-assistant/g) || []).length,
                 userCount: (html.match(/message-user/g) || []).length };
    """)
    html = out["html"]
    assert out["userCount"] == 1 and "làm ơn" in html
    assert out["assistantCount"] == 3
    assert "sys" not in html and "tool out" not in html
    assert "Thyca" in html
    assert "Đã dùng: bash, edit" in html
    assert "<p>a2</p>" not in html and "<p>a3</p>" not in html
    assert "<p>a4</p>" in html and "<p>a5</p>" in html
    assert "ghost" in html


def test_assistant_message_markup_and_fallback(node: str) -> None:
    """assistantMessage renders neutral default theme markup (no inline planet
    tint), byline name, tool pill and retry/copy affordances."""
    out = _run(node, _CHAT_SEED + """
        const known = assistantMessage('coder', '<p>nội dung</p>', '08:00', ['bash']);
        const unknown = assistantMessage('ghost', '<p>x</p>', '09:00');
        return { known, unknown };
    """)
    k, u = out["known"], out["unknown"]
    assert 'class="message-assistant"' in k and "--bot-color:" not in k
    assert 'data-bot="coder"' in k
    assert 'class="message-byline"' in k and ">Coder<" in k and "08:00" in k
    assert 'class="live-copy markdown-body"' in k and "<p>nội dung</p>" in k
    assert 'class="usage-pill"' in k and "Đã dùng: bash" in k
    assert 'data-retry="coder"' in k and "Thử lại" in k and "data-copy" in k
    assert ">ghost<" in u
    assert "--bot-color:" not in u
    assert 'data-retry="ghost"' in u


def test_busy_and_scroll_helpers(node: str) -> None:
    """busy() swaps send/stop + aria-busy; isNearBottom/toBottom use the
    scroll metrics of #conversation-scroll."""
    out = _run(node, _CHAT_SEED + """
        busy(true);
        const during = { send: $('#send-message').hidden, stop: $('#stop-button').hidden,
                         aria: $('#message-list').getAttribute('aria-busy') };
        busy(false);
        const after = { send: $('#send-message').hidden, aria: $('#message-list').getAttribute('aria-busy') };
        const e = $('#conversation-scroll');
        e.scrollHeight = 1000; e.clientHeight = 500; e.scrollTop = 410;
        const near = isNearBottom();
        e.scrollTop = 0;
        const far = isNearBottom();
        toBottom();
        const notMoved = e.scrollTop;
        toBottom(true);
        return { during, after, near, far, notMoved, moved: e.scrollTop };
    """)
    assert out["during"] == {"send": True, "stop": False, "aria": "true"}
    assert out["after"] == {"send": False, "aria": "false"}
    assert out["near"] is True and out["far"] is False
    assert out["notMoved"] == 0 and out["moved"] == 1000


def test_update_composer_targets_selected_bot(node: str) -> None:
    """updateComposer rewrites the letter label and placeholder to the
    selected bot without injecting planet colors into the composer."""
    out = _run(node, _CHAT_SEED + """
        selectedBot = 'coder';
        updateComposer();
        return { label: $('#composer-label-text').textContent, ph: $('#message').placeholder,
                 ink: document.documentElement.style.getPropertyValue('--active-ink'),
                 color: document.documentElement.style.getPropertyValue('--active-color') };
    """)
    assert out["label"] == "Gửi Coder,"
    assert "Coder" in out["ph"]
    assert out["ink"] == "" and out["color"] == ""


def test_composer_submit_routes_mention_and_resets(node: str) -> None:
    """The composer resolves an @mention against the live roster for the
    recipient, resets the input/popup/file chip and no-ops when a run is busy
    or the text is empty."""
    out = _run(node, _APP_SEED + """
        const sent = [];
        globalThis.sendTurn = (text, bot, opts) => { sent.push([text, bot, opts || null]); return true; };
        const form = $('#composer'), input = $('#message'), popup = $('#mention-popup');
        const submit = () => form.onsubmit({ preventDefault() {} });
        input.value = 'nhờ @coder build giúp';
        popup.hidden = false;
        submit();
        const cleared = input.value === '', popupHidden = popup.hidden;
        input.value = '   ';
        submit();                                       // empty -> early return, value kept
        runs.set('dm:coder', { botId: 'coder', conversationId: 'dm:coder' });
        input.value = 'lại nhé';
        submit();                                       // busy -> early return
        runs.clear();
        return { sent, cleared, popupHidden,
                 kept: input.value === 'lại nhé',
                 typedMention: typedMention === '' };
    """, via="app")
    assert out["sent"] == [["nhờ @coder build giúp", "coder", None]]
    assert out["cleared"] is True and out["popupHidden"] is True
    assert out["kept"] is True
    assert out["typedMention"] is True


def test_mention_popup_filters_and_completes(node: str) -> None:
    """Typing '@<prefix>' opens the popup with id-prefix matches; picking one
    replaces the query, calls the bot by name on its cat and hides."""
    out = _run(node, _APP_SEED + """
        const input = $('#message'), popup = $('#mention-popup');
        const type = text => { input.value = text; input.fire('input'); };
        type('xin chào @cod');
        const shown = { hidden: popup.hidden, options: $$('.mention-option', popup).map(el => [el.dataset.mention, $('b', el).textContent, $('planet-cat', el).dataset.botAvatar]) };
        type('không có mention');
        const hiddenAgain = popup.hidden;
        type('nhờ @co');
        $('.mention-option b', popup).click();
        return { shown, hiddenAgain, value: input.value, sel: selectedBot,
                 hidden2: popup.hidden, flash: bots[1].mentioned, focused: document.activeElement === input };
    """, via="app")
    assert out["shown"] == {"hidden": False, "options": [["coder", "@Coder", "coder"]]}
    assert out["hiddenAgain"] is True
    assert out["value"] == "nhờ @coder "
    assert out["sel"] == "coder" and out["hidden2"] is True
    assert out["flash"] is True and out["focused"] is True


def test_composer_keydown_enter_escape_and_arrows(node: str) -> None:
    """Enter submits, Shift+Enter does not, Escape hides the popup, ArrowDown
    moves focus into the mention list."""
    out = _run(node, _APP_SEED + """
        const sent = [];
        globalThis.sendTurn = text => { sent.push(text); return true; };
        const input = $('#message'), popup = $('#mention-popup');
        const press = init => input.fire('keydown', { shiftKey: false, isComposing: false, ...init }).defaultPrevented;
        input.value = 'một';
        const shift = [press({ key: 'Enter', shiftKey: true }), sent.length];
        const composing = [press({ key: 'Enter', isComposing: true }), sent.length];
        const enter = [press({ key: 'Enter' }), [...sent]];
        input.value = '@co'; input.fire('input');
        press({ key: 'Escape' });
        const esc = popup.hidden;
        input.fire('input');
        const down = press({ key: 'ArrowDown' });
        return { enter, shift, composing, esc, down: [down, document.activeElement.dataset.mention] };
    """, via="app")
    assert out["shift"] == [False, 0] and out["composing"] == [False, 0]
    assert out["enter"] == [True, ["một"]]
    assert out["esc"] is True
    assert out["down"] == [True, "coder"]


def test_attach_chip_toast_and_remove(node: str) -> None:
    """Choosing a file shows the chip with its name and an honest 'chưa hỗ
    trợ' toast; remove clears both."""
    out = _run(node, _APP_SEED + """
        $('#file-input').onchange({ target: { files: [{ name: 'spec.pdf' }] } });
        const shown = { chip: $('#file-chip').hidden, label: $('#file-chip span').textContent, toast: $('#toast').textContent };
        $('#remove-file').onclick();
        return { shown, cleared: { chip: $('#file-chip').hidden, att: attachment === null } };
    """, via="app")
    assert out["shown"] == {
        "chip": False, "label": "spec.pdf",
        "toast": "Tệp đính kèm chưa được backend hỗ trợ.",
    }
    assert out["cleared"] == {"chip": True, "att": True}


def test_retry_and_copy_actions_on_message_list(node: str) -> None:
    """data-retry re-sends the turn with retry:true (only when idle);
    data-copy writes the live-copy text to the clipboard."""
    out = _run(node, _APP_SEED + """
        const sent = [];
        globalThis.sendTurn = (text, bot, opts) => { sent.push([text, bot, opts]); return true; };
        $('#message-list').innerHTML = assistantMessage('coder', '<p>nội dung trả lời</p>', '08:00');
        const retry = $('#message-list [data-retry]'), copy = $('#message-list [data-copy]');
        retry.click();
        runs.set('dm:coder', { botId: 'c', conversationId: 'dm:coder' });
        retry.click();
        runs.clear();
        await Promise.all(copy.click().results);
        return { sent, copied: navigator.clipboard.copied, toast: $('#toast').textContent };
    """, via="app")
    assert out["sent"] == [["", "coder", {"retry": True}]]
    assert out["copied"] == "nội dung trả lời"
    assert out["toast"] == "Đã sao chép phản hồi."


def test_prototype_adapter_and_stop_button(node: str) -> None:
    """window.ThycaPrototype = ThycaShell + sendTurn/stop, and #stop-button is
    wired to stopRun."""
    out = _run(node, _APP_SEED + """
        return { proto: Object.keys(ThycaPrototype).sort(),
                 same: ThycaPrototype.sendTurn === sendTurn && ThycaPrototype.stop === stopRun,
                 stopIsStopRun: $('#stop-button').onclick === stopRun };
    """, via="app")
    for k in ("sendTurn", "stop", "setState", "handleEvent", "setGroupActivity"):
        assert k in out["proto"]
    assert out["same"] is True
    assert out["stopIsStopRun"] is True


def test_memory_scope_echo_guard_and_request_token(node: str) -> None:
    """loadStats drops mismatched scope echoes as an error and ignores stale
    answers once a newer request started."""
    out = _run(node, """
        installFetch((url) => {
            if (url === '/api/bots') return { bots: [] };
            if (url === '/api/conversations') return { conversations: [] };
            if (url === '/api/memory/stats?bot_id=a') return { bot_id: 'b', total: 3, leaves: [] };   // wrong scope echo
            if (url === '/api/memory/stats') return { total: 2, leaves: [] };
            return {};
        });
        await tick(20);
        memState.scope = 'a';
        await loadStats();
        const mismatch = { status: $('#memory-status').textContent, cls: $('#memory-status').className };
        // stale-token: both requests resolve, but only the newest one lands
        const pending = [];
        installFetch((url) => url === '/api/memory/stats'
            ? { ok: true, status: 200, json: () => new Promise(r => pending.push(r)) }
            : {});
        memState.scope = '';
        const p1 = loadStats();
        const p2 = loadStats();
        await tick();                                        // both getJson()s reach res.json()
        pending.forEach(r => r({ total: 9, leaves: [], bot_id: null }));
        await Promise.all([p1, p2]);
        return { mismatch, total: memState.stats.total, req: memState.request };
    """, via="memories")
    assert "không khớp phạm vi" in out["mismatch"]["status"]
    assert "s-error" in out["mismatch"]["cls"]
    assert out["total"] == 9


def test_memory_leaf_rendering_and_day_groups(node: str) -> None:
    """splitHeading/dayLabel/leafHtml render leaves under Hôm nay/Hôm qua/day
    groups with tags, meta and per-leaf actions."""
    out = _run(node, """
        memState.stats = { total: 2, leaves: [
            { chunk_id: 'c1', heading: '## 08:30 — Ghi chú A', snippet: 'nội dung', timeline_day: isoDay(new Date()), get_count: 2, search_count: 1, conversation_id: 's1', bots: ['team'] },
            { chunk_id: 'c2', heading: 'Trang không giờ', snippet: 'x', timeline_day: '2001-01-01', conversation_id: 's2', bots: ['ghost-id'] },
        ], expiring: [{ chunk_id: 'c1' }], suggest_removal: [] };
        renderAll();
        return { html: $('#memory-leaves').innerHTML, count: $('#memory-count').textContent,
                 days: $$('#memory-leaves .mem-day h3').map(el => el.firstChild.textContent.trim()),
                 leaf: { alert: $('[data-chunk="c1"]').className, title: $('[data-chunk="c1"] .fold-title').textContent, time: $('[data-chunk="c1"] .fold-note').textContent },
                 split: splitHeading({ heading: '## 08:30 — Ghi chú A' }),
                 split2: splitHeading({ heading: 'Trang không giờ' }) };
    """, via="memories")
    html = out["html"]
    assert out["days"][0] == "Hôm nay" and len(out["days"]) == 2
    assert '<details class="fold is-alert" data-chunk="c1">' in html
    assert out["leaf"] == {"alert": "fold is-alert", "title": "Ghi chú A", "time": "08:30"}
    assert "Sắp hết hạn" in html
    assert "Đã dùng 2" in html and "Tìm thấy 1" in html
    assert "chung" in html
    assert "ghost-id" in html
    assert 'data-act="reinforce"' in html and 'data-act="edit"' in html and 'data-act="forget"' in html
    assert out["count"] == "2 lá"
    assert out["split"] == {"time": "08:30", "title": "Ghi chú A"}
    assert out["split2"] == {"time": "", "title": "Trang không giờ"}


def test_dashboard_cost_rows_and_bot_fallbacks(node: str) -> None:
    """fmtCost tiers + honest '—'; bot legends sort by metric desc, paint the
    legend bar in the bot's planet colour (neutral #a08f68 when unknown)
    and keep unrostered bots informational."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder', tint: 'botanical' }]));
        statsData = {
            totals: { requests: 11, total_tokens: 810, cost_usd: 0.50042 },
            by_bot: [
                { bot_id: 'coder', requests: 7, tool_calls: 2, total_tokens: 700, cost_usd: 0.5, last_started_at: new Date().toISOString() },
                { bot_id: 'unknown', requests: 3, tool_calls: 0, total_tokens: 100, cost_usd: null },
                { bot_id: 'ghost', requests: 1, total_tokens: 10, cost_usd: 0.00042 },
            ],
        };
        setUsageGroup('bot');
        setCostGroup('bot');
        const usageLegend = $('#usage-chart-legend').innerHTML;
        const costLegend = $('#cost-chart-legend').innerHTML;
        return {
            usageLegend,
            costLegend,
            swatches: $$('#usage-chart-legend .legend-item').map(el => [el.dataset.botId ?? null, $('.legend-bar i', el).getAttribute('style').match(/background:([^;]+)/)?.[1] ?? null, $$('.legend-swatch', el).length, $$('planet-cat', el).map(cat => cat.dataset.botAvatar)]),
            order: [usageLegend.indexOf('Coder'), usageLegend.indexOf('Chưa gắn bot'), usageLegend.indexOf('ghost')],
            fmt: [fmtCost(null), fmtCost(0.00042), fmtCost(0.5), fmtCost(3.14159), fmtInt('x'), fmtDur(1500)],
            share: [share(7, 10), share(1, 300), share(700, 810), share(100, 810), share(10, 810)],
            names: [botDisplayName('unknown'), botDisplayName('ghost'), botDisplayName('coder')],
        };
    """, via="dashboard")
    usage = out["usageLegend"]
    cost = out["costLegend"]
    assert 0 <= out["order"][0] < out["order"][1] < out["order"][2]
    assert out["swatches"] == [
        ["coder", "#4a9874", 0, ["coder"]],
        [None, "#a08f68", 0, []],
        [None, "#a08f68", 0, []],
    ]
    assert "86%" in usage and "12%" in usage and "1,2%" in usage
    assert "$0.5000" in cost and "$0.0004" in cost and "<strong>—</strong>" in cost
    assert 'class="legend-item legend-bot-btn" data-action="select-bot" data-bot-id="coder"' in usage
    assert 'data-bot-id="unknown"' not in usage
    assert out["fmt"] == ["—", "$0.0004", "$0.5000", "$3.14", "—", "1,5 giây"]
    assert out["share"][0] == "70%" and out["share"][1].startswith("0")
    assert out["share"][2:] == ["86%", "12%", "1,2%"]
    assert out["names"] == ["Chưa gắn bot", "ghost", "Coder"]


def test_usage_turn_renderer_preserves_trace_labels_and_turn_intent(node: str) -> None:
    """The shared detail renderer keeps Trace labels while grouped turns
    carry conversation/turn identity for same-workspace navigation."""
    out = _run(node, """
        const detail = window.ThycaTraceDetail.render({
          kind: 'dm', bot_id: 'thyca', turn_index: 3, status: 'completed', messages: [
            { role: 'assistant', content: '', meta: { bus_event: true, kind: 'delegate' } },
            { role: 'assistant', content: '', meta: { status: 'context_limit', kind: 'guard' } },
          ],
        });
        return {
          detail,
          route: parseDetailRoute({ hash: '#dm/thyca/3' }),
          row: turnRowHtml({ kind: 'dm', bot_id: 'thyca', turn_index: 2, title: 'T', status: 'completed', started_at: new Date().toISOString() }),
        };
    """, via="dashboard")
    assert '<span class="tag s-ok">Hoàn tất</span>' in out["detail"]
    assert "Giao việc" in out["detail"] and "Dừng — hết ngữ cảnh" in out["detail"]
    assert out["route"] == {"kind": "dm", "bot_id": "thyca", "turn": 3}
    assert 'data-conv="dm:thyca"' in out["row"] and 'data-turn="2"' in out["row"]
    assert 'class="tl-turn"' in out["row"] and ">#2<" not in out["row"]


def test_base_css_tokens_hidden_rule_and_shell_grid() -> None:
    """base.css owns the 13 page colour roles and the other shared tokens, the
    [hidden] rule, the page frame (sky bar over the sheet), one visible focus
    ring and the global reduced-motion reset."""
    css = BASE_CSS.read_text(encoding="utf-8")
    light = css.split(":root{", 1)[1].split("}", 1)[0]
    dark = css.split('html[data-theme="dark"]{', 1)[1].split("}", 1)[0]
    for role in ("sky", "sheet", "raised", "bubble", "chip", "line", "ink", "label", "muted", "name", "edge", "fill", "press"):
        assert f"--{role}:#" in light and f"--{role}:#" in dark, role
    for token in ("--serif:", "--sans:", "--shadow:", "--focus-ring:", "--sheet-w:", "--side:", "--page-pad:", "--control:"):
        assert token in light, token
    assert "[hidden]{display:none!important}" in css
    assert ".app{" in css and "grid-template-rows:auto minmax(0,1fr)" in css.split(".app{", 1)[1].split("}", 1)[0]
    assert "grid-template-columns:minmax(96px,1fr) minmax(0,1180px) minmax(96px,1fr)" in css.split(".sky{", 1)[1].split("}", 1)[0]
    assert ".sheet{" in css and ".workspace{" in css
    assert ":focus-visible{outline:2px solid var(--edge);outline-offset:1px}" in css
    assert ".motion-paused *" in css
    assert css.count("prefers-reduced-motion") == 1
    assert "animation:none!important" in css


def test_team_css_cards_drawer_and_group_contract() -> None:
    """team.css styles the panel's cards, their status, the pin and info
    buttons, the drawer and the group form. Buttons are big enough to touch
    and keep the shared focus ring."""
    css = TEAM_CSS.read_text(encoding="utf-8")
    for sel in (".team-list{", ".bot-card{", '.bot-card[data-selected="true"] .bot-select{', ".bot-select{", ".bot-name{", ".bot-role{",
                ".card-view{", ".card-status{", ".card-tool{", '.card-tool[aria-pressed="true"]{', ".card-tool:disabled{",
                ".pill-slot{", ".card-pill{", ".just-returned{", ".live-list{", ".live-count{", ".group-card .bot-name{",
                ".info-lockup{", ".info-session{", ".capabilities{", ".tool-chip{", ".ctx-meter{", ".ctx-bar{",
                ".group-info-member{", ".check-row{", ".status-dot{"):
        assert sel in css, sel
    for state in ("thinking", "working", "writing", "group", "done", "error", "confused", "offline"):
        assert f'[data-state="{state}"]' in css, state
    assert '[data-coordinating="true"]' in css and '[data-away="true"]>.bot-select .status-dot' in css
    assert ".ctx-bar.ctx-warn{" in css and ".ctx-bar.ctx-danger{" in css
    tool = css.split(".card-tool{", 1)[1].split("}", 1)[0]
    assert "width:44px;height:44px" in tool
    assert "min-height:44px" in css.split(".info-session{", 1)[1].split("}", 1)[0]
    for sel in (".bot-name{", ".bot-role{", ".card-pill{", ".card-status>span{"):
        assert "text-overflow:ellipsis" in css.split(sel, 1)[1].split("}", 1)[0], sel
    assert "outline:0" not in css and "outline:none" not in css
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b(?=[;,)} ])", css), "colours come from the roles in base.css"


def test_chosen_cat_is_only_bigger() -> None:
    """The user's decision: the chosen bot has no halo, spotlight, shadow under
    the feet or card. On the dock and on the composer it is only bigger."""
    for sheet in (DOCK_CSS, AVATARS_CSS):
        css = sheet.read_text(encoding="utf-8")
        assert not re.search(r"box-shadow|text-shadow|drop-shadow|filter:|blur\(", css), sheet.name
    dock = DOCK_CSS.read_text(encoding="utf-8")
    for rule in re.findall(r'([^{}]*data-selected[^{}]*)\{([^{}]*)\}', dock):
        assert not re.search(r"background|border|outline", rule[1]), rule[0]
    perch = CHAT_CSS.read_text(encoding="utf-8").split(".perch{", 1)[1].split(".doing{", 1)[0]
    assert not re.search(r"shadow|filter|gradient|background", perch)


def test_chat_css_transcript_composer_and_title_head() -> None:
    """chat.css styles the transcript (byline/live-copy/caret), the composer
    with the bot sitting on it, the mention popup and a non-sticky title head
    for group chats."""
    css = CHAT_CSS.read_text(encoding="utf-8")
    for sel in (".chat-workspace{", ".chat-title-head{", ".conversation-scroll{",
                ".conversation-content{", ".day-divider{", ".message-user{",
                ".message-byline{", ".live-copy{", ".message-footer{", ".hello{", ".perch{", ".doing{",
                ".usage-pill{", ".streaming-caret{", ".to-bottom{", ".site-footer{",
                ".composer{", ".composer textarea", ".composer-toolbar{",
                ".composer-team-hint", ".file-chip{", ".mention-popup{", ".mention-option{", ".exchange-group{"):
        assert sel in css, sel
    head = css.split(".chat-title-head{", 1)[1].split("}", 1)[0]
    assert "border-bottom" in head
    assert "position:sticky" not in head and "position: sticky" not in head
    assert ".chat-title-head:after" not in css and ".chat-title-head::after" not in css
    byline = css.split(".message-byline{", 1)[1].split("}", 1)[0]
    assert "color:var(--name)" in byline
    send_rule = css.split(".send-button,.stop-button{", 1)[1].split("}", 1)[0]
    assert "background:var(--fill)" in send_rule and "color:var(--label)" in send_rule and "min-height:44px" in send_rule
    pill = css.split(".exchange-group{", 1)[1].split("}", 1)[0]
    assert "background:var(--chip)" in pill
    hover = css.split(".exchange-group:hover", 1)[1].split("}", 1)[0]
    assert "var(--bubble)" in hover
    assert ".exchange-group time{" in css
    assert "@keyframes cursor" in css
    for sel in (".message-user{", ".framed-convo{", ".live-copy{", ".exchange-bubble{"):
        assert "overflow-wrap:anywhere" in css.split(sel, 1)[1].split("}", 1)[0], sel
    assert set(re.findall(r"(?:^|[{;])(--[\w-]+)\s*:", css)) == {"--perch", "--perch-left", "--down", "--cat", "--dialog-max"}, "colours are set by the page theme, not here"
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b(?=[;,)} ])", css)
    assert "grid-template-rows:auto minmax(0,1fr) auto" in css.split(".chat-workspace{", 1)[1].split("}", 1)[0]
    assert "min-height:0" in css.split(".chat-canvas{", 1)[1].split("}", 1)[0]
    scroll_rule = css.split(".conversation-scroll{", 1)[1].split("}", 1)[0]
    assert "height:100%" in scroll_rule and "overflow-y:auto" in scroll_rule
    low = css.split("@media(min-width:761px) and (max-height:600px)", 1)[1]
    assert ".composer{" in low and ".hello{" in low and "send-button" not in low
    narrow = css.split("@container workspace (max-width:760px)", 1)[1].split("@media", 1)[0]
    assert ".composer-team-hint{display:none}" in narrow and ".composer{" in narrow and "--perch" not in narrow
    phone = css.split("@media(max-width:760px)", 1)[1].split("@media", 1)[0]
    assert ":root{--perch:138px" in phone and ".chat-title-head{position:absolute" in phone, "the title moves to the bar with the frame"
    label = INDEX_HTML.read_text(encoding="utf-8").split('id="composer-label-text"', 1)[0].rsplit("<label", 1)[1]
    assert 'class="sr-only"' in label, "the composer keeps a label for screen readers"


def test_avatars_css_cats_and_group_lineup() -> None:
    """avatars.css sizes the planet-cat element, dims a bot that is offline,
    draws the empty seat of a bot that is away and lines up a group with its
    speaker in front. Motion belongs to the engine, so there is none here."""
    css = AVATARS_CSS.read_text(encoding="utf-8")
    for sel in ("planet-cat{", "planet-cat.size-xs{", "planet-cat.size-sm{", "planet-cat.size-pick{", "planet-cat.size-xl{",
                'planet-cat[data-state="offline"]', "planet-cat:empty{", ".empty-seat{", ".group-lineup{", ".group-slot{",
                ".group-slot.is-speaker{", ".group-slot-more", ".group-mini-more{", ".group-cluster{"):
        assert sel in css, sel
    assert "crew-avatar" not in css and "seal-" not in css and "solar-" not in css
    assert "@keyframes" not in css and "animation" not in css
    assert "stroke-dasharray" in css.split(".empty-seat{", 1)[1].split("}", 1)[0]


def test_index_html_scripts_defs_and_static_markup() -> None:
    """ui/chat/index.html ships the svg defs once, the sky bar over the sheet,
    the dialogs, and the classic scripts in the order they need each other."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    frame, *templates = [re.findall(r'\sid="([^"]+)"', part) for part in re.split(r"<template[^>]*>", html)]
    for template in templates:
        shown = frame + template
        assert len(shown) == len(set(shown)), sorted({i for i in shown if shown.count(i) > 1})
    ids = frame + [i for template in templates for i in template]
    sources = [f.read_text(encoding="utf-8") for f in [INDEX_HTML, *UI.rglob("*.js")]]
    used = {name for text in sources for name in re.findall(r'href="#(i-[a-z-]+)"', text)} | {f"i-{name}" for text in sources for name in re.findall(r"\bicon\('([a-z-]+)'\)", text)}
    assert {"i-send", "i-stop", "i-copy", "i-spark", "i-seat"} <= used
    assert used <= set(ids), used - set(ids)
    for gone in ("dropHl", "wax", "splitter", "wordmark", "page-menu-toggle", "composer-model", "thinking-effort", "open-settings", "settings-dialog", "studio-open"):
        assert gone not in html, gone
    for did in ("app", "night", "dawn", "team-open", "group-chips", "now", "dock", "work-open", "work-count", "menu-open", "menu", "page-links",
                "vault-open-btn", "theme-toggle", "menu-shows", "thyca-page-host", "chat-workspace",
                "chat-title", "conversation-eyebrow", "group-status", "group-pin", "group-about",
                "conversation-scroll", "message-list", "hello", "hello-body", "hello-name", "hello-state",
                "perch", "perch-seat", "doing", "to-bottom", "composer", "message", "composer-label-text",
                "send-message", "stop-button", "mention-popup", "attach-file", "file-input", "file-chip", "remove-file",
                "toast", "announcer", "team-dialog", "team-bot-list", "team-shared-create", "live-list-dialog",
                "work-dialog", "work-title", "work-sub", "work-body",
                "group-side", "group-latest", "group-new", "work-side", "work-side-title", "work-side-body",
                "bot-drawer", "bot-drawer-body", "group-dialog", "group-form", "group-options", "expressions-dialog",
                "exchange-modal", "vault-unlock-gate", "vault-dialog"):
        assert did in ids, did
    assert html.count('class="version-tag"') == 2 and 'class="composer-team-hint"' in html
    scripts = re.findall(r'<script(?: type="module")? src="([^"]+)"></script>', html)
    planets = "../share/avatars/planets/"
    assert scripts == [
        "../share/util.js", "../share/markdown.js", "../share/theme.js", "../share/data.js",
        *(f"../share/ui/{name}.js" for name in ("field", "secret-field", "status", "duration", "form-request")), "js/data.js",
        *(planets + name + ".js" for name in ("kit", "globe", "body", "weather", "wind", "features", "planets", "expressions",
                                              "effects", "comet", "engine", "scenes", "director")),
        *(f"../share/eclipse/{name}.js" for name in ("art", "flow", "page", "switch")),
        "../share/shell.js", "../share/avatars/planet-cat.js", "../share/avatars/avatars.js", "../share/avatars/idle.js",
        "../share/dock.js", "../share/team.js", "../share/work.js", "../share/avatars/studio.js", "../share/shell-app.js",
        *(f"js/cards/{name}.js" for name in ("approval", "question", "error", "key", "key-share", "mcp", "command")),
        "js/chat.js", "js/stage.js", "../share/router.js", "js/app.js",
        "../trace/js/trace.js", "../dashboard/js/dashboard.js", "../memories/js/memories.js", "../profile/js/settings.js", "../profile/js/editor.js", "../profile/js/access.js", "../profile/js/profile.js", "../provider/js/provider.js",
    ], "script order changed"
    assert all((CHAT_DIR / src).resolve().is_file() for src in scripts)
    assert {(CHAT_DIR / src).resolve() for src in scripts} == {f.resolve() for f in UI.rglob("*.js") if "avatars/planets" in f.as_posix()} | {
        (CHAT_DIR / src).resolve() for src in scripts if not src.startswith(planets)}, "every planet file is loaded"
    sheets = re.findall(r'<link rel="stylesheet" href="([^"]+)"', html)
    assert sheets == ["../share/fonts.css", "../share/base.css",
                      *(f"../share/ui/{name}.css" for name in ("field", "secret-field", "status", "fold", "button", "tag", "note", "card", "notice")), "../share/dock.css", "../share/team.css", "../share/side.css", "../share/avatars/avatars.css",
                      "../share/avatars/studio.css", "../share/markdown.css", "chatcss/cards.css", "chatcss/chat.css", "../share/router.css", "../share/eclipse/eclipse.css"]


def test_studio_copy_names_the_planet_workshop() -> None:
    """User-visible studio copy names Xưởng Hành Tinh once, with zero legacy
    medallion / ink-drop / wax-seal phrasing anywhere in the UI."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert '<h2 id="studio-title">Xưởng Hành Tinh</h2>' in html
    assert html.count("Xưởng Hành Tinh") == 1
    for source in [INDEX_HTML, *UI.rglob("*.js")]:
        text = source.read_text(encoding="utf-8")
        for old in ("huy chương", "giọt mực", "con dấu", "vành dấu"):
            assert old not in text, (source.name, old)


def test_profile_and_shell_use_shared_avatar_and_local_prefs() -> None:
    """Profile reuses the shared avatar() for bot dossiers and shell.js keeps
    UI preferences localStorage-only (no API calls)."""
    profile_js = "\n".join(path.read_text(encoding="utf-8") for path in _PAGES["profile"])
    assert "avatar(b, b.state" in profile_js
    assert "thyca.ui.preferences" not in profile_js
    assert "import(" not in profile_js
    shell = SHELL_JS.read_text(encoding="utf-8")
    assert "thyca.ui.preferences" in shell
    prefs_block = shell.split("const PREFS_KEY", 1)[1].split("function bootShell", 1)[0]
    assert "function applyPrefs" in prefs_block and "function setPrefs" in prefs_block
    assert "getJson" not in prefs_block and "postJson" not in prefs_block and "fetch(" not in prefs_block


def test_invocation_identity_replay_nested_and_windows(node: str) -> None:
    out = _run(node, _CHAT_SEED + """
        const a = getBot('coder'), child = getBot('thyca');
        currentConversation = 's1';
        function token(conversationId) {
            const node = document.createElement('article');
            node.innerHTML = '<header class="message-byline"><time></time></header><div class="live-copy"></div>';
            return {botId:'coder', conversationId, node, tools:[], phase:'waiting'};
        }
        const t1 = token('s1'), t2 = token('s2');
        handleStreamEvent(t1, {type:'turn.accepted', bot_id:'coder'});
        const fire = (t, type, name, invocation_id, bot_id='coder') =>
            handleStreamEvent(t, {type, name, call_id:'a_b', invocation_id, bot_id});
        fire(t1, 'tool.started', 'read', 'aaa');
        fire(t1, 'tool.started', 'read', 'bbb');
        fire(t1, 'tool.started', 'read', 'aaa'); // duplicate replay
        handleStreamEvent(t1, {type:'turn.accepted', bot_id:'coder'}); // duplicate accepted
        fire(t1, 'tool.started', 'write', 'ccc');
        fire(t1, 'tool.started', 'nested', 'ddd', 'thyca');
        fire(t2, 'tool.started', 'other', 'aaa');
        fire(t1, 'tool.finished', 'read', 'bbb');
        fire(t1, 'tool.started', 'read', 'bbb'); // replay after finish
        const mid = a.liveCalls.map(x => [x.name, x.invocation_id, x.conversation]);
        fire(t1, 'tool.finished', 'write', 'ccc');
        fire(t1, 'tool.finished', 'read', 'aaa');
        fire(t1, 'tool.finished', 'nested', 'ddd', 'thyca');
        const end = a.liveCalls.map(x => [x.name, x.conversation]);
        fire(t1, 'tool.started', 'old', undefined);
        fire(t1, 'tool.started', 'old', undefined);
        fire(t1, 'tool.finished', 'old', undefined);
        return {mid, end, child: child.liveCalls.length,
                old: a.liveCalls.filter(x => x.name === 'old').length};
    """)
    assert out['mid'] == [['read', 'aaa', 's1'], ['write', 'ccc', 's1'], ['other', 'aaa', 's2']]
    assert out['end'] == [['other', 's2']]
    assert out['child'] == 0 and out['old'] == 2


def test_thyca_always_pinned_first(node: str) -> None:
    """System Thyca stays at #1 even when an alphabetically earlier bot is
    pinned, on the dock and in the panel."""
    out = _run(node, """
        localStorage.clear();
        localStorage.setItem('thyca.favorites', JSON.stringify(['alpha']));
        bots.length = 0;
        bots.push(...roster([
            { id: 'alpha', name: 'Alpha' },
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'beta', name: 'Beta' },
        ]));
        renderTeam();
        return { order: teamDisplayOrder().map(b => b.id), dock: __dock.last.team.map(b => b.id), cards: $$('#team-bot-list .bot-card').map(el => el.dataset.botId) };
    """)
    assert out["order"] == out["dock"] == out["cards"] == ["thyca", "alpha", "beta"]


def test_group_roster_caps_at_three_and_prioritizes_active_bots(node: str) -> None:
    """Group cluster shows at most 3 bots (2+plus when >3) and prioritizes speaking/active."""

    out = _run(node, """
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca' },
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
            { id: 'c', name: 'Gamma' },
        ]));
        getBot('c').state = 'writing';
        const g = { id: 'g1', title: 'Nhóm 4', bots: ['thyca', 'a', 'b', 'c'], subtitle: '4 người bạn' };
        groups.length = 0;
        groups.push(g);
        const activeFirst = groupDisplayBots(g).map(b => b.id);
        setGroupActivity('g1', 'b');
        const speakerFirst = groupDisplayBots(g).map(b => b.id);
        return { activeFirst, speakerFirst };
    """)
    assert out["activeFirst"] == ["c", "thyca"]
    assert out["speakerFirst"] == ["b", "c"]


def test_group_row_status_reflects_member_states(node: str) -> None:
    """The group card's status comes from its members: an error member shows
    the error label and an active member its working label, instead of
    'Sẵn sàng' for every inactive group. A card drawn fresh and a card updated
    in place say the same."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
        ]));
        const g = { id: 'g1', title: 'Nhóm A', subtitle: '2 người bạn', bots: ['a', 'b'] };
        groups.push(g);
        renderTeam();
        const row = $('.group-card');
        const read = (a, b) => {
            bots[0].state = a; bots[1].state = b;
            updateCards();
            const kept = $('.group-card') === row, patched = $('.group-meta', row).textContent, fresh = document.createElement('div');
            fresh.innerHTML = groupRowHtml(g);
            return [patched, patched === $('.group-meta', fresh).textContent && kept];
        };
        return { withError: read('error', 'idle'), withWorking: read('idle', 'working'), allOffline: read('offline', 'offline'), allIdle: read('idle', 'idle') };
    """)
    assert out["withError"] == ["Có lỗi xảy ra", True]
    assert out["withWorking"] == ["Beta · Đang làm việc", True]
    assert out["allOffline"] == ["Mất kết nối", True]
    assert out["allIdle"] == ["Sẵn sàng", True]


def test_team_panel_order_activity_then_recent(node: str) -> None:
    """Bots and groups form one stream in the team panel: pinned bots always
    own the top; below them live activity first, then error, then newest chat,
    so a quiet system bot still leads every pushed-up entry."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
            { id: 'c', name: 'Gamma' },
        ]));
        getBot('thyca').activityAt = 100;
        getBot('a').activityAt = 5000;
        getBot('b').activityAt = 10;
        getBot('b').state = 'working';
        getBot('c').activityAt = 9000;
        getBot('c').state = 'error';
        groups.length = 0;
        groups.push(
            { id: 'g1', title: 'Nhóm 1', subtitle: 'x', bots: ['a', 'b'], updatedAtMs: 8000 },
            { id: 'g2', title: 'Nhóm 2', subtitle: 'x', bots: ['a'], updatedAtMs: 6000 },
        );
        // g1 leads because IT is the coordinating group, not because a
        // member happens to be working (that alone must not promote it).
        activeGroup = { id: 'g1', ids: ['a', 'b'], speaker: 'b', start: Date.now() };
        renderTeam();
        return { order: teamEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id)),
                 cards: $$('#team-bot-list .bot-card').map(el => el.dataset.group ? 'group:' + el.dataset.group : 'bot:' + el.dataset.botId),
                 chatOnly: $$('.group-card').every(el => el.classList.contains('chat-only')) };
    """)
    assert out["order"] == ["bot:thyca", "group:g1", "bot:b", "bot:c", "group:g2", "bot:a"]
    assert out["cards"] == out["order"]
    assert out["chatOnly"] is True


def test_group_not_pushed_by_member_dm_activity(node: str) -> None:
    """A group rises only for its OWN activity: a member bot working in its
    DM (state working, no live calls in the group window) must not promote
    every group it belongs to. Only the coordinating group (activeGroup) or
    live calls inside the group window count as group activity."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
        ]));
        getBot('thyca').activityAt = 100;
        getBot('a').activityAt = 5000;
        getBot('b').activityAt = 10;
        getBot('b').state = 'working';
        groups.length = 0;
        groups.push({ id: 'g1', title: 'Nhóm 1', subtitle: 'x', bots: ['a', 'b'], updatedAtMs: 1000 });
        const order = () => teamEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id));
        const dmOnly = order();
        activeGroup = { id: 'g1', ids: ['a', 'b'], speaker: 'b', start: Date.now() };
        const coordinating = order();
        activeGroup = null;
        liveCallStarted(getBot('a'), { kind: 'tool', name: 'bash', call_id: 'c1', conversation: groupKey('g1') });
        return { dmOnly, coordinating, liveInGroup: order() };
    """)
    assert out["dmOnly"] == ["bot:thyca", "bot:b", "bot:a", "group:g1"]
    assert out["coordinating"][:2] == ["bot:thyca", "group:g1"]
    assert out["liveInGroup"] == ["bot:thyca", "group:g1", "bot:b", "bot:a"]


def test_pinned_bots_stay_above_pushed_up_activity(node: str) -> None:
    """Pinned bots (system, then favorites) always stay above entries that
    activity or a fresh chat pushes up — including a coordinating group."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'act', name: 'Active' },
            { id: 'fav', name: 'Fav' },
            { id: 'sys', name: 'Sys', system: true },
        ]));
        getBot('fav').favorite = true;
        getBot('act').state = 'working';
        getBot('act').activityAt = 99999;
        getBot('fav').activityAt = 0;
        groups.length = 0;
        groups.push({ id: 'g1', title: 'Nhóm 1', subtitle: 'x', bots: ['act'], updatedAtMs: 99999 });
        activeGroup = { id: 'g1', ids: ['act'], speaker: 'act', start: Date.now() };
        return teamEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id));
    """)
    assert out == ["bot:sys", "bot:fav", "group:g1", "bot:act"]


def test_group_card_has_pin_and_info_actions(node: str) -> None:
    """Group cards carry the same two buttons as bot cards: a star pin (kept on
    this device, joining the favorite tier below system bots) and an info
    button opening the group drawer with its members."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([
            { id: 'sys', name: 'Sys', system: true },
            { id: 'a', name: 'Alpha', role: 'Dev' },
            { id: 'b', name: 'Beta' },
        ]));
        groups.length = 0;
        groups.push({ id: 'g1', title: 'Nhóm 1', subtitle: '2 người bạn', bots: ['a', 'b'], favorite: false });
        getBot('a').state = 'working';
        renderTeam();
        const row = $('.group-card'), star = $('.favorite', row);
        const read = () => ({ order: $$('#team-bot-list .bot-card').map(el => el.dataset.group || el.dataset.botId), stored: groupFavoriteIds().has('g1'), pressed: star.getAttribute('aria-pressed'), label: star.getAttribute('aria-label'), toast: $('#toast').textContent });
        star.click();
        const pinned = read();
        star.click();
        const loose = read();
        $('.info-button', row).click();
        const drawer = { name: $('#bot-drawer-name').textContent, title: $('#bot-drawer-body h3').textContent, open: $('#bot-drawer').open,
                         members: $$('.group-info-member').map(el => [$('strong', el).textContent, $('small', el).textContent, $('.group-info-state', el).textContent]) };
        return { pinned, loose, drawer, asked: ThycaRouter.dispatched.length };
    """)
    assert out["pinned"] == {"order": ["sys", "g1", "a", "b"], "stored": True, "pressed": "true", "label": "Bỏ ghim nhóm Nhóm 1", "toast": "Đã ghim nhóm Nhóm 1."}
    assert out["loose"] == {"order": ["sys", "a", "b", "g1"], "stored": False, "pressed": "false", "label": "Ghim nhóm Nhóm 1", "toast": "Đã bỏ ghim nhóm Nhóm 1."}
    assert out["drawer"] == {
        "name": "Thông tin nhóm", "title": "Nhóm 1", "open": True,
        "members": [["Alpha", "Dev", "Đang làm việc"], ["Beta", "", "Sẵn sàng"]],
    }
    assert out["asked"] == 0


def test_group_chips_follow_the_panel_order(node: str) -> None:
    """Every group gets a chip in the left side column in the team panel's
    order, with no limit; the open group is marked."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'sys', name: 'Sys', system: true }, { id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }]));
        groups.length = 0;
        groups.push(...[1, 2, 3, 4].map(n => ({ id: 'g' + n, title: 'Nhóm ' + n, subtitle: 'x', bots: ['a', 'b'], updatedAtMs: 5000 - n * 1000 })));
        const chips = () => $$('.group-chip').map(el => el.dataset.groupId + (el.getAttribute('aria-current') ? '*' : ''));
        currentConversation = 'dm:sys'; selectedBot = 'sys';
        renderTeam();
        const recent = chips();
        setGroupActivity('g3', 'a');
        const live = chips();
        setGroupActivity(null);
        currentConversation = groupKey('g4');
        updateCards();
        return { recent, live, open: chips(), inSide: $('#group-chips').closest('#group-side') !== null, chatOnly: $('#group-side').classList.contains('chat-only') };
    """)
    assert out["recent"] == ["g1", "g2", "g3", "g4"]
    assert out["live"] == ["g3", "g1", "g2", "g4"]
    assert out["open"] == ["g1", "g2", "g3", "g4*"]
    assert out["inSide"] is True and out["chatOnly"] is True

def test_card_status_line_follows_the_state(node: str) -> None:
    """A bot card has one size in every state. Its last line says what the bot
    is doing while it works and the plain state label otherwise, and the card
    has an info button but nothing that folds open."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }]));
        renderTeam();
        const el = $('#bot-a'), shape = () => el.children.map(x => x.className).join();
        const seq = ['idle', 'working', 'idle', 'thinking', 'done'].map(state => {
            getBot('a').state = state;
            updateCard(getBot('a'));
            return { state: el.dataset.state, info: $('.info-label', el).textContent, shape: shape() };
        });
        return { seq, actions: $$('button', el).map(x => x.dataset.action), folds: $$('details,[aria-expanded]', el).length };
    """)
    assert [(s["state"], s["info"]) for s in out["seq"]] == [
        ("idle", "Sẵn sàng"), ("working", "Đang làm việc"), ("idle", "Sẵn sàng"), ("thinking", "Đang suy nghĩ"), ("done", "Đã hoàn tất"),
    ]
    assert {s["shape"] for s in out["seq"]} == {"bot-select,pill-slot,card-tool favorite,card-tool info-button"}
    assert out["actions"] == ["select", "favorite", "info"] and out["folds"] == 0


def test_dock_keeps_its_order_and_shows_who_is_busy(node: str) -> None:
    """The dock always shows the bots in the same order, whatever they do: work
    shows as a busy mark and a look instead. Being called by name changes the
    look for a moment, not the busy mark. Two bots that talk are paired."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca', system: true, role: 'Quản lý' },
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
            { id: 'c', name: 'Gamma' },
        ]));
        currentConversation = 'dm:thyca'; selectedBot = 'thyca';
        renderTeam();
        const read = () => ({ order: __dock.last.team.map(x => x.id).join(), chosen: __dock.last.chosen, busy: __dock.last.team.filter(x => x.busy).map(x => x.id), moods: __dock.last.team.map(x => x.mood), pairs: __dock.last.pairs, now: $('#now').children.map(x => x.textContent) });
        const start = read();
        getBot('b').state = 'working'; getBot('c').state = 'waiting'; getBot('a').state = 'error';
        updateCards();
        const active = read();
        mentionBot('b');
        const called = read();
        getBot('b').mentioned = false; getBot('b').state = 'idle';
        updateCard(getBot('b'));
        const after = read();
        setPeerExchange({ a: 'thyca', b: 'c', sender: 'c' });
        const talking = read();
        const label = __dock.last.team[1].label;
        __dock.hooks.onPeek('b');
        const peek = $('#now').children.map(x => x.textContent);
        __dock.hooks.onPeek(null);
        return { start, active, called, after, talking, label, peek, back: read().now };
    """)
    order = "thyca,a,b,c"
    assert out["start"] == {"order": order, "chosen": ["thyca"], "busy": [], "moods": ["idle"] * 4, "pairs": [], "now": ["Thyca", "Quản lý"]}
    assert out["active"]["order"] == order and out["active"]["moods"] == ["idle", "error", "working", "waiting"]
    assert "b" in out["active"]["busy"] and "a" not in out["active"]["busy"] and "thyca" not in out["active"]["busy"]
    assert out["called"]["moods"] == ["idle", "error", "mention", "waiting"] and "b" in out["called"]["busy"]
    assert out["after"]["moods"][2] == "idle" and "b" not in out["after"]["busy"]
    assert out["talking"]["pairs"] and all(set(pair) <= {"thyca", "c"} for pair in out["talking"]["pairs"])
    assert out["label"] == "Trò chuyện với Alpha · Có lỗi xảy ra"
    assert out["peek"] == ["Beta", ""] and out["back"] == ["Thyca", "Quản lý"]


def test_version_stamp_and_page_links(node: str) -> None:
    """The version stays visible in the menu and on the locked gate, never as a
    header wordmark, and the router marks the open page and locks the rest
    while setup is not finished."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    header = html.split('<header class="sky">', 1)[1].split("</header>", 1)[0]
    assert "version" not in header and "wordmark" not in header
    menu = html.split('id="menu" popover', 1)[1].split("<section", 1)[0]
    gate = html.split('id="vault-unlock-gate"', 1)[1].split("</section>", 1)[0]
    for part in (menu, gate):
        assert '<span class="version-brand">thyca</span><span class="version-tag">v0.91.0.dev0</span>' in part
    router = ROUTER_JS.read_text(encoding="utf-8")
    lock = router.split("function setNavigationLock", 1)[1].split("\n  }\n", 1)[0]
    for chrome in ("$('#team-open').disabled = locked", "$('#menu-open').disabled = locked", "$('#work-open').disabled = locked",
                   "$('#group-side').inert = locked", "$('#work-side').inert = locked", "$('#dock').inert = locked"):
        assert chrome in lock, chrome
    assert "link.dataset.pageLink === 'provider'" in lock and "setup-disabled" in lock
    out = _run(node, """
        const menu = $('#menu'), open = $('#menu-open');
        open.click();
        const shown = menu.popoverOpen;
        $('#theme-toggle').click();
        const kept = menu.popoverOpen;
        $('#page-links a').click();
        return { shown, kept, closed: menu.popoverOpen };
    """)
    assert out == {"shown": True, "kept": True, "closed": False}


def test_provider_syncs_external_config_saved(node: str) -> None:
    """provider.js skips background GET /api/config while inactive on
    thyca:config-saved, syncs on onEnter() when clean, and syncs live when
    active without clobbering dirty editor drafts."""
    out = _run(node, r"""
        const server = {
            revision: 'rev-1',
            values: {
                providers: { alpha: { baseUrl: 'https://alpha.invalid/v1', api: 'openai_chat', apiKey: '' } },
                models: { 'alpha-m': { provider: 'alpha', contextTokens: 195000 } },
                defaultProvider: 'alpha',
                defaultModel: 'alpha-m',
                limits: { loopMax: 80, hotTailKB: 4, contextTokens: 195000 },
            },
            meta: { providers: { alpha: true } },
            schema: { sections: [{ key: 'limits', fields: [
                { key: 'limits.contextTokens', min: 1000, max: 2000000 },
            ] }] },
        };
        const saved = () => dispatchEvent(new CustomEvent('thyca:config-saved'));
        let gets = 0;
        installFetch((url) => {
            if (url === '/api/config') { gets++; return server; }
            return {};
        });
        await __controller.ready;
        await reloadConfig();
        const afterInitial = { gets, ctx: $('#m-context').value };

        let active = false;
        ctx.isActive = () => active;
        server.revision = 'rev-2';
        server.values.models['alpha-m'].contextTokens = 210000;
        server.values.limits.contextTokens = 210000;
        saved();
        await tick(10);
        const whileInactive = { gets, ctx: $('#m-context').value };

        active = true;
        __controller.onEnter();
        await tick(10);
        const afterEnter = { gets, ctx: $('#m-context').value };

        server.revision = 'rev-3';
        server.values.models['alpha-m'].contextTokens = 225000;
        $('#m-context').value = '99999';
        saved();
        await tick(10);
        const whileDirty = { gets, ctx: $('#m-context').value };

        cancelEditor();
        saved();
        await tick(10);
        const whenCleanActive = { gets, ctx: $('#m-context').value };
        return { afterInitial, whileInactive, afterEnter, whileDirty, whenCleanActive };
    """, via="provider")
    assert out["afterInitial"]["ctx"] == "195000"
    assert out["whileInactive"] == out["afterInitial"]
    assert out["afterEnter"]["gets"] == out["afterInitial"]["gets"] + 1
    assert out["afterEnter"]["ctx"] == "210000"
    assert out["whileDirty"]["gets"] == out["afterEnter"]["gets"]
    assert out["whileDirty"]["ctx"] == "99999"
    assert out["whenCleanActive"]["gets"] == out["whileDirty"]["gets"] + 1
    assert out["whenCleanActive"]["ctx"] == "225000"


def test_provider_external_sync_preserves_new_discovery_and_empty_model(node: str) -> None:
    """syncExternalConfig() preserves an empty __new__ connection, keeps
    non-stale state.discovery results, and avoids jumping back to defaultModel
    when the user intentionally chose empty model selection."""
    out = _run(node, r"""
        const server = {
            revision: 'rev-1',
            values: {
                providers: { alpha: { baseUrl: 'https://alpha.invalid/v1', api: 'openai_chat', apiKey: '' } },
                models: { 'alpha-m': { provider: 'alpha', contextTokens: 195000 } },
                defaultProvider: 'alpha',
                defaultModel: 'alpha-m',
                limits: { loopMax: 80, hotTailKB: 4, contextTokens: 195000 },
            },
            meta: { providers: { alpha: true } },
            schema: { sections: [{ key: 'limits', fields: [
                { key: 'limits.contextTokens', min: 1000, max: 2000000 },
            ] }] },
        };
        installFetch((url) => {
            if (url === '/api/config') return server;
            if (url === '/api/onboarding/verify') return { models: ['vendor/a', 'vendor/b'] };
            return {};
        });
        await __controller.ready;
        await reloadConfig();

        // Case A: __new__ connection is preserved across clean external sync.
        openNewConnection();
        server.revision = 'rev-2';
        server.values.limits.contextTokens = 205000;
        dispatchEvent(new CustomEvent('thyca:config-saved'));
        await tick(10);
        const afterNewSync = {
            editingProvider: state.editingProvider,
            newTabActive: $('#new-connection').getAttribute('aria-selected') === 'true',
            dirty: editorIsDirty(),
        };

        // Case B: alpha + empty model + discovery results are preserved.
        openExistingConnection('alpha');
        await verifyQuick();
        chooseModel('');
        state.modelBaseline = modelFieldsSnapshot();
        state.editorBaseline = editorSnapshot();
        syncDirtyStatus();
        const revBefore = state.connectionRevision;
        server.revision = 'rev-3';
        server.values.limits.contextTokens = 215000;
        server.values.models['alpha-m'].contextTokens = 215000;
        dispatchEvent(new CustomEvent('thyca:config-saved'));
        await tick(10);
        const afterAlphaEmptySync = {
            editingProvider: state.editingProvider,
            selectedModel: state.selectedModel,
            picker: $('#m-picker').value,
            discoveryModels: state.discovery ? [...state.discovery.models] : null,
            revSame: state.connectionRevision === revBefore,
            dirty: editorIsDirty(),
        };
        return { afterNewSync, afterAlphaEmptySync };
    """, via="provider")
    assert out["afterNewSync"] == {"editingProvider": "", "newTabActive": True, "dirty": False}
    assert out["afterAlphaEmptySync"] == {
        "editingProvider": "alpha",
        "selectedModel": "",
        "picker": "__choose__",
        "discoveryModels": ["vendor/a", "vendor/b"],
        "revSame": True,
        "dirty": False,
    }


def test_memories_on_route_updates_the_scope_immediately(node: str) -> None:
    """onRoute() highlights whose journal is open right away, when scoping to a
    bot or back to the whole team, without waiting for /api/memory/stats.
    Clicking the highlighted bot clears the filter."""
    out = _run(node, r"""
        let resolveStats = null;
        installFetch((url) => {
            if (url === '/api/bots') return { bots: [{ id: 'thyca', name: 'Thyca', system: true }, { id: 'coder', name: 'Coder' }] };
            if (url === '/api/conversations') return { conversations: [] };
            if (url.startsWith('/api/memory/stats')) return new Promise(r => { resolveStats = () => r({ total: 0, leaves: [] }); });
            return {};
        });
        await tick(20);
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true }, { id: 'coder', name: 'Coder' }]));
        renderTeam();
        ThycaRouter.dispatch = (action, id) => { if (action === 'selectBot') __controller.selectBot(id); };
        const read = () => [memState.scope, ThycaRouter.highlighted, ThycaRouter.highlightedBot(), $('#memory-title').textContent, $('#memory-scope')];
        __controller.onRoute({ search: '?bot=coder', hash: '' });
        const scoped = read();
        $('#team-bot-list .bot-card[data-bot-id="coder"] .bot-select').click();
        const byBot = read();
        __controller.onRoute({ search: '?bot=coder', hash: '' });
        __controller.onRoute({ search: '', hash: '' });
        const cleared = read();
        if (resolveStats) resolveStats();
        return { scoped, byBot, cleared };
    """, via="memories")
    assert out["scoped"] == ["coder", "coder", "coder", "Nhật ký", None]
    assert out["byBot"] == out["cleared"] == ["", "", "", "Nhật ký", None]


def test_every_page_has_a_heading_and_its_actions(node: str) -> None:
    """Each page starts with one h1 the router can focus. Actions sit where the
    page needs them: the profile's in its heading, saving under the provider
    form, the range note beside the range. A private chat keeps its title for
    screen readers only; a group chat shows it with pin and info buttons."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    chat_head = html.split('<header class="chat-title-head">', 1)[1].split("</header>", 1)[0]
    assert chat_head.count("<h1") == 1 and 'id="group-pin"' in chat_head and 'id="group-about"' in chat_head
    toolbar = html.split('<div class="composer-toolbar">', 1)[1].split('id="mention-popup"', 1)[0]
    for gone in ("run-demo", "delete-group", "conversation-info", "head-actions"):
        assert gone not in html, gone
    assert 'id="send-message"' in toolbar and 'id="stop-button"' in toolbar
    chat_css = CHAT_CSS.read_text(encoding="utf-8")
    assert "clip-path:inset(50%)" in chat_css.split('.chat-workspace:not([data-kind="group"])>.chat-title-head{', 1)[1].split("}", 1)[0]

    page = {name: html.split(f'<template id="tpl-{name}">', 1)[1].split("</template>", 1)[0] for name in ("profile", "provider", "memories", "dashboard")}
    for name, markup in page.items():
        head = markup.split('<header class="page-head">', 1)[1].split("</header>", 1)[0]
        assert head.count("<h1") == 1 == markup.count("<h1"), name
        assert "sr-only" not in head, name
    assert 'id="profile-actions"' in page["profile"].split("</header>", 1)[0] and '<div id="profile-root"></div>' in page["profile"]
    footer = page["provider"].split('<div class="editor-footer">', 1)[1].split("</div>", 1)[0]
    assert 'id="save-status"' in footer and 'id="save-use"' in footer
    dash_head = page["dashboard"].split('<header class="page-head">', 1)[1].split("</header>", 1)[0]
    assert 'id="usage-controls"' in dash_head and 'id="range-note"' not in page["dashboard"] and "usage-range" not in page["dashboard"]
    controls = dash_head.split('id="usage-controls"', 1)[1]
    for label in ("Token", "Chi phí", "Trace", "1 ngày", "7 ngày", "30 ngày"):
        assert f">{label}</button>" in controls, label
    out = _run(node, _CHAT_SEED + """
        const read = () => ({ kind: $('#chat-workspace').dataset.kind, title: $('#group-status').textContent, pin: $('#group-pin').getAttribute('aria-label') });
        syncStage();
        const dm = read().kind;
        groups.push({ id: 'g1', title: 'Nhóm', bots: ['thyca', 'coder'], subtitle: '2 người bạn' });
        currentConversation = groupKey('g1');
        syncStage();
        const group = read();
        $('#group-pin').click();
        $('#group-about').click();
        return { dm, group, pinned: groups[0].favorite, drawer: $('#bot-drawer-name').textContent };
    """)
    assert out["dm"] == "dm"
    assert out["group"] == {"kind": "group", "title": "2 người bạn · Sẵn sàng", "pin": "Ghim nhóm Nhóm"}
    assert out["pinned"] is True and out["drawer"] == "Thông tin nhóm"


def test_team_panel_opens_on_the_chosen_bot(node: str) -> None:
    """The team button opens the panel with the focus on the chosen bot, stops
    a running show, and turns every cat toward the chosen one. Closing by the
    button or by a click outside works; a click inside does not close it."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }, { id: 'c', name: 'Gamma' }]));
        currentConversation = 'dm:b'; selectedBot = 'b';
        renderTeam();
        const turned = [], dialog = $('#team-dialog');
        dialog.box = { x: 100, y: 100, width: 600, height: 400 };
        $$('#team-bot-list .bot-card').forEach((el, at) => {
            const cat = $('planet-cat', el);
            for (const part of [cat, $('.card-view', el)]) part.box = { x: 100 + at * 200, y: 100, width: 100, height: 100 };
            cat.attend = (x, y) => turned.push([cat.dataset.botAvatar, x, y]);
        });
        $('#team-open').click();
        const opened = { open: dialog.open, focus: document.activeElement.closest('.bot-card')?.dataset.botId, stopped: __dock.calls('stop').length };
        dialog.fire('click', { clientX: 300, clientY: 300 });
        const inside = dialog.open;
        dialog.fire('click', { clientX: 20, clientY: 20 });
        const outside = dialog.open;
        openTeam();
        $('.dialog-close', dialog).click();
        const byButton = dialog.open;
        Object.assign(ThycaRouter, { page: 'memories', highlighted: '' });
        updateCards();
        openTeam();
        return { opened, turned: turned.slice(0, 3), inside, outside, byButton, first: document.activeElement.closest('.bot-card')?.dataset.botId };
    """)
    assert out["opened"] == {"open": True, "focus": "b", "stopped": 1}
    assert out["turned"] == [["a", 2, 0], ["b", 0, 0], ["c", -2, 0]]
    assert out["inside"] is True and out["outside"] is False and out["byButton"] is False
    assert out["first"] == "a"


def test_group_title_is_shown_and_escaped(node: str) -> None:
    """A group summary carrying a title shows that title on its card and chip
    as plain text; a summary without one keeps the shared label."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca' }, { id: 'coder' }]));
        installFetch((url) => url === '/api/conversations' ? { conversations: [
            { group_id: 'group-11111111111111111111111111111111', kind: 'group', title: 'Ke hoach <b>tuan</b>', bots: ['thyca', 'coder'], turns: 2, updated_at: new Date().toISOString() },
            { group_id: 'group-22222222222222222222222222222222', kind: 'group', bots: ['thyca', 'coder'], turns: 0, updated_at: new Date().toISOString() },
        ] } : {});
        await refreshConversations();
        renderTeam();
        return {
            titles: groups.map(g => g.title),
            coderLabels: bots[1].conversations.map(s => s[1]),
            cards: $$('.group-card .bot-name').map(el => el.textContent),
            chips: $$('.group-chip').map(chip => [...chip.children].find(el => el.tag === 'span' && !el.classList.contains('group-cluster'))?.textContent),
            bold: $$('#team-bot-list b,#group-chips b').filter(el => !el.classList.contains('bot-name')).length,
            html: groupRowHtml(groups.find(g => g.title.includes('tuan'))),
        };
    """)
    assert out["titles"] == ["Ke hoach <b>tuan</b>", "Nhóm chưa đặt tên"]
    assert "Ke hoach <b>tuan</b>" in out["coderLabels"]
    assert sorted(out["cards"]) == sorted(out["chips"]) == sorted(out["titles"])
    assert "Ke hoach &lt;b&gt;tuan&lt;/b&gt;" in out["html"]
    assert "<b>tuan</b>" not in out["html"] and out["bold"] == 0

def test_group_dialog_has_required_name_input() -> None:
    """The create-group dialog offers a short required name with a hint."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    form = html.split('id="group-form"', 1)[1].split("</form>", 1)[0]
    field = form.split('id="group-name"', 1)[1].split(">", 1)[0]
    assert 'maxlength="80"' in field and "required" in field
    assert "3–5 từ" in form

def test_every_planet_and_scene_is_offered(node: str) -> None:
    """All 10 planets, every scene and every look the page can ask for exist in
    the engine; a bot that is away leaves an empty seat; a group of seven shows
    five members and +2."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster(['thyca', 'coder', 'researcher', 'debugger', 'architect', 'ops', 'scribe'].map(id => ({ id, name: id, system: id === 'thyca' }))));
        const b = bots[0], read = html => { const el = document.createElement('div'); el.innerHTML = html; return el; };
        const drawn = SOLAR_PLANETS.flatMap(p => ['size-xs', 'size-md', 'size-xl'].map(size => {
            wearPlanet(b, p.id);
            const cat = read(avatar(b, 'idle', size)).firstElementChild;
            return cat.dataset.planet === p.id && Boolean(PLANETS[p.id]) && !/NaN|undefined/.test(cat.outerHTML);
        }));
        const away = read(card(b)), seat = read(renderGroupLineup([bots[1]], { groupId: 'g', presentIds: [] }));
        const seven = read(renderGroupLineup(bots, { groupId: 'g7', coordinating: true, speakerId: 'ops' }));
        return {
            planets: SOLAR_PLANET_IDS, engine: Object.keys(PLANETS).sort(), drawn: [drawn.length, drawn.every(Boolean)],
            scenes: Object.keys(SCENES), cast: Object.values(SCENES).every(s => s.label && typeof s.play === 'function' && [s.source, ...(s.needs || []), ...(s.cast || [])].filter(Boolean).every(id => PLANETS[id])),
            home: $$('.empty-seat', away).length, seat: [$$('.empty-seat', seat).length, $$('planet-cat', seat).length, $('.group-slot', seat).dataset.seatEmpty],
            seven: [$$('.group-slot', seven).length, $('.group-slot-more', seven).textContent, $('.is-speaker', seven).dataset.memberId],
            bad: ThycaShell.setBotPlanet('thyca', 'krypton'),
        };
    """)
    planets = ["sun", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
    assert out["planets"] == planets and out["engine"] == sorted(planets)
    assert out["drawn"] == [30, True]
    assert out["scenes"] == ["comet", "flare", "ring", "flyby", "ice", "bowling", "gust", "sauna", "dust", "heart", "blood", "moons", "eclipse", "yawn"]
    assert out["cast"] is True
    assert out["home"] == 0 and out["seat"] == [1, 0, "true"]
    assert out["seven"] == [5, "+2", "ops"]
    assert out["bad"] is False


def test_wcag_theme_contrast_and_theme_toggle(node: str) -> None:
    """The page theme of all 10 planets passes the WCAG floors on every surface
    in both modes (ink >= 7.0, muted >= 4.7, bot name and button text >= 4.5,
    field borders >= 3 on the surfaces that carry them), and the theme switch
    is kept and re-colours every bot."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true }]));
        renderTeam();
        const surfaces = ['sky', 'sheet', 'raised', 'bubble', 'chip'];
        const lowest = (mode, role, on = surfaces) => Math.min(...SOLAR_PLANETS.flatMap(p => { const theme = AgentTheme.themeOf(p.color, mode); return on.map(s => AgentTheme.contrast(theme[role], theme[s])); }));
        const floors = Object.fromEntries(['light', 'dark'].map(mode => [mode, { ink: lowest(mode, 'ink'), muted: lowest(mode, 'muted'), name: lowest(mode, 'name'), label: Math.min(lowest(mode, 'label', ['fill']), lowest(mode, 'label', ['press'])), edge: lowest(mode, 'edge', ['raised', 'sheet', 'sky']) }]));
        const look = () => ({ theme: ThycaShell.getTheme(), kept: JSON.parse(localStorage.getItem('thyca.ui.preferences'))?.theme ?? null, html: document.documentElement.dataset.theme, sky: document.documentElement.style.getPropertyValue('--sky'), chrome: $('meta[name="theme-color"]').getAttribute('content'), checked: ['#theme-toggle', '#vault-gate-theme-toggle'].map(id => $(id).getAttribute('aria-checked')) });
        const skies = Object.fromEntries(['light', 'dark'].map(mode => [mode, AgentTheme.themeOf(bots[0].color, mode).sky]));
        const start = look();
        ThycaShell.setTheme('dark');
        const dark = look();
        $('#theme-toggle').click();
        return { floors, skies, start, dark, light: look() };
    """)
    for mode, low in out["floors"].items():
        assert low["ink"] >= 7.0 and low["muted"] >= 4.7, (mode, low)
        assert low["name"] >= 4.5 and low["label"] >= 4.5 and low["edge"] >= 3.0, (mode, low)
    sky = out["skies"]
    assert out["start"] == {"theme": "light", "kept": None, "html": "light", "sky": sky["light"], "chrome": sky["light"], "checked": ["false", "false"]}
    assert out["dark"] == {"theme": "dark", "kept": "dark", "html": "dark", "sky": sky["dark"], "chrome": sky["dark"], "checked": ["true", "true"]}
    assert out["light"] == {**out["start"], "kept": "light"}


def test_normalize_bot_action_object_and_waiting_confused(node: str) -> None:
    """Object current_action extracts .name cleanly and waiting on user/private
    maps to confused rather than generic waiting."""
    out = _run(node, r"""
        localStorage.clear();
        const b1 = normalizeBot({
            id: 'coder',
            agent_status: { state: 'running', current_action: { name: 'bash', detail: 'pytest' }, room_id: 'group-1' },
        }, 0);
        const b2 = normalizeBot({
            id: 'thyca',
            agent_status: { state: 'waiting', waiting_on: { kind: 'user' } },
        }, 1);
        return { s1: b1.state, sum1: b1.summary, room1: b1.roomId, s2: b2.state, wo2: b2.waitingOn };
    """)
    assert out["s1"] == "group" and out["sum1"] == "bash" and out["room1"] == "group-1"
    assert out["s2"] == "confused" and out["wo2"] == {"kind": "user"}


def test_away_in_group_pill_two_phase_and_return_animation(node: str) -> None:
    """Two-phase group orchestration shows everyone working together
    (speakerId=null) before putting one speaker forward, marks the members' own
    cards as away with a pill that jumps to the group, and lets them land again
    when the group is left."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        groups.length = 0;
        groups.push({ id: 'g1', title: 'Đội Sáng Tạo', bots: ['thyca', 'coder'], subtitle: '2 người bạn' });
        renderTeam();
        const group = $('.group-card'), own = $('#bot-thyca');
        const read = () => ({ meta: $('.group-meta', group).textContent, coordinating: group.dataset.coordinating,
            slots: $$('.group-slot', group).map(el => [el.dataset.memberId, el.classList.contains('is-speaker'), el.dataset.seatEmpty ?? null]).sort(),
            away: own.dataset.away, role: $('.bot-role', own).textContent, cat: $('planet-cat', own).dataset.away, pill: $('.pill-slot', own).textContent });
        const before = read();
        setGroupActivity('g1', null);
        const huddle = read();
        setGroupActivity('g1', 'coder');
        const speaker = read();
        $('.away-pill', own).click();
        setGroupActivity(null);
        markReturningBots(['thyca']);
        const landing = $('.card-view', own).className;
        await tick(600);
        return { before, huddle, speaker, after: read(), asked: ThycaRouter.dispatched, landing, landed: $('.card-view', own).className };
    """)
    home = {"away": "false", "role": "", "cat": "false", "pill": ""}
    gone = {"away": "true", "role": "Đang ở nhóm · Đội Sáng Tạo", "cat": "true", "pill": "Đội Sáng Tạo ↗"}
    assert out["before"] == {"meta": "Sẵn sàng", "coordinating": "false", "slots": [["coder", False, "true"], ["thyca", False, "true"]], **home}
    assert out["huddle"] == {"meta": "Đang cùng làm việc", "coordinating": "true", "slots": [["coder", False, None], ["thyca", False, None]], **gone}
    assert out["speaker"] == {"meta": "Coder đang nói", "coordinating": "true", "slots": [["coder", True, None], ["thyca", False, None]], **gone}
    assert out["after"] == out["before"]
    assert out["asked"] == [["loadConversation", "group:g1", "thyca"]]
    assert out["landing"] == "card-view just-returned" and out["landed"] == "card-view"


def test_peer_exchange_cards_and_modal_facing(node: str) -> None:
    """2-bot and multi-bot peer exchange update participant cards and pair them
    on the dock, lock a single default focus peer for multi-bot hubs, clear
    cleanly, and openExchangeModal renders cats that face each other."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca', role: 'Quản lý' },
            { id: 'coder', name: 'Coder' },
            { id: 'researcher', name: 'Researcher' },
        ]));
        installFetch(() => ({ messages: [] }));
        renderTeam();
        const read = id => { const el = $('#bot-' + id), pill = $('.peer-pill', el); return [$('.bot-role', el).textContent, pill?.dataset.dir ?? null, pill?.textContent ?? null]; };
        const all = () => ({ thyca: read('thyca'), coder: read('coder'), researcher: read('researcher'), pairs: __dock.last.pairs });
        const before = all();
        ThycaShell.setPeerExchange({ a: 'thyca', b: 'coder', sender: 'thyca' });
        const during = all();
        ThycaShell.setPeerExchange({ a: 'thyca', b: 'coder', peers: ['coder', 'researcher'], sender: 'coder' });
        const multi = all(), multiEx = ThycaShell.getPeerExchange();
        ThycaShell.setPeerExchange(null);
        const after = all();
        await openExchangeModal('thyca', 'coder');
        return { before, during, multi, multiEx, after, faces: $$('#exchange-modal-title planet-cat').map(el => [el.dataset.botAvatar, el.dataset.peerFace]), open: $('#exchange-modal').open };
    """)
    assert out["during"]["thyca"] == ["Đang gửi → Coder", "out", "→ Coder"]
    assert out["during"]["coder"] == ["Đang nhận ← Thyca", "in", "← Thyca"]
    assert out["during"]["researcher"] == ["", None, None]
    assert out["during"]["pairs"] == [["coder", "thyca"], ["thyca", "coder"]]
    assert out["multiEx"] == {"a": "thyca", "b": "coder", "peers": ["coder", "researcher"], "sender": "coder"}
    assert out["multi"]["thyca"] == ["Đang trao đổi · 2 bot", "in", "⇄ 2 bot"]
    assert out["multi"]["coder"][0] == "Đang gửi → Thyca" and out["multi"]["researcher"][0] == "Đang gửi → Thyca"
    assert out["multi"]["pairs"] == [["coder", "thyca"], ["researcher", "thyca"], ["thyca", "coder"]]
    assert out["after"] == out["before"] and out["before"]["thyca"] == ["Quản lý", None, None]
    assert out["open"] is True
    assert sorted(out["faces"]) == [["coder", "left"], ["thyca", "right"]] or sorted(out["faces"]) == [["coder", "right"], ["thyca", "left"]]


def test_provider_pv_key_shy_and_reveal_lifecycle(node: str) -> None:
    """While the API key field is in use the bots look away; showing the key
    makes them peek; leaving the field or the page brings them back and hides
    the key again."""
    out = _run(node, r"""
        installFetch((url) => url === '/api/config' ? { values: { providers: {}, models: {}, limits: {} }, meta: { providers: {} }, schema: { sections: [] } } : {});
        await __controller.ready;
        const key = $('#pv-key'), toggle = $('#pv-key-toggle');
        const read = () => ({ shy: __dock.calls('shy').at(-1)?.[0] ?? null, type: key.type, pressed: toggle.getAttribute('aria-pressed'), words: toggle.textContent });
        const start = read();
        key.focus();
        const focused = read();
        toggle.click();
        const revealed = read();
        toggle.click();
        const hidden = read();
        toggle.click();
        __controller.onLeave();
        return { start, focused, revealed, hidden, left: read() };
    """, via="provider")
    rest = {"type": "password", "pressed": "false", "words": "Hiện"}
    assert out["start"] == {"shy": None, **rest}
    assert out["focused"] == {"shy": "hide", **rest}
    assert out["revealed"] == {"shy": "peek", "type": "text", "pressed": "true", "words": "Ẩn"}
    assert out["hidden"] == {"shy": "hide", **rest}
    assert out["left"] == {"shy": False, **rest}


def test_update_card_moves_and_redraws_nothing_without_need(node: str) -> None:
    """Updating a bot whose place and group did not change must not detach or
    re-insert cards that are already in order, nor rebuild an unchanged group
    lineup or chip: a moved cat would restart its drawing."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', system: true }, { id: 'coder' }, { id: 'researcher' }]));
        groups.length = 0;
        groups.push({ id: 'group-11111111111111111111111111111111', title: 'Nhóm chung', subtitle: '2 người bạn', bots: ['thyca', 'coder'], updatedAtMs: 100 });
        renderTeam();
        const list = $('#team-bot-list'), insert = list.insertBefore.bind(list);
        let moves = 0;
        list.insertBefore = (node, ref) => { moves++; return insert(node, ref); };
        const lineup = $('.group-card .group-lineup'), chip = $('.group-chip'), cats = $$('#team-bot-list planet-cat');
        bots[0].mentioned = true;
        updateCard(bots[0]);
        bots[0].mentioned = false;
        updateCard(bots[0]);
        chip.focus();
        const quiet = { moves, lineup: $('.group-card .group-lineup') === lineup, chip: $('.group-chip') === chip, cats: $$('#team-bot-list planet-cat').every((cat, at) => cat === cats[at]) };
        bots[2].favorite = true;
        updateCards();
        groups[0].title = 'Tên mới';
        updateCards();
        const focus = [document.activeElement.className, [...document.activeElement.children].find(el => el.tag === 'span' && !el.classList.contains('group-cluster'))?.textContent, document.activeElement !== chip];
        return { quiet, focus, moves, order: list.children.map(el => el.dataset.botId || el.dataset.group), cats: cats.every(cat => cat.isConnected) };
    """)
    assert out["quiet"] == {"moves": 0, "lineup": True, "chip": True, "cats": True}
    assert out["focus"] == ["group-chip", "Tên mới", True], "a chip that is drawn again keeps the keyboard focus"
    assert out["moves"] == 1
    assert out["order"][:2] == ["thyca", "researcher"]
    assert out["cats"] is True


def test_mid_turn_reclick_preserves_active_group_and_dm_room_id_is_working(node: str) -> None:
    """Re-clicking the currently open running group preserves activeGroup and
    live messages; botStateFrom maps DM running room_id to 'working' and only
    group-* room_id to 'group'; syncRoster refreshes groups into DOM."""
    out = _run(node, _CHAT_SEED + r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        groups.length = 0;
        const G1 = 'group-dddddddddddddddddddddddddddddddd';
        const G2 = 'group-eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee';
        groups.push({ id: G1, title: 'Nhóm 1', bots: ['thyca', 'coder'], subtitle: '2 người bạn' });
        currentConversation = groupKey(G1); selectedBot = 'thyca';
        renderTeam();
        setGroupActivity(G1, 'thyca');
        runs.set(groupKey(G1), { botId: 'thyca', conversationId: groupKey(G1), node: document.createElement('article'), timers: [], tools: [] });
        $('#message-list').innerHTML = '<article class="running-response">live</article>';
        await loadConversation(groupKey(G1), 'thyca');
        const reclickKept = {
            activeId: activeGroup?.id || null,
            htmlKept: $('#message-list').innerHTML.includes('live'),
        };
        runs.delete(groupKey(G1));
        setGroupActivity(null);

        const dmRunning = botStateFrom({ id: 'thyca', status: 'active', agent_status: { state: 'running', room_id: 'thyca' } });
        const grpRunning = botStateFrom({ id: 'thyca', status: 'active', agent_status: { state: 'running', room_id: G1 } });

        installFetch((url) => {
            if (url === '/api/bots') return { bots: [{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }] };
            if (url === '/api/conversations') {
                return {
                    conversations: [
                        { kind: 'group', group_id: G1, title: 'Nhóm 1', bots: ['thyca', 'coder'], turns: 3 },
                        { kind: 'group', group_id: G2, title: 'Nhóm mới', bots: ['thyca', 'coder'], turns: 1 },
                    ],
                };
            }
            return {};
        });
        await syncRoster();
        return {
            reclickKept,
            dmRunning,
            grpRunning,
            groupCount: groups.length,
            g2InDom: Boolean($(`[data-group="${G2}"]`)),
        };
    """)
    assert out == {
        "reclickKept": {"activeId": "group-dddddddddddddddddddddddddddddddd", "htmlKept": True},
        "dmRunning": "working",
        "grpRunning": "group",
        "groupCount": 2,
        "g2InDom": True,
    }


def test_cross_page_group_navigation_and_studio_group_preview(node: str) -> None:
    """Non-chat pages route group:* loadConversation calls to chat?g=..., and
    Studio group preview finds a group containing the selected bot (or falls
    back cleanly without failing)."""
    for rel in (
        "dashboard/js/dashboard.js",
        "memories/js/memories.js",
        "profile/js/profile.js",
        "provider/js/provider.js",
    ):
        src = (UI / rel).read_text(encoding="utf-8")
        assert "parts?.kind === 'group'" in src
        assert "ctx.navigate('chat', { search: '?g=' + encodeURIComponent(parts.group_id), hash: '' })" in src

    out = _run(node, _CHAT_SEED + r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca' },
            { id: 'march7th', name: 'March 7th' },
            { id: 'searcher', name: 'Searcher' },
        ]));
        groups.length = 0;
        groups.push({ id: 'group-ffffffffffffffffffffffffffffffff', title: 'News', bots: ['march7th', 'searcher'], subtitle: '2 người bạn' });
        renderTeam();
        const read = () => ({ activeId: activeGroup?.id || null, speaker: activeGroup?.speaker || null, members: $$('#group-preview-members [data-speaker]').map(el => [el.dataset.speaker, el.getAttribute('aria-pressed')]) });
        openExpressionStudio('thyca');
        chooseExpression('group');
        const forNonMember = read();
        stopLab();
        openExpressionStudio('searcher');
        chooseExpression('group');
        const forMember = read();
        stopLab();
        return { forNonMember, forMember, after: activeGroup };
    """)
    assert out["forNonMember"]["activeId"] == "__studio__" and out["forNonMember"]["speaker"] == "thyca"
    assert out["forMember"]["activeId"] == "group-ffffffffffffffffffffffffffffffff" and out["forMember"]["speaker"] == "searcher"
    assert out["forMember"]["members"] == [["", None], ["thyca", "false"], ["march7th", "false"], ["searcher", "true"]]
    assert out["after"] is None


def test_an_answered_card_is_right_even_when_the_list_was_redrawn_meanwhile(node: str) -> None:
    """The conversation can be drawn again while the answer to a key, share or
    MCP card is still on its way. The card on the screen then shows the answer,
    and a card of another request is left alone."""
    out = _run(node, _CHAT_SEED + r"""
        const cards = {
            key: { type: 'key_box', request_id: 'r-key', bot_id: 'coder', key_id: 'img', label: 'Khóa ảnh', targets: ['mcp:img'] },
            share: { type: 'key_share_approval', request_id: 'r-share', owner_bot_id: 'coder', key_id: 'img', grantee_bot_id: 'thyca', targets: ['mcp:img'] },
            mcp: { type: 'mcp_approval', request_id: 'r-mcp', proposer_bot_id: 'coder', target_bot_id: 'coder', action: 'upsert', server_name: 'images', command: 'npx' },
        };
        const article = card => cardArticle({ content: '', meta: { card, bot_id: 'coder' }, tool_calls: [] }, { bot_id: 'coder' }, '08:50', false);
        const other = { ...cards.share, request_id: 'r-other' };
        const draw = card => { $('#message-list').innerHTML = article(card) + article(other); };
        const answers = {
            key: form => { $('[data-key-value]', form).value = 'fixture-value'; return submitKeyBoxForm(form); },
            share: submitKeyShareForm,
            mcp: submitMcpApprovalForm,
        };
        const seen = {};
        for (const [kind, card] of Object.entries(cards)) {
            let answer;
            installFetch(url => (url.includes('/approve') || url.includes('/fulfill') ? new Promise(done => { answer = done; }) : {}));
            draw(card);
            const sent = answers[kind]($('#message-list form'));
            await tick();
            draw(card);
            const waiting = $(`[data-${kind}-request-id="${card.request_id}"]`).classList.contains('is-resolved');
            answer({});
            const ok = await sent, shown = $(`[data-${kind}-request-id="${card.request_id}"]`);
            seen[kind] = { waiting, ok, resolved: shown.classList.contains('is-resolved'), form: Boolean($('form', shown)), other: $('[data-share-request-id="r-other"]').classList.contains('is-resolved') };
        }
        return seen;
    """)
    settled = {"waiting": False, "ok": True, "resolved": True, "form": False, "other": False}
    assert out == {"key": settled, "share": settled, "mcp": settled}
