from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from test_serve_chat import FakeLLM, _chat, _json, _start, _stop, _url

from thyca.bots.card import BotCard
from thyca.llms.llm_base import ChatReply


def _post(httpd, path: str, payload: object) -> tuple[int, dict]:
    request = Request(
        _url(httpd, path),
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def _app(tmp_path: Path, reply: str = "pong"):
    app = _chat(tmp_path, FakeLLM(ChatReply(content=reply)))
    app._bots.create(
        BotCard(
            bot_id="coder", name="coder", role="Coder",
            description="Codes.", persona="You code.",
        )
    )
    return app


def test_n1_group_create_requires_a_name(tmp_path: Path) -> None:
    app = _app(tmp_path)
    httpd, thread = _start(tmp_path, app)
    try:
        for body in (
            b'{"bots":["thyca","coder"]}',
            b'{"bots":["thyca","coder"],"title":"   "}',
            b'{"bots":["thyca","coder"],"title":""}',
            b'{"bots":["thyca","coder"],"title":null}',
        ):
            request = Request(
                _url(httpd, "/api/groups"), data=body, method="POST",
                headers={"Content-Type": "application/json"},
            )
            try:
                urlopen(request, timeout=5)
            except HTTPError as exc:
                assert exc.code == 400
                assert json.loads(exc.read().decode("utf-8")) == {"error": "invalid title"}
            else:
                raise AssertionError("expected 400 for missing or blank title")
            assert _json(httpd, "/api/conversations?kind=group")["conversations"] == []
        assert app.list_payload()["conversations"] == []
    finally:
        _stop(httpd, thread)
        app.shutdown()


def test_n2_group_rename_requires_a_name_and_keeps_old_name(tmp_path: Path) -> None:
    app = _app(tmp_path)
    httpd, thread = _start(tmp_path, app)
    try:
        created = _json(
            httpd, "/api/groups", method="POST",
            data=b'{"bots":["thyca","coder"],"title":"Nhom Ban Dau"}',
        )
        path = f"/api/groups/{created['group_id']}/title"
        for payload in ({"title": "   "}, {"title": ""}, {"title": None}, {}):
            status, body = _post(httpd, path, payload)
            assert (status, body) == (400, {"error": "invalid title"})
            detail = _json(httpd, f"/api/groups/{created['group_id']}")
            assert detail["title"] == "Nhom Ban Dau"
            listed = _json(httpd, "/api/conversations?kind=group")["conversations"]
            assert [row["title"] for row in listed] == ["Nhom Ban Dau"]
    finally:
        _stop(httpd, thread)
        app.shutdown()


def test_n3_old_untitled_group_opens_lists_and_takes_messages(tmp_path: Path) -> None:
    app = _app(tmp_path, reply="pong")
    old = app.create(bots=["thyca", "coder"])
    sid = old["conversation_id"]
    httpd, thread = _start(tmp_path, app)
    try:
        detail = _json(httpd, f"/api/groups/{sid}")
        assert detail["kind"] == "group" and detail["group_id"] == sid
        assert "title" not in detail
        listed = _json(httpd, "/api/conversations?kind=group")["conversations"]
        rows = [row for row in listed if row["group_id"] == sid]
        assert len(rows) == 1 and "title" not in rows[0]
        turned = _json(
            httpd, f"/api/groups/{sid}/turn", method="POST",
            data=b'{"text":"xin chao"}',
        )
        assert turned["reply"] == "pong"
        after = _json(httpd, f"/api/groups/{sid}")
        assert "title" not in after
    finally:
        _stop(httpd, thread)
        app.shutdown()
