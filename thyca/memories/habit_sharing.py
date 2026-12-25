"""What becomes of the auto lines of a habit when it is forgotten, made private or shared.

A habit stands in its day entry, as a line in the ``USER.md`` of each owner and,
after a merge, in the shared profile. ``profile_merge.json`` names the shared
lines that came from each of them; lines merged without a link are known by
their words. A line stays while another living entry carries the habit.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from thyca.memories.habits import PRIVATE_MARK, living_habits, plain_label
from thyca.memories.heading import HeadingMeta
from thyca.memories.ledger_common import label_key
from thyca.memories.profile import (
    change_auto_lines,
    line_hash,
    parse_profile_lines,
    read_user_file,
    remove_profile_lines,
)
from thyca.memories.user_facts import merge_state_path, read_merge_state

Outcome = Literal["forgotten", "private", "shared"]


def settle_habit(
    facade,
    label: str,
    owners: tuple[str, ...] | None,
    outcome: Outcome,
    *,
    memory_id: str | None = None,
    now: datetime | None = None,
) -> bool:
    """Bring the auto lines of ``label`` in line with ``outcome``; True when one changed.

    ``memory_id`` is the entry that is about to change; it does not count as living."""
    key = label_key(label)
    others = [
        meta for sid, meta in living_habits(facade.writer, now)
        if sid != memory_id and label_key(meta.habit) == key
    ]
    files = {bot: facade.thyca_dir / "bots" / bot / "USER.md" for bot in owners or ()}
    changed = False
    if outcome != "shared" and all(meta.private for meta in others):
        sources = {f"note:{memory_id}"} | {
            line_source(bot, line)
            for bot, path in files.items()
            for line in parse_profile_lines(read_user_file(path))
            if label_key(plain_label(line)) == key
        }
        shared = facade.thyca_dir / "USER.md"
        _seen, _days, links = read_merge_state(merge_state_path(facade.thyca_dir))
        gone = {found for source in sources for found in links.get(source, ())} | {
            line_hash(line) for line in parse_profile_lines(read_user_file(shared))
            if label_key(line) == key
        }
        changed = bool(remove_profile_lines(shared, gone, facade.writer.lock_for))
    for bot, path in files.items():
        rest = [meta for meta in others if bot in (meta.bots or ())]

        def change(line: str, rest: list[HeadingMeta] = rest) -> str | None:
            plain = plain_label(line)
            if label_key(plain) != key:
                return line
            if outcome == "forgotten":
                return line if rest else None
            if outcome == "private" or any(meta.private for meta in rest):
                return f"{plain} {PRIVATE_MARK}"
            return plain

        changed |= bool(change_auto_lines(path, change, facade.writer.lock_for))
    return changed


def line_source(bot_id: str, line: str) -> str:
    """The name of one auto line of a bot as a source of the merge."""
    return f"line:{bot_id}:{line_hash(line)}"
