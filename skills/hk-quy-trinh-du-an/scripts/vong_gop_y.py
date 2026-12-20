#!/usr/bin/env python3
"""Vòng góp ý: mỗi phiên bản gửi người duyệt một GÓI XEM gọn, ghi góp ý theo mốc thời gian, theo dõi đến khi xong.

  # 1) Đóng gói một phiên bản để gửi duyệt (bản xem nhẹ có mốc giờ + tên bản, ảnh lưới, ghi nhật ký phiên bản)
  python vong_gop_y.py goi xuat/ban_v3.mp4 --ban v3 --thay-doi "Rút intro còn 4s" "Phụ đề kiểu karaoke" [--toi-da-mb 25]
  # 2) Ghi góp ý của người duyệt (mỗi ý một chuỗi "mm:ss nội dung", không có mốc thì để "-")
  python vong_gop_y.py gop-y --ban v3 "00:12 logo nhỏ quá" "00:45-00:52 nhạc lấn lời" "- màu tổng thể hơi tối"
  # 3) Xem các ý còn mở / đánh dấu xong
  python vong_gop_y.py mo
  python vong_gop_y.py xong 4 5 --ban v4
Tệp sổ (trong thư mục dự án, hoặc --du-an): PHIEN_BAN.md, GOP_Y.md. Gói xem ở: _duyet/<ban>/
"""
import argparse, datetime, glob, json, os, re, shutil, subprocess, sys


def can(t):
    if not shutil.which(t):
        sys.exit(f"Không thấy {t} (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg).")


def tim_font():
    for g in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(g):
            return g.replace("\\", "/").replace(":", "\\:")
    h = glob.glob("/usr/share/fonts/**/*.ttf", recursive=True)
    return h[0] if h else None


def goi(a):
    can("ffmpeg"); can("ffprobe")
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                            "stream=width,height:format=duration", "-of", "json", a.file]))
    w, h = d["streams"][0]["width"], d["streams"][0]["height"]
    dur = float(d["format"]["duration"])
    od = os.path.join(a.du_an, "_duyet", a.ban); os.makedirs(od, exist_ok=True)
    doc = h > w
    sc = "scale=-2:960" if doc else "scale=-2:720"
    font = tim_font()
    nhan = ""
    if font:
        nhan = (f",drawtext=fontfile='{font}':text='{a.ban}  %{{pts\\:hms}}':x=20:y=20:fontsize=26:fontcolor=white:"
                f"box=1:boxcolor=black@0.55:boxborderw=8")
    kbps = max(400, int(a.toi_da_mb * 8192 / dur * 0.93) - 128)
    xem = os.path.join(od, f"{a.ban}_xem.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.file, "-vf", sc + nhan, "-c:v", "libx264", "-preset", "slow",
                    "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps*1.4)}k", "-bufsize", f"{kbps*2}k", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", xem], check=True)
    buoc = max(dur / 20, 0.04)
    luoi = os.path.join(od, f"{a.ban}_luoi.jpg")
    vf = f"fps=1/{buoc:.4f},scale={'200' if doc else '320'}:-2"
    if font:
        vf += f",drawtext=fontfile='{font}':text='%{{pts\\:hms}}':x=6:y=6:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.file, "-vf", vf + (",tile=5x4"), "-frames:v", "1", luoi], check=True)
    nk = os.path.join(a.du_an, "PHIEN_BAN.md")
    moi = not os.path.exists(nk)
    with open(nk, "a", encoding="utf-8") as fh:
        if moi:
            fh.write("# Nhật ký phiên bản\n\n")
        fh.write(f"## {a.ban} — {datetime.datetime.now():%d/%m/%Y %H:%M}\n- Bản đủ: {a.file}\n- Bản xem: {xem} "
                 f"({os.path.getsize(xem)/1048576:.1f} MB)\n- Ảnh lưới: {luoi}\n- Thay đổi:\n")
        for t in a.thay_doi or ["(chưa ghi)"]:
            fh.write(f"  - {t}\n")
        fh.write("\n")
    print(f"Gói duyệt {a.ban}: {xem} ({os.path.getsize(xem)/1048576:.1f} MB), {luoi}; đã ghi {nk}")
    if not font:
        print("(Không tìm thấy font cho drawtext -> bản xem không có mốc giờ)")


def doc_gop_y(p):
    if not os.path.exists(p):
        return []
    hang = []
    for l in open(p, encoding="utf-8"):
        m = re.match(r"\|\s*(\d+)\s*\|(.*)\|\s*$", l)
        if m:
            hang.append([m.group(1)] + [x.strip() for x in m.group(2).split("|")])
    return hang


def ghi_gop_y(p, hang):
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("# Góp ý\n\nTT: ⏳ mở · 🔧 đang sửa · ✅ xong (đã gửi bản sửa) · ❓ cần hỏi lại · ⛔ bỏ\n\n")
        fh.write("| # | Bản | Mốc | Góp ý (nguyên lời) | Cách xử lý | Sửa ở bản | TT |\n|---|---|---|---|---|---|---|\n")
        for r in hang:
            fh.write("| " + " | ".join(r) + " |\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lenh", choices=["goi", "gop-y", "mo", "xong"])
    ap.add_argument("muc", nargs="*")
    ap.add_argument("--file"); ap.add_argument("--ban", default="")
    ap.add_argument("--thay-doi", nargs="*")
    ap.add_argument("--toi-da-mb", type=float, default=25)
    ap.add_argument("--du-an", default=".")
    ap.add_argument("--cach", default="", help="cách xử lý (với lệnh xong)")
    a = ap.parse_args()
    gp = os.path.join(a.du_an, "GOP_Y.md")
    if a.lenh == "goi":
        a.file = a.file or (a.muc[0] if a.muc else None)
        if not a.file or not a.ban:
            sys.exit("Cần file và --ban")
        goi(a)
    elif a.lenh == "gop-y":
        hang = doc_gop_y(gp)
        so = max([int(r[0]) for r in hang] or [0])
        for y in a.muc:
            m = re.match(r"^\s*([\d:.\-]+|-)\s+(.*)$", y)
            moc, nd = (m.group(1), m.group(2)) if m else ("-", y)
            so += 1
            hang.append([str(so), a.ban, moc, nd.replace("|", "/"), "", "", "⏳"])
        ghi_gop_y(gp, hang)
        print(f"Đã ghi {len(a.muc)} góp ý vào {gp}")
    elif a.lenh == "mo":
        for r in doc_gop_y(gp):
            if r[-1] not in ("✅", "⛔"):
                print(f"#{r[0]} [{r[1]} @ {r[2]}] {r[3]}  {r[-1]}")
    else:
        hang = doc_gop_y(gp)
        for r in hang:
            if r[0] in a.muc:
                r[-1] = "✅"; r[-2] = a.ban
                if a.cach: r[-3] = a.cach
        ghi_gop_y(gp, hang)
        print("Đã đánh dấu xong:", ", ".join(a.muc))


if __name__ == "__main__":
    main()
