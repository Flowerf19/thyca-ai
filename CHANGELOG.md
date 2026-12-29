# Có gì mới

Thay đổi của Thyca cho người dùng: ngắn, dễ hiểu, nói về trải nghiệm dùng app.
Không ghi nhật ký kỹ thuật (tên code, số test, trạng thái phát hành).

## 0.91.0.dev0 — Development

- Bot ở mức "hỏi trước" giờ thật sự hỏi trước khi chạy lệnh: một thẻ hiện ngay trong cuộc trò chuyện với đúng câu lệnh và thư mục, bạn chọn "Chạy lần này", "Luôn cho phép" hoặc "Không chạy". Chưa trả lời thì chưa có gì chạy; quá 10 phút hoặc bấm Dừng thì coi như không.
- "Luôn cho phép" chỉ áp dụng cho đúng câu lệnh đó của đúng bot đó, trong cùng thư mục. Xem và xóa trong Hồ sơ của bot, mục "Khóa và MCP", phần "Lệnh luôn cho phép".
- Lịch tự chạy không có ai để hỏi, nên bot "hỏi trước" chỉ chạy được ở đó những lệnh bạn đã luôn cho phép. Muốn bot chạy lệnh mà không hỏi nữa, nhờ Thyca đổi bot đó sang "tự chạy".
- Thyca muốn cho một bot thêm quyền chạy lệnh thì cũng phải hỏi bạn trước.
- Bot không còn kẹt ở trạng thái "đang chạy" khi mức suy nghĩ đã lưu của nó không hợp với model nữa.
- Khi kết nối tới model bị ngắt đúng lúc bot đã trả lời xong, câu trả lời vẫn được tính là xong thay vì báo lỗi.
- Công tắc giao diện tối giờ là một nhật thực nhỏ: mặt trăng che mặt trời, tia sáng bay ra rồi đậu lại thành sao trên nền tối. Bấm lại giữa chừng thì mọi thứ quay ngược về.
- Ô chọn danh sách, dòng báo trạng thái và ô mật khẩu (có nút Hiện/Ẩn) trông và hoạt động giống nhau trên mọi trang.
- Thẻ xin chìa khóa gọn hơn: ô nhập chìa khóa và hai nút chính nằm ngoài, còn nơi dùng, nơi lưu và thời hạn nằm trong mục "Tùy chọn" đóng sẵn với dòng tóm tắt ghi rõ cả ba lựa chọn.
- Bot đặt ghi chú hôm nay và việc đang mở sau tin nhắn mới nhất của bạn thay vì đầu phiên, giúp tận dụng bộ nhớ đệm của nhà cung cấp và giảm chi phí khi trò chuyện dài.
- Bot phụ mặc định đọc lại được kết quả chạy lâu hoặc bị cắt của chính nó trong cuộc trò chuyện đó; khi nhờ bot khác việc mất nhiều phút, bot sẽ báo bạn một câu ngắn trước khi chờ.
- Khi một bot nhờ bot khác làm việc, bot sẽ chờ kết quả tối đa 10 phút và không còn hỏi lại lần nữa vì mất kết quả.
- Trong nhóm, bot nhớ những tin đã đọc thay vì quên ngay ở lượt sau.
- Mười bot giờ là mười hành tinh mèo nhìn có chiều sâu, mỗi bạn có nét và biểu cảm riêng, thay cho bộ hình phẳng cũ.
- Cả đội đứng trên một thanh ở đầu mọi trang. Bấm ai thì người đó to lên, những bạn khác quay sang nhìn.
- Trang đổi màu theo bot bạn đang nói chuyện, cả ở giao diện sáng và tối.
- Bấm lại bot đang chọn để xem nó diễn một cảnh ngắn. Khi rảnh, các bot tự trêu nhau; có việc thật là dừng ngay. Tắt được trong menu, mục "Diễn khi rảnh".
- Nút "Đội" mở bảng có đủ bot và nhóm: ghim, xem thông tin, tạo nhóm mới.
- Trên máy tính, trang trò chuyện có thêm hai cột: các hội thoại chung ở bên trái, việc của bot đang trò chuyện ở bên phải (việc đang mở, lịch tự chạy, việc vừa xong). Trên điện thoại, nút "Việc" ở góc phải mở cùng danh sách đó.
- Bạn tự đánh dấu xong, bỏ hoặc mở lại việc của bot ngay trong danh sách việc.
- Bấm tiêu đề "Hội thoại chung" để vào nhóm có tin gần nhất.
- Tạo nhóm thì phải đặt tên. Ghim, đổi tên hoặc xóa nhóm bằng nút ba chấm cạnh tên nhóm.
- Mở nhóm thì các hành tinh không còn chồng lên nhau. Trên điện thoại, thanh nhân vật trong nhóm chỉ hiện thành viên.
- Sửa lỗi nhóm mới tạo mà chưa nhắn gì thì biến mất khi bạn tạo nhóm khác.
- Khung nội dung rộng hơn, và mọi trang rộng bằng nhau.
- Sửa thứ tự tin nhắn giữa các bot: cũ ở trên, mới ở dưới, giống các tin nhắn khác.
- Sửa lỗi bot đọc lại được trong nhóm kết quả lệnh của một lượt hỏi riêng bắt đầu từ nhóm đó.
- Bấm Dừng, hoặc hết giờ chờ, giờ dừng mọi bot đang làm cho câu hỏi đó; câu trả lời muộn không còn hiện vào cuộc trò chuyện đã dừng, và câu hỏi mà bot kia chưa kịp nhận được rút lại.
- Khi bot đang bận việc khác, trang báo rõ đang bận và chờ tới khi bot bắt đầu đọc tin; khi bot nhờ bot khác mà phải chờ, trang hiện ai đang chờ ai.
- Sửa lỗi bot đang bận nhận lại cùng một câu hỏi hai lần.
- Khi két bảo mật đang khóa, tin nhắn gửi cho bot báo rõ là cần mở khóa két, thay vì chỉ báo lỗi chung.
- Khi lượt trả lời gặp lỗi, nhật ký máy chủ ghi đúng model và nhà cung cấp mà bot đã dùng, kể cả khi bot có model riêng.
- Hết 10 phút chờ bot khác, bot hỏi được báo rõ bot kia bận chưa kịp bắt đầu (yêu cầu đã rút lại) hay đã bắt đầu nhưng chưa xong.
- Các trang, két bảo mật và nút giao diện tối nằm trong menu ở góc phải.
- Trong nhóm, ai đang nói thì to nhất. Hai bot trao đổi riêng thì quay sang nhìn nhau.
- Trên điện thoại, trượt ngón tay dọc thanh nhân vật rồi nhấc tay để mở bot ở dưới ngón tay.
- Nhật ký, Hồ sơ, Provider và Sử dụng có bố cục mới, dễ đọc hơn trên màn hình nhỏ và khi chọn chữ lớn.
- Hồ sơ bot có đủ biểu cảm để bấm xem thử. Khóa và MCP thì bot tự xin trong chat, bạn chỉ duyệt; Hồ sơ cho xem và gỡ những thứ bot đang giữ.
- Biểu đồ Sử dụng to hơn, màu dễ phân biệt hơn, bên cạnh là danh sách cho biết ai hoặc model nào chiếm bao nhiêu.
- Model chưa nhập giá thì ghi "Chưa có giá" thay vì $0.
- Trace hiện đúng tên nhóm, và tìm được theo tên nhóm.
- Model đầu tiên bạn lưu tự thành model mặc định, không phải bấm thêm bước nào.
- Sửa lỗi bấm sang bot khác rồi quay lại ngay thì có lúc trang hiện nhầm cuộc trò chuyện.
- "Thử lại" sau một lượt lỗi giờ trả lời đúng câu vừa hỏi, không quay về câu cũ.
- Sửa lỗi thẻ xin duyệt có lúc vẫn hiện "đang chờ" dù bạn đã trả lời.
- Sửa lỗi lịch tự chạy của bot thỉnh thoảng bị bỏ lỡ. Nếu đúng giờ đó có bot khác đang làm việc, bot đến lượt sẽ chạy sau khi bạn kia xong.
- Nhờ Thyca hẹn giờ cho một bot mà lịch viết sai thì được báo ngay để sửa, thay vì được nhận rồi không bao giờ chạy.
- Sửa lỗi Thyca có thể không mở được sau khi bạn chuyển hoặc đổi tên thư mục dữ liệu. Trí nhớ của các bot vẫn còn nguyên.
- Nói chuyện dài một mạch rồi nghỉ, bot giờ đọc lại hết phần mới để ghi nhớ, không còn chỉ đọc đoạn cuối. Điều bạn nói ở đầu cuộc trò chuyện không bị sót nữa.
- Nói chuyện liền nhiều giờ không nghỉ, bot vẫn ghi nhớ dần trong lúc đó mà không làm bạn phải chờ.
- Khi rảnh, bot gọn cuộc trò chuyện dài bằng một bản tóm tắt thật thay vì cắt lấy một đoạn ngắn. Bạn nhắn đúng lúc đó thì bot trả lời trước, việc gọn để sau.
- Các bot nhớ lâu hơn: ghi chú thường được một tháng, thói quen ba tháng, điều quan trọng sáu tháng. Điều nào bot còn mở ra đọc lại thì được nhớ tiếp.
- Việc bạn chưa làm xong không bao giờ tự biến mất nữa. Việc đã xong được giữ thêm sáu tháng.
- Việc có thể có hạn chót. Khi còn một tuần hoặc đã quá hạn, bot sẽ tự nhắc bạn một câu lúc trò chuyện riêng, mỗi ngày nhiều nhất một lần. Muốn lùi lại thì chỉ cần nói.
- Nhờ bot nhắc một việc vào giờ cụ thể thì đúng giờ Thyca nhắn cho bạn trong chat riêng. Nếu lúc đó Thyca đang tắt, lời nhắc đến khi mở lại và nói rõ là nhắc trễ.
- Kể một điều lâu dài về bạn (tên, sức khỏe, gia đình, nơi ở, công việc) cho một bot thì cả đội cùng biết. Muốn chỉ bot đó biết thì cứ nói. Bảo quên thì điều đó rời khỏi cả hồ sơ chung lẫn tìm kiếm; dòng nào trong hồ sơ nói cùng ý bằng lời khác thì được chỉ ra để bạn quên nốt.
- Bảo quên một thói quen thì nó rời khỏi ghi chú riêng của bot và hồ sơ chung, không tự quay lại. Thói quen cũ chỉ còn một dòng trong hồ sơ cũng quên được.
- Thói quen bạn dặn chỉ một bot biết thì ở lại với bot đó. Đã lỡ vào hồ sơ chung thì chỉ cần dặn lại là nó rời đi.
- Trang web lạ không còn gửi được tin, đổi cài đặt hay lấy khóa từ Thyca đang chạy trên máy bạn.
- Không còn trò chuyện trong terminal, hãy dùng trang web. Các lệnh thyca serve, stop và update vẫn như cũ.
- Đổi địa chỉ của một kết nối mà vẫn dùng khóa đã lưu thì cần mật khẩu két. Nhập lại khóa thì không cần.
- Địa chỉ bị sửa ngoài trang cài đặt thì khóa đã lưu cũng không được gửi đi; Thyca nói rõ lý do và chỉ chỗ để bạn xác nhận.
- Đổi lệnh chạy hoặc thêm biến môi trường cho một MCP server mà vẫn dùng bí mật đã lưu thì cũng cần mật khẩu két.
- Khóa đã mở bằng bản này thì bản Thyca cũ hơn không đọc được nữa. Nếu định quay về bản cũ, hãy giữ sẵn khóa ở chỗ khác.
- Một khóa trong két bị hỏng không còn làm cả Thyca ngừng chạy; chỉ cần nhập lại khóa đó.
- Khi két còn dùng mật khẩu mặc định, menu có một dòng nhắc bạn đổi.
- Công cụ đã tắt trên thẻ của bot giờ bị chặn hẳn, kể cả với Thyca.
- Nếu bạn tự viết kịch bản gửi dữ liệu vào Thyca: nhớ ghi kiểu dữ liệu là JSON và gọi đúng địa chỉ trên máy.
- Việc cập nhật hồ sơ chung không còn hiện thành tin nhắn lạ trong chat của bạn với Thyca.
- Hạn chót và giờ nhắc của từng việc hiện ngay trong mục "Việc"; việc gần hạn đứng đầu.
- Sửa lỗi cuộc trò chuyện rất dài thỉnh thoảng trả về "context limit reached" thay vì câu trả lời.
- Bot đọc nhiều file lớn cùng lúc không còn bỏ dở với "context limit reached".
- Kết quả công cụ quá dài giờ vẫn đọc lại được phần bị cắt, thay vì mất luôn.
- Trò chuyện tiếp nhanh và đỡ tốn hơn: model dùng lại được phần đã đọc ở các tin trước.
- Các động tác vuốt ve và bộ dấu hiệu thiên văn cũ đã bỏ; 14 cảnh diễn mới thay cho chúng.

