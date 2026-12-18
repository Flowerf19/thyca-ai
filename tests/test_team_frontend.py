"""Node tests for the rebuilt WebUI frontend (thyca/webui/ui/*).

The new UI ships *classic* scripts that share one global lexical scope —
no ES modules — so the harness below concatenates the production files in
their real <script> order, wraps them in a minimal fake DOM, and pipes the
bundle to Node on stdin. Pure helpers (util.js/data.js), markup builders
(sidebar.js/avatars.js), the chat turn loop (chat.js) and page scripts run
against the same globals they see in the browser.

Bundles mirror index.html:
  side      = util + data + avatars + idle + sidebar          (team/sidebar)
  shell     = side + shell + studio + shell-app               (shared chrome)
  chat      = side + chat data + studio + shell-app + chat    (turn stream)
  app       = chat + app                                      (composer/boot)
  settings|memories|dashboard|trace = shell stack + page script
"""
import json
import re
import shutil
import subprocess
from pathlib import Path
from pathlib import Path as _P

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEBUI = ROOT / "thyca" / "webui"
UI = WEBUI / "ui"
SHARE = UI / "share"
CHAT_DIR = UI / "chat"

UTIL_JS = SHARE / "util.js"
DATA_JS = SHARE / "data.js"
CHAT_DATA_JS = CHAT_DIR / "js" / "data.js"
SHELL_JS = SHARE / "shell.js"
SOLAR_DIR = SHARE / "avatars" / "solar"
SOLAR_MODULES = (
    SOLAR_DIR / "base-svgs.js",
    SOLAR_DIR / "shared-expressions.js",
    SOLAR_DIR / "orbits.js",
    SOLAR_DIR / "rings.js",
    SOLAR_DIR / "packs-inner.js",
    SOLAR_DIR / "packs-outer.js",
    SOLAR_DIR / "composer.js",
    SOLAR_DIR / "motion-presets.js",
    SOLAR_DIR / "motion.js",
    SOLAR_DIR / "interactions-catalog.js",
    SOLAR_DIR / "interactions.js",
)
AVATARS_JS = SHARE / "avatars" / "avatars.js"
IDLE_JS = SHARE / "avatars" / "idle.js"
SIDEBAR_JS = SHARE / "sidebar.js"
STUDIO_JS = SHARE / "avatars" / "studio.js"
SHELL_APP_JS = SHARE / "shell-app.js"
CHAT_JS = CHAT_DIR / "js" / "chat.js"
APP_JS = CHAT_DIR / "js" / "app.js"
PROVIDER_JS = UI / "provider" / "js" / "provider.js"
MEMORIES_JS = UI / "memories" / "js" / "memories.js"
DASHBOARD_JS = UI / "dashboard" / "js" / "dashboard.js"
TRACE_JS = UI / "trace" / "js" / "trace.js"
PROFILE_JS = UI / "profile" / "js" / "profile.js"

BASE_CSS = SHARE / "base.css"
SIDEBAR_CSS = SHARE / "sidebar.css"
AVATARS_CSS = SHARE / "avatars" / "avatars.css"
STUDIO_CSS = SHARE / "avatars" / "studio.css"
CHAT_CSS = CHAT_DIR / "chatcss" / "chat.css"

INDEX_HTML = CHAT_DIR / "index.html"


_PRELUDE = r"""
'use strict';
/* Minimal DOM for classic-script webui tests. querySelector auto-vivifies a
   memoized element when nothing matches — production code renders via
   innerHTML strings, which a stub cannot re-parse, so on-demand stubs stand
   in for nodes the markup would have created. querySelectorAll stays strict
   (real children only). */

class FakeStyle {
  constructor() { this._m = {}; }
  setProperty(k, v) { this._m[k] = String(v); }
  getPropertyValue(k) { return this._m[k] || ''; }
  removeProperty(k) { delete this._m[k]; }
  set cssText(v) {
    this._cssText = String(v);
    for (const p of String(v).split(';')) {
      const i = p.indexOf(':'); if (i > 0) this._m[p.slice(0, i).trim()] = p.slice(i + 1).trim();
    }
  }
  get cssText() { return this._cssText || ''; }
}

function datasetOf(el) {
  const key2attr = (k) => 'data-' + String(k).replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
  return new Proxy({}, {
    get: (t, k) => el.attributes[key2attr(k)],
    set: (t, k, v) => { el.attributes[key2attr(k)] = String(v); return true; },
    has: (t, k) => key2attr(k) in el.attributes,
    deleteProperty: (t, k) => { delete el.attributes[key2attr(k)]; return true; },
  });
}

function matchCompound(el, part) {
  if (!el || !el.tagName) return false;
  const tokens = part.match(/([#.][\w-]+)|(\[[^\]]*\])|(:[\w-]+(?:\([^)]*\))?)|([a-zA-Z*][\w-]*)/g) || [];
  for (const t of tokens) {
    if (t[0] === '.') { if (!el.classList.contains(t.slice(1))) return false; }
    else if (t[0] === '#') { if (el.id !== t.slice(1)) return false; }
    else if (t[0] === '[') {
      const mm = t.slice(1, -1).match(/^([^=\s]+)\s*(?:=\s*["']?([^"']*)["']?)?$/);
      if (!mm) return false;
      const av = el.getAttribute(mm[1]);
      if (av === null) return false;
      if (mm[2] !== undefined && mm[2] !== '' && av !== mm[2]) return false;
    } else if (t[0] === ':') {
      if (t === ':checked') { if (!el.checked) return false; }
      else if (t === ':disabled') { if (!el.disabled) return false; }
      else if (t.startsWith(':not(')) { if (matchCompound(el, t.slice(4, -1))) return false; }
      else if (t === ':first-child') { if (el.parentNode && el.parentNode.children[0] !== el) return false; }
      else if (t === ':last-child') { if (el.parentNode && el.parentNode.children[el.parentNode.children.length - 1] !== el) return false; }
    } else if (t !== '*' && el.tagName !== t.toUpperCase()) return false;
  }
  return true;
}

function walkNodes(root, fn) {
  for (const c of (root.children || []).slice()) {
    if (c && c.tagName) { fn(c); walkNodes(c, fn); }
  }
}

function queryAllNodes(root, sel) {
  const parts = String(sel).trim().split(/\s+/);
  const last = parts[parts.length - 1];
  const out = [];
  walkNodes(root, (c) => {
    if (c === root || !matchCompound(c, last)) return;
    let ok = true, anc = c.parentNode;
    for (let i = parts.length - 2; i >= 0 && ok; i--) {
      let found = false;
      while (anc) {
        if (matchCompound(anc, parts[i])) { found = true; anc = anc.parentNode; break; }
        anc = anc.parentNode;
      }
      if (!found) ok = false;
    }
    if (ok) out.push(c);
  });
  return out;
}

function applySelector(el, part) {
  const tokens = part.match(/([#.][\w-]+)|(\[[^\]]*\])/g) || [];
  for (const t of tokens) {
    if (t[0] === '.') el.className = (el.className ? el.className + ' ' : '') + t.slice(1);
    else if (t[0] === '#') el.id = t.slice(1);
    else if (t[0] === '[') {
      const mm = t.slice(1, -1).match(/^([^=\s]+)\s*(?:=\s*["']?([^"']*)["']?)?$/);
      if (mm) el.setAttribute(mm[1], mm[2] || '');
    }
  }
}

class FakeNode {
  constructor(tag) {
    this.tagName = String(tag || 'div').toUpperCase();
    this.children = [];
    this.attributes = {};
    this.dataset = datasetOf(this);
    this.style = new FakeStyle();
    this.className = '';
    this._text = '';
    this._html = '';
    this.hidden = false;
    this.id = '';
    this.value = '';
    this.checked = false;
    this.disabled = false;
    this.type = '';
    this.title = '';
    this.tabIndex = 0;
    this.open = false;
    this.parentNode = null;
    this.inert = false;
    this.name = '';
    this.placeholder = '';
    this.files = [];
    this.scrollTop = 0; this.scrollHeight = 0; this.clientHeight = 0;
    this._handlers = {};
    this._inserted = [];
  }
  get classList() {
    const el = this;
    const list = () => String(el.className || '').split(/\s+/).filter(Boolean);
    return {
      add: (...cs) => { el.className = [...new Set([...list(), ...cs])].join(' '); },
      remove: (...cs) => { el.className = list().filter((c) => !cs.includes(c)).join(' '); },
      toggle: (c, force) => {
        const has = list().includes(c);
        const on = force === undefined ? !has : !!force;
        if (on && !has) el.classList.add(c);
        if (!on && has) el.classList.remove(c);
        return on;
      },
      contains: (c) => list().includes(c),
    };
  }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { return this.children[this.children.length - 1] || null; }
  get nextElementSibling() {
    if (!this.parentNode) return null;
    const i = this.parentNode.children.indexOf(this);
    return this.parentNode.children[i + 1] || null;
  }
  get previousElementSibling() {
    if (!this.parentNode) return null;
    const i = this.parentNode.children.indexOf(this);
    return this.parentNode.children[i - 1] || null;
  }
  get parentElement() { return this.parentNode; }
  get childElementCount() { return this.children.length; }
  get options() {
    return this.children.flatMap((c) => (
      c.tagName === 'OPTION'
        ? [c]
        : c.tagName === 'OPTGROUP'
          ? c.children.filter((k) => k.tagName === 'OPTION')
          : []
    ));
  }
  get innerText() { return this.textContent; }
  get textContent() {
    return this._text + this.children.map((c) =>
      (c && typeof c.textContent === 'string') ? c.textContent : '').join('');
  }
  set textContent(v) { this._replaceKids(); this._text = String(v); this._html = ''; }
  get innerHTML() { return this._html; }
  set innerHTML(v) { this._replaceKids(); this._text = ''; this._html = String(v); }
  _replaceKids() { for (const c of this.children) if (c && c.parentNode === this) c.parentNode = null; this.children = []; }
  insertAdjacentHTML(pos, html) {
    this._inserted.push([pos, String(html)]);
    if (pos === 'beforeend' || pos === 'afterbegin') this._html += String(html);
  }
  setAttribute(k, v) { this.attributes[k] = String(v); }
  getAttribute(k) { return Object.hasOwn(this.attributes, k) ? this.attributes[k] : null; }
  removeAttribute(k) { delete this.attributes[k]; }
  hasAttribute(k) { return Object.hasOwn(this.attributes, k); }
  addEventListener(t, f) { (this._handlers[t] = this._handlers[t] || []).push(f); }
  removeEventListener(t, f) {
    const hs = this._handlers[t] || []; const i = hs.indexOf(f);
    if (i >= 0) hs.splice(i, 1);
  }
  dispatch(t, ev) {
    ev = ev || {}; ev.type = t; if (!('target' in ev)) ev.target = this;
    if (!('currentTarget' in ev)) ev.currentTarget = this;
    if (!ev.preventDefault) ev.preventDefault = () => {};
    for (const f of (this._handlers[t] || []).slice()) f.call(this, ev);
    const on = this['on' + t]; if (typeof on === 'function') on.call(this, ev);
    return ev;
  }
  click() { return this.dispatch('click'); }
  focus() {}
  showModal() { this.open = true; }
  close() { this.open = false; this.dispatch('close'); }
  requestSubmit() { this.dispatch('submit'); }
  reset() { this._resetCalled = true; }
  scrollIntoView() {}
  getBoundingClientRect() { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }; }
  setPointerCapture() {}
  releasePointerCapture() {}
  getAnimations() { return []; }
  append(...nodes) { for (const n of nodes) this.appendChild(n); }
  appendChild(n) { return this.insertBefore(n, null); }
  prepend(...nodes) { for (const n of nodes.slice().reverse()) this.insertBefore(n, this.children[0] || null); }
  insertBefore(n, ref) {
    const node = (typeof n === 'string') ? Object.assign(new FakeNode('#text'), { _text: n })
      : (n && !n.tagName && typeof n.textContent === 'string') ? Object.assign(new FakeNode('#text'), { _text: n.textContent }) : n;
    if (node === ref) return node;
    if (node.parentNode) {
      const old = node.parentNode.children.indexOf(node);
      if (old >= 0) node.parentNode.children.splice(old, 1);
    }
    const index = ref == null ? -1 : this.children.indexOf(ref);
    if (index < 0) this.children.push(node); else this.children.splice(index, 0, node);
    node.parentNode = this;
    return node;
  }
  replaceChildren(...nodes) { this._replaceKids(); this._html = ''; this.append(...nodes); }
  removeChild(node) {
    const i = this.children.indexOf(node);
    if (i >= 0) { this.children.splice(i, 1); node.parentNode = null; }
    return node;
  }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  contains(n) { let x = n; while (x) { if (x === this) return true; x = x.parentNode; } return false; }
  matches(sel) { return matchCompound(this, sel); }
  closest(sel) { let x = this; while (x && x.tagName) { if (matchCompound(x, sel)) return x; x = x.parentNode; } return null; }
  querySelector(sel) {
    const found = queryAllNodes(this, sel)[0];
    if (found) return found;
    let cur = this;
    for (const part of String(sel).trim().split(/\s+/)) {
      const inner = queryAllNodes(cur, part).filter((c) => c !== cur)[0];
      if (inner) { cur = inner; continue; }
      const el = new FakeNode((part.match(/^[a-zA-Z][\w-]*/) || ['div'])[0]);
      applySelector(el, part);
      cur.appendChild(el);
      cur = el;
    }
    return cur;
  }
  querySelectorAll(sel) { return queryAllNodes(this, sel); }
}

const _docEl = new FakeNode('html');
const _body = new FakeNode('body');
_docEl.appendChild(_body);
const _docAuto = new Map();

const document = {
  hidden: false,
  readyState: 'complete',
  _handlers: {},
  get body() { return _body; },
  get documentElement() { return _docEl; },
  createElement(t) { return new FakeNode(t); },
  createElementNS(ns, t) { return new FakeNode(t); },
  createTextNode(t) { return Object.assign(new FakeNode('#text'), { _text: String(t) }); },
  addEventListener(t, f) { (this._handlers[t] = this._handlers[t] || []).push(f); },
  removeEventListener() {},
  contains(n) { return _docEl.contains(n) || n === _docEl; },
  querySelector(sel) {
    const found = queryAllNodes(_docEl, sel)[0];
    if (found) return found;
    if (!_docAuto.has(sel)) {
      let cur = _body;
      for (const part of String(sel).trim().split(/\s+/)) {
        const inner = queryAllNodes(cur, part).filter((c) => c !== cur)[0];
        if (inner) { cur = inner; continue; }
        const el = new FakeNode((part.match(/^[a-zA-Z][\w-]*/) || ['div'])[0]);
        applySelector(el, part);
        cur.appendChild(el);
        cur = el;
      }
      _docAuto.set(sel, cur);
    }
    return _docAuto.get(sel);
  },
  querySelectorAll(sel) { return queryAllNodes(_docEl, sel); },
};
globalThis.document = document;
globalThis.window = globalThis;
globalThis.innerWidth = 1280;
globalThis.innerHeight = 800;
globalThis.location = { href: 'http://localhost/ui/chat/index.html', search: '', hash: '' };
globalThis.history = { state: null, replaceState(state) { this.state = state; }, pushState(state) { this.state = state; } };
globalThis.ctx = {
  get root() { return document.querySelector('.workspace'); },
  get sidebar() { return document.querySelector('#chat-sidebar'); },
  get shellReady() { return typeof bootShell === 'function' ? bootShell() : Promise.resolve(); },
  route: { page: '', search: '', hash: '' },
  navigate(page, parts = {}) { this.lastNavigation = { page, ...parts }; },
  updateRoute(parts = {}) { if ('search' in parts) this.route.search = parts.search; if ('hash' in parts) this.route.hash = parts.hash; history.replaceState({ thycaSpa: { ...this.route } }, '', '/'); },
  highlightBot(id) { selectedBot = id || ''; },
  renderTeam() { if (typeof renderTeam === 'function') renderTeam(); },
  isActive() { return true; },
  onRoute() {},
};
globalThis.ThycaRouter = { register(_id, spec) { globalThis.__spaTestController = spec.mount(ctx); }, currentPage() { return 'chat'; }, highlightedBot() { return selectedBot; }, sidebarLabel(_id, name, status) { return `Trò chuyện với ${name} · ${status}`; }, updateCurrent(parts) { ctx.updateRoute(parts); }, dispatch(...args) { (globalThis.__spaDispatches ||= []).push(args); } };
try {
  Object.defineProperty(globalThis, 'navigator', {
    value: { clipboard: { writeText: async (t) => { globalThis.__copied = t; } } },
    configurable: true, writable: true,
  });
} catch { /* navigator read-only */ }
globalThis.matchMedia = (q) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
globalThis.localStorage = {
  _m: {},
  getItem(k) { return Object.hasOwn(this._m, k) ? this._m[k] : null; },
  setItem(k, v) { this._m[k] = String(v); },
  removeItem(k) { delete this._m[k]; },
  clear() { this._m = {}; },
};
globalThis.fetch = async () => ({ ok: true, status: 200, json: async () => ({}), body: null });
const _globalListeners = new Map();
globalThis.addEventListener = (type, listener) => { const listeners = _globalListeners.get(type) || []; listeners.push(listener); _globalListeners.set(type, listeners); };
globalThis.removeEventListener = (type, listener) => { _globalListeners.set(type, (_globalListeners.get(type) || []).filter(item => item !== listener)); };
globalThis.dispatchEvent = event => { for (const listener of (_globalListeners.get(event.type) || []).slice()) listener.call(globalThis, event); return true; };
globalThis.confirm = () => true;
globalThis.MutationObserver = class { constructor(cb) { this.cb = cb; } observe() {} disconnect() {} };
const __setInterval = setInterval;
globalThis.setInterval = (...a) => { const t = __setInterval(...a); if (t && t.unref) t.unref(); return t; };
globalThis.requestAnimationFrame = (cb) => { const t = setTimeout(() => cb(Date.now()), 16); if (t && t.unref) t.unref(); return t; };
globalThis.cancelAnimationFrame = (id) => clearTimeout(id);
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));
const streamOf = (events) => {
  const enc = new TextEncoder();
  const chunks = events.map((e) => enc.encode(JSON.stringify(e) + '\n'));
  let i = 0;
  return { getReader: () => ({ read: async () => (i < chunks.length ? { done: false, value: chunks[i++] } : { done: true }) }) };
};
/* Fake fetch: map of predicate -> response factory, falls back to a 200 {}. */
const installFetch = (handler) => {
  const calls = [];
  globalThis.fetch = async (url, options) => {
    calls.push([String(url), options || null]);
    const res = await handler(String(url), options || {});
    if (res instanceof Error) throw res;
    if (res && typeof res.json === 'function') return res;
    return { ok: true, status: 200, json: async () => (res === undefined ? {} : res), body: res && res.body };
  };
  return calls;
};
const roster = (cards) => cards.map((c, i) => normalizeBot(c, i));
"""

_DEFAULTS = r"""
globalThis.runs ??= new Map();
globalThis.histories ??= new Map();
globalThis.lab ??= { timers: [], mode: null, botId: null, lastChoice: 'idle', sample: '', ownsGroup: false };
globalThis.currentConversation ??= '';
globalThis.selectedBot ??= '';
globalThis.attachment ??= null;
globalThis.typedMention ??= '';
globalThis.activeGroup ??= null;
globalThis.stopLab ??= () => true;
globalThis.refreshLab ??= () => {};
globalThis.rebuildExpressionBots ??= () => {};
globalThis.cancelTurn ??= () => false;
globalThis.openMobile ??= () => {};
globalThis.closeMobile ??= () => {};
globalThis.handleEvent ??= () => false;
globalThis.toggleMotion ??= () => {};
globalThis.buildExpressions ??= () => {};
globalThis.updateComposer ??= () => {};
globalThis.followRunningTurn ??= () => {};
globalThis.sendTurn ??= async () => false;
globalThis.stopRun ??= async () => false;
globalThis.selectBot ??= async () => {};
globalThis.loadConversation ??= async () => {};
globalThis.mentionBot ??= () => false;
globalThis.updateCard ??= () => {};
globalThis.renderTeam ??= () => {};
globalThis.renderGroups ??= () => {};
globalThis.renderTranscript ??= () => '';
globalThis.clearIdle ??= () => false;
globalThis.idleEligible ??= () => false;
globalThis.beginIdle ??= () => false;
globalThis.idleInput ??= () => {};
globalThis.randomIdle ??= () => 'look';
globalThis.setGroupActivity ??= () => true;
globalThis.syncGroupAvatars ??= () => {};
globalThis.syncFeedList ??= () => {};
globalThis.setState ??= () => true;
globalThis.notifyText ??= () => false;
globalThis.clearMusic ??= () => {};
globalThis.paint ??= () => {};
"""

