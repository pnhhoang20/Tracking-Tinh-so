# Tracking-Tinh-so – Sổ xanh

Website chỉ để **xem** 5 sổ, chọn trong menu góc trái: Sổ xanh, Sổ nhỏ, Sổ tính tiền, Chuyển khoản, Tổng tiền.
Link thẳng: `?so=xanh|nho|tinh|ck|tong&ngay=15-12-2026`. Bốn sổ sau hiện toàn bộ vùng có chữ của tab ngày.

"Sổ xanh" (vé nhận theo ngày, vé giao / gửi thêm / vé ế từng người bán) của Đại lý vé số Hữu,
lấy **trực tiếp** từ Google Sheet "SỔ XANH LỚN": sửa trên sheet là trang tự cập nhật (15 giây/lần, Google có thể chậm thêm vài chục giây).

- Mỗi ngày một tab tên `15/12/2026`; trang có ô chọn ngày, nút ‹ › và "Hôm nay". Link có ngày: `?ngay=15-12-2026`.
- Sổ xanh hiện đúng vùng của sổ: cột A–M (STT … GHI CHÚ; Thứ Bảy có 4 đài nên đến cột P), đến dòng sau "Tổng"; giữ màu ô, chữ gạch ngang, ô gộp.
- Sổ xanh có thêm tab **Tỉ lệ ế** (từng đài so với vé nhận công ty, từng người so với mức được trả) và **So sánh ngày**
  (7 ngày, so với cùng thứ tuần trước). Link thẳng: `?so=xanh&xem=e` / `&xem=tuan`. Đổi mức trả ế: sửa `MUC_E` trong `index.html`.
- Tab **Tỉ lệ ế** có nút **📷 Ảnh báo cáo**: tạo ảnh PNG báo cáo vé ế của ngày đang xem để tải về / gửi Zalo.
- Điện thoại: bảng tự thu vừa màn hình, nút 🔍 để phóng to.

Toàn bộ nằm trong `index.html` (trình duyệt đọc thẳng Google Sheet), không cần máy chủ.
Google Sheet phải giữ chia sẻ **"Bất kỳ ai có đường liên kết – Người xem"**.

## Tab đã khóa lưu sẵn (mở nhanh)

Tab đã khóa trên Google Sheet (Dữ liệu → Bảo vệ trang tính) không còn thay đổi nên được lưu sẵn thành file trong `data/<sổ>/`
(`tools/luu_tab_khoa.py`) → mở trong ~0,1 giây thay vì chờ Google 2–5 giây. Trang vẫn đối chiếu với Google 1 lần ở chế độ nền.
Tab chưa khóa vẫn đọc trực tiếp và tự cập nhật 15 giây/lần.

GitHub Actions (`.github/workflows/luu-tab-khoa.yml`) tự lưu tab mới khóa 30 phút/lần. Cần **khóa API Google** (miễn phí):
1. Vào https://console.cloud.google.com → tạo dự án → APIs & Services → Library → bật **Google Sheets API**.
2. APIs & Services → Credentials → Create credentials → **API key** → (nên) Restrict key: chỉ Google Sheets API.
3. Repo GitHub → Settings → Secrets and variables → Actions → New repository secret: tên `GOOGLE_API_KEY`, dán khóa.
4. Tab Actions → "Lưu tab đã khóa" → Run workflow để chạy thử.

## Chạy trên GitHub Pages

Settings → Pages → Source: **Deploy from a branch**, Branch: **main**, thư mục **/ (root)** → Save.
Sau 1–2 phút trang có ở `https://pnhhoang20.github.io/Tracking-Tinh-so/`.

- Tài khoản GitHub miễn phí chỉ bật được Pages cho repo **công khai** (repo private cần gói Pro).
- Trang GitHub Pages ai có link cũng xem được (không đặt mã xem được), và mã sheet nằm trong `index.html`.

## Chạy trên máy nhà, có mã xem (không bắt buộc)

```bash
python server.py        # http://localhost:5600
```

Chép `cau-hinh-mau.txt` thành `cau-hinh.txt`, điền `SO_XANH_KEY`. Người ngoài chỉ xem được bằng `https://ten-mien/?key=<mã>`.
Đưa lên mạng bằng Cloudflare Tunnel: thêm route (vd `so.xosohuu.com` → `http://localhost:5600`).
