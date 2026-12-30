# Tracking-Tinh-so – website xem "Sổ xanh"

Trang chỉ-xem Google Sheet "SỔ XANH LỚN" (id `19cC39PYQsuVAe0XcCG_kTBjriXqBBTJzYtRuf2siJV8`) của Đại lý vé số Hữu
(cùng chủ với repo `pnhhoang20/XOsoAI` – website kết quả xổ số; Sổ xanh tách ra từ đó 19/12/2026).
Người dùng giao tiếp tiếng Việt; chú thích trong mã viết tiếng Việt. Chỉ thư viện chuẩn Python.

**5 sổ (30/12/2026)**: `BOOKS` khai báo ở cả `index.html` và `tools/luu_tab_khoa.py` (phải giống nhau): `xanh`, `nho`, `tinh`,
`ck`, `tong`. Menu `#so-btn` / `#so-list`, tham số `?so=`, nhớ trong localStorage `sx-so`; đổi sổ giữ ngày đang xem. Mỗi sổ có
trạng thái riêng `books[key]` (`bk` = sổ đang xem); `cache` / `snap` / `checked` có tiền tố `PRE` ("nho:"). Sổ xanh cắt sau cột
"GHI CHÚ" + 1 (ngày thường 13 cột A–M; Thứ Bảy 4 đài: 16 cột A–P; không thấy tiêu đề thì `cols: 13`), `tong: true`; 4 sổ còn lại lấy cả vùng có chữ, bỏ dòng / cột trống cuối. Tab không phải ngày (Dashboard, Template) không hiện.
`loadTabs(iso)`: danh sách ngày đã nhớ mà thiếu ngày cần xem thì chờ danh sách mới từ Google (không mở nhầm ngày cũ).

**Tỉ lệ ế (30/12/2026, chỉ Sổ xanh)**: người dùng đã bỏ 3 tab Sổ / Tỉ lệ ế / So sánh ngày → mở Sổ xanh là hiện thẳng ảnh báo cáo trong `#tl` (`veTiLe`), nút "Xem sổ gốc" (`xemSo`, `?xem=so`); mở không kèm ngày mà hôm nay chưa ghi ế → tự lùi tới ngày có báo cáo (`tuLui`)
(gọi từ `display`). `phanTich` đọc bảng: nhận công ty từng đài = bảng trên cùng (số sau dấu "="), cột VÉ GIAO + G.THÊM và VÉ Ế thứ k = đài thứ k.
Mức theo thông báo 11/12/2026 (`MUC_E`): Thành phố Thứ 7 2%, An Giang 0, còn lại 1%; ngày trước đó chỉ hiện tỉ lệ. Người dùng muốn: tính vượt
**riêng từng đài, không bù qua lại**; ai có đài trả ế mà sổ không ghi giao (Cửu ghi hết vào cột Thành phố) thì tính trên tổng + dấu ⚠.
Vé ế từng đài = **cộng từng người**, không lấy dòng Tổng (công thức dòng Tổng nhiều ngày bỏ sót dòng 25–26).
Xếp theo lượng vượt. Trước 11/2026 sổ chỉ ghi ế ngày Thứ Bảy.
Đơn vị trong sổ: nghìn đồng mệnh giá. `TEN` gộp tên viết nhiều kiểu; **NGỌC và NGỌC H là 2 người khác nhau** (sổ cũ hay ghi lẫn, không tự đoán).

Ảnh ghi "Sổ đã khóa" khi ngày có trong `khoa` của index.json, còn lại ghi "Số lúc HH:MM dd/mm" (KHÔNG ghi "chưa khóa": trang không biết khóa tức thời).

**Ảnh báo cáo** (`veAnh` vẽ canvas, `veTiLe` hiện ảnh + nút gửi / tải): bảng tổng Đài | Vé nhận | Vé ế | Tỉ lệ ế | Vượt + dòng Tổng; bảng từng người
3 nhóm cột Vé giao | Vé ế | Tỉ lệ ế (đủ các đài) + Vượt. Người dùng đã chọn: không cột Chung (chỉ người ghi giao gộp hiện "gộp: x%"), không so tuần trước.

| Tệp | Vai trò |
|---|---|
| `index.html` | Toàn bộ website (HTML + CSS + JS thuần), chạy tĩnh trên GitHub Pages. Trình duyệt đọc thẳng Google (Google trả CORS cho bản htmlview công khai): danh sách tab từ `/htmlview` (`items.push({name, gid})`, giữ 5 phút), từng tab từ `/htmlview/sheet?headers=false&gid=`. `parseSheet` lấy CSS `.ritz .waffle .sN` → `.sx .sN`, dò ô gộp (colspan/rowspan) để cắt cột A–M (`MAX_COLS`), dừng ở dòng sau "Tổng" |
| `server.py` | Không bắt buộc: máy chủ cổng 5600 phục vụ `index.html` chỉ cho localhost hoặc `?key=SO_XANH_KEY` (còn lại 404), no-store + noindex, nhật ký che `key=`. Đọc `cau-hinh.txt` |
| `cau-hinh-mau.txt` | Mẫu cấu hình (SO_XANH_KEY, PORT, LISTEN). `cau-hinh.txt` không đưa lên git |
| `data/<sổ>/` | Bản lưu tab ĐÃ KHÓA: `YYYY-MM-DD.json` ({css, cols, rows, gid, luu}; ô gọn: bỏ cs/rs = 1, cls rỗng, html khi chỉ là chữ) + `index.json` ({tabs: ngày→gid, khoa: [ngày]}) |
| `tools/luu_tab_khoa.py` | Dựng `data/`: danh sách tab + khóa qua Sheets API (`GOOGLE_API_KEY`) hoặc `--meta sổ=file.json`; `--so` chọn sổ; khóa = protectedRange cả trang (kể cả warningOnly); lưu tab mới khóa, xóa tab đã mở khóa, đối chiếu xoay vòng ~1 lần/ngày/tab (48 nhóm theo khung 30 phút); chỉ ghi file khi số liệu đổi. `parse_sheet` phải giống `parseSheet` (JS) |
| `.github/workflows/luu-tab-khoa.yml` | Chạy công cụ trên 30 phút/lần (phút 7, 37) + chạy tay; commit `data/` nếu đổi. Thiếu secret GOOGLE_API_KEY → cảnh báo, bỏ qua |
| `.nojekyll` | GitHub Pages phục vụ nguyên file, không qua Jekyll |

