"""Who may use the loopback server: the page it serves and programs of this machine.

A web page of somebody else can make the browser send requests here. Its
``Host`` (after a DNS rebind), its ``Origin`` or its form content type give it
away; :func:`refusal` looks at them before any route and before the body.
"""
from __future__ import annotations

from email.message import Message

ALLOWED_HOSTS = ("127.0.0.1", "localhost", "[::1]")
READ_METHODS = frozenset({"GET", "HEAD"})
HTTP_PORT = 80


def refusal(method: str, headers: Message, port: int) -> tuple[int, str] | None:
    """``(status, error)`` for a request that must not be served, else None."""
    own = {f"{host}:{port}" for host in ALLOWED_HOSTS}
    if port == HTTP_PORT:
        own.update(ALLOWED_HOSTS)
    hosts = headers.get_all("Host", []) if headers else []
    if len(hosts) != 1 or hosts[0].strip().lower() not in own:
        return 403, "foreign host"
    if method in READ_METHODS:
        return None
    if any(origin not in {f"http://{host}" for host in own}
           for origin in headers.get_all("Origin", [])):
        return 403, "foreign origin"
    if _has_body(headers) and headers.get_content_type() != "application/json":
        return 415, "content type must be application/json"
    return None


def _has_body(headers: Message) -> bool:
    lengths = headers.get_all("Content-Length", [])
    return "Transfer-Encoding" in headers or any(length.strip() != "0" for length in lengths)
