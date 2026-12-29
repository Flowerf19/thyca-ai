"""Bot registry: ``~/.thyca/bots/<bot-id>/`` directories + TWIN.md cards.

Backend owns the registry (master plan §2): each twin bot is a folder
with a ``TWIN.md`` card (parsed by :mod:`thyca.bots.card`; legacy
``BOT.md`` cards stay readable), a private ``skills/`` dir, and a
private ``sessions/`` dir. Team-shared skills live in
``~/.thyca/skills-team/`` (seeded from packaged defaults).
"""
from __future__ import annotations

import shutil
import stat as _stat
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from filelock import FileLock

from thyca.bots.card import (
    CARD_FILENAME,
    CHILD_AVATAR_VARIANTS,
    LEGACY_CARD_FILENAME,
    TEAM_TINTS,
    BotCard,
    BotCardDoc,
    BotLimits,
    BotModel,
    effective_avatar,
    parse_bot_card,
    read_bot_file,
    render_bot_card,
)
from thyca.bots.settings import (
    SettingsError,
    lock_path_for,
    read_bot_settings,
    strip_card_model_text,
    write_settings,
)
from thyca.bots.settings import (
    settings_path as _settings_path,
)
from thyca.configs import atomic_write_text
from thyca.configs.store import config_path
from thyca.skills import sharing as _sharing
from thyca.skills.sharing import SharingCorrupt, load_shared_names
from thyca.skills.store import _NAME_RE, NAME_MAX, SkillMeta, SkillStore

SYSTEM_BOT_ID = "thyca"
MAX_CHILD_BOTS = 9
MAX_TOTAL_BOTS = MAX_CHILD_BOTS + 1
_LIMITS_UNSET = object()

_PACKAGED_BOTS = Path(__file__).resolve().parents[1] / "seeds" / "bots"
_PACKAGED_TEAM_SKILLS = Path(__file__).resolve().parents[1] / "seeds" / "skills-team"

__all__ = [
    "CARD_FILENAME",
    "MAX_CHILD_BOTS",
    "MAX_TOTAL_BOTS",
    "SYSTEM_BOT_ID",
    "BotRegistry",
    "RegistryError",
]


class RegistryError(RuntimeError):
    """Bot registry could not read or mutate a bot entry."""


