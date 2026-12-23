#!/usr/bin/env python3
"""Cổng soát tự động trước khi gửi bản cho người duyệt. Chỉ đọc file, ghi báo cáo .md + ảnh lưới.

Kiểm: kích thước, fps, thời lượng hình = tiếng, loudness & true peak, khung đen, hình đứng (freeze),
khoảng im lặng dài, dung lượng, (tuỳ chọn) alpha ở đầu/cuối.
  python cong_soat.py ban_v3.mp4                                   # mốc mặc định
  python cong_soat.py ban_v3.mp4 --kt 1080x1920 --fps 30 --lufs -14 --toi-da-mb 50
  python cong_soat.py chuyen_canh.mov --alpha-cuoi 1.0             # yêu cầu >=1s trong suốt ở cuối
  python cong_soat.py ban.mp4 --cho-phep-den 0,0.5                 # cho phép đen ở các khoảng đã định (giây)
Mã thoát: 0 = ĐẠT, 1 = CÓ LỖI. Báo cáo: <ten>_soat.md, ảnh: <ten>_luoi.jpg
"""
import argparse, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)


def can(t):
    C.can(t)


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--kt"); ap.add_argument("--fps", type=float)
    ap.add_argument("--lufs", type=float, help="mặc định brand.json am_thanh.lufs, không có thì -14")
    ap.add_argument("--sai-lufs", type=float, default=1.0)
    ap.add_argument("--tp", type=float, help="mặc định brand.json am_thanh.true_peak, không có thì -1.0")
    ap.add_argument("--khong-brand", action="store_true")
    ap.add_argument("--toi-da-mb", type=float)
    ap.add_argument("--im-toi-da", type=float, default=2.0, help="khoảng im lặng dài hơn (giây) bị báo")
    ap.add_argument("--den-toi-da", type=float, default=0.3, help="đoạn đen dài hơn (giây) bị báo")
    ap.add_argument("--dung-toi-da", type=float, default=2.0, help="hình đứng dài hơn (giây) bị báo")
    ap.add_argument("--cho-phep-den", help="danh sách khoảng cho phép đen: a,b;c,d")
    ap.add_argument("--alpha-cuoi", type=float, help="yêu cầu số giây trong suốt hoàn toàn ở cuối")
    a = ap.parse_args()
    if a.lufs is None or a.tp is None:
        _, b = (None, {}) if a.khong_brand else C.brand_cho(a.file, muc="am_thanh")
        a.lufs = a.lufs if a.lufs is not None else float(b.get("lufs", -14))
        a.tp = a.tp if a.tp is not None else float(b.get("true_peak", -1.0))
    can("ffmpeg"); can("ffprobe")
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,duration,sample_rate,channels:format=duration,size",
        "-of", "json", a.file]))
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    au = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    n, m = v["r_frame_rate"].split("/"); fps = float(n) / float(m)
    dur = float(d["format"]["duration"]); mb = int(d["format"]["size"]) / 1048576
    loi, ghi = [], []
    ghi.append(f"- Hình: {v['width']}x{v['height']} {fps:.3f} fps {v['codec_name']} {v.get('pix_fmt')}, {dur:.2f}s, {mb:.1f} MB")
    if a.kt and f"{v['width']}x{v['height']}" != a.kt: loi.append(f"Kích thước {v['width']}x{v['height']} ≠ {a.kt}")
    if a.fps and abs(fps - a.fps) > 0.01: loi.append(f"fps {fps:.3f} ≠ {a.fps}")
    if a.toi_da_mb and mb > a.toi_da_mb: loi.append(f"Dung lượng {mb:.1f} MB > {a.toi_da_mb} MB")
    if au:
        vd = float(v.get("duration") or dur); ad = float(au.get("duration") or dur)
        ghi.append(f"- Tiếng: {au['codec_name']} {au.get('sample_rate')} Hz {au.get('channels')} kênh, {ad:.2f}s")
        if abs(vd - ad) > 1.5 / fps: loi.append(f"Hình {vd:.3f}s và tiếng {ad:.3f}s lệch {abs(vd-ad)*1000:.0f} ms")
        e = ff(["-i", a.file, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"])
        j = json.loads(re.findall(r"\{[^{}]*\}", e, re.S)[-1])
        I, TP = float(j["input_i"]), float(j["input_tp"])
        ghi.append(f"- Loudness: {I:.1f} LUFS, true peak {TP:.1f} dBTP (mục tiêu {a.lufs} ±{a.sai_lufs}, TP ≤ {a.tp})")
        if abs(I - a.lufs) > a.sai_lufs: loi.append(f"Loudness {I:.1f} LUFS lệch mục tiêu {a.lufs}")
        if TP > a.tp: loi.append(f"True peak {TP:.1f} dBTP > {a.tp}")
        e = ff(["-i", a.file, "-vn", "-af", f"silencedetect=n=-50dB:d={a.im_toi_da}", "-f", "null", "-"])
        im = re.findall(r"silence_start: ([\d.]+)", e)
        if im: loi.append("Im lặng dài tại: " + ", ".join(f"{float(x):.1f}s" for x in im[:8]))
    else:
        ghi.append("- Không có tiếng")
    cho = [tuple(map(float, x.split(","))) for x in a.cho_phep_den.split(";")] if a.cho_phep_den else []
    co_alpha = any(k in (v.get("pix_fmt") or "") for k in ("yuva", "rgba", "bgra", "argb", "gbrap"))
    if co_alpha:  # vùng trong suốt hiện như đen -> chỉ soát đen trên phần đục, bỏ qua đoạn alpha cuối
        cho.append((max(0, dur - (a.alpha_cuoi or 0) - 0.5), dur + 1))
    e = ff(["-i", a.file, "-an", "-vf", f"blackdetect=d={a.den_toi_da}:pix_th=0.06,freezedetect=n=0.002:d={a.dung_toi_da}", "-f", "null", "-"])
    for s, t in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e):
        s, t = float(s), float(t)
        if not any(x - 0.05 <= s and t <= y + 0.05 for x, y in cho):
            loi.append(f"Khung đen {s:.2f}-{t:.2f}s")
    for s in re.findall(r"freeze_start: ([\d.]+)", e):
        loi.append(f"Hình đứng từ {float(s):.2f}s (>{a.dung_toi_da}s)")
    if a.alpha_cuoi is not None:
        if not co_alpha:
            loi.append("Yêu cầu alpha nhưng file không có kênh trong suốt")
        else:
            ss = max(0, dur - a.alpha_cuoi)
            e = ff(["-ss", f"{ss:.3f}", "-i", a.file, "-vf", "alphaextract,signalstats,metadata=print:key=lavfi.signalstats.YMAX", "-f", "null", "-"])
            mx = [float(x) for x in re.findall(r"YMAX=([\d.]+)", e)]
            if not mx or max(mx) > 2:
                loi.append(f"{a.alpha_cuoi}s cuối chưa trong suốt hoàn toàn")
            else:
                ghi.append(f"- Alpha: {a.alpha_cuoi}s cuối trong suốt hoàn toàn")
    goc = os.path.splitext(a.file)[0]
    buoc = max(dur / 16, 0.04)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.file, "-vf",
                    f"fps=1/{buoc:.4f},scale=360:-2,drawtext=text='%{{pts\\:hms}}':x=8:y=8:fontcolor=yellow:fontsize=20:box=1:boxcolor=black@0.6,tile=4x4",
                    "-frames:v", "1", goc + "_luoi.jpg"], capture_output=True)
    if not os.path.exists(goc + "_luoi.jpg"):  # máy thiếu font cho drawtext -> lưới không có mốc giờ
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.file, "-vf", f"fps=1/{buoc:.4f},scale=360:-2,tile=4x4",
                        "-frames:v", "1", goc + "_luoi.jpg"])
    C.ban_nho(goc + "_luoi.jpg")
    kq = "ĐẠT" if not loi else f"CÓ {len(loi)} LỖI"
    bc = [f"# Soát tự động: {os.path.basename(a.file)} — {kq}", ""] + ghi + [""]
    bc += (["## Lỗi"] + [f"- {x}" for x in loi] + [""]) if loi else []
    bc += [f"Ảnh lưới: {os.path.basename(goc)}_luoi.jpg (Claude soát bằng bản nhỏ _luoi_nho.jpg: bố cục, chữ cắt mép, logo, lỗi hình)"]
    with open(goc + "_soat.md", "w", encoding="utf-8") as fh: fh.write("\n".join(bc) + "\n")
    print("\n".join(bc))
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