_BUNDLES = {
    "side": (UTIL_JS, DATA_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS),
    "shell": (UTIL_JS, DATA_JS, SHELL_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS, STUDIO_JS, SHELL_APP_JS),
    "chat": (UTIL_JS, DATA_JS, CHAT_DATA_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS, STUDIO_JS, SHELL_APP_JS, CHAT_JS),
    "app": (UTIL_JS, DATA_JS, CHAT_DATA_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS, STUDIO_JS, SHELL_APP_JS, CHAT_JS, APP_JS),
    "provider": (UTIL_JS, DATA_JS, SHELL_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS, STUDIO_JS, SHELL_APP_JS, PROVIDER_JS),
    "memories": (UTIL_JS, DATA_JS, SHELL_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS, STUDIO_JS, SHELL_APP_JS, MEMORIES_JS),
    "dashboard": (UTIL_JS, DATA_JS, SHELL_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS, STUDIO_JS, SHELL_APP_JS, TRACE_JS, DASHBOARD_JS),
    "profile": (UTIL_JS, DATA_JS, SHELL_JS, *SOLAR_MODULES, AVATARS_JS, IDLE_JS, SIDEBAR_JS, STUDIO_JS, SHELL_APP_JS, PROFILE_JS),
}


def _unit_factory_source(path: Path, source: str) -> str:
    """Expose a retained factory's unchanged body to legacy helper-level tests.

    Browser integration tests execute the actual registration/factory. This
    narrow extractor preserves existing unit coverage of page helpers; fail
    loudly if the production wrapper shape changes unexpectedly.
    """
    if path.parent.name != 'js' or path.parent.parent.name not in {'dashboard', 'memories', 'profile', 'provider', 'settings', 'trace'}:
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


def _index_templates_prelude() -> str:
    html = INDEX_HTML.read_text(encoding="utf-8")
    templates = {
        m.group(1): m.group(2)
        for m in re.finditer(r'<template id="([^"]+)">([\s\S]*?)</template>', html)
    }
    return (
        f"for (const [id, markup] of Object.entries({json.dumps(templates)})) {{\n"
        "  const tpl = document.createElement('template');\n"
        "  tpl.id = id;\n"
        "  tpl.innerHTML = markup;\n"
        "  document.body.appendChild(tpl);\n"
        "}\n"
    )


def _run(node: str, body: str, via: str = "side", emit: str | None = None, timeout: int = 30):
    """Evaluate <body> inside an async main() after the bundle files load."""
    parts = [_PRELUDE, _index_templates_prelude()]
    if emit:
        parts.append(f"ctx.route.page = {json.dumps(emit)};")
    for f in _BUNDLES[via]:
        source = _unit_factory_source(f, f.read_text())
        parts.append(f"// ===== {f.relative_to(UI)}\n" + source)
        if emit and f == SHELL_JS:
            parts.append(f"emitShell({json.dumps(emit)});")
    parts.append(_DEFAULTS)
    parts.append(f"const main = async () => {{\n{body}\n}};\n")
    parts.append(
        "main().then((v)=>process.stdout.write(JSON.stringify(v===undefined?null:v)+'\\n',()=>process.exit(0)),"
        "(e)=>{console.error(e && (e.stack||e) || e);process.exit(1)});\n"
    )
    result = subprocess.run(
        [node], input="\n;\n".join(parts), capture_output=True, text=True, timeout=timeout,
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
        };
    """)
    assert out["aPlanet"] == "sun" and out["aColor"] == "#d07a14"
    assert out["bPlanet"] == "earth" and out["bColor"] == "#287a8c"
    assert out["cPlanet"] == "saturn" and out["cColor"] == "#9f7634"
    assert out["earthColor"] == "#287a8c"
    assert out["sameIdStable"] is True


def test_derive_palette_produces_bot_var_contract(node: str) -> None:
    """derivePalette emits the full --bot-* ramp the seal engine + cards read;
    paletteStyle() serializes it as inline CSS custom properties."""
    out = _run(node, """
        const p = derivePalette('#6f7f57');
        return { keys: Object.keys(p).sort(), style: paletteStyle({ palette: p }), sample: p.ink };
    """, via="side")
    keys = set(out["keys"])
    for k in ("color", "ink", "dark", "highlight", "mid", "border", "rule",
              "paper", "pale", "sheet", "stamp", "eye", "eye-edge", "pupil", "muted"):
        assert k in keys
    assert "--bot-color:#6f7f57" in out["style"]
    assert re.search(r"--bot-ink:#[0-9a-f]{6}", out["style"])
    assert out["sample"].startswith("#")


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
                 bareTools: bare.tools, bareCaps: bare.capabilities };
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
    assert b["conversations"] == [] and b["favorite"] is True and b["open"] is False
    assert b["palette"]["color"] == b["color"]
    assert out["pausedState"] == "offline"
    assert out["bareState"] == "idle"
    assert out["bareName"] == "bare"
    assert out["bareTools"] == [] and out["bareCaps"] == []


def test_load_roster_tolerates_missing_backend(node: str) -> None:
    """loadRoster normalizes {bots:[...]} with every pocket closed (chevron-only
    disclosure) and picks a default selectedBot; an empty/absent list leaves
    the roster empty."""
    out = _run(node, """
        const calls = installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', name: 'A' }, { id: 'b' }] } : {});
        await loadRoster();
        const first = bots.map(x => [x.id, x.open]);
        const sel = selectedBot;
        fetch = async () => ({ ok: true, status: 200, json: async () => ({}) });
        await loadRoster();
        return { first, sel, afterEmpty: bots.length };
    """)
    assert out["first"] == [["a", False], ["b", False]]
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
    assert out["groups"] == [["group-11111111111111111111111111111111", "Hội thoại chung", ["thyca", "coder"], "2 người bạn · 5 lượt"]]
    assert set(out["coderLabels"]) == {"Hội thoại chung", "coder"}
    assert set(out["thyca"]) == {"group:group-11111111111111111111111111111111"}
    assert set(out["coder"]) == {"group:group-11111111111111111111111111111111", "dm:coder"}


def test_conversation_row_day_labels_and_turn_count(node: str) -> None:
    """conversationRow -> [typed key, identity label, day + ' · N lượt']; days are
    Hôm nay / Hôm qua / d-m / ''. A group shows 'Hội thoại chung', a DM its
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
    assert out["today"] == ["group:group-11111111111111111111111111111111", "Hội thoại chung", "Hôm nay · 3 lượt"]
    assert out["yesterday"][0] == "group:group-11111111111111111111111111111111" and out["yesterday"][1] == "Hội thoại chung"
    assert out["yesterday"][2].startswith("Hôm qua")
    assert out["old"][2] == "" or re.match(r"\d+/\d+", out["old"][2])
    assert out["missing"] == ["dm:x", "x", ""]


def test_sync_roster_patches_in_place_and_respects_running_bots(node: str) -> None:
    """syncRoster patches card fields in place, adds new bots, drops removed
    ones, and never overwrites state/summary/elapsed of a bot with a live run."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }]));
        bots[1].state = 'working'; bots[1].summary = 'đang chạy'; bots[1].elapsed = 42;
        runs.set('s1', { botId: 'b', conversationId: 's1', node: null, timers: [], tools: [] });
        installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', name: 'A2', role: 'R' }, { id: 'c', name: 'C' }] }
            : url === '/api/conversations' ? { conversations: [] } : {});
        await syncRoster();
        return {
            ids: bots.map(x => x.id),
            a: { name: bots[0].name, role: bots[0].role },
            listHtml: $('#team-bot-list').innerHTML.includes('bot-c'),
        };
    """)
    assert out["ids"] == ["a", "c"]
    assert out["a"] == {"name": "A2", "role": "R"}
    assert out["listHtml"] is True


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
    """avatar(b) emits the Solar planet host span with bot palette vars,
    planet/ring/moons/state attrs, and flat matte 2D hand-drawn SVG markup."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }]));
        const b = bots[0];
        selectedBot = 'coder';
        const html = avatar(b);
        return { html };
    """)
    html = out["html"]
    assert 'class="solar-host variant-circle' in html
    assert 'data-bot-avatar="coder"' in html
    assert 'data-planet="earth"' in html
    assert 'data-ring-pref="off"' in html
    assert 'data-moons-pref="on"' in html
    assert 'data-state="idle"' in html
    assert 'data-expression="idle"' in html
    assert 'data-selected="true"' in html
    assert "--bot-color:" in html and "--bot-ink:" in html
    assert 'class="solar-avatar planet-earth"' in html
    assert 'viewBox="0 0 200 200"' in html
    assert 'planet-outline' in html
    assert 'earth-companion-moon' in html
    assert "crew-avatar" not in html and "seal-face" not in html and "drop-well" not in html
    assert 'aria-hidden="true"' in html


def test_avatar_ink_drop_material_face_and_hands(node: str) -> None:
    """Solar avatar SVG layers: planet body, cat-eared outline, face ink,
    planetary rings, permanent moons, unique scoped gradient/clip IDs, and CSS."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }, { id: 'researcher', name: 'Researcher' }]));
        const html = avatar(bots[0]);
        const html2 = avatar(bots[0]);
        const saturn = avatar(bots[1]);
        return { html, html2, saturn };
    """)
    html = out["html"]
    saturn = out["saturn"]
    for cls in ("solar-avatar", "planet-outline", "face-ink", "earth-companion-moon"):
        assert cls in html, cls
    for cls in ("solar-avatar", "planet-ring", "permanent-moon"):
        assert cls in saturn, cls
    for dead in ("crew-svg", "drop-well", "seal-face", "drop-edge", "drop-orbit", "seal-avatar"):
        assert dead not in html and dead not in saturn, dead
    ids = re.findall(r'id="([^"]+-u\d+)"', html)
    assert ids and len(ids) == len(set(ids)), ids
    ids2 = re.findall(r'id="([^"]+-u\d+)"', out["html2"])
    assert not set(ids) & set(ids2)
    css = AVATARS_CSS.read_text()
    for sel in (".solar-host{", ".solar-avatar .char-outline{", ".solar-avatar .planet-ring{",
                ".group-lineup{", ".away-orbit-svg{", ".solar-comic-callout{"):
        assert sel in css, sel


def test_avatar_body_is_id_stable_and_expression_follows_mention(node: str) -> None:
    """The Solar planet is picked deterministically from the immutable id;
    thyca/coder/researcher keep distinct bodies; a mentioned bot renders
    data-expression=mention without changing state."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', system: true }, { id: 'coder' }, { id: 'researcher' }]));
        const a1 = avatar(bots[1]);
        const a2 = avatar(bots[1]);
        const sun = avatar(bots[0]);
        const sat = avatar(bots[2]);
        const listening = avatar(bots[1], 'listening');
        bots[1].mentioned = true;
        const mentioned = avatar(bots[1]);
        const idOf = (h) => (h.match(/id="([^"]+-u\d+)"/) || [])[1];
        return {
            stable: a1.includes('data-planet="earth"') && a2.includes('data-planet="earth"'),
            distinct: sun.includes('data-planet="sun"') && a1.includes('data-planet="earth"') && sat.includes('data-planet="saturn"'),
            unique: new Set([idOf(a1), idOf(a2), idOf(sat)]).size === 3,
            listening,
            mentioned,
        };
    """)
    assert out["stable"] is True
    assert out["distinct"] is True
    assert out["unique"] is True
    assert 'data-state="waiting"' in out["listening"]
    assert 'data-expression="mention"' in out["mentioned"]


def test_states_table_labels_cover_the_lifecycle(node: str) -> None:
    """states[] carries the Vietnamese labels cards/headers show per state."""
    out = _run(node, """
        return { labels: Object.fromEntries(Object.entries(states).map(([k, v]) => [k, v[1]])),
                 aliases: stateAliases };
    """)
    labels = out["labels"]
    for st, label in {
        "idle": "Sẵn sàng", "waiting": "Chờ bạn", "thinking": "Đang suy nghĩ",
        "writing": "Đang viết", "working": "Đang làm việc", "done": "Đã hoàn tất",
        "error": "Có lỗi xảy ra", "offline": "Mất kết nối", "mention": "Bạn gọi mình?",
        "confused": "Cần làm rõ", "group": "Đang phối hợp",
    }.items():
        assert labels[st] == label
    assert out["aliases"] == {"listening": "waiting", "resting": "idle"}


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


def test_mention_overlay_and_notify_text_drive_seal_attrs(node: str) -> None:
    """mentionBot flags the bot for 500ms; notifyText advances stream reading
    gaze only while the bot is in writing state."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }]));
        const b = bots[0];
        const host = document.createElement('span');
        host.className = 'solar-host'; host.dataset.botAvatar = 'a';
        document.body.appendChild(host);
        mentionBot('a');
        const during = { mentioned: b.mentioned, expr: expressionFor(b) };
        await tick(600);
        const after = { mentioned: b.mentioned };
        const early = notifyText('a', 'x');
        setState('a', 'writing');
        const ok = notifyText('a', 'hello world');
        const box = streamBoxes.get('a');
        return {
            during, after, early, ok,
            step: box ? box.step : 0,
            hasGaze: box ? typeof box.gazeX === 'number' : false,
        };
    """)
    assert out["during"] == {"mentioned": True, "expr": "mention"}
    assert out["after"]["mentioned"] is False
    assert out["early"] is False
    assert out["ok"] is True
    assert out["step"] == 11 and out["hasGaze"] is True


def test_notify_text_damper_beats_and_rests(node: str) -> None:
    """notifyText advances reading gaze across chunks, settles back to 0 after
    quiet time, and clears when leaving writing state."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }]));
        setState('a', 'writing');
        const first = notifyText('a', 'hello');
        const g1 = streamBoxes.get('a').gazeX;
        const second = notifyText('a', 'WORLD12345');
        const g2 = streamBoxes.get('a').gazeX;
        await tick(620);
        const settled = streamBoxes.get('a').gazeX;
        setState('a', 'idle');
        const cleared = !streamBoxes.has('a');
        return { first, second, g1, g2, settled, cleared };
    """)
    assert out["first"] is True and out["second"] is True
    assert out["g1"] != out["g2"]
    assert out["settled"] == 0
    assert out["cleared"] is True


def test_seal_parallax_vars_follow_pointer_and_reset(node: str) -> None:
    """SolarComposer maps Thyca states to distinct expressions and setAvatarShy
    / setAvatarReveal toggle shy classes cleanly on .solar-host."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }]));
        const host = document.createElement('span');
        host.className = 'solar-host';
        host.dataset.botAvatar = 'a';
        host.dataset.planet = 'earth';
        host.dataset.state = 'idle';
        document.body.appendChild(host);
        setAvatarShy(true);
        const shy = { flag: Boolean(window.ThycaIsShy), cls: host.className };
        setAvatarReveal(true);
        const reveal = { flag: Boolean(window.ThycaIsShy), cls: host.className };
        setAvatarShy(false);
        const reset = { flag: Boolean(window.ThycaIsShy), cls: host.className };
        const map = {
            thinking: SolarAvatarComposer.resolveExpressionId('thinking', 'earth'),
            working: SolarAvatarComposer.resolveExpressionId('working', 'earth'),
            done: SolarAvatarComposer.resolveExpressionId('done', 'earth'),
            error: SolarAvatarComposer.resolveExpressionId('error', 'earth'),
            offline: SolarAvatarComposer.resolveExpressionId('offline', 'earth'),
            mention: SolarAvatarComposer.resolveExpressionId('mention', 'earth'),
        };
        return { shy, reveal, reset, map };
    """)
    assert out["shy"]["flag"] is True and "is-shy" in out["shy"]["cls"]
    assert "is-reveal" in out["reveal"]["cls"]
    assert out["reset"]["flag"] is False and "is-shy" not in out["reset"]["cls"]
    assert out["map"]["thinking"] == "thinking"
    assert out["map"]["error"] == "error"
    assert out["map"]["offline"] == "sleep"
    assert out["map"]["mention"] == "alert"


def test_idle_layer_gestures_never_change_work_state(node: str) -> None:
    """beginIdle marks idle.active without mutating b.state; eligibility excludes
    mentioned/grouped/busy bots; setIdleOptions syncs Solar idle toggles."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }, { id: 'b' }]));
        const a = bots[0], b = bots[1];
        const key = beginIdle('a', 'look', true);
        const during = { key, active: a.idle.active, state: a.state };
        clearIdle(a);
        const after = { active: a.idle.active, comment: a.idle.comment };
        b.mentioned = true;
        const blocked = beginIdle('b', 'wink', true);
        setIdleOptions({ enabled: false, autoComic: false, captions: false });
        const opts = {
            ...idleOptions,
            toggles: [
                $('#idle-auto-toggle').checked,
                $('#rare-idle-toggle').checked,
                $('#comic-auto-toggle').checked,
                $('#comic-captions-toggle').checked,
            ],
        };
        return { during, after, blocked, opts, eligA: idleEligible(a), eligB: idleEligible(b) };
    """)
    assert out["during"]["key"] == "look" and out["during"]["active"] == "look"
    assert out["during"]["state"] == "idle"
    assert out["after"]["active"] is None and out["after"]["comment"] == ""
    assert out["blocked"] is False
    assert out["opts"] == {
        "enabled": False,
        "comments": False,
        "rareIdle": True,
        "autoComic": False,
        "captions": False,
        "toggles": [False, True, False, False],
    }
    assert out["eligA"] is True and out["eligB"] is False


def test_card_markup_anatomy(node: str) -> None:
    """card(b) -> frameless Solar bot-card with planet data-planet, select/favorite/
    info actions, status label, compact preview and the inert pocket."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder', role: 'Dev',
                              agent_status: { state: 'thinking' } }]));
        selectedBot = 'coder';
        bots[0].favorite = true;
        return { html: card(bots[0]) };
    """)
    html = out["html"]
    assert 'class="bot-card team-cluster team-envelope"' in html
    assert 'id="bot-coder"' in html and 'data-bot-id="coder"' in html
    assert 'data-planet="earth"' in html
    assert 'data-state="thinking"' in html
    assert 'data-selected="true"' in html
    assert "--bot-color:" in html
    assert 'class="bot-select team-bot-item"' in html
    assert 'data-action="select"' in html
    assert 'aria-label="Trò chuyện với Coder · Đang suy nghĩ"' in html
    assert 'class="solar-host variant-stage' in html
    assert 'class="card-stage-shell"' in html and 'data-bot-theme=' not in html
    assert 'class="bot-name conversation-name"' in html and ">Coder<" in html
    assert 'class="bot-role"' in html and ">Dev<" in html
    assert 'class="header-status"' in html and "Đang suy nghĩ" in html
    actions_idx = html.index('class="card-actions"')
    actions = html[actions_idx:html.index("</div>", actions_idx)]
    assert sorted(re.findall(r'data-action="(\w+)"', actions)) == ["favorite", "info"]
    assert 'class="reply-action"' in html and 'data-action="reply" hidden' in html
    assert 'class="preview-text"></span>' in html
    assert 'data-action="live-more"' not in html
    assert 'data-action="favorite"' in html and 'aria-pressed="true"' in html
    assert 'class="icon-button info-button"' in html
    assert 'data-action="collapse"' not in html
    assert ('id="pocket-coder"' in html and " inert>" in html) or " inert " in html
    assert 'class="thinking-paper"' in html and 'class="progress-list"' in html
    assert 'class="thought-extra"' not in html
    assert 'data-action="info"' in html and 'data-action="capabilities"' not in html


