/** A small DOM for WebUI tests without a browser. It parses the real index.html, keeps real nodes, runs real events, and leaves layout and drawing out. */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const PAGE = path.join(ROOT, 'thyca/webui/ui/chat/index.html');

const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', nbsp: '\u00a0' };
const decode = text => String(text).replace(/&(?:#(\d+)|(amp|lt|gt|quot|nbsp));/g, (_, code, name) => (code ? String.fromCodePoint(Number(code)) : ENTITIES[name]));
const escapeText = text => String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const escapeValue = text => String(text).replace(/&/g, '&amp;').replace(/"/g, '&quot;');
const dashed = name => (name.startsWith('--') ? name : name.replace(/[A-Z]/g, letter => '-' + letter.toLowerCase()));

const VOID = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr']);
const RAW = new Set(['script', 'style', 'title', 'textarea']);

const WORD = /\[([\w-]+)(?:([~|^$*]?=)(?:"([^"]*)"|'([^']*)'|([^\]]*)))?\]|:([\w-]+)(?:\(((?:[^()]|\([^()]*\))*)\))?|([#.])([\w-]+)|([\w-]+|\*)/g;
const COMPARE = {
  '=': (got, want) => got === want,
  '~=': (got, want) => got.split(/\s+/).includes(want),
  '|=': (got, want) => got === want || got.startsWith(want + '-'),
  '^=': (got, want) => got.startsWith(want),
  '$=': (got, want) => got.endsWith(want),
  '*=': (got, want) => got.includes(want),
};
const PSEUDO = {
  not: (el, inner, scope) => !matches(el, inner, scope),
  is: (el, inner, scope) => matches(el, inner, scope),
  scope: (el, _, scope) => el === scope,
  checked: el => el.checked || el.selected,
  disabled: el => el.disabled,
  empty: el => !el.childNodes.length,
  'first-child': el => el.parentNode?.firstElementChild === el,
  'last-child': el => el.parentNode?.lastElementChild === el,
  'focus-visible': el => el === document.activeElement,
};

const parsed = new Map();
function chainsOf(selector) {
  if (parsed.has(selector)) return parsed.get(selector);
  const chains = [[]];
  let word = '', link = ' ', depth = 0, quote = '';
  const flush = () => { if (word) { chains.at(-1).push({ link, word }); word = ''; link = ' '; } };
  for (const letter of selector.trim()) {
    if (quote) { word += letter; if (letter === quote) quote = ''; continue; }
    if (letter === '"' || letter === "'") quote = letter;
    if (letter === '(' || letter === '[') depth++;
    if (letter === ')' || letter === ']') depth--;
    if (depth || quote || !/[\s>+~,]/.test(letter)) { word += letter; continue; }
    flush();
    if (letter === ',') { chains.push([]); link = ' '; }
    else if (!/\s/.test(letter)) link = letter;
  }
  flush();
  parsed.set(selector, chains);
  return chains;
}
function fits(el, word, scope) {
  if (!(el instanceof El) || el.tag.startsWith('#')) return false;
  return [...word.matchAll(WORD)].every(([, attr, sign, quoted, single, bare, pseudo, inner, kind, name, tag]) => {
    if (attr) { const got = el.getAttribute(attr); return got !== null && (!sign || COMPARE[sign](got, quoted ?? single ?? bare)); }
    if (pseudo) { if (!PSEUDO[pseudo]) throw new Error(`selector not supported here: ${word}`); return PSEUDO[pseudo](el, inner, scope); }
    if (kind) return kind === '#' ? el.id === name : el.classList.contains(name);
    return tag === '*' || el.tag === tag.toLowerCase();
  });
}
function follows(el, chain, at, scope) {
  if (!fits(el, chain[at].word, scope)) return false;
  if (!at) return true;
  const { link } = chain[at];
  if (link === '>') return follows(el.parentNode, chain, at - 1, scope);
  if (link === '+') return follows(el.previousElementSibling, chain, at - 1, scope);
  const next = node => (link === '~' ? node.previousElementSibling : node.parentNode);
  for (let node = next(el); node; node = next(node)) if (follows(node, chain, at - 1, scope)) return true;
  return false;
}
const matches = (el, selector, scope = el) => chainsOf(selector).some(chain => follows(el, chain, chain.length - 1, scope));

export function qsa(root, selector) {
  const found = [];
  (function walk(node) { node.children.forEach(child => { if (matches(child, selector, root)) found.push(child); walk(child); }); })(root);
  return found;
}

/** An event. `fire` on a node makes the kind a person causes: it bubbles unless browsers keep that type on its target. */
class FakeEvent {
  constructor(type, init = {}) {
    Object.assign(this, { type, bubbles: false, detail: null, defaultPrevented: false, target: null, currentTarget: null, results: [] }, init);
  }
  preventDefault() { this.defaultPrevented = true; }
  stopPropagation() { this.stopped = true; }
  stopImmediatePropagation() { this.stopped = this.halted = true; }
}
const STAYS = new Set(['focus', 'blur', 'close', 'cancel', 'toggle', 'scroll', 'load', 'error', 'mouseenter', 'mouseleave', 'pointerenter', 'pointerleave']);

class Target {
  #listeners = new Map();
  addEventListener(type, run, options) {
    const list = this.#listeners.get(type) || this.#listeners.set(type, []).get(type);
    if (!list.some(item => item.run === run)) list.push({ run, once: Boolean(options?.once) });
  }
  removeEventListener(type, run) {
    this.#listeners.set(type, (this.#listeners.get(type) || []).filter(item => item.run !== run));
  }
  hear(event) {
    event.currentTarget = this;
    const own = this[`on${event.type}`];
    if (typeof own === 'function') event.results.push(own.call(this, event));
    for (const { run, once } of [...(this.#listeners.get(event.type) || [])]) {
      if (event.halted) return;
      if (once) this.removeEventListener(event.type, run);
      event.results.push(typeof run === 'function' ? run.call(this, event) : run.handleEvent(event));
    }
  }
  dispatchEvent(event) {
    event.target ??= this;
    for (let at = this; at; at = event.bubbles && !event.stopped ? at.parentNode || (at === globalThis.document ? page : null) : null) at.hear(event);
    return !event.defaultPrevented;
  }
  /** Sends an event the way a person would cause it and returns it; `results` holds what the handlers returned, so a test can await them. */
  fire(type, init = {}) {
    const event = new FakeEvent(type, { bubbles: !STAYS.has(type), ...init });
    this.dispatchEvent(event);
    return event;
  }
}
/** The window as an event target. */
export const page = new Target();

export class TextNode {
  constructor(text) { this.tag = '#text'; this.text = String(text); this.parentNode = null; }
  get textContent() { return this.text; }
  set textContent(text) { this.text = String(text); }
  get outerHTML() { return this.parentNode && RAW.has(this.parentNode.tag) ? this.text : escapeText(this.text); }
  cloneNode() { return new TextNode(this.text); }
  remove() { detach(this); }
}
function detach(node) {
  if (node.parentNode) node.parentNode.childNodes = node.parentNode.childNodes.filter(item => item !== node);
  node.parentNode = null;
}

function styleSheet() {
  const rules = new Map();
  const own = {
    setProperty(name, value) { if (value === '' || value == null) rules.delete(name); else rules.set(name, String(value)); },
    getPropertyValue: name => rules.get(name) ?? '',
    removeProperty(name) { rules.delete(name); },
    get cssText() { return [...rules].map(([name, value]) => `${name}:${value}`).join(';'); },
    set cssText(text) {
      rules.clear();
      String(text).split(';').forEach(part => { const at = part.indexOf(':'); if (at > 0) rules.set(part.slice(0, at).trim(), part.slice(at + 1).trim()); });
    },
  };
  return new Proxy(own, {
    get: (target, name) => (name in target ? target[name] : rules.get(dashed(String(name))) ?? ''),
    set(target, name, value) { if (name === 'cssText') target.cssText = value; else target.setProperty(dashed(name), value); return true; },
  });
}

const blankInk = new Proxy(function () {}, { get: () => blankInk, set: () => true, apply: () => blankInk });
export class El extends Target {
  constructor(name = 'div') {
    super();
    Object.assign(this, { tag: String(name).toLowerCase(), name$: String(name), attrs: {}, childNodes: [], parentNode: null, style: styleSheet(), scrollTop: 0, scrollHeight: 0, clientHeight: 0, clientWidth: 0, scrollWidth: 0, files: [], animations: [], popoverOpen: false, box: { x: 0, y: 0, width: 0, height: 0 } });
    const keyOf = key => 'data-' + dashed(String(key));
    this.dataset = new Proxy(this.attrs, {
      get: (attrs, key) => attrs[keyOf(key)],
      set: (_, key, value) => { this.setAttribute(keyOf(key), value); return true; },
      has: (attrs, key) => keyOf(key) in attrs,
      deleteProperty: (attrs, key) => { delete attrs[keyOf(key)]; return true; },
    });
    if (this.tag === 'template') this.content = new El('#fragment');
  }
  get tagName() { return this.tag.toUpperCase(); }
  get nodeType() { return this.tag === '#document' ? 9 : this.tag === '#fragment' ? 11 : 1; }

  getAttribute(name) { return name === 'style' ? this.style.cssText || null : this.attrs[name] ?? null; }
  setAttribute(name, value) {
    this.attrs[name] = String(value);
    if (name === 'style') this.style.cssText = value;
  }
  get attributes() { return Object.entries(this.attrs).map(([name, value]) => ({ name, value })); }
  hasAttribute(name) { return this.getAttribute(name) !== null; }
  removeAttribute(name) { delete this.attrs[name]; if (name === 'style') this.style.cssText = ''; }
  toggleAttribute(name, force = !this.hasAttribute(name)) {
    if (force) this.setAttribute(name, ''); else this.removeAttribute(name);
    return Boolean(force);
  }
  get className() { return this.attrs.class ?? ''; }
  set className(value) { this.attrs.class = String(value); }
  get classList() {
    const list = () => this.className.split(/\s+/).filter(Boolean), write = names => { this.className = [...new Set(names)].join(' '); };
    return {
      contains: name => list().includes(name),
      add: (...names) => write([...list(), ...names]),
      remove: (...names) => write(list().filter(name => !names.includes(name))),
      toggle: (name, force = !list().includes(name)) => { write(force ? [...list(), name] : list().filter(item => item !== name)); return Boolean(force); },
    };
  }
  get tabIndex() { return Number(this.attrs.tabindex ?? (['a', 'button', 'input', 'select', 'textarea', 'summary'].includes(this.tag) ? 0 : -1)); }
  set tabIndex(value) { this.setAttribute('tabindex', value); }
  get type() { return this.attrs.type ?? { button: 'submit', input: 'text' }[this.tag] ?? ''; }
  set type(value) { this.setAttribute('type', value); }
  get checked() { return this.checked$ ?? 'checked' in this.attrs; }
  set checked(value) { this.checked$ = Boolean(value); }
  get selected() { return this.selected$ ?? 'selected' in this.attrs; }
  set selected(value) { this.selected$ = Boolean(value); }
  get options() { return qsa(this, 'option'); }
  get value() {
    if (this.tag === 'select') return this.unpicked$ ? '' : (this.options.findLast(item => item.selected) ?? this.options.find(item => !item.disabled))?.value ?? '';
    if (this.tag === 'option') return this.attrs.value ?? this.textContent;
    return this.value$ ?? (this.tag === 'textarea' ? this.textContent : this.attrs.value ?? '');
  }
  set value(value) {
    const text = value == null ? '' : String(value);
    if (this.tag === 'option') { this.setAttribute('value', text); return; }
    if (this.tag !== 'select') { this.value$ = text; return; }
    this.options.forEach(item => { item.selected = item.value === text; });
    this.unpicked$ = !this.options.some(item => item.selected);
  }
  get validity() { return { valid: !this.required || Boolean(this.value) }; }
  get form() { return this.closest('form'); }

  get children() { return this.childNodes.filter(node => node instanceof El); }
  get firstElementChild() { return this.children[0] ?? null; }
  get lastElementChild() { return this.children.at(-1) ?? null; }
  get firstChild() { return this.childNodes[0] ?? null; }
  get childElementCount() { return this.children.length; }
  get parentElement() { return this.parentNode instanceof El && !this.parentNode.tag.startsWith('#') ? this.parentNode : null; }
  get nextElementSibling() { const row = this.parentNode?.children ?? []; return row[row.indexOf(this) + 1] ?? null; }
  get previousElementSibling() { const row = this.parentNode?.children ?? []; return row[row.indexOf(this) - 1] ?? null; }
  get isConnected() { return Boolean(globalThis.document?.contains(this)); }

  get textContent() { return this.childNodes.map(node => node.textContent).join(''); }
  set textContent(text) { this.replaceChildren(...(text == null || text === '' ? [] : [String(text)])); }
  get innerText() { return this.textContent; }
  set outerHTML(html) { this.replaceWith(...parseHTML(html).childNodes); }
  get innerHTML() { return (this.content ?? this).childNodes.map(node => node.outerHTML).join(''); }
  set innerHTML(html) { (this.content ?? this).replaceChildren(...parseHTML(html).childNodes); }
  get outerHTML() {
    const names = Object.keys(this.attrs).concat(!('style' in this.attrs) && this.style.cssText ? 'style' : []);
    const attrs = names.map(name => { const value = this.getAttribute(name) ?? ''; return value === '' ? ` ${name}` : ` ${name}="${escapeValue(value)}"`; }).join('');
    return VOID.has(this.tag) ? `<${this.name$}${attrs}>` : `<${this.name$}${attrs}>${this.innerHTML}</${this.name$}>`;
  }

  insertAt(index, nodes) {
    const anchor = this.childNodes[index], list = nodes.flatMap(node => (node instanceof El && node.tag === '#fragment' ? [...node.childNodes] : typeof node === 'object' ? node : new TextNode(node)));
    list.forEach(detach);
    const at = anchor && this.childNodes.includes(anchor) ? this.childNodes.indexOf(anchor) : this.childNodes.length;
    this.childNodes = [...this.childNodes.slice(0, at), ...list, ...this.childNodes.slice(at)];
    list.forEach(node => { node.parentNode = this; });
  }
  append(...nodes) { this.insertAt(this.childNodes.length, nodes); }
  prepend(...nodes) { this.insertAt(0, nodes); }
  appendChild(node) { this.append(node); return node; }
  insertBefore(node, before) { if (node !== before) this.insertAt(before ? this.childNodes.indexOf(before) : this.childNodes.length, [node]); return node; }
  before(...nodes) { this.parentNode?.insertAt(this.parentNode.childNodes.indexOf(this), nodes); }
  after(...nodes) { this.parentNode?.insertAt(this.parentNode.childNodes.indexOf(this) + 1, nodes); }
  replaceWith(...nodes) { this.after(...nodes); this.remove(); }
  replaceChildren(...nodes) { this.childNodes.forEach(node => { node.parentNode = null; }); this.childNodes = []; this.append(...nodes); }
  removeChild(node) { detach(node); return node; }
  remove() { detach(this); }
  insertAdjacentHTML(where, html) {
    const nodes = [...parseHTML(html).childNodes];
    ({ beforebegin: () => this.before(...nodes), afterbegin: () => this.prepend(...nodes), beforeend: () => this.append(...nodes), afterend: () => this.after(...nodes) })[where]();
  }
  cloneNode(deep = false) {
    const copy = new El(this.name$);
    Object.entries(this.attrs).forEach(([name, value]) => copy.setAttribute(name, value));
    if (deep) copy.append(...this.childNodes.map(node => node.cloneNode(true)));
    if (deep && this.content) copy.content = this.content.cloneNode(true);
    return copy;
  }

  querySelector(selector) { return qsa(this, selector)[0] ?? null; }
  querySelectorAll(selector) { return qsa(this, selector); }
  matches(selector) { return matches(this, selector); }
  closest(selector) { let node = this; while (node && !matches(node, selector)) node = node.parentNode; return node; }
  contains(node) { while (node && node !== this) node = node.parentNode; return Boolean(node); }

  click(init = {}) {
    if (this.closest('[disabled]')) return null;
    const box = this.tag === 'input' && ['checkbox', 'radio'].includes(this.type);
    if (box) this.checked = this.type === 'radio' || !this.checked;
    const event = this.fire('click', { detail: 0, ...init });
    if (box) { this.fire('input'); this.fire('change'); }
    if (event.defaultPrevented) return event;
    const button = this.closest('button'), summary = this.closest('summary');
    if (button?.type === 'submit') button.form?.requestSubmit(button);
    if (button?.hasAttribute('popovertarget')) document.getElementById(button.getAttribute('popovertarget')).togglePopover();
    if (summary) { summary.parentNode.open = !summary.parentNode.open; summary.parentNode.fire('toggle'); }
    return event;
  }
  focus() {
    if (this.disabled || document.activeElement === this) return;
    document.activeElement.blur();
    document.activeElement = this;
    this.fire('focus');
    this.fire('focusin');
  }
  blur() {
    if (this === document.body || document.activeElement !== this) return;
    document.activeElement = document.body;
    this.fire('blur');
    this.fire('focusout');
  }
  requestSubmit(submitter = null) { return this.fire('submit', { submitter }); }
  reset() {
    qsa(this, 'input,textarea,select,option').forEach(field => { delete field.value$; delete field.checked$; delete field.selected$; delete field.unpicked$; });
    this.fire('reset');
  }
  showModal() { this.open = true; }
  close() { if (!this.open) return; this.open = false; this.fire('close'); }
  togglePopover(force = !this.popoverOpen) { this.popoverOpen = Boolean(force); this.fire('toggle', { newState: force ? 'open' : 'closed' }); }
  showPopover() { this.togglePopover(true); }
  hidePopover() { this.togglePopover(false); }

  getBoundingClientRect() { const { x, y, width, height } = this.box; return { x, y, width, height, left: x, top: y, right: x + width, bottom: y + height }; }
  get offsetWidth() { return this.box.width; }
  get offsetHeight() { return this.box.height; }
  get offsetLeft() { return this.box.x; }
  get offsetTop() { return this.box.y; }
  scrollIntoView() {}
  scrollTo() {}
  setPointerCapture() {}
  releasePointerCapture() {}
  setSelectionRange() {}
  getAnimations() { return []; }
  getContext() { return blankInk; }
  animate(frames, options) {
    const run = { frames, options, onfinish: null, cancelled: false, cancel() { run.cancelled = true; } };
    this.animations.push(run);
    return run;
  }
}
Object.entries({ id: 'id', title: 'title', name: 'name', placeholder: 'placeholder', href: 'href', src: 'src', rel: 'rel', htmlFor: 'for' })
  .forEach(([key, attr]) => Object.defineProperty(El.prototype, key, { get() { return this.attrs[attr] ?? ''; }, set(value) { this.setAttribute(attr, value); } }));
['hidden', 'disabled', 'open', 'inert', 'required', 'multiple']
  .forEach(key => Object.defineProperty(El.prototype, key, { get() { return key in this.attrs; }, set(value) { this.toggleAttribute(key, Boolean(value)); } }));

export function parseHTML(html) {
  const text = String(html), root = new El('#fragment'), stack = [root], TAG = /<!--[\s\S]*?-->|<!(?:[^>]*)>|<\/([\w:-]+)\s*>|<([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^'">])*)>/g;
  const add = node => { const at = stack.at(-1); (at.content ?? at).append(node); };
  let from = 0, tag;
  while ((tag = TAG.exec(text))) {
    if (tag.index > from) add(new TextNode(decode(text.slice(from, tag.index))));
    from = TAG.lastIndex;
    const [, closed, opened, inside] = tag;
    if (closed) {
      const at = stack.findLastIndex(node => node.tag === closed.toLowerCase());
      if (at > 0) stack.length = at;
      continue;
    }
    if (!opened) continue;
    const el = new El(opened), bare = inside.replace(/\/\s*$/, '');
    for (const [, name, quoted, single, plain] of bare.matchAll(/([^\s=/"']+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"']+)))?/g)) el.setAttribute(name, decode(quoted ?? single ?? plain ?? ''));
    add(el);
    if (RAW.has(el.tag)) {
      const end = text.toLowerCase().indexOf(`</${el.tag}`, from), body = text.slice(from, end < 0 ? text.length : end);
      if (body) el.append(new TextNode(el.tag === 'textarea' || el.tag === 'title' ? decode(body) : body));
      from = TAG.lastIndex = end < 0 ? text.length : text.indexOf('>', end) + 1;
    } else if (!VOID.has(el.tag) && bare === inside) stack.push(el);
  }
  if (from < text.length) add(new TextNode(decode(text.slice(from))));
  return root;
}

function storage() {
  const items = new Map();
  return { getItem: key => items.get(String(key)) ?? null, setItem(key, value) { items.set(String(key), String(value)); }, removeItem(key) { items.delete(String(key)); }, clear() { items.clear(); }, entries: () => [...items] };
}
/** Keeps the callback and the targets, so a test can report a change by hand with `cb`. */
const watcher = () => class { static made = []; constructor(cb) { this.cb = cb; this.targets = new Set(); this.constructor.made.push(this); } observe(el) { this.targets.add(el); } unobserve(el) { this.targets.delete(el); } disconnect() { this.targets.clear(); } };

export const sleep = (ms = 0) => new Promise(resolve => { wait(resolve, ms); });
const { setTimeout: wait, setInterval: repeat } = globalThis;

export function installDom(file = PAGE) {
  const doc = new El('#document');
  doc.append(...parseHTML(fs.readFileSync(file, 'utf8')).childNodes);
  Object.assign(doc, {
    documentElement: doc.querySelector('html'), body: doc.querySelector('body'), head: doc.querySelector('head'),
    hidden$: false, readyState: 'complete', visibilityState: 'visible',
    createElement: name => new El(name), createElementNS: (_space, name) => new El(name), createTextNode: text => new TextNode(text), createDocumentFragment: () => new El('#fragment'),
    getElementById: id => qsa(doc, `#${id}`)[0] ?? null,
  });
  Object.defineProperty(doc, 'hidden', { get: () => doc.hidden$, set(value) { doc.hidden$ = Boolean(value); } });
  Object.defineProperty(doc, 'title', { get: () => doc.querySelector('title').textContent, set(text) { doc.querySelector('title').textContent = text; } });
  doc.activeElement = doc.body;
  Object.assign(globalThis, {
    document: doc, window: globalThis, HTMLElement: El, Event: FakeEvent, CustomEvent: FakeEvent,
    localStorage: storage(), sessionStorage: storage(),
    location: { href: 'http://localhost/ui/chat/index.html', origin: 'http://localhost', pathname: '/ui/chat/index.html', search: '', hash: '' },
    history: { state: null, replaceState(state) { this.state = state; }, pushState(state) { this.state = state; } },
    innerWidth: 1280, innerHeight: 800,
    matchMedia: media => ({ matches: false, media, addEventListener() {}, removeEventListener() {} }),
    getComputedStyle: el => el.style,
    confirm: () => true,
    ResizeObserver: watcher(), IntersectionObserver: watcher(), MutationObserver: watcher(),
    customElements: { kinds: new Map(), define(name, kind) { this.kinds.set(name, kind); }, get(name) { return this.kinds.get(name); } },
    fetch: async url => { throw new Error(`no fetch stub for ${url}`); },
    setTimeout: (run, ms, ...args) => { const timer = wait(run, ms, ...args); timer.unref(); return timer; },
    setInterval: (run, ms, ...args) => { const timer = repeat(run, ms, ...args); timer.unref(); return timer; },
    requestAnimationFrame: run => globalThis.setTimeout(() => run(performance.now()), 16),
    cancelAnimationFrame: timer => clearTimeout(timer),
  });
  ['addEventListener', 'removeEventListener', 'dispatchEvent'].forEach(name => { globalThis[name] = page[name].bind(page); });
  globalThis.ThycaRouter = standInRouter();
  Object.defineProperty(globalThis, 'navigator', { configurable: true, writable: true, value: { clipboard: { copied: null, async writeText(text) { this.copied = text; } } } });
  return doc;
}

/** Stands in for the router: the chat page is open unless a test sets `page`; what is asked of it is written down in `dispatched`, `navigated` and `routes`. */
function standInRouter() {
  return {
    page: 'chat', setup: 'ready', highlighted: '', pages: {}, dispatched: [], navigated: [], routes: [],
    register(name, spec) { this.pages[name] = spec; },
    currentPage() { return this.page; },
    setupState() { return this.setup; },
    highlightedBot() { return this.page !== 'chat' ? this.highlighted : currentConversation.startsWith('group:') ? '' : selectedBot; },
    actionLabel: (_id, name, status) => `Trò chuyện với ${name} · ${status}`,
    updateCurrent(parts) { this.routes.push(parts); },
    navigate(...args) { this.navigated.push(args); },
    dispatch(...args) { this.dispatched.push(args); },
  };
}

/** Opens an empty workspace inside the page host, as the router does; the script of the page fills it from its own template. */
export function mountPage(name) {
  const view = document.createElement('section');
  view.className = 'workspace app-workspace';
  view.dataset.pageWorkspace = name;
  document.querySelector('#thyca-page-host').append(view);
  return view;
}

/** Drawing is left out: `Planet25D.mount` and `Dock.create` write down what the page asks for in `__cats` and `__dock`. What they draw is tested in a real browser. */
const RECORDERS = {
  'engine.js': `
globalThis.__cats = [];
Planet25D.mount = (element, options) => {
  const cat = { element, options, log: [], view: { x: 0, y: 0, width: 100, height: 100 }, center: { x: 50, y: 50 } };
  for (const name of ['jump', 'look', 'attend', 'express', 'affect', 'shove', 'spin', 'hold', 'destroy']) cat[name] = (...args) => { cat.log.push([name, ...args]); };
  cat.calls = name => cat.log.filter(([call]) => call === name).map(([, ...args]) => args);
  __cats.push(cat);
  return cat;
};`,
  'dock.js': `
Dock.create = (nav, hooks) => {
  const log = [], views = [];
  globalThis.__dock = { nav, hooks, log, views, unable: new Set(), at: { x: 40, y: 60 }, get last() { return views.at(-1); }, calls: name => log.filter(([call]) => call === name).map(([, ...args]) => args) };
  const note = name => (...args) => { log.push([name, ...args]); };
  return {
    ...Object.fromEntries(['quiet', 'stop', 'perform', 'setAuto', 'shy'].map(name => [name, note(name)])),
    sync(view) { views.push(structuredClone(view)); },
    play(scene) { log.push(['play', scene]); return !__dock.unable.has(scene); },
    able: scene => !__dock.unable.has(scene),
    playing: null,
    spot: () => __dock.at,
  };
};`,
};
const sourceOf = file => fs.readFileSync(path.resolve(ROOT, file), 'utf8') + (RECORDERS[path.basename(file)] ?? '');

/** The classic scripts of index.html, in the order the page loads them. */
export const PAGE_SCRIPTS = [...fs.readFileSync(PAGE, 'utf8').matchAll(/<script src="([^"]+)"><\/script>/g)].map(([, src]) => path.relative(ROOT, path.resolve(path.dirname(PAGE), src)));
/** Everything the page loads up to one script, without the router: tests stand in for it. */
export const upTo = last => PAGE_SCRIPTS.slice(0, PAGE_SCRIPTS.indexOf(last) + 1).filter(file => path.basename(file) !== 'router.js');
export const CHAT_CHAIN = upTo('thyca/webui/ui/chat/js/stage.js');

/** Runs scripts as the page does: one after another, all sharing the global scope. An item is a file, or a name with its own source. */
export function runScripts(items) {
  items.forEach(item => { const { file = item, source } = item; vm.runInThisContext(source ?? sourceOf(file), { filename: file }); });
}
/** Runs a function body in the scope of the page scripts, so it can read their `let` and `const` names. */
export const inPage = (body, name = 'test') => vm.runInThisContext(`(async () => {'use strict';${body}\n})()`, { filename: name });
export function loadScripts(files, tail = 'return {};') {
  runScripts(files);
  return vm.runInThisContext(`(() => {'use strict';${tail}\n})()`, { filename: 'tail' });
}
