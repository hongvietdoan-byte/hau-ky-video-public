#!/usr/bin/env python3
"""Xuất một video ra nhiều đầu ra theo preset (YouTube, TikTok/Shorts/Reels 9:16, vuông, bản xem nhanh,
master ProRes...), tự đổi khung hình 16:9 <-> 9:16 <-> 1:1, và vẽ vùng an toàn để soát chữ.

Chỉ cần ffmpeg/ffprobe trong PATH (không cần numpy).
  python xuat_nen_tang.py --ds                                   # liệt kê preset
  python xuat_nen_tang.py vao.mp4 --preset youtube-1080 tiktok-9x16 xem-nhanh-30mb
  python xuat_nen_tang.py vao.mp4 --preset tiktok-9x16 --khung mo   # 16:9 -> 9:16 nền mờ
  python xuat_nen_tang.py vao.mp4 --preset tiktok-9x16 --khung cat --tam-x 0.62  # cắt, lệch tâm sang phải
  python xuat_nen_tang.py vao.mp4 --preset tiktok-9x16 --soat-vung-an-toan        # ảnh PNG có khung an toàn
  python xuat_nen_tang.py vao.mp4 --preset-file preset_cua_toi.json --preset led-su-kien
File preset riêng (JSON): {"ten-preset": {"w":..,"h":..,"fps":..,"vcodec":"h264|hevc|prores|prores-alpha",
  "crf":18 | "kbps":..., "muc_tieu_mb":..., "akbps":192, "vung_an_toan":[trai,tren,phai,duoi] (tỉ lệ 0-1)}}
"""
import argparse, json, os, shutil, subprocess, sys

PRESET = {
    "youtube-1080":   {"w": 1920, "h": 1080, "vcodec": "h264", "crf": 17, "akbps": 320},
    "youtube-4k":     {"w": 3840, "h": 2160, "vcodec": "h264", "crf": 18, "akbps": 320},
    "tiktok-9x16":    {"w": 1080, "h": 1920, "vcodec": "h264", "crf": 18, "akbps": 256,
                       "vung_an_toan": [0.06, 0.12, 0.14, 0.22]},
    "shorts-9x16":    {"w": 1080, "h": 1920, "vcodec": "h264", "crf": 18, "akbps": 256,
                       "vung_an_toan": [0.06, 0.10, 0.14, 0.20]},
    "reels-9x16":     {"w": 1080, "h": 1920, "vcodec": "h264", "crf": 18, "akbps": 256,
                       "vung_an_toan": [0.06, 0.14, 0.14, 0.25]},
    "vuong-1x1":      {"w": 1080, "h": 1080, "vcodec": "h264", "crf": 18, "akbps": 256},
    "doc-4x5":        {"w": 1080, "h": 1350, "vcodec": "h264", "crf": 18, "akbps": 256},
    "xem-nhanh-30mb": {"w": 1280, "h": 720, "vcodec": "h264", "muc_tieu_mb": 29, "akbps": 128},
    "master-prores":  {"vcodec": "prores", "akbps": 0},
    "master-alpha":   {"vcodec": "prores-alpha", "akbps": 0},
}
# Vùng an toàn: phần trăm mép trái, trên, phải, dưới bị giao diện app che (ước lượng chung; nền tảng đổi
# giao diện thường xuyên -> kiểm lại bằng ảnh chụp app thật và sửa trong file preset riêng).


def can(ten):
    if not shutil.which(ten):
        sys.exit(f"Không thấy {ten}. Cài ffmpeg trước (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg).")


def probe(f):
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", f]))
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    co_tieng = any(s["codec_type"] == "audio" for s in d["streams"])
    return v["width"], v["height"], v["r_frame_rate"], float(d["format"]["duration"]), co_tieng


def bo_loc_khung(sw, sh, w, h, khung, tam_x, tam_y):
    """Trả filter đưa khung nguồn sw x sh về w x h."""
    if abs(sw / sh - w / h) < 0.01:
        return f"scale={w}:{h}:flags=lanczos,setsar=1", False
    if khung == "vua":   # giữ trọn hình, thêm viền đen
        return f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1", False
    if khung == "cat":   # cắt cho đầy khung, chọn tâm theo tam_x/tam_y (0-1)
        return (f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={w}:{h}:(iw-{w})*{tam_x}:(ih-{h})*{tam_y},setsar=1"), False
    # "mo": hình gốc ở giữa, nền là chính nó phóng to + làm mờ
    return (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},gblur=sigma=30,eq=brightness=-0.08[nen];"
            f"[b]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos[hinh];[nen][hinh]overlay=(W-w)/2:(H-h)/2,setsar=1"), True


