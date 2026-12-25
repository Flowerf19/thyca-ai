"""How long an entry lives: five steps by importance, and open tasks for good.

Every test writes real day files through the tools or the facade and reads them
back. A new facade on the same folder stands for a restart.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from thyca.memories.archive_store import ArchiveError
from thyca.memories.facade import MemoryFacade
from thyca.memories.heading import TTL_DAYS, HeadingMeta, parse_heading
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.serve.memory import memory_endpoint
from thyca.tools.memory_tools import (
    bind_chat_conversation,
    register_memory_tools,
    reset_chat_conversation,
)
from thyca.tools.registry import ToolRegistry

TZ_NAME = "Asia/Ho_Chi_Minh"
TZ = ZoneInfo(TZ_NAME)
START = datetime(2026, 3, 2, 9, 0, tzinfo=TZ)
TASK = "task-0123abcd"


def open_memory(root: Path, tz: str = TZ_NAME) -> MemoryFacade:
    return MemoryFacade(root, timezone_name=tz)


async def call(facade: MemoryFacade, tool: str, bot: str = "thyca",
               chat: str = "dm-1", **args) -> str:
    registry = ToolRegistry()
    register_memory_tools(registry, facade)
    bot_token, chat_token = bind_bot_id(bot), bind_chat_conversation(chat)
    try:
        return await registry.get(tool).handler(args)
    finally:
        reset_chat_conversation(chat_token)
        reset_bot_id(bot_token)


def headings(root: Path) -> dict[str, HeadingMeta]:
    return {
        f"{path.stem}#{meta.entry_id}": meta
        for path in sorted((root / "memory").glob("*.md"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if (meta := parse_heading(line)) is not None
    }


def stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def days_left(meta: HeadingMeta) -> float:
    end = datetime.strptime(meta.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    return round((end - datetime.now(UTC)).total_seconds() / 86400, 1)


def write_day(root: Path, day: str, body: str, *, newline: str = "\n") -> Path:
    path = root / "memory" / f"{day}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(f"# {day}\n{body}".replace("\n", newline).encode())
    return path


def card(time: str, title: str, text: str, **meta) -> str:
    return f"## {time} — {title} <!-- thyca {json.dumps(meta, separators=(',', ':'))} -->\n- {text}\n"


def open_ids(facade: MemoryFacade, now: datetime) -> list[str]:
    return [row["task_id"] for row in facade.tasks(status="open", now=now)["tasks"]]


@pytest.mark.parametrize(("importance", "days"), [(1, 3), (2, 7), (3, 30), (4, 90), (5, 180)])
def test_a_note_lives_as_long_as_its_importance_says(
    tmp_path: Path, importance: int, days: int
) -> None:
    facade = open_memory(tmp_path)
    sid = facade.remember("cà phê", "thích cà phê đen", importance=importance, now=START)
    assert headings(tmp_path)[sid].expires_at == stamp(START + timedelta(days=days))
    facade.append_other_journal("a", "ghi chú khác", now=START + timedelta(days=days, minutes=-1))
    assert sid in headings(tmp_path)
    facade.append_other_journal("b", "thêm ghi chú nữa", now=START + timedelta(days=days))
    assert sid not in headings(tmp_path)


async def test_important_keeps_a_note_for_half_a_year(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    plain = json.loads(await call(
        facade, "memory_note", topic="Phim", summary="Tối qua xem phim hài"))["memory_id"]
    allergy = json.loads(await call(
        facade, "memory_note", topic="Dị ứng", summary="Dị ứng tôm, từng phải cấp cứu",
        important=True))["memory_id"]
    habit = json.loads(await call(
        facade, "memory_note", topic="Thuốc", summary="Uống thuốc huyết áp mỗi sáng",
        habit="uống thuốc sáng", important=True))["memory_id"]
    metas = headings(tmp_path)
    assert (metas[plain].importance, days_left(metas[plain])) == (3, 30)
    assert (metas[allergy].importance, days_left(metas[allergy])) == (5, 180)
    assert (metas[habit].importance, days_left(metas[habit])) == (5, 180)


async def test_saying_it_again_as_important_raises_the_same_note(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    args = {"topic": "Dị ứng", "summary": "Dị ứng tôm, từng phải cấp cứu"}
    first = json.loads(await call(facade, "memory_note", **args))["memory_id"]
    again = json.loads(await call(facade, "memory_note", **args, important=True))["memory_id"]
    assert again == first
    assert days_left(headings(tmp_path)[first]) == 180
    await call(facade, "memory_note", **args)
    assert headings(tmp_path)[first].importance == 5


async def test_an_edit_changes_the_importance_only_when_asked(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    sid = json.loads(await call(
        facade, "memory_note", topic="Dị ứng", summary="Dị ứng tôm", important=True))["memory_id"]
    before = headings(tmp_path)[sid]
    await call(facade, "memory_note", memory_id=sid, summary="Dị ứng tôm và cua")
    await call(facade, "memory_note", memory_id=sid, summary="Dị ứng tôm, cua, ghẹ", important=False)
    assert headings(tmp_path)[sid] == before
    plain = json.loads(await call(facade, "memory_note", topic="Xe", summary="Xe màu đỏ"))["memory_id"]
    await call(facade, "memory_note", memory_id=plain, important=True)
    assert (headings(tmp_path)[plain].importance, days_left(headings(tmp_path)[plain])) == (5, 180)


async def test_important_takes_only_true_or_false(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    with pytest.raises(ValueError, match="important must be true or false"):
        await call(facade, "memory_note", topic="a", summary="b c d", important="yes")
    assert headings(tmp_path) == {}


def test_an_entry_of_an_older_version_keeps_its_expiry_until_renewed(tmp_path: Path) -> None:
    old_end = stamp(START + timedelta(days=14))
    path = write_day(tmp_path, "2026-03-02", card(
        "09:00", "Phim", "thích phim hài", id="aaaaaaaa", imp=3, exp=old_end))
    before = path.read_bytes()
    facade = open_memory(tmp_path)
    facade.append_other_journal("x", "ghi chú khác", now=START + timedelta(days=5))
    assert path.read_bytes() == before
    facade.get(memory_id="2026-03-02#aaaaaaaa", now=START + timedelta(days=6))
    assert headings(tmp_path)["2026-03-02#aaaaaaaa"].expires_at == stamp(START + timedelta(days=36))


def test_an_open_task_outlives_years_and_restarts(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    sid = facade.remember("Làm hộ chiếu", "Đã nộp ảnh", task=TASK, status="open", now=START)
    assert headings(tmp_path)[sid].expires_at is None
    for years in (1, 2, 3):
        now = START + timedelta(days=365 * years)
        facade = open_memory(tmp_path)
        facade.append_other_journal("x", f"ghi chú năm thứ {years}", now=now)
        assert open_ids(facade, now) == [TASK]
        assert [hit.memory_id for hit in facade.search("hộ chiếu", now=now).hits] == [sid]
        leaves = facade.stats(now=now)
        assert [leaf.memory_id for leaf in leaves.leaves if leaf.task] == [sid]
        assert sid not in [leaf.memory_id for leaf in leaves.expiring]


def test_open_cards_with_an_old_expiry_come_back_on_start(tmp_path: Path) -> None:
    """A folder of the version before: two open cards, one long over, one nearly."""
    today = datetime.now(TZ).date()
    past, near = stamp(datetime.now(UTC) - timedelta(days=9)), stamp(datetime.now(UTC) + timedelta(days=1))
    old_day = (today - timedelta(days=99)).isoformat()
    write_day(tmp_path, old_day, card(
        "09:00", "Sửa nhà", "xin giấy phép", id="aaaaaaaa", imp=5, exp=past,
        bots=["thyca"], task=TASK, kind="checkpoint", status="open"))
    write_day(tmp_path, today.isoformat(), card(
        "08:00", "Sửa nhà", "đã có giấy phép", id="bbbbbbbb", imp=5, exp=past,
        bots=["thyca"], task=TASK, kind="checkpoint", status="open")
        + card("08:05", "Phim", "ghi chú thường", id="cccccccc", imp=3, exp=near))
    facade = open_memory(tmp_path)
    row = facade.tasks(status="open")["tasks"][0]
    assert (row["task_id"], row["entry_count"], row["title"]) == (TASK, 2, "Sửa nhà")
    assert {leaf.memory_id for leaf in facade.stats().leaves} == {
        f"{old_day}#aaaaaaaa", f"{today}#bbbbbbbb", f"{today}#cccccccc"}
    metas = headings(tmp_path)
    assert metas[f"{old_day}#aaaaaaaa"].expires_at is None
    assert metas[f"{today}#cccccccc"].expires_at == near


def test_closing_gives_every_card_180_days_and_reopening_takes_them_back(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    facade.upsert_task_card("Nộp thuế", "Gom giấy tờ", task=TASK, status="open",
                            chat="dm-1", bots=["thyca"], now=START)
    facade.upsert_task_card("Nộp thuế", "Đã khai", task=TASK, chat="dm-2", bots=["thyca"],
                            now=START + timedelta(days=100))
    closed = START + timedelta(days=200)
    facade.upsert_task_card("Nộp thuế", "Xong", task=TASK, status="done", chat="dm-2",
                            bots=["thyca"], now=closed)
    metas = headings(tmp_path)
    assert len(metas) == 2
    end = stamp(closed + timedelta(days=180))
    assert {(meta.status, meta.expires_at) for meta in metas.values()} == {("done", end)}
    facade = open_memory(tmp_path)
    reopened = closed + timedelta(days=100)
    facade.upsert_task_card("Nộp thuế", "Phải bổ sung", task=TASK, status="open", chat="dm-2",
                            bots=["thyca"], now=reopened)
    assert {(meta.status, meta.expires_at) for meta in headings(tmp_path).values()} == {("open", None)}
    late = reopened + timedelta(days=400)
    facade.append_other_journal("x", "ghi chú khác", now=late)
    assert open_ids(facade, late) == [TASK]


def test_a_closed_task_goes_180_days_after_its_last_change(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    sid = facade.remember("Nộp thuế", "Gom giấy tờ", task=TASK, status="open", now=START)
    facade.update(sid, status="cancelled", now=START + timedelta(days=1))
    changed = START + timedelta(days=60)
    facade.update(sid, summary="Bỏ vì đã nộp chung", now=changed)
    facade.append_other_journal("x", "ghi chú khác", now=changed + timedelta(days=179))
    assert facade.tasks(now=changed + timedelta(days=179))["tasks"][0]["status"] == "cancelled"
    facade.append_other_journal("y", "thêm ghi chú nữa", now=changed + timedelta(days=181))
    assert facade.tasks(now=changed + timedelta(days=181))["tasks"] == []
    assert sid not in headings(tmp_path)


def test_reading_or_renewing_an_open_card_gives_it_no_expiry(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    sid = facade.remember("Nộp thuế", "Gom giấy tờ", task=TASK, status="open", now=START)
    facade.get(memory_id=sid, now=START + timedelta(days=2))
    assert memory_endpoint(facade, "reinforce", {"memory_id": sid}) == (
        200, {"ok": True, "expires_at": ""})
    assert headings(tmp_path)[sid].expires_at is None


def test_a_bot_that_sees_only_its_own_card_learns_that_the_task_is_closed(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)

    def tasks_of(bot: str) -> list[tuple[str, str]]:
        token = bind_bot_id(bot)
        try:
            return [(row["task_id"], row["status"]) for row in facade.tasks(now=START)["tasks"]]
        finally:
            reset_bot_id(token)

    facade.upsert_task_card("Viết báo cáo", "Mở việc", task=TASK, status="open",
                            chat="dm-coder", bots=["coder"], now=START)
    assert tasks_of("coder") == [(TASK, "open")]
    token = bind_bot_id("thyca")
    try:
        facade.upsert_task_card("Viết báo cáo", "Người dùng bảo xong", task=TASK, status="done",
                                chat="dm-thyca", now=START + timedelta(minutes=5))
    finally:
        reset_bot_id(token)
    assert len(headings(tmp_path)) == 2
    assert tasks_of("coder") == [(TASK, "done")]
    assert tasks_of("designer") == []


def test_a_note_in_another_room_does_not_reopen_a_closed_task(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    facade.upsert_task_card("Nộp thuế", "Gom giấy tờ", task=TASK, status="open", chat="dm-1",
                            bots=["thyca"], now=START)
    facade.upsert_task_card("Nộp thuế", "Xong", task=TASK, status="done", chat="dm-1",
                            bots=["thyca"], now=START)
    facade.upsert_task_card("Nộp thuế", "Biên lai để ở ngăn trên", task=TASK, chat="group-1",
                            bots=["thyca"], now=START + timedelta(days=1))
    assert {meta.status for meta in headings(tmp_path).values()} == {"done"}
    assert open_ids(facade, START + timedelta(days=1)) == []


async def test_forgetting_the_closing_card_does_not_reopen_the_task(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    for chat, status in (("dm-1", "open"), ("dm-2", "done")):
        await call(facade, "memory_task", chat=chat, task=TASK, topic="Nộp thuế",
                   summary=f"ghi ở {chat}", status=status)
    first, closing = headings(tmp_path)
    assert await call(facade, "memory_forget", memory_id=closing) == (
        f"forgotten; the task still has other cards: {first}")
    assert [row["status"] for row in facade.tasks()["tasks"]] == ["done"]
    assert await call(facade, "memory_forget", memory_id=first) == "forgotten"
    assert facade.tasks()["tasks"] == [] and headings(tmp_path) == {}


def test_a_status_changed_by_hand_counts_after_the_next_start(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    today = datetime.now(TZ)
    sid = facade.remember("Nộp thuế", "Gom giấy tờ", task=TASK, status="open", now=today)
    path = tmp_path / "memory" / f"{sid.split('#')[0]}.md"
    path.write_text(path.read_text(encoding="utf-8").replace('"open"', '"done"'), encoding="utf-8")
    facade = open_memory(tmp_path)
    assert facade.tasks()["tasks"][0]["status"] == "done"
    assert days_left(headings(tmp_path)[sid]) == 180
    broken = path.read_text(encoding="utf-8").replace('"done"', '"finished"')
    path.write_text(broken, encoding="utf-8")
    facade = open_memory(tmp_path)
    assert facade.tasks()["tasks"][0]["status"] == "open"
    assert headings(tmp_path)[sid].expires_at is None


def test_text_between_cards_survives_in_a_file_with_windows_line_ends(tmp_path: Path) -> None:
    past = stamp(datetime.now(UTC) - timedelta(days=9))
    day = (datetime.now(TZ).date() - timedelta(days=40)).isoformat()
    path = write_day(tmp_path, day, "ghi tay của tôi\n\n" + card(
        "09:00", "Sửa nhà", "xin giấy phép", id="aaaaaaaa", imp=5, exp=past, task=TASK,
        status="open") + "  - next: gọi thợ\n", newline="\r\n")
    facade = open_memory(tmp_path)
    assert facade.tasks(status="open")["tasks"][0]["summary"] == "xin giấy phép"
    text = path.read_text(encoding="utf-8")
    assert "ghi tay của tôi" in text and "  - next: gọi thợ" in text
    assert headings(tmp_path)[f"{day}#aaaaaaaa"].expires_at is None


def test_a_card_without_id_or_status_of_an_old_file_stays_open(tmp_path: Path) -> None:
    write_day(tmp_path, "2026-03-02", card("09:00", "Sửa nhà", "xin giấy phép", task=TASK))
    facade = open_memory(tmp_path)
    now = START + timedelta(days=500)
    facade.append_other_journal("x", "ghi chú khác", now=now)
    assert open_ids(facade, now) == [TASK]


def test_nothing_is_rewritten_when_nothing_changes(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    facade.remember("Nộp thuế", "Gom giấy tờ", task=TASK, status="open", now=START)
    path = tmp_path / "memory" / "2026-03-02.md"
    before = path.stat().st_mtime_ns
    open_memory(tmp_path).append_other_journal("x", "ghi chú khác", now=START + timedelta(days=9))
    assert path.stat().st_mtime_ns == before


def test_a_closed_task_ends_at_the_same_moment_in_every_time_zone(tmp_path: Path) -> None:
    """Closed at 23:30 on the user's day; the card belongs to that day, not to the UTC day."""
    late = datetime(2026, 3, 2, 23, 30, tzinfo=ZoneInfo("America/New_York"))
    facade = open_memory(tmp_path, "America/New_York")
    sid = facade.remember("Nộp thuế", "Xong", task=TASK, status="done", now=late)
    assert sid.startswith("2026-03-02#")
    assert headings(tmp_path)[sid].expires_at == stamp(late.astimezone(UTC) + timedelta(days=180))


def test_a_child_bot_still_cannot_forget_the_card_of_another(tmp_path: Path) -> None:
    facade = open_memory(tmp_path)
    sid = facade.remember("Nộp thuế", "Gom", task=TASK, status="open", bots=["thyca"], now=START)
    token = bind_bot_id("coder")
    try:
        with pytest.raises(ArchiveError, match="cannot forget"):
            facade.forget(sid, now=START)
    finally:
        reset_bot_id(token)
    assert open_ids(facade, START) == [TASK]


def test_the_five_steps() -> None:
    assert TTL_DAYS == {1: 3, 2: 7, 3: 30, 4: 90, 5: 180}
