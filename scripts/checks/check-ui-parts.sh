#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
UI_DIR="${1:-$ROOT/thyca/webui/ui}"

python3 - "$UI_DIR" <<'PY'
import re
import sys
from pathlib import Path

PART_FILES = {
    "field": "field.css", "select-box": "field.css", "inline-field": "field.css", "checkbox-row": "field.css",
    "secret-field": "secret-field.css",
    "fold": "fold.css", "fold-title": "fold.css", "fold-note": "fold.css", "fold-body": "fold.css", "fold-foot": "fold.css",
    "primary-action": "button.css", "quiet-button": "button.css", "icon-button": "button.css",
    "status": "status.css", "status-line": "status.css", "page-status": "status.css",
    "hint": "note.css", "empty-note": "note.css",
    "tag": "tag.css", "paper-card": "card.css", "notice": "notice.css",
}
INNER = {
    "field": {"input", "select", "textarea", "span"}, "inline-field": {"input", "select"}, "checkbox-row": {"input"},
    "select-box": {"select", "svg"}, "secret-field": {"input", "button"}, "fold": {"summary"},
}
STEPS = {"--r-xs": 6, "--r-sm": 10, "--r-md": 14, "--r-lg": 18, "--r-xl": 22, "--r-2xl": 26, "--r-full": 999}
ALLOWED_RADII = {f"var({token})" for token in STEPS} | {"0", "0px", "50%", "inherit"}
ARROW_AFTER_SELECT = re.compile(r'\s*<svg\b[^>]*>\s*<use\b[^>]*href\s*=\s*["\']#i-chevron["\']\s*/>\s*</svg>\s*</span>')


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


def blank_lines(comment: re.Match[str]) -> str:
    return "\n" * comment.group(0).count("\n")


def line_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def split_outside(text: str, sep: str) -> list[str]:
    out: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if depth == 0 and (ch == sep if sep != " " else ch.isspace()):
            if buf:
                out.append("".join(buf))
                buf = []
        else:
            buf.append(ch)
    if buf:
        out.append("".join(buf))
    return out


