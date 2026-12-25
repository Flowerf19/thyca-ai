"""The work of the open bot in the right side column and its dialog.

`share/work.js` reads `GET /api/bots/<id>/work` for the bot whose own chat is
on screen and shows every open task and its schedule in `#work-side-body` (the
same content as `#work-body`), with `#work-open` opening the dialog on smaller
screens. The page runs in the small DOM of test_team_frontend.py; what it looks
like is tested in a real browser by test_webui_planets_e2e.py.
"""
import json
import re
import shutil

import pytest
from test_team_frontend import UI, _run

SEED = r"""
    bots.length = 0; groups.length = 0;
    bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true }, { id: 'coder', name: 'Coder' }, { id: 'designer', name: 'Designer' }]));
    groups.push({ id: 'g1', title: 'Nhóm 1', subtitle: 'x', bots: ['coder', 'designer'] });
    const day = ago => { const d = new Date(Date.now() - ago * 864e5); return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map(n => String(n).padStart(2, '0')).join('-'); };
    const task = (title, more = {}) => ({ title, summary: '', status: 'open', last_day: day(0), waiting_on: null, live: false, ...more });
    const plate = (id, more = {}) => ({ bot_id: id, schedule: null, open: [], closed: [], ...more });
    const answers = {};
    const asked = installFetch(url => {
        const id = /^\/api\/bots\/(.+)\/work$/.exec(url)?.[1];
        return id ? answers[id] ?? plate(id) : {};
    });
    const asks = () => asked.map(call => call[0]).filter(url => url.endsWith('/work')).map(url => url.split('/')[3]);
    const show = async key => { currentConversation = key; selectedBot = key.startsWith('dm:') ? key.slice(3) : selectedBot; updateCards(); await tick(); };
    const lines = () => $$('#work-side-body li').map(li => $('b', li).textContent);
    const sideNotes = () => $$('#work-side-body small').map(el => el.textContent);
"""


@pytest.fixture(scope="module")
def node() -> str:
    exe = shutil.which("node")
    if exe is None:
        pytest.skip("node is required for the browserless UI tests")
    return exe


def test_the_side_column_shows_all_work_without_a_limit(node: str) -> None:
    """Every open task and the schedule are in the right column without a
    click, in the order of the answer (tasks first, then the schedule), with
    their state marks and dates. The button still carries the open count."""
    out = _run(node, SEED + r"""
        const four = [task('Nén ảnh', { live: true, last_day: null }), task('Tải chữ', { live: true, last_day: null, waiting_on: 'designer' }), task('Dọn mã', { last_day: day(1) }), task('Ghi chú')];
        answers.coder = plate('coder', { open: four, schedule: { cron: '0 9 * * *', next_run: null } });
        answers.designer = plate('designer', { open: four.slice(2) });
        answers.thyca = plate('thyca', { open: four });
        const read = async id => { await show('dm:' + id); const lis = $$('#work-side-body li'), tasks = $$('#work-side-body li.is-task'); return { lines: lines(), notes: lis.map(li => $('small', li)?.textContent ?? null), classes: lis.map(li => li.className), taskIcons: tasks.reduce((n, li) => n + $$('use', li).length, 0), clock: $('use', lis.at(-1))?.getAttribute('href').slice(3) ?? null, scheduleText: $('b', lis.at(-1))?.textContent ?? null, count: $('#work-count').textContent, button: $('#work-open').getAttribute('aria-label'), sideTitle: $('#work-side-title').textContent, same: $('#work-side-body').innerHTML === $('#work-body').innerHTML, dialogOpen: $('#work-dialog').open }; };
        return { coder: await read('coder'), designer: await read('designer'), thyca: await read('thyca'), hidden: $('#work-open').hidden };
    """)
    assert out["coder"]["lines"] == ["Nén ảnh", "Tải chữ", "Dọn mã", "Ghi chú", "Mỗi ngày lúc 9:00"]
    assert out["coder"]["notes"] == ["Đang làm", "Chờ Designer", None, None, "Lịch này không chạy được"]
    assert out["coder"]["classes"] == ["is-task", "is-task", "is-task", "is-task", ""] and out["coder"]["taskIcons"] == 0
    assert out["coder"]["clock"] == "clock" and out["coder"]["scheduleText"] == "Mỗi ngày lúc 9:00"
    assert out["coder"]["count"] == "4" and out["coder"]["button"] == "Việc của Coder · 4 việc đang mở"
    assert out["coder"]["sideTitle"] == "Việc của Coder" and out["coder"]["same"] is True and out["coder"]["dialogOpen"] is False
    assert out["designer"]["lines"] == ["Dọn mã", "Ghi chú"] and out["designer"]["taskIcons"] == 0
    assert out["designer"]["notes"] == [None, None]
    assert out["thyca"]["lines"] == ["Nén ảnh", "Tải chữ", "Dọn mã", "Ghi chú"] and out["thyca"]["taskIcons"] == 0
    assert out["hidden"] is False

