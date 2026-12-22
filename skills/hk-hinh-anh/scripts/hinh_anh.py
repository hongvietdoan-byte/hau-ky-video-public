#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hinh_anh.py: tìm, vẽ, tạo và chuẩn bị hình cho video motion. Luôn ghi rõ nguồn và giấy phép.

Bắt buộc: Python 3.9+, Pillow, numpy. Tuỳ chọn: resvg-py (SVG), rembg (tách lớp), opencv (vá nền đẹp hơn).

  python hinh_anh.py tim  "mountain sunrise" --ra hinh/ [--nguon openverse|wikimedia|pexels|pixabay] [--so 8] [--huong doc]
  python hinh_anh.py lay  hinh/ --chon 3 [--ten canh1]      # tải bản lớn của ứng viên số 3 (ảnh hoặc video)
  python hinh_anh.py tim-video "city night drone" --ra broll/ [--nguon pexels|pixabay] [--huong doc] [--dai-toi-da 20]
  python hinh_anh.py ve   hinh.svg --ra hinh.png [--rong 2160]
  python hinh_anh.py nen  --kieu toa-sang --mau "#ff375f,#1a0010" --ra nen.png [--kt 1080x1920]
  python hinh_anh.py tach-lop anh.jpg --ra thu_muc/          # -> lop_truoc.png + nen_va.png cho hiệu ứng 2.5D
  python hinh_anh.py ai   "mô tả" --ra ai.png --nha-cung-cap openai|gemini --dong-y-tra-phi
  python hinh_anh.py xem  thu_muc/ [--ra to_xem.jpg]         # tờ xem nhiều ảnh có số thứ tự
  python hinh_anh.py nguon thu_muc/ [--ra NGUON_HINH.txt]    # gom dòng ghi nguồn để dán vào mô tả video

