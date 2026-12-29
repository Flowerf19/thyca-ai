'use strict';
const PERCH_DIP = 210, SPOKEN = ['writing', 'waiting'];
const SAYING = { mention: 'Bạn gọi mình?', waiting: 'Mình đang đọc…', thinking: 'Để mình nghĩ…', writing: 'Đang viết…', working: 'Đang làm…', group: 'Đang bàn với cả đội…', done: 'Xong rồi!', error: 'Có lỗi rồi, thử lại giúp mình nhé', confused: 'Mình cần bạn chọn giúp', offline: 'Mình đang ngoại tuyến' };
const seat = { cat: null, look: '', mood: '', swapping: 0 }, hello = { cat: null, look: '', mood: '' };

const lookOf = b => [b.id, planetFor(b), ringEnabledFor(b), moonsEnabledFor(b)].join();
const mountCat = (el, b, variant) => Planet25D.mount(el, { planet: planetFor(b), variant, ring: ringEnabledFor(b), moons: moonsEnabledFor(b) });

const lastSpeaker = () => $$('#message-list .message-assistant').at(-1)?.dataset.bot;
/** The bot on the composer: the one being talked to, or in a group the one speaking, called by name in the draft message, or heard last. */
function seatedBot(group) {
  if (!group) return getBot(selectedBot);
  const speaker = activeGroup?.id === group.id ? activeGroup.speaker : null;
  return getBot(speaker || runs.get(currentConversation)?.botId || resolveTurnRecipient(currentConversation, $('#message').value, lastSpeaker() || selectedBot));
}
function dressCat(slot, b, mood) {
  if (slot.mood === mood) return;
  slot.mood = mood;
  slot.cat.express(mood, SPOKEN.includes(mood));
}
function takeSeat(b) {
  seat.cat?.destroy();
  seat.cat = mountCat($('#perch-seat'), b, 'compact');
  seat.mood = '';
}
function syncSeat(b, mood) {
  const look = lookOf(b);
  if (seat.look !== look) {
    const first = !seat.look;
    seat.look = look;
    clearTimeout(seat.swapping);
    if (first || motionPaused) { seat.swapping = 0; takeSeat(b); }
    else {
      seat.swapping = setTimeout(() => {
        seat.swapping = 0;
        takeSeat(b);
        syncStage();
        if ($('#perch').dataset.pose === 'sit') seat.cat.jump();
      }, PERCH_DIP);
    }
  }
  if (!seat.swapping) dressCat(seat, b, mood);
}
function syncHello(b, group, mood) {
  const empty = loadedConversation === currentConversation && !$('#message-list').firstElementChild && !runs.has(currentConversation);
  const look = empty ? (group ? `group:${group.id}` : lookOf(b)) : '', body = $('#hello-body');
  $('#hello').hidden = !empty;
  $('.day-divider').hidden = empty;
  if (hello.look !== look) {
    hello.cat?.destroy();
    Object.assign(hello, { cat: null, look, mood: '' });
    body.replaceChildren();
    if (group && empty) body.innerHTML = selectGroupDisplayMembers(groupStageMembers(group)).shown.map(m => avatar(m, m.state, 'size-md', { live: true })).join('');
    else if (empty) hello.cat = mountCat(body, b, 'hero');
    body.classList.toggle('is-group', Boolean(group && empty));
  }
  if (!empty) return;
  if (hello.cat) dressCat(hello, b, mood);
  $('#hello-name').textContent = group ? group.title : b.name;
  $('#hello-about').textContent = group ? conversationBots(currentConversation).map(m => m.name).join(', ') : b.description || b.role;
  $('#hello-state').textContent = group ? groupStatusLabel(group) : states[mood][1];
}
function saying(b, group, mood) {
  const { live } = botView(b), tools = live ? previewLine(b) : '';
  const words = tokenHasOpenCommands(runs.get(currentConversation)) ? COMMAND_WAIT_TEXT : tools ? `Đang dùng ${tools}` : SAYING[mood];
  if (!words) return '';
  return [group ? b.name : '', words, live ? formatElapsed(b.elapsed) : ''].filter(Boolean).join(' · ');
}
function syncGroupHead(group) {
  $('#chat-workspace').dataset.kind = group ? 'group' : 'dm';
  if (!group) return;
  setText($('#chat-title'), group.title);
  $('#group-status').textContent = `${group.subtitle} · ${groupStatusLabel(group)}`;
  $('#group-pin').setAttribute('aria-pressed', String(Boolean(group.favorite)));
  $('#group-pin').setAttribute('aria-label', groupPinLabel(group));
}
function syncStage() {
  if (!currentConversation || !onChatPage()) return;
  const group = openGroupForView(), b = seatedBot(group);
  if (!b) return;
  const mood = b.mentioned ? expressionFor(b) : b.state;
  syncGroupHead(group);
  syncSeat(b, mood);
  syncHello(b, group, mood);
  settlePerch(saying(b, group, mood));
}
function settlePerch(words = $('#doing').textContent) {
  const greeting = !$('#hello').hidden, down = !greeting && !isNearBottom(), pose = greeting || seat.swapping || !seat.cat ? 'away' : down ? 'duck' : 'sit';
  $('#to-bottom').hidden = !down;
  $('#perch').dataset.pose = pose;
  seat.cat?.hold(greeting);
  setText($('#doing'), words);
  $('#doing').classList.toggle('is-on', pose === 'sit' && Boolean(words));
}

const frontCat = () => hello.cat || seat.cat;
function watchTyping(text) {
  if (openGroupForView()) syncStage();
  frontCat()?.look(Math.min(1, text.length / 60 - 0.1), 0.9);
}
function greetSender() {
  seat.cat?.hold(false);
  seat.cat?.jump();
}
document.addEventListener('pointermove', e => {
  if (e.pointerType === 'touch' || !seat.cat || hello.cat || !onChatPage()) return;
  const box = $('#perch-seat').getBoundingClientRect();
  seat.cat.look((e.clientX - box.left - box.width / 2) / 420, (e.clientY - box.top - box.height / 2) / 320);
}, { passive: true });
$('#group-pin').addEventListener('click', () => pinGroup(openGroupForView()));
$('#group-about').addEventListener('click', () => openGroupInfo(openGroupForView().id));
