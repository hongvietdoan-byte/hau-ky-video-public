# -*- coding: utf-8 -*-
"""motion_khoi.py: Khối dựng sẵn (thanh tên, biểu đồ, đếm ngược, so sánh...) và cảnh.

Một phần của máy dựng motion (hk-motion). Chạy bằng motion.py; các phần nạp nối tiếp nhau:
motion_nen -> motion_chu -> motion_lop -> motion_khoi -> motion_chuyen -> motion_dung -> motion_mau -> motion.py
"""
from motion_lop import *  # noqa: F401,F403

# ----------------------------------------------------------------------------- cảnh

# ----------------------------------------------------------------------------- khối dựng sẵn

KHOI = ("thanh-ten", "tieu-de-hop", "bieu-do-cot", "bieu-do-tron", "dem-nguoc", "so-sanh", "danh-sach", "trich-dan",
        "nut-dang-ky", "logo-hien", "thanh-tien-do", "the-so-lieu", "bieu-do-duong", "dua-cot", "phan-tram-doi", "so-sanh-ky",
        "bang", "the-kpi")


def _rong_chu(ctx, noi_dung, co, ten_f):
    f = font(tim_font(ten_font(ten_f, ctx), ctx["goc"]), co)
    return max(f.getlength(d) for d in nfc(str(noi_dung)).split("\n"))


def _so(v):
    return float(doc_so(v)[0]) if isinstance(v, str) else float(v)


def _moc_dep(vmax, n=4):
    """Các vạch chia trục 'tròn số' (0, 25, 50...) để lưới dễ đọc."""
    if vmax <= 0:
        return [0, 1]
    tho = vmax / n
    mu = 10 ** math.floor(math.log10(tho))
    for k in (1, 2, 2.5, 5, 10):
        if tho <= k * mu:
            buoc = k * mu
            break
    top = buoc * math.ceil(vmax / buoc - 1e-9)
    return [buoc * i for i in range(int(round(top / buoc)) + 1)]


def mo_khoi(K, ctx, canh_dai):
    """Một khối (thanh tên, biểu đồ, đếm ngược...) -> các lớp thường, đã chỉnh sẵn thời gian, easing, màu và chữ theo chủ đề."""
    W, H = ctx["W"], ctx["H"]
    doc = H > W
    kieu = K.get("khoi")
    if kieu not in KHOI:
        raise ValueError("Khối '%s' không có. Có: %s" % (kieu, ", ".join(KHOI)))
    cd = ctx.get("cd") or CHU_DE.get(CHU_DE_MAC_DINH) or {"mau": {}, "bieu_do": ["#8b8dff"], "bo_goc": 24}
    C = cd.get("mau", {})
    bd = float(K.get("bd", 0.2))
    nhan_hex = K.get("mau_chinh", C.get("nhan", "#ffd60a"))
    nhan2 = C.get("nhan_2", "#3dd6c6")
    chu_mau = K.get("mau_chu", C.get("chu", "#ffffff"))
    phu = C.get("chu_phu", "#b0b4ba")
    luoi = C.get("luoi", "#ffffff1a")
    tang, giam = C.get("tang", "#3dd68c"), C.get("giam", "#ff6369")
    pal = K.get("bang_mau") or cd.get("bieu_do") or ["#8b8dff"]
    k = float(K.get("ti_le", 1.0)) * (1.0 if doc else 0.75)
    # thang cỡ chữ (tỉ lệ ~1.33): đủ lớn để đọc trên điện thoại khi video dọc
    CO = {"so_lon": 150 * k, "h1": 92 * k, "h2": 68 * k, "than": 56 * k, "nhan": 52 * k, "nho": 50 * k}  # "nho": cỡ nhỏ nhất đọc được trên điện thoại
    ten = K.get("ten", kieu)
    out = []
    VAO = "nhan-manh-vao"

    def them(L):
        L.setdefault("z", K.get("z", 0))
        L["ten"] = "%s_%d" % (ten, len(out))
        L["_khoi"] = kieu
        if "kt" in K:
            L.setdefault("kt", K["kt"])
            L.setdefault("ra", {"kieu": "mo", "dai": 0.25})
        out.append(L)
        return L

    def the(cx, cy, w, h, t0, **kw):
        L = {"loai": "hinh", "dang": "the", "rong": w, "cao": h, "vi_tri": [cx, cy], "bd": t0,
             "vao": {"kieu": kw.pop("vao_kieu", "truot-len"), "dai": 0.6, "khoang": H * 0.03, "easing": VAO}}
        L.update(kw)
        return them(L)

    def tieu_de(x, y, t0, can="giua", rong=None):
        if K.get("tieu_de"):
            them({"loai": "chu", "noi_dung": K["tieu_de"], "co": CO["h2"], "font": "tieu-de", "mau": chu_mau, "can": can,
                  "vi_tri": [x, y], "hieu_ung": "hien-mat-na", "bd": t0, "bong": False, "rong_toi_da": rong or W * 0.84, "mot_dong": True})

    B = {"W": W, "H": H, "doc": doc, "kieu": kieu, "cd": cd, "C": C, "bd": bd, "nhan_hex": nhan_hex, "nhan2": nhan2,
         "chu_mau": chu_mau, "phu": phu, "luoi": luoi, "tang": tang, "giam": giam, "pal": pal, "k": k, "CO": CO,
         "ten": ten, "out": out, "VAO": VAO, "them": them, "the": the, "tieu_de": tieu_de}
    KHOI_HAM[kieu](K, ctx, canh_dai, B)  # mỗi khối một hàm riêng bên dưới: thêm khối mới = thêm một hàm + một dòng KHOI_HAM
    return out


# ----------------------------------------------------------------------------- từng khối (B: màu, cỡ chữ, hàm them/the/tieu_de của mo_khoi)

def _k_thanh_ten(K, ctx, canh_dai, B):
    """Khối thanh-ten."""
    W, H, doc, bd, nhan_hex, chu_mau, phu, k = B["W"], B["H"], B["doc"], B["bd"], B["nhan_hex"], B["chu_mau"], B["phu"], B["k"]
    CO, them = B["CO"], B["them"]
    co1, co2 = CO["h2"] * 0.92, CO["nhan"]
    x0, y0 = K.get("vi_tri", [W * 0.07, H * (0.64 if doc else 0.74)])
    tw = max(_rong_chu(ctx, K.get("ten_nguoi", "Tên người"), co1, "tieu-de"), _rong_chu(ctx, K.get("chuc_danh", " "), co2, "noi-dung"))
    h1, h2 = co1 * 1.45, (co2 * 1.4 if K.get("chuc_danh") else 0)
    dem = co1 * 0.55
    wc, hc = tw + dem * 2 + 14 * k, h1 + h2 + dem * 0.9
    them({"loai": "hinh", "dang": "the", "rong": wc, "cao": hc, "neo": [0, 0], "vi_tri": [x0, y0], "bd": bd,
          "vao": {"kieu": "quet-phai", "dai": 0.65, "easing": "nhan-manh"}})
    them({"loai": "hinh", "dang": "chu-nhat", "rong": 10 * k, "cao": hc - dem * 0.9, "bo_goc": 5 * k, "mau": nhan_hex, "neo": [0, 0],
          "vi_tri": [x0 + dem * 0.6, y0 + dem * 0.45], "bd": bd + 0.15, "vao": {"kieu": "quet-len", "dai": 0.5, "easing": "nhan-manh"}})
    tx = x0 + dem * 0.6 + 10 * k + dem * 0.6
    them({"loai": "chu", "noi_dung": K.get("ten_nguoi", "Tên người"), "co": co1, "font": "tieu-de", "can": "trai", "mau": chu_mau,
          "vi_tri": [tx, y0 + dem * 0.45 + h1 * 0.5], "hieu_ung": "hien-mat-na", "bd": bd + 0.25, "bong": False})
    if K.get("chuc_danh"):
        them({"loai": "chu", "noi_dung": K["chuc_danh"], "co": co2, "font": "noi-dung", "can": "trai", "mau": phu,
              "vi_tri": [tx, y0 + dem * 0.45 + h1 + h2 * 0.45], "hieu_ung": "hien-mat-na", "bd": bd + 0.4, "bong": False})


def _k_tieu_de_hop(K, ctx, canh_dai, B):
    """Khối tieu-de-hop."""
    W, H, bd, nhan_hex, CO, them = B["W"], B["H"], B["bd"], B["nhan_hex"], B["CO"], B["them"]
    co = K.get("co", CO["h1"])
    nd = K.get("noi_dung", "TIÊU ĐỀ")
    tw = _rong_chu(ctx, nd, co, "tieu-de")
    cx, cy = K.get("vi_tri", [W / 2, H * 0.3])
    nen_hop = K.get("mau_hop", nhan_hex)
    them({"loai": "hinh", "dang": "the", "rong": tw + co * 1.0, "cao": co * 1.6, "bo_goc": co * 0.8, "mau": nen_hop, "vien_sang": None,
          "kinh": 0, "vi_tri": [cx, cy], "bd": bd, "vao": {"kieu": "nay", "dai": 0.7}})
    them({"loai": "chu", "noi_dung": nd, "co": co, "font": "tieu-de", "mau": K.get("mau_chu", chu_tren(nen_hop)), "vi_tri": [cx, cy],
          "hieu_ung": "hien-mat-na", "bd": bd + 0.18, "bong": False, "rong_toi_da": W, "mot_dong": True})


