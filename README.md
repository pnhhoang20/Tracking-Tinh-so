# Tracking-Tinh-so – Sổ xanh

Website chỉ để **xem** "Sổ xanh" (vé nhận theo ngày, vé giao / gửi thêm / vé ế từng người bán) của Đại lý vé số Hữu,
lấy **trực tiếp** từ Google Sheet "SỔ XANH LỚN" – sửa trên sheet là trang tự cập nhật (khoảng 15 giây, Google có thể chậm thêm vài chục giây).

- Mỗi ngày một tab tên `15/12/2026`; trang có ô chọn ngày, nút ‹ › và "Hôm nay".
- Hiện đúng vùng của sổ: cột A–M (STT … GHI CHÚ), đến dòng sau "Tổng"; giữ màu ô, chữ gạch ngang, ô gộp.
- Điện thoại: bảng tự thu vừa màn hình, nút 🔍 để phóng to.

## Chạy

```bash
python server.py        # http://localhost:5600
```

Chỉ dùng thư viện chuẩn Python 3.9+. Cấu hình: chép `cau-hinh-mau.txt` thành `cau-hinh.txt` rồi điền `SO_XANH_KEY`.

## Xem từ ngoài

Người ngoài chỉ xem được khi link có mã: `https://ten-mien/?key=<SO_XANH_KEY>` (không có mã → "Không tìm thấy").
Đưa lên mạng bằng Cloudflare Tunnel đang có: thêm route mới (vd `so.xosohuu.com` → `http://localhost:5600`).

Google Sheet phải giữ chia sẻ **"Bất kỳ ai có đường liên kết – Người xem"** (trang đọc bản HTML công khai của sheet).
