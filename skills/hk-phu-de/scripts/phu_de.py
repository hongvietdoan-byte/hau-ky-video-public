#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Làm phụ đề: chép lời (faster-whisper) -> mốc từng chữ -> SRT + ASS nhiều kiểu -> burn vào video.

  # 1) Chép lời và tạo phụ đề
  python phu_de.py chep video.mp4 --lang vi --model small --mau nay-vang
  # 2) Đã có file chữ (sửa tay xong) -> dựng lại phụ đề, không chép lại
  python phu_de.py dung video_chu.json --video video.mp4 --mau hop-mau --tu-khoa "100 triệu,miễn phí" --emoji
  # 3) Burn vào video (tự thêm emoji nếu file _cau.json có, chữ sau người nếu có --sau-nguoi)
  python phu_de.py burn video.mp4 video.ass
  # Xem danh sách kiểu có tên
  python phu_de.py kieu

Kiểu chữ (--kieu-chu): thuong | karaoke | nay | tung-chu | hop-nen | go-chu | nhan-tu-khoa | doi-mau
Kiểu có tên (--mau): xem references/kieu_mau.json hoặc lệnh `kieu`.
File chữ <ten>_chu.json: [{"w": "xin", "s": 0.52, "e": 0.80}, ...] — sửa chính tả ở đây rồi chạy lệnh `dung`.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

THU_MUC = os.path.dirname(os.path.abspath(__file__))
THAM_KHAO = os.path.normpath(os.path.join(THU_MUC, "..", "references"))
KHO_EMOJI = os.path.normpath(os.path.join(THU_MUC, "..", "assets", "emoji"))
NGUON_EMOJI = "https://raw.githubusercontent.com/jdecked/twemoji/main/assets/72x72/{}.png"  # Twemoji, CC-BY 4.0

KIEU_MAC_DINH = {"font": "Be Vietnam Pro Bold", "co": 78, "mau": "#FFFFFF", "mau_nhan": "#FFD400", "vien": "#000000",
                 "do_vien": 4, "bong": 0, "le_duoi": 520, "le_tren": 300, "in_hoa": False, "kieu_chu": "thuong",
                 "vi_tri": "duoi", "vao": "", "mo_vien": 0, "mau_tu_khoa": None, "nen": None, "do_trong_nen": 60,
                 "mau_chu_nen": None, "mau_doi": None, "so_dong": 1}
KIEU_CHU = ["thuong", "karaoke", "nay", "tung-chu", "hop-nen", "go-chu", "nhan-tu-khoa", "doi-mau"]

# Từ nên đứng đầu dòng mới (ngắt TRƯỚC nó thì tự nhiên)
DAU_CAU = {"và", "nhưng", "thì", "mà", "vì", "nên", "nếu", "khi", "để", "còn", "hay", "hoặc", "rồi",
           "tuy", "dù", "song", "lúc", "sau", "trước", "giờ", "thế", "vậy"}
# Từ gắn với chữ sau (KHÔNG nên ngắt ngay sau nó)
GAN_SAU = {"của", "và", "các", "những", "một", "cho", "với", "để", "là", "thì", "mà", "rất", "đã", "đang", "sẽ",
           "không", "chưa", "được", "bị", "cái", "con", "người", "mấy", "vài", "mỗi", "từng", "nhiều", "ít", "hơi",
           "khá", "quá", "cực", "siêu", "vào", "ra", "lên", "xuống", "tại", "ở", "trong", "ngoài", "trên", "dưới",
           "về", "theo", "như", "bằng", "từ", "đến", "tới", "phải", "cần", "muốn", "có", "này", "anh", "chị", "em",
           "ông", "bà", "bạn", "mình"}
# Từ gắn với chữ trước (KHÔNG nên đưa xuống đầu dòng)
GAN_TRUOC = {"này", "đó", "ấy", "kia", "nhé", "nha", "nhá", "luôn", "lắm", "thôi", "đi", "à", "ạ", "ơi", "hả", "hen",
             "nhỉ", "chứ", "đâu", "được", "rồi", "nữa", "xong", "hết"}

