from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from seeded_config import seeded_config
from test_serve_trace import _json, _start, _stop

from thyca.app.chat_app import ChatApp
from thyca.configs import ModelCfg, PricingCfg, load, save
from thyca.conversations.runtime import ConversationManager
from thyca.core.protocol import Message
from thyca.llms.llm_base import ChatReply

USAGE = {
    "prompt_tokens": 1_000_000,
    "cached_tokens": 0,
    "completion_tokens": 500_000,
    "total_tokens": 1_500_000,
}


class _UsageLLM:
    def __init__(self) -> None:
        self.requests: list = []

    async def chat(self, messages, tools=None):
        self.requests.append(messages)
        return ChatReply(content="ok", usage=dict(USAGE), finish_reason="stop")


def test_u5_saved_zero_prices_are_unknown_cost_unless_general_prices_apply(tmp_path: Path) -> None:
    cfg = seeded_config()
    cfg.pricing["general-listed"] = PricingCfg(input=2.0, cache=0.5, output=4.0)
    cfg.pricing["priced-model"] = PricingCfg(input=99.0, cache=99.0, output=99.0)
    cfg.models.update({
        "unpriced-model": ModelCfg(provider="test", input=0, cache=0, output=0),
        "gpt-4o-mini": ModelCfg(provider="test", input=0, cache=0, output=0),
        "general-listed": ModelCfg(provider="test", input=0, cache=0, output=0),
        "priced-model": ModelCfg(provider="test", input=1.0, cache=0.5, output=3.0),
    })
    save(cfg, tmp_path / "config.json")
    loaded = load(tmp_path / "config.json")
    app = ChatApp(tmp_path, loaded, connect=_UsageLLM())
    try:
        cid = app.bot_dm("thyca")["conversation_id"]
        for model in ("unpriced-model", "gpt-4o-mini", "general-listed", "priced-model"):
            result = app.turn(cid, f"run {model}", model=model)
            assert result["reply"] == "ok"
    finally:
        app.shutdown()

    reopened = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=_UsageLLM())
    httpd, thread = _start(tmp_path, reopened)
    try:
        listing = _json(httpd, "/api/traces?limit=50")
        assert listing["total"] == 4
        by_model = {row["model"]: row for row in listing["traces"]}
        assert set(by_model) == {"unpriced-model", "gpt-4o-mini", "general-listed", "priced-model"}

        assert by_model["unpriced-model"]["cost_usd"] is None
        assert by_model["gpt-4o-mini"]["cost_usd"] == 0.45
        assert by_model["general-listed"]["cost_usd"] == 4.0
        assert by_model["priced-model"]["cost_usd"] == 2.5

        unpriced_stats = _json(httpd, "/api/traces/stats?model=unpriced-model")
        assert unpriced_stats["totals"]["turns"] == 1
        assert unpriced_stats["totals"]["cost_usd"] is None
        assert unpriced_stats["totals"]["priced_turns"] == 0

        listed_stats = _json(httpd, "/api/traces/stats?model=general-listed")
        assert listed_stats["totals"]["cost_usd"] == 4.0
        assert listed_stats["totals"]["priced_turns"] == 1

        all_stats = _json(httpd, "/api/traces/stats")
        assert all_stats["totals"]["turns"] == 4
        assert all_stats["totals"]["priced_turns"] == 3
        assert all_stats["totals"]["cost_usd"] == 6.95
    finally:
        _stop(httpd, thread)
        reopened.shutdown()


def test_u6_group_listed_under_title_and_search_by_title_finds_turns(tmp_path: Path) -> None:
    save(seeded_config(), tmp_path / "config.json")
    app = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=_UsageLLM())
    manager = ConversationManager(tmp_path / "sessions")
    def fill(conversation_id: str, text: str, ts: str) -> None:
        manager.load(conversation_id)
        manager.append(Message(role="user", content=text, ts=ts))
        manager.append(
            Message(
                role="assistant", content="trả lồi", ts=ts,
                meta={"kind": "llm", "round": 1, "model": "gpt-4o-mini",
                      "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                      "finish_reason": "stop"},
            ),
            actor="thyca",
        )

    try:
        titled = manager.create()
        fill(titled.conversation_id, "câu hỏi đầu tiên", "2026-08-26T09:12:03Z")
        manager.store.set_group_title(titled.path, "Chiến Dịch Xuân")
        manager.update_group_title(titled.conversation_id, "Chiến Dịch Xuân")

        untitled = manager.create()
        fill(untitled.conversation_id, "câu hỏi không tiêu đề", "2026-08-26T10:12:03Z")
    finally:
        app.shutdown()

    chat = ChatApp(tmp_path, load(tmp_path / "config.json"), connect=_UsageLLM())
    httpd, thread = _start(tmp_path, chat)
    try:
        listing = _json(httpd, "/api/traces?limit=50")
        assert listing["total"] == 2
        by_group = {row["group_id"]: row for row in listing["traces"]}
        assert by_group[titled.conversation_id]["title"] == "Chiến Dịch Xuân"
        assert by_group[untitled.conversation_id]["title"] == untitled.conversation_id

        found = _json(httpd, "/api/traces?q=" + quote("Chiến Dịch"))
        assert found["total"] == 1
        assert [(row["group_id"], row["title"]) for row in found["traces"]] == [
            (titled.conversation_id, "Chiến Dịch Xuân")
        ]

        lower = _json(httpd, "/api/traces?q=" + quote("dịch xuân"))
        assert lower["total"] == 1
        assert lower["traces"][0]["group_id"] == titled.conversation_id

        searched_stats = _json(httpd, "/api/traces/stats?q=" + quote("Chiến Dịch"))
        assert searched_stats["totals"]["turns"] == 1

        by_id = _json(httpd, "/api/traces?q=" + quote(untitled.conversation_id))
        assert by_id["total"] == 1
        assert by_id["traces"][0]["title"] == untitled.conversation_id
    finally:
        _stop(httpd, thread)
        chat.shutdown()
