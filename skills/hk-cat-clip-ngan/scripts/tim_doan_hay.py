#!/usr/bin/env python3
"""Tìm đoạn hay trong video dài (livestream, gameplay, podcast, vlog, trận đấu) để cắt clip ngắn MXH.

Hai lệnh:
  tim   quét tín hiệu (tiếng to/hét, chuyển động, đổi cảnh, sự kiện trong một vùng màn hình như kill feed,
        mật độ lời nói) -> đề xuất đoạn ứng viên, ranh giới bám chỗ nghỉ/hết câu, kèm lời thoại và ảnh xem nhanh.
  xep   sau khi Claude chấm 5 tiêu chí theo lời thoại (hook, trọn ý, cảm xúc, giá trị, kết) -> điểm cuối + xếp hạng.

  python tim_doan_hay.py tim live.mp4 --ra ung_vien.json [--chu live_chu.json] [--dai 15-60] [--so 10]
         [--vung-su-kien 0.72,0.05,0.27,0.25] [--kieu tu-dong|noi-chuyen|gameplay]
  python tim_doan_hay.py xep ung_vien.json

--chu: file lời từng chữ [{"w","s","e"}] (từ Whisper, vd skill phụ đề). Có lời thì ranh giới bám câu.
--vung-su-kien: vùng màn hình (x,y,w,h theo tỉ lệ 0-1 hoặc pixel) nơi sự kiện hiện ra: kill feed, bảng điểm,
  thông báo hạ gục, donate... Mỗi lần vùng này đổi đột ngột = một sự kiện; nhiều sự kiện dồn dập = pha hay.
Cần ffmpeg/ffprobe + numpy.
"""
import argparse, json, os, re, shutil, subprocess, sys

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Hỏi người dùng rồi cài: python -m pip install numpy (Windows: py -m pip install --user numpy)")

B = 0.5  # độ phân giải thời gian (giây)
TRONG_SO = {"hook": 0.30, "tron_y": 0.25, "cam_xuc": 0.20, "gia_tri": 0.15, "ket": 0.10}


def can():
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            sys.exit("Không thấy ffmpeg/ffprobe. Hỏi người dùng rồi cài: Windows `winget install -e --id Gyan.FFmpeg` | "
                     "macOS `brew install ffmpeg` | Ubuntu `sudo apt install ffmpeg`.")


def probe(f):
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height:format=duration", "-of", "json", f]))
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return v["width"], v["height"], float(d["format"]["duration"]), any(s["codec_type"] == "audio" for s in d["streams"])


def chuan(x):
    x = np.asarray(x, float)
    lo, hi = np.percentile(x, 5), np.percentile(x, 98)
    return np.clip((x - lo) / (hi - lo + 1e-9), 0, 1)


def tieng(f, n):
    """RMS dB và độ 'chói' (trọng tâm phổ) theo từng bin B giây."""
    sr = 16000
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    k = int(sr * B)
    rms, choi = np.full(n, -90.0), np.zeros(n)
    fr = np.fft.rfftfreq(1024, 1 / sr)
    for i in range(n):
        s = y[i * k:(i + 1) * k]
        if len(s) < 256:
            continue
        r = float(np.sqrt(np.mean(s ** 2)) + 1e-9)
        rms[i] = 20 * np.log10(r)
        sp = np.abs(np.fft.rfft(s[:1024] * np.hanning(min(1024, len(s))), n=1024))
        choi[i] = float((sp * fr).sum() / (sp.sum() + 1e-9))
    return rms, choi


