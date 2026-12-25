"""Loopback HTTP for webui, memory stats, and chat (bootstrap).

Routing lives in ``routes``; this module only binds loopback, builds the
server, and runs it. The loopback-only bind is invariant: ``make_server``
rejects any non-loopback host.
"""
from __future__ import annotations

import ipaddress
import signal
import sys
import threading
from datetime import datetime
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING

from thyca.bots.scheduler import MinuteClock, tick
from thyca.memories.facade import MemoryFacade
from thyca.serve.routes import make_handler
from thyca.vault import VaultService

if TYPE_CHECKING:
    from thyca.app.chat_app import ChatApp

LOOPBACK = frozenset({"127.0.0.1", "localhost"})


def _is_loopback(host: str) -> bool:
    """True for loopback binds: the ``localhost`` name or any loopback IP
    (127.0.0.2, ::1, …), not just 127.0.0.1."""
    if host in LOOPBACK:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class ServeError(RuntimeError):
    """Web UI server could not start or bind."""


def _raise_interrupt(_signum: int, _frame: object) -> None:
    raise KeyboardInterrupt


def default_webui() -> Path:
    return Path(__file__).resolve().parent.parent / "webui"


class _QuietHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer im lặng khi client đi giữa response.

    _send đã nuốt pipe ở đường write, nhưng wfile.flush() cuối
    handle_one_request (và body POST bị abort) vẫn dâng BrokenPipe /
    ConnectionReset lên BaseServer.handle_error — mặc định in traceback.
    Đổi Trace↔Chat mid-turn abort các GET in-flight nên chỉ nuốt 2 loại
    này; lỗi khác vẫn log như cũ.
    """

    def handle_error(self, request, client_address) -> None:
        _, exc, _ = sys.exc_info()
        if isinstance(exc, (BrokenPipeError, ConnectionResetError)):
            return
        super().handle_error(request, client_address)


def make_server(
    *,
    host: str,
    port: int,
    webui: Path,
    facade: MemoryFacade,
    chat: ChatApp | None = None,
    config_file: Path | None = None,
    vault: VaultService | None = None,
) -> _QuietHTTPServer:
    if not _is_loopback(host):
        raise ServeError("bind must be loopback")
    root = webui.resolve()
    if not root.is_dir():
        raise ServeError(f"webui missing: {webui}")
    vault_root = (
        config_file.parent
        if config_file is not None
        else getattr(facade, "thyca_dir", None)
    )
    resolved_vault = (
        vault
        if vault is not None
        else getattr(chat, "vault", None)
        if chat is not None
        else (VaultService(vault_root) if vault_root is not None else None)
    )
    httpd = _QuietHTTPServer(
        (host, port), make_handler(root, facade, chat, config_file, vault=resolved_vault)
    )
    httpd.vault = resolved_vault
    return httpd


SCHEDULER_INTERVAL_S = 60.0


def scheduler_tick_once(chat: ChatApp, minutes: list[datetime]) -> dict:
    """One production scheduler pass (idle sweep + bots due in ``minutes``)."""

    return tick(chat, minutes=minutes)


def start_scheduler(
    chat: ChatApp, interval_s: float = SCHEDULER_INTERVAL_S
) -> tuple[threading.Thread, threading.Event]:
    """Start the periodic scheduler thread; returns (thread, stop_event).

    Each tick is best-effort: one failing pass is logged to stderr and
    the thread keeps its cadence instead of taking serve down. Minutes that
    go by during a pass wait for the next one; the clock is read on both
    sides of a pass, so that a sleep after it cannot hide them."""
    stop = threading.Event()

    def _loop() -> None:
        clock = MinuteClock()
        minutes: list[datetime] = []
        while not stop.wait(interval_s):
            minutes += clock.passed()
            try:
                scheduler_tick_once(chat, minutes)
            except Exception as exc:
                print(f"scheduler tick failed: {type(exc).__name__}", file=sys.stderr)
            minutes = clock.passed()

    thread = threading.Thread(target=_loop, name="thyca-scheduler", daemon=True)
    thread.start()
    return thread, stop


def run(
    *,
    host: str,
    port: int,
    webui: Path,
    facade: MemoryFacade,
    stdout,
    chat: ChatApp | None = None,
    config_file: Path | None = None,
    vault: VaultService | None = None,
) -> None:
    httpd = make_server(
        host=host,
        port=port,
        webui=webui,
        facade=facade,
        chat=chat,
        config_file=config_file,
        vault=vault,
    )
    bound_host, bound_port = httpd.server_address[:2]
    print(f"http://{bound_host}:{bound_port}/", file=stdout, flush=True)
    signal.signal(signal.SIGTERM, _raise_interrupt)
    scheduler_stop: threading.Event | None = None
    if chat is not None:
        _thread, scheduler_stop = start_scheduler(chat)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print(file=stdout)
    finally:
        if scheduler_stop is not None:
            scheduler_stop.set()
        if chat is not None:
            chat.shutdown()
        httpd.server_close()