EMOJI_MAC_DINH = {
    "cháy": "1f525", "lửa": "1f525", "hot": "1f525", "đỉnh": "1f525", "tiền": "1f4b0", "triệu": "1f4b0",
    "giàu": "1f4b0", "cười": "1f602", "haha": "1f602", "hài": "1f602", "buồn": "1f622", "khóc": "1f62d",
    "yêu": "2764", "thả tim": "2764", "sát thương": "1f4a5", "thắng": "1f3c6", "vô địch": "1f3c6", "chiến thắng": "1f3c6", "cúp": "1f3c6",
    "top 1": "1f947", "số 1": "1f947", "bất ngờ": "1f631", "sốc": "1f631", "sợ": "1f628", "tức": "1f621",
    "giận": "1f621", "nhanh": "26a1", "mạnh": "1f4aa", "hạ gục": "1f480", "kill": "1f480", "chết": "1f480",
    "nổ": "1f4a5", "bom": "1f4a3", "game": "1f3ae", "điện thoại": "1f4f1", "ngon": "1f60b", "quà": "1f381",
    "miễn phí": "1f381", "giảm giá": "1f3f7", "sale": "1f3f7", "mới": "2728", "bí mật": "1f92b",
    "mẹo": "1f4a1", "ý tưởng": "1f4a1", "sai": "274c", "đúng": "2705", "cảnh báo": "26a0", "mục tiêu": "1f3af",
    "thời gian": "23f0", "nhìn": "1f440", "xem": "1f440", "kinh khủng": "1f92f", "khó tin": "1f92f",
}

DAU_CHAM = ".,!?;:…\"'“”()[]"


# ---------------------------------------------------------------- tiện ích
def mau_ass(hexm, alpha=0):
    hexm = hexm.lstrip("#")
    return f"&H{alpha:02X}{hexm[4:6]}{hexm[2:4]}{hexm[0:2]}".upper()


def c_ass(hexm):
    hexm = hexm.lstrip("#")
    return f"&H{hexm[4:6]}{hexm[2:4]}{hexm[0:2]}&".upper()


def tg(t, kieu="srt"):
    t = max(0.0, t)
    if kieu == "srt":
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    cs = int(round(t * 100))
    return f"{cs // 360000:d}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def sach(w):
    return w.strip(DAU_CHAM).lower()


