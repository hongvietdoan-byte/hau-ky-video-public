#!/usr/bin/env python3
"""Biến bảng số liệu (Excel, CSV, Google Sheet) thành video báo cáo động cho hk-motion.

  python bao_cao.py doc       du_lieu.xlsx [--trang "Tên trang"]          # xem bảng đọc được
  python bao_cao.py phan-tich du_lieu.csv                                 # loại cột, biểu đồ đề xuất, nhận xét
  python bao_cao.py tao       du_lieu.csv --ra canh.json [--chu-de toi-hien-dai] [--ti-le 9:16]
                              [--tieu-de "Báo cáo tháng 12"] [--phu-de "..."] [--toi-da 6] [--cot "Doanh thu"]

Nguồn: file .csv/.tsv/.txt, .xlsx (đọc bằng openpyxl nếu có, không có thì tự đọc), hoặc đường link Google Sheet đã
chia sẻ "Bất kỳ ai có đường liên kết". Dữ liệu chỉ đọc trên máy người dùng: không gửi đi đâu. Với Google Sheet, máy chỉ
tải bảng về (như bấm Tải xuống CSV), không cần đăng nhập.
Chỉ dùng thư viện chuẩn của Python (openpyxl là tuỳ chọn).
"""
import argparse
import csv
import datetime as _dt
import io
import json
import math
import os
import re
import sys
import urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)
import zipfile
import xml.etree.ElementTree as ET

# ----------------------------------------------------------------------------- số kiểu Việt Nam

DON_VI_DUOI = [("%", "%"), ("tỷ", " tỷ"), ("tỉ", " tỷ"), ("triệu", " tr"), ("tr", " tr"), ("nghìn", "k"), ("ngàn", "k"),
               ("vnđ", "đ"), ("vnd", "đ"), ("đ", "đ"), ("₫", "đ"), ("$", "$"), ("usd", "$"), ("k", "k")]


def doc_so(x):
    """'12.500' -> 12500, '12,5' -> 12.5, '1,234.5' -> 1234.5, '15%' -> 15. Trả (số hoặc None, đơn vị, số lẻ)."""
    if x is None:
        return None, "", 0
    if isinstance(x, bool):
        return None, "", 0
    if isinstance(x, (int, float)):
        if isinstance(x, float) and math.isnan(x):
            return None, "", 0
        return float(x), "", (0 if float(x) == int(x) else min(2, len(repr(float(x)).split(".")[1])))
    s = str(x).strip().lower().replace("\u00a0", " ")
    if not s:
        return None, "", 0
    dv = ""
    for k, v in DON_VI_DUOI:
        if s.endswith(k) and re.search(r"\d", s[: -len(k)] or ""):
            s, dv = s[: -len(k)].strip(), v
            break
        if s.startswith(k) and k in ("$",) and re.search(r"\d", s[len(k):]):
            s, dv = s[len(k):].strip(), v
            break
    s = s.replace(" ", "")
    am = s.startswith("(") and s.endswith(")")
    s = s.strip("()+")
    if not re.fullmatch(r"-?[\d.,]+", s) or not re.search(r"\d", s):
        return None, "", 0
    if "," in s and "." in s:
        s2 = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:  # 1,234,567 hoặc 1,234 -> nghìn (kiểu Anh); 12,5 -> thập phân (kiểu Việt)
        p = s.split(",")
        nghin = len(p) > 2 or (len(p[1]) == 3 and p[0].lstrip("-") not in ("0", ""))
        s2 = s.replace(",", "") if nghin else s.replace(",", ".")
    elif "." in s:  # 12.500 -> nghìn (kiểu Việt); 12.5 -> thập phân
        p = s.split(".")
        nghin = len(p) > 2 or (len(p[1]) == 3 and p[0].lstrip("-") not in ("0", ""))
        s2 = s.replace(".", "") if nghin else s
    else:
        s2 = s
    try:
        v = float(s2)
    except ValueError:
        return None, "", 0
    le = len(s2.split(".")[1]) if "." in s2 else 0
    return (-v if am else v), dv, min(le, 2)


fmt_so = C.fmt_so


def fmt_pt(x):
    x = float(x)
    if abs(x) >= 10 or abs(x - round(x)) < 0.05:
        return fmt_so(round(x), 0)
    return fmt_so(x, 1)


