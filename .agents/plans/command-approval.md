---
status: approved
created: 2026-12-29
last_updated: 2026-12-29
issue: THY-2
---

# Thẻ duyệt lệnh cho mức "hỏi trước"

User chốt thiết kế ("chốt.") và duyệt triển khai ("oke triển khai đi") ngày 2026-12-29. Luật nằm ở `.agents/decisions/2026-12-29-command-approval.md`.

## Mục tiêu

Bot ở mức `bash: ask` gọi lệnh thì hiện thẻ. Đồng ý mới chạy, từ chối thì không có gì chạy.

Hiện nay `ask` chạy thẳng như `allow`: chỉ `deny` được đưa vào danh sách cấm (`thyca/bots/runtime.py`, `denied_tools`), và `tests/test_card_denials.py` giữ hành vi đó.

## Luật đã chốt

| Mã | Luật |
|---|---|
| C1 | Bot ở mức `ask` gọi `bash` mà lệnh chưa có quyền thì phải hỏi. Mức `allow` không hỏi. Mức `deny` cấm như cũ. |
| C2 | Thẻ lệnh có ba nút: **Chạy lần này**, **Luôn cho phép**, **Không chạy**. |
| C3 | "Luôn" chỉ khớp đúng nguyên văn lệnh, cùng thư mục chạy, cùng bot. Lưu xong mới chạy; lưu lỗi thì không chạy, báo lỗi trên thẻ và thẻ vẫn chờ. |
| C4 | Chỉ hỏi khi lượt do user bắt đầu và có luồng chat để hiện thẻ. Chạy theo lịch, hoặc trao đổi riêng xuất phát từ nhóm, thì từ chối và báo lại. Lệnh đã có quyền "Luôn" vẫn chạy ở những nơi này. |
| C5 | Quá 10 phút không trả lời là từ chối. |
| C6 | Dừng lượt hoặc tắt Thyca thì thẻ hết hiệu lực, không có gì chạy. |
| C7 | Trong cùng một lượt, bot gọi lại y hệt lệnh user vừa từ chối thì bị từ chối ngay, không hiện thẻ nữa. |
| C8 | `bot_create` và `bot_edit_card` phải hỏi khi chúng nới quyền lệnh. Thẻ chỉ có **Đồng ý** và **Không**, không có "Luôn". C4 đến C7 cũng áp dụng, kể cả khi Thyca ở mức `allow`. |
| C9 | Bot ở mức `ask` được báo trước trong mô tả tool `bash`, và được báo rõ lý do khi lệnh không chạy. |
| C10 | Mọi bot, kể cả Thyca, không đọc hay sửa được file quyền bằng tool file hoặc `bash`. User xem và xóa quyền trong hồ sơ bot. |

## Ngoài phạm vi

- `read`, `write`, `edit` và tool MCP không phải hỏi. Ba tool file giữ nguyên.
- Không có tool mới. Không cho phép theo đầu lệnh, không có "luôn từ chối".
- Không có kho lịch sử duyệt. Lệnh và kết quả đã nằm trong lịch sử làm việc của bot.
- Không chuyển thẻ MCP và thẻ khóa sang cổng này.
- THY-3 (nhãn quyền), gộp hai danh sách file cấm, và sandbox là việc riêng.

## Thiết kế

### Vị trí

```
ToolGateway.submit()
  1. policy.check()          có sẵn   cấm → dừng
  2. kiểm tra tham số        có sẵn   sai → dừng
  3. await policy.approve()  MỚI      hỏi rồi chờ
  4. khóa theo tool          có sẵn
  5. chạy                    có sẵn
```

- Bước 3 đứng trước bước 4 vì khóa `bash` dùng chung cho mọi bot: chờ trong khóa sẽ chặn cả đội.
- Bước 3 đứng trước `_prepare_args`, nên thẻ và file quyền chỉ thấy `{{key:...}}`, không thấy giá trị khóa.
- Thời gian chờ không tính vào `softTimeoutS`, vì đồng hồ đó chỉ chạy ở bước 5.
- `Policy.approve()` ở `gateway/policy.py` mặc định cho qua. `tools/` không import `bots/`.

### `CommandApproval` (`thyca/bots/command_approval.py`, mới)

- `BotPolicy.approve()` gọi vào đây. Mức lệnh được ghim cho cả lượt, cùng cách với `bind_hidden_tools`.
- Giữ các yêu cầu đang chờ trong bộ nhớ. API trả lời chạy ở luồng HTTP nên phải chuyển kết quả qua `call_soon_threadsafe`.
- Một yêu cầu chỉ được trả lời một lần. Bấm hai lần hoặc trả lời thẻ đã đóng thì API báo lỗi, không chạy thêm.
- Mọi lối ra (trả lời, hết giờ, dừng lượt) đều gỡ yêu cầu và phát sự kiện đóng thẻ.
- Lệnh bị từ chối trong lượt (C7) nằm trên `BotTurnContext`, nên tự mất khi lượt xong.
- Điều kiện hỏi (C4): `current_channel_event().actor.kind == "user"` và lượt có nơi nhận sự kiện. `tracked_sink` luôn tồn tại, nên phải truyền rõ việc `private_invocation` không có nơi nhận.

