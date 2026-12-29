# Cấu hình Thyca — đọc trước khi sửa

Dành cho user và agent được nhờ cấu hình Thyca. Đọc hết mục 1–3 trước khi
đụng vào config; các mục còn lại tra cứu khi cần.

## 1. Hiểu đúng 3 khái niệm (quan trọng nhất)

Thyca gọi AI qua **provider** (máy chủ API), không gọi model "trơ trụi":

- **Provider** = địa chỉ máy chủ (`baseUrl`) + chìa khóa riêng (`apiKey`).
  Mỗi provider có key riêng, không dùng chung.
- **Model** luôn thuộc về đúng 1 provider. Chọn model nào trong khung chat
  thì Thyca tự dùng endpoint + key của provider đó. Không bao giờ có chuyện
  "đổi model nhưng giữ nguyên provider".
- **Mặc định**: `defaultModel` là model chat dùng khi bạn không chọn gì;
  `defaultProvider` là provider dự phòng cho model chưa gán.

Lỗi kinh điển: thêm model của provider B nhưng quên gán provider → Thyca gọi
model đó lên máy chủ A → provider trả `model_not_found`. Cách tránh: mỗi lần
thêm model, gán đúng provider cho nó (mục 2).

## 2. Cấu hình bằng WebUI (nên dùng cách này)

