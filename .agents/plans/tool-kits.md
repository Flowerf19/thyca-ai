---
status: deferred
created: 2026-12-26
last_updated: 2026-12-27
---

# Bộ kit cho tool ít dùng

## Kết luận 2026-12-27: chưa khả thi, tạm gác

User quyết định chưa làm. Kit gần như không tiết kiệm được tiền mà làm bot chậm hơn. Phần thiết kế bên dưới giữ lại để tham khảo; đừng code theo khi chưa có quyết định mới.

### Vì sao

Danh sách tool nằm ở đầu yêu cầu gửi cho model và không đổi giữa các lượt, nên phần lớn được tính giá cache. Với hai model đang dùng, giá cache là 0,006 USD và giá thường là 0,3 USD cho 1 triệu token (bằng 1/50). Bản nháp đầu chỉ đếm token, không tính điều này.

### Bằng chứng

Kích thước đo ngày 2026-12-27 trên commit `1ec7aea3` (4 ký tự = 1 token, chưa tính MCP):

| Bot | Danh sách tool | `key` | `mcp` | `team` | `profile` |
|---|---|---|---|---|---|
| Bot con | 19 tool, 4.638 token | 490 | 369 | không có | không có |
| Thyca | 35 tool, 7.075 token | 490 | 369 | 1.194 | 387 |

Áp thử kit vào 494 lần gọi model đã lưu của 10 bot (ước tính):

| Bot | Lần gọi model | Bớt được (USD) | Lần phải mở kit | Tốn thêm (USD) |
|---|---|---|---|---|
| `thyca` | 191 | 0,0210 | 32 | 0,0204 |
| `march7th` | 152 | 0,0041 | 15 | 0,0061 |
| `coder` | 27 | 0,0009 | 2 | 0,0006 |
| `nutrition` | 36 | 0,0011 | 1 | 0,0003 |
| 6 bot còn lại | 88 | 0,0022 | 0 | 0 |
| **Cả đội** | **494** | **0,0294** | **50** | **0,0275** |

Cách tính:
- Bớt được: số token rút khỏi danh sách (trừ 200 cho chính `kit`) nhân giá cache; nhân giá thường nếu lần gọi đó mất cache (dưới 8.000 token và dưới nửa yêu cầu lấy từ cache).
- Tốn thêm: mỗi bộ được dùng trong một lượt là một lần gọi model thêm, gồm cả hội thoại theo giá cache, phần mô tả bộ theo giá thường và 80 token trả lời.
- 63 trong 133 lần gọi đầu lượt mất cache. Hầu hết các lượt này chạy trước commit `0b1114a2`; code mới giữ cache tốt hơn nên phần bớt được còn nhỏ hơn.

MCP Discord có 33 tool, khoảng 4.200 token (ước tính từ mã nguồn, chưa đo lúc chạy). Chỉ March 7 thấy chúng và dùng thường xuyên, nên phải mở kit liên tục.

Chưa đo: kit có làm bot chọn đúng tool hơn không.

### Khi nào xem lại

- Gắn thêm nhiều MCP ít dùng.
- Chuyển sang nhà cung cấp không có cache, hoặc giá cache gần bằng giá thường.
- Có số liệu cho thấy bot hay chọn nhầm tool vì danh sách dài.

### Phải sửa trong thiết kế nếu làm lại

1. `request_key` luôn có sẵn, không vào kit: nó là tool hỏi người dùng. Giấu nó đi thì bot dễ xin khóa thẳng trong chat.
2. Tên tool ở tin nhắn cũ lấy từ `tool_calls` đã lưu (`thyca/webui/ui/chat/js/chat.js`), nên cũng phải hiện tên tool thật. Chỉ sửa `act.py` là chưa đủ.
3. Dòng `[needs ...]` trong `rules.md` dựa vào danh sách **được phép**, không dựa vào danh sách rút gọn gửi cho model.
4. Bot con đã có `tool_read` từ `0b1114a2`; phần "Ngoài phạm vi" và bảng số ở dưới là số cũ.