## 0.88.0.dev2 — Development

- Thyca khởi động nhanh hơn khi có MCP server chậm hoặc treo; server lỗi không còn làm kẹt cả app.
- Nếu MCP đã từng chạy rồi lỗi lại, agent vẫn thấy tool đó và báo rõ là chưa dùng được thay vì giả vờ gọi thành công.
- Khi MCP lỗi ngay từ đầu, agent được nhắc để nói thẳng với bạn thay vì bịa kết quả.
- MCP dùng được với chứng chỉ TLS/doanh nghiệp thường gặp trên máy (proxy, CA nội bộ).

## 0.88.0.dev1 — Development

- Sửa lỗi không mở được conversation store trên distro bất biến có `/home` là symlink (như Bazzite / Fedora Silverblue `/home -> var/home`): hỗ trợ duyệt symlink tổ tiên tin cậy (thuộc `root`, người dùng hiện tại, hoặc UID `65534` trong user namespace) qua descriptor `dir_fd`, vẫn chặn leaf symlink, symlink loop và thư mục tổ tiên cho phép ghi ngoài sticky temp.
- Tách tầng lá `thyca/platform/` (`paths.py`, `fs.py` — chỉ dùng thư viện chuẩn) để gom quy ước đường dẫn và `open_trusted_parent()`, mở đường cho đa nền tảng; `thyca/conversations/store/rootfs.py` chuyển sang gọi `thyca.platform`.
- Thêm workflow CI tại `.github/workflows/ci.yml`: chạy toàn suite trên Ubuntu, ma trận 4 distro Linux (`debian-bookworm`, `fedora-immutable-home` dựng `/home -> var/home`, `archlinux`, `alpine-musl`), và kiểm tra nền tảng/store trên `macos-latest`.
- Kiểm chứng: bộ test tập trung (`test_cli.py`, `test_platform.py`, `test_conversation_store.py`) đạt **100 passed** và `git diff --check` sạch sau khi nâng version (đợt tách `thyca/platform/` trước đó đạt **218 passed** trên nhóm test `platform` + `conversation` + `CLI` + `ChatApp`). Chưa chạy lại toàn bộ suite hay pipeline CI trên GitHub.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.88.0.dev0 — Development

