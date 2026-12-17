'use strict';

function mentionableBots() {
  const parts = typeof convParts === 'function' ? convParts(currentConversation) : null;
  if (parts?.kind === 'group' && typeof conversationBots === 'function') {
    return conversationBots(currentConversation);
  }
  return bots;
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
  if (linkGroup && groups.some(g => g.id === linkGroup)) {
    const g = groups.find(x => x.id === linkGroup);
    await loadConversation(groupKey(linkGroup), typeof primaryGroupBotId === 'function' ? primaryGroupBotId(g) : g?.bots?.[0]);
  } else if (first) await selectBot(first.id);
  else $('#message-list').innerHTML = '<article class="conversation-empty"><h2>Chưa có bot nào</h2><p>Đăng ký một bot để bắt đầu trò chuyện.</p></article>';
}

$('#run-demo').hidden = true;
$('#stop-button').onclick = stopRun;

$('#composer').onsubmit = e => {
  e.preventDefault(); const input = $('#message'); let text = input.value.trim(); if (!text || runs.has(currentConversation)) return;
  const recipient = typeof resolveTurnRecipient === 'function'
    ? resolveTurnRecipient(currentConversation, text, selectedBot)
    : ((text.match(mentionPattern())?.[1] || '').toLowerCase() || selectedBot);
  const submittedMention = text.match(/^@([a-z0-9]+(?:-[a-z0-9]+)*)(?![a-z0-9-])/i);
  if (submittedMention) {
    const mid = submittedMention[1].toLowerCase();
    if (mentionableBots().some(b => b.id === mid)) mentionBot(mid);
  }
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
  const pat = mentionPattern();
  const complete = pat.source === '(?!)' ? null : el.value.match(new RegExp(pat.source + '(?=\\s|$)', 'i'));
  if (complete && typedMention !== complete[1].toLowerCase()) { typedMention = complete[1].toLowerCase(); mentionBot(typedMention); }
  if (!complete) typedMention = '';
  const q = el.value.match(/@([\w-]*)$/); const popup = $('#mention-popup'); popup.hidden = !q;
  if (q) { const matches = mentionableBots().filter(b => b.id.startsWith(q[1].toLowerCase())); popup.innerHTML = matches.map(b => `<button type="button" class="mention-option" role="option" data-mention="${b.id}" style="color:${b.palette.ink}">@${b.name} · ${escapeHTML(b.role)}</button>`).join(''); popup.hidden = !matches.length; }
});
$('#message').addEventListener('focus', () => { idleInput(selectedBot); window.ThycaChatFocused = true; if (typeof wakeEyeLoop === 'function') wakeEyeLoop(); });
$('#message').addEventListener('blur', () => { window.ThycaChatFocused = false; if (typeof wakeEyeLoop === 'function') wakeEyeLoop(); });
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
  const mcpDeny = e.target.closest('[data-mcp-deny]');
  if (mcpDeny && !mcpDeny.disabled) {
    const form = mcpDeny.closest('[data-mcp-approval-form]');
    if (form) void denyMcpApprovalForm(form);
  }
});
$('#message-list').addEventListener('submit', e => {
  const keyForm = e.target.closest('[data-key-box-form]');
  if (keyForm) { e.preventDefault(); void submitKeyBoxForm(keyForm); return; }
  const shareForm = e.target.closest('[data-share-approval-form]');
  if (shareForm) { e.preventDefault(); void submitKeyShareForm(shareForm); return; }
  const mcpForm = e.target.closest('[data-mcp-approval-form]');
  if (mcpForm) { e.preventDefault(); void submitMcpApprovalForm(mcpForm); }
});
$('#conversation-scroll').addEventListener('scroll', () => $('#to-bottom').hidden = isNearBottom()); $('#to-bottom').onclick = () => toBottom(true);

window.ThycaPrototype = Object.assign(window.ThycaShell || {}, { sendTurn, stop: stopRun });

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
          loadConversation(groupKey(group), typeof primaryGroupBotId === 'function' ? primaryGroupBotId(g) : g?.bots?.[0]);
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
          loadConversation(groupKey(group), typeof primaryGroupBotId === 'function' ? primaryGroupBotId(g) : g?.bots?.[0]);
        }
      } else if (bot && getBot(bot)) {
        if (currentConversation !== dmKey(bot)) selectBot(bot);
      }
    },
  };
}});
