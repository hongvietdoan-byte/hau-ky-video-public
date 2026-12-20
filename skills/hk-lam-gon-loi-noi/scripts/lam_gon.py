#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Làm gọn video nói chuyện: cắt tiếng đệm (ờ, à, ừm...), lặp chữ, khoảng lặng dài, câu nói hỏng;
zoom nhấn để che vết cắt và nhấn ý.

  # 0) Chép lời giữ cả tiếng đệm (cần faster-whisper) -> video_chu.json
  python lam_gon.py chep video.mp4
  # 1) Tìm câu nói lại / nói hỏng -> video_take.json (Claude xem, sửa "giu")
  python lam_gon.py chon-take video_chu.json
  # 2) Cắt: tiếng đệm + lặp + lặng dài (+ câu hỏng nếu có --take) -> video_gon.mp4 + video_gon_chu.json
  python lam_gon.py cat video.mp4 --chu video_chu.json --take video_take.json --zoom-noi
  #    Không có lời: chỉ rút khoảng lặng theo âm lượng
  python lam_gon.py cat video.mp4 --nghi-toi-da 0.5
  # 3) Zoom nhấn vào câu có từ khoá
  python lam_gon.py zoom video_gon.mp4 --chu video_gon_chu.json --tu-khoa "quan trọng,miễn phí" --kieu muot
