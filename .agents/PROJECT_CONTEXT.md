# Bối cảnh dự án

Mục tiêu của file này là mô tả trạng thái thật tại HEAD. Mã nguồn, test và `FEATURE_MAP.md` là nguồn sự thật. Kế hoạch và quyết định cũ có thể đã lỗi thời.

## Runtime hiện tại

- Phiên bản: `0.91.0.dev0`. Đồng bộ ở `pyproject.toml`, `thyca/__init__.py`, `uv.lock`, `README.md` và `.agents/`.
- Điểm vào CLI nằm ở `thyca/app/cli.py`. Máy chủ WebUI vòng lặp nội bộ (loopback) nằm ở `thyca/serve/`.
- WebUI là một SPA gốc duy nhất. File vào là `thyca/webui/ui/chat/index.html` tại `/`.
- Sáu đường workspace cũ vẫn mở đúng màn. Đường Trace cũ được chuẩn hóa vào màn Sử dụng (Usage).
- Factory và workspace của từng trang nằm dưới `thyca/webui/ui/<page>/`. Router và mã vỏ dùng chung nằm dưới `thyca/webui/ui/share/`.
- Trạng thái trang, bộ lọc và fragment nằm trong lịch sử trình duyệt. URL nhìn thấy vẫn là `/`.
- Điều hướng trong app phải giữ route và bản nháp đã cache. Điều hướng chỉ bật stylesheet của trang đang mở cộng style markdown dùng chung.
- Không dùng iframe. Không tạo điểm vào app thứ hai.
- Giao diện mang màu của bot đang được chọn: một công thức OKLCH duy nhất (`AgentTheme.themeOf` trong `thyca/webui/ui/share/theme.js`) biến màu hành tinh thành 13 vai màu của trang, cho cả sáng và tối. Không chọn ai, hoặc đang ở nhóm, thì trang mang màu Mặt Trời của thyca.
- Công tắc sáng/tối là một nhật thực (`thyca/webui/ui/share/eclipse/`), có trong menu và ở màn mở khóa két. Nền tối có sao. Bấm lại giữa chừng thì quay ngược lại; bật giảm chuyển động thì đổi ngay. Luật E1–E7 ở `.agents/decisions/2026-12-28-eclipse-switch.md`.
- Trên cùng mọi trang là một thanh nhân vật (`thyca/webui/ui/share/dock.js`) có đủ các bot theo thứ tự cố định. Bot được chọn chỉ to hơn, các bot khác quay sang nhìn; không có khung, ánh sáng hay bóng dưới chân. Bấm một bot để mở chat riêng, hoặc lọc trang theo bot đó; bấm lại bot đang chọn để xem cảnh diễn, hoặc bỏ lọc. Nút `Đội` mở bảng thẻ bot và nhóm (`thyca/webui/ui/share/team.js`); trên máy tính, trang chat có hai cột (`share/side.css`): các nhóm ở bên trái (`#group-side`), việc của bot đang trò chuyện riêng ở bên phải (`#work-side`, `thyca/webui/ui/share/work.js`): việc đang mở, lịch hẹn giờ và việc vừa đóng, đọc từ `GET /api/bots/<id>/work`; màn hình nhỏ mở cùng danh sách việc bằng nút `Việc`. Người dùng đóng, bỏ hoặc mở lại một việc đã lưu qua `POST /api/memory/update` với `status`; nút menu mở danh sách trang, két, giao diện tối, diễn khi rảnh và số phiên bản. Xưởng Hành Tinh mở từ trang Hồ sơ (`#open-studio`). Tên bot đang lọc không lặp lại cạnh tên trang. Trang Sử dụng rộng hết cửa sổ, các trang khác chung một bề rộng. Trên điện thoại, thanh nhân vật trong nhóm chỉ còn thành viên.
- Nhân vật là mười hành tinh mèo 2.5D vẽ bằng SVG thuần (`thyca/webui/ui/share/avatars/planets/*.js`, `planet-cat.js`, `avatars.js`, `idle.js`, `studio.js`): một bộ vẽ, một vòng lặp hình chung, không ảnh, không thư viện, không còn bộ phẳng cũ. Có 11 trạng thái làm việc và 14 cảnh diễn; chỉ bot đang rảnh mới diễn, việc thật ngắt ngay. Trao đổi A2A chỉ làm các bot quay mặt nhìn nhau (`setPeerExchange`). Thẻ nhóm xếp thành viên từ Mặt Trời ra (tối đa 5 + `+N`, không vẽ quỹ đạo), mỗi bot chỉ có mặt ở một nơi.
- Tên hành tinh thống nhất từ backend (`AVATAR_VARIANTS = sun, mercury..pluto` trong `thyca/bots/card.py`) tới frontend. `BotRegistry` giới hạn đội tối đa **9 bot con + `thyca` = 10 tổng** (`MAX_CHILD_BOTS = 9`, `MAX_TOTAL_BOTS = 10`, khóa qua `<root>/bots.lock`, tính cả bot tạm dừng) khớp đủ 10 thiên thể.
- Hộp thoại `#exchange-modal` chỉ hiển thị 3 tin A2A gần nhất ở UI (giữ nguyên dữ liệu backend).
- Lượt gốc và lượt con dùng chung `BotRuntime` qua `ChatApp` và `WorkspaceTurnService`.
- CLI chỉ quản lý máy chủ; mọi lượt trò chuyện đi qua `ChatApp.turn` từ WebUI. Không còn bộ thực thi lượt gốc riêng. Không còn `thyca/app/run_turn.py`.
- Cờ cũ `--session` và `--continue` đã bị gỡ.

