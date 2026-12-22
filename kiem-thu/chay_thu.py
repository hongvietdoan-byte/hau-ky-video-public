#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bộ chạy thử của hau-ky-video: tự tạo dữ liệu thử (không cần file của người dùng, không cần mạng),
chạy từng mảng và báo ĐẠT / LỖI.

  python kiem-thu/chay_thu.py                      # chạy hết các mảng
  python kiem-thu/chay_thu.py --mang 3 4           # chỉ mảng 3 (cắt dựng) và 4 (motion)
  python kiem-thu/chay_thu.py --chup mau.json      # ghi dấu vân tay kết quả (mã băm khung hình, file ra)
  python kiem-thu/chay_thu.py --so mau.json        # so với lần chụp trước: báo chỗ nào kết quả đổi
  python kiem-thu/chay_thu.py --goc /duong/repo    # chạy trên một bản repo khác (vd bản cũ để so)

Mã băm phụ thuộc bản ffmpeg của máy, nên chỉ so --chup/--so trên CÙNG một máy (trước và sau khi sửa code).
Không có --so thì chỉ kiểm tính đúng: chạy không lỗi, đủ số khung, tiếng bằng hình, file ra đọc được.
Cần: Python 3.9+, ffmpeg/ffprobe, numpy, Pillow (như bộ skill). Không cần Whisper, Node, Chromium.
"""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, traceback

GOC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PY = sys.executable
TEN_MANG = {1: "Nền tảng", 2: "Nguồn và tiền kỳ", 3: "Cắt dựng", 4: "Motion và thiết kế", 5: "Âm thanh và phụ đề",
            6: "Màu và VFX", 7: "Soát và xuất", 8: "Quy trình trọn gói", 9: "Học từ dự án"}


class Loi(Exception):
    pass


def tim(ten):
    """Tìm script theo tên trong skills/ (chạy được cả bố cục cũ và mới)."""
    h = sorted(glob.glob(os.path.join(GOC, "skills", "*", "scripts", ten)))
    if not h:
        raise Loi("không thấy script " + ten)
    return h[0]


IN_RA = []  # (độ dài chữ in ra, tên lệnh): Claude đọc hết những gì lệnh in, nên giữ gọn
NGUONG_IN = 2500


def chay(*lenh, cwd=None, ok=(0,)):
    p = subprocess.run([str(x) for x in lenh], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if str(lenh[0]) == PY and len(lenh) > 1:
        IN_RA.append((len(p.stdout or "") + len(p.stderr or ""),
                      " ".join([os.path.basename(str(lenh[1]))] + [str(x) for x in lenh[2:3]])))
    if p.returncode not in ok:
        raise Loi("lệnh lỗi (%d): %s\n%s" % (p.returncode, " ".join(os.path.basename(str(x)) for x in lenh[:3]),
                                              (p.stderr or p.stdout)[-800:]))
    return p.stdout


def ff(*a):
    chay("ffmpeg", "-v", "error", "-y", *a)


def probe(f):
    d = json.loads(chay("ffprobe", "-v", "error", "-show_entries", "stream=codec_type,nb_frames,width,height:format=duration",
                        "-count_frames", "-of", "json", f))
    v = [s for s in d["streams"] if s["codec_type"] == "video"]
    a = [s for s in d["streams"] if s["codec_type"] == "audio"]
    return {"khung": int(v[0].get("nb_read_frames") or v[0].get("nb_frames") or 0) if v else 0,
            "w": v[0].get("width") if v else 0, "h": v[0].get("height") if v else 0,
            "co_tieng": bool(a), "dai": float(d["format"].get("duration", 0))}


def bam_video(f):
    """Mã băm nội dung giải mã (khung + tiếng), không phụ thuộc siêu dữ liệu của file."""
    out = chay("ffmpeg", "-v", "error", "-i", f, "-f", "framemd5", "-")
    dong = [l.split(",")[-1].strip() for l in out.splitlines() if l and not l.startswith("#")]
    return hashlib.md5("\n".join(dong).encode()).hexdigest()[:16]


def bam_tep(f, bo=None):
    t = open(f, encoding="utf-8").read()
    for b in bo or []:
        t = t.replace(b, "<GOC>")
    return hashlib.md5(t.encode()).hexdigest()[:16]


# ----------------------------------------------------------------------------- dữ liệu thử

def tao_du_lieu(d):
    for i, (mau, hz) in enumerate([("testsrc2", 440), ("smptebars", 660), ("rgbtestsrc", 550)], 1):
        ff("-f", "lavfi", "-i", "%s=s=640x360:r=30:d=4" % mau, "-f", "lavfi", "-i", "sine=f=%d:d=4" % hz,
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
           os.path.join(d, "c%d.mp4" % i))
    # clip nói có khoảng lặng ở giữa cho làm gọn
    ff("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=6", "-f", "lavfi",
       "-i", "sine=f=300:d=6,volume='if(between(t,2,3.5),0,1)':eval=frame",
       "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
       os.path.join(d, "noi.mp4"))
    tu = [("Xin", .2, .5), ("chào", .55, .9), ("ờ", 1.0, 1.4), ("các", 1.5, 1.8), ("bạn", 1.85, 2.0),
          ("hôm", 3.6, 3.9), ("nay", 3.95, 4.2), ("mình", 4.25, 4.5), ("ra", 4.55, 4.7), ("mắt", 4.75, 5.0),
          ("trò", 5.05, 5.3), ("chơi", 5.35, 5.8)]
    json.dump([{"w": w, "s": s, "e": e} for w, s, e in tu], open(os.path.join(d, "noi_chu.json"), "w",
                                                                encoding="utf-8"), ensure_ascii=False)
    with open(os.path.join(d, "kich_ban.txt"), "w", encoding="utf-8") as f:
        f.write("Mùa giải mới đã bắt đầu.\n\nBa đội mạnh nhất bước vào vòng chung kết.\n\n"
                "Chữ: CHUNG KẾT\nLời: Ai sẽ là nhà vô địch?\n")
    with open(os.path.join(d, "so_lieu.csv"), "w", encoding="utf-8") as f:
        f.write("Tháng,Lượt xem,Người theo dõi\nT1,1200,300\nT2,1800,420\nT3,2600,610\nT4,3900,880\n")


# ----------------------------------------------------------------------------- từng mảng

def mang1(d, kq):
    out = chay(PY, tim("kiem_tra_moi_truong.py"), "--json", ok=(0, 1))
    j = json.loads(out[out.index("{"):])
    if not isinstance(j, dict):
        raise Loi("kiểm môi trường không trả JSON")
    kq["moi_truong"] = "ok"
    dt = os.path.join(GOC, "kiem-thu", "do_token.py")
    if os.path.exists(dt):
        chay(PY, dt, "--im")
        kq["do_token"] = "trong ngưỡng"
    bd = os.path.join(GOC, "BAN-DO.json")
    if os.path.exists(bd):
        chay(PY, os.path.join(GOC, "kiem-thu", "kiem_ban_do.py"))
        kq["ban_do"] = "khớp"


def mang2(d, kq):
    sb = os.path.join(d, "sb.json")
    chay(PY, tim("storyboard.py"), "tach", os.path.join(d, "kich_ban.txt"), "--ra", sb, "--ti-le", "16:9")
    j = json.load(open(sb, encoding="utf-8"))
    if len(j.get("canh", [])) != 3:
        raise Loi("storyboard ra %d cảnh, cần 3" % len(j.get("canh", [])))
    kq["storyboard"] = bam_tep(sb, [d])
    nguon = os.path.join(d, "nguon")
    os.makedirs(nguon, exist_ok=True)
    for f in ("c1.mp4", "c2.mp4"):
        shutil.copy(os.path.join(d, f), nguon)
    chay(PY, tim("loc_source.py"), nguon, "--ra", os.path.join(d, "bang_source.csv"))
    if open(os.path.join(d, "bang_source.csv"), encoding="utf-8-sig").read().count("c") < 2:
        raise Loi("lọc source không liệt kê clip")
    kq["loc_source"] = "ok"
    ct = os.path.join(d, "cong_thuc.json")
    chay(PY, tim("phan_tich_mau.py"), os.path.join(d, "c1.mp4"), "--ra", ct)
    kq["phan_tich_mau"] = bam_tep(ct, [d])


def mang3(d, kq):
    ds = {"kt": "640x360", "fps": 30, "doan": [
        {"file": "c1.mp4", "vao": 0.5, "ra": 3.0},
        {"file": "c2.mp4", "vao": 0.2, "ra": 3.2, "chuyen": "mo", "dai_chuyen": 0.5},
        {"file": "c3.mp4", "vao": 0.0, "ra": 2.5},
        {"file": "c1.mp4", "vao": 1.0, "ra": 3.5, "chuyen": "den", "dai_chuyen": 0.4}]}
    p = os.path.join(d, "ds.json")
    json.dump(ds, open(p, "w"))
    ra = os.path.join(d, "dung.mp4")
    chay(PY, tim("cat_ghep.py"), "dung", p, "--ra", ra)
    i = probe(ra)
    can = round((2.5 + 3.0 + 2.5 + 2.5 - 0.5 - 0.4) * 30)
    if abs(i["khung"] - can) > 1:
        raise Loi("cắt ghép ra %d khung, cần %d" % (i["khung"], can))
    if abs(i["dai"] - can / 30) > 0.1:
        raise Loi("cắt ghép: thời lượng %.2fs lệch hình %.2fs" % (i["dai"], can / 30))
    kq["cat_ghep"] = bam_video(ra)
    t0 = time.time()
    chay(PY, tim("cat_ghep.py"), "dung", p, "--ra", ra)
    kq["cat_ghep_lan2_giay"] = "<%ds" % (int(time.time() - t0) + 1)
    gon = os.path.join(d, "noi_gon.mp4")
    chay(PY, tim("lam_gon.py"), "cat", os.path.join(d, "noi.mp4"), "--chu", os.path.join(d, "noi_chu.json"),
         "--ra", gon)
    g = probe(gon)
    if not (3.0 < g["dai"] < 5.6):
        raise Loi("làm gọn ra %.2fs, cần ngắn hơn 6s và giữ lời" % g["dai"])
    kq["lam_gon"] = bam_video(gon)
    uv = os.path.join(d, "ung_vien.json")
    chay(PY, tim("tim_doan_hay.py"), "tim", os.path.join(d, "noi.mp4"), "--ra", uv, "--dai", "2-4", "--so", "2")
    kq["tim_doan_hay"] = "ok" if os.path.exists(uv) else "không ra file"


def mang4(d, kq):
    sb = os.path.join(d, "sb.json")
    if not os.path.exists(sb):
        chay(PY, tim("storyboard.py"), "tach", os.path.join(d, "kich_ban.txt"), "--ra", sb, "--ti-le", "16:9")
    spec = os.path.join(d, "canh.json")
    chay(PY, tim("motion.py"), "tu-storyboard", sb, "--mau", "tin-nhanh", "--ra", spec)
    ra = os.path.join(d, "motion.mp4")
    chay(PY, tim("motion.py"), "dung", spec, "--ra", ra, "--chat-luong", "nhap")
    i = probe(ra)
    if i["khung"] < 30:
        raise Loi("motion ra quá ít khung")
    kq["motion"] = bam_video(ra)
    kq["motion_khung"] = i["khung"]
    # chữ động nền trong suốt
    mov = os.path.join(d, "tieu_de.mov")
    chay(PY, tim("tao_chu.py"), "tieu-de", "CHUNG KẾT", "--hieu-ung", "nay", "--dai", "2", "--ra", mov)
    if probe(mov)["khung"] < 50:
        raise Loi("tao_chu ra quá ít khung")
    kq["tao_chu"] = bam_video(mov)
    bc = os.path.join(d, "bao_cao.json")
    chay(PY, tim("bao_cao.py"), "tao", os.path.join(d, "so_lieu.csv"), "--ra", bc, "--chu-de", "toi-hien-dai")
    kq["bao_cao"] = bam_tep(bc, [d])
    out = chay(PY, tim("thiet_ke.py"), "tuong-phan", "#ffffff", "#1d1f2b")
    kq["tuong_phan"] = hashlib.md5(out.encode()).hexdigest()[:12]
    bm = os.path.join(d, "bang_mau.json")
    chay(PY, tim("thiet_ke.py"), "bang-mau", "#ff4d00", "--ra", bm)
    kq["bang_mau"] = bam_tep(bm, [d])


def mang5(d, kq):
    ass = os.path.join(d, "noi.ass")
    chay(PY, tim("phu_de.py"), "dung", os.path.join(d, "noi_chu.json"), "--video", os.path.join(d, "noi.mp4"),
         "--mau", "nay-vang")
    h = sorted(glob.glob(os.path.join(d, "noi*.ass")))
    if not h:
        raise Loi("phụ đề không ra file ASS")
    kq["phu_de_ass"] = bam_tep(h[0], [d])
    s = sorted(glob.glob(os.path.join(d, "noi*.srt")))
    if s:
        t = open(s[0], encoding="utf-8").read()
        if "xin chào" not in t.replace("\n", " ").lower():
            raise Loi("SRT thiếu lời")
        kq["phu_de_srt"] = bam_tep(s[0], [d])
    lc = os.path.join(d, "noi_chu_sua.json")
    shutil.copy(os.path.join(d, "noi_chu.json"), lc)
    out = chay(PY, tim("loi_chep.py"), "van", lc)
    if "2 câu" not in out.splitlines()[0]:
        raise Loi("loi_chep van chia câu sai: " + out.splitlines()[0])
    chay(PY, tim("loi_chep.py"), "sua", lc, "--thay", "trò chơi=>Thế Giới", "--dong", "1", "Xin chào cả nhà")
    j = json.load(open(lc, encoding="utf-8"))
    ws = [x["w"] for x in j]
    if ws[:3] != ["Xin", "chào", "cả"] or "Thế" not in ws or j[-1]["e"] != 5.8:
        raise Loi("loi_chep sua sai: %s" % ws)
    kq["loi_chep"] = "ok"
    out = chay(PY, tim("do_loudness.py"), os.path.join(d, "c1.mp4"), ok=(0, 1, 2))
    kq["loudness"] = "ok" if out else "trống"


def mang6(d, kq):
    luts = os.path.join(d, "luts")
    chay(PY, tim("khop_mau.py"), os.path.join(d, "c1.mp4"), os.path.join(d, "c3.mp4"), "--ra", luts)
    cube = glob.glob(os.path.join(luts, "*.cube"))
    if not cube:
        raise Loi("khớp màu không ra LUT")
    kq["khop_mau"] = bam_tep(cube[0])
    hop = os.path.join(d, "hop.json")
    json.dump([{"t": 0.5, "x": 100, "y": 80, "w": 160, "h": 120}, {"t": 2.0, "x": 300, "y": 120, "w": 160, "h": 120}], open(hop, "w"))
    ra = os.path.join(d, "che_mo.mp4")
    chay(PY, tim("che_mo.py"), os.path.join(d, "c1.mp4"), "--hop", hop, "--ra", ra)
    if probe(ra)["khung"] < 100:
        raise Loi("che mờ ra quá ít khung")
    kq["che_mo"] = bam_video(ra)


def mang7(d, kq):
    src = os.path.join(d, "dung.mp4") if os.path.exists(os.path.join(d, "dung.mp4")) else os.path.join(d, "c1.mp4")
    bc = os.path.join(d, "soat.json")
    chay(PY, tim("soat_motion.py"), src, "--ra", bc, "--nen-tang", "khong", ok=(0, 1, 2))
    j = json.load(open(bc, encoding="utf-8"))
    kq["soat_motion"] = "ok" if j else "trống"
    chay(PY, tim("cong_soat.py"), src, "--kt", "640x360", "--fps", "30", ok=(0, 1))
    kq["cong_soat"] = "ok"
    chay(PY, tim("xuat_nen_tang.py"), src, "--preset", "xem-nhanh-30mb", ok=(0,), cwd=d)
    kq["xuat_nen_tang"] = "ok"


def mang8(d, kq):
    du_an = os.path.join(d, "du_an")
    os.makedirs(du_an, exist_ok=True)
    chay(PY, tim("vong_gop_y.py"), "gop-y", "--ban", "v1", "00:01 logo nhỏ quá", "- nhạc lấn lời",
         "--du-an", du_an)
    if not os.path.exists(os.path.join(du_an, "GOP_Y.md")):
        raise Loi("vòng góp ý không ghi GOP_Y.md")
    kq["vong_gop_y"] = "ok"
    out = chay(PY, tim("phim_ai.py"), "--help")
    kq["phim_ai"] = "ok" if "usage" in out.lower() else "?"
    try:
        tim("chia_doan.py")
    except Loi:
        return
    chia_doan_thu(d, kq)


def chia_doan_thu(d, kq):
    """Chia video cho phiên phụ: ghép lại không sửa thì đúng file gốc; kiểm bắt lỗi; xem riêng một đoạn; soát chỗ nối."""
    cd = tim("chia_doan.py")
    m = os.path.join(d, "chia_motion")
    os.makedirs(m, exist_ok=True)
    canh = []
    for i, cc in enumerate([None, {"kieu": "truot-trai", "dai": 0.4}, {"kieu": "mo", "dai": 0.3},
                            {"kieu": "zoom-vao", "dai": 0.4}, "cat", {"kieu": "mo", "dai": 0.3}]):
        c = {"dai": 2.0 + 0.2 * i, "lop": [{"loai": "chu", "noi_dung": "Cảnh %d\nmùa giải mới" % (i + 1), "co": 60,
                                             "vi_tri": "giua", "hieu_ung": "hien-mat-na", "bd": 0.2, "font": "tieu-de"}]}
        if cc:
            c["chuyen_canh"] = cc
        canh.append(c)
    goc = {"khung": {"rong": 640, "cao": 360, "fps": 30}, "chu_de": "toi-hien-dai", "khop_nhip": True,
           "nhip": [x * 0.5 for x in range(1, 28)], "canh": canh}
    spec = os.path.join(m, "canh.json")
    json.dump(goc, open(spec, "w", encoding="utf-8"), ensure_ascii=False)
    chay(PY, cd, "khoa", spec, "--doan", "3")
    thu = os.path.join(m, "chia_doan")
    chay(PY, cd, "ghep", thu)
    if json.load(open(os.path.join(m, "canh_ghep.json"), encoding="utf-8")) != goc:
        raise Loi("chia đoạn rồi ghép lại (không sửa) khác file gốc")
    f2 = os.path.join(thu, "d02", "canh.json")
    x = json.load(open(f2, encoding="utf-8"))
    x["khung"] = {"rong": 100}
    x["canh"][-1]["dai"] += 0.5
    x["canh"][0]["lop"][0]["font"] = "Arial"
    json.dump(x, open(f2, "w", encoding="utf-8"), ensure_ascii=False)
    out = chay(PY, cd, "kiem", thu, "d02", ok=(1,))
    if not all(k in out for k in ("khoá gốc", "kế hoạch", "Arial")):
        raise Loi("kiểm đoạn không bắt đủ lỗi (khoá gốc, thời lượng, font):\n" + out[-400:])
    del x["khung"]
    x["canh"][-1]["dai"] -= 0.5
    x["canh"][0]["lop"][0]["font"] = "noi-dung"
    x["canh"][0]["lop"][0]["noi_dung"] = "ĐOẠN HAI"
    json.dump(x, open(f2, "w", encoding="utf-8"), ensure_ascii=False)
    chay(PY, cd, "xem", thu, "d02")
    if not os.path.exists(os.path.join(thu, "d02", "xem_nho.jpg")):
        raise Loi("xem đoạn không ra ảnh duyệt nhỏ")
    ra = os.path.join(m, "ban.mp4")
    chay(PY, cd, "ghep", thu, "--dung", ra, "--chat-luong", "nhap")
    chay(PY, cd, "soat-noi", thu, ra)
    kq["chia_doan_motion"] = bam_video(ra)
    # cắt ghép: chia rồi ghép phải ra đúng video như dựng thẳng
    c = os.path.join(d, "chia_cat")
    os.makedirs(c, exist_ok=True)
    for i in (1, 2, 3):
        shutil.copy(os.path.join(d, "c%d.mp4" % i), c)
    ds = {"kt": "640x360", "fps": 30, "doan": [
        {"file": "c1.mp4", "vao": 0.5, "ra": 2.5}, {"file": "c2.mp4", "vao": 0.2, "ra": 2.2, "chuyen": "mo", "dai_chuyen": 0.4},
        {"file": "c3.mp4", "vao": 0, "ra": 2}, {"file": "c1.mp4", "vao": 1, "ra": 3, "chuyen": "den", "dai_chuyen": 0.3},
        {"file": "c2.mp4", "vao": 1, "ra": 3}, {"file": "c3.mp4", "vao": 1, "ra": 3.5, "chuyen": "mo", "dai_chuyen": 0.5}]}
    pds = os.path.join(c, "ds.json")
    json.dump(ds, open(pds, "w"))
    thang = os.path.join(c, "thang.mp4")
    chay(PY, tim("cat_ghep.py"), "dung", pds, "--ra", thang)
    chay(PY, cd, "khoa", pds, "--doan", "2")
    ghep = os.path.join(c, "ghep.mp4")
    chay(PY, cd, "ghep", os.path.join(c, "chia_doan"), "--dung", ghep)
    if bam_video(ghep) != bam_video(thang):
        raise Loi("cắt ghép chia đoạn rồi ghép ra khác dựng thẳng")
    kq["chia_doan_cat"] = "giống dựng thẳng"


def mang9(d, kq):
    try:
        tn = tim("thich_nghi.py")
    except Loi:
        kq["thich_nghi"] = "chưa có"
        return
    du_an = os.path.join(d, "du_an")
    if not os.path.exists(os.path.join(du_an, "GOP_Y.md")):
        mang8(d, {})
    env = dict(os.environ, HKV_KHO_HOC=os.path.join(d, "kho_hoc"))  # không đụng sở thích thật của người dùng

    def tn_chay(*a):
        p = subprocess.run([PY, tn] + list(a), capture_output=True, text=True, encoding="utf-8", env=env)
        if p.returncode:
            raise Loi("thich_nghi %s lỗi: %s" % (a[0], (p.stderr or p.stdout)[-400:]))
        return p.stdout
    out = tn_chay("tong-ket", du_an)
    j = json.load(open(os.path.join(du_an, "_hoc", "tong_ket.json"), encoding="utf-8"))
    if len(j.get("y", [])) != 2 or not all(x["khoa"] for x in j["y"]):
        raise Loi("tổng kết cần 2 ý có khoá (logo, nhạc), ra: %s" % [x["khoa"] for x in j.get("y", [])])
    tn_chay("ghi", "logo.nho_nhat_px", "180")
    json.dump({"logo": {"vi_tri": "tren-trai"}, "phu_de": {"co": 60}}, open(os.path.join(du_an, "brand.json"), "w"))
    tn_chay("ghi", "phu_de.co", "72")
    tn_chay("ap", du_an)
    b = json.load(open(os.path.join(du_an, "brand.json"), encoding="utf-8"))
    if b["logo"].get("nho_nhat_px") != 180 or b["phu_de"]["co"] != 60 or b["logo"]["vi_tri"] != "tren-trai":
        raise Loi("áp sở thích sai: %s" % b)
    tn_chay("quen", "--het")
    if "Chưa học" not in tn_chay("xem"):
        raise Loi("quên hết nhưng vẫn còn sở thích")
    kq["thich_nghi"] = "ok"


MANG = {1: mang1, 2: mang2, 3: mang3, 4: mang4, 5: mang5, 6: mang6, 7: mang7, 8: mang8, 9: mang9}


def main():
    global GOC
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mang", type=int, nargs="*", help="số mảng cần chạy (mặc định: tất cả)")
    ap.add_argument("--chup", help="ghi dấu vân tay kết quả ra file JSON")
    ap.add_argument("--so", help="so với file dấu vân tay đã chụp trên cùng máy")
    ap.add_argument("--goc", help="thư mục repo cần chạy thử (mặc định: repo chứa file này)")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục thử để xem")
    a = ap.parse_args()
    if a.goc:
        GOC = os.path.abspath(a.goc)
    for c in ("ffmpeg", "ffprobe"):
        if not shutil.which(c):
            sys.exit("Thiếu %s: chạy skill hk-moi-truong trước." % c)
    d = tempfile.mkdtemp(prefix="hkv_thu_")
    tao_du_lieu(d)
    ket = {}
    loi = 0
    for m in a.mang or sorted(MANG):
        kq = {}
        t0 = time.time()
        try:
            MANG[m](d, kq)
            tt = "ĐẠT"
        except Loi as e:
            tt, kq["_loi"] = "LỖI", str(e)
            loi += 1
        except Exception:
            tt, kq["_loi"] = "LỖI", traceback.format_exc()[-800:]
            loi += 1
        ket[str(m)] = kq
        print("%-4s mảng %d %-20s %5.1fs %s" % (tt, m, TEN_MANG[m], time.time() - t0,
                                                ("  " + kq["_loi"].splitlines()[0][:150]) if "_loi" in kq else ""))
    if IN_RA:
        lon = sorted(IN_RA, reverse=True)[:3]
        print("Lệnh in nhiều chữ nhất: " + "; ".join("%s %d ký tự" % (ten, n) for n, ten in lon))
        qua = [x for x in IN_RA if x[0] > NGUONG_IN and not x[1].endswith("--help")]
        for n, ten in qua:
            print("VƯỢT  lệnh %s in %d ký tự, ngưỡng %d (in tóm tắt, chi tiết ghi ra file)" % (ten, n, NGUONG_IN))
        loi += len(qua)
    if a.chup:
        json.dump(ket, open(a.chup, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Đã chụp:", a.chup)
    if a.so:
        cu = json.load(open(a.so, encoding="utf-8"))
        doi = 0
        for m, kq in ket.items():
            for k, v in kq.items():
                if k.startswith("_") or k.endswith("_giay"):
                    continue
                c = cu.get(m, {}).get(k)
                if c is not None and c != v:
                    doi += 1
                    print("ĐỔI  mảng %s %s: %s -> %s" % (m, k, c, v))
        print("So với %s: %d kết quả đổi" % (a.so, doi))
        loi += doi
    if a.giu:
        print("Thư mục thử:", d)
    else:
        shutil.rmtree(d, ignore_errors=True)
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
