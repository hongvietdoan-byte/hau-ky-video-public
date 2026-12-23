#!/usr/bin/env python3
"""Ảnh bìa (thumbnail) từ video: chọn khung đẹp, rồi làm ảnh bìa có tiêu đề lớn theo từng khổ.

  python anh_bia.py chon video.mp4 [--so 6]
      Chấm điểm mọi khung (nét, đủ sáng, màu tươi, không đang chuyển cảnh, không nhoè) và lấy các khung tốt nhất ở
      những đoạn khác nhau. Ra tờ <ten>_bia_ung_vien.jpg (đánh số) + ảnh gốc từng khung trong <ten>_bia/.
  python anh_bia.py tao --video video.mp4 --t 12.4 --chu "PHA XỬ LÝ *ĐỈNH NHẤT*" --khung 16:9 --ra bia_yt.jpg
  python anh_bia.py tao --anh <ten>_bia/ung_vien_02.png --chu "..." --khung 9:16 --vi-tri tren --ra bia_doc.jpg
      Chữ trong *...* tô màu nhấn. Khổ: 16:9 (1280x720, YouTube), 9:16 (1080x1920, TikTok/Reels/Shorts),
      1:1 (1080x1080), 4:5 (1080x1350) hoặc RỘNGxCAO. Vị trí chữ: duoi | tren | trai | phai | giua.
      --tam 0.6,0.4 = điểm cần giữ khi cắt khung (mặt người, nhân vật). Màu, font lấy từ brand.json nếu có.
      Ra kèm <ra>_xem_nho.jpg: ảnh bìa ở cỡ nhỏ như trên lưới video, để soát chữ còn đọc được không.
Cần ffmpeg, numpy, Pillow.
"""
import argparse, json, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
except ImportError as e:
    sys.exit("Thiếu thư viện: %s. Hỏi người dùng rồi cài: python -m pip install numpy pillow" % e)

KHO = {"16:9": (1280, 720), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}
FONT_MD = "BeVietnamPro-Black.ttf"


def khung_xam(video, fps, rong=320):
    i = C.thong_tin(video)
    cao = int(round(i["cao"] * rong / i["rong"] / 2)) * 2
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", "fps=%g,scale=%d:%d" % (fps, rong, cao),
                        "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(b) // (rong * cao * 3)
    return np.frombuffer(b[:n * rong * cao * 3], np.uint8).reshape(n, cao, rong, 3).astype(np.float32), i


def cham(F):
    """Điểm từng khung 0..1 và các thành phần."""
    L = F @ np.array([0.299, 0.587, 0.114], np.float32)
    lap = (4 * L[:, 1:-1, 1:-1] - L[:, :-2, 1:-1] - L[:, 2:, 1:-1] - L[:, 1:-1, :-2] - L[:, 1:-1, 2:])
    net = lap.reshape(len(F), -1).var(1)
    net = np.clip(net / (np.percentile(net, 90) + 1e-6), 0, 1)
    sang = L.reshape(len(F), -1).mean(1) / 255
    du_sang = np.clip(1 - np.abs(sang - 0.48) * 2.4, 0, 1)
    rg = F[..., 0] - F[..., 1]; yb = 0.5 * (F[..., 0] + F[..., 1]) - F[..., 2]
    mau = (np.sqrt(rg.reshape(len(F), -1).std(1) ** 2 + yb.reshape(len(F), -1).std(1) ** 2)
           + 0.3 * np.sqrt(rg.reshape(len(F), -1).mean(1) ** 2 + yb.reshape(len(F), -1).mean(1) ** 2))
    mau = np.clip(mau / 70, 0, 1)
    tp = np.clip(L.reshape(len(F), -1).std(1) / 60, 0, 1)
    d = np.abs(np.diff(L, axis=0)).reshape(len(F) - 1, -1).mean(1) if len(F) > 1 else np.zeros(0)
    d = np.concatenate([[d[0] if len(d) else 0], d]) if len(d) else np.zeros(len(F))
    d2 = np.maximum(d, np.concatenate([d[1:], [d[-1]]]))
    on = np.clip(1 - d2 / 25, 0, 1)
    diem = 0.32 * net + 0.2 * mau + 0.2 * on + 0.16 * du_sang + 0.12 * tp
    diem[sang < 0.06] = 0  # khung đen
    return diem, {"net": net, "mau": mau, "on_dinh": on, "du_sang": du_sang, "tuong_phan": tp}


