from __future__ import annotations

from pathlib import Path

import pytest

from thyca.llms.prompt_manager import PromptManager
from thyca.memories.active import ActiveSnapshot


def _hot(**overrides: str) -> ActiveSnapshot:
    base = {"soul": "soul-text", "user": "user-text", "today": "today-text"}
    base.update(overrides)
    return ActiveSnapshot(**base)


def test_build_order_identity_then_custom_soul() -> None:
    manager = PromptManager()
    text = manager.build(_hot(identity="identity-text"))
    assert text.startswith("<identity>\nidentity-text\n</identity>\n<role>\nsoul-text\n</role>\n")
    assert "<user>\nuser-text\n</user>" in text
    assert text.index("<identity>") < text.index("<role>") < text.index("<user>")
    assert "<memory>" not in text
    assert "\n<today>\n" not in text
    assert manager.live_section(_hot()).startswith("<today>\n")
    assert text.index("<user>") < text.index("<rules>")
    assert "~/.thyca" in text
    assert "mcpServers" in text
    assert "create-skill" in text
    assert "create-mcp-tool" in text
    assert "no sandbox" in text
    assert "Thyca" in manager.template("identity")


def test_live_identity_wins_over_template() -> None:
    text = PromptManager().build(_hot(identity="# Identity\nName: Live\n"))
    assert "Name: Live" in text
    assert "Name: Thyca" not in text


@pytest.mark.parametrize("soul", ["", "# Soul\n", " \n# Soul \n"])
@pytest.mark.parametrize("user", ["", "# User\n", " \n# User \n"])
def test_stub_soul_and_stub_user_inject_nothing(soul: str, user: str) -> None:
    text = PromptManager().build(_hot(soul=soul, user=user))
    assert "<role>" not in text
    assert "</user>" not in text


@pytest.mark.parametrize("identity", ["", "# Identity\n", " \n# Identity \n"])
def test_stub_identity_injects_nothing(identity: str) -> None:
    text = PromptManager().build(_hot(identity=identity))
    assert "<identity>" not in text


def test_build_does_not_inject_previous_day_memory() -> None:
    text = PromptManager().build(_hot())
    assert "<yesterday>" not in text


def test_build_is_deterministic() -> None:
    hot = _hot()
    manager = PromptManager()
    assert manager.build(hot) == manager.build(hot)


def test_context_budget_is_its_own_section_outside_the_system_prompt() -> None:
    manager = PromptManager()
    hot = _hot(context_budget="used=83% state=prepare")
    assert manager.live_section(hot).endswith(
        "<context_budget>\nused=83% state=prepare\n</context_budget>"
    )
    assert manager.build(hot) == manager.build(_hot())
    assert "<context_budget>" not in manager.build(hot)
    assert "<context_budget>" not in manager.live_section(_hot())


@pytest.mark.parametrize("name", ["soul", "identity", "user"])
def test_packaged_profile_templates(name: str) -> None:
    manager = PromptManager()
    template = manager.template(name)
    assert template.startswith(f"# {name.title()}\n")
    assert manager.template(f" {name.upper()} ") == template


@pytest.mark.parametrize("name", ["unknown", "../user", "../../read_before_config", "user.md", "rules"])
def test_unknown_template_is_rejected(name: str) -> None:
    with pytest.raises(ValueError, match="unknown prompt template"):
        PromptManager().template(name)


def test_packaged_persona_is_general_purpose() -> None:
    manager = PromptManager()
    soul = " ".join(manager.template("soul").split())
    identity = " ".join(manager.template("identity").split())
    assert "terminal" not in soul.lower()
    assert "terminal" not in identity.lower()
    assert "Name: Thyca" in identity
    assert "thi ca" in identity
    assert "general-purpose personal assistant" in identity
    assert "Coding is one capability, not your identity" in identity
    assert "identity does not depend on the interface or model" in identity
    assert "limited to the context and tools actually provided" in identity
    assert "Do not assume hidden resources, agents, or permissions" in identity
    assert "Speak the user's language" in soul
    assert "Learn their preferred forms of address" in soul
    assert "do not impose a fixed pronoun style" in soul
    assert "thi ca" not in soul
    assert "memory_remember" not in identity


def test_soul_covers_memory_lifecycle_and_boundaries() -> None:
    soul = " ".join(PromptManager().template("soul").split())
    assert "Recall relevant memory when a request depends on earlier conversations" in soul
    assert "not as a ritual on every turn" in soul
    assert "Try a better-grounded keyword or ask the user" in soul
    assert "Verify current files, systems, or services" in soul
    assert "when the user asks you to remember it" in soul
    assert "only report it saved after a successful write" in soul
    assert "Lasting facts and preferences about the user belong in USER.md" in soul
    assert "belong in daily memory" in soul
    assert "preserve events that were true at the time" in soul
    assert "Do not delete historical notes merely because circumstances changed" in soul
    assert "Never persist credentials or secrets" in soul
    assert "Ask before storing sensitive personal information" in soul
    assert "Change SOUL.md or IDENTITY.md only when the user explicitly requests it" in soul


