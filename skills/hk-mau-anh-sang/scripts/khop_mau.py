#!/usr/bin/env python3
"""Khớp màu nhiều shot theo một shot chuẩn (hero): đo trung bình/độ lệch từng kênh RGB của các khung mẫu,
sinh LUT .cube cho từng shot, và (tuỳ chọn) áp luôn. Hợp với clip AI, footage nhiều máy, gameplay lệch tông.

Cần ffmpeg/ffprobe + numpy.
  python khop_mau.py hero.mp4 shot2.mp4 shot3.mp4 --ra luts
  python khop_mau.py hero.mp4 shot2.mp4 --ra luts --manh 0.7 --ap      # áp luôn, ra shot2_khop.mp4
  python khop_mau.py hero.png shot2.mp4 --ra luts --hero-tu 3.0          # hero là ảnh, hoặc lấy từ giây 3
Khớp kiểu "trung bình + độ tương phản từng kênh" — sửa lệch tông/độ sáng/ám màu chung, không sửa được
màu từng vật. --manh (0-1) giảm mức chỉnh cho tự nhiên. Luôn mở ảnh so sánh (--so-sanh) để soát.
"""
import argparse, json, os, shutil, subprocess, sys

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Hỏi người dùng rồi cài: pip install numpy (Windows: py -m pip install --user numpy)")
if not shutil.which("ffmpeg"):
    sys.exit("Không thấy ffmpeg. Cài (hỏi người dùng trước): winget install -e --id Gyan.FFmpeg | brew install ffmpeg | sudo apt install ffmpeg")

W, H = 160, 90


def thoi_luong(f):
    try:
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", f]).strip() or 0)
    except Exception:
        return 0.0


def mau(f, n=8, tu=None):
    """Lấy n khung (hoặc 1 khung tại giây tu / 1 ảnh) -> mảng float (N,3) giá trị 0-1."""
    d = thoi_luong(f)
    moc = [tu] if tu is not None else ([None] if d <= 0 else [d * (i + 0.5) / n for i in range(n)])
    px = []
    for t in moc:
        cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{t:.3f}"] if t is not None else []) + ["-i", f, "-frames:v", "1",
               "-vf", f"scale={W}:{H}:flags=area,format=rgb24", "-f", "rawvideo", "-"]
        raw = subprocess.run(cmd, capture_output=True).stdout
        if len(raw) == W * H * 3:
            px.append(np.frombuffer(raw, np.uint8).reshape(-1, 3))
    if not px:
        sys.exit("Không đọc được khung nào từ " + f)
    a = np.concatenate(px).astype(np.float64) / 255.0
    # bỏ điểm cháy trắng/đen tuyệt đối để không kéo lệch thống kê
    sang = a.mean(1)
    a2 = a[(sang > 0.02) & (sang < 0.98)]
    return a2 if len(a2) > 100 else a


def viet_cube(duong, gain, off, n=33):
    with open(duong, "w", encoding="ascii") as fo:
        fo.write(f'TITLE "khop_mau"\nLUT_3D_SIZE {n}\n')
        r = np.linspace(0, 1, n)
        for b in r:
            for g in r:
                for rr in r:
                    v = np.clip(np.array([rr, g, b]) * gain + off, 0, 1)
                    fo.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hero"); ap.add_argument("shot", nargs="+")
    ap.add_argument("--ra", default="luts"); ap.add_argument("--manh", type=float, default=0.8)
    ap.add_argument("--hero-tu", type=float); ap.add_argument("--ap", action="store_true")
    ap.add_argument("--so-sanh", action="store_true", help="xuất ảnh hero | trước | sau để soát")
    a = ap.parse_args()
    os.makedirs(a.ra, exist_ok=True)
    h = mau(a.hero, tu=a.hero_tu)
    mh, sh = h.mean(0), h.std(0) + 1e-6
    bao = {}
    for f in a.shot:
        s = mau(f)
        ms, ss = s.mean(0), s.std(0) + 1e-6
        gain = np.clip(sh / ss, 0.6, 1.6)
        off = mh - gain * ms
        gain = 1 + (gain - 1) * a.manh
        off = off * a.manh
        ten = os.path.splitext(os.path.basename(f))[0]
        cube = os.path.join(a.ra, ten + "_khop.cube")
        viet_cube(cube, gain, off)
        lech = float(np.abs(mh - ms).max() * 255)
        bao[f] = {"cube": cube, "lech_tb_max_255": round(lech, 1), "gain": gain.round(3).tolist(), "offset": off.round(3).tolist()}
        print(f"{f}: lệch trung bình lớn nhất {lech:.1f}/255 -> {cube}")
        loc = "lut3d='" + os.path.abspath(cube).replace("\\", "/").replace(":", "\\:") + "'"  # Windows: C\:/...
        if a.ap:
            ra = os.path.join(a.ra, ten + "_khop.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", loc, "-c:v", "libx264", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-c:a", "copy", ra], check=True)
            print("   đã áp:", ra)
        else:
            print(f'   áp: ffmpeg -i "{f}" -vf "{loc}" -c:a copy ra.mp4')
        if a.so_sanh:
            t = thoi_luong(f) / 2
            th = a.hero_tu if a.hero_tu is not None else thoi_luong(a.hero) / 2
            anh = os.path.join(a.ra, ten + "_so_sanh.jpg")
            vao_h = ["-i", a.hero] if thoi_luong(a.hero) <= 0 else ["-ss", f"{th:.2f}", "-i", a.hero]
            subprocess.run(["ffmpeg", "-v", "error", "-y"] + vao_h + ["-ss", f"{t:.2f}", "-i", f, "-filter_complex",
                            f"[0:v]scale=480:-2,setsar=1[h];[1:v]scale=480:-2,setsar=1,split[a][b];[b]{loc}[c];"
                            f"[h][a][c]hstack=3", "-frames:v", "1", anh], check=True)
            print("   so sánh (hero | trước | sau):", anh)
    with open(os.path.join(a.ra, "khop_mau.json"), "w", encoding="utf-8") as fo:
        json.dump(bao, fo, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
