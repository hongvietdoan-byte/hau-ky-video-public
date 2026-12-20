#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tạo video mặt nạ người (trắng = người, đen = nền) để đặt chữ phía SAU người khi burn phụ đề.

  python tach_nen.py video.mp4 --ra video_nguoi.mp4
  python phu_de.py burn video.mp4 video.ass --sau-nguoi video_nguoi.mp4

Cần: numpy, Pillow, rembg (python -m pip install --user "rembg[cpu]"); lần chạy đầu rembg tải mô hình
(u2net_human_seg khoảng 170 MB, u2netp khoảng 5 MB) về thư mục ~/.u2net. Chỉ cài/tải khi người dùng đồng ý.
Chậm: khoảng 0,1-0,5 giây mỗi khung trên CPU, nên dùng cho clip ngắn hoặc đoạn hook.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

try:
    import numpy as np
    from PIL import Image
except ImportError:
    sys.exit("Thiếu numpy/Pillow. Cài (sau khi người dùng đồng ý): python -m pip install --user numpy pillow")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--ra", help="file mặt nạ ra (mặc định <video>_nguoi.mp4)")
    ap.add_argument("--mo-hinh", default="u2net_human_seg", help="u2net_human_seg (đẹp) | u2netp (nhẹ, nhanh)")
    ap.add_argument("--rong", type=int, default=512, help="bề ngang khi tách (nhỏ hơn = nhanh hơn)")
    ap.add_argument("--fps", type=float, default=15, help="số khung tách mỗi giây (khung giữa giữ mặt nạ gần nhất)")
    ap.add_argument("--tu", type=float, default=0, help="giây bắt đầu (chỉ tách một đoạn)")
    ap.add_argument("--den", type=float, help="giây kết thúc")
    a = ap.parse_args()
    for c in ("ffmpeg", "ffprobe"):
        if not shutil.which(c):
            sys.exit("Không thấy ffmpeg/ffprobe.")
    try:
        from rembg import new_session, remove
    except ImportError:
        sys.exit('Chưa có rembg. Cài (sau khi người dùng đồng ý): python -m pip install --user "rembg[cpu]"')

    pr = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                             "stream=width,height:format=duration", "-of", "json", a.video]))
    W, H = pr["streams"][0]["width"], pr["streams"][0]["height"]
    dai = float(pr["format"].get("duration", 0))
    rong = min(a.rong, W)
    cao = int(round(rong * H / W / 2)) * 2
    ra = a.ra or os.path.splitext(a.video)[0] + "_nguoi.mp4"
    cat = ["-ss", str(a.tu)] + (["-to", str(a.den)] if a.den else [])
    doc = subprocess.Popen(["ffmpeg", "-v", "error"] + cat + ["-i", a.video, "-vf",
                           f"fps={a.fps},scale={rong}:{cao}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    ghi = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{rong}x{cao}",
                            "-r", str(a.fps), "-i", "-", "-vf", f"setpts=PTS+{a.tu}/TB" if a.tu else "null",
                            "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", ra], stdin=subprocess.PIPE)
    ss = new_session(a.mo_hinh)
    n = rong * cao * 3
    truoc = None
    dem, bd = 0, time.time()
    tong = int(((a.den or dai) - a.tu) * a.fps)
    while True:
        b = doc.stdout.read(n)
        if len(b) < n:
            break
        im = Image.frombytes("RGB", (rong, cao), b)
        m = np.asarray(remove(im, session=ss, only_mask=True, post_process_mask=True), dtype=np.float32)
        if truoc is not None:  # làm mượt theo thời gian, bớt nhấp nháy viền
            m = 0.65 * m + 0.35 * truoc
        truoc = m
        ghi.stdin.write(np.clip(m, 0, 255).astype(np.uint8).tobytes())
        dem += 1
        if dem % 30 == 0:
            print(f"  {dem}/{tong} khung, {time.time() - bd:.0f}s", flush=True)
    ghi.stdin.close()
    ghi.wait()
    doc.wait()
    print(f"Đã ghi mặt nạ: {ra} ({dem} khung, {time.time() - bd:.0f}s)")


if __name__ == "__main__":
    main()
