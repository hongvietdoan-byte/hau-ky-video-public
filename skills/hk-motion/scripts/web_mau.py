#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web_mau.py: bộ mẫu web động (chữ động, thẻ 3D, hạt, biểu đồ, Lottie, shader) dựng bằng máy seek2mp4 hoặc Playwright.

Mỗi mẫu là một trang HTML có window.seek(t): mọi hình ảnh chỉ phụ thuộc thời gian, nên khung nào cũng dựng lại y hệt.
Dùng chung đường cong mượt, chủ đề màu (assets/thiet_ke/chu_de.json) và phông có sẵn trong máy (assets/fonts, giấy phép OFL)
với máy Python motion.py, nên video web và video canh.json cùng một phong cách.

  python web_mau.py ds                                   # liệt kê mẫu, dữ liệu mỗi mẫu nhận
  python web_mau.py tao chu_dong --du-lieu dl.json --ra thu_muc/trang.html [--chu-de neon-dem | chu_de_rieng.json]
  python web_mau.py xem thu_muc/trang.html [--giay 6] [--rong 1080 --cao 1920]   # ảnh xem nhanh 6 khung (dựng nháp)
  python may_dung.py dung thu_muc/trang.html --ra video.mp4 --giay 6 --rong 1080 --cao 1920 --chat-luong chuan

Dữ liệu (--du-lieu) là file JSON; thiếu trường nào thì lấy giá trị mẫu. Ảnh, file Lottie trong dữ liệu được chép theo trang.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

THU_MUC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, THU_MUC)
import motion as M  # noqa: E402

MAU_DIR = os.path.normpath(os.path.join(THU_MUC, "..", "assets", "web_mau"))
WEB_DIR = os.path.normpath(os.path.join(THU_MUC, "..", "assets", "web"))
CHU_DE = C.FILE_CHU_DE

MAU = {
    "chu_dong": {"mo_ta": "Chữ động: từng dòng hiện theo nhịp (mặt nạ trượt, lò xo, tung chữ), dòng nhấn tô màu chuyển, gạch nhấn",
                 "du_lieu": {"giay": 6, "dong": ["MÙA GIẢI", "MỚI", "BẮT ĐẦU"], "nhan_dong": 1, "kieu": "mat-na",
                             "phu": "Thứ Bảy 20.12 • 19:00", "can": "giua", "nhip": 0.32},
                 "giai_thich": {"kieu": "mat-na | lo-xo | tung-chu", "nhan_dong": "số thứ tự dòng tô màu (từ 0)", "can": "giua | trai",
                                "nhip": "giây giữa hai dòng"}},
    "the_3d": {"mo_ta": "Thẻ 3D: các thẻ bay vào xếp quạt trong không gian, lần lượt nổi lên giới thiệu từng thẻ",
               "du_lieu": {"giay": 8, "tieu_de": "ĐỘI HÌNH", "the": [
                   {"tieu_de": "Minh Anh", "mo_ta": "Đội trưởng", "so": "01"},
                   {"tieu_de": "Gia Huy", "mo_ta": "Tấn công", "so": "07"},
                   {"tieu_de": "Bảo Ngọc", "mo_ta": "Hỗ trợ", "so": "10"},
                   {"tieu_de": "Quốc Khánh", "mo_ta": "Phòng thủ", "so": "23"}]},
               "giai_thich": {"the": "tối đa 6 thẻ: tieu_de, mo_ta, so, anh (đường dẫn ảnh, tuỳ chọn)"}},
    "hat": {"mo_ta": "Hạt: nổ tung, bụi sáng trôi hoặc tia lửa (canvas), tiêu đề đập vào đúng lúc nổ",
            "du_lieu": {"giay": 5, "tieu_de": "CHIẾN THẮNG", "phu_de": "Chung kết mùa 1", "kieu": "no", "so_hat": 420, "luc_no": 0.6},
            "giai_thich": {"kieu": "no | troi | tia-lua", "luc_no": "giây xảy ra vụ nổ"}},
    "bieu_do": {"mo_ta": "Biểu đồ: cột mọc lần lượt hoặc đường vẽ dần, số đếm lên, cột lớn nhất được nhấn",
                "du_lieu": {"giay": 6, "tieu_de": "Lượt xem theo tuần", "kieu": "cot", "nhan": ["T1", "T2", "T3", "T4", "T5", "T6"],
                            "gia_tri": [120, 180, 150, 260, 310, 290], "don_vi": "K", "nguon": "Nguồn: số liệu nội bộ"},
                "giai_thich": {"kieu": "cot | duong", "nguon": "ghi nguồn số liệu ở góc dưới"}},
    "lottie": {"mo_ta": "Lottie: phát hoạt hoạ Lottie (.json) theo từng khung, chính xác tới khung (lottie-web, MIT)",
               "du_lieu": {"giay": None, "file": "", "nen": "chu-de", "lap": False, "co": 70, "tieu_de": ""},
               "giai_thich": {"file": "file .json Lottie (bắt buộc)", "nen": "chu-de | trong (nền đen để ghép)", "co": "% cạnh ngắn",
                              "giay": "để trống thì lấy đúng độ dài hoạt hoạ"}},
    "shader": {"mo_ta": "Shader: nền động vẽ bằng GPU (plasma, sóng màu, tia sáng, lưới neon, sao bay) và tiêu đề",
               "du_lieu": {"giay": 6, "kieu": "song-mau", "tieu_de": "SẮP RA MẮT", "phu_de": "Đón chờ"},
               "giai_thich": {"kieu": "plasma | song-mau | tia-sang | luoi-neon | sao-bay"}},
}
VAI = ["tieu_de", "noi_dung", "so", "nhan"]


