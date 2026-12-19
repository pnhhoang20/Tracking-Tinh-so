# Tracking-Tinh-so – Sổ xanh

Website chỉ để **xem** "Sổ xanh" (vé nhận theo ngày, vé giao / gửi thêm / vé ế từng người bán) của Đại lý vé số Hữu,
lấy **trực tiếp** từ Google Sheet "SỔ XANH LỚN": sửa trên sheet là trang tự cập nhật (15 giây/lần, Google có thể chậm thêm vài chục giây).

- Mỗi ngày một tab tên `15/12/2026`; trang có ô chọn ngày, nút ‹ › và "Hôm nay". Link có ngày: `?ngay=15-12-2026`.
- Hiện đúng vùng của sổ: cột A–M (STT … GHI CHÚ), đến dòng sau "Tổng"; giữ màu ô, chữ gạch ngang, ô gộp.
- Điện thoại: bảng tự thu vừa màn hình, nút 🔍 để phóng to.

Toàn bộ nằm trong `index.html` (trình duyệt đọc thẳng Google Sheet), không cần máy chủ.
Google Sheet phải giữ chia sẻ **"Bất kỳ ai có đường liên kết – Người xem"**.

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
