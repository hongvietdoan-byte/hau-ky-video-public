#!/usr/bin/env python3
"""Tìm điểm cắt lời thoại ở chỗ NHỎ NHẤT (RMS 10 ms) trong một khoảng, thay vì cắt đúng mốc
timestamp của Whisper (mốc từ của Whisper hay lệch, cắt giữa âm tiết nghe "giật").

Chỉ cần numpy + ffmpeg.

  python quiet_cut.py giong.wav 3.20 3.65            # tìm điểm êm nhất trong [3.20, 3.65+0.12]
  python quiet_cut.py giong.wav --ds 1.2,1.5 4.0,4.4 # nhiều khoảng
In ra thời điểm (giây) nên cắt.
"""
import argparse, subprocess
import shutil, sys
try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Cài (sau khi người dùng đồng ý): python -m pip install numpy")
for _t in ("ffmpeg", "ffprobe"):
    if not shutil.which(_t):
        sys.exit(f"Không thấy {_t} (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg).")

SR = 16000


def doc(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").astype(np.float32) / 32768.0


def rms(y, frame=320, hop=160):
    n = 1 + max(0, (len(y) - frame) // hop)
    idx = np.arange(frame)[None, :] + hop * np.arange(n)[:, None]
    return np.sqrt((y[idx] ** 2).mean(axis=1) + 1e-12)


def quiet_cut(r, lo, hi):
    """Điểm êm nhất (RMS thấp nhất, bước 10 ms) trong đúng khoảng [lo, hi]."""
    a = int(lo * 100)
    b = min(len(r) - 1, int(hi * 100))
    if b <= a:
        return lo
    return (a + int(np.argmin(r[a:b + 1]))) / 100.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("lo", nargs="?", type=float)
    ap.add_argument("hi", nargs="?", type=float)
    ap.add_argument("--ds", nargs="*", default=[], help="danh sách lo,hi")
    a = ap.parse_args()
    r = rms(doc(a.file))
    cap = [(a.lo, a.hi)] if a.lo is not None else []
    cap += [tuple(map(float, s.split(","))) for s in a.ds]
    for lo, hi in cap:
        t = quiet_cut(r, lo, hi)
        db = 20 * np.log10(r[int(t * 100)] + 1e-9)
        print(f"[{lo:.2f},{hi:.2f}] -> cắt tại {t:.2f} s  ({db:.1f} dBFS)")


if __name__ == "__main__":
    main()
