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

Hoàn thiện một lượt (từ bản sạch không chữ: màu, logo, phụ đề, độ lớn tiếng, đổi khung, mã hoá MỘT lần mỗi nền tảng):
  python xuat_nen_tang.py ban_sach.mp4 --hoan-thien --preset youtube-1080 tiktok-9x16 --phu-de loi_chu.json
  --hoan-thien lấy mặc định từ brand.json của dự án (mau_anh.lut/manh_lut, logo.*, am_thanh.lufs/true_peak, xuat.preset);
  ghi rõ thì thắng: --lut tong.cube --manh-lut 0.8 --logo logo.png --logo-vi-tri tren-phai --logo-px 120
  --lufs -14 --tp -1 --phu-de x_chu.json (dựng lại phụ đề đúng cỡ cho TỪNG khung) hoặc x.ass (dùng nguyên)
  --khung-file x_bo_loc.json: đường bám mặt/chuyển động từ hk-doi-khung-doc (doi_khung.py --chi-bo-loc)
File preset riêng (JSON): {"ten-preset": {"w":..,"h":..,"fps":..,"vcodec":"h264|hevc|prores|prores-alpha",
  "crf":18 | "kbps":..., "muc_tieu_mb":..., "akbps":192, "vung_an_toan":[trai,tren,phai,duoi] (tỉ lệ 0-1)}}
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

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
    C.can(ten)


def probe(f):
    i = C.thong_tin(f)
    return i["rong"], i["cao"], i["r_frame_rate"], i["dai"], i["co_tieng"]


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


# ----------------------------------------------------------------------------- hoàn thiện một lượt

PHU_DE_PY = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-phu-de",
                                          "scripts", "phu_de.py"))


