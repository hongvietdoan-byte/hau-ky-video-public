#!/usr/bin/env python3
"""Áp một CÔNG THỨC (từ phan_tich_mau.py) lên footage mới: dựng lại đúng nhịp cắt, chớp trắng/đen, hoà tan,
zoom trong shot, cắt trúng beat của nhạc mới, khớp tông màu theo clip mẫu, mix nhạc theo loudness mẫu.

Cần ffmpeg/ffprobe + numpy.
  python ap_mau.py cong_thuc.json --nguon footage/ --nhac nhac_moi.mp3 --ra ban_v1.mp4
  python ap_mau.py cong_thuc.json --nguon a.mp4 b.mp4 c.mp4 --nhac nhac.mp3 --dai 30 --ra ban_v1.mp4
  python ap_mau.py cong_thuc.json --nguon footage/ --ra ban_v1.mp4 --giu-tieng-goc -6   # không nhạc, giữ tiếng gốc
Tuỳ chọn:
  --dai GIAY          độ dài bản dựng (mặc định = clip mẫu, hoặc độ dài nhạc nếu ngắn hơn)
  --keo-dan           kéo dãn cả nhịp theo --dai (mặc định: giữ nguyên độ dài shot, lặp lại nhịp phần giữa)
  --khung cat|mo      đưa footage về khung của mẫu: cắt lấp đầy (mặc định) hoặc nền mờ
  --manh-mau 0-1      mức khớp màu theo mẫu (mặc định 0.7; 0 = không khớp màu)
  --theo-thu-tu       dùng footage theo đúng thứ tự đưa vào (mặc định: chọn đoạn có độ động hợp với từng shot mẫu)
  --kt 1080x1920      đổi kích thước ra (mặc định theo mẫu)
  --giu-tieng-goc DB  giữ tiếng gốc của footage, chỉnh DB (vd -8 khi có nhạc; 0 khi không nhạc)
Đầu ra: video + <ra>_ds.json (danh sách cắt, mở lại bằng hk-cat-ghep nếu có) + <ra>_bao_cao.json.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Hỏi người dùng rồi cài: python -m pip install numpy (Windows: py -m pip install --user numpy)")
for _t in ("ffmpeg", "ffprobe"):
    if not shutil.which(_t):
        sys.exit("Không thấy ffmpeg/ffprobe. Hỏi người dùng rồi cài: Windows `winget install -e --id Gyan.FFmpeg` | "
                 "macOS `brew install ffmpeg` | Ubuntu `sudo apt install ffmpeg`.")

DUOI = (".mp4", ".mov", ".mkv", ".m4v", ".avi", ".webm", ".mxf")


def run(c):
    C.chay(c)


thoi_luong = C.thoi_luong


co_tieng = C.co_tieng


loc_duong = C.loc_duong


def beat(f):
    sr = 22050
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    if len(y) < sr:
        return []
    n, hop = 1024, 512
    so = 1 + (len(y) - n) // hop
    win = np.hanning(n).astype(np.float32)
    S = np.log1p(np.abs(np.fft.rfft(np.stack([y[i * hop:i * hop + n] * win for i in range(so)]), axis=1)))
    flux = np.concatenate([[0], np.maximum(0, np.diff(S, axis=0)).sum(1)])
    nen = np.convolve(flux, np.ones(16) / 16, mode="same")
    tg, tt = [], int(0.18 * sr / hop)
    for i in range(1, len(flux) - 1):
        if flux[i] > nen[i] * 1.3 and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1] and (not tg or i - tg[-1] >= tt):
            tg.append(i)
    return [i * hop / sr for i in tg]


def do_dong(f, buoc=0.5):
    """Độ động theo từng nửa giây của một clip (chuyển động khung)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", "fps=6,scale=64:36:flags=area", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True).stdout
    n = len(raw) // (64 * 36)
    if n < 2:
        return np.zeros(1)
    g = np.frombuffer(raw[:n * 64 * 36], np.uint8).reshape(n, 36, 64).astype(np.float32) / 255
    d = np.concatenate([[0], np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))])
    k = max(1, int(6 * buoc))
    return np.array([d[i:i + k].mean() for i in range(0, len(d), k)])