def ma_hoa(p, dur, akbps):
    vc = p["vcodec"]
    if vc == "prores":
        return ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", "-vendor", "apl0"], ["-c:a", "pcm_s24le"], ".mov"
    if vc == "prores-alpha":
        return (["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", "-vendor", "apl0"],
                ["-c:a", "pcm_s24le"], ".mov")
    lib = "libx265" if vc == "hevc" else "libx264"
    v = ["-c:v", lib, "-preset", "slow", "-pix_fmt", "yuv420p"]
    if vc == "hevc":
        v += ["-tag:v", "hvc1"]
    if p.get("muc_tieu_mb"):
        kbps = int(p["muc_tieu_mb"] * 8192 / dur * 0.95) - akbps
        if kbps < 300:
            print(f"!! Video dài {dur:.0f}s: mục tiêu {p['muc_tieu_mb']} MB chỉ còn {kbps} kbps, hình sẽ rất xấu.")
        v += ["-b:v", f"{max(kbps, 200)}k", "-maxrate", f"{int(max(kbps, 200) * 1.4)}k", "-bufsize", f"{int(max(kbps, 200) * 2)}k"]
    elif p.get("kbps"):
        v += ["-b:v", f"{p['kbps']}k", "-maxrate", f"{int(p['kbps'] * 1.4)}k", "-bufsize", f"{p['kbps'] * 2}k"]
    else:
        v += ["-crf", str(p.get("crf", 18))]
    return v, ["-c:a", "aac", "-b:a", f"{akbps}k", "-ar", "48000"], ".mp4"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vao", nargs="?")
    ap.add_argument("--preset", nargs="*", default=[])
    ap.add_argument("--preset-file")
    ap.add_argument("--ds", action="store_true")
    ap.add_argument("--khung", choices=["mo", "cat", "vua"], default="mo", help="khi đổi tỉ lệ khung")
    ap.add_argument("--tam-x", type=float, default=0.5)
    ap.add_argument("--tam-y", type=float, default=0.5)
    ap.add_argument("--fps", help="ép fps ra, vd 30 hoặc 60")
    ap.add_argument("--ra", default=".", help="thư mục ra")
    ap.add_argument("--soat-vung-an-toan", action="store_true", help="chỉ xuất ảnh PNG có vẽ vùng an toàn")
    ap.add_argument("--thoi-diem", type=float, default=None, help="giây lấy ảnh soát (mặc định giữa clip)")
    a = ap.parse_args()
    ps = dict(PRESET)
    if a.preset_file:
        with open(a.preset_file, encoding="utf-8") as fh:
            d = json.load(fh)
        d = d.get("xuat", {}).get("preset_rieng", d) if "xuat" in d else d  # nhận cả brand.json
        ps.update({x: y for x, y in d.items() if not x.startswith("_")})
    if a.ds or not a.vao:
        for k, v in ps.items():
            print(f"{k:16s} {v}")
        return
    can("ffmpeg"); can("ffprobe")
    sw, sh, sfps, dur, co_tieng = probe(a.vao)
    goc = os.path.splitext(os.path.basename(a.vao))[0]
    os.makedirs(a.ra, exist_ok=True)
    for ten in a.preset:
        if ten not in ps:
            sys.exit(f"Không có preset '{ten}'. Xem --ds.")
        p = ps[ten]
        w, h = p.get("w", sw), p.get("h", sh)
        bl, phuc = bo_loc_khung(sw, sh, w, h, a.khung, a.tam_x, a.tam_y)
        fps = a.fps or p.get("fps")
        if fps:
            bl += f",fps={fps}"
        if a.soat_vung_an_toan:
            l, t, r, b = p.get("vung_an_toan", [0.05, 0.05, 0.05, 0.05])
            x, y, ww, hh = int(w * l), int(h * t), int(w * (1 - l - r)), int(h * (1 - t - b))
            bl += f",drawbox=x={x}:y={y}:w={ww}:h={hh}:color=yellow@0.9:t=6,drawbox=x=0:y=0:w={w}:h={y}:color=red@0.35:t=fill,drawbox=x=0:y={y + hh}:w={w}:h={h - y - hh}:color=red@0.35:t=fill"
            bl += f",drawbox=x=0:y={y}:w={x}:h={hh}:color=red@0.35:t=fill,drawbox=x={x + ww}:y={y}:w={w - x - ww}:h={hh}:color=red@0.35:t=fill"
            ra = os.path.join(a.ra, f"{goc}_{ten}_vung_an_toan.png")
            t0 = a.thoi_diem if a.thoi_diem is not None else dur / 2
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t0), "-i", a.vao, "-frames:v", "1",
                            ("-filter_complex" if phuc else "-vf"), bl, ra], check=True)
            print("Ảnh soát:", ra, "(vàng = vùng an toàn, đỏ = bị giao diện app che)")
            continue
        akbps = p.get("akbps", 192)
        vargs, aargs, duoi = ma_hoa(p, dur, akbps)
        ra = os.path.join(a.ra, f"{goc}_{ten}{duoi}")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.vao, ("-filter_complex" if phuc else "-vf"), bl] + vargs
        cmd += (aargs if co_tieng else ["-an"])
        if duoi == ".mp4":
            cmd += ["-movflags", "+faststart"]
        subprocess.run(cmd + [ra], check=True)
        mb = os.path.getsize(ra) / 1048576
        print(f"Đã ghi {ra}  ({w}x{h}, {mb:.1f} MB)")


if __name__ == "__main__":
    main()
