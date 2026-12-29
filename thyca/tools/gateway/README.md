# ToolGateway

Cửa thực thi duy nhất cho mọi tool Thyca: một đường `submit`, một loại
execution record, một backend cho việc nền, một lệnh shutdown. Thiết kế chi
tiết: `.agents/plans/done/tool-gateway-unified-execution.md`.

## Kiến trúc

```mermaid
flowchart TD
    subgraph LOOP["Agent loop — thyca/agents (KHÔNG ĐỔI)"]
        A["Assemble"] --> T["Think"] --> AC["Act"] --> O["Observe"]
    end

    AC -->|"ToolCall"| SUBMIT["gateway.submit()"]

    subgraph GW["ToolGateway — thyca/tools/gateway/"]
        SUBMIT --> POL["policy.check()<br/>luật có sẵn, trả lời ngay"]
        POL --> ARGS["validate args"]
        ARGS --> ASK["await policy.approve()<br/>chờ người dùng khi cần"]
        ASK --> LOCK["lock + audit record"]
        LOCK --> RUN{"chạy + soft-timeout 60s"}
        RUN -->|"xong nhanh"| FAST["resolve ngay + cap 32KB<br/>không giữ entry"]
        RUN -->|"chạy lâu"| EXEC["Execution execN<br/>running / done / failed"]
        EXEC --> RD["read(): status + delta log"]
        EXEC --> KL["kill(): 1 job"]
        EXEC --> EV["onExit event"]
    end

    subgraph ENG["Engines (class riêng, mỗi class dưới 300 dòng)"]
        TS["TaskStore<br/>coroutine handler"]
        BP["BackgroundProcs<br/>tiến trình shell"]
    end

    EXEC --> TS
    EXEC --> BP

    subgraph REG["ToolRegistry (gọn lại)"]
        SP["specs + validate args + schema"]
    end
    SUBMIT -.->|"lấy spec"| SP

    EV -.->|"phase sau (ngoài plan hiện tại)"| DL["Delivery: inject kết quả + wake turn"]
```

Shutdown thống nhất một lệnh:

```mermaid
flowchart LR
    S["agent tắt"] --> G["gateway.shutdown()"]
    G --> C["cancel tracked tasks"]
    C --> K["kill tiến trình shell"]
    K --> M["MCP shutdown"]
    M --> L["loop stop"]
```

## Bố cục package

```text
thyca/tools/gateway/
  __init__.py    # re-export ToolGateway, Execution
  gateway.py     # ToolGateway: submit/read/kill/shutdown
  execution.py   # Execution record + status + id gen (execN)
  policy.py      # hai hook check() / approve(), mặc định cho qua
  background.py  # BackgroundProcs: engine tiến trình shell
  README.md      # file này
```

Engines: `TaskStore` giữ nguyên vị trí, `BackgroundProcs` dời về
`gateway/background.py`. Gateway import cả hai.

## Contract cốt lõi

- Mọi tool đi qua `submit()`; việc nhanh resolve ngay, việc chậm thành
  tracked `Execution` với id thống nhất `execN`.
- `policy.check()` chạy ở cửa vào và trả lời ngay. `policy.approve()` chạy
  sau khi tham số đã hợp lệ và có thể chờ người dùng trả lời một thẻ. Cả hai
  từ chối bằng `PolicyDenied`; mặc định cho qua hết. Luật thật nằm ở
  `BotPolicy` (`thyca/bots/policy.py`), quyết định ở
  `.agents/decisions/2026-12-29-command-approval.md`.
- `approve()` đứng trước lock và trước soft-timeout: một thẻ đang mở không
  chặn bot khác và không tính vào giờ chạy của lệnh.
- `read()` trả trạng thái + log, chỉ phần mới từ lần xem trước (delta).
- Mọi reply cap 32KB tổng, chia đầu 8KB + đuôi 24KB; bị cắt là phải kèm
  marker ghi số byte ẩn + cách đọc tiếp.
  Muốn đọc full: `read(id, offset, limit)` phân trang theo dòng trong buffer giữ
  lại (1MB đầu, quá thì báo gap thật — không giữ vô hạn, không bịa).
- `kill()` dừng một tracked execution; `shutdown()` dọn sạch tất cả.
- `onExit` event để dành cho delivery/fire-and-continue (phase sau).
