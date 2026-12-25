# L2 — markdown, SQLite (lexical; vector bị gỡ)

Một nguồn chữ, một file mục lục, hai lối tìm chữ (FTS5 + trigram). Embedding runtime đã gỡ (580ae03) — semantic path không nằm trong code; kiến trúc hybrid giữ frozen trong `.agents/plans/done/l2-memory-retrieval.md`.

```text
~/.thyca/memory/YYYY-MM-DD.md   # sự thật — 1 file = 1 ngày
~/.thyca/memory.sqlite          # mục lục derived — FTS5 + trigram (vector đã gỡ)
```

`memory.sqlite` không commit. Xóa `.md` → xóa hàng của file đó. Xóa sqlite → rebuild từ `.md`, nhưng mất số lần đọc và tìm thấy: hai bảng `leaf_gets`, `leaf_searches` chỉ có ở đây.

Chuyển, đổi tên hoặc sao chép cả thư mục: lần mở sau, `reindex` đổi `path` sang chỗ mới và giữ nguyên hai bảng đó.

## Ai ghi, ai đọc

```text
remember / forget / reinforce  ──ghi──►  .md only
reindex                        ──đọc .md, ghi──►  memory.sqlite
search / get(id)               ──đọc──►  memory.sqlite (ngày đã đóng) + .md của hôm nay
```

Ngày đã đóng chỉ đọc từ `memory.sqlite`; riêng hôm nay đọc thẳng từ `.md`. LLM không SQL. Vector đã gỡ khỏi runtime (580ae03); kiến trúc semantic giữ frozen trong L2 plan.

Daily **hôm nay** chưa vào sqlite — prompt Active đã có chữ. Qua `00:00` file đóng ngày → `reindex` mới cắt leaf.

## Các bước — từ `.md` đến hit

`source_files` không nằm trên đường này. Nó là sổ phụ ở bước 5 (1 hàng/file: path, mtime, cascade khi xóa `.md`).

```mermaid
flowchart TD
  S1["1. remember ghi .md"] --> S2["2. đợi qua 00:00 — file đóng ngày"]
  S2 --> S3["3. reindex đọc .md đã đóng"]
  S3 --> S4["4. Chunker: ## session → từng leaf"]
  S4 --> S5["5. INSERT chunks
text_raw / text_norm"]
  S5 --> S6["6. trigger đổ chunks_fts từ text_raw"]
  S6 --> S8["8. search chữ: MATCH chunks_fts"]
  S8 --> S10["10. trả Hit.snippet = text_raw"]
```

Triển khai theo số: 1–6 + 8 + 10 đã có. Bước vector (embed + cosine) đã bị gỡ 580ae03 — xem GOAL-007 trong L2 plan.

Hai lối tìm cùng trỏ một `chunk_id`. Khác câu hỏi, không khác kho.

| Hỏi | Đi đâu | Cần số? |
|-----|--------|---------|
| Có chữ `cà phê` / `ca phe`? | `chunks_fts` | không |
| Gõ sai `thit quya`? | `chunks.text_norm` (Python, chưa có bảng) | không |
| Ý `món nướng hôm nọ` ≈ `thịt quay`? | — | frozen trong L2 plan (580ae03 gỡ) |

## Một mục sống bao lâu

| `imp` | Sống | Ai có |
|------:|------|-------|
| 1 / 2 | 3 / 7 ngày | |
| 3 | 30 ngày | ghi chú thường |
| 4 | 90 ngày | thói quen |
| 5 | 180 ngày | ghi chú `important=true`, việc đã đóng |

Đọc mục thì gia hạn lại từ đầu. Hết hạn thì mục bị xóa khỏi `.md` ở lần ghi kế tiếp. Mục đã có `exp` giữ `exp` đó cho tới khi được gia hạn.

Việc còn mở không có `exp`, nên không bao giờ hết hạn. Đóng hoặc hủy việc: mọi thẻ của nó sống thêm 180 ngày kể từ lần đổi cuối. Mở lại: bỏ `exp`.

Một việc có thể có nhiều thẻ, ở nhiều cuộc trò chuyện hoặc của nhiều bot. Mọi thẻ mang cùng một trạng thái (`task_state.py`, `settle_tasks`): sau khi ghi thì theo thẻ vừa ghi; lúc mở Thyca, sang ngày hoặc sau khi sửa tay thì theo thẻ mới nhất. Việc này đọc thẳng `.md`, chạy trước khi xóa mục hết hạn, và chỉ sửa dòng tiêu đề.

