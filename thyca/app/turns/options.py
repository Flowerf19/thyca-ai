"""Per-turn options + turn text validation (split from chat_app, M8)."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from typing import TYPE_CHECKING

from thyca.configs import REASONING_EFFORTS, Config, LimitsCfg, ProviderCfg

if TYPE_CHECKING:
    from thyca.bots.card import BotCard

TEXT_MAX = 4000
SYSTEM_TEXT_MAX = 24000
MODEL_MAX = 200


class InvalidTurnOption(ValueError):
    """Per-turn model/effort/retry the HTTP layer reports as 400."""


class InvalidTurnText(ValueError):
    """Turn text the client must fix; the message is the reason.

    Reasons are exactly ``empty`` / ``too long`` / ``invalid`` (non-string).
    Serve maps this to 400 with the reason; any other ValueError is a bug.
    """


def validate_turn_options(payload: dict) -> tuple[str | None, str | None, bool]:
    """Model/effort/retry shape from a turn payload (no cfg membership).

    The one shape check serve + app share; membership (model in cfg.models)
    stays in :func:`overlay_turn_cfg`, which runs at turn time against the
    live config. Raises :class:`InvalidTurnOption`."""
    retry = payload.get("retry") is True
    if "model" in payload:
        model = payload["model"]
        if (
            not isinstance(model, str)
            or not model
            or len(model) > MODEL_MAX
            or "\n" in model
            or "\r" in model
            or not model.strip()
        ):
            raise InvalidTurnOption("invalid model")
    else:
        model = None
    if "effort" in payload:
        if not isinstance(payload["effort"], str) or not payload["effort"].strip():
            raise InvalidTurnOption("invalid effort")
        effort = payload["effort"]
    else:
        effort = None
    return model, effort, retry


def resolve_bot_cfg(
    cfg: Config, card: BotCard, *, model_override: str | None = None
) -> Config:
    """Resolve operation > explicit card model > configured default, plus per-bot limits."""
    card_model = card.model.id if card.model is not None else "default"
    selected = (
        model_override
        if model_override is not None
        else card_model if card_model != "default" else cfg.defaultModel
    )
    bot_limits = card.limits
    if bot_limits is None or bot_limits.is_empty():
        return replace(cfg, defaultModel=selected)
    next_limits = LimitsCfg(
        loopMax=(
            bot_limits.loopMax
            if bot_limits.loopMax is not None
            else cfg.limits.loopMax
        ),
        hotTailKB=(
            bot_limits.hotTailKB
            if bot_limits.hotTailKB is not None
            else cfg.limits.hotTailKB
        ),
        contextTokens=(
            bot_limits.contextTokens
            if bot_limits.contextTokens is not None
            else cfg.limits.contextTokens
        ),
        softTimeoutS=(
            bot_limits.softTimeoutS
            if bot_limits.softTimeoutS is not None
            else cfg.limits.softTimeoutS
        ),
    )
    next_models = cfg.models
    registered = cfg.models.get(selected)
    if registered is not None:
        cleared = replace(
            registered,
            loopMax=None if bot_limits.loopMax is not None else registered.loopMax,
            hotTailKB=None if bot_limits.hotTailKB is not None else registered.hotTailKB,
            contextTokens=(
                None
                if bot_limits.contextTokens is not None
                else registered.contextTokens
            ),
        )
        if cleared != registered:
            next_models = {**cfg.models, selected: cleared}
    return replace(
        cfg,
        defaultModel=selected,
        limits=next_limits,
        models=next_models,
    )


def note_turn_route(exc: Exception, cfg: Config) -> None:
    """Keep the model and provider of a failed turn on its error, for the failure log.

    The first note stays: it comes from the place closest to the call.
    """
    if turn_route(exc) is None:
        model = cfg.defaultModel
        exc.turn_route = (model, cfg.provider_id_for(model))


def turn_route(exc: Exception) -> tuple[str, str] | None:
    """``(model, provider id)`` of the turn that raised ``exc``, when it was chosen."""
    return getattr(exc, "turn_route", None)


@contextmanager
def noting_turn_route(cfg: Config) -> Iterator[None]:
    """Note the route of ``cfg`` on an error raised inside."""
    try:
        yield
    except Exception as exc:
        note_turn_route(exc, cfg)
        raise


def resolve_bot_provider(
    cfg: Config, card: BotCard, *, effort_override: str | None = None
) -> ProviderCfg:
    """Resolved connection for one bot turn; the model is already fixed in ``cfg``.

    Use with :func:`resolve_bot_cfg` (model first, then this): the model
    comes from the operation override, the bot's saved settings, or the
    global default; the effort comes from the explicit operation override,
    the bot's saved thinking, or the model/provider default. Membership is
    validated against the effective model's own set (or the global set),
    raising :class:`InvalidTurnOption` like an explicit bad effort.

    Never mutates stored or global models/prices — only the returned
    connection carries the resolved effort."""
    thinking = card.model.thinking if card.model is not None else None
    effort = effort_override if effort_override is not None else thinking
    if effort is not None:
        overlay_turn_cfg(cfg, None, effort)
    provider = cfg.effective_provider()
    if effort is not None:
        registered = cfg.models.get(cfg.defaultModel)
        own_set = registered.reasoningEfforts if registered is not None else ()
        provider = replace(provider, reasoningEffort=effort, reasoningEfforts=own_set)
    return provider


def overlay_turn_cfg(cfg: Config, model: str | None, effort: str | None) -> Config:
    chosen = cfg.defaultModel if model is None else model
    if chosen != cfg.defaultModel and chosen not in cfg.models:
        raise InvalidTurnOption("invalid model")
    if effort is not None:
        if not isinstance(effort, str) or not effort.strip():
            raise InvalidTurnOption("invalid effort")
        registered = cfg.models.get(chosen)
        own_set = registered.reasoningEfforts if registered is not None else ()
        allowed = own_set or REASONING_EFFORTS
        if effort not in allowed:
            if own_set:
                raise InvalidTurnOption(
                    f"invalid effort {effort!r}: model {chosen!r} allows "
                    f"{'/'.join(allowed)}"
                )
            raise InvalidTurnOption(
                f"invalid effort {effort!r}: use {'/'.join(allowed)} "
                "(or declare models[].reasoningEfforts)"
            )
    return replace(cfg, defaultModel=chosen)


def _clean_turn_text(text: object, *, retry: bool, text_max: int = TEXT_MAX) -> str:
    if retry:
        return ""
    if not isinstance(text, str):
        raise InvalidTurnText("invalid")
    cleaned = text.strip()
    if not cleaned:
        raise InvalidTurnText("empty")
    if len(cleaned) > text_max:
        raise InvalidTurnText("too long")
    return cleaned