def lenh_chon(a):
    C.can("ffmpeg", "ffprobe")
    fps = 4.0
    F, info = khung_xam(a.video, fps)
    if not len(F):
        sys.exit("Không đọc được khung nào từ " + a.video)
    diem, tp = cham(F)
    n = len(F)
    bo = int(0.3 * fps)
    if n > 2 * bo + 2:
        diem[:bo] = diem[-bo:] = 0
    cach = max(1.0, info["dai"] / (a.so * 2.5)) * fps
    chon = []
    for i in np.argsort(-diem):
        if diem[i] <= 0 or len(chon) >= a.so:
            break
        if all(abs(i - j) >= cach for j in chon):
            chon.append(int(i))
    chon.sort()
    goc = os.path.splitext(a.video)[0]
    tm = goc + "_bia"
    os.makedirs(tm, exist_ok=True)
    ds = []
    for k, i in enumerate(chon, 1):
        t = i / fps
        p = os.path.join(tm, "ung_vien_%02d.png" % k)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % t, "-i", a.video, "-frames:v", "1", p], check=True)
        ds.append({"so": k, "t": round(t, 2), "file": p, "diem": round(float(diem[i]), 3),
                   **{kk: round(float(v[i]), 2) for kk, v in tp.items()}})
    # tờ ứng viên
    cot = 3 if len(ds) > 4 else max(1, len(ds))
    hang = (len(ds) + cot - 1) // cot
    tw = 480
    th = int(tw * info["cao"] / info["rong"])
    if th > 480:
        th, tw = 480, int(480 * info["rong"] / info["cao"])
    to = Image.new("RGB", (cot * (tw + 12) + 12, hang * (th + 46) + 12), "#16181d")
    dr = ImageDraw.Draw(to)
    ft = C.font_pil(26, "BeVietnamPro-Bold.ttf")
    for k, d in enumerate(ds):
        x, y = 12 + (k % cot) * (tw + 12), 12 + (k // cot) * (th + 46)
        im = Image.open(d["file"]).convert("RGB").resize((tw, th))
        to.paste(im, (x, y))
        dr.text((x + 4, y + th + 6), "%d   %ss   điểm %.2f" % (d["so"], C.fmt_so(d["t"], 2), d["diem"]), font=ft, fill="#f2f2f2")
    p_to = goc + "_bia_ung_vien.jpg"
    to.save(p_to, quality=88)
    C.ghi_json(goc + "_bia_ung_vien.json", ds)
    print("%d khung ứng viên (điểm cao = nét, đủ sáng, màu tươi, không đang chuyển cảnh):" % len(ds))
    for d in ds:
        print("  %d. %ss  điểm %.2f  (nét %.2f, màu %.2f, ổn định %.2f)  %s" % (d["so"], C.fmt_so(d["t"], 2), d["diem"], d["net"], d["mau"], d["on_dinh"], d["file"]))
    print("Tờ ứng viên: %s. Claude xem tờ rồi chọn khung có chủ thể rõ, biểu cảm mạnh, có chỗ trống cho chữ." % p_to)


def cat_khung(im, W, H, tam):
    s = max(W / im.width, H / im.height)
    im = im.resize((max(W, round(im.width * s)), max(H, round(im.height * s))), Image.LANCZOS)
    cx, cy = tam
    x = int(min(max(cx * im.width - W / 2, 0), im.width - W))
    y = int(min(max(cy * im.height - H / 2, 0), im.height - H))
    return im.crop((x, y, x + W, y + H))


def tach_chu(chu):
    """'PHA *ĐỈNH* NHẤT' -> [(từ, có nhấn)]."""
    ra, nhan = [], False
    for m in re.finditer(r"\*|[^\s*]+", chu):
        t = m.group(0)
        if t == "*":
            nhan = not nhan
        else:
            ra.append((t, nhan))
    return ra


def xep_dong(tu, ft, rong_max):
    dong, cur = [], []
    for w in tu:
        thu = cur + [w]
        if cur and ft.getlength(" ".join(x for x, _ in thu)) > rong_max:
            dong.append(cur); cur = [w]
        else:
            cur = thu
    if cur:
        dong.append(cur)
    return dong


def lenh_tao(a):
    if not (a.video or a.anh):
        sys.exit("Cần --video (kèm --t) hoặc --anh")
    if a.video:
        C.can("ffmpeg")
        tmp = os.path.splitext(a.ra)[0] + "_khung_goc.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % (a.t or 0), "-i", a.video, "-frames:v", "1", tmp], check=True)
        im = Image.open(tmp).convert("RGB")
        os.remove(tmp)
    else:
        im = Image.open(a.anh).convert("RGB")
    if a.khung in KHO:
        W, H = KHO[a.khung]
    else:
        m = re.fullmatch(r"(\d+)x(\d+)", a.khung or "")
        if not m:
            sys.exit("--khung: 16:9, 9:16, 1:1, 4:5 hoặc RỘNGxCAO")
        W, H = int(m.group(1)), int(m.group(2))
    tam = tuple(float(v) for v in a.tam.split(",")) if a.tam else (0.5, 0.45)
    im = cat_khung(im, W, H, tam)
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im = ImageEnhance.Color(im).enhance(1.15)
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=3))
    p_b, br = C.brand_cho(a.video or a.anh, file=a.brand)
    mau_chu = a.mau_chu or C.lay(br, "mau.chu") or "#ffffff"
    mau_nhan = a.mau_nhan or C.lay(br, "mau.chinh") or "#ffd60a"
    f_ten = a.font or C.lay(br, "font.tieu_de") or FONT_MD
    if f_ten and not os.path.isabs(f_ten) and p_b and os.path.isfile(os.path.join(os.path.dirname(p_b), f_ten)):
        f_ten = os.path.join(os.path.dirname(p_b), f_ten)
    f_path = f_ten if os.path.isfile(f_ten) else (C.file_font(f_ten) or C.file_font(FONT_MD) or C.file_font())
    tu = tach_chu(a.chu or "")
    doc = H > W
    vt = a.vi_tri or ("tren" if doc else "duoi")
    ngang = vt in ("trai", "phai")
    rong_max = W * (0.52 if ngang else 0.88)
    cao_max = H * (0.62 if ngang else (0.30 if doc else 0.42))
    co = int(H * (0.11 if not doc else 0.075))
    while co > 14:
        ft = ImageFont.truetype(f_path, co)
        dong = xep_dong(tu, ft, rong_max)
        cao_dong = co * 1.08
        if len(dong) <= (4 if doc or ngang else 3) and len(dong) * cao_dong <= cao_max and \
                all(ft.getlength(" ".join(x for x, _ in d)) <= rong_max for d in dong):
            break
        co = int(co * 0.93)
    ft = ImageFont.truetype(f_path, co)
    dong = xep_dong(tu, ft, rong_max)
    # cân dòng: thu hẹp bề ngang đến khi sắp phải thêm dòng, để không sót một chữ lẻ ở dòng cuối
    lo, hi = rong_max * 0.4, rong_max
    for _ in range(14):
        giua = (lo + hi) / 2
        if len(xep_dong(tu, ft, giua)) <= len(dong):
            hi = giua
        else:
            lo = giua
    dong = xep_dong(tu, ft, hi)
    cao_khoi = len(dong) * co * 1.08
    le = int(min(W, H) * 0.06)
    if doc and vt == "tren":
        y0 = int(H * 0.12)  # chừa thanh trên của app dọc
    elif vt == "tren":
        y0 = le
    elif vt == "duoi":
        y0 = int(H - le - cao_khoi - (H * 0.2 if doc else 0))
    else:
        y0 = int((H - cao_khoi) / 2)
    # nền tối dần sau chữ để chữ nổi trên mọi khung
    if tu and a.phu > 0:
        ph = np.zeros((H, W), np.float32)
        if ngang:
            x = np.linspace(0, 1, W)
            g = np.clip(1 - x / 0.62, 0, 1) if vt == "trai" else np.clip((x - 0.38) / 0.62, 0, 1)
            ph[:] = g[None, :] ** 1.3
        else:
            yy = np.arange(H, dtype=np.float32)
            c0, c1 = y0 - co * 0.9, y0 + cao_khoi + co * 0.9
            g = np.clip(np.minimum((yy - c0 + co * 1.5) / (co * 1.5), (c1 + co * 1.5 - yy) / (co * 1.5)), 0, 1)
            ph[:] = g[:, None]
        lop_toi = Image.fromarray((ph * 255 * a.phu).astype(np.uint8))
        im = Image.composite(Image.new("RGB", (W, H), "#000000"), im, lop_toi)
    dr = ImageDraw.Draw(im)
    vien = max(2, int(co * 0.07))
    for k, d in enumerate(dong):
        rong_d = ft.getlength(" ".join(x for x, _ in d))
        if vt == "trai":
            x = le
        elif vt == "phai":
            x = W - le - rong_d
        else:
            x = (W - rong_d) / 2
        y = y0 + k * co * 1.08
        for w, nh in d:
            dr.text((x + co * 0.05, y + co * 0.07), w, font=ft, fill=(0, 0, 0, 160))  # bóng
            dr.text((x, y), w, font=ft, fill=mau_nhan if nh else mau_chu, stroke_width=vien, stroke_fill="#000000")
            x += ft.getlength(w + " ")
    q = 92
    while True:
        im.save(a.ra, quality=q, optimize=True) if a.ra.lower().endswith((".jpg", ".jpeg")) else im.save(a.ra)
        if os.path.getsize(a.ra) < 2 * 1024 * 1024 or q < 60 or not a.ra.lower().endswith((".jpg", ".jpeg")):
            break
        q -= 8
    # xem nhỏ: như trên lưới video của YouTube/TikTok
    nho = [(320, int(320 * H / W)), (168, int(168 * H / W))] if not doc else [(240, int(240 * H / W)), (120, int(120 * H / W))]
    to = Image.new("RGB", (sum(w for w, _ in nho) + 36, max(h for _, h in nho) + 24), "#ffffff")
    x = 12
    for w, h in nho:
        to.paste(im.resize((w, h), Image.LANCZOS), (x, 12)); x += w + 12
    p_nho = os.path.splitext(a.ra)[0] + "_xem_nho.jpg"
    to.save(p_nho, quality=88)
    print("Đã ghi %s (%dx%d, %d KB), chữ cỡ %d px, %d dòng ở %s. Xem cỡ nhỏ: %s" % (
        a.ra, W, H, os.path.getsize(a.ra) // 1024, co, len(dong), vt, p_nho))
    if co < H * 0.05:
        print("Lưu ý: chữ khá nhỏ so với khung; bớt chữ (ảnh bìa nên 2 đến 6 từ) để chữ to và đọc được ở cỡ nhỏ.")
    print("Khung giữ quanh điểm %s; muốn đổi chỗ cắt thì đặt --tam x,y (0..1)." % json.dumps(list(tam)))


def main():
    ap = argparse.ArgumentParser(description="Ảnh bìa từ video")
    sp = ap.add_subparsers(dest="lenh", required=True)
    p = sp.add_parser("chon"); p.add_argument("video"); p.add_argument("--so", type=int, default=6)
    p = sp.add_parser("tao")
    p.add_argument("--video"); p.add_argument("--t", type=float); p.add_argument("--anh")
    p.add_argument("--chu", default=""); p.add_argument("--khung", default="16:9"); p.add_argument("--vi-tri", choices=["duoi", "tren", "trai", "phai", "giua"])
    p.add_argument("--tam"); p.add_argument("--font"); p.add_argument("--mau-chu"); p.add_argument("--mau-nhan")
    p.add_argument("--phu", type=float, default=0.55, help="độ tối nền sau chữ 0..1")
    p.add_argument("--brand", help="brand.json ghi rõ (mặc định tự tìm cạnh file)")
    p.add_argument("--ra", required=True)
    a = ap.parse_args()
    (lenh_chon if a.lenh == "chon" else lenh_tao)(a)


if __name__ == "__main__":
    main()
