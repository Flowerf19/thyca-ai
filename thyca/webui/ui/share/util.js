'use strict';
const $ = (s, root=document) => root.querySelector(s);
const $$ = (s, root=document) => [...root.querySelectorAll(s)];
const icon = (name) => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const dots = '<span class="dots" aria-hidden="true"><i></i><i></i><i></i></span>';
const escapeHTML = str => String(str).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));

/** Text that the user decides about: whatever the screen would hide or reorder shows as its code. */
const exactHTML = str => escapeHTML(str).replace(/(?![\n\t ])[\p{Cc}\p{Cf}\p{Cs}\p{Default_Ignorable_Code_Point}\p{Bidi_Control}\p{Z}\u2800\ufffc]/gu, ch => `<mark>\\u{${ch.codePointAt(0).toString(16)}}</mark>`)
  .replace(/\n(?:[ \t]*\n){3,}/g, gap => `\n<mark>${gap.split('\n').length - 2} dòng trống</mark>\n`);

const themeMode = () => (document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light');
const paletteStyle = ({ palette }) => Object.entries(palette).map(([role, color]) => `--${role}:${color}`).join(';');
function paint(el, { palette }) {
  Object.entries(palette).forEach(([role, color]) => el.style.setProperty(`--${role}`, color));
}

const SHELL_PAGES = [
  ['chat', 'Trò chuyện', '../chat/index.html', 'nav-chat'],
  ['memories', 'Nhật ký', '../memories/index.html', 'nav-memories'],
  ['profile', 'Hồ sơ', '../profile/index.html', 'nav-profile'],
  ['provider', 'Provider', '../provider/index.html', 'nav-provider'],
  ['dashboard', 'Sử dụng', '../dashboard/index.html', 'nav-dashboard'],
];
$('#page-links').innerHTML = SHELL_PAGES.map(([id, label, href, sym]) => `<a href="${href}" data-page-link="${id}">${icon(sym)}<span>${label}</span></a>`).join('');
