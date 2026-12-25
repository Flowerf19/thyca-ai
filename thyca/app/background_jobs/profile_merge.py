"""The merge of lasting facts about the user into the shared profile.

Runs after the idle sweep, outside every chat. Sources are the notes marked
``about_user`` of all bots, the auto lines in each bot's own ``USER.md`` and
the habits the user stated. What was merged stands in ``profile_merge.json``;
without that file the next pass asks the model once more and nothing is lost.
"""
from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from thyca.configs import atomic_write_text
from thyca.memories import profile as mem_profile
from thyca.memories import user_facts
from thyca.memories.facade import MemoryFacade
from thyca.memories.habits import habit_observations
from thyca.memories.user_facts import Fact, Merged

from .side_call import ask_thyca

if TYPE_CHECKING:
    from .service import BackgroundJobsDeps

ANSWER_TIMEOUT_S = 120.0
MAX_FACTS_IN_ONE_MERGE = 40
MAX_OWN_WORDS_CHARS = 4000
FIRST_PAUSE_S = 900.0
LONGEST_PAUSE_S = 86400.0


class ProfileMerge:
    def __init__(self, deps: BackgroundJobsDeps, facade: Callable[[], MemoryFacade]) -> None:
        self._deps = deps
        self._facade = facade
        self._path = deps.root / "bots" / "thyca" / "workspace" / "profile_merge.json"
        self._failures = 0
        self._paused_until = 0.0
        self._failed_on: frozenset[tuple[str, str]] = frozenset()

    def run(self) -> dict:
        """One pass: ``{"ran": False}`` without a model call when nothing is new."""
        facts = self._facts()
        seen, days = self._load()
        known = {key: mark for key, mark in seen.items() if key in {fact.source for fact in facts}}
        if known != seen:
            self._save(known, days)
            seen = known
        new = [fact for fact in facts if seen.get(fact.source) != fact.mark]
        if not new or self._must_wait(new):
            return {"ran": False}
        asked = new[:MAX_FACTS_IN_ONE_MERGE]
        present = self._present()
        try:
            answer = self._deps.submit(ask_thyca(
                self._deps,
                "You maintain the shared profile of one user for a team of assistants.",
                user_facts.merge_question(
                    present, days, asked,
                    mem_profile.own_words(self._shared_text())[:MAX_OWN_WORDS_CHARS],
                    self._bots_text(asked),
                ),
                timeout_s=ANSWER_TIMEOUT_S,
            ))
            merged = user_facts.merge_answer(answer, present, days, asked)
        except Exception as exc:
            self._pause(new)
            return {"ran": True, "error": type(exc).__name__}
        with self._facade().writer.mutation_lock():
            now_known = {fact.source: fact.mark for fact in self._facts()}
            changed = any(now_known.get(fact.source) != fact.mark for fact in asked)
            if changed or self._present() != present:
                return {"ran": True, "outdated": True}
            added, removed = self._write(merged, present)
            seen = {key: mark for key, mark in seen.items() if key in now_known}
            seen |= {fact.source: fact.mark for fact in asked if fact.source in merged.handled}
            self._save(seen, merged.days)
        if len(merged.handled) < len(asked):
            self._pause(new)
        else:
            self._failures = 0
            self._failed_on = frozenset()
        return {"ran": True, "added": added, "removed": removed}

    def _facts(self) -> list[Fact]:
        """Every source that exists now, in a stable order."""
        facade = self._facade()
        today = facade.archive.day()
        seen, _days = self._load()
        facts: dict[str, Fact] = {}
        for note in user_facts.read_user_notes(facade.writer):
            source = f"note:{note.memory_id}"
            day = today if source in seen else note.path.stem
            who = ", ".join(note.meta.bots or ("team",))
            facts[source] = Fact(source, f"bot {who}", note.text, day, note.meta.prof)
        for record in habit_observations(facade, None):
            source = f"note:{record['memory_id']}"
            bots = record["bots"]
            stated = bots is None or ("thyca" in bots and record["habit_explicit"])
            if stated and source not in facts and record["habit"].strip():
                facts[source] = Fact(
                    source, "stated by the user", record["habit"], record["last_day"])
        for doc in self._deps.bots.list():
            if not doc.ok or doc.card is None:
                continue
            bot_id = doc.card.bot_id
            path = self._deps.bots.bot_dir(bot_id) / "USER.md"
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            for line in mem_profile.parse_profile_lines(text):
                source = f"line:{bot_id}:{mem_profile.line_hash(line)}"
                facts[source] = Fact(source, f"own notes of bot {bot_id}", line, today)
        return list(facts.values())

    def _shared_text(self) -> str:
        path = self._deps.root / "USER.md"
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    def _present(self) -> list[str]:
        """The lines of the auto block, with those that an old version left beside it."""
        lines = mem_profile.parse_profile_lines(self._shared_text())
        return list({mem_profile.line_hash(line): line for line in reversed(lines)}.values())[::-1]

    def _bots_text(self, facts: list[Fact]) -> str:
        named = {name for fact in facts for name in fact.who.replace(",", " ").split()}
        return "\n".join(
            f"- {doc.card.bot_id}{mem_profile.format_card_line(doc.card.role, doc.card.description, doc.card.persona)}"
            for doc in self._deps.bots.list()
            if doc.ok and doc.card is not None and doc.card.bot_id in named
        )

    def _write(self, merged: Merged, present: list[str]) -> tuple[int, int]:
        """Profile first, then the notes that name its lines."""
        facade = self._facade()
        shared = self._deps.root / "USER.md"
        added = removed = 0
        block = mem_profile.profile_block_lines(self._shared_text())
        if merged.lines != block:
            added, removed = mem_profile.update_profile_block(
                shared, merged.lines, lock_for=facade.writer.lock_for)
        mem_profile.maybe_strip_legacy_block(shared, lock_for=facade.writer.lock_for)
        kept = {mem_profile.line_hash(line) for line in merged.lines}
        links: dict[str, set[str]] = {}
        for note in user_facts.read_user_notes(facade.writer):
            old = set(note.meta.prof)
            moved = set().union(*(merged.moved.get(key, set()) for key in old))
            fresh = merged.links.get(f"note:{note.memory_id}", set())
            links[note.memory_id] = (old | moved | fresh) & kept
        user_facts.link_notes(facade.writer, links)
        facade.archive.reindex()
        return added, removed

    def _load(self) -> tuple[dict[str, str], dict[str, str]]:
        """``(marks of the merged sources, day of each line)``; empty when unreadable."""
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return dict(data["seen"]), dict(data["days"])
        except (OSError, ValueError, KeyError, TypeError):
            return {}, {}

    def _save(self, seen: dict[str, str], days: dict[str, str]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(self._path, json.dumps({"seen": seen, "days": days}, indent=1))

    def _must_wait(self, new: list[Fact]) -> bool:
        """After a failure the same facts wait; another new fact does not."""
        same = frozenset((fact.source, fact.mark) for fact in new) == self._failed_on
        return same and time.monotonic() < self._paused_until

    def _pause(self, new: list[Fact]) -> None:
        pause = min(FIRST_PAUSE_S * 2**self._failures, LONGEST_PAUSE_S)
        self._failures = min(self._failures + 1, 10)
        self._paused_until = time.monotonic() + pause
        self._failed_on = frozenset((fact.source, fact.mark) for fact in new)
