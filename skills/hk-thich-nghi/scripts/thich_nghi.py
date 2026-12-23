#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""thich_nghi.py: bộ skill học sở thích và nhu cầu của người đang dùng, rồi tự áp cho dự án sau (mảng 9).

  python thich_nghi.py xem                                   # những gì đã học, bằng lời thường
  python thich_nghi.py ghi phu_de.co 72 --ly-do "người dùng muốn phụ đề to hơn"   # người dùng nói rõ, hoặc đã đồng ý
  python thich_nghi.py ghi ghi-chu "Không dùng chuyển cảnh xoay"                  # điều không có khoá sẵn
  python thich_nghi.py quen phu_de.co | --het                # quên một điều / quên hết
  python thich_nghi.py tong-ket du_an/                       # cuối dự án: đọc GOP_Y.md, tìm góp ý lặp lại
  python thich_nghi.py goi-y                                 # điều lặp lại từ 2 dự án mà người dùng chưa xác nhận
  python thich_nghi.py ap du_an/ [--thu]                     # đầu dự án: đưa sở thích đã học vào brand.json
  python thich_nghi.py khoa                                  # danh sách khoá sở thích và skill nào dùng

Chỉ ghi khi người dùng nói rõ hoặc đồng ý: góp ý trong một dự án có thể chỉ đúng cho dự án đó.
Dữ liệu nằm trên máy người dùng, ở ~/.hau-ky-video/hoc/ (đổi bằng biến HKV_KHO_HOC), ngoài thư mục bộ skill
nên cập nhật bản mới không làm mất. Không gửi đi đâu. Chỉ dùng thư viện chuẩn của Python.
"""
import argparse, datetime, hashlib, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

# Khoá sở thích = đường dẫn trong brand.json của dự án. "doc_boi": skill đọc khoá đó. Các skill tự tìm brand.json
# cạnh file đang làm (hk_chung.brand_cho); kiem-thu/chay_thu.py (vong_hoc_ap_dung) thử cả vòng học -> brand -> script.
# Mục "thoi_quen" không script nào đọc trực tiếp: Claude đọc khi bắt đầu dự án và làm theo.
KHOA = {
    "phu_de.co": ("cỡ chữ phụ đề (px, khung 1080x1920)", "hk-phu-de, hk-xuat-nen-tang"),
    "phu_de.mau": ("màu chữ phụ đề", "hk-phu-de"),
    "phu_de.mau_nhan": ("màu nhấn phụ đề", "hk-phu-de"),
    "phu_de.font": ("font phụ đề", "hk-phu-de"),
    "phu_de.le_duoi": ("khoảng cách phụ đề tới mép dưới (px)", "hk-phu-de"),
    "phu_de.kieu_chu": ("kiểu chữ phụ đề (karaoke, nay, hop-nen...)", "hk-phu-de"),
    "hieu_ung_chu.co": ("cỡ chữ tiêu đề động", "hk-motion"),
    "hieu_ung_chu.font": ("font tiêu đề động", "hk-motion"),
    "hieu_ung_chu.mau_nhan": ("màu nhấn tiêu đề động", "hk-motion"),
    "font.tieu_de": ("font tiêu đề chung", "hk-motion"),
    "font.noi_dung": ("font nội dung chung", "hk-motion"),
    "mau.chinh": ("màu chính", "hk-motion (canh.json, mẫu web)"),
    "mau.nhan": ("màu nhấn", "hk-motion (canh.json, mẫu web)"),
    "logo.nho_nhat_px": ("cỡ logo nhỏ nhất (px)", "hk-xuat-nen-tang --hoan-thien"),
    "logo.vi_tri": ("vị trí logo", "hk-xuat-nen-tang --hoan-thien"),
    "am_thanh.lufs": ("độ lớn tổng (LUFS)", "hk-am-thanh, hk-xuat-file-qc, hk-xuat-nen-tang"),
    "mau_anh.manh_lut": ("độ mạnh tông màu LUT (0 đến 1)", "hk-xuat-nen-tang --hoan-thien"),
    "xuat.preset": ("các bản xuất quen dùng", "hk-xuat-nen-tang"),
    "thoi_quen.nhip": ("nhịp cắt (vd nhanh hơn, cảnh dài trung bình 1,5 giây)", "Claude"),
    "thoi_quen.nhac_so_voi_loi": ("nhạc so với lời (vd nhỏ hơn mặc định 3 dB)", "Claude, hk-am-thanh"),
    "thoi_quen.mau_anh": ("tông màu (vd sáng hơn, rực hơn)", "Claude, hk-mau-anh-sang"),
    "thoi_quen.chuyen_canh": ("chuyển cảnh (vd ít, chủ yếu cắt thẳng)", "Claude, hk-cat-ghep, hk-motion"),
    "thoi_quen.intro_giay": ("độ dài phần mở đầu (giây)", "Claude"),
    "thoi_quen.chu_de_motion": ("chủ đề motion quen dùng", "hk-motion"),
    "thoi_quen.khung": ("khung hình quen làm (16:9, 9:16...)", "Claude"),
}

# Góp ý (lời thường) -> khoá + hướng. Chỉ để GỢI Ý cho Claude hỏi người dùng, không tự ghi.
QUY_TAC = [
    (r"logo.*(nhỏ|bé|khó thấy)|(nhỏ|bé).*logo", "logo.nho_nhat_px", "tăng"),
    (r"logo.*(to|lớn|che)|(to|lớn).*logo", "logo.nho_nhat_px", "giảm"),
    (r"logo.*(góc|chỗ|vị trí|dời|chuyển)", "logo.vi_tri", "đổi"),
    (r"(phụ đề|sub|caption).*(nhỏ|bé|khó đọc)|(chữ).*(nhỏ|bé|khó đọc)", "phu_de.co", "tăng"),
    (r"(phụ đề|sub|caption).*(to|lớn|che)", "phu_de.co", "giảm"),
    (r"(phụ đề|sub|caption).*(màu)", "phu_de.mau", "đổi"),
    (r"(phụ đề|sub|caption).*(sát|thấp|cao|che mặt|vị trí)", "phu_de.le_duoi", "đổi"),
    (r"(tiêu đề|title|tít).*(nhỏ|bé)", "hieu_ung_chu.co", "tăng"),
    (r"(tiêu đề|title|tít).*(to|lớn)", "hieu_ung_chu.co", "giảm"),
    (r"font|phông", "font.tieu_de", "đổi"),
    (r"nhạc.*(lấn|to|át|đè)|(lời|giọng|voice).*(chìm|nhỏ|khó nghe)", "thoi_quen.nhac_so_voi_loi", "nhạc nhỏ hơn"),
    (r"nhạc.*(nhỏ|yếu|chìm)", "thoi_quen.nhac_so_voi_loi", "nhạc to hơn"),
    (r"(tiếng|âm lượng|volume).*(nhỏ|bé)", "am_thanh.lufs", "tăng"),
    (r"(tiếng|âm lượng|volume).*(to|lớn|chói)", "am_thanh.lufs", "giảm"),
    (r"(màu|hình).*(tối|u ám)", "thoi_quen.mau_anh", "sáng hơn"),
    (r"(màu|hình).*(cháy|chói|gắt)", "thoi_quen.mau_anh", "dịu hơn"),
    (r"(màu).*(nhạt|bệt|xỉn)", "thoi_quen.mau_anh", "rực hơn"),
    (r"(nhịp|cắt).*(chậm|lê thê|dài)|(chậm|lê thê)", "thoi_quen.nhip", "nhanh hơn"),
    (r"(nhịp|cắt).*(nhanh|dồn|loạn|rối)", "thoi_quen.nhip", "chậm hơn"),
    (r"chuyển cảnh.*(nhiều|rối|lố|màu mè)", "thoi_quen.chuyen_canh", "ít hơn"),
    (r"(intro|mở đầu|đầu video).*(dài|lâu)", "thoi_quen.intro_giay", "ngắn hơn"),
    (r"(intro|mở đầu|đầu video).*(ngắn|vội)", "thoi_quen.intro_giay", "dài hơn"),
]
LAP_DE_GOI_Y = 2  # góp ý giống nhau ở từ chừng này dự án thì gợi ý ghi thành sở thích


def kho():
    d = C.kho_hoc()
    os.makedirs(d, exist_ok=True)
    return d


def doc_json(p, mac_dinh):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return mac_dinh


ghi_json = C.ghi_json


def doc_so_thich():
    return doc_json(os.path.join(kho(), "so_thich.json"), {"phien_ban": 1, "so_thich": {}, "ghi_chu": []})


def hom_nay():
    return datetime.date.today().isoformat()


def ma_du_an(du_an):
    p = os.path.abspath(du_an)
    return "%s-%s" % (os.path.basename(p.rstrip("/\\")) or "du-an", hashlib.sha1(p.encode("utf-8")).hexdigest()[:6])


def so_hay_chu(v):
    try:
        return int(v) if re.fullmatch(r"-?\d+", v) else float(v) if re.fullmatch(r"-?\d+\.\d+", v) else \
            json.loads(v) if v[:1] in "[{" else v
    except ValueError:
        return v


def doc_gop_y(du_an):
    """Các dòng của GOP_Y.md (skill hk-quy-trinh-du-an): #, bản, mốc, góp ý, cách xử lý, sửa ở bản, trạng thái."""
    p = os.path.join(du_an, "GOP_Y.md")
    hang = []
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            m = re.match(r"\|\s*(\d+)\s*\|(.*)\|\s*$", l)
            if m:
                o = [x.strip() for x in m.group(2).split("|")]
                o += [""] * (6 - len(o))
                hang.append({"so": int(m.group(1)), "ban": o[0], "moc": o[1], "noi_dung": o[2], "cach": o[3],
                             "sua_o": o[4], "tt": o[5]})
    return hang