- Bỏ hẳn đặt tên hội thoại tự động: không còn gọi LLM đặt tên sau 2 lượt nhắn, không còn sự kiện `session.naming` hay hàng `kind='naming'` mới. Tiêu đề chỉ từ người dùng tự đặt hoặc hiển thị dự phòng theo ngày/giờ. Đã gỡ `naming_meta`, seed `naming.md` và field metadata `naming_attempted`; door cũ còn key này vẫn đọc được bình thường (key bị bỏ qua lúc đọc).
- Cứng bảo mật two-doors: chia sẻ skill chỉ Thyca (skill team ẩn theo mặc định), đọc/ghi/index skill qua checked descriptor, kiểm tra sender+recipient trong cùng transaction cho group request.
- Dọn code chết và test chết: gỡ các symbol production không dùng và 10 test trùng lặp cùng 50 dòng import/helper mồ côi trong test.
- Avatar huy chương (medallion): nhân vật tròn thay giọt mực cũ, sidebar xếp thẻ bot lưới 2 cột vuông.
- Kiểm chứng: cổng đầy đủ đạt **2097 passed, 5 skipped** (bỏ qua vì Chrome/môi trường) tại commit `77510de`, review độc lập Approve.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.87.0.dev1 — Development

- Cắt hẳn đường hội thoại cũ (thay đổi phá vỡ tương thích): mọi yêu cầu tới `/api/sessions*` giờ nhận `404`. DM dùng `/api/bots/<bot_id>/dm/...`. Nhóm dùng `/api/groups/<group_id>/...`. Danh sách hội thoại nằm ở `/api/conversations`.
- Hội thoại công khai chỉ còn lưu trong SQLite. File là `<root>/conversations.db` (schema v2, chế độ WAL, có marker chống mở nhầm gốc). Hai cửa ghi là `AdminStore` và `AgentStore` trong `thyca/conversations/store/`.
- Không tự chuyển dữ liệu cũ. Nếu gốc còn file cũ dưới `sessions/*.jsonl` thì hệ thống từ chối khởi động. Bạn phải tự xử lý các file đó trước.
- Gỡ toàn bộ đường đọc/ghi JSONL công khai và mã fixture cũ. Lịch sử thực thi canonical của mỗi bot vẫn là `WorkspaceTimeline` riêng (`thyca/bots/timeline.py`).
- Gộp mã phiên vào `thyca/conversations/runtime/`. Bốn class `Session`, `SessionManager`, `SessionStore`, `SessionCompactor` giữ nguyên tên ở bước này.
- Đổi tên gói số nhiều cho đồng nhất: `agents`, `configs`, `llms`, `memories`. Đường import cũ không còn shim.
- CLI chọn hội thoại bằng `--bot <bot_id>` (DM) hoặc `--group <group_id>` (nhóm). Cờ cũ `--session` và `--continue` đã bị gỡ.
- Kiểm chứng: cổng đầy đủ đạt **1999 passed, 5 skipped** (bỏ qua vì Chrome/môi trường) và `git diff --check` sạch. Cổng `ruff` đã cấu hình nhưng chưa cài trong `.venv` nên chưa xác minh. Chưa chạy kiểm tra khói trên gốc thật. Chưa kiểm chứng chất lượng với nhà cung cấp thật.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.87.0.dev0 — Development

