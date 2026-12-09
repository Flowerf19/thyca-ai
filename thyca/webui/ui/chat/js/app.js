'use strict';

const mentionPattern = () => new RegExp('@(' + bots.map(b => b.id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')\\b', 'i');

async function boot(ctx) {
  try { await ctx.shellReady; }
  catch (err) {
    $('#message-list').innerHTML = `<article class="conversation-empty"><h2>Không kết nối được máy chủ</h2><p>${escapeHTML(err.message)}</p></article>`;
    return;
  }
  renderTeam();
  renderHeaderBots();
  bots.forEach(updateCard);
  $('.bot-count').textContent = bots.length + ' người bạn';
  rebuildExpressionBots();
  renderGroups();
  renderHeaderBots();
  const params = new URLSearchParams(ctx.route.search);
  const linkGroup = params.get('g');
  const linkBot = params.get('bot');
  const first = getBot(linkBot) || bots[0];
  if (first) { selectedBot = first.id; updateComposer(); }
  if (linkGroup && groups.some(g => g.id === linkGroup)) await loadConversation(groupKey(linkGroup));
  else if (first) await selectBot(first.id);
  else $('#message-list').innerHTML = '<article class="conversation-empty"><h2>Chưa có bot nào</h2><p>Đăng ký một bot để bắt đầu trò chuyện.</p></article>';
}

$('#run-demo').hidden = true;
$('#stop-button').onclick = stopRun;

$('#composer').onsubmit = e => {
  e.preventDefault(); const input = $('#message'); let text = input.value.trim(); if (!text || runs.has(currentConversation)) return;
  const submittedMention = text.match(/^@([\w-]+)\b/);
  if (submittedMention && getBot(submittedMention[1].toLowerCase())) mentionBot(submittedMention[1].toLowerCase());
  const match = text.match(mentionPattern()); const recipient = match ? match[1].toLowerCase() : selectedBot;
  if (attachment) { toast('Tệp đính kèm chưa được hỗ trợ — chỉ gửi phần chữ.'); }
  sendTurn(text, recipient);
  input.value = ''; input.style.height = ''; $('#mention-popup').hidden = true; attachment = null; $('#file-chip').hidden = true; typedMention = '';
};
let typedMention = '';
$('#message').addEventListener('keydown', e => { if (e.isComposing) return; if (e.key === 'Escape') $('#mention-popup').hidden = true; if (e.key === 'ArrowDown' && !$('#mention-popup').hidden) { e.preventDefault(); $('.mention-option').focus(); return; } if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#composer').requestSubmit(); } });
$('#message').addEventListener('input', e => {
  const el = e.target; idleInput(selectedBot); el.style.height = 'auto';
  const maxH = (typeof getComputedStyle === 'function' ? parseFloat(getComputedStyle(el).maxHeight) : NaN) || 120;
  el.style.height = Math.min(el.scrollHeight, maxH) + 'px';
  const complete = el.value.match(new RegExp(mentionPattern().source.replace('\\b', '') + '(?=\\s|$)', 'i'));
  if (complete && typedMention !== complete[1].toLowerCase()) { typedMention = complete[1].toLowerCase(); mentionBot(typedMention); }
  if (!complete) typedMention = '';
  const q = el.value.match(/@([\w-]*)$/); const popup = $('#mention-popup'); popup.hidden = !q;
  if (q) { const matches = bots.filter(b => b.id.startsWith(q[1].toLowerCase())); popup.innerHTML = matches.map(b => `<button type="button" class="mention-option" role="option" data-mention="${b.id}" style="color:${b.palette.ink}">@${b.name} · ${escapeHTML(b.role)}</button>`).join(''); popup.hidden = !matches.length; }
});
$('#message').addEventListener('focus', () => { idleInput(selectedBot); window.ThycaChatFocused = true; if (typeof wakeEyeLoop === 'function') wakeEyeLoop(); });
$('#message').addEventListener('blur', () => { window.ThycaChatFocused = false; if (typeof wakeEyeLoop === 'function') wakeEyeLoop(); });
$('#mention-popup').onclick = e => { const item = e.target.closest('[data-mention]'); if (item) { $('#message').value = $('#message').value.replace(/@[\w-]*$/, '@' + item.dataset.mention + ' '); selectedBot = item.dataset.mention; typedMention = selectedBot; mentionBot(selectedBot); updateComposer(); $('#mention-popup').hidden = true; $('#message').focus(); } };
$('#attach-file').onclick = () => $('#file-input').click(); $('#file-input').onchange = e => { attachment = e.target.files[0]; if (!attachment) return; $('#file-chip span').textContent = attachment.name; $('#file-chip').hidden = false; toast('Tệp đính kèm chưa được backend hỗ trợ.'); }; $('#remove-file').onclick = () => { attachment = null; $('#file-chip').hidden = true; $('#file-input').value = ''; };
$('#message-list').addEventListener('click', async e => {
  const retry = e.target.closest('[data-retry]'); const copy = e.target.closest('[data-copy]');
  if (retry && !runs.has(currentConversation)) sendTurn('', retry.dataset.retry, { retry: true });
  if (copy) { const text = $('.live-copy', copy.closest('article')).innerText; try { await navigator.clipboard.writeText(text); toast('Đã sao chép phản hồi.'); } catch { toast('Trình duyệt chưa cho phép sao chép.'); } }
  const labelChip = e.target.closest('[data-card-label]');
  if (labelChip && !labelChip.disabled) answerCardLabel(labelChip.dataset.cardLabel, labelChip);
  const consentChip = e.target.closest('[data-pf-choice]');
  if (consentChip && !consentChip.disabled) void decidePrivateFollowup(consentChip.dataset.pendingId, consentChip.dataset.revision, consentChip.dataset.pfChoice, consentChip);
  const keyToggle = e.target.closest('[data-key-toggle]');
  if (keyToggle) {
    const inp = keyToggle.closest('.key-box-secret-row')?.querySelector('[data-key-value]');
    if (inp) {
      const show = inp.type === 'password';
      inp.type = show ? 'text' : 'password';
      keyToggle.textContent = show ? 'Ẩn' : 'Hiện';
      keyToggle.setAttribute('aria-pressed', String(show));
    }
  }
  const keyDeny = e.target.closest('[data-key-deny]');
  if (keyDeny && !keyDeny.disabled) {
    const form = keyDeny.closest('[data-key-box-form]');
    if (form) void denyKeyBoxForm(form);
  }
  const shareDeny = e.target.closest('[data-share-deny]');
  if (shareDeny && !shareDeny.disabled) {
    const form = shareDeny.closest('[data-share-approval-form]');
    if (form) void denyKeyShareForm(form);
  }
});
$('#message-list').addEventListener('submit', e => {
  const keyForm = e.target.closest('[data-key-box-form]');
  if (keyForm) { e.preventDefault(); void submitKeyBoxForm(keyForm); return; }
  const shareForm = e.target.closest('[data-share-approval-form]');
  if (shareForm) { e.preventDefault(); void submitKeyShareForm(shareForm); }
});
$('#conversation-scroll').addEventListener('scroll', () => $('#to-bottom').hidden = isNearBottom()); $('#to-bottom').onclick = () => toBottom(true);

window.ThycaPrototype = Object.assign(window.ThycaShell || {}, { sendTurn, stop: stopRun });

ThycaRouter.register('chat', { title: 'Sổ trò chuyện', stylesheet: '/ui/chat/chatcss/chat.css', mount(ctx) {
  let applied = ctx.route.search + ctx.route.hash;
  const ready = boot(ctx);
  return {
    ready,
    selectBot,
    loadConversation: loadConversation,
    onLeave() { nextChatNav(); },
    onEnter(route) {
      if (!currentConversation && bots.length) {
        const bot = new URLSearchParams(route.search).get('bot');
        selectBot(getBot(bot) ? bot : bots[0].id);
      }
    },
    onRoute(route) {
      const next = route.search + route.hash;
      const params = new URLSearchParams(route.search);
      const group = params.get('g'), bot = params.get('bot');
      if (next !== applied) {
        applied = next;
        if (group && groups.some(g => g.id === group)) loadConversation(groupKey(group));
        else if (bot && getBot(bot)) selectBot(bot);
      }
    },
  };
}});