def chep(f, lang, model):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Chưa có faster-whisper. Cài (sau khi người dùng đồng ý): python -m pip install faster-whisper")
    m = WhisperModel(model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(f, language=lang, word_timestamps=True)
    tu = []
    for s in segs:
        for w in s.words or []:
            if w.word.strip():
                tu.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
    return tu


def doc_tu_ghep(them):
    cum = set()
    p = os.path.join(THAM_KHAO, "tu_ghep.txt")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            for d in fh:
                d = d.strip()
                if d and not d.startswith("#") and " " in d:
                    cum.add(tuple(d.lower().split()))
    for d in (them or "").split(","):
        d = d.strip()
        if " " in d:
            cum.add(tuple(d.lower().split()))
    return cum


def danh_dau_khong_ngat(tu, cum):
    """khong[i] = True nếu KHÔNG nên ngắt giữa chữ i và i+1 (nằm trong một từ ghép/cụm có trong danh sách)."""
    n = len(tu)
    khong = [False] * n
    ss = [sach(x["w"]) for x in tu]
    do_dai = sorted({len(c) for c in cum}, reverse=True)
    for i in range(n):
        for L in do_dai:
            if i + L <= n and tuple(ss[i:i + L]) in cum:
                for k in range(i, i + L - 1):
                    khong[k] = True
                break
    return khong


def chia_dong(tu, toi_da, toi_da_giay=3.5, nghi=0.6, cum=None):
    """Chia chữ thành dòng bằng quy hoạch động: không vượt số ký tự/thời lượng, không ngắt giữa từ ghép,
    tên riêng, sau giới từ; ưu tiên ngắt ở dấu câu, chỗ ngừng nói, trước liên từ; tránh dòng một chữ."""
    n = len(tu)
    if n == 0:
        return []
    khong = danh_dau_khong_ngat(tu, cum or set())
    ss = [sach(x["w"]) for x in tu]
    dai = [len(x["w"]) for x in tu]

    def phat_ngat(j):  # ngắt giữa chữ j-1 và chữ j
        if j >= n:
            return 0.0
        a, b = tu[j - 1]["w"], tu[j]["w"]
        p = 0.0
        if khong[j - 1]:
            p += 9
        if a[:1].isupper() and b[:1].isupper() and a[-1:] not in DAU_CHAM:
            p += 6
        if ss[j - 1] in GAN_SAU and a[-1:] not in DAU_CHAM:
            p += 3
        if re.search(r"\d", a) and a[-1:] not in DAU_CHAM:  # số đi với đơn vị: 100 | triệu
            p += 6
        if ss[j] in GAN_TRUOC:
            p += 3
        if a[-1:] in ",;:":
            p -= 3
        if ss[j] in DAU_CAU:
            p -= 1.5
        khoang = tu[j]["s"] - tu[j - 1]["e"]
        if khoang > 0.25:
            p -= 2 + min(2.0, khoang * 2)
        return p

    INF = float("inf")
    tot = [INF] * (n + 1)
    truoc = [0] * (n + 1)
    tot[0] = 0.0
    for j in range(1, n + 1):
        ky = -1
        for i in range(j - 1, -1, -1):
            ky += dai[i] + 1
            so = j - i
            if so > 1:
                if ky > toi_da or tu[j - 1]["e"] - tu[i]["s"] > toi_da_giay:
                    break
                # chỗ nghỉ dài hoặc hết câu nằm bên trong dòng -> không hợp lệ
                if tu[i + 1]["s"] - tu[i]["e"] > nghi or tu[i]["w"][-1:] in ".?!…":
                    break
            if tot[i] == INF:
                continue
            thieu = max(0, toi_da - ky) / toi_da
            c = tot[i] + thieu * thieu * 2 + phat_ngat(j)
            if so == 1 and n > 1:
                c += 4
            if c < tot[j]:
                tot[j], truoc[j] = c, i
    cau, j = [], n
    while j > 0:
        i = truoc[j]
        cau.append(tu[i:j])
        j = i
    return cau[::-1]


def cho_xuong_dong(c, cum):
    """Vị trí chèn xuống dòng cân hai nửa cho câu hai dòng."""
    if len(c) < 4:
        return None
    khong = danh_dau_khong_ngat(c, cum)
    tong = len(" ".join(x["w"] for x in c))
    tot, vt, trai = None, None, 0
    for j in range(1, len(c)):
        trai += len(c[j - 1]["w"]) + (1 if j > 1 else 0)
        lech = abs(trai - (tong - trai - 1)) / tong
        p = lech * 4 + (9 if khong[j - 1] else 0) + (3 if sach(c[j - 1]["w"]) in GAN_SAU else 0) \
            + (3 if sach(c[j]["w"]) in GAN_TRUOC else 0) - (2 if c[j - 1]["w"][-1:] in ",;:" else 0)
        if tot is None or p < tot:
            tot, vt = p, j
    return vt


def la_tu_khoa(c, tu_khoa):
    """Đánh dấu chữ thuộc từ khoá (cụm nhiều chữ được) hoặc là con số."""
    ss = [sach(x["w"]) for x in c]
    dau = [bool(re.search(r"\d", x["w"])) for x in c]
    for kw in tu_khoa:
        k = kw.lower().split()
        for i in range(len(c) - len(k) + 1):
            if ss[i:i + len(k)] == k:
                for m in range(i, i + len(k)):
                    dau[m] = True
    return dau


# ---------------------------------------------------------------- ASS
def ghi_srt(cau, ra, in_hoa):
    with open(ra, "w", encoding="utf-8") as fh:
        for i, c in enumerate(cau, 1):
            txt = " ".join(x["w"] for x in c)
            fh.write(f"{i}\n{tg(c[0]['s'])} --> {tg(c[-1]['e'])}\n{txt.upper() if in_hoa else txt}\n\n")


def tieu_de_ass(k, w, h):
    canh = {"duoi": 2, "giua": 5, "tren": 8}[k["vi_tri"]]
    lev = {"duoi": k["le_duoi"], "giua": 0, "tren": k["le_tren"]}[k["vi_tri"]]
    kieu_vien, mau_vien, mau_nen = 1, mau_ass(k["vien"]), "&H80000000"
    if k.get("nen"):
        kieu_vien = 3  # hộp nền đặc phía sau chữ
        a = int(round(255 * (100 - k["do_trong_nen"]) / 100))
        mau_vien = mau_nen = mau_ass(k["nen"], a)
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Chinh,{k['font']},{k['co']},{mau_ass(k['mau'])},{mau_ass(k['mau_nhan'])},{mau_vien},{mau_nen},-1,0,0,0,100,100,0,0,{kieu_vien},{k['do_vien']},{k['bong']},{canh},70,70,{lev},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ghi_ass(cau, ra, k, w, h, cum=None, tu_khoa=()):
    hoa = (lambda s: s.upper()) if k["in_hoa"] else (lambda s: s)
    nhan = c_ass(k["mau_nhan"])
    mtk = c_ass(k.get("mau_tu_khoa") or k["mau_nhan"])
    kc = k["kieu_chu"]
    mo = f"\\blur{k['mo_vien']}" if k.get("mo_vien") else ""
    vao = {"nay": "\\fscx82\\fscy82\\t(0,110,\\fscx100\\fscy100)", "mo": "\\fad(120,80)"}.get(k.get("vao") or "", "")
    dong = []

    def ev(s, e, txt):
        if e - s < 0.04:
            e = s + 0.04
        dong.append(f"Dialogue: 0,{tg(s, 'ass')},{tg(e, 'ass')},Chinh,,0,0,0,,{txt}")

    def the(x):
        return "{" + x + "}" if x else ""

    for ci, c in enumerate(cau):
        s0, e0 = c[0]["s"], c[-1]["e"]
        # cho dòng đứng thêm chút nếu còn trống trước câu sau
        e0 = max(e0, min(cau[ci + 1][0]["s"], e0 + 0.35)) if ci + 1 < len(cau) else e0 + 0.35
        xd = cho_xuong_dong(c, cum or set()) if k.get("so_dong", 1) >= 2 else None
        tk = la_tu_khoa(c, tu_khoa) if (tu_khoa or kc == "nhan-tu-khoa") else [False] * len(c)

        def ghep(manh):
            ra_ = ""
            for m, t in enumerate(manh):
                if m:
                    ra_ += "\\N" if (xd is not None and m == xd) else " "
                ra_ += t
            return ra_

        def chu_thuong(m):
            t = hoa(c[m]["w"])
            return f"{{\\c{mtk}\\fscx112\\fscy112}}{t}{{\\r{mo}}}" if tk[m] else t

        def ve_lai():  # \r xoá về kiểu gốc, giữ lại độ mờ viền
            return f"{{\\r{mo}}}" if mo else "{\\r}"

        if kc in ("thuong", "nhan-tu-khoa"):
            ev(s0, e0, the(mo + vao) + ghep([chu_thuong(m) for m in range(len(c))]))
        elif kc == "karaoke":
            parts, t = [], s0
            for x in c:
                cho = int(round((x["s"] - t) * 100))
                parts.append((f"{{\\k{cho}}}" if cho > 0 else "")
                             + f"{{\\kf{max(1, int(round((x['e'] - x['s']) * 100)))}}}{hoa(x['w'])}")
                t = x["e"]
            ev(s0, e0, the(mo + vao) + ghep(parts))
        elif kc == "tung-chu":
            for m, x in enumerate(c):
                ket = max(c[m + 1]["s"] if m + 1 < len(c) else e0, x["s"] + 0.12)
                mau = f"\\c{mtk}" if tk[m] else ""
                ev(x["s"], ket, f"{{{mo}{mau}\\fscx135\\fscy135\\t(0,90,\\fscx100\\fscy100)}}{hoa(x['w'])}")
        else:  # nay, hop-nen, go-chu, doi-mau: một sự kiện cho mỗi chữ đang nói
            for j, x in enumerate(c):
                bd = s0 if j == 0 else x["s"]
                ket = c[j + 1]["s"] if j + 1 < len(c) else e0
                manh = []
                for m in range(len(c)):
                    t = hoa(c[m]["w"])
                    if kc == "go-chu":
                        manh.append(chu_thuong(m) if m <= j else f"{{\\alpha&HFF&}}{t}{ve_lai()}")
                    elif m != j:
                        manh.append(chu_thuong(m))
                    elif kc == "nay":
                        manh.append(f"{{\\c{nhan}\\fscx118\\fscy118\\t(0,90,\\fscx100\\fscy100)}}{t}{ve_lai()}")
                    elif kc == "doi-mau":
                        ds = k.get("mau_doi") or [k["mau_nhan"]]
                        manh.append(f"{{\\c{c_ass(ds[(ci + j) % len(ds)])}\\fscx118\\fscy118"
                                    f"\\t(0,90,\\fscx100\\fscy100)}}{t}{ve_lai()}")
                    else:  # hop-nen: viền rất dày màu nhấn thành ô nền sau chữ
                        mcn = c_ass(k.get("mau_chu_nen") or k["mau"])
                        manh.append(f"{{\\3c{nhan}\\bord{max(10, k['do_vien'] * 3)}\\blur0\\c{mcn}}}{t}{ve_lai()}")
                md = the(mo + vao) if j == 0 else the(mo)
                ev(bd, ket, md + ghep(manh))
    with open(ra, "w", encoding="utf-8-sig") as fh:
        fh.write(tieu_de_ass(k, w, h) + "\n".join(dong) + "\n")


# ---------------------------------------------------------------- emoji
def goi_y_emoji(cau, bang, toi_thieu_cach=2.5, moi=3):
    """Gợi ý tối đa 1 emoji mỗi `moi` dòng, cách nhau ít nhất `toi_thieu_cach` giây."""
    ra, cuoi = [], -99.0
    for i, c in enumerate(cau):
        txt = " " + " ".join(sach(x["w"]) for x in c) + " "
        em = None
        for kw in sorted(bang, key=len, reverse=True):
            if re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", txt):
                em = bang[kw]
                break
        if em and c[0]["s"] - cuoi >= toi_thieu_cach and (not ra or i - ra[-1] >= moi):
            ra.append(i)
            cuoi = c[0]["s"]
        else:
            em = None
        yield em


def lay_emoji(ma, cho_tai, thu_muc_rieng=None):
    for d in [thu_muc_rieng, KHO_EMOJI]:
        if d and os.path.exists(os.path.join(d, ma + ".png")):
            return os.path.join(d, ma + ".png")
    if not cho_tai:
        return None
    os.makedirs(KHO_EMOJI, exist_ok=True)
    dich = os.path.join(KHO_EMOJI, ma + ".png")
    try:
        urllib.request.urlretrieve(NGUON_EMOJI.format(ma), dich)
        return dich
    except Exception as e:  # noqa
        if os.path.exists(dich):
            os.remove(dich)
        print(f"Không tải được emoji {ma}: {e}")
        return None


def chuoi_emoji(ma):
    try:
        return "".join(chr(int(p, 16)) for p in ma.split("-"))
    except ValueError:
        return ma


def ma_emoji(s):
    s = s.strip().lower().replace("u+", "")
    if re.fullmatch(r"[0-9a-f]{2,6}(-[0-9a-f]{2,6})*", s):
        return s
    return "-".join(f"{ord(ch):x}" for ch in s if ord(ch) != 0xFE0F)


# ---------------------------------------------------------------- burn
def kich_thuoc(f):
    if not f or not shutil.which("ffprobe") or not os.path.exists(f):
        return None
    try:
        o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                     "stream=width,height", "-of", "csv=p=0", f], text=True).strip()
        w, h = o.split(",")[:2]
        return int(w), int(h)
    except Exception:
        return None


