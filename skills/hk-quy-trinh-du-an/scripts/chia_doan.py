#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""chia_doan.py: chia một video thành nhiều đoạn cho các phiên phụ làm song song, rồi ghép lại vẫn nhất quán.

Nhận file cảnh motion (canh.json của hk-motion, kể cả animatic của hk-phim-ai) hoặc danh sách cắt (ds.json của
hk-cat-ghep, kể cả ds.json do phim_ai ghep tạo). Mọi thứ nằm trong thư mục chia_doan/ cạnh file đó.

  python chia_doan.py khoa canh.json [--doan 3 | --moc 4,7] [--kich-ban sb.json] [--luu-y "..."]
        Khoá khung chung (khung, chủ đề, font, màu, nhịp, âm thanh, chuyển cảnh giữa các đoạn) vào
        chia_doan/khung_chung.json, chia cảnh thành đoạn d01, d02... và viết GIAO_VIEC.md cho từng đoạn.
        --moc: số thứ tự cảnh (đếm từ 1) mở đầu mỗi đoạn mới. --lam-lai: chia lại (ghi đè các đoạn).
  python chia_doan.py giao chia_doan d02 "thêm biểu đồ cột cho số liệu quý"     # ghi yêu cầu riêng cho một đoạn
  python chia_doan.py kiem chia_doan [d02]      # soát đoạn với khung chung (thời lượng, khoá gốc, font, màu, chuyển cảnh)
  python chia_doan.py xem  chia_doan d02 [--video] [--luong 1]
        Xem riêng một đoạn đúng như khi đã ghép: ảnh duyệt d02/xem.jpg (+ xem_nho.jpg); --video: dựng nháp xem.mp4.
  python chia_doan.py trang-thai chia_doan      # mỗi đoạn một dòng: đã có, đã kiểm, thời lượng so kế hoạch
  python chia_doan.py ghep chia_doan [--ra canh_ghep.json] [--dung ban_dung.mp4 --chat-luong chuan]
        Kiểm mọi đoạn, ghép thành một file (gốc lấy từ khung chung), đặt chuyển cảnh nối đoạn. --dung: dựng luôn
        (hk-motion dựng song song theo cảnh và dùng lại cảnh đã dựng; hk-cat-ghep dùng lại đoạn đã xử lý).
  python chia_doan.py soat-noi chia_doan ban_dung.mp4
        Soát chỗ nối giữa các đoạn trên video đã dựng: nhảy độ sáng, màu, âm lượng so với chỗ nối bên trong đoạn.
        Ảnh chia_doan/soat_noi.jpg (+ _nho.jpg): khung trước và sau mỗi chỗ nối.