def _k_bieu_do_cot(K, ctx, canh_dai, B):
    """Khối bieu-do-cot / so-sanh-ky."""
    W, H, doc, kieu, bd, nhan_hex, chu_mau, phu = B["W"], B["H"], B["doc"], B["kieu"], B["bd"], B["nhan_hex"], B["chu_mau"], B["phu"]
    luoi, tang, giam, k, CO, them, the, tieu_de = B["luoi"], B["tang"], B["giam"], B["k"], B["CO"], B["them"], B["the"], B["tieu_de"]
    dl = K.get("du_lieu", [{"nhan": "A", "gia_tri": 3}, {"nhan": "B", "gia_tri": 5}])
    hai = kieu == "so-sanh-ky"
    rong, cao = K.get("rong", W * (0.78 if doc else 0.7)), K.get("cao", H * (0.3 if doc else 0.42))
    cx, cy = K.get("vi_tri", [W * 0.5, H * 0.56])
    co_the = K.get("the", True)
    dem = 56 * k
    o_tam = rong / max(len(dl), 1)
    # nhãn dài không vừa một dòng ở cỡ đọc được: xuống 2 dòng (không thu nhỏ quá mức đọc được)
    xuong = any(_rong_chu(ctx, str(d.get("nhan", "")), CO["nho"], "noi-dung") > o_tam * 0.96 for d in dl)
    them_cao = CO["nhan"] * 1.1 if xuong else 0
    if co_the:
        the(cx, cy + them_cao / 2, rong + dem * 2, cao + dem * 2 + CO["nhan"] * 2.6 + them_cao + (CO["h2"] * 1.4 if K.get("tieu_de") else 0), bd)
    tieu_de(cx, cy - cao / 2 - CO["nhan"] * 1.3 - CO["h2"] * 0.4, bd + 0.15)
    day_y = cy + cao / 2
    n = len(dl)
    gt = [_so(d["nay"] if hai else d["gia_tri"]) for d in dl]
    gt0 = [_so(d["truoc"]) for d in dl] if hai else []
    moc = _moc_dep(max(gt + gt0 + [1e-9]))
    vmax = moc[-1]
    dv = K.get("don_vi", "")
    x_trai = cx - rong / 2
    for j, mv in enumerate(moc[1:], 1):  # đường lưới ngang mảnh + nhãn trục
        yy = day_y - cao * mv / vmax
        them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 2, "mau": luoi, "neo": [0, 0.5], "vi_tri": [x_trai, yy],
              "bd": bd + 0.1 + 0.05 * j, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
    them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 3, "mau": phu, "neo": [0, 0.5], "vi_tri": [x_trai, day_y],
          "bd": bd + 0.1, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
    imax = int(np.argmax(gt))
    o = rong / n
    bw = o * (0.3 if hai else 0.56)
    for i, d in enumerate(dl):
        x = x_trai + o * (i + 0.5)
        t0 = bd + 0.3 + 0.09 * i ** 0.85
        cot = [(x + (bw * 0.55 if hai else 0), gt[i], d.get("mau", nhan_hex if (hai or i == imax) else phu))]
        if hai:
            cot.insert(0, (x - bw * 0.55, gt0[i], luoi if do_sang(luoi) > 0.5 else phu))
        for (xx, v, cc) in cot:
            hgt = max(6, cao * v / vmax)
            them({"loai": "hinh", "dang": "chu-nhat", "rong": bw, "cao": hgt, "bo_goc": min(bw * 0.22, 18 * k), "mau": cc, "neo": [0.5, 1],
                  "vi_tri": [xx, day_y], "bd": t0, "mo": 1.0 if cc != phu else 0.55,
                  "vao": {"kieu": "quet-len", "dai": 0.8, "easing": "nhan-manh"}})
        hgt = max(6, cao * gt[i] / vmax)
        if hai:  # nhãn % thay đổi phía trên cặp cột
            dt = (gt[i] - gt0[i]) / gt0[i] * 100 if gt0[i] else 0
            them({"loai": "chu", "noi_dung": ("+" if dt >= 0 else "") + fmt_pt(dt) + "%", "co": max(CO["nhan"] * 0.92, CO["nho"]),
                  "font": "so", "mau": tang if dt >= 0 else giam, "vi_tri": [x, day_y - max(hgt, cao * gt0[i] / vmax) - CO["nhan"] * 0.9],
                  "hieu_ung": "nay-tung-tu", "bd": t0 + 0.55, "bong": False, "mot_dong": True, "rong_toi_da": o * 0.98})
        else:
            them({"loai": "chu", "noi_dung": fmt_so(gt[i], doc_so(str(d["gia_tri"]))[1] if isinstance(d["gia_tri"], str) else
                                                   (0 if gt[i] == int(gt[i]) else 1)) + dv,
                  "hieu_ung": "dem-so", "dai_dem": 0.9, "co": CO["nhan"], "font": "so", "mau": chu_mau if i == imax else phu,
                  "vi_tri": [x, day_y - hgt - CO["nhan"] * 0.85], "bd": t0 + 0.1, "vao": {"kieu": "mo", "dai": 0.3}, "bong": False,
                  "mot_dong": True, "rong_toi_da": o * 0.98})
        them({"loai": "chu", "noi_dung": d.get("nhan", ""), "hieu_ung": "hien-mat-na", "co": CO["nho"] if xuong else max(CO["nhan"] * 0.9, CO["nho"]),
              "font": "noi-dung", "mau": phu, "vi_tri": [x, day_y + CO["nhan"] * (1.5 if xuong else 0.95)], "bd": t0 + 0.15,
              "rong_toi_da": o * 0.98, "bong": False, "mot_dong": not xuong, "dong_cach": 1.05})
    if hai:  # chú thích hai kỳ
        ky = K.get("ky", ["Kỳ trước", "Kỳ này"])
        yy = day_y + CO["nhan"] * 2.45 + them_cao
        for j, (lab, cc) in enumerate(((ky[0], phu), (ky[1], nhan_hex))):
            xx = cx + (-1 if j == 0 else 1) * rong * 0.22
            them({"loai": "hinh", "dang": "tron", "ban_kinh": CO["nhan"] * 0.22, "mau": cc, "vi_tri": [xx - CO["nhan"] * 0.7, yy],
                  "bd": bd + 0.5, "vao": {"kieu": "nay", "dai": 0.5}})
            them({"loai": "chu", "noi_dung": lab, "co": max(CO["nhan"] * 0.85, CO["nho"]), "font": "noi-dung", "mau": phu, "can": "trai",
                  "vi_tri": [xx - CO["nhan"] * 0.25, yy], "hieu_ung": "hien-mat-na", "bd": bd + 0.55, "bong": False})


