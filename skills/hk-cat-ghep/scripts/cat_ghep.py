#!/usr/bin/env python3
"""Cắt ghép video tự động từ một danh sách cắt (JSON).

  python cat_ghep.py dung ds.json --ra ban_dung.mp4 [--kt 1920x1080 --fps 30]
  python cat_ghep.py khoang-lang phong_van.mp4 --ra ds.json [--nguong -35 --toi-thieu 0.35 --dem 0.08]
  python cat_ghep.py beat nhac.wav --ra beat.json [--nhay 1.3]
  python cat_ghep.py khop-beat ds.json beat.json --ra ds_beat.json [--bat-dau 0]
  python cat_ghep.py edl ds.json --ra ban_dung.edl --fps 30            # tuỳ chọn: mở lại trong NLE

Danh sách cắt ds.json:
  {"kt": "1920x1080", "fps": 30,
   "doan": [ {"file": "a.mp4", "vao": 12.4, "ra": 15.0, "lut": "luts/a_khop.cube", "loc": "eq=saturation=1.1"},
             {"file": "b.mp4", "vao": 3.0, "ra": 5.2, "chuyen": "mo", "dai_chuyen": 0.3, "toc": 1.0, "db": 0} ]}
  chuyen (chuyển cảnh VÀO đoạn này): "cat" (mặc định) | "mo" (hoà tan) | "den" (qua đen) | "trang" (chớp trắng)
  | "truot-trai" | "truot-phai" | "phong" (zoom). toc: tốc độ (0.5 = chậm 2 lần). db: chỉnh âm lượng đoạn.
  lut: LUT .cube riêng cho đoạn (khớp màu). loc: bộ lọc ffmpeg thêm cho đoạn.
Clip khác kích thước/fps tự được đưa về chung (giữ tỉ lệ, thêm viền nếu cần). Clip không có tiếng được chèn im lặng.
Cần ffmpeg; lệnh beat cần thêm numpy.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

XF = {"mo": "fade", "den": "fadeblack", "trang": "fadewhite", "truot-trai": "slideleft", "truot-phai": "slideright",
      "phong": "zoomin"}


def loc_duong(p):
    """Đường dẫn an toàn trong chuỗi bộ lọc ffmpeg (Windows: C\\:/...)."""
    return os.path.abspath(p).replace("\\", "/").replace(":", "\\:")


def can(t):
    if not shutil.which(t):
        sys.exit(f"Không thấy {t} (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg).")


def run(c):
    subprocess.run(c, check=True)


def co_tieng(f):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f],
                       capture_output=True, text=True).stdout.strip()
    return bool(o)


def dung(ds_path, ra, kt=None, fps=None):
    with open(ds_path, encoding="utf-8") as fh:
        ds = json.load(fh)
    goc = os.path.dirname(os.path.abspath(ds_path))
    w, h = map(int, (kt or ds.get("kt", "1920x1080")).split("x"))
    fps = str(fps or ds.get("fps", 30))
    tmp = tempfile.mkdtemp(prefix="cat_")
    khuc, dai = [], []
    for i, d in enumerate(ds["doan"]):
        f = d["file"] if os.path.isabs(d["file"]) else os.path.join(goc, d["file"])
        toc = float(d.get("toc", 1.0))
        # độ dài đoạn làm tròn theo khung để hình và tiếng khớp nhau, chuyển cảnh rơi đúng chỗ
        n_khung = max(1, round((float(d["ra"]) - float(d["vao"])) / toc * float(fps)))
        dur = n_khung / float(fps)
        vf = (f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
              f"setsar=1,fps={fps},setpts=(PTS-STARTPTS)/{toc},trim=end_frame={n_khung},setpts=PTS-STARTPTS")
        if d.get("lut"):  # LUT riêng cho đoạn (vd LUT khớp màu từ hk-mau-anh-sang)
            lp = d["lut"] if os.path.isabs(d["lut"]) else os.path.join(goc, d["lut"])
            vf += f",lut3d='{loc_duong(lp)}'"
        if d.get("loc"):  # bộ lọc ffmpeg thêm cho đoạn, vd "eq=brightness=0.05"
            vf += "," + d["loc"]
        at = []
        t = toc
        while t > 2.0: at.append("atempo=2.0"); t /= 2
        while t < 0.5: at.append("atempo=0.5"); t /= 0.5
        at.append(f"atempo={t:.4f}")
        af = ("asetpts=PTS-STARTPTS," + ",".join(at) + f",volume={d.get('db', 0)}dB,aresample=48000,aformat=channel_layouts=stereo,"
              f"apad,atrim=duration={dur:.6f}")
        out = os.path.join(tmp, f"k{i:03d}.mp4")
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(d["vao"]), "-to", str(d["ra"]), "-i", f]
        if co_tieng(f):
            cmd += ["-map", "0:v:0", "-map", "0:a:0", "-vf", vf, "-af", af]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v:0", "-map", "1:a", "-vf", vf,
                    "-af", f"atrim=duration={dur:.6f}"]
        run(cmd + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le",
                   out.replace(".mp4", ".mov")])
        khuc.append(out.replace(".mp4", ".mov"))
        that = thoi_luong(khuc[-1])  # độ dài thật (đoạn xin vượt cuối clip sẽ ngắn hơn)
        ly_thuyet = dur
        if that and that < ly_thuyet - 0.1:
            print(f"!! đoạn {i + 1} ({d['file']}): chỉ có {that:.2f}s thay vì {ly_thuyet:.2f}s (ra vượt cuối clip?)")
        dai.append(that or ly_thuyet)
    co_chuyen = any(d.get("chuyen", "cat") != "cat" for d in ds["doan"][1:])
    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart"]
    if not co_chuyen:
        ls = os.path.join(tmp, "ls.txt")
        with open(ls, "w", encoding="utf-8") as fh:
            fh.writelines(f"file '{k.replace(os.sep, '/')}'\n" for k in khuc)
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", ls] + enc + [ra])
    else:
        inp, fc = [], []
        for k in khuc: inp += ["-i", k]
        v, a_, t = "[0:v]", "[0:a]", dai[0]
        for i in range(1, len(khuc)):
            d = ds["doan"][i]
            kieu = d.get("chuyen", "cat")
            dc = float(d.get("dai_chuyen", 0.3)) if kieu != "cat" else 1.0 / float(fps)  # cắt thẳng = hoà 1 khung
            dc = min(dc, dai[i - 1] * 0.5, dai[i] * 0.5)
            off = t - dc
            fc.append(f"{v}[{i}:v]xfade=transition={XF.get(kieu, 'fade')}:duration={dc:.3f}:offset={off:.3f}[v{i}]")
            fc.append(f"{a_}[{i}:a]acrossfade=d={dc:.3f}[a{i}]")
            v, a_, t = f"[v{i}]", f"[a{i}]", off + dai[i]
        # hình và tiếng dài đúng bằng nhau, tròn khung (xfade có thể dư 1 khung, acrossfade có thể hụt)
        n = max(1, round(t * float(fps)))
        fc.append(f"{v}trim=end_frame={n},setpts=PTS-STARTPTS[vfin]")
        fc.append(f"{a_}apad,atrim=duration={n / float(fps):.6f}[afin]")
        run(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(fc), "-map", "[vfin]", "-map", "[afin]"] + enc + [ra])
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Đã dựng {ra}: {len(khuc)} đoạn, ~{thoi_luong(ra) or sum(dai):.2f}s")


def khoang_lang(f, ra, nguong, toi_thieu, dem):
    p = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", f, "-vn", "-af", f"silencedetect=n={nguong}dB:d={toi_thieu}",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], text=True))
    lang, s = [], None
    for l in p.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", l)
        if m: s = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+)", l)
        if m and s is not None: lang.append((s, float(m.group(1)))); s = None
    if s is not None: lang.append((s, dur))
    doan, t = [], 0.0
    for a, b in lang:
        if a - t > 0.15:
            doan.append({"file": os.path.abspath(f), "vao": round(max(0, t - dem), 3), "ra": round(min(dur, a + dem), 3)})
        t = b
    if dur - t > 0.15:
        doan.append({"file": os.path.abspath(f), "vao": round(max(0, t - dem), 3), "ra": round(dur, 3)})
    with open(ra, "w", encoding="utf-8") as fh:
        json.dump({"doan": doan}, fh, ensure_ascii=False, indent=1)
    giu = sum(d["ra"] - d["vao"] for d in doan)
    print(f"{len(lang)} khoảng lặng -> {len(doan)} đoạn có tiếng, giữ {giu:.1f}/{dur:.1f}s -> {ra}")


def beat(f, ra, nhay):
    try:
        import numpy as np
    except ImportError:
        sys.exit("Thiếu numpy: python -m pip install numpy")
    sr = 22050
    y = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    y = np.frombuffer(y, np.float32)
    n, hop = 1024, 512
    so = 1 + (len(y) - n) // hop
    win = np.hanning(n).astype(np.float32)
    S = np.abs(np.fft.rfft(np.stack([y[i * hop:i * hop + n] * win for i in range(so)]), axis=1))
    S = np.log1p(S)
    flux = np.maximum(0, np.diff(S, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    k = 16  # ~0,37 s cửa sổ trung bình động
    nen = np.convolve(flux, np.ones(k) / k, mode="same")
    tg = []
    toi_thieu = int(0.18 * sr / hop)
    for i in range(1, len(flux) - 1):
        if flux[i] > nen[i] * nhay and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]:
            if not tg or i - tg[-1] >= toi_thieu:
                tg.append(i)
    moc = [round(i * hop / sr, 3) for i in tg]
    bpm = None
    if len(moc) > 4:
        import numpy as np2
        kc = np2.diff(moc); kc = kc[(kc > 0.25) & (kc < 1.5)]
        if len(kc): bpm = round(60 / float(np2.median(kc)), 1)
    with open(ra, "w", encoding="utf-8") as fh:
        json.dump({"bpm_uoc": bpm, "beat": moc}, fh)
    print(f"{len(moc)} mốc nhịp, BPM ước ~{bpm} -> {ra}")


def khop_beat(ds_path, beat_path, ra, bat_dau):
    """Dời điểm ra của từng đoạn để chỗ nối rơi trúng nhịp trên timeline bản dựng.
    Tính cả chuyển cảnh (xfade chồng hình): tâm chuyển cảnh rơi trúng nhịp; cắt thẳng thì điểm cắt rơi trúng nhịp."""
    with open(ds_path, encoding="utf-8") as fh: ds = json.load(fh)
    with open(beat_path, encoding="utf-8") as fh: b = [x - bat_dau for x in json.load(fh)["beat"] if x >= bat_dau]
    goc = os.path.dirname(os.path.abspath(ds_path))
    doan = ds["doan"]
    co_chuyen = any(x.get("chuyen", "cat") != "cat" for x in doan[1:])
    mot_khung = 1.0 / float(ds.get("fps", 30)) if co_chuyen else 0.0
    t, canh_bao = 0.0, []
    for k, d in enumerate(doan):
        toc = float(d.get("toc", 1.0))
        dc_sau = 0.0
        if k + 1 < len(doan):
            dc_sau = float(doan[k + 1].get("dai_chuyen", 0.3)) if doan[k + 1].get("chuyen", "cat") != "cat" else mot_khung
        cuoi = t + (d["ra"] - d["vao"]) / toc
        if k + 1 < len(doan):
            noi = cuoi - dc_sau / 2  # chỗ nối nhìn thấy
            gan = [x for x in b if x > t + 0.25 + dc_sau / 2]
            if gan:
                moc = min(gan, key=lambda x: abs(x - noi))
                fpsf = float(ds.get("fps", 30))
                cuoi = t + round((moc + dc_sau / 2 - t) * fpsf) / fpsf  # tròn khung như lúc dựng
                d["ra"] = round(d["vao"] + (cuoi - t) * toc, 4)
        dai_clip = thoi_luong(os.path.join(goc, d["file"]))
        if dai_clip and d["ra"] > dai_clip - 0.02:
            canh_bao.append(f"đoạn {k + 1} ({d['file']}): ra {d['ra']}s vượt độ dài clip {dai_clip:.2f}s -> kẹp lại")
            d["ra"] = round(dai_clip - 0.05, 3)
            cuoi = t + (d["ra"] - d["vao"]) / toc
        t = cuoi - dc_sau  # đoạn sau bắt đầu chồng lên phần chuyển cảnh
    with open(ra, "w", encoding="utf-8") as fh: json.dump(ds, fh, ensure_ascii=False, indent=1)
    for c in canh_bao: print("!!", c)
    print(f"Đã khớp {len(doan) - 1} chỗ nối vào nhịp -> {ra} (bản dựng dài ~{t:.2f}s).")


def thoi_luong(f):
    try:
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", f], text=True).strip())
    except Exception:
        return 0.0


def edl(ds_path, ra, fps):
    with open(ds_path, encoding="utf-8") as fh: ds = json.load(fh)
    def tc(s):
        f = int(round(s * fps)); return f"{f // (3600*fps):02d}:{f // (60*fps) % 60:02d}:{f // fps % 60:02d}:{f % fps:02d}"
    dong, t = ["TITLE: BAN DUNG", "FCM: NON-DROP FRAME", ""], 3600.0
    for i, d in enumerate(ds["doan"], 1):
        dd = d["ra"] - d["vao"]
        dong.append(f"{i:03d}  AX       AA/V  C        {tc(d['vao'])} {tc(d['ra'])} {tc(t)} {tc(t + dd)}")
        dong.append(f"* FROM CLIP NAME: {os.path.basename(d['file'])}")
        dong.append("")
        t += dd
    with open(ra, "w", encoding="utf-8") as fh: fh.write("\n".join(dong))
    print("Đã ghi", ra)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lenh", choices=["dung", "khoang-lang", "beat", "khop-beat", "edl"])
    ap.add_argument("vao"); ap.add_argument("vao2", nargs="?")
    ap.add_argument("--ra", required=True)
    ap.add_argument("--kt"); ap.add_argument("--fps", type=int)
    ap.add_argument("--nguong", type=float, default=-35); ap.add_argument("--toi-thieu", type=float, default=0.35)
    ap.add_argument("--dem", type=float, default=0.08); ap.add_argument("--nhay", type=float, default=1.3)
    ap.add_argument("--bat-dau", type=float, default=0.0)
    a = ap.parse_args()
    can("ffmpeg"); can("ffprobe")
    if a.lenh == "dung": dung(a.vao, a.ra, a.kt, a.fps)
    elif a.lenh == "khoang-lang": khoang_lang(a.vao, a.ra, a.nguong, a.toi_thieu, a.dem)
    elif a.lenh == "beat": beat(a.vao, a.ra, a.nhay)
    elif a.lenh == "khop-beat": khop_beat(a.vao, a.vao2, a.ra, a.bat_dau)
    else: edl(a.vao, a.ra, a.fps or 30)


if __name__ == "__main__":
    main()
