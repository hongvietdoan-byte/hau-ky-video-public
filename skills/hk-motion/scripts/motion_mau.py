# -*- coding: utf-8 -*-
"""motion_mau.py: Mẫu dựng sẵn: biến storyboard thành canh.json theo mẫu.

Một phần của máy dựng motion (hk-motion). Chạy bằng motion.py; các phần nạp nối tiếp nhau:
motion_nen -> motion_chu -> motion_lop -> motion_khoi -> motion_chuyen -> motion_dung -> motion_mau -> motion.py
"""
from motion_dung import *  # noqa: F401,F403

# ----------------------------------------------------------------------------- mẫu (từ storyboard)

MAU = {
    # Mỗi mẫu gắn một chủ đề (assets/thiet_ke/chu_de.json): font theo vai (tieu-de, noi-dung, so, nhan) và màu lấy từ chủ đề.
    # Mẫu không có "nen" thì dùng nền của chủ đề.
    "giai-thich": {"mo_ta": "Giải thích, chia sẻ mẹo: nền dịu, chữ hiện qua mặt nạ từng từ, chuyển trượt, camera đẩy chậm",
                   "chu_de": "toi-hien-dai",
                   "chu": {"hieu_ung": ["hien-mat-na", "tach-dong"], "co": 92, "font": "tieu-de", "vi_tri": "tren", "so_le": "nhanh-dan"},
                   "chuyen": ["truot-trai", "truot-len"], "dai_chuyen": 0.45, "zoom": [1.0, 1.08],
                   "hat": True, "vignette": 0.25, "hat_phim": 0.0},
    "top-list": {"mo_ta": "Top N: số thứ tự to đập vào, tiêu đề nảy lò xo từng từ, chuyển quét nhanh",
                 "chu_de": "tuoi-tre",
                 "nen": [["#ff375f", "#2a0612"], ["#ff9f0a", "#2b1500"], ["#0a84ff", "#020f24"]],
                 "chu": {"hieu_ung": "nay-tung-tu", "co": 96, "font": "tieu-de", "vi_tri": "tren"},
                 "chuyen": ["quet-trai"], "dai_chuyen": 0.35, "zoom": [1.05, 1.16], "so_thu_tu": True,
                 "hat": False, "vignette": 0.3, "hat_phim": 0.03},
    "tin-nhanh": {"mo_ta": "Tin nhanh: thanh tiêu đề dưới, chữ trượt dòng, ảnh trôi chậm, chuyển mờ",
                  "chu_de": "doanh-nghiep",
                  "nen": [["#202020", "#000000"]],
                  "chu": {"hieu_ung": "truot-dong", "co": 78, "font": "tieu-de", "vi_tri": "duoi",
                          "nen_chu": {"mau": "#d70015", "bo_goc": 10}},
                  "chuyen": ["mo"], "dai_chuyen": 0.4, "zoom": [1.0, 1.06], "hat": False, "vignette": 0.15, "hat_phim": 0.0},
    "trailer-game": {"mo_ta": "Trailer game: tối, tương phản, chữ đập + rung, chớp trắng, hạt bụi, hạt phim",
                     "chu_de": "cong-nghe",
                     "nen": [["#10131c", "#000000"], ["#1d0b0b", "#000000"]],
                     "chu": {"hieu_ung": ["dap", "phong-chu-mo"], "co": 120, "font": "tieu-de", "vi_tri": "giua",
                             "vien": {"mau": "#000000", "day": 6}},
                     "chuyen": ["chop-trang", "zoom-vao"], "dai_chuyen": 0.3, "zoom": [1.0, 1.2], "hat": True,
                     "vignette": 0.45, "hat_phim": 0.05},
    "cau-chuyen": {"mo_ta": "Kể chuyện, trích dẫn: chậm, chữ tách dòng mềm, chuyển mờ, ảnh có chiều sâu",
                   "chu_de": "am-ap",
                   "chu": {"hieu_ung": ["tach-dong", "truot-dong"], "co": 84, "font": "tieu-de", "vi_tri": "duoi", "so_le": "cham-dan"},
                   "chuyen": ["mo"], "dai_chuyen": 0.8, "zoom": [1.0, 1.07], "hat": True, "vignette": 0.35, "hat_phim": 0.025},
    "quang-cao": {"mo_ta": "Quảng cáo sản phẩm: nhịp nhanh, chữ chuyển màu phát sáng, đập theo nhịp, quét màu, cảnh cuối có nút đăng ký",
                  "chu_de": "tuoi-tre",
                  "nen": [["#ff2d55", "#1a0010"], ["#5e5ce6", "#07061c"], ["#ff9f0a", "#1f0d00"]],
                  "chu": {"hieu_ung": ["phong-tung-tu", "bay-tung-chu", "dap"], "co": 110, "font": "tieu-de", "vi_tri": "giua",
                          "vien": {"mau": "#000000", "day": 5}},
                  "phong_chu": {"to_chuyen_mau": ["#ffffff", "#ffd60a"], "phat_sang": {"mau": "#ff375f", "mo": 0.6, "do_lan": 20}},
                  "chuyen": ["quet-mau", "zoom-vao", "cheo"], "dai_chuyen": 0.4, "mau_chuyen": ["#ffd60a", "#ffffff"],
                  "zoom": [1.02, 1.14], "dap_nhip": True, "cta": True, "hat": False, "vignette": 0.3, "hat_phim": 0.0},
    "so-lieu": {"mo_ta": "Số liệu, báo cáo: nền sạch theo chủ đề, chữ hiện qua mặt nạ, biểu đồ và thẻ số tự đếm, chuyển chéo gọn",
                "chu_de": "doanh-nghiep",
                "chu": {"hieu_ung": ["hien-mat-na", "phong-chu-mo"], "co": 88, "font": "tieu-de", "vi_tri": "tren"},
                "chuyen": ["cheo", "truot-trai"], "dai_chuyen": 0.45, "zoom": [1.0, 1.04],
                "hat": False, "vignette": 0.12, "hat_phim": 0.0},
    "bao-cao": {"mo_ta": "Báo cáo dạng trang chiếu: mỗi cảnh một tiêu đề, một biểu đồ trong thẻ và một dòng nhận xét; camera gần như đứng yên",
                "chu_de": "toi-hien-dai",
                "chu": {"hieu_ung": "hien-mat-na", "co": 80, "font": "tieu-de", "vi_tri": "tren"},
                "chuyen": ["truot-trai", "cheo"], "dai_chuyen": 0.5, "zoom": [1.0, 1.02],
                "hat": False, "vignette": 0.1, "hat_phim": 0.0},
    "su-kien": {"mo_ta": "Sự kiện, giải đấu: chữ xáo trộn kiểu máy, glitch, ô vuông, tách màu nhẹ, có thể đếm ngược mở đầu",
                "chu_de": "neon-dem",
                "nen": [["#120024", "#000000"], ["#001a2c", "#000000"]],
                "chu": {"hieu_ung": ["xao-tron", "nhieu", "phong-tung-tu"], "co": 112, "font": "tieu-de", "vi_tri": "giua"},
                "phong_chu": {"vien_ngoai": {"mau": "#bf5af2", "day": 4}, "phat_sang": {"mau": "#0af", "mo": 0.7, "do_lan": 18}},
                "chuyen": ["glitch", "khoi-vuong", "zoom-vao"], "dai_chuyen": 0.35, "zoom": [1.0, 1.18],
                "hieu_ung": [{"kieu": "tach-mau", "muc": 0.5}], "hat": True, "vignette": 0.45, "hat_phim": 0.04},
    "phong-van": {"mo_ta": "Phỏng vấn, chia sẻ: thanh tên người nói, chữ trượt dòng, chuyển mờ, màu phim ấm nhẹ",
                  "chu_de": "toi-hien-dai",
                  "nen": [["#2a2a2a", "#0b0b0b"]],
                  "chu": {"hieu_ung": ["truot-dong", "hien-mat-na"], "co": 82, "font": "tieu-de", "vi_tri": "tren"},
                  "chuyen": ["mo", "mo-nhoe"], "dai_chuyen": 0.5, "zoom": [1.0, 1.05],
                  "hieu_ung": [{"kieu": "mau-phim", "loai": "am", "muc": 0.5}], "hat": False, "vignette": 0.3, "hat_phim": 0.02},
    "vui-nhon": {"mo_ta": "Vui nhộn, giải trí: màu tươi, chữ nảy lò xo, lật, uốn sóng, viền đôi, chuyển tròn, rèm, cửa",
                 "chu_de": "tuoi-tre",
                 "nen": [["#ffcc00", "#ff6b00"], ["#34c759", "#007a3d"], ["#5ac8fa", "#0060df"], ["#ff6ac1", "#b1005f"]],
                 "chu": {"hieu_ung": ["nay-tung-tu", "lat-chu", "song"], "co": 104, "font": "tieu-de", "vi_tri": "giua", "mau": "#ffffff",
                         "vien": {"mau": "#1c1c1e", "day": 8}},
                 "phong_chu": {"vien_ngoai": {"mau": "#ffffff", "day": 5}},
                 "chuyen": ["tron", "rem", "cua"], "dai_chuyen": 0.45, "zoom": [1.0, 1.08], "hat": False, "vignette": 0.0, "hat_phim": 0.0},
}