def _k_bieu_do_tron(K, ctx, canh_dai, B):
    """Khối bieu-do-tron."""
    W, H, doc, bd, nhan_hex, chu_mau, phu, luoi = B["W"], B["H"], B["doc"], B["bd"], B["nhan_hex"], B["chu_mau"], B["phu"], B["luoi"]
    pal, CO, them, tieu_de = B["pal"], B["CO"], B["them"], B["tieu_de"]
    r = K.get("ban_kinh", W * (0.22 if doc else 0.13))
    cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
    day = r * 0.2
    dl = K.get("du_lieu")
    tieu_de(cx, cy - r - CO["h2"] * 1.3, bd)
    them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": day, "mau": luoi, "dau_tron": False, "vi_tri": [cx, cy], "bd": bd,
          "vao": {"kieu": "mo", "dai": 0.4}})
    if dl:  # nhiều phần: các cung nối nhau + chú thích
        tong = sum(_so(d["gia_tri"]) for d in dl) or 1
        g = -90.0
        for i, d in enumerate(dl):
            ph = _so(d["gia_tri"]) / tong
            t0 = bd + 0.2 + 0.25 * i
            them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": day, "mau": d.get("mau", pal[i % len(pal)]), "dau_tron": False,
                  "goc_bd": g + 1.2, "vi_tri": [cx, cy], "bd": t0, "kf": {"ve": [[t0, 0], [t0 + 0.7, max(ph - 0.007, 0.001), "nhan-manh"]]}})
            g += 360 * ph
            yy = cy + r + CO["nhan"] * (1.4 + 1.25 * i) if doc else cy - r * 0.6 + CO["nhan"] * 1.25 * i
            xx = cx - W * 0.25 if doc else cx + r * 1.4
            them({"loai": "hinh", "dang": "tron", "ban_kinh": CO["nhan"] * 0.24, "mau": d.get("mau", pal[i % len(pal)]),
                  "vi_tri": [xx, yy], "bd": t0, "vao": {"kieu": "nay", "dai": 0.5}})
            them({"loai": "chu", "noi_dung": "%s  %s%%" % (d.get("nhan", ""), fmt_pt(ph * 100)), "co": max(CO["nhan"] * 0.9, CO["nho"]),
                  "font": "noi-dung", "mau": chu_mau, "can": "trai", "vi_tri": [xx + CO["nhan"] * 0.55, yy], "hieu_ung": "hien-mat-na",
                  "bd": t0 + 0.1, "bong": False})
        imax = max(range(len(dl)), key=lambda i: _so(dl[i]["gia_tri"]))
        them({"loai": "chu", "noi_dung": fmt_so(_so(dl[imax]["gia_tri"]) / tong * 100, 0) + "%", "hieu_ung": "dem-so", "dai_dem": 1.1,
              "co": r * 0.42, "font": "so", "mau": chu_mau, "vi_tri": [cx, cy - r * 0.08], "bd": bd + 0.2, "vao": {"kieu": "mo", "dai": 0.2},
              "bong": False, "mot_dong": True, "rong_toi_da": r * 1.4})
        them({"loai": "chu", "noi_dung": str(dl[imax].get("nhan", "")), "co": max(CO["nhan"] * 0.85, CO["nho"]), "font": "noi-dung", "mau": phu,
              "vi_tri": [cx, cy + r * 0.3], "hieu_ung": "hien-mat-na", "bd": bd + 0.5, "bong": False, "mot_dong": True, "rong_toi_da": r * 1.3})
    else:
        v = float(K.get("gia_tri", 75))
        them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": day, "mau": nhan_hex, "vi_tri": [cx, cy], "bd": bd,
              "kf": {"ve": [[bd, 0], [bd + 1.3, v / 100.0, "nhan-manh"]]}})
        them({"loai": "chu", "noi_dung": fmt_so(v, 0 if v == int(v) else 1) + "%", "hieu_ung": "dem-so", "dai_dem": 1.3, "co": r * 0.46,
              "font": "so", "mau": chu_mau, "vi_tri": [cx, cy], "bd": bd, "vao": {"kieu": "mo", "dai": 0.2}, "bong": False,
              "mot_dong": True, "rong_toi_da": r * 1.4})
        if K.get("nhan"):
            them({"loai": "chu", "noi_dung": K["nhan"], "hieu_ung": "hien-mat-na", "co": CO["than"], "font": "noi-dung", "mau": phu,
                  "vi_tri": [cx, cy + r + CO["than"] * 1.5], "bd": bd + 0.5, "rong_toi_da": W * 0.85, "bong": False})


def _k_dem_nguoc(K, ctx, canh_dai, B):
    """Khối dem-nguoc."""
    W, H, doc, bd, nhan_hex, chu_mau, luoi, CO = B["W"], B["H"], B["doc"], B["bd"], B["nhan_hex"], B["chu_mau"], B["luoi"], B["CO"]
    them = B["them"]
    tu, moi = int(K.get("tu", 3)), float(K.get("moi", 1.0))
    cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
    r = K.get("ban_kinh", W * (0.22 if doc else 0.13))
    them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": r * 0.08, "mau": luoi, "dau_tron": False, "vi_tri": [cx, cy], "bd": bd,
          "kt": bd + tu * moi, "vao": {"kieu": "mo", "dai": 0.3}})
    for j, so in enumerate(range(tu, 0, -1)):
        t0 = bd + j * moi
        them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": r * 0.08, "mau": nhan_hex, "vi_tri": [cx, cy], "bd": t0, "kt": t0 + moi,
              "kf": {"ve": [[t0, 1.0], [t0 + moi, 0.0, "inOutSine"]]}})
        them({"loai": "chu", "noi_dung": str(so), "hieu_ung": "nay-tung-tu", "co": r * 1.05, "font": "so", "mau": chu_mau,
              "vi_tri": [cx, cy], "bd": t0, "kt": t0 + moi * 0.96, "ra": {"kieu": "mo", "dai": 0.12, "easing": "nhan-manh-ra"}, "bong": False})
    if K.get("chu_cuoi", "BẮT ĐẦU!"):
        them({"loai": "chu", "noi_dung": K.get("chu_cuoi", "BẮT ĐẦU!"), "hieu_ung": "dap", "co": CO["h1"] * 1.2, "font": "tieu-de",
              "mau": nhan_hex, "vi_tri": [cx, cy], "bd": bd + tu * moi, "rong_toi_da": W * 0.9, "mot_dong": True})


def _k_so_sanh(K, ctx, canh_dai, B):
    """Khối so-sanh."""
    W, H, doc, bd, pal, CO, them = B["W"], B["H"], B["doc"], B["bd"], B["pal"], B["CO"], B["them"]
    A, B = K.get("trai", {"ten": "ĐỘI A"}), K.get("phai", {"ten": "ĐỘI B"})
    ca, cb = A.get("mau", pal[0]), B.get("mau", pal[1 % len(pal)])
    if doc:
        o = [(A, [W / 2, H * 0.25], ca, "truot-phai", 0.36), (B, [W / 2, H * 0.75], cb, "truot-trai", 0.66)]
        kt_pn = (W, H / 2 + 2)
    else:
        o = [(D, [x, H / 2], cc, vk, None) for D, x, cc, vk in ((A, W * 0.25, ca, "truot-phai"), (B, W * 0.75, cb, "truot-trai"))]
        kt_pn = (W / 2 + 2, H)
    for D, vt, cc, vk, yt in o:
        them({"loai": "hinh", "dang": "chu-nhat", "rong": kt_pn[0], "cao": kt_pn[1], "mau": cc, "vi_tri": vt, "bd": bd,
              "vao": {"kieu": vk, "dai": 0.7, "khoang": W, "easing": "nhan-manh"}})
        if D.get("anh"):
            them({"loai": "anh", "file": D["anh"], "rong": W * (0.4 if doc else 0.36), "vi_tri": [vt[0], vt[1] - (H * 0.04 if doc else H * 0.08)],
                  "bd": bd + 0.4, "vao": {"kieu": "nay", "dai": 0.7}})
        them({"loai": "chu", "noi_dung": D.get("ten", ""), "hieu_ung": "hien-mat-na", "co": CO["h1"], "font": "tieu-de", "mau": chu_tren(cc),
              "vi_tri": [vt[0], H * yt] if doc else [vt[0], H * 0.75], "bd": bd + 0.55, "rong_toi_da": W * (0.8 if doc else 0.44), "bong": False})
    nen_vs = K.get("mau_giua", "#111111")
    them({"loai": "hinh", "dang": "tron", "ban_kinh": CO["h1"] * 1.0, "mau": nen_vs, "vien": {"mau": "#ffffff", "day": 6}, "vi_tri": [W / 2, H / 2],
          "bd": bd + 0.65, "vao": {"kieu": "nay", "dai": 0.7}})
    them({"loai": "chu", "noi_dung": K.get("chu_giua", "VS"), "hieu_ung": "dap", "co": CO["h1"] * 0.9, "font": "so", "mau": "#ffffff",
          "vi_tri": [W / 2, H / 2], "bd": bd + 0.75, "bong": False})


def _k_danh_sach(K, ctx, canh_dai, B):
    """Khối danh-sach."""
    W, H, bd, nhan_hex, chu_mau, CO, them = B["W"], B["H"], B["bd"], B["nhan_hex"], B["chu_mau"], B["CO"], B["them"]
    muc = K.get("muc", ["Mục 1", "Mục 2"])
    co = K.get("co", CO["than"])
    x0, y0 = K.get("vi_tri", [W * 0.1, H * 0.35])
    gian = K.get("gian", co * 2.05)
    rong_the = K.get("rong", W - 2 * x0)
    for i, m_ in enumerate(muc):
        t0 = bd + i * K.get("cach", 0.18)
        yy = y0 + i * gian
        them({"loai": "hinh", "dang": "the", "rong": rong_the, "cao": co * 1.6, "bo_goc": co * 0.4, "neo": [0, 0.5], "vi_tri": [x0, yy],
              "bd": t0, "bong": {"mo": 0.25, "nhoe": 14, "lech": [0, 6]}, "vao": {"kieu": "truot-phai", "dai": 0.55, "khoang": W * 0.06}})
        them({"loai": "hinh", "dang": "tron", "ban_kinh": co * 0.48, "mau": nhan_hex, "vi_tri": [x0 + co * 0.8, yy], "bd": t0 + 0.08,
              "vao": {"kieu": "nay", "dai": 0.6}})
        them({"loai": "chu", "noi_dung": str(i + 1), "co": co * 0.62, "font": "so", "mau": chu_tren(nhan_hex), "vi_tri": [x0 + co * 0.8, yy],
              "hieu_ung": "khong", "bd": t0 + 0.12, "vao": {"kieu": "mo", "dai": 0.3}, "bong": False})
        them({"loai": "chu", "noi_dung": m_, "co": co, "font": "nhan", "can": "trai", "mau": chu_mau, "vi_tri": [x0 + co * 1.6, yy],
              "hieu_ung": "hien-mat-na", "bd": t0 + 0.12, "rong_toi_da": rong_the - co * 2.2, "bong": False, "mot_dong": True})