## API hội thoại

- DM dùng `/api/bots/<bot_id>/dm/...`.
- Nhóm dùng `/api/groups/<group_id>/...`.
- Danh sách hội thoại dùng `/api/conversations`.
- Mọi yêu cầu tới `/api/sessions*` nhận `404`. Đây là cắt hẳn (hard-cut), không phải chuyển hướng.

## Lưu trữ

### Hội thoại công khai

- Nơi lưu duy nhất là SQLite tại `<root>/conversations.db`.
- Mã nằm ở `thyca/conversations/store/`. Hai cửa ghi là `AdminStore` và `AgentStore`.
- Schema hiện tại là v2 (`SCHEMA_VERSION = 2` trong `thyca/conversations/store/database.py`).
- Cơ sở dữ liệu chạy ở chế độ WAL. Gốc có marker và khóa riêng để chống mở nhầm gốc.
- Không còn lưu hội thoại công khai bằng JSONL. Không có đường chuyển dữ liệu cũ (migration).
- Hàm `require_no_legacy_conversations` trong `thyca/conversations/store/runtime.py` chặn khởi động khi còn `sessions/*.jsonl`. `ChatApp` gọi hàm này lúc dựng app.
- Bốn class điều phối trong `thyca/conversations/runtime/` là `ConversationRuntime`, `ConversationManager`, `ConversationStore`, `ConversationCompactor` (đã cắt sạch, không còn alias `Session*`).

### Lịch sử thực thi canonical

