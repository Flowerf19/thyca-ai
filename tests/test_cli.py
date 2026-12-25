from __future__ import annotations

import os
from dataclasses import dataclass, field
from io import StringIO
from pathlib import Path

import pytest
from seeded_config import seeded_config

from thyca.app.cli import Cli
from thyca.configs import save
from thyca.core.protocol import Message
from thyca.llms.llm_base import ChatReply


@dataclass
class FakeLLM:
    reply: ChatReply
    requests: list[list[Message]] = field(default_factory=list)
    schemas: list[list[dict] | None] = field(default_factory=list)
    model: str | None = None

    async def chat(self, messages: list[Message], tools: list | None = None) -> ChatReply:
        self.requests.append(list(messages))
        self.schemas.append(tools)
        return self.reply


def _cli(tmp_path: Path, connect) -> tuple[Cli, StringIO, StringIO]:
    out = StringIO()
    err = StringIO()
    if not (tmp_path / "config.json").exists():
        save(seeded_config(), tmp_path / "config.json")
    cli = Cli(
        thyca_dir=tmp_path,
        connect=connect,
        stdout=out,
        stderr=err,
    )
    return cli, out, err


def test_cli_reports_config_error_without_traceback(tmp_path: Path) -> None:
    (tmp_path / "config.json").write_text("not json", encoding="utf-8")
    cli, _out, err = _cli(tmp_path, FakeLLM(ChatReply(content="unused")))
    assert cli.main(["serve", "--foreground", "--port", "19599"]) == 1
    assert "Traceback" not in err.getvalue()
    assert "config" in err.getvalue().lower()


def test_serve_reports_registry_error_without_traceback(tmp_path: Path) -> None:
    thyca_dir = tmp_path / "bots" / "thyca"
    thyca_dir.mkdir(parents=True)
    (thyca_dir / "TWIN.md").write_text("---\nname: [broken\n---\n", encoding="utf-8")

    out, err = StringIO(), StringIO()
    cli = Cli(thyca_dir=tmp_path, stdout=out, stderr=err)
    code = cli.main(["serve", "--foreground", "--port", "19599"])
    assert code == 1
    assert "Thyca system card invalid" in err.getvalue()
    assert "Traceback" not in err.getvalue()


def test_help_and_version_commands(tmp_path: Path) -> None:
    cli, out, err = _cli(tmp_path, FakeLLM(ChatReply(content="unused")))
    assert cli.main(["help"]) == 0
    assert err.getvalue() == ""
    text = out.getvalue()
    for word in ("serve", "stop", "update", "seed", "version", "help"):
        assert word in text

    out.seek(0)
    out.truncate(0)
    assert cli.main(["--help"]) == 0
    assert "thyca serve" in out.getvalue()

    out.seek(0)
    out.truncate(0)
    assert cli.main(["help", "serve"]) == 0
    assert "--foreground" in out.getvalue()
    assert "--port" in out.getvalue()

    out.seek(0)
    out.truncate(0)
    assert cli.main(["help", "nope"]) == 2
    assert "unknown command: nope" in err.getvalue()

    err.seek(0)
    err.truncate(0)
    for argv in (["version"], ["--version"], ["-V"]):
        out.seek(0)
        out.truncate(0)
        assert cli.main(argv) == 0
        assert out.getvalue().strip().startswith("thyca ")
        assert err.getvalue() == ""


def test_update_command_invokes_uv_and_reports_running_server(
    tmp_path: Path, monkeypatch
) -> None:
    seen: list[list[str]] = []
    monkeypatch.setattr("thyca.app.cli._find_uv", lambda: "/usr/bin/uv")
    out, err = StringIO(), StringIO()
    cli = Cli(
        thyca_dir=tmp_path,
        stdout=out,
        stderr=err,
        update_runner=lambda cmd: (seen.append(cmd), 0)[1],
    )
    assert cli.main(["update"]) == 0
    assert seen == [["/usr/bin/uv", "tool", "upgrade", "thyca-ai"]]
    assert err.getvalue() == ""
    assert "restart" not in out.getvalue()

    (tmp_path / "serve.pid").write_text(f"{os.getpid()}\n", encoding="utf-8")
    assert cli.main(["update", "--reinstall"]) == 0
    assert seen[-1] == ["/usr/bin/uv", "tool", "upgrade", "--reinstall", "thyca-ai"]
    assert "thyca stop && thyca serve" in out.getvalue()


def test_update_command_errors_when_uv_missing_or_fails(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("thyca.app.cli._find_uv", lambda: None)
    out, err = StringIO(), StringIO()
    cli = Cli(thyca_dir=tmp_path, stdout=out, stderr=err)
    assert cli.main(["update"]) == 1
    assert "uv not found" in err.getvalue()

    monkeypatch.setattr("thyca.app.cli._find_uv", lambda: "/usr/bin/uv")
    out2, err2 = StringIO(), StringIO()
    failing_cli = Cli(
        thyca_dir=tmp_path,
        stdout=out2,
        stderr=err2,
        update_runner=lambda _cmd: 7,
    )
    assert failing_cli.main(["update"]) == 7


def test_seed_subcommand_creates_defaults_in_isolated_home(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    out, err = StringIO(), StringIO()
    cli = Cli(stdout=out, stderr=err)
    assert cli.main(["seed"]) == 0
    assert err.getvalue() == ""
    assert "seeded" in out.getvalue()
    assert (tmp_path / ".thyca" / "SOUL.md").is_file()
    assert (tmp_path / ".thyca" / "read_before_config.md").is_file()


@pytest.mark.parametrize(
    "legacy_argv",
    [
        ["--serve"],
        ["--daemon"],
        ["--stop"],
        ["--seed"],
        ["-p", "hi"],
        ["--print", "hi"],
        ["--bot", "thyca"],
        ["--group", "x"],
        ["--model", "m"],
        ["--debug"],
        ["hello"],
    ],
)
def test_legacy_cli_flags_are_rejected(tmp_path: Path, legacy_argv: list[str]) -> None:
    cli, _out, err = _cli(tmp_path, FakeLLM(ChatReply(content="unused")))
    assert cli.main(legacy_argv) == 2
    assert "unrecognized arguments" in err.getvalue()


def test_bare_command_shows_the_help_and_touches_nothing(tmp_path: Path) -> None:
    root = tmp_path / "home"
    out, err, helped = StringIO(), StringIO(), StringIO()
    assert Cli(thyca_dir=root, stdout=out, stderr=err).main([]) == 0
    assert Cli(thyca_dir=root, stdout=helped, stderr=err).main(["help"]) == 0
    assert out.getvalue() == helped.getvalue() != ""
    assert err.getvalue() == ""
    assert not root.exists()
    for word in ("-p", "--bot", "--group", "--model", "--debug", "REPL", "chat"):
        assert word not in out.getvalue()
