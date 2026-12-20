#!/usr/bin/env python3
"""Nối thêm N giây TRONG SUỐT vào cuối file MOV alpha (không nén lại phần hình cũ)
và (tuỳ chọn) cắt riêng một file chuyển cảnh ngắn để dùng làm stinger.

Hình cũ được copy nguyên (soát bằng framemd5),
tiếng được fade-out 0,13 s ở điểm hết phim cũ rồi đệm im lặng.

  python them_duoi_trong_suot.py <vao.mov> <ra.mov> [--duoi 1.5] [--cat-tu 88.0 --ra-ngan chuyen_canh.mov]

Lưu ý: --cat-tu nên rơi đúng keyframe; ProRes là intra-frame nên cắt ở khung nào cũng được.
"""
import argparse, json, os, subprocess, tempfile, sys

F = ["ffmpeg", "-v", "error", "-y"]



def _can_ffmpeg():
    import shutil
    if not shutil.which("ffmpeg"):
        sys.exit("Chưa có ffmpeg trong PATH. Cài (hỏi người dùng trước): Windows `winget install -e --id Gyan.FFmpeg`, macOS `brew install ffmpeg`, Ubuntu `sudo apt install ffmpeg` — rồi mở terminal mới.")

def run(a):
    subprocess.run(a, check=True)


def probe(f):
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,r_frame_rate,duration,sample_rate", "-of", "json", f]))
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    au = [s for s in d["streams"] if s["codec_type"] == "audio"]
    return v, (au[0] if au else None)


def main():
    _can_ffmpeg()
    ap = argparse.ArgumentParser()
    ap.add_argument("vao"); ap.add_argument("ra")
    ap.add_argument("--duoi", type=float, default=1.5)
    ap.add_argument("--cat-tu", type=float)
    ap.add_argument("--ra-ngan")
    a = ap.parse_args()
    v, au = probe(a.vao)
    w, h, fps = v["width"], v["height"], v["r_frame_rate"]
    dai = float(v["duration"])
    PR = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", "-vendor", "apl0"]
    tmp = tempfile.mkdtemp(prefix="duoi_")
    duoi, tieng, ls = (os.path.join(tmp, x) for x in ("duoi.mov", "tieng.wav", "ls.txt"))
    run(F + ["-f", "lavfi", "-i", f"color=black@0:s={w}x{h}:r={fps}:d={a.duoi},format=rgba"] + PR + [duoi])
    if au:
        run(F + ["-i", a.vao, "-map", "0:a", "-af",
                 f"afade=t=out:st={max(0, dai - 0.15)}:d=0.13,apad=whole_dur={dai + a.duoi}", "-c:a", "pcm_s24le", tieng])

    def noi(khuc, ss, out):
        with open(ls, "w", encoding="utf-8") as fh:
            fh.write(f"file '{os.path.abspath(khuc)}'\nfile '{os.path.abspath(duoi)}'\n".replace("\\", "/"))
        cmd = F + ["-f", "concat", "-safe", "0", "-i", ls]
        if au:
            cmd += ["-ss", str(ss), "-i", tieng, "-map", "0:v", "-map", "1:a"]
        else:
            cmd += ["-map", "0:v"]
        run(cmd + ["-c", "copy", out])

    noi(a.vao, 0, a.ra)
    print("Đã ghi", a.ra)
    if a.cat_tu is not None and a.ra_ngan:
        hinh = os.path.join(tmp, "hinh.mov")
        run(F + ["-ss", str(a.cat_tu), "-i", a.vao, "-map", "0:v", "-c", "copy", hinh])
        noi(hinh, a.cat_tu, a.ra_ngan)
        print("Đã ghi", a.ra_ngan)
    print("Soát lại: python soat_alpha.py", a.ra, "--cuoi", a.duoi + 1)


if __name__ == "__main__":
    main()