Phiên phụ (tác tử hk-lam-doan) chỉ sửa file trong thư mục đoạn của mình và không bao giờ sửa khung_chung.json.
Đường dẫn file trong đoạn tính từ thư mục chứa file gốc (thư mục dự án), như trong file gốc.
"""
import argparse, glob, hashlib, json, math, os, re, statistics, subprocess, sys, tempfile, time

THU_MUC = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.normpath(os.path.join(THU_MUC, "..", ".."))
sys.path.insert(0, os.path.join(SKILLS, "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

MOTION_DIR = os.path.join(SKILLS, "hk-motion", "scripts")
MOTION = os.path.join(MOTION_DIR, "motion.py")
CAT_GHEP = os.path.join(SKILLS, "hk-cat-ghep", "scripts", "cat_ghep.py")
TEN_KHUNG = "khung_chung.json"
VAI_FONT = {"tieu-de", "noi-dung", "so", "nhan"}
KHOA_DUONG_DAN = {"file", "thu_muc", "to_anh", "anh", "lut", "giong", "nhac"}
HEX = re.compile(r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")


# ----------------------------------------------------------------------------- tiện ích

def doc(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ghi(p, d):
    tam = p + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, p)


def so(x):
    """Số kiểu Việt: 7,4."""
    return ("%.2f" % x).rstrip("0").rstrip(".").replace(".", ",")


def bam(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def tim_thu_muc(p):
    """Nhận thư mục chia_doan, file khung_chung.json, hoặc file gốc (canh.json/ds.json) có chia_doan/ bên cạnh."""
    p = os.path.abspath(p)
    if os.path.isdir(p) and os.path.exists(os.path.join(p, TEN_KHUNG)):
        return p
    if os.path.basename(p) == TEN_KHUNG:
        return os.path.dirname(p)
    cd = os.path.join(p if os.path.isdir(p) else os.path.dirname(p), "chia_doan")
    if os.path.exists(os.path.join(cd, TEN_KHUNG)):
        return cd
    sys.exit("Không thấy %s: chạy 'chia_doan.py khoa <file>' trước." % TEN_KHUNG)


class Khung:
    """Khung chung đã khoá + đường dẫn các đoạn."""

    def __init__(self, thu_muc):
        self.dir = thu_muc
        self.goc_du_an = os.path.dirname(thu_muc)
        self.k = doc(os.path.join(thu_muc, TEN_KHUNG))
        self.loai = self.k["loai"]
        self.khoa_ds = "canh" if self.loai == "motion" else "doan"
        self.ten_file = "canh.json" if self.loai == "motion" else "ds.json"

    def doan(self, ma=None):
        ds = self.k["doan"]
        if ma:
            ds = [d for d in ds if d["id"] == ma]
            if not ds:
                sys.exit("Không có đoạn %s (có: %s)" % (ma, ", ".join(d["id"] for d in self.k["doan"])))
        return ds

    def file_doan(self, ma):
        return os.path.join(self.dir, ma, self.ten_file)


# ----------------------------------------------------------------------------- dòng thời gian

def chuyen_canh(c):
    """(kiểu, độ dài) của chuyển cảnh vào một cảnh motion, như máy dựng hiểu."""
    cc = c.get("chuyen_canh") or {}
    cc = cc if isinstance(cc, dict) else {"kieu": cc}
    k = cc.get("kieu", "cat")
    return k, (0.0 if k == "cat" else float(cc.get("dai", 0.45)))


def dai_canh(c):
    return float(c.get("dai", 3))


def tl_motion(ds):
    """Mốc bắt đầu mỗi cảnh và tổng thời lượng (cảnh sau chồng lên cảnh trước đúng bằng thời lượng chuyển cảnh)."""
    t, bd = 0.0, []
    for i, c in enumerate(ds):
        d = chuyen_canh(c)[1] if i > 0 else 0.0
        b = max(t - d, 0.0)
        bd.append(b)
        t = b + dai_canh(c)
    return bd, t


def chuyen_cat(d):
    k = d.get("chuyen", "cat")
    return k, (0.0 if k == "cat" else float(d.get("dai_chuyen", 0.3)))


def dai_cat(d):
    return (float(d["ra"]) - float(d["vao"])) / float(d.get("toc", 1.0))


def tl_cat(ds):
    t, bd = 0.0, []
    for i, d in enumerate(ds):
        o = chuyen_cat(d)[1] if i > 0 else 0.0
        b = max(t - o, 0.0)
        bd.append(b)
        t = b + dai_cat(d)
    return bd, t


def dai_noi_bo(loai, ds):
    """Thời lượng một đoạn tính riêng (chuyển cảnh vào cảnh đầu không tính: phiên chính đặt ở chỗ nối)."""
    if not ds:
        return 0.0
    return (tl_motion(ds) if loai == "motion" else tl_cat(ds))[1]


# ----------------------------------------------------------------------------- tóm tắt nội dung

def chu_trong(v, ra):
    if isinstance(v, dict):
        for k in ("noi_dung", "tieu_de", "ten_nguoi", "chuc_danh", "so", "nhan", "chu", "chu_cuoi", "khau_hieu"):
            x = v.get(k)
            if isinstance(x, str) and x.strip():
                ra.append(x.replace("\n", " ").strip())
        for k, x in v.items():
            if isinstance(x, (dict, list)) and k not in ("kf",):
                chu_trong(x, ra)
    elif isinstance(v, list):
        for x in v:
            chu_trong(x, ra)
    return ra


def tom_canh(loai, c):
    if loai == "cat":
        return "%s %s-%s s" % (os.path.basename(str(c.get("file", "?"))), so(float(c["vao"])), so(float(c["ra"])))
    chu = chu_trong(c.get("lop", []), [])
    khoi = sorted({L.get("khoi") for L in c.get("lop", []) if L.get("loai") == "khoi" and L.get("khoi")})
    s = " / ".join(dict.fromkeys(chu))[:90] or "(không có chữ)"
    return s + ((" [khối: %s]" % ", ".join(khoi)) if khoi else "")


def loi_kich_ban(sb, i):
    """Lời, thoại, chữ, hành động của cảnh thứ i trong storyboard (hk-kich-ban hoặc hk-phim-ai)."""
    try:
        c = sb["canh"][i]
    except (KeyError, IndexError, TypeError):
        return ""
    phan = [str(c[k]) for k in ("loi", "thoai", "chu", "hanh_dong", "hinh") if c.get(k)]
    return " | ".join(phan)[:160]


# ----------------------------------------------------------------------------- quy tắc nhất quán

def doc_chu_de(goc, goc_du_an):
    try:
        sys.path.insert(0, MOTION_DIR)
        from motion_nen import doc_chu_de_spec, CHU_DE_MAC_DINH  # noqa: E402
        return doc_chu_de_spec(goc.get("chu_de", CHU_DE_MAC_DINH), goc_du_an)
    except Exception:
        return None


def gom(v, khoa, ra):
    if isinstance(v, dict):
        for k, x in v.items():
            if k == khoa and isinstance(x, str):
                ra.add(x)
            gom(x, khoa, ra)
    elif isinstance(v, list):
        for x in v:
            gom(x, khoa, ra)
    return ra


def gom_mau(v, ra):
    if isinstance(v, str) and HEX.match(v):
        ra.add(v[:7].lower())
    elif isinstance(v, dict):
        for x in v.values():
            gom_mau(x, ra)
    elif isinstance(v, list):
        for x in v:
            gom_mau(x, ra)
    return ra


def gan_mau(m, bang, nguong=40):
    r, g, b = (int(m[i:i + 2], 16) for i in (1, 3, 5))
    for x in bang:
        r2, g2, b2 = (int(x[i:i + 2], 16) for i in (1, 3, 5))
        if math.sqrt((r - r2) ** 2 + (g - g2) ** 2 + (b - b2) ** 2) <= nguong:
            return True
    return False


def quy_tac(loai, nguon, goc_du_an, luu_y):
    if loai == "cat":
        kieu = sorted({chuyen_cat(d)[0] for d in nguon["doan"]} | {"cat"})
        return {"chuyen_canh": kieu, "luu_y": luu_y}
    goc = {k: v for k, v in nguon.items() if k != "canh"}
    cd = doc_chu_de(goc, goc_du_an)
    font = set(VAI_FONT) | gom(nguon, "font", set())
    mau = gom_mau(nguon, set())
    if cd:
        font |= set((cd.get("font") or {}).values())
        mau |= gom_mau([cd.get("mau"), cd.get("bieu_do"), cd.get("nen")], set())
    kieu = sorted({chuyen_canh(c)[0] for c in nguon["canh"]} | {"cat"})
    return {"font": sorted(font), "mau": sorted(mau), "chuyen_canh": kieu, "luu_y": luu_y}


# ----------------------------------------------------------------------------- khoá

def chia_deu(dai, n):
    """Chia danh sách thời lượng thành n nhóm liền nhau, cân thời lượng (mốc gần đích nhất), mỗi nhóm ít nhất 1."""
    tong, cong, t = sum(dai), [], 0.0
    for d in dai:
        t += d
        cong.append(t)
    moc = [0]
    for k in range(1, n):
        dich = tong * k / n
        ung = range(moc[-1] + 1, len(dai) - (n - k) + 1)
        moc.append(min(ung, key=lambda j: (abs(cong[j - 1] - dich), j)))
    return moc


def viet_giao_viec(K, d, i):
    k = K.k
    so_dau, so_cuoi = d["tu"] + 1, d["den"]
    dong = ["# Đoạn %s: %s %d-%d của %d, dài %s s (từ %s s đến %s s của video)" % (
        d["id"], "cảnh" if K.loai == "motion" else "clip", so_dau, so_cuoi, k["so_muc"], so(d["dai"]),
        so(d["bd_toan"]), so(d["bd_toan"] + d["dai"])), ""]
    dong.append("Sửa duy nhất file %s/%s (chỉ khoá \"%s\"). Đường dẫn file tính từ thư mục dự án: %s" % (
        d["id"], K.ten_file, K.khoa_ds, K.goc_du_an))
    dong.append("Không sửa %s và không sửa đoạn khác. Giữ đúng thời lượng %s s (lệch tối đa 1 khung)." % (
        TEN_KHUNG, so(d["dai"])))
    if i > 0:
        cv = d.get("chuyen_vao") or {}
        cv = cv if isinstance(cv, dict) else {"kieu": cv}
        dong.append("Chuyển cảnh vào đoạn do phiên chính đặt khi ghép (%s): để nguyên %s đầu." % (
            cv.get("kieu") or cv.get("chuyen") or "cat", "chuyen_canh cảnh" if K.loai == "motion" else "chuyen của clip"))
    q = k["quy_tac"]
    if K.loai == "motion":
        g = k["goc"]
        dong.append("Khung chung: %sx%s, %s fps, chủ đề %s. Font được dùng: %s. Chuyển cảnh trong đoạn: %s." % (
            g.get("khung", {}).get("rong", 1080), g.get("khung", {}).get("cao", 1920), g.get("khung", {}).get("fps", 30),
            g.get("chu_de", "mặc định") if isinstance(g.get("chu_de"), str) else "riêng của dự án",
            ", ".join(q["font"]), ", ".join(q["chuyen_canh"])))
        dong.append("Màu: dùng màu của chủ đề (xem chia_doan.py kiem báo màu lạ); màu nhấn riêng chỉ khi giao việc ghi.")
        nhip = [round(b - d["bd_toan"], 3) for b in g.get("nhip", []) if d["bd_toan"] <= b < d["bd_toan"] + d["dai"]]
        if nhip:
            dong.append("Nhịp nhạc trong đoạn (giây tính từ đầu đoạn): " + ", ".join(so(x) for x in nhip[:24]))
    else:
        dong.append("Khung chung: %s, %s fps. Chuyển giữa các clip trong đoạn: %s." % (
            k["goc"].get("kt", "1920x1080"), k["goc"].get("fps", 30), ", ".join(q["chuyen_canh"])))
    for x in q.get("luu_y") or []:
        dong.append("Lưu ý chung: " + x)
    dong += ["", "## Nội dung"]
    dong += ["- %d: %s" % (so_dau + j, x) for j, x in enumerate(d["noi_dung"])]
    if d.get("truoc"):
        dong.append("Đoạn trước kết thúc bằng: " + d["truoc"])
    if d.get("sau"):
        dong.append("Đoạn sau mở bằng: " + d["sau"])
    dong += ["", "## Yêu cầu riêng"]
    dong += ["- " + x for x in d.get("yeu_cau", [])] or ["- (chưa có: làm cho đẹp, gọn, đúng nội dung)"]
    dong += ["", "## Khi xong",
             "python \"%s\" kiem \"%s\" %s" % (os.path.abspath(__file__), K.dir, d["id"]),
             "python \"%s\" xem \"%s\" %s" % (os.path.abspath(__file__), K.dir, d["id"]),
             "Xem ảnh %s/xem_nho.jpg, sửa đến khi kiểm đạt, rồi trả lời phiên chính tối đa 10 dòng." % d["id"]]
    with open(os.path.join(K.dir, d["id"], "GIAO_VIEC.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(dong) + "\n")


def lenh_khoa(a):
    nguon_p = os.path.abspath(a.file)
    nguon = doc(nguon_p)
    if "canh" in nguon and isinstance(nguon["canh"], list) and any("lop" in c for c in nguon["canh"]):
        loai, khoa_ds = "motion", "canh"
    elif "doan" in nguon and isinstance(nguon["doan"], list):
        loai, khoa_ds = "cat", "doan"
    elif "canh" in nguon:
        sys.exit("Đây là storyboard, chưa phải file cảnh. Tạo file cảnh trước:\n"
                 "  python motion.py tu-storyboard %s --mau <mẫu> --ra canh.json\n"
                 "rồi chạy: chia_doan.py khoa canh.json --kich-ban %s" % (a.file, a.file))
    else:
        sys.exit("Không nhận ra file: cần canh.json (hk-motion) hoặc ds.json (hk-cat-ghep).")
    ds = nguon[khoa_ds]
    goc_du_an = os.path.dirname(nguon_p)
    thu_muc = os.path.join(goc_du_an, "chia_doan")
    if os.path.exists(os.path.join(thu_muc, TEN_KHUNG)) and not a.lam_lai:
        sys.exit("Đã chia rồi (%s). Thêm --lam-lai để chia lại (ghi đè các đoạn)." % thu_muc)
    dai = [dai_canh(c) if loai == "motion" else dai_cat(c) for c in ds]
    if a.moc:
        moc = [0] + sorted({int(x) - 1 for x in a.moc.split(",") if x.strip()} - {0})
        if moc[-1] >= len(ds):
            sys.exit("Mốc %d vượt số cảnh (%d)." % (moc[-1] + 1, len(ds)))
    else:
        n = a.doan or max(2, min(4, len(ds) // 3))
        if len(ds) < 2 * n and not a.ep:
            sys.exit("Chỉ có %d %s: chia %d đoạn thì mỗi đoạn quá ít, không đáng (thêm --ep để vẫn chia)."
                     % (len(ds), "cảnh" if loai == "motion" else "clip", n))
        moc = chia_deu(dai, min(n, len(ds)))
    moc.append(len(ds))
    sb = doc(a.kich_ban) if a.kich_ban else None
    bd, _ = tl_motion(ds) if loai == "motion" else tl_cat(ds)
    doan = []
    for j, (t0, t1) in enumerate(zip(moc, moc[1:])):
        phan = ds[t0:t1]
        d = {"id": "d%02d" % (j + 1), "tu": t0, "den": t1, "dai": round(dai_noi_bo(loai, phan), 4),
             "bd_toan": round(bd[t0], 4),
             "noi_dung": [tom_canh(loai, c) + ((" || kịch bản: " + loi_kich_ban(sb, t0 + x)) if sb and
                                               loi_kich_ban(sb, t0 + x) else "") for x, c in enumerate(phan)],
             "yeu_cau": []}
        if j > 0:
            c0 = phan[0]
            if loai == "motion":
                d["chuyen_vao"] = c0.get("chuyen_canh")
            else:
                d["chuyen_vao"] = {k: c0[k] for k in ("chuyen", "dai_chuyen") if k in c0} or None
        doan.append(d)
    for j, d in enumerate(doan):
        if j > 0:
            d["truoc"] = doan[j - 1]["noi_dung"][-1][:120]
        if j + 1 < len(doan):
            d["sau"] = doan[j + 1]["noi_dung"][0][:120]
    goc = {k: v for k, v in nguon.items() if k != khoa_ds}
    k = {"phien_ban": 1, "loai": loai, "nguon": os.path.basename(nguon_p), "tao_luc": time.strftime("%Y-%m-%d %H:%M"),
         "so_muc": len(ds), "goc": goc, "van_tay_goc": bam(goc),
         "quy_tac": quy_tac(loai, nguon, goc_du_an, a.luu_y or []), "doan": doan}
    os.makedirs(thu_muc, exist_ok=True)
    ghi(os.path.join(thu_muc, TEN_KHUNG), k)
    K = Khung(thu_muc)
    for j, d in enumerate(doan):
        os.makedirs(os.path.join(thu_muc, d["id"]), exist_ok=True)
        for cu in glob.glob(os.path.join(thu_muc, d["id"], "_kiem.json")):
            os.remove(cu)
        ghi(K.file_doan(d["id"]), {khoa_ds: ds[d["tu"]:d["den"]]})
        viet_giao_viec(K, d, j)
    print("Đã chia %d %s thành %d đoạn trong %s:" % (len(ds), "cảnh" if loai == "motion" else "clip", len(doan), thu_muc))
    for d in doan:
        print("  %s: %s %d-%d, %s s" % (d["id"], "cảnh" if loai == "motion" else "clip", d["tu"] + 1, d["den"], so(d["dai"])))
    print("Giao từng đoạn cho tác tử hk-lam-doan (gọi song song); mỗi tác tử đọc %s/<đoạn>/GIAO_VIEC.md." % thu_muc)


def lenh_giao(a):
    K = Khung(tim_thu_muc(a.thu_muc))
    d = K.doan(a.doan)[0]
    d.setdefault("yeu_cau", []).append(" ".join(a.yeu_cau).strip())
    ghi(os.path.join(K.dir, TEN_KHUNG), K.k)
    viet_giao_viec(K, d, K.k["doan"].index(d))
    print("Đã ghi yêu cầu cho %s (%d yêu cầu)." % (d["id"], len(d["yeu_cau"])))


# ----------------------------------------------------------------------------- kiểm

def duong_dan_trong(v, ra):
    if isinstance(v, dict):
        for k, x in v.items():
            if k in KHOA_DUONG_DAN and isinstance(x, str) and not x.startswith("#") and ("." in x or "/" in x):
                ra.append(x)
            else:
                duong_dan_trong(x, ra)
    elif isinstance(v, list):
        for x in v:
            duong_dan_trong(x, ra)
    return ra


def kiem_doan(K, d):
    """Trả (lỗi, lưu ý, thông tin) của một đoạn."""
    loi, luu, tin = [], [], {}
    p = K.file_doan(d["id"])
    if not os.path.exists(p):
        return ["chưa có file %s" % os.path.relpath(p, K.dir)], [], tin
    try:
        x = doc(p)
    except ValueError as e:
        return ["file JSON hỏng: %s" % e], [], tin
    thua = [k for k in x if k not in (K.khoa_ds, "ghi_chu")]
    if thua:
        loi.append("có khoá gốc %s: khung chung chỉ phiên chính sửa ở %s" % (", ".join(thua), TEN_KHUNG))
    ds = x.get(K.khoa_ds) or []
    if not ds:
        loi.append("đoạn trống")
        return loi, luu, tin
    if K.k["van_tay_goc"] != bam(K.k["goc"]):
        luu.append("khung chung đã bị sửa sau khi chia (phiên chính sửa thì không sao)")
    fps = float((K.k["goc"].get("khung") or {}).get("fps", 30) if K.loai == "motion" else K.k["goc"].get("fps", 30))
    dai = dai_noi_bo(K.loai, ds)
    tin.update(so_muc=len(ds), dai=dai)
    if abs(dai - d["dai"]) > 1.0 / fps + 1e-6:
        loi.append("dài %s s, kế hoạch %s s (lệch %s%s s): chỉnh 'dai' cảnh cuối cho khớp nhịp ghép" % (
            so(dai), so(d["dai"]), "+" if dai > d["dai"] else "-", so(abs(dai - d["dai"]))))
    q = K.k["quy_tac"]
    idx = K.k["doan"].index(d)
    if idx > 0:
        dau = ds[0].get("chuyen_canh") if K.loai == "motion" else {k: ds[0][k] for k in ("chuyen", "dai_chuyen") if k in ds[0]} or None
        if json.dumps(dau, sort_keys=True) != json.dumps(d.get("chuyen_vao"), sort_keys=True):
            luu.append("chuyển cảnh vào cảnh đầu khác khung chung: khi ghép sẽ dùng của khung chung")
    kieu = [chuyen_canh(c)[0] if K.loai == "motion" else chuyen_cat(c)[0] for c in ds[1:]]
    la = sorted({k for k in kieu if k not in q["chuyen_canh"]})
    if la:
        luu.append("chuyển cảnh ngoài khung chung: %s (được dùng: %s)" % (", ".join(la), ", ".join(q["chuyen_canh"])))
    if K.loai == "motion":
        font_la = sorted(f for f in gom(ds, "font", set()) if f not in q["font"])
        if font_la:
            loi.append("font ngoài khung chung: %s (dùng: vai tieu-de, noi-dung, so, nhan hoặc font đã khoá)" % ", ".join(font_la))
        mau_la = sorted(m for m in gom_mau(ds, set()) if not gan_mau(m, q["mau"]))
        if mau_la:
            luu.append("màu lạ so với chủ đề: %s%s" % (", ".join(mau_la[:5]), " ..." if len(mau_la) > 5 else ""))
    for f in sorted(set(duong_dan_trong(ds, []))):
        if not os.path.exists(f if os.path.isabs(f) else os.path.join(K.goc_du_an, f)):
            loi.append("không thấy file %s (đường dẫn tính từ %s)" % (f, K.goc_du_an))
    if K.loai == "cat":
        for j, c in enumerate(ds, 1):
            try:
                if float(c["ra"]) <= float(c["vao"]):
                    loi.append("clip %d: ra <= vao" % j)
            except (KeyError, ValueError):
                loi.append("clip %d: thiếu vao/ra" % j)
    if not loi and K.loai == "motion":
        try:
            p_xem = viet_ban_xem(K, d, ds)
            sys.path.insert(0, MOTION_DIR)
            from motion_dung import Dung  # noqa: E402
            Dung(p_xem, "nhap")
        except SystemExit as e:
            loi.append("máy dựng không đọc được đoạn: %s" % e)
        except Exception as e:  # lỗi cấu trúc cảnh/lớp
            loi.append("máy dựng không đọc được đoạn: %s: %s" % (type(e).__name__, str(e)[:160]))
    with open(p, "rb") as f:
        van_tay = hashlib.sha256(f.read()).hexdigest()[:16]
    ghi(os.path.join(K.dir, d["id"], "_kiem.json"), {"luc": time.strftime("%H:%M"), "dat": not loi, "file": van_tay,
                                                       "loi": len(loi), "luu_y": len(luu)})
    return loi, luu, tin


def in_kiem(K, ma=None):
    loi_tong = luu_tong = 0
    for d in K.doan(ma):
        loi, luu, tin = kiem_doan(K, d)
        loi_tong += len(loi)
        luu_tong += len(luu)
        dau = "ĐẠT" if not loi else "LỖI"
        mo = ("%d %s, dài %s s (kế hoạch %s s)" % (tin["so_muc"], "cảnh" if K.loai == "motion" else "clip",
                                                   so(tin["dai"]), so(d["dai"]))) if tin else ""
        print("%s %s %s" % (d["id"], dau, mo))
        for x in loi[:8]:
            print("   lỗi: " + x)
        for x in luu[:4]:
            print("   lưu ý: " + x)
    return loi_tong, luu_tong


def lenh_kiem(a):
    K = Khung(tim_thu_muc(a.thu_muc))
    loi, luu = in_kiem(K, a.doan)
    sys.exit(1 if loi else (2 if luu else 0))


# ----------------------------------------------------------------------------- xem riêng một đoạn

def tuyet_doi(v, goc):
    """Đổi đường dẫn tương đối (tính từ thư mục dự án) thành tuyệt đối, để file xem nằm chỗ khác vẫn đúng."""
    if isinstance(v, dict):
        return {k: (os.path.join(goc, x) if k in KHOA_DUONG_DAN and isinstance(x, str) and not os.path.isabs(x)
                    and os.path.exists(os.path.join(goc, x)) else tuyet_doi(x, goc)) for k, x in v.items()}
    if isinstance(v, list):
        return [tuyet_doi(x, goc) for x in v]
    return v


def viet_ban_xem(K, d, ds):
    """File dựng riêng một đoạn, cho ra khung y như bản ghép: cùng gốc, nhịp và hiệu ứng dời về đầu đoạn."""
    p = os.path.join(K.dir, d["id"], "_xem.json")
    if K.loai == "motion":
        g = json.loads(json.dumps(K.k["goc"]))
        t0 = d["bd_toan"]
        g.pop("am_thanh", None)  # xem đoạn: không tiếng (nhạc, giọng thuộc cả video)
        if g.get("nhip"):
            g["nhip"] = [round(b - t0, 4) for b in g["nhip"] if b - t0 >= -0.5]
        if g.get("hieu_ung"):
            hu = []
            for h in g["hieu_ung"]:
                h = dict(h)
                if "bd" in h:
                    h["bd"] = round(float(h["bd"]) - t0, 4)
                if isinstance(h.get("luc"), list):
                    h["luc"] = [round(float(x) - t0, 4) for x in h["luc"] if float(x) - t0 >= 0]
                hu.append(h)
            g["hieu_ung"] = hu
        g["thu_muc_goc"] = K.goc_du_an
        g["so_canh_truoc"] = d["tu"]
        dau = dict(ds[0])
        if K.k["doan"].index(d) > 0:
            dau.pop("chuyen_canh", None)
        g["canh"] = [dau] + ds[1:]
    else:
        g = dict(K.k["goc"])
        g["doan"] = tuyet_doi([dict(ds[0], chuyen="cat")] + ds[1:], K.goc_du_an)
    ghi(p, g)
    return p


def lenh_xem(a):
    K = Khung(tim_thu_muc(a.thu_muc))
    d = K.doan(a.doan)[0]
    loi, luu, tin = kiem_doan(K, d)
    if loi:
        print("%s chưa kiểm đạt, sửa trước:" % d["id"])
        for x in loi[:8]:
            print("   lỗi: " + x)
        sys.exit(1)
    p_xem = os.path.join(K.dir, d["id"], "_xem.json")
    if K.loai == "cat":
        viet_ban_xem(K, d, doc(K.file_doan(d["id"]))["doan"])
    anh = os.path.join(K.dir, d["id"], "xem.jpg")
    vid = os.path.join(K.dir, d["id"], "xem.mp4")
    py = sys.executable
    if K.loai == "motion":
        r = subprocess.run([py, MOTION, "xem", p_xem, "--ra", anh], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode:
            sys.exit("Xem lỗi: " + (r.stderr or r.stdout)[-600:])
        if a.video:
            lenh = [py, MOTION, "dung", p_xem, "--ra", vid, "--chat-luong", "nhap", "--luong", str(a.luong)]
            r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                sys.exit("Dựng nháp lỗi: " + (r.stderr or r.stdout)[-600:])
    else:
        r = subprocess.run([py, CAT_GHEP, "dung", p_xem, "--ra", vid], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode:
            sys.exit("Dựng nháp lỗi: " + (r.stderr or r.stdout)[-600:])
        n = 8
        dai = max(tin["dai"], 0.1)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-vf",
                        "fps=%f,scale=320:-2,tile=4x2:padding=6:color=0x18181c" % (n / dai), "-frames:v", "1", anh],
                       check=True)
        C.ban_nho(anh)
    print("%s: ảnh duyệt %s%s" % (d["id"], os.path.relpath(anh, K.dir).replace("xem.jpg", "xem_nho.jpg"),
                                  (", video nháp " + os.path.relpath(vid, K.dir)) if os.path.exists(vid) and
                                  (a.video or K.loai == "cat") else ""))
    for x in luu[:4]:
        print("   lưu ý: " + x)


# ----------------------------------------------------------------------------- trạng thái

def lenh_trang_thai(a):
    K = Khung(tim_thu_muc(a.thu_muc))
    print("%s, %d đoạn, gốc %s (chia lúc %s)" % ("Motion" if K.loai == "motion" else "Cắt ghép", len(K.k["doan"]),
                                                K.k["nguon"], K.k["tao_luc"]))
    for d in K.doan():
        p = K.file_doan(d["id"])
        if not os.path.exists(p):
            print("  %s: chưa có file" % d["id"])
            continue
        with open(p, "rb") as f:
            vt = hashlib.sha256(f.read()).hexdigest()[:16]
        kq = os.path.join(K.dir, d["id"], "_kiem.json")
        k = doc(kq) if os.path.exists(kq) else None
        if not k:
            tt = "chưa kiểm"
        elif k["file"] != vt:
            tt = "đã sửa sau lần kiểm %s" % k["luc"]
        else:
            tt = ("kiểm đạt %s" % k["luc"]) if k["dat"] else ("kiểm LỖI %s (%d lỗi)" % (k["luc"], k["loi"]))
        try:
            ds = doc(p).get(K.khoa_ds) or []
            dai = so(dai_noi_bo(K.loai, ds))
        except ValueError:
            ds, dai = [], "?"
        yc = len(d.get("yeu_cau", []))
        print("  %s: %s, %d %s, %s/%s s%s" % (d["id"], tt, len(ds), "cảnh" if K.loai == "motion" else "clip", dai,
                                            so(d["dai"]), (", %d yêu cầu riêng" % yc) if yc else ""))


# ----------------------------------------------------------------------------- ghép

def ghep_ds(K):
    tat_ca = []
    for j, d in enumerate(K.doan()):
        ds = [dict(c) for c in doc(K.file_doan(d["id"]))[K.khoa_ds]]
        if j > 0:
            cv = d.get("chuyen_vao")
            if K.loai == "motion":
                ds[0].pop("chuyen_canh", None)
                if cv is not None:
                    ds[0]["chuyen_canh"] = cv
            else:
                ds[0].pop("chuyen", None)
                ds[0].pop("dai_chuyen", None)
                ds[0].update(cv or {})
        tat_ca += ds
    return tat_ca


def lenh_ghep(a):
    K = Khung(tim_thu_muc(a.thu_muc))
    loi, luu = in_kiem(K)
    if loi:
        sys.exit("Chưa ghép: còn %d lỗi ở trên. Giao lại cho tác tử của đoạn đó sửa." % loi)
    ds = ghep_ds(K)
    ra = os.path.abspath(a.ra or os.path.join(K.goc_du_an, "canh_ghep.json" if K.loai == "motion" else "ds_ghep.json"))
    spec = dict(K.k["goc"])
    if os.path.dirname(ra) != K.goc_du_an:
        if K.loai == "motion":
            spec["thu_muc_goc"] = K.goc_du_an
        else:
            ds = tuyet_doi(ds, K.goc_du_an)
    spec[K.khoa_ds] = ds
    ghi(ra, spec)
    _, tong = tl_motion(ds) if K.loai == "motion" else tl_cat(ds)
    print("Đã ghép %d đoạn, %d %s, dài %s s: %s" % (len(K.k["doan"]), len(ds), "cảnh" if K.loai == "motion" else "clip",
                                                    so(tong), ra))
    if a.dung:
        py = sys.executable
        lenh = ([py, MOTION, "dung", ra, "--ra", a.dung, "--chat-luong", a.chat_luong] if K.loai == "motion"
                else [py, CAT_GHEP, "dung", ra, "--ra", a.dung])
        r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace")
        dong = [x for x in (r.stdout or "").splitlines() if x.strip()]
        if r.returncode:
            sys.exit("Dựng lỗi: " + (r.stderr or r.stdout)[-800:])
        xong = [x for x in dong if x.startswith("Xong")]
        print((xong or dong or ["Đã dựng: " + a.dung])[-1])
        print("Tiếp: chia_doan.py soat-noi %s %s" % (K.dir, a.dung))


# ----------------------------------------------------------------------------- soát chỗ nối

def ti_le(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", video], capture_output=True, text=True)
    try:
        w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
        return h / w
    except ValueError:
        return 9 / 16


def font_viet(co=18):
    from PIL import ImageFont
    for f in sorted(glob.glob(os.path.join(C.THU_MUC_FONT, "**", "*.ttf"), recursive=True)):
        if "BeVietnam" in f or "PlusJakarta" in f:
            try:
                return ImageFont.truetype(f, co)
            except OSError:
                pass
    return ImageFont.load_default()


def khung_tai(video, t, rong=160, tl=9 / 16):
    """Một khung nhỏ RGB (numpy) tại giây t."""
    import numpy as np
    cao = int(rong * tl) // 2 * 2
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % max(t, 0), "-i", video, "-frames:v", "1",
                        "-vf", "scale=%d:%d" % (rong, cao), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    if len(r.stdout) < rong * cao * 3:
        return None
    return np.frombuffer(r.stdout[:rong * cao * 3], dtype=np.uint8).reshape(cao, rong, 3).astype(np.float32) / 255


def dac_trung(a):
    """Độ sáng, độ bão hoà, nhiệt màu (đỏ trừ lam) trung bình của một khung."""
    import numpy as np
    mx, mn = a.max(axis=2), a.min(axis=2)
    sang = float((0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).mean())
    bh = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    nhiet = float((a[..., 0] - a[..., 2]).mean())
    return sang, bh, nhiet


def am_luong(video, t0, t1):
    """Độ to (dB RMS) của tiếng trong khoảng [t0, t1]."""
    import numpy as np
    if t1 - t0 < 0.05:
        return None
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % max(t0, 0), "-t", "%.3f" % (t1 - t0), "-i", video,
                        "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768
    if x.size < 100:
        return None
    return float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-6))


def lenh_soat_noi(a):
    import numpy as np
    from PIL import Image, ImageDraw
    K = Khung(tim_thu_muc(a.thu_muc))
    if not os.path.exists(a.video):
        sys.exit("Không thấy video " + a.video)
    ds = ghep_ds(K)
    if K.loai == "motion":
        bd, _ = tl_motion(ds)
        dai_cc = [chuyen_canh(c)[1] if i else 0.0 for i, c in enumerate(ds)]
    else:
        bd, _ = tl_cat(ds)
        dai_cc = [chuyen_cat(c)[1] if i else 0.0 for i, c in enumerate(ds)]
    dau_doan = {d["tu"]: d["id"] for d in K.doan()[1:]}
    truoc_doan = {d["tu"]: K.doan()[i]["id"] for i, d in enumerate(K.doan()[1:])}
    tl = ti_le(a.video)
    noi = []
    for i in range(1, len(ds)):
        t_truoc = max(bd[i] - 0.08, 0)
        t_sau = bd[i] + dai_cc[i] + 0.08
        fa, fb = khung_tai(a.video, t_truoc, tl=tl), khung_tai(a.video, t_sau, tl=tl)
        if fa is None or fb is None:
            continue
        ea, eb = dac_trung(fa), dac_trung(fb)
        la, lb = am_luong(a.video, t_truoc - 0.6, t_truoc), am_luong(a.video, t_sau, t_sau + 0.6)
        noi.append({"i": i, "t": bd[i], "doan": i in dau_doan, "sang": abs(ea[0] - eb[0]), "bh": abs(ea[1] - eb[1]),
                    "nhiet": abs(ea[2] - eb[2]), "db": abs(la - lb) if la is not None and lb is not None else 0.0,
                    "anh": (fa, fb)})
    trong = [n for n in noi if not n["doan"]]
    nguong = {}
    for k, toi_thieu in (("sang", 0.15), ("bh", 0.18), ("nhiet", 0.12), ("db", 6.0)):
        gt = [n[k] for n in trong]
        nguong[k] = max(toi_thieu, (max(gt) * 1.25) if gt else 0)
    ten = {"sang": "độ sáng", "bh": "độ đậm màu", "nhiet": "tông nóng lạnh", "db": "âm lượng"}
    co_van_de = 0
    hang = []
    for n in [x for x in noi if x["doan"]]:
        lech = [k for k in ("sang", "bh", "nhiet", "db") if n[k] > nguong[k]]
        nhan = "%s sang %s lúc %s s" % (truoc_doan[n["i"]], dau_doan[n["i"]], so(n["t"]))
        if lech:
            co_van_de += 1
            print("NÊN XEM %s: nhảy %s (lệch %s; chỗ nối trong đoạn tối đa %s)" % (
                nhan, ", ".join(ten[k] for k in lech),
                ", ".join((so(n[k]) + " dB") if k == "db" else so(n[k]) for k in lech),
                ", ".join((so(nguong[k]) + " dB") if k == "db" else so(nguong[k]) for k in lech)))
        else:
            print("ổn     %s" % nhan)
        hang.append((nhan, n["anh"], bool(lech)))
    if not hang:
        print("Không có chỗ nối giữa các đoạn để soát.")
        return
    o_w = 320 if tl <= 1 else 200
    o_h, lab = int(o_w * tl), 30
    fnt = font_viet(18)
    tam = Image.new("RGB", (2 * o_w + 24, len(hang) * (o_h + lab + 8) + 8), (24, 24, 28))
    dr = ImageDraw.Draw(tam)
    for j, (nhan, (fa, fb), lech) in enumerate(hang):
        y = 8 + j * (o_h + lab + 8)
        dr.text((8, y + 6), nhan + ("   NÊN XEM" if lech else ""), fill=(255, 120, 90) if lech else (255, 214, 10), font=fnt)
        for x, f in ((8, fa), (16 + o_w, fb)):
            tam.paste(Image.fromarray((f * 255).astype(np.uint8)).resize((o_w, o_h)), (x, y + lab))
    anh = os.path.join(K.dir, "soat_noi.jpg")
    tam.save(anh, quality=88)
    C.ban_nho(anh)
    print("Ảnh: %s (trái: cuối đoạn trước, phải: đầu đoạn sau)" % os.path.relpath(anh.replace(".jpg", "_nho.jpg"), K.goc_du_an))
    sys.exit(2 if co_van_de else 0)


# ----------------------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("khoa", help="khoá khung chung và chia đoạn")
    a.add_argument("file")
    a.add_argument("--doan", type=int, help="số đoạn (mặc định: khoảng 3 cảnh một đoạn, 2 đến 4 đoạn)")
    a.add_argument("--moc", help="số thứ tự cảnh mở đầu mỗi đoạn mới, vd 4,7")
    a.add_argument("--kich-ban", help="storyboard sb.json để ghi lời, thoại vào giao việc")
    a.add_argument("--luu-y", action="append", help="lưu ý chung cho mọi đoạn (lặp được)")
    a.add_argument("--lam-lai", action="store_true", help="chia lại, ghi đè các đoạn")
    a.add_argument("--ep", action="store_true", help="vẫn chia khi ít cảnh")
    a = sub.add_parser("giao", help="ghi yêu cầu riêng cho một đoạn")
    a.add_argument("thu_muc")
    a.add_argument("doan")
    a.add_argument("yeu_cau", nargs="+")
    a = sub.add_parser("kiem", help="soát đoạn với khung chung")
    a.add_argument("thu_muc")
    a.add_argument("doan", nargs="?")
    a = sub.add_parser("xem", help="ảnh duyệt (và video nháp) của một đoạn")
    a.add_argument("thu_muc")
    a.add_argument("doan")
    a.add_argument("--video", action="store_true")
    a.add_argument("--luong", type=int, default=1, help="số luồng dựng (mặc định 1: nhiều phiên phụ chạy cùng lúc)")
    a = sub.add_parser("trang-thai", help="tình trạng các đoạn")
    a.add_argument("thu_muc")
    a = sub.add_parser("ghep", help="ghép các đoạn thành một file")
    a.add_argument("thu_muc")
    a.add_argument("--ra")
    a.add_argument("--dung", help="dựng luôn ra video này")
    a.add_argument("--chat-luong", choices=["nhap", "chuan", "cao"], default="chuan")
    a = sub.add_parser("soat-noi", help="soát chỗ nối giữa các đoạn trên video đã dựng")
    a.add_argument("thu_muc")
    a.add_argument("video")
    g = ap.parse_args()
    {"khoa": lenh_khoa, "giao": lenh_giao, "kiem": lenh_kiem, "xem": lenh_xem, "trang-thai": lenh_trang_thai,
     "ghep": lenh_ghep, "soat-noi": lenh_soat_noi}[g.lenh](g)


if __name__ == "__main__":
    main()
