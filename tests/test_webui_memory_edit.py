"""The Nhật ký page (ui/memories/js/memories.js) on the shared page runner.

The page uses one compact status tab strip + kind/search controls (no reload
button or duplicate dropdown) above a collapsed-by-default `<details>` leaf
list grouped by day and paged 60 leaves at a time. Flagged leaves (expiring /
suggest-removal) highlight in red (`is-alert`), clicking a row expands its
content + clean metadata (no technical ID) + actions, and typing a search
auto-expands matching rows.
"""
from __future__ import annotations

import shutil

import pytest
from test_team_frontend import _run

_KIT = r"""
/* What the memory endpoints answer, and what the page asked for, said and wrote in the address. */
Object.assign(globalThis, {
  team: [{ id: 'coder', name: 'Coder', role: 'dev' }, { id: 'researcher', name: 'Researcher', role: 'research' }],
  LEAF: {
    chunk_id: 'c1', memory_id: 's1', heading: '## 09:30 — Trang một',
    snippet: '- Nội dung một', timeline_day: '2026-09-20',
    get_count: 1, search_count: 2, bots: ['coder'], kind: 'habit',
    habit: 'viết', status: 'open',
  },
  answer: () => ({ bot_id: null, total: 0, leaves: [] }),
  save: () => ({ ok: true }),
  calls: { gets: [], posts: [], toasts: [], confirms: 0, routes: [] },
  scope: () => ({
    scope: memState.scope, highlighted: ThycaRouter.highlighted, url: ctx.route.search,
    chip: $('#memory-scope').textContent, clears: $('#memory-scope button')?.getAttribute('aria-label') ?? null,
  }),
  press: act => { $(`#memory-leaves [data-act="${act}"]`).click(); return tick(); },
  tab: filter => $(`#memory-stats [data-stat-filter="${filter}"]`).click(),
  search: text => { $('#memory-search').value = text; $('#memory-search').fire('input'); },
});
installFetch((url, options) => {
  if (url === '/api/bots') return { bots: team };
  if (!url.startsWith('/api/memory/')) return {};
  if (options.method !== 'POST') { calls.gets.push(url); return answer(url); }
  calls.posts.push({ url, body: JSON.parse(options.body) });
  return save(url);
});
toast = text => { calls.toasts.push(text); };
confirm = () => { calls.confirms += 1; return true; };
const update = ctx.updateRoute;
ctx.updateRoute = parts => { calls.routes.push(parts); update.call(ctx, parts); };
"""

