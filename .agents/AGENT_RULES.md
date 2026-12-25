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
- ActiveMemory chỉ `thyca/memories/active.py`: `SOUL`/`USER`/`IDENTITY` full inject; daily tail `hotTailKB`. Archive/L2 là `archived.py` + `archive_store.py` + `chunk.py` (schema v10). Facade/`memory_*` thuộc Tools. Không `MEMORY.md`. `write`/`edit` không được ghi dưới `~/.thyca`; file ngày chỉ do các tool `memory_note` / `memory_task` / `memory_forget` ghi.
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
- Planet page theme (`thyca/webui/ui/share/theme.js`, `share/base.css`): one OKLCH recipe, `AgentTheme.themeOf(hex, mode)`, turns the planet colour of the highlighted bot into the 13 page roles on `:root` (`--sky`, `--sheet`, `--raised`, `--bubble`, `--chip`, `--line`, `--ink`, `--label`, `--muted`, `--name`, `--edge`, `--fill`, `--press`), for light and dark mode. With nobody highlighted, and in group chats, the page wears thyca's Sun; the values written in `base.css` are exactly the Sun's. Every text pair keeps at least 4.5:1 for all ten planets in both modes; never tune one planet by hand. On the chat page a new colour spreads from the chosen character (`#dawn`). `data-ornaments="on|off"` shows or hides the dotted path behind the bar. No raw `#hex` literals outside `base.css`. Typography uses `Thyca Sans` for chat copy, composer, tabs, and bot labels; `Thyca Serif` for `h1`/`h2`.
- Character bar (`share/dock.js`, `#dock`): one bar on top of every page carries every bot in a stable order; no side wings, rails, or drawers. The chosen bot is only bigger, with its name and role under it; the others turn to look at it, and bots in an exchange look at each other. In an open group its members are the bigger ones and the speaker is the biggest. A click opens the DM on the chat page and filters the page elsewhere; a click on the chosen bot plays its scene, or clears the filter elsewhere. Phones use the same bar: a finger slides along it and opens the bot under it. `#team-open` opens the team panel (`share/team.js`, `#team-dialog`): one card per bot and group with pin, details, jump-to-group, and new group; from 1181px up to three group chips stand under that button on the chat page. `#work-open` mirrors it on the other side (`share/work.js`, `#work-dialog`): the open tasks, the one schedule, and the latest closed tasks of the bot whose DM is open; from 1181px up to three lines stand under it, narrower screens show the number of open tasks, groups and other pages show nothing. Only `loadWork` reads `GET /api/bots/<id>/work`: a task belongs to a bot by its owners (`belongs_to`); saved and live tasks join by `memory_task_id` only, never by title, and then the saved status decides, so a live task whose saved task is closed counts as closed. `#menu-open` opens the menu popover: the pages, the vault, dark mode, idle shows, and the version stamp `thyca v0.90.0.dev0` (also on the vault gate). Planet Studio opens from Profile `#open-studio`.
- Characters (`thyca/webui/ui/share/avatars/planets/*.js`, `planet-cat.js`, `avatars.js`, `idle.js`, `studio.js`): ten 2.5D cat planets (`sun`..`pluto`) drawn as pure SVG by one engine (`Planet25D.mount`) on one shared frame loop; no images, no libraries, no second (flat) set. The three sizes `hero`, `compact`, `mini` keep the same face proportions. Rings (`thyca.ring.<id>`), permanent moons (`thyca.moons.<id>`), 11 work states, and 14 scenes (`scenes.js`, `director.js`) that play on the bar with free bots only (`idleEligible`): by themselves when it is calm (`autoComic`), or when the chosen bot is clicked; real work stops a scene at once. All winds, storms, and dust follow one logic (`wind.js`, `weather.js`). A character moves only while it is on the screen and motion is on; in the team panel only the card under the pointer moves. A2A traffic only turns heads (`setPeerExchange`), no wave projectiles. Group cards line members up from the Sun outwards with no orbit lines (max 5 + `+N`), and a bot is in one place at a time: empty seats while the group is closed, an away pill on the member's own card while it is open. Per-bot model/thinking/limits live inside Profile (`GET/POST /api/bots/<id>/settings`, `TWIN.md` stays model-free). Root Thyca remains protected from rename/deletion.
- On the bar, size alone marks the chosen bot; a team card marks it with the border of its own button. Do not reintroduce an SVG selected halo, a dashed ring, a frame, a spotlight, or a shadow under the feet.
- Each team card wears the theme of its own bot; the page (messages, exchange-group bars, mention popup, composer) wears the theme of the highlighted bot. Status badges retain semantic colors. Charts use the checked `--series-*` colours; a bot in a chart keeps its planet colour.
- Root assistant messages with `kind: "message"`, a trace ID, and no parent span are direct replies and stay visible. Nested traced message traffic may collapse into the inter-bot disclosure.
- Verify chat/avatar/theme changes with `uv run pytest -q tests/test_team_frontend.py tests/test_webui_theme.py tests/test_webui_format.py`. When the drawing, the bar, the team panel, or the scenes change, also run `tests/test_webui_planets_e2e.py`. When streaming or replay changes, also run `tests/test_webui_live_rounds.py`, `tests/test_webui_live_recovery.py`, and `tests/test_webui_stream.py`.
- UI acceptance does not authorize a Git commit or push. Preserve unrelated working-tree changes.
