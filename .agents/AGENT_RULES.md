# Agent rules (project-specific)

Shared workflow policies (Inverted Trust Pyramid, permissions, clean cutover, comment ban, missing business rules, skill routing, and Verification Artifacts) live in global agent rules. This file records only Thyca-specific decisions and constraints.

## Release status — explicit user decision

- Thyca hiện là **development**, phiên bản `0.90.0.dev0` (số `0.90.0` do user xác nhận, không tự sửa thành số khác).
- Giữ hậu tố `.devN` theo chuẩn Python; không tự bỏ `dev`, chuyển sang beta/RC/stable, hoặc coi bản dev là release chính thức. Chỉ thay giai đoạn phát hành khi user yêu cầu rõ ràng.
- Khi đổi version, đồng bộ `pyproject.toml`, `thyca/__init__.py`, `uv.lock`, `README.md`, và `.agents/` (được kiểm tra tự động bởi `scripts/checks/check-tier1.sh`).

## CHANGELOG — viết cho người dùng

`CHANGELOG.md` (“Có gì mới”) là ghi chú sản phẩm, không phải nhật ký kỹ thuật.

- Viết những gì người dùng thấy hoặc làm được khác đi: lỗi hết, hành vi mới, chỗ cần chú ý khi dùng.
- Ngắn, tiếng Việt dễ đọc. Một ý một bullet.
- Không viết kiểu dev: tên class/hàm/file/module, API nội bộ, biến môi trường, số test passed/skipped, `git diff --check`, commit hash, “kiểm chứng…”, hay câu “đây là bản dev / chưa phải beta” (trạng thái phát hành chỉ nằm ở rule này và README).
- Không nhét refactor thuần nội bộ trừ khi người dùng phải biết (ví dụ đổi lệnh, đổi cấu hình, mất tương thích).

## Project Architecture & Safety Constraints

- Mọi kế hoạch đã xong được lưu dưới `.agents/plans/done/`. Không đọc plan đã lưu như hướng dẫn hiện hành; nguồn chuẩn là `FEATURE_MAP.md`, `PROJECT_CONTEXT.md`, và mã hiện tại.
- L2 hybrid thuộc v1. Đọc `.agents/decisions/2026-08-15-l2-hybrid-v1.md` trước khi đổi memory contract.
- Conversation runtime là 4-class SOLID trong `thyca/conversations/runtime/`: `ConversationRuntime` / `ConversationStore` / `ConversationCompactor` / `ConversationManager` (+ `wire.py` payload contract). Không shim `thyca/session.py` hay alias `Session*`.
- ActiveMemory chỉ `thyca/memories/active.py`: `SOUL`/`USER`/`IDENTITY` full inject; daily tail `hotTailKB`. Archive/L2 là `archived.py` + `archive_store.py` + `chunk.py` (schema v10). Facade/`memory_*` thuộc Tools. Không `MEMORY.md`. `write`/`edit` không được ghi dưới `~/.thyca`; `memory_remember` là writer duy nhất cho memory files.
- Serve chỉ loopback (`127.0.0.1` / `::1` / `localhost`). API không trả secret, path nội bộ, hay stack trace.
- Không chạm `~/.thyca` thật khi chạy test hoặc root cô lập (`ensure_default(target)` ghi guide cạnh `target.parent`).
- Linux là target. Code và identifier tiếng Anh; giao tiếp theo ngôn ngữ user.
- Secret chỉ lưu trong két mã hóa ngoài Git (`~/.thyca/secrets.db`, mode `0600`, DEK chỉ sống trong RAM) hoặc biến môi trường dự phòng (`apiKeyEnv`); cấm `auth.json` ở mã runtime.
- Layout backend (enforced by `scripts/checks/check-tier1.sh`): `thyca/{agents,app,bots,configs,conversations,core,llms,memories,platform,seeds,serve,skills,tools,vault,webui}/` — cấm file lẻ top-level (trừ `__init__.py`/`__main__.py`) và cấm shim. `core/` và `platform/` là leaf (stdlib-only, không import `thyca.*` khác). `vault/` không import `app/`/`serve/` và không truy cập `os.environ`. `serve/` không import runtime `app/` ở mức module (chỉ `TYPE_CHECKING` + lazy).

## Tier 1 & Tier 2 Verification

- **Tier 1 (0 errors required):** `bash scripts/checks/check-tier1.sh` (gồm `ruff check .`, `node --check`, boundary + version sync, `scripts/checks/check-no-weakened-tests.sh`, `scripts/checks/check-comment-ban.sh`, `git diff --check`).
- **Tier 2:** chạy test liên quan (hoặc `uv run pytest -q` cho full gate) + kiểm chứng runtime thật, xuất bundle vào `.agents/artifacts/manifest.md` và kiểm tra bằng `bash scripts/checks/check-artifacts.sh`.
- Kiểm thử trình duyệt WebUI dùng helper chung `chromium_binary()` trong `tests/conftest.py` (`THYCA_CHROME`, `google-chrome`, `chromium`, `chromium-browser`).

