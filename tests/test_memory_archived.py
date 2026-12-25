"""Archived lexical memory — GOAL-002 / TASK-104-107."""
from __future__ import annotations

import json
import shutil
import sqlite3
import threading
import threading as _t
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from thyca.core.channel import WindowRef
from thyca.memories import ArchivedMemory, ArchiveError, Chunker
from thyca.memories.archive_store import ArchiveStore, Hit
from thyca.memories.chunk import ENTRY_STRIDE, MAX_LEAF_CHARS, Chunk
from thyca.memories.facade import MemoryFacade
from thyca.memories.habits import habit_observations
from thyca.memories.identity import bind_bot_id, reset_bot_id
from thyca.memories.rank import _promote_in_order_span
from thyca.memories.search import list_day_entries
from thyca.memories.usage import LeafUsage, guarded, is_lock_error
from thyca.memories.visibility import MemoryView, bound_memory_view

TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def at(day: str) -> datetime:
    y, m, d = (int(p) for p in day.split("-"))
    return datetime(y, m, d, 10, 0, tzinfo=TZ)


def _seed(root: Path) -> None:
    (root / "SOUL.md").write_text("# soul\nbe concise\n", encoding="utf-8")
    (root / "USER.md").write_text("# user\nlives in Hanoi\n", encoding="utf-8")
    (root / "memory").mkdir()
    (root / "memory" / "2026-08-13.md").write_text(
        "# 2026-08-13\n"
        "## 08:00 — ăn sáng bún bò <!-- thyca:a1b2c3d4 -->\n"
        "- Ăn bún bò Huế ở quán X\n"
        "- nói chuyện với Luna\n"
        "- likes cà phê\n"
        "## 19:30 — bàn đồ nướng <!-- thyca:e5f6a7b8 -->\n"
        "- Ăn thịt quay với bạn ở Q1\n",
        encoding="utf-8",
    )


def test_chunk_daily_and_legacy(tmp_path: Path) -> None:
    chunker = Chunker()
    text = (tmp_path / "skip.md")
    daily = (
        "# 2026-08-13\n"
        "## 08:00 — topic <!-- thyca:aaaaaaaa -->\n"
        "- one leaf here\n"
        "- x\n"
        "- second leaf that is long enough\n"
    )
    chunks = chunker.chunk_markdown(text, daily, source_kind="daily", timeline_day="2026-08-13")
    assert [c.memory_id for c in chunks] == ["2026-08-13#aaaaaaaa"] * len(chunks)
    assert chunks[0].chunk_id.endswith("#1")
    assert any("second leaf" in c.text_raw for c in chunks)
    legacy = chunker.chunk_markdown(
        tmp_path / "SOUL.md",
        "just a paragraph about tools\n\nand another\n",
        source_kind="canonical",
        timeline_day=None,
    )
    assert all(c.memory_id == "canonical#soul" for c in legacy)
    assert len(legacy) == 2