class BotRegistry:
    """CRUD over bot directories. No LLM, no turns, no I/O policy."""

    def __init__(self, thyca_dir: Path | None = None) -> None:
        self.thyca_dir = Path(thyca_dir or config_path().parent)

    @property
    def root(self) -> Path:
        return self.thyca_dir / "bots"

    @property
    def team_skills_root(self) -> Path:
        return self.thyca_dir / "skills-team"

    def bot_dir(self, bot_id: str) -> Path:
        return self.root / bot_id

    def bot_user_text(self, bot_id: str) -> str:
        """This bot's own USER.md, or "" when missing/unreadable (phase 1E).

        The sweep writes it; prompts read it. Never raises for a missing
        file — symlinks are treated as absent like the memory read policy."""
        path = self.bot_dir(bot_id) / "USER.md"
        try:
            if not path.is_file() or path.is_symlink():
                return ""
            return path.read_text(encoding="utf-8")
        except OSError:
            return ""

    def card_path(self, bot_id: str) -> Path:
        """Write target for the card (always the canonical ``TWIN.md``)."""
        return self.bot_dir(bot_id) / CARD_FILENAME

    def existing_card_path(self, bot_id: str) -> Path | None:
        """The card file to read: ``TWIN.md`` wins, legacy ``BOT.md``
        remains readable for directories created before the rename."""
        for name in (CARD_FILENAME, LEGACY_CARD_FILENAME):
            path = self.bot_dir(bot_id) / name
            if path.is_file():
                return path
        return None

    def _write_card(self, bot_id: str, card: BotCard) -> None:
        """Write the canonical card and drop any legacy copy, so the two
        names can never disagree about one bot's identity.

        The model always lives in ``settings.json`` now: the persisted
        card is written without it (settings win on every read). The
        caller holds the bot lock; the write is atomic (0600)."""
        target = self.card_path(bot_id)
        try:
            if target.is_symlink():
                raise SettingsError("bot settings unavailable")
            atomic_write_text(
                target, render_bot_card(replace(card, model=None)), mode=0o600
            )
        except SettingsError:
            raise
        except OSError as exc:
            raise RegistryError(f"cannot write card: {exc}") from None
        legacy = self.bot_dir(bot_id) / LEGACY_CARD_FILENAME
        try:
            if legacy.is_file() and not legacy.is_symlink():
                legacy.unlink()
        except OSError:
            pass

    def _real_bot_dir_or_none(self, bot_id: str) -> Path | None:
        """The bot directory when it is a real directory, else None.

        Never follows symlinks: a symlinked (or missing) bot dir means
        there is no readable bot here."""
        bot_dir = self.bot_dir(bot_id)
        try:
            if bot_dir.is_symlink() or not bot_dir.is_dir():
                return None
        except OSError:
            return None
        return bot_dir

    def _bot_lock(self, bot_id: str) -> FileLock:
        """Per-bot cross-instance lock for settings/card writes.

        The lock file lives at ``bots/<id>.lock`` and is never unlinked:
        unlinking splits waiters across inodes, so the inode stays stable
        for the bot's lifetime (even across delete).
        """
        return FileLock(str(lock_path_for(self.thyca_dir, bot_id)), timeout=5)

    def _registry_lock(self) -> FileLock:
        """Cross-instance lock serializing bot creation and team-cap checks."""
        self.thyca_dir.mkdir(parents=True, exist_ok=True)
        return FileLock(str(self.thyca_dir / "bots.lock"), timeout=5)

    def child_bot_count(self) -> int:
        """Count registered non-system bots (active and paused) under ``bots/``."""
        if not self.root.is_dir():
            return 0
        count = 0
        for entry in self.root.iterdir():
            name = entry.name
            if name == SYSTEM_BOT_ID or len(name) > NAME_MAX or not _NAME_RE.fullmatch(name):
                continue
            try:
                if entry.is_symlink() or not entry.is_dir():
                    continue
                card_path = self.existing_card_path(name)
                if card_path is None or card_path.is_symlink():
                    continue
            except OSError:
                continue
            count += 1
        return count

    def _persist_settings_first(self, bot_id: str, card: BotCard) -> BotModel:
        """Persist a card's model and limits to ``settings.json`` before any TWIN write.

        Settings always win on read, so a later TWIN rewrite can never
        erase the model first: the settings write lands before the card
        write, and a settings failure leaves the legacy TWIN untouched."""
        model = card.model if card.model is not None else BotModel(id="default")
        try:
            return write_settings(self.thyca_dir, bot_id, model, limits=card.limits)
        except SettingsError as exc:
            raise RegistryError(str(exc)) from None

    def ensure_thyca(self) -> BotCard:
        """Seed the Thyca system card on first run; return the loaded card.

        Settings are seeded only for a newly created system bot — an
        existing card is never migrated by a read."""
        self.root.mkdir(parents=True, exist_ok=True)
        self.root.chmod(0o700)
        self.team_skills_root.mkdir(parents=True, exist_ok=True)
        self.team_skills_root.chmod(0o700)
        self._ensure_team_skill_defaults()
        seeded = self.existing_card_path(SYSTEM_BOT_ID) is None
        if seeded:
            target = self.card_path(SYSTEM_BOT_ID)
            template = _PACKAGED_BOTS / SYSTEM_BOT_ID / CARD_FILENAME
            if not template.is_file():
                raise RegistryError("packaged Thyca card missing")
            dest_dir = self.bot_dir(SYSTEM_BOT_ID)
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(template, target)
            target.chmod(0o600)
        doc = self.get(SYSTEM_BOT_ID)
        if not doc.ok or doc.card is None:
            raise RegistryError(f"Thyca system card invalid: {doc.error}")
        if seeded:
            with self._bot_lock(SYSTEM_BOT_ID):
                self._persist_settings_first(SYSTEM_BOT_ID, doc.card)
                self._strip_legacy_model(SYSTEM_BOT_ID)
            doc = self.get(SYSTEM_BOT_ID)
            if not doc.ok or doc.card is None:
                raise RegistryError(f"Thyca system card invalid: {doc.error}")
        return doc.card

    def list(self) -> list[BotCardDoc]:
        if not self.root.is_dir():
            return []
        docs = [self.get(entry.name) for entry in self.root.iterdir() if entry.is_dir()]
        docs.sort(key=lambda doc: doc.card.bot_id if doc.card else "")
        return docs

    def get(self, bot_id: str) -> BotCardDoc:
        if not isinstance(bot_id, str) or not _NAME_RE.fullmatch(
            bot_id
        ) or len(bot_id) > NAME_MAX:
            return BotCardDoc(None, ok=False, error="invalid bot id")
        if self._real_bot_dir_or_none(bot_id) is None:
            return BotCardDoc(None, ok=False, error="unknown bot")
        path = self.existing_card_path(bot_id)
        if path is None:
            return BotCardDoc(None, ok=False, error="unknown bot")
        try:
            if path.is_symlink():
                return BotCardDoc(None, ok=False, error="invalid bot card")
        except OSError:
            return BotCardDoc(None, ok=False, error="invalid bot card")
        doc = read_bot_file(path, bot_id)
        if not doc.ok or doc.card is None:
            return doc
        return self._hydrate(doc.card)

    def require(self, bot_id: str) -> BotCard:
        doc = self.get(bot_id)
        if not doc.ok or doc.card is None:
            raise RegistryError(f"unknown or invalid bot: {bot_id} ({doc.error})")
        return doc.card

    def exists(self, bot_id: str) -> bool:
        if not isinstance(bot_id, str) or not _NAME_RE.fullmatch(
            bot_id
        ) or len(bot_id) > NAME_MAX:
            return False
        return self.existing_card_path(bot_id) is not None

    def _hydrate(self, card: BotCard) -> BotCardDoc:
        """Overlay ``settings.json`` on a parsed card (settings always win).

        A missing file falls back to the legacy card model with no
        writes; an unreadable or invalid file marks the bot invalid
        (the roster skips it, like any other broken card)."""
        try:
            settings = read_bot_settings(self.thyca_dir, card.bot_id)
        except SettingsError as exc:
            return BotCardDoc(None, ok=False, error=f"invalid bot settings: {exc}")
        if settings is None:
            return BotCardDoc(card, ok=True)
        return BotCardDoc(
            replace(card, model=settings.model, limits=settings.limits), ok=True
        )

    def settings_path(self, bot_id: str) -> Path:
        """Validated path of a bot's ``settings.json`` (no I/O)."""
        try:
            return _settings_path(self.thyca_dir, bot_id)
        except SettingsError as exc:
            raise RegistryError(str(exc)) from None

    def suggest_tint(self) -> str:
        """Least-used display tint among existing cards (FE palette).

        Creation without an explicit tint used to hard-default every
        bot to ``accent``, so the whole team rendered one color. The
        suggested value is still just a card field — explicit tints
        always win, and the FE falls back by hash for unknown values."""
        counts = dict.fromkeys(TEAM_TINTS, 0)
        for doc in self.list():
            if doc.card is not None and doc.card.tint in counts:
                counts[doc.card.tint] += 1
        return min(TEAM_TINTS, key=lambda tint: counts[tint])

    def suggest_avatar(self) -> str:
        """Least-used Solar System planet among existing child cards.

        Mirrors :meth:`suggest_tint`: creation without an explicit
        avatar persists the suggestion so up to 9 child bots spread
        cleanly across all 9 planets without collision."""
        counts = dict.fromkeys(CHILD_AVATAR_VARIANTS, 0)
        for doc in self.list():
            if doc.card is not None and not doc.card.system:
                variant = effective_avatar(doc.card)
                if variant in counts:
                    counts[variant] += 1
        return min(CHILD_AVATAR_VARIANTS, key=lambda variant: counts[variant])

    def create(
        self,
        card: BotCard,
        *,
        check_write: Callable[[BotCard | None, BotCard], None] | None = None,
    ) -> BotCard:
        """Write a new bot directory from a validated card.

        Enforces at most ``MAX_CHILD_BOTS`` (9) child bots (+ ``thyca`` =
        ``MAX_TOTAL_BOTS`` = 10 total, matching the Solar System). Settings
        persist first, then the canonical TWIN (without the model key);
        the returned card is hydrated from settings."""
        doc = parse_bot_card(render_bot_card(card), card.bot_id)
        if not doc.ok or doc.card is None:
            raise RegistryError(f"invalid card: {doc.error}")
        with self._registry_lock():
            if self.exists(card.bot_id):
                raise RegistryError(f"bot already exists: {card.bot_id}")
            if (
                card.bot_id != SYSTEM_BOT_ID
                and not card.system
                and self.child_bot_count() >= MAX_CHILD_BOTS
            ):
                raise RegistryError(
                    f"bot limit reached: maximum {MAX_CHILD_BOTS} child bots "
                    f"(+ {SYSTEM_BOT_ID} = {MAX_TOTAL_BOTS} total)"
                )
            if check_write is not None:
                check_write(None, doc.card)
            dest = self.bot_dir(card.bot_id)
            dest.mkdir(parents=True, exist_ok=True)
            dest.chmod(0o700)
            with self._bot_lock(card.bot_id):
                self._persist_settings_first(
                    card.bot_id, replace(doc.card, limits=card.limits)
                )
                self._write_card(card.bot_id, doc.card)
                (dest / "skills").mkdir(exist_ok=True)
                (dest / "sessions").mkdir(exist_ok=True)
        return self.require(card.bot_id)

    def update_card(
        self,
        bot_id: str,
        card: BotCard,
        *,
        model_changed: bool = True,
        check_write: Callable[[BotCard | None, BotCard], None] | None = None,
    ) -> BotCard:
        """Replace the card of an existing bot (bots cannot self-edit —
        callers enforce who may invoke this; see admin tools).

        Everything (re-read, validation, settings persist, card write)
        happens inside the bot lock so a concurrent settings save cannot
        be clobbered. ``model_changed=False`` keeps the freshly loaded
        model for identity-only edits built from a stale snapshot."""
        with self._bot_lock(bot_id):
            current = self.require(bot_id)
            if check_write is not None:
                check_write(current, card)
            if (current.system or bot_id == "thyca") and card.name != current.name:
                raise RegistryError("cannot rename the system bot")
            if card.bot_id != bot_id:
                raise RegistryError("card id must match bot id")
            if current.system and not card.system:
                raise RegistryError("cannot unset system on the Thyca card")
            if not model_changed:
                card = replace(card, model=current.model)
            doc = parse_bot_card(render_bot_card(card), bot_id)
            if not doc.ok or doc.card is None:
                raise RegistryError(f"invalid card: {doc.error}")
            if card.paused != current.paused:
                raise RegistryError("use pause/restore to change paused state")
            self._persist_settings_first(
                bot_id, replace(doc.card, limits=current.limits)
            )
            self._write_card(bot_id, doc.card)
        return self.require(bot_id)

    def update_settings(
        self,
        bot_id: str,
        model: BotModel,
        *,
        limits: BotLimits | object | None = _LIMITS_UNSET,
    ) -> BotCard:
        """Replace one bot's model and optional limits settings (the dedicated edit API).

        Writes ``settings.json`` first, then strips only the frontmatter
        ``model`` key from the card — persona, policies, and unknown
        metadata survive. Never migrates on read; never recreates a
        missing bot (existence is re-checked inside the lock). A strip
        failure raises (the card stays intact, settings stay
        authoritative) instead of returning a silently duplicated 200."""
        with self._bot_lock(bot_id):
            current = self.require(bot_id)
            next_limits = (
                current.limits
                if limits is _LIMITS_UNSET
                else limits
            )
            try:
                write_settings(
                    self.thyca_dir,
                    bot_id,
                    model,
                    limits=next_limits if isinstance(next_limits, BotLimits) else None,
                )
            except SettingsError as exc:
                raise RegistryError(str(exc)) from None
            self._strip_legacy_model(bot_id)
        return self.require(bot_id)

    def _strip_legacy_model(self, bot_id: str) -> None:
        """Drop a stale frontmatter ``model`` key after settings landed.

        Raises on any read/parse/write failure (the card is left intact
        and settings stay authoritative — no rollback, no delete). Never
        follows a symlinked card target."""
        path = self.existing_card_path(bot_id)
        if path is None:
            return
        try:
            if path.is_symlink():
                raise SettingsError("bot settings unavailable")
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise RegistryError("bot settings unavailable") from exc
        try:
            stripped = strip_card_model_text(text)
        except SettingsError as exc:
            raise RegistryError("bot settings unavailable") from exc
        if stripped == text:
            return
        target = self.card_path(bot_id)
        try:
            if target.is_symlink():
                raise SettingsError("bot settings unavailable")
            atomic_write_text(target, stripped, mode=0o600)
        except SettingsError:
            raise
        except OSError as exc:
            raise RegistryError("bot settings unavailable") from exc
        legacy = self.bot_dir(bot_id) / LEGACY_CARD_FILENAME
        try:
            if target != path and legacy.is_file() and not legacy.is_symlink():
                legacy.unlink()
        except OSError:
            pass

    def set_paused(self, bot_id: str, paused: bool) -> BotCard:
        with self._bot_lock(bot_id):
            card = self.require(bot_id)
            if card.system and paused:
                raise RegistryError("the Thyca system bot cannot be paused")
            updated = replace(card, paused=paused)
            self._persist_settings_first(bot_id, updated)
            self._write_card(bot_id, updated)
        return self.require(bot_id)

    def delete(self, bot_id: str) -> None:
        """Remove the bot directory (card + private skills + private conversations).

        Team-promoted memory stays with the team (facade owns entries);
        private memory removal is a separate facade call the admin tool makes.

        Holds the bot lock across require + rmtree so a concurrent
        settings save cannot resurrect the directory; the lock inode
        itself is retained (never unlinked).
        """
        with self._bot_lock(bot_id):
            card = self.require(bot_id)
            if card.system:
                raise RegistryError("the Thyca system bot cannot be deleted")
            shutil.rmtree(self.bot_dir(bot_id))

    def team_index_text(self) -> str:
        """``name — role`` lines for every valid card (CBE-2).

        Injected into every bot's prompt like the skills index, so bots know
        whom to call. Prompt-facing only: long card descriptions stay on
        the card / public API and never ride every prompt. The id is the
        name (folder grammar), so one field serves both.
        """
        lines = []
        for doc in self.list():
            if doc.ok and doc.card is not None and not doc.card.paused:
                lines.append(f"- {doc.card.name} — {doc.card.role}")
            elif not doc.ok:
                lines.append(f"- {(doc.card.bot_id if doc.card else '?')} (TWIN.md invalid: {doc.error})")
        return "\n".join(lines)

    def skill_index_text(self, bot_id: str) -> str:
        """Authorized skill index: private plus shared team skills.

        Thyca sees both global roots (bots/thyca/skills wins) plus every
        team skill for maintenance. Children see own private plus shared
        team skills only; unshared team stays hidden until Thyca shares it.
        Private wins on clash, but an explicit shared path stays readable
        through file tools. Team names filter before metadata loads, and
        linked skill targets never index."""

        proto = SkillStore(self.thyca_dir)
        seen: dict[str, str] = {}
        order: list[str] = []

        def _link_disallowed(entry: Path) -> bool:
            try:
                if entry.is_symlink():
                    return True
                md = entry / "SKILL.md"
                try:
                    st = md.lstat()
                except FileNotFoundError:
                    return False
                except OSError:
                    return True

                if not _stat.S_ISREG(st.st_mode):
                    return True
                if st.st_nlink != 1:
                    return True
                try:
                    if md.is_symlink():
                        return True
                except OSError:
                    return True
                return False
            except OSError:
                return True

        def _emit(metas: list) -> None:
            for meta in metas:
                if meta.name in seen:
                    continue
                order.append(meta.name)
                if meta.ok:
                    description = meta.description
                    if len(description) > 256:
                        description = description[:256].rstrip() + "…"
                    seen[meta.name] = f"- {meta.name} — {description}"
                else:
                    seen[meta.name] = f"- {meta.name} (SKILL.md invalid: {meta.error})"

        def _metas_for(path: Path, names: set[str] | None) -> list:
            if not path.is_dir() or path.is_symlink():
                return []
            entries: list[Path] = []
            try:
                for entry in path.iterdir():
                    try:
                        if not entry.is_dir() or entry.is_symlink():
                            continue
                    except OSError:
                        continue
                    if names is not None and entry.name not in names:
                        continue
                    if _link_disallowed(entry):
                        continue
                    entries.append(entry)
            except OSError:
                return []

            metas: list = []
            for entry in entries:
                md_path = entry / "SKILL.md"
                try:
                    md_path.lstat()
                except FileNotFoundError:
                    metas.append(SkillMeta(
                        entry.name, "", md_path, ok=False,
                        error="missing SKILL.md"))
                    continue
                except OSError:
                    continue
                try:
                    text = _sharing.read_skill_checked(self.thyca_dir, md_path)
                except UnicodeDecodeError as exc:
                    metas.append(SkillMeta(
                        entry.name, "", md_path, ok=False,
                        error=f"unreadable: {exc}"))
                    continue
                except ValueError as exc:
                    msg = str(exc).lower()
                    if any(k in msg for k in (
                        "symlink", "hardlink", "hardlinked",
                        "not a regular file", "not a regular",
                        "escapes root", "invalid skill",
                        "skill directory", "skill target",
                        "cannot open",
                    )):
                        continue
                    metas.append(SkillMeta(
                        entry.name, "", md_path, ok=False,
                        error=f"unreadable: {exc}"))
                    continue
                except OSError as exc:
                    metas.append(SkillMeta(
                        entry.name, "", md_path, ok=False,
                        error=f"unreadable: {exc}"))
                    continue
                metas.append(proto.meta_from_text(entry, text))
            metas.sort(key=lambda meta: meta.name)
            return metas

        if bot_id == "thyca":
            global_root = self.thyca_dir / "skills"
            thyca_private = self.bot_dir("thyca") / "skills"
            for path in (thyca_private, global_root):
                _emit(_metas_for(path, None))
            _emit(_metas_for(self.team_skills_root, None))
            return "\n".join(seen[name] for name in order)
        private = self.bot_dir(bot_id) / "skills"
        _emit(_metas_for(private, None))
        try:
            shared = load_shared_names(self.thyca_dir)
        except SharingCorrupt as exc:
            diag = f"- (sharing state invalid: {exc})"
            base = "\n".join(seen[name] for name in order)
            return f"{base}\n{diag}" if base else diag
        _emit(_metas_for(self.team_skills_root, shared))
        return "\n".join(seen[name] for name in order)

    def public_list(self) -> list[dict]:
        """GET /api/bots payload: public card fields + derived status."""
        out = []
        for doc in self.list():
            if not doc.ok or doc.card is None:
                continue
            card = doc.card
            out.append(
                {
                    "id": card.bot_id,
                    "name": card.name,
                    "role": card.role,
                    "description": card.description,
                    "tint": card.tint,
                    "avatar": effective_avatar(card),
                    "status": "paused" if card.paused else "active",
                    "system": card.system,
                    "model": (
                        {"id": card.model.id, "thinking": card.model.thinking}
                        if card.model is not None else None
                    ),
                    "bash": card.bash,
                    "skills": list(card.skills),
                    "schedule": card.schedule,
                }
            )
        return out

    def _ensure_team_skill_defaults(self) -> None:
        if not _PACKAGED_TEAM_SKILLS.is_dir():
            return
        for packaged in sorted(_PACKAGED_TEAM_SKILLS.iterdir()):
            template = packaged / "SKILL.md"
            if not packaged.is_dir() or not template.is_file():
                continue
            target = self.team_skills_root / packaged.name / "SKILL.md"
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(template, target)
            target.chmod(0o600)
