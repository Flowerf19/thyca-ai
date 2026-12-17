"""Record a scripted WebUI demo video of Thyca's Solar System & Cozy Observatory UI via Chrome CDP and ffmpeg."""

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
GROUP_ID = "group-11112222333344445555666677778888"
VIDEO_WIDTH = 1440
VIDEO_HEIGHT = 900


def _find_chrome() -> str:
    env_bin = os.environ.get("THYCA_CHROME", "").strip()
    if env_bin and Path(env_bin).is_file():
        return env_bin
    for candidate in (
        "/home/bazzite/.local/bin/chromium",
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("google-chrome"),
        "/home/bazzite/.local/share/flatpak/exports/bin/com.google.Chrome",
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


def _day(offset_days: int = 0) -> str:
    return (datetime.now(UTC) + timedelta(days=offset_days)).strftime("%Y-%m-%d")


class DemoState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.http_errors: list[dict[str, object]] = []
        self.bots = [
            {
                "id": "thyca",
                "name": "thyca",
                "role": "Điều phối Hệ Mặt Trời",
                "description": "Ngôi sao trung tâm điều phối đội bot, giữ két chìa khóa Vault và tổng hợp kết quả.",
                "tint": "accent",
                "avatar": "sun",
                "system": True,
                "bash": "ask",
                "memory": {"read": True, "write": True},
                "model": {"id": "gemini-2.5-pro", "thinking": "high"},
                "skills": ["bot-orchestration", "vault-sharing"],
                "tools": [
                    {"name": "bot_send", "description": "Giao việc trực tiếp giữa các bot"},
                    {"name": "memory_remember", "description": "Ghi sổ bộ nhớ dài hạn"},
                    {"name": "propose_bot_mcp", "description": "Đề xuất gắn MCP riêng kèm chia sẻ khóa"},
                ],
                "persona": (
                    "## Vai trò\n\n"
                    "- Điều phối 6 hành tinh theo đúng chuyên môn từng thành viên.\n"
                    "- Giữ khóa gốc trong Két bảo mật Vault và chỉ chia sẻ quyền dùng giới hạn theo target.\n"
                    "- Tổng hợp mạch lạc, dẫn nguồn rõ ràng và gọn gàng.\n"
                ),
            },
            {
                "id": "searcher",
                "name": "searcher",
                "role": "Tra cứu nguồn & kiểm chứng",
                "description": "Tra cứu web qua Tavily MCP, luôn đối chiếu tài liệu chính thức và kèm URL.",
                "tint": "success-ink",
                "avatar": "saturn",
                "system": False,
                "bash": "deny",
                "memory": {"read": True, "write": False},
                "model": {"id": "claude-sonnet-4-6", "thinking": "medium"},
                "skills": ["tavily-search"],
                "tools": [
                    {"name": "tavily_search", "description": "Tra cứu web kèm trích dẫn"},
                    {"name": "bot_send", "description": "Gửi kết quả cho đồng đội"},
                ],
                "persona": (
                    "## Vai trò\n\n"
                    "- Tìm kiếm và đối chiếu thông tin kỹ thuật bằng Tavily MCP.\n"
                    "- Luôn đính kèm nguồn chính thức, phân biệt rõ số liệu và nhận định.\n"
                ),
            },
            {
                "id": "march7th",
                "name": "march7th",
                "role": "Biên tập bản tin Discord",
                "description": "Biên tập thông báo ngắn gọn, thân thiện, đúng chuẩn cộng đồng và đăng Discord.",
                "tint": "botanical",
                "avatar": "mars",
                "system": False,
                "bash": "deny",
                "memory": {"read": True, "write": False},
                "model": {"id": "gpt-5.2", "thinking": "low"},
                "skills": ["discord-editorial"],
                "tools": [
                    {"name": "bot_send", "description": "Phản hồi trao đổi ngang hàng"},
                    {"name": "memory_search", "description": "Đọc quy chuẩn bản tin"},
                ],
                "persona": (
                    "## Vai trò\n\n"
                    "- Soạn bản tin Discord súc tích 3–4 gạch đầu dòng, dễ đọc trong 10 giây.\n"
                    "- Chỉ dùng token Discord được chia sẻ qua Vault, không bao giờ in giá trị bí mật.\n"
                ),
            },
            {
                "id": "coder",
                "name": "coder",
                "role": "Kỹ sư mã nguồn & kiểm thử",
                "description": "Phân tích diff, kiểm tra hồi quy và chạy test tự động cục bộ.",
                "tint": "ink",
                "avatar": "earth",
                "system": False,
                "bash": "ask",
                "memory": {"read": True, "write": False},
                "model": {"id": "claude-sonnet-4-6", "thinking": "high"},
                "skills": ["code-review"],
                "tools": [
                    {"name": "read_file", "description": "Đọc mã nguồn dự án"},
                    {"name": "run_tests", "description": "Chạy kiểm thử tự động"},
                ],
                "persona": (
                    "## Vai trò\n\n"
                    "- Rà soát thay đổi mã nguồn, kiểm chứng test và báo cáo lỗi ngắn gọn.\n"
                ),
            },
            {
                "id": "architect",
                "name": "architect",
                "role": "Kiến trúc & bảo mật hệ thống",
                "description": "Thiết kế mô-đun, rà soát ranh giới quyền hạn Vault và luồng dữ liệu.",
                "tint": "accent-deep",
                "avatar": "jupiter",
                "system": False,
                "bash": "deny",
                "memory": {"read": True, "write": True},
                "model": {"id": "gemini-2.5-pro", "thinking": "high"},
                "skills": ["system-design"],
                "tools": [
                    {"name": "memory_search", "description": "Tra cứu quyết định kiến trúc"},
                ],
                "persona": (
                    "## Vai trò\n\n"
                    "- Đảm bảo nguyên tắc least-privilege cho chìa khóa và MCP riêng của từng bot.\n"
                ),
            },
            {
                "id": "ops",
                "name": "ops",
                "role": "Vận hành MCP & theo dõi chi phí",
                "description": "Giám sát tiến trình MCP cục bộ, độ trễ và hạn mức token hàng ngày.",
                "tint": "success-ink",
                "avatar": "uranus",
                "system": False,
                "bash": "ask",
                "memory": {"read": True, "write": False},
                "model": {"id": "gpt-5.2", "thinking": "medium"},
                "skills": ["mcp-health"],
                "tools": [
                    {"name": "trace_inspect", "description": "Kiểm tra trace và chi phí"},
                ],
                "persona": (
                    "## Vai trò\n\n"
                    "- Theo dõi trạng thái máy chủ MCP riêng và cảnh báo khi chi phí vượt ngưỡng.\n"
                ),
            },
        ]
        self.settings: dict[str, dict] = {
            "thyca": self._setting("thyca", "gemini-2.5-pro", "google-demo", "high"),
            "searcher": self._setting(
                "searcher",
                "claude-sonnet-4-6",
                "anthropic-demo",
                "medium",
                {"loopMax": 40, "contextTokens": 128000},
            ),
            "march7th": self._setting("march7th", "gpt-5.2", "openai-demo", "low"),
            "coder": self._setting("coder", "claude-sonnet-4-6", "anthropic-demo", "high"),
            "architect": self._setting("architect", "gemini-2.5-pro", "google-demo", "high"),
            "ops": self._setting("ops", "gpt-5.2", "openai-demo", "medium"),
        }
        self.bot_keys: dict[str, dict] = {
            "thyca": {
                "owned": [
                    {
                        "owner_bot_id": "thyca",
                        "key_id": "discord_bot_token",
                        "handle": "{{key:discord_bot_token}}",
                        "label": "Discord Bot Token",
                        "targets": ["mcp:discord"],
                        "storage": "vault",
                        "ttl_mode": "persistent",
                        "ttl_seconds": None,
                        "expires_at": None,
                        "expired": False,
                        "last_used_at": _iso(-15),
                        "grants": [],
                    },
                    {
                        "owner_bot_id": "thyca",
                        "key_id": "tavily_api_key",
                        "handle": "{{key:tavily_api_key}}",
                        "label": "Tavily Search API",
                        "targets": ["mcp:tavily", "tool:web_search"],
                        "storage": "vault",
                        "ttl_mode": "persistent",
                        "ttl_seconds": None,
                        "expires_at": None,
                        "expired": False,
                        "last_used_at": _iso(-5),
                        "grants": [
                            {
                                "grantee_bot_id": "searcher",
                                "targets": ["mcp:tavily"],
                                "expires_at": None,
                                "granted_by": "user",
                                "created_at": _iso(-120),
                            }
                        ],
                    },
                ],
                "shared": [],
                "request_states": {},
                "share_request_states": {},
            },
            "searcher": {
                "owned": [
                    {
                        "owner_bot_id": "searcher",
                        "key_id": "github_read_pat",
                        "handle": "{{key:github_read_pat}}",
                        "label": "GitHub Read Token",
                        "targets": ["mcp:github"],
                        "storage": "vault",
                        "ttl_mode": "persistent",
                        "ttl_seconds": None,
                        "expires_at": None,
                        "expired": False,
                        "last_used_at": _iso(-25),
                        "grants": [],
                    }
                ],
                "shared": [
                    {
                        "owner_bot_id": "thyca",
                        "key_id": "tavily_api_key",
                        "handle": "{{key:thyca/tavily_api_key}}",
                        "label": "Tavily Search API",
                        "targets": ["mcp:tavily"],
                        "expires_at": None,
                    }
                ],
                "request_states": {},
                "share_request_states": {},
            },
            "march7th": {
                "owned": [],
                "shared": [],
                "request_states": {},
                "share_request_states": {},
            },
            "coder": {"owned": [], "shared": [], "request_states": {}, "share_request_states": {}},
            "architect": {
                "owned": [],
                "shared": [],
                "request_states": {},
                "share_request_states": {},
            },
            "ops": {"owned": [], "shared": [], "request_states": {}, "share_request_states": {}},
        }
        self.bot_mcp: dict[str, dict] = {
            "thyca": {},
            "searcher": {
                "tavily": {
                    "command": "uvx",
                    "args": ["tavily-mcp"],
                    "env": {"TAVILY_API_KEY": "{{key:thyca/tavily_api_key}}"},
                }
            },
            "march7th": {},
            "coder": {},
            "architect": {},
            "ops": {},
        }
        self.mcp_statuses: dict[str, dict] = {
            "thyca": {},
            "searcher": {"tavily": {"status": "running", "live": True, "toolCount": 4}},
            "march7th": {},
            "coder": {},
            "architect": {},
            "ops": {},
        }
        self.mcp_request_states: dict[str, dict[str, dict]] = {
            "thyca": {
                "mcp-req-discord-01": {"status": "waiting", "result": None},
            }
        }
        self.dm_messages: dict[str, list[dict]] = {
            "thyca": [
                {
                    "role": "user",
                    "content": "Chào thyca! Chuẩn bị gắn MCP Discord cho march7th để đội chạy bản tin AI tuần này nhé.",
                    "ts": _iso(-8),
                },
                {
                    "role": "assistant",
                    "content": (
                        "Mình đã chuẩn bị đề xuất gắn **MCP riêng `discord`** cho **march7th** "
                        "kèm chia sẻ quyền dùng chìa khóa từ **Két bảo mật Vault** (chỉ được dùng, không đọc được giá trị gốc). "
                        "Bạn duyệt 1 chạm bên dưới để kích hoạt ngay nhé:"
                    ),
                    "ts": _iso(-7),
                    "meta": {
                        "bot_id": "thyca",
                        "kind": "card",
                        "card": {
                            "type": "mcp_approval",
                            "request_id": "mcp-req-discord-01",
                            "proposer_bot_id": "thyca",
                            "target_bot_id": "march7th",
                            "action": "upsert",
                            "server_name": "discord",
                            "command": "uvx",
                            "args": ["thyca-discord-mcp", "--channel", "#ai-news"],
                            "env": {"DISCORD_TOKEN": "{{key:thyca/discord_bot_token}}"},
                            "bundled_shares": [
                                {
                                    "owner_bot_id": "thyca",
                                    "key_id": "discord_bot_token",
                                    "grantee_bot_id": "march7th",
                                    "handle": "{{key:thyca/discord_bot_token}}",
                                    "targets": ["mcp:discord"],
                                    "ttl_seconds": 86400,
                                }
                            ],
                            "reason": "Cấp quyền MCP Discord cho march7th đăng bản tin AI vào #ai-news qua Vault handle.",
                        },
                    },
                },
            ],
            "searcher": [],
            "march7th": [],
            "coder": [],
            "architect": [],
            "ops": [],
        }
        self.group_messages: list[dict] = [
            {
                "role": "user",
                "content": "Đội Discord News giữ format 3 gạch đầu dòng ngắn gọn kèm nguồn kiểm chứng nhé.",
                "ts": _iso(-12),
            },
            {
                "role": "assistant",
                "content": "Đã rõ! `searcher` sẽ đối chiếu tài liệu chính thức, `coder` soát benchmark còn mình sẽ chốt bản đăng gọn trong 10 giây đọc.",
                "ts": _iso(-11),
                "meta": {"bot_id": "march7th"},
            },
        ]
        self.exchanges: dict[str, list[dict]] = {
            "searcher": [
                {
                    "author": "thyca",
                    "ts": _iso(-26),
                    "content": "Searcher kiểm tra trước giúp mình danh sách nguồn tài liệu chính thức tuần này nhé.",
                },
                {
                    "author": "searcher",
                    "ts": _iso(-25),
                    "content": "Đã xác nhận 3 nguồn chính thức: `openai.com`, `docs.anthropic.com` và `ai.google.dev` đều cập nhật mới nhất.",
                },
                {
                    "author": "thyca",
                    "ts": _iso(-24),
                    "content": "Tuyệt, giữ bộ lọc ưu tiên tài liệu gốc và ghi chú cửa sổ ngữ cảnh cho từng model nhé.",
                },
            ]
        }
        self.peer_exchanges: dict[str, dict[str, list[dict]]] = {}
        self.leaves: list[dict] = [
            {
                "chunk_id": "mem-remember-3",
                "memory_id": "m-remember-03",
                "heading": f"{datetime.now(UTC).strftime('%H:%M')} — Quy trình bản tin AI (memory_note)",
                "snippet": "Khi chạy bản tin AI: searcher đối chiếu 3 nguồn chính thức qua Tavily MCP, sau đó chuyển march7th biên tập 3 gạch đầu dòng và đăng Discord #ai-news.",
                "timeline_day": _day(0),
                "is_today": True,
                "kind": "habit",
                "habit": "bản tin AI",
                "status": None,
                "bots": ["thyca", "searcher", "march7th"],
                "get_count": 4,
                "search_count": 2,
                "last_get_at": _iso(-3),
                "expires_at": None,
            },
            {
                "chunk_id": "mem-compaction-1",
                "memory_id": "m-compact-01",
                "heading": "21:40 — Quy chuẩn bảo mật Vault & MCP riêng",
                "snippet": "Mọi token dịch vụ đều lưu trong secrets.db và truyền qua handle {{key:owner/id}}; bot nhận chỉ được dùng đúng target đã duyệt.",
                "timeline_day": _day(-1),
                "is_today": False,
                "kind": "checkpoint",
                "status": "done",
                "bots": ["thyca", "architect", "ops"],
                "get_count": 3,
                "search_count": 1,
                "last_get_at": _iso(-90),
                "expires_at": None,
            },
            {
                "chunk_id": "mem-compaction-2",
                "memory_id": "m-compact-02",
                "heading": "19:15 — Nguồn benchmark ưu tiên cho Searcher",
                "snippet": "Ưu tiên tài liệu chính thức của OpenAI, Anthropic, Google DeepMind và log tái lập được trước khi tóm tắt.",
                "timeline_day": _day(-1),
                "is_today": False,
                "kind": "habit",
                "habit": "nghiên cứu",
                "status": None,
                "bots": ["searcher", "coder"],
                "get_count": 2,
                "search_count": 4,
                "last_get_at": _iso(-60),
                "expires_at": None,
            },
        ]
        self.canonical = {
            "USER.md": "Người dùng vận hành đội bot AI cục bộ trên máy cá nhân, ưu tiên tốc độ, bảo mật khóa và bản tin có nguồn kiểm chứng.",
            "SOUL.md": "Ấm áp, mạch lạc, tôn trọng thời gian của người dùng; không rườm rà.",
            "IDENTITY.md": "Thyca — Đài thiên văn ấm cúng điều phối Hệ Mặt Trời các trợ lý AI chạy local-first.",
        }

    @staticmethod
    def _setting(
        bot_id: str,
        model_id: str,
        provider: str,
        thinking: str,
        limits: dict | None = None,
    ) -> dict:
        eff_limits = {
            "loopMax": 200,
            "hotTailKB": 4,
            "contextTokens": 272000,
            "softTimeoutS": 60,
        }
        if limits:
            eff_limits.update(limits)
        return {
            "bot_id": bot_id,
            "model": {"id": model_id, "thinking": thinking},
            "limits": limits,
            "effective": {
                "model": model_id,
                "provider": provider,
                "thinking": thinking,
                "limits": eff_limits,
            },
        }

    def vault_status_payload(self) -> dict:
        return {
            "initialized": True,
            "locked": False,
            "isDefaultPassphrase": False,
            "default_passphrase": False,
            "autoLockS": None,
            "auto_lock_seconds": 0,
            "lockedReason": None,
            "legacyAuthWarning": False,
            "revision": 1,
        }

    def approve_mcp_request(self, proposer: str, request_id: str) -> dict:
        with self.lock:
            server_status = {"status": "running", "live": True, "toolCount": 6}
            self.mcp_request_states.setdefault(proposer, {})[request_id] = {
                "status": "approved",
                "result": {"server_status": server_status},
            }
            if request_id == "mcp-req-discord-01":
                self.bot_mcp["march7th"]["discord"] = {
                    "command": "uvx",
                    "args": ["thyca-discord-mcp", "--channel", "#ai-news"],
                    "env": {"DISCORD_TOKEN": "{{key:thyca/discord_bot_token}}"},
                }
                self.mcp_statuses["march7th"]["discord"] = server_status
                owned = self.bot_keys["thyca"]["owned"][0]
                if not any(g["grantee_bot_id"] == "march7th" for g in owned["grants"]):
                    owned["grants"].append(
                        {
                            "grantee_bot_id": "march7th",
                            "targets": ["mcp:discord"],
                            "expires_at": _iso(1440),
                            "granted_by": "user",
                            "created_at": _iso(0),
                        }
                    )
                shared = self.bot_keys["march7th"]["shared"]
                if not any(s["key_id"] == "discord_bot_token" for s in shared):
                    shared.append(
                        {
                            "owner_bot_id": "thyca",
                            "key_id": "discord_bot_token",
                            "handle": "{{key:thyca/discord_bot_token}}",
                            "label": "Discord Bot Token",
                            "targets": ["mcp:discord"],
                            "expires_at": _iso(1440),
                        }
                    )
                march = next((b for b in self.bots if b["id"] == "march7th"), None)
                if march is not None and not any(
                    t["name"] == "discord_send_message" for t in march["tools"]
                ):
                    march["tools"].insert(
                        0,
                        {
                            "name": "discord_send_message",
                            "description": "Đăng bản tin qua MCP Discord",
                        },
                    )
            return {
                "ok": True,
                "request_id": request_id,
                "status": "approved",
                "proposer_bot_id": proposer,
                "target_bot_id": "march7th",
                "server_name": "discord",
                "action": "upsert",
                "bundled_shares": [
                    {
                        "owner_bot_id": "thyca",
                        "key_id": "discord_bot_token",
                        "grantee_bot_id": "march7th",
                        "targets": ["mcp:discord"],
                    }
                ],
                "server_status": server_status,
                "mcpServers": dict(self.bot_mcp["march7th"]),
                "statuses": dict(self.mcp_statuses["march7th"]),
            }

    def bot_keys_payload(self, bot_id: str) -> dict:
        with self.lock:
            entry = self.bot_keys.get(
                bot_id,
                {"owned": [], "shared": [], "request_states": {}, "share_request_states": {}},
            )
            return {
                "bot_id": bot_id,
                "owned": list(entry["owned"]),
                "shared": list(entry["shared"]),
                "request_states": dict(entry["request_states"]),
                "share_request_states": dict(entry["share_request_states"]),
            }

    def bot_mcp_payload(self, bot_id: str) -> dict:
        with self.lock:
            return {
                "bot_id": bot_id,
                "mcpServers": dict(self.bot_mcp.get(bot_id, {})),
                "statuses": dict(self.mcp_statuses.get(bot_id, {})),
                "pending_requests": [],
                "request_states": dict(self.mcp_request_states.get(bot_id, {})),
            }

    def config_payload(self) -> dict:
        return {
            "values": {
                "providers": {
                    "google-demo": {
                        "api": "google_gemini",
                        "baseUrl": "https://generativelanguage.googleapis.com/v1beta",
                        "hasKey": True,
                        "keySource": "vault",
                    },
                    "anthropic-demo": {
                        "api": "anthropic_messages",
                        "baseUrl": "https://api.anthropic.com/v1",
                        "hasKey": True,
                        "keySource": "vault",
                    },
                    "openai-demo": {
                        "api": "openai_responses",
                        "baseUrl": "https://api.openai.com/v1",
                        "hasKey": True,
                        "keySource": "vault",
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
            "meta": {
                "hasApiKey": True,
                "providers": {
                    "google-demo": True,
                    "anthropic-demo": True,
                    "openai-demo": True,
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
            "revision": 1,
        }

    def traces_payload(self) -> dict:
        return {
            "traces": [
                {
                    "kind": "dm",
                    "bot_id": "thyca",
                    "turn_index": 0,
                    "title": "Tra cứu top model AI & chốt bản tin Discord",
                    "started_at": _iso(-2),
                    "status": "completed",
                    "model": "gemini-2.5-pro",
                    "requests": 5,
                    "tool_calls": 3,
                    "total_tokens": 18420,
                    "cost_usd": 0.0412,
                    "latency_ms": 4820,
                    "bot_breakdown": [
                        {"bot_id": "thyca", "requests": 3, "total_tokens": 9120},
                        {"bot_id": "searcher", "requests": 1, "total_tokens": 5840},
                        {"bot_id": "march7th", "requests": 1, "total_tokens": 3460},
                    ],
                },
                {
                    "kind": "group",
                    "group_id": GROUP_ID,
                    "turn_index": 1,
                    "title": "Discord News",
                    "started_at": _iso(-1),
                    "status": "completed",
                    "model": "claude-sonnet-4-6",
                    "requests": 4,
                    "tool_calls": 2,
                    "total_tokens": 12480,
                    "cost_usd": 0.0295,
                    "latency_ms": 3490,
                    "bot_breakdown": [
                        {"bot_id": "searcher", "requests": 2, "total_tokens": 6100},
                        {"bot_id": "march7th", "requests": 1, "total_tokens": 3550},
                        {"bot_id": "coder", "requests": 1, "total_tokens": 2830},
                    ],
                },
                {
                    "kind": "dm",
                    "bot_id": "architect",
                    "turn_index": 0,
                    "title": "Rà soát quyền Vault & MCP riêng cho đội bot",
                    "started_at": _iso(-15),
                    "status": "completed",
                    "model": "gemini-2.5-pro",
                    "requests": 2,
                    "tool_calls": 1,
                    "total_tokens": 6240,
                    "cost_usd": 0.0138,
                    "latency_ms": 2120,
                    "bot_breakdown": [
                        {"bot_id": "architect", "requests": 1, "total_tokens": 4120},
                        {"bot_id": "ops", "requests": 1, "total_tokens": 2120},
                    ],
                },
            ],
            "total": 3,
        }

    def trace_stats_payload(self) -> dict:
        d4, d3, d2, d1, d0 = _day(-4), _day(-3), _day(-2), _day(-1), _day(0)
        return {
            "totals": {
                "requests": 24,
                "tool_calls": 11,
                "prompt_tokens": 58400,
                "cached_tokens": 26900,
                "completion_tokens": 17650,
                "total_tokens": 76050,
                "cost_usd": 0.1684,
                "latency_ms_p50": 1840,
                "latency_ms_p90": 4820,
            },
            "by_day": [
                {
                    "day": d4,
                    "requests": 3,
                    "total_tokens": 9400,
                    "prompt_tokens": 6900,
                    "cached_tokens": 3100,
                    "completion_tokens": 2500,
                    "cost_usd": 0.021,
                    "by_model": [
                        {"model": "gemini-2.5-pro", "requests": 2, "total_tokens": 5900, "cost_usd": 0.013},
                        {"model": "claude-sonnet-4-6", "requests": 1, "total_tokens": 3500, "cost_usd": 0.008},
                    ],
                    "by_bot": [
                        {"bot_id": "thyca", "requests": 2, "total_tokens": 5900, "cost_usd": 0.013},
                        {"bot_id": "coder", "requests": 1, "total_tokens": 3500, "cost_usd": 0.008},
                    ],
                },
                {
                    "day": d3,
                    "requests": 4,
                    "total_tokens": 13100,
                    "prompt_tokens": 9800,
                    "cached_tokens": 4400,
                    "completion_tokens": 3300,
                    "cost_usd": 0.029,
                    "by_model": [
                        {"model": "gemini-2.5-pro", "requests": 2, "total_tokens": 6800, "cost_usd": 0.015},
                        {"model": "gpt-5.2", "requests": 2, "total_tokens": 6300, "cost_usd": 0.014},
                    ],
                    "by_bot": [
                        {"bot_id": "architect", "requests": 2, "total_tokens": 6800, "cost_usd": 0.015},
                        {"bot_id": "ops", "requests": 2, "total_tokens": 6300, "cost_usd": 0.014},
                    ],
                },
                {
                    "day": d2,
                    "requests": 5,
                    "total_tokens": 15200,
                    "prompt_tokens": 11600,
                    "cached_tokens": 5300,
                    "completion_tokens": 3600,
                    "cost_usd": 0.034,
                    "by_model": [
                        {"model": "claude-sonnet-4-6", "requests": 3, "total_tokens": 9400, "cost_usd": 0.021},
                        {"model": "gpt-5.2", "requests": 2, "total_tokens": 5800, "cost_usd": 0.013},
                    ],
                    "by_bot": [
                        {"bot_id": "searcher", "requests": 2, "total_tokens": 6100, "cost_usd": 0.014},
                        {"bot_id": "coder", "requests": 1, "total_tokens": 3300, "cost_usd": 0.007},
                        {"bot_id": "march7th", "requests": 2, "total_tokens": 5800, "cost_usd": 0.013},
                    ],
                },
                {
                    "day": d1,
                    "requests": 5,
                    "total_tokens": 16850,
                    "prompt_tokens": 12950,
                    "cached_tokens": 6100,
                    "completion_tokens": 3900,
                    "cost_usd": 0.0372,
                    "by_model": [
                        {"model": "gemini-2.5-pro", "requests": 2, "total_tokens": 7600, "cost_usd": 0.0168},
                        {"model": "claude-sonnet-4-6", "requests": 2, "total_tokens": 6150, "cost_usd": 0.0136},
                        {"model": "gpt-5.2", "requests": 1, "total_tokens": 3100, "cost_usd": 0.0068},
                    ],
                    "by_bot": [
                        {"bot_id": "thyca", "requests": 2, "total_tokens": 7600, "cost_usd": 0.0168},
                        {"bot_id": "searcher", "requests": 2, "total_tokens": 6150, "cost_usd": 0.0136},
                        {"bot_id": "march7th", "requests": 1, "total_tokens": 3100, "cost_usd": 0.0068},
                    ],
                },
                {
                    "day": d0,
                    "requests": 7,
                    "total_tokens": 21500,
                    "prompt_tokens": 17150,
                    "cached_tokens": 8000,
                    "completion_tokens": 4350,
                    "cost_usd": 0.0472,
                    "by_model": [
                        {"model": "gemini-2.5-pro", "requests": 3, "total_tokens": 8900, "cost_usd": 0.0195},
                        {"model": "claude-sonnet-4-6", "requests": 2, "total_tokens": 7200, "cost_usd": 0.0161},
                        {"model": "gpt-5.2", "requests": 2, "total_tokens": 5400, "cost_usd": 0.0116},
                    ],
                    "by_bot": [
                        {"bot_id": "thyca", "requests": 2, "total_tokens": 6400, "cost_usd": 0.0141},
                        {"bot_id": "searcher", "requests": 2, "total_tokens": 5800, "cost_usd": 0.0128},
                        {"bot_id": "march7th", "requests": 2, "total_tokens": 5400, "cost_usd": 0.0116},
                        {"bot_id": "architect", "requests": 1, "total_tokens": 2500, "cost_usd": 0.0054},
                        {"bot_id": "coder", "requests": 1, "total_tokens": 1400, "cost_usd": 0.0033},
                    ],
                },
            ],
            "by_bot": [
                {"bot_id": "thyca", "requests": 6, "tool_calls": 4, "total_tokens": 19900, "cost_usd": 0.0439},
                {"bot_id": "searcher", "requests": 6, "tool_calls": 4, "total_tokens": 18050, "cost_usd": 0.0404},
                {"bot_id": "march7th", "requests": 5, "tool_calls": 1, "total_tokens": 14300, "cost_usd": 0.0314},
                {"bot_id": "architect", "requests": 3, "tool_calls": 1, "total_tokens": 9300, "cost_usd": 0.0204},
                {"bot_id": "coder", "requests": 3, "tool_calls": 1, "total_tokens": 8200, "cost_usd": 0.0183},
                {"bot_id": "ops", "requests": 2, "tool_calls": 0, "total_tokens": 6300, "cost_usd": 0.014},
            ],
            "by_model": [
                {"model": "gemini-2.5-pro", "requests": 9, "total_tokens": 29200, "cost_usd": 0.0643, "latency_ms_p50": 1840},
                {"model": "claude-sonnet-4-6", "requests": 8, "total_tokens": 26250, "cost_usd": 0.0587, "latency_ms_p50": 1950},
                {"model": "gpt-5.2", "requests": 7, "total_tokens": 20600, "cost_usd": 0.0454, "latency_ms_p50": 1420},
            ],
            "by_hour": [],
            "models": ["gemini-2.5-pro", "claude-sonnet-4-6", "gpt-5.2"],
            "by_status": [{"status": "completed", "requests": 24}],
        }

    def trace_detail_payload(self) -> dict:
        return {
            "kind": "dm",
            "bot_id": "thyca",
            "turn_index": 0,
            "title": "Tra cứu top model AI & chốt bản tin Discord",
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
            "latency_ms": 4820,
            "trace_id": "tr-solar-demo-01",
            "bot_breakdown": [
                {"bot_id": "thyca", "requests": 3, "total_tokens": 9120},
                {"bot_id": "searcher", "requests": 1, "total_tokens": 5840},
                {"bot_id": "march7th", "requests": 1, "total_tokens": 3460},
            ],
            "messages": [
                {
                    "role": "user",
                    "content": "Nhờ @searcher tra nhanh top model AI tuần này rồi gửi @march7th chốt bản tin Discord nhé!",
                    "ts": _iso(-2),
                },
                {
                    "role": "assistant",
                    "content": "Mình sẽ giao cho `searcher` tra cứu nguồn chính thức qua Tavily MCP trước, rồi chuyển sang `march7th` biên tập bản tin Discord.",
                    "ts": _iso(-2),
                    "meta": {
                        "bot_id": "thyca",
                        "model": "gemini-2.5-pro",
                        "round": 1,
                        "latency_ms": 1280,
                        "finish_reason": "tool_calls",
                        "reasoning": "Chia 2 bước A2A: searcher kiểm chứng tài liệu chính thức, march7th biên tập bản tin gọn 3 gạch đầu dòng.",
                        "usage": {"total_tokens": 4120},
                    },
                    "tool_calls": [
                        {
                            "id": "call-searcher-1",
                            "name": "bot_send",
                            "arguments": {
                                "to": "searcher",
                                "message": "Tra cứu top model AI nổi bật tuần này kèm nguồn chính thức.",
                            },
                        }
                    ],
                },
                {
                    "role": "tool",
                    "tool_call_id": "call-searcher-1",
                    "content": "Đã đối chiếu 3 nhóm nổi bật từ openai.com, anthropic.com và ai.google.dev.",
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
                        "latency_ms": 1520,
                        "finish_reason": "tool_calls",
                        "usage": {"total_tokens": 5840},
                    },
                    "tool_calls": [
                        {
                            "id": "call-tavily-1",
                            "name": "tavily-search",
                            "skill": "tavily-search",
                            "arguments": {
                                "query": "frontier reasoning LLM models OpenAI Anthropic Gemini official docs"
                            },
                        }
                    ],
                },
                {
                    "role": "tool",
                    "tool_call_id": "call-tavily-1",
                    "content": "3 kết quả chính thức đã kiểm chứng.",
                    "ts": _iso(-2),
                },
                {
                    "role": "assistant",
                    "content": "Đội đã phối hợp xong! `searcher` đã đối chiếu nguồn chính thức và `march7th` đã chốt bản tin Discord sẵn sàng đăng lên #ai-news.",
                    "ts": _iso(-1),
                    "meta": {
                        "bot_id": "thyca",
                        "model": "gemini-2.5-pro",
                        "round": 2,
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
            if status >= 400:
                with state.lock:
                    state.http_errors.append({"status": status, "path": self.path})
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
                self._json(
                    {
                        "ready": True,
                        "version": "0.90.0.dev0",
                        "vault": state.vault_status_payload(),
                    }
                )
                return
            if path == "/api/vault/status":
                self._json(state.vault_status_payload())
                return
            if path == "/api/config":
                self._json(state.config_payload())
                return
            if path == "/api/bots":
                with state.lock:
                    bots_out = [dict(b, status="ready") for b in state.bots]
                self._json({"bots": bots_out})
                return
            if path == "/api/conversations":
                with state.lock:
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
                            "kind": "dm",
                            "bot_id": "searcher",
                            "bots": ["searcher"],
                            "channel": "webui",
                            "message_count": len(state.dm_messages["searcher"]),
                            "turns": 1,
                            "updated_at": _iso(-1),
                        },
                        {
                            "kind": "dm",
                            "bot_id": "march7th",
                            "bots": ["march7th"],
                            "channel": "webui",
                            "message_count": len(state.dm_messages["march7th"]),
                            "turns": 1,
                            "updated_at": _iso(-2),
                        },
                        {
                            "kind": "group",
                            "group_id": GROUP_ID,
                            "title": "Discord News",
                            "bots": ["searcher", "march7th", "coder"],
                            "channel": "webui",
                            "message_count": len(state.group_messages),
                            "turns": max(1, len(state.group_messages) // 2),
                            "updated_at": _iso(-3),
                        },
                        {
                            "kind": "dm",
                            "bot_id": "coder",
                            "bots": ["coder"],
                            "channel": "webui",
                            "message_count": len(state.dm_messages["coder"]),
                            "turns": 1,
                            "updated_at": _iso(-4),
                        },
                        {
                            "kind": "dm",
                            "bot_id": "architect",
                            "bots": ["architect"],
                            "channel": "webui",
                            "message_count": len(state.dm_messages["architect"]),
                            "turns": 1,
                            "updated_at": _iso(-5),
                        },
                        {
                            "kind": "dm",
                            "bot_id": "ops",
                            "bots": ["ops"],
                            "channel": "webui",
                            "message_count": len(state.dm_messages["ops"]),
                            "turns": 1,
                            "updated_at": _iso(-6),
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
                        "model": state.settings.get(bot_id, {}).get("effective", {}).get(
                            "model", "gemini-2.5-pro"
                        ),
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
            if path == f"/api/groups/{GROUP_ID}":
                self._json(
                    {
                        "kind": "group",
                        "group_id": GROUP_ID,
                        "title": "Discord News",
                        "bots": ["searcher", "march7th", "coder"],
                        "channel": "webui",
                        "model": "claude-sonnet-4-6",
                        "messages": list(state.group_messages),
                        "context": CONTEXT_STATE,
                        "ask_remember": False,
                        "running": False,
                    }
                )
                return
            if path == f"/api/groups/{GROUP_ID}/operations":
                self._json({"context": CONTEXT_STATE, "group_id": GROUP_ID})
                return
            if path.startswith("/api/bots/") and path.endswith("/exchanges"):
                bot_id = path.split("/")[3]
                table = state.exchanges if bot_id == "thyca" else state.peer_exchanges.get(bot_id, {})
                items = [
                    {"partner": partner, "count": len(msgs), "last_ts": msgs[-1]["ts"]}
                    for partner, msgs in table.items()
                    if msgs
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
                self._json(state.settings.get(bot_id, state.settings["thyca"]))
                return
            if path.startswith("/api/bots/") and path.endswith("/keys"):
                bot_id = path.split("/")[3]
                self._json(state.bot_keys_payload(bot_id))
                return
            if path.startswith("/api/bots/") and path.endswith("/mcp"):
                bot_id = path.split("/")[3]
                self._json(state.bot_mcp_payload(bot_id))
                return
            if path == "/api/memory/stats":
                qs = parse_qs(parsed.query)
                bot_scope = (qs.get("bot_id") or [None])[0]
                with state.lock:
                    leaves = list(state.leaves)
                if bot_scope:
                    leaves = [item for item in leaves if bot_scope in (item.get("bots") or [])]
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
                with state.lock:
                    state.http_errors.append({"status": 404, "path": self.path})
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

            if path.startswith("/api/bots/") and path.endswith("/mcp/approve"):
                proposer = path.split("/")[3]
                req_id = str(payload.get("request_id") or "mcp-req-discord-01")
                self._json(state.approve_mcp_request(proposer, req_id))
                return

            if path.startswith("/api/bots/") and path.endswith("/mcp/deny"):
                proposer = path.split("/")[3]
                req_id = str(payload.get("request_id") or "")
                with state.lock:
                    state.mcp_request_states.setdefault(proposer, {})[req_id] = {
                        "status": "denied",
                        "result": None,
                    }
                self._json({"ok": True, "request_id": req_id, "status": "denied"})
                return

            if path == "/api/bots/thyca/dm/turn/stream":
                text = str(payload.get("text") or "")
                t0 = _iso(-1)
                t1 = _iso(0)
                reply_text = (
                    "Đội đã phối hợp xong qua A2A — **`searcher`** (Sao Thổ) kiểm chứng nguồn và **`march7th`** (Sao Hỏa) chốt bản tin Discord:\n\n"
                    "- **OpenAI o3 / GPT-5.2** — lập luận nhiều bước & gọi tool chính xác.\n"
                    "- **Claude 4.6 Adaptive Thinking** — phân tích sâu, tuân thủ quy tắc chặt chẽ.\n"
                    "- **Gemini 2.5 Pro** — ngữ cảnh 1M token mượt mà cho tài liệu dài.\n\n"
                    "> Bấm khối **5 tin nhắn với searcher** bên dưới để mở hội thoại ngang hàng (giới hạn 3 tin gần nhất)."
                )
                with state.lock:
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
                    state.exchanges["searcher"].extend(
                        [
                            {
                                "author": "thyca",
                                "ts": t0,
                                "content": "Nhờ Searcher tra nhanh top model AI nổi bật tuần này kèm nguồn chính thức nhé!",
                            },
                            {
                                "author": "searcher",
                                "ts": t1,
                                "content": (
                                    "Đã đối chiếu qua **Tavily MCP**:\n"
                                    "- **OpenAI o3 / GPT-5.2** (`openai.com`)\n"
                                    "- **Claude 4.6 Adaptive Thinking** (`docs.anthropic.com`)\n"
                                    "- **Gemini 2.5 Pro** (`ai.google.dev`)"
                                ),
                            },
                        ]
                    )
                    dm_snapshot = list(state.dm_messages["thyca"])
                events = [
                    (0.05, {"type": "turn.accepted", "bot_id": "thyca"}),
                    (0.15, {"type": "llm.started", "bot_id": "thyca"}),
                    (0.16, {"type": "llm.thinking", "bot_id": "thyca"}),
                    (
                        0.22,
                        {
                            "type": "tool.started",
                            "bot_id": "thyca",
                            "name": "bot_send → searcher",
                            "call_id": "c-s1",
                        },
                    ),
                    (
                        0.15,
                        {
                            "type": "skill.started",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "s-t1",
                        },
                    ),
                    (
                        0.55,
                        {
                            "type": "skill.finished",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "s-t1",
                        },
                    ),
                    (
                        0.12,
                        {
                            "type": "tool.finished",
                            "bot_id": "thyca",
                            "name": "bot_send → searcher",
                            "call_id": "c-s1",
                        },
                    ),
                    (
                        0.16,
                        {
                            "type": "tool.started",
                            "bot_id": "thyca",
                            "name": "bot_send → march7th",
                            "call_id": "c-m1",
                        },
                    ),
                    (0.14, {"type": "llm.thinking", "bot_id": "march7th"}),
                    (
                        0.32,
                        {
                            "type": "llm.content",
                            "bot_id": "march7th",
                            "delta": "Đã chốt bản tin Discord #ai-news!",
                        },
                    ),
                    (
                        0.22,
                        {
                            "type": "tool.finished",
                            "bot_id": "thyca",
                            "name": "bot_send → march7th",
                            "call_id": "c-m1",
                        },
                    ),
                    (0.14, {"type": "llm.started", "bot_id": "thyca"}),
                    (
                        0.12,
                        {
                            "type": "llm.content",
                            "bot_id": "thyca",
                            "delta": "Đội đã phối hợp xong qua A2A — **`searcher`** (Sao Thổ) kiểm chứng nguồn và **`march7th`** (Sao Hỏa) chốt bản tin Discord:\n\n",
                        },
                    ),
                    (
                        0.12,
                        {
                            "type": "llm.content",
                            "bot_id": "thyca",
                            "delta": "- **OpenAI o3 / GPT-5.2** — lập luận nhiều bước & gọi tool chính xác.\n- **Claude 4.6 Adaptive Thinking** — phân tích sâu, tuân thủ quy tắc chặt chẽ.\n- **Gemini 2.5 Pro** — ngữ cảnh 1M token mượt mà cho tài liệu dài.",
                        },
                    ),
                    (0.08, {"type": "llm.finished", "bot_id": "thyca"}),
                    (
                        0.15,
                        {
                            "type": "turn.completed",
                            "bot_id": "thyca",
                            "detail": {
                                "kind": "dm",
                                "bot_id": "thyca",
                                "messages": dm_snapshot,
                            },
                        },
                    ),
                ]
                self._stream(events)
                return

            if path == f"/api/groups/{GROUP_ID}/turn/stream":
                text = str(payload.get("text") or "")
                t_now = _iso(0)
                searcher_msg = (
                    "Đã xác minh đủ 3 nguồn chính thức qua Tavily MCP (`openai.com`, `docs.anthropic.com`, `ai.google.dev`) — chuyển `@march7th` đăng kênh `#ai-news`!"
                )
                march_msg = (
                    "Cảm ơn `@searcher`! Đã biên tập và đăng bản tin qua **MCP Discord** thành công:\n\n"
                    "- **OpenAI o3 / GPT-5.2** · lập luận đa bước\n"
                    "- **Claude 4.6** · suy luận thích ứng sắc nét\n"
                    "- **Gemini 2.5 Pro** · ngữ cảnh dài 1M token"
                )
                with state.lock:
                    state.group_messages.append({"role": "user", "content": text, "ts": t_now})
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
                            "tool_calls": [{"name": "discord_send_message"}],
                        }
                    )
                    grp_snapshot = list(state.group_messages)
                events = [
                    (0.05, {"type": "turn.accepted", "bot_id": "searcher"}),
                    (
                        0.14,
                        {
                            "type": "skill.started",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "g-s1",
                        },
                    ),
                    (
                        0.45,
                        {
                            "type": "skill.finished",
                            "bot_id": "searcher",
                            "name": "tavily-search",
                            "call_id": "g-s1",
                        },
                    ),
                    (0.12, {"type": "llm.started", "bot_id": "searcher"}),
                    (
                        0.18,
                        {
                            "type": "llm.content",
                            "bot_id": "searcher",
                            "delta": searcher_msg,
                        },
                    ),
                    (0.08, {"type": "llm.finished", "bot_id": "searcher"}),
                    (0.32, {"type": "turn.accepted", "bot_id": "march7th"}),
                    (0.14, {"type": "llm.started", "bot_id": "march7th"}),
                    (
                        0.18,
                        {
                            "type": "tool.started",
                            "bot_id": "march7th",
                            "name": "discord_send_message",
                            "call_id": "g-m1",
                        },
                    ),
                    (
                        0.32,
                        {
                            "type": "tool.finished",
                            "bot_id": "march7th",
                            "name": "discord_send_message",
                            "call_id": "g-m1",
                        },
                    ),
                    (
                        0.18,
                        {
                            "type": "llm.content",
                            "bot_id": "march7th",
                            "delta": "Đã đăng bản tin AI lên Discord #ai-news!",
                        },
                    ),
                    (0.08, {"type": "llm.finished", "bot_id": "march7th"}),
                    (
                        0.22,
                        {
                            "type": "turn.completed",
                            "bot_id": "march7th",
                            "detail": {
                                "kind": "group",
                                "group_id": GROUP_ID,
                                "title": "Discord News",
                                "bots": ["searcher", "march7th", "coder"],
                                "messages": grp_snapshot,
                            },
                        },
                    ),
                ]
                self._stream(events)
                return

            if path.startswith("/api/bots/") and path.endswith("/settings"):
                bot_id = path.split("/")[3]
                cur = state.settings.setdefault(
                    bot_id,
                    state._setting(bot_id, "gemini-2.5-pro", "google-demo", "high"),
                )
                if isinstance(payload.get("model"), dict):
                    cur["model"] = payload["model"]
                    cur["effective"]["model"] = (
                        payload["model"].get("id") or cur["effective"]["model"]
                    )
                    cur["effective"]["thinking"] = payload["model"].get("thinking")
                if "limits" in payload:
                    cur["limits"] = payload["limits"]
                self._json(cur)
                return

            self._json({"ok": True})

        def do_DELETE(self) -> None:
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
        self.console_errors: list[str] = []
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
                "quality": 94,
                "maxWidth": VIDEO_WIDTH,
                "maxHeight": VIDEO_HEIGHT,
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
            elif msg.get("method") == "Runtime.exceptionThrown":
                details = (msg.get("params") or {}).get("exceptionDetails") or {}
                desc = (details.get("exception") or {}).get("description") or details.get("text")
                self.console_errors.append(f"exception: {desc}")
            elif msg.get("method") == "Runtime.consoleAPICalled":
                params = msg.get("params") or {}
                if params.get("type") == "error":
                    parts = [
                        str(a.get("value") or a.get("description") or "")
                        for a in (params.get("args") or [])
                    ]
                    self.console_errors.append("console.error: " + " ".join(parts).strip())
            elif msg.get("method") == "Log.entryAdded":
                entry = (msg.get("params") or {}).get("entry") or {}
                if entry.get("level") == "error":
                    self.console_errors.append(
                        f"log.error: {entry.get('text') or ''} ({entry.get('url') or ''})"
                    )

    def close(self) -> None:
        self._stop = True
        try:
            self._sock.close()
        except Exception:
            pass


INIT_STORAGE_JS = r"""
(() => {
  try {
    localStorage.setItem('thyca.planet.thyca', 'sun');
    localStorage.setItem('thyca.planet.searcher', 'saturn');
    localStorage.setItem('thyca.planet.march7th', 'mars');
    localStorage.setItem('thyca.planet.coder', 'earth');
    localStorage.setItem('thyca.planet.architect', 'jupiter');
    localStorage.setItem('thyca.planet.ops', 'uranus');
    localStorage.setItem(
      'thyca.ui.preferences',
      JSON.stringify({ typeScale: 'medium', reduceMotion: false, ornaments: true, theme: 'light' })
    );
  } catch {}
})();
"""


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
    await waitFor(
      () => window.ThycaRouter?.currentPage() === 'chat'
        && $('#bot-thyca')
        && $('#bot-searcher')
        && $('#bot-march7th')
        && $('#bot-coder')
        && $('#bot-architect')
        && $('#bot-ops')
        && $('[data-mcp-approve]'),
      25000,
      'solar chat ready'
    );
    if (document.documentElement.dataset.theme === 'dark') $('#theme-toggle')?.click();
    const shell = $('.notebook-shell');
    if (shell?.dataset.sidebarCollapsed === 'true') $('#sidebar-toggle')?.click();
    if ($('#nav-sidebar')?.classList.contains('mobile-open')) $('#nav-toggle')?.click();
    await sleep(450);
    const sc = $('#conversation-scroll');
    if (sc) sc.scrollTop = sc.scrollHeight;
    const leftSide = $('#chat-sidebar .side-scroll');
    if (leftSide) leftSide.scrollTop = 0;
    const rightSide = $('#chat-sidebar-right .side-scroll');
    if (rightSide) rightSide.scrollTop = 0;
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
  const QUIET_MS = LIVE ? 6000 : 2500;
  const FAST_SPEED = 3.0;
  const TURN_MS = LIVE ? 180000 : 30000;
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
      left: 50%; top: 9px; transform: translateX(-50%); max-width: 560px;
      background: rgba(24, 30, 42, 0.92); color: #f7f3ea; padding: 5px 15px; border-radius: 999px;
      font: 500 12px/1.35 system-ui, -apple-system, sans-serif; letter-spacing: 0.01em;
      box-shadow: 0 6px 18px rgba(0, 0, 0, .20); border: 1px solid rgba(255, 255, 255, .20);
      white-space: nowrap; text-overflow: ellipsis;
      transition: left .22s cubic-bezier(.22,1,.36,1), transform .22s cubic-bezier(.22,1,.36,1);
    }
    #demo-caption.is-nav-open {
      left: 60px; transform: translateX(0);
    }
    #demo-caption.is-fast { border-color: #f2b449; }
    #demo-cursor {
      left: 720px; top: 450px; width: 20px; height: 20px; margin: -10px 0 0 -10px;
      border-radius: 50%; padding: 0; border: 2px solid #2c597d;
      background: rgba(44, 89, 125, 0.24); box-shadow: 0 2px 10px rgba(0, 0, 0, .22);
      transition: left .24s cubic-bezier(.22,1,.36,1), top .24s cubic-bezier(.22,1,.36,1), transform .10s ease, opacity .25s ease;
    }
    html[data-theme="dark"] #demo-cursor {
      border-color: #f2b449;
      background: rgba(242, 180, 73, 0.28);
    }
    #demo-cursor.click { transform: scale(0.72); background: rgba(208, 122, 20, 0.55); }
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
    await sleep(70);
    const r = el.getBoundingClientRect();
    cursorEl.style.left = Math.round(r.left + r.width / 2) + 'px';
    cursorEl.style.top = Math.round(r.top + r.height / 2) + 'px';
    raise();
    await sleep(250);
  };
  const clickEl = async el => {
    if (!el) throw new Error('clickEl: missing element');
    await moveTo(el);
    cursorEl.classList.add('click');
    await sleep(65);
    el.click();
    await sleep(75);
    cursorEl.classList.remove('click');
    await sleep(90);
    raise();
  };
  const typeComposer = async (text, pauseAtFirst = 0) => {
    const box = await waitFor(() => $('#message'), 10000, 'composer');
    await clickEl(box);
    box.focus();
    box.value = '';
    box.dispatchEvent(new Event('input', { bubbles: true }));
    const step = 6;
    let i = 0;
    while (i < text.length) {
      const n = (i === 0 && pauseAtFirst) ? 1 : step;
      box.value += text.slice(i, i + n);
      i += n;
      box.dispatchEvent(new Event('input', { bubbles: true }));
      await sleep(i === 1 && pauseAtFirst ? pauseAtFirst : 14);
    }
    await sleep(140);
  };
  const page = () => window.ThycaRouter?.currentPage();
  const goPage = async (name, readyFn, label) => {
    const navSidebar = $('#nav-sidebar');
    if (navSidebar && !navSidebar.classList.contains('mobile-open')) {
      captionEl.classList.add('is-nav-open');
      await clickEl($('#nav-toggle'));
      await sleep(170);
    }
    const link = await waitFor(() => $(`#nav-sidebar [data-page-link="${name}"]`), 8000, 'nav link ' + name);
    await clickEl(link);
    await waitFor(() => page() === name && (!readyFn || readyFn()), 20000, label || name);
    if ($('#nav-sidebar')?.classList.contains('mobile-open')) {
      $('#nav-toggle')?.click();
      captionEl.classList.remove('is-nav-open');
      await sleep(110);
    } else {
      captionEl.classList.remove('is-nav-open');
    }
  };

  const watchTurn = async (label, maxMs) => {
    await waitFor(() => $('#send-message')?.hidden === true, 15000, label + ' start');
    const t0 = Date.now();
    let lastKey = '', lastChange = Date.now();
    while (Date.now() - t0 < maxMs) {
      if ($('#send-message')?.hidden === false) break;
      const live = $('#message-list .running-response');
      const key = ['thyca', 'searcher', 'march7th', 'coder'].map(id => $('#bot-' + id)?.dataset.state || '').join('|')
        + '|' + Math.floor(((live && live.textContent) || '').length / 24)
        + '|' + ($('.peer-pill')?.textContent || '')
        + '|' + ($('.group-card .group-meta')?.textContent || '');
      if (key !== lastKey) { lastKey = key; lastChange = Date.now(); setSpeed(1); }
      else if (Date.now() - lastChange > QUIET_MS) setSpeed(FAST_SPEED);
      toBottom();
      await sleep(100);
    }
    setSpeed(1);
    await waitFor(() => $('#send-message')?.hidden === false, 8000, label + ' finish');
    toBottom();
  };

  try {
    await waitFor(() => page() === 'chat' && $('#bot-thyca') && $('#bot-searcher') && $('#bot-march7th'), 20000, 'chat ready');
    toBottom();

    caption('Thyca · Đài thiên văn ấm cúng — 6 hành tinh Hệ Mặt Trời với vành đai & vệ tinh 360°');
    await sleep(1600);

    caption('Tương tác thiên thể trực tiếp · Sao Thổ tung mưa băng trên thanh đội');
    window.ThycaShell?.triggerComic?.('saturn/ice-shower', { force: true });
    await sleep(2300);

    caption('1 · Két bảo mật Vault · Duyệt 1 chạm gắn MCP riêng + chia sẻ khóa chỉ-dùng');
    const approveBtn = await waitFor(() => $('[data-mcp-approve]'), 10000, 'mcp approve button');
    await clickEl(approveBtn);
    await waitFor(() => $('.card-mcp-approval.is-resolved'), 8000, 'mcp resolved card');
    await sleep(1100);

    caption('2 · Giao việc đa bot (A2A) · Sóng PING–PONG nối trực tiếp giữa các hành tinh');
    await typeComposer('Nhờ @searcher tra nhanh top model AI tuần này rồi gửi @march7th chốt bản tin Discord nhé!', 120);
    await clickEl($('#send-message'));
    await watchTurn('dm-a2a', TURN_MS);
    await sleep(500);

    const exBtn = await tryWait(() => $$('#message-list [data-exchange-partner="searcher"]').at(-1), 8000, 'exchange searcher');
    if (exBtn) {
      caption('2 · Trao đổi ngang hàng thyca ⇄ searcher — giới hạn gọn 3 tin gần nhất');
      await clickEl(exBtn);
      await waitFor(() => $('#exchange-modal')?.open && !$('#exchange-modal-body .exchange-loading'), 10000, 'exchange loaded');
      raise();
      await sleep(1800);
      await clickEl($('#exchange-modal .dialog-close'));
      await sleep(220);
    }

    const grpCard = await waitFor(
      () => $$('.group-card').find(el => ($('.conversation-name', el)?.textContent || '').trim().toLowerCase() === 'discord news') || $('.group-card'),
      10000,
      'Discord News card'
    );
    caption('3 · Phòng nhóm “Discord News” · Dàn hành tinh hoàng đạo & hiện diện 1-bot-1-chỗ');
    await clickEl($('button.group-select', grpCard));
    await waitFor(() => $('#chat-title')?.textContent.includes('Discord News'), 10000, 'group title');
    await waitFor(() => $('#bot-searcher')?.dataset.away === 'group' && $('#bot-march7th')?.dataset.away === 'group', 6000, 'away mode active');
    toBottom();
    await sleep(750);

    window.ThycaShell?.triggerA2A?.('thyca', 'architect', { isPong: false, showCaption: true });
    setTimeout(() => window.ThycaShell?.triggerA2A?.('architect', 'thyca', { isPong: true, showCaption: true }), 620);
    await typeComposer('@searcher chạy nhanh bản tin AI với @march7th nhé!', 110);
    await clickEl($('#send-message'));
    await watchTurn('group-turn', TURN_MS);
    await sleep(900);

    caption('4 · Hồ sơ bot · Cài đặt model, Két chìa khóa Vault & MCP riêng vừa kích hoạt');
    await goPage('profile', () => $('#profile-root')?.children.length, 'profile');
    await sleep(300);
    await clickEl($('#bot-march7th [data-action="select"]'));
    await waitFor(() => $('#open-studio') && $('#bot-keys-panel') && $('#bot-mcp-panel'), 10000, 'march7th profile');
    await sleep(250);
    await clickEl($('#bot-keys-panel summary'));
    await sleep(300);
    await clickEl($('#bot-mcp-panel summary'));
    await sleep(1100);

    caption('4 · Xưởng Hành Tinh · Vành đai, biểu cảm thiên văn & 17 sự kiện comic');
    await clickEl($('#open-studio'));
    await waitFor(() => $('#expressions-dialog')?.open, 8000, 'studio open');
    await sleep(400);
    const ringToggle = $('#studio-ring-toggle');
    if (ringToggle && !ringToggle.disabled && !ringToggle.checked) {
      await clickEl(ringToggle);
      await sleep(550);
    }
    const thinkBtn = $('#expression-grid button[data-expression="thinking"]');
    if (thinkBtn) { await clickEl(thinkBtn); await sleep(500); }
    const sigTab = $('#sig-tab');
    if (sigTab) {
      await clickEl(sigTab);
      await sleep(250);
      const firstSig = $('#signature-expression-grid [data-signature-choice]');
      if (firstSig) { await clickEl(firstSig); await sleep(750); }
    }
    const idleTab = $('#idle-tab');
    if (idleTab) {
      await clickEl(idleTab);
      await sleep(750);
      const a2aBtn = $('#studio-a2a-demo');
      if (a2aBtn) {
        caption('4 · Thử sóng PING–PONG A2A ngay từ Xưởng Hành Tinh');
        await clickEl(a2aBtn);
        await sleep(1300);
      } else {
        await clickEl($('#expressions-dialog .dialog-close'));
        await sleep(250);
      }
    }

    caption('5 · Nhật ký bộ nhớ · Thói quen và quy chuẩn dài hạn của đội hành tinh');
    await goPage('memories', () => $('#memory-loading')?.hidden === true, 'memories loaded');
    await sleep(320);
    const firstLeafSummary = $('#memory-leaves details.mem-leaf summary');
    if (firstLeafSummary) {
      await clickEl(firstLeafSummary);
      await sleep(1000);
    }

    caption('5 · Sử dụng & Trace · Phân tách token theo bot & chi tiết lượt đa hành tinh');
    await goPage('dashboard', () => $('#usage-chart-mode') && $('[data-usage-view="trace"]'), 'dashboard');
    await sleep(450);
    const modeSel = $('#usage-chart-mode');
    modeSel.value = 'tokens:bot';
    modeSel.dispatchEvent(new Event('change', { bubbles: true }));
    await sleep(1100);
    await clickEl($('[data-usage-view="trace"]'));
    const firstTurn = await waitFor(() => $('#trace-conversations button.tl-turn'), 10000, 'trace turn');
    await sleep(450);
    await clickEl(firstTurn);
    await waitFor(() => !$('#turn-detail-view').hidden, 10000, 'trace detail');
    await sleep(850);

    caption('6 · Chế độ Không gian sâu (Dark Mode) · Thyca — Đài thiên văn cục bộ của bạn');
    await clickEl($('#theme-toggle'));
    await sleep(850);
    await goPage('chat', () => $('#bot-thyca'), 'dark chat finale');
    await clickEl($('#bot-thyca [data-action="select"]'));
    cursorEl.style.opacity = '0';
    await sleep(300);
    toBottom();
    await sleep(1900);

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
      background: rgba(24, 30, 42, 0.92); color: #f7f3ea;
      padding: 6px 16px; border-radius: 999px;
      font: 500 13px/1.35 system-ui, -apple-system, sans-serif;
      box-shadow: 0 6px 20px rgba(0, 0, 0, .28);
      border: 1px solid rgba(255, 255, 255, .16);
      white-space: nowrap;
    }
  `;
  document.head.appendChild(style);
  const cap = document.createElement('div');
  cap.id = 'thyca-demo-discord-caption';
  cap.textContent = 'Kết quả thực tế trên Discord #ai-news (march7th vừa gửi)';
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


DISCORD_CAPTION = "Kết quả thực tế trên Discord #ai-news (march7th vừa gửi)"
CAPTION_FONTS = (
    "/usr/share/fonts/google-noto/NotoSans-Medium.ttf",
    "/usr/share/fonts/google-noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/google-noto/NotoSans-Bold.ttf",
)


def _prepare_discord_frame(src_png: Path, out_jpg: Path, crop: str | None = None) -> bool:
    fit = (
        (f"crop={crop}," if crop else "")
        + f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"pad={VIDEO_WIDTH}:{VIDEO_HEIGHT}:(ow-iw)/2:(oh-ih)/2:color=#1e1f22"
    )
    font = next((f for f in CAPTION_FONTS if Path(f).is_file()), None)
    filters = [fit]
    if font is not None:
        caption_file = out_jpg.with_suffix(".caption.txt")
        caption_file.write_text(DISCORD_CAPTION, encoding="utf-8")
        filters.insert(
            0,
            fit
            + ",drawbox=x=(iw-660)/2:y=6:w=660:h=28:color=0x181e2a@0.92:t=fill"
            + f",drawtext=fontfile={font}:textfile={caption_file}:fontcolor=0xf7f3ea"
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
    max_gap: float = 1.5,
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
            max(0.008, min(frames[idx + 1][0] - ts, max_gap) / speed)
            if idx + 1 < len(frames)
            else 0.8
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
            f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:flags=lanczos,format=yuv420p",
            "-pix_fmt",
            "yuv420p",
            "-color_range",
            "tv",
            "-fps_mode",
            "cfr",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "23",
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
    state: DemoState | None = None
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
        max_gap = 1.5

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
                    f"--window-size={VIDEO_WIDTH},{VIDEO_HEIGHT}",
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
            session.call("Log.enable")
            session.call("Page.bringToFront")
            session.call(
                "Emulation.setDeviceMetricsOverride",
                {
                    "width": VIDEO_WIDTH,
                    "height": VIDEO_HEIGHT,
                    "deviceScaleFactor": 1,
                    "mobile": False,
                },
            )
            if not live_url:
                session.call("Page.addScriptToEvaluateOnNewDocument", {"source": INIT_STORAGE_JS})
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

            if not live_url and session.console_errors:
                raise RuntimeError(f"Browser console errors detected: {session.console_errors}")
            if state is not None and state.http_errors:
                raise RuntimeError(f"Mock server HTTP errors detected: {state.http_errors}")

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
                        {
                            "width": VIDEO_WIDTH,
                            "height": VIDEO_HEIGHT,
                            "deviceScaleFactor": 1,
                            "mobile": False,
                        },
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
                    (0.04, 0.14, 0.28, 0.44, 0.62, 0.78, 0.90, 0.98),
                    start=1,
                ):
                    src = session.frames[min(total - 1, int(total * frac))][1]
                    shutil.copy2(src, verify_dir / f"live-frame-{idx}.jpg")
            size_kb = round(output.stat().st_size / 1024, 1)
            return {
                "output": str(output),
                "mode": "live" if live_url else "demo",
                "resolution": f"{VIDEO_WIDTH}x{VIDEO_HEIGHT}",
                "frames": len(all_frames),
                "speed_marks": len(speed_marks),
                "elapsed_s": round(elapsed, 1),
                "size_kb": size_kb,
                "console_errors": len(session.console_errors),
                "http_errors": len(state.http_errors) if state is not None else 0,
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
