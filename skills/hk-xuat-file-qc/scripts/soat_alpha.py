#!/usr/bin/env python3
"""Soát kênh alpha của file MOV/ProRes 4444 theo TỪNG KHUNG.

Lỗi hay gặp: file có alpha đúng định dạng nhưng chỉ trong suốt vài khung cuối rồi hết clip
-> người xem thấy "nền vẫn đen". Phải đo alpha từng khung, không chỉ nhìn ffprobe pix_fmt.

Cách chạy (Windows: py -X utf8 ...):
  python soat_alpha.py <file.mov> [--cuoi 2.0 | --tu 88 --den 90] [--anh soat.png]
In ra mỗi khung: thời điểm, alpha min/max (0-1), % điểm ảnh trong suốt.
--anh: lưu ảnh ghép thử lên nền xanh lá (dễ thấy chỗ trong suốt) dạng lưới.
Cần ffmpeg/ffprobe trong PATH và numpy.
"""
import argparse, json, subprocess, sys
import shutil, sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)
try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Cài (sau khi người dùng đồng ý): python -m pip install numpy")
for _t in ("ffmpeg", "ffprobe"):
    if not shutil.which(_t):
        sys.exit(f"Không thấy {_t} (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg).")


def probe(f):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height,pix_fmt,r_frame_rate,duration:format=duration", "-of", "json", f])
    d = json.loads(o)
    s = d["streams"][0]
    n, m = s["r_frame_rate"].split("/")
    dur = float(s.get("duration") or d["format"]["duration"])
    return int(s["width"]), int(s["height"]), s["pix_fmt"], float(n) / float(m), dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--cuoi", type=float, help="soát N giây cuối (mặc định 2)")
    ap.add_argument("--tu", type=float)
    ap.add_argument("--den", type=float)
    ap.add_argument("--anh", help="lưu ảnh lưới ghép lên nền xanh lá")
    ap.add_argument("--nguong", type=float, default=0.01, help="alpha dưới ngưỡng này coi là trong suốt (0-1)")
    a = ap.parse_args()
    w, h, pix, fps, dur = probe(a.file)
    print(f"# {a.file}: {w}x{h} {pix} {fps:.3f} fps, {dur:.3f} s")
    if not any(k in pix for k in ("yuva", "rgba", "bgra", "argb", "abgr", "gbrap", "ya8", "ya16")):
        print("!! pix_fmt " + pix + " không có alpha -> file này KHÔNG có kênh trong suốt.")
        sys.exit(2)
    tu = a.tu if a.tu is not None else max(0.0, dur - (a.cuoi or 2.0))
    den = a.den if a.den is not None else dur
    # Thu nhỏ 1/4 cho nhanh, alpha 16 bit
    sw, sh = max(2, w // 4), max(2, h // 4)
    cmd = ["ffmpeg", "-v", "error", "-ss", str(tu), "-i", a.file, "-t", str(den - tu),
           "-vf", f"alphaextract,scale={sw}:{sh},format=gray16le", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, "<u2").reshape(-1, sh, sw).astype(np.float32) / 65535.0
    # đầu của chuỗi khung trong suốt hoàn toàn ở CUỐI file (khung trong suốt lúc chữ chưa hiện ở đầu không tính)
    first_clear = None
    for i, f in enumerate(arr):
        t = tu + i / fps
        pct = (f < a.nguong).mean() * 100
        if pct >= 99.5:
            if first_clear is None:
                first_clear = t
        else:
            first_clear = None
        print(f"{i:4d} t={t:8.3f}  alpha {f.min():.3f}-{f.max():.3f}  trong_suot {pct:5.1f}%")
    het = dur - first_clear if first_clear is not None else 0.0
    moc = "%.3f s" % first_clear if first_clear is not None else "KHÔNG CÓ"
    print(f"# Bắt đầu đoạn trong suốt hoàn toàn ở cuối: {moc}"
          f" -> thời gian trong suốt ở cuối ≈ {het:.2f} s")
    if first_clear is not None and het < 0.5:
        print("!! Đoạn trong suốt cuối < 0,5 s: cảnh sau gần như không kịp lộ. Cân nhắc nối thêm đuôi trong suốt (them_duoi_trong_suot.py).")
    if a.anh:
        n = len(arr)
        cols = 5
        rows = max(1, (n + cols - 1) // cols)
        fc = (f"color=0x00c000:s={w}x{h}:r={fps}:d={den - tu}[g];[g][1:v]overlay=format=auto:shortest=1,"
              f"scale=384:-2,tile={cols}x{rows}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "nullsrc", "-ss", str(tu), "-t", str(den - tu),
                        "-i", a.file, "-filter_complex", fc, "-frames:v", "1", a.anh], check=True)
        C.ban_nho(a.anh)
        print(f"# Đã lưu ảnh soát: {a.anh}")


if __name__ == "__main__":
    main()
