'use strict';

const commandCards = new Map();
const commandCardsByToken = new Map();

const COMMAND_OUTCOME_TEXT = {
  once: 'Đã chạy lần này',
  always: 'Luôn cho phép',
  denied: 'Không chạy',
  expired: 'Hết giờ',
  cancelled: 'Đã dừng',
  invalid: 'Thẻ này không còn hiệu lực.',
};

const COMMAND_WAIT_TEXT = 'Đang chờ bạn duyệt…';

const COMMAND_LEVEL_TEXT = {
  deny: 'không được chạy lệnh',
  ask: 'hỏi trước khi chạy lệnh',
  allow: 'tự chạy lệnh, không hỏi',
};

function commandLevelPhrase(level) {
  return COMMAND_LEVEL_TEXT[level] || String(level || '');
}

function commandCardInfo(ev) {
  const choices = Array.isArray(ev.choices) ? ev.choices.map(String) : [];
  return {
    request_id: String(ev.request_id || ''),
    bot_id: String(ev.bot_id || ''),
    kind: ev.kind === 'command_level' ? 'command_level' : 'command',
    command: String(ev.command ?? ''),
    cwd: String(ev.cwd ?? ''),
    tool: String(ev.tool || ''),
    target_bot_id: String(ev.target_bot_id || ''),
    from_level: String(ev.from_level || ''),
    to_level: String(ev.to_level || ''),
    choices,
  };
}

function commandCardTarget(info) {
  if (info.tool === 'bot_create') return `bot mới “${peerDisplayName(info.target_bot_id)}”`;
  if (info.target_bot_id && info.target_bot_id === info.bot_id) return 'chính nó';
  return peerDisplayName(info.target_bot_id);
}

function commandCardHeading(info) {
  if (info.kind === 'command') return `${peerDisplayName(info.bot_id)} muốn chạy lệnh`;
  return `${peerDisplayName(info.bot_id)} muốn cho ${commandCardTarget(info)} ${commandLevelPhrase(info.to_level)}`;
}

function renderCommandCard(info, outcome = '') {
  const title = commandCardHeading(info);
  const attrs = `data-command-request-id="${escapeHTML(info.request_id)}" data-command-bot="${escapeHTML(info.bot_id)}"`;
  if (outcome) {
    const text = info.kind === 'command_level' && outcome === 'once' ? 'Đã đồng ý'
      : info.kind === 'command_level' && outcome === 'denied' ? 'Không'
        : (COMMAND_OUTCOME_TEXT[outcome] || outcome);
    const ok = outcome === 'once' || outcome === 'always';
    return compactCard({ cls: 'card-command', attrs, ariaLabel: title, iconName: 'work', label: title, ok, text });
  }
  const can = decision => info.choices.includes(decision);
  let buttons = '';
  if (info.kind === 'command') {
    if (can('once')) buttons += '<button type="button" class="primary-action" data-cmd-decision="once">Chạy lần này</button>';
    if (can('always')) buttons += '<button type="button" class="quiet-button" data-cmd-decision="always">Luôn cho phép</button>';
    if (can('deny')) buttons += '<button type="button" class="quiet-button is-danger" data-cmd-decision="deny">Không chạy</button>';
  } else {
    if (can('once')) buttons += '<button type="button" class="primary-action" data-cmd-decision="once">Đồng ý</button>';
    if (can('deny')) buttons += '<button type="button" class="quiet-button" data-cmd-decision="deny">Không</button>';
  }
  const body = info.kind === 'command'
    ? `<pre class="card-command-text"><code>${escapeHTML(info.command)}</code></pre><p class="card-sub card-command-cwd">Thư mục: <code>${escapeHTML(info.cwd)}</code></p><p class="card-sub">“Luôn cho phép” áp dụng cho đúng lệnh này, trong thư mục này. Nếu lệnh chạy một script, nội dung script có thể đổi về sau.</p>`
    : `${info.tool === 'bot_create' ? '<p class="card-sub">Đây là một bot mới.</p>' : ''}<p class="card-sub">Mức hiện tại: ${escapeHTML(commandLevelPhrase(info.from_level))}.</p>`;
  return `<section class="user-card card-command" ${attrs} aria-label="${escapeHTML(title)}">
    <header class="card-top"><h3>${icon('work')}<span>${escapeHTML(title)}</span></h3></header>
    ${body}
    <form class="card-form" data-command-form="${escapeHTML(info.request_id)}" novalidate>
      ${statusLine('data-command-status')}
      <div class="card-actions">${buttons}</div>
    </form>
  </section>`;
}

function tokenHasOpenCommands(token) {
  return Boolean(token && commandCardsByToken.get(token)?.size);
}