def doan(noi_dung):
    t = C.nfc(noi_dung).lower()
    for mau, khoa, huong in QUY_TAC:
        if re.search(mau, t):
            return khoa, huong
    return None, None


# ----------------------------------------------------------------------------- lệnh

def lenh_khoa(a):
    for k, (mo_ta, ai) in KHOA.items():
        print("%-26s %s  [%s]" % (k, mo_ta, ai))


def lenh_xem(a):
    st = doc_so_thich()
    if not st["so_thich"] and not st.get("ghi_chu"):
        print("Chưa học được sở thích nào.")
        return
    print("Sở thích đã học (%s):" % os.path.join(kho(), "so_thich.json"))
    for k, v in sorted(st["so_thich"].items()):
        mo_ta = KHOA.get(k, (k, ""))[0]
        print("- %s: %s  (%s, ghi ngày %s%s)" % (mo_ta, json.dumps(v["gia_tri"], ensure_ascii=False), k, v.get("ngay", "?"),
                                              ("; " + v["ly_do"]) if v.get("ly_do") else ""))
    for g in st.get("ghi_chu", []):
        print("- Ghi chú: %s (ngày %s)" % (g["noi_dung"], g.get("ngay", "?")))


def lenh_ghi(a):
    st = doc_so_thich()
    if a.khoa == "ghi-chu":
        st.setdefault("ghi_chu", []).append({"noi_dung": a.gia_tri, "ngay": hom_nay()})
        ghi_json(os.path.join(kho(), "so_thich.json"), st)
        print("Đã ghi nhớ:", a.gia_tri)
        return
    if a.khoa not in KHOA and not a.tu_do:
        sys.exit("Khoá '%s' chưa có trong danh sách (xem lệnh khoa). Dùng 'ghi-chu' cho điều không có khoá, "
                 "hoặc thêm --tu-do nếu chắc đây là mục của brand.json." % a.khoa)
    st["so_thich"][a.khoa] = {"gia_tri": so_hay_chu(a.gia_tri), "ngay": hom_nay(), "ly_do": a.ly_do or "",
                              "du_an": ma_du_an(a.du_an) if a.du_an else ""}
    ghi_json(os.path.join(kho(), "so_thich.json"), st)
    print("Đã ghi nhớ: %s = %s" % (KHOA.get(a.khoa, (a.khoa,))[0], a.gia_tri))