def test_a_task_says_its_date_and_its_reminder(node: str) -> None:
    """Each row in the side column notes the reminder and due dates. A day is
    over at midnight, a time when it has passed. Closed tasks have no dates."""
    out = _run(node, SEED + r"""
        const tomorrow = day(-1), late = day(1);
        answers.coder = plate('coder', { open: [
            task('Nộp thuế', { due: tomorrow, remind_at: `${tomorrow}T08:05` }), task('Gửi báo cáo', { due: late }), task('Hôm nay xong', { due: day(0) }),
            task('Đã trễ giờ', { due: `${late}T09:30` }), task('Nén ảnh', { live: true, due: tomorrow }), task('Không hạn', { due: null, remind_at: null }),
        ], closed: [task('Cũ', { status: 'done', due: late, remind_at: `${late}T08:00` })] });
        await show('dm:coder');
        const lis = $$('#work-side-body li');
        return {
            notes: lis.map(li => $('small', li)?.textContent ?? null), titles: lines(),
            panelNotes: $$('#work-body li').map(li => $('small', li)?.textContent ?? null),
            late: lis.filter(li => li.classList.contains('is-late')).map(li => $('b', li).textContent),
            closedClasses: lis.slice(6).map(li => li.className), taskIcons: $$('#work-body li.is-task use').length,
        };
    """)
    expected = [
        "Nhắc ngày mai lúc 8:05 · Hạn ngày mai", "Quá hạn từ hôm qua", "Hạn hôm nay",
        "Quá hạn từ hôm qua lúc 9:30", "Đang làm · Hạn ngày mai", None, "Hôm nay",
    ]
    assert out["notes"] == expected and out["panelNotes"] == expected
    assert out["titles"] == ["Nộp thuế", "Gửi báo cáo", "Hôm nay xong", "Đã trễ giờ", "Nén ảnh", "Không hạn", "Cũ"]
    assert out["late"] == ["Gửi báo cáo", "Đã trễ giờ"] and out["closedClasses"] == ["is-task is-closed is-done"] and out["taskIcons"] == 0

def test_a_long_list_says_that_there_may_be_more(node: str) -> None:
    """The server sends at most fifty saved tasks, so fifty is not the whole truth."""
    out = _run(node, SEED + r"""
        const many = n => Array.from({ length: n }, (_, i) => task('Việc ' + i));
        answers.coder = plate('coder', { open: many(49) });
        answers.designer = plate('designer', { open: many(50) });
        await show('dm:coder');
        const below = $('#work-count').textContent, belowRows = lines().length;
        await show('dm:designer');
        return [below, belowRows, $('#work-count').textContent, $('#work-open').getAttribute('aria-label'), lines().length];
    """)
    assert out == ["49", 49, "50+", "Việc của Designer · 50+ việc đang mở", 50]


