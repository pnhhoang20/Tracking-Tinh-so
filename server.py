"""Website Sổ xanh – xem trực tiếp Google Sheet vé giao / vé ế theo ngày.

Chạy:  python server.py      rồi mở http://localhost:5600
Chỉ dùng thư viện chuẩn Python (3.9+).

Cấu hình: file cau-hinh.txt cạnh server.py (KEY=giá trị, chép từ cau-hinh-mau.txt) hoặc biến môi trường
(biến môi trường đặt sẵn được ưu tiên):
- SO_XANH_KEY : mã xem từ ngoài, mở https://ten-mien/?key=<mã>. Trống = chỉ xem được ngay trên máy chủ.
- SO_XANH_SHEET: mã Google Sheet (mặc định sổ "SỔ XANH LỚN" của đại lý).
- PORT (mặc định 5600), LISTEN (mặc định 127.0.0.1 – chỉ nhận từ chính máy, vd cloudflared).
"""
import gzip
import hashlib
import hmac
import json
import os
import re
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).parent


def load_config():
    """Đọc cau-hinh.txt (KEY=giá trị, dòng # là chú thích) vào os.environ – trước khi import so_xanh."""
    f = ROOT / "cau-hinh.txt"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip()
            if k and v and k not in os.environ:
                os.environ[k] = v


load_config()
import so_xanh  # noqa: E402

PORT = int(os.environ.get("PORT", "5600"))
NOT_FOUND = ("<!DOCTYPE html><html lang=vi><meta charset=utf-8><meta name=robots content=noindex>"
             "<title>Không tìm thấy</title><p style='font:18px Arial;text-align:center;margin-top:60px'>"
             "Không tìm thấy trang.</p></html>").encode("utf-8")
SECURITY = [("X-Robots-Tag", "noindex, nofollow"), ("Referrer-Policy", "no-referrer"),
            ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY")]


class Handler(BaseHTTPRequestHandler):
    server_version = "SoXanh"
    sys_version = ""

    def log_message(self, fmt, *args):
        ip = self.headers.get("Cf-Connecting-Ip") or self.client_address[0] if self.headers else self.client_address[0]
        line = re.sub(r"([?&]key=)[^&\s\"]*", r"\1***", fmt % args)  # không ghi mã xem vào nhật ký
        sys.stdout.write(f"{datetime.now(so_xanh.VN_TZ):%d/%m %H:%M:%S} {ip} {line}\n")
        sys.stdout.flush()

    def log_request(self, code="-", size="-"):
        if urlparse(self.path).path == "/api" and str(code) == "200":
            return  # trang hỏi 15 giây/lần: không làm đầy nhật ký
        super().log_request(code, size)

    def is_local(self):
        """Mở ngay trên máy chủ. Qua Cloudflare yêu cầu cũng đến từ 127.0.0.1 nhưng có kèm header -> người ngoài."""
        return (self.client_address[0] in ("127.0.0.1", "::1")
                and not self.headers.get("Cf-Connecting-Ip") and not self.headers.get("X-Forwarded-For"))

    def has_key(self, query):
        key = os.environ.get("SO_XANH_KEY", "")
        given = parse_qs(query).get("key", [""])[0]
        return bool(key) and hmac.compare_digest(given.encode(), key.encode())

    def send_body(self, body, ctype, status=200):
        etag = f'W/"{hashlib.blake2b(body, digest_size=8).hexdigest()}"'
        if status == 200 and self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        gz = len(body) > 1024 and "gzip" in self.headers.get("Accept-Encoding", "")
        if gz:
            body = gzip.compress(body, 6)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")  # dữ liệu riêng: Cloudflare / trình duyệt không lưu
        if status == 200:
            self.send_header("ETag", etag)
        if gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        for k, v in SECURITY:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/robots.txt":
            return self.send_body(b"User-agent: *\nDisallow: /\n", "text/plain; charset=utf-8")
        if url.path == "/health":
            return self.send_body(b'{"status":"ok"}', "application/json")
        if url.path not in ("/", "/api") or not (self.is_local() or self.has_key(url.query)):
            return self.send_body(NOT_FOUND, "text/html; charset=utf-8", 404)
        if url.path == "/":
            return self.send_body(so_xanh.page_html().encode("utf-8"), "text/html; charset=utf-8")
        data = so_xanh.api(parse_qs(url.query).get("ngay", [""])[0])
        self.send_body(json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    do_HEAD = do_GET


if __name__ == "__main__":
    listen = os.environ.get("LISTEN", "127.0.0.1").strip() or "127.0.0.1"
    print(f"Sổ xanh đang chạy tại http://localhost:{PORT}")
    if not os.environ.get("SO_XANH_KEY"):
        print("Chưa đặt SO_XANH_KEY: chỉ xem được ngay trên máy này")
    ThreadingHTTPServer.request_queue_size = 64
    ThreadingHTTPServer((listen, PORT), Handler).serve_forever()
