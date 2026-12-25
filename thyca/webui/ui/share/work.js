'use strict';
const WORK_LINES = 3, WORK_LIMIT = 50;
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
/** The nearest date in a few letters: the line beside the dock keeps its room for the title. */
function chipDate(task) {
  const value = task.status === 'open' && (task.remind_at || task.due);
  if (!value) return '';
  if (!task.remind_at && isLate(value)) return 'Quá hạn';
  const short = dateText(value).replace('ngày mai', 'mai').replace(' lúc', '');
  return task.remind_at ? short : `Hạn ${short}`;
}
function taskNote(task) {
  const dates = taskDates(task);
  if (task.live) return [task.waiting_on ? `Chờ ${getBot(task.waiting_on)?.name || task.waiting_on}` : 'Đang làm', ...dates].join(' · ');
  if (dates.length) return dates.join(' · ');
  return task.status === 'cancelled' ? `Đã bỏ · ${taskDay(task)}` : taskDay(task);
}
function taskIcon(task) {
  if (task.live) return icon('task-live');
  return task.status === 'done' ? icon('check') : task.status === 'cancelled' ? icon('close') : icon('task');
}

/** The bot whose own chat is open, also while another page is shown, so coming back asks for nothing. A group room has no work of one bot. */
const workBot = () => getBot(convParts(currentConversation)?.bot_id);
function syncWork() {
  const id = workBot()?.id || '';
  if (id === work.id) return;
  work = { id, data: null, failed: false };
  renderWork();
  void loadWork();
}
async function loadWork() {
  const { id } = work, ticket = ++workTicket;
  if (!id) return;
  const data = await getJson(`/api/bots/${encodeURIComponent(id)}/work`).catch(() => null);
  if (ticket !== workTicket) return;
  work = data ? { id, data, failed: false } : { ...work, failed: true };
  renderWork();
}

const workTally = open => (open.length < WORK_LIMIT ? `${open.length}` : `${WORK_LIMIT}+`);
const workChip = (mark, text, note, live = false, date = '') => `<button type="button" class="work-chip" tabindex="-1" data-live="${live}" aria-label="${escapeHTML(`${text} · ${note}`)}"><span>${escapeHTML(text)}</span>${date ? `<small>${escapeHTML(date)}</small>` : ''}${mark}</button>`;
function renderWork() {
  const b = getBot(work.id), { open = [], schedule = null } = (b && work.data) || {}, button = $('#work-open');
  button.hidden = !b;
  setText($('#work-count'), open.length ? workTally(open) : '');
  if (b) {
    button.setAttribute('aria-label', `Việc của ${b.name}${work.data ? ` · ${workSummary(open)}` : ''}`);
    $('#work-chips').setAttribute('aria-label', `Việc của ${b.name}`);
  }
  const lines = open.slice(0, schedule ? WORK_LINES - 1 : WORK_LINES).map(task => workChip(taskIcon(task), task.title, taskNote(task), task.live, chipDate(task)));
  if (schedule) lines.push(workChip(icon('clock'), scheduleText(schedule.cron), nextRunText(b, schedule)));
  setMarkup($('#work-chips'), lines.join(''));
  if (!b) $('#work-dialog').close();
  else if ($('#work-dialog').open) renderWorkPanel();
}

const workSummary = open => (open.length ? `${workTally(open)} việc đang mở` : 'Không có việc nào đang mở');
const workRow = (mark, text, summary, note) => `<li>${mark}<div><b>${escapeHTML(text)}</b>${summary ? `<p>${escapeHTML(summary)}</p>` : ''}</div><small>${note.split(' · ').map(part => `<span>${escapeHTML(part)}</span>`).join(' · ')}</small></li>`;
const workPart = (title, rows, empty) => `<h3 class="info-section-title">${title}</h3>${rows.length ? `<ul class="live-list work-list">${rows.join('')}</ul>` : `<p class="info-copy">${escapeHTML(empty)}</p>`}`;
const taskRows = tasks => tasks.map(task => workRow(taskIcon(task), task.title, task.summary === task.title ? '' : task.summary, taskNote(task)));
function renderWorkPanel() {
  const b = getBot(work.id), { data, failed } = work, ask = b.system ? 'cứ nhắn ngay trong cuộc trò chuyện này' : `hãy nhắn cho ${bots.find(x => x.system)?.name || 'thyca'}`;
  $('#work-title').textContent = `Việc của ${b.name}`;
  $('#work-sub').textContent = data ? workSummary(data.open) : '';
  setMarkup($('#work-body'), [
    failed ? `<div class="work-failed" role="status"><p>${data ? 'Chưa tải được danh sách mới. Đây là danh sách lần trước.' : 'Chưa tải được danh sách việc.'}</p><button type="button" class="quiet-button" data-action="retry">${icon('retry')}Thử lại</button></div>` : data ? '' : '<p class="info-copy">Đang tải…</p>',
    data ? workPart('Đang mở', taskRows(data.open), `Khi ${b.name} nhận việc, việc đó sẽ hiện ở đây.`) : '',
    data ? workPart('Hẹn giờ', data.schedule ? [workRow(icon('clock'), scheduleText(data.schedule.cron), '', nextRunText(b, data.schedule))] : [], `Chưa hẹn giờ. Muốn ${b.name} tự chạy theo lịch, ${ask}.`) : '',
    data?.closed.length ? workPart('Xong gần đây', taskRows(data.closed)) : '',
  ].join(''));
}
function openWork() {
  if (setupLocked() || !getBot(work.id)) return;
  dock.stop();
  $('#work-open').focus();
  renderWorkPanel();
  $('#work-dialog').showModal();
}

$('#work-open').addEventListener('click', openWork);
$('#work-chips').addEventListener('click', e => { if (e.target.closest('.work-chip')) openWork(); });
$('#work-body').addEventListener('click', e => {
  if (!e.target.closest('[data-action="retry"]')) return;
  work.failed = false;
  renderWorkPanel();
  $('#work-dialog .dialog-close').focus();
  void loadWork();
});