def hinh(f, n, W, H, vung):
    """Chuyển động, đổi cảnh và thay đổi trong vùng sự kiện, theo bin."""
    fps = 4
    w, h = 96, 54
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={fps},scale={w}:{h}:flags=area", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True).stdout
    m = len(raw) // (w * h)
    g = np.frombuffer(raw[:m * w * h], np.uint8).reshape(m, h, w).astype(np.float32) / 255
    d = np.concatenate([[0], np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))])
    hi = np.stack([np.histogram(x, bins=24, range=(0, 1))[0] for x in g]).astype(np.float32) / (w * h)
    dh = np.concatenate([[0], 0.5 * np.abs(np.diff(hi, axis=0)).sum(1)])
    ev = np.zeros(m)
    if vung:
        x, y, vw, vh = vung
        if max(vung) > 1.0:  # pixel -> tỉ lệ
            x, y, vw, vh = x / W, y / H, vw / W, vh / H
        x0, y0 = int(x * w), int(y * h)
        x1, y1 = max(x0 + 2, int((x + vw) * w)), max(y0 + 2, int((y + vh) * h))
        r = g[:, y0:y1, x0:x1]
        ev = np.concatenate([[0], np.abs(np.diff(r, axis=0)).mean(axis=(1, 2))])
    k = int(fps * B)
    gom = lambda a, fn: np.array([fn(a[i * k:(i + 1) * k]) if len(a[i * k:(i + 1) * k]) else 0 for i in range(n)])
    dong = gom(d, np.mean)
    cat = gom((dh > 0.35).astype(float), np.sum)
    su = np.zeros(n)
    if vung and m > 8:
        nen = np.convolve(ev, np.ones(40) / 40, mode="same")
        dinh = (ev > np.maximum(0.03, nen * 3)) & (ev >= np.roll(ev, 1)) & (ev >= np.roll(ev, -1))
        su = gom(dinh.astype(float), np.sum)
    return dong, cat, su


def doc_chu(p):
    with open(p, encoding="utf-8") as fh:
        tu = json.load(fh)
    tu = tu.get("tu", tu) if isinstance(tu, dict) else tu
    return [x for x in tu if "s" in x and "e" in x]


def ranh_gioi(tu, rms, dai):
    """Điểm bắt đầu/kết thúc hợp lệ: đầu/cuối câu (có lời) hoặc chỗ lặng (không lời)."""
    dau, cuoi = [0.0], [dai]
    if tu:
        for i, w in enumerate(tu):
            truoc = tu[i - 1] if i else None
            if truoc is None or w["s"] - truoc["e"] > 0.45 or truoc["w"][-1:] in ".?!…":
                dau.append(max(0.0, w["s"] - 0.12))
                if truoc is not None:
                    cuoi.append(min(dai, truoc["e"] + 0.2))
        cuoi.append(min(dai, tu[-1]["e"] + 0.2))
    else:
        nen = np.median(rms)
        lang = rms < max(nen - 8, -55)
        for i in range(1, len(lang)):
            if lang[i - 1] and not lang[i]:
                dau.append(i * B)
            if not lang[i - 1] and lang[i]:
                cuoi.append(i * B + 0.1)
        # không có chỗ lặng rõ: cho phép mọi mốc 1 giây
        if len(dau) < 5:
            dau = [float(t) for t in np.arange(0, dai, 1.0)]
            cuoi = [float(t) for t in np.arange(1, dai + 1, 1.0)]
    return sorted(set(dau)), sorted(set(cuoi))