function setTokenByline(token, text) {
  const timeNode = token?.node && $('.message-byline time', token.node);
  if (timeNode) timeNode.textContent = tokenHasOpenCommands(token) ? 'đang chờ bạn duyệt' : text;
}

function syncTokenCommandWait(token) {
  if (!token) return;
  const open = tokenHasOpenCommands(token);
  const timeNode = token.node && $('.message-byline time', token.node);
  if (open) {
    if (timeNode) timeNode.textContent = 'đang chờ bạn duyệt';
  } else if (timeNode) {
    if (token.waits?.length) renderTokenWaits(token);
    else if (token.phase !== 'settled') timeNode.textContent = token.phase === 'thinking' ? 'đang suy nghĩ' : 'đang làm việc';
  }
  const textNode = liveStatusTextNode(token);
  if (open && textNode && textNode.textContent !== COMMAND_WAIT_TEXT) {
    token.textBeforeCommand = textNode.textContent;
    textNode.textContent = COMMAND_WAIT_TEXT;
  } else if (!open && textNode?.textContent === COMMAND_WAIT_TEXT) textNode.textContent = token.textBeforeCommand;
  const botsNow = new Set();
  for (const entry of commandCardsByToken.get(token)?.values() || []) botsNow.add(entry.info.bot_id);
  for (const botId of new Set([...(token.commandBots || []), ...botsNow])) {
    if (botsNow.has(botId)) setState(botId, 'waiting');
    else {
      const b = getBot(botId);
      if (b && !['offline', 'error', 'idle', 'done'].includes(b.state)) setState(botId, 'working');
    }
  }
  token.commandBots = botsNow;
}

/** The message of a turn leaves the page while the user is in another conversation, so its cards are found in the message. */
function commandCardNodes({ info, token }) {
  return $$('[data-command-request-id]', token.node).filter(el => el.dataset.commandRequestId === info.request_id);
}

function redrawCommandCard(entry, outcome = '') {
  commandCardNodes(entry).forEach(el => { el.outerHTML = renderCommandCard(entry.info, outcome); });
}

function closeCommandCard(reqId, outcome) {
  const entry = commandCards.get(reqId);
  if (!entry) return;
  commandCards.delete(reqId);
  for (const [token, open] of commandCardsByToken) {
    if (open.delete(reqId)) syncTokenCommandWait(token);
  }
  redrawCommandCard(entry, outcome);
}

function openCommandCard(token, ev) {
  const info = commandCardInfo(ev);
  if (!info.request_id || commandCards.has(info.request_id)) return;
  const entry = { info, token };
  commandCards.set(info.request_id, entry);
  if (!commandCardsByToken.has(token)) commandCardsByToken.set(token, new Map());
  commandCardsByToken.get(token).set(info.request_id, entry);
  const atBottom = typeof atEnd === 'boolean' ? atEnd : isNearBottom();
  token.node.insertAdjacentHTML('beforeend', renderCommandCard(info));
  syncTokenCommandWait(token);
  if (token.conversationId === currentConversation) {
    queueMicrotask(() => {
      if (!commandCards.has(info.request_id) || token.conversationId !== currentConversation) return;
      announce(`${peerDisplayName(info.bot_id)} đang chờ bạn duyệt.`);
      if (atBottom) commandCardNodes(entry).at(-1)?.scrollIntoView({ block: 'nearest' });
    });
  }
}

async function answerCommandCard(form, decision) {
  const reqId = form.dataset.commandForm || '';
  if (!commandCards.has(reqId) || form.dataset.sending === '1') return false;
  const info = commandCards.get(reqId).info;
  const card = cardRoot(form);
  form.dataset.sending = '1';
  card.dataset.sending = '1';
  let outcome = '';
  await sendForm({
    root: card, status: $('[data-command-status]', form), busyText: 'Đang gửi…', failText: 'Không gửi được phản hồi.',
    send: async () => {
      try {
        const res = await postJson(`/api/bots/${encodeURIComponent(info.bot_id)}/commands/approval`, { request_id: reqId, decision });
        outcome = res?.outcome || (decision === 'deny' ? 'denied' : decision);
      } catch (err) {
        if (err?.status === 404) outcome = 'invalid';
        else if (err?.status === 500 && decision === 'always') throw new Error('Chưa lưu được nên lệnh chưa chạy. Bạn thử lại, hoặc chọn “Chạy lần này”.');
        else throw err;
      }
    },
  });
  delete form.dataset.sending;
  delete card.dataset.sending;
  if (outcome) closeCommandCard(reqId, outcome);
  return Boolean(outcome);
}

cardClickActions.set('[data-cmd-decision]', button => {
  const form = button.closest('[data-command-form]');
  if (form && form.dataset.sending !== '1' && cardRoot(form).dataset.sending !== '1' && !button.disabled) void answerCommandCard(form, button.dataset.cmdDecision);
});