### Nới quyền lệnh (C8)

Một hàm tính mức thật của một thẻ bot: `deny` nếu `bash` bị cấm, bị ẩn, hoặc bot con không có `bash` trong `tools`; còn lại là `card.bash`. Thứ tự `deny < ask < allow`.

- `bot_edit_card`: hỏi khi mức thật sau khi sửa cao hơn hiện tại. Nhờ vậy, thêm `bash` vào `tools` hoặc bỏ nó khỏi `hidden_tools` cũng bị tính.
- `bot_create`: hỏi khi mức thật của bot mới là `allow`.
- Khi chạy, tool phải áp dụng đúng thay đổi đã duyệt. Nếu thẻ bot đã đổi trong lúc chờ và làm mức nới khác đi thì từ chối.

### File quyền (`thyca/bots/command_rules.py`, mới)

`bots/<bot_id>/command_rules.json`, mode `0600`:

```json
{"allow": [{"command": "npm test", "cwd": "/home/me/app", "created_at": "2026-12-29T09:00:00Z"}]}
```

- Dùng `_real_bot_dir`, `_check_bot_id`, `atomic_write_text`, như `mcp_config.py`. Xóa bot là mất file.
- Đọc lỗi hoặc file hỏng: coi như chưa có quyền nào. Ghi "Luôn" lên file hỏng thì báo lỗi, không ghi đè.
- Thêm tên file vào `thyca/bots/policy.py` và `thyca/tools/path_guard.py`.

### Sự kiện và API

- Hai sự kiện mới, là lớp riêng như `ContentDelta`, vì `TurnEvent` cố ý không mang nội dung: `approval.requested` (id, bot, loại, lệnh, thư mục) và `approval.closed` (id, kết quả). Thêm chúng vào `pump_stream` (`thyca/serve/bridge.py`).
- `TurnHub` phát lại sự kiện nên tải lại trang vẫn thấy thẻ. Không cần API lấy thẻ đang chờ.
- `POST /api/bots/<bot>/commands/approval` với `request_id` và `decision`: `once`, `always` hoặc `deny`.
- `GET /api/bots/<bot>/commands/rules` để xem, `DELETE` cùng đường dẫn để xóa một quyền.

### Bot được báo gì (C9)

Thêm vào mô tả `bash` ở mức `ask`, tại `filtered_tool_schemas`, để đồng hồ ngữ cảnh đo đúng bản gửi đi:

> Commands need the user's approval before they run, unless already allowed. Keep each command clear and avoid needless ones. In scheduled runs, commands that are not already allowed are refused.

Kết quả khi không chạy, luôn là lỗi:

| Trường hợp | Nội dung |
|---|---|
| Từ chối, và gọi lại theo C7 | `not run: the user denied this command. Do not retry it or work around it; ask the user what they prefer.` |
| Hết giờ | `not run: no answer to the approval request.` |
| Không có ai duyệt (C4) | `not run: this command needs approval and nobody can approve it here. Report it to the user.` |

Với C8, thay "command" bằng "change".

### Giao diện

- `chat/js/cards/command.js` (mới), dùng `compactCard`, `sendForm`, `statusLine`. Thẻ hiện tên bot, nguyên văn lệnh, thư mục chạy.
- Cạnh nút "Luôn" có cảnh báo: nếu lệnh chạy một script, nội dung script có thể đổi về sau.
- Thẻ đặt ngoài `.live-copy`, vì chữ trả lời mới sẽ thay toàn bộ nội dung vùng đó. Khi thẻ mở, chat ghi "Đang chờ bạn duyệt lệnh".
- Bot gọi nhiều lệnh cùng lúc thì có nhiều thẻ, trả lời theo thứ tự nào cũng được.
- Trạng thái bot là "chờ" trong lúc thẻ mở, và phải trở lại bình thường khi thẻ đóng.
- Hồ sơ bot có thêm phần "Lệnh luôn cho phép" với nút xóa, cạnh phần MCP riêng.

## Thứ tự làm

