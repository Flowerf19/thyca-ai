"""CLI — subcommands (serve, stop, update, seed, version, help)."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from thyca import __version__
from thyca.agents.think import LLMPort
from thyca.bots.registry import RegistryError
from thyca.configs import GUIDE_NAME, ConfigError, ensure_thyca_dir, load, write_config_guide
from thyca.memories.facade import MemoryFacade
from thyca.vault import VaultService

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
  thyca update                  upgrade thyca-ai to latest version"""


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
            description="Thyca — personal WebUI harness",
            epilog=_ROOT_EPILOG,
            formatter_class=argparse.RawDescriptionHelpFormatter,
            stdout=stdout,
            stderr=stderr,
        )
        parser.add_argument("-V", "--version", action="store_true", help="show version and exit")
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
        stdout=None,
        stderr=None,
        update_runner: Callable[[list[str]], int] | None = None,
    ) -> None:
        self._thyca_dir = thyca_dir
        self._connect = connect
        self._stdout = stdout if stdout is not None else sys.stdout
        self._stderr = stderr if stderr is not None else sys.stderr
        self._update_runner = update_runner

    def _error(self, text: str) -> None:
        print(f"thyca: {text}", file=self._stderr)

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
        if raw_argv and raw_argv[0] in _COMMANDS:
            cmd = raw_argv[0]
            args, exit_code = self._parse(cmd, raw_argv[1:])
            if exit_code is not None or args is None:
                return exit_code if exit_code is not None else 2
            if cmd == "help":
                return self._help(args.command)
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
                self._error("--port must be 1..65535")
                return 2
            return self._serve(args.port, daemon=not args.foreground)

        args, exit_code = self._parse(None, raw_argv)
        if exit_code is not None or args is None:
            return exit_code if exit_code is not None else 2
        if args.version:
            print(f"thyca {__version__}", file=self._stdout)
            return 0
        return self._help(None)

    def _seed(self) -> int:
        from thyca.memories.active import ActiveMemory, ActiveMemoryError  # noqa: PLC0415 -- reason: lazy CLI startup
        from thyca.skills import SkillStore  # noqa: PLC0415 -- reason: lazy CLI startup

        try:
            root = ensure_thyca_dir()
            ActiveMemory().ensure_files()
            SkillStore().ensure_defaults()
            write_config_guide()
        except (ConfigError, ActiveMemoryError, OSError) as exc:
            self._error(f"seed failed: {exc}")
            return 1
        print(
            f"seeded {root} (SOUL.md, IDENTITY.md, USER.md, skills, {GUIDE_NAME}; existing files kept)",
            file=self._stdout,
        )
        return 0

    def _help(self, command: str | None) -> int:
        if command is not None and command not in _COMMANDS:
            self._error(f"unknown command: {command} (available: {', '.join(_COMMANDS)})")
            return 2
        parser = build_parser(command, stdout=self._stdout, stderr=self._stderr)
        parser.print_help(self._stdout)
        return 0

    def _run_update_cmd(self, cmd: list[str]) -> int:
        if self._update_runner is not None:
            return self._update_runner(cmd)
        stdout = self._stdout if _has_fileno(self._stdout) else subprocess.PIPE
        stderr = self._stderr if _has_fileno(self._stderr) else subprocess.PIPE
        try:
            proc = subprocess.run(cmd, check=False, stdout=stdout, stderr=stderr, text=True)
        except OSError as exc:
            self._error(f"update failed: {exc}")
            return 1
        if stdout is subprocess.PIPE and proc.stdout:
            print(proc.stdout, end="", file=self._stdout)
        if stderr is subprocess.PIPE and proc.stderr:
            print(proc.stderr, end="", file=self._stderr)
        return proc.returncode

    def _update(self, *, reinstall: bool = False) -> int:
        from thyca.serve.daemon import running_pid  # noqa: PLC0415 -- reason: lazy CLI startup

        uv_bin = _find_uv()
        if uv_bin is None:
            self._error("uv not found on PATH; install uv or re-run install.sh")
            return 1
        cmd = [uv_bin, "tool", "upgrade"]
        if reinstall:
            cmd.append("--reinstall")
        cmd.append("thyca-ai")
        code = self._run_update_cmd(cmd)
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
        try:
            pid = stop_daemon(root)
        except ServeError as exc:
            self._error(str(exc))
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
        vault = VaultService(root)
        vault.ensure_initialized()
        try:
            cfg = load(root / "config.json", vault=vault)
        except ConfigError as exc:
            self._error(str(exc))
            return 1
        if daemon:
            def announce() -> None:
                print(f"http://127.0.0.1:{port}/", file=self._stdout, flush=True)
                print(f"log {log_file(root)}", file=self._stdout, flush=True)

            try:
                daemonize(root, before_fork=announce)
            except ServeError as exc:
                self._error(str(exc))
                return 1
        else:
            try:
                existing = running_pid(root)
                if existing is not None:
                    raise ServeError(f"already running (pid {existing})")
                _lock_fd = claim_server_lock(root)
            except ServeError as exc:
                self._error(str(exc))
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
            self._error(str(exc))
            return 1
        return 0


def main(argv: list[str] | None = None) -> int:
    return Cli().main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
