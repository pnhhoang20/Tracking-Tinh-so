# Tracking-Tinh-so – website xem "Sổ xanh"

Trang chỉ-xem Google Sheet "SỔ XANH LỚN" (id `19cC39PYQsuVAe0XcCG_kTBjriXqBBTJzYtRuf2siJV8`) của Đại lý vé số Hữu
(cùng chủ với repo `pnhhoang20/XOsoAI` – website kết quả xổ số; Sổ xanh tách ra từ đó 19/12/2026).
Người dùng giao tiếp tiếng Việt; chú thích trong mã viết tiếng Việt. Chỉ thư viện chuẩn Python.

| Tệp | Vai trò |
|---|---|
| `server.py` | Máy chủ HTTP cổng 5600: `/` trang, `/api?ngay=DD-MM-YYYY` dữ liệu, `/robots.txt` chặn hết, `/health`. Đọc `cau-hinh.txt`. Quyền xem: localhost (không header Cloudflare) hoặc `?key=SO_XANH_KEY`, còn lại 404. no-store + noindex. Nhật ký che `key=` |
| `so_xanh.py` | Đọc sheet: danh sách tab từ `/htmlview` (`items.push({name, gid})`, giữ 5 phút), từng tab từ `/htmlview/sheet?headers=false&gid=` (giữ 10 giây/tab, khóa riêng từng tab). `parse_sheet` lấy CSS `.ritz .waffle .sN` → `.sx .sN`, dò ô gộp (colspan/rowspan) để cắt cột A–M (`MAX_COLS`), dừng ở dòng sau "Tổng". Chứa luôn HTML/JS của trang (`PAGE`) |
| `cau-hinh-mau.txt` | Mẫu cấu hình (SO_XANH_KEY, SO_XANH_SHEET, PORT, LISTEN). `cau-hinh.txt` không đưa lên git |

- Tên tab: `15/12/2026`, `05/12/2026`, `9/12/2026` đều nhận (`_parse_name`); tab T2…CN, "Variable" bị bỏ qua.
  Có tab ngày tương lai (sổ tạo trước). Mặc định mở tab hôm nay (giờ VN), chưa có → tab gần nhất trước đó.
- Trang: hỏi /api 15 giây/lần (tab ẩn thì dừng), chỉ vẽ lại khi `sig` đổi, ô đổi chữ viền cam 4 giây; điện thoại dùng CSS `zoom`
  thu bảng vừa màn hình (nút 🔍, nhớ trong localStorage). Ô chọn ngày nhãn ngắn "T3, 15/12/2026" (vừa iPhone).
- Cột M nới 120px (chữ "T" / "Lệch" trên Google tràn sang cột N trống).
- Kiểm tra giao diện: Playwright (chromium có sẵn), `devices['iPhone 13']`.