def tim(a):
    can()
    W, H, dai, co_tieng = probe(a.video)
    n = int(np.ceil(dai / B))
    print(f"Đang quét {os.path.basename(a.video)} ({dai / 60:.1f} phút)...")
    rms, choi = tieng(a.video, n) if co_tieng else (np.full(n, -90.0), np.zeros(n))
    vung = [float(x) for x in a.vung_su_kien.split(",")] if a.vung_su_kien else None
    dong, cat, su = hinh(a.video, n, W, H, vung)
    tu = doc_chu(a.chu) if a.chu else []
    loi = np.zeros(n)
    for w in tu:
        i = int(w["s"] / B)
        if i < n:
            loi[i] += 1
    kieu = a.kieu
    if kieu == "tu-dong":
        kieu = "noi-chuyen" if len(tu) > dai * 1.0 else "gameplay"
    # độ to so với nền xung quanh (60 giây) -> bắt được pha hét/nổ dù cả buổi live to nhỏ khác nhau
    kc = int(60 / B)
    nen = np.array([np.median(rms[max(0, i - kc):i + kc]) for i in range(n)])
    to = chuan(np.maximum(0, rms - nen))
    vot = chuan(np.maximum(0, np.diff(rms, prepend=rms[0])))  # tiếng bùng lên đột ngột
    chi = chuan(choi) * (to > 0.4)  # vừa to vừa chói: hét, reo
    tsu = chuan(np.convolve(su, np.ones(6), mode="same")) if vung else np.zeros(n)  # sự kiện dồn trong 3 giây
    tdong, tcat, tloi = chuan(dong), chuan(cat), chuan(np.convolve(loi, np.ones(4), mode="same"))
    if kieu == "gameplay":
        hap = 0.30 * to + 0.15 * vot + 0.10 * chi + 0.15 * tdong + 0.05 * tcat + (0.25 * tsu if vung else 0.25 * to)
    else:
        hap = 0.30 * to + 0.15 * vot + 0.15 * chi + 0.10 * tdong + 0.05 * tcat + 0.25 * tloi
    hap = np.convolve(hap, np.ones(3) / 3, mode="same")
    dmin, dmax = [float(x) for x in a.dai.split("-")]
    dau, cuoi = ranh_gioi(tu, rms, dai)
    dau_a, cuoi_a = np.array(dau), np.array(cuoi)
    # đỉnh hấp dẫn
    dinh = [i for i in range(1, n - 1) if hap[i] >= hap[i - 1] and hap[i] >= hap[i + 1] and hap[i] > np.percentile(hap, 80)]
    dinh.sort(key=lambda i: -hap[i])
    uv = []
    for i in dinh[: a.so * 6]:
        p = i * B
        # điểm bùng lên của pha này: lùi về trước đỉnh tới khi độ hấp dẫn tụt dưới nửa
        j = i
        while j > 0 and hap[j - 1] > hap[i] * 0.5 and i - j < int(20 / B):
            j -= 1
        bung = j * B
        tot = None
        for L in np.linspace(dmin, dmax, 6):
            # vào ngay trước lúc bùng (mở bằng hành động), hoặc đặt đỉnh ở 25-65% clip (có dẫn vào, có kết)
            thu = [bung - 0.5, bung - 1.5, bung - 3.0] + [p - L * v for v in (0.25, 0.45, 0.65)]
            for s0 in thu:
                e0 = s0 + L
                ss = dau_a[(dau_a <= s0 + 0.01) & (dau_a >= s0 - 3)]
                s = float(ss.max()) if len(ss) else max(0.0, s0)
                s = max(0.0, s)
                ee = cuoi_a[(cuoi_a >= s + L - 0.01) & (cuoi_a <= s + L + 3)]
                e = float(ee.min()) if len(ee) else min(dai, s + L)
                if e - s < dmin * 0.9 or e - s > dmax + 3 or e > dai + 0.01 or not (s <= p <= e):
                    continue
                i0, i1 = int(s / B), max(int(s / B) + 1, int(e / B))
                seg = hap[i0:i1]
                h3 = float(hap[i0:i0 + int(3 / B)].mean())
                ket = float(seg[int(len(seg) * 0.75):].mean()) if len(seg) > 4 else float(seg.mean())
                d = 100 * (0.35 * h3 + 0.25 * float(seg.max()) + 0.20 * float(seg.mean()) + 0.20 * ket)
                if tot is None or d > tot[0]:
                    tot = (d, s, e, h3, float(seg.max()), float(seg.mean()), ket, int(su[i0:i1].sum()))
        if tot is None:
            continue
        d, s, e = tot[:3]
        if any(min(e, x["ket_thuc"]) - max(s, x["bat_dau"]) > 0.3 * min(e - s, x["dai"]) for x in uv):
            continue
        uv.append({"bat_dau": round(s, 2), "ket_thuc": round(e, 2), "dai": round(e - s, 2), "dinh_luc": round(p, 2),
                   "diem_tin_hieu": round(d, 1),
                   "chi_tiet": {"hook_3s": round(tot[3], 2), "dinh": round(tot[4], 2), "trung_binh": round(tot[5], 2),
                                "ket": round(tot[6], 2), "su_kien_vung": tot[7]}})
        if len(uv) >= a.so:
            break
    uv.sort(key=lambda x: -x["diem_tin_hieu"])
    if uv:  # bỏ ứng viên yếu hẳn so với ứng viên tốt nhất (đoạn chẳng có gì)
        tot_nhat = uv[0]["diem_tin_hieu"]
        uv = [x for x in uv if x["diem_tin_hieu"] >= max(10.0, 0.35 * tot_nhat)]
    goc = os.path.splitext(os.path.abspath(a.ra))[0]
    tm_anh = goc + "_anh"
    os.makedirs(tm_anh, exist_ok=True)
    for k, x in enumerate(uv, 1):
        x["id"] = k
        if tu:
            x["loi"] = " ".join(w["w"] for w in tu if x["bat_dau"] - 0.05 <= w["s"] < x["ket_thuc"])
            x["loi_3s_dau"] = " ".join(w["w"] for w in tu if x["bat_dau"] - 0.05 <= w["s"] < x["bat_dau"] + 3)
        x["diem_claude"] = {t: None for t in TRONG_SO}
        x["hook_chu"] = None
        anh = os.path.join(tm_anh, f"uv{k:02d}.jpg")
        L = x["ket_thuc"] - x["bat_dau"]
        moc = [x["bat_dau"] + 0.5, x["bat_dau"] + L * 0.33, x["dinh_luc"], x["ket_thuc"] - 0.8]
        tam = []
        for j, t in enumerate(moc):
            pj = os.path.join(tm_anh, f"_t{j}.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.2f}", "-i", a.video, "-frames:v", "1",
                            "-vf", "scale=320:-2", pj])
            if os.path.exists(pj):
                tam.append(pj)
        if tam:
            vao = []
            for pj in tam:
                vao += ["-i", pj]
            subprocess.run(["ffmpeg", "-v", "error", "-y"] + vao + ["-filter_complex",
                            "".join(f"[{j}:v]" for j in range(len(tam))) + f"hstack=inputs={len(tam)}" if len(tam) > 1 else "null",
                            "-frames:v", "1", anh])
            for pj in tam:
                os.remove(pj)
            x["anh"] = os.path.relpath(anh, os.path.dirname(os.path.abspath(a.ra)))
    out = {"video": os.path.abspath(a.video), "kieu": kieu, "dai_video": round(dai, 2), "co_loi": bool(tu),
           "vung_su_kien": vung, "trong_so_claude": TRONG_SO,
           "_huong_dan": "Claude đọc 'loi' (và xem 'anh') từng ứng viên, chấm diem_claude 0-10 từng tiêu chí, viết hook_chu "
                         "(chữ hook 3s đầu), rồi chạy: tim_doan_hay.py xep <file>",
           "ung_vien": uv}
    with open(a.ra, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"-> {a.ra}: {len(uv)} ứng viên (kiểu {kieu}{', có lời' if tu else ', không có lời'}). Ảnh: {tm_anh}")
    for x in uv:
        print(f"  #{x['id']:>2} {fmt(x['bat_dau'])}-{fmt(x['ket_thuc'])} ({x['dai']:.0f}s) tín hiệu {x['diem_tin_hieu']:.0f}"
              f"  hook {x['chi_tiet']['hook_3s']:.2f}  sự kiện {x['chi_tiet']['su_kien_vung']}")


