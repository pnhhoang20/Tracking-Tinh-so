"""Trang xem "Sổ xanh" (vé giao / vé ế từng người bán theo ngày) – đọc trực tiếp từ Google Sheet của đại lý.

- Sheet: mỗi ngày một tab tên "15/12/2026" (có tab viết "05/12/2026", "9/12/2026"). Sheet đang chia sẻ
  "ai có link đều xem được" -> đọc bản HTML công khai (htmlview), giữ nguyên màu ô, chữ gạch ngang, ô gộp.
- Chỉ lấy vùng như ảnh chụp: cột A–M (STT … GHI CHÚ + cột ghi "T"/"Lệch"), từ dòng 1 đến dòng ngay sau "Tổng".
  Cột "TIỀN BÁN ĐƯỢC" và phần "VÉ Ế :" bên dưới không hiện.
- Cập nhật trực tiếp: trang hỏi /api 15 giây/lần; máy chủ giữ bản đọc của mỗi tab 10 giây (nhiều người
  xem cùng lúc vẫn chỉ hỏi Google tối đa 1 lần / 10 giây / tab). Danh sách tab đọc lại 5 phút/lần.
- Quyền xem do server.py kiểm (localhost hoặc ?key=<SO_XANH_KEY>).
"""
import hashlib
import html as htmllib
import json
import os
import re
import threading
import time
import urllib.request
from datetime import date as Date, datetime, timedelta, timezone

SHEET_ID = os.environ.get("SO_XANH_SHEET", "19cC39PYQsuVAe0XcCG_kTBjriXqBBTJzYtRuf2siJV8")
BASE = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}"
VN_TZ = timezone(timedelta(hours=7))
MAX_COLS = 13            # A–M
SHEET_TTL = 10           # giây giữ bản đọc 1 tab
LIST_TTL = 300           # giây giữ danh sách tab
TIMEOUT = 20
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"

_lock = threading.Lock()
_tabs = {"at": 0, "data": {}}          # {"2026-12-15": gid}
_cache = {}                            # gid -> {"at": t, "data": {...}}
_gid_locks = {}


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "vi,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read().decode("utf-8", "replace")


def _parse_name(name):
    """'15/12/2026', '05/12/2026', '9/12/2026', '05/04/2026' -> '2026-12-15'; tab khác (T2, CN…) -> None."""
    m = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", name)
    if not m:
        return None
    try:
        return Date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def tabs():
    """{ngày ISO: gid} – đọc từ trang htmlview (có danh sách tab), giữ 5 phút. Lỗi mạng -> dùng bản cũ."""
    now = time.time()
    if now - _tabs["at"] < LIST_TTL and _tabs["data"]:
        return _tabs["data"]
    with _lock:
        if now - _tabs["at"] < LIST_TTL and _tabs["data"]:
            return _tabs["data"]
        try:
            page = _get(f"{BASE}/htmlview")
            found = {}
            for name, gid in re.findall(r'items\.push\(\{name: "((?:[^"\\]|\\.)*)", pageUrl: "[^"]*", gid: "(\d+)"', page):
                iso = _parse_name(json.loads(f'"{name}"'))
                if iso and iso not in found:  # trùng ngày: lấy tab đứng trước (tab mới thường ở đầu)
                    found[iso] = gid
            if found:
                _tabs.update(at=now, data=found)
        except Exception as e:
            print(f"Sổ xanh: lỗi đọc danh sách tab: {e}")
            _tabs["at"] = now - LIST_TTL + 30  # thử lại sau 30 giây
        return _tabs["data"]


ATTR_RE = re.compile(r'(\w+)="([^"]*)"')
CELL_RE = re.compile(r"<td([^>]*)>(.*?)</td>", re.S)


def _clean_inner(inner):
    """Nội dung ô do Google dựng (đã thoát ký tự). Bỏ link / script phòng xa, giữ div / span / br."""
    inner = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", inner, flags=re.S | re.I)
    inner = re.sub(r"</?a\b[^>]*>", "", inner, flags=re.I)
    return re.sub(r"\s(on\w+|href|src)=\"[^\"]*\"", "", inner)


def _text(inner):
    return htmllib.unescape(re.sub(r"<[^>]+>", "", inner)).strip()