def gon(v, dv=""):
    """Số gọn để hiện trên biểu đồ: 1.240.000 -> ('1,2', ' tr'). Trả (chuỗi số, đơn vị)."""
    a = abs(v)
    if dv == "%" or a < 10000:
        return fmt_so(v, 0 if (a >= 100 or v == int(v)) else 1), dv
    for nguong, hau in ((1e9, " tỷ"), (1e6, " tr"), (1e3, "k")):
        if a >= nguong:
            x = v / nguong
            so = fmt_so(x, 0 if abs(x) >= 100 else 1)
            so = so[:-2] if so.endswith(",0") else so
            them = dv.strip() if dv.strip() and dv.strip() not in ("k", "tr", "tỷ") else ""
            return so, hau + (" " + them if them else "")
    return fmt_so(v, 0), dv


# ----------------------------------------------------------------------------- đọc bảng


def doc_csv_text(text):
    text = text.lstrip("\ufeff")
    mau = text[:4096]
    try:
        dl = csv.Sniffer().sniff(mau, delimiters=",;\t|").delimiter
    except csv.Error:
        dl = ";" if mau.count(";") > mau.count(",") else ("\t" if "\t" in mau else ",")
    return [r for r in csv.reader(io.StringIO(text), delimiter=dl)]


def doc_file_text(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "utf-16", "cp1258", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def _cot_so(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    c = 0
    for ch in m.group(1):
        c = c * 26 + ord(ch) - 64
    return c - 1, int(m.group(2)) - 1


def doc_xlsx_tu_lam(path, ten_trang=None):
    """Đọc .xlsx không cần thư viện: lấy giá trị đã lưu (kết quả công thức), không đọc định dạng."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    sheets = [(s.get("name"), s.get("{%s}id" % ns["r"])) for s in wb.find("m:sheets", ns)]
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    ten, rid = sheets[0]
    if ten_trang:
        hop = [s for s in sheets if s[0].strip().lower() == ten_trang.strip().lower()]
        if not hop:
            raise SystemExit("Không có trang '%s'. Có: %s" % (ten_trang, ", ".join(s[0] for s in sheets)))
        ten, rid = hop[0]
    tgt = rels[rid].lstrip("/")
    tgt = tgt if tgt.startswith("xl/") else "xl/" + tgt
    root = ET.fromstring(z.read(tgt))
    o = {}
    for c in root.iter("{%s}c" % ns["m"]):
        ci, ri = _cot_so(c.get("r"))
        t = c.get("t")
        v = c.find("m:v", ns)
        if t == "s" and v is not None:
            val = ss[int(v.text)]
        elif t == "inlineStr":
            val = "".join(x.text or "" for x in c.iter("{%s}t" % ns["m"]))
        elif t == "b" and v is not None:
            val = v.text == "1"
        elif v is not None and v.text is not None:
            val = v.text if t == "str" else (float(v.text) if re.fullmatch(r"-?[\d.]+(E[-+]?\d+)?", v.text, re.I) else v.text)
        else:
            continue
        o[(ri, ci)] = val
    if not o:
        return [], [s[0] for s in sheets]
    nr, nc = max(k[0] for k in o) + 1, max(k[1] for k in o) + 1
    return [[o.get((r, c), "") for c in range(nc)] for r in range(nr)], [s[0] for s in sheets]


def doc_xlsx(path, ten_trang=None):
    try:
        import openpyxl  # tuỳ chọn
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[ten_trang] if ten_trang else wb.worksheets[0]
        rows = [[("" if v is None else v) for v in r] for r in ws.iter_rows(values_only=True)]
        return rows, wb.sheetnames
    except ImportError:
        return doc_xlsx_tu_lam(path, ten_trang)


def link_google(url):
    m = re.search(r"docs\.google\.com/spreadsheets/d/([A-Za-z0-9_-]+)", url)
    if not m:
        return None
    gid = re.search(r"[#&?]gid=(\d+)", url)
    return "https://docs.google.com/spreadsheets/d/%s/export?format=csv%s" % (m.group(1), "&gid=" + gid.group(1) if gid else "")


def doc_nguon(nguon, ten_trang=None):
    """Trả (các dòng, mô tả nguồn)."""
    g = link_google(nguon) if nguon.startswith("http") else None
    if nguon.startswith("http"):
        if not g:
            raise SystemExit("Chỉ đọc được đường link Google Sheet (docs.google.com/spreadsheets/...). File khác: tải về máy rồi đưa đường dẫn.")
        try:
            with urllib.request.urlopen(urllib.request.Request(g, headers={"User-Agent": "bao-cao-so-lieu"}), timeout=30) as r:
                kieu = r.headers.get("Content-Type", "")
                body = r.read().decode("utf-8", "replace")
        except Exception as e:
            raise SystemExit("Không tải được Google Sheet (%s). Kiểm tra mạng và quyền chia sẻ." % e)
        if "text/csv" not in kieu and body.lstrip().startswith("<"):
            raise SystemExit("Google Sheet chưa chia sẻ công khai. Mở trang tính > Chia sẻ > Quyền truy cập chung: "
                             "'Bất kỳ ai có đường liên kết' (Người xem), hoặc Tệp > Tải xuống > CSV rồi đưa file.")
        return doc_csv_text(body), "Google Sheet"
    if not os.path.isfile(nguon):
        raise SystemExit("Không thấy file: %s" % nguon)
    duoi = os.path.splitext(nguon)[1].lower()
    if duoi in (".xlsx", ".xlsm"):
        rows, ds = doc_xlsx(nguon, ten_trang)
        return rows, "Excel (trang: %s)" % (ten_trang or ds[0])
    if duoi == ".xls":
        raise SystemExit("File .xls đời cũ: mở bằng Excel/LibreOffice và lưu thành .xlsx hoặc .csv.")
    return doc_csv_text(doc_file_text(nguon)), "CSV"


def lam_sach(rows):
    """Bỏ dòng/cột trống, tìm dòng tiêu đề (dòng đầu có nhiều ô chữ), gộp tiêu đề trùng."""
    rows = [[("" if c is None else c) for c in r] for r in rows]
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if not rows:
        raise SystemExit("Bảng trống.")
    nc = max(len(r) for r in rows)
    rows = [list(r) + [""] * (nc - len(r)) for r in rows]
    giu = [j for j in range(nc) if any(str(r[j]).strip() for r in rows)]
    rows = [[r[j] for j in giu] for r in rows]
    # dòng tiêu đề: dòng đầu tiên mà phần lớn ô có chữ (bỏ dòng tên báo cáo chỉ có 1 ô)
    h = 0
    for i, r in enumerate(rows[:6]):
        co = [c for c in r if str(c).strip()]
        if len(co) >= max(2, 0.6 * len(r)):
            h = i
            break
    head = [str(c).strip() or "Cột %d" % (j + 1) for j, c in enumerate(rows[h])]
    seen = {}
    for j, x in enumerate(head):
        if x in seen:
            seen[x] += 1
            head[j] = "%s (%d)" % (x, seen[x])
        else:
            seen[x] = 1
    data = [r for r in rows[h + 1:] if not re.match(r"^\s*(tổng|tong|total|cộng|sum)\b", str(r[0]).strip().lower())]
    tong = [r for r in rows[h + 1:] if r not in data]
    return head, data, tong

# ----------------------------------------------------------------------------- phân tích

TU_THOI_GIAN = ("năm", "nam", "tháng", "thang", "quý", "quy", "tuần", "tuan", "ngày", "ngay", "kỳ", "ky", "thời gian", "thoi gian",
                "date", "day", "week", "month", "year", "quarter", "period", "time", "mùa", "mua", "đợt")
RE_TG = re.compile(r"^(t|th|tháng|thang|q|quý|quy|w|tuần|tuan|m)\s*\.?\s*\d{1,2}(/\d{2,4})?$|^(19|20)\d{2}$|^\d{1,2}/\d{2,4}$|"
                   r"^\d{4}-\d{2}(-\d{2})?$|^\d{1,2}/\d{1,2}(/\d{2,4})?$|^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", re.I)
TU_TI_LE = ("%", "tỉ lệ", "tỷ lệ", "ti le", "tỷ trọng", "tỉ trọng", "cơ cấu", "co cau", "share", "phần trăm", "thị phần")


def la_thoi_gian(ten, gia_tri):
    t = ten.lower()
    if any(re.search(r"(^|\s)%s($|\s)" % re.escape(k), t) for k in TU_THOI_GIAN):
        return True
    gt = [str(v).strip() for v in gia_tri if str(v).strip()]
    return bool(gt) and sum(bool(RE_TG.match(v)) for v in gt) >= 0.8 * len(gt)


DV_TIEU_DE = {"tỷ": " tỷ", "tỉ": " tỷ", "tỷ đồng": " tỷ", "triệu": " tr", "tr": " tr", "triệu đồng": " tr", "nghìn": "k", "ngàn": "k",
              "k": "k", "%": "%", "đ": "đ", "vnđ": "đ", "đồng": "đ", "usd": "$", "$": "$"}


def ten_sach(ten):
    """'Doanh thu (tỷ)' -> 'Doanh thu'."""
    return re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*$", "", ten).strip() or ten


def dv_tieu_de(ten):
    m = re.search(r"[\(\[]\s*([^\)\]]+?)\s*[\)\]]\s*$", ten)
    return DV_TIEU_DE.get(m.group(1).lower()) if m else None


def phan_loai(head, data):
    cot = []
    for j, ten in enumerate(head):
        gt = [r[j] for r in data]
        co = [v for v in gt if str(v).strip()]
        so = [doc_so(v) for v in co]
        ok = [x for x in so if x[0] is not None]
        dv = max({x[1] for x in ok} or {""}, key=lambda d: sum(1 for x in ok if x[1] == d)) if ok else ""
        la_so = bool(co) and len(ok) >= 0.8 * len(co)
        # cột năm (2021, 2022...) là thời gian, không phải số đo
        if la_so and all(x[0] == int(x[0]) and 1900 <= x[0] <= 2100 for x in ok) and (la_thoi_gian(ten, gt) or j == 0):
            la_so = False
        kieu = "so" if la_so else ("thoi_gian" if la_thoi_gian(ten, gt) else "nhan")
        if kieu == "so" and not dv and dv_tieu_de(ten):
            dv = dv_tieu_de(ten)
        if kieu == "so" and any(k in ten.lower() for k in TU_TI_LE):
            dv = dv or "%"
        cot.append({"ten": ten, "kieu": kieu, "don_vi": dv,
                    "le": max([x[2] for x in ok] + [0]) if la_so else 0, "trong": len(gt) - len(co)})
    return cot


def chuoi_tg(v):
    if isinstance(v, float) and 20000 < v < 80000:  # số ngày kiểu Excel
        return (_dt.date(1899, 12, 30) + _dt.timedelta(days=int(v))).strftime("%d/%m/%Y")
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    if isinstance(v, (_dt.date, _dt.datetime)):
        return v.strftime("%d/%m/%Y")
    return str(v).strip()


def so_cua(r, j):
    return doc_so(r[j])[0]


def chon_bieu_do(head, data, cot, uu_tien=None):
    """Trả danh sách trang: mỗi trang {loai, khoi (spec khối hk-motion), nhan_xet, tieu_de}."""
    tg = [j for j, c in enumerate(cot) if c["kieu"] == "thoi_gian"]
    nh = [j for j, c in enumerate(cot) if c["kieu"] == "nhan"]
    so = [j for j, c in enumerate(cot) if c["kieu"] == "so"]
    if uu_tien:
        so = [j for j in so if head[j] in uu_tien] + [j for j in so if head[j] not in uu_tien]
    if not so:
        raise SystemExit("Không thấy cột số nào. Cột đọc được: %s" % ", ".join("%s (%s)" % (c["ten"], c["kieu"]) for c in cot))
    trang = []
    # dạng dài: thời gian + nhãn + 1 số  -> xoay thành bảng rộng
    if tg and nh and len(so) >= 1:
        jt, jn, js = tg[0], nh[0], so[0]
        ky, muc = [], []
        bang = {}
        for r in data:
            k, m, v = chuoi_tg(r[jt]), str(r[jn]).strip(), so_cua(r, js)
            if v is None or not m:
                continue
            if k not in ky:
                ky.append(k)
            if m not in muc:
                muc.append(m)
            bang[(k, m)] = v
        if len(ky) >= 2 and len(muc) >= 2:
            return trang_rong(ky, muc, lambda k, m: bang.get((k, m), 0.0), ten_sach(head[js]), cot[js], head[jt])
    jx = tg[0] if tg else (nh[0] if nh else None)
    if jx is None:  # không có cột nhãn: dùng số thứ tự dòng
        nhan = ["%d" % (i + 1) for i in range(len(data))]
    else:
        nhan = [chuoi_tg(r[jx]) if cot[jx]["kieu"] == "thoi_gian" else str(r[jx]).strip() for r in data]
    la_tg = bool(tg) and jx == tg[0]
    # dạng rộng theo thời gian: thời gian + nhiều cột số (mỗi cột một mục) -> đua cột
    if la_tg and len(so) >= 3 and len(data) >= 3:
        ky = nhan
        muc = [head[j] for j in so]
        don_vi = cot[so[0]]["don_vi"]
        tr = trang_rong(ky, muc, lambda k, m: so_cua(data[ky.index(k)], so[muc.index(m)]) or 0.0, "", cot[so[0]], head[jx])
        return tr
    # mặt hàng + 2 cột số trông như hai kỳ -> so sánh kỳ
    if not la_tg and len(so) >= 2 and la_hai_ky(head[so[0]], head[so[1]]):
        j0, j1 = so[0], so[1]
        dl = [{"nhan": n, "truoc": so_cua(r, j0) or 0, "nay": so_cua(r, j1) or 0} for n, r in zip(nhan, data)][:4]
        trang.append({"loai": "so-sanh-ky", "tieu_de": "%s so với %s" % (head[j1], head[j0]),
                      "khoi": {"khoi": "so-sanh-ky", "ky": [head[j0], head[j1]], "du_lieu": dl},
                      "nhan_xet": nx_so_sanh(dl)})
        tong0, tong1 = sum(d["truoc"] for d in dl), sum(d["nay"] for d in dl)
        if tong0:
            trang.insert(0, trang_kpi("Tổng %s" % head[j1], tong1, tong0, cot[j1]["don_vi"], cot[j1]["le"], head[j0]))
        if len(data) >= 3:
            trang.append(trang_bang(head, data, [jx, j0, j1] if jx is not None else [j0, j1], cot))
        return trang
    js = so[0]
    gt = [so_cua(r, js) for r in data]
    cap = [(n, v) for n, v in zip(nhan, gt) if v is not None and n]
    if not cap:
        raise SystemExit("Cột '%s' không có số đọc được." % head[js])
    dv = cot[js]["don_vi"]
    if la_tg:
        trang.append(trang_kpi(ten_sach(head[js]) + " " + cap[-1][0], cap[-1][1], cap[-2][1] if len(cap) >= 2 else None, dv, cot[js]["le"],
                               cap[-2][0] if len(cap) >= 2 else ""))
        if len(cap) >= 5:
            trang.append(trang_duong(ten_sach(head[js]), cap, dv))
        else:
            trang.append(trang_cot(ten_sach(head[js]), cap, dv, sap_xep=False))
    else:
        tong = sum(v for _, v in cap)
        la_phan = (dv == "%" or any(k in head[js].lower() for k in TU_TI_LE) or abs(tong - 100) < 1.5) and len(cap) <= 6 and all(v >= 0 for _, v in cap)
        if la_phan:
            trang.append(trang_tron(ten_sach(head[js]), cap))
        else:
            trang.append(trang_cot(ten_sach(head[js]), cap, dv, sap_xep=True))
    if len(so) >= 2 and len(data) >= 3:
        trang.append(trang_bang(head, data, ([jx] if jx is not None else []) + so[:2], cot))
    return trang


def la_hai_ky(a, b):
    a, b = a.lower(), b.lower()
    ya, yb = re.search(r"(19|20)\d{2}", a), re.search(r"(19|20)\d{2}", b)
    if ya and yb:
        return True
    cap = (("trước", "nay"), ("cũ", "mới"), ("kế hoạch", "thực tế"), ("mục tiêu", "thực tế"), ("tháng trước", "tháng này"),
           ("kỳ trước", "kỳ này"), ("last", "this"), ("before", "after"), ("plan", "actual"))
    return any(x in a and y in b for x, y in cap) or bool(re.search(r"(t|q|tháng|quý)\s*\d", a) and re.search(r"(t|q|tháng|quý)\s*\d", b))


def trang_rong(ky, muc, lay, ten_so, c, ten_tg):
    """Bảng thời gian x mục: đua cột (đủ kỳ) + so sánh hai kỳ cuối + KPI mục dẫn đầu."""
    dv = c["don_vi"]
    tr = []
    gia = {m: [lay(k, m) for k in ky] for m in muc}
    cuoi = sorted(muc, key=lambda m: -gia[m][-1])
    dau = sorted(muc, key=lambda m: -gia[m][0])
    if len(ky) >= 3 and len(muc) >= 3:
        tr.append({"loai": "dua-cot", "tieu_de": ten_so or "Xếp hạng theo %s" % ten_tg.lower(),
                   "khoi": {"khoi": "dua-cot", "ky": ky, "muc": [{"ten": m, "gia_tri": [round(v, 2) for v in gia[m]]} for m in muc],
                            "so_hien": min(7, len(muc)), "moi_ky": 1.1 if len(ky) <= 8 else 0.7},
                   "nhan_xet": (("%s vươn lên dẫn đầu ở %s" % (cuoi[0], ky[-1])) if cuoi[0] != dau[0] else
                                ("%s dẫn đầu suốt từ %s đến %s" % (cuoi[0], ky[0], ky[-1]))),
                   "dai": round(1.6 + 1.1 * len(ky) if len(ky) <= 8 else 1.6 + 0.7 * len(ky), 2)})
    if len(ky) >= 2:
        dl = [{"nhan": m, "truoc": round(gia[m][-2], 2), "nay": round(gia[m][-1], 2)} for m in cuoi[:4]]
        tr.append({"loai": "so-sanh-ky", "tieu_de": "%s so với %s" % (ky[-1], ky[-2]),
                   "khoi": {"khoi": "so-sanh-ky", "ky": [ky[-2], ky[-1]], "du_lieu": dl, "don_vi": dv}, "nhan_xet": nx_so_sanh(dl)})
    tong = [sum(gia[m][i] for m in muc) for i in range(len(ky))]
    if len(ky) >= 5:
        tr.insert(0, trang_duong("Tổng " + (ten_so.lower() if ten_so else "%d mục theo %s" % (len(muc), ten_tg.lower())), list(zip(ky, tong)), dv))
    tr.insert(0, trang_kpi("Tổng %s" % ky[-1], tong[-1], tong[-2] if len(ky) >= 2 else None, dv, c["le"], ky[-2] if len(ky) >= 2 else ""))
    return tr


def gt_hien(v, dv, le=None):
    s, d = gon(v, dv)
    return s + d


def trang_kpi(nhan, v, truoc, dv, le, ten_truoc):
    k = {"khoi": "the-kpi", "nhan": nhan, "so": gt_hien(v, dv)}
    nx = ""
    if truoc:
        thay = (v - truoc) / abs(truoc) * 100
        k["thay_doi"] = round(thay, 1)
        k["so_voi"] = "so với %s" % ten_truoc if ten_truoc else "so với kỳ trước"
        nx = "%s %s%% so với %s" % ("Tăng" if thay >= 0 else "Giảm", fmt_pt(abs(thay)), ten_truoc or "kỳ trước")
    # thẻ KPI đã có ô % thay đổi, nên không lặp lại thành dòng nhận xét; nhận xét vẫn có trong 'phan-tich'
    return {"loai": "the-kpi", "tieu_de": None, "khoi": k, "nhan_xet": nx, "an_nhan_xet": True}


def trang_duong(ten, cap, dv):
    dau, cuoi = cap[0][1], cap[-1][1]
    imax = max(range(len(cap)), key=lambda i: cap[i][1])
    nx = ""
    if dau:
        thay = (cuoi - dau) / abs(dau) * 100
        nx = "%s %s%% từ %s đến %s" % ("Tăng" if thay >= 0 else "Giảm", fmt_pt(abs(thay)), cap[0][0], cap[-1][0])
        if imax != len(cap) - 1:
            nx += ", đỉnh ở %s (%s)" % (cap[imax][0], gt_hien(cap[imax][1], dv))
    he = he_so(max(abs(v) for _, v in cap), dv)
    return {"loai": "bieu-do-duong", "tieu_de": ten,
            "khoi": {"khoi": "bieu-do-duong", "du_lieu": [{"nhan": n, "gia_tri": round(v / he[0], 2)} for n, v in cap], "don_vi": he[1]},
            "nhan_xet": nx}


def he_so(vmax, dv):
    if dv == "%" or vmax < 10000:
        return 1.0, dv
    for ng, hau in ((1e9, " tỷ"), (1e6, " tr"), (1e3, "k")):
        if vmax >= ng:
            return ng, hau
    return 1.0, dv


def trang_cot(ten, cap, dv, sap_xep=True):
    if sap_xep:
        cap = sorted(cap, key=lambda x: -x[1])
    con = cap[:8] if len(cap) > 8 else cap
    he = he_so(max(abs(v) for _, v in con), dv)
    nx = ""
    if len(con) >= 2:
        a, b = max(con, key=lambda x: x[1]), min(con, key=lambda x: x[1])
        nx = "%s cao nhất với %s" % (a[0], gt_hien(a[1], dv))
        if b[1] > 0 and a[1] / b[1] >= 1.8:
            nx += ", gấp %s lần %s" % (fmt_so(a[1] / b[1], 1).replace(",0", ""), b[0])
    td = ten if not sap_xep or len(cap) <= 8 else "Top %d %s" % (len(con), ten.lower())
    return {"loai": "bieu-do-cot", "tieu_de": td,
            "khoi": {"khoi": "bieu-do-cot", "du_lieu": [{"nhan": n, "gia_tri": round(v / he[0], 2)} for n, v in con], "don_vi": he[1]},
            "nhan_xet": nx}


def trang_tron(ten, cap):
    tong = sum(v for _, v in cap) or 1
    cap = sorted(cap, key=lambda x: -x[1])
    a = cap[0]
    return {"loai": "bieu-do-tron", "tieu_de": ten,
            "khoi": {"khoi": "bieu-do-tron", "du_lieu": [{"nhan": n, "gia_tri": round(v, 2)} for n, v in cap]},
            "nhan_xet": "%s chiếm phần lớn nhất, %s%%" % (a[0], fmt_pt(a[1] / tong * 100))}


def nx_so_sanh(dl):
    td = [(d["nhan"], (d["nay"] - d["truoc"]) / abs(d["truoc"]) * 100) for d in dl if d["truoc"]]
    if not td:
        return ""
    td.sort(key=lambda x: -x[1])
    s = "%s tăng mạnh nhất (+%s%%)" % (td[0][0], fmt_pt(td[0][1])) if td[0][1] > 0 else "Tất cả đều giảm"
    giam = [n for n, x in td if x < 0]
    if giam and td[0][1] > 0:
        s += ", %s giảm" % (", ".join(giam[:2]))
    return s


def trang_bang(head, data, cols, cot):
    cols = [j for j in cols if j is not None][:4]
    dong = []
    for r in data[:6]:
        dong.append([gt_hien(so_cua(r, j), cot[j]["don_vi"]) if cot[j]["kieu"] == "so" and so_cua(r, j) is not None
                     else (chuoi_tg(r[j]) if cot[j]["kieu"] == "thoi_gian" else str(r[j]).strip()) for j in cols])
    return {"loai": "bang", "tieu_de": "Chi tiết", "khoi": {"khoi": "bang", "cot": [head[j] for j in cols], "dong": dong},
            "nhan_xet": "" if len(data) <= 6 else "Hiện 6/%d dòng đầu" % len(data)}

# ----------------------------------------------------------------------------- tạo canh.json


# Video dọc: giữ biểu đồ trong vùng an toàn của TikTok/Reels/Shorts (tránh cột nút bên phải từ 86% bề ngang)
VI_TRI_DOC = {"bieu-do-duong": (0.5, 0.45), "dua-cot": (0.47, 0.42), "bieu-do-tron": (0.47, 0.42), "the-kpi": (0.47, 0.45),
              "bieu-do-cot": (0.47, 0.46), "so-sanh-ky": (0.47, 0.45), "bang": (0.47, 0.45)}
RONG_DOC = {"bieu-do-duong": 0.64, "dua-cot": 0.74, "bieu-do-cot": 0.72, "so-sanh-ky": 0.72, "bang": 0.76}


def tao_spec(trang, tieu_de, phu_de, chu_de, ti_le, dai, nguon_txt):
    W, H = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}[ti_le]
    doc = H > W
    canh = []
    chuyen = ["truot-trai", "cheo"]
    if tieu_de:
        lop = [{"loai": "chu", "noi_dung": tieu_de, "hieu_ung": "hien-mat-na", "co": 104 if doc else 96, "font": "tieu-de",
                "vi_tri": [W * (0.47 if doc else 0.5), H * (0.44 if doc else 0.42)], "bd": 0.2, "rong_toi_da": W * (0.76 if doc else 0.8)}]
        if phu_de:
            lop.append({"loai": "chu", "noi_dung": phu_de, "hieu_ung": "phong-chu-mo", "co": 52 if doc else 46, "font": "noi-dung",
                        "vi_tri": [W * (0.47 if doc else 0.5), H * (0.56 if doc else 0.6)], "bd": 0.6, "bong": False, "mau": None})
            lop[-1].pop("mau")
        canh.append({"dai": 3.4, "lop": lop, "camera": {"tu": {"zoom": 1.0}, "den": {"zoom": 1.04}, "easing": "inOutSine"}})
    for i, t in enumerate(trang):
        k = dict(t["khoi"])
        k["loai"] = "khoi"
        if doc and "vi_tri" not in k:  # dời biểu đồ lên để dòng nhận xét nằm trong vùng an toàn của app dọc
            k["vi_tri"] = [W * VI_TRI_DOC.get(k["khoi"], (0.5, 0.46))[0], H * VI_TRI_DOC.get(k["khoi"], (0.5, 0.46))[1]]
            if k["khoi"] in RONG_DOC and "rong" not in k:
                k["rong"] = W * RONG_DOC[k["khoi"]]
        if t.get("tieu_de") and k["khoi"] not in ("the-kpi",):
            k["tieu_de"] = t["tieu_de"]
        lop = [k]
        if t.get("nhan_xet") and not t.get("an_nhan_xet"):
            lop.append({"loai": "chu", "noi_dung": t["nhan_xet"], "hieu_ung": ("hien-mat-na", "phong-chu-mo", "tach-dong")[i % 3],
                        "co": 60 if doc else 46, "font": "nhan",
                        "vi_tri": [W * (0.47 if doc else 0.5), H * (0.76 if doc else 0.88)], "rong_toi_da": W * (0.74 if doc else 0.8), "bd": 1.0, "bong": False, "ten": "nhan_xet"})
        d = t.get("dai") or dai
        canh.append({"dai": d, "lop": lop, "camera": {"tu": {"zoom": 1.0}, "den": {"zoom": 1.025}, "easing": "inOutSine"},
                     "chuyen_canh": {"kieu": chuyen[i % 2], "dai": 0.5} if canh else None, "ghi_chu": t["loai"]})
        if canh[-1]["chuyen_canh"] is None:
            canh[-1].pop("chuyen_canh")
    if nguon_txt:  # dòng nguồn nhỏ ở cảnh cuối
        canh[-1]["lop"].append({"loai": "chu", "noi_dung": "Nguồn: " + nguon_txt, "hieu_ung": "khong", "co": 50 if doc else 36,
                                "font": "noi-dung", "vi_tri": [W / 2, H * (0.12 if doc else 0.94)], "bd": 0.3, "bong": False,
                                "vao": {"kieu": "mo", "dai": 0.4}, "mo": 0.75, "ten": "nguon"})
    return {"khung": {"rong": W, "cao": H, "fps": 30}, "chu_de": chu_de, "vignette": 0.1, "nhoe_chuyen_dong": 0.5, "canh": canh,
            "am_thanh": {"sfx_tu_dong": True},
            "_mau": "bao-cao"}


def main():
    ap = argparse.ArgumentParser(description="Bảng số liệu -> video báo cáo động (hk-motion)")
    sub = ap.add_subparsers(dest="lenh", required=True)
    for ten in ("doc", "phan-tich", "tao"):
        a = sub.add_parser(ten)
        a.add_argument("nguon", help="file .csv/.xlsx hoặc link Google Sheet đã chia sẻ")
        a.add_argument("--trang", help="tên trang (sheet) trong file Excel")
        if ten in ("phan-tich", "tao"):
            a.add_argument("--cot", action="append", help="ưu tiên cột số này (dùng nhiều lần được)")
        if ten == "tao":
            a.add_argument("--ra", required=True)
            a.add_argument("--chu-de", default="toi-hien-dai")
            a.add_argument("--ti-le", default="9:16", choices=["9:16", "16:9", "1:1", "4:5"])
            a.add_argument("--tieu-de")
            a.add_argument("--phu-de")
            a.add_argument("--nguon-ghi", help="dòng 'Nguồn: ...' ở cuối video")
            a.add_argument("--dai", type=float, default=4.6, help="giây mỗi trang (đua cột tự dài hơn)")
            a.add_argument("--toi-da", type=int, default=6, help="số trang biểu đồ tối đa")
    g = ap.parse_args()
    rows, mo_ta = doc_nguon(g.nguon, g.trang)
    head, data, tong = lam_sach(rows)
    if g.lenh == "doc":
        print("Nguồn: %s | %d dòng dữ liệu, %d cột%s" % (mo_ta, len(data), len(head), " | bỏ %d dòng tổng" % len(tong) if tong else ""))
        print(" | ".join(head))
        for r in data[:15]:
            print(" | ".join(chuoi_tg(c) if isinstance(c, float) else str(c) for c in r))
        if len(data) > 15:
            print("... (%d dòng nữa)" % (len(data) - 15))
        return
    cot = phan_loai(head, data)
    trang = chon_bieu_do(head, data, cot, g.cot)
    if g.lenh == "phan-tich":
        print(json.dumps({"nguon": mo_ta, "so_dong": len(data), "bo_dong_tong": len(tong),
                          "cot": cot, "trang_de_xuat": [{"loai": t["loai"], "tieu_de": t.get("tieu_de"), "nhan_xet": t.get("nhan_xet")}
                                                        for t in trang]}, ensure_ascii=False, indent=1))
        return
    trang = trang[: g.toi_da]
    spec = tao_spec(trang, g.tieu_de, g.phu_de, g.chu_de, g.ti_le, g.dai, g.nguon_ghi)
    with open(g.ra, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    print("Đã tạo %s: %d cảnh (%s), chủ đề %s, %s. Dựng: python <hk-motion>/scripts/motion.py dung %s --ra bao_cao.mp4"
          % (g.ra, len(spec["canh"]), ", ".join(t["loai"] for t in trang), g.chu_de, g.ti_le, g.ra))


if __name__ == "__main__":
    main()