- WebUI mới hoàn toàn: 7 màn (Trò chuyện, Nhật ký, Hồ sơ, Provider, Sử dụng, Trace, Cài đặt) chia sẻ cùng khung — sidebar danh sách bot, nav góc phải sinh từ một registry chung nên không lệch giữa các màn.
- Sidebar bot giờ là bộ lọc chính: bấm bot scope Nhật ký, Hồ sơ, Sử dụng và Trace theo bot đó (URL `?bot=<id>` share được); bấm lại hoặc nút Bỏ lọc để về cả đội. Mục Hội thoại chung chỉ còn ở màn Trò chuyện.
- Nhật ký: lọc theo loại (Ghi nhớ/Thói quen/Task) và mức dùng (Dùng nhiều/Không dùng bao giờ) ngoài tìm kiếm; phân trang 60 lá thay vì render cả nghìn lá một lần.
- Hồ sơ thành quan hệ "Bạn và <bot>": thyca = 3 file chung USER/SOUL/IDENTITY sửa trực tiếp; mỗi bot khác là persona TWIN.md riêng kèm chip khả năng (chỉ đọc, bot tự cập nhật qua chat).
- Sử dụng: token tách đúng `in · cache · out` (in = prompt − cache, không còn tính gộp), số ≥1 triệu viết gọn `m`; card "Ai đang chạy nhiều" chỉ hiện ở view cả đội; header báo đúng bot đang scope.
- Trace lọc được theo bot (`/api/traces?bot_id=`): turn ghi theo bot thực sự chạy, session metadata chỉ fallback cho turn cũ chưa ghi — nên scope không bắt nhầm lượt của bot chỉ tham gia group.
- Trao đổi 2 bot phát sinh trong DM giờ cũng hiện trong DM của cả 2 bot dưới dạng 1 mục gộp "N messages with <Bot>" — bấm vào xem toàn bộ hội thoại A↔B như trao đổi trong room; trao đổi cũ trong DM từ trước bản này không có dữ liệu ghi lại nên vẫn ẩn.
- Gọn gói cài: bỏ prototype/legacy khỏi bản cài (7 trang prototype + standalone dư, ảnh/screenshot không dùng, code chết nội bộ) — giao diện và hành vi phục vụ không đổi, mọi workspace vẫn mở qua một cửa Chat duy nhất.
- Con dấu sáp 2.5D: viền sáng + lòng dấu sâu hơn, hover nghiêng theo chuột (mặt bám theo, lòng dấu trễ, vệt sáng ngược chiều; tự tắt khi giảm chuyển động/tạm dừng/xem thử), DOM gọn còn 1 path + lớp <use> (bỏ glyph/nút ẩn), nốt nhạc khi viết có nhịp 200ms (khối text dồn trong nhịp chỉ cộng năng lượng, nghỉ ~2 nhịp lặng thì tắt).
- Thẻ bot sidebar gọn theo trạng thái: trạng thái nằm cố định dưới tên (mọi thẻ, không ẩn khi chưa chọn), nút còn đúng sao + thu/mở, pocket trả lời đúng câu hỏi theo trạng thái (idle chỉ còn hàng footer, chờ/khó hiểu có nút Trả lời), vạch chọn trái theo màu bot, nền thẻ nhạt hơn.
- Dọn code nội bộ (không đổi hành vi): gom prompt profile vào `memory/profile.py`, gom đếm token/formatter dùng chung, chia `admin_tools` thành package theo nhóm tool, tách `chat_app` thành các service package (A2A delivery, posting, background jobs, read-model, session-admin) — tool, schema, thứ tự đăng ký và mọi API giữ nguyên.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.86.5.dev0 — Development