def _k_trich_dan(K, ctx, canh_dai, B):
    """Khối trich-dan."""
    W, H, bd, nhan_hex, chu_mau, phu, CO, them = B["W"], B["H"], B["bd"], B["nhan_hex"], B["chu_mau"], B["phu"], B["CO"], B["them"]
    cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
    co = K.get("co", CO["h2"])
    them({"loai": "chu", "noi_dung": "\u201c", "co": co * 3.4, "font": "Fraunces:900", "mau": nhan_hex, "bong": False,
          "vi_tri": [cx, cy - co * 2.4], "bd": bd, "hieu_ung": "nay-tung-tu"})
    them({"loai": "chu", "noi_dung": K.get("noi_dung", "Trích dẫn"), "co": co, "font": K.get("font", "tieu-de"), "mau": chu_mau,
          "vi_tri": [cx, cy], "hieu_ung": "hien-mat-na", "bd": bd + 0.3, "rong_toi_da": W * 0.8, "bong": False})
    if K.get("tac_gia"):
        them({"loai": "hinh", "dang": "chu-nhat", "rong": co * 1.4, "cao": 4, "mau": nhan_hex, "vi_tri": [cx, cy + co * 2.0], "bd": bd + 0.8,
              "vao": {"kieu": "quet-phai", "dai": 0.5, "easing": "nhan-manh"}})
        them({"loai": "chu", "noi_dung": K["tac_gia"], "co": CO["nhan"], "font": "nhan", "mau": phu, "vi_tri": [cx, cy + co * 2.6],
              "hieu_ung": "hien-mat-na", "bd": bd + 0.9, "bong": False})


def _k_nut_dang_ky(K, ctx, canh_dai, B):
    """Khối nut-dang-ky."""
    W, H, bd, k, CO, them = B["W"], B["H"], B["bd"], B["k"], B["CO"], B["them"]
    cx, cy = K.get("vi_tri", [W / 2, H * 0.62])
    co = CO["than"] * 1.1
    c1, c2 = K.get("chu", "ĐĂNG KÝ"), K.get("chu_sau", "ĐÃ ĐĂNG KÝ")
    bw = max(_rong_chu(ctx, c1, co, "tieu-de"), _rong_chu(ctx, c2, co, "tieu-de")) + co * 1.8
    bh = co * 2.0
    tc_ = bd + K.get("luc_bam", 1.4)
    bam = [[tc_, 1.0], [tc_ + 0.09, 0.9, "nhan-manh"], [tc_ + 0.55, 1.0, "lo-xo"]]
    mau_nut = K.get("mau_nut", "#ff2d55")
    them({"loai": "hinh", "dang": "the", "rong": bw, "cao": bh, "bo_goc": bh / 2, "mau": mau_nut, "vien_sang": "#ffffff40", "kinh": 0,
          "vi_tri": [cx, cy], "bd": bd, "kt": tc_ + 0.1, "vao": {"kieu": "nay", "dai": 0.7}, "kf": {"tl": bam}})
    them({"loai": "hinh", "dang": "the", "rong": bw, "cao": bh, "bo_goc": bh / 2, "mau": "#2b2b30", "vien_sang": "#ffffff26", "kinh": 0,
          "vi_tri": [cx, cy], "bd": tc_ + 0.05, "kf": {"tl": bam}})
    them({"loai": "chu", "noi_dung": c1, "co": co, "font": "tieu-de", "mau": chu_tren(mau_nut), "bong": False, "vi_tri": [cx, cy],
          "hieu_ung": "khong", "bd": bd + 0.15, "kt": tc_ + 0.1, "vao": {"kieu": "mo", "dai": 0.25}, "kf": {"tl": bam}})
    them({"loai": "chu", "noi_dung": c2, "co": co, "font": "tieu-de", "mau": "#d1d1d6", "bong": False, "vi_tri": [cx, cy], "hieu_ung": "khong",
          "bd": tc_ + 0.05, "kf": {"tl": bam}})
    them({"loai": "hinh", "dang": "tron", "ban_kinh": 22 * k, "mau": "#ffffff", "vien": {"mau": "#000000", "day": 4}, "z": 0,
          "bd": bd + 0.5, "kt": tc_ + 0.9, "ra": {"kieu": "mo", "dai": 0.2},
          "kf": {"x": [[bd + 0.5, cx + bw * 0.9], [tc_ - 0.05, cx + bw * 0.18, "nhan-manh"]],
                 "y": [[bd + 0.5, cy + bh * 2.2], [tc_ - 0.05, cy + bh * 0.15, "nhan-manh"]],
                 "tl": [[tc_ - 0.05, 1], [tc_, 0.75], [tc_ + 0.3, 1, "lo-xo"]]}})


def _k_logo_hien(K, ctx, canh_dai, B):
    """Khối logo-hien."""
    W, H, doc, bd, nhan_hex, chu_mau, CO, them = B["W"], B["H"], B["doc"], B["bd"], B["nhan_hex"], B["chu_mau"], B["CO"], B["them"]
    cx, cy = K.get("vi_tri", [W / 2, H / 2])
    rong = K.get("rong", W * (0.42 if doc else 0.25))
    for j in range(2):
        t0 = bd + 0.1 + j * 0.2
        them({"loai": "hinh", "dang": "tron", "ban_kinh": rong * 0.55, "mau": "#00000000", "vien": {"mau": nhan_hex, "day": 5},
              "vi_tri": [cx, cy], "bd": t0, "kt": t0 + 1.0, "kf": {"tl": [[t0, 0.6], [t0 + 1.0, 1.9, "nhan-manh"]], "mo": [[t0, 1], [t0 + 1.0, 0, "inQuad"]]}})
    them({"loai": "anh", "file": K["file"], "rong": rong, "vi_tri": [cx, cy], "bd": bd, "vao": {"kieu": "nay", "dai": 0.8}})
    if K.get("khau_hieu"):
        them({"loai": "chu", "noi_dung": K["khau_hieu"], "co": CO["than"], "font": "nhan", "mau": chu_mau, "vi_tri": [cx, cy + rong * 0.72],
              "hieu_ung": "hien-mat-na", "bd": bd + 0.6, "bong": False})


def _k_thanh_tien_do(K, ctx, canh_dai, B):
    """Khối thanh-tien-do."""
    W, H, doc, bd, nhan_hex, chu_mau, phu, luoi = B["W"], B["H"], B["doc"], B["bd"], B["nhan_hex"], B["chu_mau"], B["phu"], B["luoi"]
    k, CO, them = B["k"], B["CO"], B["them"]
    v = float(K.get("gia_tri", 70))
    rong, cao = K.get("rong", W * (0.62 if doc else 0.6)), K.get("cao", 26 * k)
    cx, cy = K.get("vi_tri", [W / 2 - (W * 0.03 if doc else 0), H * 0.6])
    them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": cao, "bo_goc": cao / 2, "mau": luoi, "vi_tri": [cx, cy], "bd": bd,
          "vao": {"kieu": "mo", "dai": 0.3}})
    them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": cao, "bo_goc": cao / 2, "mau": nhan_hex, "vi_tri": [cx, cy], "bd": bd,
          "kf": {"lo": [[bd + 0.2, 0.0], [bd + 1.4, v / 100.0, "nhan-manh"]]}})
    them({"loai": "chu", "noi_dung": fmt_so(v, 0 if v == int(v) else 1) + "%", "hieu_ung": "dem-so", "dai_dem": 1.2, "co": CO["than"], "font": "so",
          "mau": chu_mau, "can": "phai", "vi_tri": [cx + rong / 2, cy - cao - CO["than"] * 0.6], "bd": bd + 0.2, "bong": False})
    if K.get("nhan"):
        them({"loai": "chu", "noi_dung": K["nhan"], "co": CO["nhan"], "font": "nhan", "mau": phu, "can": "trai",
              "vi_tri": [cx - rong / 2, cy - cao - CO["than"] * 0.6], "hieu_ung": "hien-mat-na", "bd": bd, "bong": False})