"""
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

DAU_CHAM = ".,!?;:…\"'“”()[]-"
# Tiếng đệm luôn bỏ
DEM = {"ờ", "ơ", "ừm", "hừm", "ưm", "ừa", "ầm", "ờm", "ơm", "ừ m", "um", "umm", "uhm", "uh", "uhh", "ah", "ahh",
       "eh", "er", "erm", "hmm", "mm"}
# Chỉ bỏ khi đứng riêng (có ngừng trước và sau): "à", "ừ" còn là trợ từ thật ("vậy à?")
DEM_KHI_RIENG = {"à", "ừ", "ạ", "á", "thì", "kiểu", "kiểu như", "là", "cái"}
DEM_KHI_RIENG_MAC_DINH = {"à", "ừ"}
GOI_Y_CHEP = "Ờ, à, ừm, thì, kiểu như là, ừ, ờm. Mình nói tự nhiên, có ngập ngừng."


def can_co(lenh):
    if shutil.which(lenh) is None:
        sys.exit(f"Không thấy {lenh}. Cài ffmpeg (sau khi người dùng đồng ý): Windows winget install -e --id "
                 "Gyan.FFmpeg | macOS brew install ffmpeg | Ubuntu sudo apt install ffmpeg")


def chay(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit("Lỗi ffmpeg:\n" + " ".join(cmd)[:600] + "\n" + r.stderr[-2500:])
    return r


def thong_tin(f):
    d = json.loads(chay(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = any(s["codec_type"] == "audio" for s in d["streams"])
    fps = 30.0
    if v:
        n, m = (v.get("avg_frame_rate") or "30/1").split("/")
        fps = float(n) / float(m) if float(m) else 30.0
    return {"dai": float(d["format"].get("duration", 0)), "fps": fps if 1 < fps < 241 else 30.0,
            "w": int(v["width"]) if v else 0, "h": int(v["height"]) if v else 0, "hinh": v is not None, "tieng": a}


def co_kich_ban_loc():
    """ffmpeg 7+ dùng -/filter_complex <file>; bản cũ dùng -filter_complex_script."""
    try:
        o = subprocess.check_output(["ffmpeg", "-hide_banner", "-version"], text=True)
        m = re.search(r"version n?(\d+)", o)
        return "-/filter_complex" if m and int(m.group(1)) >= 7 else "-filter_complex_script"
    except Exception:
        return "-filter_complex_script"


def sach(w):
    return w.strip(DAU_CHAM).lower()


def doc_chu(p):
    with open(p, encoding="utf-8") as fh:
        tu = json.load(fh)
    return [x for x in tu if str(x.get("w", "")).strip()]


# ---------------------------------------------------------------- chép lời
def chep(video, model, lang):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Chưa có faster-whisper. Cài (sau khi người dùng đồng ý): python -m pip install faster-whisper")
    m = WhisperModel(model, device="auto", compute_type="int8")
    # gợi ý ban đầu có tiếng đệm để Whisper giữ lại "ờ, à, ừm" thay vì lược đi
    segs, _ = m.transcribe(video, language=lang, word_timestamps=True, initial_prompt=GOI_Y_CHEP,
                           condition_on_previous_text=False)
    tu = []
    for s in segs:
        for w in s.words or []:
            if w.word.strip():
                tu.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
    ra = os.path.splitext(video)[0] + "_chu.json"
    with open(ra, "w", encoding="utf-8") as fh:
        json.dump(tu, fh, ensure_ascii=False, indent=0)
    print(f"Đã lưu {ra} ({len(tu)} chữ). Whisper vẫn có thể bỏ sót tiếng đệm: dùng thêm --bat-dem-an khi cắt.")


# ---------------------------------------------------------------- câu và take
def chia_cau(tu, nghi=0.7):
    cau, hien = [], []
    for i, w in enumerate(tu):
        if hien and (w["s"] - hien[-1]["e"] > nghi or hien[-1]["w"][-1:] in ".?!…"):
            cau.append(hien)
            hien = []
        hien.append(w)
    if hien:
        cau.append(hien)
    return cau


def lam_chon_take(p_chu, ra, nguong):
    tu = doc_chu(p_chu)
    cau = chia_cau(tu)
    chu = [[sach(x["w"]) for x in c if sach(x["w"]) not in DEM] for c in cau]
    giu = [True] * len(cau)
    ly_do = [""] * len(cau)
    for i in range(len(cau)):
        if len(chu[i]) == 0:
            giu[i], ly_do[i] = False, "chỉ có tiếng đệm"
            continue
        for j in (i + 1, i + 2):
            if j >= len(cau) or not chu[j]:
                continue
            r = difflib.SequenceMatcher(None, chu[i], chu[j]).ratio()
            dau = difflib.SequenceMatcher(None, chu[i], chu[j][:len(chu[i])]).ratio() if len(chu[i]) >= 2 else 0
            if r >= nguong:
                giu[i], ly_do[i] = False, f"nói lại ở câu {j} (giống {r:.0%})"
                break
            if dau >= 0.8 and len(chu[i]) < len(chu[j]):
                giu[i], ly_do[i] = False, f"bắt đầu hỏng, nói lại trọn ở câu {j}"
                break
            # câu ngắn bỏ dở, phần chính được nói lại ở đầu câu sau ("cái con chuột này thì" -> "con chuột này có...")
            m = difflib.SequenceMatcher(None, chu[i], chu[j]).find_longest_match(0, len(chu[i]), 0, len(chu[j]))
            if len(chu[i]) <= 7 and len(chu[i]) < len(chu[j]) and m.size >= max(2, 0.6 * len(chu[i])) and m.b <= 2:
                giu[i], ly_do[i] = False, f"bỏ dở, nói lại ở đầu câu {j}"
                break
    ds = [{"i": i, "s": round(c[0]["s"], 3), "e": round(c[-1]["e"], 3), "chu": " ".join(x["w"] for x in c),
           "giu": g, "ly_do": l} for i, (c, g, l) in enumerate(zip(cau, giu, ly_do))]
    with open(ra, "w", encoding="utf-8") as fh:
        json.dump({"_huong_dan": "Đặt giu=false cho câu cần bỏ (nói hỏng, nói lại, lạc đề), true để giữ. "
                                 "Rồi chạy: lam_gon.py cat video --chu ... --take file này",
                   "cau": ds}, fh, ensure_ascii=False, indent=1)
    bo = [d for d in ds if not d["giu"]]
    print(f"{len(ds)} câu, đề xuất bỏ {len(bo)}: {ra}")
    for d in bo:
        print(f"  [{d['i']}] {d['s']:.1f}s  {d['chu'][:70]}  ({d['ly_do']})")


# ---------------------------------------------------------------- tìm đoạn bỏ
def nang_luong(video, dai):
    """RMS từng 10 ms của tiếng (mono 16 kHz)."""
    try:
        import numpy as np
    except ImportError:
        return None
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True)
    a = np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768
    n = len(a) // 160
    if n == 0:
        return None
    return np.sqrt((a[: n * 160].reshape(n, 160) ** 2).mean(1) + 1e-12)


def tim_bo(tu, dai, a, rms=None, take=None):
    bo = []
    n = len(tu)
    giu_nghi = a.giu_nghi
    dem_rieng = DEM_KHI_RIENG_MAC_DINH | {sach(x) for x in (a.them_dem_rieng or "").split(",") if x.strip()}
    dem = DEM | {sach(x) for x in (a.them_dem or "").split(",") if x.strip()}
    ss = [sach(x["w"]) for x in tu]
    xoa = [False] * n

    # câu hỏng từ chon-take
    if take:
        cau = take["cau"] if isinstance(take, dict) else take
        for i, c in enumerate(cau):
            if not c.get("giu", True):
                ket = cau[i + 1]["s"] - giu_nghi / 2 if i + 1 < len(cau) else dai
                bo.append((c["s"] - 0.02, ket, "câu nói hỏng/nói lại", c["chu"][:60]))
                for k in range(n):
                    if c["s"] - 0.01 <= tu[k]["s"] < ket:
                        xoa[k] = True
    # tiếng đệm
    for i in range(n):
        if xoa[i]:
            continue
        truoc = tu[i - 1]["e"] if i > 0 else 0.0
        sau = tu[i + 1]["s"] if i + 1 < n else dai
        la_dem = ss[i] in dem
        if not la_dem and ss[i] in dem_rieng:
            la_dem = (tu[i]["s"] - truoc > 0.12 or i == 0) and (sau - tu[i]["e"] > 0.12 or i == n - 1)
        if la_dem:
            xoa[i] = True
            bo.append((min(tu[i]["s"], truoc + giu_nghi / 2) if i > 0 else max(0, tu[i]["s"] - 0.05),
                       max(tu[i]["e"], sau - giu_nghi / 2) if i + 1 < n else tu[i]["e"] + 0.05,
                       "tiếng đệm", tu[i]["w"]))
    # lặp cụm 2-4 chữ liền nhau ("mình là mình là")
    if not a.giu_lap:
        i = 0
        while i < n:
            xong = False
            for L in (4, 3, 2):
                if i + 2 * L <= n and ss[i:i + L] == ss[i + L:i + 2 * L] and not any(xoa[i:i + 2 * L]) \
                        and tu[i + L]["s"] - tu[i + L - 1]["e"] < 0.8:
                    bo.append((tu[i]["s"] - 0.02, tu[i + L]["s"] - 0.02, "lặp chữ",
                               " ".join(x["w"] for x in tu[i:i + L])))
                    for k in range(i, i + L):
                        xoa[k] = True
                    i += L
                    xong = True
                    break
            if not xong:
                i += 1
    # khoảng lặng dài và tiếng đệm Whisper bỏ sót (có tiếng mà không có chữ)
    con = [i for i in range(n) if not xoa[i]]
    if con:
        if tu[con[0]]["s"] > giu_nghi:
            bo.append((0.0, tu[con[0]]["s"] - giu_nghi / 2, "lặng đầu", ""))
        if dai - tu[con[-1]]["e"] > giu_nghi * 2:
            bo.append((tu[con[-1]]["e"] + giu_nghi, dai, "lặng cuối", ""))
    nen = None
    if rms is not None and a.bat_dem_an:
        import numpy as np
        noi = [rms[int(x["s"] * 100):int(x["e"] * 100)] for x in tu if int(x["e"] * 100) > int(x["s"] * 100)]
        if noi:
            nen = float(np.median(np.concatenate(noi)))
    for p, q in zip(con[:-1], con[1:]):
        g0, g1 = tu[p]["e"], tu[q]["s"]
        khoang = g1 - g0
        if khoang > a.nghi_toi_da:
            bo.append((g0 + giu_nghi / 2, g1 - giu_nghi / 2, "lặng dài", f"{khoang:.1f}s"))
        elif nen is not None and khoang > 0.28:
            doan = rms[int(g0 * 100) + 3:int(g1 * 100) - 3]
            if len(doan) and float((doan > 0.35 * nen).mean()) > 0.6:
                bo.append((g0 + 0.04, g1 - 0.04, "tiếng đệm (không có trong lời)", f"{khoang:.2f}s"))
    return bo


def lang_theo_am_luong(video, dai, nghi, giu, nguong_db):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vn", "-af",
                        f"silencedetect=n={nguong_db}dB:d={nghi}", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    bo, s = [], None
    for d in r.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", d)
        if m:
            s = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+)", d)
        if m and s is not None:
            e = float(m.group(1))
            a_, b_ = (s + giu / 2 if s > 0.01 else 0.0), (e - giu / 2 if e < dai - 0.01 else dai)
            if b_ - a_ > 0.05:
                bo.append((a_, b_, "lặng dài", f"{e - s:.1f}s"))
            s = None
    if s is not None and dai - s > giu:
        bo.append((s + giu, dai, "lặng cuối", ""))
    return bo


def doan_giu(bo, dai, ngan_nhat=0.12):
    bo = sorted((max(0, a), min(dai, b)) for a, b, *_ in bo if b > a)
    gop = []
    for a, b in bo:
        if gop and a <= gop[-1][1] + 0.02:
            gop[-1][1] = max(gop[-1][1], b)
        else:
            gop.append([a, b])
    giu, t = [], 0.0
    for a, b in gop:
        if a - t >= ngan_nhat:
            giu.append((t, a))
        t = b
    if dai - t >= ngan_nhat:
        giu.append((t, dai))
    return giu


def doi_moc(tu, giu):
    """Dời mốc chữ sang dòng thời gian mới; chữ nằm ngoài đoạn giữ bị bỏ."""
    ra, bu = [], 0.0
    bd = []
    for a, b in giu:
        bd.append((a, b, bu))
        bu += b - a
    for x in tu:
        for a, b, off in bd:
            if a - 0.01 <= x["s"] and x["e"] <= b + 0.01:
                ra.append({"w": x["w"], "s": round(x["s"] - a + off, 3), "e": round(min(x["e"], b) - a + off, 3)})
                break
    return ra


def loc_zoom(z, cx=0.5, cy=0.42):
    return f"crop=trunc(iw/{z}/2)*2:trunc(ih/{z}/2)*2:(iw-iw/{z})*{cx}:(ih-ih/{z})*{cy},scale={{W}}:{{H}}:flags=lanczos"


def ket_xuat_cat(video, tt, giu, ra, zoom_noi, muc_zoom, crf):
    tam = tempfile.mkdtemp(prefix="lamgon_")
    try:
        n = len(giu)
        dong = []
        if tt["hinh"]:
            dong.append(f"[0:v]split={n}" + "".join(f"[sv{i}]" for i in range(n)) if n > 1 else "[0:v]null[sv0]")
        if tt["tieng"]:
            dong.append(f"[0:a]asplit={n}" + "".join(f"[sa{i}]" for i in range(n)) if n > 1 else "[0:a]anull[sa0]")
        ghep = ""
        for i, (a, b) in enumerate(giu):
            if tt["hinh"]:
                z = loc_zoom(muc_zoom).replace("{W}", str(tt["w"])).replace("{H}", str(tt["h"])) + "," \
                    if (zoom_noi and i % 2 == 1) else ""
                dong.append(f"[sv{i}]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS,{z}setsar=1[v{i}]")
                ghep += f"[v{i}]"
            if tt["tieng"]:
                d = b - a
                f = min(0.012, d / 4)
                dong.append(f"[sa{i}]atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS,"
                            f"afade=t=in:d={f:.4f},afade=t=out:st={d - f:.4f}:d={f:.4f}[a{i}]")
                ghep += f"[a{i}]"
        dong.append(f"{ghep}concat=n={n}:v={1 if tt['hinh'] else 0}:a={1 if tt['tieng'] else 0}"
                    + ("[v]" if tt["hinh"] else "") + ("[a]" if tt["tieng"] else ""))
        with open(os.path.join(tam, "loc.txt"), "w", encoding="utf-8") as fh:
            fh.write(";\n".join(dong))
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", os.path.abspath(video), co_kich_ban_loc(), "loc.txt"]
        if tt["hinh"]:
            cmd += ["-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p"]
        if tt["tieng"]:
            cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        chay(cmd + ["-movflags", "+faststart", os.path.abspath(ra)], cwd=tam)
    finally:
        shutil.rmtree(tam, ignore_errors=True)


def gop_bo(bo):
    """Gộp các đoạn bỏ trùng nhau thành một dòng (để người dùng chọn giữ theo số thứ tự không bị lẫn)."""
    out = []
    for a, b, ly, chu in sorted(bo):
        if out:
            a0, b0, ly0, chu0 = out[-1]
            chung = min(b, b0) - max(a, a0)
            if chung > 0.5 * min(b - a, b0 - a0):
                lys = ly0 if ly in ly0.split(" + ") else ly0 + " + " + ly
                chus = " / ".join(x for x in (chu0, chu) if x and not x.endswith("s")) or chu0 or chu
                out[-1] = (min(a, a0), max(b, b0), lys, chus)
                continue
        out.append((a, b, ly, chu))
    return out


def _tc(t):
    m, s_ = divmod(max(t, 0), 60)
    return "%02d:%05.2f" % (m, s_)


def ghi_ke_hoach(bao, goc, video, tt):
    """Kế hoạch cắt dễ đọc (.md) + ảnh hai khung quanh các vết cắt lớn nhất để người dùng duyệt trước khi dựng."""
    dong = ["# Kế hoạch cắt: %s" % os.path.basename(video), "",
            "Dài %.1fs, sau khi cắt còn %.1fs (bớt %.1fs, %d vết cắt)." % (bao["dai_goc"], bao["dai_moi"], bao["rut"], bao["so_vet_cat"]), "",
            "Theo loại: " + ", ".join("%s %d" % (k, v) for k, v in bao["dem_bo"].items()), "",
            "| # | Từ | Đến | Dài | Lý do | Nội dung bỏ |", "|---|---|---|---|---|---|"]
    for x in bao["bo"]:
        dong.append("| %d | %s | %s | %.2fs | %s | %s |" % (x["so"], _tc(x["tu"]), _tc(x["den"]), x["den"] - x["tu"], x["ly_do"],
                                                          (x["chu"] or "").replace("|", "/")[:50]))
    dong += ["", "Muốn giữ đoạn nào thì nói số thứ tự (ví dụ: giữ 3 và 7). Chưa có gì bị cắt cho tới khi bạn đồng ý."]
    md = goc + "_ke_hoach.md"
    with open(md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(dong) + "\n")
    if tt.get("hinh"):
        try:
            _anh_vet_cat(bao, goc, video)
        except Exception as e:  # ảnh chỉ để xem, lỗi không chặn kế hoạch
            print("(không tạo được ảnh vết cắt: %s)" % e)
    return md


def _anh_vet_cat(bao, goc, video, toi_da=8, rong=240):
    from PIL import Image, ImageDraw, ImageFont
    lon = sorted(bao["bo"], key=lambda x: x["tu"] - x["den"])[:toi_da]
    lon.sort(key=lambda x: x["tu"])
    if not lon:
        return
    def khung(t):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % max(t, 0), "-i", video, "-frames:v", "1", "-vf", "scale=%d:-2" % rong,
                            "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        import io
        return Image.open(io.BytesIO(r.stdout)).convert("RGB") if r.stdout else Image.new("RGB", (rong, rong * 16 // 9), (40, 40, 40))
    hang = [(x, khung(x["tu"] - 0.06), khung(x["den"] + 0.06)) for x in lon]
    h = hang[0][1].height
    tam = Image.new("RGB", (rong * 2 + 30, len(hang) * (h + 40) + 10), (24, 24, 28))
    d = ImageDraw.Draw(tam)
    try:
        f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-motion", "assets", "fonts",
                                            "BeVietnamPro-Bold.ttf"), 16)
    except Exception:
        f = ImageFont.load_default()
    for j, (x, a, b) in enumerate(hang):
        y = 10 + j * (h + 40)
        d.text((10, y), "#%d  %s  bỏ %.1fs: %s" % (x["so"], _tc(x["tu"]), x["den"] - x["tu"], x["ly_do"]), font=f, fill=(255, 214, 10))
        tam.paste(a, (10, y + 26))
        tam.paste(b, (rong + 20, y + 26))
    tam.save(goc + "_vet_cat.jpg", quality=86)
    print("Ảnh trước/sau các vết cắt lớn:", goc + "_vet_cat.jpg")


def lam_cat(a):
    can_co("ffmpeg"); can_co("ffprobe")
    tt = thong_tin(a.video)
    dai = tt["dai"]
    goc = os.path.splitext(a.ra or (os.path.splitext(a.video)[0] + "_gon.mp4"))[0]
    ra = goc + ".mp4"
    tu = doc_chu(a.chu) if a.chu else None
    take = None
    if a.take:
        with open(a.take, encoding="utf-8") as fh:
            take = json.load(fh)
    if a.theo_ke_hoach:  # người dùng đã duyệt (và có thể sửa "bo": false) kế hoạch cắt
        with open(a.theo_ke_hoach, encoding="utf-8") as fh:
            kh = json.load(fh)
        bo = [(x["tu"], x["den"], x["ly_do"], x.get("chu", "")) for x in kh["bo"] if x.get("bo", True)]
        bo_qua = [x for x in kh["bo"] if not x.get("bo", True)]
        if bo_qua:
            print("Giữ lại %d đoạn theo kế hoạch đã duyệt: %s" % (len(bo_qua), ", ".join("#%s" % x.get("so", "?") for x in bo_qua)))
    elif tu:
        rms = nang_luong(a.video, dai) if a.bat_dem_an and tt["tieng"] else None
        bo = tim_bo(tu, dai, a, rms, take)
    else:
        if not tt["tieng"]:
            sys.exit("Video không có tiếng và không có file lời: không có gì để cắt.")
        bo = lang_theo_am_luong(a.video, dai, a.nghi_toi_da, a.giu_nghi, a.nguong_lang)
    bo = gop_bo(bo)
    giu = doan_giu(bo, dai)
    if not giu:
        sys.exit("Không còn đoạn nào để giữ, kiểm tra lại file lời.")
    con = sum(b - a_ for a_, b in giu)
    bao = {"video": a.video, "ra": ra, "dai_goc": round(dai, 2), "dai_moi": round(con, 2),
           "rut": round(dai - con, 2), "so_vet_cat": len(giu) - 1,
           "dem_bo": {}, "bo": [{"so": i + 1, "tu": round(x[0], 2), "den": round(x[1], 2), "ly_do": x[2], "chu": x[3], "bo": True}
                                for i, x in enumerate(sorted(bo))], "giu": [[round(x, 3), round(y, 3)] for x, y in giu]}
    for x in bo:
        for ly in x[2].split(" + "):
            bao["dem_bo"][ly] = bao["dem_bo"].get(ly, 0) + 1
    if not a.theo_ke_hoach:
        with open(goc + "_cat.json", "w", encoding="utf-8") as fh:
            json.dump(bao, fh, ensure_ascii=False, indent=1)
    if tu:
        with open(goc + "_chu.json", "w", encoding="utf-8") as fh:
            json.dump(doi_moc(tu, giu), fh, ensure_ascii=False, indent=0)
    if a.chi_xem:
        md = ghi_ke_hoach(bao, goc, a.video, tt)
        print(json.dumps({k: v for k, v in bao.items() if k not in ("bo", "giu")}, ensure_ascii=False, indent=1))
        print(f"Chưa kết xuất. Kế hoạch cắt để duyệt: {md}")
        print(f"Muốn giữ đoạn nào: sửa \"bo\": false ở đoạn đó trong {goc}_cat.json, rồi chạy lại với --theo-ke-hoach {goc}_cat.json")
        return
    ket_xuat_cat(a.video, tt, giu, ra, a.zoom_noi, a.muc_zoom, a.crf)
    print(json.dumps({k: v for k, v in bao.items() if k not in ("bo", "giu")}, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- zoom nhấn
def lam_zoom(a):
    can_co("ffmpeg"); can_co("ffprobe")
    tt = thong_tin(a.video)
    if not tt["hinh"]:
        sys.exit("File không có hình.")
    tu = doc_chu(a.chu)
    cau = chia_cau(tu, 0.5)
    tk = [k.strip().lower().split() for k in (a.tu_khoa or "").split(",") if k.strip()]
    vung = []
    for ci, c in enumerate(cau):
        ss = [sach(x["w"]) for x in c]
        trung = None
        for k in tk:
            for i in range(len(ss) - len(k) + 1):
                if ss[i:i + len(k)] == k:
                    trung = i
                    break
            if trung is not None:
                break
        if trung is None and a.moi_cau and ci % a.moi_cau == a.moi_cau - 1:
            trung = 0
        if trung is not None:
            s = c[trung]["s"] - (0.05 if a.kieu == "cat" else 0.2)
            e = c[-1]["e"] + 0.15
            if vung and s < vung[-1][1] + 0.3:
                vung[-1] = (vung[-1][0], max(vung[-1][1], e))
            else:
                vung.append((max(0, s), e))
    if not vung:
        sys.exit("Không có câu nào khớp từ khoá. Thêm --tu-khoa hoặc --moi-cau.")
    Z = a.muc
    cx, cy = [float(v) for v in a.tam.split(",")]
    if a.kieu == "cat":
        bt = "+".join(f"between(in_time,{s:.3f},{e:.3f})" for s, e in vung)
        z = f"if({bt},{Z},1)"
        truoc = ""
    else:
        r = 0.3
        bt = "+".join(f"clip((in_time-{s:.3f})/{r},0,1)*clip(({e:.3f}-in_time)/{r},0,1)" for s, e in vung)
        z = f"1+{Z - 1}*min(1,{bt})"
        truoc = f"scale={tt['w'] * 2}:{tt['h'] * 2}:flags=lanczos,"  # phóng trước cho zoom mượt, bớt rung
    loc = (f"[0:v]{truoc}zoompan=z='{z}':x='(iw-iw/zoom)*{cx}':y='(ih-ih/zoom)*{cy}':d=1:"
           f"s={tt['w']}x{tt['h']}:fps={tt['fps']:.4f},setsar=1,format=yuv420p[v]")
    ra = a.ra or os.path.splitext(a.video)[0] + "_zoom.mp4"
    tam = tempfile.mkdtemp(prefix="lamgon_")
    try:
        with open(os.path.join(tam, "loc.txt"), "w", encoding="utf-8") as fh:
            fh.write(loc)
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", os.path.abspath(a.video), co_kich_ban_loc(), "loc.txt",
               "-map", "[v]"]
        if tt["tieng"]:
            cmd += ["-map", "0:a:0", "-c:a", "copy"]
        chay(cmd + ["-c:v", "libx264", "-crf", str(a.crf), "-preset", "medium", "-movflags", "+faststart",
                    os.path.abspath(ra)], cwd=tam)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    print(f"Đã zoom {len(vung)} đoạn: {ra}")
    for s, e in vung:
        print(f"  {s:.2f}s -> {e:.2f}s")


def main():
    ap = argparse.ArgumentParser(description="Làm gọn video nói chuyện")
    sp = ap.add_subparsers(dest="lenh", required=True)
    p = sp.add_parser("chep", help="chép lời giữ tiếng đệm")
    p.add_argument("video"); p.add_argument("--model", default="small"); p.add_argument("--lang", default="vi")
    p = sp.add_parser("chon-take", help="tìm câu nói hỏng/nói lại")
    p.add_argument("chu"); p.add_argument("--ra"); p.add_argument("--nguong", type=float, default=0.6)
    p = sp.add_parser("cat", help="cắt tiếng đệm, lặp, lặng dài, câu hỏng")
    p.add_argument("video")
    p.add_argument("--chu", help="file lời từng chữ (_chu.json); không có thì chỉ rút lặng theo âm lượng")
    p.add_argument("--take", help="file từ chon-take (câu giu=false sẽ bị bỏ)")
    p.add_argument("--ra")
    p.add_argument("--nghi-toi-da", type=float, default=0.45, help="lặng dài hơn mức này thì rút lại")
    p.add_argument("--giu-nghi", type=float, default=0.18, help="khoảng nghỉ giữ lại ở mỗi vết cắt")
    p.add_argument("--them-dem", help="thêm tiếng đệm luôn bỏ, phẩy ngăn cách")
    p.add_argument("--them-dem-rieng", help="thêm từ chỉ bỏ khi đứng riêng (vd thì,kiểu)")
    p.add_argument("--giu-lap", action="store_true", help="không cắt cụm lặp")
    p.add_argument("--bat-dem-an", action="store_true", help="cắt cả chỗ có tiếng mà lời không ghi (tiếng đệm Whisper bỏ sót)")
    p.add_argument("--nguong-lang", type=float, default=-35, help="dB coi là lặng (khi không có lời)")
    p.add_argument("--zoom-noi", action="store_true", help="đoạn xen kẽ phóng nhẹ để che vết cắt nhảy hình")
    p.add_argument("--muc-zoom", type=float, default=1.12)
    p.add_argument("--chi-xem", action="store_true", help="chỉ lập kế hoạch cắt (.md + ảnh vết cắt) để duyệt, chưa kết xuất")
    p.add_argument("--theo-ke-hoach", help="dựng theo file _cat.json đã duyệt (đoạn có \"bo\": false được giữ lại)")
    p.add_argument("--crf", type=int, default=18)
    p = sp.add_parser("zoom", help="zoom nhấn vào câu có từ khoá")
    p.add_argument("video"); p.add_argument("--chu", required=True); p.add_argument("--ra")
    p.add_argument("--tu-khoa"); p.add_argument("--moi-cau", type=int, help="zoom thêm mỗi N câu")
    p.add_argument("--muc", type=float, default=1.15); p.add_argument("--kieu", choices=["cat", "muot"], default="cat")
    p.add_argument("--tam", default="0.5,0.4", help="tâm zoom x,y (tỉ lệ 0-1), thường là mặt người nói")
    p.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()
    if a.lenh == "chep":
        chep(a.video, a.model, a.lang)
    elif a.lenh == "chon-take":
        lam_chon_take(a.chu, a.ra or re.sub(r"_chu$", "", os.path.splitext(a.chu)[0]) + "_take.json", a.nguong)
    elif a.lenh == "cat":
        lam_cat(a)
    else:
        lam_zoom(a)


if __name__ == "__main__":
    main()
