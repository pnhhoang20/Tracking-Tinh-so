"""Lưu sẵn các tab ĐÃ KHÓA của Google Sheet "SỔ XANH LỚN" thành file JSON trong data/ -> website (GitHub Pages)
hiện ngay, không phải chờ Google (file sheet ~396 tab, Google trả 1 tab mất 0,3–15 giây).

- Tab "đã khóa" = tab có bảo vệ cả trang (Dữ liệu > Bảo vệ trang tính, kể cả kiểu "chỉ cảnh báo").
- Lấy danh sách tab + khóa qua Google Sheets API (cần GOOGLE_API_KEY – sheet đang chia sẻ công khai nên khóa API
  thường là đủ), hoặc từ file JSON cùng dạng kết quả API (--meta, dùng khi chạy tay).
- Mỗi lần chạy: lưu tab mới khóa, xóa bản lưu của tab đã mở khóa, đọc lại một nhóm bản lưu (xoay vòng) để bắt
  trường hợp sửa tab khóa kiểu "chỉ cảnh báo". Ghi data/index.json: {"tabs": {ngày: gid}, "khoa": [ngày…]}.
- Chỉ thư viện chuẩn Python. Chạy: python tools/luu_tab_khoa.py   (GitHub Actions chạy 30 phút/lần)

Cách cắt bảng phải giống parseSheet trong index.html (cột A–M, đến dòng sau "Tổng").
"""
import argparse
import html as htmllib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date as Date, datetime, timedelta, timezone
from pathlib import Path

SHEET_ID = "19cC39PYQsuVAe0XcCG_kTBjriXqBBTJzYtRuf2siJV8"
BASE = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}"
DATA = Path(__file__).resolve().parent.parent / "data"
VN_TZ = timezone(timedelta(hours=7))
MAX_COLS = 13
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  thử lại ({e})")
            time.sleep(3 * (i + 1))


def parse_name(name):
    m = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", name)
    if not m:
        return None
    try:
        return Date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def load_meta(meta_file):
    """[(ngày ISO, gid, đã khóa)] theo thứ tự tab trong file."""
    if meta_file:
        meta = json.loads(Path(meta_file).read_text(encoding="utf-8"))
    else:
        key = os.environ.get("GOOGLE_API_KEY", "").strip()
        if not key:
            sys.exit("Thiếu GOOGLE_API_KEY (hoặc --meta): không biết tab nào đã khóa -> không làm gì.")
        fields = "sheets(properties(sheetId,title),protectedRanges(range,warningOnly))"
        url = (f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}?"
               + urllib.parse.urlencode({"fields": fields, "key": key}))
        meta = json.loads(get(url))
    out, seen = [], set()
    for sh in meta.get("sheets", []):
        iso = parse_name(sh["properties"]["title"])
        if not iso or iso in seen:  # trùng ngày: lấy tab đứng trước (giống trang web)
            continue
        seen.add(iso)
        # khóa cả trang: range chỉ có sheetId (không giới hạn dòng / cột)
        locked = any(set(p.get("range", {})) <= {"sheetId"} for p in sh.get("protectedRanges") or [])
        out.append((iso, str(sh["properties"]["sheetId"]), locked))
    return out


ATTR_RE = re.compile(r'(\w+)="([^"]*)"')
CELL_RE = re.compile(r"<td([^>]*)>(.*?)</td>", re.S)


def clean_inner(inner):
    inner = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", inner, flags=re.S | re.I)
    inner = re.sub(r"</?a\b[^>]*>", "", inner, flags=re.I)
    return re.sub(r"\s(on\w+|href|src)=\"[^\"]*\"", "", inner)