def test_rules_loaded_from_packaged_file() -> None:
    rules_path = Path(__file__).resolve().parents[1] / "thyca/seeds/prompts/rules.md"
    rules = rules_path.read_text(encoding="utf-8").rstrip("\n")
    manager = PromptManager()
    expected = "\n".join(
        line.split("] ", 1)[1] if line.startswith(("[needs ", "[needs-none ")) else line
        for line in rules.splitlines()
    )
    assert manager.rules_section() == expected
    assert manager.build(_hot()).endswith(f"<rules>\n{expected}\n</rules>")


def test_runtime_guidance_has_one_owner() -> None:
    manager = PromptManager()
    soul = manager.template("soul")
    rules = manager.rules_section()
    assert "Check <skills>" in rules
    assert "<skills>" not in soul
    assert "<today> holds this session's notes for today" in rules
    assert "even if the user has not repeated it" in rules
    assert "Do not search or reread information already present there" in rules
    assert "memory_search also searches today's daily file" in rules
    assert "<open_tasks>" in rules
    assert "<memory_tasks> is background only" in rules
    assert 'memory_search(scope="tasks")' in rules
    assert "memory_note(habit=" in rules
    assert "<today_elsewhere>" in rules
    assert "other/unattributed sessions' notes" in rules
    assert "Never assume the user is still on those topics" in rules
    assert "use read on" not in rules
    assert "lexical" not in rules
    for name in ("recent", "get", "reinforce", "forget"):
        assert f"memory_{name}" not in soul


def test_user_template_has_upkeep_and_empty_profile_sections() -> None:
    user = PromptManager().template("user")
    guidance = " ".join(user.split())
    assert "explicitly shared or confirmed by the user" in guidance
    assert "Do not mistake quoted text or information about other people" in guidance
    assert "Current explicit instructions take precedence over stale entries" in guidance
    assert "Never store credentials or secrets" in guidance
    assert "Obtain consent before adding sensitive personal information" in guidance
    for heading in (
        "Upkeep",
        "Name and forms of address",
        "Language and communication preferences",
        "Stable personal and working context",
        "Preferences and boundaries",
        "Long-term goals and responsibilities",
    ):
        assert f"## {heading}\n" in user
    profile = user[user.index("## Name and forms of address"):]
    assert all(not line.strip() or line.startswith("## ") for line in profile.splitlines())


def test_today_elsewhere_section_rendered_only_when_nonempty() -> None:
    manager = PromptManager()
    without = manager.live_section(_hot())
    assert "<today_elsewhere>\n" not in without
    elsewhere = "- 15:04 — other [2026-09-28#bbbb2222]"
    assert "<today_elsewhere>\n" not in manager.build(_hot(today_elsewhere=elsewhere))
    with_index = manager.live_section(_hot(today_elsewhere=elsewhere))
    assert "<today_elsewhere>\n- 15:04 — other [2026-09-28#bbbb2222]\n</today_elsewhere>" in with_index
    assert with_index.index("<today>") < with_index.index("<today_elsewhere>")
    assert with_index.endswith("</today_elsewhere>")


def test_mcp_status_section_rendered_only_when_nonempty() -> None:
    manager = PromptManager()
    without = manager.build(_hot())
    assert "<mcp_status>" not in without
    with_status = manager.build(_hot(mcp_status="- tavily: RuntimeError: tls failed"))
    assert "<mcp_status>\n- tavily: RuntimeError: tls failed\n</mcp_status>" in with_status
    assert with_status.index("</mcp_status>") < with_status.index("<rules>")


def test_rules_section_rewrites_custom_thyca_dir_and_keeps_default_tilde(tmp_path: Path) -> None:
    default_dir = Path.home() / ".thyca"
    assert "~/.thyca/USER.md" in PromptManager(default_dir).rules_section()

    custom_dir = tmp_path / "isolated_profile"
    custom_dir.mkdir()
    resolved = str(custom_dir.resolve())
    custom_rules = PromptManager(custom_dir).rules_section()
    assert "~/.thyca" not in custom_rules
    for filename in ("SOUL.md", "IDENTITY.md", "USER.md", "config.json", "read_before_config.md"):
        assert f"{resolved}/{filename}" in custom_rules
    built = PromptManager(custom_dir).build(_hot())
    assert "~/.thyca" not in built
    assert f"{resolved}/USER.md" in built
