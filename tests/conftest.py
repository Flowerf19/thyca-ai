from __future__ import annotations

import functools
import os
import shutil
import subprocess
from pathlib import Path

import pytest

_FLATPAK_CHROMIUM_IDS = ("com.google.Chrome", "org.chromium.Chromium")


def _probe_launch(binary: str) -> tuple[bool, str]:
    try:
        result = subprocess.run(
            [binary, "--version"],
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    if result.returncode == 0:
        return True, ""
    detail = " | ".join(
        line.strip()
        for line in (result.stderr or result.stdout or "").splitlines()
        if line.strip()
    )
    return False, detail or f"exit code {result.returncode}"


@functools.lru_cache(maxsize=1)
def _chromium_probe() -> tuple[str | None, str | None, str | None]:
    blocked: tuple[str, str] | None = None
    env_bin = os.environ.get("THYCA_CHROME")
    if env_bin:
        ok, detail = _probe_launch(env_bin)
        if ok:
            return env_bin, None, None
        return (
            None,
            env_bin,
            f"THYCA_CHROME={env_bin} exists/configured but failed to launch ({detail}); "
            "re-run outside the sandbox (host shell) or fix THYCA_CHROME",
        )
    seen: set[str] = set()
    candidates: list[str] = []
    for name in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        *_FLATPAK_CHROMIUM_IDS,
    ):
        found = shutil.which(name)
        if found and found not in seen:
            seen.add(found)
            candidates.append(found)
    home = Path.home()
    for base in (home / ".local/share/flatpak/exports/bin", Path("/var/lib/flatpak/exports/bin")):
        for app_id in _FLATPAK_CHROMIUM_IDS:
            candidate = base / app_id
            path_str = str(candidate)
            if path_str not in seen and candidate.is_file() and os.access(candidate, os.X_OK):
                seen.add(path_str)
                candidates.append(path_str)
    for binary in candidates:
        ok, detail = _probe_launch(binary)
        if ok:
            return binary, None, None
        if blocked is None:
            blocked = (binary, detail)
    if blocked is not None:
        binary, detail = blocked
        return (
            None,
            binary,
            f"Chrome/Chromium IS installed at {binary} but launch was blocked in this environment "
            f"({detail}) — do not treat as missing; re-run Chromium CDP tests outside the sandbox "
            "(host shell / BypassSandbox) or set THYCA_CHROME to a non-Flatpak binary",
        )
    return (
        None,
        None,
        "No Chrome/Chromium binary found in THYCA_CHROME, PATH, or Flatpak exports",
    )


def chromium_binary() -> str | None:
    return _chromium_probe()[0]


def chromium_skip_reason(purpose: str) -> str:
    _, _, reason = _chromium_probe()
    return f"{purpose}: {reason}" if reason else purpose


def pytest_terminal_summary(terminalreporter) -> None:
    binary, blocked_path, reason = _chromium_probe()
    if binary is None and blocked_path and terminalreporter.stats.get("skipped"):
        terminalreporter.write_line(f"WARNING (Chromium CDP): {reason}", yellow=True)


def chromium_env(chrome: str) -> dict[str, str]:
    if "flatpak" in chrome:
        return dict(os.environ)
    return dict(os.environ, HOME="/tmp/sandbox-home")


def cleanup_chromium_profile(chrome: str, user_data: Path) -> None:
    if "flatpak" not in chrome:
        return
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
    if not runtime_dir:
        return
    try:
        rel = user_data.resolve().relative_to(Path("/tmp").resolve())
    except ValueError:
        return
    flatpak_tmp = Path(runtime_dir) / ".flatpak" / Path(chrome).name / "tmp" / rel
    if flatpak_tmp.exists():
        shutil.rmtree(flatpak_tmp, ignore_errors=True)


@pytest.fixture(scope="session")
def node() -> str:
    binary = shutil.which("node")
    if not binary:
        pytest.skip("node binary not found")
    return binary
