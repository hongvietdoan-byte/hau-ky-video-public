#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""phim_ai.py: các bước có máy làm hộ trong quy trình phim AI. Không gọi dịch vụ sinh ảnh/video nào, không cần mạng.

  python phim_ai.py to sb.json [--ra to_storyboard.pdf] [--keyframe thu_muc] [--moi-trang 6]
        Tờ storyboard in được (PDF + ảnh JPG từng trang): khung keyframe, mã shot, thời lượng, cỡ cảnh, ống kính, hành động, thoại.
  python phim_ai.py animatic sb.json --ra animatic/canh.json [--keyframe thu_muc] [--giong voice.wav] [--nhac nhac.mp3]
        [--ti-le 16:9|9:16] [--dung animatic.mp4]
        Animatic: keyframe chạy Ken Burns theo cỡ cảnh, đúng thời lượng, kèm giọng tạm, nhạc tạm, nhãn shot, phụ đề thoại.
        Ra file canh.json cho hk-motion (thay một keyframe thì chỉ dựng lại cảnh đó).
  python phim_ai.py nhan-take <thư mục tải về hoặc file...> --du-an DIR [--shot S03] [--loai nhap|cao] [--mo-hinh ten] [--seed 123]
        Đưa take vào sổ take (DIR/takes.json): đặt tên theo shot, bỏ file trùng (cùng nội dung), làm bản proxy nhẹ.
        File gốc giữ nguyên (chỉ chép).
  python phim_ai.py take --du-an DIR [--anh]          # bảng take theo shot; --anh: ảnh lưới để duyệt
  python phim_ai.py duyet S03 2 --du-an DIR           # duyệt take 2 của S03 (các take duyệt cũ của S03 về "moi")
  python phim_ai.py bo S03 1 --du-an DIR              # đánh dấu bỏ take
  python phim_ai.py don-take --du-an DIR [--xoa]      # liệt kê file của take đã bỏ; chỉ xoá với --xoa (sau khi người dùng đồng ý)
  python phim_ai.py ghep sb.json --du-an DIR --ra ds.json [--dung ban_dung.mp4]
        Danh sách cắt từ take đã duyệt theo thứ tự storyboard (bản cao ưu tiên hơn bản nháp; shot chưa có take dùng
        keyframe tĩnh). --dung: dựng luôn bằng hk-cat-ghep, đoạn không đổi được lấy lại từ bộ nhớ đệm.