Mặc định chỉ lấy ảnh được DÙNG THƯƠNG MẠI và được CHỈNH SỬA (cắt, phủ chữ, làm motion).
"""
import argparse, base64, io, json, math, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError as e:  # pragma: no cover
    sys.exit("Thiếu thư viện: %s. Cài: python -m pip install numpy pillow" % e)

UA = "hau-ky-video/0.5 (video motion skill)"
RS = Image.Resampling if hasattr(Image, "Resampling") else Image
FILE_NGUON = "nguon_hinh.json"


def tai(url, headers=None, timeout=40):
    h = {"User-Agent": UA}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def tai_json(url, headers=None, data=None, timeout=60):
    h = {"User-Agent": UA}
    h.update(headers or {})
    body = json.dumps(data).encode() if data is not None else None
    if body is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, headers=h, data=body)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def doc_nguon(thu_muc):
    p = os.path.join(thu_muc, FILE_NGUON)
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {"ung_vien": [], "da_dung": []}


def ghi_nguon(thu_muc, d):
    with open(os.path.join(thu_muc, FILE_NGUON), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)

# ----------------------------------------------------------------------------- tìm ảnh

GP_THUONG_MAI = ("cc0", "pdm", "by", "by-sa", "public domain", "cc by", "cc by-sa", "cc-by", "cc-by-sa", "pexels", "pixabay")


def tim_openverse(q, so, huong, thuong_mai):
    p = {"q": q, "page_size": min(so, 20), "mature": "false"}
    if thuong_mai:
        p["license_type"] = "commercial,modification"
    if huong:
        p["aspect_ratio"] = {"doc": "tall", "ngang": "wide", "vuong": "square"}[huong]
    d = tai_json("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(p))
    out = []
    for r in d.get("results", []):
        gp = (r.get("license") or "").lower()
        out.append({"nguon": "Openverse/" + (r.get("source") or r.get("provider") or ""), "tieu_de": r.get("title") or "",
                    "tac_gia": r.get("creator") or "không rõ", "giay_phep": ("CC " + gp.upper() + " " + (r.get("license_version") or "")).strip()
                    if gp not in ("cc0", "pdm") else gp.upper(), "link_giay_phep": r.get("license_url") or "",
                    "trang": r.get("foreign_landing_url") or "", "url_nho": r.get("thumbnail") or r.get("url"),
                    "url_lon": r.get("url"), "rong": r.get("width"), "cao": r.get("height"),
                    "can_ghi_nguon": gp not in ("cc0", "pdm"), "giu_giay_phep": gp.endswith("sa")})
    return out


def tim_wikimedia(q, so, huong, thuong_mai):
    p = {"action": "query", "format": "json", "generator": "search", "gsrsearch": "filetype:bitmap " + q, "gsrnamespace": 6,
         "gsrlimit": min(so * 2, 40), "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 640}
    d = tai_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
    out = []
    for pg in (d.get("query", {}).get("pages", {}) or {}).values():
        ii = (pg.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        g = lambda k: re.sub(r"<[^>]+>", "", (md.get(k) or {}).get("value", "")).strip()
        gp = g("LicenseShortName")
        gpl = gp.lower()
        if thuong_mai and (not any(k in gpl for k in ("cc0", "public domain", "cc by", "pd")) or "nc" in gpl or "nd" in gpl):
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if huong == "doc" and w > h or huong == "ngang" and h > w:
            continue
        out.append({"nguon": "Wikimedia Commons", "tieu_de": pg.get("title", ""), "tac_gia": g("Artist") or "không rõ",
                    "giay_phep": gp, "link_giay_phep": g("LicenseUrl"), "trang": ii.get("descriptionurl", ""),
                    "url_nho": ii.get("thumburl") or ii.get("url"), "url_lon": ii.get("url"), "rong": w, "cao": h,
                    "can_ghi_nguon": g("AttributionRequired").lower() != "false" and "public domain" not in gpl and "cc0" not in gpl,
                    "giu_giay_phep": "sa" in gpl})
        if len(out) >= so:
            break
    return out


def tim_pexels(q, so, huong, thuong_mai):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        sys.exit("Pexels cần khoá miễn phí: tạo ở pexels.com/api rồi đặt biến môi trường PEXELS_API_KEY.")
    p = {"query": q, "per_page": min(so, 40)}
    if huong:
        p["orientation"] = {"doc": "portrait", "ngang": "landscape", "vuong": "square"}[huong]
    d = tai_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(p), {"Authorization": key})
    return [{"nguon": "Pexels", "tieu_de": ph.get("alt", ""), "tac_gia": ph.get("photographer", ""), "giay_phep": "Pexels License",
             "link_giay_phep": "https://www.pexels.com/license/", "trang": ph.get("url", ""),
             "url_nho": ph["src"].get("medium"), "url_lon": ph["src"].get("original"), "rong": ph.get("width"), "cao": ph.get("height"),
             "can_ghi_nguon": False, "giu_giay_phep": False} for ph in d.get("photos", [])]


def tim_pixabay(q, so, huong, thuong_mai):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        sys.exit("Pixabay cần khoá miễn phí: tạo ở pixabay.com/api/docs rồi đặt biến môi trường PIXABAY_API_KEY.")
    p = {"key": key, "q": q, "per_page": max(3, min(so, 50)), "safesearch": "true"}
    if huong:
        p["orientation"] = {"doc": "vertical", "ngang": "horizontal", "vuong": "all"}[huong]
    d = tai_json("https://pixabay.com/api/?" + urllib.parse.urlencode(p))
    return [{"nguon": "Pixabay", "tieu_de": h.get("tags", ""), "tac_gia": h.get("user", ""), "giay_phep": "Pixabay Content License",
             "link_giay_phep": "https://pixabay.com/service/license-summary/", "trang": h.get("pageURL", ""),
             "url_nho": h.get("webformatURL"), "url_lon": h.get("largeImageURL"), "rong": h.get("imageWidth"), "cao": h.get("imageHeight"),
             "can_ghi_nguon": False, "giu_giay_phep": False} for h in d.get("hits", [])]


NGUON = {"openverse": tim_openverse, "wikimedia": tim_wikimedia, "pexels": tim_pexels, "pixabay": tim_pixabay}


def lenh_tim(a):
    os.makedirs(a.ra, exist_ok=True)
    nguon = a.nguon or ("pexels" if os.environ.get("PEXELS_API_KEY") else "pixabay" if os.environ.get("PIXABAY_API_KEY") else "openverse")
    try:
        kq = NGUON[nguon](a.tu_khoa, a.so, a.huong, not a.ca_phi_thuong_mai)
    except Exception as e:
        sys.exit("Không tìm được ở %s: %s. Thử --nguon khác (openverse, wikimedia, pexels, pixabay)." % (nguon, e))
    d = doc_nguon(a.ra)
    dau = len(d["ung_vien"])
    luu = []
    for r in kq[: a.so]:
        try:
            b = tai(r["url_nho"])
            im = Image.open(io.BytesIO(b)).convert("RGB")
        except Exception:
            continue
        r["so"] = dau + len(luu) + 1
        r["tu_khoa"] = a.tu_khoa
        r["file_nho"] = "_ung_vien_%02d.jpg" % r["so"]
        im.save(os.path.join(a.ra, r["file_nho"]), quality=88)
        luu.append(r)
    d["ung_vien"] += luu
    ghi_nguon(a.ra, d)
    if not luu:
        print("Không có ảnh nào (thử từ khoá tiếng Anh, ít chữ hơn, hoặc nguồn khác).")
        return
    to_xem([(str(r["so"]), os.path.join(a.ra, r["file_nho"]), "%s · %s" % (r["giay_phep"], r["nguon"].split("/")[0])) for r in luu],
           os.path.join(a.ra, "_ung_vien.jpg"))
    for r in luu:
        print("%3d. %-28s %-22s %s" % (r["so"], (r["tieu_de"] or "")[:28], r["giay_phep"][:22], r["tac_gia"][:30]))
    print("Tờ xem: %s . Chọn rồi tải bản lớn: hinh_anh.py lay %s --chon <số>" % (os.path.join(a.ra, "_ung_vien.jpg"), a.ra))


def lenh_lay(a):
    d = doc_nguon(a.thu_muc)
    r = next((x for x in d["ung_vien"] if x["so"] == a.chon), None)
    if not r:
        sys.exit("Không có ứng viên số %d" % a.chon)
    if r.get("loai") == "video":
        ten = (a.ten or "video_%02d" % a.chon) + ".mp4"
        _tai_file(r["url_lon"], os.path.join(a.thu_muc, ten))
        r2 = dict(r)
        r2["file"] = ten
        d["da_dung"] = [x for x in d["da_dung"] if x.get("file") != ten] + [r2]
        ghi_nguon(a.thu_muc, d)
        print("Đã lưu %s (%dx%d, %ss). Giấy phép: %s" % (ten, r["rong"], r["cao"], r.get("dai"), r["giay_phep"]))
        return
    b = tai(r["url_lon"], timeout=120)
    im = Image.open(io.BytesIO(b))
    im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
    if max(im.size) > a.toi_da:
        s = a.toi_da / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), RS.LANCZOS)
    ten = (a.ten or "hinh_%02d" % a.chon) + (".png" if im.mode == "RGBA" else ".jpg")
    im.save(os.path.join(a.thu_muc, ten), quality=93)
    r2 = dict(r)
    r2["file"] = ten
    d["da_dung"] = [x for x in d["da_dung"] if x.get("file") != ten] + [r2]
    ghi_nguon(a.thu_muc, d)
    print("Đã lưu %s (%dx%d). Giấy phép: %s%s" % (ten, im.width, im.height, r["giay_phep"],
                                                 "; CẦN ghi nguồn" if r["can_ghi_nguon"] else ""))

# ----------------------------------------------------------------------------- tìm video b-roll

def _chon_file_pexels(files, huong):
    """Chọn bản mp4 vừa đủ nét: cạnh dài gần 1920, không quá 2160 (đỡ nặng máy)."""
    ok = [f for f in files if (f.get("file_type") or "").endswith("mp4") and f.get("width") and f.get("height")]
    if not ok:
        return None
    def diem(f):
        dai = max(f["width"], f["height"])
        return (dai > 2160, abs(dai - 1920))
    return sorted(ok, key=diem)[0]


def tim_video_pexels(q, so, huong, dai_toi_da):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        sys.exit("Pexels cần khoá miễn phí: tạo ở pexels.com/api rồi đặt biến môi trường PEXELS_API_KEY.")
    p = {"query": q, "per_page": min(max(so * 2, 6), 40)}
    if huong:
        p["orientation"] = {"doc": "portrait", "ngang": "landscape", "vuong": "square"}[huong]
    d = tai_json("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(p), {"Authorization": key})
    kq = []
    for v in d.get("videos", []):
        if dai_toi_da and v.get("duration", 0) > dai_toi_da:
            continue
        f = _chon_file_pexels(v.get("video_files", []), huong)
        if not f:
            continue
        kq.append({"loai": "video", "nguon": "Pexels", "tieu_de": (v.get("url", "").rstrip("/").split("/")[-1] or "").replace("-", " "),
                   "tac_gia": (v.get("user") or {}).get("name", ""), "giay_phep": "Pexels License",
                   "link_giay_phep": "https://www.pexels.com/license/", "trang": v.get("url", ""),
                   "url_nho": v.get("image"), "url_lon": f["link"], "rong": f["width"], "cao": f["height"], "dai": v.get("duration"),
                   "can_ghi_nguon": False, "giu_giay_phep": False})
    return kq


def tim_video_pixabay(q, so, huong, dai_toi_da):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        sys.exit("Pixabay cần khoá miễn phí: tạo ở pixabay.com/api/docs rồi đặt biến môi trường PIXABAY_API_KEY.")
    p = {"key": key, "q": q, "per_page": max(3, min(so * 3, 100)), "safesearch": "true"}
    d = tai_json("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(p))
    kq = []
    for h in d.get("hits", []):
        if dai_toi_da and h.get("duration", 0) > dai_toi_da:
            continue
        vs = h.get("videos", {})
        f = next((vs[k] for k in ("large", "medium", "small") if vs.get(k, {}).get("url")), None)
        if not f:
            continue
        w, hh = f.get("width") or 0, f.get("height") or 0
        if huong and w and hh:  # Pixabay không lọc hướng: tự lọc
            th = "doc" if hh > w * 1.1 else "ngang" if w > hh * 1.1 else "vuong"
            if th != huong:
                continue
        kq.append({"loai": "video", "nguon": "Pixabay", "tieu_de": h.get("tags", ""), "tac_gia": h.get("user", ""),
                   "giay_phep": "Pixabay Content License", "link_giay_phep": "https://pixabay.com/service/license-summary/",
                   "trang": h.get("pageURL", ""), "url_nho": f.get("thumbnail") or vs.get("tiny", {}).get("thumbnail"),
                   "url_lon": f["url"], "rong": w, "cao": hh, "dai": h.get("duration"), "can_ghi_nguon": False, "giu_giay_phep": False})
    return kq


NGUON_VIDEO = {"pexels": tim_video_pexels, "pixabay": tim_video_pixabay}


def lenh_tim_video(a):
    os.makedirs(a.ra, exist_ok=True)
    nguon = a.nguon or ("pexels" if os.environ.get("PEXELS_API_KEY") else "pixabay" if os.environ.get("PIXABAY_API_KEY") else None)
    if not nguon:
        sys.exit("Tìm video cần khoá miễn phí của Pexels (PEXELS_API_KEY) hoặc Pixabay (PIXABAY_API_KEY). "
                 "Cả hai cho dùng thương mại, không bắt ghi nguồn. Xem SKILL.md mục 'Video b-roll'.")
    try:
        kq = NGUON_VIDEO[nguon](a.tu_khoa, a.so, a.huong, a.dai_toi_da)
    except SystemExit:
        raise
    except Exception as e:
        sys.exit("Không tìm được video ở %s: %s" % (nguon, e))
    d = doc_nguon(a.ra)
    dau = len(d["ung_vien"])
    luu = []
    for r in kq[: a.so]:
        try:
            im = Image.open(io.BytesIO(tai(r["url_nho"]))).convert("RGB")
        except Exception:
            im = Image.new("RGB", (320, 180), (40, 40, 46))
        r["so"] = dau + len(luu) + 1
        r["tu_khoa"] = a.tu_khoa
        r["file_nho"] = "_ung_vien_%02d.jpg" % r["so"]
        dv = ImageDraw.Draw(im)
        dv.polygon([(im.width / 2 - 18, im.height / 2 - 22), (im.width / 2 - 18, im.height / 2 + 22), (im.width / 2 + 22, im.height / 2)],
                   fill=(255, 255, 255))
        im.save(os.path.join(a.ra, r["file_nho"]), quality=88)
        luu.append(r)
    d["ung_vien"] += luu
    ghi_nguon(a.ra, d)
    if not luu:
        print("Không có video nào (thử từ khoá tiếng Anh ngắn hơn, bỏ --huong, hoặc tăng --dai-toi-da).")
        return
    to_xem([(str(r["so"]), os.path.join(a.ra, r["file_nho"]), "%ss · %dx%d · %s" % (r.get("dai"), r["rong"], r["cao"], r["nguon"]))
            for r in luu], os.path.join(a.ra, "_ung_vien.jpg"))
    for r in luu:
        print("%3d. %-30s %4ss %5dx%-5d %s" % (r["so"], (r["tieu_de"] or "")[:30], r.get("dai"), r["rong"], r["cao"], r["tac_gia"][:24]))
    print("Tờ xem: %s . Chọn rồi tải: hinh_anh.py lay %s --chon <số>" % (os.path.join(a.ra, "_ung_vien.jpg"), a.ra))


def _tai_file(url, ra, timeout=300):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(ra + ".tai", "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    os.replace(ra + ".tai", ra)

# ----------------------------------------------------------------------------- vẽ, nền

def lenh_ve(a):
    try:
        import resvg_py
    except ImportError:
        sys.exit("Cần resvg-py: python -m pip install resvg-py")
    kw = {"svg_path": a.svg}
    if a.rong:
        kw["width"] = a.rong
    png = bytes(resvg_py.svg_to_bytes(**kw))
    with open(a.ra, "wb") as f:
        f.write(png)
    im = Image.open(a.ra)
    print("Đã vẽ %s (%dx%d)" % (a.ra, im.width, im.height))
    thu_muc = os.path.dirname(os.path.abspath(a.ra))
    d = doc_nguon(thu_muc)
    ten = os.path.basename(a.ra)
    d["da_dung"] = [x for x in d["da_dung"] if x.get("file") != ten] + [
        {"file": ten, "nguon": "Tự vẽ (SVG do Claude viết)", "giay_phep": "tự làm", "can_ghi_nguon": False, "tac_gia": "", "trang": ""}]
    ghi_nguon(thu_muc, d)


def hex_mau(s):
    s = s.strip().lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def lenh_nen(a):
    W, H = [int(v) for v in a.kt.lower().split("x")]
    cs = [np.array(hex_mau(c), np.float32) for c in a.mau.split(",")]
    r = np.random.RandomState(a.hat_giong)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if a.kieu == "chuyen-mau":
        p = np.clip(yy / H * 0.8 + xx / W * 0.2, 0, 1)
    elif a.kieu == "toa-sang":
        p = np.clip(np.hypot(xx - W * 0.5, yy - H * 0.35) / math.hypot(W * 0.5, H * 0.65), 0, 1) ** 0.9
    elif a.kieu == "dom-mau":  # các đốm màu mờ trộn vào nhau
        acc = np.zeros((H, W, 3), np.float32) + cs[-1]
        for k in range(6):
            c = cs[k % max(1, len(cs) - 1)]
            cx, cy = r.uniform(0, W), r.uniform(0, H)
            rad = r.uniform(0.35, 0.7) * max(W, H)
            w = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (rad / 2.2) ** 2))[..., None] * 0.75
            acc = acc * (1 - w) + c * w
        arr = acc
        p = None
    elif a.kieu == "luoi":
        p = np.clip(np.hypot(xx - W * 0.5, yy - H * 0.5) / math.hypot(W * 0.5, H * 0.5), 0, 1)
    else:
        sys.exit("Kiểu nền: chuyen-mau, toa-sang, dom-mau, luoi")
    if p is not None:
        n = len(cs) - 1
        seg = np.minimum((p * n).astype(int), max(n - 1, 0))
        u = (p * n - seg)[..., None]
        st = np.stack(cs)
        arr = st[seg] + (st[np.minimum(seg + 1, n)] - st[seg]) * u
    if a.kieu == "luoi":
        b = max(W, H) // 18
        line = ((xx.astype(int) % b < 2) | (yy.astype(int) % b < 2))[..., None]
        arr = np.where(line, arr * 0.6 + 255 * 0.08, arr)
    arr += r.normal(0, 2.0, (H, W, 1))  # hạt nhẹ chống sọc
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(a.ra, quality=95)
    print("Đã tạo nền %s (%dx%d)" % (a.ra, W, H))

# ----------------------------------------------------------------------------- tách lớp 2.5D

def lenh_tach_lop(a):
    try:
        from rembg import remove, new_session
    except ImportError:
        sys.exit("Tách lớp cần rembg: python -m pip install rembg onnxruntime (lần đầu tải mô hình ~170 MB)")
    os.makedirs(a.ra, exist_ok=True)
    im = Image.open(a.anh).convert("RGB")
    if max(im.size) > 2400:
        s = 2400 / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), RS.LANCZOS)
    sess = new_session(a.mo_hinh)
    fg = remove(im, session=sess)
    m = np.asarray(fg.split()[-1], np.float32) / 255
    ti_le = float((m > 0.5).mean())
    if ti_le < 0.02 or ti_le > 0.85:
        print("! Lớp trước chiếm %.0f%% ảnh: ảnh này không có chủ thể rõ, hiệu ứng 2.5D sẽ không đẹp." % (ti_le * 100))
    fg.save(os.path.join(a.ra, "lop_truoc.png"))
    # vá nền chỗ chủ thể: nới mặt nạ rồi vá (opencv nếu có, không thì làm mờ lan dần)
    mk = Image.fromarray(((m > 0.08) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(int(max(im.size) * 0.02) | 1))
    try:
        import cv2
        arr = cv2.inpaint(np.asarray(im)[:, :, ::-1].copy(), np.asarray(mk), 9, cv2.INPAINT_TELEA)[:, :, ::-1]
        nen = Image.fromarray(arr)
        cach = "opencv"
    except ImportError:
        nen = im.copy()
        mm = np.asarray(mk) > 0
        base = np.asarray(im, np.float32)
        fill = base.copy()
        for rad in (8, 24, 64, 160):
            bl = np.asarray(Image.fromarray(np.where(mm[..., None], 0, base).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad)), np.float32)
            wt = np.asarray(Image.fromarray((~mm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad)), np.float32)[..., None] / 255
            est = bl / np.maximum(wt, 1e-3)
            fill = np.where(mm[..., None] & (wt > 0.02), est, fill)
        nen = Image.fromarray(np.clip(fill, 0, 255).astype(np.uint8))
        cach = "làm mờ lan"
    nen = Image.composite(nen.filter(ImageFilter.GaussianBlur(3)), im, mk)
    nen.save(os.path.join(a.ra, "nen_va.jpg"), quality=93)
    print("Đã tách: lop_truoc.png (chủ thể, %.0f%% ảnh) + nen_va.jpg (nền đã vá bằng %s)." % (ti_le * 100, cach))
    print('Trong storyboard: "file_hinh": "%s", "file_lop_truoc": "%s"' % (
        os.path.join(a.ra, "nen_va.jpg").replace("\\", "/"), os.path.join(a.ra, "lop_truoc.png").replace("\\", "/")))

# ----------------------------------------------------------------------------- AI tạo ảnh (trả phí)

TI_LE_OPENAI = {"9:16": "1024x1536", "16:9": "1536x1024", "1:1": "1024x1024", "4:5": "1024x1536"}


def lenh_ai(a):
    if not a.dong_y_tra_phi:
        sys.exit("Tạo ảnh AI tính tiền vào tài khoản API của người dùng. Hỏi họ trước, rồi chạy lại với --dong-y-tra-phi.")
    if a.nha_cung_cap == "openai":
        key = os.environ.get("OPENAI_API_KEY") or sys.exit("Đặt biến môi trường OPENAI_API_KEY.")
        d = tai_json("https://api.openai.com/v1/images/generations", {"Authorization": "Bearer " + key},
                     {"model": a.mo_hinh or "gpt-image-1", "prompt": a.mo_ta, "size": TI_LE_OPENAI[a.ti_le], "n": 1}, timeout=240)
        b = base64.b64decode(d["data"][0]["b64_json"])
    else:
        key = os.environ.get("GEMINI_API_KEY") or sys.exit("Đặt biến môi trường GEMINI_API_KEY.")
        url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % (a.mo_hinh or "gemini-2.5-flash-image")
        d = tai_json(url, {"x-goog-api-key": key}, {"contents": [{"parts": [{"text": a.mo_ta}]}],
                                                    "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": a.ti_le}}},
                     timeout=240)
        parts = d["candidates"][0]["content"]["parts"]
        b = base64.b64decode(next(p["inlineData"]["data"] for p in parts if "inlineData" in p))
    im = Image.open(io.BytesIO(b))
    im.save(a.ra)
    thu_muc = os.path.dirname(os.path.abspath(a.ra))
    d = doc_nguon(thu_muc)
    ten = os.path.basename(a.ra)
    d["da_dung"] = [x for x in d["da_dung"] if x.get("file") != ten] + [
        {"file": ten, "nguon": "AI (%s)" % a.nha_cung_cap, "mo_ta": a.mo_ta, "giay_phep": "theo điều khoản của %s" % a.nha_cung_cap,
         "can_ghi_nguon": False, "tac_gia": "", "trang": ""}]
    ghi_nguon(thu_muc, d)
    print("Đã tạo %s (%dx%d)" % (a.ra, im.width, im.height))

# ----------------------------------------------------------------------------- xem, nguồn

def _font(co):
    p = C.file_font()
    if p:
        return ImageFont.truetype(p, co)
    try:
        return ImageFont.load_default(co)
    except TypeError:
        return ImageFont.load_default()


def to_xem(muc, ra, o=300):
    cot = min(4, len(muc))
    hang = math.ceil(len(muc) / cot)
    tam = Image.new("RGB", (cot * (o + 10) + 10, hang * (o + 56) + 10), (26, 26, 30))
    d = ImageDraw.Draw(tam)
    f1, f2 = _font(26), _font(15)
    for j, (nhan, p, phu) in enumerate(muc):
        r, c = divmod(j, cot)
        x, y = 10 + c * (o + 10), 10 + r * (o + 56)
        try:
            im = Image.open(p).convert("RGB")
        except Exception:
            continue
        im.thumbnail((o, o))
        tam.paste(im, (x + (o - im.width) // 2, y + 30 + (o - im.height) // 2))
        d.text((x, y), nhan, font=f1, fill=(255, 214, 10))
        d.text((x + 40, y + 8), "%dx%d" % Image.open(p).size, font=f2, fill=(200, 200, 200))
        d.text((x, y + o + 34), phu[:40], font=f2, fill=(170, 170, 170))
    tam.save(ra, quality=88)


def lenh_xem(a):
    fs = sorted(f for f in os.listdir(a.thu_muc) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and not f.startswith("_"))
    if not fs:
        sys.exit("Thư mục không có ảnh.")
    ra = a.ra or os.path.join(a.thu_muc, "_to_xem.jpg")
    to_xem([(str(i + 1), os.path.join(a.thu_muc, f), f) for i, f in enumerate(fs)], ra)
    print("Tờ xem:", ra)


def lenh_nguon(a):
    d = doc_nguon(a.thu_muc)
    dong = []
    for r in d["da_dung"]:
        if r.get("can_ghi_nguon"):
            dong.append('Ảnh "%s" của %s, %s (%s), nguồn: %s' % (r.get("tieu_de") or r["file"], r.get("tac_gia"), r.get("giay_phep"),
                                                               r.get("link_giay_phep", ""), r.get("trang")))
        elif r.get("nguon", "").startswith(("Pexels", "Pixabay")):
            dong.append("%s: %s trên %s" % ("Video" if r.get("loai") == "video" else "Ảnh", r.get("tac_gia"), r["nguon"]))
    canh_bao = [r["file"] for r in d["da_dung"] if r.get("giu_giay_phep")]
    ra = a.ra or os.path.join(a.thu_muc, "NGUON_HINH.txt")
    with open(ra, "w", encoding="utf-8") as f:
        f.write("\n".join(dong) + ("\n" if dong else ""))
    print("\n".join(dong) or "(không ảnh nào bắt buộc ghi nguồn)")
    if canh_bao:
        print("! Ảnh giấy phép SA (chia sẻ tương tự): %s. Video dùng chúng nên ghi rõ giấy phép CC BY-SA." % ", ".join(canh_bao))
    print("Đã ghi", ra)


def main():
    ap = argparse.ArgumentParser(description="Tìm, vẽ, tạo, tách lớp hình cho video motion")
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("tim")
    a.add_argument("tu_khoa")
    a.add_argument("--ra", required=True)
    a.add_argument("--nguon", choices=sorted(NGUON))
    a.add_argument("--so", type=int, default=8)
    a.add_argument("--huong", choices=["doc", "ngang", "vuong"])
    a.add_argument("--ca-phi-thuong-mai", action="store_true", help="lấy cả ảnh không cho dùng thương mại (chỉ cho dự án cá nhân)")
    a = sub.add_parser("tim-video")
    a.add_argument("tu_khoa")
    a.add_argument("--ra", required=True)
    a.add_argument("--nguon", choices=sorted(NGUON_VIDEO))
    a.add_argument("--so", type=int, default=8)
    a.add_argument("--huong", choices=["doc", "ngang", "vuong"])
    a.add_argument("--dai-toi-da", type=float, default=30, help="bỏ clip dài hơn số giây này (mặc định 30)")
    a = sub.add_parser("lay")
    a.add_argument("thu_muc")
    a.add_argument("--chon", type=int, required=True)
    a.add_argument("--ten")
    a.add_argument("--toi-da", type=int, default=3000)
    a = sub.add_parser("ve")
    a.add_argument("svg")
    a.add_argument("--ra", required=True)
    a.add_argument("--rong", type=int)
    a = sub.add_parser("nen")
    a.add_argument("--kieu", default="toa-sang")
    a.add_argument("--mau", default="#2a3a8a,#07080f")
    a.add_argument("--kt", default="1080x1920")
    a.add_argument("--hat-giong", type=int, default=3)
    a.add_argument("--ra", required=True)
    a = sub.add_parser("tach-lop")
    a.add_argument("anh")
    a.add_argument("--ra", required=True)
    a.add_argument("--mo-hinh", default="u2net", help="u2net (mọi vật), u2net_human_seg (người), isnet-general-use")
    a = sub.add_parser("ai")
    a.add_argument("mo_ta")
    a.add_argument("--ra", required=True)
    a.add_argument("--nha-cung-cap", choices=["openai", "gemini"], default="openai")
    a.add_argument("--mo-hinh")
    a.add_argument("--ti-le", default="9:16", choices=["9:16", "16:9", "1:1", "4:5"])
    a.add_argument("--dong-y-tra-phi", action="store_true")
    a = sub.add_parser("xem")
    a.add_argument("thu_muc")
    a.add_argument("--ra")
    a = sub.add_parser("nguon")
    a.add_argument("thu_muc")
    a.add_argument("--ra")
    g = ap.parse_args()
    {"tim": lenh_tim, "tim-video": lenh_tim_video, "lay": lenh_lay, "ve": lenh_ve, "nen": lenh_nen, "tach-lop": lenh_tach_lop, "ai": lenh_ai,
     "xem": lenh_xem, "nguon": lenh_nguon}[g.lenh](g)


if __name__ == "__main__":
    main()