def thong_ke_mau(files_or_video, n=8):
    px = []
    for f in files_or_video:
        moc = [None]
        if not f.lower().endswith((".jpg", ".jpeg", ".png")):
            d = thoi_luong(f)
            moc = [d * (i + 0.5) / n for i in range(n)] if d > 0 else [None]
        for t in moc:
            c = ["ffmpeg", "-v", "error"] + (["-ss", f"{t:.3f}"] if t is not None else []) + \
                ["-i", f, "-frames:v", "1", "-vf", "scale=160:90:flags=area,format=rgb24", "-f", "rawvideo", "-"]
            raw = subprocess.run(c, capture_output=True).stdout
            if len(raw) == 160 * 90 * 3:
                px.append(np.frombuffer(raw, np.uint8).reshape(-1, 3))
    if not px:
        return None
    a = np.concatenate(px).astype(np.float64) / 255
    s = a.mean(1)
    a = a[(s > 0.02) & (s < 0.98)] if ((s > 0.02) & (s < 0.98)).sum() > 100 else a
    return a.mean(0), a.std(0) + 1e-6


def viet_cube(duong, gain, off, n=33):
    r = np.linspace(0, 1, n)
    with open(duong, "w", encoding="ascii") as fo:
        fo.write(f'TITLE "ap_mau"\nLUT_3D_SIZE {n}\n')
        for b in r:
            for g in r:
                for rr in r:
                    v = np.clip(np.array([rr, g, b]) * gain + off, 0, 1)
                    fo.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")


do_lufs = C.do_lufs


