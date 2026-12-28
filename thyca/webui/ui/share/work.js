'use strict';
const WORK_LIMIT = 50;
const WEEKDAYS = ['chủ nhật', 'thứ Hai', 'thứ Ba', 'thứ Tư', 'thứ Năm', 'thứ Sáu', 'thứ Bảy', 'chủ nhật'];
let work = { id: '', data: null, failed: false }, workTicket = 0;

const capital = text => text[0].toUpperCase() + text.slice(1);
const listText = parts => [parts.slice(0, -1).join(', '), parts.at(-1)].filter(Boolean).join(' và ');
const clockText = (hour, minute) => `${Number(hour)}:${String(minute).padStart(2, '0')}`;
/** A cron schedule in plain words. One without plain words stays as it is written on the card. */
function scheduleText(cron) {
  const raw = `Lịch ${cron}`, fields = cron.trim().split(/\s+/), [minute, hour, date, month, weekday] = fields;
  if (fields.length !== 5 || month !== '*') return raw;
  const step = (field, size) => { const each = field === '*' ? 1 : Number(/^\*\/(\d+)$/.exec(field)?.[1]); return size % each === 0 ? each : 0; };
  const every = (each, unit) => `Mỗi ${each === 1 ? '' : `${each} `}${unit}`, daily = date === '*' && weekday === '*';
  if (daily && hour === '*' && step(minute, 60)) return every(step(minute, 60), 'phút');
  if (!/^[0-5]?\d$/.test(minute)) return raw;
  if (daily && step(hour, 24)) return every(step(hour, 24), 'giờ') + (Number(minute) ? `, phút thứ ${Number(minute)}` : '');
  if (!/^([01]?\d|2[0-3])(,([01]?\d|2[0-3]))*$/.test(hour)) return raw;
  const at = `lúc ${listText(hour.split(',').map(h => clockText(h, minute)))}`;
  if (daily) return `Mỗi ngày ${at}`;
  if (weekday === '*') return /^(0?[1-9]|[12]\d|3[01])$/.test(date) ? `Ngày ${Number(date)} hằng tháng ${at}` : raw;
  if (date !== '*' || !/^[0-7]([,-][0-7])*$/.test(weekday)) return raw;
  const span = weekday.split('-');
  if (span.length === 1) return `${capital(listText(weekday.split(',').map(day => WEEKDAYS[day])))} ${at}`;
  return span.length === 2 && !weekday.includes(',') ? `${capital(WEEKDAYS[span[0]])} đến ${WEEKDAYS[span[1]]} ${at}` : raw;
}
function nextRunText(b, schedule) {
  if (b.state === 'offline') return 'Đang tạm dừng';
  if (!schedule.next_run) return 'Lịch này không chạy được';
  const next = new Date(schedule.next_run);
  return `Lần tới: ${dayText(next).toLowerCase()} lúc ${clockText(next.getHours(), next.getMinutes())}`;
}

const taskDay = task => dayText(new Date(`${task.last_day}T00:00`));
/** `2026-12-28` is a whole day, `2026-12-28T15:00` a minute of it. Both are in the user's own time. */
function dateText(value) {
  const timed = value.includes('T'), when = new Date(timed ? value : `${value}T00:00`);
  return dayText(when).toLowerCase() + (timed ? ` lúc ${clockText(when.getHours(), when.getMinutes())}` : '');
}
const isLate = due => new Date(due.includes('T') ? due : `${due}T23:59:59`) < Date.now();
/** The dates of an open task, the reminder first. A closed task needs neither. */
function taskDates(task) {
  if (task.status !== 'open') return [];
  return [task.remind_at && `Nhắc ${dateText(task.remind_at)}`, task.due && `${isLate(task.due) ? 'Quá hạn từ' : 'Hạn'} ${dateText(task.due)}`].filter(Boolean);
}
function taskNote(task) {
  const dates = taskDates(task);
  if (task.live) return [task.waiting_on ? `Chờ ${getBot(task.waiting_on)?.name || task.waiting_on}` : 'Đang làm', ...dates].join(' · ');
  if (dates.length) return dates.join(' · ');
  if (task.status === 'open') return '';
  return task.status === 'cancelled' ? `Đã bỏ · ${taskDay(task)}` : taskDay(task);
}

/** The bot whose own chat is open, also while another page is shown, so coming back asks for nothing. A group room has no work of one bot. */
const workBot = () => getBot(convParts(currentConversation)?.bot_id);
function syncWork() {
  const id = workBot()?.id || '';
  if (id === work.id) { if (!id) renderRoom(); return; }
  work = { id, data: null, failed: false };
  renderWork();
  void loadWork();
}
async function loadWork() {
  const { id } = work, ticket = ++workTicket;
  if (!id) return;
  const data = await getJson(`/api/bots/${encodeURIComponent(id)}/work`).catch(() => null);
  if (ticket !== workTicket) return;
  work = data ? { id, data: { open: [], closed: [], schedule: null, ...data }, failed: false } : { ...work, failed: true };
  renderWork();
}

const workTally = open => (open.length < WORK_LIMIT ? `${open.length}` : `${WORK_LIMIT}+`);
function renderWork() {
  const b = getBot(work.id), { open = [] } = (b && work.data) || {}, button = $('#work-open');
  button.hidden = !b;
  setText($('#work-count'), open.length ? workTally(open) : '');
  if (!b) { $('#work-dialog').close(); renderRoom(); return; }
  button.setAttribute('aria-label', `Việc của ${b.name}${work.data ? ` · ${workSummary(open)}` : ''}`);
  renderWorkPanel();
}

