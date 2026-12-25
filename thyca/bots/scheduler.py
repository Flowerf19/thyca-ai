"""Real scheduler (BE-5): cron matching + due-run entry point.

Schedules live on the Agent Card (``schedule: null | cron``). ``tick`` is
the backend trigger the serve loop (or an operator) calls: it runs the
Thyca memory idle sweep and fires due bots by giving them a turn in their
own 1-1 room through the normal ``ChatApp.turn`` path — so routing,
attribution, and transcript recording all behave like any other bot turn.
A room busy with a turn is skipped, never queued behind it. The loop hands
``tick`` every minute that went by since its last pass (``MinuteClock``),
so a run that comes due during a long pass is late, not lost.
"""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta
from itertools import product

from thyca.conversations.runtime import ConversationBusy

MINUTE = timedelta(minutes=1)
NEXT_RUN_MAX_DAYS = 8 * 366


class CronError(ValueError):
    """Cron expression could not be parsed."""


def match_field(expr: str, value: int, minimum: int, maximum: int) -> bool:
    """One cron field: ``*``, ``*/n``, ``a-b``, ``a-b/n``, lists, numbers."""
    for part in expr.split(","):
        part = part.strip()
        if not part:
            raise CronError(f"empty cron part in {expr!r}")
        step = 1
        if "/" in part:
            part, step_s = part.split("/", 1)
            try:
                step = int(step_s)
            except ValueError:
                raise CronError(f"bad cron step in {expr!r}") from None
            if step < 1:
                raise CronError(f"bad cron step in {expr!r}")
        if part in ("*", ""):
            low, high = minimum, maximum
        elif "-" in part:
            bounds = part.split("-", 1)
            try:
                low, high = int(bounds[0]), int(bounds[1])
            except ValueError:
                raise CronError(f"bad cron range in {expr!r}") from None
        else:
            try:
                low = high = int(part)
            except ValueError:
                raise CronError(f"bad cron number in {expr!r}") from None
        if low < minimum or high > maximum or low > high:
            raise CronError(f"cron value out of range in {expr!r}")
        if low <= value <= high and (value - low) % step == 0:
            return True
    return False


def _dow_matches(expr: str, cron_dow: int) -> bool:
    """Standard-cron DOW match; both 0 and 7 mean Sunday.

    The matched candidate set is built over 0..7 and folded 7→0, so
    ranges like ``5-7`` correctly mean Fri/Sat/Sun."""
    matched = {
        candidate % 7
        for candidate in range(0, 8)
        if match_field(expr, candidate, 0, 7)
    }
    return cron_dow in matched


def _restricted(expr: str) -> bool:
    return expr.strip() not in ("*", "*/1")


def _fields(schedule: str) -> list[str]:
    parts = schedule.strip().split()
    if len(parts) != 5:
        raise CronError(f"cron needs 5 fields, got {schedule!r}")
    return parts


def _day_matches(dom_e: str, month_e: str, dow_e: str, day: date) -> bool:
    if not match_field(month_e, day.month, 1, 12):
        return False
    dom_ok = match_field(dom_e, day.day, 1, 31)
    cron_dow = (day.weekday() + 1) % 7
    dow_ok = _dow_matches(dow_e, cron_dow)
    if _restricted(dom_e) and _restricted(dow_e):
        return dom_ok or dow_ok
    return dom_ok and dow_ok


def due(schedule: str | None, now: datetime) -> bool:
    """True when a card's cron schedule fires at ``now`` (minute precision).

    Standard cron semantics: Sunday is 0 *and* 7, Monday is 1
    (``0 9 * * 1`` fires Monday 09:00); when both day-of-month and
    day-of-week are restricted (neither is ``*``), a match on either
    one fires (the classic Vixie-cron OR rule)."""
    if schedule is None:
        return False
    if not isinstance(schedule, str) or not schedule.strip():
        return False
    minute_e, hour_e, dom_e, month_e, dow_e = _fields(schedule)
    if not match_field(minute_e, now.minute, 0, 59):
        return False
    if not match_field(hour_e, now.hour, 0, 23):
        return False
    return _day_matches(dom_e, month_e, dow_e, now)


def next_run(schedule: str | None, after: datetime) -> datetime | None:
    """First minute strictly after the minute of ``after`` when :func:`due` is true.

    ``None`` without a schedule, or when no such minute exists within
    ``NEXT_RUN_MAX_DAYS`` (long enough for 29 February). Raises
    :class:`CronError` like :func:`due`; the ``tzinfo`` of ``after`` is kept."""
    if not isinstance(schedule, str) or not schedule.strip():
        return None
    minute_e, hour_e, dom_e, month_e, dow_e = _fields(schedule)
    minutes = [value for value in range(60) if match_field(minute_e, value, 0, 59)]
    hours = [value for value in range(24) if match_field(hour_e, value, 0, 23)]
    start = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
    for offset in range(NEXT_RUN_MAX_DAYS):
        day = start + timedelta(days=offset)
        if not _day_matches(dom_e, month_e, dow_e, day):
            continue
        for hour, minute in product(hours, minutes):
            moment = day.replace(hour=hour, minute=minute)
            if moment >= start:
                return moment
    return None


