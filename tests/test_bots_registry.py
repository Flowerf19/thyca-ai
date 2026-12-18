"""BE-1: TWIN.md card parsing/validation + BotRegistry + Thyca seed."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from thyca.bots.card import BotCard, parse_bot_card, render_bot_card
from thyca.bots.registry import (
    MAX_CHILD_BOTS,
    MAX_TOTAL_BOTS,
    BotRegistry,
    RegistryError,
)

VALID = """---
name: coder
role: Coder
description: Writes code carefully.
tint: accent
version: 1
model:
  id: default
skills: []
tools: []
hidden_tools: []
bash: ask
memory:
  read: true
  write: true
schedule: null
---

# Coder persona
You write code.
"""


def test_parse_valid_card() -> None:
    doc = parse_bot_card(VALID, "coder")
    assert doc.ok and doc.card is not None
    assert doc.card.name == "coder"
    assert doc.card.role == "Coder"
    assert doc.card.bash == "ask"
    assert doc.card.memory.write is True
    assert doc.card.persona.strip().startswith("# Coder persona")


def test_parse_display_name_is_independent_from_folder_id() -> None:
    doc = parse_bot_card(
        VALID.replace("name: coder", "name: 'Trợ lý viết code'"), "coder"
    )
    assert doc.ok and doc.card is not None
    assert doc.card.bot_id == "coder"
    assert doc.card.name == "Trợ lý viết code"


def test_parse_rejects_invalid_display_names() -> None:
    valid = parse_bot_card(VALID, "coder").card
    assert valid is not None
    for name in ("", "   ", "x" * 121, "two\nlines", "bad\x01name"):
        doc = parse_bot_card(render_bot_card(replace(valid, name=name)), "coder")
        assert not doc.ok, repr(name)


def test_parse_rejects_invalid_folder_ids() -> None:
    for bad in ("../etc", "has space", "x" * 65, "UPPER"):
        doc = parse_bot_card(VALID, bad)
        assert not doc.ok, bad


def test_parse_rejects_hex_tint_and_bad_bash() -> None:
    doc = parse_bot_card(VALID.replace("tint: accent", "tint: '#ff0000'"), "coder")
    assert not doc.ok
    doc = parse_bot_card(VALID.replace("bash: ask", "bash: always"), "coder")
    assert not doc.ok
    assert "bash" in doc.error


def test_parse_requires_role_and_description() -> None:
    doc = parse_bot_card(VALID.replace("role: Coder", "role: ''"), "coder")
    assert not doc.ok
    doc = parse_bot_card(VALID.replace("description: Writes code carefully.", ""), "coder")
    assert not doc.ok


def test_render_round_trip() -> None:
    doc = parse_bot_card(VALID, "coder")
    assert doc.ok and doc.card is not None
    doc2 = parse_bot_card(render_bot_card(doc.card), "coder")
    assert doc2.ok and doc2.card == doc.card


def test_registry_seeds_thyca_system_card(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    card = registry.ensure_thyca()
    assert card.bot_id == "thyca"
    assert card.system is True
    assert (tmp_path / "bots" / "thyca" / "TWIN.md").is_file()


def test_registry_create_pause_restore_delete(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    card = BotCard(bot_id="coder", name="coder", role="Coder",
                   description="Writes code.", persona="You code.")
    created = registry.create(card)
    assert created.bot_id == "coder"
    with pytest.raises(RegistryError):
        registry.create(card)
    paused = registry.set_paused("coder", True)
    assert paused.paused is True
    assert "coder" not in registry.team_index_text()
    registry.set_paused("coder", False)
    assert "coder" in registry.team_index_text()
    renamed = registry.update_card("coder", replace(card, name="code-helper"))
    assert renamed.bot_id == "coder"
    assert renamed.name == "code-helper"
    assert registry.list()[0].card.bot_id == "coder"
    registry.delete("coder")
    assert not registry.exists("coder")


def test_registry_protects_system_bot(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    with pytest.raises(RegistryError):
        registry.delete("thyca")
    with pytest.raises(RegistryError):
        registry.set_paused("thyca", True)

    card = registry.require("thyca")
    with pytest.raises(RegistryError, match="cannot rename"):
        registry.update_card("thyca", replace(card, name="Thyca trợ lý"))
    assert registry.require("thyca") == card

    updated = registry.update_card(
        "thyca", replace(card, description="Updated system description."),
    )
    assert updated.name == card.name
    assert updated.system is True
    assert updated.description == "Updated system description."


def test_registry_team_index_and_public_list(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    index = registry.team_index_text()
    assert "thyca" in index
    public = registry.public_list()
    assert public[0]["id"] == "thyca"
    assert public[0]["status"] == "active"
    assert set(public[0]) == {
        "id", "name", "role", "description", "tint", "avatar", "status", "system",
        "model", "bash", "skills", "schedule",
    }
    assert public[0]["avatar"] == "sun"


def test_registry_skill_index_private_wins(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    private = tmp_path / "bots" / "thyca" / "skills" / "mine"
    private.mkdir(parents=True)
    (private / "SKILL.md").write_text(
        "---\nname: mine\ndescription: private copy\n---\nbody\n", encoding="utf-8")
    team = tmp_path / "skills-team" / "mine"
    team.mkdir(parents=True)
    (team / "SKILL.md").write_text(
        "---\nname: mine\ndescription: team copy\n---\nbody\n", encoding="utf-8")
    index = registry.skill_index_text("thyca")
    assert "private copy" in index
    assert "team copy" not in index


def test_legacy_bot_md_card_stays_readable(tmp_path: Path) -> None:
    folder = tmp_path / "bots" / "coder"
    folder.mkdir(parents=True)
    (folder / "BOT.md").write_text(VALID, encoding="utf-8")
    registry = BotRegistry(tmp_path)
    doc = registry.get("coder")
    assert doc.ok and doc.card is not None
    assert doc.card.bot_id == "coder"
    assert registry.exists("coder")


def test_update_card_migrates_legacy_bot_md_to_twin_md(tmp_path: Path) -> None:
    folder = tmp_path / "bots" / "coder"
    folder.mkdir(parents=True)
    (folder / "BOT.md").write_text(VALID, encoding="utf-8")
    registry = BotRegistry(tmp_path)
    card = registry.require("coder")
    registry.update_card("coder", card)
    assert (folder / "TWIN.md").is_file()
    assert not (folder / "BOT.md").exists(), "legacy copy must not linger"
    assert registry.require("coder").role == "Coder"


def test_registry_enforces_solar_system_nine_child_bot_limit(tmp_path: Path) -> None:
    assert MAX_CHILD_BOTS == 9
    assert MAX_TOTAL_BOTS == 10
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()
    planets = [
        "mercury", "venus", "earth", "mars",
        "jupiter", "saturn", "uranus", "neptune", "pluto",
    ]
    for planet in planets:
        registry.create(
            BotCard(
                bot_id=planet,
                name=planet,
                role="Planet",
                description=f"{planet} bot.",
                persona="You orbit the sun.",
            )
        )
    assert registry.child_bot_count() == MAX_CHILD_BOTS
    assert len(registry.public_list()) == MAX_TOTAL_BOTS

    registry.set_paused("pluto", True)
    assert registry.child_bot_count() == MAX_CHILD_BOTS

    overflow = BotCard(
        bot_id="ceres",
        name="ceres",
        role="Dwarf",
        description="Extra bot beyond Solar System cap.",
        persona="Extra.",
    )
    with pytest.raises(RegistryError, match="bot limit reached"):
        registry.create(overflow)
    assert not registry.exists("ceres")

    registry.delete("pluto")
    assert registry.child_bot_count() == MAX_CHILD_BOTS - 1
    created = registry.create(overflow)
    assert created.bot_id == "ceres"
    assert registry.child_bot_count() == MAX_CHILD_BOTS


def test_child_bot_count_ignores_invalid_names_and_symlink_cards(tmp_path: Path) -> None:
    registry = BotRegistry(tmp_path)
    registry.ensure_thyca()

    invalid_dir = tmp_path / "bots" / "INVALID_UPPER"
    invalid_dir.mkdir(parents=True)
    (invalid_dir / "TWIN.md").write_text(VALID, encoding="utf-8")

    real_file = tmp_path / "outside.md"
    real_file.write_text(VALID, encoding="utf-8")
    symlink_dir = tmp_path / "bots" / "linkbot"
    symlink_dir.mkdir(parents=True)
    (symlink_dir / "TWIN.md").symlink_to(real_file)

    assert registry.child_bot_count() == 0


def test_registry_reads_outdated_disk_avatar_without_mutating_card(tmp_path: Path) -> None:
    thyca_dir = tmp_path / "bots" / "thyca"
    thyca_dir.mkdir(parents=True)
    thyca_raw = (
        "---\n"
        "name: thyca\n"
        "role: Quản lý đội bot\n"
        "description: Bot quản lý.\n"
        "tint: accent\n"
        "avatar: star\n"
        "version: 1\n"
        "bash: ask\n"
        "memory:\n"
        "  read: true\n"
        "  write: true\n"
        "schedule: null\n"
        "system: true\n"
        "---\n\n# Thyca\n"
    )
    (thyca_dir / "TWIN.md").write_text(thyca_raw, encoding="utf-8")

    coder_dir = tmp_path / "bots" / "coder"
    coder_dir.mkdir(parents=True)
    coder_raw = VALID.replace("tint: accent", "tint: accent\navatar: hollow")
    (coder_dir / "TWIN.md").write_text(coder_raw, encoding="utf-8")

    bad_dir = tmp_path / "bots" / "broken"
    bad_dir.mkdir(parents=True)
    (bad_dir / "TWIN.md").write_text(
        VALID.replace("name: coder", "name: broken").replace("tint: accent", "tint: accent\navatar: 123"),
        encoding="utf-8",
    )

    registry = BotRegistry(tmp_path)
    card = registry.ensure_thyca()
    assert card.bot_id == "thyca"
    assert card.avatar is None
    assert (thyca_dir / "TWIN.md").read_text(encoding="utf-8") == thyca_raw

    by_id = {row["id"]: row for row in registry.public_list()}
    assert by_id["thyca"]["avatar"] == "sun"
    assert by_id["coder"]["avatar"] == "earth"
    assert not registry.get("broken").ok

    strict_doc = parse_bot_card(coder_raw, "coder")
    assert not strict_doc.ok and "invalid avatar" in strict_doc.error
    with pytest.raises(RegistryError, match="invalid avatar"):
        registry.create(
            BotCard(
                bot_id="nova",
                name="Nova",
                role="Helper",
                description="Helps.",
                avatar="star",
            )
        )