const workSummary = open => (open.length ? `${workTally(open)} việc đang mở` : 'Không có việc nào đang mở');
const noteMarkup = note => (note ? `<small>${note.split(' · ').map(part => `<span>${escapeHTML(part)}</span>`).join(' · ')}</small>` : '');
const workRow = (mark, text, note) => `<li>${mark}<div><b>${escapeHTML(text)}</b></div>${noteMarkup(note)}</li>`;
const workPart = (title, rows, empty) => `<h3 class="info-section-title">${title}</h3>${rows.length ? `<ul class="live-list work-list">${rows.join('')}</ul>` : `<p class="info-copy">${escapeHTML(empty)}</p>`}`;
/** A task the bot is on right now has no button: a mark in the list would not stop the bot. */
const taskButton = (task, status, label, body, name) => `<button type="button" class="${name}" data-task="${escapeHTML(task.memory_id)}" data-status="${status}" title="${label}" aria-label="${label}: ${escapeHTML(task.title)}">${body}</button>`;
/** Tasks whose description the user has opened, so a new answer does not close them. */
const shownTasks = new Set();
function taskRow(task) {
  const open = task.status === 'open', closed = !open && !task.live, key = task.memory_id || task.title;
  const fixed = task.live || !task.memory_id, droppable = open && !fixed, summary = task.summary === task.title ? '' : task.summary;
  const more = Boolean(summary) || droppable || task.title.length > 50, shown = more && shownTasks.has(key);
  const name = ['is-task', closed && `is-closed is-${task.status}`, open && task.due && isLate(task.due) && 'is-late'].filter(Boolean).join(' ');
  const mark = fixed ? '' : open ? taskButton(task, 'done', 'Đánh dấu xong', icon('check'), 'task-mark') : taskButton(task, 'open', 'Mở lại', icon(task.status === 'done' ? 'check' : 'close'), 'task-mark');
  const drop = droppable ? taskButton(task, 'cancelled', 'Bỏ việc này', 'Bỏ việc này', 'task-drop') : '';
  const title = `<b>${escapeHTML(task.title)}</b>`;
  return `<li class="${name}"><div class="task-name">${mark}${more ? `<button type="button" class="task-title" data-more="${escapeHTML(key)}" aria-expanded="${shown}">${title}</button>` : title}</div>${summary ? `<p>${escapeHTML(summary)}</p>` : ''}${noteMarkup(taskNote(task))}${drop}</li>`;
}
function toggleTask(e) {
  const button = e.target.closest('[data-more]');
  if (!button) return;
  const shown = button.getAttribute('aria-expanded') !== 'true';
  shownTasks[shown ? 'add' : 'delete'](button.dataset.more);
  button.setAttribute('aria-expanded', String(shown));
}
const taskRows = tasks => tasks.map(taskRow);
function renderWorkPanel() {
  const b = getBot(work.id), { data, failed } = work;
  $('#work-title').textContent = `Việc của ${b.name}`;
  $('#work-sub').textContent = data ? workSummary(data.open) : '';
  setText($('#work-side-title'), `Việc của ${b.name}`);
  const html = [
    failed ? `<div class="work-failed notice s-error" role="status"><p>${data ? 'Chưa tải được danh sách mới. Đây là danh sách lần trước.' : 'Chưa tải được danh sách việc.'}</p><button type="button" class="quiet-button" data-action="retry">${icon('retry')}Thử lại</button></div>` : data ? '' : '<p class="info-copy">Đang tải…</p>',
    data ? workPart('Đang mở', taskRows(data.open), 'Chưa có việc nào.') : '',
    data ? workPart('Lịch tự chạy', data.schedule ? [workRow(icon('clock'), scheduleText(data.schedule.cron), nextRunText(b, data.schedule))] : [], 'Chưa có lịch.') : '',
    data?.closed.length ? workPart('Xong gần đây', taskRows(data.closed)) : '',
  ].join('');
  setMarkup($('#work-body'), html);
  setMarkup($('#work-side-body'), html);
}
/** A group room has no work of one bot, so its side says what each member is doing now. */
function renderRoom() {
  const group = openGroupForView();
  setText($('#work-side-title'), group ? 'Trong nhóm' : 'Việc');
  setMarkup($('#work-side-body'), group ? `<ul class="live-list work-list">${group.bots.map(getBot).filter(Boolean).map(b => workRow(`<i class="side-dot" style="${paletteStyle(b)}"></i>`, b.name, botView(b).doing)).join('')}</ul>` : '');
}
function openWork() {
  if (setupLocked() || !getBot(work.id)) return;
  dock.stop();
  $('#work-open').focus();
  renderWorkPanel();
  $('#work-dialog').showModal();
}

$('#work-open').addEventListener('click', openWork);
function retryWork(e) {
  if (!e.target.closest('[data-action="retry"]')) return;
  work.failed = false;
  renderWorkPanel();
  if ($('#work-dialog').open) $('#work-dialog .dialog-close').focus();
  void loadWork();
}
const TASK_TOASTS = { done: 'Đã đánh dấu xong.', cancelled: 'Đã bỏ việc này.', open: 'Đã mở lại việc này.' };
async function markTask(e) {
  const button = e.target.closest('[data-task]'), body = e.currentTarget;
  if (!button || button.disabled) return;
  const { task, status } = button.dataset;
  button.disabled = true;
  try {
    await postJson('/api/memory/update', { memory_id: task, status });
    shownTasks.delete(task);
    await loadWork();
    toast(TASK_TOASTS[status]);
    if (e.detail === 0) body.querySelector('.task-mark')?.focus();
  } catch (err) {
    button.disabled = false;
    toast('Chưa đổi được: ' + err.message);
  }
}
for (const body of [$('#work-body'), $('#work-side-body')]) {
  body.addEventListener('click', retryWork);
  body.addEventListener('click', toggleTask);
  body.addEventListener('click', markTask);
}
