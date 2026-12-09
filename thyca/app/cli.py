"""CLI — REPL, one-shot -p, conversation flags. TASK-317."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import os
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="thyca", description="Thyca — personal terminal harness")
    parser.add_argument("--version", action="store_true", help="show version and exit")
    parser.add_argument("--seed", action="store_true", help="seed ~/.thyca defaults (copy-if-missing) and exit")
    parser.add_argument("-p", "--print", dest="print_mode", action="store_true", help="one-shot print mode")
    parser.add_argument("--bot", type=str, default=None, help="bot id for its DM (default thyca)")
    parser.add_argument("--group", type=str, default=None, help="group id (group-<hex32>)")
    parser.add_argument("--model", type=str, default=None, help="override model for this request")
    parser.add_argument("--debug", action="store_true", help="print prompt/conversation diagnostics on stderr")
    parser.add_argument("--serve", action="store_true", help="serve webui + memory stats on 127.0.0.1")
    parser.add_argument("--daemon", action="store_true", help="detach --serve from the terminal")
    parser.add_argument("--stop", action="store_true", help="stop a background --serve")
    parser.add_argument("--port", type=int, default=19502, help="port for --serve (default 19502)")
    parser.add_argument("prompt", nargs="*", help="prompt for -p mode")
    return parser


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
    ) -> None:
        self._thyca_dir = thyca_dir
        self._connect = connect
        self._stdin = stdin if stdin is not None else sys.stdin
        self._stdout = stdout if stdout is not None else sys.stdout
        self._stderr = stderr if stderr is not None else sys.stderr
        self._secret_prompt = secret_prompt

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

    def main(self, argv: list[str] | None = None) -> int:
        args = build_parser().parse_args(argv)
        ui = ChatUi(self._stdout, self._stderr, color=False)
        if args.version:

            print(f"thyca {__version__}", file=self._stdout)
            return 0
        if args.seed:
            return self._seed()
        if args.bot and args.group:
            ui.error("--bot and --group are mutually exclusive")
            return 2
        if args.serve and (args.print_mode or args.bot or args.group or args.prompt):
            ui.error("--serve cannot combine with -p/--bot/--group/prompt")
            return 2
        if args.daemon and not args.serve:
            ui.error("--daemon requires --serve")
            return 2
        if args.stop and not args.serve:
            ui.error("--stop requires --serve")
            return 2
        if args.daemon and args.stop:
            ui.error("--daemon and --stop are mutually exclusive")
            return 2
        if args.serve:
            if args.port < 1 or args.port > 65535:
                ui.error("--port must be 1..65535")
                return 2
            return self._serve(args.port, daemon=args.daemon, stop=args.stop)
        if args.prompt and not args.print_mode:
            ui.error("prompt requires -p")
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

    def _serve(self, port: int, *, daemon: bool = False, stop: bool = False) -> int:
        from thyca.app.chat_app import ChatApp  # noqa: PLC0415 -- reason: lazy CLI startup
        from thyca.serve import ServeError, default_webui, run  # noqa: PLC0415 -- reason: lazy CLI startup
        from thyca.serve.daemon import (  # noqa: PLC0415 -- reason: lazy CLI startup
            claim_server_lock,
            daemonize,
            log_file,
            running_pid,
            stop_daemon,
        )

        root = self._thyca_dir if self._thyca_dir is not None else Path.home() / ".thyca"
        ui = ChatUi(self._stdout, self._stderr, color=False)
        if stop:
            try:
                pid = stop_daemon(root)
            except ServeError as exc:
                ui.error(str(exc))
                return 1
            print(f"stopped {pid}", file=self._stdout)
            return 0
        vault = VaultService(root)
        vault.ensure_initialized()
        try:
            cfg = load(root / "config.json", vault=vault)
        except ConfigError as exc:
            ui.error(str(exc))
            return 1
        if daemon:
            print(f"http://127.0.0.1:{port}/", file=self._stdout, flush=True)
            print(f"log {log_file(root)}", file=self._stdout, flush=True)
            try:
                daemonize(root)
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
        except ServeError as exc:
            ui.error(str(exc))
            return 1
        except OSError as exc:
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