def test_reindex_fts_and_skip_today(tmp_path: Path) -> None:
    _seed(tmp_path)
    (tmp_path / "memory" / "2026-08-17.md").write_text(
        "# 2026-08-17\n## 09:00 — secret <!-- thyca:11111111 -->\n- UNIQUE_TODAY_TOKEN\n",
        encoding="utf-8",
    )
    archived = ArchivedMemory(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh", archive=archived)
    archived.reindex(at("2026-08-17"))
    found = facade.search("ca phe")
    assert found.hits
    assert any("cà phê" in hit.snippet or "cà phê" in hit.heading for hit in found.hits) or any(
        "cà phê" in archived.get(chunk_id=hit.chunk_id) for hit in found.hits
    )
    meat = facade.search("thịt quay")
    assert meat.hits
    fts_today, _, _ = archived.fts_memory_hits("UNIQUE_TODAY_TOKEN", None, at("2026-08-17"), 10)
    assert fts_today == []
    assert archived.trigram_hits("UNIQUE_TODAY_TOKEN", None, at("2026-08-17"), 10) == []
    today = facade.search("UNIQUE_TODAY_TOKEN", now=at("2026-08-17"))
    assert len(today.hits) == 1
    assert today.hits[0].memory_id == "2026-08-17#11111111"
    assert today.hits[0].match_type == "today"


def test_trigram_typo_and_get(tmp_path: Path) -> None:
    _seed(tmp_path)
    archived = ArchivedMemory(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh", archive=archived)
    archived.reindex(at("2026-08-17"))
    hits = facade.search("thit quya")
    assert hits.hits
    session = archived.get(memory_id=hits.hits[0].memory_id)
    assert "thịt quay" in session or "bún bò" in session or "Luna" in session
    whole = archived.get(memory_id=hits.hits[0].memory_id)
    assert "cà phê" in whole or "thịt quay" in whole or "Luna" in whole
    for kwargs in ({}, {"chunk_id": "x", "memory_id": "y"}):
        try:
            archived.get(**kwargs)
            raise AssertionError(f"should reject {kwargs}")
        except ArchiveError as exc:
            assert "exactly one of chunk_id, memory_id" in str(exc)
    try:
        archived.get(memory_id="2026-08-13#zzzzzzzz")
        raise AssertionError("should reject")
    except ArchiveError:
        pass


def test_duplicate_minute_and_fence(tmp_path: Path) -> None:
    chunker = Chunker()
    text = (
        "# 2026-08-13\n"
        "## 08:00 — first <!-- thyca:aaaaaaaa -->\n"
        "- leaf a\n"
        "## 08:00 — second <!-- thyca:bbbbbbbb -->\n"
        "```\ncode fence body\n```\n"
    )
    chunks = chunker.chunk_markdown(
        tmp_path / "d.md", text, source_kind="daily", timeline_day="2026-08-13"
    )
    ids = {c.memory_id for c in chunks}
    assert ids == {"2026-08-13#aaaaaaaa", "2026-08-13#bbbbbbbb"}
    assert any(c.text_raw.startswith("```") for c in chunks)


def test_delete_source_cascades(tmp_path: Path) -> None:
    _seed(tmp_path)
    archived = ArchivedMemory(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    archived.reindex(at("2026-08-17"))
    (tmp_path / "memory" / "2026-08-13.md").unlink()
    archived.reindex(at("2026-08-17"))
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh", archive=archived)
    assert facade.search("thịt quay").hits == []
    assert facade.search("Hanoi").hits


def test_leftover_memory_md_dropped_on_open(tmp_path: Path) -> None:
    path = tmp_path / "MEMORY.md"
    text = (
        "# Memory\n"
        '## 08:00 — leftover <!-- thyca {"id":"eeeeeeee","imp":3,"exp":"2026-09-12T00:00:00Z"} -->\n'
        "- leftover-memory-md-token xyz\n"
    )
    path.write_text(text, encoding="utf-8")
    archived = ArchivedMemory(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    chunks = Chunker().chunk_markdown(path, text, source_kind="canonical", timeline_day=None)
    stat = path.stat()
    archived.store.replace_source(
        str(path), "canonical", None, stat.st_mtime_ns, stat.st_size, chunks
    )
    cid = chunks[0].chunk_id
    archived.store.usage.record_gets([cid], chunks[0].memory_id, "2026-08-17T03:00:00Z")
    before_expiry = at("2026-08-17")
    assert archived.fts_hits("leftover-memory-md-token", None, before_expiry, 5)
    assert archived.fts_hits("leftover-memory-md-token", None, at("2026-09-13"), 5) == []
    assert cid in archived.store.usage.get_map()
    planted = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh", archive=archived)
    assert planted.search("leftover-memory-md-token", now=before_expiry).hits == []
    assert cid not in planted.archive.store.usage.get_map()
    assert all(
        not item.memory_id.startswith("memory#")
        for item in planted.stats(now=before_expiry).leaves
    )


def test_normalize_maps_d_stroke_to_d() -> None:
    assert Chunker.normalize("Đồ án") == "do an"
    assert Chunker.normalize("đ") == "d"


def test_in_order_span_uses_full_leaf_not_snippet() -> None:

    chunker = Chunker()
    filler = "lorem " * 80
    deep = Hit(
        path="p",
        source_kind="daily",
        chunk_id="deep",
        timeline_day="2026-08-13",
        memory_id="2026-08-13#aaaaaaaa",
        heading="ghi chu lat vat",
        snippet="session id chat project",
        score=1.0,
        match_type="fts",
    )
    bait = Hit(
        path="p",
        source_kind="daily",
        chunk_id="bait",
        timeline_day="2026-08-13",
        memory_id="2026-08-13#bbbbbbbb",
        heading="session id chat project",
        snippet="id session id chat id project id",
        score=2.0,
        match_type="fts",
    )
    hays = {
        "deep": f"ghi chu lat vat {filler} lien ket memories cua tung du an va tung session",
        "bait": "session id chat project id session id chat id project id",
    }
    out = _promote_in_order_span(
        "lien ket memories project id chat session id",
        [bait, deep],
        chunker,
        hays,
    )
    assert [hit.chunk_id for hit in out][:1] == ["deep"]


def test_search_promotes_in_order_leaf_and_skips_soul_perfume(tmp_path: Path) -> None:
    (tmp_path / "SOUL.md").write_text("thơm tho hương cốm\n", encoding="utf-8")
    (tmp_path / "USER.md").write_text("# user\n", encoding="utf-8")
    (tmp_path / "memory").mkdir()
    filler = "lorem " * 80
    (tmp_path / "memory" / "2026-08-13.md").write_text(
        "# 2026-08-13\n"
        "## 08:00 — ghi chú lặt vặt <!-- thyca:aaaaaaaa -->\n"
        f"- {filler}\n"
        "- liên kết memories của từng dự án và từng session\n"
        "## 09:00 — session id chat project <!-- thyca:bbbbbbbb -->\n"
        "- id session id chat id project id\n",
        encoding="utf-8",
    )
    archived = ArchivedMemory(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh", archive=archived)
    archived.reindex(at("2026-08-17"))
    found = facade.search(
        "liên kết memories project id chat session id", now=at("2026-08-17")
    )
    assert found.hits
    assert found.hits[0].memory_id.endswith("aaaaaaaa")
    assert all(not hit.memory_id.startswith("canonical#") for hit in found.hits)


def test_norm_version_rebuilds_stale_d_stroke(tmp_path: Path) -> None:
    (tmp_path / "SOUL.md").write_text("# soul\n", encoding="utf-8")
    (tmp_path / "USER.md").write_text("# user\n", encoding="utf-8")
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory" / "2026-08-13.md").write_text(
        "# 2026-08-13\n"
        "## 08:00 — đồ án <!-- thyca:aaaaaaaa -->\n"
        "- token_dstroke đồ ăn đặc biệt\n",
        encoding="utf-8",
    )
    archived = ArchivedMemory(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh", archive=archived)
    archived.reindex(at("2026-08-17"))
    row = archived.store._db.execute(
        "SELECT chunk_id, text_norm FROM chunks WHERE text_norm LIKE '%token_dstroke%'"
    ).fetchone()
    assert row is not None
    assert "đ" not in row["text_norm"]
    archived.store._db.execute(
        "UPDATE chunks SET text_norm = ? WHERE chunk_id = ?",
        ("token_dstroke đo an dac biet", row["chunk_id"]),
    )
    archived.store._db.execute(
        "UPDATE meta SET value = '1' WHERE key = 'norm_version'"
    )
    archived.store._db.commit()
    archived.store.close()
    again = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    rebuilt = again.archive.store._db.execute(
        "SELECT text_norm FROM chunks WHERE text_norm LIKE '%token_dstroke%'"
    ).fetchone()
    assert rebuilt is not None
    assert "đ" not in rebuilt["text_norm"]
    assert "do an" in rebuilt["text_norm"]
    hits = again.search("do an", now=at("2026-08-17"))
    assert any("token_dstroke" in hit.snippet for hit in hits.hits)


def _chunk(cid: str, path: str, sid: str) -> Chunk:
    return Chunk(
        chunk_id=cid,
        path=path,
        source_kind="daily",
        timeline_day="2026-09-01",
        memory_id=sid,
        memory_title="t",
        heading_raw="## 08:00",
        leaf_ord=1,
        line_start=1,
        line_end=2,
        text_raw="hello world leaf content here",
        text_norm="hello world leaf content here",
        content_hash="abc",
    )


def _seeded_store(tmp_path: Path) -> ArchiveStore:
    store = ArchiveStore(tmp_path / "m.sqlite")
    store.replace_source(
        "/m/2026-09-01.md", "daily", "2026-09-01", 1, 9,
        [_chunk("c1", "/m/2026-09-01.md", "2026-09-01#aaaaaaaa")],
    )
    store.usage.record_gets(["c1"], "2026-09-01#aaaaaaaa", "2026-09-01T00:00:00Z")
    store.usage.record_searches(["c1"], "2026-09-01#aaaaaaaa", "2026-09-01T00:00:00Z")
    return store


def test_f21_drop_source_is_one_transaction(tmp_path: Path, monkeypatch) -> None:
    store = _seeded_store(tmp_path)

    def boom(chunk_ids: list[str]) -> None:
        raise RuntimeError("crash between chunk delete and usage delete")

    monkeypatch.setattr(store.usage, "_delete_ids", boom)
    try:
        store.drop_source("/m/2026-09-01.md")
    except RuntimeError:
        pass
    else:
        raise AssertionError("expected the injected crash")

    assert store.source_stat("/m/2026-09-01.md") == (1, 9)
    assert store.chunk_ids() == ["c1"]
    assert store.usage.get_map() == {"c1": (1, "2026-09-01T00:00:00Z")}
    assert store.usage.search_map() == {"c1": (1, "2026-09-01T00:00:00Z")}
    store.close()


def test_f21_concurrent_record_and_read_never_collide(tmp_path: Path) -> None:
    store = _seeded_store(tmp_path)
    errors: list[BaseException] = []
    now = "2026-09-01T00:00:00Z"

    def worker(n: int) -> None:
        try:
            for i in range(25):
                store.usage.record_searches(["c1"], "s", now)
                store.usage.record_gets(["c1"], "s", now)
                store.fts_search("hello", None, 5, now)
                store.trigram_search("hello world", None, 5, now)
                store.get_chunk("c1", now)
                if i % 5 == 0:
                    store.usage.search_map()
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert store.usage.search_map()["c1"][0] == 1 + 8 * 25
    assert store.usage.get_map()["c1"][0] == 1 + 8 * 25
    store.close()


def test_f21_cross_process_lock_surfaces_as_archive_error(tmp_path: Path) -> None:
    store = _seeded_store(tmp_path)
    store._db.execute("PRAGMA busy_timeout=0")
    holder = sqlite3.connect(tmp_path / "m.sqlite")
    holder.execute("BEGIN EXCLUSIVE")
    try:
        try:
            store.usage.record_searches(["c1"], "s", "2026-09-01T00:00:00Z")
        except ArchiveError as exc:
            assert "locked" in str(exc)
            assert isinstance(exc.__cause__, sqlite3.OperationalError)
        else:
            raise AssertionError("expected ArchiveError")
        try:
            store.replace_source("/m/x.md", "daily", "2026-09-01", 1, 1, [])
        except ArchiveError as exc:
            assert isinstance(exc.__cause__, sqlite3.OperationalError)
        else:
            raise AssertionError("expected ArchiveError")
    finally:
        holder.execute("ROLLBACK")
        holder.close()
        store.close()


def test_f21_non_lock_operational_error_propagates_raw() -> None:
    assert is_lock_error(sqlite3.OperationalError("database is locked"))
    assert is_lock_error(sqlite3.OperationalError("database table is locked"))
    assert not is_lock_error(sqlite3.OperationalError("no such table: chunks"))

    class Probe:

        _lock = _t.RLock()
        _error_cls = ArchiveError

        @guarded
        def bug(self) -> None:
            raise sqlite3.OperationalError("no such table: chunks")

        @guarded
        def contention(self) -> None:
            raise sqlite3.OperationalError("database is locked")

    try:
        Probe().bug()
    except sqlite3.OperationalError as exc:
        assert "no such table" in str(exc)
    else:
        raise AssertionError("expected raw OperationalError")
    try:
        Probe().contention()
    except ArchiveError:
        pass
    else:
        raise AssertionError("expected ArchiveError")


def test_m5_split_parts_carry_own_spans_and_long_lines_split() -> None:
    chunker = Chunker()
    body = "Sentence one is here. Sentence two follows along. Sentence three ends it."
    assert len(body) < MAX_LEAF_CHARS
    long_body = " ".join([body] * 12)
    assert len(long_body) > MAX_LEAF_CHARS
    text = f"## 08:00 — t\n- {long_body}\n- short tail\n"
    chunks = chunker.chunk_markdown(
        "/m/2026-08-01.md", text, source_kind="daily", timeline_day="2026-08-01"
    )
    assert len(chunks) >= 2
    for chunk in chunks:
        assert 1 <= chunk.line_start <= chunk.line_end <= 3
        assert len(chunk.text_raw) <= MAX_LEAF_CHARS
    single = "x" * 2000
    chunks = chunker.chunk_markdown(
        "/m/2026-08-01.md",
        f"## 08:00 — t\n- {single}\n",
        source_kind="daily",
        timeline_day="2026-08-01",
    )
    assert len(chunks) >= 2
    assert all(len(chunk.text_raw) <= MAX_LEAF_CHARS for chunk in chunks)
    assert "".join(chunk.text_raw for chunk in chunks).replace(" ", "") == "-" + single


def test_identity_md_is_indexed_like_other_canonicals(tmp_path: Path) -> None:
    (tmp_path / "SOUL.md").write_text("# soul\n", encoding="utf-8")
    (tmp_path / "USER.md").write_text("# user\n", encoding="utf-8")
    (tmp_path / "IDENTITY.md").write_text(
        "# Identity\nuniqueword-identity-xyz\n", encoding="utf-8"
    )
    (tmp_path / "memory").mkdir()
    archived = ArchivedMemory(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh", archive=archived)
    archived.reindex(at("2026-08-17"))
    found = facade.search("uniqueword-identity-xyz", now=at("2026-08-17"))
    assert [hit.memory_id for hit in found.hits] == ["canonical#identity"]


def test_search_matches_heading_only_and_vietnamese_d_stroke(tmp_path: Path) -> None:
    (tmp_path / "memory").mkdir()
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    past = at("2026-08-15")
    now = at("2026-08-17")
    sid_title = facade.remember("BazziteUniqueTitle", "Daily driver OS on laptop", now=past)
    sid_dn = facade.remember("Trip", "Du lịch Đà Nẵng cuối tuần", now=past)
    facade.archive.reindex(now)

    res_title = facade.search("BazziteUniqueTitle", now=now)
    assert [hit.memory_id for hit in res_title.hits] == [sid_title]
    assert facade.archive.fts_hits("BazziteUniqueTitle", None, now, 5)

    fts_da = facade.archive.fts_hits("da", None, now, 5)
    assert [hit.memory_id for hit in fts_da] == [sid_dn]
    fts_da_nang = facade.archive.fts_hits("da nang", None, now, 5)
    assert [hit.memory_id for hit in fts_da_nang] == [sid_dn]


def test_facade_auto_reindexes_on_forward_day_rollover(tmp_path: Path) -> None:

    day1 = at("2026-08-15")
    day2 = at("2026-08-16")
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    sid = facade.remember("Rollover", "RolloverMarkerXYZ yesterday", now=day1)
    assert facade.archive.fts_memory_hits("RolloverMarkerXYZ", None, day1, 5)[0] == []
    same_day = facade.search("RolloverMarkerXYZ", now=day1)
    assert [(hit.memory_id, hit.match_type) for hit in same_day.hits] == [(sid, "today")]
    found = facade.search("RolloverMarkerXYZ", now=day2)
    assert [(hit.memory_id, hit.match_type) for hit in found.hits] == [(sid, "fts")]

    facade2 = MemoryFacade(tmp_path / "h2", timezone_name="Asia/Ho_Chi_Minh")
    h_sid = facade2.remember(
        "Morning tea",
        "Uong tra moi sang",
        kind="habit",
        habit="morning tea",
        now=day1,
    )
    obs = habit_observations(facade2, now=day2)
    assert [item["memory_id"] for item in obs] == [h_sid]


def test_long_doc_does_not_starve_distinct_memories_from_candidate_cap(tmp_path: Path) -> None:
    (tmp_path / "memory").mkdir()
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    past = at("2026-08-15")
    now = at("2026-08-17")
    long_body = "\n\n".join(
        f"Section {i} discusses sharedtoken99 " + ("detail " * 35) for i in range(60)
    )
    sid_long = facade.remember("Long manual", "First sharedtoken99 overview", content=long_body, now=past)
    sid_short = facade.remember("Short note", "Concise sharedtoken99 answer", now=past)
    facade.archive.reindex(now)

    assert facade.archive.store.memory_leaf_count(sid_long, "2026-08-17T10:00:00Z") >= 50
    res = facade.search("sharedtoken99", limit=5, now=now)
    assert {hit.memory_id for hit in res.hits} == {sid_long, sid_short}
    assert any(w.startswith("dedup hid ") for w in res.warnings)


def test_common_prefix_phrase_does_not_override_rare_entity_bm25(tmp_path: Path) -> None:
    (tmp_path / "memory").mkdir()
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    past = at("2026-08-15")
    now = at("2026-08-17")
    for idx in range(5):
        facade.remember(
            f"Lịch sử Nga {idx}",
            f"Hầu hết những người dân trong nước tham gia sự kiện {idx}",
            now=past,
        )
    sid_gold = facade.remember(
        "Lịch sử Singapore",
        "Người Mã Lai sinh sống bằng nghề chài lưới trong suốt cuộc chiến Opium.",
        now=past,
    )
    facade.archive.reindex(now)

    res = facade.search("Hầu hết những người Mã Lai làm gì trong suốt cuộc chiến Opium?", now=now)
    assert res.hits
    assert res.hits[0].memory_id == sid_gold


def test_trigram_runs_under_memory_view_when_fts_visible_below_limit(tmp_path: Path) -> None:

    (tmp_path / "memory").mkdir()
    facade = MemoryFacade(tmp_path, timezone_name="Asia/Ho_Chi_Minh")
    past = at("2026-08-15")
    now = at("2026-08-17")
    for idx in range(6):
        facade.remember(f"Other {idx}", f"mon thit bo #{idx}", chat="group-other", now=past)
    sid_self = facade.remember("Self", "an bun voi thit quay rat ngon", chat="group-self", now=past)
    facade.archive.reindex(now)

    view = MemoryView(
        window=WindowRef(channel_id="webui", kind="group", window_id="group-self"),
        bot_id="thyca",
        thyca_dir=tmp_path,
    )
    with bound_memory_view(view):
        res = facade.search("thit quya", limit=5, now=now)
    assert [hit.memory_id for hit in res.hits] == [sid_self]


def _open(root: Path) -> MemoryFacade:
    return MemoryFacade(root, timezone_name="Asia/Ho_Chi_Minh")


def _seed_used(root: Path) -> dict[str, tuple[int, int]]:
    """Notes with an id, and one without in a closed day, in today and in USER.md."""
    root.mkdir(parents=True)
    _seed(root)
    facade = _open(root)
    today = root / "memory" / f"{facade.archive.day()}.md"
    today.write_text(f"# {today.stem}\n", encoding="utf-8")
    for path, note in (
        (root / "memory" / "2026-08-13.md", "## 21:00 — xe đạp\n- sửa chiếc xe đạp màu xanh\n"),
        (root / "USER.md", "## 07:00 — trà sen\n- thích uống trà sen buổi sáng\n"),
        (today, "## 06:30 — điều hoà\n- gọi thợ sửa điều hoà phòng khách\n"),
    ):
        with path.open("a", encoding="utf-8") as stream:
            stream.write(note)
    facade.archive.reindex()
    for times, query in enumerate(("thịt quay", "chiếc xe đạp", "uống trà sen", "sửa điều hoà"), 1):
        for _ in range(times):
            assert facade.search(query, limit=1).hits
    facade.get(memory_id="2026-08-13#e5f6a7b8")
    facade.archive.store.close()
    used = _usage(root)
    assert used == {
        "ăn sáng bún bò": (0, 0),
        "bàn đồ nướng": (1, 1),
        "xe đạp": (0, 2),
        "trà sen": (0, 3),
        "điều hoà": (0, 4),
    }
    return used


def _usage(root: Path) -> dict[str, tuple[int, int]]:
    """Start on ``root`` and return ``title: (read, found)`` as the Memories page shows it."""
    facade = _open(root)
    assert all(Path(path).is_relative_to(root) for path in facade.archive.store.list_paths())
    used = {
        leaf.heading.split("— ")[-1]: (leaf.get_count, leaf.search_count)
        for leaf in facade.stats().leaves
    }
    facade.archive.store.close()
    return used


@pytest.mark.parametrize(
    "arrive",
    [
        lambda old, new: old.rename(new),
        lambda old, new: shutil.copytree(old, new),
        lambda old, new: shutil.copytree(old, new, copy_function=shutil.copy),
        lambda old, new: new.symlink_to(old),
    ],
    ids=["renamed", "copied", "copied-with-new-file-times", "symlink"],
)
def test_folder_at_another_path_opens_with_every_counter(tmp_path: Path, arrive) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    used = _seed_used(old)
    arrive(old, new)

    assert _usage(new) == used

    facade = _open(new)
    hit = facade.search("chiếc xe đạp", limit=1).hits[0]
    assert "sửa chiếc xe đạp" in facade.get(memory_id=hit.memory_id)
    facade.archive.store.close()


def test_linked_home_and_real_home_can_take_turns(tmp_path: Path) -> None:
    (tmp_path / "home").symlink_to("var/home")
    real, linked = tmp_path / "var/home/u/.thyca", tmp_path / "home/u/.thyca"
    used = _seed_used(real)

    assert [_usage(root) for root in (linked, real, linked)] == [used] * 3


def test_moved_folder_drops_only_counters_of_a_deleted_day(tmp_path: Path) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    used = _seed_used(old)
    old.rename(new)
    (new / "memory" / "2026-08-13.md").unlink()

    left = {title: used[title] for title in ("trà sen", "điều hoà")}
    assert _usage(new) == left
    store = ArchiveStore(new / "memory.sqlite")
    assert store.usage.get_map() == {}
    assert len(store.usage.search_map()) == len(left)
    store.close()


def test_index_left_half_moved_by_a_crashed_start_heals(tmp_path: Path) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    _seed_used(old)
    (old / "SOUL.md").write_text("", encoding="utf-8")
    used = _usage(old)
    old.rename(new)
    stat = (new / "SOUL.md").stat()
    store = ArchiveStore(new / "memory.sqlite")
    store._db.execute(
        "INSERT INTO source_files VALUES (?, 'canonical', NULL, ?, ?)",
        (str(new / "SOUL.md"), stat.st_mtime_ns, stat.st_size),
    )
    store._db.commit()
    store.close()

    assert _usage(new) == used


def test_counts_recorded_under_two_paths_add_up(tmp_path: Path) -> None:
    real, link = tmp_path / "real", tmp_path / "link"
    used = _seed_used(real)
    link.symlink_to(real)
    first, second = _open(real), _open(link)
    first.search("sửa điều hoà", limit=1)
    first.archive.reindex()
    first.archive.store.close()
    second.archive.store.close()

    assert _usage(real) == used | {"điều hoà": (0, 5)}


def test_failed_move_leaves_index_and_counters_as_they_were(tmp_path: Path, monkeypatch) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    used = _seed_used(old)
    old.rename(new)

    def boom(self: LeafUsage, moves: list[tuple[str, str, str]]) -> None:
        raise RuntimeError("crash between index move and usage move")

    with monkeypatch.context() as patch:
        patch.setattr(LeafUsage, "_move_ids", boom)
        with pytest.raises(RuntimeError, match="crash between"):
            _open(new)

    store = ArchiveStore(new / "memory.sqlite")
    assert all(Path(path).is_relative_to(old) for path in store.list_paths())
    store.close()
    assert _usage(new) == used


def test_replace_source_takes_over_the_file_from_another_folder_path(tmp_path: Path) -> None:
    store = _seeded_store(tmp_path)
    path = "/home/u/.thyca/memory/2026-09-01.md"
    store.replace_source(
        path, "daily", "2026-09-01", 1, 9, [_chunk("c1", path, "2026-09-01#aaaaaaaa")]
    )

    assert store.list_paths() == [path]
    assert store.chunk_ids() == ["c1"]
    assert store.usage.get_map() == {"c1": (1, "2026-09-01T00:00:00Z")}
    store.close()


@pytest.mark.parametrize(
    "step", ["list_paths", "source_stat", "chunk_ids", "keep_gets", "keep_searches"]
)
def test_second_process_on_another_path_cuts_into_a_refresh_without_loss(
    tmp_path: Path, monkeypatch, step: str
) -> None:
    real, link = tmp_path / "real", tmp_path / "link"
    used = _seed_used(real)
    link.symlink_to(real)
    first, second = _open(real), _open(link)
    owner = first.archive.store.usage if step.startswith("keep") else first.archive.store
    original = getattr(owner, step)

    def cut_in(*args: object) -> object:
        monkeypatch.setattr(owner, step, original)
        second._refresh_index()
        return original(*args)

    monkeypatch.setattr(owner, step, cut_in)
    first.reinforce("2026-08-13#e5f6a7b8")
    assert getattr(owner, step) == original
    first.archive.store.close()
    second.archive.store.close()

    assert _usage(real) == used


def test_two_starts_at_once_on_a_moved_folder_keep_every_counter(
    tmp_path: Path, monkeypatch
) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    used = _seed_used(old)
    old.rename(new)
    move = ArchiveStore.move_sources

    def late(self: ArchiveStore, moved: dict[str, str], renamed: dict[str, Chunk]) -> None:
        monkeypatch.setattr(ArchiveStore, "move_sources", move)
        second = _open(new)
        listing = second.archive.store.chunk_ids

        def cut_in() -> list[str]:
            move(self, moved, renamed)
            return listing()

        monkeypatch.setattr(second.archive.store, "chunk_ids", cut_in)
        second._refresh_index()
        second.archive.store.close()

    monkeypatch.setattr(ArchiveStore, "move_sources", late)
    _open(new).archive.store.close()
    assert ArchiveStore.move_sources is move

    assert _usage(new) == used


def _write(path: Path, note: str) -> bytes:
    """Add a note by hand and return what the file holds now."""
    with path.open("a", encoding="utf-8") as stream:
        stream.write(note)
    return path.read_bytes()


@pytest.mark.parametrize(
    ("file", "sid"),
    [("memory/2026-08-13.md", "2026-08-13#dddddddd"), ("USER.md", "canonical#user#dddddddd")],
    ids=["closed-day", "USER"],
)
def test_marker_copied_inside_one_file_stays_with_the_first_note(
    tmp_path: Path, file: str, sid: str
) -> None:
    _seed(tmp_path)
    path = tmp_path / file
    _write(path, "## 20:00 — lớp bơi <!-- thyca:dddddddd -->\n- học bơi ếch với thầy Minh\n")
    facade = _open(tmp_path)
    facade.search("học bơi ếch", limit=1)
    facade.archive.store.close()
    text = _write(
        path, "## 21:00 — chép tay <!-- thyca:dddddddd -->\n- mua vé xem phim tối thứ bảy\n"
    )

    facade = _open(tmp_path)
    assert path.read_bytes() == text
    counts = facade.archive.store.usage.search_map()
    assert {leaf: count for leaf, (count, _last) in counts.items()} == {f"{sid}#1": 1}
    hit = facade.search("vé xem phim", limit=1).hits[0]
    assert (hit.chunk_id, hit.heading) == (f"{sid}#{ENTRY_STRIDE + 1}", "## 21:00 — chép tay")
    read = facade.get(memory_id=sid)
    assert "học bơi ếch" in read
    assert "vé xem phim" not in read
    facade.archive.store.close()


def test_two_notes_with_one_marker_look_the_same_once_the_day_is_over(tmp_path: Path) -> None:
    (tmp_path / "memory").mkdir()
    facade = _open(tmp_path)
    day = facade.archive.day()
    _write(
        tmp_path / "memory" / f"{day}.md",
        "## 08:00 — lớp bơi <!-- thyca:dddddddd -->\n- học bơi ếch với thầy Minh\n"
        "## 21:00 — chép tay <!-- thyca:dddddddd -->\n- mua vé xem phim tối thứ bảy\n"
        "- rủ thêm hai người bạn cùng lớp\n",
    )

    def view(now: datetime) -> tuple[list[tuple[str, str]], list[str]]:
        hits = [
            facade.search(query, limit=1, now=now).hits[0]
            for query in ("học bơi ếch", "vé xem phim", "hai người bạn cùng lớp")
        ]
        read = facade.get(memory_id=f"{day}#dddddddd", now=now).splitlines()[1:]
        return [(hit.chunk_id, hit.heading) for hit in hits], read

    now = datetime.now(UTC)
    today = view(now)
    assert facade.archive.store.list_paths() == []
    assert today == (
        [
            (f"{day}#dddddddd#1", "## 08:00 — lớp bơi"),
            (f"{day}#dddddddd#{ENTRY_STRIDE + 1}", "## 21:00 — chép tay"),
            (f"{day}#dddddddd#{ENTRY_STRIDE + 2}", "## 21:00 — chép tay"),
        ],
        ["- học bơi ếch với thầy Minh"],
    )
    assert view(now + timedelta(days=1)) == today
    assert facade.archive.store.list_paths() == [str(tmp_path / "memory" / f"{day}.md")]
    facade.archive.store.close()


@pytest.mark.parametrize("days_later", [0, 1], ids=["today", "day-is-over"])
@pytest.mark.parametrize(
    "first_note", ["- ghi chú riêng của coder\n", ""], ids=["first-has-text", "first-is-empty"]
)
def test_second_note_under_one_marker_is_not_read_as_its_first_owner(
    tmp_path: Path, days_later: int, first_note: str
) -> None:
    (tmp_path / "memory").mkdir()
    facade = _open(tmp_path)
    day = facade.archive.day()
    path = tmp_path / "memory" / f"{day}.md"
    _write(
        path,
        f'## 08:00 — một <!-- thyca {{"id":"dddddddd","bots":["coder"]}} -->\n{first_note}'
        '## 21:00 — hai <!-- thyca {"id":"dddddddd","bots":["designer"]} -->\n'
        "- bí mật thứ nhất của designer\n- bí mật thứ hai của designer\n",
    )
    leaves = facade.archive.chunker.chunk_markdown(
        path, path.read_text(encoding="utf-8"), source_kind="daily", timeline_day=day
    )
    assert sum("designer" in leaf.text_raw for leaf in leaves) == 2
    now = datetime.now(UTC) + timedelta(days=days_later)
    facade._refresh_index(now)
    window = WindowRef(channel_id="webui", kind="dm", window_id="dm-coder")

    with bound_memory_view(MemoryView(window=window, bot_id="coder", thyca_dir=tmp_path)):
        for leaf in leaves:
            try:
                read = facade.get(chunk_id=leaf.chunk_id, now=now)
            except ArchiveError:
                continue
            assert "designer" not in read
    facade.archive.store.close()


def _two_under_one_marker(root: Path, first: dict, second: dict) -> tuple[MemoryFacade, str]:
    """Today's file with two entries that share the marker ``dddddddd``."""
    (root / "memory").mkdir()
    facade = _open(root)
    day = facade.archive.day()
    blocks = [
        f"## {hour} — {entry['title']} <!-- thyca {json.dumps({'id': 'dddddddd', **entry['meta']})}"
        f" -->\n- {entry['text']}\n"
        for hour, entry in (("08:00", first), ("21:00", second))
    ]
    _write(root / "memory" / f"{day}.md", "".join(blocks))
    return facade, day


@pytest.mark.parametrize("days_later", [0, 1], ids=["today", "day-is-over"])
@pytest.mark.parametrize("differ", ["chat", "owner"])
@pytest.mark.parametrize(
    ("first_meta", "second_meta"),
    [
        ({"task": "task-11111111", "status": "open"}, {"task": "task-11111111", "status": "open"}),
        ({"task": "task-11111111", "status": "open"}, {"task": "task-22222222", "status": "done"}),
        ({"kind": "habit", "habit": "thói quen đầu"}, {"kind": "habit", "habit": "thói quen sau"}),
        ({"kind": "habit", "habit": "thói quen đầu"}, {"task": "task-22222222", "status": "open"}),
    ],
    ids=["one-task", "two-tasks", "habits", "habit-then-task"],
)
def test_tasks_and_habits_list_the_first_of_two_entries_or_nothing(
    tmp_path: Path, first_meta: dict, second_meta: dict, differ: str, days_later: int
) -> None:
    first_side, second_side, reads_first = {
        "chat": ({"chat": "dm-coder"}, {"chat": "room"}, ("coder", "dm", "dm-coder")),
        "owner": (
            {"chat": "room", "bots": ["designer"]},
            {"chat": "room", "bots": ["coder"]},
            ("designer", "group", "room"),
        ),
    }[differ]
    facade, day = _two_under_one_marker(
        tmp_path,
        {"title": "mục đầu", "text": "chữ của mục đầu", "meta": first_meta | first_side},
        {"title": "mục sau", "text": "chữ của mục sau", "meta": second_meta | second_side},
    )
    now = datetime.now(UTC) + timedelta(days=days_later)
    facade._refresh_index(now)

    def listed(bot: str, kind: str, window: str) -> tuple[str, list[dict]]:
        view = MemoryView(WindowRef(window, "webui", kind), bot, tmp_path)
        token = bind_bot_id(bot)
        try:
            with bound_memory_view(view):
                rows = [
                    *facade.tasks(now=now)["tasks"],
                    *facade.tasks(now=now, allow_own_cross_window=True)["tasks"],
                    *habit_observations(facade, now=now),
                ]
                try:
                    return facade.get(memory_id=f"{day}#dddddddd", now=now), rows
                except ArchiveError:
                    return "", rows
        finally:
            reset_bot_id(token)

    read, rows = listed("coder", "group", "room")
    assert (read, rows) == ("", [])
    read, rows = listed(*reads_first)
    assert "chữ của mục đầu" in read
    assert "sau" not in f"{read}{rows}"
    if "task" in first_meta:
        assert [(row["title"], row["summary"]) for row in rows] == [
            ("mục đầu", "chữ của mục đầu")
        ] * 2
    else:
        assert [(row["habit"], row["days"]) for row in rows] == [("thói quen đầu", [day])]
    facade.archive.store.close()


@pytest.mark.parametrize("days_later", [0, 1], ids=["today", "day-is-over"])
def test_entry_copied_with_its_heading_is_found_but_not_listed(
    tmp_path: Path, days_later: int
) -> None:
    heading = {"title": "họp nhóm", "meta": {}}
    facade, day = _two_under_one_marker(
        tmp_path,
        heading | {"text": "bản gốc bàn về ngân sách"},
        heading | {"text": "bản chép nói tới nhân sự\n- thêm một dòng về tuyển dụng"},
    )
    path = tmp_path / "memory" / f"{day}.md"
    path.write_text(path.read_text(encoding="utf-8").replace("21:00", "08:00"), encoding="utf-8")
    now = datetime.now(UTC) + timedelta(days=days_later)
    facade._refresh_index(now)

    original = "- bản gốc bàn về ngân sách"
    found = [
        facade.search(query, now=now).hits[0]
        for query in ("bàn về ngân sách", "nói tới nhân sự", "dòng về tuyển dụng")
    ]
    assert [hit.chunk_id.rsplit("#")[-1] for hit in found] == [
        "1", str(ENTRY_STRIDE + 1), str(ENTRY_STRIDE + 2)
    ]
    by_day = list_day_entries(facade.archive, day, now=now).hits
    assert [hit.snippet for hit in by_day] == [original]
    assert {(hit.memory_leaf_count, hit.has_more) for hit in (*found, *by_day)} == {(1, False)}
    page = facade.stats(now=now)
    assert [(leaf.snippet, leaf.search_count) for leaf in page.leaves] == [(original, 1)]
    if not days_later:
        assert [entry["body"] for entry in facade.today_entries(now=now)] == [original]
    assert facade.get(memory_id=f"{day}#dddddddd", now=now).splitlines()[1:] == [original]
    facade.archive.store.close()


@pytest.mark.parametrize("days_later", [0, 1], ids=["today", "day-is-over"])
def test_heading_without_text_leaves_its_id_to_the_next_entry(
    tmp_path: Path, days_later: int
) -> None:
    entry = {"title": "việc", "meta": {"task": "task-11111111", "status": "open"}}
    facade, day = _two_under_one_marker(
        tmp_path, entry | {"text": "xoá dòng này"}, entry | {"text": "gọi thợ sửa mái nhà"}
    )
    path = tmp_path / "memory" / f"{day}.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("- xoá dòng này\n", ""), encoding="utf-8"
    )
    now = datetime.now(UTC) + timedelta(days=days_later)
    facade._refresh_index(now)

    assert [row["summary"] for row in facade.tasks(now=now)["tasks"]] == ["gọi thợ sửa mái nhà"]
    assert facade.search("thợ sửa mái", now=now).hits[0].chunk_id == f"{day}#dddddddd#1"
    facade.archive.store.close()


@pytest.mark.parametrize("days_later", [0, 1], ids=["today", "day-is-over"])
@pytest.mark.parametrize("kind", ["note", "habit", "task"])
def test_writing_about_the_second_entry_leaves_the_first_alone(
    tmp_path: Path, kind: str, days_later: int
) -> None:
    room = {"bots": ["coder"], "chat": "room"}
    first_meta, second_meta = {
        "note": (room | {"chat": "dm-coder"}, room),
        "habit": (
            room | {"kind": "habit", "habit": "đọc sách"},
            room | {"kind": "habit", "habit": "trả lời ngắn"},
        ),
        "task": (room, room | {"task": "task-22222222", "status": "open"}),
    }[kind]
    facade, day = _two_under_one_marker(
        tmp_path,
        {"title": "riêng", "text": "cổng máy chủ là 8080", "meta": first_meta},
        {"title": "nhóm", "text": "họp lúc ba giờ", "meta": second_meta},
    )
    path = tmp_path / "memory" / f"{day}.md"
    before = path.read_text(encoding="utf-8")
    now = datetime.now(UTC) + timedelta(days=days_later)
    token = bind_bot_id("coder")
    try:
        if kind == "habit":
            sid = facade.record_habit_entry(
                "nhóm", "trả lời ngắn thôi", habit="trả lời ngắn", habit_explicit=True,
                chat="room", now=now,
            )
        elif kind == "task":
            sid = facade.upsert_task_card(
                "nhóm", "họp xong rồi", task="task-22222222", chat="room", now=now
            )
        else:
            sid = facade.append_other_journal("nhóm", "cổng máy chủ là 8080", chat="room", now=now)
    finally:
        reset_bot_id(token)

    assert path.read_text(encoding="utf-8").startswith(before)
    assert sid is not None
    assert sid != f"{day}#dddddddd"
    assert "- cổng máy chủ là 8080" in facade.get(memory_id=f"{day}#dddddddd", now=now)
    facade.archive.store.close()


@pytest.mark.parametrize("days_later", [0, 1], ids=["today", "day-is-over"])
@pytest.mark.parametrize(
    "first_meta",
    [{}, {"task": "task-11111111", "status": "open"}, {"kind": "habit", "habit": "đọc sách"}],
    ids=["note", "other-task", "habit"],
)
def test_task_in_a_second_entry_is_closed_by_its_owner_only(
    tmp_path: Path, first_meta: dict, days_later: int
) -> None:
    facade, _day = _two_under_one_marker(
        tmp_path,
        {"title": "một", "text": "của coder", "meta": {"bots": ["coder"], **first_meta}},
        {
            "title": "hai",
            "text": "của designer",
            "meta": {"bots": ["designer"], "task": "task-22222222", "status": "open"},
        },
    )
    now = datetime.now(UTC) + timedelta(days=days_later)
    facade._refresh_index(now)

    def close(bot: str) -> str:
        token = bind_bot_id(bot)
        try:
            return facade.upsert_task_card(
                "hai", "xong", task="task-22222222", status="done", now=now
            )
        finally:
            reset_bot_id(token)

    with pytest.raises(ArchiveError, match="another owner's task"):
        close("coder")
    close("designer")
    listed = {row["task_id"]: row["status"] for row in facade.tasks(now=now)["tasks"]}
    assert listed["task-22222222"] == "done"
    facade.archive.store.close()


def test_one_file_costs_the_same_with_few_and_with_many_days(tmp_path: Path) -> None:
    def steps(days: int) -> int:
        folder = tmp_path / str(days)
        store = ArchiveStore(folder / "memory.sqlite")
        for number in range(days):
            day = (datetime(2020, 1, 1) + timedelta(days=number)).date().isoformat()
            path = str(folder / "memory" / f"{day}.md")
            store.replace_source(path, "daily", day, 1, 1, [])
        taken = 0

        def step() -> int:
            nonlocal taken
            taken += 1
            return 0

        path = str(folder / "memory" / "2026-08-13.md")
        store._db.set_progress_handler(step, 1)
        assert store.source_stat(path) is None
        for size in (1, 2):
            store.replace_source(path, "daily", "2026-08-13", 1, size, [])
            assert store.source_stat(path) == (1, size)
        store.usage.keep_gets(set())
        store._db.set_progress_handler(None, 1)
        store.close()
        return taken

    assert 0 < steps(400) <= steps(20) + 20


def test_same_title_above_a_marked_note_survives_moves_with_every_count(tmp_path: Path) -> None:
    """Reading a note writes its computed id as marker; a new note above it computes the same id."""
    old, new = tmp_path / "old", tmp_path / "new"
    (old / "memory").mkdir(parents=True)
    path = old / "memory" / "2026-08-13.md"
    _write(path, "## 09:00 — họp nhóm\n- bàn kế hoạch cho tuần sau\n")
    facade = _open(old)
    facade.get(memory_id=facade.search("kế hoạch cho tuần sau", limit=1).hits[0].memory_id)
    facade.archive.store.close()
    above = "## 07:00 — họp nhóm\n- mục mới viết tay phía trên\n"
    path.write_text(above + path.read_text(encoding="utf-8"), encoding="utf-8")

    for came_from, root in ((None, old), (old, new), (new, old)):
        if came_from is not None:
            came_from.rename(root)
        facade = _open(root)
        facade._refresh_index()
        usage = facade.archive.store.usage
        assert len(set(facade.archive.store.chunk_ids())) == 2
        for counts in (usage.get_map(), usage.search_map()):
            assert [count for count, _last in counts.values()] == [1]
        facade.archive.store.close()