def _k_the_so_lieu(K, ctx, canh_dai, B):
    """Khối the-so-lieu / the-kpi / phan-tram-doi."""
    W, H, doc, kieu, bd, chu_mau, phu, tang = B["W"], B["H"], B["doc"], B["kieu"], B["bd"], B["chu_mau"], B["phu"], B["tang"]
    giam, k, CO, them, the = B["giam"], B["k"], B["CO"], B["them"], B["the"]
    cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
    rong = K.get("rong", W * (0.78 if doc else 0.42))
    tdoi = K.get("thay_doi")  # % so với kỳ trước, ví dụ 12.5 hoặc -4
    if kieu == "phan-tram-doi":
        tdoi = float(K.get("gia_tri", 12))
    co_so = CO["so_lon"] if kieu != "phan-tram-doi" else CO["so_lon"] * 1.05
    cao = K.get("cao", co_so * 1.3 + CO["nhan"] * 1.8 + (CO["than"] * 1.9 if tdoi is not None or K.get("ghi_chu") else 0) + 70 * k)
    the(cx, cy, rong, cao, bd, vao_kieu="nay", **({"vao": {"kieu": "nay", "dai": 0.75}}))
    y_nhan = cy - cao / 2 + 35 * k + CO["nhan"] * 0.7
    them({"loai": "chu", "noi_dung": K.get("nhan", ""), "co": CO["nhan"], "font": "nhan", "mau": phu, "vi_tri": [cx, y_nhan],
          "hieu_ung": "hien-mat-na", "bd": bd + 0.25, "rong_toi_da": rong * 0.86, "bong": False, "mot_dong": True})
    y_so = y_nhan + CO["nhan"] * 0.8 + co_so * 0.62
    if kieu == "phan-tram-doi":
        len_ = tdoi >= 0
        cc = tang if len_ else giam
        so_txt = ("+" if len_ else "-") + fmt_pt(abs(tdoi)) + "%"
        tw = _rong_chu(ctx, so_txt, co_so, "so")
        them({"loai": "hinh", "dang": "tam-giac", "huong": "len" if len_ else "xuong", "rong": co_so * 0.5, "mau": cc,
              "vi_tri": [cx - tw / 2 - co_so * 0.18, y_so + co_so * 0.04], "bd": bd + 0.35,
              "vao": {"kieu": "truot-len" if len_ else "truot-xuong", "dai": 0.7, "khoang": co_so * 0.6, "easing": "lo-xo"}})
        them({"loai": "chu", "noi_dung": so_txt, "hieu_ung": "dem-so", "dai_dem": 1.1, "co": co_so, "font": "so", "mau": cc,
              "vi_tri": [cx + co_so * 0.22, y_so], "bd": bd + 0.3, "bong": False, "mot_dong": True, "rong_toi_da": rong * 0.7})
    else:
        them({"loai": "chu", "noi_dung": str(K.get("so", "1.000")), "hieu_ung": "dem-so", "dai_dem": 1.2, "co": co_so, "font": "so",
              "mau": chu_mau, "to_chuyen_mau": K.get("chuyen_mau_so"), "vi_tri": [cx, y_so], "bd": bd + 0.3, "bong": False,
              "mot_dong": True, "rong_toi_da": rong * 0.88})
    y3 = y_so + co_so * 0.62 + CO["than"] * 0.95
    if tdoi is not None and kieu != "phan-tram-doi":
        len_ = float(tdoi) >= 0
        cc = tang if len_ else giam
        txt = ("+" if len_ else "-") + fmt_pt(abs(float(tdoi))) + "%"
        txt2 = K.get("so_voi", "so với kỳ trước")
        cn = max(CO["nhan"] * 0.88, CO["nho"])
        pw = _rong_chu(ctx, txt, cn, "so") + cn * 1.9
        w2 = _rong_chu(ctx, txt2, cn, "noi-dung")
        xp = cx - (pw + cn * 0.5 + w2) / 2 + pw / 2  # viên thuốc % + chú thích, canh giữa cả cụm
        them({"loai": "hinh", "dang": "the", "rong": pw, "cao": cn * 1.7, "bo_goc": cn * 0.85, "mau": cc + "2e" if len(cc) == 7 else cc,
              "vien_sang": None, "kinh": 0, "bong": None, "vi_tri": [xp, y3], "bd": bd + 0.7, "vao": {"kieu": "nay", "dai": 0.6}})
        them({"loai": "hinh", "dang": "tam-giac", "huong": "len" if len_ else "xuong", "rong": cn * 0.5, "mau": cc,
              "vi_tri": [xp - pw / 2 + cn * 0.65, y3], "bd": bd + 0.78, "vao": {"kieu": "nay", "dai": 0.5}})
        them({"loai": "chu", "noi_dung": txt, "co": cn, "font": "so", "mau": cc, "can": "trai",
              "vi_tri": [xp - pw / 2 + cn * 1.1, y3], "hieu_ung": "khong", "bd": bd + 0.78, "vao": {"kieu": "mo", "dai": 0.3}, "bong": False})
        them({"loai": "chu", "noi_dung": txt2, "co": cn, "font": "noi-dung", "mau": phu, "can": "trai",
              "vi_tri": [xp + pw / 2 + cn * 0.5, y3], "hieu_ung": "hien-mat-na", "bd": bd + 0.85, "bong": False})
    elif K.get("ghi_chu") or kieu == "phan-tram-doi":
        them({"loai": "chu", "noi_dung": K.get("ghi_chu", K.get("so_voi", "so với kỳ trước")), "co": max(CO["nhan"] * 0.9, CO["nho"]), "font": "noi-dung",
              "mau": phu, "vi_tri": [cx, y3], "hieu_ung": "hien-mat-na", "bd": bd + 0.7, "bong": False, "rong_toi_da": rong * 0.86})


