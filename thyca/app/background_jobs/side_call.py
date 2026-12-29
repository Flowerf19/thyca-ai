"""One model call of Thyca outside every chat: no tools, no row in any transcript."""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from thyca.app.turns.options import resolve_bot_cfg, resolve_bot_provider
from thyca.core.protocol import Message
from thyca.llms.llm_factory import ConnectFactory

if TYPE_CHECKING:
    from .service import BackgroundJobsDeps


async def ask_thyca(
    deps: BackgroundJobsDeps, system: str, question: str, *, timeout_s: float
) -> str:
    """The text of the answer, with Thyca's own model and provider."""
    card = deps.bots.require("thyca")
    provider = resolve_bot_provider(resolve_bot_cfg(deps.current_cfg(), card), card)
    connect = deps.injected_connect or ConnectFactory.create(provider.api, provider)
    try:
        reply = await asyncio.wait_for(
            connect.chat([
                Message(role="system", content=system),
                Message(role="user", content=question),
            ]),
            timeout_s,
        )
    finally:
        close = getattr(connect, "aclose", None)
        if deps.injected_connect is None and close is not None:
            await close()
    return (reply.content or "").strip()