- `WorkspaceStore` quản lý binding bot/cửa sổ và con trỏ.
- Mỗi bot có một `WorkspaceTimeline` canonical duy nhất trong `thyca/bots/timeline.py`.
- File trên đĩa là `bots/<bot>/workspace/timeline.jsonl`.
- Hội thoại công khai là mô hình đọc tổng hợp (aggregate read model). Nó không phải bản ghi thực thi.
- Tin công khai trong nhóm mà bot chưa đọc được lưu thành một dòng trong log của bot đó, ngay trước tin nó trả lời, nên các lượt sau vẫn thấy. Dòng này không được tính là lời user nói với bot (`is_group_reading`). Quy tắc: `.agents/decisions/2026-12-25-group-memory.md`.
- Không còn `room_sessions.json`, timeline bóng (shadow), hay API thăng/giáng cấp (promotion/demotion), chuyển đổi (cutover) và khôi phục (rollback).
- Lịch sử chat giữ tin nhắn của user và câu trả lời tổng hợp của assistant.
- Delta suy nghĩ trực tiếp được stream trong lúc lượt chạy.
- Chi tiết Trace đối chiếu tham chiếu bot/span đáng tin cậy tới sự kiện `message` canonical gốc trong đúng cửa sổ phòng. Chi tiết này loại bản sao `view_reset`. Nhờ vậy chi tiết thực thi còn nguyên sau khi nén (compaction) mà không bị trùng.
- Nén thủ công xử lý từng thành viên phòng độc lập. Việc này chỉ chạy khi bot đó đã có ngữ cảnh canonical.
- Kết quả nén báo từng thành viên dưới khóa `per_bot`. Việc này không tạo binding còn thiếu.
- Việc ghi nhớ nền (`thyca/memories/jobs.py` `transcript_parts`, gọi từ `BackgroundJobsService._flush_bot_memory`) đọc mọi tin mới từ cũ đến mới, mỗi phần tối đa `TRANSCRIPT_PART_MAX_CHARS` ký tự, và lưu con trỏ sau mỗi phần đọc xong. Con trỏ trong `registry.json` là `memory_cursor_ts` + `memory_cursor_digest`, thêm `memory_cursor_offset` khi dừng giữa một tin dài. Một phần lỗi thì lượt quét rảnh không nén; lần sau đọc tiếp từ đó.
- Lượt quét rảnh nén bằng `compact_with_llm` với model của chính bot; đoạn trích theo quy tắc chỉ dùng khi tóm tắt lỗi. Ngưỡng bắt đầu nén tính như đoạn trích. Có lượt chat chờ lease của bot (`WorkspaceRegistry.wanted`) thì việc nền dừng, không ghi gì, để lượt chat chạy trước.

### Thứ tự chọn model hiệu lực

- Ưu tiên cao nhất là giá trị ghi đè tường minh cho thao tác đó.
- Tiếp theo là model trên thẻ bot nếu khác mặc định.
- Cuối cùng là mặc định toàn cục đã cấu hình.
- Đồng hồ ngữ cảnh là số ước tính. Nó bỏ qua các đầu vào chưa biết lúc đọc: văn bản user tiếp theo, lô hộp thư (mailbox) sắp tới và kết quả truy hồi theo truy vấn.

### Cài đặt model theo bot

- File `bots/<id>/settings.json` sở hữu `{"model": {"id", "thinking"}}` và tùy chọn `"limits": {"loopMax", "hotTailKB", "contextTokens", "softTimeoutS"}` (trần ngữ cảnh `32000–1000000`, mặc định `272000`).
- File `TWIN.md` giữ danh tính, persona và chính sách. Ghi canonical không còn khóa `model` trong `TWIN.md`.
- Lúc đọc, hệ thống nạp thẻ từ settings nếu có. Nếu không có, hệ thống quay về model thẻ cũ mà không ghi chuyển đổi.
- Settings hỏng làm bot bị đánh dấu không hợp lệ.
- Trang Hồ sơ từng bot (`?bot=<id>`, `#bot-settings-form` kèm mục `<details id="bot-advanced">` "Nâng cao") là UI cấu hình model, mức suy luận và giới hạn chạy theo bot duy nhất ngoài admin tools; hộp thoại Cài đặt cũ đã bị gỡ và `/ui/settings` định tuyến về Hồ sơ.
- Không có `?bot` thì trang Hồ sơ hiện các file canonical dùng chung. Mỗi bot (kể cả Thyca) có tab riêng.
- Thứ tự lúc chạy lượt: ghi đè model/mức suy luận cho lượt đó, rồi cài đặt đã lưu của bot, rồi mặc định toàn cục. Mức suy luận được kiểm tra theo tập hợp của chính model hiệu lực.
- Bên nhận A2A tự resolve thẻ của mình. Chỉ mức suy luận ghi đè tường minh mới được chuyển tiếp.

## Bố cục gói