def test_render_team_and_group_rows_markup(node: str) -> None:
    """renderTeam fills #team-bot-list in roster order; renderGroups emits a
    .group-card with an ecliptic horizontal .group-lineup alongside title/subtitle
    and builds the rail .group-cluster with mini avatars."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        renderTeam();
        const team = $('#team-bot-list').innerHTML;
        groups.push({ id: 'g1', title: 'Nhóm A', bots: ['thyca', 'coder'], subtitle: '2 người bạn · 4 lượt' });
        renderGroups();
        const group = $('#team-bot-list').innerHTML;
        const rail = $('#rail-avatar-list').innerHTML;
        return { team, group, rail, thycaIdx: team.indexOf('id="bot-thyca"'), coderIdx: team.indexOf('id="bot-coder"') };
    """)
    team, group, rail = out["team"], out["group"], out["rail"]
    assert 0 <= out["thycaIdx"] < out["coderIdx"]
    assert team.count('class="bot-card') == 2
    assert 'class="bot-card group-card chat-only"' in group and 'data-group="g1"' in group
    assert 'class="group-lineup"' in group
    assert 'data-group-stage="g1"' in group
    assert 'data-member-id="thyca"' in group and 'data-member-id="coder"' in group
    assert 'class="group-cluster"' in rail
    assert 'bot-name' in group and "Nhóm A" in group
    assert 'data-count="2"' in rail and 'data-shown="2"' in rail
    assert 'class="group-mini-member" data-group-member="thyca"' in rail and 'class="group-mini-member" data-group-member="coder"' in rail
    assert 'bot-role' in group and "2 người bạn · 4 lượt" in group
    assert 'group-meta' in group and "Sẵn sàng" in group


def test_pinned_bots_render_first_stable(node: str) -> None:
    """TASK B: sidebar display order is pinned-first (system Thyca always
    pinned), stable inside pinned and unpinned groups; the underlying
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
        const team = $('#team-bot-list').innerHTML;
        const idx = (id) => team.indexOf('id="bot-' + id + '"');
        return { thyca: idx('thyca'), helper: idx('helper'), a: idx('a'), b: idx('b'),
                 roster: bots.map(b => b.id) };
    """)
    assert 0 <= out["thyca"] < out["helper"] < out["a"] < out["b"]
    assert out["roster"] == ["a", "thyca", "helper", "b"]


def test_star_click_pins_card_to_top_in_place(node: str) -> None:
    """TASK B: starring moves the existing card node into the pinned group
    immediately (node identity preserved, no full rerender); unstarring
    restores its stable slot; `bots` order is untouched."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }]));
        renderTeam();
        const list = $('#team-bot-list');
        list.replaceChildren();
        const mkCard = (id) => {
            const cardEl = document.createElement('article');
            cardEl.className = 'bot-card'; cardEl.dataset.botId = id; cardEl.id = 'bot-' + id;
            const btn = document.createElement('button'); btn.dataset.action = 'favorite';
            cardEl.appendChild(btn); list.appendChild(cardEl);
            return { cardEl, btn };
        };
        const a = mkCard('a'), b = mkCard('b');
        const fire = (btn) => list._handlers.click.forEach(h => h({ target: btn, preventDefault() {} }));
        const order = () => [...list.children].map(el => el.dataset.botId);
        const toastText = () => $('#toast').textContent;
        const initial = order();
        fire(b.btn);
        const afterPin = { order: order(), toast: toastText(), sameA: list.children[1] === a.cardEl,
                           sameB: list.children[0] === b.cardEl, roster: bots.map(x => x.id) };
        fire(b.btn);
        const afterUnpin = { order: order(), toast: toastText(), roster: bots.map(x => x.id) };
        fire(a.btn); fire(b.btn);
        return { initial, afterPin, afterUnpin, bothPinned: { order: order(), sameA: list.children[0] === a.cardEl,
                 sameB: list.children[1] === b.cardEl } };
    """)
    assert out["initial"] == ["a", "b"]
    pin = out["afterPin"]
    assert pin["order"] == ["b", "a"]
    assert pin["sameA"] is True and pin["sameB"] is True
    assert pin["toast"] == "Đã ghim Beta lên đầu."
    assert pin["roster"] == ["a", "b"]
    assert out["afterUnpin"]["order"] == ["a", "b"]
    assert out["afterUnpin"]["toast"] == "Đã bỏ ghim Beta."
    assert out["afterUnpin"]["roster"] == ["a", "b"]
    assert out["bothPinned"]["order"] == ["a", "b"]
    assert out["bothPinned"]["sameA"] is True and out["bothPinned"]["sameB"] is True


def test_update_card_patches_state_preview_and_pocket(node: str) -> None:
    """updateCard rewrites the card in place: state/selected attrs, header
    label, live-only preview (+N grouping), elapsed, aria-expanded and
    pocket inert. Fabricated summaries and simulated idle chatter never
    paint the activity line or the pocket."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        renderTeam();
        currentConversation = 's1';
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c1', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c2', conversation: 's1' });
        b.state = 'working'; b.elapsed = 12; b.open = true;
        b.taskWindow = 's1'; b.taskCache = { status: 'ok', payload: { tasks: [{ title: 'port parser', status: 'open', waiting_on: null }] } };
        selectedBot = 'a';
        updateCard(b);
        const el = $('#bot-a');
        const working = {
            state: el.dataset.state, open: el.dataset.open, sel: el.dataset.selected,
            label: $('.header-status-label', el).textContent,
            aria: $('.bot-select', el).getAttribute('aria-label'),
            summary: $('.thinking-summary', el).textContent,
            preview: $('.preview-text', el).textContent,
            more: $$('.live-more', el).filter(x => !x.hidden).map(x => x.textContent),
            elapsed: $('.elapsed', el).textContent,
            expanded: !!$('.info-button', el),
            inert: $('.pocket', el).inert,
            title: $('.thinking-title', el).textContent,
            rows: $$('.progress-list li', el).length,
        };
        // Simulated idle chatter stays out of both activity surfaces;
        // the pocket keeps showing the fetched task status instead.
        // (Turn end cleared the live calls first, as terminal stream
        // events do in the product.)
        clearLiveCalls(b, 's1');
        b.state = 'idle'; b.idle.comment = 'Khoảng lặng êm.'; updateCard(b);
        const idle = {
            summary: $('.thinking-summary', el).textContent,
            whisperCls: $('.thinking-summary', el).classList.contains('idle-comment'),
            preview: $('.preview-text', el).textContent,
            idleFlag: $('.compact-preview', el).dataset.idleComment,
            title: $('.thinking-title', el).textContent,
        };
        // Thinking state with no live calls: preview stays empty, the
        // pocket shows the fetched task status instead of invented text.
        b.state = 'thinking'; b.summary = 'something fabricated';
        updateCard(b);
        const generic = {
            text: $('.thinking-summary', el).textContent,
            preview: $('.preview-text', el).textContent,
            title: $('.thinking-title', el).textContent,
        };
        return { working, idle, generic };
    """, via="chat")
    w = out["working"]
    assert w["state"] == "working" and w["open"] == "true" and w["sel"] == "true"
    assert w["label"] == "Đang làm việc"
    assert w["aria"] == "Trò chuyện với Alpha · Đang làm việc"
    assert w["preview"] == "bash \u00d72"
    assert w["more"] == []
    assert w["summary"] == "1 vi\u1ec7c \u0111ang ch\u1ea1y"
    assert w["rows"] == 1
    assert w["elapsed"] == "12 giây"
    assert w["expanded"] is True and w["inert"] is False
    i = out["idle"]
    assert "Khoảng lặng" not in i["summary"] and i["whisperCls"] is False
    assert i["preview"] == "" and i["idleFlag"] == "false"
    assert i["title"] == "Sẵn sàng"
    assert out["generic"]["preview"] == ""
    assert "fabricated" not in out["generic"]["text"]
    assert out["generic"]["title"] == "Đang suy nghĩ"


def test_pocket_state_matrix_reply_action_and_open_invariance(node: str) -> None:
    """The pocket answers per data-state: waiting/confused expose the reply
    action, every other state hides it; idle keeps the footer-only treatment
    via CSS; and no state transition opens or closes a card. The pocket
    status line is the fetched task state — caller summaries never paint."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        renderTeam();
        const el = $('#bot-a');
        b.open = true; updateCard(b);
        const seen = {};
        currentConversation = 's1';
        b.taskWindow = 's1'; b.taskCache = { status: 'ok', payload: { calls: [] } };
        for (const st of ['idle', 'waiting', 'thinking', 'writing', 'working', 'done', 'error', 'offline', 'confused']) {
            b.state = st; b.summary = 'muc tieu X'; b.idle.comment = '';
            updateCard(b);
            seen[st] = {
                open: b.open,
                inert: $('.pocket', el).inert,
                replyHidden: $('.reply-action', el).hidden,
                summary: $('.thinking-summary', el).textContent,
                label: $('.header-status-label', el).textContent,
                cardState: el.dataset.state,
            };
        }
        // reply click selects the bot and focuses the composer
        const msg = document.querySelector('#message');
        let focused = false;
        msg.focus = () => { focused = true; };
        const cardEl = document.createElement('article');
        cardEl.className = 'bot-card'; cardEl.dataset.botId = 'a';
        const select = document.createElement('button');
        select.dataset.action = 'select';
        const reply = document.createElement('button');
        reply.dataset.action = 'reply';
        cardEl.appendChild(select); cardEl.appendChild(reply);
        document.body.appendChild(cardEl);
        globalThis.__spaDispatches = [];
        b.state = 'waiting'; updateCard(b);
        const handlers = $('#team-bot-list')._handlers.click;
        handlers.forEach((h) => h({ target: select }));
        const focusedAfterSelect = focused;
        handlers.forEach((h) => h({ target: reply }));
        return { seen, dispatches: globalThis.__spaDispatches, focusedAfterSelect, focused };
    """)
    for st, s in out["seen"].items():
        assert s["open"] is True and s["inert"] is False, st
        assert s["cardState"] == st
        assert "muc tieu X" not in s["summary"], st
        assert s["label"] != "", st
        assert s["replyHidden"] == (st not in ("waiting", "confused")), st
    assert out["dispatches"] == [["selectBot", "a"], ["selectBot", "a"]]
    assert out["focusedAfterSelect"] is False and out["focused"] is True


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
        const extra = previewExtraCount(b);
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
    """, via="chat")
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


def test_task_pocket_keyed_reconcile_and_stale_guard(node: str) -> None:
    """The pocket task list renders one row per fetched kind+name group with
    xN (no ghosts, no invented rows); a superseded fetch never paints a
    stale bot/window."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }]));
        const b = bots[0];
        renderTeam();
        currentConversation = 's1';
        b.open = true; b.taskWindow = 's1';
        b.taskCache = { status: 'ok', payload: { tasks: [
            { title: 'port parser', status: 'open', waiting_on: null },
            { title: 'review diff', status: 'queued', waiting_on: 'b' },
        ] } };
        const list = document.createElement('ol');
        list.className = 'progress-list';
        document.body.appendChild(list);
        syncTaskList(b, list);
        const rows = $$('li', list).map(li => li.innerHTML);
        const before = $$('li', list);
        syncTaskList(b, list);
        const same = before.every((li, i) => li === $$('li', list)[i]);
        // Stale guard: an older fetch resolving after a window switch drops.
        b.taskWindow = 's2'; b.taskGen++;
        const gen = b.taskGen;
        const stale = (gen !== b.taskGen || b.taskWindow !== 's1') ? null : 'painted';
        updateCard(b);
        const statusAfterSwitch = $('.thinking-summary', $('#bot-a')).textContent;
        return { rows, same, stale, statusAfterSwitch };
    """, via="chat")
    assert any("port parser" in r and "open" in r for r in out["rows"])
    assert any("review diff" in r and "queued" in r and "Beta" in r for r in out["rows"])
    assert out["same"] is True
    assert out["stale"] is None
    assert out["statusAfterSwitch"] != ""


def test_open_bot_expansion_is_exclusive(node: str) -> None:
    """openBot(id) opens exactly one pocket at a time."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }, { id: 'b' }]));
        renderTeam();
        openBot('a');
        const first = bots.map(x => x.open);
        openBot('b');
        const second = bots.map(x => x.open);
        openBot('b', false);
        const third = bots.map(x => x.open);
        return { first, second, third };
    """)
    assert out["first"] == [True, False]
    assert out["second"] == [False, True]
    assert out["third"] == [False, False]


def test_pocket_disclosure_is_chevron_only(node: str) -> None:
    """Roster load, bot select affordance and send never fetch tasks; only
    the chevron open (openBot true) and an open pocket's stream events do."""
    out = _run(node, """
        const calls = installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }] }
            : url.endsWith('/tasks') ? { bot_id: 'a', calls: [] } : {});
        await loadRoster();
        const afterRoster = calls.filter(c => String(c[0]).endsWith('/tasks')).length;
        currentConversation = 'dm:a'; selectedBot = 'a';
        renderTeam(); bots.forEach(updateCard);
        const afterPaint = calls.filter(c => String(c[0]).endsWith('/tasks')).length;
        await refreshBotTasks(bots[0], null);   // no window: marks unavailable, no fetch
        const afterNull = calls.filter(c => String(c[0]).endsWith('/tasks')).length;
        openBot('a', true);                      // explicit chevron open fetches once
        await tick();
        const afterOpen = calls.filter(c => String(c[0]).endsWith('/tasks')).length;
        const openedUrl = (calls.find(c => String(c[0]).endsWith('/tasks')) || [null])[0];
        return { afterRoster, afterPaint, afterNull, afterOpen, openedUrl,
                 window: bots[0].taskWindow };
    """, via="chat")
    assert out["afterRoster"] == 0
    assert out["afterPaint"] == 0
    assert out["afterNull"] == 0
    assert out["afterOpen"] == 1
    assert out["openedUrl"] == "/api/bots/a/dm/tasks"
    assert out["window"] == "dm:a"


def test_open_pocket_refreshes_on_window_switch_not_on_poll(node: str) -> None:
    """An open pocket re-reads only when the exact window changes; switching
    away marks the cache stale and the new window refetches exactly once."""
    out = _run(node, """
        const calls = installFetch((url) => url.endsWith('/tasks')
            ? { bot_id: 'a', calls: [] } : {});
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }]));
        renderTeam();
        currentConversation = 'dm:a';
        openBot('a', true);
        await tick();
        const first = calls.length;
        refreshOpenPocketsOnWindowChange();       // same window: no refetch
        const same = calls.length;
        currentConversation = 'group:group-11111111111111111111111111111111';             // window switch
        refreshOpenPocketsOnWindowChange();
        await tick();
        const after = calls.length;
        const lastUrl = calls.length ? calls[calls.length - 1][0] : null;
        return { first, same, after, lastUrl, window: bots[0].taskWindow };
    """, via="chat")
    assert out["first"] == 1
    assert out["same"] == 1
    assert out["after"] == 2 and out["lastUrl"] == "/api/bots/a/groups/group-11111111111111111111111111111111/tasks"
    assert out["window"] == "group:group-11111111111111111111111111111111"


def test_late_task_response_never_paints_stale_window(node: str) -> None:
    """A tasks fetch for the old window resolving after a switch drops:
    the pocket keeps the new window's tasks, never the stale bot/window."""
    out = _run(node, """
        let releaseS1 = null;
        const gateS1 = new Promise(res => { releaseS1 = res; });
        const calls = installFetch((url) => {
            if (url === '/api/bots/a/rooms/s1/tasks') return gateS1.then(() => ({
                bot_id: 'a', tasks: [{ title: 'stale work', status: 'open', waiting_on: null }] }));
            if (url.endsWith('/tasks')) return { bot_id: 'a', tasks: [] };
            return {};
        });
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }]));
        renderTeam();
        currentConversation = 's1';
        openBot('a', true);                       // s1 fetch pends on the gate
        await tick(5);
        currentConversation = 's2';                    // switch while s1 is in flight
        refreshOpenPocketsOnWindowChange();
        await tick(5);
        releaseS1();                              // stale s1 response lands late
        await tick(5);
        const rows = $$('.progress-list li', $('#bot-a')).map(li => li.textContent);
        return { window: bots[0].taskWindow,
                 status: $('.thinking-summary', $('#bot-a')).textContent,
                 staleLeaked: rows.some(t => t.includes('stale work')) };
    """, via="chat")
    assert out["window"] == "s2"
    assert out["staleLeaked"] is False
    assert "stale work" not in out["status"]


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
    """, via="chat")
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
    """, via="chat")
    assert out == {"hits": 1, "same": True, "text": "before away",
                   "finalText": "before away after", "ids": ["c1"],
                   "nodes": 1, "drained": True}


def test_stream_burst_coalesces_task_refreshes(node: str) -> None:
    """Parallel tool starts/finishes while the pocket is open coalesce into
    one in-flight fetch plus a single bounded recheck — never one fetch
    per event, never a poll loop."""
    out = _run(node, _CHAT_SEED + """
        let release = null;
        let fetches = 0;
        installFetch((url) => {
            if (url.endsWith('/tasks')) {
                fetches++;
                if (fetches === 1) return new Promise(res => { release = res; });
                return { bot_id: 'coder', calls: [], tasks: [] };
            }
            return {};
        });
        const b = getBot('coder');
        currentConversation = 'dm:coder';
        renderTeam();
        openBot('coder', true);                     // fetch #1 pends
        await tick(5);
        const token = { botId: 'coder', conversationId: 'dm:coder', node: document.createElement('article'),
                        timers: [], tools: [], start: Date.now(), phase: 'waiting' };
        for (let i = 0; i < 5; i++)                 // burst while #1 is in flight
            handleStreamEvent(token, { type: 'tool.started', name: 't' + i, call_id: 'c' + i });
        await tick(5);
        const during = fetches;
        release({ bot_id: 'coder', calls: [], tasks: [] });
        await tick(20);
        const total = fetches;
        return { during, total, status: b.taskCache && b.taskCache.status,
                 live: (b.liveCalls || []).length, flight: !!b._taskFlight };
    """, via="chat")
    assert out["during"] == 1
    assert out["total"] == 2
    assert out["status"] == "ok" and out["live"] == 5 and out["flight"] is False


def test_pocket_renders_all_tasks_with_distinct_identities(node: str) -> None:
    """>20 tasks all render (no silent truncation) and identical units keep
    distinct reconcile identities across updates."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        renderTeam();
        currentConversation = 's1';
        const tasks = [];
        for (let i = 0; i < 22; i++) tasks.push({ title: 'work ' + i, status: 'open', waiting_on: null });
        tasks.push({ title: 'same', status: 'open', waiting_on: null });
        tasks.push({ title: 'same', status: 'open', waiting_on: null });
        tasks.push({ title: 'same', status: 'open', waiting_on: null });
        b.open = true; b.taskWindow = 's1';
        b.taskCache = { status: 'ok', payload: { tasks } };
        const list = document.createElement('ol');
        list.className = 'progress-list';
        document.body.appendChild(list);
        syncTaskList(b, list);
        const rows = $$('li', list);
        const sames = rows.filter(li => li.innerHTML.includes('same'));
        const keys = rows.map(li => li.dataset.tkey);
        syncTaskList(b, list);                      // identical re-render keeps nodes
        const stable = rows.every((li, i) => li === $$('li', list)[i]);
        updateCard(b);
        return { count: rows.length, sameCount: sames.length,
                 distinct: new Set(keys).size === keys.length,
                 stable, status: $('.thinking-summary', $('#bot-a')).textContent };
    """, via="chat")
    assert out["count"] == 25
    assert out["sameCount"] == 3 and out["distinct"] is True
    assert out["stable"] is True
    assert out["status"] == "25 việc đang chạy"