def tu_storyboard(sb_path, ten_mau, ra):
    with open(sb_path, encoding="utf-8") as f:
        sb = json.load(f)
    M = MAU[ten_mau]
    cd_ten = sb.get("chu_de") or M.get("chu_de", CHU_DE_MAC_DINH)
    CD = doc_chu_de_spec(cd_ten, os.path.dirname(os.path.abspath(sb_path))) or CHU_DE[CHU_DE_MAC_DINH]
    nen_mau = M.get("nen")
    tl = sb.get("ti_le", "9:16")
    W, H = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}[tl]
    doc = H > W
    canh = sb["canh"]
    goc_sb = os.path.dirname(os.path.abspath(sb_path))
    goc_ra = os.path.dirname(os.path.abspath(ra))
    rel = lambda p: os.path.relpath(os.path.join(goc_sb, p), goc_ra).replace("\\", "/")
    out = []
    n = len(canh)
    tong = sb.get("tong") or (canh[-1]["kt"] if canh else 0)
    d_list = [0.0] + [M["dai_chuyen"]] * (n - 1)
    for i, c in enumerate(canh):
        bd_i = c.get("bd", 0)
        kt_i = c.get("kt", bd_i + c.get("dai", 3))
        T_i = max(0.0, bd_i - d_list[i] / 2)
        T_next = (canh[i + 1]["bd"] - d_list[i + 1] / 2) if i + 1 < n else tong
        dai = (T_next + (d_list[i + 1] if i + 1 < n else 0)) - T_i
        if nen_mau and not sb.get("chu_de"):  # mẫu có nền riêng; người dùng chọn chủ đề thì dùng nền chủ đề
            nen = {"toa_sang": nen_mau[i % len(nen_mau)], "tam": [0.5, 0.32]}
        else:
            nen = dict(CD["nen"][i % len(CD["nen"])])
        z0, z1 = M["zoom"]
        if i % 2:
            z0, z1 = z1, z0
        lop = []
        if c.get("file_hinh"):
            if c.get("file_lop_truoc"):  # 2.5D: nền xa + người/vật gần
                lop.append({"loai": "anh", "file": rel(c["file_hinh"]), "vua": "phu", "z": 2.6, "ten": "nen_xa"})
                lop.append({"loai": "anh", "file": rel(c["file_lop_truoc"]), "vua": "phu", "z": 1.0, "ten": "lop_gan",
                            "du_phong": 0.12})
            else:
                lop.append({"loai": "anh", "file": rel(c["file_hinh"]), "vua": "phu", "z": 1.0, "ten": "anh",
                            "lien_tuc": [{"kieu": "phong-dan", "tu": 1.0, "den": 1.04}]})
            vi_chu = "tren" if (M.get("so_thu_tu") or c.get("khoi") or c.get("so_lieu") is not None or c.get("ten")) else M["chu"]["vi_tri"]
            if vi_chu == "tren":
                lop.append({"loai": "hinh", "dang": "mo-dan", "huong": "tren", "rong": W, "cao": int(H * 0.48), "mau": "#000000c0",
                            "vi_tri": [W / 2, H * 0.24], "z": 0, "ten": "lot_toi"})
            elif vi_chu == "duoi":
                lop.append({"loai": "hinh", "dang": "mo-dan", "huong": "duoi", "rong": W, "cao": int(H * 0.5), "mau": "#000000c8",
                            "vi_tri": [W / 2, H * 0.75], "z": 0, "ten": "lot_toi"})
            else:
                lop.append({"loai": "hinh", "dang": "mo-dan", "huong": "giua", "rong": W, "cao": int(H * 0.45), "mau": "#000000a0",
                            "vi_tri": [W / 2, H * 0.5], "z": 0, "ten": "lot_toi"})
        if M.get("hat"):
            lop.append({"loai": "hat", "so": 28, "co": [3, 10], "mau": "#ffffff", "do_mo": [0.15, 0.5], "toc_do": [6, -22], "z": 1.4, "ten": "bui"})
        chu_txt = c.get("chu") or ""
        ch = dict(M["chu"])
        if M.get("so_thu_tu"):
            so = n - i if sb.get("dem_nguoc", True) else i + 1
            lop.append({"loai": "chu", "noi_dung": "#%d" % so, "hieu_ung": "dap", "co": 260 if doc else 200, "font": "so", "z": 0,
                        "vi_tri": [W * 0.5, H * (0.17 if doc else 0.2)], "mau": CD["mau"].get("nhan", "#ffd60a"), "vien": {"mau": "#000000", "day": 10},
                        "bd": 0.15, "ten": "so"})
        if isinstance(ch.get("hieu_ung"), list):
            ch["hieu_ung"] = ch["hieu_ung"][i % len(ch["hieu_ung"])]
        ch.update(M.get("phong_chu", {}))
        khoi = c.get("khoi") or []
        khoi = [khoi] if isinstance(khoi, dict) else list(khoi)
        nhan = M.get("mau_nhan")
        sl = c.get("so_lieu")
        if isinstance(sl, list) and sl:
            khoi.append({"khoi": "bieu-do-cot", "du_lieu": sl, "don_vi": c.get("don_vi", ""), "vi_tri": [W / 2, H * 0.6]})
        elif sl is not None:
            khoi.append({"khoi": "the-so-lieu", "so": str(sl), "nhan": c.get("nhan_so", ""), "vi_tri": [W / 2, H * 0.55]})
        if c.get("ten"):
            khoi.append({"khoi": "thanh-ten", "ten_nguoi": c["ten"], "chuc_danh": c.get("chuc_danh", "")})
        if c.get("nhan_xet"):  # một dòng nhận xét ở dưới (kiểu trang báo cáo)
            lop.append({"loai": "chu", "noi_dung": c["nhan_xet"], "hieu_ung": "hien-mat-na", "co": 54 if doc else 46, "font": "noi-dung",
                        "mau": CD["mau"].get("chu_phu"), "vi_tri": [W / 2, H * (0.86 if doc else 0.88)], "rong_toi_da": W * 0.82,
                        "bd": 1.1, "z": 0, "ten": "nhan_xet", "bong": False})
        if M.get("cta") and i == n - 1 and sb.get("cta", True):
            khoi.append({"khoi": "nut-dang-ky", "chu": sb.get("cta") if isinstance(sb.get("cta"), str) else "ĐĂNG KÝ",
                         "vi_tri": [W / 2, H * (0.68 if doc else 0.72)], "luc_bam": max(1.0, dai * 0.55)})
        for K in khoi:
            K = dict(K)
            if nhan:
                K.setdefault("mau_chinh", nhan)
            K.setdefault("loai", "khoi")
            K["loai"] = "khoi"
            lop.append(K)
        if chu_txt and khoi and M["chu"]["vi_tri"] != "tren":
            ch["vi_tri"] = "tren"
        if chu_txt:
            vi = ch.pop("vi_tri")
            vt = {"tren": [W / 2, H * (0.2 if doc else 0.2)], "giua": [W / 2, H * 0.5], "duoi": [W / 2, H * (0.7 if doc else 0.78)]}[vi]
            if M.get("so_thu_tu"):
                vt = [W / 2, H * (0.3 if doc else 0.4)]
            if not doc:
                ch["co"] = int(ch["co"] * 0.85)
            ch.update({"loai": "chu", "noi_dung": chu_txt, "z": 0, "vi_tri": vt, "bd": 0.25 if i else 0.15, "ten": "chu",
                       "rong_toi_da": W * (0.84 if doc else 0.7), "tu_khoa": c.get("tu_khoa", []),
                       "ra": {"kieu": "mo", "dai": 0.25}})
            lop.append(ch)
        cc = {"kieu": M["chuyen"][i % len(M["chuyen"])], "dai": d_list[i]} if i else None
        if cc and M.get("mau_chuyen"):
            cc["mau"] = M["mau_chuyen"][i % len(M["mau_chuyen"])]
        C = {"dai": round(dai, 3), "nen": nen, "camera": {"tu": {"zoom": z0}, "den": {"zoom": z1, "y": -20 if i % 2 == 0 else 20},
                                                           "easing": "inOutSine", "lac_tay": 3 if ten_mau == "trailer-game" else 0},
             "lop": lop, "ghi_chu": c.get("hinh", "")}
        if M.get("dap_nhip") and sb.get("nhip"):
            C["camera"]["dap_nhip"] = True
            C["camera"]["moi_nhip"] = 2
        if M.get("hieu_ung"):
            C["hieu_ung"] = [dict(e) for e in M["hieu_ung"]]
        if cc:
            C["chuyen_canh"] = cc
        out.append(C)
    lui = 0.0
    if sb.get("dem_nguoc_mo_dau") and out:  # cảnh đếm ngược riêng ở đầu; lời và nhịp lùi lại đúng bằng thời lượng của nó
        so = int(sb["dem_nguoc_mo_dau"])
        lui = round(0.3 + so * 0.7 + 0.2, 3)
        d0 = M["dai_chuyen"]
        mo_dau = {"dai": round(lui + d0, 3), "nen": ({"toa_sang": nen_mau[0], "tam": [0.5, 0.45]} if nen_mau else dict(CD["nen"][0])),
                  "camera": {"tu": {"zoom": 1.0}, "den": {"zoom": 1.06}},
                  "lop": [{"loai": "khoi", "khoi": "dem-nguoc", "tu": so, "moi": 0.7, "bd": 0.3, "chu_cuoi": "",
                           "mau_chinh": CD["mau"].get("nhan", "#ffd60a")}], "ghi_chu": "đếm ngược mở đầu"}
        out[0]["chuyen_canh"] = {"kieu": M["chuyen"][0], "dai": d0}
        if M.get("mau_chuyen"):
            out[0]["chuyen_canh"]["mau"] = M["mau_chuyen"][0]
        out.insert(0, mo_dau)
    spec = {"khung": {"rong": W, "cao": H, "fps": 30, "nen": "#0b0d14"}, "chu_de": cd_ten,
            "vignette": M["vignette"], "hat_phim": M["hat_phim"], "nhoe_chuyen_dong": 0.5, "nhip": [round(x + lui, 3) for x in sb.get("nhip", [])],
            "am_thanh": {"sfx_tu_dong": True}, "canh": out, "_mau": ten_mau}
    if sb.get("nhip") and M.get("dap_nhip"):
        spec["khop_nhip"] = True  # chữ và khối xuất hiện đúng nhịp nhạc
    if sb.get("giong"):
        spec["am_thanh"]["giong"] = rel(sb["giong"])
        if lui:
            spec["am_thanh"]["giong_tu"] = lui
    if sb.get("nhac"):
        spec["am_thanh"]["nhac"] = rel(sb["nhac"])
        spec["am_thanh"]["am_luong_nhac"] = 0.25 if sb.get("giong") else 0.8
    with open(ra, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    print("Đã tạo %s: %d cảnh, mẫu '%s', %dx%d" % (ra, len(out), ten_mau, W, H))


__all__ = [_n for _n in list(globals()) if not _n.startswith("__")]  # cho phần sau nạp cả tên có dấu _