def _k_bieu_do_duong(K, ctx, canh_dai, B):
    """Khối bieu-do-duong."""
    W, H, doc, bd, nhan_hex, chu_mau, phu, luoi = B["W"], B["H"], B["doc"], B["bd"], B["nhan_hex"], B["chu_mau"], B["phu"], B["luoi"]
    k, CO, them, the, tieu_de = B["k"], B["CO"], B["them"], B["the"], B["tieu_de"]
    dl = K.get("du_lieu", [])
    gt = [_so(d["gia_tri"]) for d in dl]
    if len(gt) < 2:
        raise ValueError("bieu-do-duong cần ít nhất 2 điểm trong du_lieu")
    rong, cao = K.get("rong", W * (0.74 if doc else 0.68)), K.get("cao", H * (0.26 if doc else 0.4))
    cx, cy = K.get("vi_tri", [W * 0.5 + W * 0.04, H * 0.55])
    dem = 56 * k
    if K.get("the", True):
        the(cx - W * 0.04, cy - CO["nhan"] * 0.35, rong + dem * 2 + W * 0.08,
            cao + dem * 2 + CO["nhan"] * 3.1 + (CO["h2"] * 1.4 if K.get("tieu_de") else 0), bd)
    tieu_de(cx - W * 0.04, cy - cao / 2 - CO["nhan"] * 1.9 - CO["h2"] * 0.4, bd + 0.15)  # chừa chỗ cho nhãn giá trị cuối
    lo_, hi_ = min(gt), max(gt)
    moc = _moc_dep(hi_)
    if lo_ > hi_ * 0.5:  # dữ liệu nằm cao: trục không cần bắt đầu từ 0 (đường biểu đồ, khác cột)
        b0 = _moc_dep(hi_ - lo_)[1]
        day0 = b0 * math.floor(lo_ / b0)
        moc = [day0 + b0 * i for i in range(int(math.ceil((hi_ - day0) / b0)) + 1)]
    v0, v1 = moc[0], moc[-1]
    x_trai, y_day = cx - rong / 2, cy + cao / 2
    dv = K.get("don_vi", "")
    for j, mv in enumerate(moc):
        yy = y_day - cao * (mv - v0) / max(v1 - v0, 1e-9)
        them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 2, "mau": luoi, "neo": [0, 0.5], "vi_tri": [x_trai, yy],
              "bd": bd + 0.1 + 0.05 * j, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
        them({"loai": "chu", "noi_dung": _gon_so(mv), "co": max(CO["nhan"] * 0.72, CO["nho"]), "font": "noi-dung", "mau": phu, "can": "phai",
              "vi_tri": [x_trai - 16 * k, yy], "hieu_ung": "khong", "bd": bd + 0.15 + 0.05 * j, "vao": {"kieu": "mo", "dai": 0.4}, "bong": False})
    n = len(gt)
    pts = [(rong * i / (n - 1), cao * (1 - (v - v0) / max(v1 - v0, 1e-9))) for i, v in enumerate(gt)]
    dur = float(K.get("dai_ve", 1.6))
    t0 = bd + 0.35
    them({"loai": "hinh", "dang": "do-thi", "diem": pts, "rong": rong, "cao": cao, "day": 7 * k, "mau": nhan_hex, "neo": [0, 0],
          "vi_tri": [x_trai, y_day - cao], "bd": t0, "kf": {"ve": [[t0, 0.0], [t0 + dur, 1.0, "nhan-manh"]]}})
    # chấm đầu bút chạy theo đường (đồng bộ với độ dài đã vẽ)
    mem = duong_cong_mem(pts, 14)
    e_ = ease("nhan-manh")
    kx, ky = [], []
    for i in range(41):
        q = i / 40
        p_ = cat_duong(mem, e_(q))[-1]
        kx.append([t0 + dur * q, x_trai + p_[0], "linear"])
        ky.append([t0 + dur * q, y_day - cao + p_[1], "linear"])
    them({"loai": "hinh", "dang": "tron", "ban_kinh": 13 * k, "mau": chu_mau, "vien": {"mau": nhan_hex, "day": 6 * k}, "vi_tri": [x_trai, y_day],
          "bd": t0, "kf": {"x": kx, "y": ky}, "lien_tuc": [{"kieu": "tho", "muc": 0.08, "chu_ky": 1.2}]})
    them({"loai": "chu", "noi_dung": fmt_so(gt[-1], doc_so(str(dl[-1]["gia_tri"]))[1] if isinstance(dl[-1]["gia_tri"], str) else
                                            (0 if gt[-1] == int(gt[-1]) else 1)) + dv,
          "hieu_ung": "nay-tung-tu", "co": CO["than"], "font": "so", "mau": chu_mau, "can": "phai",
          "vi_tri": [x_trai + rong, y_day - cao + pts[-1][1] - CO["than"] * 0.95], "bd": t0 + dur - 0.1, "bong": False})
    # nhãn trục ngang: đầu, giữa, cuối (hoặc tất cả nếu ít)
    chon = range(n) if n <= 7 else sorted({0, n // 2, n - 1})
    for i in chon:
        them({"loai": "chu", "noi_dung": str(dl[i].get("nhan", "")), "co": max(CO["nhan"] * 0.78, CO["nho"]), "font": "noi-dung", "mau": phu,
              "vi_tri": [x_trai + pts[i][0], y_day + CO["nhan"] * 0.85], "hieu_ung": "khong", "bd": t0 + dur * i / max(n - 1, 1),
              "vao": {"kieu": "mo", "dai": 0.4}, "bong": False, "mot_dong": True, "rong_toi_da": rong / min(n, 7) * 1.1})


def _k_dua_cot(K, ctx, canh_dai, B):
    """Khối dua-cot."""
    W, H, doc, bd, CO, them, tieu_de = B["W"], B["H"], B["doc"], B["bd"], B["CO"], B["them"], B["tieu_de"]
    so_hien = int(K.get("so_hien", min(6, len(K["muc"]))))
    rong = K.get("rong", W * (0.84 if doc else 0.7))
    cao = K.get("cao", min(H * (0.42 if doc else 0.56), so_hien * H * (0.072 if doc else 0.1)))
    cx, cy = K.get("vi_tri", [W / 2, H * 0.5])
    tieu_de(cx, cy - cao * 0.6 - CO["h2"] * 0.9, bd)
    them({"loai": "dua-cot", "ky": K["ky"], "muc": K["muc"], "so_hien": so_hien, "moi_ky": K.get("moi_ky", 1.2),
          "don_vi": K.get("don_vi", ""),
          "rong": rong, "cao": cao, "vi_tri": [cx, cy], "bd": bd + 0.2, "bang_mau": K.get("bang_mau"),
          "vao": {"kieu": "mo", "dai": 0.4}})


def _k_bang(K, ctx, canh_dai, B):
    """Khối bang."""
    W, H, doc, bd, nhan_hex, chu_mau, phu = B["W"], B["H"], B["doc"], B["bd"], B["nhan_hex"], B["chu_mau"], B["phu"]
    luoi, tang, giam, k, CO, them, the, tieu_de = B["luoi"], B["tang"], B["giam"], B["k"], B["CO"], B["them"], B["the"], B["tieu_de"]
    cot = K.get("cot", [])
    dong = K.get("dong", [])
    nc = max(len(cot), max((len(r) for r in dong), default=0))
    rong = K.get("rong", W * (0.88 if doc else 0.7))
    co = K.get("co", CO["nhan"] * 0.95)
    hh = co * 1.9
    cao = hh * (len(dong) + 1)
    cx, cy = K.get("vi_tri", [W / 2, H * 0.52])
    dem = 40 * k
    the(cx, cy, rong + dem * 2, cao + dem * 2 + (CO["h2"] * 1.4 if K.get("tieu_de") else 0), bd)
    tieu_de(cx, cy - cao / 2 - CO["h2"] * 0.5, bd + 0.12)
    x0, y0 = cx - rong / 2, cy - cao / 2
    # độ rộng cột: cột đầu (nhãn) rộng gấp rưỡi
    tl_ = [1.6] + [1.0] * (nc - 1)
    bw = [rong * t / sum(tl_) for t in tl_]
    xs = [x0 + sum(bw[:i]) for i in range(nc)]
    so_cot = [all(re.match(r"^[-+]?[\d.,]+%?$", str(r[i]).strip() or "x") for r in dong if i < len(r)) for i in range(nc)]
    noi = K.get("noi_bat")
    for i, h_ in enumerate(cot):
        can = "phai" if so_cot[i] and i > 0 else "trai"
        them({"loai": "chu", "noi_dung": str(h_).upper(), "co": co * 0.78, "font": "nhan", "mau": phu, "can": can,
              "vi_tri": [xs[i] + (bw[i] - 16 * k if can == "phai" else 16 * k), y0 + hh / 2], "hieu_ung": "hien-mat-na",
              "bd": bd + 0.2, "bong": False, "mot_dong": True, "rong_toi_da": bw[i] - 24 * k})
    them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 2, "mau": phu, "neo": [0, 0.5], "vi_tri": [x0, y0 + hh], "bd": bd + 0.25,
          "mo": 0.5, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
    for r_, row in enumerate(dong):
        t0 = bd + 0.35 + 0.12 * r_
        yy = y0 + hh * (r_ + 1.5)
        if noi == r_:
            them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": hh * 0.92, "bo_goc": hh * 0.25, "mau": nhan_hex + "33" if len(nhan_hex) == 7 else nhan_hex,
                  "neo": [0, 0.5], "vi_tri": [x0, yy], "bd": t0, "vao": {"kieu": "quet-phai", "dai": 0.5, "easing": "nhan-manh"}})
        elif r_ % 2 == 1:
            them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": hh * 0.92, "bo_goc": hh * 0.25, "mau": luoi, "neo": [0, 0.5],
                  "vi_tri": [x0, yy], "bd": t0, "mo": 0.7, "vao": {"kieu": "mo", "dai": 0.4}})
        for i in range(nc):
            if i >= len(row):
                continue
            can = "phai" if so_cot[i] and i > 0 else "trai"
            txt = str(row[i])
            cc = chu_mau
            if so_cot[i] and txt.strip().startswith(("+", "-")) and txt.strip().endswith("%"):
                cc = tang if txt.strip().startswith("+") else giam
            them({"loai": "chu", "noi_dung": txt, "co": co, "font": "so" if so_cot[i] and i > 0 else "noi-dung", "mau": cc, "can": can,
                  "vi_tri": [xs[i] + (bw[i] - 16 * k if can == "phai" else 16 * k), yy], "hieu_ung": "hien-mat-na", "bd": t0 + 0.04 * i,
                  "bong": False, "mot_dong": True, "rong_toi_da": bw[i] - 24 * k})


KHOI_HAM = {
    "thanh-ten": _k_thanh_ten,
    "tieu-de-hop": _k_tieu_de_hop,
    "bieu-do-cot": _k_bieu_do_cot,
    "so-sanh-ky": _k_bieu_do_cot,
    "bieu-do-tron": _k_bieu_do_tron,
    "dem-nguoc": _k_dem_nguoc,
    "so-sanh": _k_so_sanh,
    "danh-sach": _k_danh_sach,
    "trich-dan": _k_trich_dan,
    "nut-dang-ky": _k_nut_dang_ky,
    "logo-hien": _k_logo_hien,
    "thanh-tien-do": _k_thanh_tien_do,
    "the-so-lieu": _k_the_so_lieu,
    "the-kpi": _k_the_so_lieu,
    "phan-tram-doi": _k_the_so_lieu,
    "bieu-do-duong": _k_bieu_do_duong,
    "dua-cot": _k_dua_cot,
    "bang": _k_bang,
}


