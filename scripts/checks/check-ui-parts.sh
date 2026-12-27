#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
UI_DIR="${1:-$ROOT/thyca/webui/ui}"

python3 - "$UI_DIR" <<'PY'
import re
import sys
from pathlib import Path

LOOKS = {
    ".field input": "field.css", ".field select": "field.css", ".select-box": "field.css",
    ".secret-field": "secret-field.css", ".fold>summary": "fold.css",
    ".primary-action": "button.css", ".quiet-button": "button.css", ".icon-button": "button.css",
    ".status": "status.css", ".status-line": "status.css", ".page-status": "status.css",
    ".hint": "note.css", ".empty-note": "note.css", ".tag": "tag.css", ".paper-card": "card.css",
    ".notice": "notice.css",
}
STEPS = {"--r-xs": 6, "--r-sm": 10, "--r-md": 14, "--r-lg": 18, "--r-xl": 22, "--r-2xl": 26, "--r-full": 999}
ALLOWED_RADII = {f"var({token})" for token in STEPS} | {"0", "50%", "inherit"}


def suggested_step(value: str) -> str:
    m = re.fullmatch(r"(\d+(?:\.\d+)?)px", value)
    if not m:
        return "var(--r-md)"
    px = float(m.group(1))
    limits = (8, "--r-xs"), (11, "--r-sm"), (15, "--r-md"), (20, "--r-lg"), (22, "--r-xl"), (26, "--r-2xl")
    for limit, token in limits:
        if px <= limit:
            return f"var({token})"
    return "var(--r-full)"


def line_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def check_css(path: Path, rel: str, text: str, findings: list[str]) -> None:
    clean = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    for rule in re.finditer(r"([^{}]+)\{([^{}]*)\}", clean):
        selectors = rule.group(1)
        for one in re.split(r",(?![^(]*\))", selectors):
            selector = one.strip()
            if selector in LOOKS and rel != f"share/ui/{LOOKS[selector]}":
                pos = rule.start(1) + selectors.index(one)
                home = f"share/ui/{LOOKS[selector]}"
                findings.append(
                    f"FAIL: {rel}:{line_at(clean, pos)}: selector {selector} outside {home} "
                    f"(root cause: a shared part look is written only in its own file; "
                    f"fix: remove {selector} here and place the part with its classes instead of styling it)"
                )
    for decl in re.finditer(r"\bborder(?:-[a-z]+)*-radius\s*:\s*([^;}]+)", clean):
        value = decl.group(1).strip()
        if not re.search(r"\s", value) and value not in ALLOWED_RADII:
            pos = decl.start(1)
            findings.append(
                f"FAIL: {rel}:{line_at(clean, pos)}: corner {value} outside the radius scale "
                f"(root cause: one-value corners must be a scale step, 0, 50% or inherit; "
                f"fix: change border-radius value {value} to {suggested_step(value)})"
            )


def check_markup(path: Path, rel: str, text: str, findings: list[str]) -> None:
    for m in re.finditer(r"<select\b", text):
        if not re.search(r'<span class="select-box">\s*$', text[:m.start()]):
            findings.append(
                f"FAIL: {rel}:{line_at(text, m.start())}: bare <select without shared arrow "
                f"(root cause: a select must directly follow the shared select-box wrapper; "
                f'fix: put <span class="select-box"> immediately before <select and add the chevron svg after </select>)'
            )
    for m in re.finditer(r'<input\b[^>]*type=["\']password["\']', text):
        if not re.search(r'<div class="secret-field">\s*$', text[:m.start()]):
            findings.append(
                f"FAIL: {rel}:{line_at(text, m.start())}: password input outside secret-field "
                f"(root cause: a password input must directly follow the shared secret-field wrapper with its show button; "
                f'fix: wrap in <div class="secret-field"><input type="password" ...><button type="button" data-secret-toggle aria-pressed="false">Hiện</button></div>)'
            )


def main() -> int:
    ui = Path(sys.argv[1]).resolve()
    findings: list[str] = []
    for path in sorted(ui.rglob("*")):
        if "vendor" in path.parts or not path.is_file():
            continue
        if path.suffix not in (".css", ".html", ".js"):
            continue
        rel = path.relative_to(ui).as_posix()
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".css":
            check_css(path, rel, text, findings)
        else:
            check_markup(path, rel, text, findings)
    if findings:
        for line in findings:
            print(line, file=sys.stderr)
        return 1
    print(f"OK: ui parts stay in share/ui, corners use the scale, selects and passwords use their wrappers ({ui})")
    return 0


sys.exit(main())
PY
