#!/usr/bin/env python3
"""Công cụ thiết kế cho video: xem chủ đề, tạo bảng màu từ màu thương hiệu, kiểm tương phản.

  python thiet_ke.py chu-de [--ra bang_chu_de.jpg]                 # liệt kê / vẽ bảng mẫu 7 chủ đề của hk-motion
  python thiet_ke.py bang-mau "#ff4d00" [--nen toi|sang] [--font PlusJakartaSans] [--ra chu_de_rieng.json] [--anh mau.jpg]
  python thiet_ke.py tuong-phan "#ffffff" "#1d1f2b"                 # tỉ lệ tương phản WCAG, đạt hay không

Chủ đề riêng (file .json) dùng được ngay: trong canh.json đặt "chu_de": "duong/dan/chu_de_rieng.json".
Màu tính trong không gian OKLCH (cảm nhận đều mắt), công thức công khai của OKLab.
"""
import argparse
import json
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

GOC = os.path.dirname(os.path.abspath(__file__))
MOTION = os.path.normpath(os.path.join(GOC, "..", "..", "hk-motion"))


def hex_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_hex(c):
    return "#%02x%02x%02x" % tuple(int(round(max(0, min(1, x)) * 255)) for x in c)


def _lin(x):
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def _gam(x):
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def rgb_oklch(c):
    r, g, b = (_lin(x) for x in c)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def oklch_rgb(L, C, H):
    """OKLCH -> sRGB, giảm độ rực đến khi nằm trong dải màu hiển thị được."""
    for _ in range(40):
        a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
        l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
        g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
        bl = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
        if min(r, g, bl) >= -1e-4 and max(r, g, bl) <= 1 + 1e-4:
            return tuple(_gam(max(0, min(1, x))) for x in (r, g, bl))
        C *= 0.9
    return tuple(_gam(max(0, min(1, x))) for x in (r, g, bl))