def test_work_belongs_to_the_open_private_chat(node: str) -> None:
    """Another bot and a group room never show the work of the bot before, and
    an answer that comes too late is thrown away. The open bot is asked for
    once, however often the view is redrawn and other pages are visited. A group
    room shows its members instead of one bot's tasks."""
    out = _run(node, SEED + r"""
        answers.coder = plate('coder', { open: [task('Của coder')] });
        answers.designer = plate('designer', { open: [task('Của designer')] });
        await show('dm:coder');
        updateCards(); updateCards(); renderTeam();
        const once = [asks(), lines()];

        let late;
        const quick = globalThis.fetch;
        globalThis.fetch = async url => { if (url === '/api/bots/designer/work') await new Promise(done => { late = done; }); return quick(url); };
        await show('dm:designer');
        const waiting = [lines(), $('#work-open').getAttribute('aria-label'), $('#work-count').textContent];
        await show('dm:coder');
        late();
        await tick();
        const dropped = lines();

        await show('group:g1');
        const group = [$('#work-open').hidden, lines(), $('#work-count').textContent, $('#work-side-title').textContent];
        const total = asks().length;
        await loadWork();
        const idle = asks().length === total;
        await show('dm:coder');
        const seen = asks().length;
        ThycaRouter.page = 'memories'; updateCards();
        ThycaRouter.page = 'chat'; updateCards();
        await tick();
        return { once, waiting, dropped, group, idle, back: [asks().length - seen, lines()] };
    """)
    assert out["once"] == [["coder"], ["Của coder"]]
    assert out["waiting"] == [[], "Việc của Designer", ""]
    assert out["dropped"] == ["Của coder"]
    assert out["group"] == [True, ["Coder", "Designer"], "", "Trong nhóm"] and out["idle"] is True
    assert out["back"] == [0, ["Của coder"]]


def test_other_pages_have_no_work_button_or_columns() -> None:
    html = (UI / "chat/index.html").read_text(encoding="utf-8")
    for spot in ("work-open", "group-side", "work-side"):
        assert re.search(rf'<\w+ class="[^"]*\bchat-only\b[^"]*" id="{spot}"', html), spot

@pytest.mark.parametrize("cron, words", [
    ("* * * * *", "Mỗi phút"),
    ("*/15 * * * *", "Mỗi 15 phút"),
    ("0 * * * *", "Mỗi giờ"),
    ("5 * * * *", "Mỗi giờ, phút thứ 5"),
    ("0 */6 * * *", "Mỗi 6 giờ"),
    ("0 9 * * *", "Mỗi ngày lúc 9:00"),
    ("05 08,17 * * *", "Mỗi ngày lúc 8:05 và 17:05"),
    ("30 8 * * 1", "Thứ Hai lúc 8:30"),
    ("0 7 * * 0", "Chủ nhật lúc 7:00"),
    ("0 7 * * 7", "Chủ nhật lúc 7:00"),
    ("0 20 * * 2,4,6", "Thứ Ba, thứ Năm và thứ Bảy lúc 20:00"),
    ("0 9 * * 1-5", "Thứ Hai đến thứ Sáu lúc 9:00"),
    ("0 8 1 * *", "Ngày 1 hằng tháng lúc 8:00"),
])
def test_a_schedule_is_said_in_words(node: str, cron: str, words: str) -> None:
    assert _run(node, f"return scheduleText({json.dumps(cron)});") == words


@pytest.mark.parametrize("cron", [
    "*/7 * * * *", "0 */5 * * *", "0-30 9 * * *", "61 9 * * *", "0 24 * * *", "0 9 32 * *",
    "0 9 1 1 *", "0 9 1 * 1", "0 9 * * 1-3,5", "0 9 * * 8", "0 9 * * MON", "*/0 * * * *", "daily", "0 9 * *",
])
def test_a_schedule_without_plain_words_stays_as_written(node: str, cron: str) -> None:
    """Every seventh minute starts again each hour, a day and a weekday together
    mean either one, and the server refuses the rest. None of them gets words
    that say something else."""
    assert _run(node, f"return scheduleText({json.dumps(cron)});") == f"Lịch {cron}"