_SCENARIOS = {
    "stats": (r"""
answer = () => ({ bot_id: null, total: 3, used: 2, unused: 1, searched: 1, untouched: 1,
  expiring: [], suggest_removal: [], leaves: [LEAF] });
""", r"""
return {
  gets: calls.gets,
  stats: $('#memory-stats').innerHTML,
  leaves: $('#memory-leaves').innerHTML,
  count: $('#memory-count').textContent,
  scope: scope(),
  page: ctx.root.innerHTML,
};
"""),

    "scope": ("", r"""
/* An answer for another scope than the one asked for is rejected. */
answer = () => ({ bot_id: null, total: 81, leaves: [LEAF] });
__controller.selectBot('coder');
await tick();
const mismatch = {
  status: $('#memory-status').textContent,
  statusCls: $('#memory-status').className,
  statsNull: memState.stats === null,
  leaves: $('#memory-leaves').innerHTML,
};
answer = url => (url.includes('bot_id=coder')
  ? { bot_id: 'coder', total: 1, used: 1, unused: 0, searched: 1, untouched: 0,
      expiring: [], suggest_removal: [], leaves: [LEAF] }
  : { bot_id: null, total: 0, leaves: [] });
await loadStats();
return {
  gets: calls.gets, routes: calls.routes, scope: scope(), mismatch,
  status: $('#memory-status').textContent,
  count: $('#memory-count').textContent,
};
"""),

    "scope_race": ("", r"""
const pending = [];
answer = url => new Promise(resolve => pending.push({ url, resolve }));
__controller.selectBot('coder');
__controller.selectBot('researcher');
await tick();
/* The coder answer lands late: the request counter must drop it. */
pending[0].resolve({ bot_id: 'coder', total: 9, leaves: [LEAF] });
await tick();
const stale = { total: memState.stats?.total ?? null };
pending[1].resolve({ bot_id: 'researcher', total: 2, used: 0, unused: 2,
  searched: 0, untouched: 2, expiring: [], suggest_removal: [], leaves: [] });
await tick();
return { gets: calls.gets, routes: calls.routes, scope: scope(), stale, finalTotal: memState.stats.total };
"""),

    "actions": (r"""
answer = () => ({ bot_id: null, total: 1, used: 1, unused: 0, searched: 1, untouched: 0,
  expiring: [], suggest_removal: [], leaves: [LEAF] });
""", r"""
const getsAfterBoot = calls.gets.length, dialog = $('#memory-edit-dialog');
const submit = () => { $('#memory-edit-form [type="submit"]').click(); return tick(); };

/* Gia hạn posts memory_id, then refreshes the meta of that leaf in place. */
save = () => ({ ok: true, expires_at: '2026-10-20T00:00:00Z' });
await press('reinforce');
const meta = $('#memory-leaves [data-chunk="c1"] .mem-meta').innerHTML;
const expires = memState.byChunk.get('c1').expires_at;

/* Quên asks first, posts, then reloads the stats. */
save = () => ({ ok: true });
await press('forget');

/* Sửa prefills the dialog; the summary is saved on one line, as the writer keeps it. */
await press('edit');
const opened = { dialogOpen: dialog.open, topic: $('#mem-edit-topic').value, summary: $('#mem-edit-summary').value };
$('#mem-edit-summary').value = 'dòng  một\n   hai';
await submit();
const closed = !dialog.open;

/* A failed update keeps the dialog open and tells why. */
save = () => { throw new Error('server down'); };
await press('edit');
$('#mem-edit-topic').value = 'Bản nháp';
await submit();
return {
  posts: calls.posts, gets: calls.gets, getsAfterBoot, meta, expires, opened, closed,
  dialogOpenAfterFailure: dialog.open, draft: $('#mem-edit-topic').value,
  toasts: calls.toasts, confirms: calls.confirms,
};
"""),

    "routing": ("", r"""
answer = url => {
  const bot = url.match(/bot_id=(\w+)/)?.[1] ?? null;
  return { bot_id: bot, total: bot ? 1 : 3, used: 1, unused: 0, searched: 1, untouched: 0,
    expiring: [], suggest_removal: [], leaves: bot ? [LEAF] : [] };
};
const seen = {};
__controller.selectBot('coder');
await tick();
seen.scoped = scope();
/* Choosing the same bot again takes the filter off. */
__controller.selectBot('coder');
await tick();
seen.toggled = scope();
/* A session opens in the scope of the bot that owns it. */
__controller.loadConversation('s9', 'researcher');
await tick();
seen.fromSession = scope();
$('#memory-scope button').click();
await tick();
seen.cleared = scope();
return { ...seen, gets: calls.gets };
"""),

    "deeplink": (r"""
ctx.route.search = '?bot=researcher';
answer = url => (url.includes('bot_id=researcher')
  ? { bot_id: 'researcher', total: 1, used: 0, unused: 1, searched: 0,
      untouched: 1, expiring: [], suggest_removal: [], leaves: [LEAF] }
  : { bot_id: null, total: 0, leaves: [] });
""", "return { scope: scope(), gets: calls.gets };"),

    "deeplink_stale": (r"""
ctx.route.search = '?bot=ghost';
answer = url => ({ bot_id: url.includes('bot_id=ghost') ? 'ghost' : null, total: 0, leaves: [] });
""", "return { scope: scope(), routes: calls.routes };"),

    "filters": (r"""
const many = Array.from({ length: 65 }, (_, i) => ({
  chunk_id: 'k' + i, memory_id: 'sk' + i,
  heading: '## 09:30 — Lá ' + i, snippet: '- nội dung ' + i,
  timeline_day: '2026-09-2' + (i % 3), get_count: i % 2, search_count: 0,
  bots: ['coder'], kind: i % 3 === 0 ? 'habit' : (i % 3 === 1 ? 'checkpoint' : ''),
}));
answer = () => ({ bot_id: null, total: many.length, leaves: many });
""", r"""
const leaves = () => $$('#memory-leaves .fold-title').length;
const opened = () => $$('#memory-leaves .fold[open]').length;
const pager = () => $('#memory-leaves .mem-pager span')?.textContent ?? null;
const count = () => $('#memory-count').textContent;
const kind = value => { $('#memory-kind').value = value; $('#memory-kind').fire('change'); };
const pageOne = { leaves: leaves(), info: pager(), opened: opened() };
kind('habit');
const habit = { leaves: leaves(), count: count() };
tab('used');
const habitUsed = { leaves: leaves(), count: count() };
kind('');
tab('');
await press('next');
const pageTwo = { leaves: leaves(), memPage: memState.page, info: pager() };
const html = $('#memory-leaves').innerHTML;
const hasSingleBulletParagraph = !html.includes('<ul><li>') && html.includes('<p>nội dung');
tab('used');
const statUsed = { leaves: leaves(), useVal: memState.use };
tab('expiring');
const statExpiring = { leaves: leaves(), useVal: memState.use };
tab('expiring');
const statReset = { leaves: leaves(), useVal: memState.use };
search('Lá 12');
const searchExpanded = { leaves: leaves(), opened: opened() };
search('');
return {
  pageOne, habit, habitUsed, pageTwo, hasSingleBulletParagraph, statUsed, statExpiring, statReset,
  searchExpanded, openedAfterSearch: opened(), gets: calls.gets,
};
"""),
}


