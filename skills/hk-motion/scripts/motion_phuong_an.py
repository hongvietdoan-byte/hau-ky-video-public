# -*- coding: utf-8 -*-
"""motion_phuong_an.py: dựng 2 đến 4 phương án cho một cảnh để người dùng chọn, rồi áp phương án đã chọn.

Trong canh.json, một cảnh có thể thêm "phuong_an": danh sách cách làm khác cho cảnh đó. Mỗi phương án chỉ ghi phần
khác so với cảnh gốc (ghi đè từng khoá của cảnh: "lop", "nen", "camera", "dai", "hieu_ung"...), cộng "ten" và
"mo_ta" ngắn. Cảnh gốc là phương án A.

  {"dai": 4, "lop": [...], "phuong_an": [
      {"ten": "B", "mo_ta": "chữ đập, nền trắng", "nen": "#f5f5f5", "lop": [...]},
      {"ten": "C", "mo_ta": "camera đẩy vào", "camera": {"tu": {"zoom": 1}, "den": {"zoom": 1.2}}}]}

  motion.py phuong-an canh.json --canh 3 [--chi-anh]   # tờ so sánh (ảnh) + video so sánh đặt cạnh nhau
  motion.py chon canh.json --canh 3 --pa B              # áp phương án B vào cảnh 3, bỏ danh sách phương án

Khoá "phuong_an" không làm cảnh bị dựng lại: máy dựng bỏ qua nó khi tính dấu của cảnh.
"""
import copy, json, os, shutil, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_dung import Dung, tc  # noqa: E402
import hk_chung as C  # noqa: E402

TEN_MAC_DINH = "ABCDEF"
KHOA_RIENG = ("ten", "mo_ta")