def lenh_quen(a):
    st = doc_so_thich()
    if a.het:
        st = {"phien_ban": 1, "so_thich": {}, "ghi_chu": []}
        ghi_json(os.path.join(kho(), "so_thich.json"), st)
        ls = os.path.join(kho(), "lich_su.json")
        if os.path.exists(ls):
            os.remove(ls)
        print("Đã quên hết sở thích và lịch sử góp ý.")
        return
    if a.khoa in st["so_thich"]:
        del st["so_thich"][a.khoa]
    else:
        truoc = len(st.get("ghi_chu", []))
        st["ghi_chu"] = [g for g in st.get("ghi_chu", []) if a.khoa.lower() not in g["noi_dung"].lower()]
        if len(st["ghi_chu"]) == truoc:
            sys.exit("Không thấy điều cần quên: " + a.khoa)
    ghi_json(os.path.join(kho(), "so_thich.json"), st)
    print("Đã quên:", a.khoa)


def lap_lai(ls, st):
    """(khoá, hướng) gặp ở bao nhiêu dự án, trừ khoá người dùng đã xác nhận."""
    dem = {}
    for ma, ds in ls.get("du_an", {}).items():
        for k, h in {(x["khoa"], x["huong"]) for x in ds.get("y", []) if x.get("khoa")}:
            dem.setdefault((k, h), []).append(ma)
    return {kh: m for kh, m in dem.items() if kh[0] not in st["so_thich"]}