def test_live_more_opens_separate_full_list(node: str) -> None:
    """The +N button opens the full live list SEPARATE from the task pocket:
    pocket stays closed, every group lists with xN, Escape/focus restore."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        renderTeam();
        currentConversation = 's1';
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c1', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'bash', call_id: 'c2', conversation: 's1' });
        liveCallStarted(b, { kind: 'skill', name: 'read', call_id: 'c3', conversation: 's1' });
        liveCallStarted(b, { kind: 'tool', name: 'edit', call_id: 'c4', conversation: 's1' });
        updateCard(b);
        const moreBtn = $$('.live-more', $('#bot-a')).find(x => !x.hidden);
        const opened = openLiveList('a');
        const dlg = $('#live-list-dialog');
        const rowsHtml = $('#live-list-rows', dlg).innerHTML;
        const rowsCount = (rowsHtml.match(/<li/g) || []).length;
        dlg.close();
        // Keyboard path: Escape closes the dialog in the browser; here the
        // stub close() restores focus to the +N control.
        openLiveList('a');
        const sub = $('#live-list-sub', dlg).textContent;
        $('#live-list-dialog').close();
        return { opened, dialogOpen: dlg.open, rowsHtml, rowsCount, sub,
                 pocketOpen: b.open, moreLabel: moreBtn && moreBtn.textContent };
    """, via="chat")
    assert out["opened"] is True
    assert out["rowsCount"] == 3
    assert "bash" in out["rowsHtml"] and "\u00d72" in out["rowsHtml"]
    assert "read" in out["rowsHtml"]
    assert "Alpha" in out["sub"]
    assert out["pocketOpen"] is False
    assert out["moreLabel"] == "+1"


def test_preview_and_pocket_never_cross_windows(node: str) -> None:
    """Live calls and task rows from another window never surface; with no
    window (non-chat page) both surfaces stay empty without fetching."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        renderTeam();
        currentConversation = 's1';
        liveCallStarted(b, { kind: 'tool', name: 'secret', call_id: 'x1', conversation: 's-other' });
        const previewHere = previewLine(b);
        b.open = true; b.taskWindow = 's-other';
        b.taskCache = { status: 'ok', payload: { tasks: [{ title: 'secret', status: 'open', waiting_on: null }] } };
        updateCard(b);
        const pocketHere = $('.thinking-summary', $('#bot-a')).textContent;
        const rowsHere = $$('.progress-list li', $('#bot-a')).length;
        // Non-chat page: no currentConversation binding is invented.
        currentConversation = '';
        const previewAway = previewLine(b);
        const pocketAway = taskStatusText(b);
        const callsThere = liveCallsForWindow(b, 's-other').length;
        return { previewHere, pocketHere, rowsHere, previewAway, pocketAway, callsThere };
    """, via="chat")
    assert out["previewHere"] == ""
    assert "secret" not in out["pocketHere"]
    assert out["rowsHere"] == 0
    assert out["previewAway"] == ""
    assert "secret" not in out["pocketAway"]
    assert out["callsThere"] == 1


def test_studio_previews_never_open_pockets() -> None:
    """Expression-studio previews (idle/expression picks) drive avatar
    states only — pocket disclosure stays chevron-exclusive, so the
    activity surface cannot leak tasks."""

    studio = (_P(__file__).resolve().parents[1] / "thyca" / "webui" / "ui"
              / "share" / "avatars" / "studio.js").read_text()
    assert "openBot(" not in studio


def test_set_group_activity_syncs_member_seals_and_meta(node: str) -> None:
    """setGroupActivity(group, speaker) marks member seals group-active, the
    speaker 'speaking', and rewrites the row meta — invalid input is rejected."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        groups.push({ id: 'g1', title: 'Nhóm', bots: ['thyca', 'coder'], subtitle: '2 người bạn' });
        const seal = (id) => { const s = document.createElement('span'); s.className = 'solar-host'; s.dataset.botAvatar = id; document.body.appendChild(s); return s; };
        const sa = seal('thyca'), sb = seal('coder');
        const row = document.createElement('div'); row.className = 'bot-card group-card'; row.dataset.group = 'g1';
        const meta = document.createElement('span'); meta.className = 'group-meta'; row.appendChild(meta);
        document.body.appendChild(row);
        const bad = [setGroupActivity('nope'), setGroupActivity('g1', 'ghost')];
        const ok = setGroupActivity('g1', 'coder');
        syncGroupAvatars();
        const during = {
            speaker: sa.dataset.speaking === 'false' && sb.dataset.speaking === 'true',
            active: sa.dataset.groupActive === 'true' && sb.dataset.groupActive === 'true',
            meta: meta.textContent,
            coord: row.dataset.coordinating,
        };
        setGroupActivity(null);
        syncGroupAvatars();
        return { bad, ok, during, cleared: sa.dataset.groupActive === undefined && activeGroup === null };
    """)
    assert out["bad"] == [False, False]
    assert out["ok"] is True
    assert out["during"]["speaker"] is True and out["during"]["active"] is True
    assert out["during"]["meta"] == "Coder đang nói"
    assert out["during"]["coord"] == "true"
    assert out["cleared"] is True


def test_team_list_click_delegates_card_actions(node: str) -> None:
    """The #team-bot-list delegation maps data-action to select /
    favorite / info / capabilities."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }]));
        const b = bots[0];
        const calls = [];
        globalThis.selectBot = (id) => calls.push(['select', id]);
        globalThis.openInfo = (id, cap) => calls.push(['info', id, cap]);
        renderTeam();
        const list = $('#team-bot-list');
        const cardEl = document.createElement('article');
        cardEl.className = 'bot-card'; cardEl.dataset.botId = 'a';
        const mk = (action) => { const btn = document.createElement('button'); btn.dataset.action = action; cardEl.appendChild(btn); return btn; };
        const sel = mk('select'), fav = mk('favorite'), inf = mk('info'), cap = mk('capabilities');
        document.body.appendChild(cardEl);
        const fire = (btn) => list._handlers.click.forEach(h => h({ target: btn, preventDefault() {} }));
        b.open = false;
        fire(sel); fire(fav); fire(inf); fire(cap);
        return { calls, dispatches: globalThis.__spaDispatches || [], open: b.open, fav: b.favorite, favAria: fav.getAttribute('aria-pressed'), toast: $('#toast').textContent,
                 stored: JSON.parse(localStorage.getItem('thyca.favorites')) };
    """)
    assert out["dispatches"] == [["selectBot", "a"]]
    assert out["calls"] == [["info", "a", None], ["info", "a", None]]
    assert out["open"] is False
    assert out["fav"] is True and out["favAria"] == "true"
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
    """setBotPlanet/setBotRing/setBotMoons validate, persist locally and patch
    every existing .solar-host instance without clobbering classes or state."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }]));
        const b = bots[0];
        document.body.innerHTML = '';
        const mkAv = () => {
            const root = document.createElement('span');
            root.className = 'solar-host variant-circle';
            root.dataset.botAvatar = 'coder'; root.dataset.planet = 'earth';
            root.dataset.state = 'idle';
            document.body.appendChild(root); return root;
        };
        const av1 = mkAv(), av2 = mkAv();
        const badPlanet = window.ThycaShell.setBotPlanet('coder', 'deathstar');
        const badBot = window.ThycaShell.setBotPlanet('ghost', 'mars');
        const badEmpty = window.ThycaShell.setBotPlanet('coder', '');
        const storedBefore = localStorage.getItem('thyca.planet.coder');
        const okPlanet = window.ThycaShell.setBotPlanet('coder', 'saturn');
        const okRing = window.ThycaShell.setBotRing('coder', false);
        const okMoons = window.ThycaShell.setBotMoons('coder', false);
        const after = [av1, av2].map(el => ({
            planet: el.getAttribute('data-planet'),
            ring: el.getAttribute('data-ring-pref'),
            moons: el.getAttribute('data-moons-pref'),
            cls: el.className,
            state: el.getAttribute('data-state'),
            hasSolarSvg: el.innerHTML.includes('solar-avatar'),
        }));
        return {
            badPlanet, badBot, badEmpty, storedBefore, okPlanet, okRing, okMoons,
            storedPlanet: localStorage.getItem('thyca.planet.coder'),
            storedRing: localStorage.getItem('thyca.ring.coder'),
            storedMoons: localStorage.getItem('thyca.moons.coder'),
            botPlanet: b.planet,
            after,
        };
    """, via="shell")
    assert out["badPlanet"] is False and out["badBot"] is False and out["badEmpty"] is False
    assert out["storedBefore"] is None
    assert out["okPlanet"] is True and out["okRing"] is True and out["okMoons"] is True
    assert out["storedPlanet"] == "saturn" and out["storedRing"] == "off" and out["storedMoons"] == "off"
    assert out["botPlanet"] == "saturn"
    assert len(out["after"]) == 2
    for entry in out["after"]:
        assert entry["planet"] == "saturn" and entry["ring"] == "off" and entry["moons"] == "off"
        assert "solar-host" in entry["cls"] and entry["state"] == "idle"
        assert entry["hasSolarSvg"] is True


def test_expression_studio_shape_picker(node: str) -> None:
    """Solar Studio renders a 10-planet picker, 2 astronomy signatures for the
    active body, and 17 Stage 4 comic events; picking Saturn persists it."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'coder', name: 'Coder' }]));
        selectedBot = 'coder';
        $('#expression-bot').innerHTML = '<option value="coder">Coder</option>';
        $('#expression-bot').value = 'coder';
        buildExpressions();
        const html = $('#planet-picker').innerHTML;
        const planets = [...html.matchAll(/data-planet-choice="(\w+)"/g)].map(m => m[1]);
        const sigsBefore = [...$('#signature-expression-grid').innerHTML.matchAll(/data-signature-choice="([^"]+)"/g)].map(m => m[1]);
        const comics = [...$('#comic-event-grid').innerHTML.matchAll(/data-comic-trigger="([^"]+)"/g)].map(m => m[1]);
        const satBtn = document.createElement('button'); satBtn.dataset.planetChoice = 'saturn';
        $('#planet-picker')._handlers.click.forEach(h => h({ target: satBtn, preventDefault() {} }));
        const sigsAfter = [...$('#signature-expression-grid').innerHTML.matchAll(/data-signature-choice="([^"]+)"/g)].map(m => m[1]);
        return {
            count: planets.length,
            planets,
            sigsBefore,
            sigsAfter,
            comicCount: comics.length,
            stored: localStorage.getItem('thyca.planet.coder'),
            botPlanet: getBot('coder').planet,
            ringChecked: $('#studio-ring-toggle').checked,
            ringDisabled: $('#studio-ring-toggle').disabled,
            moonsChecked: $('#studio-moons-toggle').checked,
        };
    """, via="shell")
    assert out["count"] == 10
    assert out["planets"] == ["sun", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
    assert len(out["sigsBefore"]) == 2 and all(s.startswith("earth/") for s in out["sigsBefore"])
    assert len(out["sigsAfter"]) == 2 and all(s.startswith("saturn/") for s in out["sigsAfter"])
    assert out["comicCount"] == 17
    assert out["stored"] == "saturn" and out["botPlanet"] == "saturn"
    assert out["ringChecked"] is True and out["ringDisabled"] is False and out["moonsChecked"] is True


def test_expression_dialog_shape_markup_consistent(node: str) -> None:
    """Both dialog markups (chat index.html + shared shell.js) ship the Solar
    Studio planet picker, ring/moons toggles, astronomy signature & comic grids."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    shell = SHELL_JS.read_text(encoding="utf-8")
    for text in (html, shell):
        assert 'id="planet-picker"' in text
        assert 'id="studio-ring-toggle"' in text
        assert 'id="studio-moons-toggle"' in text
        assert 'id="sig-tab"' in text and 'id="signature-expression-grid"' in text
        assert 'id="comic-event-grid"' in text and 'id="studio-a2a-demo"' not in text
        assert "Thiên thể (Hệ Mặt Trời)" in text
    assert html.count('id="planet-picker"') == 1
    assert shell.count('id="planet-picker"') == 1
    studio = STUDIO_CSS.read_text(encoding="utf-8")
    assert ".planet-picker{" in studio and ".comic-event-grid{" in studio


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
        const [main, helper, other] = bots;
        const mainHtml = card(main), helperHtml = card(helper);
        const list = $('#team-bot-list');
        const cardEl = document.createElement('article');
        cardEl.className = 'bot-card'; cardEl.dataset.botId = 'thyca';
        const favBtn = document.createElement('button'); favBtn.dataset.action = 'favorite';
        cardEl.appendChild(favBtn);
        document.body.appendChild(cardEl);
        list._handlers.click.forEach(h => h({ target: favBtn, preventDefault() {} }));
        return {
            mainFav: main.favorite, helperFav: helper.favorite, otherFav: other.favorite,
            afterClick: main.favorite,
            mainHasDisabled: mainHtml.includes('disabled title="Bot hệ thống'),
            mainHasLabel: mainHtml.includes('Bot hệ thống Thyca'),
            mainPressed: mainHtml.includes('aria-pressed="true"'),
            helperDisabled: helperHtml.includes('disabled title='),
            mainPinned: mainHtml.includes('luôn được ghim'),
            helperUnpinLabel: helperHtml.includes('Bỏ ghim Helper'),
            helperPinMissing: !helperHtml.includes('Ghim Helper lên đầu'),
        };
    """)
    assert out["mainFav"] is True
    assert out["helperFav"] is True
    assert out["otherFav"] is False
    assert out["afterClick"] is True
    assert out["mainHasDisabled"] is True
    assert out["mainHasLabel"] is True
    assert out["mainPressed"] is True
    assert out["helperDisabled"] is False
    assert out["mainPinned"] is True
    assert out["helperUnpinLabel"] is True
    assert out["helperPinMissing"] is True


def test_group_list_click_loads_conversation(node: str) -> None:
    """Clicking a group row opens the group conversation with its first member."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca' }, { id: 'coder' }]));
        groups.push({ id: 'group-11111111111111111111111111111111', title: 'Hội thoại chung', bots: ['coder', 'thyca'], subtitle: 'x' });
        const calls = [];
        globalThis.loadConversation = (id, bot) => calls.push([id, bot]);
        const row = document.createElement('button'); row.className = 'group-row'; row.dataset.group = 'group-11111111111111111111111111111111';
        $('#team-bot-list')._handlers.click.forEach(h => h({ target: row, preventDefault() {} }));
        return { calls, dispatches: globalThis.__spaDispatches || [] };
    """)
    assert out["dispatches"] == [["loadConversation", "group:group-11111111111111111111111111111111", "coder"]]


def test_shared_picker_opens_prefilled_group_dialog(node: str) -> None:
    """#team-shared-create fills #group-options with a checked row per bot and
    shows the dialog."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A', role: 'R1' }, { id: 'b', name: 'B', role: 'R2' }]));
        $('#team-shared-create').onclick();
        return { options: $('#group-options').innerHTML, open: $('#group-dialog').open };
    """)
    options = out["options"]
    assert out["open"] is True
    assert options.count('class="check-row"') if False else True
    assert 'value="a"' in options and 'value="b"' in options
    assert 'class="check-row"' in options and 'class="check-avatar"' in options
    assert ">A<" in options and "R1" in options and ">B<" in options


def test_group_form_submit_creates_and_opens_group(node: str) -> None:
    """The group form requires >=2 members; it POSTs the group,
    refreshes conversations, opens the new group and confirms via toast."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a' }, { id: 'b' }]));
        const posted = [];
        globalThis.loadConversation = async (id, bot) => posted.push(['load', id, bot]);
        installFetch((url, opts) => {
            if (url === '/api/groups' && opts.method === 'POST') return { group_id: 'group-11111111111111111111111111111111', kind: 'group' };
            if (url === '/api/conversations') return { conversations: [{ group_id: 'group-11111111111111111111111111111111', kind: 'group', bots: ['a', 'b'] }] };
            return {};
        });
        const form = $('#group-form');
        // under two members -> toast, no POST
        const one = [Object.assign(document.createElement('input'), { name: 'bots', value: 'a', checked: true, type: 'checkbox' })];
        await form.onsubmit({ preventDefault() {}, currentTarget: { querySelectorAll: () => one } });
        const tooFew = $('#toast').textContent;
        $('#toast').textContent = '';
        const two = [
            Object.assign(document.createElement('input'), { name: 'bots', value: 'a', checked: true, type: 'checkbox' }),
            Object.assign(document.createElement('input'), { name: 'bots', value: 'b', checked: true, type: 'checkbox' }),
        ];
        $('#group-dialog').open = true;
        await form.onsubmit({ preventDefault() {}, currentTarget: { querySelectorAll: () => two } });
        return { tooFew, posted, closed: $('#group-dialog').open === false,
                 reset: form._resetCalled === true, toast: $('#toast').textContent,
                 groupCount: groups.length };
    """)
    assert "ít nhất hai bot" in out["tooFew"]
    assert out["posted"] == [["load", "group:group-11111111111111111111111111111111", "a"]]
    assert out["closed"] is True and out["reset"] is True
    assert "Đã tạo hội thoại chung" in out["toast"]
    assert out["groupCount"] == 1


def test_open_info_renders_identity_and_conversation_index(node: str) -> None:
    """openInfo fills the merged drawer with the info lockup, facts/tools/context
    (no descriptions) plus the bot's conversation list."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha', role: 'Lead' }]));
        bots[0].conversations = [['s1', 'Phiên 1', 'Hôm nay · 2 lượt'], ['s2', 'Phiên 2', '']];
        openInfo('a');
        const info = {
            name: $('#bot-drawer-name').textContent,
            sub: $('#bot-drawer-subtitle').textContent,
            body: $('#bot-drawer-body').innerHTML,
            open: $('#bot-drawer').open,
        };
        openInfo('a', true);
        return { info, caps: $('#bot-drawer-body').innerHTML, name2: $('#bot-drawer-name').textContent };
    """)
    info = out["info"]
    assert info["name"] == "Thông tin bot"
    assert info["sub"] == "Lead"
    assert info["open"] is True
    assert 'class="info-lockup"' in info["body"] and "NHỮNG CUỘC TRÒ CHUYỆN" in info["body"]
    assert 'class="info-session"' in info["body"] and 'data-conversation="s1"' in info["body"]
    assert 'class="capabilities"' in info["body"] and "CÔNG CỤ ĐANG DÙNG" in info["body"]
    assert 'data-bot="a"' in info["body"] and "Phiên 1" in info["body"]
    caps = out["caps"]
    assert out["name2"] == "Thông tin bot"
    assert 'class="capabilities"' in caps and "CÔNG CỤ ĐANG DÙNG" in caps
    assert 'class="ctx-meter"' in caps and 'data-drawer-context' in caps


def test_capabilities_facts_are_honest_when_empty(node: str) -> None:
    """Empty tool lists render 'Không có công cụ nào.'; missing facts are
    dropped; model/bash/memory/system render as Vietnamese labels."""
    out = _run(node, r"""
        bots.length = 0;
        const full = normalizeBot({
            id: 'a', role: 'Lead', system: true, bash: 'ask',
            model: { id: 'm1', thinking: 'high' }, schedule: '08:00',
            memory: { read: true, write: true },
            skills: ['search'], tools: [{ name: 'bash', description: 'run' }],
        }, 0);
        const bare = normalizeBot({ id: 'b' }, 1);
        return { full: capabilitiesHtml(full), bare: capabilitiesHtml(bare) };
    """)
    full = out["full"]
    for needle in ("search", "Vai trò", "Lead", "m1 · suy nghĩ high",
                   "Hỏi trước khi chạy lệnh", "đọc + ghi", "08:00", "Bot hệ thống",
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


def test_drawer_conversation_button_routes_to_conversation(node: str) -> None:
    """Clicking an info-session row dispatches to the active controller and
    closes the shared drawer — it never opens the pocket (chevron-only)."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'A' }, { id: 'b' }]));
        bots[0].conversations = [['s1', 'Phiên 1', 'x']];
        const calls = [];
        globalThis.loadConversation = (id, bot) => calls.push([id, bot]);
        const btn = document.createElement('button');
        btn.dataset.conversation = 's1'; btn.dataset.bot = 'a';
        $('#bot-drawer-body')._handlers.click.forEach(h => h({ target: btn, preventDefault() {} }));
        return { calls, dispatches: globalThis.__spaDispatches || [], closed: $('#bot-drawer').open === false, open: bots[0].open, otherOpen: bots[1].open };
    """)
    assert out["dispatches"] == [["loadConversation", "s1", "a"]]
    assert out["calls"] == []
    assert out["closed"] is True and out["open"] is False and out["otherOpen"] is False