## Mục tiêu

Không gửi mọi tool cho model ở mỗi lần gọi. Tool dùng thường xuyên vẫn để sẵn. Tool ít dùng gom vào các bộ kit, bot mở khi cần.

Số đo ngày 2026-12-26 (ước tính 4 ký tự = 1 token, chưa tính MCP):

| Bot | Hiện tại | Sau khi chia | Bớt |
|---|---|---|---|
| Bot con | 18 tool, ~4.400 token | 14 tool (13 có sẵn và `kit`) | ~650 token |
| Thyca | 35 tool, ~7.000 token | 21 tool (20 có sẵn và `kit`) | ~2.200 token |

Đã trừ khoảng 200 token cho chính tool `kit`.

## Đã chốt (user duyệt hướng này ngày 2026-12-26)

- Nhóm hỏi/báo luôn có sẵn: `ask_user`, `message_user`, `report_error`, `ask_private`, `private_followup`.
- Bộ nhớ, A2A, `compact`, `task_open` và tool file/lệnh cũng luôn có sẵn.
- Một tool duy nhất `kit`: mở bộ để xem cách dùng, rồi chạy tool qua chính `kit`.
- Danh sách tool gửi cho model không đổi giữa lượt.
- Quyền không đổi. Bot chỉ thấy bộ mà thẻ của nó cho phép.

## Các bộ

| Bộ | Tool | Ai có |
|---|---|---|
| `key` | `list_keys`, `request_key`, `share_key` | mọi bot |
| `mcp` | `list_mcp`, `propose_mcp` | mọi bot |
| `team` | `bot_create`, `bot_edit_card`, `bot_delete`, `bot_pause`, `bot_restore`, `bot_stop`, `bot_skill_manage`, `group_delete` | Thyca |
| `profile` | `profile_update`, `memory_forget` | Thyca |

**Khác với bảng user đã xem:** `bot_delegate` ở lại nhóm có sẵn. Danh sách việc đang mở tìm việc được giao bằng đúng tên tool này (`thyca/bots/tasks.py`), và nó thuộc A2A.

## Ngoài phạm vi

- Tool MCP (Discord, Tavily) giữ nguyên. Đây là nơi kit có thể lợi nhất, nhưng cần quyết định riêng.
- Không gộp `bot_delegate` với `bot_send`.
- Không cấp `tool_read` cho bot con.

## Thiết kế

### Giao diện của `kit`

- `kit(name="key")` trả về từng tool trong bộ: tên, mô tả, tham số.
- `kit(name="key", tool="request_key", args={...})` chạy tool đó và trả về đúng kết quả của nó.
- Mô tả của `kit` liệt kê các bộ và tên tool trong mỗi bộ, để bot biết mình có gì mà không cần mở thử.
- Sai tên bộ: lỗi kèm danh sách bộ được phép. Sai tên tool: lỗi kèm danh sách tool trong bộ. Sai tham số: lỗi kèm tham số đúng của tool đó.

### Chỗ đặt code

- `filtered_tool_schemas` giữ nguyên: vẫn là danh sách **được phép**. Trang Hồ sơ tiếp tục hiện đủ tool.
- Thêm một bước sau nó, chia danh sách được phép thành phần gửi cho model và phần nằm trong kit. Runtime và đồng hồ đo ngữ cảnh dùng chung bước này.
- Danh sách được phép gọi ở gateway gồm mọi tool được phép và `kit`. Bot gọi thẳng `request_key` theo thói quen trong lịch sử cũ thì vẫn chạy.
- `kit` không có mặt khi bot không được phép dùng tool nào trong các bộ.

### Bất biến an toàn

1. Lệnh gọi bên trong đi qua `ToolGateway.submit` với **tên tool thật**, nên luật của thẻ, khóa, giới hạn thời gian và che secret áp dụng như gọi thẳng.
2. `kit` không tự điền `{{key:...}}`. Việc đó xảy ra ở lệnh bên trong, với đúng đích của tool thật.
3. `kit` chỉ chạy tool thuộc bộ đã nêu. Không chạy được `bash`, tool MCP hay chính nó.
4. `kit` không bị đẩy xuống nền; tool bên trong theo luật riêng của nó.