- GitHub Pages: Settings → Pages → Deploy from a branch → main / root. Không có mã xem; tài khoản miễn phí cần repo công khai.
- Tên tab: `15/12/2026`, `05/12/2026`, `9/12/2026` đều nhận (`parseName`); tab T2…CN, "Variable" bị bỏ qua.
  Có tab ngày tương lai (sổ tạo trước). Mặc định mở tab hôm nay (giờ VN, `vnToday`), chưa có → tab gần nhất trước đó.
- Trang: đọc lại tab đang xem 15 giây/lần (tab ẩn thì dừng), chỉ vẽ lại khi `sig` đổi, ô đổi chữ viền cam 4 giây; điện thoại dùng CSS `zoom`
  thu bảng vừa màn hình (nút 🔍, nhớ trong localStorage). Chọn ngày: **lịch tự vẽ** (`#date-btn` + `#cal`, `renderCal`) thay `<select>` (người dùng muốn giao diện lịch, 19/12):
  tuần bắt đầu T2, chỉ bấm được ngày có tab, ô hôm nay viền xanh, ngày đang xem nền xanh; nút tháng khóa ngoài khoảng có tab.
  Nút trong lịch phải `stopPropagation` (bị vẽ lại -> tách khỏi DOM -> bị coi là bấm ra ngoài, lịch đóng). Điện thoại: `.pick`
  static để lịch canh giữa theo header. Nhãn nút ngắn "T3, 15/12/2026" (vừa iPhone).
- Tốc độ (19/12, người dùng chê đổi ngày chậm – Google trả 0,3–3,5 giây/tab): bấm là đổi nhãn ngay, bảng mờ (`.cho`) đến khi có số;
  `cache[gid]` giữ bảng đã đọc (hiện tức thì, vẫn đọc lại nền); `prefetch` tải sẵn ngày trước/sau; `inflight` gộp yêu cầu trùng;
  `reqId` bỏ kết quả lượt cũ (bấm ngày khác lúc đang tải / đang tự cập nhật). localStorage: `sx-tabs` (danh sách ngày),
  `sx-last` (bảng đang xem) -> mở lại trang hiện bảng ~0,1 giây. `cur` = ngày đang chọn, `shown` = ngày đang vẽ.
- Kẻ ô trên iPhone (19/12): bảng thu ~35% bằng CSS `zoom` -> nét 1px còn ~0,4px, Safari bỏ không vẽ (Chromium vẫn vẽ nên
  Playwright không thấy lỗi). `parseSheet` đổi `Npx solid` thành `calc(Npx * var(--bz, 1))`, `fit` đặt `--bz = 1 / zoom`.
- Chậm phía Google (19/12): file ~396 tab × 993 dòng × 32 cột ≈ 12,6 triệu ô (Google ghi `cellSizeBucket=RITZ_SHEET_CELLS_10M_TO_15M`),
  mỗi tab chỉ dùng ~51 dòng. Đọc 1 tab: lượt nhanh ~0,3 giây, lượt chậm 2–15 giây (thường cả mấy lượt cùng chậm khi tab chưa được
  Google nạp). `getText` gửi thêm yêu cầu song song sau `HEDGE_MS` = 1 giây (tối đa 3, tham số `r=` để khác URL), lấy cái về trước.
  Cách trị tận gốc: thu nhỏ file (xóa dòng trống dưới mỗi tab / chuyển tab cũ sang file lưu trữ) – chưa làm, cần người dùng đồng ý.
- Tab khóa trong trang (19/12): `bk.idxP` đọc `data/<sổ>/index.json` trước (cũng làm danh sách tab dự phòng), `khoa[ngày]` -> `getSnap`
  (data/<sổ>/ngày.json, `norm` đủ khóa) hiện ngay, `checkLocked` đối chiếu Google 1 lần/phiên ở chế độ nền, không hỏi lại 15 giây/lần.
  `sigOf` so chữ + vị trí + kiểu ô (bản lưu và bản đọc trực tiếp viết HTML khác nhau vẫn khớp). Lần đầu dựng 376 tab: chạy tay với
  `--meta` lấy từ Sheets (MCP) – file meta có email người sửa, không đưa lên git.
- Cột M nới 120px (chữ "T" / "Lệch" trên Google tràn sang cột N trống).
- Kiểm tra giao diện: Playwright (chromium có sẵn), `devices['iPhone 13']`.
