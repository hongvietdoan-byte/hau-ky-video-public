#!/usr/bin/env python3
"""Cắt ghép video tự động từ một danh sách cắt (JSON).

  python cat_ghep.py dung ds.json --ra ban_dung.mp4 [--kt 1920x1080 --fps 30] [--ca-moi]
      (đoạn đã xử lý và đoạn nối lưu ở .cat_tam/ cạnh ds.json: sửa một đoạn chỉ xử lý và mã hoá lại đoạn đó
       cùng chuyển cảnh kề nó, rồi ghép không mã hoá lại)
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
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

XF = {"mo": "fade", "den": "fadeblack", "trang": "fadewhite", "truot-trai": "slideleft", "truot-phai": "slideright",
      "phong": "zoomin"}


loc_duong = C.loc_duong


def can(t):
    C.can(t)


def run(c):
    C.chay(c)


co_tieng = C.co_tieng


def dau_file(p):
    """Dấu nhanh của một file: tên, cỡ, thời điểm sửa (đổi file là đổi dấu)."""
    try:
        st = os.stat(p)
        return f"{os.path.abspath(p)}|{st.st_size}|{int(st.st_mtime)}"
    except OSError:
        return f"{p}|thieu"


def dung(ds_path, ra, kt=None, fps=None, ca_moi=False):
    """Dựng từ danh sách cắt. Mỗi đoạn đã xử lý (cắt, đổi cỡ, LUT, tốc độ) được lưu trong .cat_tam/ cạnh ds.json:
    đoạn không đổi thì lấy lại, sửa một đoạn chỉ xử lý lại đoạn đó. ca_moi=True: xử lý lại tất cả."""
    import hashlib
    with open(ds_path, encoding="utf-8") as fh:
        ds = json.load(fh)
    goc = os.path.dirname(os.path.abspath(ds_path))
    w, h = map(int, (kt or ds.get("kt", "1920x1080")).split("x"))
    fps = str(fps or ds.get("fps", 30))
    tmp = tempfile.mkdtemp(prefix="cat_")
    luu = os.path.join(goc, ".cat_tam")
    os.makedirs(luu, exist_ok=True)
    with open(os.path.abspath(__file__), "rb") as fh:
        ban = hashlib.sha256(fh.read()).hexdigest()[:12]
    khuc, dai = [], []
    dung_lai = 0
    for i, d in enumerate(ds["doan"]):
        f = d["file"] if os.path.isabs(d["file"]) else os.path.join(goc, d["file"])
        lut_p = (d["lut"] if os.path.isabs(d["lut"]) else os.path.join(goc, d["lut"])) if d.get("lut") else ""
        khoa = json.dumps({k: d.get(k) for k in ("vao", "ra", "toc", "lut", "loc", "db")}, sort_keys=True)
        ma = hashlib.sha256(f"{ban}|{w}x{h}|{fps}|{dau_file(f)}|{dau_file(lut_p) if lut_p else ''}|{khoa}".encode()).hexdigest()[:20]
        da_luu = os.path.join(luu, ma + ".mov")
        if os.path.isfile(da_luu) and not ca_moi:
            khuc.append(da_luu)
            that = thoi_luong(da_luu)
            n_khung = max(1, round((float(d["ra"]) - float(d["vao"])) / float(d.get("toc", 1.0)) * float(fps)))
            dai.append(that or n_khung / float(fps))
            dung_lai += 1
            continue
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
        tam_mov = out.replace(".mp4", ".mov")
        run(cmd + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", tam_mov])
        shutil.move(tam_mov, da_luu)  # lưu để lần sau dùng lại
        khuc.append(da_luu)
        that = thoi_luong(khuc[-1])  # độ dài thật (đoạn xin vượt cuối clip sẽ ngắn hơn)
        ly_thuyet = dur
        if that and that < ly_thuyet - 0.1:
            print(f"!! đoạn {i + 1} ({d['file']}): chỉ có {that:.2f}s thay vì {ly_thuyet:.2f}s (ra vượt cuối clip?)")
        dai.append(that or ly_thuyet)
    cac_doan_noi = _noi_theo_doan(ds, khuc, dai, fps, tmp, ra, luu, ban, ca_moi)
    shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(luu, "_dang_dung.json"), "w", encoding="utf-8") as fh:
        json.dump([os.path.basename(k) for k in khuc] + cac_doan_noi, fh)
    print(f"Đã dựng {ra}: {len(khuc)} đoạn (dùng lại {dung_lai}, xử lý mới {len(khuc) - dung_lai}), ~{thoi_luong(ra) or sum(dai):.2f}s")


ENC_NOI = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-g", "250", "-bf", "2"]


def dem_khung(f):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip()
    return int(o) if o.isdigit() else -1


def _vao_khung(f, a, fps):
    """Tham số đọc file từ khung a (chính xác tới khung: tua tới trước khung a nửa khung rồi bỏ khung thừa)."""
    return (["-ss", "%.6f" % ((a - 0.5) / float(fps))] if a > 0 else []) + ["-i", f]


def _noi_theo_doan(ds, khuc, dai, fps, tmp, ra, luu, ban, ca_moi):
    """Nối theo từng đoạn: thân mỗi clip và mỗi chuyển cảnh mã hoá thành một đoạn H.264 riêng (lưu ở .cat_tam/noi/),
    rồi ghép không mã hoá lại. Sửa một clip thì chỉ thân clip đó và các chuyển cảnh kề nó phải mã hoá lại.
    Tiếng làm một lượt cho cả video (nhẹ)."""
    import hashlib
    from concurrent.futures import ThreadPoolExecutor
    fr = float(fps)
    n_doan = len(khuc)
    N = [max(1, round(x * fr)) for x in dai]
    D = [0] * (n_doan + 1)  # D[i] = số khung chuyển cảnh VÀO clip i (0 = cắt thẳng)
    for i in range(1, n_doan):
        d = ds["doan"][i]
        if d.get("chuyen", "cat") != "cat":
            D[i] = max(1, round(float(d.get("dai_chuyen", 0.3)) * fr))
            D[i] = min(D[i], N[i - 1] // 2, N[i] // 2)
    thu = os.path.join(luu, "noi")
    os.makedirs(thu, exist_ok=True)
    viec = []  # (loại, khoá, đường dẫn, số khung, lệnh)

    def them(loai, khoa, so_khung, lenh_fn):
        ma = hashlib.sha256((ban + "|" + json.dumps(ENC_NOI) + "|" + khoa).encode()).hexdigest()[:20]
        p = os.path.join(thu, ma + ".mp4")
        viec.append((loai, p, so_khung, lenh_fn))

    for i in range(n_doan):
        if i > 0 and D[i] > 0:  # chuyển cảnh từ clip i-1 sang clip i
            a0, k = N[i - 1] - D[i], D[i]
            kieu = XF.get(ds["doan"][i].get("chuyen"), "fade")
            A, B = khuc[i - 1], khuc[i]
            def lenh_cc(out, A=A, B=B, a0=a0, k=k, kieu=kieu):
                return (["ffmpeg", "-v", "error", "-y"] + _vao_khung(A, a0, fps) + ["-i", B, "-filter_complex",
                        f"[0:v]trim=end_frame={k},setpts=PTS-STARTPTS[a];[1:v]trim=end_frame={k},setpts=PTS-STARTPTS[b];"
                        f"[a][b]xfade=transition={kieu}:duration={k / fr:.6f}:offset=0,trim=end_frame={k},setpts=PTS-STARTPTS[v]",
                        "-map", "[v]", "-an", "-r", fps] + ENC_NOI + [out])
            them("chuyen", f"cc|{os.path.basename(A)}|{os.path.basename(B)}|{a0}|{k}|{kieu}|{fps}", k, lenh_cc)
        b0, b1 = D[i], N[i] - D[i + 1]
        if b1 > b0:
            f = khuc[i]
            def lenh_than(out, f=f, b0=b0, b1=b1):
                return (["ffmpeg", "-v", "error", "-y"] + _vao_khung(f, b0, fps) +
                        ["-vf", f"trim=end_frame={b1 - b0},setpts=PTS-STARTPTS", "-an", "-r", fps, "-frames:v", str(b1 - b0)] + ENC_NOI + [out])
            them("than", f"than|{os.path.basename(f)}|{b0}|{b1}|{fps}", b1 - b0, lenh_than)
    thieu = [v for v in viec if ca_moi or not os.path.isfile(v[1])]

    def lam(v):
        loai, p, k, fn = v
        tam = p + ".dang.mp4"
        run(fn(tam))
        if dem_khung(tam) != k:  # sai số khung: không lưu đoạn hỏng
            os.remove(tam)
            raise RuntimeError(f"đoạn nối {os.path.basename(p)} sai số khung")
        os.replace(tam, p)

    if thieu:
        with ThreadPoolExecutor(max_workers=max(1, min(4, (os.cpu_count() or 2) - 1, len(thieu)))) as ex:
            list(ex.map(lam, thieu))
    print(f"  nối: {len(viec)} đoạn hình, dùng lại {len(viec) - len(thieu)}, mã hoá mới {len(thieu)}")
    tong = sum(v[2] for v in viec)
    ls = os.path.join(tmp, "noi.txt")
    with open(ls, "w", encoding="utf-8") as fh:
        fh.writelines(f"file '{v[1].replace(os.sep, '/')}'\n" for v in viec)
    hinh = os.path.join(tmp, "hinh.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", ls, "-c", "copy", hinh])
    if dem_khung(hinh) != tong:
        raise RuntimeError(f"nối ra {dem_khung(hinh)} khung, cần {tong}: chạy lại với --ca-moi")
    # tiếng: một lượt cho cả video, chuyển cảnh thì hoà tiếng, cắt thẳng thì nối
    inp, fc = [], []
    for k in khuc:
        inp += ["-i", k]
    for i in range(n_doan):
        fc.append(f"[{i}:a]atrim=end_sample={round(N[i] / fr * 48000)},asetpts=PTS-STARTPTS[s{i}]")
    cur = "[s0]"
    for i in range(1, n_doan):
        if D[i] > 0:
            fc.append(f"{cur}[s{i}]acrossfade=d={D[i] / fr:.6f}:c1=tri:c2=tri[m{i}]")
        else:
            fc.append(f"{cur}[s{i}]concat=n=2:v=0:a=1[m{i}]")
        cur = f"[m{i}]"
    fc.append(f"{cur}apad,atrim=duration={tong / fr:.6f}[afin]")
    tieng = os.path.join(tmp, "tieng.m4a")
    run(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(fc), "-map", "[afin]", "-c:a", "aac", "-b:a", "256k", tieng])
    run(["ffmpeg", "-v", "error", "-y", "-i", hinh, "-i", tieng, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", ra])
    return ["noi/" + os.path.basename(v[1]) for v in viec]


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


thoi_luong = C.thoi_luong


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
    ap.add_argument("--ca-moi", action="store_true", help="dung: xử lý lại mọi đoạn, không dùng bản đã lưu trong .cat_tam/")
    a = ap.parse_args()
    can("ffmpeg"); can("ffprobe")
    if a.lenh == "dung": dung(a.vao, a.ra, a.kt, a.fps, a.ca_moi)
    elif a.lenh == "khoang-lang": khoang_lang(a.vao, a.ra, a.nguong, a.toi_thieu, a.dem)
    elif a.lenh == "beat": beat(a.vao, a.ra, a.nhay)
    elif a.lenh == "khop-beat": khop_beat(a.vao, a.vao2, a.ra, a.bat_dau)
    else: edl(a.vao, a.ra, a.fps or 30)


if __name__ == "__main__":
    main()
