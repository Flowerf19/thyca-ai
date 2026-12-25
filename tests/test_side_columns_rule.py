"""Approved side-column rules R3-R6 and R8 on the browserless page harness."""
import shutil
from pathlib import Path

import pytest
from test_team_frontend import _run
from test_webui_work import SEED


@pytest.fixture(scope="module")
def node() -> str:
    exe = shutil.which("node")
    if exe is None:
        pytest.skip("node is required for the browserless UI tests")
    return exe


def test_r3_group_chips_list_every_group_in_panel_order_with_parts_and_empty_sentence(node: str) -> None:
    out = _run(node, SEED + r"""
        bots.length = 0;
        bots.push(...roster([{ id: 'thyca', name: 'Thyca', system: true }, { id: 'coder', name: 'Coder' }, { id: 'designer', name: 'Designer' }]));
        groups.length = 0;
        groups.push(...[1, 2, 3, 4, 5, 6].map(n => ({
            id: 'g' + n, title: 'Nhóm ' + n, subtitle: 'Mô tả ' + n, bots: ['thyca', 'coder'], updatedAtMs: n * 100, favorite: n === 2,
        })));
        renderTeam();
        const panelOrder = $$('#team-bot-list .group-card').map(el => el.dataset.group);
        const chips = $$('#group-chips .group-chip');
        const shapes = chips.map(chip => {
            const first = chip.firstElementChild, cluster = $('.group-cluster', chip), small = $('small', chip), row = chip.closest('.group-row');
            return {
                rowChildren: row.children.map(el => [el.tag, el.className]),
                inRow: row?.children[0] === chip && row?.children[1]?.matches('details.row-menu') === true,
                menuDoes: $$('[data-does]', row).map(el => [el.dataset.does, el.dataset.group, el.textContent.trim()]),
                directTags: chip.children.map(el => el.tag),
                firstTag: first?.tag ?? null,
                firstClass: first?.className ?? null,
                cluster: Boolean(cluster),
                afterCluster: cluster?.nextElementSibling?.tag ?? null,
                id: chip.dataset.groupId,
                name: first?.textContent ?? null,
                note: small?.textContent ?? null,
                smallIsLast: small === chip.lastElementChild,
            };
        });
        setGroupActivity('g4', 'coder');
        const workingSmall = $('small', $(`.group-chip[data-group-id="g4"]`))?.textContent ?? null;
        const idleSmall = $('small', $(`.group-chip[data-group-id="g1"]`))?.textContent ?? null;
        const g1NoteAfterIdle = (() => { const chip = $(`.group-chip[data-group-id="g1"]`), cluster = $('.group-cluster', chip); return chip.children.slice(chip.children.indexOf(cluster) + 1).map(el => el.tag); })();
        const titles = Object.fromEntries(groups.map(g => [g.id, g.title]));
        setGroupActivity(null);
        groups.length = 0;
        renderTeam();
        return {
            inSide: $('#group-side').contains($('#group-chips')),
            panelOrder,
            ids: chips.map(chip => chip.dataset.groupId),
            shapes,
            titles,
            workingSmall,
            idleSmall,
            g1NoteAfterIdle,
            emptyTags: $('#group-chips').children.map(el => el.tag),
            emptyText: $('#group-chips').textContent.trim(),
            leftChips: $$('#group-chips .group-chip').length,
        };
    """)
    assert out["inSide"] is True
    assert len(out["ids"]) == 6 and out["ids"] == out["panelOrder"]
    assert set(out["ids"]) == {f"g{i}" for i in range(1, 7)}
    for shape in out["shapes"]:
        assert shape["rowChildren"] == [["button", shape["rowChildren"][0][1]], ["details", "row-menu"]]
        assert shape["inRow"] is True and shape["cluster"] is True
        assert shape["directTags"][0] == "span" and shape["firstClass"] != "group-cluster" and shape["directTags"][1] == "span"
        assert shape["afterCluster"] is None and shape["note"] is None and shape["smallIsLast"] is False
        assert shape["name"] == out["titles"][shape["id"]] and shape["name"].startswith("Nhóm ")
        assert shape["menuDoes"] == [
            ["pin", shape["id"], "Bỏ ghim" if shape["id"] == "g2" else "Ghim lên đầu"],
            ["info", shape["id"], "Thông tin"],
            ["rename", shape["id"], "Đổi tên"],
            ["delete", shape["id"], "Xóa nhóm"],
        ]
    assert out["workingSmall"] == "Coder đang nói" and out["idleSmall"] is None and out["g1NoteAfterIdle"] == []
    assert out["emptyTags"] == ["p"] and out["emptyText"] and out["leftChips"] == 0