- Gọn lại code provider (nội bộ, không đổi tính năng): mỗi chuẩn API một module, dùng chung helper, bớt file trùng lặp.
- Nút Test API giờ kiểm tra đúng đường chat thật (kèm mức reasoning đã lưu), hết chuyện test OK nhưng chat lỗi.
- Responses thêm `store: false`: server không còn giữ response mồ côi; Thyca vốn đã tự quản lý hội thoại nên không ảnh hưởng gì.
- Phiên dài hiện % ngữ cảnh ngay trên ô soạn tin; từ ~80% hiện gợi ý im lặng kiểu phiên im với nút Gọn phiên / Phiên mới: gọn tay dùng chung thuật toán tự động (giữ đuôi lượt hoàn chỉnh, không gọi LLM), gọn khi phiên đang chạy báo bận thay vì đè mất lượt.
- Gọn phiên giờ tóm tắt phần cũ bằng chính model đang chat (cả khi bấm tay lẫn tự động ở 95%), kèm ô "Giữ ý chính gì?" không bắt buộc; tóm tắt lỗi thì tự rơi về cách cắt cũ, không kẹt lượt. Số % ngữ cảnh được hiệu chuẩn theo số token thật nhà cung cấp trả về cho từng model thay vì chỉ chia 4 như trước. Khi gọn, chip hiện "Đang gọn…" kèm số giây đã trôi và chờ tới khi backend làm xong thay vì bỏ cuộc sau 15 giây như mọi request thường.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.86.4.dev0 — Development

- Đọc trí nhớ an toàn hơn: không đọc qua symlink, note hết hạn báo rõ thay vì tự gia hạn, file lỗi mã báo đúng lỗi thay vì "không tìm thấy".
- Suy nghĩ (reasoning) giữ đúng qua các lượt tool: tóm tắt rỗng hợp lệ không còn bị mất, reasoning thiếu mã bị bỏ qua, đổi model giữa Responses và Chat không còn gửi sai định dạng.
- Phiên dài hết bị chặn oan ở ngưỡng 95–100% context: tự nén trước khi dừng; lượt dừng vì đầy context hiện đúng trạng thái, không tính thành công hay tính thêm request.
- Thu gọn output tool trung thực: chỉ hứa đọc lại khi output còn được lưu, output đã xóa báo rõ, không còn gợi ý đọc lại sai.
- Sửa crash khi lượt tool dài vượt ngưỡng thu gọn giữa chừng.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.86.3.dev0 — Development

- Note hôm nay hết lẫn lộn giữa các phiên: phiên đang chat thấy đủ note của mình, note phiên khác chỉ hiện 1 dòng tiêu đề (đọc chi tiết khi cần) — không còn chuyện đang hỏi tool thì Thyca lôi dự án khác vào.
- Note cùng phiên hiện kèm mã tra cứu để đọc lại/sửa/xóa trong ngày; note ghi từ CLI cũng gắn đúng phiên.
- Phiên dài hết bị "mất trí nhớ thầm lặng": khi lịch sử cũ buộc phải lược, Thyca giờ thấy được phần tóm tắt còn lại thay vì quên hẳn.
- Lượt tool chạy dài hết vỡ giữa chừng vì đầy context: kết quả cũ tự thu gọn (đọc lại hoặc chạy lại tùy loại khi cần), quá tải thì dừng gọn gàng thay vì lỗi nhà cung cấp.
- Tìm kiếm trí nhớ trung thực hơn: báo rõ khi kết quả bị giới hạn, khi note đã hết hạn/bị xóa, và khi tìm trong ngày hôm nay (ngày hôm nay chỉ đọc trực tiếp, chưa tìm được).
- Hồ sơ trống thì để trống: không còn tự thay tính cách/hồ sơ mẫu khi file chưa có nội dung.
- Sửa lỗi 400 ở Responses API khi reasoning vòng trước thiếu bản tóm tắt: chỉ gửi reasoning hợp lệ, phần thiếu bị bỏ qua thay vì làm sập lượt chat.
- Đọc note trong ngày trung thực hơn: symlink không bị đọc theo/không bị thay thế, note hết hạn báo hết hạn thay vì tự gia hạn, file lỗi font báo đúng lỗi thay vì "không tìm thấy"; `memory_search(limit=0)` giữ cảnh báo giới hạn qua gateway.
- Reasoning giữ bản tóm tắt rỗng hợp lệ (kể cả dạng mã hóa) khi gửi lại, đòi id dùng được, và không lọt reasoning dạng Responses sang đường Chat khi đổi model/provider giữa phiên.
- Phiên gần đầy context giờ nén trước khi chạm ngưỡng dừng (hết vùng chết giữa nén và dừng), giữ tin nhắn retry và không tách rời cặp tool-call/kết quả; lượt dừng vì đầy context không còn tính là thành công trong Trace/đặt tên.
- Kết quả tool dài thu gọn bằng con trỏ đọc lại đáng tin (từ gateway, không đoán từ chữ trong output): poll `tool_read` đọc tiếp bằng phân trang, id lạ trong tài liệu không thành con trỏ.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.86.2.dev0 — Development

- Thêm/bớt/sửa MCP server trong config có hiệu lực ở lượt chat sau, không cần restart serve (trước đây phải restart, mà để agent tự restart thì turn đó chết luôn).
- Chặn lệnh tự sát từ trong chat (`reboot`, `shutdown`, `thyca --serve --stop`...): báo rõ lý do thay vì giết serve đang chạy.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.86.1.dev0 — Development