def thoat(p):
    """Đường dẫn trong bộ lọc ffmpeg (Windows C\\:/..., có dấu nháy)."""
    return os.path.abspath(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def lut_pha(lut, k, tam):
    """File .cube mới = k phần LUT + (1-k) phần giữ nguyên màu. Pha sẵn trong file thay vì trộn hai luồng hình
    lúc dựng (blend tốn gấp đôi thời gian ở 1080p)."""
    if k >= 0.999:
        return lut
    dong, n, lo, hi, so = [], None, [0.0] * 3, [1.0] * 3, []
    with open(lut, encoding="utf-8", errors="replace") as f:
        for x in f:
            t = x.strip()
            if not t or t.startswith("#"):
                continue
            u = t.upper()
            if u.startswith("LUT_3D_SIZE"):
                n = int(t.split()[1])
            elif u.startswith("DOMAIN_MIN"):
                lo = [float(v) for v in t.split()[1:4]]
            elif u.startswith("DOMAIN_MAX"):
                hi = [float(v) for v in t.split()[1:4]]
            elif u.startswith(("TITLE", "LUT_1D", "LUT_3D_INPUT_RANGE")):
                if u.startswith("LUT_1D"):
                    return lut  # LUT 1D: dùng nguyên, không pha
                dong.append(t)
            else:
                try:
                    so.append([float(v) for v in t.split()[:3]])
                except ValueError:
                    dong.append(t)
    if not n or len(so) != n ** 3:
        print("!! Không đọc được %s để pha độ mạnh, dùng nguyên LUT." % os.path.basename(lut))
        return lut
    ra = os.path.join(tam, "lut_pha_%d.cube" % int(round(k * 100)))
    with open(ra, "w", encoding="utf-8") as f:
        f.write("LUT_3D_SIZE %d\n" % n)
        f.write("DOMAIN_MIN %g %g %g\nDOMAIN_MAX %g %g %g\n" % tuple(lo + hi))
        i = 0
        for bb in range(n):
            for gg in range(n):
                for rr in range(n):
                    goc = [lo[c] + (hi[c] - lo[c]) * v / (n - 1) for c, v in enumerate((rr, gg, bb))]
                    f.write("%.6f %.6f %.6f\n" % tuple(goc[c] * (1 - k) + so[i][c] * k for c in range(3)))
                    i += 1
    return ra


def vi_tri_logo(vt, le):
    x = {"trai": str(le), "phai": "W-w-%d" % le, "giua": "(W-w)/2"}
    y = {"tren": str(le), "duoi": "H-h-%d" % le, "giua": "(H-h)/2"}
    a, _, b = (vt or "tren-phai").partition("-")
    return x.get(b or "phai", x["phai"]), y.get(a, y["tren"])


def thiet_lap_hoan_thien(a, vao):
    """Gom lựa chọn hoàn thiện: ghi rõ trên dòng lệnh thắng, rồi tới brand.json (khi --hoan-thien)."""
    b = {}
    p_brand = None
    if a.hoan_thien and not a.khong_brand:
        p_brand, b = C.brand_cho(vao)
    goc_b = os.path.dirname(p_brand) if p_brand else "."

    def duong(v):
        if not v or str(v).startswith("Duong/den"):
            return None
        return v if os.path.isabs(v) else os.path.join(goc_b, v)
    ht = {
        "lut": a.lut or duong(C.lay(b, "mau_anh.lut")),
        "manh_lut": a.manh_lut if a.manh_lut is not None else float(C.lay(b, "mau_anh.manh_lut", 1.0)),
        "logo": a.logo or duong(C.lay(b, "logo.file")),
        "logo_vi_tri": a.logo_vi_tri or C.lay(b, "logo.vi_tri", "tren-phai"),
        "logo_px": a.logo_px or C.lay(b, "logo.nho_nhat_px"),
        "logo_le": a.logo_le if a.logo_le is not None else C.lay(b, "logo.le_px", 48),
        "lufs": a.lufs if a.lufs is not None else C.lay(b, "am_thanh.lufs"),
        "tp": a.tp if a.tp is not None else C.lay(b, "am_thanh.true_peak", -1.0),
        "phu_de": a.phu_de, "phu_de_mau": a.phu_de_mau,
        "brand": p_brand if (p_brand and not a.khong_brand) else None,
    }
    for k in ("lut", "logo", "phu_de"):
        if ht[k] and not os.path.isfile(ht[k]):
            sys.exit("Không thấy file %s: %s" % (k, ht[k]))
    return ht


def ass_cho_khung(ht, w, h, tam, ten):
    """File .ass đúng cỡ khung w x h: .ass có sẵn thì dùng nguyên; lời chép từng chữ thì dựng lại cho khung này."""
    pd = ht["phu_de"]
    if not pd:
        return None
    if pd.lower().endswith(".ass"):
        return pd
    d = os.path.join(tam, "pd_" + ten)
    os.makedirs(d, exist_ok=True)
    chep = os.path.join(d, "loi_chu.json")
    shutil.copyfile(pd, chep)
    lenh = [sys.executable, PHU_DE_PY, "dung", chep, "--kt", "%dx%d" % (w, h), "--khong-brand"]
    if ht["phu_de_mau"]:
        lenh += ["--mau", ht["phu_de_mau"]]
    if ht["brand"]:
        lenh += ["--kieu", ht["brand"]]
    C.chay_ra(lenh)
    return os.path.join(d, "loi.ass")


def lenh_hoan_thien(a, ht, vao, p, w, h, sw, sh, co_tieng, dur, khung_file, tam, ten, ra, loc_tieng):
    """Một lệnh ffmpeg: [màu] -> [đổi khung] -> [fps] -> [logo] -> [phụ đề] -> mã hoá; tiếng chuẩn độ lớn."""
    vao_ff = ["-i", os.path.abspath(vao)]
    fc = []
    nhan = "0:v"
    if ht["lut"]:
        k = max(0.0, min(1.0, float(ht["manh_lut"])))
        fc.append("[%s]lut3d=file='%s'[m]" % (nhan, thoat(lut_pha(ht["lut"], k, tam))))
        nhan = "m"
    if khung_file:
        kf = khung_file["fc"]
        if khung_file.get("lenh"):
            with open(os.path.join(tam, "lenh.txt"), "w", encoding="utf-8") as f:
                f.write(khung_file["lenh"])
        kw, kh = khung_file["w"], khung_file["h"]
        chuoi = kf.replace("[0:v]", "[%s]" % nhan, 1)
        chuoi = chuoi[:chuoi.rfind("[v]")] + "[k0]"
        fc.append(chuoi)
        if (kw, kh) != (w, h):
            if abs(kw / kh - w / h) > 0.01:
                sys.exit("--khung-file làm cho khung %dx%d, preset %s là %dx%d (khác tỉ lệ)." % (kw, kh, ten, w, h))
            fc.append("[k0]scale=%d:%d:flags=lanczos,setsar=1[k]" % (w, h))
        else:
            fc.append("[k0]null[k]")
    else:
        bl, _ = bo_loc_khung(sw, sh, w, h, a.khung, a.tam_x, a.tam_y)
        fc.append("[%s]%s[k]" % (nhan, bl))
    nhan = "k"
    fps = a.fps or p.get("fps")
    if fps:
        fc.append("[k]fps=%s[kf]" % fps)
        nhan = "kf"
    if ht["logo"]:
        vao_ff += ["-i", os.path.abspath(ht["logo"])]
        lw = int(round(max(float(ht["logo_px"] or 0), min(w, h) * 0.11)))
        x, y = vi_tri_logo(ht["logo_vi_tri"], int(round(float(ht["logo_le"]) * min(w, h) / 1080)))
        fc.append("[1:v]scale=%d:-1:flags=lanczos,format=rgba[lg0]" % lw)
        fc.append("[%s][lg0]overlay=%s:%s:format=auto[lo]" % (nhan, x, y))
        nhan = "lo"
    ass = ass_cho_khung(ht, w, h, tam, ten)
    if ass:
        loc = "subtitles='%s'" % thoat(ass)
        if os.path.isdir(C.THU_MUC_FONT):
            loc += ":fontsdir='%s'" % thoat(C.THU_MUC_FONT)
        fc.append("[%s]%s[pd]" % (nhan, loc))
        nhan = "pd"
    fc.append("[%s]format=yuv420p[vra]" % nhan if p["vcodec"] in ("h264", "hevc") else "[%s]null[vra]" % nhan)
    akbps = p.get("akbps", 192)
    vargs, aargs, _ = ma_hoa(p, dur, akbps)
    cmd = ["ffmpeg", "-v", "error", "-y"] + vao_ff + ["-filter_complex", ";".join(fc), "-map", "[vra]"]
    if co_tieng:
        cmd += ["-map", "0:a:0"]
        if loc_tieng:
            cmd += ["-af", loc_tieng, "-ar", "48000"]  # loudnorm đổi tần số mẫu lên 192 kHz, đưa về 48 kHz
        cmd += aargs
    else:
        cmd += ["-an"]
    cmd += vargs
    if ra.endswith(".mp4"):
        cmd += ["-movflags", "+faststart"]
    return cmd + [os.path.abspath(ra)]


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
    g = ap.add_argument_group("hoàn thiện một lượt")
    g.add_argument("--hoan-thien", action="store_true", help="màu, logo, phụ đề, độ lớn tiếng lấy mặc định từ brand.json")
    g.add_argument("--lut", help="file .cube")
    g.add_argument("--manh-lut", type=float, help="0 đến 1 (mặc định brand.json, không có thì 1)")
    g.add_argument("--logo", help="file logo .png nền trong suốt")
    g.add_argument("--logo-vi-tri", choices=["tren-phai", "tren-trai", "duoi-phai", "duoi-trai", "tren-giua", "duoi-giua"])
    g.add_argument("--logo-px", type=int, help="bề ngang logo nhỏ nhất (px)")
    g.add_argument("--logo-le", type=int, help="lề logo (px, tính cho khung 1080)")
    g.add_argument("--lufs", type=float, help="chuẩn độ lớn tiếng (vd -14), đo một lần cho mọi đầu ra")
    g.add_argument("--tp", type=float, help="true peak tối đa (mặc định -1)")
    g.add_argument("--phu-de", help="lời chép từng chữ _chu.json (dựng lại theo từng khung) hoặc file .ass")
    g.add_argument("--phu-de-mau", help="kiểu có tên của hk-phu-de, vd nay-vang")
    g.add_argument("--khung-file", help="file _bo_loc.json từ doi_khung.py --chi-bo-loc (bám mặt, chuyển động)")
    g.add_argument("--khong-brand", action="store_true", help="không đọc brand.json của dự án")
    a = ap.parse_args()
    ps = dict(PRESET)
    if a.preset_file:
        with open(a.preset_file, encoding="utf-8") as fh:
            d = json.load(fh)
        d = d.get("xuat", {}).get("preset_rieng", d) if "xuat" in d else d  # nhận cả brand.json
        ps.update({x: y for x, y in d.items() if not x.startswith("_")})
    elif a.vao and not a.khong_brand:  # preset riêng và danh sách preset quen dùng trong brand.json của dự án
        _, b = C.brand_cho(a.vao, muc="xuat")
        ps.update({x: y for x, y in (b.get("preset_rieng") or {}).items() if not x.startswith("_")})
        if not a.preset and b.get("preset") and not a.soat_vung_an_toan:
            a.preset = list(b["preset"])
            print("Preset theo brand.json:", ", ".join(a.preset))
    if a.ds or not a.vao:
        for k, v in ps.items():
            print(f"{k:16s} {v}")
        return
    can("ffmpeg"); can("ffprobe")
    sw, sh, sfps, dur, co_tieng = probe(a.vao)
    goc = os.path.splitext(os.path.basename(a.vao))[0]
    os.makedirs(a.ra, exist_ok=True)
    mot_luot = (a.hoan_thien or a.lut or a.logo or a.phu_de or a.lufs is not None or a.khung_file) and not a.soat_vung_an_toan
    if mot_luot:
        ht = thiet_lap_hoan_thien(a, a.vao)
        khung_file = None
        if a.khung_file:
            with open(a.khung_file, encoding="utf-8") as fh:
                khung_file = json.load(fh)
        loc_tieng = None
        if co_tieng and ht["lufs"] is not None:
            loc_tieng = C.do_loudnorm(a.vao, float(ht["lufs"]), float(ht["tp"]))
        co = [x for x, y in (("màu %s" % os.path.basename(ht["lut"] or ""), ht["lut"]),
                             ("logo", ht["logo"]), ("phụ đề", ht["phu_de"]),
                             ("tiếng %s LUFS" % ht["lufs"], loc_tieng), ("bám khung", khung_file)) if y]
        print("Hoàn thiện một lượt:", ", ".join(co) if co else "chỉ đổi khung và mã hoá")
        tam = tempfile.mkdtemp(prefix="hoanthien_")
        try:
            for ten in a.preset:
                if ten not in ps:
                    sys.exit(f"Không có preset '{ten}'. Xem --ds.")
                p = ps[ten]
                w, h = p.get("w", sw), p.get("h", sh)
                duoi = ma_hoa(p, dur, p.get("akbps", 192))[2]
                ra = os.path.join(a.ra, f"{goc}_{ten}{duoi}")
                t0 = time.time()
                cmd = lenh_hoan_thien(a, ht, a.vao, p, w, h, sw, sh, co_tieng, dur, khung_file, tam, ten, ra, loc_tieng)
                C.chay_ra(cmd, cwd=tam)
                print(f"Đã ghi {ra}  ({w}x{h}, {os.path.getsize(ra) / 1048576:.1f} MB, {time.time() - t0:.1f}s)")
        finally:
            shutil.rmtree(tam, ignore_errors=True)
        return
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