def parse_sheet(page):
    """HTML htmlview của 1 tab -> {"css", "cols", "rows"}; rows = [[{"cls","cs","rs","html","t"}]]
    đã cắt còn cột A–M và đến dòng sau "Tổng"."""
    css = []
    for sel, body in re.findall(r"\.ritz \.waffle \.(s\d+)\{([^}]*)\}", page):
        body = re.sub(r"font-family:[^;]*;", "", body)  # docs-VNI-Times… -> dùng phông của trang
        css.append(f".sx .{sel}{{{body}}}")
    table = page[page.find("<table"):page.find("</table>")]
    widths = [int(w) for w in re.findall(r'<th id="\d+C\d+" style="width:(\d+)px;?"', table)][:MAX_COLS]
    if len(widths) == MAX_COLS:  # cột M ghi "T" / "Lệch": trên Google chữ tràn sang cột N trống -> nới rộng
        widths[-1] = max(widths[-1], 120)
    body = table[table.find("<tbody"):]
    raw_rows = re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S)
    rows, busy, last = [], {}, None   # busy[(r, c)] = ô bị ô gộp phía trên chiếm
    for r, tr in enumerate(raw_rows):
        c, out = 0, []
        for attrs, inner in CELL_RE.findall(tr):
            while busy.get((r, c)):
                c += 1
            a = dict(ATTR_RE.findall(attrs))
            cs, rs = int(a.get("colspan", 1)), int(a.get("rowspan", 1))
            for dr in range(rs):
                for dc in range(cs):
                    if dr or dc:
                        busy[(r + dr, c + dc)] = True
            if c < MAX_COLS:
                cls = a.get("class", "")
                out.append({"cls": cls if re.fullmatch(r"[\w -]*", cls) else "", "c": c,
                            "cs": min(cs, MAX_COLS - c), "rs": rs, "html": _clean_inner(inner), "t": _text(inner)})
            c += cs
        rows.append(out)
        if last is None and out and out[0]["t"].lower().startswith("tổng"):
            last = r + 1
        if last is not None and r >= last:
            break
    if last is None:  # không thấy dòng "Tổng": lấy tới dòng cuối còn chữ trong 45 dòng đầu
        rows = rows[:45]
        while rows and not any(x["t"] for x in rows[-1]):
            rows.pop()
    for r, row in enumerate(rows):  # ô gộp dọc vượt quá vùng cắt
        for x in row:
            x["rs"] = min(x["rs"], len(rows) - r)
    return {"css": "\n".join(css), "cols": widths, "rows": rows}


def sheet(gid):
    """Bản đọc của 1 tab, giữ SHEET_TTL giây. Lỗi -> trả bản cũ kèm "loi"."""
    with _lock:
        lk = _gid_locks.setdefault(gid, threading.Lock())
    with lk:
        cached = _cache.get(gid)
        if cached and time.time() - cached["at"] < SHEET_TTL:
            return cached["data"]
        try:
            data = parse_sheet(_get(f"{BASE}/htmlview/sheet?headers=false&gid={gid}"))
            data["sig"] = hashlib.blake2b(json.dumps(data["rows"], ensure_ascii=False).encode(), digest_size=8).hexdigest()
            data["luc"] = datetime.now(VN_TZ).strftime("%H:%M:%S")
            _cache[gid] = {"at": time.time(), "data": data}
            if len(_cache) > 60:  # chỉ giữ các tab mở gần đây
                for k in sorted(_cache, key=lambda k: _cache[k]["at"])[:20]:
                    _cache.pop(k, None)
            return data
        except Exception as e:
            print(f"Sổ xanh: lỗi đọc tab {gid}: {e}")
            if cached:
                return dict(cached["data"], loi="Mạng chậm, đang hiện bản đọc lúc " + cached["data"]["luc"])
            return {"loi": "Chưa đọc được Google Sheet, đang thử lại…", "rows": [], "css": "", "cols": []}


def api(ngay):
    """/api?ngay=15-12-2026 (bỏ trống = hôm nay, chưa có tab hôm nay -> tab gần nhất trước đó)."""
    t = tabs()
    dates = sorted(t)
    if not dates:
        return {"loi": "Chưa đọc được danh sách ngày trong Google Sheet, đang thử lại…", "dates": []}
    iso = None
    m = re.fullmatch(r"(\d{1,2})-(\d{1,2})-(\d{4})", ngay or "")
    if m:
        try:
            iso = Date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            iso = None
    if iso not in t:
        today = datetime.now(VN_TZ).date().isoformat()
        past = [d for d in dates if d <= today]
        iso = past[-1] if past else dates[0]
        chosen = False
    else:
        chosen = True
    data = dict(sheet(t[iso]))
    data.update(ngay=iso, dates=dates, chon=chosen)
    return data