def _json_trong_html(o):
    return json.dumps(o, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")


def doc_chu_de(ten, goc="."):
    """Tên chủ đề có sẵn, hoặc file .json chủ đề riêng (từ hk-thiet-ke bang-mau), như canh.json."""
    try:
        cd = C.chu_de(ten, goc)
    except (ValueError, OSError) as e:
        raise SystemExit("Chủ đề: %s" % e)
    if not cd:
        raise SystemExit("Không đọc được chủ đề '%s'." % ten)
    return cd


def lam_font(cd, tn_dir):
    """Phông theo vai trò của chủ đề -> chép file vào trang, viết @font-face (họ hk-tieu-de, hk-noi-dung...)."""
    css, ds = [], []
    fd = os.path.join(tn_dir, "fonts")
    os.makedirs(fd, exist_ok=True)
    for vai in VAI:
        ten = cd["font"][vai]
        p = M.tim_font(ten)
        dam = 400
        if "@" in os.path.basename(p):
            p, dam = p.rsplit("@", 1)
            dam = int(dam)
        else:
            base = os.path.splitext(os.path.basename(p))[0].split("-")[-1].lower()
            dam = M.DO_DAM.get(base, 400)
        ten_file = os.path.basename(p)
        if not os.path.isfile(os.path.join(fd, ten_file)):
            shutil.copyfile(p, os.path.join(fd, ten_file))
        ho = "hk-" + vai.replace("_", "-")
        bien = "[" in ten_file
        css.append("@font-face{font-family:'%s';src:url('fonts/%s') format('truetype');font-weight:%s;font-display:block;}"
                   % (ho, ten_file.replace("'", "\\'"), "100 900" if bien else dam))
        css.append(":root{--f-%s:'%s',sans-serif;--w-%s:%d;}" % (vai.replace("_", "-"), ho, vai.replace("_", "-"), dam))
        ds.append({"ho": ho, "trong_luong": dam})
    lic = os.path.join(C.THU_MUC_FONT, "giay-phep")
    if os.path.isdir(lic) and not os.path.isdir(os.path.join(fd, "giay-phep")):
        shutil.copytree(lic, os.path.join(fd, "giay-phep"))
    with open(os.path.join(tn_dir, "hk_font.css"), "w", encoding="utf-8") as f:
        f.write("\n".join(css) + "\n")
    return ds


def chep_anh(gt, goc, tn_dir, dem):
    """Đường dẫn ảnh trong dữ liệu -> chép vào trang, trả về đường dẫn tương đối."""
    if not gt:
        return gt
    p = gt if os.path.isabs(gt) else os.path.join(goc, gt)
    p = __import__("may_dung").tim_duong(p)
    if not os.path.isfile(p):
        raise SystemExit("Không thấy ảnh: %s" % gt)
    d = os.path.join(tn_dir, "anh")
    os.makedirs(d, exist_ok=True)
    ten = "%02d_%s" % (dem, os.path.basename(p))
    shutil.copyfile(p, os.path.join(d, ten))
    return "hk_tai_nguyen/anh/" + ten


def lenh_tao(a):
    if a.mau not in MAU:
        raise SystemExit("Không có mẫu '%s'. Có: %s" % (a.mau, ", ".join(MAU)))
    dl = json.loads(json.dumps(MAU[a.mau]["du_lieu"]))
    goc = os.getcwd()
    if a.du_lieu:
        p = __import__("may_dung").tim_duong(a.du_lieu)
        with open(p, encoding="utf-8") as f:
            dl.update(json.load(f))
        goc = os.path.dirname(os.path.abspath(p))
    ra = os.path.abspath(a.ra)
    thu_muc = os.path.dirname(ra)
    tn = os.path.join(thu_muc, "hk_tai_nguyen")
    os.makedirs(tn, exist_ok=True)
    ten_cd = a.chu_de
    if str(ten_cd).lower().endswith(".json") and not os.path.isabs(ten_cd) and not os.path.isfile(ten_cd):
        ten_cd = os.path.join(goc, ten_cd)  # file chủ đề nằm cạnh file dữ liệu
    cd = doc_chu_de(ten_cd, os.getcwd())
    if not a.khong_brand:
        p_brand, brand = C.brand_cho(ra, a.du_lieu)
        cd, _ = C.chu_de_theo_brand(cd, brand, p_brand)
    fonts = lam_font(cd, tn)
    for f in ("hk_web.js", "hk_web.css"):
        shutil.copyfile(os.path.join(MAU_DIR, f), os.path.join(tn, f))
    them = ""
    if a.mau == "the_3d":
        dl["the"] = dl.get("the", [])[:6]
        for i, th in enumerate(dl["the"]):
            if th.get("anh"):
                th["anh"] = chep_anh(th["anh"], goc, tn, i)
    if a.mau == "lottie":
        if not dl.get("file"):
            raise SystemExit("Mẫu lottie cần trường 'file' (file .json Lottie).")
        p = dl["file"] if os.path.isabs(dl["file"]) else os.path.join(goc, dl["file"])
        with open(__import__("may_dung").tim_duong(p), encoding="utf-8") as f:
            lot = json.load(f)
        if not dl.get("giay"):
            dl["giay"] = round((float(lot.get("op", 0)) - float(lot.get("ip", 0))) / float(lot.get("fr", 30)), 3)
        shutil.copyfile(os.path.join(WEB_DIR, "lottie.min.js"), os.path.join(tn, "lottie.min.js"))
        lic = os.path.join(WEB_DIR, "LICENSE-lottie-web.md")
        if os.path.isfile(lic):
            shutil.copyfile(lic, os.path.join(tn, "LICENSE-lottie-web.md"))
        them = "window.HK_LOTTIE=%s;" % _json_trong_html(lot)
    if a.mau == "shader":
        import motion_web as MW
        if dl.get("kieu") not in MW.SHADER:
            raise SystemExit("Shader '%s' không có. Có: %s" % (dl.get("kieu"), ", ".join(MW.SHADER)))
        them = "window.HK_SHADER=%s;" % _json_trong_html(MW.SHADER[dl["kieu"]])
    with open(os.path.join(MAU_DIR, a.mau + ".html"), encoding="utf-8") as f:
        html = f.read()
    html = html.replace("/*__DU_LIEU__*/{}", _json_trong_html(dl)).replace("/*__CHU_DE__*/{}", _json_trong_html(cd))
    html = html.replace("/*__FONT__*/[];", _json_trong_html(fonts) + ";" + them)
    with open(ra, "w", encoding="utf-8") as f:
        f.write(html)
    print("Đã tạo trang %s (mẫu %s, chủ đề %s), dài %s giây." % (ra, a.mau, a.chu_de, dl.get("giay")))
    print("Xem nhanh:  python web_mau.py xem \"%s\" --giay %s" % (ra, dl.get("giay")))
    print("Dựng video: python may_dung.py dung \"%s\" --ra video.mp4 --giay %s --rong 1080 --cao 1920" % (ra, dl.get("giay")))
    return 0


def lenh_xem(a):
    """Dựng nháp rồi ghép 6 khung thành một ảnh để duyệt bố cục, nhịp."""
    tam = tempfile.mkdtemp(prefix="hkv_xem_")
    v = os.path.join(tam, "nhap.mp4")
    rc = subprocess.call([sys.executable, os.path.join(THU_MUC, "may_dung.py"), "dung", a.trang, "--ra", v, "--giay", str(a.giay),
                          "--rong", str(a.rong), "--cao", str(a.cao), "--fps", "30", "--chat-luong", "nhap"])
    if rc != 0 or not os.path.isfile(v):
        shutil.rmtree(tam, ignore_errors=True)
        return rc or 1
    n = max(1, int(a.giay * 30))
    ks = [int(n * f) for f in (0.08, 0.2, 0.35, 0.5, 0.7, 0.9)]
    sel = "+".join("eq(n\\,%d)" % k for k in ks)
    ra = a.ra or os.path.splitext(a.trang)[0] + "_xem.jpg"
    rong_o = 300 if a.cao > a.rong else 480
    rc = subprocess.call([__import__("may_dung").tim_ffmpeg() or "ffmpeg", "-v", "error", "-y", "-i", v, "-vf",
                          "select='%s',scale=%d:-2,tile=3x2:padding=6:color=0x202020" % (sel, rong_o), "-frames:v", "1", "-vsync", "0", ra])
    shutil.rmtree(tam, ignore_errors=True)
    if rc == 0:
        C.ban_nho(ra)
        print("Ảnh xem nhanh (6 khung ở %s):" % ", ".join("%.1fs" % (k / 30.0) for k in ks), ra)
    return rc


def lenh_ds(a):
    for k, v in MAU.items():
        print("%-9s %s" % (k, v["mo_ta"]))
        print("          dữ liệu mẫu:", json.dumps(v["du_lieu"], ensure_ascii=False))
        for t, g in v.get("giai_thich", {}).items():
            print("          %s: %s" % (t, g))
    with open(CHU_DE, encoding="utf-8") as f:
        print("Chủ đề (--chu-de):", ", ".join(json.load(f)["chu_de"]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bộ mẫu web động")
    sub = ap.add_subparsers(dest="lenh", required=True)
    sub.add_parser("ds")
    t = sub.add_parser("tao")
    t.add_argument("mau")
    t.add_argument("--du-lieu")
    t.add_argument("--ra", required=True)
    t.add_argument("--chu-de", default="toi-hien-dai", help="tên chủ đề có sẵn hoặc file .json (hk-thiet-ke bang-mau)")
    t.add_argument("--khong-brand", action="store_true", help="bỏ qua brand.json của dự án")
    x = sub.add_parser("xem")
    x.add_argument("trang")
    x.add_argument("--giay", type=float, default=6)
    x.add_argument("--rong", type=int, default=1080)
    x.add_argument("--cao", type=int, default=1920)
    x.add_argument("--ra")
    a = ap.parse_args(argv)
    return {"ds": lenh_ds, "tao": lenh_tao, "xem": lenh_xem}[a.lenh](a)


if __name__ == "__main__":
    sys.exit(main())