- Tách rules và naming thành prompt Markdown đóng gói; SOUL tập trung vào chính sách ghi nhớ, IDENTITY mô tả vai trò và giới hạn khả năng.
- Thử đặt tên phiên một lần khi có hai lượt trả lời hoàn tất; giữ fallback khi không đặt được, không gọi lại sau lỗi hoặc mở lại phiên. Giữ tên user tự đặt, hỗ trợ ngôn ngữ hội thoại và tên riêng. Nếu compaction làm mất lượt đầu, tên có thể được đặt muộn hoặc giữ fallback.
- Đây là bản dev, chưa phải beta hay stable; không tự bỏ hậu tố dev khi nâng phiên bản.

## 0.8.6 — 25/09/2026

- Sửa 2 lỗi mất dữ liệu: lưu config không key không còn xóa key đã lưu; cập nhật summary không còn xóa chi tiết đã nhớ.
- Bền hơn khi lỗi: config hỏng vẫn mở được; lượt vượt trần ngữ cảnh gửi history đã nén; MCP chết giữa chừng báo rõ nguyên nhân; hết 503 ngẫu nhiên ở Trace; Dashboard token không còn hiện sai kỳ.
- Validate và báo lỗi chặt hơn: key không lọt ra log/chat, file secret 0600 ngay khi tạo, provider khai sai báo rõ, lỗi lượt phân loại đúng.
- Thêm `thyca --seed`: tạo file mẫu (prompt/skills/guide) khi thiếu, không ghi đè; cài đặt tự seed.
- Đổi ngưỡng chờ tool (softTimeoutS) trên trang Provider áp dụng ngay lượt sau, không cần khởi động lại.
- Gọn code nội bộ: hợp nhất logic trùng, xóa CSS/JS chết, chuyển memory sang data plane — giao diện và API giữ nguyên.
- Chạy nền thống nhất: mọi tool chậm đều trả `still running: exec<N>` và đọc tiến độ bằng một tool `tool_read` duy nhất (kết quả dài đọc tiếp bằng phân trang, không còn mất đầu im lặng); thêm tool `tool_kill` để dừng job đang chạy; bỏ `bash_read` cũ và kiểu id `bg<N>`/`task<N>`.
- Ngưỡng chờ tool trước khi chuyển nền (~60 giây) chỉnh được ở trang Provider (mục limits); lệnh bash có timeout ngắn hơn ngưỡng vẫn trả kết quả luôn như cũ.
- Thiết kế lại ba hồ sơ mặc định: IDENTITY giữ danh tính/vai trò, SOUL hướng dẫn hành xử và vòng đời ký ức, USER có khung thông tin trống cùng quy tắc AI cập nhật. Chỉ tạo mẫu khi file chưa có, không ghi đè hồ sơ của bạn khi nâng cấp.
- Nhiều provider, mỗi provider key riêng: trang Provider quản lý danh sách provider (thêm/đổi tên/xóa), mỗi model thuộc một provider — đổi model trong chat thì endpoint và key đi theo model, hết lỗi gọi nhầm máy chủ. Config cũ tự chuyển thành provider `default`, không mất key/giá/limits.
- Lưu cấu hình xong hệ thống tự test API của model mặc định và báo OK/thất bại ngay trên trang Provider; mỗi provider cũng có nút Test riêng.
- Lượt chat lỗi giờ hiện đúng message của provider (ví dụ model không tồn tại) thay vì chỉ "Không gửi được — thử lại.", server ghi một dòng log mỗi lượt lỗi vào `serve.log`, và trang Trace hiện message lỗi ngay dưới dòng model của lượt đó (thử lại thành công thì vết lỗi cũ tự hết).
- Key tách khỏi config: API key của từng provider nằm ở `~/.thyca/auth.json` (mode 0600), `config.json` không còn secret. Config cũ tự chuyển key sang `auth.json` ở lần lưu đầu tiên; không cần đụng tới biến môi trường nữa.
- Bỏ hỗ trợ key dạng `"!command"` (chạy lệnh shell lấy key): key chỉ còn 2 nguồn là `auth.json` và biến môi trường. Gỡ 2 connect stub chưa implement (Anthropic/Google).
- Thêm kiểu API Responses cho provider: model meta giờ hiện được thinking thật (summaries) trong lúc trả lời — chọn "Responses (thinking summaries)" ở trang Provider. Provider khác giữ nguyên Chat completions, không đổi gì.
- Thứ tự hiển thị theo đúng thời gian thực trong mỗi vòng: suy nghĩ → câu trả lời → dòng "Đã dùng" (tool chạy sau khi model viết xong). Áp dụng cả lúc đang trả lời lẫn lúc đã xong, thay vì dòng tool đè lên trên câu chữ như trước.
- Trang Chi phí tính trung bình trên các lượt đã định giá và không lỗi (bỏ qua lượt lỗi/chưa có giá), kèm dòng ghi rõ cơ sở tính thay vì hiện "—" khi thiếu giá một phần.
- Sắp xếp lại code backend theo module (`serve/`, `app/`, `core/`, `skills/` mới, hết file lẻ, không file nào quá 400 dòng): nội bộ, không đổi tính năng hay API.
- Sắp xếp lại WebUI page-first (`pages/<trang>/` + `shared/`, tách file JS/CSS trên 400 dòng): nội bộ, giao diện và URL giữ nguyên.
- Sửa màn Nhật ký sau refactor: biểu đồ Tổng quan hiện lại lưới/nhãn ngày, thẻ tổng quan nền phẳng trong suốt như Dashboard.
- Mục Chi phí gọn lại: sơ đồ cột chi phí theo ngày gộp số tổng vào đầu card; bảng Chi phí theo mô hình chỉ còn chi phí, phần token chuyển sang màn Sử dụng token.
- Ba bảng theo mô hình (Request/Chi phí/Token) dùng chung kiểu thanh ngang, thụt lề khỏi tiêu đề; danh sách phiên và Trace cũng thụt lề đồng bộ.
- Mobile: Trò chuyện và Dashboard mở màn chọn list trước như Hồ sơ/Cài đặt (bấm vào hiện nội dung, có nút quay lại); ô tìm kiếm mobile hết phình cao.
- Sửa ngày nhật ký tràn vào tiêu đề; số token theo mô hình gọn (M/K, hover hiện số đầy đủ); trục biểu đồ chi phí hiện $ lẻ đúng thay vì trùng nhãn.

