#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""storyboard.py: kịch bản -> storyboard (cảnh, lời, chữ trên màn hình, thời lượng), khớp theo giọng đọc hoặc nhạc.

Chỉ cần Python 3.9+ và numpy; ffmpeg cho phần đọc âm thanh. Không cần mạng.

  python storyboard.py tach kich_ban.txt --ra sb.json [--ti-le 9:16] [--toc-do 3.2]
  python storyboard.py khop-giong sb.json --giong giong.wav [--chu giong_chu.json]
  python storyboard.py khop-nhac  sb.json --nhac nhac.mp3 [--moi 1|2|4] [--giu-thoi-luong]
  python storyboard.py xem sb.json

Định dạng kịch bản nhận được:
  - Mỗi đoạn cách nhau một dòng trống = một cảnh; hoặc dòng bắt đầu "# ", "Cảnh 3", "[3]".
  - Trong cảnh có thể ghi riêng: "Lời: ...", "Chữ: ...", "Hình: ...". Không ghi thì cả đoạn là lời đọc.
"""
import argparse, json, os, re, subprocess, sys, unicodedata, difflib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
except ImportError:
    np = None

NHAN = {"loi": ("lời", "loi", "voice", "vo", "đọc", "doc"), "chu": ("chữ", "chu", "text", "on-screen", "title"),
        "hinh": ("hình", "hinh", "visual", "ảnh", "anh", "cảnh quay")}


nfc = C.nfc


def am_tiet(s):
    return len(re.findall(r"[\wÀ-ỹ%]+", s))


def tach_kich_ban(txt):
    txt = nfc(txt).replace("\r\n", "\n")
    khoi, cur = [], []
    for dong in txt.split("\n"):
        d = dong.strip()
        dau_canh = re.match(r"^(#+\s*|cảnh\s*\d+\s*[:.\-]?\s*|canh\s*\d+\s*[:.\-]?\s*|\[\d+\]\s*|scene\s*\d+\s*[:.\-]?\s*)", d, re.I)
        if not d:
            if cur:
                khoi.append(cur)
                cur = []
            continue
        if dau_canh:
            if cur:
                khoi.append(cur)
            cur = []
            con = d[dau_canh.end():].strip()
            if con and not re.match(r"^(lời|chữ|hình|loi|chu|hinh)\s*:", con, re.I):
                cur.append("Tiêu đề: " + con)
            elif con:
                cur.append(con)
            continue
        cur.append(d)
    if cur:
        khoi.append(cur)
    canh = []
    for k in khoi:
        c = {"loi": [], "chu": [], "hinh": [], "tieu_de": ""}
        for d in k:
            m = re.match(r"^([^:]{1,14}):\s*(.*)$", d)
            loai = None
            if m:
                ten = m.group(1).strip().lower()
                for key, ds in NHAN.items():
                    if ten in ds:
                        loai = key
                if ten in ("tiêu đề",):
                    c["tieu_de"] = m.group(2)
                    continue
            if loai:
                c[loai].append(m.group(2))
            else:
                c["loi"].append(d)
        if any(c[x] for x in ("loi", "chu", "hinh")) or c["tieu_de"]:
            canh.append(c)
    return canh


def chia_cau_dai(loi, toi_da_giay, toc):
    """Cảnh đọc quá lâu -> chia theo câu để hình không đứng yên quá lâu."""
    if am_tiet(loi) / toc <= toi_da_giay:
        return [loi]
    cau = []
    for c in [c.strip() for c in re.split(r"(?<=[.!?…;:])\s+", loi) if c.strip()]:
        # câu đơn vẫn quá dài -> chia tiếp ở dấu phẩy
        cau += [x.strip() for x in re.split(r"(?<=,)\s+", c)] if am_tiet(c) / toc > toi_da_giay else [c]
    out, cur = [], ""
    for c in cau:
        if cur and am_tiet(cur + " " + c) / toc > toi_da_giay:
            out.append(cur)
            cur = c
        else:
            cur = (cur + " " + c).strip()
    if cur:
        out.append(cur)
    return out


def lenh_tach(a):
    with open(a.kich_ban, encoding="utf-8-sig") as f:
        ds = tach_kich_ban(f.read())
    canh, t = [], 0.0
    for c in ds:
        loi = " ".join(c["loi"]).strip()
        phan = chia_cau_dai(loi, a.toi_da, a.toc_do) if loi else [""]
        for j, p in enumerate(phan):
            chu = " ".join(c["chu"]) if j == 0 else ""
            if not chu and j == 0 and c["tieu_de"]:
                chu = c["tieu_de"]
            dai = max(a.toi_thieu, am_tiet(p) / a.toc_do + a.dem) if p else max(a.toi_thieu, am_tiet(chu) / 3.0 + 1.0)
            canh.append({"so": len(canh) + 1, "loi": p, "chu": chu, "hinh": " ".join(c["hinh"]), "nguon": "", "file_hinh": "",
                         "file_lop_truoc": "", "tu_khoa": [], "bd": round(t, 3), "kt": round(t + dai, 3), "dai": round(dai, 3)})
            t += dai
    sb = {"ti_le": a.ti_le, "toc_do": a.toc_do, "tong": round(t, 3), "giong": "", "nhac": "", "nhip": [], "canh": canh,
          "ghi_chu": "Claude điền: chu (chữ trên màn hình, ngắn), hinh (mô tả hình), nguon (tim/ve/ai/co-san), file_hinh."}
    ghi(a.ra, sb)
    in_bang(sb)
    print("\nĐã ghi %s. Tổng %.1f giây cho %d cảnh (ước theo %.1f âm tiết/giây)." % (a.ra, t, len(canh), a.toc_do))


# ----------------------------------------------------------------------------- âm thanh

def doc_am(duong, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", duong, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32), sr


def khoang_lang(x, sr, nguong_db=-38, toi_thieu=0.18):
    hop = int(sr * 0.02)
    n = len(x) // hop
    e = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, 1) + 1e-12)
    db = 20 * np.log10(e)
    ref = np.percentile(db, 95)
    lang = db < max(nguong_db, ref - 30)
    out, i = [], 0
    while i < n:
        if lang[i]:
            j = i
            while j < n and lang[j]:
                j += 1
            if (j - i) * hop / sr >= toi_thieu:
                out.append((i * hop / sr, j * hop / sr))
            i = j
        else:
            i += 1
    return out, n * hop / sr


def chuan_tu(w):
    return re.sub(r"[^\wÀ-ỹ%]+", "", nfc(w).lower())


def doc_tu_chep(duong):
    """Nhận file chữ chép (faster-whisper / phu_de.py / lam_gon.py): tìm mọi phần tử có chữ + mốc thời gian."""
    with open(duong, encoding="utf-8") as f:
        d = json.load(f)
    tu = []

    def duyet(o):
        if isinstance(o, dict):
            w = o.get("word", o.get("tu", o.get("text")))
            s = o.get("start", o.get("bd"))
            e = o.get("end", o.get("kt"))
            con = o.get("words") or o.get("tu_list") or o.get("cac_tu")
            if con:
                duyet(con)
                return
            if isinstance(w, str) and s is not None and e is not None and len(w.split()) <= 2:
                for p in w.split():
                    tu.append((chuan_tu(p), float(s), float(e)))
                return
            for v in o.values():
                duyet(v)
        elif isinstance(o, list):
            for v in o:
                duyet(v)
    duyet(d)
    return [t for t in tu if t[0]]


def lenh_khop_giong(a):
    sb = doc(a.sb)
    canh = sb["canh"]
    if a.chu:
        tu = doc_tu_chep(a.chu)
        if not tu:
            sys.exit("File chữ chép không có mốc thời gian từng từ.")
        seq_tu = [t[0] for t in tu]
        seq_kb, chu_canh = [], []
        for i, c in enumerate(canh):
            for w in c["loi"].split():
                cw = chuan_tu(w)
                if cw:
                    seq_kb.append(cw)
                    chu_canh.append(i)
        sm = difflib.SequenceMatcher(None, seq_kb, seq_tu, autojunk=False)
        map_kb = {}
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                map_kb[blk.a + k] = blk.b + k
        for i, c in enumerate(canh):
            idx = [k for k, ci in enumerate(chu_canh) if ci == i and k in map_kb]
            if idx:
                c["_bd"] = tu[map_kb[idx[0]]][1]
                c["_kt"] = tu[map_kb[idx[-1]]][2]
        khop = sum(1 for c in canh if "_bd" in c)
        bd = [c.get("_bd") for c in canh]
        # cảnh không khớp được (không có lời) -> nội suy giữa hai bên
        for i in range(len(canh)):
            if bd[i] is None:
                truoc = next((canh[j]["_kt"] for j in range(i - 1, -1, -1) if "_kt" in canh[j]), 0.0)
                bd[i] = truoc
        print("Khớp theo chữ chép: %d/%d cảnh nhận được mốc thời gian." % (khop, len(canh)))
        tong = tu[-1][2] + 0.6
    else:
        if np is None:
            sys.exit("Cần numpy: python -m pip install numpy")
        x, sr = doc_am(a.giong)
        lang, tong = khoang_lang(x, sr)
        w = np.array([max(am_tiet(c["loi"]), 1) for c in canh], float)
        # điểm chia mong đợi theo tỉ lệ số âm tiết, rồi bắt vào khoảng lặng gần nhất (theo thứ tự)
        noi = [(s + e) / 2 for s, e in lang if s > 0.3 and e < tong - 0.3]
        dau = lang[0][1] if lang and lang[0][0] <= 0.05 else 0.0
        cuoi = lang[-1][0] if lang and lang[-1][1] >= tong - 0.05 else tong
        mong = dau + np.cumsum(w)[:-1] / w.sum() * (cuoi - dau)
        bd, last = [0.0], dau
        for m in mong:
            ung = [p for p in noi if p > last + 0.6]
            p = min(ung, key=lambda q: abs(q - m)) if ung else m
            if abs(p - m) > 2.5:
                p = m
            bd.append(p)
            last = p
        print("Khớp theo khoảng lặng: %d chỗ ngắt tìm thấy, chia %d cảnh. Nên có chữ chép (--chu) để chính xác hơn." % (len(noi), len(canh)))
    for i, c in enumerate(canh):
        c["bd"] = round(max(0.0, bd[i] - 0.15), 3) if i else 0.0
    for i, c in enumerate(canh):
        c["kt"] = round(canh[i + 1]["bd"] if i + 1 < len(canh) else tong, 3)
        c["dai"] = round(c["kt"] - c["bd"], 3)
        c.pop("_bd", None)
        c.pop("_kt", None)
    sb["giong"] = os.path.relpath(os.path.abspath(a.giong), os.path.dirname(os.path.abspath(a.sb))).replace("\\", "/")
    sb["tong"] = round(tong, 3)
    ghi(a.sb, sb)
    in_bang(sb)


def tim_nhip(x, sr):
    """Phát hiện nhịp: năng lượng đột biến (spectral flux) + tự tương quan để ra BPM, rồi dựng lưới nhịp."""
    hop, n_fft = 512, 1024
    n = 1 + (len(x) - n_fft) // hop
    if n < 10:
        return [], 0
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    S = np.abs(np.fft.rfft(x[idx] * np.hanning(n_fft), axis=1))
    flux = np.maximum(np.diff(np.log1p(S), axis=0), 0).sum(1)
    flux = np.concatenate([[0], flux])
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fr = sr / hop
    ac = np.correlate(flux, flux, "full")[n - 1:]
    lo, hi = int(fr * 60 / 180), int(fr * 60 / 70)
    lag = lo + int(np.argmax(ac[lo:hi]))
    bpm = 60 * fr / lag
    # chọn pha khớp nhất với các đỉnh
    best, pha = -1, 0
    for p in range(lag):
        s = flux[p::lag].sum()
        if s > best:
            best, pha = s, p
    beats = [(pha + k * lag) / fr for k in range(int((n - pha) / lag) + 1)]
    return beats, bpm


def lenh_khop_nhac(a):
    if np is None:
        sys.exit("Cần numpy: python -m pip install numpy")
    sb = doc(a.sb)
    x, sr = doc_am(a.nhac, 22050)
    beats, bpm = tim_nhip(x, sr)
    if not beats:
        sys.exit("Nhạc quá ngắn hoặc không đọc được nhịp.")
    luoi = beats[::a.moi]
    canh = sb["canh"]
    co_giong = bool(sb.get("giong"))
    lech_max = 0.25 if co_giong else 10.0
    for i in range(1, len(canh)):
        b = canh[i]["bd"]
        gan = min(luoi, key=lambda q: abs(q - b))
        if abs(gan - b) <= lech_max and gan > canh[i - 1]["bd"] + 0.5:
            canh[i]["bd"] = round(gan, 3)
    for i, c in enumerate(canh):
        if i + 1 < len(canh):
            c["kt"] = canh[i + 1]["bd"]
        c["dai"] = round(c["kt"] - c["bd"], 3)
    sb["nhac"] = os.path.relpath(os.path.abspath(a.nhac), os.path.dirname(os.path.abspath(a.sb))).replace("\\", "/")
    sb["nhip"] = [round(b, 3) for b in beats if b <= sb["tong"] + 1]
    sb["bpm"] = round(bpm, 1)
    if not co_giong:
        canh[-1]["kt"] = round(min(luoi, key=lambda q: abs(q - canh[-1]["kt"])), 3) if luoi else canh[-1]["kt"]
        canh[-1]["dai"] = round(canh[-1]["kt"] - canh[-1]["bd"], 3)
        sb["tong"] = canh[-1]["kt"]
    ghi(a.sb, sb)
    in_bang(sb)
    print("\nNhạc ~%.0f BPM; điểm chuyển cảnh %s vào nhịp (mỗi %d nhịp)." % (bpm, "được kéo nhẹ" if co_giong else "đặt đúng", a.moi))


# ----------------------------------------------------------------------------- chung

def doc(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ghi(p, d):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def in_bang(sb):
    print("%-4s %-15s %-6s %-34s %s" % ("#", "thời gian", "dài", "chữ trên màn hình", "lời đọc"))
    for c in sb["canh"]:
        print("%-4d %6.2f-%-8.2f %-6.2f %-34s %s" % (c["so"], c["bd"], c["kt"], c["dai"], (c["chu"] or "")[:34], (c["loi"] or "")[:60]))
        if c["loi"] and c["dai"] > 0 and am_tiet(c["loi"]) / c["dai"] > 4.5:
            print("     ! lời quá dày cho %.1f giây (%.1f âm tiết/giây), nên tách cảnh hoặc rút lời" % (c["dai"], am_tiet(c["loi"]) / c["dai"]))
        if c["dai"] > 7 and not c.get("file_lop_truoc"):
            print("     ! cảnh dài %.1f giây: nên có 2 hình hoặc chuyển động camera rõ để không đứng hình" % c["dai"])


def main():
    ap = argparse.ArgumentParser(description="Kịch bản -> storyboard có thời lượng")
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("tach")
    a.add_argument("kich_ban")
    a.add_argument("--ra", required=True)
    a.add_argument("--ti-le", default="9:16", choices=["9:16", "16:9", "1:1", "4:5"])
    a.add_argument("--toc-do", type=float, default=3.2, help="âm tiết/giây khi đọc (giọng Việt vừa phải ~3.2, nhanh ~4)")
    a.add_argument("--dem", type=float, default=0.5, help="giây nghỉ thêm mỗi cảnh")
    a.add_argument("--toi-thieu", type=float, default=1.8)
    a.add_argument("--toi-da", type=float, default=7.0, help="cảnh đọc lâu hơn thế này thì tách theo câu")
    a = sub.add_parser("khop-giong")
    a.add_argument("sb")
    a.add_argument("--giong", required=True)
    a.add_argument("--chu", help="file chữ chép có mốc từng từ (tuỳ chọn)")
    a = sub.add_parser("khop-nhac")
    a.add_argument("sb")
    a.add_argument("--nhac", required=True)
    a.add_argument("--moi", type=int, default=2, help="chuyển cảnh mỗi N nhịp")
    a = sub.add_parser("xem")
    a.add_argument("sb")
    g = ap.parse_args()
    if g.lenh == "tach":
        lenh_tach(g)
    elif g.lenh == "khop-giong":
        lenh_khop_giong(g)
    elif g.lenh == "khop-nhac":
        lenh_khop_nhac(g)
    else:
        in_bang(doc(g.sb))


if __name__ == "__main__":
    main()