PAGE = r"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Sổ xanh – Vé nhận theo ngày</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='90'%3E%F0%9F%93%97%3C/text%3E%3C/svg%3E">
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Arial,Helvetica,sans-serif;background:#eef1f4;color:#111}
header{position:sticky;top:0;z-index:5;background:#0b5d3b;color:#fff;padding:8px 10px;display:flex;flex-wrap:wrap;
  gap:8px;align-items:center;justify-content:center;box-shadow:0 2px 6px rgba(0,0,0,.2)}
header h1{font-size:18px;margin:0 8px 0 0;white-space:nowrap}
.nav{display:flex;gap:6px;align-items:center}
button,select{font:inherit;font-size:17px;border-radius:8px;border:1px solid #0b5d3b;min-height:44px;touch-action:manipulation}
button{background:#fff;color:#0b5d3b;font-weight:bold;padding:0 14px;cursor:pointer;white-space:nowrap}
button:disabled{opacity:.4;cursor:default}
select{padding:0 8px;background:#fff;color:#111;font-weight:bold}
.st{font-size:14px;white-space:nowrap;opacity:.95}
.st .dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#7CFC9A;margin-right:5px;animation:nh 1.6s infinite}
.st.err .dot{background:#ffb4a8;animation:none}
@keyframes nh{50%{opacity:.25}}
main{padding:10px;overflow-x:auto}
.wrap{width:max-content;margin:0 auto;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.15)}
.msg{text-align:center;padding:40px 10px;font-size:18px;color:#555}
.sx table{border-collapse:collapse;table-layout:fixed}
.sx td{overflow:hidden;vertical-align:bottom;font-size:13px;line-height:1.25;height:24px}
.sx td.moi{animation:moi 4s ease-out}
@keyframes moi{0%,40%{box-shadow:inset 0 0 0 3px #ff9800;background-color:#fff3c4}}
@media (prefers-reduced-motion:reduce){.st .dot,.sx td.moi{animation:none}}
#zoom{font-size:18px;padding:0 10px}
@media (max-width:600px){header{padding:6px;gap:6px}header h1{font-size:16px;margin:0}
  .nav{width:100%}select{flex:1 1 auto;min-width:0}
  button,select{font-size:16px;min-height:42px}button{padding:0 9px}.st{font-size:13px;width:100%;text-align:center}}
@media print{header{display:none}body{background:#fff}main{padding:0}.wrap{box-shadow:none}}
</style>
<style id="sheet-css"></style>
</head><body>
<header>
  <h1>📗 Sổ xanh</h1>
  <div class="nav">
    <button id="prev" title="Ngày trước">‹</button>
    <select id="ngay" aria-label="Chọn ngày"></select>
    <button id="next" title="Ngày sau">›</button>
    <button id="homnay">Hôm nay</button>
    <button id="zoom" title="Đổi cỡ bảng">🔍</button>
  </div>
  <div class="st" id="st"><span class="dot"></span><span id="st-t">Đang tải…</span></div>
</header>
<main><div class="msg" id="msg">Đang tải sổ…</div><div class="wrap sx" id="sx" hidden></div></main>
<script>
(function () {
  var KEY = new URLSearchParams(location.search).get('key') || '';
  var POLL = 15000, timer = null, cur = null, sig = null, lastCells = null, loading = false;
  var $ = function (id) { return document.getElementById(id); };
  var THU = ['Chủ Nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
  function dmy(iso) { var p = iso.split('-'); return p[2] + '-' + p[1] + '-' + p[0]; }
  function label(iso) { var p = iso.split('-'), d = new Date(+p[0], p[1] - 1, +p[2]);
    return THU[d.getDay()] + ' ' + p[2] + '/' + p[1] + '/' + p[0]; }
  function shortLabel(iso) { var p = iso.split('-'), d = new Date(+p[0], p[1] - 1, +p[2]), w = d.getDay();
    return (w ? 'T' + (w + 1) : 'CN') + ', ' + p[2] + '/' + p[1] + '/' + p[0]; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }

  function render(d) {
    $('sheet-css').textContent = d.css || '';
    var h = '<table><colgroup>';
    (d.cols || []).forEach(function (w) { h += '<col style="width:' + w + 'px">'; });
    h += '</colgroup><tbody>';
    var cells = [];
    d.rows.forEach(function (row, r) {
      h += '<tr>';
      row.forEach(function (x) {
        var key = r + ':' + x.c, changed = lastCells && lastCells[key] !== undefined && lastCells[key] !== x.t
          || lastCells && lastCells[key] === undefined && x.t;
        cells[key] = x.t;
        h += '<td class="' + esc(x.cls) + (changed ? ' moi' : '') + '"' + (x.cs > 1 ? ' colspan="' + x.cs + '"' : '') +
             (x.rs > 1 ? ' rowspan="' + x.rs + '"' : '') + '>' + x.html + '</td>';
      });
      h += '</tr>';
    });
    $('sx').innerHTML = h + '</tbody></table>';
    lastCells = cells;
    $('sx').hidden = !d.rows.length; $('msg').hidden = !!d.rows.length;
    fit();
    if (!d.rows.length) $('msg').textContent = d.loi || 'Tab ngày này chưa có số liệu.';
  }

  function fillDates(d) {
    var sel = $('ngay');
    if (sel.options.length !== d.dates.length) {
      sel.innerHTML = d.dates.slice().reverse().map(function (iso) {
        return '<option value="' + iso + '">' + shortLabel(iso) + '</option>'; }).join('');
    }
    sel.value = d.ngay;
    var i = d.dates.indexOf(d.ngay);
    $('prev').disabled = i <= 0; $('next').disabled = i >= d.dates.length - 1;
    $('prev').title = i > 0 ? 'Ngày trước: ' + label(d.dates[i - 1]) : '';
    $('next').title = i < d.dates.length - 1 ? 'Ngày sau: ' + label(d.dates[i + 1]) : '';
  }

  function load(iso, isPoll) {
    if (loading && isPoll) return;
    loading = true; clearTimeout(timer);
    var q = '?ngay=' + (iso ? dmy(iso) : '') + (KEY ? '&key=' + encodeURIComponent(KEY) : '');
    fetch('/api' + q, {cache: 'no-store'}).then(function (r) {
      if (!r.ok) throw new Error(r.status); return r.json();
    }).then(function (d) {
      if (!d.dates || !d.dates.length) throw new Error(d.loi || 'trống');
      var sameDay = d.ngay === cur;
      if (!sameDay) { lastCells = null; sig = null; }
      cur = d.ngay; fillDates(d);
      if (d.sig !== sig) { render(d); sig = d.sig; }
      document.title = 'Sổ xanh ' + label(d.ngay);
      var u = new URL(location.href); u.searchParams.set('ngay', dmy(d.ngay));
      history.replaceState(null, '', u);
      $('st').className = 'st' + (d.loi ? ' err' : '');
      $('st-t').textContent = d.loi || ('Trực tiếp · cập nhật lúc ' + d.luc);
    }).catch(function () {
      $('st').className = 'st err';
      $('st-t').textContent = '📶 Mất kết nối, đang thử lại…';
      if (!cur) $('msg').textContent = 'Mạng đang chậm, đang thử tải lại…';
    }).then(function () {
      loading = false;
      if (!document.hidden) timer = setTimeout(function () { load(cur, true); }, POLL);
    });
  }

  // Vừa màn hình (mặc định trên điện thoại) <-> cỡ thật (kéo ngang để xem). Nhớ lựa chọn trên máy này.
  var big = localStorage.getItem('sx-big') === '1';
  function fit() {
    var t = $('sx').querySelector('table'); if (!t) return;
    $('sx').style.zoom = 1;
    var room = $('sx').parentNode.clientWidth - 20, w = t.offsetWidth;
    var z = big || w <= room ? 1 : Math.max(0.3, room / w);
    $('sx').style.zoom = z;
    $('zoom').textContent = big ? '↔' : '🔍';
    $('zoom').title = big ? 'Thu bảng vừa màn hình' : 'Phóng to chữ (kéo ngang để xem)';
    $('zoom').hidden = w <= room && !big;
  }
  $('zoom').onclick = function () { big = !big; localStorage.setItem('sx-big', big ? '1' : '0'); fit(); };
  window.addEventListener('resize', fit);
  $('ngay').onchange = function () { load(this.value); };
  $('prev').onclick = function () { var s = $('ngay'); if (s.selectedIndex < s.options.length - 1) load(s.options[s.selectedIndex + 1].value); };
  $('next').onclick = function () { var s = $('ngay'); if (s.selectedIndex > 0) load(s.options[s.selectedIndex - 1].value); };
  $('homnay').onclick = function () { load(null); };
  document.addEventListener('visibilitychange', function () {
    clearTimeout(timer); if (!document.hidden) load(cur, true);
  });
  var start = new URLSearchParams(location.search).get('ngay');
  var m = start && start.match(/^(\d{1,2})-(\d{1,2})-(\d{4})$/);
  load(m ? m[3] + '-' + ('0' + m[2]).slice(-2) + '-' + ('0' + m[1]).slice(-2) : null);
})();
</script>
</body></html>
"""


def page_html():
    return PAGE
