"""Record a scripted WebUI demo video of Thyca (thyca, searcher, march7th) via Chrome CDP and ffmpeg."""

from __future__ import annotations

import argparse
import base64
import json
import os
import secrets
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

from thyca.serve.static import content_type, safe_file

ROOT = Path(__file__).resolve().parents[1]
WEBUI = ROOT / "thyca" / "webui"
DEFAULT_OUTPUT = ROOT / "docs" / "demo" / "thyca-demo.mp4"


def _find_chrome() -> str:
    env_bin = os.environ.get("THYCA_CHROME", "").strip()
    if env_bin and Path(env_bin).is_file():
        return env_bin
    for candidate in (
        "/home/bazzite/.local/share/flatpak/exports/bin/com.google.Chrome",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    raise RuntimeError("Chrome/Chromium binary not found; set THYCA_CHROME")


def _iso(offset_minutes: int = 0) -> str:
    return (
        (datetime.now(UTC) + timedelta(minutes=offset_minutes))
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _today() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


def _yesterday() -> str:
    return (datetime.now(UTC) - timedelta(days=1)).strftime("%Y-%m-%d")


class DemoState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.bots = [
            {
                "id": "thyca",
                "name": "thyca",
                "role": "Quản lý đội bot",
                "description": "Điều phối công việc, giao nhiệm vụ giữa các bot, quản lý bộ nhớ và hồ sơ chung.",
                "tint": "accent",
                "avatar": "star",
                "system": True,
                "bash": "ask",
                "memory": {"read": True, "write": True},
                "model": {"id": "gemini-2.5-pro", "thinking": "high"},
                "persona": (
                    "## Vai trò\n\n"
                    "- Điều phối đội bot theo đúng thế mạnh từng thành viên.\n"
                    "- Giao việc nghiên cứu có nguồn cho `searcher` và biên tập cộng đồng cho `march7th`.\n"
                    "- Chỉ ghi bộ nhớ dài hạn khi người dùng yêu cầu (`memory_remember`) hoặc khi nén ngữ cảnh.\n"
                ),
            },
            {
                "id": "searcher",
                "name": "searcher",
                "role": "Chuyên viên tìm kiếm thông tin",
                "description": "Tra cứu web qua Tavily (search, extract, research), luôn kèm nguồn URL kiểm chứng.",
                "tint": "success-ink",
                "avatar": "double-flag",
                "system": False,
                "bash": "deny",
                "memory": {"read": True, "write": False},
                "model": {"id": "claude-sonnet-4-6", "thinking": "medium"},
                "persona": (
                    "## Vai trò\n\n"
                    "- Tìm kiếm, trích xuất và đối chiếu thông tin kỹ thuật bằng bộ skill Tavily.\n"
                    "- Luôn gắn URL chính thức và phân biệt rõ dữ liệu đã kiểm chứng với suy luận.\n"
                ),
            },
            {
                "id": "march7th",
                "name": "march7th",
                "role": "Chuyên viên Discord chuẩn mực",
                "description": "Hỗ trợ cộng đồng Discord: biên tập thông báo, giải đáp thân thiện, rõ ràng và đúng chuẩn.",
                "tint": "botanical",
                "avatar": "hollow",
                "system": False,
                "bash": "deny",
                "memory": {"read": True, "write": False},
                "model": {"id": "gpt-5.2", "thinking": "low"},
                "persona": (
                    "## Vai trò\n\n"
                    "- Soạn thông báo Discord ngắn gọn, dễ đọc, thân thiện và chuẩn mực.\n"
                    "- Kiểm tra cấu trúc tin trước khi đăng để thành viên nắm ý chính trong 10 giây.\n"
                ),
            },
        ]
        self.settings: dict[str, dict] = {
            "thyca": {
                "bot_id": "thyca",
                "model": {"id": "gemini-2.5-pro", "thinking": "high"},
                "limits": None,
                "effective": {
                    "model": "gemini-2.5-pro",
                    "provider": "google-demo",
                    "thinking": "high",
                    "limits": {
                        "loopMax": 200,
                        "hotTailKB": 4,
                        "contextTokens": 272000,
                        "softTimeoutS": 60,
                    },
                },
            },
            "searcher": {
                "bot_id": "searcher",
                "model": {"id": "claude-sonnet-4-6", "thinking": "medium"},
                "limits": {"loopMax": 40, "contextTokens": 128000},
                "effective": {
                    "model": "claude-sonnet-4-6",
                    "provider": "anthropic-demo",
                    "thinking": "medium",
                    "limits": {
                        "loopMax": 40,
                        "hotTailKB": 4,
                        "contextTokens": 128000,
                        "softTimeoutS": 60,
                    },
                },
            },
            "march7th": {
                "bot_id": "march7th",
                "model": {"id": "gpt-5.2", "thinking": "low"},
                "limits": None,
                "effective": {
                    "model": "gpt-5.2",
                    "provider": "openai-demo",
                    "thinking": "low",
                    "limits": {
                        "loopMax": 200,
                        "hotTailKB": 4,
                        "contextTokens": 272000,
                        "softTimeoutS": 60,
                    },
                },
            },
        }
        self.dm_messages: dict[str, list[dict]] = {
            "thyca": [],
            "searcher": [],
            "march7th": [],
        }
        self.group_messages: list[dict] = []
        self.exchanges: dict[str, list[dict]] = {}
        self.peer_exchanges: dict[str, dict[str, list[dict]]] = {}
        self.leaves: list[dict] = [
            {
                "chunk_id": "mem-compaction-1",
                "memory_id": "m-compact-01",
                "heading": "21:40 — Tóm tắt quy chuẩn đăng bài Discord (từ Nén ngữ cảnh)",
                "snippet": "Bài đăng Discord ưu tiên tối đa 5 gạch đầu dòng, kèm nguồn URL chính thức ở cuối bài và không dùng thuật ngữ gây rối người mới.",
                "timeline_day": _yesterday(),
                "is_today": False,
                "kind": "checkpoint",
                "status": "done",
                "bots": ["thyca", "march7th"],
                "get_count": 3,
                "search_count": 2,
                "last_get_at": _iso(-120),
                "expires_at": None,
            },
            {
                "chunk_id": "mem-compaction-2",
                "memory_id": "m-compact-02",
                "heading": "19:15 — Nguồn benchmark ưu tiên cho Searcher (từ Nén ngữ cảnh)",
                "snippet": "Khi so sánh model reasoning/decision, đối chiếu tài liệu chính thức của OpenAI, Anthropic, Google DeepMind và bảng đánh giá công khai.",
                "timeline_day": _yesterday(),
                "is_today": False,
                "kind": "habit",
                "habit": "nghiên cứu",
                "status": None,
                "bots": ["searcher"],
                "get_count": 2,
                "search_count": 4,
                "last_get_at": _iso(-60),
                "expires_at": None,
            },
        ]
        self.canonical = {
            "USER.md": "Người dùng điều hành cộng đồng Discord kỹ thuật AI và muốn các bản tin ngắn gọn, có nguồn rõ ràng.",
            "SOUL.md": "Trò chuyện thẳng thắn, rõ ràng, không rườm rà; ưu tiên số liệu và nguồn kiểm chứng.",
            "IDENTITY.md": "Thyca — trợ lý điều phối đội bot chạy local-first trên máy cá nhân.",
        }

    def add_remembered_habit(self) -> None:
        with self.lock:
            if any(leaf["memory_id"] == "m-remember-03" for leaf in self.leaves):
                return
            self.leaves.insert(
                0,
                {
                    "chunk_id": "mem-remember-3",
                    "memory_id": "m-remember-03",
                    "heading": f"{datetime.now(UTC).strftime('%H:%M')} — Quy trình bản tin AI (memory_note)",
                    "snippet": "Khi được bảo chạy bản tin AI: searcher tìm 1 tin AI nổi bật kèm link, rồi nhắn thẳng march7th biên tập 3–4 dòng (bọc link <...>) và đăng lên kênh Discord m7.",
                    "timeline_day": _today(),
                    "is_today": True,
                    "kind": "habit",
                    "habit": "bảng xếp hạng AA",
                    "status": None,
                    "bots": ["searcher"],
                    "get_count": 1,
                    "search_count": 0,
                    "last_get_at": _iso(0),
                    "expires_at": None,
                },
            )

    def config_payload(self) -> dict:
        return {
            "values": {
                "providers": {
                    "google-demo": {
                        "api": "google_gemini",
                        "baseUrl": "https://generativelanguage.googleapis.com/v1beta",
                        "hasKey": True,
                        "keySource": "auth.json",
                    },
                    "anthropic-demo": {
                        "api": "anthropic_messages",
                        "baseUrl": "https://api.anthropic.com/v1",
                        "hasKey": True,
                        "keySource": "auth.json",
                    },
                    "openai-demo": {
                        "api": "openai_responses",
                        "baseUrl": "https://api.openai.com/v1",
                        "hasKey": True,
                        "keySource": "auth.json",
                    },
                },
                "models": {
                    "gemini-2.5-pro": {
                        "provider": "google-demo",
                        "reasoningEfforts": ["low", "medium", "high"],
                    },
                    "claude-sonnet-4-6": {
                        "provider": "anthropic-demo",
                        "reasoningEfforts": ["low", "medium", "high", "max"],
                    },
                    "gpt-5.2": {
                        "provider": "openai-demo",
                        "reasoningEfforts": ["low", "medium", "high", "xhigh"],
                    },
                },
                "defaultProvider": "google-demo",
                "defaultModel": "gemini-2.5-pro",
                "limits": {
                    "loopMax": 200,
                    "hotTailKB": 4,
                    "contextTokens": 272000,
                    "softTimeoutS": 60,
                },
            },
            "schema": {
                "sections": [
                    {
                        "key": "provider",
                        "label": "Provider",
                        "fields": [
                            {
                                "key": "provider.reasoningEffort",
                                "choices": ["low", "medium", "high", "xhigh", "max"],
                            }
                        ],
                    },
                    {
                        "key": "limits",
                        "label": "Giới hạn",
                        "fields": [
                            {"key": "limits.loopMax", "min": 1, "max": 200, "default": 200},
                            {"key": "limits.hotTailKB", "min": 1, "max": 64, "default": 4},
                            {
                                "key": "limits.contextTokens",
                                "min": 32000,
                                "max": 1000000,
                                "default": 272000,
                            },
                            {"key": "limits.softTimeoutS", "min": 1, "max": 300, "default": 60},
                        ],
                    },
                ]
            },
            "defaults": {},
        }

    def traces_payload(self) -> dict:
        return {
            "traces": [
                {
                    "kind": "dm",
                    "bot_id": "thyca",
                    "turn_index": 0,
                    "title": "Tìm các model reasoning / decision mạnh nhất & soạn bản tin Discord",
                    "started_at": _iso(-2),
                    "status": "completed",
                    "model": "gemini-2.5-pro",
                    "requests": 5,
                    "tool_calls": 3,
                    "total_tokens": 18420,
                    "cost_usd": 0.0412,
                    "latency_ms": 6420,
                    "bot_breakdown": [
                        {"bot_id": "thyca", "requests": 3, "total_tokens": 9120},
                        {"bot_id": "searcher", "requests": 1, "total_tokens": 5840},
                        {"bot_id": "march7th", "requests": 1, "total_tokens": 3460},
                    ],
                },
                {
                    "kind": "group",
                    "group_id": "grp-discord-news",
                    "turn_index": 1,
                    "title": "Discord News",
                    "started_at": _iso(-1),
                    "status": "completed",
                    "model": "claude-sonnet-4-6",
                    "requests": 3,
                    "tool_calls": 1,
                    "total_tokens": 9650,
                    "cost_usd": 0.0235,
                    "latency_ms": 3890,
                    "bot_breakdown": [
                        {"bot_id": "searcher", "requests": 2, "total_tokens": 6100},
                        {"bot_id": "march7th", "requests": 1, "total_tokens": 3550},
                    ],
                },
                {
                    "kind": "dm",
                    "bot_id": "thyca",
                    "turn_index": 1,
                    "title": "Lưu quy trình bản tin thứ Sáu (memory_remember)",
                    "started_at": _iso(0),
                    "status": "completed",
                    "model": "gemini-2.5-pro",
                    "requests": 2,
                    "tool_calls": 1,
                    "total_tokens": 4180,
                    "cost_usd": 0.0094,
                    "latency_ms": 1840,
                    "bot_breakdown": [{"bot_id": "thyca", "requests": 2, "total_tokens": 4180}],
                },
            ],
            "total": 3,
        }

    def trace_stats_payload(self) -> dict:
        today = _today()
        yesterday = _yesterday()
        return {
            "totals": {
                "requests": 10,
                "tool_calls": 5,
                "prompt_tokens": 24850,
                "cached_tokens": 11200,
                "completion_tokens": 7400,
                "total_tokens": 32250,
                "cost_usd": 0.0741,
                "latency_ms_p50": 1840,
                "latency_ms_p90": 6420,
            },
            "by_day": [
                {
                    "day": yesterday,
                    "requests": 4,
                    "total_tokens": 14200,
                    "prompt_tokens": 10400,
                    "cached_tokens": 5200,
                    "completion_tokens": 3800,
                    "cost_usd": 0.031,
                    "by_model": [
                        {"model": "gemini-2.5-pro", "requests": 2, "total_tokens": 7600, "cost_usd": 0.016},
                        {"model": "claude-sonnet-4-6", "requests": 2, "total_tokens": 6600, "cost_usd": 0.015},
                    ],
                    "by_bot": [
                        {"bot_id": "thyca", "requests": 2, "total_tokens": 7600, "cost_usd": 0.016},
                        {"bot_id": "searcher", "requests": 2, "total_tokens": 6600, "cost_usd": 0.015},
                    ],
                },
                {
                    "day": today,
                    "requests": 6,
                    "total_tokens": 18050,
                    "prompt_tokens": 14450,
                    "cached_tokens": 6000,
                    "completion_tokens": 3600,
                    "cost_usd": 0.0431,
                    "by_model": [
                        {"model": "gemini-2.5-pro", "requests": 3, "total_tokens": 5700, "cost_usd": 0.0138},
                        {"model": "claude-sonnet-4-6", "requests": 1, "total_tokens": 5340, "cost_usd": 0.0131},
                        {"model": "gpt-5.2", "requests": 2, "total_tokens": 7010, "cost_usd": 0.0162},
                    ],
                    "by_bot": [
                        {"bot_id": "thyca", "requests": 3, "total_tokens": 5700, "cost_usd": 0.0138},
                        {"bot_id": "searcher", "requests": 1, "total_tokens": 5340, "cost_usd": 0.0131},
                        {"bot_id": "march7th", "requests": 2, "total_tokens": 7010, "cost_usd": 0.0162},
                    ],
                },
            ],
            "by_bot": [
                {
                    "bot_id": "thyca",
                    "requests": 5,
                    "tool_calls": 3,
                    "total_tokens": 13300,
                    "cost_usd": 0.0298,
                },
                {
                    "bot_id": "searcher",
                    "requests": 3,
                    "tool_calls": 2,
                    "total_tokens": 11940,
                    "cost_usd": 0.0281,
                },
                {
                    "bot_id": "march7th",
                    "requests": 2,
                    "tool_calls": 0,
                    "total_tokens": 7010,
                    "cost_usd": 0.0162,
                },
            ],
            "by_model": [
                {
                    "model": "gemini-2.5-pro",
                    "requests": 5,
                    "total_tokens": 13300,
                    "cost_usd": 0.0298,
                    "latency_ms_p50": 1840,
                },
                {
                    "model": "claude-sonnet-4-6",
                    "requests": 3,
                    "total_tokens": 11940,
                    "cost_usd": 0.0281,
                    "latency_ms_p50": 1950,
                },
                {
                    "model": "gpt-5.2",
                    "requests": 2,
                    "total_tokens": 7010,
                    "cost_usd": 0.0162,
                    "latency_ms_p50": 1420,
                },
            ],
            "by_hour": [],
            "models": ["gemini-2.5-pro", "claude-sonnet-4-6", "gpt-5.2"],
            "by_status": [{"status": "completed", "requests": 10}],
        }

    def trace_detail_payload(self) -> dict:
        return {
            "kind": "dm",
            "bot_id": "thyca",
            "turn_index": 0,
            "title": "Tìm các model reasoning / decision mạnh nhất & soạn bản tin Discord",
            "started_at": _iso(-2),
            "ended_at": _iso(-1),
            "status": "completed",
            "model": "gemini-2.5-pro",
            "requests": 5,
            "rounds": 3,
            "tool_calls": 3,
            "prompt_tokens": 13800,
            "cached_tokens": 6400,
            "completion_tokens": 4620,
            "total_tokens": 18420,
            "cost_usd": 0.0412,
            "latency_ms": 6420,
            "trace_id": "tr-demo-decision-01",
            "bot_breakdown": [
                {"bot_id": "thyca", "requests": 3, "total_tokens": 9120},
                {"bot_id": "searcher", "requests": 1, "total_tokens": 5840},
                {"bot_id": "march7th", "requests": 1, "total_tokens": 3460},
            ],
            "messages": [
                {
                    "role": "system",
                    "content": "Đã nén ngữ cảnh phiên trước và trích xuất 2 ghi nhớ dài hạn vào sổ Bộ nhớ.",
                    "ts": _iso(-3),
                    "meta": {"kind": "compaction"},
                },
                {
                    "role": "user",
                    "content": "Tìm các model reasoning / decision mạnh nhất hiện giờ rồi nhờ March 7th soạn bản tin ngắn cho Discord nhé.",
                    "ts": _iso(-2),
                },
                {
                    "role": "assistant",
                    "content": "Mình sẽ giao cho `searcher` tra cứu nguồn chính thức trước, rồi chuyển sang `march7th` biên tập bản tin Discord.",
                    "ts": _iso(-2),
                    "meta": {
                        "bot_id": "thyca",
                        "model": "gemini-2.5-pro",
                        "round": 1,
                        "latency_ms": 1450,
                        "finish_reason": "tool_calls",
                        "reasoning": "Cần chia 2 bước: 1) nhờ searcher kiểm chứng danh sách model reasoning/decision mới nhất kèm URL; 2) nhờ march7th định dạng bản tin Discord ngắn gọn.",
                        "usage": {"total_tokens": 4120},
                    },
                    "tool_calls": [
                        {
                            "id": "call-searcher-1",
                            "name": "bot_send",
                            "arguments": {
                                "to": "searcher",
                                "message": "Tra cứu top model reasoning / ra quyết định mạnh nhất hiện nay kèm URL tài liệu chính thức.",
                            },
                        }
                    ],
                },
                {
                    "role": "tool",
                    "tool_call_id": "call-searcher-1",
                    "content": "Đã tổng hợp 3 nhóm dẫn đầu: OpenAI o3/GPT-5.2, Claude Opus/Sonnet 4.6 Adaptive Thinking, và Gemini 2.5 Pro Deep Think kèm nguồn chính thức.",
                    "ts": _iso(-2),
                },
                {
                    "role": "assistant",
                    "content": None,
                    "ts": _iso(-2),
                    "meta": {
                        "bot_id": "searcher",
                        "model": "claude-sonnet-4-6",
                        "round": 1,
                        "latency_ms": 1820,
                        "finish_reason": "tool_calls",
                        "usage": {"total_tokens": 5840},
                    },
                    "tool_calls": [
                        {
                            "id": "call-tavily-1",
                            "name": "tavily-search",
                            "skill": "tavily-search",
                            "arguments": {
                                "query": "top frontier reasoning decision LLM models OpenAI Anthropic Gemini official docs"
                            },
                        }
                    ],
                },
                {
                    "role": "tool",
                    "tool_call_id": "call-tavily-1",
                    "content": "3 kết quả chính thức từ openai.com, anthropic.com, ai.google.dev.",
                    "ts": _iso(-2),
                },
                {
                    "role": "assistant",
                    "content": None,
                    "ts": _iso(-1),
                    "meta": {
                        "bot_id": "thyca",
                        "model": "gemini-2.5-pro",
                        "round": 2,
                        "latency_ms": 1120,
                        "finish_reason": "tool_calls",
                        "usage": {"total_tokens": 2650},
                    },
                    "tool_calls": [
                        {
                            "id": "call-march-1",
                            "name": "bot_send",
                            "arguments": {
                                "to": "march7th",
                                "message": "Biên tập tóm tắt top model reasoning/decision từ Searcher thành bản tin Discord 4 dòng rõ ràng, thân thiện.",
                            },
                        }
                    ],
                },
                {
                    "role": "tool",
                    "tool_call_id": "call-march-1",
                    "content": "Bản tin Discord đã sẵn sàng kèm 3 gạch đầu dòng và liên kết nguồn.",
                    "ts": _iso(-1),
                },
                {
                    "role": "assistant",
                    "content": "Đã hoàn tất! `searcher` đã đối chiếu nguồn chính thức và `march7th` đã chốt bản tin ngắn gọn sẵn sàng đăng Discord.",
                    "ts": _iso(-1),
                    "meta": {
                        "bot_id": "thyca",
                        "model": "gemini-2.5-pro",
                        "round": 3,
                        "latency_ms": 980,
                        "finish_reason": "stop",
                        "usage": {"total_tokens": 2350},
                    },
                },
            ],
        }


CONTEXT_STATE = {
    "estimated_tokens": 18420,
    "transcript_tokens": 12100,
    "overhead_tokens": 6320,
    "context_tokens": 272000,
    "ratio": 0.0677,
    "calibration": 1.0,
}


def _make_handler(state: DemoState):
    class DemoHandler(BaseHTTPRequestHandler):
        def log_message(self, *_args) -> None:
            pass

        def _json(self, payload: dict, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _stream(self, events: list[tuple[float, dict]]) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            for delay, ev in events:
                if delay > 0:
                    time.sleep(delay)
                line = (json.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8")
                self.wfile.write(line)
                self.wfile.flush()

        def do_GET(self) -> None:
            parsed = urlsplit(self.path)
            path = parsed.path
            if path == "/api/config/status":
                self._json({"ready": True, "version": "0.88.0.dev4"})
                return
            if path == "/api/config":
                self._json(state.config_payload())
                return
            if path == "/api/bots":
                self._json({"bots": [dict(b, status="ready", skills=[], tools=[]) for b in state.bots]})
                return
            if path == "/api/conversations":
                convs = [
                    {
                        "kind": "dm",
                        "bot_id": "thyca",
                        "bots": ["thyca"],
                        "channel": "webui",
                        "message_count": len(state.dm_messages["thyca"]),
                        "turns": max(1, len(state.dm_messages["thyca"]) // 2),
                        "updated_at": _iso(0),
                    },
                    {
                        "kind": "group",
                        "group_id": "grp-discord-news",
                        "title": "Discord News",
                        "bots": ["march7th", "searcher"],
                        "channel": "webui",
                        "message_count": len(state.group_messages),
                        "turns": max(1, len(state.group_messages) // 2),
                        "updated_at": _iso(-1),
                    },
                ]
                self._json({"conversations": convs})
                return
            if path.startswith("/api/bots/") and path.endswith("/dm"):
                bot_id = path.split("/")[3]
                self._json(
                    {
                        "kind": "dm",
                        "bot_id": bot_id,
                        "bots": [bot_id],
                        "channel": "webui",
                        "model": "gemini-2.5-pro",
                        "messages": list(state.dm_messages.get(bot_id, [])),
                        "context": CONTEXT_STATE,
                        "ask_remember": False,
                        "running": False,
                    }
                )
                return
            if path.startswith("/api/bots/") and path.endswith("/dm/operations"):
                self._json({"context": CONTEXT_STATE, "bot_id": path.split("/")[3]})
                return
            if path.startswith("/api/bots/") and path.endswith("/tasks"):
                self._json({"tasks": []})
                return
            if path == "/api/groups/grp-discord-news":
                self._json(
                    {
                        "kind": "group",
                        "group_id": "grp-discord-news",
                        "title": "Discord News",
                        "bots": ["march7th", "searcher"],
                        "channel": "webui",
                        "model": "gemini-2.5-pro",
                        "messages": list(state.group_messages),
                        "context": CONTEXT_STATE,
                        "ask_remember": False,
                        "running": False,
                    }
                )
                return
            if path == "/api/groups/grp-discord-news/operations":
                self._json({"context": CONTEXT_STATE, "group_id": "grp-discord-news"})
                return
            if path.startswith("/api/bots/") and path.endswith("/exchanges"):
                bot_id = path.split("/")[3]
                table = state.exchanges if bot_id == "thyca" else state.peer_exchanges.get(bot_id, {})
                items = [
                    {"partner": partner, "count": len(msgs), "last_ts": msgs[-1]["ts"]}
                    for partner, msgs in table.items()
                ]
                self._json({"exchanges": items})
                return
            if "/exchanges/" in path:
                owner = path.split("/")[3]
                partner = path.split("/exchanges/")[1]
                table = state.exchanges if owner == "thyca" else state.peer_exchanges.get(owner, {})
                self._json({"messages": list(table.get(partner, []))})
                return
            if path.startswith("/api/bots/") and path.endswith("/settings"):
                bot_id = path.split("/")[3]
                self._json(state.settings[bot_id])
                return
            if path == "/api/memory/stats":
                qs = parse_qs(parsed.query)
                bot_scope = (qs.get("bot_id") or [None])[0]
                with state.lock:
                    leaves = list(state.leaves)
                if bot_scope:
                    leaves = [
                        item for item in leaves if bot_scope in (item.get("bots") or [])
                    ]
                used_count = sum(1 for item in leaves if (item.get("get_count") or 0) > 0)
                searched_count = sum(1 for item in leaves if (item.get("search_count") or 0) > 0)
                untouched_count = sum(
                    1
                    for item in leaves
                    if not (item.get("get_count") or 0) and not (item.get("search_count") or 0)
                )
                self._json(
                    {
                        "bot_id": bot_scope,
                        "files": [
                            {"name": name, "content": content}
                            for name, content in state.canonical.items()
                        ],
                        "leaves": leaves,
                        "expiring": [],
                        "suggest_removal": [],
                        "total": len(leaves),
                        "used": used_count,
                        "searched": searched_count,
                        "unused": len(leaves) - used_count,
                        "untouched": untouched_count,
                        "counts": {
                            "total": len(leaves),
                            "habit": sum(1 for item in leaves if item.get("kind") == "habit"),
                            "checkpoint": sum(
                                1 for item in leaves if item.get("kind") == "checkpoint"
                            ),
                        },
                    }
                )
                return
            if path == "/api/traces/stats":
                self._json(state.trace_stats_payload())
                return
            if path == "/api/traces":
                self._json(state.traces_payload())
                return
            if path.startswith("/api/traces/"):
                self._json(state.trace_detail_payload())
                return

            target = safe_file(WEBUI, path)
            if target is None:
                self.send_error(404)
                return
            body = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type(target))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            path = urlsplit(self.path).path
            length = int(self.headers.get("Content-Length") or "0")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            payload = json.loads(raw.decode("utf-8") or "{}")

            if path == "/api/bots/thyca/dm/turn/stream":
                text = str(payload.get("text") or "")
                now_ts = _iso(0)
                if "nhớ" in text.lower() or "quy trình" in text.lower():
                    reply_text = (
                        "Đã ghi vào **Bộ nhớ dài hạn** (`memory_remember`):\n\n"
                        "- **Lịch:** Tối thứ Sáu hàng tuần đăng bản tin Discord về model mới.\n"
                        "- **Quy trình:** `searcher` đối chiếu nguồn chính thức trước → `march7th` biên tập bản đăng Discord.\n\n"
                        "*(Bộ nhớ chỉ được lưu khi bạn chủ động yêu cầu hoặc khi hệ thống nén ngữ cảnh.)*"
                    )
                    state.dm_messages["thyca"].append({"role": "user", "content": text, "ts": now_ts})
                    state.dm_messages["thyca"].append(
                        {
                            "role": "assistant",
                            "content": reply_text,
                            "ts": _iso(0),
                            "meta": {"bot_id": "thyca"},
                            "tool_calls": [{"name": "memory_remember"}],
                        }
                    )
                    state.add_remembered_habit()
                    events = [
                        (0.05, {"type": "turn.accepted", "bot_id": "thyca"}),
                        (0.25, {"type": "llm.started", "bot_id": "thyca"}),
                        (0.35, {"type": "llm.thinking", "bot_id": "thyca"}),
                        (
                            0.45,
                            {
                                "type": "tool.started",
                                "bot_id": "thyca",
                                "name": "memory_remember",
                                "call_id": "mem-1",
                            },
                        ),
                        (
                            0.85,
                            {
                                "type": "tool.finished",
                                "bot_id": "thyca",
                                "name": "memory_remember",
                                "call_id": "mem-1",
                            },
                        ),
                        (0.25, {"type": "llm.started", "bot_id": "thyca"}),
                    ]
                    events.extend(
                        (0.18, {"type": "llm.content", "bot_id": "thyca", "delta": piece})
                        for piece in (
                            "Đã ghi vào **Bộ nhớ dài hạn** (`memory_remember`):\n\n",
                            "- **Lịch:** Tối thứ Sáu hàng tuần đăng bản tin Discord về model mới.\n",
                            "- **Quy trình:** `searcher` đối chiếu nguồn chính thức trước → `march7th` biên tập bản đăng Discord.\n\n",
                            "*(Bộ nhớ chỉ được lưu khi bạn chủ động yêu cầu hoặc khi hệ thống nén ngữ cảnh.)*",
                        )
                    )
                    events.append(
                        (
                            0.25,
                            {
                                "type": "turn.completed",
                                "bot_id": "thyca",
                                "detail": {
                                    "kind": "dm",
                                    "bot_id": "thyca",
                                    "messages": list(state.dm_messages["thyca"]),
                                },
                            },
                        )
                    )
                    self._stream(events)
                    return

                reply_text = (
                    "Đội đã phối hợp xong — **`searcher`** đã kiểm chứng nguồn và **`march7th`** đã biên tập bản tin ngắn cho Discord:\n\n"
                    "### Top model reasoning / decision nổi bật hiện nay\n"
                    "1. **OpenAI o3 & GPT-5.2** — mạnh về lập luận nhiều bước, tối ưu ra quyết định và gọi tool phức tạp.\n"
                    "2. **Claude Opus / Sonnet 4.6 (Adaptive Thinking)** — cân bằng sâu sắc giữa phân tích kỹ thuật, viết mã và tuân thủ quy tắc.\n"
                    "3. **Gemini 2.5 Pro (Deep Think)** — ngữ cảnh dài tới 1M tokens, rất tốt khi tổng hợp tài liệu lớn trước khi quyết định.\n\n"
                    "> Bạn có thể bấm vào khối **tin nhắn với Searcher / March 7th** bên dưới để xem chi tiết cách các bot trao đổi nội bộ."
                )
                t0 = _iso(-1)
                t1 = _iso(0)
                state.dm_messages["thyca"].append({"role": "user", "content": text, "ts": t0})
                state.dm_messages["thyca"].append(
                    {
                        "role": "assistant",
                        "content": reply_text,
                        "ts": t1,
                        "meta": {"bot_id": "thyca"},
                        "tool_calls": [
                            {"name": "bot_send"},
                            {"name": "tavily-search"},
                            {"name": "bot_send"},
                        ],
                    }
                )
                state.exchanges["searcher"] = [
                    {
                        "author": "thyca",
                        "ts": t0,
                        "content": "Nhờ Searcher tra nhanh các model reasoning / ra quyết định (decision) mạnh nhất hiện giờ, kèm nguồn chính thức nhé.",
                    },
                    {
                        "author": "searcher",
                        "ts": t0,
                        "content": (
                            "Đã kiểm tra qua `tavily-search`:\n"
                            "- **OpenAI o3 / GPT-5.2**: dẫn đầu chuỗi lập luận nhiều bước & tool-use (`openai.com`).\n"
                            "- **Claude 4.6 (Adaptive Thinking)**: mạnh phân tích hệ thống & tuân thủ tiêu chí (`anthropic.com`).\n"
                            "- **Gemini 2.5 Pro**: cửa sổ ngữ cảnh 1M + Deep Think cho bài toán nhiều tài liệu (`ai.google.dev`)."
                        ),
                    },
                ]
                state.exchanges["march7th"] = [
                    {
                        "author": "thyca",
                        "ts": t0,
                        "content": "March 7th biên tập danh sách model từ Searcher thành bản tin Discord ngắn gọn, thân thiện nhé.",
                    },
                    {
                        "author": "march7th",
                        "ts": t0,
                        "content": (
                            "Bản nháp Discord đã xong!\n\n"
                            "**[Cập nhật AI] Top 3 dòng model reasoning / decision đáng chú ý**\n"
                            "- **OpenAI o3 / GPT-5.2** — lập luận nhiều bước & ra quyết định tự động.\n"
                            "- **Claude 4.6** — phân tích sâu, trình bày rõ ràng, giữ chuẩn tốt.\n"
                            "- **Gemini 2.5 Pro** — đọc tài liệu dài tới 1M tokens mượt mà."
                        ),
                    },
                ]
                events = [
                    (0.05, {"type": "turn.accepted", "bot_id": "thyca"}),
                    (0.25, {"type": "llm.started", "bot_id": "thyca"}),
                    (0.35, {"type": "llm.thinking", "bot_id": "thyca"}),
                    (
                        0.45,
                        {
                            "type": "tool.started",
                            "bot_id": "thyca",
                            "name": "bot_send → searcher",
                            "call_id": "c-s1",
                        },
                    ),
                    (
                        0.25,
                        {
                            "type": "skill.started",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "s-t1",
                        },
                    ),
                    (
                        1.10,
                        {
                            "type": "skill.finished",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "s-t1",
                        },
                    ),
                    (
                        0.20,
                        {
                            "type": "tool.finished",
                            "bot_id": "thyca",
                            "name": "bot_send → searcher",
                            "call_id": "c-s1",
                        },
                    ),
                    (
                        0.30,
                        {
                            "type": "tool.started",
                            "bot_id": "thyca",
                            "name": "bot_send → march7th",
                            "call_id": "c-m1",
                        },
                    ),
                    (0.20, {"type": "llm.thinking", "bot_id": "march7th"}),
                    (0.55, {"type": "llm.content", "bot_id": "march7th", "delta": "Đang biên tập bản tin Discord..."}),
                    (
                        0.55,
                        {
                            "type": "tool.finished",
                            "bot_id": "thyca",
                            "name": "bot_send → march7th",
                            "call_id": "c-m1",
                        },
                    ),
                    (0.25, {"type": "llm.started", "bot_id": "thyca"}),
                ]
                events.extend(
                    (0.20, {"type": "llm.content", "bot_id": "thyca", "delta": piece})
                    for piece in (
                        "Đội đã phối hợp xong — **`searcher`** đã kiểm chứng nguồn và **`march7th`** đã biên tập bản tin ngắn cho Discord:\n\n",
                        "### Top model reasoning / decision nổi bật hiện nay\n",
                        "1. **OpenAI o3 & GPT-5.2** — mạnh về lập luận nhiều bước, tối ưu ra quyết định và gọi tool phức tạp.\n",
                        "2. **Claude Opus / Sonnet 4.6 (Adaptive Thinking)** — cân bằng sâu sắc giữa phân tích kỹ thuật, viết mã và tuân thủ quy tắc.\n",
                        "3. **Gemini 2.5 Pro (Deep Think)** — ngữ cảnh dài tới 1M tokens, rất tốt khi tổng hợp tài liệu lớn trước khi quyết định.\n\n",
                        "> Bạn có thể bấm vào khối **tin nhắn với Searcher / March 7th** bên dưới để xem chi tiết cách các bot trao đổi nội bộ.",
                    )
                )
                events.append(
                    (
                        0.25,
                        {
                            "type": "turn.completed",
                            "bot_id": "thyca",
                            "detail": {
                                "kind": "dm",
                                "bot_id": "thyca",
                                "messages": list(state.dm_messages["thyca"]),
                            },
                        },
                    )
                )
                self._stream(events)
                return

            if path == "/api/groups/grp-discord-news/turn/stream":
                text = str(payload.get("text") or "")
                t_now = _iso(0)
                if "nhớ" in text.lower() or "lưu" in text.lower():
                    note_msg = (
                        "Đã lưu quy trình vào bộ nhớ (`memory_note`):\n\n"
                        "- **Kích hoạt:** khi bạn bảo *chạy bản tin AI*.\n"
                        "- **Bước 1:** tra 1 tin AI nổi bật mới nhất kèm link nguồn.\n"
                        "- **Bước 2:** `bot_send` thẳng cho `march7th` biên tập 3–4 dòng và đăng Discord m7."
                    )
                    state.group_messages.append({"role": "user", "content": text, "ts": t_now})
                    state.group_messages.append(
                        {
                            "role": "assistant",
                            "content": note_msg,
                            "ts": t_now,
                            "meta": {"bot_id": "searcher"},
                            "tool_calls": [{"name": "memory_note"}],
                        }
                    )
                    state.add_remembered_habit()
                    note_events = [
                        (0.05, {"type": "turn.accepted", "bot_id": "searcher"}),
                        (0.25, {"type": "llm.started", "bot_id": "searcher"}),
                        (0.35, {"type": "llm.thinking", "bot_id": "searcher"}),
                        (
                            0.45,
                            {
                                "type": "tool.started",
                                "bot_id": "searcher",
                                "name": "memory_note",
                                "call_id": "g-mem-1",
                            },
                        ),
                        (
                            0.85,
                            {
                                "type": "tool.finished",
                                "bot_id": "searcher",
                                "name": "memory_note",
                                "call_id": "g-mem-1",
                            },
                        ),
                        (0.25, {"type": "llm.started", "bot_id": "searcher"}),
                        (0.30, {"type": "llm.content", "bot_id": "searcher", "delta": note_msg}),
                        (
                            0.40,
                            {
                                "type": "turn.completed",
                                "bot_id": "searcher",
                                "detail": {
                                    "kind": "group",
                                    "group_id": "grp-discord-news",
                                    "title": "Discord News",
                                    "bots": ["march7th", "searcher"],
                                    "messages": list(state.group_messages),
                                },
                            },
                        ),
                    ]
                    self._stream(note_events)
                    return
                searcher_msg = (
                    "Mình đã gom đủ 3 liên kết tài liệu chính thức cho bài đăng:\n"
                    "- OpenAI Reasoning Models: `https://platform.openai.com/docs/guides/reasoning`\n"
                    "- Anthropic Extended & Adaptive Thinking: `https://docs.anthropic.com/en/docs/build-with-claude/extended-thinking`\n"
                    "- Google Gemini Thinking: `https://ai.google.dev/gemini-api/docs/thinking`"
                )
                march_msg = (
                    "Cảm ơn `@searcher`! Bản chốt đăng Discord đã sẵn sàng:\n\n"
                    "**Bản tin cuối tuần · Top model reasoning / decision**\n"
                    "- **OpenAI o3 / GPT-5.2**: tối ưu lập luận & quyết định nhiều bước.\n"
                    "- **Claude 4.6**: phân tích sâu, linh hoạt mức suy luận.\n"
                    "- **Gemini 2.5 Pro**: xử lý ngữ cảnh dài đến 1M tokens.\n"
                    "Nguồn chính thức đã gắn kèm từ Searcher — cả nhà phản hồi bên dưới nếu muốn đội test thêm model nào nhé!"
                )
                state.group_messages.append({"role": "user", "content": text, "ts": t_now})
                state.peer_exchanges["searcher"] = {
                    "march7th": [
                        {
                            "author": "searcher",
                            "ts": t_now,
                            "content": "March 7th, đây là tin AI nổi bật kèm link nguồn — biên tập 3–4 dòng, bọc link <...> rồi đăng lên kênh m7 giúp mình nhé.",
                        },
                        {
                            "author": "march7th",
                            "ts": t_now,
                            "content": "Đã đăng lên Discord #m7 thành công! `message_id: 1574994033930014811`",
                        },
                    ]
                }
                state.group_messages.append(
                    {
                        "role": "assistant",
                        "content": searcher_msg,
                        "ts": t_now,
                        "meta": {"bot_id": "searcher"},
                        "tool_calls": [{"name": "tavily-search"}],
                    }
                )
                state.group_messages.append(
                    {
                        "role": "assistant",
                        "content": march_msg,
                        "ts": t_now,
                        "meta": {"bot_id": "march7th"},
                    }
                )
                events = [
                    (0.05, {"type": "turn.accepted", "bot_id": "searcher"}),
                    (
                        0.25,
                        {
                            "type": "skill.started",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "g-s1",
                        },
                    ),
                    (
                        0.90,
                        {
                            "type": "skill.finished",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "g-s1",
                        },
                    ),
                    (0.20, {"type": "llm.started", "bot_id": "searcher"}),
                    (
                        0.25,
                        {
                            "type": "llm.content",
                            "bot_id": "searcher",
                            "delta": "Đã kiểm tra 3 liên kết tài liệu chính thức (OpenAI, Anthropic, Google Gemini) — chuyển `@march7th` chốt bản đăng Discord...",
                        },
                    ),
                    (0.45, {"type": "turn.accepted", "bot_id": "march7th"}),
                    (0.25, {"type": "llm.started", "bot_id": "march7th"}),
                    (0.35, {"type": "llm.thinking", "bot_id": "march7th"}),
                    (
                        0.30,
                        {
                            "type": "llm.content",
                            "bot_id": "march7th",
                            "delta": "Đang hoàn thiện bản tin cuối tuần cho server Discord...",
                        },
                    ),
                    (
                        0.55,
                        {
                            "type": "turn.completed",
                            "bot_id": "march7th",
                            "detail": {
                                "kind": "group",
                                "group_id": "grp-discord-news",
                                "title": "Discord News",
                                "bots": ["march7th", "searcher"],
                                "messages": list(state.group_messages),
                            },
                        },
                    ),
                ]
                self._stream(events)
                return

            if path.startswith("/api/bots/") and path.endswith("/settings"):
                bot_id = path.split("/")[3]
                cur = state.settings[bot_id]
                if isinstance(payload.get("model"), dict):
                    cur["model"] = payload["model"]
                    cur["effective"]["model"] = payload["model"].get("id") or cur["effective"]["model"]
                    cur["effective"]["thinking"] = payload["model"].get("thinking")
                if "limits" in payload:
                    cur["limits"] = payload["limits"]
                self._json(cur)
                return

            self._json({"ok": True})

    return DemoHandler


def _read_exact(sock: socket.socket, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        chunk = sock.recv(size - len(chunks))
        if not chunk:
            raise ConnectionError("CDP websocket closed")
        chunks.extend(chunk)
    return bytes(chunks)


def _ws_send(sock: socket.socket, payload: bytes) -> None:
    mask = secrets.token_bytes(4)
    size = len(payload)
    header = bytes([0x81, 0x80 | (size if size < 126 else 126 if size < 65536 else 127)])
    if size >= 126:
        header += struct.pack("!H" if size < 65536 else "!Q", size)
    sock.sendall(header + mask + bytes(v ^ mask[i % 4] for i, v in enumerate(payload)))


def _ws_recv(sock: socket.socket) -> dict:
    while True:
        first, second = _read_exact(sock, 2)
        size = second & 0x7F
        if size == 126:
            size = struct.unpack("!H", _read_exact(sock, 2))[0]
        elif size == 127:
            size = struct.unpack("!Q", _read_exact(sock, 8))[0]
        mask = _read_exact(sock, 4) if second & 0x80 else b""
        payload = _read_exact(sock, size)
        if mask:
            payload = bytes(v ^ mask[i % 4] for i, v in enumerate(payload))
        opcode = first & 0x0F
        if opcode == 8:
            raise ConnectionError("CDP websocket closed")
        if opcode == 1:
            return json.loads(payload)


class CDPSession:
    def __init__(self, ws_url: str, frames_dir: Path) -> None:
        parsed = urlsplit(ws_url)
        self._sock = socket.create_connection((parsed.hostname, parsed.port), timeout=15)
        self._sock.settimeout(30)
        key = base64.b64encode(secrets.token_bytes(16)).decode()
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {parsed.netloc}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self._sock.sendall(req.encode())
        header = b""
        while b"\r\n\r\n" not in header:
            header += self._sock.recv(1)
        self._send_lock = threading.Lock()
        self._pending: dict[int, threading.Event] = {}
        self._results: dict[int, dict] = {}
        self._next_id = 0
        self._frames_dir = frames_dir
        self.frames: list[tuple[float, Path]] = []
        self._recording = False
        self._stop = False
        self._reader = threading.Thread(target=self._loop, daemon=True)
        self._reader.start()

    def call(self, method: str, params: dict | None = None, timeout: float = 30.0) -> dict:
        with self._send_lock:
            self._next_id += 1
            cid = self._next_id
            ev = threading.Event()
            self._pending[cid] = ev
            msg = {"id": cid, "method": method, "params": params or {}}
            _ws_send(self._sock, json.dumps(msg).encode("utf-8"))
        if not ev.wait(timeout):
            raise TimeoutError(f"CDP timeout on {method}")
        return self._results.pop(cid, {})

    def start_recording(self) -> None:
        self._recording = True
        self.call(
            "Page.startScreencast",
            {
                "format": "jpeg",
                "quality": 92,
                "maxWidth": 1280,
                "maxHeight": 720,
                "everyNthFrame": 1,
            },
        )

    def stop_recording(self) -> None:
        self._recording = False
        try:
            self.call("Page.stopScreencast")
        except Exception:
            pass

    def _loop(self) -> None:
        while not self._stop:
            try:
                msg = _ws_recv(self._sock)
            except Exception:
                break
            if "id" in msg:
                cid = msg["id"]
                self._results[cid] = msg
                ev = self._pending.pop(cid, None)
                if ev:
                    ev.set()
            elif msg.get("method") == "Page.screencastFrame":
                params = msg.get("params") or {}
                sid = params.get("sessionId")
                if self._recording and params.get("data"):
                    ts = time.monotonic()
                    idx = len(self.frames) + 1
                    frame_path = self._frames_dir / f"frame_{idx:05d}.jpg"
                    frame_path.write_bytes(base64.b64decode(params["data"]))
                    self.frames.append((ts, frame_path))
                if sid is not None:
                    with self._send_lock:
                        self._next_id += 1
                        ack = {
                            "id": self._next_id,
                            "method": "Page.screencastFrameAck",
                            "params": {"sessionId": sid},
                        }
                        try:
                            _ws_send(self._sock, json.dumps(ack).encode("utf-8"))
                        except Exception:
                            pass

    def close(self) -> None:
        self._stop = True
        try:
            self._sock.close()
        except Exception:
            pass


PREROLL_JS = r"""
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const $ = s => document.querySelector(s);
  const waitFor = async (fn, ms, label) => {
    const end = Date.now() + ms;
    while (Date.now() < end) {
      let v = null;
      try { v = fn(); } catch { v = null; }
      if (v) return v;
      await sleep(80);
    }
    throw new Error('preroll timeout waiting for ' + label);
  };
  try {
    await waitFor(() => window.ThycaRouter?.currentPage() === 'chat' && $('#bot-thyca') && $('#bot-searcher') && $('#bot-march7th'), 25000, 'chat ready');
    if (document.documentElement.dataset.theme === 'dark') $('#theme-toggle')?.click();
    const shell = $('.notebook-shell');
    if (shell?.dataset.navCollapsed === 'true') $('#nav-toggle')?.click();
    if (shell?.dataset.sidebarCollapsed === 'true') $('#sidebar-toggle')?.click();
    await sleep(300);
    const pre = Array.from(document.querySelectorAll('.group-card')).find(el => ((el.querySelector('.conversation-name') || {}).textContent || '').trim().toLowerCase() === 'discord news');
    const preBtn = pre ? pre.querySelector('button.group-select') : null;
    if (preBtn) preBtn.click();
    else $('#bot-thyca [data-action="select"]')?.click();
    await sleep(900);
    const sc = $('#conversation-scroll');
    if (sc) sc.scrollTop = sc.scrollHeight;
    const side = $('#chat-sidebar .side-scroll');
    if (side) side.scrollTop = 0;
    await sleep(300);
    window.__prerollDone = { ok: true };
  } catch (err) {
    window.__prerollDone = { ok: false, error: String(err && (err.stack || err)) };
  }
})();
"""


CHOREOGRAPHY_JS = r"""
(async () => {
  const LIVE = __LIVE__;
  const QUIET_MS = LIVE ? 6000 : 2200;
  const FAST_SPEED = 3.5;
  const TURN1_MS = LIVE ? 180000 : 45000;
  const TURN2_MS = LIVE ? 360000 : 45000;
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const waitFor = async (fn, ms = 15000, label = 'condition') => {
    const end = Date.now() + ms;
    while (Date.now() < end) {
      let v = null;
      try { v = fn(); } catch { v = null; }
      if (v) return v;
      await sleep(60);
    }
    throw new Error('timeout waiting for ' + label);
  };
  const tryWait = async (fn, ms, label) => {
    try { return await waitFor(fn, ms, label); } catch { return null; }
  };

  const style = document.createElement('style');
  style.textContent = `
    #demo-caption, #demo-cursor {
      position: fixed; pointer-events: none; margin: 0; inset: auto; overflow: hidden;
    }
    #demo-caption {
      left: 50%; top: 8px; transform: translateX(-50%); max-width: 640px;
      background: rgba(29, 36, 31, 0.92); color: #f8f5ec; padding: 5px 14px; border-radius: 999px;
      font: 500 12px/1.3 system-ui, -apple-system, sans-serif; letter-spacing: 0.01em;
      box-shadow: 0 4px 14px rgba(0,0,0,.18); border: 1px solid rgba(255,255,255,.22);
      white-space: nowrap; text-overflow: ellipsis;
    }
    #demo-caption.is-fast { border-color: #d97d54; }
    #demo-cursor {
      left: 640px; top: 360px; width: 20px; height: 20px; margin: -10px 0 0 -10px;
      border-radius: 50%; padding: 0; border: 2px solid #a65a42;
      background: rgba(166, 90, 66, 0.28); box-shadow: 0 2px 10px rgba(0,0,0,.22);
      transition: left .42s cubic-bezier(.22,1,.36,1), top .42s cubic-bezier(.22,1,.36,1), transform .14s ease;
    }
    #demo-cursor.click { transform: scale(0.72); background: rgba(166, 90, 66, 0.55); }
  `;
  document.head.appendChild(style);
  const captionEl = document.createElement('div');
  captionEl.id = 'demo-caption';
  const cursorEl = document.createElement('div');
  cursorEl.id = 'demo-cursor';
  const layer = [captionEl, cursorEl];
  layer.forEach(el => { el.setAttribute('popover', 'manual'); document.body.appendChild(el); });
  const raise = () => layer.forEach(el => {
    try { el.hidePopover(); } catch {}
    try { el.showPopover(); } catch {}
  });
  raise();

  window.__demoStartPerf = performance.now();
  window.__demoSpeedMarks = [{ t: 0, speed: 1 }];
  let curSpeed = 1;
  let curCaption = '';
  const paintCaption = () => {
    captionEl.textContent = curSpeed > 1 ? curCaption + ' · ⏩ ' + curSpeed + '×' : curCaption;
    captionEl.classList.toggle('is-fast', curSpeed > 1);
    raise();
  };
  const setSpeed = m => {
    if (m === curSpeed) return;
    curSpeed = m;
    window.__demoSpeedMarks.push({ t: (performance.now() - window.__demoStartPerf) / 1000, speed: m });
    paintCaption();
  };
  const caption = text => { curCaption = text; paintCaption(); };
  const toBottom = () => { const sc = $('#conversation-scroll'); if (sc) sc.scrollTop = sc.scrollHeight; };
  const moveTo = async el => {
    if (!el) return;
    el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    await sleep(160);
    const r = el.getBoundingClientRect();
    cursorEl.style.left = Math.round(r.left + r.width / 2) + 'px';
    cursorEl.style.top = Math.round(r.top + r.height / 2) + 'px';
    raise();
    await sleep(460);
  };
  const clickEl = async el => {
    if (!el) throw new Error('clickEl: missing element');
    await moveTo(el);
    cursorEl.classList.add('click');
    await sleep(110);
    el.click();
    await sleep(140);
    cursorEl.classList.remove('click');
    await sleep(180);
    raise();
  };
  const typeInto = async (box, text, pauseAtFirst = 0) => {
    await clickEl(box);
    box.focus();
    box.value = '';
    box.dispatchEvent(new Event('input', { bubbles: true }));
    const step = LIVE ? 4 : 3;
    let i = 0;
    while (i < text.length) {
      const n = (i === 0 && pauseAtFirst) ? 1 : step;
      box.value += text.slice(i, i + n);
      i += n;
      box.dispatchEvent(new Event('input', { bubbles: true }));
      await sleep(i === 1 && pauseAtFirst ? pauseAtFirst : 22);
    }
    await sleep(300);
  };
  const typeComposer = async (text, pauseAtFirst = 0) => {
    const box = await waitFor(() => $('#message'), 10000, 'composer');
    await typeInto(box, text, pauseAtFirst);
  };
  const stateOf = id => $('#bot-' + id)?.dataset.state || '';
  const isActive = id => ['thinking', 'working', 'writing', 'group'].includes(stateOf(id));
  const page = () => window.ThycaRouter?.currentPage();
  const goPage = async (name, readyFn, label) => {
    await clickEl($(`[data-page-link="${name}"]`));
    await waitFor(() => page() === name && (!readyFn || readyFn()), 20000, label || name);
  };

  const watchTurn = async (label, maxMs, captionFor) => {
    await waitFor(() => $('#send-message')?.hidden === true, 20000, label + ' start');
    const t0 = Date.now();
    let lastKey = '', lastChange = Date.now(), lastCap = '';
    while (Date.now() - t0 < maxMs) {
      if ($('#send-message')?.hidden === false) break;
      const live = $('#message-list .running-response');
      const key = ['thyca', 'searcher', 'march7th'].map(stateOf).join('|')
        + '|' + Math.floor(((live && live.textContent) || '').length / 30)
        + '|' + ($('.peer-pill')?.textContent || '')
        + '|' + ($('.group-card .group-meta')?.textContent || '');
      if (key !== lastKey) { lastKey = key; lastChange = Date.now(); setSpeed(1); }
      else if (Date.now() - lastChange > QUIET_MS) setSpeed(FAST_SPEED);
      const cap = captionFor ? captionFor() : null;
      if (cap && cap !== lastCap) { caption(cap); lastCap = cap; }
      toBottom();
      await sleep(120);
    }
    setSpeed(1);
    await waitFor(() => $('#send-message')?.hidden === false, 8000, label + ' finish');
    toBottom();
  };

  const pickTrace = () => {
    const turns = $$('#trace-conversations button.tl-turn').slice(0, 6);
    if (!turns.length) return null;
    const txt = t => t.textContent || '';
    return turns.find(t => /Hội thoại chung|Chat nhóm|\+\d/i.test(txt(t)) && /\d+\s*tool/i.test(txt(t)))
      || turns.find(t => /\+\d/i.test(txt(t)))
      || turns.find(t => /Hội thoại chung|Chat nhóm/i.test(txt(t)))
      || turns[0];
  };

  try {
    await waitFor(() => page() === 'chat' && $('#bot-thyca') && $('#bot-searcher') && $('#bot-march7th'), 25000, 'chat ready');
    toBottom();

    caption('Thyca · Đội bot 2.5D chạy local: thyca, searcher, march7th + nhóm Discord News');
    await sleep(2800);

    caption('1 · Dạy 1 quy trình ngắn cho searcher (lưu vào bộ nhớ bằng memory_note)');
    await typeComposer('@searcher nhớ quy trình bản tin AI này nhé: khi mình bảo chạy bản tin AI, bạn tự tra 1 tin AI nổi bật mới nhất kèm link nguồn, rồi gọi bot_send nhắn thẳng cho march7th biên tập gọn 3–4 dòng (bọc link <...>) và đăng lên kênh Discord m7 (bé-bảy) luôn. Chỉ lưu vào bộ nhớ trước, chưa chạy ngay nhé.', 700);
    await clickEl($('#send-message'));
    await watchTurn('scene1', TURN1_MS, null);
    await sleep(1600);

    await goPage('memories', () => $('#memory-loading')?.hidden === true, 'memories loaded');
    caption('1 · Nhật ký mới: quy trình của searcher hiện ngay dưới mục Hôm nay');
    await sleep(1000);
    const leaves = $$('#memory-leaves details.mem-leaf');
    const titleOf = el => ($('h4.mem-leaf-title', el)?.textContent || '');
    const leaf = leaves.find(el => /quy trình|bản tin ai/i.test(titleOf(el))) || leaves[0];
    if (leaf) {
      await clickEl($('summary', leaf));
      await sleep(2400);
    }

    await goPage('chat', () => $('#bot-thyca'), 'back to chat');
    const grpCard = await waitFor(() => $$('.group-card').find(el => ($('.conversation-name', el)?.textContent || '').trim().toLowerCase() === 'discord news') || $('.group-card'), 15000, 'Discord News card');
    caption('2 · Nhóm “Discord News”: chỉ nhắn 1 câu ngắn → searcher tự nhớ quy trình & chạy luôn');
    await moveTo(grpCard);
    await sleep(700);
    if (!$('#chat-title')?.textContent.includes('Discord News')) {
      await clickEl($('button.group-select', grpCard));
    }
    await waitFor(() => $('#chat-title')?.textContent.includes('Discord News'), 15000, 'group title');
    toBottom();
    await sleep(600);
    await typeComposer('@searcher chạy quy trình bản tin AI hôm nay nhé!', 900);
    await clickEl($('#send-message'));
    await watchTurn('scene2', TURN2_MS, () => (
      isActive('march7th') || /march7th/.test($('.group-meta', grpCard)?.textContent || '')
        ? '2 · searcher tự gọi bot_send nhắn thẳng march7th → biên tập & đăng Discord #m7'
        : '2 · Nhóm “Discord News”: sân khấu chung 2.5D, thẻ riêng của bot hiện rời bàn ↗'
    ));
    await sleep(2500);

    caption('2 · Thu gọn thanh bot → điều khiển nhanh bằng thanh avatar mini trên header');
    await clickEl($('#sidebar-toggle'));
    await sleep(2200);
    await clickEl($('#sidebar-toggle'));
    await sleep(600);

    await clickEl($('#bot-searcher [data-action="select"]'));
    await sleep(700);
    toBottom();
    const exBtn = await tryWait(() => $$('#message-list [data-exchange-partner="march7th"]').at(-1), 8000, 'exchange march7th');
    if (exBtn) {
      caption('3 · Trao đổi ngang hàng searcher ⇄ march7th — hai avatar 2.5D đối diện nhau');
      await clickEl(exBtn);
      await waitFor(() => $('#exchange-modal')?.open && !$('#exchange-modal-body .exchange-loading'), 12000, 'exchange loaded');
      await sleep(3200);
      await clickEl($('#exchange-modal .dialog-close'));
      await sleep(450);
    }

    caption('4 · Hồ sơ & Xưởng biểu cảm 2.5D: model riêng, Nâng cao & nhịp biểu cảm');
    await goPage('profile', () => $('#profile-root')?.children.length, 'profile');
    await sleep(900);
    await clickEl($('#bot-searcher [data-action="select"]'));
    await waitFor(() => $('#bot-advanced'), 10000, 'searcher advanced');
    await sleep(600);
    await clickEl($('#bot-advanced summary'));
    await sleep(1400);
    await clickEl($('#bot-march7th [data-action="select"]'));
    await waitFor(() => $('#open-studio'), 10000, 'studio button');
    await clickEl($('#open-studio'));
    await waitFor(() => $('#expressions-dialog')?.open, 8000, 'studio open');
    await sleep(900);
    for (const sel of [
      '#expression-grid button[data-expression="thinking"]',
      '#expression-grid button[data-expression="working"]',
      '#lab-done',
      '#expression-extras button[data-expression="group"]',
      '#group-preview-members button[data-speaker="march7th"]',
      '#idle-tab',
      '#idle-random',
    ]) {
      const btn = $(sel);
      if (btn && !btn.hidden) { await clickEl(btn); await sleep(900); }
    }
    await clickEl($('#expressions-dialog .dialog-close'));
    await sleep(450);

    caption('4 · Provider đa chuẩn: OpenAI, Anthropic, Google Gemini & Custom API');
    await goPage('provider', () => $('#connection-tabs'), 'provider');
    await sleep(2000);

    caption('4 · Sử dụng mới: phân tách token theo bot/model & tab Chi phí');
    await goPage('dashboard', () => $('#usage-chart-mode') && $('[data-usage-view="cost"]'), 'dashboard');
    await sleep(1300);
    const modeSel = $('#usage-chart-mode');
    modeSel.value = 'tokens:bot';
    modeSel.dispatchEvent(new Event('change', { bubbles: true }));
    await sleep(1800);
    await clickEl($('[data-usage-view="cost"]'));
    await sleep(1800);

    caption('4 · Chế độ tối & Trace chi tiết lượt đa bot (searcher → march7th)');
    await clickEl($('#theme-toggle'));
    await sleep(1400);
    await clickEl($('[data-usage-view="trace"]'));
    const turn = await waitFor(pickTrace, 15000, 'trace list');
    await sleep(800);
    await clickEl(turn);
    await waitFor(() => !$('#turn-detail-view').hidden, 12000, 'trace detail');
    await sleep(1600);
    $('#usage-scroll')?.scrollBy({ top: 380, behavior: 'smooth' });
    await sleep(2200);

    caption('Thyca · Đội bot chạy thật trên máy bạn — nhớ quy trình & tự phối hợp');
    await goPage('chat', () => $('#bot-thyca'), 'final chat');
    const finalGrp = $$('.group-card').find(el => ($('.conversation-name', el)?.textContent || '').trim().toLowerCase() === 'discord news');
    if (finalGrp) {
      await clickEl($('button.group-select', finalGrp));
      await sleep(600);
      toBottom();
    }
    await sleep(1600);
    await clickEl($('#theme-toggle'));
    await sleep(1500);
    window.__demoDone = { ok: true };
  } catch (err) {
    window.__demoDone = { ok: false, error: String(err && (err.stack || err)) };
  }
})();
"""


DISCORD_TAB_CHOREOGRAPHY_JS = r"""
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const style = document.createElement('style');
  style.id = 'thyca-demo-discord-style';
  style.textContent = `
    #thyca-demo-discord-caption {
      position: fixed; left: 50%; top: 10px; transform: translateX(-50%);
      z-index: 99999; pointer-events: none;
      background: rgba(29, 36, 31, 0.92); color: #f8f5ec;
      padding: 6px 16px; border-radius: 999px;
      font: 500 13px/1.35 system-ui, -apple-system, sans-serif;
      box-shadow: 0 6px 20px rgba(0,0,0,.28);
      border: 1px solid rgba(255,255,255,.16);
      white-space: nowrap;
    }
  `;
  document.head.appendChild(style);
  const cap = document.createElement('div');
  cap.id = 'thyca-demo-discord-caption';
  cap.textContent = '5 · Kết quả thực tế trên Discord #🤖｜bé-bảy (march7th vừa gửi)';
  document.body.appendChild(cap);

  await sleep(600);
  const msgs = [...document.querySelectorAll('li[id^="chat-messages-"]')];
  const latest = msgs.at(-1);
  if (latest) {
    latest.scrollIntoView({ block: 'start', behavior: 'smooth' });
    await sleep(700);
    const scroller = latest.closest('[class*="scroller"]');
    if (scroller) scroller.scrollTop = Math.max(0, scroller.scrollTop - 48);
  }
  await sleep(4800);
  cap.remove();
  style.remove();
})();
"""


def _run_spectacle(args: list[str], out_png: Path) -> bool:
    out_png.unlink(missing_ok=True)
    res = subprocess.run(
        ["spectacle", "-b", "-n", *args, "-o", str(out_png)],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return res.returncode == 0 and out_png.is_file() and out_png.stat().st_size > 1000


def _capture_discord_still(mode: str, out_png: Path) -> bool:
    if not shutil.which("spectacle"):
        return False
    if mode == "full":
        return _run_spectacle(["-f"], out_png)
    if mode == "active":
        return _run_spectacle(["-a", "-e", "-S"], out_png) or _run_spectacle(["-m"], out_png)
    return _run_spectacle(["-m"], out_png) or _run_spectacle(["-f"], out_png)


DISCORD_CAPTION = "5 · Kết quả thực tế trên Discord #bé-bảy (march7th vừa gửi)"
CAPTION_FONTS = (
    "/usr/share/fonts/google-noto/NotoSans-Medium.ttf",
    "/usr/share/fonts/google-noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/google-noto/NotoSans-Bold.ttf",
)


def _prepare_discord_frame(src_png: Path, out_jpg: Path, crop: str | None = None) -> bool:
    fit = (
        (f"crop={crop}," if crop else "")
        + "scale=1280:720:force_original_aspect_ratio=decrease:flags=lanczos,"
        "pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=#1e1f22"
    )
    font = next((f for f in CAPTION_FONTS if Path(f).is_file()), None)
    filters = [fit]
    if font is not None:
        caption_file = out_jpg.with_suffix(".caption.txt")
        caption_file.write_text(DISCORD_CAPTION, encoding="utf-8")
        filters.insert(
            0,
            fit
            + ",drawbox=x=(iw-660)/2:y=6:w=660:h=28:color=0x1d241f@0.92:t=fill"
            + f",drawtext=fontfile={font}:textfile={caption_file}:fontcolor=0xf8f5ec"
            + ":fontsize=14:x=(w-text_w)/2:y=12",
        )
    for vf in filters:
        res = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(src_png),
                "-vf",
                vf,
                "-q:v",
                "2",
                str(out_jpg),
            ],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        if res.returncode == 0 and out_jpg.is_file():
            return True
    return False


def _encode_video(
    frames: list[tuple[float, Path]],
    output: Path,
    frames_dir: Path,
    *,
    max_gap: float = 2.0,
    ending_still: tuple[Path, float] | None = None,
    speed_marks: list[dict] | None = None,
    recording_start: float = 0.0,
    speed_cutoff: int | None = None,
) -> None:
    if len(frames) < 2:
        raise RuntimeError(f"Too few frames captured ({len(frames)})")
    marks = sorted(speed_marks or [], key=lambda m: m["t"])
    concat_path = frames_dir / "frames.txt"
    lines: list[str] = []
    for idx, (ts, frame_path) in enumerate(frames):
        speed = 1.0
        if speed_cutoff is None or idx < speed_cutoff:
            rel = ts - recording_start
            for mark in marks:
                if mark["t"] <= rel:
                    speed = float(mark["speed"])
        dur = (
            max(0.016, min(frames[idx + 1][0] - ts, max_gap) / speed)
            if idx + 1 < len(frames)
            else 1.0
        )
        lines.append(f"file '{frame_path.as_posix()}'")
        lines.append(f"duration {dur:.4f}")
    if ending_still is not None:
        still_path, still_dur = ending_still
        lines.append(f"file '{still_path.as_posix()}'")
        lines.append(f"duration {still_dur:.4f}")
        lines.append(f"file '{still_path.as_posix()}'")
    else:
        lines.append(f"file '{frames[-1][1].as_posix()}'")
    concat_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    output.parent.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-vf",
            "scale=1280:720:flags=lanczos",
            "-pix_fmt",
            "yuv420p",
            "-fps_mode",
            "cfr",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "24",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({res.returncode}): {res.stderr[-800:]}")


def record(
    output: Path,
    *,
    live_url: str | None = None,
    verify_dir: Path | None = None,
    discord_capture: str | None = None,
    cdp_port: int | None = None,
    discord_crop: str | None = None,
) -> dict:
    server: ThreadingHTTPServer | None = None
    srv_thread: threading.Thread | None = None
    if live_url:
        target_url = live_url.rstrip("/") + "/"
        script = CHOREOGRAPHY_JS.replace("__LIVE__", "true")
        eval_timeout = 1500.0
        max_gap = 1.6
    else:
        state = DemoState()
        server = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(state))
        srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
        srv_thread.start()
        target_url = f"http://127.0.0.1:{server.server_port}/"
        script = CHOREOGRAPHY_JS.replace("__LIVE__", "false")
        eval_timeout = 300.0
        max_gap = 2.5

    with tempfile.TemporaryDirectory(prefix="thyca-demo-") as tmp_str:
        tmp = Path(tmp_str)
        profile_dir = tmp / "chrome-profile"
        frames_dir = tmp / "frames"
        frames_dir.mkdir(parents=True)

        proc: subprocess.Popen | None = None
        if cdp_port is not None:
            debug_port = cdp_port
        else:
            chrome = _find_chrome()
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                debug_port = sock.getsockname()[1]
            proc = subprocess.Popen(
                [
                    chrome,
                    "--headless=new",
                    "--no-sandbox",
                    "--disable-gpu-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                    "--window-size=1280,720",
                    f"--remote-debugging-port={debug_port}",
                    f"--user-data-dir={profile_dir}",
                    "about:blank",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        session: CDPSession | None = None
        discord_session: CDPSession | None = None
        try:
            deadline = time.monotonic() + 30.0
            pages: list[dict] = []
            while True:
                if proc is not None and proc.poll() is not None:
                    raise RuntimeError(f"Chrome exited early ({proc.returncode})")
                try:
                    with urlopen(f"http://127.0.0.1:{debug_port}/json/list", timeout=3) as resp:
                        pages = json.loads(resp.read().decode("utf-8"))
                    thyca_page = next(
                        (
                            p
                            for p in pages
                            if p.get("type") == "page"
                            and (
                                "127.0.0.1:19502" in (p.get("url") or "")
                                or p.get("url") == "about:blank"
                            )
                        ),
                        None,
                    )
                    if thyca_page is None:
                        thyca_page = next(
                            (
                                p
                                for p in pages
                                if p.get("type") == "page"
                                and "discord.com" not in (p.get("url") or "")
                            ),
                            None,
                        )
                    if thyca_page and thyca_page.get("webSocketDebuggerUrl"):
                        ws_url = thyca_page["webSocketDebuggerUrl"]
                        break
                except OSError:
                    pass
                if time.monotonic() > deadline:
                    raise TimeoutError("Timed out waiting for Chrome DevTools")
                time.sleep(0.15)

            session = CDPSession(ws_url, frames_dir)
            session.call("Page.enable")
            session.call("Runtime.enable")
            session.call("Page.bringToFront")
            session.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False},
            )
            session.call("Page.navigate", {"url": target_url})
            time.sleep(1.5)
            session.call(
                "Runtime.evaluate",
                {"expression": PREROLL_JS, "awaitPromise": True},
                timeout=60.0,
            )
            preroll = session.call(
                "Runtime.evaluate",
                {"expression": "JSON.stringify(window.__prerollDone || null)", "returnByValue": True},
            )
            preroll_val = preroll.get("result", {}).get("result", {}).get("value")
            if preroll_val != '{"ok":true}':
                raise RuntimeError(f"Preroll did not complete cleanly: {preroll_val}")

            session.start_recording()
            started = time.monotonic()
            session.call(
                "Runtime.evaluate",
                {"expression": script, "awaitPromise": True},
                timeout=eval_timeout,
            )
            elapsed = time.monotonic() - started
            session.stop_recording()

            marks_raw = session.call(
                "Runtime.evaluate",
                {
                    "expression": "JSON.stringify(window.__demoSpeedMarks || [])",
                    "returnByValue": True,
                },
            )
            speed_marks = json.loads(
                marks_raw.get("result", {}).get("result", {}).get("value") or "[]"
            )

            check = session.call(
                "Runtime.evaluate",
                {"expression": "JSON.stringify(window.__demoDone || null)", "returnByValue": True},
            )
            done_val = check.get("result", {}).get("result", {}).get("value")
            if done_val != '{"ok":true}':
                raise RuntimeError(f"Demo choreography did not complete cleanly: {done_val}")

            session.call(
                "Runtime.evaluate",
                {
                    "expression": (
                        "document.querySelector('#demo-caption')?.remove();"
                        "document.querySelector('#demo-cursor')?.remove();"
                    )
                },
            )

            all_frames = list(session.frames)
            ending_still: tuple[Path, float] | None = None
            discord_captured = False

            if cdp_port is not None:
                with urlopen(f"http://127.0.0.1:{debug_port}/json/list", timeout=5) as resp:
                    cur_pages = json.loads(resp.read().decode("utf-8"))
                discord_page = next(
                    (
                        p
                        for p in cur_pages
                        if p.get("type") == "page"
                        and "discord.com" in (p.get("url") or "")
                        and p.get("webSocketDebuggerUrl")
                    ),
                    None,
                )
                if discord_page is not None:
                    discord_frames_dir = tmp / "discord-frames"
                    discord_frames_dir.mkdir(parents=True, exist_ok=True)
                    discord_session = CDPSession(
                        discord_page["webSocketDebuggerUrl"], discord_frames_dir
                    )
                    discord_session.call("Page.enable")
                    discord_session.call("Runtime.enable")
                    discord_session.call("Page.bringToFront")
                    discord_session.call(
                        "Emulation.setDeviceMetricsOverride",
                        {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False},
                    )
                    time.sleep(0.6)
                    discord_session.start_recording()
                    discord_session.call(
                        "Runtime.evaluate",
                        {"expression": DISCORD_TAB_CHOREOGRAPHY_JS, "awaitPromise": True},
                        timeout=30.0,
                    )
                    discord_session.stop_recording()
                    if discord_session.frames:
                        all_frames.extend(discord_session.frames)
                        discord_captured = True
                        if verify_dir is not None:
                            verify_dir.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(
                                discord_session.frames[-1][1], verify_dir / "discord-ending.jpg"
                            )
            elif discord_capture:
                raw_png = tmp / "discord-raw.png"
                fitted_jpg = frames_dir / "discord_ending.jpg"
                if _capture_discord_still(discord_capture, raw_png) and _prepare_discord_frame(
                    raw_png, fitted_jpg, discord_crop
                ):
                    ending_still = (fitted_jpg, 5.0)
                    discord_captured = True
                    if verify_dir is not None:
                        verify_dir.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(fitted_jpg, verify_dir / "discord-ending.jpg")

            _encode_video(
                all_frames,
                output,
                frames_dir,
                max_gap=max_gap,
                ending_still=ending_still,
                speed_marks=speed_marks,
                recording_start=started,
                speed_cutoff=len(session.frames),
            )
            if verify_dir is not None:
                verify_dir.mkdir(parents=True, exist_ok=True)
                total = len(session.frames)
                for idx, frac in enumerate(
                    (0.04, 0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.80, 0.88, 0.94, 0.99),
                    start=1,
                ):
                    src = session.frames[min(total - 1, int(total * frac))][1]
                    shutil.copy2(src, verify_dir / f"live-frame-{idx}.jpg")
            size_kb = round(output.stat().st_size / 1024, 1)
            return {
                "output": str(output),
                "mode": "live" if live_url else "demo",
                "frames": len(all_frames),
                "speed_marks": len(speed_marks),
                "elapsed_s": round(elapsed, 1),
                "size_kb": size_kb,
                "discord_captured": discord_captured,
            }
        finally:
            if discord_session is not None:
                discord_session.close()
            if session is not None:
                session.close()
            if proc is not None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            if server is not None:
                server.shutdown()
                server.server_close()
            if srv_thread is not None:
                srv_thread.join(timeout=3)


def main() -> int:
    parser = argparse.ArgumentParser(description="Record Thyca WebUI demo video")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--live-url", type=str, default=None)
    parser.add_argument("--verify-dir", type=Path, default=None)
    parser.add_argument("--discord-capture", choices=("active", "monitor", "full"), default=None)
    parser.add_argument("--cdp-port", type=int, default=None)
    parser.add_argument("--discord-crop", type=str, default=None)
    args = parser.parse_args()
    result = record(
        args.output,
        live_url=args.live_url,
        verify_dir=args.verify_dir,
        discord_capture=args.discord_capture,
        cdp_port=args.cdp_port,
        discord_crop=args.discord_crop,
    )
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