- Layout backend là `thyca/{agents,app,bots,configs,conversations,core,llms,memories,platform,seeds,serve,skills,tools,vault,webui}/`.
- Cấm file lẻ ở tầng cao nhất, trừ `__init__.py` và `__main__.py`. Cấm shim.
- `core/` và `platform/` là lá (leaf): chỉ dùng thư viện chuẩn, không import `thyca.*` khác.
- `vault/` không import `app/` hay `serve/` và không đọc/sửa `os.environ`.
- `serve/` không import runtime `app/` ở mức module. Chỉ dùng `TYPE_CHECKING` và import lười (lazy).
- MCP client nằm ở package `thyca/tools/mcp/` (`process`, `catalog`, `manager`). Không còn `thyca/tools/mcp.py`.
- Không còn `thyca/configs/auth.py` (cắt hẳn sang Vault `secrets.db`).
- Mọi ranh giới trên được kiểm tra tự động trong `scripts/checks/check-tier1.sh`.

## Két bí mật (Vault) & MCP theo bot

- Mọi khóa bí mật (Provider API keys + chìa khóa tool/MCP theo bot) nằm trong SQLite mã hóa `<root>/secrets.db` (WAL, mode `0600`) dùng Envelope Encryption 2 lớp (`scrypt` -> `KEK` bọc `DEK` 32B; `AES-256-GCM` + AAD `v1|<scope>|<owner>|<key_id>`).
- `DEK` chỉ sống trong RAM và bị xóa khi khóa két, auto-lock, tắt hoặc khởi động lại; `thyca serve` luôn khởi động ở trạng thái khóa (mật khẩu mặc định `thyca`, đổi trực tiếp trong WebUI bằng re-wrap DEK).
- Mọi chìa khóa bot phân tách rõ **Sở hữu (Owner: `{{key:<key_id>}}`)** và **Được chia sẻ (Shared: `{{key:<owner>/<key_id>}}`, chỉ dùng theo giao tập target, không xem/sửa/chia sẻ lại, thu hồi theo tầng)**. Wildcard `*` không bao giờ cho phép `bash`.
- Agent không bao giờ thấy chuỗi bí mật thô: yêu cầu khóa qua `request_key` (thẻ Key Box trong DM riêng), chia sẻ qua `share_key` (cần người dùng duyệt), truyền handle mờ vào tool để `ToolGateway` tiêm bản sao mới và lọc `[REDACTED:key:...]` ở đầu ra.
- MCP riêng của từng bot nằm tại `bots/<bot_id>/mcp.json` (mode `0600`), cô lập chặt (ẩn và chặn cả `thyca`), tự tắt ngay khi khóa két, thu hồi/hết hạn khóa/grant hoặc xóa bot; bot đề xuất gắn/cập nhật/gỡ qua `propose_mcp` (và xem trạng thái qua `list_mcp`) với thẻ duyệt 1-click `mcp_approval` trong DM (gộp tự động chia sẻ khóa Vault còn thiếu của proposer) lưu đề xuất tại `<root>/mcp_requests.json` (mode `0600`, bị `PathGuard` & `BotPolicy` chặn với mọi bot).

## Duyệt lệnh

- Bot ở `bash: ask` chờ người dùng trước mỗi lệnh chưa được luôn cho phép; Thyca chờ trước khi nâng mức lệnh của một bot. Luật C1-C10: `decisions/2026-12-29-command-approval.md`.
- Thẻ đang mở chỉ nằm trong bộ nhớ (`CommandApprovals` của `ChatApp`), đi theo stream của lượt; tắt app là hủy. Lệnh luôn cho phép nằm ở `bots/<bot_id>/command_rules.json` (mode `0600`), khớp nguyên văn lệnh và thư mục, không bot nào đọc hay sửa.
- Lượt theo lịch và trao đổi riêng từ nhóm không có ai để hỏi: lệnh chưa được luôn cho phép bị từ chối ngay.

## MCP runtime

- Boot: `ChatApp` chỉ `schedule` connect song song; không chờ MCP xong mới mở app.
- Mỗi turn: `_sync_mcp` gọi `sync` (= `schedule` + `settle`), rồi upsert tool specs vào registry.
- Server từng `list_tools` thành công giữ `last_tools` in-memory: reconnect lỗi → stub/`is_error`; đang connect → handler chờ rồi forward.
- Cold fail (chưa có catalog) mới vào `failed_servers()` / `<mcp_status>` trong system prompt. Stub đã cover thì không double-signal.
- `START_TIMEOUT` mặc định 10s mỗi server; `merge_env` giữ biến chứng chỉ TLS thường gặp. Không tự respawn process chết giữa phiên.