def co_tieng(f):
    try:
        o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                                     "stream=index", "-of", "csv=p=0", f], text=True).strip()
        return bool(o)
    except Exception:
        return False


def thoat_loc(p):
    return os.path.abspath(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def burn(video, ass, ra, thu_muc_font=None, sau_nguoi=None, emoji=True, tai_emoji=False, thu_muc_emoji=None):
    if not shutil.which("ffmpeg"):
        sys.exit("Không thấy ffmpeg (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg).")
    W, H = kich_thuoc(video) or (1080, 1920)
    loc = f"subtitles='{thoat_loc(ass)}'"
    if not thu_muc_font:  # mặc định dùng bộ font Việt hoá đi kèm (skill hk-motion) nếu có
        kem = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-motion", "assets", "fonts")
        if os.path.isdir(kem):
            thu_muc_font = kem
    if thu_muc_font:
        loc += f":fontsdir='{thoat_loc(thu_muc_font)}'"
    vao = ["-i", video]
    so_vao = 1
    if sau_nguoi:
        # chữ nằm sau người: đóng chữ, rồi đặt lại phần người (theo mặt nạ) lên trên
        vao += ["-i", sau_nguoi]
        so_vao += 1
        fc = [f"[0:v]split[g1][g2];[g1]{loc}[chu];[1:v]format=gray,scale={W}:{H},boxblur=2:1[m];"
              "[g2][m]alphamerge[ng];[chu][ng]overlay=0:0:format=auto[nen]"]
    else:
        fc = [f"[0:v]{loc}[nen]"]
    nhan, dem = "nen", 0
    p_cau = os.path.splitext(ass)[0] + "_cau.json"
    if emoji and os.path.exists(p_cau):
        with open(p_cau, encoding="utf-8") as fh:
            meta = json.load(fh)
        ti = H / meta["kt"][1]
        co, sd = meta["co"] * ti, meta.get("so_dong", 1)
        S = int(co * 1.35)
        y = {"duoi": H - meta["le_duoi"] * ti - co * 1.35 * sd - S - 12,
             "giua": H / 2 - co * 0.75 * sd - S - 12,
             "tren": meta["le_tren"] * ti + co * 1.35 * sd + 12}[meta["vi_tri"]]
        thieu = set()
        for it in meta["dong"]:
            if not it.get("emoji") or dem >= 40:
                continue
            png = lay_emoji(ma_emoji(it["emoji"]), tai_emoji, thu_muc_emoji)
            if not png:
                thieu.add(it["emoji"])
                continue
            dem += 1
            s, e = float(it["s"]), float(it["e"])
            vao += ["-loop", "1", "-t", f"{e - s:.3f}", "-i", png]
            fc.append(f"[{so_vao}:v]scale={S}:{S}:flags=lanczos,format=rgba,fade=in:st=0:d=0.15:alpha=1,"
                      f"setpts=PTS-STARTPTS+{s:.3f}/TB[e{dem}];[{nhan}][e{dem}]overlay=x={(W - S) // 2}:y={int(y)}:"
                      f"enable='between(t,{s:.3f},{e:.3f})':eof_action=pass[n{dem}]")
            so_vao += 1
            nhan = f"n{dem}"
        if thieu:
            print("Thiếu ảnh emoji (chạy lại với --tai-emoji nếu người dùng đồng ý tải Twemoji, "
                  "hoặc --thu-muc-emoji chứa <mã>.png):", " ".join(sorted(thieu)))
    fcs = ";".join(fc) + f";[{nhan}]format=yuv420p[v]"
    cmd = ["ffmpeg", "-v", "error", "-y"] + vao + ["-filter_complex", fcs, "-map", "[v]"]
    if co_tieng(video):
        cmd += ["-map", "0:a:0", "-c:a", "copy"]
    cmd += ["-c:v", "libx264", "-crf", "17", "-preset", "slow", "-movflags", "+faststart", ra]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit("Lỗi ffmpeg khi burn:\n" + r.stderr[-2000:])
    print("Đã burn:", ra, f"({dem} emoji)" if dem else "")


# ---------------------------------------------------------------- chính
def doc_mau():
    with open(os.path.join(THAM_KHAO, "kieu_mau.json"), encoding="utf-8") as fh:
        return {k: v for k, v in json.load(fh).items() if not k.startswith("_")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lenh", choices=["chep", "dung", "burn", "kieu"])
    ap.add_argument("vao", nargs="?")
    ap.add_argument("ass", nargs="?")
    ap.add_argument("--lang", default="vi")
    ap.add_argument("--model", default="small")
    ap.add_argument("--mau", help="kiểu có tên trong references/kieu_mau.json, vd nay-vang")
    ap.add_argument("--kieu-chu", choices=KIEU_CHU)
    ap.add_argument("--kieu", help="file json font/màu/viền riêng (nhận cả brand.json, mục phu_de)")
    ap.add_argument("--doc", action="store_true", help="ép khung dọc (mặc định tự nhận theo video)")
    ap.add_argument("--vi-tri", choices=["duoi", "giua", "tren"])
    ap.add_argument("--hai-dong", action="store_true", help="mỗi lần hiện tối đa hai dòng")
    ap.add_argument("--tu-khoa", help="từ/cụm cần tô màu, phẩy ngăn cách; con số tự được tô ở kiểu nhan-tu-khoa")
    ap.add_argument("--tu-ghep", help="từ ghép/tên riêng không được tách dòng, phẩy ngăn cách")
    ap.add_argument("--emoji", action="store_true", help="tự gợi ý emoji theo từ khoá (ghi vào _cau.json)")
    ap.add_argument("--thu-muc-font", help="thư mục font riêng khi burn")
    ap.add_argument("--toi-da-ky-tu", type=int)
    ap.add_argument("--video", help="video gốc (để lấy kích thước) khi dùng lệnh dung")
    ap.add_argument("--ra", help="burn: file ra (mặc định <video>_phude.mp4)")
    ap.add_argument("--sau-nguoi", help="burn: video mặt nạ người (từ tach_nen.py) để chữ nằm sau người")
    ap.add_argument("--khong-emoji", action="store_true")
    ap.add_argument("--tai-emoji", action="store_true", help="cho phép tải ảnh Twemoji còn thiếu (cần mạng)")
    ap.add_argument("--thu-muc-emoji", help="thư mục ảnh emoji riêng, tên <mã hex>.png")
    a = ap.parse_args()

    if a.lenh == "kieu":
        for ten, v in doc_mau().items():
            print(f"{ten:14s} {v['kieu_chu']:13s} {v['mo_ta']}")
        return
    if not a.vao:
        sys.exit("Thiếu file vào.")
    if a.lenh == "burn":
        if not a.ass:
            sys.exit("burn cần: video.mp4 file.ass")
        burn(a.vao, a.ass, a.ra or os.path.splitext(a.vao)[0] + "_phude.mp4", a.thu_muc_font, a.sau_nguoi,
             not a.khong_emoji, a.tai_emoji, a.thu_muc_emoji)
        return

    goc = os.path.splitext(a.vao)[0]
    if a.lenh == "chep":
        tu = chep(a.vao, a.lang, a.model)
        goc_chu = goc + "_chu.json"
        with open(goc_chu, "w", encoding="utf-8") as fh:
            json.dump(tu, fh, ensure_ascii=False, indent=0)
        print("Đã lưu chữ:", goc_chu, f"({len(tu)} chữ) — sửa chính tả ở đây rồi chạy: phu_de.py dung", goc_chu)
        video = a.vao
    else:
        with open(a.vao, encoding="utf-8") as fh:
            tu = json.load(fh)
        goc = goc[:-4] if goc.endswith("_chu") else goc
        video = a.video
    tu = [x for x in tu if str(x.get("w", "")).strip()]
    kt = kich_thuoc(video)
    doc = a.doc or (kt is not None and kt[1] > kt[0])
    if kt is None:
        kt = (1080, 1920) if doc else (1920, 1080)

    k = dict(KIEU_MAC_DINH)
    if a.mau:
        mau = doc_mau()
        if a.mau not in mau:
            sys.exit("Không có kiểu " + a.mau + ". Có: " + ", ".join(mau))
        k.update({x: y for x, y in mau[a.mau].items() if x != "mo_ta"})
    if a.kieu:
        with open(a.kieu, encoding="utf-8") as fh:
            d = json.load(fh)
        d = d.get("phu_de", d)
        k.update({x: y for x, y in d.items() if not x.startswith("_")})
    if a.kieu_chu:
        k["kieu_chu"] = a.kieu_chu
    if a.vi_tri:
        k["vi_tri"] = a.vi_tri
    if a.hai_dong:
        k["so_dong"] = 2
    # cỡ chữ, viền, lề trong kiểu tính cho khung dọc 1080x1920; quy đổi theo khung thật
    if doc:
        ti = kt[1] / 1920
        k["le_duoi"] = int(round(k["le_duoi"] * ti))
        k["le_tren"] = int(round(k["le_tren"] * ti))
    else:
        ti = kt[1] / 1080 * 0.72
        k["le_duoi"] = int(round(k.get("le_duoi_ngang", 70) * kt[1] / 1080))
        k["le_tren"] = int(round(k.get("le_tren_ngang", 60) * kt[1] / 1080))
    k["co"] = max(16, int(round(k["co"] * ti)))
    k["do_vien"] = round(k["do_vien"] * ti, 1)
    k["bong"] = round(k["bong"] * ti, 1)
    toi_da = a.toi_da_ky_tu or (k.get("toi_da_doc", 22) if doc else k.get("toi_da_ngang", 42))
    if k.get("so_dong", 1) >= 2:
        toi_da = int(toi_da * 1.9)
    if k["kieu_chu"] == "tung-chu":
        toi_da = max(toi_da, 30)
    cum = doc_tu_ghep(a.tu_ghep)
    tu_khoa = [x.strip() for x in (a.tu_khoa or "").split(",") if x.strip()]
    cau = chia_dong(tu, toi_da, cum=cum)
    ghi_srt(cau, goc + ".srt", k["in_hoa"])
    ghi_ass(cau, goc + ".ass", k, kt[0], kt[1], cum, tu_khoa)
    goi_y = list(goi_y_emoji(cau, EMOJI_MAC_DINH)) if a.emoji else [None] * len(cau)
    meta = {"_huong_dan": "Sửa 'emoji' từng dòng (ký tự emoji hoặc mã hex Twemoji như 1f525; null = không có). "
                          "Ít thôi: khoảng 1 emoji mỗi 3-5 dòng. Chạy burn sẽ tự chèn.",
            "kt": list(kt), "co": k["co"], "vi_tri": k["vi_tri"], "le_duoi": k["le_duoi"], "le_tren": k["le_tren"],
            "so_dong": 2 if k.get("so_dong", 1) >= 2 else 1,
            "dong": [{"i": i, "s": round(c[0]["s"], 3), "e": round(c[-1]["e"] + 0.35, 3),
                      "chu": " ".join(x["w"] for x in c), "emoji": chuoi_emoji(g) if g else None}
                     for i, (c, g) in enumerate(zip(cau, goi_y))]}
    with open(goc + "_cau.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    so_em = sum(1 for g in goi_y if g)
    print(f"Đã ghi {goc}.srt, {goc}.ass, {goc}_cau.json ({len(cau)} dòng, kiểu {a.mau or k['kieu_chu']}, "
          f"khung {kt[0]}x{kt[1]}{', ' + str(so_em) + ' emoji gợi ý' if a.emoji else ''})")


if __name__ == "__main__":
    main()