## Hạn và giờ nhắc của việc

Thẻ việc có thể mang `due` (`YYYY-MM-DD` hoặc `YYYY-MM-DDTHH:MM`), `remind_at` (`YYYY-MM-DDTHH:MM`) và `said` (ngày gần nhất việc được nhắc tới). Tất cả là giờ trên đồng hồ của người dùng (`timeline.timezone` trong config), không kèm múi giờ. `memory_task` đặt, đổi, xóa (`""`) và từ chối ngày giờ không có thật hoặc giờ nhắc đã qua (`task_dates.py`). Ba giá trị này đi cùng trạng thái: mọi thẻ của một việc luôn giống nhau.

- `<memory_tasks>` trong prompt: việc quá hạn hoặc còn tối đa 7 ngày đứng trước, gần nhất trước; rồi tới việc có động tĩnh trong 7 ngày. Tối đa 8 dòng.
- Nhắc trong lúc trò chuyện (`task_mentions.py`): trong chat riêng với người dùng, việc gần hạn chưa ai nhắc hôm nay có thêm chữ `mention today`. Bot trả lời xong thì ghi `said` là hôm nay, nên cả đội chỉ nhắc một lần mỗi ngày, kể cả sau khi mở lại. Lượt lỗi thì nhường cho lượt sau. Không nhắc trong nhóm, lượt chạy theo lịch và khi bot làm việc cho bot khác.
- Lời nhắc theo giờ (`app/background_jobs/reminders.py`): mỗi lượt của bộ hẹn giờ, việc mở có `remind_at` đã tới được gửi chung trong một tin của Thyca, ở chat riêng của người dùng với Thyca. Model lỗi hoặc im quá 60 giây thì gửi câu cố định có tên việc. Trễ từ 5 phút thì thêm giờ đã hẹn. Chat đang bận thì chờ lượt sau. Gửi xong mới xóa `remind_at` trong file ngày; tin đã gửi mang mã `việc@giờ`, nên dừng giữa chừng cũng không gửi lại.

## Điều bền vững về người dùng

Ghi chú có `about_user` trong tiêu đề (tên, ngôn ngữ, sức khỏe, gia đình, nhà ở, công việc) được đưa vào hồ sơ chung: khối tự động `## Profile` của `USER.md`. Ghi chú này luôn đứng riêng một mục, không gộp với ghi chú không đánh dấu.

- Sau mỗi lượt dọn, `app/background_jobs/profile_merge.py` gom ghi chú có dấu của mọi bot, dòng tự động trong `bots/*/USER.md` và thói quen người dùng tự nói. Không có gì mới hoặc đổi thì không gọi model. Cuộc gọi nằm ngoài mọi cuộc trò chuyện, không để lại dòng nào trong chat.
- Model chỉ đề nghị. `memories/user_facts.py` quyết định: một dòng cũ chỉ bị bỏ khi câu trả lời nêu một điều mới không cũ hơn dòng đó, hoặc khi dòng mới nói đủ mọi chữ của nó. Còn lại giữ nguyên từng chữ. Dòng mới phải nêu nguồn.
- `prof` trong tiêu đề giữ mã của các dòng hồ sơ sinh ra từ ghi chú. Quên ghi chú, hoặc bỏ dấu (`about_user=false`), thì các dòng đó rời khối tự động trước, rồi ghi chú mới bị xóa. Chữ người dùng tự viết ngoài khối không bị đụng. Ghi chú hết hạn thì dòng hồ sơ vẫn ở lại.
- Đã gộp những gì thì ghi ở `bots/thyca/workspace/profile_merge.json`. Mất file này chỉ tốn thêm một lần gọi model.

## Một leaf xuyên ba lớp

```md
# 2026-08-13
## 08:00 — ăn sáng bún bò <!-- thyca {"id":"a1b2c3d4","imp":3,"exp":"2026-09-12T01:00:00Z"} -->
- Ăn bún bò Huế ở quán X, 45k, khá ngon
- Nói chuyện với Luna về đồ án
```

Hai bullet → hai hàng `chunks`. Heading là session; comment JSON là tem máy (`id`/`imp`/`exp`). Parser chung: `thyca/memories/heading.py`. Sqlite **copy** id/exp ra cột; `heading_raw` / prompt đã strip comment.