## Dữ liệu và an toàn

- User đã cho phép đặt lại (reset) và đã xóa toàn bộ dữ liệu `~/.thyca`. Không kiểm tra, không truy cập và không tạo lại `~/.thyca` trong quá trình phát triển hay chạy test.
- `ensure_default(target)` truyền `target.parent` cho `write_config_guide` nên các root cô lập và test không chạm vào `~/.thyca`.
- Không thêm ví dụ API key vào tài liệu hướng dẫn dự án.
- Giữ nguyên các thay đổi không liên quan trong working tree và artifact untracked của user.
- Bộ nhớ L2 dùng 1 file ngày `memory/YYYY-MM-DD.md` với 3 sổ hành vi tách ở `task_ledger.py` (`Task`), `habits.py` (`Habit`), `other_ledger.py` (`Other`) trong `thyca/memories/`; SQLite derived index ở `thyca/memories/schema.py` (`SCHEMA_VERSION = "10"`, FTS5 unigram + bigram + trigram, không vector). Lá bộ nhớ dùng `memory_id` / `latest_memory_id`.
- Serve chỉ chạy loopback. Không để lộ secret, đường dẫn nội bộ hay stack trace qua API.
- Mọi yêu cầu HTTP qua một chỗ kiểm trước mọi đường (`thyca/serve/request_guard.py`): `Host` phải là `127.0.0.1`/`localhost`/`[::1]` đúng cổng; ngoài `GET`/`HEAD`, `Origin` nếu có phải là chính trang này, và thân phải là `application/json`. Không thêm kiểm tra riêng ở từng route.
- Khóa provider đã lưu chỉ đi tới địa chỉ khác địa chỉ đã lưu khi chính yêu cầu đó có mật khẩu két đúng (`passphrase`); thiếu thì `422 address_needs_passphrase`, sai thì `401 vault_auth_failed`. Khóa gõ mới không cần mật khẩu. Két giữ khóa cùng các địa chỉ của nó, và chỗ duy nhất đưa khóa ra (`api_key()` trong `thyca/configs/providers.py`) kiểm địa chỉ, nên sửa tay `config.json` hay `secrets.db` cũng không đưa khóa đi nơi khác; lượt chat khi đó báo `key_address_changed`. Khi két khóa mà key nằm trong két (và không có biến môi trường), lượt chat báo `vault_locked`; provider chưa có key vẫn là lỗi chung. Bí mật gõ thẳng trong `env` của MCP server theo cùng luật khi `command`/`args` đổi hoặc có biến môi trường mới hay đổi giá trị bên cạnh (`422 command_needs_passphrase`). Luật K1–K5 ở `.agents/decisions/2026-12-25-key-address.md`.
- Dòng thói quen: `thyca/memories/habit_sharing.py` là chỗ duy nhất gỡ, đánh dấu riêng (`<!-- private -->` trong `USER.md` của bot, `"about_user":false` ở mục ngày) hay mở lại; `profile_merge.json` ghi dòng nào của hồ sơ chung đến từ đâu (`links`).
- Những gì bộ nhớ hứa với người dùng (thời hạn, việc có hạn, nhắc giờ, hồ sơ chung, quên) nằm ở `.agents/decisions/2026-12-25-memory-rules.md`; `tests/test_memory_rules.py` kiểm tra từng luật qua app thật. Đổi luật thì đổi bảng đó trước, có lời của user.
- Lượt sắp chạm giới hạn ngữ cảnh: mọi chỗ hỏi "còn vừa không" (`thyca/agents/loop.py`, `thyca/bots/runtime/runner.py`) phải tính cả đoạn `<context_budget>` (`WorkspaceContextBuilder.with_context_budget`), nếu không lượt bị từ chối thay vì được rút gọn.
- `<context_budget>` chỉ được gửi khi ngữ cảnh đầy từ 80% trở lên. Nó không nằm trong system prompt: số của nó đổi mỗi lượt, nên nó đứng cuối cùng trong nhóm phần thay đổi theo lượt (`PromptManager.live_section`: `<today>`, `<today_elsewhere>`, `<open_tasks>`, `<memory_tasks>`, `<recalled>` rồi `<context_budget>`), đặt ở cuối tin user mới nhất chỉ trong bản gửi model (`Assemble.attach_live`, sau khi tin đã được lưu). Nhóm phần này không nằm trong system prompt và không lưu vào lịch sử; dưới 80% chỉ vắng `<context_budget>`, các tin user cũ giữ nguyên nên provider dùng lại được cache. Lời nhắc ghi tiến độ khi xong một việc nằm cố định trong `thyca/seeds/prompts/rules.md` (file này cũng lọc dòng `[needs ...]`/`[needs-none ...]` theo `ActiveSnapshot.tool_names`).
- Guard giữa lượt (`thyca/agents/shrink.py`) rút kết quả cũ trước. Chỉ khi vẫn quá 95% nó mới rút cả 3 vòng cuối, vòng cũ trước, trong một vòng thì chia đều, mỗi kết quả giữ ít nhất 500 ký tự đầu.
- Kết quả bị cắt vì quá 32KB được giữ nguyên văn (tối đa 1MB, đã che secret) dưới id `exec<N>` để đọc lại bằng `tool_read` (app đánh số id từ giờ khởi động, nên id cũ trong lịch sử không trỏ sang kết quả của lần chạy sau); `read` nhận `offset`/`limit` theo dòng.
- Markdown của bộ nhớ vẫn là nguồn sự thật của bộ nhớ. SQLite của bộ nhớ chỉ là mục lục suy ra (derived index).