## 0.8.5.dev0 — 20/09/2026

- Bản phát triển trước beta (pre-beta): đồng bộ phiên bản ở `pyproject.toml`, `uv.lock` và `thyca/__init__.py` về 0.8.5.dev0 (trước đây lệch nhau 0.8.4/0.8.3).
- Tổng quan tổ chức lại thành bốn view: Sử dụng token, Request, Chi phí và Trace; mặc định mở Sử dụng token, hash cũ `#hom-nay` hoặc hash không hợp lệ cũng về view này, còn liên kết sâu `?session=`/`?turn=` mở đúng Trace.
- Request theo mô hình thành một biểu đồ thanh ngang chung (thang so sánh giữa các model) thay vì mỗi model một card.
- Trace thiết kế lại kiểu nhật ký: chọn phiên và xem từng lượt thành mục nhật ký, phiên và lượt phân trang 12 mục/trang; input/output của lượt và tool step dùng nền code phẳng, mỗi bước một dòng với thời gian, trạng thái và phần bung riêng.
- Panel Chi phí gọn chú thích: bỏ dòng range/UTC và chú thích quét tệp phiên tĩnh, giữ bộ lọc kỳ, công thức tính, cảnh báo lệch tổng và thiếu đơn giá.

## 0.8.4 — 18/09/2026

- Bash thông minh hơn với lệnh dài: lệnh chạy quá ~60 giây tự chuyển sang nền — tool trả "still running: bg<N>" và bạn chat được tiếp với Thyca trong khi lệnh chạy; hỏi tiến độ bằng `bash_read`. Lệnh nhanh thì vẫn trả kết quả luôn như cũ. Có thể chủ động `background: true` cho lệnh biết trước là dài (build, OCR, server). Lệnh nền tự bị hủy khi tắt Thyca hoặc quá timeout (mặc định 30 phút).
- Gửi đồng thời 2 lượt ở 2 phiên không còn giẫm chân nhau: mỗi lượt theo dõi riêng theo phiên — lượt này xong không làm mất card/đồng hồ của lượt kia, và quay lại phiên đang chạy không mở thêm luồng đọc thứ hai (trước đây bị nhân đôi chữ suy nghĩ hoặc mất card).
- Sửa thinking sometimes not live: khi luồng theo dõi lượt bị gián đoạn, giao diện giờ hiện tiến độ đã lưu ở mỗi lần hỏi lại (poll) thay vì chờ đến khi bấm Dừng; đọc luồng trả lời không còn phụ thuộc animation frame (tab nền vẫn nhận sự kiện); đồng hồ trên card được giữ đúng khi fallback và không dựng lại toàn bộ hội thoại mỗi 2 giây.
- Sửa đồng hồ "đang suy nghĩ" khi quay lại phiên đang chạy: giờ nó đếm đúng từ lúc turn bắt đầu (lấy từ máy chủ) thay vì đếm lại từ 0, và không còn đứng hình khi rời phiên rồi quay lại.
- Mọi tool khác (kể cả MCP) cũng có cơ chế như vậy: tool chạy quá ~60 giây thì trả "still running: task<N>", kết quả lấy lại bằng tool `tool_read` mới — phiên không bao giờ bị một tool chậm giữ chân.

## 0.8.3 — 17/09/2026

- Ô soạn tin kiểu thư: chọn model (từ Cài đặt), mức suy nghĩ (Nhanh / Cân bằng / Kỹ hơn), nút Dừng khi Thyca đang trả lời, Thử lại không gửi lại câu của bạn.
- Chat hiện suy nghĩ thật của model lúc đang viết, không còn câu ambient giả; đồng hồ suy nghĩ tiếp tục đúng khi đổi qua lại giữa các phiên.

## 0.8.2 — 16/09/2026

- Ghi nhớ không còn mất mục khi chat và trang Memories sửa cùng lúc; tìm lại được sau khi mở lại Thyca hoặc sửa SOUL/USER/IDENTITY.
- Model khai `baseUrl` riêng thì gọi đúng máy chủ đó.
- CLI (`thyca -p` / REPL) dùng MCP server trong config, giống WebUI; tool MCP sai tên/schema bị bỏ qua và báo rõ server nào.
- `--continue` tự tạo phiên mới nếu chưa có, bỏ qua file phiên hỏng.
- Trang Cài đặt không còn lộ URL/API key khi kiểm tra provider lỗi.

## 0.8.1 — 11/09/2026