### Nơi phụ thuộc tên tool

| Nơi | Việc cần làm |
|---|---|
| `thyca/agents/act.py` | Sự kiện trên giao diện hiện tên tool thật, không hiện `kit` |
| `thyca/seeds/prompts/rules.md` | Câu nhắc dùng `request_key`, `propose_mcp`… nói rõ là qua `kit` |
| `thyca/seeds/skills/create-mcp-tool`, `thyca/seeds/skills-team/create-mcp-tool` | Như trên |
| `thyca/tools/memory_tools.py` | Câu nhắc `profile_update` |
| `thyca/app/bot_operations/service.py` | Đồng hồ ngữ cảnh đo theo danh sách thật gửi đi |
| `thyca/bots/tasks.py`, `thyca/agents/shrink.py`, `ask_remember.py` | Không đổi: không tool nào ở đây nằm trong kit |

## Thứ tự làm

1. Chờ thay đổi "A2A chờ câu trả lời" vào `main` trước, vì kit dùng `ToolSpec.soft_timeout` của nó.
2. Người khác với người viết code viết test theo các quy tắc ở trên, qua `ChatApp`.
3. Bước chia danh sách và tool `kit`.
4. Runtime, danh sách được phép, đồng hồ ngữ cảnh, sự kiện giao diện.
5. Câu nhắc, skill mẫu, `CHANGELOG.md`, `FEATURE_MAP.md`, và `.agents/test-changes.md` nếu test cũ đổi kỳ vọng.
6. Chạy thử với model thật (mục dưới), rồi mới duyệt.

## Kiểm tra

**Tier 1:** `bash scripts/checks/check-tier1.sh` và `check-changed-expectations.sh` phải thoát `0`.

**Test bắt buộc:**
- Bot con thấy `kit` với `key` và `mcp`, không thấy `team` hay `profile`.
- Bot con gọi `kit(name="team", ...)` bị từ chối và không có gì được tạo.
- Tool bị ẩn trong thẻ (`hidden_tools`) không hiện khi mở bộ và không chạy được qua `kit`.
- `{{key:...}}` trong `args` của `kit` cho kết quả giống hệt gọi thẳng tool đó.
- Năm tool hỏi/báo vẫn nằm trong danh sách gửi đi.
- Danh sách gửi đi giống nhau ở mọi lần gọi model trong một lượt.
- Sai tham số thì lỗi có kèm tham số đúng.

**Model thật (Tier 2):** chạy cùng một bộ việc trước và sau khi chia, với các model bot đang dùng (`kimi-k3.2-flash-eco`, `deepseek-v4.1-flash-eco-1214`): xin khóa, xem MCP, tạo bot, sửa thẻ bot, và vài việc không cần kit. Ghi lại tỉ lệ xong việc, số lần gọi model, số lần sai tham số và token.

## Rủi ro

- Model quên mình có tool vì không thấy sẵn. Giảm bằng cách ghi tên từng tool trong mô tả của `kit`; đo bằng bộ việc trên.
- Mỗi lần mở bộ tốn thêm một lần gọi model. Thyca dùng bộ `team` ở khoảng 15/35 lượt đã lưu (con số này còn tính cả `bot_delegate`), nên phần token bớt được có thể bị bù lại một phần.

## Câu hỏi cũ (không cần trả lời khi kit còn tạm gác)

1. **Ngưỡng chấp nhận.** Đề xuất: giữ kit nếu tỉ lệ xong việc không giảm so với trước ở cả hai model. Nếu giảm thì đưa bộ gây lỗi trở lại nhóm có sẵn.
2. **Bộ `team`.** Thyca dùng khá thường xuyên. Đề xuất: vẫn đưa vào kit, và để số đo ở mục "Model thật" quyết định.
3. **Chạy thử model thật** tốn tiền API và cần khóa của user. Cần user đồng ý trước khi chạy.