def lenh_tong_ket(a):
    du_an = a.du_an
    hang = doc_gop_y(du_an)
    if not hang:
        sys.exit("Không có góp ý nào trong %s (GOP_Y.md của skill hk-quy-trinh-du-an)." % os.path.join(du_an, "GOP_Y.md"))
    st = doc_so_thich()
    ls_p = os.path.join(kho(), "lich_su.json")
    ls = doc_json(ls_p, {"du_an": {}})
    ma = ma_du_an(du_an)
    y = []
    for h in hang:
        if h["tt"] == "⛔":
            continue
        khoa, huong = doan(h["noi_dung"])
        y.append({"so": h["so"], "noi_dung": h["noi_dung"], "cach": h["cach"], "khoa": khoa, "huong": huong})
    ls["du_an"][ma] = {"ngay": hom_nay(), "y": y}
    ghi_json(ls_p, ls)
    lap = lap_lai(ls, st)
    out_dir = os.path.join(du_an, "_hoc")
    os.makedirs(out_dir, exist_ok=True)
    goi_y = []
    for x in y:
        if not x["khoa"]:
            continue
        m = lap.get((x["khoa"], x["huong"]), [ma])
        da_co = st["so_thich"].get(x["khoa"])
        x["so_du_an"] = len(m)
        x["da_hoc"] = da_co["gia_tri"] if da_co else None
        if not da_co:
            goi_y.append(x)
    ghi_json(os.path.join(out_dir, "tong_ket.json"), {"du_an": ma, "ngay": hom_nay(), "y": y,
                                                      "goi_y": [g["so"] for g in goi_y]})
    print("Tổng kết góp ý dự án %s: %d ý." % (ma, len(y)))
    for x in y:
        if x["khoa"]:
            tag = "đã học: %s" % json.dumps(x["da_hoc"], ensure_ascii=False) if x["da_hoc"] is not None else \
                "gặp ở %d dự án" % x["so_du_an"]
            print("  #%d \"%s\" -> %s %s (%s)" % (x["so"], x["noi_dung"], KHOA[x["khoa"]][0], x["huong"], tag))
        else:
            print("  #%d \"%s\" -> không thuộc khoá nào (riêng dự án này, hoặc ghi-chu nếu người dùng muốn nhớ)"
                  % (x["so"], x["noi_dung"]))
    lap_nhieu = [g for g in goi_y if g["so_du_an"] >= LAP_DE_GOI_Y]
    if lap_nhieu:
        print("Lặp lại từ %d dự án trở lên, nên hỏi người dùng có muốn ghi nhớ cho các dự án sau:" % LAP_DE_GOI_Y)
        for g in lap_nhieu:
            print("  - %s: %s (dự án: %d)" % (KHOA[g["khoa"]][0], g["huong"], g["so_du_an"]))
    print("Chỉ ghi (lệnh ghi) điều người dùng đồng ý là thói quen lâu dài; góp ý riêng của dự án thì để nguyên.")


