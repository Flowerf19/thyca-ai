from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from test_serve_chat import _chat, _json, _save_task, _start, _stop

from thyca.bots.card import BotCard
from thyca.conversations.store.admin import AdminStore
from thyca.memories.heading import parse_heading


def _post(httpd, path: str, payload: object) -> tuple[int, dict]:
    request = Request(
        f"http://127.0.0.1:{httpd.server_address[1]}{path}",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def _group_rows(httpd) -> list[dict]:
    return _json(httpd, "/api/conversations?kind=group")["conversations"]


def _task_headings(tmp_path: Path, task_id: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for path in sorted((tmp_path / "memory").glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                meta = parse_heading(line)
                if meta is not None and meta.task == task_id:
                    found.append((path.name, meta.status or ""))
    return found


def test_w1_task_status_done_cancelled_open_keeps_due(tmp_path: Path) -> None:
    app = _chat(tmp_path)
    app._bots.create(BotCard(
        bot_id="coder", name="Coder", role="Coder", description="Codes.",
        persona="You code.",
    ))
    memory_id = app.job_facade().remember(
        "Nén ảnh bìa", "Đang nén ảnh", task="task-0000000a", kind="checkpoint",
        status="open", bots=["coder"], due="2026-12-31", now=datetime.now(UTC),
    )
    httpd, thread = _start(tmp_path, app)
    try:
        for status, expected_key in (("done", "closed"), ("cancelled", "closed"), ("open", "open")):
            assert _post(httpd, "/api/memory/update", {"memory_id": memory_id, "status": status}) == (
                200, {"ok": True}
            )
            work = _json(httpd, "/api/bots/coder/work")
            rows = work[expected_key]
            assert len(rows) == 1
            assert rows[0]["memory_id"] == memory_id
            assert rows[0]["status"] == status
            assert rows[0]["due"] == "2026-12-31"
            other_key = "open" if expected_key == "closed" else "closed"
            assert work[other_key] == []
    finally:
        _stop(httpd, thread)
        app.shutdown()


def test_w3_two_cards_from_different_chats_change_together(tmp_path: Path) -> None:
    app = _chat(tmp_path)
    app._bots.create(BotCard(
        bot_id="coder", name="Coder", role="Coder", description="Codes.",
        persona="You code.",
    ))
    facade = app.job_facade()
    now = datetime.now(UTC)
    first_id = facade.remember(
        "Viết tài liệu chung", "Bản thảo đầu", task="task-0000002a", kind="checkpoint",
        status="open", bots=["coder"], chat="chat-first", now=now - timedelta(hours=25),
    )
    second_id = facade.remember(
        "Viết tài liệu chung", "Bản thảo hai", task="task-0000002a", kind="checkpoint",
        status="open", bots=["coder"], chat="chat-second", now=now,
    )
    assert first_id != second_id
    assert len({day for day, _ in _task_headings(tmp_path, "task-0000002a")}) == 2
    httpd, thread = _start(tmp_path, app)
    try:
        work = _json(httpd, "/api/bots/coder/work")
        assert len(work["open"]) == 1
        memory_id = work["open"][0]["memory_id"]
        for status in ("done", "cancelled", "open"):
            assert _post(httpd, "/api/memory/update", {"memory_id": memory_id, "status": status}) == (
                200, {"ok": True}
            )
            headings = _task_headings(tmp_path, "task-0000002a")
            assert len(headings) == 2
            assert [s for _, s in headings] == [status, status]
            assert len({day for day, _ in headings}) == 2
    finally:
        _stop(httpd, thread)
        app.shutdown()


def test_w4_refusals_write_nothing(tmp_path: Path) -> None:
    app = _chat(tmp_path)
    app._bots.create(BotCard(
        bot_id="coder", name="Coder", role="Coder", description="Codes.",
        persona="You code.",
    ))
    _save_task(app, 1, "Việc thật", "Đang làm", bots=["coder"])
    facade = app.job_facade()
    note_id = facade.remember("Ghi chú thường", "Chỉ là ghi chú", now=datetime.now(UTC))
    httpd, thread = _start(tmp_path, app)
    try:
        task_id = _json(httpd, "/api/bots/coder/work")["open"][0]["memory_id"]
        unknown_id = "20000101#deadbeef"
        assert facade.entry_meta(unknown_id) is None
        before_files = {
            path.name: path.read_text(encoding="utf-8")
            for path in (tmp_path / "memory").glob("*.md")
        }
        cases = [
            ({"memory_id": task_id, "status": "finished"}, 400, {"error": "invalid status"}),
            ({"memory_id": task_id, "status": 5}, 400, {"error": "invalid status"}),
            ({"memory_id": task_id, "status": ["done"]}, 400, {"error": "invalid status"}),
            ({"memory_id": note_id, "status": "done"}, 400, {"error": "not a task"}),
            ({"memory_id": unknown_id, "status": "done"}, 404, {"error": "memory not found"}),
            ({"memory_id": task_id}, 400, {"error": "nothing to update"}),
        ]
        for payload, code, body in cases:
            assert _post(httpd, "/api/memory/update", payload) == (code, body)
        after_files = {
            path.name: path.read_text(encoding="utf-8")
            for path in (tmp_path / "memory").glob("*.md")
        }
        assert after_files == before_files
        work = _json(httpd, "/api/bots/coder/work")
        assert [row["title"] for row in work["open"]] == ["Việc thật"]
        assert work["closed"] == []
    finally:
        _stop(httpd, thread)
        app.shutdown()


def test_v1_named_groups_stay_and_blank_non_dm_is_removed(tmp_path: Path) -> None:
    app = _chat(tmp_path)
    for bot_id in ("coder", "designer"):
        app._bots.create(BotCard(
            bot_id=bot_id, name=bot_id, role="R", description="D.", persona="You work.",
        ))
    httpd, thread = _start(tmp_path, app)
    try:
        first = _json(
            httpd, "/api/groups", method="POST",
            data=b'{"bots":["thyca","coder"],"title":"Nhom Mot"}',
        )
        second = _json(
            httpd, "/api/groups", method="POST",
            data=b'{"bots":["thyca","designer"],"title":"Nhom Hai"}',
        )
        expected_titles = {first["group_id"]: "Nhom Mot", second["group_id"]: "Nhom Hai"}
        assert {
            row["group_id"]: row.get("title") for row in _group_rows(httpd)
        } == expected_titles

        dm = _json(httpd, "/api/bots/designer/dm")
        assert dm["kind"] == "dm"
        assert {
            row["group_id"]: row.get("title") for row in _group_rows(httpd)
        } == expected_titles

        blank = app._conversations.create()
        assert not blank.dm_bot and len(blank.bots) < 2
        third = _json(
            httpd, "/api/groups", method="POST",
            data=b'{"bots":["coder","designer"],"title":"Nhom Ba"}',
        )
        expected_titles[third["group_id"]] = "Nhom Ba"
        stored_ids = [row.ref.id for row in AdminStore(tmp_path).list(limit=500)[0]]
        assert blank.conversation_id not in stored_ids
        assert {
            row["group_id"]: row.get("title") for row in _group_rows(httpd)
        } == expected_titles
    finally:
        _stop(httpd, thread)
        app.shutdown()