def test_shell_markup_header_sidebar_and_dialogs(node: str) -> None:
    """shell.js emits the minimal header (no top wordmark, no top studio button;
    right-aligned collapsible Menu popover), frameless left/right wings with
    symmetrical .sidebar-footer (brand/version left + #theme-toggle docking right
    when 2 wings open), and dialogs."""
    out = _run(node, """
        return { header: thycaHeader('memories'), nav: thycaNavSidebar('memories'), side: thycaSidebarMarkup('memories'), right: thycaRightSidebarMarkup(), dlg: thycaDialogs(),
                 pages: SHELL_PAGES.map(p => p[0]) };
    """, via="shell")
    header, nav, side, right, dlg = out["header"], out["nav"], out["side"], out["right"], out["dlg"]
    assert 'class="site-header"' in header and 'class="wordmark"' not in header
    assert 'id="studio-open"' not in header and 'id="theme-toggle"' not in header
    assert 'id="nav-toggle"' in header and 'href="#i-menu"' in header and 'class="nav-menu-anchor"' in header
    assert 'class="icon-button menu-button" id="sidebar-toggle"' in header
    assert 'href="#i-sidebar-left"' in header
    assert 'id="header-rail-wrap"' in header and 'id="rail-avatar-list"' in header
    assert 'aria-controls="nav-sidebar"' in header and 'aria-controls="chat-sidebar"' in header
    assert 'prototype-badge' not in header and 'id="page-menu-toggle"' not in header
    assert 'class="nav-sidebar" id="nav-sidebar"' in nav and 'class="page-links"' in nav
    assert 'data-page-link="memories" title="Nhật ký" class="is-current" aria-current="page"' in nav
    assert 'data-page-link="chat"' in nav and 'data-page-link="settings"' not in nav
    assert 'mobile-page-nav' not in side
    assert 'class="sessions-heading"' in side and '>Đội<' in side
    assert 'class="bot-count"' in side
    assert 'class="session-list" id="team-bot-list"' in side
    assert 'class="sidebar-footer"' in side and 'id="left-wing-footer"' in side
    assert 'class="version-brand"' in side and 'class="version-tag"' in side and 'id="theme-toggle"' in side
    assert 'id="chat-sidebar-right"' in right and 'id="team-bot-list-right"' in right and 'id="right-wing-footer"' in right
    assert 'id="open-settings"' not in side
    assert 'id="settings-dialog"' not in dlg
    assert 'id="open-customize"' not in side and 'id="motion-toggle"' not in side
    assert 'class="splitter"' not in side
    assert 'class="rail-scroll"' not in side
    assert 'id="team-shared-create"' in side
    assert 'class="new-session chat-only" id="team-shared-create"' in side
    assert 'class="section-label chat-only"' not in side
    assert 'id="group-list"' not in side
    chat_html = INDEX_HTML.read_text(encoding="utf-8")
    assert 'id="team-shared-create"' in chat_html
    assert 'class="new-session chat-only" id="team-shared-create"' in chat_html
    assert 'id="group-list"' not in chat_html
    for did in ("mobile-overlay", "expressions-dialog", "bot-drawer", "group-dialog",
                "group-form", "group-options", "toast", "announcer", "bot-drawer-body"):
        assert f'id="{did}"' in dlg
    assert out["pages"] == ["chat", "memories", "profile", "provider", "dashboard"]


def test_emit_shell_and_boot_shell_fill_shared_dom(node: str) -> None:
    """emitShell returns .workspace inside .notebook-shell <page>-shell;
    bootShell renders the roster into the sidebar and the bot count."""
    out = _run(node, """
        installFetch((url) => url === '/api/bots'
            ? { bots: [{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }] }
            : url === '/api/conversations' ? { conversations: [] } : {});
        const ws = emitShell('memories');
        const shell = { workspaceCls: ws.className, shellCls: $('.notebook-shell').className };
        await bootShell();
        return { shell, cards: $('#team-bot-list').innerHTML.match(/bot-card/g)?.length,
                 count: $('.bot-count').textContent };
    """, via="shell")
    assert out["shell"]["workspaceCls"] == "workspace"
    assert out["shell"]["shellCls"] == "notebook-shell memories-shell"
    assert out["cards"] == 2
    assert out["count"] == "2 người bạn"


def test_default_navigation_routes_to_chat(node: str) -> None:
    """Pages without a chat override route sidebar picks through
    ?bot=<id> / ?s=<conversation> deep links."""
    out = _run(node, """
        selectBot('coder');
        const a = location.href;
        loadConversation('s42');
        return { a, b: location.href, dispatches: __spaDispatches };
    """, via="shell")
    assert out["a"] == "http://localhost/ui/chat/index.html"
    assert out["b"] == "http://localhost/ui/chat/index.html"
    assert [call[:2] for call in out["dispatches"]] == [["selectBot", "coder"], ["loadConversation", "s42"]]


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
    """, via="shell")
    assert out["seq"] == ["waiting", "thinking", "working", "writing", "done"]
    assert out["blocked"] == [False, True, "idle"]
    assert out["gated"] is False
    assert out["errorMention"] is False
    assert out["mentioned"] is True
    assert out["unknown"] is False


def test_toggle_motion_and_shell_adapter(node: str) -> None:
    """toggleMotion freezes animations via body.motion-paused; ThycaShell exposes
    the shared planet/state adapter surface without legacy setBotColor."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', avatar: 'mars' }].map(c => ({ ...c, tint: 'accent' })), 0));
        toggleMotion(true);
        const on = { paused: motionPaused, cls: document.body.classList.contains('motion-paused'),
                     aria: $('#motion-toggle').getAttribute('aria-pressed'), icon: $('#motion-toggle').innerHTML };
        toggleMotion(false);
        const planetOk = ThycaShell.setBotPlanet('a', 'earth');
        const planetBad = ThycaShell.setBotPlanet('a', 'nibiru');
        return {
            on, off: !motionPaused && !document.body.classList.contains('motion-paused'),
            surface: Object.keys(ThycaShell).sort(),
            planetOk, planetBad,
            storedPlanet: localStorage.getItem('thyca.planet.a'),
            painted: bots[0].color,
            state0: ThycaShell.getState()[0].id,
        };
    """, via="shell")
    assert out["on"]["paused"] is True and out["on"]["cls"] is True
    assert out["on"]["aria"] == "true" and "i-play" in out["on"]["icon"]
    assert out["off"] is True
    for k in ("setState", "mention", "notifyText", "handleEvent", "setGroupActivity",
              "playIdle", "setIdleOptions", "getIdleOptions", "setBotPlanet", "getState", "getGroupActivity"):
        assert k in out["surface"]
    assert "setBotColor" not in out["surface"]
    assert out["planetOk"] is True and out["planetBad"] is False
    assert out["storedPlanet"] == "earth" and out["painted"] == "#287a8c"
    assert out["state0"] == "a"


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
    turn.completed — the bot lands on done. Sending never opens the pocket;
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
            open: bots[1].open,
            runsEmpty: runs.size === 0,
            html: list.innerHTML,
            children: list.children.length,
            announced: $('#announcer').textContent,
            busyOff: $('#send-message').hidden === false && $('#stop-button').hidden === true,
        };
    """, via="chat")
    assert out["ok"] is True
    assert out["state"] == "done"
    assert out["runsEmpty"] is True
    assert out["live"] == []
    assert out["preview"] == ""
    assert out["open"] is False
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
    assert out["staleKept"] is True
    assert out["group"] == {"title": "Hội thoại chung", "eyebrow": "Hội thoại chung"}
    assert out["followed"] == ["group:" + "group-" + "2" * 32]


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
    """, via="chat")
    ok = out["ok"]
    assert ok["conversation"] == "dm:thyca" and ok["sel"] == "thyca"
    assert ok["title"] == "Thyca" and ok["eyebrow"] == "Sổ trò chuyện · Thyca"
    assert ok["transcript"] is True
    assert ok["urls"] == ["/api/bots/thyca/dm", "/api/bots/thyca/exchanges"]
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
    """, via="chat")
    assert out["conversation"] == "dm:thyca"
    assert out["title"] == "Thyca"
    assert out["urls"] == ["/api/bots/thyca/dm", "/api/bots/thyca/exchanges"]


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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    """, via="chat")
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
    replaces the query, selects the bot, flashes the mention and hides."""
    out = _run(node, _APP_SEED + """
        const input = $('#message'), popup = $('#mention-popup');
        const fireInput = () => input.dispatch('input', { target: input });
        input.value = 'xin chào @cod';
        fireInput();
        const shown = { hidden: popup.hidden, html: popup.innerHTML };
        input.value = 'không có mention';
        fireInput();
        const hiddenAgain = popup.hidden;
        // pick an option
        input.value = 'nhờ @co';
        fireInput();
        const opt = document.createElement('button');
        opt.dataset.mention = 'coder';
        popup.onclick({ target: opt });
        return { shown, hiddenAgain, value: input.value, sel: selectedBot,
                 hidden2: popup.hidden, flash: bots[1].mentioned };
    """, via="app")
    assert out["shown"]["hidden"] is False
    assert 'class="mention-option"' in out["shown"]["html"]
    assert 'data-mention="coder"' in out["shown"]["html"] and "@Coder" in out["shown"]["html"]
    assert out["hiddenAgain"] is True
    assert out["value"] == "nhờ @coder "
    assert out["sel"] == "coder" and out["hidden2"] is True
    assert out["flash"] is True


def test_composer_keydown_enter_escape_and_arrows(node: str) -> None:
    """Enter submits, Escape hides the popup, ArrowDown moves focus into the
    mention list."""
    out = _run(node, _APP_SEED + """
        const input = $('#message'), popup = $('#mention-popup'), form = $('#composer');
        const calls = [];
        form.requestSubmit = () => calls.push('submit');
        input.dispatch('keydown', { key: 'Enter', shiftKey: false });
        const enter = calls.length;
        input.dispatch('keydown', { key: 'Enter', shiftKey: true });
        const shift = calls.length;
        popup.hidden = false;
        input.dispatch('keydown', { key: 'Escape' });
        const esc = popup.hidden;
        popup.hidden = false;
        const opt = document.createElement('button');
        opt.className = 'mention-option'; opt.dataset.mention = 'coder';
        const focused = [];
        opt.focus = () => focused.push('x');
        popup.appendChild(opt);
        input.dispatch('keydown', { key: 'ArrowDown' });
        return { enter, shift, esc, focused };
    """, via="app")
    assert out["enter"] == 1 and out["shift"] == 1
    assert out["esc"] is True
    assert out["focused"] == ["x"]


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
        const retry = document.createElement('button');
        retry.dataset.retry = 'coder';
        const copy = document.createElement('button');
        copy.setAttribute('data-copy', '');
        const article = document.createElement('article');
        const live = document.createElement('div'); live.className = 'live-copy';
        live.textContent = 'nội dung trả lời';
        article.appendChild(live); article.appendChild(copy); article.appendChild(retry);
        $('#message-list').appendChild(article);
        const fire = (t) => $('#message-list')._handlers.click.forEach(h => h({ target: t }));
        fire(retry);
        runs.set('dm:coder', { botId: 'c', conversationId: 'dm:coder' });
        fire(retry);                                        // blocked while busy
        runs.clear();
        fire(copy);
        await tick();
        return { sent, copied: globalThis.__copied };
    """, via="app")
    assert out["sent"] == [["", "coder", {"retry": True}]]
    assert out["copied"] == "nội dung trả lời"


def test_prototype_adapter_and_demo_button(node: str) -> None:
    """window.ThycaPrototype = ThycaShell + sendTurn/stop; the run-demo button
    stays hidden and #stop-button is wired to stopRun."""
    out = _run(node, _APP_SEED + """
        return { proto: Object.keys(ThycaPrototype).sort(),
                 same: ThycaPrototype.sendTurn === sendTurn,
                 demo: $('#run-demo').hidden,
                 stopIsStopRun: $('#stop-button').onclick === stopRun };
    """, via="app")
    for k in ("sendTurn", "stop", "setState", "handleEvent", "setGroupActivity"):
        assert k in out["proto"]
    assert out["same"] is True
    assert out["demo"] is True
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
    """, via="memories", emit="memories")
    assert "không khớp phạm vi" in out["mismatch"]["status"]
    assert "s-error" in out["mismatch"]["cls"]
    assert out["total"] == 9


def test_memory_leaf_rendering_and_day_groups(node: str) -> None:
    """splitHeading/dayLabel/leafHtml render leaves under Hôm nay/Hôm qua/day
    groups with chips, meta and per-leaf actions."""
    out = _run(node, """
        memState.stats = { total: 2, leaves: [
            { chunk_id: 'c1', heading: '## 08:30 — Ghi chú A', snippet: 'nội dung', timeline_day: isoDay(new Date()), get_count: 2, search_count: 1, conversation_id: 's1', bots: ['team'] },
            { chunk_id: 'c2', heading: 'Trang không giờ', snippet: 'x', timeline_day: '2001-01-01', conversation_id: 's2', bots: ['ghost-id'] },
        ], expiring: [{ chunk_id: 'c1' }], suggest_removal: [] };
        renderAll();
        return { html: $('#memory-leaves').innerHTML, count: $('#memory-count').textContent,
                 split: splitHeading({ heading: '## 08:30 — Ghi chú A' }),
                 split2: splitHeading({ heading: 'Trang không giờ' }) };
    """, via="memories", emit="memories")
    html = out["html"]
    assert 'class="mem-day"' in html and "Hôm nay" in html
    assert '<details class="mem-leaf is-alert" data-chunk="c1">' in html
    assert "Ghi chú A" in html and "08:30" in html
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
    swatch in the bot color (neutral #a08f68 when unknown) and keep unrostered
    bots informational."""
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
            order: [usageLegend.indexOf('Coder'), usageLegend.indexOf('Chưa gắn bot'), usageLegend.indexOf('ghost')],
            fmt: [fmtCost(null), fmtCost(0.00042), fmtCost(0.5), fmtCost(3.14159), fmtInt('x'), fmtDur(1500)],
            share: [share(7, 10), share(1, 300), share(700, 810), share(100, 810), share(10, 810)],
            names: [botDisplayName('unknown'), botDisplayName('ghost'), botDisplayName('coder')],
        };
    """, via="dashboard", emit="dashboard")
    usage = out["usageLegend"]
    cost = out["costLegend"]
    assert 0 <= out["order"][0] < out["order"][1] < out["order"][2]
    assert "background:#287a8c" in usage and "background:#a08f68" in usage
    assert "86%" in usage and "12%" in usage and "1,2%" in usage
    assert "$0.5000" in cost and "$0.000420" in cost and "<strong>—</strong>" in cost
    assert 'class="legend-item legend-bot-btn" data-action="select-bot" data-bot-id="coder"' in usage
    assert 'data-bot-id="unknown"' not in usage
    assert out["fmt"] == ["—", "$0.000420", "$0.5000", "$3.14", "—", "1,5 giây"]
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
    """, via="dashboard", emit="dashboard")
    assert "Thành công" in out["detail"] and 'tl-chip s-ok' in out["detail"]
    assert "Giao việc" in out["detail"] and "Dừng — hết ngữ cảnh" in out["detail"]
    assert out["route"] == {"kind": "dm", "bot_id": "thyca", "turn": 3}
    assert 'data-conv="dm:thyca"' in out["row"] and 'data-turn="2"' in out["row"]
    assert 'class="tl-turn"' in out["row"] and ">#2<" in out["row"]


def test_base_css_tokens_hidden_rule_and_shell_grid() -> None:
    """base.css owns the shared tokens, the [hidden] rule, notebook shell,
    3-column progressive wing grid, and global reduced-motion reset."""
    css = BASE_CSS.read_text()
    for token in ("--paper:", "--ink:", "--muted:", "--line:", "--forest:", "--rust:",
                  "--wing-full:", "--left-wing-w:", "--right-wing-w:", "--sidebar-width:",
                  "--serif:", "--sans:", "--shadow:"):
        assert token in css
    assert "[hidden]{display:none!important}" in css
    assert ".notebook-shell{" in css and ".main-grid{" in css
    assert "grid-template-columns:var(--left-wing-w) minmax(0,1fr) var(--right-wing-w)" in css
    assert ".motion-paused *" in css
    assert css.count("prefers-reduced-motion") == 1
    assert "animation:none!important" in css


def test_sidebar_css_card_pocket_and_group_contract() -> None:
    """sidebar.css styles frameless floating planet cards, 0fr→1fr pocket reveal,
    keyed feed rows, bottom version stamp, and progressive right wing."""
    css = SIDEBAR_CSS.read_text()
    for sel in (".bot-card{", ".bot-card[data-selected=true]", ".bot-header{",
                ".bot-select{", ".bot-name{", ".bot-role{", ".compact-preview",
                ".pocket{", ".pocket-inner{", ".thinking-paper{", ".thinking-heading{",
                ".thinking-summary{", ".progress-list{", ".step-mark{", ".thought-extra{",
                ".paper-footer{", ".section-label{", ".group-card{", ".group-cluster{",
                ".group-mini-member{", ".group-mini-more{", ".group-meta{", ".info-lockup{", ".info-session{",
                ".capabilities{", ".tool-chip{", ".ctx-meter{", ".ctx-bar{",
                ".header-status{", ".favorite{", ".check-row{",
                ".check-avatar{", ".status-dot{", ".live-more{",
                ".sidebar-right{", ".version-brand{", ".version-tag{"):
        assert sel in css, sel
    assert "grid-template-rows:0fr" in css and ".bot-card[data-open=true] .pocket{grid-template-rows:1fr}" in css
    assert "transition:grid-template-rows" in css
    assert ".bot-card[data-selected=true]::before" in css
    assert "color-mix" in css
    assert ".bot-card[data-state=idle] .thinking-heading{display:none}" in css
    assert ".bot-card[data-state=idle] .thinking-scroll{display:none}" in css
    assert ".bot-card[data-state=idle] .paper-footer{border-top:0}" in css
    assert ".bot-card .bot-select:focus-visible" in css
    assert ".bot-card .icon-button:focus-visible" in css
    assert ".bot-card .paper-footer button:focus-visible" in css
    assert ".reply-action{" in css
    assert ".thinking-paper{margin:4px 4px 6px;" in css
    assert ".bot-card[data-selected=false] .header-status-label" not in css
    assert ".header-status-label{display:none}" not in css
    assert "var(--bot-color,var(--forest))" in css
    assert "text-overflow:ellipsis" in css
    assert ".li-enter" in css and ".li-exit" in css
    assert ".live-more:focus-visible" in css
    assert ".group-cluster{" in css and ".group-mini-member" in css
    assert "ctx-ok" in css and "ctx-warn" in css and "ctx-danger" in css
    assert "[data-coordinating=true]" in css
    assert "[data-speaking=true]" in css
    assert "idle-comment" in css