def test_r4_latest_title_opens_newest_group_over_pinned_and_new_or_empty_opens_form(node: str) -> None:
    out = _run(node, SEED + r"""
        groups.length = 0;
        groups.push(
            { id: 'g-old', title: 'Nhóm ghim', subtitle: 'x', bots: ['coder', 'thyca'], updatedAtMs: 100, favorite: true },
            { id: 'g-mid', title: 'Nhóm giữa', subtitle: 'x', bots: ['coder', 'thyca'], updatedAtMs: 500, favorite: false },
            { id: 'g-new', title: 'Nhóm mới', subtitle: 'x', bots: ['designer', 'coder'], updatedAtMs: 900, favorite: false },
        );
        renderTeam();
        const cards = $$('#team-bot-list .group-card').map(el => el.dataset.group);
        $('#group-latest').click();
        const latest = ThycaRouter.dispatched.at(-1);
        $('#group-dialog').close();
        $('#group-new').click();
        const byNew = $('#group-dialog').open;
        $('#group-dialog').close();
        groups.length = 0;
        renderTeam();
        $('#group-latest').click();
        return { pinnedAbove: cards.indexOf('g-old') < cards.indexOf('g-new'), latest, byNew, emptyLatest: $('#group-dialog').open };
    """)
    assert out == {
        "pinnedAbove": True,
        "latest": ["loadConversation", "group:g-new", "designer"],
        "byNew": True,
        "emptyLatest": True,
    }