def fmt(t):
    return f"{int(t // 3600):d}:{int(t % 3600 // 60):02d}:{t % 60:04.1f}" if t >= 3600 else f"{int(t // 60):02d}:{t % 60:04.1f}"


def xep(a):
    with open(a.file, encoding="utf-8") as fh:
        d = json.load(fh)
    for x in d["ung_vien"]:
        c = x.get("diem_claude") or {}
        co = all(isinstance(c.get(t), (int, float)) for t in TRONG_SO)
        if co:
            dc = sum(TRONG_SO[t] * float(c[t]) for t in TRONG_SO) * 10
            x["diem_cuoi"] = round(0.6 * dc + 0.4 * x["diem_tin_hieu"], 1) if d.get("co_loi") else \
                round(0.5 * dc + 0.5 * x["diem_tin_hieu"], 1)
        else:
            x["diem_cuoi"] = x["diem_tin_hieu"]
        x["dat"] = x["diem_cuoi"] >= a.nguong
    d["ung_vien"].sort(key=lambda x: -x["diem_cuoi"])
    with open(a.file, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    for x in d["ung_vien"]:
        print(f"  #{x['id']:>2} {fmt(x['bat_dau'])}-{fmt(x['ket_thuc'])}  điểm {x['diem_cuoi']:.0f}"
              f"{'  ĐẠT' if x['dat'] else ''}  {x.get('hook_chu') or ''}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="lenh", required=True)
    t = sp.add_parser("tim")
    t.add_argument("video"); t.add_argument("--ra", default="ung_vien.json"); t.add_argument("--chu")
    t.add_argument("--dai", default="15-60"); t.add_argument("--so", type=int, default=10)
    t.add_argument("--vung-su-kien"); t.add_argument("--kieu", choices=["tu-dong", "noi-chuyen", "gameplay"], default="tu-dong")
    x = sp.add_parser("xep")
    x.add_argument("file"); x.add_argument("--nguong", type=float, default=60)
    a = ap.parse_args()
    tim(a) if a.lenh == "tim" else xep(a)


if __name__ == "__main__":
    main()