Mở Thyca (`thyca serve`, http://127.0.0.1:19502) → Cài đặt → **Provider**:

1. **Thêm provider**: bấm Thêm, đặt tên ngắn (chữ, số, `_`, `-`), nhập endpoint
   và dán API key của đúng provider đó.
2. **Kiểm tra & tải model**: bấm nút này để Thyca thử key và liệt kê model
   provider có. Key sai/key thiếu sẽ báo ngay tại đây.
3. **Thêm model**: chọn model từ danh sách vừa tải (hoặc nhập đúng ID),
   bấm Thêm. Model tự thuộc về provider đang sửa.
4. **Đặt mặc định**: model đầu tiên bạn lưu tự thành mặc định. Có nhiều model thì chọn model chat mặc định (và provider mặc định nếu có
   nhiều provider).
5. **Lưu cấu hình**: sau khi lưu, Thyca **tự test API** bằng một câu hỏi nhỏ
   và báo `OK (model · ms)` hoặc lỗi cụ thể. Thấy OK mới yên tâm dùng.
6. Muốn kiểm tra lại bất cứ lúc nào: nút **Test API** của từng provider.

Xóa provider còn model thì WebUI hỏi chuyển model sang provider khác (chỉ chặn khi xóa provider cuối cùng hoặc model mặc định). Đổi tên provider thì model đi theo, không phải gán lại.

## 3. Sửa config bằng tay (khi không mở được WebUI)

- Hai thành phần đi cặp: `~/.thyca/config.json` (cấu hình, không chứa secret) và
  `~/.thyca/secrets.db` (két SQLite mã hóa AES-256-GCM bằng mật khẩu chính, mode 0600, thư mục 0700).
  Không commit hai file này, không copy key sang file text khác.
- Đọc config hiện tại trước, chỉ đổi đúng chỗ cần đổi.
- Khung `config.json` (giá trị ví dụ, không có key):

```json
{
  "providers": {
    "ten-provider": {
      "baseUrl": "https://dia-chi-api/v1",
      "reasoningEffort": "high"
    }
  },
  "defaultProvider": "ten-provider",
  "defaultModel": "ten-model",
  "models": {
    "ten-model": { "provider": "ten-provider" }
  }
}
```

- `baseUrl` phải bắt đầu `http://` hoặc `https://`, không kèm `/models` hay
  `/chat/completions` (Thyca tự nối). Sai định dạng vẫn lưu được nhưng sẽ rớt ở bước Kiểm tra/Test.
- Mỗi model trong `models` nên ghi rõ `"provider"`. Bỏ trống nghĩa là dùng
  provider mặc định.
- Xong thì mở chat hoặc `thyca serve`: mở khóa két (mật khẩu mặc định là `thyca`, nên đổi mật khẩu riêng) rồi vào WebUI bấm **Test API** để chắc gọi được thật.

## 4. API key nằm trong két mã hóa `secrets.db` (ưu tiên từ trên xuống)

1. Két mã hóa `secrets.db`: WebUI lưu key provider vào két khi bạn dán key ở trang Provider và bấm Lưu (yêu cầu két đang mở khóa; DEK chỉ nằm trong RAM và tự xóa khi khóa két hoặc tắt máy chủ). Không ghi key trực tiếp vào `config.json`.
2. Biến môi trường: khi provider không có key trong két, Thyca đọc biến có tên trong `apiKeyEnv` (mặc định `THYCA_TOKEN`) làm dự phòng.

Đối với chìa khóa tool / MCP của từng bot: mỗi bot sở hữu khóa riêng trong két (Owner) hoặc nhận quyền dùng có giới hạn từ bot khác (Share). Quản lý trong **Hồ sơ → chọn bot → Chìa khóa / MCP riêng** hoặc cấp trực tiếp qua thẻ **Key Box** trong DM riêng của bot; dùng handle `{{key:<key_id>}}` hoặc `{{key:<owner>/<key_id>}}` thay vì dán key thô vào chat hay `mcp.json`.

Không bao giờ in key ra màn hình, log, hay chat. Trang Provider không bao giờ trả key về trình duyệt (ô key luôn trống sau khi tải).

## 5. Kiểu API của provider (Chính hãng & Custom API)

Mỗi provider có 1 field `api` chọn chuẩn giao thức Thyca nói chuyện với nó:

- **Chính hãng** (trên WebUI tự điền sẵn `baseUrl` chuẩn của hãng):
  - **OpenAI** (`openai_responses`, mặc định `https://api.openai.com/v1`) — endpoint `/responses`.
  - **Google** (`google_gemini`, mặc định `https://generativelanguage.googleapis.com/v1beta`) — Gemini REST API (`:streamGenerateContent?alt=sse`, header `x-goog-api-key`).
  - **Anthropic** (`anthropic_messages`, mặc định `https://api.anthropic.com/v1`) — Anthropic Messages API (`/messages`, header `x-api-key` + `anthropic-version`).
- **Custom API** (cho proxy, OpenRouter, local, hoặc máy chủ tương thích OpenAI):
  - `openai_chat` (mặc định) — endpoint `/chat/completions`, chuẩn phổ thông.
  - `openai_responses` — endpoint `/responses`: cần khi provider chỉ trả thinking qua API này.

Đổi ở WebUI (dropdown "Kiểu API" trong trang Provider) hoặc sửa tay
`providers["<id>"].api`. Đổi model sang provider khác thì API tự đi theo
provider đó. Chú ý: mức effort `low` có thể không trả summary thinking —
dùng `high` trở lên để thấy chữ.

## 6. Mức suy luận (thinking) của từng model
Mỗi model có bộ mức suy luận riêng (model này `low/medium/high/xhigh/max`, model khác có
thêm `minimal`). Khai báo trong `reasoningEfforts` của model; mức đang
dùng (`reasoningEffort`) phải nằm trong bộ đó, khung chat sẽ tự hiện đúng các
mức khi bạn chọn model.

Tra bộ mức trong tài liệu/API reference chính thức của model — không đoán mò.
Model không hỗ trợ `reasoning_effort` (ví dụ gpt-4o) thì Thyca tự thử lại một lần
không kèm tham số này khi provider trả 400 nêu đúng tham số đó, không cần xóa tay.

## 7. Per-bot models (Profile page, one bot at a time)

Each bot has a `bots/<id>/settings.json` file — `{"model": {"id", "thinking"}}`:

- `id`: the model this bot uses, or `"default"` to follow the shared
  `defaultModel`. It must be a model declared in `models` (or exactly
  `defaultModel`).
- `thinking`: this bot's reasoning effort, or `null` to follow the model /
  provider default. It must belong to the effective model's own set
  (the model's `reasoningEfforts`, else the shared `low/medium/high/xhigh/max`).

Profile page → with no `?bot`, you see the shared canonical files
(USER.md / SOUL.md / IDENTITY.md — the common profile). Click a bot on the
bar at the top (the page stays put, it never jumps to Chat): the tab shows only
that bot — its identity summary and read-only TWIN.md persona, followed
by a separate model/thinking card. Change model/effort, press Save; the provider
line is read-only and derived from the chosen model. The “Hồ sơ chung”
button returns to the shared files. There is no all-bot picker inside the
content; selection lives on the bar (`?bot`). `?bot=ghost` stays on an
honest unknown-bot view instead of showing another bot.
`TWIN.md` keeps identity/persona/policy
and carries no `model` key in canonical writes (old bots read both
forms, new writes split them; reads never migrate old files).

Per-turn precedence: model/effort you pick in the composer (that turn
only) → the bot's saved settings → the shared default. Picking values
in the composer never rewrites the saved file. A bot reached via
`@mention` or delegated by another bot uses its own saved settings
(unless the delegating turn overrides effort explicitly).

## 8. Các mục khác (đụng tới thì đọc)

- **Giới hạn chung** (`limits`): `loopMax` 1–200 (số vòng agent mỗi lượt),
  `hotTailKB` 1–64 (nhớ nóng đưa vào prompt), `contextTokens` 32000–1000000
  (trần ngữ cảnh, mặc định 272000), `softTimeoutS` 1–300 (giây chờ tool trước khi chuyển nền).
  Từng model có thể khai riêng 3 mục đầu đè lên; từng bot cũng có thể ghi đè riêng cả 4 mục trong `bots/<id>/settings.json`.
- **Giá token** (`models[...].input/cache/output`, USD/1M token): chỉ để tính
  chi phí hiển thị. Điền thì điền đủ cả 3, bỏ trống thì Thyca dùng bảng giá
  có sẵn. Đừng bịa giá — tra trang pricing của provider.
- **Múi giờ** (`timeline.timezone`, ví dụ `Asia/Ho_Chi_Minh`): sai là lệch
  toàn bộ memory và nhật ký. Config mới tự lấy theo giờ máy.
- **MCP servers**: công cụ ngoài chạy qua stdio
  (`{command, args, env}`), tên chỉ gồm chữ/số/`_`/`-`. Lỗi MCP hiện ở log
  khởi động, không chặn chat.

## 9. Lỗi thường gặp và xem log ở đâu

Phân biệt 2 nút: **Kiểm tra** chỉ thử key + lấy danh sách model;
**Test API** gọi thử một câu thật — Test OK mới chắc chắn dùng được.

| Thấy gì | Nghĩa là gì | Làm gì |
|---|---|---|
| `model '...' không có trên provider (HTTP 404)` | Model không thuộc provider đang gọi | Gán model đúng provider (mục 1–2) |
| `API key bị từ chối (HTTP 401/403)` | Sai key hoặc key của provider khác | Dán lại đúng key của provider đó rồi Test |
| `không kết nối được provider` / quá thời gian | Sai endpoint, mất mạng, hoặc máy chủ chậm | Kiểm tra `baseUrl`, thử lại |
| `Địa chỉ của nhà cung cấp đã khác lúc lưu key` | `baseUrl` của provider hoặc của model đã đổi mà key vẫn là key cũ; key chưa được gửi đi đâu | User mở trang Provider, xem lại địa chỉ, nhập mật khẩu két hoặc nhập lại key. Bot không tự xác nhận thay được |
| `Két bảo mật đang khóa nên chưa dùng được API key` | Key nằm trong két mà két chưa mở khóa, thường là sau khi khởi động lại hoặc két tự khóa | User tải lại trang và nhập mật khẩu két rồi gửi lại. Bot không mở két thay được |
| `chưa có API key` | Provider chưa có key ở cả 2 cách (mục 4) | Điền key rồi lưu lại |

Xem chi tiết lỗi ở 3 nơi (message ở cả 3 là một, không chứa key):

1. Khung chat: dòng đỏ dưới câu trả lời hiện đúng message của provider.
2. Trang Trace: lượt lỗi có dòng message đỏ dưới tên model.
3. File `~/.thyca/serve.log`: mỗi lượt lỗi một dòng `turn failed ...`,
   mỗi lần test một dòng `provider test ...`.

## 10. Quy tắc an toàn (nhớ kỹ)

1. Không in/dán API key ra chat, log, commit, hay file text ngoài két mã hóa `secrets.db`.
2. Giữ mode 0600 cho `config.json`, `secrets.db`, `bots/*/mcp.json` và 0700 cho `~/.thyca`.
3. Sửa xong luôn Test API trước khi báo "xong".