def test_the_next_run_is_honest(node: str) -> None:
    """Today, tomorrow or a date, in the time of the person. A paused bot and a
    schedule that never fires say so."""
    out = _run(node, SEED + r"""
        const at = (days, hour, minute) => { const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + days); d.setHours(hour, minute); return d; };
        const say = (next, state = 'idle') => nextRunText({ state }, { cron: '0 9 * * *', next_run: next && next.toISOString() });
        const far = at(9, 8, 30);
        return { today: say(at(0, 23, 59)), tomorrow: say(at(1, 9, 5)), far: say(far), date: far.toLocaleDateString('vi-VN', { day: 'numeric', month: 'numeric' }), never: say(null), paused: say(null, 'offline') };
    """)
    assert out["today"] == "Lần tới: hôm nay lúc 23:59"
    assert out["tomorrow"] == "Lần tới: ngày mai lúc 9:05"
    assert out["far"] == f"Lần tới: {out['date']} lúc 8:30"
    assert out["never"] == "Lịch này không chạy được" and out["paused"] == "Đang tạm dừng"


def test_the_panel_shows_all_of_it(node: str) -> None:
    """Open tasks, the schedule and what was closed last, each with its state.
    A note that only repeats the title is left out."""
    out = _run(node, SEED + r"""
        answers.coder = plate('coder', {
            schedule: { cron: '*/15 * * * *', next_run: new Date().toISOString() },
            open: [task('Nén ảnh', { live: true, last_day: null, summary: 'Còn 340 KB' }), task('Hỏi màu', { live: true, last_day: null, waiting_on: 'ghost' }), task('Dọn mã', { summary: 'Dọn mã' }), task('Ghi chú', { last_day: day(1) })],
            closed: [task('Sửa ảnh', { status: 'done', last_day: day(1), summary: 'Xong' }), task('Đổi kiểu', { status: 'cancelled', last_day: day(0) })],
        });
        await show('dm:coder');
        $('#work-open').click();
        const rows = $$('#work-body li').map(li => [li.className, $('b', li).textContent, $('p', li)?.textContent ?? '', $('small', li)?.textContent ?? null, Boolean($('button.task-title', li))]);
        const taskIcons = $$('#work-body li.is-task use').length, scheduleIcon = $('use', $$('#work-body li')[4])?.getAttribute('href').slice(3) ?? null;
        return { open: $('#work-dialog').open, title: $('#work-title').textContent, sub: $('#work-sub').textContent, heads: $$('#work-body h3').map(el => el.textContent), rows, taskIcons, scheduleIcon, stopped: __dock.stopped ?? null };
    """)
    assert out["open"] is True and out["title"] == "Việc của Coder" and out["sub"] == "4 việc đang mở"
    assert out["heads"] == ["Đang mở", "Lịch tự chạy", "Xong gần đây"]
    assert out["rows"][:4] == [
        ["is-task", "Nén ảnh", "Còn 340 KB", "Đang làm", True],
        ["is-task", "Hỏi màu", "", "Chờ ghost", False],
        ["is-task", "Dọn mã", "", None, False],
        ["is-task", "Ghi chú", "", None, False],
    ]
    assert out["rows"][4][:4] == ["", "Mỗi 15 phút", "", out["rows"][4][3]] and out["rows"][4][3].startswith("Lần tới: hôm nay lúc ") and out["rows"][4][4] is False
    assert out["scheduleIcon"] == "clock" and out["taskIcons"] == 0
    assert out["rows"][5:] == [["is-task is-closed is-done", "Sửa ảnh", "Xong", "Hôm qua", True], ["is-task is-closed is-cancelled", "Đổi kiểu", "", "Đã bỏ · Hôm nay", False]]