def chinh_loudness(f, muc, tmp):
    """loudnorm một lượt hay lệch 1-2 LU với clip ngắn: đo lại, bù gain (giới hạn đỉnh) nếu lệch quá 0,5 LU."""
    do = do_lufs(f)
    if do is None or abs(do - muc) <= 0.5:
        return
    t = os.path.join(tmp, "bu" + os.path.splitext(f)[1])
    run(["ffmpeg", "-v", "error", "-y", "-i", f, "-c:v", "copy", "-af",
         f"volume={muc - do:.2f}dB,alimiter=limit=0.89:level=false", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", t])
    shutil.move(t, f)


def mau_ass(hexm):
    h = (hexm or "#FFFFFF").lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def burn_hook(f, chu, k, W, H, font, tmp):
    """Chữ hook 3 giây đầu: nảy vào, viền đậm, vị trí theo công thức (tren/giua/duoi)."""
    vt = (k.get("vi_tri") or "tren").lower()
    canh, le = {"tren": (8, int(H * 0.16)), "giua": (5, 0), "duoi": (2, int(H * 0.28))}.get(vt, (8, int(H * 0.16)))
    co = int(min(W, H) * 0.085)
    txt = chu.upper() if k.get("in_hoa", True) else chu
    ass = os.path.join(tmp, "hook.ass")
    with open(ass, "w", encoding="utf-8-sig") as fh:
        fh.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,{font or k.get('font') or 'Arial'},{co},{mau_ass(k.get('mau'))},{mau_ass(k.get('mau_nhan'))},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{max(3, co // 12)},0,{canh},{int(W * 0.08)},{int(W * 0.08)},{le},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:03.00,Hook,,0,0,0,,{{\\fscx130\\fscy130\\t(0,150,\\fscx100\\fscy100)\\fad(0,200)}}{txt}
""")
    t = os.path.join(tmp, "hook" + os.path.splitext(f)[1])
    loc = "subtitles='" + loc_duong(ass) + "'"
    run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", loc, "-c:v", "libx264", "-crf", "16", "-preset", "medium",
         "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", t])
    shutil.move(t, f)
    print("   đã đóng chữ hook 3s đầu:", txt)


def lap_nhip(shot, dai_muc, keo_dan, dai_mau):
    """Danh sách (độ dài, chỉ số shot mẫu) phủ đúng dai_muc."""
    if keo_dan:
        he = dai_muc / dai_mau
        return [(s["dai"] * he, i) for i, s in enumerate(shot)]
    ra, t, i = [], 0.0, 0
    giua = list(range(1, len(shot))) or [0]
    while t < dai_muc - 0.05:
        k = i if i < len(shot) else giua[(i - len(shot)) % len(giua)]
        d = shot[k]["dai"]
        ra.append((min(d, dai_muc - t), k)); t += d; i += 1
    if len(ra) > 1 and ra[-1][0] < 0.25:  # đoạn cuối quá ngắn -> gộp
        d, k = ra.pop(); ra[-1] = (ra[-1][0] + d, ra[-1][1])
    return ra


def bam_beat(dai, moc, toi_thieu=0.25):
    """Dời từng điểm cắt về beat gần nhất (không đảo thứ tự, shot không ngắn hơn toi_thieu)."""
    cat, t = [], 0.0
    for d in dai[:-1]:
        t += d
        cat.append(t)
    tong = sum(dai)
    moi, truoc = [], 0.0
    for c in cat:
        gan = [b for b in moc if b > truoc + toi_thieu and b < tong - toi_thieu]
        b = min(gan, key=lambda x: abs(x - c)) if gan else c
        if abs(b - c) > 0.35:  # beat xa quá thì giữ nhịp gốc
            b = c
        if b <= truoc + toi_thieu:
            b = c if c > truoc + toi_thieu else truoc + toi_thieu
        moi.append(b); truoc = b
    bien = [0.0] + moi + [tong]
    return [bien[i + 1] - bien[i] for i in range(len(bien) - 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cong_thuc")
    ap.add_argument("--nguon", nargs="+", required=True)
    ap.add_argument("--nhac")
    ap.add_argument("--ra", required=True)
    ap.add_argument("--dai", type=float)
    ap.add_argument("--keo-dan", action="store_true")
    ap.add_argument("--khung", choices=["cat", "mo"], default="cat")
    ap.add_argument("--manh-mau", type=float, default=0.7)
    ap.add_argument("--theo-thu-tu", action="store_true")
    ap.add_argument("--kt")
    ap.add_argument("--giu-tieng-goc", type=float)
    ap.add_argument("--fps", type=float)
    ap.add_argument("--hook-chu", help="chữ hook hiện 3 giây đầu (vị trí/màu lấy từ phần 'chu' của công thức)")
    ap.add_argument("--font", default=None, help="tên font cho chữ hook (mặc định theo công thức, hoặc Arial)")
    a = ap.parse_args()

    with open(a.cong_thuc, encoding="utf-8") as fh:
        ct = json.load(fh)
    goc_ct = os.path.dirname(os.path.abspath(a.cong_thuc))
    shot = ct["shot"]
    if not shot:
        sys.exit("Công thức không có shot nào.")
    W, H = map(int, (a.kt or ct.get("kt", "1080x1920")).split("x"))
    fps = a.fps or min(60.0, float(ct.get("fps", 30)))
    nguon = []
    for p in a.nguon:
        if os.path.isdir(p):
            nguon += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith(DUOI))
        else:
            nguon.append(p)
    nguon = [f for f in nguon if thoi_luong(f) > 0.3]
    if not nguon:
        sys.exit("Không có footage dùng được trong --nguon.")
    gt = ct.get("giu_va_thay") or {}
    giu_mau = set(gt.get("giu") or ("nhip_cat", "cat_theo_beat", "chuyen_canh", "zoom_rung", "tong_mau", "loudness", "kieu_chu"))
    bo = [x for x in ("nhip_cat", "cat_theo_beat", "chuyen_canh", "zoom_rung", "tong_mau", "loudness") if x not in giu_mau]
    if bo:
        print("Không giữ theo mẫu (bảng giữ và thay): " + ", ".join(bo))
    if "nhip_cat" not in giu_mau:  # chia đều theo độ dài trung bình của mẫu thay vì lặp đúng nhịp từng shot
        tb = float(ct.get("nhip", {}).get("dai_tb") or 1.5)
        shot = [dict(s, dai=tb) for s in shot]
    dai_mau = float(ct["dai"])
    dai_muc = a.dai or dai_mau
    if a.nhac:
        dn = thoi_luong(a.nhac)
        if dn and dn < dai_muc:
            print(f"Nhạc chỉ dài {dn:.1f}s -> bản dựng {dn:.1f}s")
            dai_muc = dn
    ke = lap_nhip(shot, dai_muc, a.keo_dan, dai_mau)
    dai = [d for d, _ in ke]
    moc = beat(a.nhac) if a.nhac else []
    trung_mau = ct.get("nhip", {}).get("cat_trung_beat")
    if moc and "cat_theo_beat" in giu_mau and (trung_mau is None or trung_mau >= 0.4):
        dai = bam_beat(dai, moc)
    # đưa điểm cắt (cộng dồn) về khung nguyên để hình/tiếng khớp mà không trôi khỏi beat
    moc_khung = [0] + [round(x * fps) for x in np.cumsum(dai)[:-1]] + [round(dai_muc * fps)]
    nk = [max(2, moc_khung[i + 1] - moc_khung[i]) for i in range(len(dai))]

    # chọn đoạn nguồn cho từng shot
    dong = {f: do_dong(f) for f in nguon}
    da_dung = {f: [] for f in nguon}
    tat_ca_dong = np.concatenate([v for v in dong.values()])
    ref_dong = np.array([shot[k].get("chuyen_dong", 0) for _, k in ke])
    hang_ref = (np.argsort(np.argsort(ref_dong)) / max(1, len(ref_dong) - 1)) if len(ref_dong) > 1 else np.array([0.5])
    chon, truoc, con_tro = [], None, {f: 0.0 for f in nguon}
    for idx, n in enumerate(nk):
        d = n / fps
        if a.theo_thu_tu:
            f = nguon[idx % len(nguon)]
            vao = con_tro[f]
            if vao + d > thoi_luong(f):
                vao = 0.0
            con_tro[f] = vao + d
            chon.append((f, vao, d)); continue
        tot, best = 1e9, None
        for f in nguon:
            L = thoi_luong(f)
            v = dong[f]
            for s in np.arange(0, max(0.001, L - d - 0.05), 0.5):
                if any(s < e + 0.2 and s + d > b - 0.2 for b, e in da_dung[f]):
                    continue
                i0, i1 = int(s / 0.5), max(int(s / 0.5) + 1, int((s + d) / 0.5))
                m = float(v[i0:i1].mean()) if i0 < len(v) else 0.0
                pct = float((tat_ca_dong < m).mean())
                diem = abs(pct - hang_ref[idx]) + (0.3 if f == truoc else 0) + s / max(L, 1) * 0.05
                if diem < tot:
                    tot, best = diem, (f, float(s), d)
        if best is None:  # hết đoạn mới -> dùng lại, chọn chỗ ít dùng
            f = nguon[idx % len(nguon)]
            best = (f, max(0.0, min(thoi_luong(f) - d - 0.05, (idx * 1.7) % max(0.1, thoi_luong(f) - d))), d)
            print(f"!! hết đoạn chưa dùng cho shot {idx + 1}, dùng lại {os.path.basename(f)}")
        chon.append(best); truoc = best[0]
        da_dung[best[0]].append((best[1], best[1] + d))

    tmp = tempfile.mkdtemp(prefix="apmau_")
    # khớp màu theo khung mẫu
    lut = {}
    if a.manh_mau > 0 and "tong_mau" in giu_mau:
        km = os.path.join(goc_ct, ct.get("mau_sac", {}).get("khung_mau", ""))
        anh = sorted(glob.glob(os.path.join(km, "*.jpg"))) if os.path.isdir(km) else []
        tk_mau = thong_ke_mau(anh, 1) if anh else None
        if tk_mau is None:
            print("!! Không thấy khung mẫu (thư mục *_khung) -> bỏ khớp màu")
        else:
            mm, sm = tk_mau
            for f in nguon:
                tk = thong_ke_mau([f])
                if tk is None:
                    continue
                ms, ss = tk
                gain = np.clip(sm / ss, 0.6, 1.6)
                off = mm - gain * ms
                gain = 1 + (gain - 1) * a.manh_mau
                off = off * a.manh_mau
                p = os.path.join(tmp, f"lut{len(lut)}.cube")
                viet_cube(p, gain, off)
                lut[f] = p

    # sự kiện chuyển cảnh theo shot mẫu (chớp/hoà tan ở đầu shot)
    su_kien = {}
    for x in (ct.get("chuyen_canh", {}).get("chi_tiet", []) if "chuyen_canh" in giu_mau else []):
        for k, s in enumerate(shot):
            if abs(s["bat_dau"] - x["t"]) < 0.08:
                su_kien[k] = x
    khuc, ds = [], []
    giu = a.giu_tieng_goc is not None or not a.nhac
    for idx, ((f, vao, d), (_, k)) in enumerate(zip(chon, ke)):
        n = nk[idx]
        s = shot[k]
        if a.khung == "cat":
            vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
        else:
            vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3[nen];"
                  f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[tr];[nen][tr]overlay=(W-w)/2:(H-h)/2")
        vf += f",setsar=1,fps={fps}"
        z = float(s.get("zoom", 1.0)) if "zoom_rung" in giu_mau else 1.0
        if abs(z - 1) > 0.03:
            if z > 1:
                zexp = f"1+{z - 1:.4f}*on/{n}"
            else:
                Z = 1 / z
                zexp = f"{Z:.4f}-{Z - 1:.4f}*on/{n}"
            vf += (f",scale={2 * W}:{2 * H}:flags=lanczos,zoompan=z='{zexp}':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'"
                   f":s={W}x{H}:fps={fps}")
        if f in lut:
            vf += f",lut3d='{loc_duong(lut[f])}'"
        sk = su_kien.get(k) if idx < len(shot) else None
        chuyen = "cat"
        if sk and sk["loai"] in ("chop-trang", "chop-den"):
            mau = "white" if sk["loai"] == "chop-trang" else "black"
            vf += f",fade=t=in:st=0:d={max(0.06, min(sk['dai'], d / 3)):.3f}:color={mau}"
            chuyen = "trang" if mau == "white" else "den"
        elif sk and sk["loai"] == "hoa-tan" and idx > 0:
            chuyen = "mo"
        vf += f",trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv420p"
        out = os.path.join(tmp, f"k{idx:03d}.mov")
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{vao:.3f}", "-t", f"{d + 0.5:.3f}", "-i", f]
        if giu and co_tieng(f):
            cmd += ["-map", "0:v:0", "-map", "0:a:0", "-af",
                    f"aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={n / fps:.6f}"]
        else:
            cmd += ["-f", "lavfi", "-t", f"{n / fps:.6f}", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v:0", "-map", "1:a"]
        cmd += ["-filter:v", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-c:a", "pcm_s16le", out]
        run(cmd)
        khuc.append((out, chuyen))
        ds.append({"file": os.path.abspath(f), "vao": round(vao, 3), "ra": round(vao + d, 3), "chuyen": chuyen,
                   **({"lut": lut[f]} if f in lut else {}), "_shot_mau": k + 1, "_zoom": z})
        print(f"  shot {idx + 1:>2}: {os.path.basename(f)} {vao:6.2f}s +{n / fps:.2f}s  (giống shot mẫu {k + 1}, zoom {z}, {chuyen})")

    hinh = os.path.join(tmp, "hinh.mp4")
    co_mo = any(c == "mo" for _, c in khuc[1:])
    enc_tg = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le"]
    if not co_mo:
        ls = os.path.join(tmp, "ls.txt")
        with open(ls, "w", encoding="utf-8") as fh:
            fh.writelines(f"file '{k.replace(os.sep, '/')}'\n" for k, _ in khuc)
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", ls] + enc_tg + [hinh.replace(".mp4", ".mov")])
    else:
        inp, fc, v, au, t = [], [], "[0:v]", "[0:a]", nk[0] / fps
        for k, _ in khuc:
            inp += ["-i", k]
        for i in range(1, len(khuc)):
            dc = min(0.3, nk[i - 1] / fps / 2, nk[i] / fps / 2) if khuc[i][1] == "mo" else 1 / fps
            off = t - dc
            fc.append(f"{v}[{i}:v]xfade=transition=fade:duration={dc:.3f}:offset={off:.3f}[v{i}]")
            fc.append(f"{au}[{i}:a]acrossfade=d={dc:.3f}[a{i}]")
            v, au, t = f"[v{i}]", f"[a{i}]", off + nk[i] / fps
        n_all = round(t * fps)
        fc.append(f"{v}trim=end_frame={n_all},setpts=PTS-STARTPTS[vf]")
        fc.append(f"{au}apad,atrim=duration={n_all / fps:.6f}[af]")
        run(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(fc), "-map", "[vf]", "-map", "[af]"]
            + enc_tg + [hinh.replace(".mp4", ".mov")])
    hinh = hinh.replace(".mp4", ".mov")
    tong = thoi_luong(hinh)
    lufs = (ct.get("am_thanh", {}).get("lufs") or -14) if "loudness" in giu_mau else -14
    lufs = max(-14.0, min(-9.0, float(lufs)))  # MXH: không nhỏ hơn -14 LUFS, không quá -9
    enc = ["-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart"]
    if a.nhac:
        tron = f"[1:a]atrim=0:{tong:.3f},afade=t=out:st={max(0, tong - 0.6):.3f}:d=0.6[n]"
        if a.giu_tieng_goc is not None:
            tron += f";[0:a]volume={a.giu_tieng_goc}dB[g];[n][g]amix=inputs=2:duration=first:normalize=0[m]"
        else:
            tron += ";[n]anull[m]"
        tron += f";[m]loudnorm=I={lufs}:TP=-1.0:LRA=11,aresample=48000,apad,atrim=duration={tong:.6f}[ra]"
        run(["ffmpeg", "-v", "error", "-y", "-i", hinh, "-i", a.nhac, "-filter_complex", tron, "-map", "0:v", "-map", "[ra]"]
            + enc + [a.ra])
    else:
        vol = a.giu_tieng_goc or 0
        run(["ffmpeg", "-v", "error", "-y", "-i", hinh, "-af",
             f"volume={vol}dB,loudnorm=I={lufs}:TP=-1.0:LRA=11,aresample=48000,apad,atrim=duration={tong:.6f}",
             "-map", "0:v", "-map", "0:a"] + enc + [a.ra])
    chinh_loudness(a.ra, lufs, tmp)
    if a.hook_chu:
        burn_hook(a.ra, a.hook_chu, ct.get("chu", {}), W, H, a.font, tmp)
    goc = os.path.splitext(a.ra)[0]
    with open(goc + "_ds.json", "w", encoding="utf-8") as fh:
        json.dump({"kt": f"{W}x{H}", "fps": fps, "doan": ds}, fh, ensure_ascii=False, indent=1)
    # báo cáo so với mẫu
    cat_ra = np.cumsum([n / fps for n in nk])[:-1]
    trung = round(float(np.mean([min(abs(np.array(moc) - c)) <= 0.07 for c in cat_ra])), 2) if moc and len(cat_ra) else None
    bc = {"mau": {"so_shot": len(shot), "dai_tb": ct["nhip"]["dai_tb"], "cat_trung_beat": trung_mau, "dai": dai_mau},
          "ban_dung": {"so_shot": len(nk), "dai_tb": round(float(np.mean([n / fps for n in nk])), 3),
                       "cat_trung_beat": trung, "dai": round(thoi_luong(a.ra), 3), "lufs_muc_tieu": lufs},
          "chua_lam": "Chữ/phụ đề/hook theo phần 'chu' của công thức — làm bằng skill phụ đề/hiệu ứng chữ, xem SKILL.md.",
          "giu_theo_mau": sorted(giu_mau), "vi_sao": gt.get("vi_sao") or {}, "can_soat": gt.get("can_soat") or []}
    with open(goc + "_bao_cao.json", "w", encoding="utf-8") as fh:
        json.dump(bc, fh, ensure_ascii=False, indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"-> {a.ra} ({bc['ban_dung']['dai']}s, {len(nk)} shot, cắt trúng beat {trung}; mẫu {trung_mau}) "
          f"| danh sách cắt {goc}_ds.json | báo cáo {goc}_bao_cao.json")
    if bc["can_soat"]:
        print("Soát bản dựng theo bảng giữ và thay:")
        for x in bc["can_soat"]:
            print("  - " + x)


if __name__ == "__main__":
    main()