## Accepted WebUI decisions

- Root-only native SPA: `thyca/webui/ui/chat/index.html` is the shared application entry at `/`; six known legacy workspace paths resolve to it, with legacy Trace normalized to Usage, and the router keeps page/filter/fragment state in browser history while the visible URL stays at `/`. Keep independent page factories/workspaces in `thyca/webui/ui/<page>/` and shared shell/router code in `thyca/webui/ui/share/`; do not introduce an iframe or a second application entry. Keep CSS page-scoped; shared global rules belong only in existing shared styles.
- Cozy Observatory theme (`thyca/webui/ui/share/base.css`): clean matte warm ivory light mode (`--bg-outer:#ece7dc`, `--bg-shell:#f7f3ea`, `--surface-workspace:#fcfbf7`, `--ink:#231f1d`, `--forest:#2c597d`) and Warm Charcoal Observatory Ink dark mode (`--bg-outer:#110f0d`, `--bg-shell:#181513`, `--surface-workspace:#201c19`, `--surface-card:#27231f`, `--surface-input:#151210`, `--ink:#ede4d4`, `--forest:#84b1c7`, `--forest-fill:#345f80`) with optional subtle inline SVG `.shell-constellation` accent (`data-ornaments="on|off"`). No raw `#hex` literals outside `base.css`. Typography uses `Thyca Sans` for chat copy, composer, tabs, and bot labels; `Thyca Serif` for `h1`/`h2` and the bottom version stamp.
- Minimal top header and progressive 1 → 2 wings with symmetrical wing footers: no `thyca` logo or Studio trigger in `.site-header` (Solar Studio opens from Profile `#open-studio`); `.header-right` holds a collapsible horizontal cabinet drawer (`#nav-sidebar` sliding inline left of `#nav-toggle` as a 1-row pill box on desktop, switching to a vertical popup menu at `<=850px`). Both bot wing panels (`#chat-sidebar` and `#chat-sidebar-right`) share a clean matte `--surface` container with subtle card surfaces (group cards match bot card height identically), frameless planet stages, `#left-wing-footer` (`thyca` + `v0.90.0.dev0`), and `#theme-toggle` docking symmetrically in `#right-wing-footer` when 2 wings are open (or compactly in `#left-wing-footer` when the right wing is hidden) so center `.workspace` stays full-height.
- Solar System avatar system (`thyca/webui/ui/share/avatars/solar/*.js`, `avatars.js`, `idle.js`, `studio.js`): 10 flat matte 2D hand-drawn cat-eared celestial bodies (`sun`..`pluto`), planetary rings (`thyca.ring.<id>`), 360° permanent moons (`thyca.moons.<id>`), 11 work states, 20 Stage 3 astronomy signatures, 17 idle-gated Stage 4 comic interactions (`idleEligible`, keeping Earth's special `earth/satellite-ping` `radio-ping` wave), and per-bot peer-exchange gaze (`setPeerExchange` + `setGazeTarget` — no A2A wave projectiles; communicating peers look toward the hub bot's position while a multi-peer hub defaults to looking at 1 locked peer). Group cards render an ecliptic straight horizontal lineup ordered from Sun with no orbit lines (max 5 priority members + `+N` badge) while preserving 1-bot-1-place presence (`away-orbit-svg` + `away-pill`). Per-bot model/thinking/limits live inside Profile (`GET/POST /api/bots/<id>/settings`, `TWIN.md` stays model-free). Root Thyca remains protected from rename/deletion.
- The sidebar button owns selected styling. Do not reintroduce an SVG selected halo or dashed ring.
- Sidebar cards, avatars, and rails keep each bot's planet tint; chat messages, exchange-group bars, mention popup, and composer use neutral default theme colors for readability. Status badges retain semantic colors.
- Root assistant messages with `kind: "message"`, a trace ID, and no parent span are direct replies and stay visible. Nested traced message traffic may collapse into the inter-bot disclosure.
- Verify chat/avatar/theme changes with `uv run pytest -q tests/test_team_frontend.py tests/test_webui_theme.py tests/test_webui_format.py`. When streaming or replay changes, also run `tests/test_webui_live_rounds.py`, `tests/test_webui_live_recovery.py`, and `tests/test_webui_stream.py`.
- UI acceptance does not authorize a Git commit or push. Preserve unrelated working-tree changes.