def strip_pseudo_args(selector: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(selector):
        m = re.match(r":(?:not|has)\(", selector[i:])
        if m:
            depth = 0
            k = i + m.end() - 1
            while k < len(selector):
                if selector[k] == "(":
                    depth += 1
                elif selector[k] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            i = k + 1
        else:
            out.append(selector[i])
            i += 1
    return "".join(out)


def compounds(selector: str) -> list[str]:
    out: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in norm_selector(selector):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if depth == 0 and (ch.isspace() or ch in ">+~"):
            if buf:
                out.append("".join(buf))
                buf = []
        else:
            buf.append(ch)
    if buf:
        out.append("".join(buf))
    return out


def norm_selector(selector: str) -> str:
    return re.sub(r"\s*([>+~])\s*", r"\1", re.sub(r"\s+", " ", selector.strip()))


def is_look(props: list[str], placed: bool) -> bool:
    for prop in props:
        if prop.startswith(("background", "border")) or prop in ("color", "box-shadow"):
            return True
        if placed:
            if prop in ("font", "font-family", "font-weight"):
                return True
        elif prop.startswith(("font", "padding")):
            return True
    return False


def check_radius(decl: re.Match[str], text: str, rel: str, findings: list[str]) -> None:
    value = re.sub(r"!important\b", "", decl.group(1), flags=re.I).strip()
    values = split_outside(value, " ")
    if values and len(set(values)) == 1 and values[0] not in ALLOWED_RADII:
        findings.append(
            f"FAIL: {rel}:{line_at(text, decl.start(1))}: corner {value} outside the radius scale "
            f"(root cause: one-value corners must be a scale step, 0, 50% or inherit; "
            f"fix: change border-radius value {value} to {suggested_step(values[0])})"
        )


def check_css(path: Path, rel: str, text: str, findings: list[str]) -> None:
    clean = re.sub(r"/\*.*?\*/", blank_lines, text, flags=re.S)
    for rule in re.finditer(r"([^{}]+)\{([^{}]*)\}", clean):
        selectors = rule.group(1)
        props = [m.group(1).lower() for m in re.finditer(r"(?:^|;)\s*([a-zA-Z-]+)\s*:", rule.group(2))]
        for one in split_outside(selectors, ","):
            selector = one.strip()
            if not selector or "%" in selector or selector.startswith("@"):
                continue
            parts = compounds(selector)
            if not parts:
                continue
            subj = strip_pseudo_args(parts[-1])
            classes = re.findall(r"\.([A-Za-z0-9_-]+)", subj)
            cls = next((c for c in classes if c in PART_FILES), None)
            part_index = len(parts) - 1
            if cls is None:
                tag = re.match(r"^([a-zA-Z]+)", subj)
                if tag and len(parts) >= 2:
                    prev = re.findall(r"\.([A-Za-z0-9_-]+)", strip_pseudo_args(parts[-2]))
                    cls = next((c for c in prev if tag.group(1) in INNER.get(c, ())), None)
                    part_index = len(parts) - 2
            if cls is None:
                continue
            home = f"share/ui/{PART_FILES[cls]}"
            if rel == home or not is_look(props, part_index > 0):
                continue
            ns = norm_selector(selector)
            pos = rule.start(1) + selectors.index(one) + (len(one) - len(one.lstrip()))
            findings.append(
                f"FAIL: {rel}:{line_at(clean, pos)}: selector {ns} outside {home} "
                f"(root cause: a shared part look is written only in its own file; "
                f"fix: remove {ns} here and use a named state from {home} in its markup)"
            )
    for decl in re.finditer(r"\bborder(?:-[a-z]+)*-radius\s*:\s*([^;}\"']+)", clean):
        check_radius(decl, clean, rel, findings)


def check_markup(path: Path, rel: str, text: str, findings: list[str]) -> None:
    for m in re.finditer(r"<select\b", text):
        wm = re.search(r'<span\b[^>]*class\s*=\s*["\']([^"\']*)["\'][^>]*>\s*$', text[:m.start()])
        close = re.search(r"</select\s*>", text[m.end():])
        arrow_ok = bool(close and ARROW_AFTER_SELECT.match(text[m.end() + close.end():]))
        if not (wm and "select-box" in wm.group(1).split() and arrow_ok):
            findings.append(
                f"FAIL: {rel}:{line_at(text, m.start())}: bare <select without shared arrow "
                f"(root cause: a select must sit in a select-box wrapper followed by the shared chevron svg; "
                f'fix: put <span class="select-box"> before <select and <svg ...><use href="#i-chevron"/></svg></span> after </select>)'
            )
    for m in re.finditer(r"<input\b[^>]*>", text):
        if not re.search(r'(?<![\w-])type\s*=\s*(?:"password"|\'password\'|password)(?=[\s/>]|$)', m.group(0), re.I):
            continue
        wm = re.search(r'<div\b[^>]*class\s*=\s*["\']([^"\']*)["\'][^>]*>\s*$', text[:m.start()])
        button_ok = re.match(r'\s*<button\b[^>]*type\s*=\s*["\']?button["\']?[^>]*aria-pressed\s*=', text[m.end():])
        if not (wm and "secret-field" in wm.group(1).split() and button_ok):
            findings.append(
                f"FAIL: {rel}:{line_at(text, m.start())}: password input outside secret-field "
                f"(root cause: a password input must follow the secret-field wrapper and precede its show button; "
                f'fix: wrap in <div class="secret-field"><input type="password" ...><button type="button" data-secret-toggle aria-pressed="false">Hiện</button></div>)'
            )
    for decl in re.finditer(r"\bborder(?:-[a-z]+)*-radius\s*:\s*([^;}\"']+)", text):
        check_radius(decl, text, rel, findings)


def main() -> int:
    ui = Path(sys.argv[1]).resolve()
    if not ui.is_dir():
        print(
            f"FAIL: {ui}: ui folder is missing "
            f"(root cause: the ui parts check needs an existing ui folder; fix: create it or pass the path to the ui folder)",
            file=sys.stderr,
        )
        return 1
    findings: list[str] = []
    css_count = 0
    for path in sorted(ui.rglob("*")):
        if not path.is_file() or path.suffix not in (".css", ".html", ".js"):
            continue
        rel_path = path.relative_to(ui)
        if "vendor" in rel_path.parts:
            continue
        rel = rel_path.as_posix()
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".css":
            css_count += 1
            check_css(path, rel, text, findings)
        else:
            if path.suffix == ".js":
                text = re.sub(r"^[ \t]*/\*.*?\*/", blank_lines, text, flags=re.S | re.M)
                text = "\n".join("" if line.lstrip().startswith("//") else line for line in text.split("\n"))
            else:
                text = re.sub(r"<!--.*?-->", blank_lines, text, flags=re.S)
            check_markup(path, rel, text, findings)
    if css_count == 0:
        print(
            f"FAIL: {ui}: no .css files read "
            f"(root cause: the ui parts check found no style sheets outside vendor; fix: point the check at the ui folder with share/ui)",
            file=sys.stderr,
        )
        return 1
    if findings:
        for line in findings:
            print(line, file=sys.stderr)
        return 1
    print(f"OK: ui parts stay in share/ui, corners use the scale, selects and passwords use their wrappers ({ui})")
    return 0


sys.exit(main())
PY