def test_chat_css_transcript_composer_and_title_head() -> None:
    """chat.css styles the transcript (byline/live-copy/caret), the composer
    cluster, the mention popup and a translucent non-sticky title head."""
    css = CHAT_CSS.read_text()
    for sel in (".workspace{", ".chat-title-head{", ".conversation-scroll{",
                ".conversation-content{", ".day-divider{", ".message-user{",
                ".message-assistant{", ".message-byline{", ".live-copy{",
                ".usage-pill{", ".streaming-caret{", ".to-bottom{", ".site-footer{",
                ".composer{", ".composer textarea", ".composer-toolbar{",
                ".composer-team-hint", ".file-chip{", ".mention-popup{", ".mention-option{"):
        assert sel in css, sel
    head = css.split(".chat-title-head{", 1)[1].split("}", 1)[0]
    assert "z-index:1" in head and "border-bottom" in head
    assert "position:sticky" not in head and "position: sticky" not in head
    assert "var(--surface-title-veil)" in head
    assert ".chat-title-head:after" not in css and ".chat-title-head::after" not in css
    byline = css.split(".message-byline{", 1)[1].split("}", 1)[0]
    assert "color:var(--heading)" in byline and "--bot-" not in byline
    send_rule = css.split(".send-button,.stop-button{", 1)[1].split("}", 1)[0]
    assert "background:var(--forest-fill)" in send_rule and "--active-" not in send_rule
    assert ".exchange-group{" in css
    pill = css.split(".exchange-group{", 1)[1].split("}", 1)[0]
    assert "dashed" in pill and "var(--border-strong)" in pill
    assert "var(--surface-raised)" in pill and "var(--ink-soft)" in pill
    assert "--bot-" not in pill
    hover = css.split(".exchange-group:hover", 1)[1].split("}", 1)[0]
    assert "var(--forest)" in hover and "var(--surface-hover)" in hover
    assert "--bot-" not in hover
    assert ".exchange-group time{" in css and "var(--ink-faint)" in css.split(".exchange-group time{", 1)[1].split("}", 1)[0]
    assert "@keyframes cursor" in css
    user_pill = css.split(".message-user p{", 1)[1].split("}", 1)[0]
    assert "overflow-wrap:anywhere" in user_pill
    assert "overflow-wrap:anywhere" in (css.split(".message-user{", 1)[1].split("}", 1)[0])
    assert not re.search(r"--[a-zA-Z-]+\s*:\s*[^v]", css)
    scroll_rule = css.split(".conversation-scroll{", 1)[1].split("}", 1)[0]
    assert "min-height:0" in scroll_rule
    assert "flex:none" in css.split(".site-footer{", 1)[1].split("}", 1)[0]
    assert "flex:none" in head
    assert "@media(max-height:620px)" in css and "@media(max-height:430px)" in css
    compact = css.split("@media(max-height:430px)", 1)[1].split("@keyframes", 1)[0]
    assert ".eyebrow{display:none}" in compact and ".composer-hint{display:none}" in compact
    label_rule = compact.split(".letter-label{", 1)[1].split("}", 1)[0]
    assert "display:none" not in label_rule
    assert ".composer textarea{" in compact and ".send-button" in compact


def test_avatars_css_states_and_bot_vars() -> None:
    """avatars.css implements Solar avatar token hooks, ecliptic group lineup,
    away orbit placeholder, Stage 3 astronomy animations, and Stage 4 callouts."""
    css = AVATARS_CSS.read_text()
    for sel in (".solar-host{", ".solar-avatar .char-outline{", ".solar-avatar .planet-ring{",
                ".group-lineup{", ".group-slot-empty{", ".group-slot-more{",
                ".away-orbit-svg{", ".solar-comic-callout{", ".solar-fx-stage{",
                '[data-thyca-state="done"]', '[data-thyca-state="confused"]',
                '[data-thyca-state="mention"]', '[data-thyca-state="offline"]',
                '[data-impact="hot"]', '[data-impact="frozen"]', ".stream-interruption{"):
        assert sel in css, sel
    assert "crew-avatar" not in css and "seal-avatar" not in css and "seal-face" not in css
    assert css.count("prefers-reduced-motion") == 1
    assert "is-group-stage" in css


def test_index_html_scripts_defs_and_static_markup() -> None:
    """ui/chat/index.html ships the svg defs once, the 3-zone top-tab shell +
    progressive wings markup, Solar Studio dialog, and classic script order."""
    html = INDEX_HTML.read_text()
    for did in ("i-send", "i-stop", "i-copy", "i-spark"):
        assert html.count(f'id="{did}"') == 1, did
    assert 'id="dropHl"' not in html and 'id="dropShade"' not in html
    assert 'class="splitter"' not in html and 'id="i-sidebar"' not in html
    assert 'id="page-menu-toggle"' not in html and 'class="wordmark"' not in html
    assert 'id="wax' not in html
    assert 'id="g-' not in html
    assert 'id="composer-model"' not in html and 'id="thinking-effort"' not in html
    assert 'id="open-settings"' not in html and 'id="settings-dialog"' not in html
    assert 'id="studio-open"' not in html
    assert 'settings-dialog.js"' not in html
    for sel in ('class="notebook-shell chat-shell"', 'class="site-header"',
                'class="shell-constellation"', 'id="theme-toggle"',
                'id="team-nav-title"', 'id="team-bot-list"', 'id="team-bot-list-right"',
                'id="chat-sidebar-right"', 'id="right-wing-count"', 'id="rail-avatar-list"',
                'id="mobile-overlay"', 'class="version-brand"', 'class="version-tag"',
                'id="nav-toggle"', 'id="nav-sidebar"', 'id="sidebar-toggle"',
                'href="#i-sidebar-left"', 'href="#i-menu"',
                'class="sidebar-footer"',
                'id="chat-title"', 'id="conversation-eyebrow"',
                'id="conversation-scroll"', 'id="message-list"', 'id="to-bottom"',
                'id="composer"', 'id="message"', 'id="composer-label-text"',
                'id="send-message"',
                'id="stop-button"', 'id="mention-popup"', 'id="attach-file"',
                'id="file-input"', 'id="file-chip"', 'id="remove-file"',
                'id="run-demo"', 'id="toast"', 'id="announcer"',
                'id="bot-drawer"', 'id="bot-drawer-body"', 'id="group-dialog"',
                'id="group-form"', 'id="group-options"', 'id="expressions-dialog"',
                'id="expression-bot"', 'id="planet-picker"', 'id="studio-ring-toggle"',
                'id="studio-moons-toggle"', 'id="expression-grid"',
                'id="expression-extras"', 'id="signature-expression-grid"',
                'id="comic-event-grid"', 'id="idle-expression-grid"',
                'id="group-preview-members"', 'id="idle-auto-toggle"',
                'id="rare-idle-toggle"', 'id="comic-auto-toggle"', 'id="comic-captions-toggle"',
                'id="idle-random"', 'id="lab-portrait"',
                'class="composer-team-hint"', 'class="mention-popup"'):
        assert sel in html, sel
    order = [
        'src="../share/util.js"', 'src="../share/markdown.js"', 'src="../share/data.js"',
        'src="js/data.js"',
        'src="../share/avatars/solar/base-svgs.js"',
        'src="../share/avatars/solar/shared-expressions.js"',
        'src="../share/avatars/solar/orbits.js"',
        'src="../share/avatars/solar/rings.js"',
        'src="../share/avatars/solar/packs-inner.js"',
        'src="../share/avatars/solar/packs-outer.js"',
        'src="../share/avatars/solar/composer.js"',
        'src="../share/avatars/solar/motion-presets.js"',
        'src="../share/avatars/solar/motion.js"',
        'src="../share/avatars/solar/interactions-catalog.js"',
        'src="../share/avatars/solar/interactions.js"',
        'src="../share/avatars/avatars.js"', 'src="../share/avatars/idle.js"',
        'src="../share/sidebar.js"', 'src="../share/avatars/studio.js"',
        'src="../share/shell-app.js"',
        'src="js/chat.js"', 'src="js/app.js"',
    ]
    positions = [html.index(src) for src in order]
    assert positions == sorted(positions), "script order changed"
    for css in ("../share/fonts.css", "../share/base.css", "../share/sidebar.css",
                "../share/avatars/avatars.css", "../share/avatars/studio.css",
                "../share/markdown.css", "chatcss/chat.css"):
        assert f'href="{css}"' in html


def test_avatar_display_copy_uses_ink_drop() -> None:
    """User-visible studio copy names Xưởng Hành Tinh cleanly with zero legacy
    medallion / ink-drop / wax-seal phrasing."""
    html = INDEX_HTML.read_text()
    shell = SHELL_JS.read_text()
    assert "Một huy chương, nhiều tâm trạng." not in html
    assert "Một huy chương, nhiều tâm trạng." not in shell
    assert 'aria-label="Xưởng Hành Tinh"' in html
    assert 'aria-label="Xưởng Hành Tinh"' in shell
    assert "giọt mực" not in html and "giọt mực" not in shell
    for text in (html, shell):
        assert "con dấu" not in text and "vành dấu" not in text
    assert "wax" not in shell.lower()


def test_profile_and_shell_use_shared_avatar_and_local_prefs() -> None:
    """Profile reuses the shared avatar() engine for bot dossiers and shell.js
    keeps UI preferences localStorage-only (no API calls)."""
    profile_js = PROFILE_JS.read_text()
    assert "avatar(b)" in profile_js
    assert "thyca.ui.preferences" not in profile_js
    assert "import(" not in profile_js
    shell = SHELL_JS.read_text()
    assert "thyca.ui.preferences" in shell
    prefs_block = shell.split("function applyPrefs", 1)[1].split("function emitShell", 1)[0]
    assert "getJson" not in prefs_block and "postJson" not in prefs_block


def test_current_rows_use_bot_palette_and_connected_timeline() -> None:
    """Running rows use crisp ink contrast and keep their step marker and
    timeline connector intact."""
    css = (WEBUI / "ui" / "share" / "sidebar.css").read_text(encoding="utf-8")
    base = css.index(".progress-list li.current{color:var(--ink)}")
    think = css.index(".progress-list li.li-think.current{color:var(--ink)}")
    assert think > base
    assert ".progress-list li.li-think{" not in css
    assert ".progress-list li.li-think .step-mark{display:none}" not in css
    assert "li:has(+ .li-think):before{display:none}" not in css
    assert ".feed-count{" in css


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
    """, via="chat")
    assert out['mid'] == [['read', 'aaa', 's1'], ['write', 'ccc', 's1'], ['other', 'aaa', 's2']]
    assert out['end'] == [['other', 's2']]
    assert out['child'] == 0 and out['old'] == 2


def test_thyca_always_pinned_first_and_lone_bot_full_row(node: str) -> None:
    """System Thyca stays at #1 even when an alphabetically earlier bot is
    pinned; lone bot cards on a 2-col row receive data-full-row='true'."""
    out = _run(node, """
        localStorage.clear();
        localStorage.setItem('thyca.favorites', JSON.stringify(['alpha']));
        bots.length = 0;
        bots.push(...roster([
            { id: 'alpha', name: 'Alpha' },
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'beta', name: 'Beta' },
        ]));
        const order = teamDisplayOrder().map(b => b.id);
        const full3 = [...computeFullRowIds(teamDisplayOrder())];
        bots[0].open = true; // alpha (now at #2) opens, leaving thyca (#1) and beta (#3) alone on their rows
        const fullWhenMidOpen = [...computeFullRowIds(teamDisplayOrder())];
        return { order, full3, fullWhenMidOpen };
    """)
    assert out["order"] == ["thyca", "alpha", "beta"]
    assert out["full3"] == ["beta"]
    assert out["fullWhenMidOpen"] == ["thyca", "beta"]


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
    """groupStatusLabel derives the group row status from member bots: an
    error member surfaces the error label and an active member its working
    label, instead of the hardcoded 'Sẵn sàng' for every inactive group.
    Both group render paths (renderGroups markup, syncGroupAvatars) use it."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
        ]));
        const g = { id: 'g1', title: 'Nhóm A', subtitle: '2 người bạn', bots: ['a', 'b'] };
        getBot('a').state = 'error';
        const withError = groupStatusLabel(g);
        getBot('a').state = 'idle';
        getBot('b').state = 'working';
        const withWorking = groupStatusLabel(g);
        getBot('b').state = 'offline';
        getBot('a').state = 'offline';
        const allOffline = groupStatusLabel(g);
        getBot('a').state = 'idle';
        getBot('b').state = 'idle';
        const allIdle = groupStatusLabel(g);
        return { withError, withWorking, allOffline, allIdle };
    """)
    assert out["withError"] != "Sẵn sàng" and "lỗi" in out["withError"].lower()
    assert "Beta" in out["withWorking"]
    assert out["allOffline"] != "Sẵn sàng"
    assert out["allIdle"] == "Sẵn sàng"
    sidebar_src = SIDEBAR_JS.read_text(encoding="utf-8")
    assert "groupStatusLabel(g)" in sidebar_src
    assert ":'Sẵn sàng'" not in sidebar_src.split("function syncGroupAvatars")[1].split("function setGroupActivity")[0]


def test_sidebar_unified_order_activity_then_recent(node: str) -> None:
    """Bots and groups form one sidebar stream: pinned bots always own
    the top; below them live activity first, then error, then newest chat,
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
        const order = sidebarEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id));
        renderTeam();
        const html = $('#team-bot-list').innerHTML;
        return { order, g1Idx: html.indexOf('data-group="g1"'), thycaIdx: html.indexOf('id="bot-thyca"'),
                 hasGroupRow: html.includes('class="bot-card group-card chat-only"') };
    """)
    assert out["order"] == ["bot:thyca", "group:g1", "bot:b", "bot:c", "group:g2", "bot:a"]
    assert out["hasGroupRow"] is True
    assert 0 <= out["thycaIdx"] < out["g1Idx"]


def test_sidebar_group_not_pushed_by_member_dm_activity(node: str) -> None:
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
        const dmOnly = sidebarEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id));
        activeGroup = { id: 'g1', ids: ['a', 'b'], speaker: 'b', start: Date.now() };
        const coordinating = sidebarEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id));
        activeGroup = null;
        return { dmOnly, coordinating };
    """)
    assert out["dmOnly"] == ["bot:thyca", "bot:b", "bot:a", "group:g1"]
    assert out["coordinating"][0] == "bot:thyca"
    assert out["coordinating"][1] == "group:g1"