def _open_journal(setup: str, body: str) -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return _run(node, "await __controller.ready; await tick();\n" + body, via="memories", setup=_KIT + setup)


def _run_scenario(name: str) -> dict:
    return _open_journal(*_SCENARIOS[name])


@pytest.fixture(scope="module")
def stats() -> dict:
    return _run_scenario("stats")


@pytest.fixture(scope="module")
def scope() -> dict:
    return _run_scenario("scope")


@pytest.fixture(scope="module")
def scope_race() -> dict:
    return _run_scenario("scope_race")


@pytest.fixture(scope="module")
def actions() -> dict:
    return _run_scenario("actions")


@pytest.fixture(scope="module")
def routing() -> dict:
    return _run_scenario("routing")


@pytest.fixture(scope="module")
def deeplink() -> dict:
    return _run_scenario("deeplink")


@pytest.fixture(scope="module")
def deeplink_stale() -> dict:
    return _run_scenario("deeplink_stale")


@pytest.fixture(scope="module")
def filters() -> dict:
    return _run_scenario("filters")


def test_stats_load_renders_tiles_leaves_and_global_scope(stats: dict) -> None:
    """Boot loads global stats into compact filter tabs + collapsed `<details>`
    leaves without technical memory IDs, reload buttons, or duplicate selects."""
    assert stats["gets"] == ["/api/memory/stats"]
    for tab in ("Tất cả", "Đã dùng", "Sắp hết hạn", "Gợi ý xóa"):
        assert tab in stats["stats"], tab
    assert "Trang một" in stats["leaves"]
    assert "Nội dung một" in stats["leaves"]
    assert '<details class="fold"' in stats["leaves"]
    assert ' open>' not in stats["leaves"]
    assert "mem-sid" not in stats["leaves"]
    assert ">s1<" not in stats["leaves"]
    assert "Thói quen" in stats["leaves"]
    assert "· viết" not in stats["leaves"]
    assert stats["count"] == "1 lá"
    assert stats["scope"] == {"scope": "", "highlighted": "", "url": "", "chip": "Cả đội", "clears": None}
    page = stats["page"]
    for dropped in ('id="memory-bot"', 'id="memory-use"', 'id="memory-reload"'):
        assert dropped not in page, dropped
    for marker in ('id="memory-stats"', 'id="memory-kind"', 'id="memory-search"'):
        assert page.count(marker) == 1, marker
    assert 'value="habit"' in page and 'value="checkpoint"' in page