def doc(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


ghi = C.ghi_json


def cac_phuong_an(canh):
    """[(tên, mô tả, cảnh đầy đủ)]: A là cảnh gốc, sau đó từng phương án đã ghi đè lên cảnh gốc."""
    goc = {k: v for k, v in canh.items() if k != "phuong_an"}
    ra = [(goc.get("ten_phuong_an", "A"), canh.get("mo_ta_goc", "bản hiện tại"), goc)]
    for j, pa in enumerate(canh.get("phuong_an") or []):
        c = copy.deepcopy(goc)
        c.update({k: copy.deepcopy(v) for k, v in pa.items() if k not in KHOA_RIENG})
        ra.append((str(pa.get("ten") or TEN_MAC_DINH[j + 1]), pa.get("mo_ta", ""), c))
    return ra


def ban_rieng(spec, i, canh, goc_du_an):
    """File cảnh dựng riêng cảnh thứ i (đếm từ 0), cho ra khung y như trong cả video: cùng gốc, nền theo số cảnh,
    nhịp và hiệu ứng cả video dời về đầu cảnh. Không tiếng, không chuyển cảnh vào."""
    bd = C.tl_motion(spec["canh"])[0][i]
    g = {k: copy.deepcopy(v) for k, v in spec.items() if k not in ("canh", "am_thanh")}
    if g.get("nhip"):
        g["nhip"] = [round(b - bd, 4) for b in g["nhip"] if b - bd >= -0.5]
    hu = []
    for h in g.get("hieu_ung") or []:
        h = dict(h)
        if "bd" in h:
            h["bd"] = round(float(h["bd"]) - bd, 4)
        if isinstance(h.get("luc"), list):
            h["luc"] = [round(float(x) - bd, 4) for x in h["luc"] if float(x) - bd >= 0]
        hu.append(h)
    if hu:
        g["hieu_ung"] = hu
    g["thu_muc_goc"] = g.get("thu_muc_goc") or goc_du_an
    g["so_canh_truoc"] = int(spec.get("so_canh_truoc", 0)) + i
    c = dict(canh)
    c.pop("chuyen_canh", None)
    g["canh"] = [c]
    return g


def font(co):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(C.file_font(), co)
    except Exception:
        return ImageFont.load_default()


def nhan_png(ten_list, o_w, cao, ra):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (o_w * len(ten_list), cao), (20, 20, 24))
    d = ImageDraw.Draw(im)
    f = font(max(14, cao // 2))
    for j, t in enumerate(ten_list):
        w = d.textlength(t, font=f)
        d.text((j * o_w + (o_w - w) / 2, cao * 0.22), t, font=f, fill=(255, 214, 10))
    im.save(ra)


def lenh_phuong_an(spec_path, so_canh, chi_anh=False, luong=None):
    from PIL import Image, ImageDraw
    import numpy as np
    spec = doc(spec_path)
    goc = os.path.dirname(os.path.abspath(spec_path))
    i = so_canh - 1
    if not 0 <= i < len(spec.get("canh", [])):
        sys.exit("Không có cảnh %d (file có %d cảnh)." % (so_canh, len(spec.get("canh", []))))
    ds = cac_phuong_an(spec["canh"][i])
    if len(ds) < 2:
        sys.exit("Cảnh %d chưa có \"phuong_an\". Thêm 1 đến 3 phương án vào cảnh này trong canh.json (xem "
                 "references/phuong-an-va-chinh-tay.md)." % so_canh)
    if len(ds) > 4:
        sys.exit("Tối đa 4 phương án một lần (cảnh %d có %d)." % (so_canh, len(ds)))
    tm = os.path.join(goc, ".phuong_an", "%s_c%02d" % (os.path.splitext(os.path.basename(spec_path))[0], so_canh))
    os.makedirs(tm, exist_ok=True)
    hang, vids = [], []
    for ten, mo_ta, canh in ds:
        p = os.path.join(tm, "%s.json" % ten)
        ghi(p, ban_rieng(spec, i, canh, goc))
        D = Dung(p, "nhap")
        ks = []
        for f in (0.2, 0.5, 0.85):
            t = min(D.tong * f, D.tong - 1e-3)
            arr, _, _, _ = D.khung(t)
            ks.append((t, Image.fromarray(np.asarray(D.hoan_thien(arr, int(t * D.fps))))))
        hang.append((ten, mo_ta, D.tong, ks))
        if not chi_anh:
            v = os.path.join(tm, "%s.mp4" % ten)
            lenh = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion.py"), "dung", p,
                    "--ra", v, "--chat-luong", "nhap"] + (["--luong", str(luong)] if luong else [])
            r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                sys.exit("Dựng phương án %s lỗi: %s" % (ten, (r.stderr or r.stdout)[-500:]))
            vids.append((ten, v, D.tong))
    # tờ so sánh: mỗi phương án một hàng, 3 khung
    w0, h0 = hang[0][3][0][1].size
    s = (260 if h0 > w0 else 360) / w0
    o_w, o_h, lab = int(w0 * s), int(h0 * s), 34
    W = 8 + 3 * (o_w + 8) + 8
    H = 8 + len(hang) * (lab + o_h + 12)
    tam = Image.new("RGB", (W, H), (24, 24, 28))
    dr = ImageDraw.Draw(tam)
    f1, f2 = font(20), font(14)
    for j, (ten, mo_ta, dai, ks) in enumerate(hang):
        y = 8 + j * (lab + o_h + 12)
        dr.text((10, y + 6), "Phương án %s: %s (%.1f s)" % (ten, mo_ta or "", dai), font=f1, fill=(255, 214, 10))
        for k, (t, im) in enumerate(ks):
            x = 8 + k * (o_w + 8)
            tam.paste(im.convert("RGB").resize((o_w, o_h)), (x, y + lab))
            dr.text((x + 4, y + lab + 4), tc(t), font=f2, fill=(255, 255, 255))
    anh = os.path.join(goc, "phuong_an_c%02d.jpg" % so_canh)
    tam.save(anh, quality=90)
    C.ban_nho(anh)
    dong = ["Cảnh %d có %d phương án: %s" % (so_canh, len(hang), "; ".join(
        "%s %s(%.1f s)" % (t, (m + " ") if m else "", d) for t, m, d, _ in hang))]
    dong.append("Tờ so sánh: %s (bản nhỏ %s)" % (os.path.basename(anh), os.path.basename(anh).replace(".jpg", "_nho.jpg")))
    if vids:
        ra_v = os.path.join(goc, "phuong_an_c%02d.mp4" % so_canh)
        dai_max = max(d for _, _, d in vids)
        w1, h1 = C.kich_thuoc(vids[0][1])
        nhan = os.path.join(tm, "_nhan.png")
        cao_nhan = max(28, h1 // 18) // 2 * 2
        nhan_png(["Phương án %s" % t for t, _, _ in vids], w1, cao_nhan, nhan)
        vao, loc = [], []
        for k, (t, v, d) in enumerate(vids):
            vao += ["-i", v]
            loc.append("[%d:v]scale=%d:%d,setsar=1,tpad=stop_mode=clone:stop_duration=%.3f[v%d]" % (k, w1, h1, dai_max - d + 0.05, k))
        n = len(vids)
        loc.append("%shstack=inputs=%d[ngang]" % ("".join("[v%d]" % k for k in range(n)), n))
        loc.append("[%d:v]loop=-1:1,setsar=1[nh];[nh][ngang]vstack=inputs=2:shortest=1[ra]" % n)
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + vao + ["-i", nhan, "-filter_complex", ";".join(loc), "-map", "[ra]",
                        "-t", "%.3f" % dai_max, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                        ra_v], check=True)
        dong.append("Video so sánh đặt cạnh nhau: %s" % os.path.basename(ra_v))
    dong.append("Chọn: motion.py chon %s --canh %d --pa <tên>" % (os.path.basename(spec_path), so_canh))
    print("\n".join(dong))


def lenh_chon(spec_path, so_canh, ten):
    spec = doc(spec_path)
    i = so_canh - 1
    if not 0 <= i < len(spec.get("canh", [])):
        sys.exit("Không có cảnh %d." % so_canh)
    ds = cac_phuong_an(spec["canh"][i])
    hop = [x for x in ds if x[0].lower() == str(ten).lower()]
    if not hop:
        sys.exit("Cảnh %d không có phương án %s (có: %s)." % (so_canh, ten, ", ".join(x[0] for x in ds)))
    goc = os.path.dirname(os.path.abspath(spec_path))
    luu = os.path.join(goc, ".phuong_an")
    os.makedirs(luu, exist_ok=True)
    sao = os.path.join(luu, "%s_truoc_chon_%s.json" % (os.path.splitext(os.path.basename(spec_path))[0],
                                                       time.strftime("%Y%m%d_%H%M%S")))
    shutil.copy2(spec_path, sao)
    moi = copy.deepcopy(hop[0][2])
    moi["phuong_an_da_chon"] = hop[0][0]
    spec["canh"][i] = moi
    ghi(spec_path, spec)
    print("Đã áp phương án %s vào cảnh %d. Bản trước khi chọn: %s" % (hop[0][0], so_canh, os.path.relpath(sao, goc)))
    print("Dựng lại: motion.py dung %s --ra <video> (chỉ cảnh %d và chuyển cảnh kề nó dựng lại)" % (
        os.path.basename(spec_path), so_canh))
