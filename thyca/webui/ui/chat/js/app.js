'use strict';

function mentionableBots() {
  return convParts(currentConversation)?.kind === 'group' ? conversationBots(currentConversation) : bots;
}
function mentionPattern() {
  const list = mentionableBots().map(b => b.id).sort((a, b) => b.length - a.length);
  if (!list.length) return /(?!)/;
  return new RegExp('@(' + list.map(id => id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![a-z0-9-])', 'i');
}

async function boot(ctx) {
  try { await ctx.shellReady; }
  catch (err) {
    $('#message-list').innerHTML = `<article class="conversation-empty"><h2>Không kết nối được máy chủ</h2><p>${escapeHTML(err.message)}</p></article>`;
    return;
  }
  syncTeamCards();
  rebuildExpressionBots();
  const params = new URLSearchParams(ctx.route.search);
  const linkGroup = params.get('g');
  const linkBot = params.get('bot');
  const first = getBot(linkBot) || bots[0];
  if (first) { selectedBot = first.id; updateComposer(); }
  if (linkGroup && groups.some(g => g.id === linkGroup)) {
    const g = groups.find(x => x.id === linkGroup);
    await loadConversation(groupKey(linkGroup), primaryGroupBotId(g));
  } else if (first) await selectBot(first.id);
  else $('#message-list').innerHTML = '<article class="conversation-empty"><h2>Chưa có bot nào</h2><p>Đăng ký một bot để bắt đầu trò chuyện.</p></article>';
}

$('#stop-button').onclick = stopRun;

$('#composer').onsubmit = e => {
  e.preventDefault(); const input = $('#message'); let text = input.value.trim(); if (!text || runs.has(currentConversation)) return;
  const recipient = resolveTurnRecipient(currentConversation, text, selectedBot);
  const submittedMention = text.match(/^@([a-z0-9]+(?:-[a-z0-9]+)*)(?![a-z0-9-])/i);
  if (submittedMention) {
    const mid = submittedMention[1].toLowerCase();
    if (mentionableBots().some(b => b.id === mid)) mentionBot(mid);
  }
  if (attachment) { toast('Tệp đính kèm chưa được hỗ trợ — chỉ gửi phần chữ.'); }
  dock.quiet();
  sendTurn(text, recipient);
  greetSender();
  input.value = ''; input.style.height = ''; $('#mention-popup').hidden = true; attachment = null; $('#file-chip').hidden = true; typedMention = '';
};
let typedMention = '';
$('#message').addEventListener('keydown', e => { if (e.isComposing) return; if (e.key === 'Escape') $('#mention-popup').hidden = true; if (e.key === 'ArrowDown' && !$('#mention-popup').hidden) { e.preventDefault(); $('.mention-option').focus(); return; } if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#composer').requestSubmit(); } });
$('#message').addEventListener('input', e => {
  const el = e.target; dock.quiet(); el.style.height = 'auto';
  const maxH = (typeof getComputedStyle === 'function' ? parseFloat(getComputedStyle(el).maxHeight) : NaN) || 120;
  el.style.height = Math.min(el.scrollHeight, maxH) + 'px';
  const pat = mentionPattern();
  const complete = pat.source === '(?!)' ? null : el.value.match(new RegExp(pat.source + '(?=\\s|$)', 'i'));
  if (complete && typedMention !== complete[1].toLowerCase()) { typedMention = complete[1].toLowerCase(); mentionBot(typedMention); }
  if (!complete) typedMention = '';
  const q = el.value.match(/@([\w-]*)$/); const popup = $('#mention-popup'); popup.hidden = !q;
  if (q) { const matches = mentionableBots().filter(b => b.id.startsWith(q[1].toLowerCase())); popup.innerHTML = matches.map(b => `<button type="button" class="mention-option" role="option" data-mention="${b.id}">${avatar(b, 'idle', 'size-sm')}<b>@${escapeHTML(b.name)}</b><small>${escapeHTML(b.role)}</small></button>`).join(''); popup.hidden = !matches.length; }
  watchTyping(el.value);
});
$('#mention-popup').onclick = e => {
  const item = e.target.closest('[data-mention]');
  if (item) {
    const mid = item.dataset.mention;
    $('#message').value = $('#message').value.replace(/@[\w-]*$/, '@' + mid + ' ');
    typedMention = mid;
    mentionBot(mid);
    $('#mention-popup').hidden = true;
    $('#message').focus();
  }
};
$('#attach-file').onclick = () => $('#file-input').click(); $('#file-input').onchange = e => { attachment = e.target.files[0]; if (!attachment) return; $('#file-chip span').textContent = attachment.name; $('#file-chip').hidden = false; toast('Tệp đính kèm chưa được backend hỗ trợ.'); }; $('#remove-file').onclick = () => { attachment = null; $('#file-chip').hidden = true; $('#file-input').value = ''; };
$('#message-list').addEventListener('click', async e => {
  const retry = e.target.closest('[data-retry]'); const copy = e.target.closest('[data-copy]');
  if (retry && !runs.has(currentConversation)) sendTurn('', retry.dataset.retry, { retry: true });
  if (copy) { const text = $('.live-copy', copy.closest('article')).innerText; try { await navigator.clipboard.writeText(text); toast('Đã sao chép phản hồi.'); } catch { toast('Trình duyệt chưa cho phép sao chép.'); } }
  for (const [selector, run] of cardClickActions) {
    const target = e.target.closest(selector);
    if (target && !target.disabled) { run(target); break; }
  }
});
$('#message-list').addEventListener('submit', e => {
  for (const [selector, run] of cardSubmitActions) {
    if (e.target.matches(selector)) { e.preventDefault(); run(e.target); break; }
  }
});
$('#conversation-scroll').addEventListener('scroll', () => { atEnd = isNearBottom(); settlePerch(); dock.quiet(); }, { passive: true });
new ResizeObserver(() => { if (atEnd) toBottom(true); settlePerch(); }).observe($('#conversation-scroll'));
$('#to-bottom').onclick = () => toBottom(true);

window.ThycaPrototype = Object.assign(window.ThycaShell, { sendTurn, stop: stopRun });

ThycaRouter.register('chat', { title: 'Sổ trò chuyện', stylesheet: '/ui/chat/chatcss/chat.css', mount(ctx) {
  const ready = boot(ctx);
  return {
    ready,
    selectBot,
    loadConversation: loadConversation,
    onLeave() { nextChatNav(); },
    onEnter(route) {
      if (!currentConversation && bots.length) {
        const params = new URLSearchParams(route.search);
        const group = params.get('g');
        const bot = params.get('bot');
        if (group && groups.some(g => g.id === group)) {
          const g = groups.find(x => x.id === group);
          loadConversation(groupKey(group), primaryGroupBotId(g));
        } else {
          selectBot(getBot(bot) ? bot : bots[0].id);
        }
      }
    },
    onRoute(route) {
      const params = new URLSearchParams(route.search);
      const group = params.get('g'), bot = params.get('bot');
      if (group && groups.some(g => g.id === group)) {
        if (currentConversation !== groupKey(group)) {
          const g = groups.find(x => x.id === group);
          loadConversation(groupKey(group), primaryGroupBotId(g));
        } else stayInConversation();
      } else if (bot && getBot(bot)) {
        if (currentConversation !== dmKey(bot)) selectBot(bot);
        else stayInConversation();
      }
    },
  };
}});