def test_scope_echo_mismatch_rejected(scope: dict) -> None:
    """selectBot() scopes through stats?bot_id=: the endpoint echoes the
    applied scope and a mismatched answer is treated as stale: status shows
    the mismatch, no leaves render."""
    assert "/api/memory/stats?bot_id=coder" in scope["gets"]
    assert scope["routes"] == [{"search": "?bot=coder"}]
    assert "không khớp" in scope["mismatch"]["status"]
    assert "s-error" in scope["mismatch"]["statusCls"]
    assert scope["mismatch"]["statsNull"] is True
    assert scope["mismatch"]["leaves"] == ""


def test_matching_scope_echo_names_the_bot_in_the_scope_button(scope: dict) -> None:
    """A matching echo renders the scoped journal and the button beside the
    title names the bot and takes the filter off."""
    assert scope["scope"] == {
        "scope": "coder", "highlighted": "coder", "url": "?bot=coder",
        "chip": "Coder", "clears": "Bỏ lọc Coder, xem cả đội",
    }
    assert "không khớp" not in scope["status"]
    assert scope["count"] == "1 lá"


def test_scope_switch_drops_stale_answers(scope_race: dict) -> None:
    """Switching scope mid-flight bumps the request counter: the late coder
    answer lands nowhere, the researcher answer applies and ?bot= follows."""
    assert scope_race["gets"] == [
        "/api/memory/stats",
        "/api/memory/stats?bot_id=coder",
        "/api/memory/stats?bot_id=researcher",
    ]
    assert scope_race["stale"]["total"] == 0
    assert scope_race["finalTotal"] == 2
    assert scope_race["scope"]["scope"] == "researcher"
    assert scope_race["scope"]["url"] == "?bot=researcher"
    assert scope_race["routes"] == [{"search": "?bot=coder"}, {"search": "?bot=researcher"}]


def test_leaf_actions_post_the_right_endpoints(actions: dict) -> None:
    """Gia hạn renews the TTL (in-place meta refresh, no reload), Quên asks
    then drops the leaf, Sửa posts the collapsed summary — each exactly once."""
    posts = actions["posts"]
    assert posts[0] == {"url": "/api/memory/reinforce", "body": {"memory_id": "s1"}}
    assert posts[1] == {"url": "/api/memory/forget", "body": {"memory_id": "s1"}}
    assert posts[2] == {
        "url": "/api/memory/update",
        "body": {"memory_id": "s1", "topic": "Trang một", "summary": "dòng một hai"},
    }
    assert actions["confirms"] == 1
    assert actions["expires"] == "2026-10-20T00:00:00Z"
    assert "Hết hạn" in actions["meta"]
    assert "s1" not in actions["meta"]
    reloads = actions["gets"][actions["getsAfterBoot"]:]
    assert reloads == ["/api/memory/stats", "/api/memory/stats"]
    assert "Đã gia hạn trang." in actions["toasts"]
    assert "Đã quên trang." in actions["toasts"]


def test_edit_dialog_prefills_collapses_and_closes(actions: dict) -> None:
    """Sửa opens the shared dialog prefilled from the leaf (heading title and
    the de-bulleted snippet); a successful update closes it and toasts."""
    assert actions["opened"]["dialogOpen"] is True
    assert actions["opened"]["topic"] == "Trang một"
    assert actions["opened"]["summary"] == "Nội dung một"
    assert actions["closed"] is True
    assert "Đã cập nhật trang." in actions["toasts"]


def test_update_failure_toasts_and_keeps_dialog_open(actions: dict) -> None:
    """A failed save keeps the dialog open with the draft fields intact and
    surfaces the error as a toast, nothing is silently dropped."""
    assert actions["dialogOpenAfterFailure"] is True
    assert actions["draft"] == "Bản nháp"
    assert "Không lưu được: server down" in actions["toasts"]