class Canh:
    def __init__(self, C, ctx, i):
        self.C, self.ctx, self.i = C, ctx, i
        self.dai = float(C["dai"])
        cc = C.get("chuyen_canh") or {"kieu": "cat"}
        self.chuyen = cc if isinstance(cc, dict) else {"kieu": cc}
        if self.chuyen.get("kieu", "cat") == "cat":
            self.chuyen = {"kieu": "cat", "dai": 0.0}
        self.chuyen.setdefault("dai", 0.45)
        W, H = ctx["W"], ctx["H"]
        nen_cd = ctx["cd"]["nen"][i % len(ctx["cd"]["nen"])] if ctx.get("cd") and "nen" not in C and not ctx.get("nen_rieng") else None
        self.nen = lam_nen(C.get("nen", nen_cd or ctx.get("nen")), W, H, ctx["goc"])
        self.cam = C.get("camera", {})
        ds = []
        for L in C.get("lop", []):
            if L.get("loai") in LOP_CHI_WEB:
                if not ctx.get("_bao_web"):
                    print("  (bỏ qua lớp %s: lớp này chỉ máy dựng web vẽ được; dựng bằng motion_web.py để có)" % L.get("loai"))
                    ctx["_bao_web"] = True
                continue
            ds += mo_khoi(L, ctx, self.dai) if L.get("loai") == "khoi" else [L]
        self.lop = [Lop(L, ctx, i * 100 + k, self.dai) for k, L in enumerate(ds)]
        self.rung = list(self.cam.get("rung", []))
        if isinstance(self.cam.get("rung"), dict):
            self.rung = [self.cam["rung"]]
        for lp in self.lop:  # chữ "đập" tự rung camera khi chạm
            if lp.chu and lp.chu.hu == "dap" and lp.L.get("rung_camera", True):
                self.rung.append({"bd": lp.bd + (lp.vao or {}).get("tre", 0) + lp.chu.dai_dv * 0.35, "dai": 0.35, "muc": lp.L.get("muc_rung", 14)})

    def camera(self, t):
        tu = self.cam.get("tu", {})
        den = self.cam.get("den", tu)
        e = ease(self.cam.get("easing", "inOutSine"))(kep(t / max(self.dai, 1e-3)))
        g = lambda k, d: tu.get(k, d) + (den.get(k, tu.get(k, d)) - tu.get(k, d)) * e
        z, x, y, r = g("zoom", 1.0), g("x", 0.0), g("y", 0.0), g("xoay", 0.0)
        for k, v in self.cam.get("kf", {}).items():
            val = noi_suy(v, t, None)
            if k == "zoom":
                z = val
            elif k == "x":
                x = val
            elif k == "y":
                y = val
            elif k == "xoay":
                r = val
        if self.cam.get("lac_tay"):
            m = self.cam["lac_tay"]
            x += m * nhieu_muot(t, self.i * 13 + 1, 0.35)
            y += m * nhieu_muot(t, self.i * 13 + 2, 0.35)
            r += m * 0.03 * nhieu_muot(t, self.i * 13 + 3, 0.3)
        dap = list(self.cam.get("dap", []))
        if self.cam.get("dap_nhip"):
            bd_canh = getattr(self, "bd_toan", self.ctx["_t_toan"] - t)
            dap += [b - bd_canh for b in self.ctx.get("nhip", [])[::int(self.cam.get("moi_nhip", 1))]]
        truoc = [d for d in dap if d <= t]
        if truoc:
            dt = t - max(truoc)
            # giật zoom: lên đỉnh trong ~3 khung rồi nhả mềm (không nhảy cóc một khung)
            z *= 1 + self.cam.get("muc_dap", 0.06) * (1 - math.exp(-dt * 45)) * math.exp(-dt * 7)
        for rg in self.rung:
            dt = t - rg.get("bd", 0)
            if 0 <= dt <= rg.get("dai", 0.3):
                a = rg.get("muc", 12) * (1 - dt / rg.get("dai", 0.3)) ** 2
                x += a * math.sin(dt * 2 * math.pi * 23 + 1.3)
                y += a * math.sin(dt * 2 * math.pi * 19 + 0.4)
        return z, x, y, r

    def M_cam(self, cam, z_sau):
        if z_sau <= 0:
            return np.eye(3)
        W, H = self.ctx["W"], self.ctx["H"]
        zoom, x, y, r = cam
        f = 1.0 / z_sau
        zf = 1 + (zoom - 1) * f
        return M_dich(W / 2, H / 2) @ M_xoay(r * f) @ M_ti_le(zf) @ M_dich(-W / 2 - x * f, -H / 2 - y * f)

    def ve(self, t, S, log=None):
        """Dựng khung của cảnh tại thời gian cục bộ t. S = hệ số thu nhỏ (bản nháp)."""
        W, H = self.ctx["W"], self.ctx["H"]
        Wc, Hc = int(round(W * S)), int(round(H * S))
        if S != 1 and getattr(self, "_nen_S", (None,))[0] != S:
            self._nen_S = (S, self.nen.resize((Wc, Hc), RS.BILINEAR))
        canvas = (self.nen if S == 1 else self._nen_S[1]).copy()
        cam = self.camera(t)
        MS = M_ti_le(S)
        beats = self.ctx.get("nhip", [])
        for lp in self.lop:
            if not lp.song(t):
                continue
            x, y, sc, rot, mo, lo = lp.bien_doi(t, beats)
            if mo <= 0.003:
                continue
            Mc = MS @ self.M_cam(cam, lp.z)
            if lp.loai == "hat":
                h = lp.hat
                tl = t
                for j in range(len(h["x"])):
                    zf = 1 / h["z"][j]
                    px = (h["x"][j] + h["toc"][0] * tl * zf + 10 * math.sin(tl * 0.7 + h["pha"][j])) % (W + 80) - 40
                    py = (h["y"][j] + h["toc"][1] * tl * zf) % (H + 80) - 40
                    s = h["co"][j] * zf / 32.0
                    Mj = MS @ self.M_cam(cam, lp.z * h["z"][j]) @ M_dich(px, py) @ M_ti_le(s) @ M_dich(-32, -32)
                    ve_sprite(canvas, lp.sp, Mj, mo * h["mo"][j])
                continue
            Ml = Mc @ M_dich(x, y) @ M_xoay(rot) @ M_ti_le(sc)
            if lp.chu:
                ch = lp.chu
                st = lp.bd + (lp.vao or {}).get("tre", 0) if isinstance(lp.vao, dict) else lp.bd
                hops = []
                for (u, dx, dy, usc, urot, umo, cat) in ch.don_vi_tai(t - st):
                    usx, usy = usc if isinstance(usc, tuple) else (usc, usc)
                    if umo <= 0.003 or usx <= 0.001 or usy <= 0.001:
                        continue
                    sp = u["sp"]
                    Mb = M_dich(-lp.neo[0] * ch.bw, -lp.neo[1] * ch.bh)
                    Mu = M_dich(u["ox"] + sp.w / 2 + dx, u["oy"] + sp.h / 2 + dy) @ M_xoay(urot) @ M_ti_le(usx, usy) @ M_dich(-sp.w / 2, -sp.h / 2)
                    M = Ml @ Mb @ Mu
                    if cat is None and lo:
                        cat = (0, 0, sp.w * lo[1], sp.h) if lo[0] == "ngang" else (0, sp.h * (1 - lo[1]), sp.w, sp.h)
                    if cat is not None and u["loai"] == "chu" and ch.hu == "truot-dong":
                        M = Ml @ Mb @ M_dich(u["ox"] + dx, u["oy"] + dy)
                    hop = ve_sprite(canvas, sp, M, mo * umo, cat)
                    if hop and u["loai"] == "chu" and hasattr(sp, "muc_chu"):
                        a0, b0, a1, b1 = sp.muc_chu
                        if cat is not None:
                            b1 = min(b1, cat[3])
                        g4 = M @ np.array([[a0, a1, a1, a0], [b0, b0, b1, b1], [1, 1, 1, 1]], dtype=np.float64)
                        hops.append((g4[0].min(), g4[1].min(), g4[0].max(), g4[1].max()))
                if ch.hu == "go-chu" and lp.L.get("con_tro", True):
                    self._con_tro(canvas, lp, ch, t - st, Ml, mo)
                if log is not None and hops:
                    x0 = min(h[0] for h in hops) / S
                    y0 = min(h[1] for h in hops) / S
                    x1 = max(h[2] for h in hops) / S
                    y1 = max(h[3] for h in hops) / S
                    log.append({"lop": lp.ten, "loai": "chu", "noi_dung": ch.noi_dung, "hop": [x0, y0, x1, y1], "mo": mo,
                                "co_px": ch.co * sc * self._zoom_hieu_dung(cam, lp.z), "mau": ch.mau[:3],
                                "co_vien": bool(ch.vien) or bool(ch.nen), "xong_vao": (t - st) >= ch.thoi_gian_vao(),
                                "dang_dem": ch.hu == "dem-so" and 0 <= t - st <= float(ch.L.get("dai_dem", 1.2)) + 0.05,
                                "tam": [float(v) / S for v in (Ml @ np.array([0, 0, 1.0]))[:2]]})
                continue
            if lp.video:
                k = min(int((t - lp.bd) * self.ctx["fps"]), len(lp.video) - 1)
                if lp.L.get("lap") and t - lp.bd >= len(lp.video) / self.ctx["fps"]:
                    k = int((t - lp.bd) * self.ctx["fps"]) % len(lp.video)
                if k != lp._vid_k:
                    lp._vid_k = k
                    lp.sp = Sprite(Image.open(lp.video[k]).convert("RGBA"))
            sp = lp.sp
            if getattr(lp, "ve_dong", None) is not None:  # lớp vẽ lại mỗi khung (đồ thị, cột đua)
                sp = Sprite(lp.ve_dong(t))
                M = Ml @ M_dich(-lp.neo[0] * sp.w, -lp.neo[1] * sp.h)
            elif lp.loai == "hinh" and lp.L.get("dang") == "duong":
                sp = Sprite(lp._ve_duong(noi_suy(lp.kf.get("ve"), t, 1.0)))
                Ml = Ml @ M_dich(lp.goc_duong[0], lp.goc_duong[1])
                M = Ml
            elif lp.loai == "hinh" and lp.L.get("dang") == "cung":
                sp = Sprite(lp._ve_cung(noi_suy(lp.kf.get("ve"), t, 1.0)))
                M = Ml @ M_dich(-lp.neo[0] * sp.w, -lp.neo[1] * sp.h)
            elif getattr(lp, "pad_the", None) is not None:  # thẻ: neo theo hình thẻ, không theo phần bóng
                P = lp.pad_the
                M = Ml @ M_dich(-P - lp.neo[0] * (sp.w - 2 * P), -P - lp.neo[1] * (sp.h - 2 * P))
                if getattr(lp, "kinh", 0) > 0 and mo > 0.02:
                    self._kinh_mo(canvas, lp, M, P, mo, S)
            else:
                tld = getattr(lp, "ti_le_dung", 1.0)
                M = Ml @ M_ti_le(tld) @ M_dich(-lp.neo[0] * sp.w, -lp.neo[1] * sp.h)
            cat = None
            if lo:
                cat = (0, 0, sp.w * kep(lo[1]), sp.h) if lo[0] == "ngang" else (0, sp.h * (1 - kep(lo[1])), sp.w, sp.h)
            hop = ve_sprite(canvas, sp, M, mo, cat)
            if log is not None and hop:
                log.append({"lop": lp.ten, "loai": lp.loai, "tam": [float(v) / S for v in (Ml @ np.array([0, 0, 1.0]))[:2]],
                            "co": [(hop[2] - hop[0]) / S, (hop[3] - hop[1]) / S]})
        return canvas, cam

    def thiet_ke(self):
        """Tóm tắt thiết kế cảnh cho bước soát chất lượng motion."""
        cam = self.cam
        tu, den = cam.get("tu", {}), cam.get("den", cam.get("tu", {}))
        cam_dong = any(abs(float(tu.get(k, d)) - float(den.get(k, d))) > e for k, d, e in
                       (("zoom", 1, 0.01), ("x", 0, 4), ("y", 0, 4), ("xoay", 0, 0.3))) or bool(cam.get("lac_tay")) or bool(cam.get("dap")) or bool(cam.get("dap_nhip"))
        lop_dong = []
        vao_ = []
        easing = []
        for lp in self.lop:
            L = lp.L
            if L.get("lien_tuc") or L.get("kf") or lp.loai in ("hat", "video") or lp.video:
                lop_dong.append(lp.ten)
            if lp.vao or lp.chu:
                st = lp.bd + ((lp.vao or {}).get("tre", 0) if isinstance(lp.vao, dict) else 0)
                vao_.append(round(st, 3))
                if isinstance(lp.vao, dict) and lp.vao.get("easing"):
                    easing.append(lp.vao["easing"])
        chu = [{"hieu_ung": lp.chu.hu, "so_tu": len(tach_tu(lp.chu.noi_dung)), "bd": round(lp.bd, 3), "khoi": bool(lp.L.get("_khoi"))}
               for lp in self.lop if lp.chu]
        chi_tiet = []  # từng lớp: vào/ra (thời lượng, đường cong thực dùng), font, cỡ, màu chữ
        for lp in self.lop:
            L = lp.L
            if L.get("_noi_bo"):
                continue
            mt = {"ten": lp.ten, "loai": lp.loai, "bd": round(lp.bd, 3), "khoi": L.get("_khoi")}
            for k_, vr, mac in (("vao", lp.vao, None), ("ra", lp.ra, "nhan-manh-ra")):
                if vr:
                    vr = vr if isinstance(vr, dict) else {"kieu": vr}
                    mt[k_] = {"kieu": vr.get("kieu", "mo"), "dai": float(vr.get("dai", 0.5)),
                              "easing": vr.get("easing", mac or ("lo-xo" if vr.get("kieu") == "nay" else "nhan-manh-vao"))}
            if lp.chu:
                ch = lp.chu
                mt["chu"] = {"hieu_ung": ch.hu, "font": os.path.basename(ch.fpath).split("[")[0].split("-")[0].split(".")[0],
                             "co": round(ch.co, 1), "mau": "#%02x%02x%02x" % tuple(ch.mau[:3]),
                             "dai_vao": round(ch.dai_dv + ch.tre * max(len(ch.dv) - 1, 0) if hasattr(ch, "dv") else ch.dai_dv, 3)}
            chi_tiet.append(mt)
        hu = self.C.get("hieu_ung") or []
        return {"camera_dong": cam_dong, "lop_dong": lop_dong, "vao": sorted(vao_), "easing": easing, "chu": chu, "chi_tiet": chi_tiet,
                "khoi": sorted({lp.L["_khoi"] for lp in self.lop if lp.L.get("_khoi")}),
                "hieu_ung_khung": [e.get("kieu") for e in (hu if isinstance(hu, list) else [hu])], "so_lop": len(self.lop)}

    def _kinh_mo(self, canvas, lp, M, P, mo, S):
        """Kính mờ: làm nhoè phần khung nằm dưới thẻ (backdrop blur), cắt theo bo góc của thẻ."""
        w, h = lp.kt_the
        g = M @ np.array([[P, P + w, P + w, P], [P, P, P + h, P + h], [1, 1, 1, 1]], dtype=np.float64)
        x0, y0, x1, y1 = int(math.floor(g[0].min())), int(math.floor(g[1].min())), int(math.ceil(g[0].max())), int(math.ceil(g[1].max()))
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(canvas.width, x1), min(canvas.height, y1)
        if X1 - X0 < 4 or Y1 - Y0 < 4:
            return
        r = max(1, int(lp.kinh * S * (x1 - x0) / max(w * S, 1)))
        le = r * 2
        vung = canvas.crop((max(0, X0 - le), max(0, Y0 - le), min(canvas.width, X1 + le), min(canvas.height, Y1 + le)))
        vung = vung.filter(ImageFilter.GaussianBlur(r))
        ox, oy = X0 - max(0, X0 - le), Y0 - max(0, Y0 - le)
        vung = vung.crop((ox, oy, ox + X1 - X0, oy + Y1 - Y0))
        mk = lp.mat_na_the.resize((max(1, x1 - x0), max(1, y1 - y0)), RS.BILINEAR).crop((X0 - x0, Y0 - y0, X1 - x0, Y1 - y0))
        if mo < 0.999:
            mk = mk.point(lambda v: int(v * mo))
        canvas.paste(vung, (X0, Y0), mk)

    def _zoom_hieu_dung(self, cam, z):
        return 1.0 if z <= 0 else 1 + (cam[0] - 1) / z

    def _con_tro(self, canvas, lp, ch, tl, Ml, mo):
        hien = [u for (u, dx, dy, sc, r, m, c) in ch.don_vi_tai(tl) if m > 0 and u["loai"] == "chu"]
        if not hien:
            return
        het = len(hien) == len([u for u in ch.dv if u["loai"] == "chu"])
        if het and int(tl * 2.2) % 2 == 1:
            return
        u = hien[-1]
        f = ch.f
        asc, desc = f.getmetrics()
        x = u["ox"] + u["sp"].w - (u["sp"].w - f.getlength(" ")) * 0
        pad_x = u["sp"].w - (u["sp"].w - 0)
        bw = max(3, ch.co * 0.07)
        bh = (asc + desc) * 0.9
        if not hasattr(ch, "_sp_tro"):
            c = ch.mau
            ch._sp_tro = Sprite(ve_sieu_mau(bw, bh, lambda d, s: d.rectangle([0, 0, bw * s, bh * s], fill=c)))
        # ký tự cuối đã hiện: con trỏ đặt ngay sau nó (theo bề rộng chữ thật, không tính phần đệm)
        pad = (u["sp"].w - f.getlength(self._chu_cua(ch, u))) / 2
        x = u["ox"] + u["sp"].w - pad + ch.co * 0.04
        y = u["oy"] + (u["sp"].h - bh) / 2 + ch.co * 0.1
        Mb = M_dich(-lp.neo[0] * ch.bw, -lp.neo[1] * ch.bh)
        ve_sprite(canvas, ch._sp_tro, Ml @ Mb @ M_dich(x, y), mo)

    @staticmethod
    def _chu_cua(ch, u):
        for k, v in ch._cache.items():
            if v[0] is u["sp"]:
                return k[0]
        return " "


__all__ = [_n for _n in list(globals()) if not _n.startswith("__")]  # cho phần sau nạp cả tên có dấu _