Storyboard nhận cả hai dạng: của hk-phim-ai (canh: id, thoi_luong, shot, lens, goc_may, hanh_dong, thoai, keyframe_anh)
và của hk-kich-ban (canh: so, dai, loi, chu, hinh, file_hinh).
Khoá API không bao giờ được ghi vào sổ take: trường nào trông như khoá đều bị che.
"""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, time, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

THU_MUC = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.normpath(os.path.join(THU_MUC, "..", ".."))
MOTION = os.path.join(SKILLS, "hk-motion", "scripts", "motion.py")
CAT_GHEP = os.path.join(SKILLS, "hk-cat-ghep", "scripts", "cat_ghep.py")
FONT_DIR = C.THU_MUC_FONT
DUOI_VIDEO = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
DUOI_ANH = (".png", ".jpg", ".jpeg", ".webp")


def nfc(s):
    return C.nfc(s or "")


def doc_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ghi_json(p, d):
    tam = p + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, p)


def ma_shot(s):
    """'s3', 'S03', 'shot_3', 'canh 3', 3 -> 'S03'."""
    if isinstance(s, int) or (isinstance(s, str) and s.isdigit()):
        return "S%02d" % int(s)
    m = re.search(r"(?i)(?:^|[^a-z])(?:s|shot|canh|cảnh|c)[ _\-]?(\d{1,3})(?![0-9])", nfc(str(s)))
    return "S%02d" % int(m.group(1)) if m else None


def chuan_canh(sb):
    """Storyboard của hk-phim-ai hoặc hk-kich-ban -> list cảnh chung."""
    ds = []
    for i, c in enumerate(sb.get("canh", [])):
        sid = ma_shot(c.get("id") or c.get("so") or (i + 1)) or "S%02d" % (i + 1)
        ds.append({"id": sid, "dai": float(c.get("thoi_luong") or c.get("dai") or 3.0),
                   "shot": c.get("shot", ""), "lens": c.get("lens", ""), "goc": c.get("goc_may", ""),
                   "mo_ta": nfc(c.get("hanh_dong") or c.get("hinh") or ""), "loi": nfc(c.get("thoai") or c.get("loi") or ""),
                   "chu": nfc(c.get("chu", "")), "mood": nfc(c.get("mood", "")), "trang_thai": c.get("trang_thai", ""),
                   "anh": c.get("keyframe_anh") or c.get("file_hinh") or c.get("anh") or "",
                   "chuyen": c.get("chuyen", ""), "lut": c.get("lut", ""), "vao": float(c.get("vao_take", 0) or 0)})
    return ds


def tim_keyframe(c, goc, thu_muc_kf):
    if c["anh"]:
        p = c["anh"] if os.path.isabs(c["anh"]) else os.path.join(goc, c["anh"])
        if os.path.isfile(p):
            return p
    if thu_muc_kf and os.path.isdir(thu_muc_kf):
        ung = [os.path.join(thu_muc_kf, f) for f in os.listdir(thu_muc_kf)
               if f.lower().endswith(DUOI_ANH) and ma_shot(os.path.splitext(f)[0]) == c["id"]]
        if ung:
            return max(ung, key=os.path.getmtime)  # bản mới nhất
    return None


def khung_tu_sb(sb, ti_le):
    kh = (sb.get("phong_cach_chung") or {}).get("khung_hinh", "")
    m = re.search(r"(\d{3,4})\s*x\s*(\d{3,4})", kh)
    f = re.search(r"(\d{2})\s*fps", kh)
    if ti_le:
        w, h = (1080, 1920) if ti_le == "9:16" else (1920, 1080)
    elif m:
        w, h = int(m.group(1)), int(m.group(2))
    else:
        w, h = (1080, 1920) if sb.get("ti_le") == "9:16" else (1920, 1080)
    return w, h, int(f.group(1)) if f else 30


# ---------------------------------------------------------------- tờ storyboard (mục 10)
def _font(co, dam=False):
    from PIL import ImageFont
    ten = "BeVietnamPro-Bold.ttf" if dam else "BeVietnamPro-Regular.ttf"
    try:
        return ImageFont.truetype(os.path.join(FONT_DIR, ten), co)
    except Exception:
        return ImageFont.load_default()


def _xuong_dong(d, chu, f, rong, toi_da):
    dong, cur = [], ""
    for tu in chu.split():
        thu = (cur + " " + tu).strip()
        if d.textlength(thu, font=f) <= rong:
            cur = thu
        else:
            if cur:
                dong.append(cur)
            cur = tu
    if cur:
        dong.append(cur)
    if len(dong) > toi_da:
        dong = dong[:toi_da]
        dong[-1] = dong[-1].rstrip(".,;") + "…"
    return dong


def lenh_to(a):
    from PIL import Image, ImageDraw, ImageOps
    sb = doc_json(a.sb)
    goc = os.path.dirname(os.path.abspath(a.sb))
    ds = chuan_canh(sb)
    if not ds:
        sys.exit("Storyboard không có cảnh nào.")
    W, H = 3508, 2480  # A4 ngang, 300 dpi
    cot = 3 if a.moi_trang >= 6 else 2
    hang = max(1, (a.moi_trang + cot - 1) // cot)
    le, dau = 110, 260
    o_w = (W - 2 * le - (cot - 1) * 60) // cot
    o_h = (H - dau - le - (hang - 1) * 50) // hang
    kw, kh = khung_tu_sb(sb, a.ti_le)[:2]
    anh_h = min(int(o_w * kh / kw), int(o_h * 0.62))
    anh_w = int(anh_h * kw / kh)
    tong = sum(c["dai"] for c in ds)
    trang = []
    so_trang = (len(ds) + a.moi_trang - 1) // a.moi_trang
    for tr in range(so_trang):
        im = Image.new("RGB", (W, H), "#ffffff")
        d = ImageDraw.Draw(im)
        d.text((le, 90), nfc(sb.get("du_an") or os.path.splitext(os.path.basename(a.sb))[0]), font=_font(78, True), fill="#111111")
        d.text((W - le, 110), "Trang %d/%d   ·   %d shot   ·   tổng %.1f giây   ·   %s" % (tr + 1, so_trang, len(ds), tong, time.strftime("%d/%m/%Y")),
               font=_font(44), fill="#555555", anchor="ra")
        for k, c in enumerate(ds[tr * a.moi_trang:(tr + 1) * a.moi_trang]):
            x = le + (k % cot) * (o_w + 60)
            y = dau + (k // cot) * (o_h + 50)
            d.rectangle([x, y, x + anh_w, y + anh_h], outline="#222222", width=4, fill="#eeeeee")
            kf = tim_keyframe(c, goc, a.keyframe)
            if kf:
                try:
                    ki = ImageOps.fit(Image.open(kf).convert("RGB"), (anh_w - 8, anh_h - 8))
                    im.paste(ki, (x + 4, y + 4))
                except Exception:
                    kf = None
            if not kf:
                d.text((x + anh_w // 2, y + anh_h // 2), "chưa có keyframe", font=_font(40), fill="#999999", anchor="mm")
            d.rounded_rectangle([x + 16, y + 16, x + 210, y + 96], 16, fill="#111111")
            d.text((x + 113, y + 56), c["id"], font=_font(52, True), fill="#ffffff", anchor="mm")
            ty = y + anh_h + 26
            the = " · ".join(v for v in ("%.1f giây" % c["dai"], c["shot"], c["lens"], c["goc"]) if v)
            d.text((x, ty), the, font=_font(40, True), fill="#111111")
            ty += 62
            fo = _font(38)
            for dong in _xuong_dong(d, c["mo_ta"], fo, o_w, 3):
                d.text((x, ty), dong, font=fo, fill="#222222")
                ty += 50
            if c["loi"]:
                for dong in _xuong_dong(d, "“%s”" % c["loi"], _font(36), o_w, 2):
                    d.text((x, ty), dong, font=_font(36), fill="#1d4ed8")
                    ty += 48
            phu = " · ".join(v for v in (c["mood"], c["trang_thai"]) if v)
            if phu:
                d.text((x, ty + 4), phu, font=_font(32), fill="#777777")
        trang.append(im)
    ra = a.ra or os.path.splitext(a.sb)[0] + "_to.pdf"
    trang[0].save(ra, "PDF", resolution=300.0, save_all=True, append_images=trang[1:])
    ds_jpg = []
    for i, im in enumerate(trang):
        p = os.path.splitext(ra)[0] + "_trang%d.jpg" % (i + 1)
        im.resize((W // 2, H // 2)).save(p, quality=88)
        ds_jpg.append(p)
    print("Tờ storyboard: %s (%d trang A4 ngang). Ảnh xem: %s" % (ra, len(trang), ", ".join(os.path.basename(p) for p in ds_jpg)))
    thieu = [c["id"] for c in ds if not tim_keyframe(c, goc, a.keyframe)]
    if thieu:
        print("Chưa có keyframe:", ", ".join(thieu))
    return 0


# ---------------------------------------------------------------- animatic (mục 11)
def chuyen_camera(c, i):
    """Ken Burns theo cỡ cảnh: cận thì đẩy vào chậm, toàn thì lia ngang, trung thì đẩy nhẹ có lệch. Đổi chiều xen kẽ cho đỡ lặp."""
    s = (c["shot"] + " " + c["goc"] + " " + c["mo_ta"]).lower()
    chieu = 1 if i % 2 == 0 else -1
    if any(k in s for k in ("close", "cận", "can canh", "macro", "ecu", "mcu")):
        cam = {"tu": {"zoom": 1.0}, "den": {"zoom": 1.07}, "easing": "inOutSine"}
    elif any(k in s for k in ("wide", "toàn", "toan canh", "establish", "ws", "extreme long", "long shot")):
        cam = {"tu": {"zoom": 1.06, "x": -50 * chieu}, "den": {"zoom": 1.06, "x": 50 * chieu}, "easing": "inOutSine"}
    else:
        cam = {"tu": {"zoom": 1.02, "x": -16 * chieu}, "den": {"zoom": 1.08, "x": 16 * chieu}, "easing": "inOutSine"}
    if any(k in s for k in ("handheld", "cầm tay", "cam tay", "rung")):
        cam["lac_tay"] = 4
    return cam


def lenh_animatic(a):
    sb = doc_json(a.sb)
    goc = os.path.dirname(os.path.abspath(a.sb))
    ds = chuan_canh(sb)
    W, H, fps = khung_tu_sb(sb, a.ti_le)
    ra = os.path.abspath(a.ra)
    thu_muc_ra = os.path.dirname(ra)
    os.makedirs(thu_muc_ra, exist_ok=True)
    rel = lambda p: os.path.relpath(os.path.abspath(p), thu_muc_ra).replace("\\", "/")
    co = int(min(W, H) * 0.045)
    canh = []
    thieu = []
    for i, c in enumerate(ds):
        kf = tim_keyframe(c, goc, a.keyframe)
        lop = []
        if kf:
            lop.append({"loai": "anh", "file": rel(kf), "vua": "phu", "z": 1, "ten": c["id"] + " keyframe"})
        else:
            thieu.append(c["id"])
            lop.append({"loai": "hinh", "dang": "the", "rong": int(W * 0.8), "cao": int(H * 0.5), "vi_tri": [W // 2, H // 2], "z": 0})
            lop.append({"loai": "chu", "noi_dung": (c["mo_ta"] or c["id"])[:140], "co": int(co * 1.2), "rong_toi_da": int(W * 0.7),
                        "vi_tri": [W // 2, H // 2], "z": 0, "can": "giua"})
        if not a.khong_nhan:
            lop.append({"loai": "chu", "noi_dung": "%s · %.1fs%s" % (c["id"], c["dai"], (" · " + c["shot"]) if c["shot"] else ""),
                        "co": int(co * 0.8), "font": "nhan", "vi_tri": [int(min(W, H) * 0.04), int(min(W, H) * 0.06)], "neo": [0, 0.5],
                        "z": 0, "nen_chu": {"mau": "#000000a0", "bo_goc": 10, "dem": [14, 8]}, "bong": False, "ten": "nhan shot"})
        if c["loi"] or c["chu"]:
            lop.append({"loai": "chu", "noi_dung": c["loi"] or c["chu"], "co": co, "font": "noi-dung", "rong_toi_da": int(W * 0.84),
                        "vi_tri": [W // 2, int(H * 0.88)], "z": 0, "can": "giua", "nen_chu": {"mau": "#000000b0", "bo_goc": 12, "dem": [18, 10]},
                        "bd": 0.15, "vao": {"kieu": "mo", "dai": 0.2}, "ten": "thoai"})
        sc = {"dai": round(c["dai"] + (a.dai_chuyen if (a.chuyen != "cat" and i < len(ds) - 1) else 0), 3), "camera": chuyen_camera(c, i), "lop": lop}
        if i and a.chuyen != "cat":
            sc["chuyen_canh"] = {"kieu": a.chuyen, "dai": a.dai_chuyen}
        canh.append(sc)
    spec = {"khung": {"rong": W, "cao": H, "fps": fps, "nen": "#000000"}, "chu_de": "toi-hien-dai", "vignette": 0.2, "phong_anh": 1.1,
            "canh": canh, "_tu": "phim_ai.py animatic từ " + os.path.basename(a.sb)}
    am = {}
    if a.giong:
        am["giong"] = rel(a.giong)
    if a.nhac:
        am.update({"nhac": rel(a.nhac), "am_luong_nhac": 0.3 if a.giong else 0.8, "giam_nhac_khi_noi": bool(a.giong)})
    if am:
        spec["am_thanh"] = am
    ghi_json(ra, spec)
    print("Animatic: %s (%d cảnh, %.1f giây, %dx%d %dfps)." % (ra, len(canh), sum(c["dai"] for c in ds), W, H, fps))
    if thieu:
        print("Chưa có keyframe (để khung chữ tạm):", ", ".join(thieu))
    if a.dung:
        cmd = [sys.executable, MOTION, "dung", ra, "--ra", a.dung, "--chat-luong", a.chat_luong]
        print("Dựng:", " ".join(cmd), flush=True)
        return subprocess.call(cmd)
    print("Dựng: python %s dung \"%s\" --ra animatic.mp4 --chat-luong nhap" % (MOTION, ra))
    return 0


# ---------------------------------------------------------------- sổ take (mục 13)
MAU_KHOA = re.compile(r"(sk-[A-Za-z0-9_\-]{12,}|(?:api[_-]?key|token|secret)\s*[:=]\s*\S+|AIza[0-9A-Za-z_\-]{20,}|r8_[A-Za-z0-9]{20,})", re.I)


def che_khoa(s):
    return MAU_KHOA.sub("[đã che]", s or "") if isinstance(s, str) else s


def so_take_duong(du_an):
    return os.path.join(du_an, "takes.json")


def doc_so(du_an):
    p = so_take_duong(du_an)
    if os.path.isfile(p):
        return doc_json(p)
    return {"phien_ban": 1, "takes": []}


def bam(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for k in iter(lambda: f.read(1 << 20), b""):
            h.update(k)
    return h.hexdigest()


def thong_tin_video(p):
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                            "-of", "json", p], capture_output=True, text=True, timeout=60).stdout
        d = json.loads(o)
        s = (d.get("streams") or [{}])[0]
        n, m = (s.get("r_frame_rate") or "0/1").split("/")
        return {"rong": s.get("width"), "cao": s.get("height"), "fps": round(float(n) / float(m or 1), 3),
                "dai": round(float(d.get("format", {}).get("duration") or 0), 3)}
    except Exception:
        return {}


def lam_proxy(nguon, dich):
    os.makedirs(os.path.dirname(dich), exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", nguon, "-vf", "scale=-2:540", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
                        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", dich], capture_output=True, text=True)
    return r.returncode == 0


def lenh_nhan_take(a):
    du_an = os.path.abspath(a.du_an)
    os.makedirs(du_an, exist_ok=True)
    so = doc_so(du_an)
    da_co = {t["sha256"]: t for t in so["takes"] if t.get("sha256")}
    files = []
    for p in a.nguon:
        if os.path.isdir(p):
            files += sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith(DUOI_VIDEO + DUOI_ANH))
        elif os.path.isfile(p):
            files.append(p)
    them, trung, chua_ro = [], [], []
    for f in files:
        sid = ma_shot(a.shot) if a.shot else ma_shot(os.path.splitext(os.path.basename(f))[0])
        if not sid:
            chua_ro.append(f)
            continue
        h = bam(f)
        if h in da_co:
            trung.append("%s (đã có: %s take %d)" % (os.path.basename(f), da_co[h]["shot"], da_co[h]["take"]))
            continue
        so_take = 1 + max([t["take"] for t in so["takes"] if t["shot"] == sid] or [0])
        duoi = os.path.splitext(f)[1].lower()
        ten = "%s_t%02d%s%s" % (sid, so_take, "_cao" if a.loai == "cao" else "", duoi)
        dich = os.path.join(du_an, "takes", sid, ten)
        os.makedirs(os.path.dirname(dich), exist_ok=True)
        shutil.copy2(f, dich)
        t = {"shot": sid, "take": so_take, "file": os.path.relpath(dich, du_an).replace("\\", "/"), "nguon": os.path.basename(f),
             "sha256": h, "co_byte": os.path.getsize(dich), "loai": a.loai, "trang_thai": "moi",
             "mo_hinh": che_khoa(a.mo_hinh or ""), "seed": che_khoa(str(a.seed or "")), "prompt": che_khoa(a.prompt or ""),
             "luc": time.strftime("%Y-%m-%d %H:%M")}
        if duoi in DUOI_VIDEO:
            t.update(thong_tin_video(dich))
            if not a.khong_proxy:
                px = os.path.join(du_an, "takes", "_proxy", os.path.splitext(ten)[0] + ".mp4")
                if lam_proxy(dich, px):
                    t["proxy"] = os.path.relpath(px, du_an).replace("\\", "/")
        so["takes"].append(t)
        da_co[h] = t
        them.append("%s take %d (%s)" % (sid, so_take, os.path.basename(f)))
    ghi_json(so_take_duong(du_an), so)
    print("Đã nhận %d take: %s" % (len(them), "; ".join(them) or "không có"))
    if trung:
        print("Bỏ qua %d file trùng nội dung: %s" % (len(trung), "; ".join(trung)))
    if chua_ro:
        print("Không đoán được shot cho %d file (đặt tên có S01, shot_1... hoặc dùng --shot): %s"
              % (len(chua_ro), ", ".join(os.path.basename(x) for x in chua_ro)))
    return 0


def lenh_take(a):
    du_an = os.path.abspath(a.du_an)
    so = doc_so(du_an)
    if not so["takes"]:
        print("Sổ take trống.")
        return 0
    theo = {}
    for t in so["takes"]:
        theo.setdefault(t["shot"], []).append(t)
    for sid in sorted(theo):
        print(sid + ":")
        for t in theo[sid]:
            print("   take %-2d %-5s %-7s %5s giây  %s  %s" % (t["take"], t.get("loai", ""), t.get("trang_thai", ""), t.get("dai", "-"),
                                                          t.get("file"), ("(" + t["mo_hinh"] + ")") if t.get("mo_hinh") else ""))
    if a.anh:
        from PIL import Image, ImageDraw
        o_w, o_h = 320, 180
        hang = []
        for sid in sorted(theo):
            row = Image.new("RGB", (120 + o_w * max(len(v) for v in theo.values()), o_h + 40), "#151515")
            d = ImageDraw.Draw(row)
            d.text((60, (o_h + 40) // 2), sid, font=_font(34, True), fill="#ffffff", anchor="mm")
            for k, t in enumerate(theo[sid]):
                p = os.path.join(du_an, t.get("proxy") or t["file"])
                tam = os.path.join(du_an, "takes", "_xem_tam.jpg")
                if p.lower().endswith(DUOI_ANH):
                    im = Image.open(p).convert("RGB")
                else:
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str((t.get("dai") or 1) / 2), "-i", p, "-frames:v", "1", tam])
                    im = Image.open(tam).convert("RGB") if os.path.isfile(tam) else Image.new("RGB", (o_w, o_h), "#333")
                im.thumbnail((o_w - 8, o_h - 8))
                x = 120 + k * o_w
                row.paste(im, (x + 4, 4))
                mau = {"duyet": "#22c55e", "bo": "#ef4444"}.get(t.get("trang_thai"), "#a3a3a3")
                d.text((x + 6, o_h + 6), "t%d %s %s" % (t["take"], t.get("loai", ""), t.get("trang_thai", "")), font=_font(24, True), fill=mau)
            hang.append(row)
        if os.path.isfile(os.path.join(du_an, "takes", "_xem_tam.jpg")):
            os.remove(os.path.join(du_an, "takes", "_xem_tam.jpg"))
        out = Image.new("RGB", (max(r.width for r in hang), sum(r.height for r in hang)), "#151515")
        y = 0
        for r in hang:
            out.paste(r, (0, y))
            y += r.height
        ra = os.path.join(du_an, "takes", "_xem_take.jpg")
        out.save(ra, quality=88)
        print("Ảnh lưới take:", ra)
    return 0


def _tim_take(so, shot, take):
    sid = ma_shot(shot)
    for t in so["takes"]:
        if t["shot"] == sid and t["take"] == int(take):
            return t
    sys.exit("Không có %s take %s trong sổ." % (sid, take))


def lenh_duyet(a):
    du_an = os.path.abspath(a.du_an)
    so = doc_so(du_an)
    t = _tim_take(so, a.shot, a.take)
    for x in so["takes"]:  # mỗi shot một take duyệt cho mỗi loại (nháp/cao)
        if x["shot"] == t["shot"] and x is not t and x.get("trang_thai") == "duyet" and x.get("loai") == t.get("loai"):
            x["trang_thai"] = "moi"
    t["trang_thai"] = "duyet"
    ghi_json(so_take_duong(du_an), so)
    print("Đã duyệt %s take %d (%s)." % (t["shot"], t["take"], t.get("loai")))
    return 0


def lenh_bo(a):
    du_an = os.path.abspath(a.du_an)
    so = doc_so(du_an)
    t = _tim_take(so, a.shot, a.take)
    t["trang_thai"] = "bo"
    ghi_json(so_take_duong(du_an), so)
    print("Đã đánh dấu bỏ %s take %d. File vẫn còn; xoá bằng don-take --xoa khi người dùng đồng ý." % (t["shot"], t["take"]))
    return 0


def lenh_don_take(a):
    du_an = os.path.abspath(a.du_an)
    so = doc_so(du_an)
    ds, co = [], 0
    for t in so["takes"]:
        if t.get("trang_thai") != "bo":
            continue
        for k in ("file", "proxy"):
            p = t.get(k) and os.path.join(du_an, t[k])
            if p and os.path.isfile(p):
                ds.append((t, k, p))
                co += os.path.getsize(p)
    if not ds:
        print("Không có file nào của take đã bỏ.")
        return 0
    print("%d file của take đã bỏ, tổng %.1f MB:" % (len(ds), co / 1e6))
    for t, k, p in ds:
        print("  ", os.path.relpath(p, du_an))
    if not a.xoa:
        print("Chưa xoá gì. Xoá bằng --xoa sau khi người dùng đồng ý (file gốc trong thư mục tải về không bị đụng tới).")
        return 0
    for t, k, p in ds:
        os.remove(p)
        t[k + "_da_xoa"] = t.pop(k)
    ghi_json(so_take_duong(du_an), so)
    print("Đã xoá %d file (%.1f MB)." % (len(ds), co / 1e6))
    return 0


# ---------------------------------------------------------------- tự ghép từ sổ take (mục 14)
def anh_thanh_clip(anh, dai, W, H, fps, dich):
    """Keyframe tĩnh -> clip để giữ chỗ cho shot chưa có take (có lưu lại, chỉ làm lại khi ảnh đổi)."""
    if os.path.isfile(dich) and os.path.getmtime(dich) >= os.path.getmtime(anh):
        return dich
    os.makedirs(os.path.dirname(dich), exist_ok=True)
    vf = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,format=yuv420p" % (W, H, W, H)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", anh, "-t", "%.3f" % dai, "-r", str(fps), "-vf", vf,
                    "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", dich], check=True)
    return dich


def chon_take(so, sid):
    ung = [t for t in so["takes"] if t["shot"] == sid and t.get("trang_thai") == "duyet" and t.get("file")]
    for loai in ("cao", "nhap"):
        x = [t for t in ung if t.get("loai") == loai]
        if x:
            return max(x, key=lambda t: t["take"])
    return None


def lenh_ghep(a):
    sb = doc_json(a.sb)
    goc = os.path.dirname(os.path.abspath(a.sb))
    du_an = os.path.abspath(a.du_an)
    so = doc_so(du_an)
    ds_canh = chuan_canh(sb)
    W, H, fps = khung_tu_sb(sb, a.ti_le)
    ra = os.path.abspath(a.ra)
    os.makedirs(os.path.dirname(ra), exist_ok=True)
    doan, bao = [], []
    for c in ds_canh:
        t = chon_take(so, c["id"])
        if t:
            p = os.path.join(du_an, t["file"])
            dai = min(c["dai"], max(0.1, (t.get("dai") or c["dai"]) - c["vao"]))
            d = {"file": os.path.relpath(p, os.path.dirname(ra)).replace("\\", "/"), "vao": c["vao"], "ra": round(c["vao"] + dai, 3)}
            bao.append("%s: take %d (%s)%s" % (c["id"], t["take"], "bản cao" if t.get("loai") == "cao" else "nháp",
                                             "" if dai >= c["dai"] - 0.05 else ", take ngắn hơn cảnh %.1f giây" % (c["dai"] - dai)))
        else:
            kf = tim_keyframe(c, goc, a.keyframe)
            if not kf:
                bao.append("%s: THIẾU (chưa có take duyệt, chưa có keyframe), bỏ qua" % c["id"])
                continue
            clip = anh_thanh_clip(kf, c["dai"], W, H, fps, os.path.join(du_an, "takes", "_giu_cho", c["id"] + ".mp4"))
            d = {"file": os.path.relpath(clip, os.path.dirname(ra)).replace("\\", "/"), "vao": 0, "ra": round(c["dai"], 3)}
            bao.append("%s: keyframe tĩnh (chưa có take duyệt)" % c["id"])
        if c["chuyen"] and c["chuyen"] != "cat":
            d.update({"chuyen": c["chuyen"], "dai_chuyen": 0.3})
        if c["lut"]:
            d["lut"] = os.path.relpath(os.path.join(goc, c["lut"]), os.path.dirname(ra)).replace("\\", "/")
        d["ghi_chu"] = c["id"]
        doan.append(d)
    ghi_json(ra, {"kt": "%dx%d" % (W, H), "fps": fps, "doan": doan, "_tu": "phim_ai.py ghep"})
    print("Danh sách cắt: %s (%d đoạn)" % (ra, len(doan)))
    for b in bao:
        print("  ", b)
    if a.dung:
        cmd = [sys.executable, CAT_GHEP, "dung", ra, "--ra", a.dung]
        print("Dựng:", " ".join(cmd), flush=True)
        return subprocess.call(cmd)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Công cụ quy trình phim AI")
    sub = ap.add_subparsers(dest="lenh", required=True)
    x = sub.add_parser("to")
    x.add_argument("sb")
    x.add_argument("--ra")
    x.add_argument("--keyframe")
    x.add_argument("--moi-trang", type=int, default=6)
    x.add_argument("--ti-le", choices=["16:9", "9:16"])
    x = sub.add_parser("animatic")
    x.add_argument("sb")
    x.add_argument("--ra", required=True)
    x.add_argument("--keyframe")
    x.add_argument("--giong")
    x.add_argument("--nhac")
    x.add_argument("--ti-le", choices=["16:9", "9:16"])
    x.add_argument("--chuyen", default="cat", help="cat | mo | mo-den | ... (kiểu chuyển cảnh của hk-motion)")
    x.add_argument("--dai-chuyen", type=float, default=0.3)
    x.add_argument("--khong-nhan", action="store_true", help="không in nhãn shot lên hình")
    x.add_argument("--dung", help="dựng luôn ra file mp4")
    x.add_argument("--chat-luong", default="nhap", choices=["nhap", "chuan", "cao"])
    x = sub.add_parser("nhan-take")
    x.add_argument("nguon", nargs="+")
    x.add_argument("--du-an", required=True)
    x.add_argument("--shot")
    x.add_argument("--loai", choices=["nhap", "cao"], default="nhap")
    x.add_argument("--mo-hinh")
    x.add_argument("--seed")
    x.add_argument("--prompt")
    x.add_argument("--khong-proxy", action="store_true")
    x = sub.add_parser("take")
    x.add_argument("--du-an", required=True)
    x.add_argument("--anh", action="store_true")
    for ten in ("duyet", "bo"):
        x = sub.add_parser(ten)
        x.add_argument("shot")
        x.add_argument("take", type=int)
        x.add_argument("--du-an", required=True)
    x = sub.add_parser("don-take")
    x.add_argument("--du-an", required=True)
    x.add_argument("--xoa", action="store_true")
    x = sub.add_parser("ghep")
    x.add_argument("sb")
    x.add_argument("--du-an", required=True)
    x.add_argument("--ra", required=True)
    x.add_argument("--keyframe")
    x.add_argument("--ti-le", choices=["16:9", "9:16"])
    x.add_argument("--dung")
    a = ap.parse_args(argv)
    return {"to": lenh_to, "animatic": lenh_animatic, "nhan-take": lenh_nhan_take, "take": lenh_take, "duyet": lenh_duyet,
            "bo": lenh_bo, "don-take": lenh_don_take, "ghep": lenh_ghep}[a.lenh](a)


if __name__ == "__main__":
    sys.exit(main())
