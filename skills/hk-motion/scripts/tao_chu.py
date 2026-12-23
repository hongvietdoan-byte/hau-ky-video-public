#!/usr/bin/env python3
"""Tạo chữ chuyển động (title, lower third, chữ nảy, gõ chữ, trượt, chữ theo nhịp) thành:
  - file MOV ProRes 4444 nền TRONG SUỐT để kéo vào phần mềm dựng bất kỳ, hoặc
  - đè thẳng lên video có sẵn.
Dựng bằng phụ đề ASS (libass trong ffmpeg) -> không cần phần mềm dựng. Chỉ cần ffmpeg.

  python tao_chu.py tieu-de "TRẬN CHUNG KẾT" --hieu-ung nay --dai 3 --ra title.mov
  python tao_chu.py lower-third "Nguyễn Văn A" --phu "Đội trưởng" --ra lt.mov
  python tao_chu.py tieu-de "VÀO TRẬN" --hieu-ung go --len video.mp4 --tu 4.0 --ra video_chu.mp4
  python tao_chu.py nhip "BA|HAI|MỘT|GO" --moc 0.0,0.5,1.0,1.5 --ra dem_nguoc.mov
Hiệu ứng tiêu đề: nay (phóng to bật), truot (trượt từ trái), go (gõ từng chữ cái), mo (hiện mờ dần + giãn chữ).
--kieu file.json: {"font":"Arial","co":120,"mau":"#FFFFFF","mau_nhan":"#FFD400","vien":"#000000","do_vien":6,
                   "nen_lt":"#E4002B","in_hoa":true}
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

K = {"font": "Arial", "co": 120, "mau": "#FFFFFF", "mau_nhan": "#FFD400", "vien": "#000000", "do_vien": 6,
     "nen_lt": "#1E64FF", "in_hoa": False}


def bgr(h, a=None):
    h = h.lstrip("#")
    s = f"{h[4:6]}{h[2:4]}{h[0:2]}".upper()
    return f"&H{a:02X}{s}" if a is not None else f"&H{s}&"


def tg(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def dau_ass(w, h, k):
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TD,{k['font']},{k['co']},{bgr(k['mau'],0)},{bgr(k['mau_nhan'],0)},{bgr(k['vien'],0)},&H80000000,-1,0,0,0,100,100,0,0,1,{k['do_vien']},0,5,0,0,0,1
Style: LT1,{k['font']},{int(k['co']*0.45)},{bgr(k['mau'],0)},{bgr(k['mau'],0)},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: LT2,{k['font']},{int(k['co']*0.32)},{bgr(k['mau'],0)},{bgr(k['mau'],0)},&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: NEN,{k['font']},10,{bgr(k['nen_lt'],0)},{bgr(k['nen_lt'],0)},&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def su_kien(loai, chu, k, w, h, dai, hieu_ung, phu, moc):
    cx, cy = w // 2, h // 2
    E = []
    hoa = (lambda s: s.upper()) if k["in_hoa"] else (lambda s: s)
    if loai == "tieu-de":
        t = hoa(chu)
        if hieu_ung == "nay":
            E.append(f"Dialogue: 0,{tg(0)},{tg(dai)},TD,,0,0,0,,{{\\pos({cx},{cy})\\fad(0,250)\\fscx20\\fscy20"
                     f"\\t(0,180,\\fscx118\\fscy118)\\t(180,320,\\fscx100\\fscy100)}}{t}")
        elif hieu_ung == "truot":
            E.append(f"Dialogue: 0,{tg(0)},{tg(dai)},TD,,0,0,0,,{{\\move({-w//2},{cy},{cx},{cy},0,350)\\fad(0,250)"
                     f"\\blur6\\t(0,350,\\blur0)}}{t}")
        elif hieu_ung == "go":
            buoc = min(0.08, max(0.03, (dai * 0.5) / max(1, len(t))))
            for i in range(1, len(t) + 1):
                s = i * buoc
                e = (i + 1) * buoc if i < len(t) else dai
                con_tro = "{\\alpha&HFF&}|" if i == len(t) else "|"
                E.append(f"Dialogue: 0,{tg(s)},{tg(e)},TD,,0,0,0,,{{\\pos({cx},{cy})}}{t[:i]}{{\\c{bgr(k['mau_nhan'])}}}{con_tro}")
        else:  # mo
            E.append(f"Dialogue: 0,{tg(0)},{tg(dai)},TD,,0,0,0,,{{\\pos({cx},{cy})\\fad(400,300)\\fsp30\\blur12"
                     f"\\t(0,600,\\fsp0\\blur0)}}{t}")
    elif loai == "lower-third":
        x0, y0 = int(w * 0.06), int(h * 0.74)
        bw, bh = int(w * 0.36), int(h * 0.15)
        # thanh nền trượt ra, chữ hiện sau, cuối cùng thu về
        ve = f"m 0 0 l {bw} 0 l {bw} {bh} l 0 {bh}"
        E.append(f"Dialogue: 0,{tg(0)},{tg(dai)},NEN,,0,0,0,,{{\\pos({x0},{y0})\\p1\\clip({x0},{y0},{x0 + 1},{y0 + bh})"
                 f"\\t(0,300,\\clip({x0},{y0},{x0 + bw},{y0 + bh}))\\t({int(dai*1000)-300},{int(dai*1000)},\\clip({x0},{y0},{x0 + 1},{y0 + bh}))}}{ve}")
        E.append(f"Dialogue: 1,{tg(0.25)},{tg(dai - 0.2)},LT1,,0,0,0,,{{\\pos({x0 + int(bw*0.06)},{y0 + int(bh*0.12)})\\fad(150,120)}}{hoa(chu)}")
        if phu:
            E.append(f"Dialogue: 1,{tg(0.4)},{tg(dai - 0.2)},LT2,,0,0,0,,{{\\pos({x0 + int(bw*0.06)},{y0 + int(bh*0.58)})\\fad(150,120)}}{phu}")
    else:  # nhip: mỗi chữ xuất hiện đúng một mốc (beat), nảy mạnh
        cac = chu.split("|")
        ms = [float(x) for x in moc.split(",")] if moc else [i * 0.5 for i in range(len(cac))]
        for i, c in enumerate(cac):
            s = ms[i]
            e = ms[i + 1] if i + 1 < len(ms) else dai
            E.append(f"Dialogue: 0,{tg(s)},{tg(e)},TD,,0,0,0,,{{\\pos({cx},{cy})\\fscx160\\fscy160\\t(0,120,\\fscx100\\fscy100)"
                     f"\\fad(0,80)}}{hoa(c)}")
    return E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("loai", choices=["tieu-de", "lower-third", "nhip"])
    ap.add_argument("chu")
    ap.add_argument("--phu", help="dòng phụ của lower third")
    ap.add_argument("--hieu-ung", choices=["nay", "truot", "go", "mo"], default="nay")
    ap.add_argument("--moc", help="mốc giây cho chế độ nhip, vd 0,0.5,1.0")
    ap.add_argument("--dai", type=float, default=3.0)
    ap.add_argument("--kt", default="1920x1080", help="kích thước khi xuất nền trong suốt")
    ap.add_argument("--fps", default="30")
    ap.add_argument("--kieu")
    ap.add_argument("--len", help="video để đè chữ lên (bỏ trống = xuất MOV trong suốt)")
    ap.add_argument("--tu", type=float, default=0.0, help="giây bắt đầu hiện chữ trên video")
    ap.add_argument("--ra", required=True)
    ap.add_argument("--thu-muc-font", help="thư mục font riêng (font trong --kieu ghi theo TÊN font)")
    ap.add_argument("--khong-brand", action="store_true", help="không tự đọc brand.json của dự án")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("Không thấy ffmpeg (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg).")
    k = dict(K)
    if a.kieu or not a.khong_brand:  # --kieu ghi rõ, hoặc tự tìm brand.json cạnh file ra / video nền (mục hieu_ung_chu)
        _, d = C.brand_cho(a.ra, a.len, muc="hieu_ung_chu", file=a.kieu)
        k.update({x: y for x, y in d.items() if not x.startswith("_")})
    if a.len:
        o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                     "stream=width,height", "-of", "csv=p=0", a.len], text=True).strip().split(",")
        w, h = int(o[0]), int(o[1])
    else:
        w, h = map(int, a.kt.lower().split("x"))
    k["co"] = int(k["co"] * h / 1080)  # cỡ chữ theo chiều cao khung 1080
    ev = su_kien(a.loai, a.chu, k, w, h, a.dai, a.hieu_ung, a.phu, a.moc)
    tmp = tempfile.mkdtemp(prefix="chu_")
    ass = os.path.join(tmp, "chu.ass")
    with open(ass, "w", encoding="utf-8-sig") as fh:
        fh.write(dau_ass(w, h, k) + "\n".join(ev) + "\n")
    dass = ass.replace("\\", "/").replace(":", "\\:")
    tmf = a.thu_muc_font or k.get("thu_muc_font")
    if tmf:  # thư mục chứa file font riêng (.ttf/.otf) -> libass tìm font theo tên trong đó
        dass += "':fontsdir='" + os.path.abspath(tmf).replace("\\", "/").replace(":", "\\:")
    if a.len:
        # dời thời gian chữ tới a.tu bằng setpts trên nhánh chữ
        fc = (f"color=black@0:s={w}x{h}:r={a.fps}:d={a.dai},format=rgba,ass='{dass}':alpha=1,setpts=PTS+{a.tu}/TB[c];"
              f"[0:v][c]overlay=format=auto:eof_action=pass[v]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.len, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?",
                        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "copy", a.ra], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black@0:s={w}x{h}:r={a.fps}:d={a.dai},format=rgba",
                        "-vf", f"ass='{dass}':alpha=1", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
                        "-alpha_bits", "16", "-vendor", "apl0", a.ra], check=True)
    print("Đã ghi", a.ra, f"({w}x{h}, {a.dai}s)")


if __name__ == "__main__":
    main()