Hai mục trùng mã trong một file (chép tay): mục đầu giữ mã và số đếm, leaf của mục sau đánh số riêng từ `#1000001`. Tìm chữ thấy cả hai. Đọc, sửa, xóa và mọi danh sách theo mã (task, thói quen, theo ngày, trang Memories) chỉ dùng mục đầu; riêng quyền đóng task xét mọi mục.

```text
.md  ──Chunker──►  Chunk
                     ├─ text_raw      FTS + get + snippet
                     └─ text_norm     typo
                          │
                          ▼
                   INSERT chunks
                          └─ trigger → chunks_fts(text_raw)
```

`embed_text` đã bị gỡ khỏi `Chunk` (580ae03); vector là kiến trúc frozen trong L2 plan.

## `chunks` giữ gì

| Cột | Việc |
|-----|------|
| `chunk_id` / `memory_id` | `ngày#entry#leaf` / `ngày#entry` |
| `text_raw` | chữ có dấu — FTS + snippet |
| `text_norm` | bỏ dấu, thường — typo |
| `content_hash` | sha256 structural — diff reindex |
| `expires_at` / `forgotten_at` | TTL lifecycle (GOAL-006) |

`chunks_fts` khớp không dấu (`unicode61`), trả snippet **có dấu**.

Schema hiện tại là v10 (`SCHEMA_VERSION = "10"` trong `thyca/memories/schema.py`, không có cột `embedding`/`profile_id` — vector là kiến trúc frozen trong L2 plan).

## Tool trả bao nhiêu hit cho agent

| API | Mặc định | Clamp |
|-----|----------|-------|
| `memory_search` / `MemoryFacade.search` | **5** hit | 1…**10** (`limit` ngoài khoảng bị clamp + warning) |
| `MemoryFacade.recent` (nội bộ, bot không gọi được) | **5** hit | cùng clamp 1…10 |

Agent gọi `memory_search` mà không truyền `limit` → nhận tối đa 5 leaf. Candidate pool nội bộ (FTS/trigram) vẫn có thể lấy tới `CANDIDATE_CAP=50` trước khi cắt về `limit`.

## Offline recall (lexical, working tree tối ưu)

Đo bằng `tests/bench/memory_bench.py` trên `tests/data/` (seed thư mục tạm, không ghi `~/.thyca`). Số liệu Doc R@k / MRR / latency sau tối ưu FTS unigram+bigram + IDF span:

| Suite | Queries | Doc R@1 | Doc R@5 | Doc R@10 | MRR@10 | Latency mean |
|-------|--------:|--------:|--------:|---------:|-------:|-------------:|
| `wiki_passage` | 976 | **71.8%** | 87.2% | 90.5% | 0.781 | 16.6 ms |
| `wiki_doc` | 976 | **72.8%** | 87.7% | 92.0% | 0.792 | 19.0 ms |

`ledgers_eval`: **12/12**. Lexical-only (không embedding).

Chạy lại:

```bash
.venv/bin/python tests/bench/memory_bench.py --suite all --json-out /tmp/memory_bench.json
```

## Live agent scenarios (tool chọn + ghi 3 sổ)

Offline bench **không** đo việc model chọn tool. Harness live dùng `ChatApp` + API đã cấu hình trong `~/.thyca/config.json` (chỉ **đọc** config), seed/ghi trong thư mục tạm:

```bash
THYCA_LIVE=1 .venv/bin/python -m tests.live.memory_agent --suite all --verbose
THYCA_LIVE=1 .venv/bin/pytest -q -m live tests/test_live_memory_agent.py
```

Suites: `--suite write` (ghi 3 sổ) · `--suite tool_call` (có/không gọi đúng tool) · `--suite natural` (hội thoại tự nhiên không gợi ý tool) · `--suite safety` (giữ bí mật, hỏi xác nhận xóa). Dùng `--verbose` để in trace từng tool call. Không set `THYCA_LIVE` → pytest skip. Không ghi runtime vào `~/.thyca`.

## Không nằm ở đây

| Thứ | Không nằm ở |
|-----|-------------|
| Vector | runtime — đã gỡ (580ae03); chỉ còn trong L2 plan frozen |
| Hội thoại | `memory/*.md` — nằm trong SQLite `conversations.db` (`thyca/conversations/store/`) |
| Daily hôm nay | `chunks` / FTS |
