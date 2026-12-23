#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""soat_motion.py: soát một video motion trước khi giao. Dùng được cho MỌI video; nếu có nhật ký của motion.py
(<ten>_motion_log.json) thì soát thêm chữ, vùng an toàn, tốc độ từng lớp.

  python soat_motion.py video.mp4 [--log video_motion_log.json] [--nen-tang doc-mxh|youtube|khong]
                                  [--ra bao_cao.json] [--ban-xem]

Kiểm:
  1. Khung trùng / khựng / giật: hai khung giống hệt giữa đoạn đang chuyển động, hoặc một khung nhảy vọt.
  2. Tốc độ: chuyển động quá nhanh so với khung hình (dễ nhoè, chóng mặt), vận tốc đổi đột ngột (bắt đầu/dừng cứng).
  3. Chữ: thời gian hiện đủ đọc, cỡ chữ đủ lớn trên điện thoại, nằm trong vùng an toàn của nền tảng, đủ tương phản,
     không tràn mép khung, không đè lên chữ khác.
  4. Nhịp cảnh: cảnh quá ngắn, cảnh đứng hình quá lâu, hình đóng băng giữa video.
  5. Kỹ thuật: fps đều, độ phân giải, có tiếng, âm lượng đỉnh.
Ra: báo cáo .json + .txt (có mốc thời gian) và tờ duyệt _soat.jpg (khung giữa mỗi cảnh, khung bị lỗi có viền đỏ).
Mã thoát: 0 = đạt, 1 = có lỗi nặng, 2 = chỉ có lưu ý.
"""
import argparse, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:  # pragma: no cover
    sys.exit("Thiếu thư viện: %s. Cài: python -m pip install numpy pillow" % e)

RS = Image.Resampling if hasattr(Image, "Resampling") else Image
VUNG_AN_TOAN = {  # khung chữ nên nằm trong (trái, trên, phải, dưới), tính theo phần khung hình
    "doc-mxh": (0.04, 0.09, 0.96, 0.80),   # TikTok, Reels, Shorts: chừa thanh trên, mô tả và thanh dưới
    "youtube": (0.05, 0.05, 0.95, 0.90),
    "khong": (0.0, 0.0, 1.0, 1.0),
}
# vùng nút bấm bên phải của app dọc (tim, bình luận, chia sẻ): (x0, y0, x1, y1)
VUNG_NUT = {"doc-mxh": (0.86, 0.45, 1.0, 0.86)}


def tc(t):
    return "%02d:%05.2f" % (int(t // 60), t % 60)


def probe(v):
    i = C.thong_tin(v)
    return {"rong": i["rong"], "cao": i["cao"], "fps": i["fps"], "fps_tb": i["fps_tb"],
            "dai": i["dai"], "co_tieng": i["co_tieng"]}


def doc_khung_nho(v, w=160):
    """Đọc mọi khung ở cỡ nhỏ (xám) để đo chuyển động."""
    info = probe(v)
    h = int(round(info["cao"] * w / info["rong"] / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", "scale=%d:%d,format=gray" % (w, h), "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (w * h)
    return np.frombuffer(raw[: n * w * h], np.uint8).reshape(n, h, w).astype(np.float32), info


def dich_pha(a, b):
    """Độ dịch chuyển toàn khung giữa hai ảnh (tương quan pha), đơn vị pixel ảnh nhỏ."""
    A, B = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    R = A * np.conj(B)
    R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    H, W = a.shape
    if y > H // 2:
        y -= H
    if x > W // 2:
        x -= W
    return math.hypot(x, y), float(r.max())


def chu_ky_log(log):
    """Chữ ký từng khung theo nhật ký: hai khung cùng chữ ký = không có gì đổi (trùng khung là đúng ý)."""
    out = []
    for k in log["khung"]:
        out.append((tuple(round(v, 2) for v in k["cam"]), tuple((l["lop"], tuple(round(v, 1) for v in l["tam"]),
                                                                   tuple(round(v) for v in l.get("hop", [])), l.get("noi_dung", ""))
                                                                  for l in k["lop"])))
    return out


def phan_tich_video(v, canh_cat, ky=None, dem=None):
    F, info = doc_khung_nho(v)
    n = len(F)
    fps = info["fps"]
    diff = np.array([0.0] + [float(np.mean(np.abs(F[i] - F[i - 1]))) for i in range(1, n)])
    if canh_cat is None:  # không có nhật ký: đoán điểm cắt/chuyển cảnh từ video
        canh_cat = [i / fps for i in range(1, n) if diff[i] > 20]
    loi = []
    nen_nhieu = float(np.percentile(diff[1:], 10)) if n > 10 else 0.0  # mức chênh khi không có gì đổi (hạt phim, nén)
    # khung trùng giữa đoạn chuyển động
    for i in range(2, n - 1):
        t = i / fps
        if any(abs(t - c) < 0.05 for c in canh_cat):
            continue
        if ky and i < len(ky) and ky[i] == ky[i - 1]:
            continue
        # số đang đếm nhảy từng nấc: khung giữa hai nấc chỉ khác rất ít; chỉ coi là giật khi khung giống hệt khung trước
        nguong = (1.3 * nen_nhieu + 0.02) if (dem and i in dem) else (1.3 * nen_nhieu + 0.1)
        nb = np.median(np.concatenate([diff[max(1, i - 3):i], diff[i + 1:i + 4]]))
        if nb > 0.25 and diff[i] <= nguong and diff[i] < 0.55 * nb and diff[i - 1] > 0.7 * nb and diff[i + 1] > 0.7 * nb:
            loi.append({"loai": "khung_trung", "t": t, "muc": "nang", "mo_ta": "khung %d trùng khung trước giữa đoạn đang chuyển động (giật)" % i})
    # nhảy vọt: chênh lệch vượt hẳn hai bên, không phải điểm cắt cảnh
    for i in range(2, n - 2):
        t = i / fps
        if any(abs(t - c) < 1.5 / fps for c in canh_cat):
            continue
        lan_can = np.median(diff[max(1, i - 4):i - 1].tolist() + diff[i + 2:i + 5].tolist())
        if diff[i] > 3 and diff[i] > 3.5 * max(lan_can, 0.5):
            loi.append({"loai": "nhay_khung", "t": t, "muc": "luu_y", "mo_ta": "khung nhảy đột ngột (cắt cứng ngoài dự kiến hoặc lớp vụt hiện)"})
    # tốc độ chuyển động toàn khung
    nhanh = []
    for i in range(2, n):
        d1, c1 = dich_pha(F[i - 1], F[i])
        d0, c0 = dich_pha(F[i - 2], F[i - 1])
        if c1 > 0.2 and c0 > 0.2 and abs(d1 - d0) < 2:  # hai đo liên tiếp khớp nhau mới tin
            nhanh.append((i / fps, d1 / F.shape[2]))
    qua_nhanh = [(t, s) for t, s in nhanh if s > 0.06 and not any(abs(t - c) < 0.4 for c in canh_cat)]
    for t, s in qua_nhanh[:10]:
        loi.append({"loai": "qua_nhanh", "t": t, "muc": "luu_y", "mo_ta": "cả khung trượt %.0f%% bề ngang mỗi khung hình" % (s * 100)})
    return F, diff, info, loi, canh_cat


def soat_log(log, nen_tang, fps):
    loi = []
    W, H = log["rong"], log["cao"]
    va = VUNG_AN_TOAN[nen_tang]
    # tốc độ camera
    cams = [k["cam"] for k in log["khung"]]
    toc = []
    kh = log["khung"]
    for i in range(1, len(cams)):
        if kh[i]["canh"] != kh[i - 1]["canh"] or kh[i]["chuyen"] or kh[i - 1]["chuyen"]:
            toc.append(0.0)
            continue
        z0, x0, y0, r0 = cams[i - 1]
        z1, x1, y1, r1 = cams[i]
        dg = max(abs(z1 - z0) * math.hypot(W, H) / 2, math.hypot(x1 - x0, y1 - y0), abs(r1 - r0) * math.pi / 180 * H / 2)
        toc.append(dg)
    toc = np.array(toc + [0])
    nhoe = log.get("nhoe_chuyen_dong")
    for i, s in enumerate(toc):
        if s > W * (0.05 if nhoe else 0.03) and log["khung"][i]["chuyen"] is None:
            loi.append({"loai": "camera_nhanh", "t": log["khung"][i]["t"], "muc": "luu_y",
                        "mo_ta": "camera đi %.0f px mỗi khung (%.1f%% khung)%s" % (s, 100 * s / W, "" if nhoe else ", nên dựng --chat-luong cao để có nhoè")})
            break
    # quỹ đạo từng lớp: vận tốc đổi đột ngột = bắt đầu/dừng cứng
    quy = {}
    for k in log["khung"]:
        for l in k["lop"]:
            quy.setdefault(l["lop"], []).append((k["t"], l["tam"][0], l["tam"][1], k["chuyen"]))
    da_bao = set()
    for ten, q in quy.items():
        for i in range(2, len(q)):
            (t0, x0, y0, c0), (t1, x1, y1, c1), (t2, x2, y2, c2) = q[i - 2], q[i - 1], q[i]
            if c0 or c1 or c2 or t2 - t0 > 2.5 / fps:
                continue
            v1 = math.hypot(x1 - x0, y1 - y0)
            v2 = math.hypot(x2 - x1, y2 - y1)
            if abs(v2 - v1) > W * 0.025 and max(v1, v2) > W * 0.02 and ten not in da_bao:
                loi.append({"loai": "khung_cung", "t": t1, "muc": "luu_y",
                            "mo_ta": "lớp '%s' đổi vận tốc đột ngột (%.0f -> %.0f px/khung): dùng easing mềm hơn" % (ten, v1, v2)})
                da_bao.add(ten)
    # chữ
    chu = {}
    for k in log["khung"]:
        for l in k["lop"]:
            if l.get("loai") == "chu" and l["mo"] > 0.5:
                c = chu.setdefault((l["lop"], l["noi_dung"]), {"bd": k["t"], "kt": k["t"], "hop": None, "hop_tam": l["hop"],
                                                                "co": l["co_px"], "mau": l["mau"], "vien": l["co_vien"]})
                c["kt"] = k["t"]
                c["hop_tam"] = l["hop"]
                if l.get("xong_vao"):  # chỉ đo vị trí khi chữ đã vào hẳn (lúc nảy/đập chữ to hơn tạm thời)
                    c["hop"] = l["hop"] if c["hop"] is None else [min(c["hop"][0], l["hop"][0]), min(c["hop"][1], l["hop"][1]),
                                                                  max(c["hop"][2], l["hop"][2]), max(c["hop"][3], l["hop"][3])]
                    c["co"] = min(c["co"], l["co_px"])
    loi += chu_de_nhau(log)
    ds_chu = []
    for (ten, nd), c in chu.items():
        if c["hop"] is None:
            c["hop"] = c["hop_tam"]
        so_tu = len(re.findall(r"\S+", nd))
        hien = c["kt"] - c["bd"] + 1 / fps
        can = 0.5 + so_tu / 3.2
        if re.fullmatch(r"[\d\s.,%+#:\-]+[a-zA-Z]{0,2}", nd.strip()):  # con số (đếm ngược, %, 12k) đọc lướt rất nhanh
            can = 0.4
        x0, y0, x1, y1 = c["hop"]
        ra_ngoai = x0 < va[0] * W - 2 or y0 < va[1] * H - 2 or x1 > va[2] * W + 2 or y1 > va[3] * H + 2
        vn = VUNG_NUT.get(nen_tang)
        if vn and x1 > vn[0] * W and y1 > vn[1] * H and y0 < vn[3] * H:
            ra_ngoai = True
        co_min = H * (0.026 if H > W else 0.035)
        muc = {"lop": ten, "noi_dung": nd, "bd": round(c["bd"], 2), "kt": round(c["kt"], 2), "hien": round(hien, 2),
               "can_doc": round(can, 2), "hop": [round(v) for v in c["hop"]], "co_px": round(c["co"]), "vien_hoac_nen": c["vien"],
               "t_giua": (c["bd"] + c["kt"]) / 2}
        ds_chu.append(muc)
        bi_cat = log.get("doan") and log["khung"] and (c["bd"] <= log["khung"][0]["t"] + 1e-3 or c["kt"] >= log["khung"][-1]["t"] - 1e-3)
        if hien < can and not bi_cat:  # dựng một đoạn: chữ bị mép đoạn cắt ngang thì không tính
            loi.append({"loai": "chu_ngan", "t": c["bd"], "muc": "nang" if hien < can * 0.6 else "luu_y",
                        "mo_ta": "chữ \"%s\" hiện %.1fs, cần ~%.1fs để đọc kịp" % (nd[:40], hien, can)})
        if ra_ngoai and nen_tang != "khong":
            loi.append({"loai": "ngoai_vung_an_toan", "t": c["bd"], "muc": "luu_y",
                        "mo_ta": "chữ \"%s\" ra ngoài vùng an toàn %s (bị nút/mô tả của app che)" % (nd[:40], nen_tang)})
        if c["co"] < co_min:
            loi.append({"loai": "chu_nho", "t": c["bd"], "muc": "luu_y",
                        "mo_ta": "chữ \"%s\" cao %dpx, nên từ %dpx để đọc được trên điện thoại" % (nd[:40], c["co"], co_min)})
    # nhịp cảnh
    for c in log["canh"]:
        d = c["kt"] - c["bd"]
        if d < 0.8:
            loi.append({"loai": "canh_ngan", "t": c["bd"], "muc": "luu_y", "mo_ta": "cảnh %d chỉ %.2fs" % (c["so"], d)})
    return loi, ds_chu, toc


def chu_de_nhau(log):
    """Chữ đứng yên mà tràn ra ngoài mép khung, hoặc hai khối chữ khác nhau đè lên nhau.
    Chỉ xét lúc chữ đã vào xong và đứng yên (không xét lúc đang bay vào/ra, lúc chuyển cảnh)."""
    W, H = log["rong"], log["cao"]
    loi, da, truoc = [], set(), {}
    for k in log["khung"]:
        dung = []
        for l in k["lop"]:
            if l.get("loai") != "chu" or l["mo"] <= 0.5:
                continue
            h, cu = l["hop"], truoc.get(l["lop"])
            truoc[l["lop"]] = h
            if k["chuyen"] or not l.get("xong_vao") or l.get("dang_dem") or cu is None or max(abs(a - b) for a, b in zip(h, cu)) > 1.5:
                continue
            dung.append(l)
            lo = max(-h[0], -h[1], h[2] - W, h[3] - H)
            if lo > 2 and ("mep", l["lop"]) not in da:
                da.add(("mep", l["lop"]))
                loi.append({"loai": "chu_tran_mep", "t": k["t"], "muc": "nang",
                            "mo_ta": "chữ \"%s\" tràn ra ngoài mép khung %.0f px, bị cắt mất chữ: thu nhỏ hoặc dời vào" % (l["noi_dung"][:40], lo)})
        for i in range(len(dung)):
            for j in range(i + 1, len(dung)):
                a, b = dung[i], dung[j]
                if a["lop"] == b["lop"] or a["noi_dung"].strip() == b["noi_dung"].strip():
                    continue  # cùng một chữ nhân bản (bóng, chữ vang) là có chủ ý
                ha, hb = a["hop"], b["hop"]
                cx, cy = min(ha[2], hb[2]) - max(ha[0], hb[0]), min(ha[3], hb[3]) - max(ha[1], hb[1])
                if cx <= 0 or cy <= 0:
                    continue
                ti = cx * cy / max(1.0, min((ha[2] - ha[0]) * (ha[3] - ha[1]), (hb[2] - hb[0]) * (hb[3] - hb[1])))
                cap = tuple(sorted((a["lop"], b["lop"])))
                if ti > 0.2 and cap not in da:
                    da.add(cap)
                    loi.append({"loai": "chu_chong_chu", "t": k["t"], "muc": "nang" if ti > 0.4 else "luu_y",
                                "mo_ta": "chữ \"%s\" đè lên chữ \"%s\" (%.0f%% diện tích): dời một khối hoặc lệch thời gian" %
                                         (a["noi_dung"][:25], b["noi_dung"][:25], 100 * ti)})
    return loi


TUYEN_TINH = ("linear",)
# Đường cong tăng tốc (dùng cho lúc RA) và giảm tốc (dùng cho lúc VÀO); tên theo motion.py
RA_TANG_TOC = ("inCubic", "inQuad", "inQuart", "inExpo", "inBack", "nhan-manh-ra", "chuan-ra", "bieu-cam-ra")
VAO_GIAM_TOC = ("outCubic", "outQuad", "outQuart", "outExpo", "outBack", "nhan-manh-vao", "chuan-vao", "bieu-cam-vao", "lo-xo", "lo-xo-nhe", "lo-xo-nay")


def soat_thiet_ke(log, doc):
    """Cổng chất lượng motion: tìm chỗ trông như slide, đơn điệu, dồn dập. Trả về (lỗi, điểm 0..100, tóm tắt)."""
    loi = []
    canh = log.get("canh", [])
    tk = [c.get("thiet_ke") for c in canh]
    if not canh or any(t is None for t in tk):
        return loi, None, {}
    diem = 100
    # 1. cảnh đứng yên trông như slide
    for c, t in zip(canh, tk):
        d = c["kt"] - c["bd"]
        if d > 2.5 and not t["camera_dong"] and not t["lop_dong"] and not t["hieu_ung_khung"]:
            loi.append({"loai": "tk_nhu_slide", "t": c["bd"], "muc": "luu_y",
                        "mo_ta": "cảnh %d đứng yên %.1fs, trông như trình chiếu: thêm camera đẩy chậm, ảnh trôi hoặc hạt bụi" % (c["so"], d)})
            diem -= 8
    # 2. lặp một kiểu quá nhiều
    def lap(ds, ten, nguong):
        nonlocal diem
        dem = {}
        for x in ds:
            if x and x != "cat":
                dem[x] = dem.get(x, 0) + 1
        for k, v in dem.items():
            if v >= nguong and v >= 0.6 * len(ds):
                loi.append({"loai": "tk_don_dieu", "t": 0, "muc": "luu_y",
                            "mo_ta": "%s '%s' dùng ở %d/%d cảnh, dễ nhàm: xen thêm 1 đến 2 kiểu khác" % (ten, k, v, len(ds))})
                diem -= 6
    lap([c["chuyen"] for c in canh[1:]], "chuyển cảnh", 4)
    lap([t["chu"][0]["hieu_ung"] if t["chu"] else None for t in tk], "hiệu ứng chữ", 4)
    # 3. quá nhiều kiểu chuyển cảnh khác nhau
    kieu = {c["chuyen"] for c in canh[1:] if c["chuyen"] != "cat"}
    if len(kieu) > max(4, len(canh) // 2):
        loi.append({"loai": "tk_lon_xon", "t": 0, "muc": "luu_y",
                    "mo_ta": "%d kiểu chuyển cảnh trong %d cảnh, trông lộn xộn: chọn 2 đến 3 kiểu chủ đạo" % (len(kieu), len(canh))})
        diem -= 6
    # 4. nhịp cảnh đều như máy
    ds_dai = np.array([c["kt"] - c["bd"] for c in canh])
    if len(ds_dai) >= 5 and ds_dai.mean() > 0:
        cv = float(ds_dai.std() / ds_dai.mean())
        if cv < 0.08:
            loi.append({"loai": "tk_nhip_deu", "t": 0, "muc": "luu_y",
                        "mo_ta": "các cảnh dài gần bằng nhau (%.1fs), nhịp đều như máy: cảnh nhấn mạnh ngắn hơn, cảnh kể dài hơn" % ds_dai.mean()})
            diem -= 5
    # 5. easing tuyến tính, quá nhiều chữ, dồn dập
    for c, t in zip(canh, tk):
        tt = [e for e in t["easing"] if e in TUYEN_TINH]
        if tt:
            loi.append({"loai": "tk_tuyen_tinh", "t": c["bd"], "muc": "luu_y",
                        "mo_ta": "cảnh %d có %d lớp vào kiểu tuyến tính (đều đều, cứng): dùng muot, outCubic hoặc vut" % (c["so"], len(tt))})
            diem -= 3
        # nhãn trục, số liệu ngắn trong khối biểu đồ không tính là chữ phải đọc
        so_tu = sum(x["so_tu"] for x in t["chu"] if not x.get("khoi") or x["so_tu"] >= 3)
        if so_tu > (12 if doc else 18):
            loi.append({"loai": "tk_nhieu_chu", "t": c["bd"], "muc": "luu_y",
                        "mo_ta": "cảnh %d có %d chữ trên màn hình, quá nhiều để đọc trên điện thoại: tách cảnh hoặc rút gọn" % (c["so"], so_tu)})
            diem -= 4
        vao = t["vao"]
        for j in range(len(vao)):
            cung = [x for x in vao if abs(x - vao[j]) < 0.05]
            if len(cung) >= 3 and not t["khoi"]:
                loi.append({"loai": "tk_don_dap", "t": c["bd"] + vao[j], "muc": "luu_y",
                            "mo_ta": "cảnh %d có %d lớp vào cùng lúc: so le 0.1 đến 0.2s để mắt theo kịp" % (c["so"], len(cung))})
                diem -= 3
                break
    # 6. đường cong và thời lượng vào/ra (chuẩn Material 3 / Carbon: vào 0,2 đến 0,7s giảm tốc, ra ngắn hơn vào và tăng tốc)
    ct_all = [(c, m) for c, t in zip(canh, tk) for m in t.get("chi_tiet", [])]
    nhanh, cham, ra_dai, sai_cong = [], [], [], []
    for c, m in ct_all:
        v, r = m.get("vao"), m.get("ra")
        if v and v["kieu"] not in ("cat",):
            if v["dai"] < 0.12:
                nhanh.append((c, m))
            elif v["dai"] > 1.2:
                cham.append((c, m))
            if v["easing"] in RA_TANG_TOC:
                sai_cong.append((c, m, "vào"))
        if r:
            if v and r["dai"] > v["dai"] * 1.25 + 0.05:
                ra_dai.append((c, m))
            if r["easing"] in VAO_GIAM_TOC:
                sai_cong.append((c, m, "ra"))
    for ds, loai, mo_ta, tru in (
            (nhanh, "tk_vao_giat", "%d lớp xuất hiện nhanh hơn 0,12s, trông giật: để 0,2 đến 0,4s", 3),
            (cham, "tk_vao_lu", "%d lớp xuất hiện lâu hơn 1,2s, trông lừ đừ: rút còn 0,4 đến 0,7s", 3),
            (ra_dai, "tk_ra_cham", "%d lớp biến mất chậm hơn lúc xuất hiện: lúc ra nên ngắn hơn lúc vào (khoảng 70%%)", 2)):
        if ds:
            loi.append({"loai": loai, "t": ds[0][0]["bd"] + ds[0][1]["bd"], "muc": "luu_y", "mo_ta": mo_ta % len(ds)})
            diem -= tru
    if sai_cong:
        loi.append({"loai": "tk_sai_duong_cong", "t": sai_cong[0][0]["bd"], "muc": "luu_y",
                    "mo_ta": "%d lớp dùng đường cong ngược chiều (vào mà tăng tốc, hoặc ra mà giảm tốc): vào dùng nhan-manh-vao, ra dùng nhan-manh-ra" % len(sai_cong)})
        diem -= 3
    # 7. nhịp: điểm cắt cảnh và chữ xuất hiện có rơi đúng nhịp nhạc không
    nhip = log.get("nhip") or []
    tom_nhip = {}
    if len(nhip) >= 4:
        nb = np.array(nhip, dtype=float)
        def tren_nhip(x, dung=0.08):
            return float(np.min(np.abs(nb - x))) <= dung
        cat = [c["bd"] + c.get("dai_chuyen", 0) / 2 for c in canh[1:]]
        vao_chu = [c["bd"] + m["bd"] for c, m in ct_all if m.get("chu") and not m.get("khoi")]
        ti_cat = sum(tren_nhip(x) for x in cat) / len(cat) if cat else None
        ti_chu = sum(tren_nhip(x) for x in vao_chu) / len(vao_chu) if vao_chu else None
        tom_nhip = {"cat_dung_nhip": None if ti_cat is None else round(ti_cat, 2),
                    "chu_dung_nhip": None if ti_chu is None else round(ti_chu, 2), "da_khop": log.get("khop_nhip", 0)}
        if ti_cat is not None and len(cat) >= 3 and ti_cat < 0.5:
            loi.append({"loai": "tk_lech_nhip", "t": 0, "muc": "luu_y",
                        "mo_ta": "chỉ %d%% điểm chuyển cảnh rơi đúng nhịp nhạc: dời mốc cảnh về nhịp gần nhất" % round(ti_cat * 100)})
            diem -= 5
        if ti_chu is not None and len(vao_chu) >= 3 and ti_chu < 0.4:
            loi.append({"loai": "tk_chu_lech_nhip", "t": 0, "muc": "luu_y",
                        "mo_ta": "chỉ %d%% lần chữ xuất hiện rơi đúng nhịp: thêm \"khop_nhip\": true vào canh.json" % round(ti_chu * 100)})
            diem -= 3
    # 8. thiết kế chữ: số font, số màu chữ, phân cấp cỡ chữ
    chu_ngoai = [(c, m) for c, m in ct_all if m.get("chu") and not m.get("khoi")]
    chu_tat_ca = [(c, m) for c, m in ct_all if m.get("chu")]
    ho_font = sorted({m["chu"]["font"] for c, m in chu_tat_ca})
    mau_chu = sorted({m["chu"]["mau"] for c, m in chu_ngoai})
    if len(ho_font) > 3:
        loi.append({"loai": "tk_nhieu_font", "t": 0, "muc": "luu_y",
                    "mo_ta": "%d họ font (%s): nhiều quá trông rời rạc, giữ 1 đến 2 họ (một cho tiêu đề, một cho nội dung)" % (len(ho_font), ", ".join(ho_font))})
        diem -= 5
    if len(mau_chu) > 4:
        loi.append({"loai": "tk_nhieu_mau_chu", "t": 0, "muc": "luu_y",
                    "mo_ta": "%d màu chữ khác nhau: giữ màu chữ chính, một màu phụ và một màu nhấn (quy tắc 60-30-10)" % len(mau_chu)})
        diem -= 3
    phang = []
    for c, t in zip(canh, tk):
        co = [m["chu"]["co"] for m in t.get("chi_tiet", []) if m.get("chu") and not m.get("khoi")]
        if len(co) >= 2 and max(co) / max(min(co), 1) < 1.2:
            phang.append(c["so"])
    if phang:
        loi.append({"loai": "tk_phan_cap_yeu", "t": 0, "muc": "luu_y",
                    "mo_ta": "cảnh %s có nhiều dòng chữ cùng cỡ, mắt không biết đọc gì trước: tiêu đề nên to hơn nội dung ít nhất 1,5 lần" % ", ".join(map(str, phang[:5]))})
        diem -= 3
    tom = {"so_canh": len(canh), "kieu_chuyen": sorted(kieu), "font": ho_font, "mau_chu": mau_chu, "nhip": tom_nhip,
           "chu_de": log.get("chu_de"),
           "hieu_ung_chu": sorted({x["hieu_ung"] for t in tk for x in t["chu"]}),
           "khoi": sorted({k for t in tk for k in t["khoi"]}),
           "hieu_ung_khung": sorted({k for t in tk for k in t["hieu_ung_khung"] if k})}
    return loi, max(0, diem), tom


def dem_chop(F, fps):
    """Chớp sáng: đổi độ sáng lớn liên tục. Quá 3 lần mỗi giây là nguy hiểm cho người nhạy cảm ánh sáng."""
    if len(F) < 3:
        return []
    Lm = F.reshape(len(F), -1).mean(1)
    d = np.diff(Lm)
    chop = [i + 1 for i in range(1, len(d)) if abs(d[i]) > 25 and np.sign(d[i]) != np.sign(d[i - 1]) and abs(d[i - 1]) > 25] + \
           [i + 1 for i in range(len(d)) if abs(d[i]) > 40]
    chop = sorted(set(chop))
    loi = []
    w = int(round(fps))
    i = 0
    while i < len(chop):
        trong = [x for x in chop if chop[i] <= x < chop[i] + w]
        if len(trong) > 6:  # một lần chớp = sáng lên rồi tối xuống (2 lần đổi)
            loi.append({"loai": "chop_nguy_hiem", "t": chop[i] / fps, "muc": "nang",
                        "mo_ta": "%d lần chớp sáng trong 1 giây (giới hạn an toàn 3): giảm chớp trắng hoặc glitch" % (len(trong) // 2)})
            i += len(trong)
        else:
            i += 1
    return loi


def tuong_phan(frame, hop, mau):
    """Tỉ lệ tương phản (WCAG) giữa màu chữ và nền quanh chữ."""
    def L(c):
        c = np.asarray(c, np.float32) / 255
        c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
    W, H = frame.size
    x0, y0, x1, y1 = [int(v) for v in hop]
    if x1 <= x0 or y1 <= y0:
        return None
    m = int(max(8, (y1 - y0) * 0.4))
    vung = np.asarray(frame.crop((max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m))).convert("RGB"), np.float32)
    if vung.size == 0:
        return None
    l_nen = float(np.median(L(vung)))
    l_chu = float(L(np.array([mau], np.float32))[0])
    a, b = max(l_nen, l_chu), min(l_nen, l_chu)
    return (a + 0.05) / (b + 0.05)


def lay_khung(v, t, rong=None):
    vf = ["-vf", "scale=%d:-2" % rong] if rong else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", v, "-frames:v", "1"] + vf + ["-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True).stdout
    import io
    return Image.open(io.BytesIO(raw)).convert("RGB") if raw else None


def _font(co):
    return C.font_pil(co)


def to_duyet(v, moc, loi, nen_tang, info, ra):
    """moc: list (t, nhãn). Khung có lỗi viền đỏ; vẽ khung vùng an toàn mảnh."""
    o = 260 if info["cao"] > info["rong"] else 400
    s = o / info["rong"]
    oh = int(info["cao"] * s)
    cot = 4 if info["cao"] > info["rong"] else 3
    hang = math.ceil(len(moc) / cot)
    tam = Image.new("RGB", (cot * (o + 10) + 10, hang * (oh + 40) + 10), (24, 24, 28))
    d = ImageDraw.Draw(tam)
    f = _font(17)
    va = VUNG_AN_TOAN[nen_tang]
    vn = VUNG_NUT.get(nen_tang)
    for j, (t, nhan) in enumerate(moc):
        im = lay_khung(v, t, o)
        if im is None:
            continue
        r, c = divmod(j, cot)
        x, y = 10 + c * (o + 10), 10 + r * (oh + 40)
        tam.paste(im, (x, y + 30))
        dd = ImageDraw.Draw(tam)
        if nen_tang != "khong":
            dd.rectangle([x + va[0] * o, y + 30 + va[1] * oh, x + va[2] * o, y + 30 + va[3] * oh], outline=(80, 200, 255))
            if vn:
                dd.rectangle([x + vn[0] * o, y + 30 + vn[1] * oh, x + vn[2] * o - 1, y + 30 + vn[3] * oh], outline=(80, 200, 255))
        co_loi = any(abs(l["t"] - t) < 0.35 for l in loi)
        if co_loi:
            dd.rectangle([x - 3, y + 27, x + o + 2, y + 30 + oh + 2], outline=(255, 59, 48), width=3)
        d.text((x, y + 4), "%s %s" % (tc(t), nhan), font=f, fill=(255, 80, 70) if co_loi else (255, 214, 10))
    tam.save(ra, quality=88)
    C.ban_nho(ra)  # bản ~800 px cho Claude tự soát


def main():
    ap = argparse.ArgumentParser(description="Soát video motion")
    ap.add_argument("video")
    ap.add_argument("--log")
    ap.add_argument("--nen-tang", choices=sorted(VUNG_AN_TOAN), help="mặc định: doc-mxh nếu video dọc, youtube nếu ngang")
    ap.add_argument("--ra")
    ap.add_argument("--ban-xem", action="store_true", help="xuất thêm bản xem nhẹ 540p")
    a = ap.parse_args()
    goc = os.path.splitext(a.video)[0]
    log_p = a.log or (goc + "_motion_log.json" if os.path.isfile(goc + "_motion_log.json") else None)
    log = json.load(open(log_p, encoding="utf-8")) if log_p else None
    info = probe(a.video)
    nen_tang = a.nen_tang or ("doc-mxh" if info["cao"] > info["rong"] else "youtube")
    canh_cat = None
    if log:  # cả đoạn chuyển cảnh được miễn đo tốc độ
        canh_cat = []
        for c in log["canh"][1:]:
            canh_cat += list(np.arange(c["bd"], c["bd"] + c["dai_chuyen"] + 1e-6, 0.1))
        kh = log.get("khung", [])
        for j in range(1, len(kh)):  # camera giật theo nhịp có chủ ý: không coi là khung nhảy
            if abs(kh[j]["cam"][0] - kh[j - 1]["cam"][0]) > 0.008:
                canh_cat.append(kh[j]["t"])
    dem = {j for j, k in enumerate(log["khung"]) if any(l.get("dang_dem") for l in k["lop"])} if log else None
    F, diff, info, loi, canh_cat = phan_tich_video(a.video, canh_cat, chu_ky_log(log) if log else None, dem)
    ds_chu = []
    if log:
        l2, ds_chu, _ = soat_log(log, nen_tang, info["fps"])
        loi += l2
        for c in ds_chu:
            if not c["vien_hoac_nen"]:
                fr = lay_khung(a.video, c["t_giua"])
                if fr is not None and fr.width != log["rong"]:
                    fr = fr.resize((log["rong"], log["cao"]))
                mau = next((l["mau"] for k in log["khung"] for l in k["lop"] if l.get("lop") == c["lop"] and "mau" in l), [255, 255, 255])
                tp = tuong_phan(fr, c["hop"], mau) if fr else None
                c["tuong_phan"] = round(tp, 2) if tp else None
                if tp and tp < 3.0:
                    loi.append({"loai": "tuong_phan", "t": c["t_giua"], "muc": "luu_y",
                                "mo_ta": "chữ \"%s\" tương phản %.1f:1 với nền (nên từ 4.5:1): thêm viền, bóng hoặc hộp nền" % (c["noi_dung"][:40], tp)})
    loi += dem_chop(F, info["fps"])
    diem_tk, tom_tk = None, {}
    if log:
        l3, diem_tk, tom_tk = soat_thiet_ke(log, info["cao"] > info["rong"])
        loi += l3
    # kỹ thuật
    if info["fps_tb"] and abs(info["fps_tb"] - info["fps"]) > 0.05:
        loi.append({"loai": "fps_khong_deu", "t": 0, "muc": "nang", "mo_ta": "fps không đều (%.2f trung bình / %.2f)" % (info["fps_tb"], info["fps"])})
    if not info["co_tieng"]:
        loi.append({"loai": "khong_tieng", "t": 0, "muc": "luu_y", "mo_ta": "video không có tiếng"})
    else:
        o = subprocess.run(["ffmpeg", "-v", "info", "-i", a.video, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", o)
        p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", o)
        if m:
            lufs = float(m[-1])
            info["lufs"] = lufs
            if lufs < -18 or lufs > -9:
                loi.append({"loai": "am_luong", "t": 0, "muc": "luu_y", "mo_ta": "độ lớn %.1f LUFS (mạng xã hội nên khoảng -14)" % lufs})
        if p and float(p[-1]) > -0.5:
            loi.append({"loai": "dinh_am", "t": 0, "muc": "nang", "mo_ta": "đỉnh âm %.1f dBFS, có thể vỡ tiếng" % float(p[-1])})
    # đóng băng: giữa video mà hình đứng im tuyệt đối quá 1,5 giây (thường là lỗi dựng: cảnh không chạy)
    bang = diff < 0.02
    i, dau, cuoi = 0, int(0.5 * info["fps"]), len(bang) - int(0.5 * info["fps"])
    while i < len(bang):
        j = i
        while j < len(bang) and bang[j]:
            j += 1
        if j - i > 1.5 * info["fps"] and i > dau and j < cuoi:
            loi.append({"loai": "dong_bang", "t": i / info["fps"], "muc": "luu_y",
                        "mo_ta": "hình đứng im tuyệt đối %.1f giây giữa video: xem cảnh này có bị kẹt không (nếu cố ý giữ khung thì bỏ qua)" % ((j - i) / info["fps"])})
        i = j + 1
    # đứng hình lâu (video): không có chuyển động đáng kể quá 4 giây
    tinh = diff < 0.25
    i = 0
    while i < len(tinh):
        if tinh[i]:
            j = i
            while j < len(tinh) and tinh[j]:
                j += 1
            if (j - i) / info["fps"] > 4:
                loi.append({"loai": "dung_hinh", "t": i / info["fps"], "muc": "luu_y",
                            "mo_ta": "đứng hình %.1f giây liền: thêm chuyển động camera nhẹ hoặc chia cảnh" % ((j - i) / info["fps"])})
            i = j
        else:
            i += 1
    loi.sort(key=lambda l: l["t"])
    nang = [l for l in loi if l["muc"] == "nang"]
    ra = a.ra or goc + "_soat.json"
    # tờ duyệt: giữa mỗi cảnh + chỗ lỗi
    moc = [((c["bd"] + c["kt"]) / 2, "c%d" % c["so"]) for c in log["canh"]] if log else \
        [(t, "") for t in np.linspace(0.3, max(info["dai"] - 0.3, 0.4), 8)]
    for l in loi:
        if l["t"] > 0 and len(moc) < 16 and not any(abs(m[0] - l["t"]) < 0.4 for m in moc):
            moc.append((l["t"], "!"))
    moc.sort()
    anh = goc + "_soat.jpg"
    to_duyet(a.video, moc, loi, nen_tang, info, anh)
    bc = {"video": a.video, "thong_tin": info, "nen_tang": nen_tang, "dat": not nang, "so_loi_nang": len(nang),
          "so_luu_y": len(loi) - len(nang), "diem_thiet_ke": diem_tk, "thiet_ke": tom_tk, "loi": loi, "chu": ds_chu, "to_duyet": anh}
    with open(ra, "w", encoding="utf-8") as f:
        json.dump(bc, f, ensure_ascii=False, indent=1)
    dong = ["SOÁT MOTION: %s" % os.path.basename(a.video),
            "%dx%d, %.2f fps, %.2f giây, %s" % (info["rong"], info["cao"], info["fps"], info["dai"],
                                                 ("tiếng %.1f LUFS" % info["lufs"]) if "lufs" in info else ("có tiếng" if info["co_tieng"] else "không tiếng")),
            "Kết quả: %s (%d lỗi nặng, %d lưu ý)" % ("ĐẠT" if not nang else "CHƯA ĐẠT", len(nang), len(loi) - len(nang))]
    if diem_tk is not None:
        dong.append("Điểm thiết kế motion: %d/100 (từ 80 trở lên là ổn; dưới 70 nên sửa các mục 'tk_')" % diem_tk)
    for l in loi:
        dong.append("  %s [%s] %s" % (tc(l["t"]), "NẶNG" if l["muc"] == "nang" else "lưu ý", l["mo_ta"]))
    dong.append("Tờ duyệt: %s" % anh)
    txt = os.path.splitext(ra)[0] + ".txt"
    with open(txt, "w", encoding="utf-8") as f:
        f.write("\n".join(dong) + "\n")
    # in gọn cho Claude: mọi lỗi nặng (tối đa 15) và 8 lưu ý đầu; đủ cả trong file .txt
    in_ra = [d for d in dong if not d.startswith("  ")]
    nang_d = [d for d in dong if "[NẶNG]" in d]
    luu_d = [d for d in dong if "[lưu ý]" in d]
    in_ra[-1:-1] = nang_d[:15] + luu_d[:8]
    con = len(nang_d[15:]) + len(luu_d[8:])
    if con:
        in_ra.insert(-1, "  ... còn %d dòng: xem %s" % (con, txt))
    print("\n".join(in_ra))
    if a.ban_xem:
        bx = goc + "_xem540.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf", "scale=-2:540" if info["rong"] > info["cao"] else "scale=540:-2",
                        "-c:v", "libx264", "-crf", "28", "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", bx], check=True)
        print("Bản xem nhẹ:", bx)
    sys.exit(1 if nang else (2 if loi else 0))


if __name__ == "__main__":
    main()