## Việc còn mở (nói rõ, không giấu)

- Chưa có bên phát hành vòng đời/đặt lại ngoài luồng khởi động cục bộ của `ChatApp`.
- Chưa chốt chính sách giữ/xóa dữ liệu cũ (retention policy) cho SQLite hội thoại.
- Chưa đóng nợ cách ly private qua `bash` và daily prefix vô chủ (`docs/TECH_DEBT.md` mục 10).
- Chưa thiết lập kiểm chứng chất lượng nhà cung cấp thật tự động trong CI (`tests/test_live_memory_agent.py` là opt-in qua `THYCA_LIVE=1`).

## Kiểm chứng và review

- **Tier 1:** `bash scripts/checks/check-tier1.sh` (chạy `ruff check .`, `node --check`, kiểm tra ranh giới + đồng bộ version, `scripts/checks/check-no-weakened-tests.sh`, `scripts/checks/check-comment-ban.sh`, `git diff --check`) và chạy tự động trong `.github/workflows/ci.yml`.
- **Tier 2:** `uv run pytest -q` + kiểm chứng runtime thật (CLI / loopback HTTP / browser CDP khi có Chrome/Chromium qua `chromium_binary()`). Trên máy dùng Flatpak Chrome (`com.google.Chrome`), sandbox sẽ chặn `bwrap`/D-Bus nên `conftest.py` in cảnh báo `WARNING (Chromium CDP)` chỉ rõ Chrome đã cài nhưng bị chặn — cần chạy lại các test CDP (`tests/test_webui_spa_frontend.py`, `tests/test_provider_frontend.py`, `tests/test_usage_trace_source_e2e.py`, `tests/test_webui_setup_gate_source_e2e.py`) ngoài sandbox thay vì báo thiếu Chrome. Khi chạy pytest trên worktree riêng bằng `.venv` của worktree khác, nhớ đặt `PYTHONPATH=<worktree>`.
- **Verification Artifacts:** xuất bằng chứng chạy thật vào `.agents/artifacts/manifest.md` (gitignored) và kiểm tra bằng `bash scripts/checks/check-artifacts.sh`.
- Một test tập trung hoặc provider giả không chứng minh trạng thái toàn suite, hành vi trình duyệt thật hay chất lượng nhà cung cấp thật.