def do_sang(c):
    r, g, b = (_lin(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def tuong_phan(a, b):
    la, lb = sorted((do_sang(a), do_sang(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def chu_tren(nen):
    """Trắng hay gần đen đọc rõ hơn trên nền này."""
    return "#ffffff" if tuong_phan((1, 1, 1), nen) >= tuong_phan((0.07, 0.07, 0.09), nen) else "#111318"


def bang_mau(goc_hex, nen="toi", font="PlusJakartaSans"):
    c = hex_rgb(goc_hex)
    L, C, H = rgb_oklch(c)
    C = max(C, 0.06)
    toi = nen == "toi"
    o = lambda l, cc, h: rgb_hex(oklch_rgb(l, cc, h % 360))
    if toi:
        nen1, nen2 = o(0.24, min(C * 0.35, 0.05), H), o(0.14, min(C * 0.2, 0.025), H)
        nen3 = o(0.22, min(C * 0.3, 0.045), H + 40)
        chu, chu_phu = "#ffffff", o(0.78, 0.02, H)
        nhan = o(max(L, 0.7), C, H)
        the, vien = "#ffffff12", "#ffffff22"
        luoi = "#ffffff1f"
        tang, giam = "#3dd68c", "#ff6369"
    else:
        nen1, nen2 = o(0.985, 0.006, H), o(0.94, 0.012, H)
        nen3 = o(0.97, 0.01, H + 40)
        chu, chu_phu = o(0.2, 0.02, H), o(0.48, 0.02, H)
        nhan = o(min(L, 0.58), C, H)
        the, vien = "#ffffffd9", "#0000001a"
        luoi = "#00000017"
        tang, giam = "#18794e", "#ce2c31"
    nhan_2 = o(max(0.6, min(0.8, L)) if toi else 0.55, C * 0.9, H + 150)
    # bảng màu biểu đồ: xoay sắc độ đều quanh màu gốc, độ sáng xen kẽ để người mù màu vẫn tách được
    bd = [o((0.74 if toi else 0.58) + (0.06 if i % 2 else 0) * (1 if toi else -1), max(0.1, min(C, 0.17)), H + i * 360 / 7) for i in range(7)]
    bd = [rgb_hex(hex_rgb(nhan))] + bd[1:]
    cd = {"mo_ta": "Chủ đề riêng từ màu %s (%s)" % (goc_hex, "nền tối" if toi else "nền sáng"),
          "nen": [{"toa_sang": [nen1, nen2], "tam": [0.5, 0.25]} if toi else {"chuyen_mau": [nen1, nen2], "goc": 170},
                  {"toa_sang": [nen3, nen2], "tam": [0.3, 0.2]} if toi else {"chuyen_mau": [nen3, nen2], "goc": 160}],
          "mau": {"chu": chu, "chu_phu": chu_phu, "nhan": nhan, "nhan_2": nhan_2, "tang": tang, "giam": giam,
                  "the": the, "vien_the": vien, "luoi": luoi},
          "bieu_do": bd,
          "font": {"tieu_de": "%s:800" % font, "noi_dung": "%s:500" % font, "so": "%s:800" % font, "nhan": "%s:700" % font},
          "bo_goc": 28, "kinh": 22 if toi else 18, "bong_chu": {"mo": 0.5, "nhoe_ti_le": 0.08, "lech_ti_le": 0.05} if toi else False}
    kiem = []
    nen_tb = hex_rgb(nen1)
    for ten, m in (("chữ chính", chu), ("chữ phụ", chu_phu), ("màu nhấn", nhan)):
        tp = tuong_phan(hex_rgb(m), nen_tb)
        kiem.append((ten, m, round(tp, 2), "đạt" if tp >= 4.5 else ("đạt cho chữ to" if tp >= 3 else "KHÔNG ĐẠT")))
    return cd, kiem


def doc_chu_de():
    p = C.FILE_CHU_DE
    if not os.path.isfile(p):
        raise SystemExit("Không thấy hk-chung/assets/thiet_ke/chu_de.json (bộ skill cài thiếu, cài lại bản đầy đủ).")
    return json.load(open(p, encoding="utf-8"))


def ve_bang(ds, ra):
    """Vẽ bảng mẫu: mỗi chủ đề một ô 9:16 nhỏ với tiêu đề, nội dung, số, nút nhấn và dải màu biểu đồ."""
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, os.path.join(MOTION, "scripts"))
    try:
        import motion as M
        tim = lambda f: M.tim_font(f, ".")
        lam_font = M.font
    except Exception:
        tim, lam_font = None, None
    w, h, pad = 360, 640, 24
    im = Image.new("RGB", (pad + len(ds) * (w + pad), h + 2 * pad + 40), (24, 24, 28))
    d = ImageDraw.Draw(im)
    for i, (ten, cd) in enumerate(ds):
        x0 = pad + i * (w + pad)
        n = cd["nen"][0]
        cs = n.get("toa_sang") or n.get("chuyen_mau")
        a, b = hex_rgb(cs[0]), hex_rgb(cs[1])
        for y in range(h):
            t = y / h
            d.line([(x0, pad + y), (x0 + w, pad + y)], fill=tuple(int(255 * (a[k] * (1 - t) + b[k] * t)) for k in range(3)))
        def F(vai, co):
            try:
                return lam_font(tim(cd["font"][vai]), co)
            except Exception:
                return ImageFont.load_default()
        m = cd["mau"]
        d.text((x0 + 24, pad + 40), "Tiêu đề lớn", font=F("tieu_de", 44), fill=m["chu"])
        d.text((x0 + 24, pad + 100), "Nội dung đọc dễ, dấu tiếng Việt", font=F("noi_dung", 22), fill=m["chu_phu"])
        d.rounded_rectangle([x0 + 24, pad + 160, x0 + w - 24, pad + 330], radius=cd.get("bo_goc", 24) // 2,
                            fill=None, outline=m["chu_phu"], width=1)
        d.text((x0 + 44, pad + 180), "Doanh thu", font=F("nhan", 20), fill=m["chu_phu"])
        d.text((x0 + 44, pad + 210), "24,1 tỷ", font=F("so", 64), fill=m["chu"])
        d.rounded_rectangle([x0 + 44, pad + 290, x0 + 140, pad + 318], radius=14, fill=m["tang"])
        d.text((x0 + 92, pad + 304), "+32%", font=F("nhan", 18), fill=chu_tren(hex_rgb(m["tang"])), anchor="mm")
        for j, c in enumerate(cd["bieu_do"][:6]):
            bh = 60 + 30 * ((j * 37) % 5)
            d.rounded_rectangle([x0 + 34 + j * 50, pad + 560 - bh, x0 + 70 + j * 50, pad + 560], radius=6, fill=c)
        d.rounded_rectangle([x0 + 24, pad + 360, x0 + 200, pad + 410], radius=25, fill=m["nhan"])
        d.text((x0 + 112, pad + 385), "Nút nhấn", font=F("nhan", 20), fill=chu_tren(hex_rgb(m["nhan"])), anchor="mm")
        d.text((x0, pad + h + 10), ten, font=ImageFont.load_default(), fill=(230, 230, 230))
    im.save(ra, quality=90)


def main():
    ap = argparse.ArgumentParser(description="Công cụ thiết kế cho video")
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("chu-de")
    a.add_argument("--ra")
    a = sub.add_parser("bang-mau")
    a.add_argument("mau")
    a.add_argument("--nen", choices=["toi", "sang"], default="toi")
    a.add_argument("--font", default="PlusJakartaSans")
    a.add_argument("--ra")
    a.add_argument("--anh", help="vẽ ảnh mẫu của chủ đề vừa tạo")
    a = sub.add_parser("tuong-phan")
    a.add_argument("mau_chu")
    a.add_argument("mau_nen")
    g = ap.parse_args()
    if g.lenh == "tuong-phan":
        tp = tuong_phan(hex_rgb(g.mau_chu), hex_rgb(g.mau_nen))
        print("Tương phản %.2f:1  |  chữ thường (cần 4,5): %s  |  chữ to từ 40px (cần 3): %s  |  AAA (cần 7): %s"
              % (tp, "đạt" if tp >= 4.5 else "không", "đạt" if tp >= 3 else "không", "đạt" if tp >= 7 else "không"))
        return
    if g.lenh == "chu-de":
        D = doc_chu_de()
        for ten, cd in D["chu_de"].items():
            print("%-14s %s | font %s | nhấn %s" % (ten, cd.get("mo_ta", ""), cd["font"]["tieu_de"], cd["mau"]["nhan"]))
        if g.ra:
            ve_bang(list(D["chu_de"].items()), g.ra)
            print("Bảng mẫu: %s" % g.ra)
        return
    cd, kiem = bang_mau(g.mau, g.nen, g.font)
    for ten, m, tp, kq in kiem:
        print("%-9s %s  tương phản %.2f:1  %s" % (ten, m, tp, kq))
    print("Màu biểu đồ: %s" % ", ".join(cd["bieu_do"]))
    if g.ra:
        json.dump(cd, open(g.ra, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Đã lưu chủ đề: %s  (trong canh.json: \"chu_de\": \"%s\")" % (g.ra, g.ra))
    else:
        print(json.dumps(cd, ensure_ascii=False, indent=1))
    if g.anh:
        ve_bang([("rieng " + g.mau, cd)], g.anh)
        print("Ảnh mẫu: %s" % g.anh)


if __name__ == "__main__":
    main()