def lenh_goi_y(a):
    st = doc_so_thich()
    ls = doc_json(os.path.join(kho(), "lich_su.json"), {"du_an": {}})
    lap = {k: m for k, m in lap_lai(ls, st).items() if len(m) >= LAP_DE_GOI_Y}
    if not lap:
        print("Chưa có góp ý nào lặp lại từ %d dự án." % LAP_DE_GOI_Y)
        return
    for (k, h), m in sorted(lap.items(), key=lambda x: -len(x[1])):
        print("- %s: %s (gặp ở %d dự án) -> hỏi người dùng, đồng ý thì: thich_nghi.py ghi %s <giá trị>" %
              (KHOA[k][0], h, len(m), k))


def dat(d, khoa, v):
    p = khoa.split(".")
    for x in p[:-1]:
        if not isinstance(d.get(x), dict):
            d[x] = {}
        d = d[x]
    if p[-1] in d:
        return False
    d[p[-1]] = v
    return True


def lenh_ap(a):
    st = doc_so_thich()
    if not st["so_thich"] and not st.get("ghi_chu"):
        print("Chưa có sở thích nào để áp.")
        return
    bp = os.path.join(a.du_an, "brand.json")
    brand = doc_json(bp, {})
    ap, giu = [], []
    for k, v in sorted(st["so_thich"].items()):
        (ap if dat(brand, k, v["gia_tri"]) else giu).append(k)
    if st.get("ghi_chu"):
        brand.setdefault("thoi_quen", {})["ghi_chu"] = [g["noi_dung"] for g in st["ghi_chu"]]
    for k in ap:
        print("Áp: %s = %s" % (KHOA.get(k, (k,))[0], json.dumps(st["so_thich"][k]["gia_tri"], ensure_ascii=False)))
    for k in giu:
        print("Giữ theo dự án: %s (brand.json của dự án đã đặt riêng)" % KHOA.get(k, (k,))[0])
    for g in st.get("ghi_chu", []):
        print("Ghi chú: %s" % g["noi_dung"])
    if a.thu:
        print("(chạy thử, chưa ghi brand.json)")
        return
    ghi_json(bp, brand)
    os.makedirs(os.path.join(a.du_an, "_hoc"), exist_ok=True)
    ghi_json(os.path.join(a.du_an, "_hoc", "da_ap.json"), {"ngay": hom_nay(), "ap": ap, "giu": giu})
    print("Đã cập nhật", bp)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lenh", required=True)
    sub.add_parser("xem")
    sub.add_parser("khoa")
    sub.add_parser("goi-y")
    x = sub.add_parser("ghi")
    x.add_argument("khoa")
    x.add_argument("gia_tri")
    x.add_argument("--ly-do")
    x.add_argument("--du-an")
    x.add_argument("--tu-do", action="store_true")
    x = sub.add_parser("quen")
    x.add_argument("khoa", nargs="?")
    x.add_argument("--het", action="store_true")
    x = sub.add_parser("tong-ket")
    x.add_argument("du_an")
    x = sub.add_parser("ap")
    x.add_argument("du_an")
    x.add_argument("--thu", action="store_true")
    a = ap.parse_args()
    if a.lenh == "quen" and not (a.khoa or a.het):
        sys.exit("Cần khoá cần quên hoặc --het")
    {"xem": lenh_xem, "khoa": lenh_khoa, "goi-y": lenh_goi_y, "ghi": lenh_ghi, "quen": lenh_quen,
     "tong-ket": lenh_tong_ket, "ap": lenh_ap}[a.lenh](a)


if __name__ == "__main__":
    main()