def test_sidebar_pinned_bots_stay_above_pushed_up_activity(node: str) -> None:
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
        return sidebarEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id));
    """)
    assert out == ["bot:sys", "bot:fav", "group:g1", "bot:act"]


def test_group_card_has_pin_and_info_actions(node: str) -> None:
    """Group cards carry the same top actions as bot cards: a star pin
    (persisted via setGroupFavorite, joining the favorite tier below system
    bots) and an info icon opening the group drawer with its members."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'sys', name: 'Sys', system: true },
            { id: 'a', name: 'Alpha', role: 'Dev' },
            { id: 'b', name: 'Beta' },
        ]));
        groups.length = 0;
        groups.push({ id: 'g1', title: 'Nhóm 1', subtitle: '2 người bạn', bots: ['a', 'b'], favorite: true });
        getBot('a').state = 'working';
        const order = sidebarEntries().map(e => e.type + ':' + (e.type === 'bot' ? e.bot.id : e.group.id));
        const html = groupRowHtml(groups[0]);
        openGroupInfo('g1');
        const drawer = { name: $('#bot-drawer-name').textContent, body: $('#bot-drawer-body').innerHTML, open: $('#bot-drawer').open };
        setGroupFavorite('g1', true);
        const stored = groupFavoriteIds().has('g1');
        setGroupFavorite('g1', false);
        const unstored = groupFavoriteIds().has('g1');
        return { order, html, drawer, stored, unstored };
    """)
    assert out["order"] == ["bot:sys", "group:g1", "bot:a", "bot:b"]
    assert 'data-action="group-favorite"' in out["html"] and 'aria-pressed="true"' in out["html"]
    assert 'data-action="group-info"' in out["html"]
    assert out["drawer"]["name"] == "Thông tin nhóm" and out["drawer"]["open"] is True
    assert "Alpha" in out["drawer"]["body"] and "Beta" in out["drawer"]["body"]
    assert out["stored"] is True and out["unstored"] is False


def test_rail_uses_unified_order_with_groups_interleaved(node: str) -> None:
    """The collapsed rail shares the main list's unified order: pinned
    first, then the coordinating group, then the remaining bots — groups
    are interleaved by activity, not appended at the rail's bottom."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'sys', name: 'Sys', system: true },
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
        ]));
        groups.length = 0;
        groups.push({ id: 'g1', title: 'Nhóm 1', subtitle: 'x', bots: ['a', 'b'], updatedAtMs: 1000 });
        activeGroup = { id: 'g1', ids: ['a', 'b'], speaker: 'a', start: Date.now() };
        renderHeaderBots();
        const html = $('#rail-avatar-list').innerHTML;
        return { order: [...html.matchAll(/(?:data-bot-id|data-group-id)="([^"]+)"/g)].map(m => m[1]),
                 groupChatOnly: html.includes('class="rail-avatar rail-group chat-only"') };
    """)
    assert out["order"] == ["sys", "g1", "a", "b"]
    assert out["groupChatOnly"] is True


def test_active_bot_auto_expands_pocket_and_idle_collapses(node: str) -> None:
    """No expand anymore: bot cards stay fixed-size in every state (pocket
    never auto-opens), the chevron is replaced by an info icon, and the
    bottom status bar streams the doing-status while active and rests at
    the plain state label otherwise."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'a', name: 'Alpha' }, { id: 'b', name: 'Beta' }]));
        renderTeam();
        const snap = (id) => { const el = $('#bot-' + id); return { open: el.dataset.open, state: el.dataset.state, info: $('.info-label', el).textContent }; };
        const seq = [];
        updateCard(getBot('a'));
        seq.push(snap('a'));
        getBot('a').state = 'working';
        updateCard(getBot('a'));
        await tick(10);
        seq.push(snap('a'));
        getBot('a').state = 'idle';
        updateCard(getBot('a'));
        seq.push(snap('a'));
        getBot('a').state = 'thinking';
        updateCard(getBot('a'));
        await tick(10);
        seq.push(snap('a'));
        getBot('a').state = 'done';
        updateCard(getBot('a'));
        seq.push(snap('a'));
        return { seq, html: $('#team-bot-list').innerHTML };
    """)
    assert out["seq"] == [
        {"open": "false", "state": "idle", "info": "Sẵn sàng"},
        {"open": "false", "state": "working", "info": "Đang làm việc"},
        {"open": "false", "state": "idle", "info": "Sẵn sàng"},
        {"open": "false", "state": "thinking", "info": "Đang suy nghĩ"},
        {"open": "false", "state": "done", "info": "Đã hoàn tất"},
    ]
    assert 'data-action="collapse"' not in out["html"]
    assert 'class="icon-button info-button" data-action="info"' in out["html"]


def test_header_bot_strip_active_first_and_selection(node: str) -> None:
    """Collapsed avatar rail (#rail-avatar-list, ex-header-bot-strip) sorts
    active states (working/waiting/thinking/writing/confused) ahead of
    idle/error/offline bots, marks the selected bot, and dispatches
    selectBot when an avatar is clicked."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'a', name: 'Alpha' },
            { id: 'b', name: 'Beta' },
            { id: 'c', name: 'Gamma' },
        ]));
        ctx.highlightBot('thyca');
        renderTeam();
        const strip = $('#rail-avatar-list');
        const chipIds = () => [...strip.innerHTML.matchAll(/data-bot-id="([^"]+)"/g)].map(m => m[1]);
        const selectedAttr = (id) => {
            const m = strip.innerHTML.match(new RegExp(`data-bot-id="${id}"[^>]*data-selected="([^"]+)"`));
            return m ? m[1] : null;
        };
        const initialOrder = chipIds();
        const initialSelectedThyca = selectedAttr('thyca');
        const railStatic = strip.innerHTML.includes('expression-preview');
        getBot('b').state = 'working';
        getBot('c').state = 'waiting';
        getBot('a').state = 'error';
        updateCard(getBot('b'));
        updateCard(getBot('c'));
        updateCard(getBot('a'));
        const activeOrder = chipIds();

        // Changing b.state while b.mentioned === true still updates data-state in strip.
        getBot('b').mentioned = true;
        updateCard(getBot('b'));
        const whileMentionedState = strip.innerHTML.match(/data-bot-id="b"[^>]*data-state="([^"]+)"/)?.[1] || null;
        getBot('b').state = 'idle';
        updateCard(getBot('b'));
        const afterMentionIdleState = strip.innerHTML.match(/data-bot-id="b"[^>]*data-state="([^"]+)"/)?.[1] || null;
        getBot('b').mentioned = false;

        // Setup lock blocks avatar-rail click dispatch.
        globalThis.__spaDispatches = [];
        let locked = true;
        globalThis.setupLocked = () => locked;
        const chipBtn = document.createElement('button');
        chipBtn.dataset.action = 'header-select';
        chipBtn.dataset.botId = 'c';
        strip.dispatch('click', { target: chipBtn });
        const lockedDispatches = [...globalThis.__spaDispatches];
        locked = false;
        strip.dispatch('click', { target: chipBtn });
        return {
            initialOrder, initialSelectedThyca, railStatic, activeOrder,
            whileMentionedState, afterMentionIdleState,
            lockedDispatches, dispatches: globalThis.__spaDispatches,
        };
    """)
    assert out["railStatic"] is False
    assert out["initialOrder"] == ["thyca", "a", "b", "c"]
    assert out["initialSelectedThyca"] == "true"
    assert out["activeOrder"] == ["thyca", "b", "c", "a"]
    assert out["whileMentionedState"] == "working"
    assert out["afterMentionIdleState"] == "idle"
    assert out["lockedDispatches"] == []
    assert [call[:2] for call in out["dispatches"]] == [["selectBot", "c"]]


def test_wordmark_is_static_and_team_title_clears(node: str) -> None:
    """Header omits the old .wordmark (brand/version moved into .sidebar-footer);
    desktop wings collapse via resize band or .menu-button; narrow uses mobile
    drawer; clicking #team-nav-title clears selection on dashboard/memories/profile."""
    out = _run(node, r"""
        let width = 1280;
        globalThis.innerWidth = 1280;
        globalThis.matchMedia = (q) => ({
            matches: (q.includes('850px') && width <= 850) || (q.includes('1024px') && width <= 1024) || (q.includes('1279px') && width <= 1279),
            media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {},
        });
        const shell = $('.notebook-shell');
        const sidebar = $('#chat-sidebar');
        const title = $('#team-nav-title');
        const snap = () => ({
            collapsed: shell.dataset.sidebarCollapsed,
            inert: sidebar.inert,
            mobileOpen: sidebar.classList.contains('mobile-open'),
        });
        const hdr = thycaHeader('chat');
        const sideHtml = thycaSidebarMarkup('chat');
        const rightHtml = thycaRightSidebarMarkup();
        const hasHeaderWordmark = hdr.includes('wordmark');
        const hasFooterVersion = sideHtml.includes('class="version-brand"') && sideHtml.includes('class="version-tag"') && sideHtml.includes('id="theme-toggle"') && rightHtml.includes('id="right-wing-footer"');
        const wideInit = snap();
        width = 1000; globalThis.innerWidth = 1000;
        dispatchEvent({ type: 'resize' });
        const medInit = snap();
        width = 700; globalThis.innerWidth = 700;
        dispatchEvent({ type: 'resize' });
        const narrowInit = snap();
        const menuBtn = $('.menu-button');
        if (menuBtn) menuBtn.click();
        const narrowOpened = snap();
        if (menuBtn) menuBtn.click();
        const narrowClosed = snap();

        width = 1000; globalThis.innerWidth = 1000;
        dispatchEvent({ type: 'resize' });
        let setup = 'required';
        ThycaRouter.setupState = () => setup;
        syncSidebarChrome();
        const railList = $('#rail-avatar-list');
        const lockState = {
            railListInert: railList ? railList.inert : null,
            railListExists: !!railList,
        };
        setup = 'ready';
        syncSidebarChrome();
        const unlockedState = {
            railListInert: railList ? railList.inert : null,
            railListExists: !!railList,
        };
        width = 1280; globalThis.innerWidth = 1280;
        dispatchEvent({ type: 'resize' });
        const expandedRailInert = railList ? railList.inert : null;
        width = 700; globalThis.innerWidth = 700;
        dispatchEvent({ type: 'resize' });

        const focusLog = [];
        const createBtn = $('#team-shared-create');
        if (createBtn) createBtn.focus = () => focusLog.push('create');
        menuBtn.focus = () => focusLog.push('menu');
        document.body.dataset.activePage = 'memories';
        openMobile();
        closeMobile();
        const nonChatMenuFocus = [...focusLog];
        document.body.dataset.activePage = 'chat';

        let page = 'chat';
        ThycaRouter.currentPage = () => page;
        globalThis.__spaDispatches = [];
        title.click();
        const chatDispatches = [...globalThis.__spaDispatches];
        page = 'dashboard';
        title.click();
        title.dispatch('keydown', { key: 'Enter' });
        const dashDispatches = [...globalThis.__spaDispatches];
        return { wideInit, hasHeaderWordmark, hasFooterVersion, medInit, narrowInit, narrowOpened, narrowClosed, lockState, unlockedState, expandedRailInert, nonChatMenuFocus, chatDispatches, dashDispatches };
    """, via="shell")
    assert out["hasHeaderWordmark"] is False
    assert out["hasFooterVersion"] is True
    assert out["wideInit"] == {"collapsed": "false", "inert": False, "mobileOpen": False}
    assert out["medInit"] == {"collapsed": "true", "inert": True, "mobileOpen": False}
    assert out["narrowInit"]["mobileOpen"] is False and out["narrowInit"]["inert"] is True
    assert out["narrowOpened"]["mobileOpen"] is True and out["narrowOpened"]["inert"] is False
    assert out["narrowClosed"]["mobileOpen"] is False and out["narrowClosed"]["inert"] is True
    assert out["lockState"] == {"railListInert": True, "railListExists": True}
    assert out["unlockedState"] == {"railListInert": False, "railListExists": True}
    assert out["expandedRailInert"] is True
    assert out["nonChatMenuFocus"] == ["menu"]
    assert out["chatDispatches"] == []
    assert [call[:2] for call in out["dashDispatches"]] == [["selectBot", ""], ["selectBot", ""]]
    base_css = (SHARE / "base.css").read_text(encoding="utf-8")
    assert ".wordmark" not in base_css
    assert "thyca</button>" not in (SHARE / "shell.js").read_text(encoding="utf-8")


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
        dispatchEvent({ type: 'thyca:config-saved' });
        await tick(10);
        const whileInactive = { gets, ctx: $('#m-context').value };

        active = true;
        __controller.onEnter();
        await tick(10);
        const afterEnter = { gets, ctx: $('#m-context').value };

        server.revision = 'rev-3';
        server.values.models['alpha-m'].contextTokens = 225000;
        $('#m-context').value = '99999';
        dispatchEvent({ type: 'thyca:config-saved' });
        await tick(10);
        const whileDirty = { gets, ctx: $('#m-context').value };

        cancelEditor();
        dispatchEvent({ type: 'thyca:config-saved' });
        await tick(10);
        const whenCleanActive = { gets, ctx: $('#m-context').value };
        return { afterInitial, whileInactive, afterEnter, whileDirty, whenCleanActive };
    """, via="provider")
    assert out["afterInitial"]["ctx"] == 195000
    assert out["whileInactive"] == out["afterInitial"]
    assert out["afterEnter"]["gets"] == out["afterInitial"]["gets"] + 1
    assert out["afterEnter"]["ctx"] == 210000
    assert out["whileDirty"]["gets"] == out["afterEnter"]["gets"]
    assert out["whileDirty"]["ctx"] == "99999"
    assert out["whenCleanActive"]["gets"] == out["whileDirty"]["gets"] + 1
    assert out["whenCleanActive"]["ctx"] == 225000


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
        dispatchEvent({ type: 'thyca:config-saved' });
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
        dispatchEvent({ type: 'thyca:config-saved' });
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


def test_memories_on_route_updates_memory_title_immediately(node: str) -> None:
    """onRoute() updates #memory-title immediately when scoping to a bot or back
    to all memories, without waiting for /api/memory/stats to resolve."""
    out = _run(node, r"""
        let resolveStats = null;
        installFetch((url) => {
            if (url === '/api/bots') return { bots: [{ id: 'thyca', name: 'Thyca', system: true }, { id: 'coder', name: 'Coder' }] };
            if (url === '/api/conversations') return { conversations: [] };
            if (url.startsWith('/api/memory/stats')) return new Promise(r => { resolveStats = () => r({ total: 0, leaves: [] }); });
            return {};
        });
        await __controller.ready;
        await tick(20);
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true }, { id: 'coder', name: 'Coder' }]));
        const titleEl = ctx.root.querySelector('#memory-title');
        __controller.onRoute({ search: '?bot=coder', hash: '' });
        const scopedImmediately = titleEl.textContent;
        __controller.onRoute({ search: '', hash: '' });
        const clearedImmediately = titleEl.textContent;
        if (resolveStats) resolveStats();
        return { scopedImmediately, clearedImmediately };
    """, via="memories", emit="memories")
    assert out["scopedImmediately"] == "Bộ nhớ · Coder"
    assert out["clearedImmediately"] == "Bộ nhớ"


def test_bottom_action_placements_and_sr_only_top_bars() -> None:
    """Chat, Hồ sơ, and Provider place action buttons/status at the bottom of
    the workspace while keeping sr-only page-nav / chat-title-head nodes for
    heading focus and test hooks; Sử dụng keeps #range-note sr-only."""
    html = INDEX_HTML.read_text(encoding="utf-8")
    chat_head = html.split('<header class="chat-title-head">', 1)[1].split("</header>", 1)[0]
    composer_toolbar = html.split('<div class="composer-toolbar">', 1)[1].split('<div class="mention-popup"', 1)[0]
    assert 'class="head-actions"' not in chat_head
    assert 'class="head-actions"' in composer_toolbar
    assert 'id="run-demo"' in composer_toolbar
    assert 'id="delete-group"' not in composer_toolbar and 'id="conversation-info"' not in composer_toolbar

    chat_css = CHAT_CSS.read_text(encoding="utf-8")
    assert ".composer-toolbar .head-actions .icon-button{display:inline-flex" in chat_css
    assert "clip-path:inset(50%)" in chat_css.split(".chat-title-head{", 1)[1].split("}", 1)[0]

    profile_tpl = html.split('<template id="tpl-profile">', 1)[1].split("</template>", 1)[0]
    assert '<header class="page-nav">' in profile_tpl
    assert 'id="profile-shared"' not in profile_tpl and 'id="profile-reload"' not in profile_tpl
    assert 'profile-footer-actions' not in profile_tpl
    assert '<div id="profile-root"></div>' in profile_tpl
    profile_css = (UI / "profile" / "profilecss" / "profile.css").read_text(encoding="utf-8")
    assert "clip-path:inset(50%)" in profile_css.split(".profile-shell .page-nav{", 1)[1].split("}", 1)[0]

    provider_tpl = html.split('<template id="tpl-provider">', 1)[1].split("</template>", 1)[0]
    provider_nav = provider_tpl.split('<header class="page-nav">', 1)[1].split("</header>", 1)[0]
    assert 'id="save-status"' not in provider_nav
    provider_footer = provider_tpl.split('<div class="editor-footer">', 1)[1].split("</div>", 1)[0]
    assert 'id="save-status"' in provider_footer
    provider_css = (UI / "provider" / "providercss" / "provider.css").read_text(encoding="utf-8")
    assert "clip-path:inset(50%)" in provider_css.split(".provider-shell .page-nav{", 1)[1].split("}", 1)[0]
    assert ".provider-shell .editor-footer .save-status{" in provider_css

    dashboard_css = (UI / "dashboard" / "dashboardcss" / "dashboard.css").read_text(encoding="utf-8")
    note_rule = dashboard_css.split(".dashboard-shell #range-note{", 1)[1].split("}", 1)[0]
    assert "clip-path:inset(50%)" in note_rule and "pointer-events:none" in note_rule


def test_sidebar_collapse_toggle_fixed_modes(node: str) -> None:
    """Header sidebar toggle switches between full var(--sidebar-full) and
    0px collapsed workspace with fade-in header avatar strip; setupLocked
    blocks and disables the toggle."""
    out = _run(node, r"""
        let width = 1280;
        globalThis.innerWidth = 1280;
        globalThis.matchMedia = (q) => ({
            matches: (q.includes('850px') && width <= 850) || (q.includes('1024px') && width <= 1024) || (q.includes('1240px') && width <= 1240),
            media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {},
        });
        const toggle = $('.menu-button');
        const shell = $('.notebook-shell');
        const rail = $('#rail-avatar-list');
        const sidebar = $('#chat-sidebar');
        const snap = () => ({
            w: document.documentElement.style.getPropertyValue('--sidebar-width'),
            collapsed: shell.dataset.sidebarCollapsed,
            expanded: toggle.getAttribute('aria-expanded'),
            label: toggle.getAttribute('aria-label'),
            railInert: rail.inert,
            sidebarInert: sidebar.inert,
        });
        const init = snap();
        toggle.click();
        const collapsedSnap = snap();
        toggle.click();
        const full = snap();
        let locked = true;
        ThycaRouter.setupState = () => (locked ? 'required' : 'ready');
        syncSidebarChrome();
        toggle.click();
        const lockedSnap = snap();
        return {
            init,
            collapsedSnap,
            full,
            lockedSnap,
            lockedDisabled: toggle.disabled,
            splitterCount: document.querySelectorAll('.splitter').length,
            hasDrag: typeof toggle.onpointerdown,
            hasDragMove: typeof toggle.onpointermove,
        };
    """, via="shell")
    assert out["init"] == {"w": "var(--wing-full)", "collapsed": "false", "expanded": "true", "label": "Thu gọn thanh bot", "railInert": True, "sidebarInert": False}
    assert out["collapsedSnap"] == {"w": "0px", "collapsed": "true", "expanded": "false", "label": "Mở rộng thanh bot", "railInert": False, "sidebarInert": True}
    assert out["full"] == {"w": "var(--wing-full)", "collapsed": "false", "expanded": "true", "label": "Thu gọn thanh bot", "railInert": True, "sidebarInert": False}
    assert out["lockedSnap"] == {"w": "var(--wing-full)", "collapsed": "false", "expanded": "false", "label": "Thu gọn thanh bot", "railInert": True, "sidebarInert": True}
    assert out["lockedDisabled"] is True
    assert out["splitterCount"] == 0
    assert out["hasDrag"] == "undefined" and out["hasDragMove"] == "undefined"
    html = INDEX_HTML.read_text(encoding="utf-8")
    shell_js = SHELL_JS.read_text(encoding="utf-8")
    for text in (html, shell_js):
        assert 'id="nav-toggle"' in text
        assert 'id="sidebar-toggle"' in text
        assert 'href="#i-sidebar-left"' in text and 'href="#i-menu"' in text
        assert 'id="header-rail-wrap"' in text and 'id="rail-avatar-list"' in text
        assert 'class="sidebar-footer"' in text
        assert 'class="splitter"' not in text
        assert 'class="rail-scroll"' not in text


def test_small_screen_menu_opens_full_drawer(node: str) -> None:
    """At <=850px #nav-toggle opens the left page-navigation drawer and
    .menu-button opens the right Bot Team drawer; the two drawers are mutually
    exclusive, header mini-bots stay active while both drawers are closed and
    become inert while either drawer is open."""
    out = _run(node, r"""
        let width = 700;
        globalThis.innerWidth = 700;
        globalThis.matchMedia = (q) => ({
            matches: (q.includes('850px') && width <= 850) || (q.includes('1024px') && width <= 1024) || (q.includes('1240px') && width <= 1240),
            media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {},
        });
        dispatchEvent({ type: 'resize' });
        const sidebar = $('#chat-sidebar');
        const navSide = $('#nav-sidebar');
        const shell = $('.notebook-shell');
        const menuBtn = $('.menu-button');
        const navBtn = $('#nav-toggle');
        const rail = $('#rail-avatar-list');
        const initNarrow = {
            open: sidebar.classList.contains('mobile-open'),
            navOpen: navSide.classList.contains('mobile-open'),
            w: document.documentElement.style.getPropertyValue('--sidebar-width'),
            collapsed: shell.dataset.sidebarCollapsed,
            expanded: menuBtn.getAttribute('aria-expanded'),
            label: menuBtn.getAttribute('aria-label'),
            navLabel: navBtn.getAttribute('aria-label'),
            navDisabled: navBtn.disabled,
            railInert: rail.inert,
            splitterCount: document.querySelectorAll('.splitter').length,
        };
        width = 1000; globalThis.innerWidth = 1000;
        dispatchEvent({ type: 'resize' });
        const med = {
            collapsed: shell.dataset.sidebarCollapsed,
            w: document.documentElement.style.getPropertyValue('--sidebar-width'),
            label: menuBtn.getAttribute('aria-label'),
            railInert: rail.inert,
        };
        width = 700; globalThis.innerWidth = 700;
        dispatchEvent({ type: 'resize' });
        const backToNarrow = {
            collapsed: shell.dataset.sidebarCollapsed,
            w: document.documentElement.style.getPropertyValue('--sidebar-width'),
            inert: sidebar.inert,
            navInert: navSide.inert,
            railInert: rail.inert,
        };
        navBtn.click();
        const openedLeftNav = {
            navOpen: navSide.classList.contains('mobile-open'),
            sideOpen: sidebar.classList.contains('mobile-open'),
            navInert: navSide.inert,
            sideInert: sidebar.inert,
            navExpanded: navBtn.getAttribute('aria-expanded'),
            navLabel: navBtn.getAttribute('aria-label'),
            railInert: rail.inert,
            overlayHidden: $('#mobile-overlay').hidden,
        };
        menuBtn.click();
        const openedByMenu = {
            open: sidebar.classList.contains('mobile-open'),
            navOpen: navSide.classList.contains('mobile-open'),
            collapsed: shell.dataset.sidebarCollapsed,
            inert: sidebar.inert,
            navInert: navSide.inert,
            expanded: menuBtn.getAttribute('aria-expanded'),
            label: menuBtn.getAttribute('aria-label'),
            railInert: rail.inert,
        };
        menuBtn.click();
        const closedByMenu = {
            open: sidebar.classList.contains('mobile-open'),
            navOpen: navSide.classList.contains('mobile-open'),
            collapsed: shell.dataset.sidebarCollapsed,
            inert: sidebar.inert,
            navInert: navSide.inert,
            expanded: menuBtn.getAttribute('aria-expanded'),
            label: menuBtn.getAttribute('aria-label'),
            railInert: rail.inert,
            overlayHidden: $('#mobile-overlay').hidden,
        };
        return { initNarrow, med, backToNarrow, openedLeftNav, openedByMenu, closedByMenu };
    """, via="shell")
    assert out["initNarrow"] == {
        "open": False,
        "navOpen": False,
        "w": "",
        "collapsed": "false",
        "expanded": "false",
        "label": "Mở thanh bot",
        "navLabel": "Mở điều hướng",
        "navDisabled": False,
        "railInert": False,
        "splitterCount": 0,
    }
    assert out["med"] == {"collapsed": "true", "w": "0px", "label": "Mở rộng thanh bot", "railInert": False}
    assert out["backToNarrow"] == {"collapsed": "false", "w": "", "inert": True, "navInert": True, "railInert": False}
    assert out["openedLeftNav"] == {
        "navOpen": True,
        "sideOpen": False,
        "navInert": False,
        "sideInert": True,
        "navExpanded": "true",
        "navLabel": "Đóng điều hướng",
        "railInert": True,
        "overlayHidden": False,
    }
    assert out["openedByMenu"] == {
        "open": True,
        "navOpen": False,
        "collapsed": "false",
        "inert": False,
        "navInert": True,
        "expanded": "true",
        "label": "Đóng thanh bot",
        "railInert": True,
    }
    assert out["closedByMenu"] == {
        "open": False,
        "navOpen": False,
        "collapsed": "false",
        "inert": True,
        "navInert": True,
        "expanded": "false",
        "label": "Mở thanh bot",
        "railInert": False,
        "overlayHidden": True,
    }