def test_an_empty_panel_says_how_work_gets_there(node: str) -> None:
    """Empty open tasks and empty schedules each say they are empty.
    There is no empty part for closed tasks."""
    out = _run(node, SEED + r"""
        const read = async id => { await show('dm:' + id); $('#work-open').click(); const text = [$('#work-sub').textContent, ...$$('#work-body h3,#work-body p').map(el => el.textContent)]; $('#work-dialog').close(); return text; };
        return { coder: await read('coder'), thyca: await read('thyca'), side: lines() };
    """)
    assert out["coder"] == ["Không có việc nào đang mở", "Đang mở", "Chưa có việc nào.", "Lịch tự chạy", "Chưa có lịch."]
    assert out["thyca"] == ["Không có việc nào đang mở", "Đang mở", "Chưa có việc nào.", "Lịch tự chạy", "Chưa có lịch."]
    assert out["side"] == []


def test_a_failed_request_is_said_and_can_be_tried_again(node: str) -> None:
    """The last list stays with a note that it is the last one. Without any
    list the panel only says that it failed. Trying again asks the server."""
    out = _run(node, SEED + r"""
        const down = { ok: false, status: 503, json: async () => ({ error: 'bot information unavailable' }) };
        const read = () => ({ note: $('#work-body .work-failed p')?.textContent || '', rows: $$('#work-body li').length, sub: $('#work-sub').textContent, lines: lines().length });
        answers.coder = down;
        await show('dm:coder');
        $('#work-open').click();
        const first = read();
        answers.coder = plate('coder', { open: [task('Nén ảnh')] });
        $('#work-dialog .work-failed button').click();
        const trying = { ...read(), text: $('#work-body').textContent, focus: document.activeElement.getAttribute('aria-label') };
        await tick();
        const back = read();
        answers.coder = down;
        await loadWork();
        const kept = read();
        $('#work-dialog .work-failed button').click();
        await tick();
        return { first, trying, back, kept, again: read(), asked: asks().length };
    """)
    assert out["first"] == {"note": "Chưa tải được danh sách việc.", "rows": 0, "sub": "", "lines": 0}
    assert out["trying"]["note"] == "" and out["trying"]["text"] == "Đang tải…" and out["trying"]["focus"] == "Đóng"
    assert out["back"] == {"note": "", "rows": 1, "sub": "1 việc đang mở", "lines": 1}
    assert out["kept"] == {"note": "Chưa tải được danh sách mới. Đây là danh sách lần trước.", "rows": 1, "sub": "1 việc đang mở", "lines": 1}
    assert out["again"] == out["kept"] and out["asked"] == 4


def test_words_of_a_bot_are_text_and_never_markup(node: str) -> None:
    """Titles, notes, names and schedules come from models and cards and stay
    plain text in the side column and the dialog."""
    out = _run(node, SEED + r"""
        const bad = '<img src=x onerror="x()">"\'&';
        getBot('coder').name = bad;
        answers.coder = plate('coder', { schedule: { cron: bad, next_run: null }, open: [task(bad, { summary: bad + '!', live: true, waiting_on: bad })], closed: [task(bad, { status: 'done' })] });
        await show('dm:coder');
        $('#work-open').click();
        getBot('designer').name = bad;
        await show('dm:designer');
        renderWorkPanel();
        const empty = $$('#work-side-body img').length;
        await show('dm:coder');
        renderWorkPanel();
        const clean = el => el.textContent === bad || el.textContent === 'Lịch ' + bad;
        return {
            drawn: $$('#work-side-body img,#work-body img').length + empty,
            line: sideNotes().some(text => text.includes('Chờ ' + bad)),
            sideTitle: $('#work-side-title').textContent === 'Việc của ' + bad,
            title: $('#work-title').textContent === 'Việc của ' + bad,
            rows: $$('#work-side-body li b').map(clean),
            panelRows: $$('#work-body li b').map(clean),
        };
    """)
    assert out == {"drawn": 0, "line": True, "sideTitle": True, "title": True, "rows": [True, True, True], "panelRows": [True, True, True]}