- Hồ sơ thành màn riêng trong mục lục: chọn giữa USER.md / SOUL.md / IDENTITY.md, nội dung hiện đúng markdown (bảng, code, trích dẫn), khung sửa rộng hơn hẳn.
- Chat không còn đứng hình khi bạn tải lại trang hay sang phiên khác giữa lúc Thyca đang trả lời: sidebar và nút phiên mới vẫn bấm được, phiên đang chạy tự hiện đúng và cập nhật tiếp khi xong.
- Dòng "Đã dùng" nối bằng dấu phẩy: bash x2, edit x1.
- Bớt hai dòng cảnh báo lặp của thư viện MCP trong log khởi động.
- Rời một phiên đang trả lời rồi quay lại thì phiên đó vẫn tiếp tục chạy đúng chỗ đang dở, không reset về một dòng trạng thái trống.

## 0.8.0 — 10/09/2026

- Khung soạn tin thành một pill kính mờ, bỏ khung trắng lồng hai lớp; mic và chữ theo mực nâu, nút gửi terra với icon trắng.
- Bỏ dòng chữ nhỏ dưới khung chat ("Đã nhận trả lời.", "Đang xử lý…"): trạng thái đã nằm ở dòng dưới cây bút.
- Một dòng "Đang dùng:" / "Đã dùng:" duy nhất cho cả skill lẫn tool. Lúc chạy liệt kê tên (bash, create-skill); xong thì kèm số lần (bash x2 + create-skill x1). Lượt không dùng gì thì không còn dòng "không dùng tool nào".
- Skill hiện đúng tên skill thay vì "read", cả lúc đang chạy lẫn khi mở lại phiên cũ. Trang Trace hiện tên skill kèm input JSON.
- Lượt lỗi: dòng "Đã dùng" chốt lại đúng phần đã chạy, và câu bạn vừa gõ được trả về ô nhập (không đè nếu bạn đã gõ câu mới).
- Enter khi ô trống không còn im lặng: khung rung nhẹ một nhịp. Máy bật giảm chuyển động thì chỉ có thông báo cho trình đọc màn hình.

## 0.7.9 — 05/09/2026

- Gỡ khuông nhạc (chat và Trace): không còn nốt, piano, font Bravura.

## 0.7.8 — 05/09/2026

- Chat lúc đang nghĩ không còn khuông nhạc: nền giấy ấm, một dòng ambient, một dòng trạng thái thật (đang dùng tool gì).

## 0.7.7 — 05/09/2026

- Khuông chat gọn hơn (không kéo ô trống); chạm khuông nghe cả đoạn, nốt hiện dần theo tiếng; chạm một nốt thì chỉ nốt đó kêu.

## 0.7.6 — 05/09/2026

- Dòng meter dưới khung chat thêm output và cửa sổ request cuối (ctx). Di chuột vào để xem số đầy đủ.
- Khuông nhạc hiện 4/4 ở mọi hàng; chạm khuông để nghe cả đoạn bằng piano.
- Khuông theo câu 8 ô (có V7); tool, skill và retry nghe khác nhau.
- Đổi tab Trace ↔ Chat giữa lượt đang chạy không còn làm mất nốt nhạc đang vẽ, không còn spam log lỗi pipe; lượt vẫn chạy tiếp bình thường.

## 0.7.5 — 05/09/2026

- Dưới khung chat có thêm dòng nhỏ: lượt vừa rồi tốn bao nhiêu token (input, cache) và bao nhiêu tiền. Di chuột vào để xem số đầy đủ.
- Web gọn lại: code giao diện (chat, cài đặt, memories, trace...) được chia thư mục riêng nên tải nhanh và ít lỗi vặt hơn. Bạn không cần làm gì, cứ dùng như cũ.

## 0.7.4 — 05/09/2026

- Đọc memory chính xác giờ hơn khi xem lại phiên cũ.

## 0.7.3 — 05/09/2026

- Tạo phiên chat mới không còn bị đứng khi lượt cũ đang chạy.
- Khi mạng chập chờn, bạn sẽ thấy dòng "Đang thử lại (1/3)..." thay vì báo lỗi ngay.

## 0.7.2 — 05/09/2026

- Nốt nhạc trong chat không còn biến mất khi bạn chuyển tab rồi quay lại.

## 0.7.1 — 03/09/2026

- Chat cuộn xuống cuối khi đổi phiên, có nút "xuống cuối".
- Đổi phiên nhanh không còn hiện nhầm nội dung phiên cũ.
- Trang Cài đặt: lưu provider ổn định hơn, danh sách model tự tải về, đổi model thì tự mở phiên mới.
- Khi mất mạng sẽ báo rõ "không tải được", thay vì trang trắng.

## 0.7.0 — 31/08/2026

- Trạng thái trong lúc chờ (đang dùng tool gì, đang mở skill nào) hiện gộp một dòng, không chớp tắt.
- Nốt nhạc mới có hiệu ứng "thở" khi máy đang nghĩ.
- Xem lại phiên cũ trong Trace khớp với lúc chat trực tiếp.

## 0.6.3 — 28/08/2026

- Có trang Cài đặt: nhập địa chỉ máy chủ AI + API key, chọn model, lưu một lần dùng mãi.

## 0.5.2 — 28/08/2026

- Khung chat hết tràn viền, thanh cuộn gọn hơn.

## 0.5.0 — 27/08/2026

- Thyca có Skills: khả năng mới được nạp từ file, không cần cài thêm tool.
- Cách nói chuyện mặc định gần gũi hơn ("thi ca").

## 0.4.0 — 27/08/2026

- Trang Trace: xem lại từng lượt chat (tốn bao nhiêu token, tiền, thời gian).
- Memories: gộp hồ sơ SOUL/USER/IDENTITY vào một tab "Hồ sơ", sửa trực tiếp trên web.