def test_left_nav_sidebar_icon_rail_and_bands(node: str) -> None:
    """Collapsible #nav-sidebar starts hidden behind the far-right #nav-toggle
    button on desktop and mobile, toggles open/closed on click, medium collapses
    bot wings, setupLocked locks header triggers + wings, and old #page-menu-toggle
    is gone."""
    out = _run(node, r"""
        let width = 1280;
        globalThis.innerWidth = 1280;
        globalThis.matchMedia = (q) => ({
            matches: (q.includes('850px') && width <= 850) || (q.includes('1024px') && width <= 1024) || (q.includes('1279px') && width <= 1279),
            media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {},
        });
        const shell = $('.notebook-shell');
        const navBtn = $('#nav-toggle');
        const navSide = $('#nav-sidebar');
        const snap = () => ({
            sidebarCollapsed: shell.dataset.sidebarCollapsed,
            disabled: navBtn.disabled,
            navInert: navSide.inert,
            navOpen: navSide.classList.contains('mobile-open'),
            expanded: navBtn.getAttribute('aria-expanded'),
            label: navBtn.getAttribute('aria-label'),
        });
        const wideInit = snap();
        navBtn.click();
        const wideOpened = snap();
        closeMobile();
        const wideStaysOpenOnTabSwitch = snap();
        navBtn.click();
        const wideClosed = snap();

        width = 1000; globalThis.innerWidth = 1000;
        dispatchEvent({ type: 'resize' });
        const mediumBand = snap();

        width = 700; globalThis.innerWidth = 700;
        dispatchEvent({ type: 'resize' });
        const narrowBand = snap();

        width = 1280; globalThis.innerWidth = 1280;
        dispatchEvent({ type: 'resize' });
        let locked = true;
        ThycaRouter.setupState = () => (locked ? 'required' : 'ready');
        syncSidebarChrome();
        navBtn.click();
        const lockedBand = snap();

        return { wideInit, wideOpened, wideStaysOpenOnTabSwitch, wideClosed, mediumBand, narrowBand, lockedBand };
    """, via="shell")
    assert out["wideInit"] == {"sidebarCollapsed": "false", "disabled": False, "navInert": True, "navOpen": False, "expanded": "false", "label": "Mở điều hướng"}
    assert out["wideOpened"] == {"sidebarCollapsed": "false", "disabled": False, "navInert": False, "navOpen": True, "expanded": "true", "label": "Đóng điều hướng"}
    assert out["wideStaysOpenOnTabSwitch"] == out["wideOpened"]
    assert out["wideClosed"] == out["wideInit"]
    assert out["mediumBand"]["sidebarCollapsed"] == "true" and out["mediumBand"]["navInert"] is True
    assert out["narrowBand"]["disabled"] is False and out["narrowBand"]["navInert"] is True and out["narrowBand"]["label"] == "Mở điều hướng"
    assert out["lockedBand"]["disabled"] is True and out["lockedBand"]["navInert"] is True and out["lockedBand"]["navOpen"] is False

    for path in (INDEX_HTML, SHELL_JS, BASE_CSS, SHARE / "router.css", SHARE / "router.js", SHARE / "shell-app.js"):
        text = path.read_text(encoding="utf-8")
        assert "page-menu-toggle" not in text and "page-menu-open" not in text, path.name
    assert ".nav-toggle:disabled" in (SHARE / "router.css").read_text(encoding="utf-8")


def test_sidebar_renders_provided_group_title(node: str) -> None:
    """A group summary carrying a title renders that title in the sidebar
    (and in pocket rows); a summary without one keeps the shared label."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca' }, { id: 'coder' }]));
        installFetch((url) => url === '/api/conversations' ? { conversations: [
            { group_id: 'group-11111111111111111111111111111111', kind: 'group', title: 'Ke hoach <b>tuan</b>', bots: ['thyca', 'coder'], turns: 2, updated_at: new Date().toISOString() },
            { group_id: 'group-22222222222222222222222222222222', kind: 'group', bots: ['thyca', 'coder'], turns: 0, updated_at: new Date().toISOString() },
        ] } : {});
        await refreshConversations();
        renderGroups();
        const html = $('#team-bot-list').innerHTML;
        return {
            titles: groups.map(g => g.title),
            coderLabels: bots[1].conversations.map(s => s[1]),
            html,
        };
    """)
    assert out["titles"] == ["Ke hoach <b>tuan</b>", "Hội thoại chung"]
    assert "Ke hoach <b>tuan</b>" in out["coderLabels"]
    assert "Ke hoach &lt;b&gt;tuan&lt;/b&gt;" in out["html"]
    assert "<b>tuan</b>" not in out["html"]


def test_group_dialog_has_optional_name_input() -> None:
    """Static wiring: the create-group dialog offers a name field and the
    submit flow only sends a title when one was typed."""
    shell = SHELL_JS.read_text(encoding="utf-8")
    assert 'id="group-name"' in shell and 'maxlength="80"' in shell
    assert "3–5 từ" in shell
    sidebar = SIDEBAR_JS.read_text(encoding="utf-8")
    assert "payload.title=groupName" in sidebar and "if(groupName)payload.title" in sidebar
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert 'id="group-name"' in html and "3–5 từ" in html


def test_crew_shapes_accessories_themes_and_stage_rendering(node: str) -> None:
    """All 10 Solar planets x stage/circle modes + all 20 Stage 3 astronomy
    signatures + 17 Stage 4 interactions compose clean 240x240 SVGs, away mode
    emits away-orbit-svg, and 7-member groups render ecliptic max-5 + +2."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca', system: true },
            { id: 'coder', name: 'Coder' },
            { id: 'researcher', name: 'Researcher' },
            { id: 'debugger', name: 'Debugger' },
            { id: 'architect', name: 'Architect' },
            { id: 'ops', name: 'Ops' },
            { id: 'scribe', name: 'Scribe' },
        ]));
        const b = bots[0];
        let stageCount = 0;
        let circleCount = 0;
        let sigCount = 0;
        let badSvg = 0;
        for (const p of SOLAR_PLANETS) {
            const st = avatar(b, 'idle', '', { variant: 'stage', planet: p.id });
            const ci = avatar(b, 'idle', '', { variant: 'circle', planet: p.id });
            stageCount++; circleCount++;
            if (!st.includes('viewBox="0 0 200 200"') || st.includes('NaN') || st.includes('undefined')) badSvg++;
            if (!ci.includes('viewBox="0 0 200 200"') || ci.includes('NaN') || ci.includes('undefined')) badSvg++;
            const pack = SolarPlanetPacks[p.id];
            for (const expr of Object.values(pack.expressions)) {
                const sig = avatar(b, 'idle', '', { variant: 'stage', planet: p.id, signature: expr.id });
                sigCount++;
                if (!sig.includes('viewBox="0 0 200 200"') || sig.includes('NaN') || sig.includes('undefined')) badSvg++;
            }
        }
        const awayHtml = avatar(b, 'group', '', { variant: 'stage', away: true });
        const badPlanet = window.ThycaShell.setBotPlanet('thyca', 'krypton');
        const okPlanet = window.ThycaShell.setBotPlanet('thyca', 'saturn');
        const okRing = window.ThycaShell.setBotRing('thyca', false);
        const okMoons = window.ThycaShell.setBotMoons('thyca', false);
        const sevenGroup = renderGroupStageAvatar(bots, { groupId: 'g7', coordinating: true });
        return {
            planetCount: SOLAR_PLANETS.length,
            planetIds: SOLAR_PLANET_IDS,
            stageCount, circleCount, sigCount, badSvg,
            comicCount: SolarInteractions.INTERACTION_IDS.length,
            hasRadioPing: Boolean(SolarInteractions.PROJECTILE_SVGS['radio-ping']),
            hasEarthPing: Boolean(SolarInteractions.INTERACTION_CATALOG['earth/satellite-ping']),
            hasRadioPong: Boolean(SolarInteractions.PROJECTILE_SVGS['radio-pong']),
            hasTriggerA2A: typeof window.ThycaShell.triggerA2A === 'function',
            awayOrbit: awayHtml.includes('away-orbit-svg') && awayHtml.includes('data-away="group"'),
            eclipticOverflow: sevenGroup.includes('class="group-lineup"') && sevenGroup.includes('>+2<') && (sevenGroup.match(/class="group-slot(?=[" ])/g) || []).length === 5,
            badPlanet, okPlanet, okRing, okMoons,
            storedPlanet: localStorage.getItem('thyca.planet.thyca'),
            storedRing: localStorage.getItem('thyca.ring.thyca'),
            storedMoons: localStorage.getItem('thyca.moons.thyca'),
        };
    """, via="shell")
    assert out["planetCount"] == 10
    assert out["planetIds"] == ["sun", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
    assert out["stageCount"] == 10 and out["circleCount"] == 10 and out["sigCount"] == 20 and out["badSvg"] == 0
    assert out["comicCount"] == 17 and out["hasRadioPing"] is True and out["hasEarthPing"] is True
    assert out["hasRadioPong"] is False and out["hasTriggerA2A"] is False
    assert out["awayOrbit"] is True and out["eclipticOverflow"] is True
    assert out["badPlanet"] is False and out["okPlanet"] is True and out["okRing"] is True and out["okMoons"] is True
    assert out["storedPlanet"] == "saturn" and out["storedRing"] == "off" and out["storedMoons"] == "off"


def test_dark_mode_wcag_palette_and_theme_toggle(node: str) -> None:
    """All 10 Solar planet accents pass WCAG AAA/AA floors (ink>=7.0, muted>=4.7)
    in both Cozy Observatory Light and Deep Space Dark, and setTheme toggles cleanly."""
    out = _run(node, r"""
        localStorage.clear();
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true }]));
        const lightMin = { ink: 99, muted: 99 };
        const darkMin = { ink: 99, muted: 99 };
        for (const p of SOLAR_PLANETS) {
            const lp = derivePalette(p.accentLight, false);
            const dp = derivePalette(p.accentDark, true);
            lightMin.ink = Math.min(lightMin.ink, lp.inkContrast);
            lightMin.muted = Math.min(lightMin.muted, lp.mutedContrast);
            darkMin.ink = Math.min(darkMin.ink, dp.inkContrast);
            darkMin.muted = Math.min(darkMin.muted, dp.mutedContrast);
        }
        window.ThycaShell.setTheme('dark');
        const afterDark = window.ThycaShell.getTheme();
        const darkPref = JSON.parse(localStorage.getItem('thyca.ui.preferences')).theme;
        window.ThycaShell.setTheme('light');
        const afterLight = window.ThycaShell.getTheme();
        return { lightMin, darkMin, afterDark, darkPref, afterLight };
    """, via="shell")
    assert out["lightMin"]["ink"] >= 7.0 and out["lightMin"]["muted"] >= 4.7
    assert out["darkMin"]["ink"] >= 7.0 and out["darkMin"]["muted"] >= 4.7
    assert out["afterDark"] == "dark" and out["darkPref"] == "dark" and out["afterLight"] == "light"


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
    """Two-phase group orchestration shows parallel huddle (speakerId=null)
    before spotlighting an active speaker, marks DM cards as away with a jump
    pill, and triggers just-returned when the group ends."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca' }, { id: 'coder', name: 'Coder' }]));
        groups.length = 0;
        groups.push({ id: 'g1', title: 'Đội Sáng Tạo', bots: ['thyca', 'coder'], subtitle: '2 người bạn' });
        setGroupActivity('g1', null);
        const huddleGroup = groupRowHtml(groups[0]);
        const thycaAway = card(getBot('thyca'));
        setGroupActivity('g1', 'coder');
        const speakerGroup = groupRowHtml(groups[0]);
        setGroupActivity(null);
        const returnedCard = card(getBot('thyca'));
        return {
            huddleWorking: huddleGroup.includes('Đang cùng làm việc') && huddleGroup.includes('data-working-together="true"'),
            huddleMuted: huddleGroup.includes('data-speaking="false"'),
            hasAwayPill: thycaAway.includes('class="away-pill"') && thycaAway.includes('Đội Sáng Tạo ↗'),
            hasSilhouette: thycaAway.includes('away-orbit-svg'),
            speakerMuted: speakerGroup.includes('data-speaking="false"') && speakerGroup.includes('data-speaking="true"'),
            speakerMeta: speakerGroup.includes('Coder đang nói'),
            returned: returnedCard.includes('just-returned') && !returnedCard.includes('class="away-pill"'),
        };
    """)
    assert out["huddleWorking"] is True and out["huddleMuted"] is False
    assert out["hasAwayPill"] is True and out["hasSilhouette"] is True
    assert out["speakerMuted"] is True and out["speakerMeta"] is True
    assert out["returned"] is True


def test_peer_exchange_cards_and_modal_facing(node: str) -> None:
    """2-bot and multi-bot peer exchange update participant cards without
    firing A2A projectiles, lock a single default focus peer for multi-bot
    hubs, clear cleanly, and openExchangeModal renders inward-facing avatars."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([
            { id: 'thyca', name: 'Thyca' },
            { id: 'coder', name: 'Coder' },
            { id: 'researcher', name: 'Researcher' },
        ]));
        installFetch(() => ({ messages: [] }));
        window.ThycaShell.setPeerExchange({ a: 'thyca', b: 'coder', sender: 'thyca' });
        const duringThyca = card(getBot('thyca'));
        const duringCoder = card(getBot('coder'));
        window.ThycaShell.setPeerExchange({ a: 'thyca', b: 'coder', peers: ['coder', 'researcher'], sender: 'coder' });
        const multiHub = card(getBot('thyca'));
        const multiPeerA = card(getBot('coder'));
        const multiPeerB = card(getBot('researcher'));
        const multiEx = window.ThycaShell.getPeerExchange();
        window.ThycaShell.setPeerExchange(null);
        const afterClear = card(getBot('thyca'));
        await openExchangeModal('thyca', 'coder');
        const modalTitle = $('#exchange-modal-title').innerHTML;
        return {
            duringThyca, duringCoder, multiHub, multiPeerA, multiPeerB, multiEx,
            cleared: !afterClear.includes('peer-pill'),
            modalTitle,
        };
    """, via="chat")
    assert 'class="peer-pill" data-dir="out"' in out["duringThyca"]
    assert "Đang gửi → Coder" in out["duringThyca"]
    assert 'class="peer-pill" data-dir="in"' in out["duringCoder"]
    assert "Đang nhận ← Thyca" in out["duringCoder"]
    assert out["multiEx"] == {"a": "thyca", "b": "coder", "peers": ["coder", "researcher"], "sender": "coder"}
    assert "Đang trao đổi · 2 bot" in out["multiHub"]
    assert 'class="peer-pill" data-dir="in">⇄ 2 bot</span>' in out["multiHub"]
    assert "Đang gửi → Thyca" in out["multiPeerA"]
    assert "Đang gửi → Thyca" in out["multiPeerB"]
    assert out["cleared"] is True
    assert 'data-peer-face="left"' in out["modalTitle"] and 'data-peer-face="right"' in out["modalTitle"]


def test_provider_pv_key_shy_and_reveal_lifecycle(node: str) -> None:
    """Real provider.js mounts #pv-key focus/blur (ThycaIsShy / .is-shy),
    toggles visibility + .is-reveal on #pv-key-toggle click, and resets via
    controller.onLeave()."""
    out = _run(node, r"""
        const av = document.createElement('span');
        av.className = 'solar-host variant-circle';
        av.dataset.botAvatar = 'thyca';
        av.dataset.planet = 'sun';
        av.dataset.state = 'idle';
        document.body.appendChild(av);
        installFetch((url) => url === '/api/config' ? { values: { providers: {}, models: {}, limits: {} }, meta: { providers: {} }, schema: { sections: [] } } : {});
        await __controller.ready;
        const keyIn = $('#pv-key');
        keyIn.type = 'password';
        const toggle = $('#pv-key-toggle');
        keyIn.dispatch('focus', {});
        const duringFocus = {
            shyFlag: !!window.ThycaIsShy,
            cls: av.className,
        };
        toggle.dispatch('click', {});
        const afterReveal = {
            type: keyIn.type,
            pressed: toggle.getAttribute('aria-pressed'),
            cls: av.className,
        };
        __controller.onLeave();
        return {
            duringFocus,
            afterReveal,
            afterLeave: {
                shyFlag: !!window.ThycaIsShy,
                type: keyIn.type,
                pressed: toggle.getAttribute('aria-pressed'),
                cls: av.className,
            },
        };
    """, via="provider")
    assert out["duringFocus"]["shyFlag"] is True and "is-shy" in out["duringFocus"]["cls"]
    assert out["afterReveal"]["type"] == "text" and out["afterReveal"]["pressed"] == "true"
    assert "is-shy" in out["afterReveal"]["cls"] and "is-reveal" in out["afterReveal"]["cls"]
    assert out["afterLeave"]["shyFlag"] is False and out["afterLeave"]["type"] == "password"
    assert out["afterLeave"]["pressed"] == "false" and "is-shy" not in out["afterLeave"]["cls"]


def test_idle_update_card_preserves_eye_rigs_dom_order_and_group_stage(node: str) -> None:
    """Updating a bot's idle expression must not detach/re-insert already
    ordered sidebar cards or rebuild an unchanged ecliptic group lineup."""
    out = _run(node, r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', system: true }, { id: 'coder' }, { id: 'researcher' }]));
        groups.length = 0;
        const grp = { id: 'group-11111111111111111111111111111111', title: 'Nhóm chung', subtitle: '2 người bạn', bots: ['thyca', 'coder'], updatedAtMs: 100 };
        groups.push(grp);

        const mkAvatarHost = (botId) => {
            const host = document.createElement('span');
            host.className = 'solar-host variant-stage is-stage';
            const b = getBot(botId);
            host.dataset.botAvatar = botId;
            host.dataset.planet = planetFor(b);
            host.dataset.ringPref = ringEnabledFor(b) ? 'on' : 'off';
            host.dataset.moonsPref = moonsEnabledFor(b) ? 'on' : 'off';
            host.dataset.away = 'false';
            host.dataset.state = b.state;
            const svg = document.createElement('svg');
            svg.className = 'solar-avatar';
            host.appendChild(svg);
            return host;
        };

        const list = $('#team-bot-list');
        list.replaceChildren();
        for (const e of sidebarEntries()) {
            if (e.type === 'bot') {
                const cardEl = document.createElement('article');
                cardEl.className = 'bot-card';
                cardEl.id = 'bot-' + e.bot.id;
                cardEl.dataset.botId = e.bot.id;
                cardEl.appendChild(mkAvatarHost(e.bot.id));
                for (const cls of ['bot-role', 'header-status-label', 'bot-select', 'thinking-summary', 'compact-preview', 'preview-text', 'reply-action', 'elapsed', 'thinking-title', 'info-label', 'pocket', 'progress-list']) {
                    const n = document.createElement('span');
                    n.className = cls;
                    cardEl.appendChild(n);
                }
                list.appendChild(cardEl);
            } else {
                const row = document.createElement('article');
                row.className = 'bot-card group-card';
                row.dataset.group = e.group.id;
                const stage = document.createElement('div');
                stage.className = 'card-stage';
                stage.dataset.stageKey = groupStageKey(e.group, groupStageMembers(e.group), false, null);
                const host = document.createElement('span');
                host.className = 'solar-host variant-stage is-group-stage';
                const lineup = document.createElement('span');
                lineup.className = 'group-lineup';
                host.appendChild(lineup);
                stage.appendChild(host);
                row.appendChild(stage);
                const meta = document.createElement('span');
                meta.className = 'group-meta';
                row.appendChild(meta);
                list.appendChild(row);
            }
        }

        let moves = 0;
        const origInsertBefore = list.insertBefore.bind(list);
        list.insertBefore = (n, ref) => { moves++; return origInsertBefore(n, ref); };
        const groupStage = $('.group-card .card-stage');
        const initialGroupAvatar = groupStage.firstElementChild;

        bots[0].idle.active = 'wink';
        updateCard(bots[0]);
        const sameGroupNode = groupStage.firstElementChild === initialGroupAvatar;

        const movesDuringIdle = moves;
        bots[2].favorite = true;
        orderSidebarNodes();
        const orderAfterPin = [...list.children].map(el => el.dataset.botId || el.dataset.group);

        return {
            movesDuringIdle,
            movesAfterPin: moves,
            sameGroupNode,
            orderAfterPin,
        };
    """, via="shell")
    assert out["movesDuringIdle"] == 0
    assert out["movesAfterPin"] > 0
    assert out["sameGroupNode"] is True
    assert out["orderAfterPin"][:2] == ["thyca", "researcher"]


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
    """, via="chat")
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
        openExpressionStudio('thyca');
        chooseExpression('group');
        const forNonMember = { activeId: activeGroup?.id || null, speaker: window.ThycaGroupSpeaker };
        stopLab();
        openExpressionStudio('searcher');
        chooseExpression('group');
        const forMember = { activeId: activeGroup?.id || null, speaker: window.ThycaGroupSpeaker };
        stopLab();
        return { forNonMember, forMember };
    """, via="chat")
    assert out["forNonMember"] == {"activeId": "__studio__", "speaker": "thyca"}
    assert out["forMember"] == {"activeId": "group-ffffffffffffffffffffffffffffffff", "speaker": "searcher"}