def test_work_is_read_again_when_it_may_have_changed(node: str) -> None:
    """After a tool that saves, opens or hands over work, after every turn and
    with the roster. Other tools do not ask for it."""
    out = _run(node, SEED + r"""
        const fetched = globalThis.fetch;
        globalThis.fetch = async (url, options) => (url === '/api/bots' ? { ok: true, status: 200, json: async () => ({ bots: [{ id: 'thyca', name: 'Thyca', system: true }, { id: 'coder', name: 'Coder' }] }) } : fetched(url, options));
        await show('dm:coder');
        const more = async act => { const before = asks().length; await act(); await tick(); return asks().length - before; };
        const token = { botId: 'coder', conversationId: 'dm:coder', node: document.createElement('article'), tools: [], timers: [] };
        runs.set('dm:coder', token);
        const after = {};
        for (const name of ['memory_task', 'memory_forget', 'task_open', 'bot_delegate', 'bot_send', 'memory_search', 'bot_fetch', 'bash'])
            after[name] = await more(() => handleStreamEvent(token, { type: 'tool.finished', name, bot_id: 'coder', call_id: name }));
        const finished = await more(() => finishTurn(token, { messages: [] }));
        runs.set('dm:coder', token);
        const cancelled = await more(() => cancelTurn(token, 'Đã dừng lượt trả lời.', 'đã dừng'));
        const synced = await more(syncRoster);
        return { after, finished, cancelled, synced, who: [...new Set(asks())] };
    """)
    assert out["after"] == {"memory_task": 1, "memory_forget": 1, "task_open": 1, "bot_delegate": 1, "bot_send": 1, "memory_search": 0, "bot_fetch": 0, "bash": 0}
    assert out["finished"] == 1 and out["cancelled"] == 1 and out["synced"] == 1
    assert out["who"] == ["coder"]


def test_opening_work_goes_back_to_the_button_focus_and_setup_lock(node: str) -> None:
    """`#work-open` opens the work dialog and gives focus back to that button
    (the focus anchor of the panel). Before setup is done nothing opens."""
    out = _run(node, SEED + r"""
        answers.coder = plate('coder', { open: [task('Nén ảnh')] });
        await show('dm:coder');
        $('#work-open').click();
        const clicked = [$('#work-dialog').open, document.activeElement.id];
        $('#work-dialog').close();
        const state = ThycaRouter.setupState;
        ThycaRouter.setupState = () => 'vault_locked';
        openWork();
        const locked = $('#work-dialog').open;
        ThycaRouter.setupState = state;
        return { clicked, locked };
    """)
    assert out == {"clicked": [True, "work-open"], "locked": False}

def test_the_panel_follows_new_answers_and_closes_with_its_bot(node: str) -> None:
    out = _run(node, SEED + r"""
        answers.coder = plate('coder', { open: [task('Nén ảnh')] });
        await show('dm:coder');
        $('#work-open').click();
        answers.coder = plate('coder', { closed: [task('Nén ảnh', { status: 'done' })] });
        await loadWork();
        const live = [$('#work-sub').textContent, $$('#work-body li.is-task').map(li => li.className), lines(), $$('#work-body li.is-task use').length];
        bots.splice(bots.indexOf(getBot('coder')), 1);
        updateCards();
        return { live, open: $('#work-dialog').open, hidden: $('#work-open').hidden };
    """)
    assert out["live"] == ["Không có việc nào đang mở", ["is-task is-closed is-done"], ["Nén ảnh"], 0]
    assert out["open"] is False and out["hidden"] is True


def test_only_one_script_reads_the_work_of_a_bot() -> None:
    """Every other place asks `loadWork`, so there is one list and one place that
    drops late answers."""
    readers = [script.name for script in UI.rglob("*.js") if re.search(r"/work\b[`'\"]", script.read_text(encoding="utf-8"))]
    assert readers == ["work.js"]