def test_r5_group_name_required_blank_spaces_rejected_and_success_toast_names_group(node: str) -> None:
    out = _run(node, SEED + r"""
        const id = 'group-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', opened = [];
        globalThis.loadConversation = async (key, bot) => opened.push([key, bot]);
        const calls = installFetch((url, opts) => {
            if (url === '/api/groups' && opts.method === 'POST') return { group_id: id, kind: 'group' };
            if (url === '/api/conversations') return { conversations: [{ group_id: id, kind: 'group', title: 'Đội phản hồi', bots: ['thyca', 'coder', 'designer'], turns: 1 }] };
            return {};
        });
        const form = $('#group-form'), field = $('#group-name');
        const send = () => Promise.all(form.requestSubmit().results);
        const posted = () => calls.filter(([url, opts]) => url === '/api/groups' && opts.method === 'POST').map(([, opts]) => JSON.parse(opts.body));
        $('#group-new').click();
        field.value = '   ';
        await send();
        const blank = { posted: posted().length, toast: $('#toast').textContent, open: $('#group-dialog').open };
        field.value = '  Đội phản hồi  ';
        await send();
        return { required: field.getAttribute('required') !== null, blank, posted: posted(), toast: $('#toast').textContent, open: $('#group-dialog').open, opened };
    """)
    assert out["required"] is True
    assert out["blank"] == {"posted": 0, "toast": "Đặt tên cho nhóm trước đã.", "open": True}
    assert len(out["posted"]) == 1 and sorted(out["posted"][0]["bots"]) == ["coder", "designer", "thyca"] and out["posted"][0]["title"] == "Đội phản hồi"
    assert set(out["posted"][0]) == {"bots", "title"}
    assert out["toast"] == "Đã tạo nhóm Đội phản hồi." and out["open"] is False
    assert out["opened"] == [["group:group-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "thyca"]]


def test_r6_group_rename_form_posts_title_skips_blank_and_unnamed_field_is_empty(node: str) -> None:
    out = _run(node, SEED + r"""
        const store = { g1: 'Tên cũ', g2: groupTitleOf('') };
        const calls = installFetch((url, opts) => {
            const m = /^\/api\/groups\/([^/]+)\/title$/.exec(url);
            if (m && opts.method === 'POST') { store[m[1]] = JSON.parse(opts.body).title; return {}; }
            if (url === '/api/conversations') return { conversations: Object.entries(store).map(([id, title]) => ({ group_id: id, kind: 'group', title, bots: ['coder', 'designer'], turns: 1 })) };
            return {};
        });
        const sends = () => calls.filter(([url, opts]) => url.endsWith('/title') && opts.method === 'POST').map(([url, opts]) => [url, JSON.parse(opts.body)]);
        const sendForm = () => Promise.all($('.group-rename').requestSubmit().results);
        groups.length = 0;
        await refreshConversations();
        renderTeam();
        $(`[data-group="g1"] .info-button`).click();
        const form = $('.group-rename'), input = $('input', form);
        const start = { drawer: $('#bot-drawer').open, group: form.dataset.renameGroup, required: input.getAttribute('required') !== null, value: input.value };
        input.value = '   ';
        await sendForm();
        const afterBlank = sends().length;
        input.value = '  Tên mới  ';
        await sendForm();
        const afterRename = sends();
        openGroupInfo('g2');
        const unnamedInput = $('input', $('.group-rename'));
        const unnamed = { value: unnamedInput.value, required: unnamedInput.getAttribute('required') !== null };
        unnamedInput.value = '  ';
        await sendForm();
        return { start, afterBlank, afterRename, unnamed, total: sends().length };
    """)
    assert out["start"] == {"drawer": True, "group": "g1", "required": True, "value": "Tên cũ"}
    assert out["afterBlank"] == 0
    assert out["afterRename"] == [["/api/groups/g1/title", {"title": "Tên mới"}]]
    assert out["unnamed"] == {"value": "", "required": True}
    assert out["total"] == 1


def test_r8_work_side_body_matches_work_body_and_group_shows_each_member_doing(node: str) -> None:
    out = _run(node, SEED + r"""
        answers.coder = plate('coder', {
            schedule: { cron: '0 9 * * *', next_run: null },
            open: [task('Một', { live: true, last_day: null }), task('Hai')],
            closed: [task('Cũ', { status: 'done', last_day: day(1) })],
        });
        await show('dm:coder');
        const dm = {
            same: $('#work-side-body').innerHTML === $('#work-body').innerHTML,
            rows: $$('#work-side-body li').length,
            title: $('#work-side-title').textContent,
        };
        setGroupActivity('g1', 'coder');
        await show('group:g1');
        const group = groups.find(g => g.id === 'g1');
        const doing = group.bots.map(id => botView(getBot(id)).doing);
        const rows = $$('#work-side-body li');
        return {
            dm,
            groupTitle: $('#work-side-title').textContent,
            memberCount: group.bots.length,
            names: rows.map(li => $('b', li).textContent),
            memberNames: group.bots.map(id => getBot(id).name),
            notes: rows.map(li => $('small', li).textContent),
            doing,
        };
    """)
    assert out["dm"] == {"same": True, "rows": 4, "title": "Việc của Coder"}
    assert out["groupTitle"] == "Trong nhóm"
    assert len(out["names"]) == out["memberCount"] == 2 and out["names"] == out["memberNames"]
    assert out["notes"] == out["doing"] and all(text for text in out["notes"])


def test_p1_description_shows_only_after_click_and_stays_open_on_new_answer(node: str) -> None:
    out = _run(node, SEED + r"""
        const shortPlain = 'Việc gọn không mô tả', longPlain = 'Một tiêu đề dài hơn năm mươi ký tự để phải mở mới xem hết được chữ';
        answers.coder = plate('coder', { open: [
            task('Việc có mô tả', { memory_id: 'm1', summary: 'Chi tiết mô tả cần bấm mới hiện', due: day(-1) }),
            task(shortPlain, { memory_id: null, summary: '' }),
            task(longPlain, { memory_id: null, summary: '' }),
        ] });
        await show('dm:coder');
        const rows = () => $$('#work-side-body li.is-task');
        const read = () => rows().map(li => ({
            tag: li.tag, cls: li.className,
            nameFirst: li.firstElementChild?.className === 'task-name',
            title: $('.task-name b', li)?.textContent ?? null,
            desc: $('p', li)?.textContent ?? null,
            date: $('small', li)?.textContent ?? null,
            more: $('button.task-title', li)?.getAttribute('aria-expanded') ?? null,
            moreData: $('button.task-title', li)?.dataset.more ?? null,
            moreText: $('button.task-title b', li)?.textContent ?? null,
        }));
        const initial = read();
        const button = $('button.task-title[data-more]', rows()[0]);
        button.click();
        const opened = $('button.task-title', rows()[0]).getAttribute('aria-expanded');
        $('button.task-title', rows()[0]).click();
        const closedAgain = $('button.task-title', rows()[0]).getAttribute('aria-expanded');
        $('button.task-title', rows()[0]).click();
        answers.coder = plate('coder', { open: [task('Việc có mô tả', { memory_id: 'm1', summary: 'Mô tả từ câu trả lờ mới', due: day(-1) }), task(shortPlain, { memory_id: null, summary: '' }), task(longPlain, { memory_id: null, summary: '' })] });
        await loadWork();
        const afterRedraw = $('button.task-title', rows()[0]).getAttribute('aria-expanded');
        return { initial, opened, closedAgain, afterRedraw, descAfterRedraw: $('p', rows()[0]).textContent };
    """)
    assert out["initial"] == [
        {"tag": "li", "cls": "is-task", "nameFirst": True, "title": "Việc có mô tả", "desc": "Chi tiết mô tả cần bấm mới hiện", "date": "Hạn ngày mai", "more": "false", "moreData": "m1", "moreText": "Việc có mô tả"},
        {"tag": "li", "cls": "is-task", "nameFirst": True, "title": "Việc gọn không mô tả", "desc": None, "date": None, "more": None, "moreData": None, "moreText": None},
        {"tag": "li", "cls": "is-task", "nameFirst": True, "title": "Một tiêu đề dài hơn năm mươi ký tự để phải mở mới xem hết được chữ", "desc": None, "date": None, "more": "false", "moreData": "Một tiêu đề dài hơn năm mươi ký tự để phải mở mới xem hết được chữ", "moreText": "Một tiêu đề dài hơn năm mươi ký tự để phải mở mới xem hết được chữ"},
    ]
    assert out["opened"] == "true" and out["closedAgain"] == "false" and out["afterRedraw"] == "true"
    assert out["descAfterRedraw"] == "Mô tả từ câu trả lờ mới"
    css = (Path(__file__).resolve().parents[1] / "thyca/webui/ui/share/team.css").read_text(encoding="utf-8")
    compact = " ".join(css.split())
    assert '.is-task .task-name:not(:has([aria-expanded="true"]))~:is(p,.task-drop){display:none}' in compact


def test_p2_saved_task_status_buttons_post_reload_and_toast(node: str) -> None:
    out = _run(node, SEED + r"""
        let failNext = false;
        const state = {
            open: [
                task('Việc mở', { memory_id: 'm-open', summary: 'Có mô tả' }),
                task('Việc bỏ', { memory_id: 'm-drop' }),
                task('Việc lỗi', { memory_id: 'm-fail' }),
                task('Việc sống', { memory_id: 'm-live', live: true, last_day: null }),
                task('Việc không id', { memory_id: null }),
            ],
            closed: [task('Việc đã xong', { memory_id: 'm-done', status: 'done' })],
        };
        const calls = installFetch((url, opts) => {
            if (url === '/api/memory/update' && opts.method === 'POST') {
                if (failNext) return { ok: false, status: 503, json: async () => ({ error: 'máy chủ lỗi' }) };
                const body = JSON.parse(opts.body);
                for (const list of ['open', 'closed']) {
                    const hit = state[list].find(t => t.memory_id === body.memory_id);
                    if (hit) { state[list] = state[list].filter(t => t !== hit); state[body.status === 'open' ? 'open' : 'closed'].push({ ...hit, status: body.status }); }
                }
                return { ok: true };
            }
            const id = /^\/api\/bots\/(.+)\/work$/.exec(url)?.[1];
            return id ? plate(id, state) : {};
        });
        await show('dm:coder');
        const snapshot = () => $$('#work-side-body li.is-task').map(li => ({
            title: $('b', li).textContent,
            cls: li.className,
            marks: $$('button.task-mark', li).map(b => [b.dataset.task, b.dataset.status, b.title, b.getAttribute('aria-label'), b.disabled]),
            drops: $$('button.task-drop', li).map(b => [b.dataset.task, b.dataset.status, b.textContent]),
        }));
        const before = snapshot();
        const workGets = () => calls.filter(([url, opts]) => opts?.method !== 'POST' && /\/api\/bots\/[^/]+\/work$/.test(url)).length;
        const askedBefore = workGets();
        const posts = () => calls.filter(([url, opts]) => url === '/api/memory/update' && opts.method === 'POST').map(([, opts]) => JSON.parse(opts.body));
        const fire = async el => { await Promise.all(el.click().results); await tick(); };

        await fire($('#work-side-body button.task-mark[data-task="m-open"][data-status="done"]'));
        const afterDone = { toast: $('#toast').textContent, posts: posts(), asked: workGets() - askedBefore };

        await fire($('#work-side-body button.task-drop[data-task="m-drop"]'));
        const afterDrop = { toast: $('#toast').textContent, posts: posts() };

        await fire($('#work-side-body button.task-mark[data-task="m-done"][data-status="open"]'));
        const afterReopen = { toast: $('#toast').textContent, posts: posts(), after: snapshot() };

        failNext = true;
        await fire($('#work-side-body button.task-mark[data-task="m-fail"][data-status="done"]'));
        const failedButton = $('#work-side-body button.task-mark[data-task="m-fail"]');
        const afterFail = {
            toast: $('#toast').textContent,
            buttonWorks: Boolean(failedButton && !failedButton.disabled),
            posts: posts(),
        };
        failNext = false;
        await fire(failedButton);
        const afterRetry = { toast: $('#toast').textContent, posts: posts() };
        return { before, askedBefore, afterDone, afterDrop, afterReopen, afterFail, afterRetry };
    """)
    assert out["before"] == [
        {"title": "Việc mở", "cls": "is-task", "marks": [["m-open", "done", "Đánh dấu xong", "Đánh dấu xong: Việc mở", False]], "drops": [["m-open", "cancelled", "Bỏ việc này"]]},
        {"title": "Việc bỏ", "cls": "is-task", "marks": [["m-drop", "done", "Đánh dấu xong", "Đánh dấu xong: Việc bỏ", False]], "drops": [["m-drop", "cancelled", "Bỏ việc này"]]},
        {"title": "Việc lỗi", "cls": "is-task", "marks": [["m-fail", "done", "Đánh dấu xong", "Đánh dấu xong: Việc lỗi", False]], "drops": [["m-fail", "cancelled", "Bỏ việc này"]]},
        {"title": "Việc sống", "cls": "is-task", "marks": [], "drops": []},
        {"title": "Việc không id", "cls": "is-task", "marks": [], "drops": []},
        {"title": "Việc đã xong", "cls": "is-task is-closed is-done", "marks": [["m-done", "open", "Mở lại", "Mở lại: Việc đã xong", False]], "drops": []},
    ]
    assert out["afterDone"]["posts"] == [{"memory_id": "m-open", "status": "done"}]
    assert out["afterDone"]["asked"] == 1 and out["afterDone"]["toast"] == "Đã đánh dấu xong."
    assert out["afterDrop"]["posts"][-1] == {"memory_id": "m-drop", "status": "cancelled"} and out["afterDrop"]["toast"] == "Đã bỏ việc này."
    assert out["afterReopen"]["posts"][-1] == {"memory_id": "m-done", "status": "open"} and out["afterReopen"]["toast"] == "Đã mở lại việc này."
    reopened = [row for row in out["afterReopen"]["after"] if row["title"] == "Việc đã xong"]
    assert reopened == [{"title": "Việc đã xong", "cls": "is-task", "marks": [["m-done", "done", "Đánh dấu xong", "Đánh dấu xong: Việc đã xong", False]], "drops": [["m-done", "cancelled", "Bỏ việc này"]]}]
    assert out["afterFail"]["toast"].startswith("Chưa đổi được: ") and out["afterFail"]["buttonWorks"] is True
    assert out["afterFail"]["posts"][-1] == {"memory_id": "m-fail", "status": "done"} and len(out["afterFail"]["posts"]) == 4
    assert out["afterRetry"]["toast"] == "Đã đánh dấu xong." and out["afterRetry"]["posts"][-1] == {"memory_id": "m-fail", "status": "done"}


def test_p3_work_headings_empty_texts_classes_and_no_status_icons(node: str) -> None:
    out = _run(node, SEED + r"""
        answers.coder = plate('coder', {
            schedule: null,
            open: [task('Trễ hạn', { due: day(1) })],
            closed: [task('Đã xong trễ', { status: 'done', due: day(1) }), task('Đã bỏ', { status: 'cancelled' })],
        });
        await show('dm:coder');
        const tasks = $$('#work-side-body li.is-task');
        const filled = {
            heads: $$('#work-side-body h3').map(el => el.textContent),
            classes: tasks.map(li => li.className),
            iconsPerTask: tasks.map(li => $$('use', li).length + $$('svg', li).length),
        };
        answers.coder = plate('coder', { schedule: null, open: [], closed: [] });
        await loadWork();
        const empty = {
            heads: $$('#work-side-body h3').map(el => el.textContent),
            texts: $$('#work-side-body p.info-copy').map(el => el.textContent),
            taskRows: $$('#work-side-body li.is-task').length,
        };
        return { filled, empty };
    """)
    assert out["filled"] == {
        "heads": ["Đang mở", "Lịch tự chạy", "Xong gần đây"],
        "classes": ["is-task is-late", "is-task is-closed is-done", "is-task is-closed is-cancelled"],
        "iconsPerTask": [0, 0, 0],
    }
    assert out["empty"] == {"heads": ["Đang mở", "Lịch tự chạy"], "texts": ["Chưa có việc nào.", "Chưa có lịch."], "taskRows": 0}


def test_p5_group_delete_confirm_and_rename_opens_name_field(node: str) -> None:
    out = _run(node, SEED + r"""
        HTMLElement.prototype.select = function() { this.selectedByHarness = true; };
        let answer = false, confirms = [];
        window.confirm = message => { confirms.push(message); return answer; };
        let rows = [{ group_id: 'g1', kind: 'group', title: 'Nhóm một', bots: ['coder', 'designer'], turns: 0 }, { group_id: 'g2', kind: 'group', title: 'Nhóm hai', bots: ['coder', 'designer'], turns: 0 }];
        const calls = installFetch((url, opts) => {
            if (url === '/api/conversations') return { conversations: rows };
            const m = /^\/api\/groups\/([^/]+)$/.exec(url);
            if (m && opts.method === 'DELETE') { rows = rows.filter(r => r.group_id !== m[1]); return { ok: true }; }
            return {};
        });
        groups.length = 0;
        await refreshConversations();
        renderTeam();
        const act = async (does, id) => { $(`#group-chips [data-does="${does}"][data-group="${id}"]`).click(); for (let i = 0; i < 6; i += 1) await tick(); };
        const deletes = () => calls.filter(([url, opts]) => url.startsWith('/api/groups/') && opts.method === 'DELETE').map(([url]) => url);

        await act('delete', 'g1');
        const afterNo = { deletes: deletes(), chips: $$('#group-chips .group-chip').map(el => el.dataset.groupId), confirms: [...confirms] };

        answer = true;
        await act('delete', 'g1');
        const afterYes = { deletes: deletes(), chips: $$('#group-chips .group-chip').map(el => el.dataset.groupId), drawerOpen: $('#bot-drawer').open };

        await act('rename', 'g2');
        const input = $('.group-rename input');
        const afterRename = {
            drawerOpen: $('#bot-drawer').open,
            formGroup: $('.group-rename')?.dataset.renameGroup ?? null,
            inputTag: input?.tag ?? null,
            inputType: input?.type ?? null,
            inputRequired: input?.required ?? null,
            inputValue: input?.value ?? null,
            inputLabel: input?.closest('label')?.textContent ?? null,
            selected: input?.selectedByHarness ?? false,
            deletes: deletes(),
        };
        return { afterNo, afterYes, afterRename };
    """)
    assert out["afterNo"]["deletes"] == [] and out["afterNo"]["chips"] == ["g1", "g2"]
    assert len(out["afterNo"]["confirms"]) == 1 and "Nhóm một" in out["afterNo"]["confirms"][0]
    assert out["afterYes"]["deletes"] == ["/api/groups/g1"] and out["afterYes"]["chips"] == ["g2"]
    assert out["afterRename"]["deletes"] == ["/api/groups/g1"]
    assert out["afterRename"]["drawerOpen"] is True and out["afterRename"]["formGroup"] == "g2"
    assert out["afterRename"]["inputTag"] == "input" and out["afterRename"]["inputType"] == "text"
    assert out["afterRename"]["inputRequired"] is True and out["afterRename"]["inputValue"] == "Nhóm hai"
    assert out["afterRename"]["selected"] is True