def test_scope_comes_from_cat_clicks_and_url(routing: dict) -> None:
    """Bot scope lives in the shared cats, not in a toolbar <select>:
    selectBot() toggles the filter + rewrites ?bot=, a session routes through
    loadConversation(), and the button beside the title clears it. Each step
    keeps the highlighted cat in sync."""
    team = {"scope": "", "highlighted": "", "url": "", "chip": "Cả đội", "clears": None}
    assert routing["scoped"] == {
        "scope": "coder", "highlighted": "coder", "url": "?bot=coder",
        "chip": "Coder", "clears": "Bỏ lọc Coder, xem cả đội",
    }
    assert routing["toggled"] == team
    assert routing["fromSession"] == {
        "scope": "researcher", "highlighted": "researcher", "url": "?bot=researcher",
        "chip": "Researcher", "clears": "Bỏ lọc Researcher, xem cả đội",
    }
    assert routing["cleared"] == team
    assert routing["gets"].count("/api/memory/stats?bot_id=coder") == 1
    assert "/api/memory/stats?bot_id=researcher" in routing["gets"]


def test_bot_deep_link_scopes_the_journal(deeplink: dict) -> None:
    """?bot=<id> opens the journal already scoped: the highlighted cat and
    the scope button both name the bot."""
    assert deeplink["scope"] == {
        "scope": "researcher", "highlighted": "researcher", "url": "?bot=researcher",
        "chip": "Researcher", "clears": "Bỏ lọc Researcher, xem cả đội",
    }
    assert deeplink["gets"] == ["/api/memory/stats?bot_id=researcher"]


def test_stale_bot_deep_link_clears_after_boot(deeplink_stale: dict) -> None:
    """A ?bot=<id> naming a bot missing from the roster clears itself once
    the roster answers: the URL loses the param, the scope is the whole team."""
    assert deeplink_stale["scope"] == {"scope": "", "highlighted": "", "url": "", "chip": "Cả đội", "clears": None}
    assert deeplink_stale["routes"] == [{"search": ""}]


def test_kind_use_filters_page_through_60_leaves(filters: dict) -> None:
    """Compact status tabs + kind/search filter client-side without refetching,
    rows stay collapsed by default, and active search auto-expands matches."""
    assert filters["pageOne"] == {"leaves": 60, "info": "Trang 1/2", "opened": 0}
    assert filters["habit"] == {"leaves": 22, "count": "22/65 lá"}
    assert filters["habitUsed"] == {"leaves": 11, "count": "11/65 lá"}
    assert filters["pageTwo"] == {"leaves": 5, "memPage": 2, "info": "Trang 2/2"}
    assert filters["hasSingleBulletParagraph"] is True
    assert filters["statUsed"] == {"leaves": 32, "useVal": "used"}
    assert filters["statExpiring"] == {"leaves": 0, "useVal": "expiring"}
    assert filters["statReset"] == {"leaves": 60, "useVal": ""}
    assert filters["searchExpanded"] == {"leaves": 1, "opened": 1}
    assert filters["openedAfterSearch"] == 0
    assert filters["gets"] == ["/api/memory/stats"]


def test_opened_leaf_stays_open_when_the_list_redraws() -> None:
    """A leaf the reader opened stays open after a filter redraws the list."""
    out = _open_journal(
        "answer = () => ({ bot_id: null, total: 1, leaves: [LEAF] });",
        """
        const fold = () => $('#memory-leaves .fold');
        fold().open = true;
        $('#memory-leaves').fire('toggle', { target: fold() });
        tab('used');
        const kept = fold().open;
        fold().open = false;
        $('#memory-leaves').fire('toggle', { target: fold() });
        tab('');
        return { kept, closed: !fold().open };
        """,
    )
    assert out == {"kept": True, "closed": True}