| Bước | Việc | Cần trước |
|---|---|---|
| 1 | Ghi luật C1 đến C10 vào `.agents/decisions/2026-12-29-command-approval.md`, và ghi thay đổi test vào `.agents/test-changes.md` | duyệt kế hoạch |
| 2 | Người khác với người viết code viết test từ các luật, qua `ChatApp` và HTTP | 1 |
| 3 | File quyền và hai danh sách file cấm | 1 |
| 4 | `Policy.approve()`, `CommandApproval`, ghim mức lệnh, sự kiện, API | 3 |
| 5 | `bot_create`, `bot_edit_card` | 4 |
| 6 | Mô tả tool `bash` | 4 |
| 7 | Thẻ trong chat, trạng thái chờ, phần hồ sơ bot | 4 |
| 8 | `CHANGELOG.md`, `FEATURE_MAP.md`, `PROJECT_CONTEXT.md`, `gateway/README.md` | 3 đến 7 |
| 9 | Review độc lập, vì thay đổi này thuộc bảo mật | 8 |

Bỏ hẳn hành vi cũ, không có cờ bật tắt. Không cần chuyển dữ liệu: bot chưa có file thì chưa có quyền nào.

## Test cũ phải đổi

- `tests/test_card_denials.py`, `test_other_command_modes_run_as_before`: trường hợp `ask` không còn chạy thẳng (C1). Trường hợp `allow` giữ nguyên.
- `tests/test_team_frontend.py`: danh sách script của trang có thêm `cards/command.js`.
- Test khác dùng `bash` với bot mức `ask` có thể bị treo chờ thẻ. Chạy cả bộ test để tìm. Thời gian chờ phải truyền vào được, để test không đợi 10 phút.

## Kiểm tra

**Tier 1:** `bash scripts/checks/check-tier1.sh` và `scripts/checks/check-changed-expectations.sh` thoát `0`.

**Test bắt buộc** (mỗi trường hợp "không chạy" phải chứng minh lệnh không để lại dấu vết trên đĩa):

- C1, C2: thẻ mở thì lệnh chưa chạy; "lần này" chạy đúng một lần, lần sau vẫn hỏi; từ chối thì không chạy và lượt vẫn tiếp tục.
- C3: chạy lại y hệt thì không hỏi. Thêm một dấu cách, nối thêm `; lệnh khác`, đổi thư mục, hoặc đổi bot thì vẫn hỏi. Lưu lỗi thì không chạy.
- C4: `scheduled_turn` và trao đổi riêng từ nhóm từ chối ngay; lệnh đã "Luôn" vẫn chạy ở cả hai nơi.
- C5, C6: hết giờ và dừng lượt đều không chạy; trả lời muộn bị báo lỗi.
- C7: gọi lại trong cùng lượt không có thẻ mới; lượt sau thì có.
- C8: Thyca tự đổi `bash: allow` phải hỏi, từ chối thì `TWIN.md` không đổi. Đổi tên hay siết quyền không hỏi. Thêm `bash` vào `tools` của bot có `bash: allow` phải hỏi.
- C9: mô tả `bash` khác nhau giữa `ask` và `allow`.
- C10: `read`, `write`, `edit`, `bash` nhắm vào file quyền đều bị chặn, kể cả với Thyca.
- Một thẻ đang chờ không chặn `bash` của bot khác.
- Thẻ và file quyền giữ nguyên `{{key:...}}`.
- Bấm hai nút gần như cùng lúc chỉ có một kết quả.

**Tier 2:** chạy máy chủ thật với thư mục dữ liệu tạm, không dùng `~/.thyca`. Dùng trình duyệt thật để: bấm cả ba nút, tải lại trang khi thẻ đang mở, dừng lượt, xóa quyền trong hồ sơ, xem ở màn điện thoại và chế độ tối. Xuất bằng chứng vào `.agents/artifacts/manifest.md` và chạy `scripts/checks/check-artifacts.sh`.

**Chưa kiểm được nếu không có khóa thật:** model thật có làm theo lời nhắc C9 hay không.

## Rủi ro đã chấp nhận

- Bot có thể dùng `write` sửa một script đã "Luôn", rồi chạy nội dung mới mà không bị hỏi. Thẻ chỉ cảnh báo.
- Mọi chương trình trên máy gọi được API của Thyca. Bot mức `allow` có thể tự duyệt thẻ của bot khác; nó vốn đã có toàn quyền của user. Bịt hẳn cần sandbox.
- Bot bận trong lúc chờ, tối đa 10 phút. Tin nhắn khác cho nó phải đợi.
- Bot được bot khác nhờ có thể bị dừng trước 10 phút, vì giới hạn `REPLY_LIMIT_S` của bên nhờ tính cả thời gian chờ thẻ.
- Thời gian chạy tool trong lịch sử gồm cả thời gian chờ bấm.
- User sẽ thấy nhiều thẻ, vì `ask` là mức mặc định. `CHANGELOG.md` phải nói rõ cách chuyển bot sang "tự chạy".
