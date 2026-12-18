"""CLI — subcommands (serve, stop, update, seed, version, help), REPL, and one-shot -p."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import TextIO

from thyca import __version__
from thyca.agents.think import LLMPort
from thyca.app.chat_ui import ChatUi
from thyca.app.turn_options import InvalidTurnOption
from thyca.bots.registry import RegistryError
from thyca.configs import GUIDE_NAME, ConfigError, ensure_thyca_dir, load, write_config_guide
from thyca.conversations.runtime import ConversationError
from thyca.llms.llm_base import LLMError
from thyca.memories.facade import MemoryFacade
from thyca.vault import VaultAuthError, VaultError, VaultService

_COMMANDS = ("serve", "stop", "update", "seed", "version", "help")

_ROOT_EPILOG = """\
commands:
  serve         start WebUI server in the background (127.0.0.1:19502)
  stop          stop the background WebUI server
  update        upgrade thyca-ai via uv
  seed          create default ~/.thyca files if missing
  version       show version and exit
  help [cmd]    show help for thyca or a specific command

examples:
  thyca serve                   start WebUI in the background
  thyca serve --foreground      run WebUI attached to terminal
  thyca stop                    stop background WebUI
  thyca update                  upgrade thyca-ai to latest version
  thyca -p "your question"      one-shot chat with default bot
  thyca                         interactive chat (REPL)"""


class _CliParser(argparse.ArgumentParser):
    def __init__(
        self,
        *args,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
        **kwargs,
    ) -> None:
        self._out = stdout
        self._err = stderr
        super().__init__(*args, **kwargs)

    def _print_message(self, message: str, file=None) -> None:
        if not message:
            return
        if file is sys.stderr and self._err is not None:
            target = self._err
        elif file is sys.stdout and self._out is not None:
            target = self._out
        elif file is None and self._err is not None:
            target = self._err
        else:
            target = file or sys.stderr
        target.write(message)


def _find_uv() -> str | None:
    found = shutil.which("uv")
    if found:
        return found
    candidate = Path.home() / ".local" / "bin" / "uv"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    return None


def _has_fileno(stream: object) -> bool:
    fileno = getattr(stream, "fileno", None)
    if not callable(fileno):
        return False
    try:
        fileno()
    except (OSError, ValueError):
        return False
    return True


def build_parser(
    command: str | None = None,
    *,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> argparse.ArgumentParser:
    if command is None:
        parser = _CliParser(
            prog="thyca",
            usage="%(prog)s [command] [options]",
            description="Thyca — personal terminal & WebUI harness",
            epilog=_ROOT_EPILOG,
            formatter_class=argparse.RawDescriptionHelpFormatter,
            stdout=stdout,
            stderr=stderr,
        )
        parser.add_argument("-V", "--version", action="store_true", help="show version and exit")
        parser.add_argument(
            "-p", "--print", dest="print_mode", action="store_true", help="one-shot print mode"
        )
        parser.add_argument("--bot", type=str, default=None, help="bot id for its DM (default thyca)")
        parser.add_argument("--group", type=str, default=None, help="group id (group-<hex32>)")
        parser.add_argument("--model", type=str, default=None, help="override model for this request")
        parser.add_argument(
            "--debug", action="store_true", help="print prompt/conversation diagnostics on stderr"
        )
        parser.add_argument("prompt", nargs="*", help="prompt for -p mode")
        return parser
    if command == "serve":
        parser = _CliParser(
            prog="thyca serve",
            description="Start the loopback WebUI server (background by default).",
            stdout=stdout,
            stderr=stderr,
        )
        parser.add_argument(
            "--port", type=int, default=19502, help="port on 127.0.0.1 (default 19502)"
        )
        parser.add_argument(
            "-f",
            "--foreground",
            action="store_true",
            help="run attached to the terminal instead of detaching",
        )
        return parser
    if command == "stop":
        return _CliParser(
            prog="thyca stop",
            description="Stop the background WebUI server.",
            stdout=stdout,
            stderr=stderr,
        )
    if command == "update":
        parser = _CliParser(
            prog="thyca update",
            description="Upgrade the installed thyca-ai tool via uv.",
            stdout=stdout,
            stderr=stderr,
        )
        parser.add_argument(
            "--reinstall",
            action="store_true",
            help="reinstall all packages during upgrade",
        )
        return parser
    if command == "seed":
        return _CliParser(
            prog="thyca seed",
            description="Seed ~/.thyca defaults (copy-if-missing) and exit.",
            stdout=stdout,
            stderr=stderr,
        )
    if command == "version":
        return _CliParser(
            prog="thyca version",
            description="Show thyca version and exit.",
            stdout=stdout,
            stderr=stderr,
        )
    if command == "help":
        parser = _CliParser(
            prog="thyca help",
            description="Show help for thyca or a specific command.",
            stdout=stdout,
            stderr=stderr,
        )
        parser.add_argument("command", nargs="?", help=f"command name ({', '.join(_COMMANDS)})")
        return parser
    raise ValueError(f"unknown command: {command}")


class Cli:
    def __init__(
        self,
        *,
        thyca_dir: Path | None = None,
        connect: LLMPort | None = None,
        stdin=None,
        stdout=None,
        stderr=None,
        secret_prompt: Callable[[str], str] | None = None,
        update_runner: Callable[[list[str]], int] | None = None,
    ) -> None:
        self._thyca_dir = thyca_dir
        self._connect = connect
        self._stdin = stdin if stdin is not None else sys.stdin
        self._stdout = stdout if stdout is not None else sys.stdout
        self._stderr = stderr if stderr is not None else sys.stderr
        self._secret_prompt = secret_prompt
        self._update_runner = update_runner

    def _is_interactive(self) -> bool:
        if self._secret_prompt is not None:
            return True
        isatty = getattr(self._stdin, "isatty", None)
        return bool(callable(isatty) and isatty())

    def _prompt_secret(self, prompt: str) -> str:
        if self._secret_prompt is not None:
            return self._secret_prompt(prompt)
        return getpass.getpass(prompt, stream=self._stderr)

    def _unlock_cli_vault(self, vault: VaultService, ui: ChatUi) -> bool:
        vault.ensure_initialized()
        env_pass = os.environ.get("THYCA_VAULT_PASSPHRASE")
        if env_pass:
            try:
                vault.unlock(env_pass)
                return True
            except VaultError as exc:
                ui.error(f"Vault unlock failed: {exc}")
                return False
        if not self._is_interactive():
            return True
        status = vault.status()
        prompt_text = (
            "Vault passphrase (default 'thyca'): "
            if status.is_default_passphrase
            else "Vault passphrase: "
        )
        for _ in range(3):
            try:
                candidate = self._prompt_secret(prompt_text)
            except (EOFError, KeyboardInterrupt):
                return False
            if not candidate:
                ui.error("Vault passphrase cannot be empty")
                continue
            try:
                vault.unlock(candidate)
                return True
            except VaultAuthError:
                ui.error("Invalid vault passphrase")
            except VaultError as exc:
                ui.error(f"Vault unlock failed: {exc}")
                return False
        ui.error("Vault unlock failed after 3 attempts")
        return False

    def _cli_key_prompt(
        self,
        *,
        bot_id: str,
        key_id: str,
        label: str,
        reason: str,
        targets: tuple[str, ...],
    ) -> dict[str, object] | None:
        print(
            f"[Key Box] {bot_id} requests {label} ({key_id}) "
            f"for {', '.join(targets)} — {reason}",
            file=self._stderr,
            flush=True,
        )
        try:
            raw = self._prompt_secret(f"Enter secret for {key_id} (blank to deny): ")
        except (EOFError, KeyboardInterrupt):
            return {"denied": True}
        if not raw:
            return {"denied": True}
        return {"value": raw, "storage": "vault", "ttl_mode": "persistent"}

    def _parse(
        self, command: str | None, argv: list[str]
    ) -> tuple[argparse.Namespace | None, int | None]:
        parser = build_parser(command, stdout=self._stdout, stderr=self._stderr)
        try:
            return parser.parse_args(argv), None
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
            return None, code

    def main(self, argv: list[str] | None = None) -> int:
        raw_argv = list(sys.argv[1:] if argv is None else argv)
        ui = ChatUi(self._stdout, self._stderr, color=False)
        if raw_argv and raw_argv[0] in _COMMANDS:
            cmd = raw_argv[0]
            args, exit_code = self._parse(cmd, raw_argv[1:])
            if exit_code is not None or args is None:
                return exit_code if exit_code is not None else 2
            if cmd == "help":
                return self._help(args.command, ui)
            if cmd == "version":
                print(f"thyca {__version__}", file=self._stdout)
                return 0
            if cmd == "seed":
                return self._seed()
            if cmd == "stop":
                return self._stop()
            if cmd == "update":
                return self._update(reinstall=args.reinstall)
            if args.port < 1 or args.port > 65535:
                ui.error("--port must be 1..65535")
                return 2
            return self._serve(args.port, daemon=not args.foreground)

        args, exit_code = self._parse(None, raw_argv)
        if exit_code is not None or args is None:
            return exit_code if exit_code is not None else 2
        if args.version:
            print(f"thyca {__version__}", file=self._stdout)
            return 0
        if args.bot and args.group:
            ui.error("--bot and --group are mutually exclusive")
            return 2
        if args.prompt and not args.print_mode:
            ui.error("prompt requires -p (run 'thyca help' for commands)")
            return 2
        if args.print_mode and not args.prompt:
            ui.error("-p requires a prompt")
            return 2
        if args.model is not None and not args.model.strip():
            ui.error("--model must be non-empty")
            return 2
        try:
            return asyncio.run(self._run(args))
        except KeyboardInterrupt:
            print(file=self._stdout)
            return 0

    async def _run(self, args: argparse.Namespace) -> int:
        from thyca.app.chat_app import ChatApp  # noqa: PLC0415 -- reason: lazy CLI startup

        root = self._thyca_dir if self._thyca_dir is not None else Path.home() / ".thyca"
        ui = ChatUi(self._stdout, self._stderr)
        vault = VaultService(root)
        if not self._unlock_cli_vault(vault, ui):
            return 1
        try:
            cfg = load(root / "config.json", vault=vault)
        except ConfigError as exc:
            ui.error(str(exc))
            return 1

        app = None
        try:
            app = ChatApp(root, cfg, connect=self._connect, stderr=self._stderr, vault=vault)
            if self._is_interactive() and not vault.is_locked():
                app._admin_deps.cli_key_prompt = self._cli_key_prompt
            if args.group:
                app.get_payload(args.group)
                conversation_id = args.group
                label = f"group {args.group}"
            else:
                bot_id = args.bot or "thyca"
                conversation_id = app.bot_dm(bot_id)["conversation_id"]
                label = f"dm {bot_id}"
            model = args.model.strip() if args.model else None
            banner_cfg = replace(cfg, defaultModel=model) if model else cfg
            provider = banner_cfg.effective_provider()
            target_pid = banner_cfg.provider_id_for(banner_cfg.defaultModel)
            if (
                self._connect is None
                and vault.is_locked()
                and not provider.apiKey
                and vault.provider_key_presence().get(target_pid, False)
            ):
                ui.error(
                    "Vault is locked. Set THYCA_VAULT_PASSPHRASE or run interactively to unlock."
                )
                return 1

            def diagnostics(report: dict) -> None:
                system = report["system"]
                ui.debug(
                    f"conversation={label} model={report['model']} "
                    f"provider={report['provider']} baseUrl={report['base_url']} "
                    f"identity={'</identity>' in system} soul={'</role>' in system} "
                    f"user={'</user>' in system} tools={len(report['tools'])} "
                    f"system_chars={len(system)}"
                )

            async def turn(text: str) -> str:
                detail = await asyncio.to_thread(
                    app.turn,
                    conversation_id,
                    text,
                    model=model,
                    diagnostic_sink=diagnostics if args.debug else None,
                )
                return detail["reply"]

            if args.print_mode:
                return await self._oneshot(" ".join(args.prompt), turn, ui)
            ui.banner(label, provider.model)
            return await self._repl(turn, ui)
        except (ConfigError, LLMError, ConversationError, InvalidTurnOption, RegistryError) as exc:
            ui.error(str(exc))
            return 1
        finally:
            if app is not None:
                await asyncio.to_thread(app.shutdown)

    def _seed(self) -> int:
        from thyca.memories.active import ActiveMemory, ActiveMemoryError  # noqa: PLC0415 -- reason: lazy CLI startup
        from thyca.skills import SkillStore  # noqa: PLC0415 -- reason: lazy CLI startup

        ui = ChatUi(self._stdout, self._stderr, color=False)
        try:
            root = ensure_thyca_dir()
            ActiveMemory().ensure_files()
            SkillStore().ensure_defaults()
            write_config_guide()
        except (ConfigError, ActiveMemoryError, OSError) as exc:
            ui.error(f"seed failed: {exc}")
            return 1
        print(
            f"seeded {root} (SOUL.md, IDENTITY.md, USER.md, skills, {GUIDE_NAME}; existing files kept)",
            file=self._stdout,
        )
        return 0

    def _help(self, command: str | None, ui: ChatUi) -> int:
        if command is not None and command not in _COMMANDS:
            ui.error(f"unknown command: {command} (available: {', '.join(_COMMANDS)})")
            return 2
        parser = build_parser(command, stdout=self._stdout, stderr=self._stderr)
        parser.print_help(self._stdout)
        return 0

    def _run_update_cmd(self, cmd: list[str], ui: ChatUi) -> int:
        if self._update_runner is not None:
            return self._update_runner(cmd)
        stdout = self._stdout if _has_fileno(self._stdout) else subprocess.PIPE
        stderr = self._stderr if _has_fileno(self._stderr) else subprocess.PIPE
        try:
            proc = subprocess.run(cmd, check=False, stdout=stdout, stderr=stderr, text=True)
        except OSError as exc:
            ui.error(f"update failed: {exc}")
            return 1
        if stdout is subprocess.PIPE and proc.stdout:
            print(proc.stdout, end="", file=self._stdout)
        if stderr is subprocess.PIPE and proc.stderr:
            print(proc.stderr, end="", file=self._stderr)
        return proc.returncode

    def _update(self, *, reinstall: bool = False) -> int:
        from thyca.serve.daemon import running_pid  # noqa: PLC0415 -- reason: lazy CLI startup

        ui = ChatUi(self._stdout, self._stderr, color=False)
        uv_bin = _find_uv()
        if uv_bin is None:
            ui.error("uv not found on PATH; install uv or re-run install.sh")
            return 1
        cmd = [uv_bin, "tool", "upgrade"]
        if reinstall:
            cmd.append("--reinstall")
        cmd.append("thyca-ai")
        code = self._run_update_cmd(cmd, ui)
        if code != 0:
            return code
        root = self._thyca_dir if self._thyca_dir is not None else Path.home() / ".thyca"
        pid = running_pid(root)
        if pid is not None:
            print(
                f"server is running (pid {pid}); restart with 'thyca stop && thyca serve'",
                file=self._stdout,
            )
        return 0

    def _stop(self) -> int:
        from thyca.serve import ServeError  # noqa: PLC0415 -- reason: lazy CLI startup
        from thyca.serve.daemon import stop_daemon  # noqa: PLC0415 -- reason: lazy CLI startup

        root = self._thyca_dir if self._thyca_dir is not None else Path.home() / ".thyca"
        ui = ChatUi(self._stdout, self._stderr, color=False)
        try:
            pid = stop_daemon(root)
        except ServeError as exc:
            ui.error(str(exc))
            return 1
        print(f"stopped {pid}", file=self._stdout)
        return 0

    def _serve(self, port: int, *, daemon: bool = True) -> int:
        from thyca.app.chat_app import ChatApp  # noqa: PLC0415 -- reason: lazy CLI startup
        from thyca.serve import ServeError, default_webui, run  # noqa: PLC0415 -- reason: lazy CLI startup
        from thyca.serve.daemon import (  # noqa: PLC0415 -- reason: lazy CLI startup
            claim_server_lock,
            daemonize,
            log_file,
            running_pid,
        )

        root = self._thyca_dir if self._thyca_dir is not None else Path.home() / ".thyca"
        ui = ChatUi(self._stdout, self._stderr, color=False)
        vault = VaultService(root)
        vault.ensure_initialized()
        try:
            cfg = load(root / "config.json", vault=vault)
        except ConfigError as exc:
            ui.error(str(exc))
            return 1
        if daemon:
            def announce() -> None:
                print(f"http://127.0.0.1:{port}/", file=self._stdout, flush=True)
                print(f"log {log_file(root)}", file=self._stdout, flush=True)

            try:
                daemonize(root, before_fork=announce)
            except ServeError as exc:
                ui.error(str(exc))
                return 1
        else:
            try:
                existing = running_pid(root)
                if existing is not None:
                    raise ServeError(f"already running (pid {existing})")
                _lock_fd = claim_server_lock(root)
            except ServeError as exc:
                ui.error(str(exc))
                return 1
        try:
            chat_app = ChatApp(root, cfg, connect=self._connect, stderr=self._stderr)
            run(
                host="127.0.0.1",
                port=port,
                webui=default_webui(),
                facade=MemoryFacade(root, timezone_name=cfg.timeline.timezone),
                chat=chat_app,
                stdout=self._stdout,
                config_file=root / "config.json",
                vault=getattr(chat_app, "vault", vault),
            )
        except (ServeError, RegistryError, OSError) as exc:
            ui.error(str(exc))
            return 1
        return 0

    async def _oneshot(self, prompt: str, turn, ui: ChatUi) -> int:
        try:
            print(await turn(prompt), file=self._stdout)
            return 0
        except (LLMError, ConfigError, ConversationError, InvalidTurnOption) as exc:
            ui.error(str(exc))
            return 1

    async def _repl(self, turn, ui: ChatUi) -> int:
        while True:
            ui.prompt()
            line = self._stdin.readline()
            if line == "":
                ui.goodbye()
                return 0
            text = line.strip()
            if not text:
                continue
            try:
                ui.assistant(await turn(text))
            except (LLMError, ConfigError, ConversationError, InvalidTurnOption) as exc:
                ui.error(str(exc))


def main(argv: list[str] | None = None) -> int:
    return Cli().main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