def test_expiring_kpi_reinforce_and_empty_filter() -> None:
    """Clicking a 0-count KPI shows the filter-empty message (not 'Chưa có lá nhớ
    nào'), and reinforcing an expiring leaf removes it from the expiring filter."""
    out = _open_journal(
        """
        const day = 864e5, soon = {
          chunk_id: 'e1', memory_id: 'me1', heading: '## 10:00 — Ghi chú sắp hạn',
          snippet: '- Sắp hết hạn', timeline_day: new Date(Date.now() - day).toISOString().slice(0, 10),
          get_count: 0, search_count: 0, bots: ['thyca'], expires_at: new Date(Date.now() + day).toISOString(),
        };
        answer = () => ({ bot_id: null, total: 1, used: 0, unused: 1, searched: 0, untouched: 1,
          expiring: [soon], suggest_removal: [], leaves: [soon] });
        save = () => ({ ok: true, expires_at: new Date(Date.now() + 90 * day).toISOString() });
        """,
        """
        const seen = () => ({ html: $('#memory-leaves').innerHTML, count: $('#memory-count').textContent });
        tab('suggest');
        const emptySuggest = seen();
        tab('expiring');
        const before = seen();
        await press('reinforce');
        const after = { ...seen(), stats: $('#memory-stats').innerHTML };
        tab('expiring');
        return { emptySuggest, before, after, cleared: seen(), gets: calls.gets };
        """,
    )
    assert "Không tìm thấy lá nào" in out["emptySuggest"]["html"]
    assert "Chưa có lá nhớ nào" not in out["emptySuggest"]["html"]
    assert "Ghi chú sắp hạn" in out["before"]["html"] and out["before"]["count"] == "1 lá"
    assert 'class="fold is-alert"' in out["before"]["html"]
    assert "Ghi chú sắp hạn" not in out["after"]["html"] and out["after"]["count"] == "0/1 lá"
    assert "Sắp hết hạn" in out["before"]["html"]
    assert 'data-stat-filter="expiring" aria-pressed="true"><span>Sắp hết hạn</span><b>0</b>' in out["after"]["stats"]
    assert 'class="fold"' in out["cleared"]["html"]
    assert "is-alert" not in out["cleared"]["html"]
    assert "me1" not in out["cleared"]["html"]
    assert out["gets"] == ["/api/memory/stats"]


def test_chunks_sharing_memory_id_merge_into_one_row() -> None:
    """Multiple chunks from the same memory_id collapse into one row, summing
    usage counts, combining unique snippets, and syncing tab counts."""
    out = _open_journal(
        """
        const chunks = [
          { chunk_id: 'm1#1', memory_id: '2026-11-25#81078be7',
            heading: '## 10:59 — Top model ngày 25/11/2026', snippet: '- Đoạn một',
            timeline_day: '2026-11-25', get_count: 1, search_count: 2, bots: ['march7th'] },
          { chunk_id: 'm1#2', memory_id: '2026-11-25#81078be7',
            heading: '## 10:59 — Top model ngày 25/11/2026', snippet: '- Đoạn hai',
            timeline_day: '2026-11-25', get_count: 2, search_count: 0, bots: ['march7th'] },
          { chunk_id: 'm2#1', memory_id: '2026-11-25#aaaaaaaa',
            heading: '## 11:00 — Ghi chú riêng', snippet: '- Ghi chú khác',
            timeline_day: '2026-11-25', get_count: 0, search_count: 0, bots: ['thyca'] },
        ];
        answer = () => ({ bot_id: null, total: 3, used: 2, unused: 1, searched: 1, untouched: 1,
          expiring: [], suggest_removal: [{ chunk_id: 'm2#1' }], leaves: chunks });
        """,
        """
        return { rows: $$('#memory-leaves details.fold').length, count: $('#memory-count').textContent,
          stats: $('#memory-stats').innerHTML, html: $('#memory-leaves').innerHTML };
        """,
    )
    assert out["rows"] == 2
    assert out["count"] == "2 lá"
    assert "<span>Tất cả</span><b>2</b>" in out["stats"]
    assert "<span>Đã dùng</span><b>1</b>" in out["stats"]
    assert "<span>Gợi ý xóa</span><b>1</b>" in out["stats"]
    assert "Đoạn một" in out["html"] and "Đoạn hai" in out["html"]
    assert "Đã dùng 3" in out["html"] and "Tìm thấy 2" in out["html"]