class MinuteClock:
    """Hands out each minute that begins while the computer is awake, once.

    ``time.monotonic()`` stands still during sleep. When the wall clock has
    moved a minute more or less than that, the computer slept or the clock
    was set: then only the awake time up to now counts."""

    def __init__(self) -> None:
        self._seen, self._awake = datetime.now().astimezone(), time.monotonic()

    def passed(self) -> list[datetime]:
        """Minutes that began since the last call, oldest first."""
        now, awake = datetime.now().astimezone(), time.monotonic()
        last_call = now - timedelta(seconds=awake - self._awake)
        if abs(last_call - self._seen) >= MINUTE:
            self._seen = last_call
        minute = self._seen.replace(second=0, microsecond=0) + MINUTE
        self._seen, self._awake = max(self._seen, now), awake
        minutes = []
        while minute <= now:
            minutes.append(minute.astimezone())
            minute += MINUTE
        return minutes


def tick(
    app, now: datetime | None = None, *,
    minutes: list[datetime] | None = None, idle_s: int = 900,
) -> dict:
    """One scheduler pass: task reminders + idle sweep + due bots (BE-4 idle trigger lives here).

    Looks at ``minutes``, or without them at the minute of ``now`` alone. A
    bot that was due in several of them still runs once.

    Returns ``{"swept": {...}, "fired": [{bot_id, room, reply}...], "skipped": [...]}``,
    and ``"reminders"`` when some were due.
    Never raises for one bot's failure; failures land in ``skipped``.
    """

    if minutes is None:
        minutes = [now or datetime.now().astimezone()]
    report: dict = {"swept": {}, "vault": {}, "fired": [], "skipped": []}
    vault = getattr(app, "vault", None)
    if vault is not None and callable(getattr(vault, "sweep_expired", None)):
        try:
            report["vault"] = vault.sweep_expired()
        except Exception as exc:
            report["vault"] = {"error": type(exc).__name__}
    send_due_reminders = getattr(app, "send_due_reminders", None)
    if callable(send_due_reminders):
        try:
            reminders = send_due_reminders()
        except Exception as exc:
            reminders = {"error": type(exc).__name__}
        if reminders:
            report["reminders"] = reminders
    try:
        report["swept"] = app.sweep_idle_conversations(idle_s=idle_s)
    except Exception as exc:
        report["swept"] = {"error": type(exc).__name__}
    try:
        cards = app._bots.list()
    except Exception as exc:
        report["skipped"].append(f"registry: {type(exc).__name__}")
        return report
    for doc in cards:
        if not doc.ok or doc.card is None:
            continue
        card = doc.card
        if card.paused or not card.schedule:
            continue
        try:
            if not any(due(card.schedule, minute) for minute in minutes):
                continue
        except CronError as exc:
            report["skipped"].append(f"{card.bot_id}: {exc}")
            continue
        try:
            scheduled_turn = getattr(app, "scheduled_turn", None)
            if callable(scheduled_turn):
                detail = scheduled_turn(
                    card.bot_id,
                    f"[scheduled {card.schedule}] Đến giờ làm việc định kỳ. "
                    "Thực hiện nhiệm vụ thường lệ của bạn rồi báo cáo ngắn gọn.",
                )
                room_id = detail["conversation_id"]
            else:
                room_id = _solo_room(app, card.bot_id)
                detail = app.turn(
                    room_id,
                    f"[scheduled {card.schedule}] Đến giờ làm việc định kỳ. "
                    "Thực hiện nhiệm vụ thường lệ của bạn rồi báo cáo ngắn gọn.",
                )
            report["fired"].append({"bot_id": card.bot_id, "room": room_id,
                                    "reply": str(detail.get("reply", ""))[:500]})
        except ConversationBusy:
            report["skipped"].append(f"{card.bot_id}: room busy")
        except Exception as exc:
            report["skipped"].append(f"{card.bot_id}: {type(exc).__name__}")
    return report


def _solo_room(app, bot_id: str) -> str:
    """The bot's fixed DM (CBE-5): scheduled/independent results land there.

    Prefers the app's deterministic ``bot_dm`` lookup (marked conversation,
    created lazily once). The participant-scan fallback keeps duck-typed
    test doubles working; app turns and delivered rows are appended by
    the app into whichever room the turn runs in, so a room's own work
    still reports into that room, never into the DM."""
    bot_dm = getattr(app, "bot_dm", None)
    if callable(bot_dm):
        return bot_dm(bot_id)["conversation_id"]
    for conversation in app._conversations.list_conversations():
        bots = conversation.bots or ["thyca"]
        if bots == [bot_id]:
            return conversation.conversation_id
    return app.create(bots=[bot_id])["conversation_id"]
