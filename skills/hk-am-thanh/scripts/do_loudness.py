#!/usr/bin/env python3
"""Đo độ lớn (LUFS tích hợp), true peak, LRA của một hay nhiều file, và (tuỳ chọn) chuẩn hoá.

Mốc thường dùng cho MXH/YouTube: -14 LUFS tích hợp, true peak <= -1 dBTP (để dư: -1,5 đến -2).

  python do_loudness.py a.wav b.mov ...                 # chỉ đo
  python do_loudness.py vao.wav --chuan ra.wav [--I -14 --TP -1.5]
Chuẩn hoá 2 lượt (đo trước, truyền measured_* vào loudnorm) để kết quả sát mục tiêu, không bơm méo.
"""
import argparse, json, re, subprocess, sys



def _can_ffmpeg():
    import shutil
    if not shutil.which("ffmpeg"):
        sys.exit("Chưa có ffmpeg trong PATH. Cài (hỏi người dùng trước): Windows `winget install -e --id Gyan.FFmpeg`, macOS `brew install ffmpeg`, Ubuntu `sudo apt install ffmpeg` — rồi mở terminal mới.")

def do(f, I=-14, TP=-1.5, LRA=11):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vn", "-af",
                        f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"\{[^{}]*\}", p.stderr, re.S)
    if not m:
        raise SystemExit("Không đọc được kết quả loudnorm cho " + f + "\n" + p.stderr[-800:])
    return json.loads(m[-1])


def main():
    _can_ffmpeg()
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--chuan", help="file ra sau khi chuẩn hoá (chỉ dùng với 1 file vào)")
    ap.add_argument("--I", type=float, default=-14.0)
    ap.add_argument("--TP", type=float, default=-1.5)
    ap.add_argument("--LRA", type=float, default=11.0)
    a = ap.parse_args()
    for f in a.files:
        r = do(f, a.I, a.TP, a.LRA)
        canh = "" if float(r["input_tp"]) <= -1.0 else "  !! true peak > -1 dBTP"
        print(f"{f}: I={r['input_i']} LUFS  TP={r['input_tp']} dBTP  LRA={r['input_lra']} LU{canh}")
    if a.chuan:
        if len(a.files) != 1:
            raise SystemExit("--chuan chỉ nhận 1 file vào")
        r = do(a.files[0], a.I, a.TP, a.LRA)
        af = (f"loudnorm=I={a.I}:TP={a.TP}:LRA={a.LRA}:measured_I={r['input_i']}:measured_TP={r['input_tp']}:"
              f"measured_LRA={r['input_lra']}:measured_thresh={r['input_thresh']}:offset={r['target_offset']}:linear=true")
        sr = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                      "stream=sample_rate", "-of", "csv=p=0", a.files[0]], text=True).strip() or "48000"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.files[0], "-vn", "-af", af, "-ar", sr,
                        "-c:a", "pcm_s24le", a.chuan], check=True)
        r2 = do(a.chuan, a.I, a.TP, a.LRA)
        print(f"-> {a.chuan}: I={r2['input_i']} LUFS  TP={r2['input_tp']} dBTP")


if __name__ == "__main__":
    main()