def parse_sheet(page):
    """Giống parseSheet (index.html). Ô gọn: bỏ khóa mặc định (cs/rs = 1, cls rỗng) và bỏ "html" khi chỉ là chữ."""
    css = []
    for sel, body in re.findall(r"\.ritz \.waffle \.(s\d+)\{([^}]*)\}", page):
        body = re.sub(r"font-family:[^;]*;", "", body)
        body = re.sub(r"(\d+)px (solid|dotted|dashed|double)", r"calc(\1px * var(--bz, 1)) \2", body, flags=re.I)
        css.append(f".sx .{sel}{{{body}}}")
    table = page[page.find('<table class="waffle'):]
    table = table[:table.find("</table>")]
    if not table:
        raise ValueError("Không thấy bảng")
    cols = [int(w) for w in re.findall(r'<th id="\d+C\d+" style="width:\s*(\d+)px;?"', table)][:MAX_COLS]
    if len(cols) == MAX_COLS:
        cols[-1] = max(cols[-1], 120)
    raw_rows = re.findall(r"<tr[^>]*>(.*?)</tr>", table[table.find("<tbody"):], re.S)
    rows, busy, last = [], set(), None
    for r, tr in enumerate(raw_rows):
        c, out = 0, []
        for attrs, inner in CELL_RE.findall(tr):
            while (r, c) in busy:
                c += 1
            a = dict(ATTR_RE.findall(attrs))
            cs, rs = int(a.get("colspan", 1)), int(a.get("rowspan", 1))
            for dr in range(rs):
                for dc in range(cs):
                    if dr or dc:
                        busy.add((r + dr, c + dc))
            if c < MAX_COLS:
                cls = a.get("class", "")
                html = clean_inner(inner)
                t = htmllib.unescape(re.sub(r"<[^>]+>", "", html)).strip()
                x = {"c": c, "t": t}
                if re.fullmatch(r"[\w -]+", cls):
                    x["cls"] = cls
                if min(cs, MAX_COLS - c) > 1:
                    x["cs"] = min(cs, MAX_COLS - c)
                if rs > 1:
                    x["rs"] = rs
                if "<" in html or htmllib.unescape(html).strip() != t:
                    x["html"] = html
                out.append(x)
            c += cs
        rows.append(out)
        if last is None and out and out[0]["t"].lower().startswith("tổng"):
            last = r + 1
        if last is not None and r >= last:
            break
    if last is None:
        rows = rows[:45]
        while rows and not any(x["t"] for x in rows[-1]):
            rows.pop()
    for r, row in enumerate(rows):
        for x in row:
            if x.get("rs", 1) > len(rows) - r:
                x["rs"] = len(rows) - r
            if x.get("rs") == 1:
                del x["rs"]
    return {"css": "\n".join(css), "cols": cols, "rows": rows}


def save_tab(iso, gid):
    data = parse_sheet(get(f"{BASE}/htmlview/sheet?headers=false&gid={gid}"))
    if not data["rows"]:
        raise ValueError("bảng trống")
    data["gid"] = gid
    data["luu"] = datetime.now(VN_TZ).strftime("%d/%m/%Y %H:%M")
    path = DATA / f"{iso}.json"
    new = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    # chỉ ghi khi số liệu đổi (không ghi lại chỉ vì giờ lưu khác -> không tạo commit thừa)
    if not old or json.loads(old).get("rows") != data["rows"] or json.loads(old).get("css") != data["css"]:
        path.write_text(new, encoding="utf-8")
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", help="file JSON dạng kết quả Sheets API (sheets[].properties, protectedRanges)")
    ap.add_argument("--lam-moi", type=int, default=12, help="tối đa số bản lưu đọc lại để đối chiếu mỗi lượt (mặc định 12)")
    ap.add_argument("--luong", type=int, default=4, help="số tab đọc song song")
    args = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    meta = load_meta(args.meta)
    tabs = {iso: gid for iso, gid, _ in meta}
    locked = {iso: gid for iso, gid, lk in meta if lk}
    print(f"{len(tabs)} tab ngày, {len(locked)} tab đã khóa")

    removed = 0
    for f in DATA.glob("????-??-??.json"):
        if f.stem not in locked:  # đã mở khóa / đã xóa tab -> trang đọc trực tiếp từ Google
            f.unlink()
            removed += 1
    missing = [iso for iso in locked if not (DATA / f"{iso}.json").exists()]
    # Đối chiếu xoay vòng không cần ghi trạng thái: chia các tab đã lưu thành nhóm theo lượt chạy 30 phút trong ngày
    # (48 lượt) -> mỗi tab được đọc lại khoảng 1 lần / ngày. --lam-moi 0 = bỏ đối chiếu.
    have = sorted(iso for iso in locked if iso not in missing)
    now = datetime.now(VN_TZ)
    slot = (now.hour * 60 + now.minute) // 30
    refresh = [iso for i, iso in enumerate(have) if i % 48 == slot][:args.lam_moi] if args.lam_moi else []
    todo = missing + refresh
    print(f"Lưu mới {len(missing)}, đối chiếu lại {len(refresh)}, bỏ {removed} tab đã mở khóa")

    done, changed, failed = set(), 0, []

    def work(iso):
        try:
            return iso, save_tab(iso, locked[iso]), None
        except Exception as e:
            return iso, False, e

    with ThreadPoolExecutor(args.luong) as pool:
        for iso, ch, err in pool.map(work, todo):
            if err:
                failed.append(iso)
                print(f"  {iso}: lỗi {err}")
                continue
            done.add(iso)
            changed += ch
            if ch:
                print(f"  {iso}: đã lưu")

    khoa = sorted(iso for iso in locked if (DATA / f"{iso}.json").exists())
    index = {"tabs": dict(sorted(tabs.items())), "khoa": khoa}
    (DATA / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Xong: {len(khoa)} tab có bản lưu, {changed} tab thay đổi, lỗi {len(failed)}")
    if failed and len(failed) == len(todo) and todo:
        sys.exit(1)


if __name__ == "__main__":
    main()
