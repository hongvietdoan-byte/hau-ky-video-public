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
    thu_nguon_them(d, kq)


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
    thu_cat_dung_them(d, kq)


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
    if "phuong-an" in chay(PY, tim("motion.py"), "--help"):
        phuong_an_va_chinh_tay(d, spec, kq)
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
    thu_motion_do_va_soat(d, kq)


def phuong_an_va_chinh_tay(d, spec, kq):
    """Phương án cho một cảnh (tờ so sánh, video cạnh nhau, chọn) và trang chỉnh tay (máy chủ: đọc, sửa, lưu, lệnh)."""
    import urllib.request
    pa = os.path.join(d, "pa.json")
    j = json.load(open(spec, encoding="utf-8"))
    j["canh"][0]["phuong_an"] = [{"ten": "B", "mo_ta": "nền sáng", "nen": "#f2efe8"},
                                 {"ten": "C", "mo_ta": "camera đẩy", "camera": {"tu": {"zoom": 1}, "den": {"zoom": 1.2}}}]
    json.dump(j, open(pa, "w", encoding="utf-8"), ensure_ascii=False)
    chay(PY, tim("motion.py"), "phuong-an", pa, "--canh", "1")
    for f in ("phuong_an_c01.jpg", "phuong_an_c01_nho.jpg", "phuong_an_c01.mp4"):
        if not os.path.exists(os.path.join(d, f)):
            raise Loi("phương án: thiếu " + f)
    if probe(os.path.join(d, "phuong_an_c01.mp4"))["w"] < 3 * 100:
        raise Loi("video so sánh phương án không đặt 3 bản cạnh nhau")
    chay(PY, tim("motion.py"), "chon", pa, "--canh", "1", "--pa", "B")
    c = json.load(open(pa, encoding="utf-8"))["canh"][0]
    if c.get("nen") != "#f2efe8" or "phuong_an" in c or c.get("phuong_an_da_chon") != "B":
        raise Loi("chọn phương án áp sai: %s" % sorted(c))
    kq["phuong_an"] = "ok"
    # trang chỉnh tay: chạy máy chủ thật trên một bản chép, thử các lệnh như trang gọi
    ct = os.path.join(d, "ct.json")
    shutil.copy(spec, ct)
    p = subprocess.Popen([PY, tim("motion.py"), "chinh-tay", ct, "--khong-mo", "--cong", "8790"],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    try:
        f_dc = os.path.join(d, ".chinh_tay", "dia_chi.txt")
        for _ in range(100):
            if os.path.exists(f_dc):
                break
            time.sleep(0.1)
        url = open(f_dc, encoding="utf-8").read().strip()
        goc, ma = url.split("/?k=")
        mo = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        lay = lambda duong: mo.open(goc + duong + ("&" if "?" in duong else "?") + "k=" + ma, timeout=30).read()  # noqa: E731
        gui = lambda duong, du: json.loads(mo.open(urllib.request.Request(  # noqa: E731
            goc + duong + "?k=" + ma, data=json.dumps(du).encode(), headers={"Content-Type": "application/json"}), timeout=60).read())
        if b"chinh_tay.js" not in lay("/"):
            raise Loi("trang chỉnh tay không trả trang")
        tt = json.loads(lay("/api/du-lieu"))
        if lay("/api/khung?t=0.5")[:2] != b"\xff\xd8":
            raise Loi("trang chỉnh tay không vẽ được khung")
        try:
            mo.open(goc + "/api/du-lieu?k=sai", timeout=10)
            raise Loi("trang chỉnh tay nhận lệnh khi sai mã")
        except urllib.error.HTTPError as e:
            if e.code != 403:
                raise
        s = tt["spec"]
        s["canh"][0].setdefault("lop", []).append({"loai": "chu", "noi_dung": "Thử", "co": 60, "vi_tri": "giua"})
        s["canh"][0]["lop"][-1]["vi_tri"] = [100, 120]
        gui("/api/nhap", {"spec": s})
        r = gui("/api/luu", {"spec": s})
        if not r.get("thay_doi") or json.load(open(ct, encoding="utf-8"))["canh"][0]["lop"][-1]["vi_tri"] != [100, 120]:
            raise Loi("trang chỉnh tay không lưu được vị trí mới")
        if "thêm lớp" not in open(os.path.join(d, ".chinh_tay", "nhat_ky.md"), encoding="utf-8").read():
            raise Loi("trang chỉnh tay không ghi nhật ký thay đổi")
        # chống ghi đè: file bị sửa ở nơi khác sau khi trang tải thì lưu phải bị từ chối (409) và cất bản nháp
        pb = r.get("phien_ban")
        j2 = json.load(open(ct, encoding="utf-8")); j2["canh"][0]["dai"] = float(j2["canh"][0].get("dai", 3)) + 0.5
        json.dump(j2, open(ct, "w", encoding="utf-8"), ensure_ascii=False)
        if json.loads(lay("/api/phien-ban"))["phien_ban"] == pb:
            raise Loi("trang chỉnh tay không thấy file đổi trên đĩa")
        s["canh"][0]["lop"][-1]["vi_tri"] = [140, 160]
        try:
            gui("/api/luu", {"spec": s, "phien_ban": pb})
            raise Loi("trang chỉnh tay ghi đè lên bản vừa sửa ở nơi khác")
        except urllib.error.HTTPError as e:
            if e.code != 409:
                raise
        if json.load(open(ct, encoding="utf-8"))["canh"][0]["dai"] != j2["canh"][0]["dai"] or \
                not glob.glob(os.path.join(d, ".chinh_tay", "ct_nhap_chua_luu_*.json")):
            raise Loi("xung đột lưu: file trên đĩa bị đổi hoặc bản nháp không được cất")
        tl = gui("/api/tai-lai", {})["thong_tin"]
        s = tl["spec"]
        s["canh"][0]["lop"][-1]["vi_tri"] = [140, 160]
        r = gui("/api/luu", {"spec": s, "phien_ban": tl["phien_ban"]})
        j3 = json.load(open(ct, encoding="utf-8"))
        if j3["canh"][0]["lop"][-1]["vi_tri"] != [140, 160] or j3["canh"][0]["dai"] != j2["canh"][0]["dai"]:
            raise Loi("trang chỉnh tay không lưu được sau khi tải lại")
        kq["chinh_tay_chong_ghi_de"] = "ok"
        gui("/api/lenh", {"noi_dung": "chữ cảnh 1 to hơn", "canh": 1, "t": 0.5})
        if "chữ cảnh 1 to hơn" not in open(os.path.join(d, "LENH_CHO_CLAUDE.md"), encoding="utf-8").read():
            raise Loi("trang chỉnh tay không ghi lệnh nhanh")
        gui("/api/dong", {})
        p.wait(timeout=20)
    finally:
        if p.poll() is None:
            p.kill()
    kq["chinh_tay"] = "ok"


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
    thu_am_thanh_phu_de_them(d, kq)


def thieu_goi(lenh, goi):
    """Script cần gói chưa cài: phải dừng bằng lời nhắn cài (hỏi người dùng trước), không văng lỗi Python."""
    env = dict(os.environ, HF_HUB_OFFLINE="1")  # không chờ tải mô hình trong bài thử
    p = subprocess.run([PY] + [str(x) for x in lenh], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=env)
    o = (p.stdout or "") + (p.stderr or "")
    if p.returncode == 0:
        return "có sẵn " + goi
    if goi not in o:
        return "báo không tải được mô hình"
    if "Traceback" in o or (goi not in o and "mô hình" not in o):
        raise Loi("%s thiếu %s mà không báo cách cài: %s" % (os.path.basename(str(lenh[0])), goi, o[-300:]))
    return "báo cài " + goi


def thu_nguon_them(d, kq):
    """hk-hinh-anh (phần không cần mạng) và hk-loc-source tìm theo lời đã chép."""
    ha = tim("hinh_anh.py")
    th = os.path.join(d, "hinh")
    os.makedirs(th, exist_ok=True)
    chay(PY, ha, "nen", "--kieu", "toa-sang", "--mau", "#ff375f,#1a0010", "--ra", os.path.join(th, "nen.png"),
         "--kt", "540x960")
    from PIL import Image
    im = Image.open(os.path.join(th, "nen.png"))
    if im.size != (540, 960):
        raise Loi("hinh_anh nen ra %s" % (im.size,))
    Image.new("RGB", (400, 300), (40, 120, 200)).save(os.path.join(th, "anh2.png"))
    chay(PY, ha, "xem", th, "--ra", os.path.join(d, "to_xem.jpg"))
    if not os.path.isfile(os.path.join(d, "to_xem.jpg")):
        raise Loi("hinh_anh xem không ra tờ xem")
    chay(PY, ha, "nguon", th, "--ra", os.path.join(d, "NGUON_HINH.txt"))
    kq["hinh_anh"] = "ok"
    ng = os.path.join(d, "nguon")
    os.makedirs(os.path.join(ng, "_loi"), exist_ok=True)
    json.dump([{"s": 1.2, "e": 3.4, "text": "Trận chung kết bắt đầu lúc tám giờ"}, {"s": 4.0, "e": 5.0, "text": "Cảm ơn"}],
              open(os.path.join(ng, "_loi", "c1.mp4.json"), "w", encoding="utf-8"), ensure_ascii=False)
    out = chay(PY, tim("tim_loi.py"), ng, "chung ket", "--dem", "0.5")
    if "0.70-3.90" not in out or "# 1 kết quả" not in out:
        raise Loi("tim_loi không tìm được câu (không dấu): " + out[-200:])
    kq["tim_loi"] = "ok"


def thu_cat_dung_them(d, kq):
    """cắt clip ngắn, đổi khung dọc (và bộ lọc cho hoàn thiện một lượt), dựng theo mẫu."""
    uv = os.path.join(d, "ung_vien.json")
    cl = os.path.join(d, "clips")
    chay(PY, tim("cat_clip.py"), uv, "--chon", "1", "--ra", cl, "--doc", "mo", "--khong-hook")
    h = sorted(glob.glob(os.path.join(cl, "*.mp4")))
    if not h or (probe(h[0])["w"], probe(h[0])["h"]) != (1080, 1920):
        raise Loi("cat_clip không ra clip 9:16")
    kq["cat_clip"] = "ok"
    dk = os.path.join(d, "doc.mp4")
    chay(PY, tim("doi_khung.py"), os.path.join(d, "c1.mp4"), "--ra", dk, "--che-do", "chuyen-dong", "--kt", "360x640")
    i = probe(dk)
    if (i["w"], i["h"]) != (360, 640) or abs(i["dai"] - 4) > 0.1:
        raise Loi("doi_khung ra %dx%d %.2fs" % (i["w"], i["h"], i["dai"]))
    kq["doi_khung"] = bam_video(dk)
    chay(PY, tim("doi_khung.py"), os.path.join(d, "c1.mp4"), "--ra", dk, "--che-do", "chuyen-dong", "--kt", "360x640",
         "--chi-bo-loc")
    bl = os.path.join(d, "doc_bo_loc.json")
    xs = os.path.join(d, "xuat_bam")
    json.dump({"doc-nho": {"w": 360, "h": 640, "vcodec": "h264", "crf": 18, "akbps": 128}},
              open(os.path.join(d, "ps.json"), "w"))
    chay(PY, tim("xuat_nen_tang.py"), os.path.join(d, "c1.mp4"), "--preset-file", os.path.join(d, "ps.json"),
         "--preset", "doc-nho", "--khung-file", bl, "--ra", xs)
    f2 = os.path.join(xs, "c1_doc-nho.mp4")
    if not os.path.isfile(f2) or (probe(f2)["w"], probe(f2)["h"]) != (360, 640):
        raise Loi("xuat_nen_tang --khung-file không ra bản dọc")
    kq["doi_khung_mot_luot"] = "ok"
    ct = os.path.join(d, "cong_thuc.json")
    ra = os.path.join(d, "ap_mau.mp4")
    chay(PY, tim("ap_mau.py"), ct, "--nguon", os.path.join(d, "c2.mp4"), os.path.join(d, "c3.mp4"),
         "--dai", "3", "--giu-tieng-goc", "-6", "--ra", ra)
    i = probe(ra)
    if abs(i["dai"] - 3) > 0.25:
        raise Loi("ap_mau ra %.2fs, cần 3s" % i["dai"])
    kq["ap_mau"] = "ok"
    # bảng giữ và thay: bỏ zoom rung, tông màu khỏi danh sách giữ thì ap_mau không làm theo; tờ phân cảnh
    c = json.load(open(ct, encoding="utf-8"))
    if "giu_va_thay" in c:
        c["giu_va_thay"]["giu"] = [x for x in c["giu_va_thay"]["giu"] if x not in ("zoom_rung", "tong_mau")]
        c["giu_va_thay"]["can_soat"] = ["hook đủ mạnh"]
        c["shot"][0]["phan_canh"]["co_canh"] = "toàn"
        ct2 = os.path.join(d, "cong_thuc_2.json")
        json.dump(c, open(ct2, "w", encoding="utf-8"), ensure_ascii=False)
        out = chay(PY, tim("ap_mau.py"), ct2, "--nguon", os.path.join(d, "c2.mp4"), "--dai", "3", "--giu-tieng-goc", "-6",
                   "--ra", os.path.join(d, "ap_mau2.mp4"))
        if "zoom_rung, tong_mau" not in out or "hook đủ mạnh" not in out or "lut" in open(os.path.join(d, "ap_mau2_ds.json")).read():
            raise Loi("ap_mau không theo bảng giữ và thay:\n" + out[-300:])
        kq["giu_va_thay"] = "ok"
        out = chay(PY, tim("phan_canh.py"), ct2)
        if not os.path.isfile(os.path.join(d, "cong_thuc_2_phan_canh.jpg")) or "ô trống" not in out:
            raise Loi("phan_canh không ra tờ:\n" + out[-300:])
        kq["phan_canh"] = "ok"


def thu_am_thanh_phu_de_them(d, kq):
    """điểm cắt êm, SFX tự đặt, đóng phụ đề, chữ động, và hai script cần gói ngoài báo cài đúng cách."""
    wav = os.path.join(d, "noi.wav")
    ff("-i", os.path.join(d, "noi.mp4"), "-vn", "-ac", "1", wav)
    out = chay(PY, tim("quiet_cut.py"), wav, "1.9", "2.4")
    t = float(re.search(r"cắt tại (-?\d+\.\d+)", out).group(1))
    if not 1.95 <= t <= 2.6:
        raise Loi("quiet_cut chọn %.2fs, khoảng lặng ở 2.0-3.5s" % t)
    kq["quiet_cut"] = "ok"
    tv = os.path.join(d, "sfx", "whoosh")
    os.makedirs(tv, exist_ok=True)
    ff("-f", "lavfi", "-i", "anoisesrc=d=0.6:a=0.5,afade=t=in:d=0.2,afade=t=out:st=0.25:d=0.35", os.path.join(tv, "w1.wav"))
    json.dump([{"t": 2.0, "loai": "whoosh", "db": -3}], open(os.path.join(d, "moc_sfx.json"), "w"))
    sv = os.path.join(d, "c1_sfx.mp4")
    chay(PY, tim("sfx_tu_dat.py"), os.path.join(d, "c1.mp4"), "--thu-vien", os.path.join(d, "sfx"), "--moc",
         os.path.join(d, "moc_sfx.json"), "--ra", sv)
    if abs(probe(sv)["dai"] - 4) > 0.1 or not probe(sv)["co_tieng"]:
        raise Loi("sfx_tu_dat làm đổi độ dài hoặc mất tiếng")
    kq["sfx_tu_dat"] = "ok"
    thu_sfx_tao(d, kq)
    ass = sorted(glob.glob(os.path.join(d, "noi*.ass")))[0]
    pd = os.path.join(d, "noi_pd.mp4")
    chay(PY, tim("phu_de.py"), "burn", os.path.join(d, "noi.mp4"), ass, "--ra", pd)
    i = probe(pd)
    if abs(i["dai"] - 6) > 0.1 or not i["co_tieng"]:
        raise Loi("phu_de burn: %.2fs, tiếng %s" % (i["dai"], i["co_tieng"]))
    kq["phu_de_burn"] = "ok"
    tc = os.path.join(d, "tieu_de.mp4")
    chay(PY, tim("tao_chu.py"), "tieu-de", "MÙA GIẢI MỚI", "--len", os.path.join(d, "c1.mp4"), "--dai", "2", "--ra", tc)
    if not os.path.isfile(tc):
        raise Loi("tao_chu không ra file")
    kq["tao_chu"] = "ok"
    kq["soat_loi_whisper"] = thieu_goi([tim("soat_loi_whisper.py"), wav], "faster-whisper")
    ngan = os.path.join(d, "ngan.mp4")  # clip rất ngắn: máy có rembg thì tách người thật, không lâu
    ff("-i", os.path.join(d, "noi.mp4"), "-t", "0.4", "-vf", "scale=320:180", "-an", "-c:v", "libx264", "-preset", "ultrafast", ngan)
    kq["tach_nen"] = thieu_goi([tim("tach_nen.py"), ngan, "--ra", os.path.join(d, "m.mp4")], "rembg")


def thu_sfx_tao(d, kq):
    """SFX tạo bằng code: đủ 8 loại, WAV 24-bit, đỉnh -1 dBFS; sfx_tu_dat không có thư viện thì tự tạo loại thiếu."""
    tv = os.path.join(d, "sfx_code")
    chay(PY, tim("tao_sfx.py"), "--ra", tv, "--so", "1")
    f = sorted(glob.glob(os.path.join(tv, "*", "*.wav")))
    if len(f) != 8:
        raise Loi("tao_sfx ra %d file, cần 8" % len(f))
    for x in f:
        p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=bits_per_raw_sample,channels,sample_rate",
                                       "-of", "json", x], capture_output=True, text=True).stdout)["streams"][0]
        if (p.get("bits_per_raw_sample"), p.get("channels"), p.get("sample_rate")) != ("24", 2, "48000"):
            raise Loi("tao_sfx: %s sai định dạng %s" % (os.path.basename(x), p))
    kq["tao_sfx"] = sorted(os.path.basename(x) for x in f)
    json.dump([{"t": 1.0, "loai": "pop"}, {"t": 3.0, "loai": "riser", "canh": "cuoi"}], open(os.path.join(d, "moc_sfx2.json"), "w"))
    sv = os.path.join(d, "c1_sfx2.mp4")
    out = chay(PY, tim("sfx_tu_dat.py"), os.path.join(d, "c1.mp4"), "--moc", os.path.join(d, "moc_sfx2.json"), "--ra", sv)
    if "tạo bằng code" not in out or abs(probe(sv)["dai"] - 4) > 0.1 or not os.path.isdir(os.path.join(d, "sfx_tu_tao", "riser")):
        raise Loi("sfx_tu_dat không tự tạo SFX khi thiếu thư viện:\n" + out[-300:])
    kq["sfx_tu_tao"] = "ok"


def thu_motion_do_va_soat(d, kq):
    """Một clip motion biết trước (chữ trượt lên, nền chuyển màu, chữ đè, chữ tràn mép):
    do_mau đo lại ra số gần đúng; soat_motion bắt chữ đè, tràn mép; video đứng im giữa chừng bị báo đóng băng."""
    sp = os.path.join(d, "do_mau.json")
    json.dump({"khung": {"rong": 640, "cao": 360, "fps": 30}, "canh": [
        {"dai": 2.0, "nen": {"chuyen_mau": ["#102060", "#e05030"], "goc": 90}, "lop": [
            {"loai": "chu", "noi_dung": "TRƯỢT LÊN", "co": 48, "mau": "#ffffff", "vi_tri": [320, 150], "bd": 0.3,
             "vao": {"kieu": "truot-len", "dai": 0.6, "easing": "outCubic", "khoang": 100}}]},
        {"dai": 2.0, "nen": "#202833", "lop": [
            {"loai": "chu", "noi_dung": "TIÊU ĐỀ", "co": 40, "vi_tri": [320, 150]},
            {"loai": "chu", "noi_dung": "Đè lên", "co": 34, "vi_tri": [320, 160], "bd": 0.3},
            {"loai": "chu", "noi_dung": "Tràn mép phải rất dài", "co": 34, "vi_tri": [600, 300]}]}]},
        open(sp, "w", encoding="utf-8"), ensure_ascii=False)
    mv = os.path.join(d, "do_mau.mp4")
    chay(PY, tim("motion.py"), "dung", sp, "--ra", mv, "--chat-luong", "chuan")
    j = os.path.join(d, "do_cd.json")
    chay(PY, tim("do_mau.py"), "chuyen-dong", mv, "--tu", "0.2", "--den", "1.4", "--hop", "220,118,200,64", "--ra-json", j)
    g = json.load(open(j, encoding="utf-8"))["goi_y_vao"]
    if g["kieu"] != "truot-len" or not 75 <= g["khoang"] <= 125 or not 0.4 <= g["dai"] <= 0.9:
        raise Loi("do_mau chuyen-dong đo sai (cần trượt lên ~100 px trong ~0,6 giây): %s" % g)
    kq["do_mau_chuyen_dong"] = "%s %d" % (g["kieu"], round(g["khoang"] / 10) * 10)
    out = chay(PY, tim("do_mau.py"), "co-chu", mv, "--t", "1.5", "--hop", "200,110,240,80")
    co = int(re.search(r'"co": (\d+)', out).group(1))
    if not 40 <= co <= 58:
        raise Loi("do_mau co-chu ước cỡ %d, chữ thật cỡ 48" % co)
    out = chay(PY, tim("do_mau.py"), "mau-nen", mv, "--t", "0.1")
    m = re.search(r'"goc": (\d+)', out)
    if not m or not 70 <= int(m.group(1)) <= 110:
        raise Loi("do_mau mau-nen không ra chuyển màu góc ~90°: " + out[-200:])
    chay(PY, tim("do_mau.py"), "cat-anh", mv, "--tu", "1.0", "--den", "1.9", "--hop", "200,110,240,80", "--ra", os.path.join(d, "cat.png"))
    if not os.path.isfile(os.path.join(d, "cat.png")):
        raise Loi("do_mau cat-anh không ra ảnh")
    kq["do_mau"] = "ok"
    out = chay(PY, tim("soat_motion.py"), mv, "--nen-tang", "khong", ok=(1,))
    if "tràn ra ngoài mép" not in out or "đè lên chữ" not in out:
        raise Loi("soat_motion không bắt được chữ tràn mép, chữ đè:\n" + out[-400:])
    bang = os.path.join(d, "bang.mp4")
    ff("-i", os.path.join(d, "c1.mp4"), "-filter_complex", "[0:v]trim=0:1.5,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=2[a];"
       "[0:v]trim=1.5:4,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[v]", "-map", "[v]", "-c:v", "libx264", "-preset", "ultrafast",
       "-pix_fmt", "yuv420p", bang)
    out = chay(PY, tim("soat_motion.py"), bang, "--nen-tang", "khong", ok=(0, 2))
    if "đứng im tuyệt đối" not in out:
        raise Loi("soat_motion không báo đóng băng giữa video:\n" + out[-300:])
    kq["soat_chu_de_dong_bang"] = "ok"


def thu_anh_bia(d, kq):
    src = os.path.join(d, "c1.mp4")
    out = chay(PY, tim("anh_bia.py"), "chon", src, "--so", "3")
    uv = sorted(glob.glob(os.path.join(d, "c1_bia", "ung_vien_*.png")))
    if len(uv) < 2 or not os.path.isfile(os.path.join(d, "c1_bia_ung_vien.jpg")):
        raise Loi("anh_bia chon không ra ứng viên:\n" + out[-300:])
    for kho, kt in (("16:9", (1280, 720)), ("9:16", (1080, 1920))):
        ra = os.path.join(d, "bia_%s.jpg" % kho.replace(":", "x"))
        chay(PY, tim("anh_bia.py"), "tao", "--anh", uv[0], "--chu", "PHA XỬ LÝ *ĐỈNH NHẤT* MÙA GIẢI", "--khung", kho, "--ra", ra)
        from PIL import Image
        if Image.open(ra).size != kt or os.path.getsize(ra) > 2 * 1024 * 1024 or not os.path.isfile(ra[:-4] + "_xem_nho.jpg"):
            raise Loi("anh_bia tao %s sai cỡ hoặc quá 2 MB" % kho)
    kq["anh_bia"] = "ok"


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
    thu_anh_bia(d, kq)
    try:
        sc = tim("soat_chuyen.py")
    except Loi:
        return
    if os.path.exists(os.path.join(d, "ds.json")) and os.path.exists(os.path.join(d, "dung.mp4")):
        out = chay(PY, sc, os.path.join(d, "dung.mp4"), "--spec", os.path.join(d, "ds.json"), ok=(0, 2))
        if "0 lỗi nặng" not in out:
            raise Loi("soát chuyển cảnh báo lỗi nặng trên bản cắt ghép sạch:\n" + out[-300:])
    # một khung sót của clip cũ ngay sau chỗ cắt: phải bắt được là khung lạc
    lac = os.path.join(d, "lac.mp4")
    ff("-i", os.path.join(d, "c1.mp4"), "-i", os.path.join(d, "c2.mp4"), "-filter_complex",
       "[0:v]trim=0:2,setpts=PTS-STARTPTS[a];[1:v]trim=0:0.0667,setpts=PTS-STARTPTS[b];"
       "[0:v]trim=start=2.5:duration=0.034,setpts=PTS-STARTPTS[c];[1:v]trim=0.1:2,setpts=PTS-STARTPTS[e];"
       "[a][b][c][e]concat=n=4:v=1[v]", "-map", "[v]", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", lac)
    out = chay(PY, sc, lac, "--moc", "2.0", ok=(1,))
    if "khung lạc" not in out or not os.path.exists(os.path.join(d, "lac_chuyen_nho.jpg")):
        raise Loi("soát chuyển cảnh không bắt được khung lạc:\n" + out[-300:])
    kq["soat_chuyen"] = "ok"
    # alpha: nối đuôi trong suốt rồi soát từng khung phần đuôi
    mov = os.path.join(d, "alpha.mov")
    ff("-f", "lavfi", "-i", "color=c=red@0.0:s=320x180:r=25:d=2,format=yuva444p10le,geq=r='255':g='0':b='0':a='if(lt(X,160),255,0)'",
       "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", mov)
    mov2 = os.path.join(d, "alpha_duoi.mov")
    chay(PY, tim("them_duoi_trong_suot.py"), mov, mov2, "--duoi", "1.0")
    if abs(probe(mov2)["dai"] - 3.0) > 0.08:
        raise Loi("them_duoi_trong_suot ra %.2fs, cần 3s" % probe(mov2)["dai"])
    out = chay(PY, tim("soat_alpha.py"), mov2, "--cuoi", "0.5", ok=(0, 1, 2))
    if "100" not in out:
        raise Loi("soat_alpha không thấy đuôi trong suốt: " + out[-300:])
    kq["alpha"] = "ok"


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
    vong_hoc_ap_dung(d, du_an, b, kq)
    tn_chay("quen", "--het")
    if "Chưa học" not in tn_chay("xem"):
        raise Loi("quên hết nhưng vẫn còn sở thích")
    kq["thich_nghi"] = "ok"


def vong_hoc_ap_dung(d, du_an, b, kq):
    """Vòng học có khép không: mọi khoá sở thích hk-thich-nghi ghi vào brand.json phải được script đọc thật.
    Đặt brand.json đủ khoá trong thư mục dự án rồi chạy từng skill KHÔNG truyền --kieu."""
    env = dict(os.environ)
    env.pop("HKV_KHONG_BRAND", None)

    def ch(*lenh):
        p = subprocess.run([PY] + [str(x) for x in lenh], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env, cwd=du_an)
        if p.returncode not in (0, 1, 2):
            raise Loi("%s lỗi: %s" % (os.path.basename(str(lenh[0])), (p.stderr or p.stdout)[-500:]))
        return p.stdout
    try:
        from PIL import Image
        Image.new("RGBA", (300, 120), (255, 0, 0, 255)).save(os.path.join(du_an, "logo_thu.png"))
    except ImportError:
        raise Loi("thiếu Pillow")
    with open(os.path.join(du_an, "tong_thu.cube"), "w") as f:
        f.write("LUT_3D_SIZE 2\n" + "".join("%d %d %d\n" % (r, g, 0) for b_ in (0, 1) for g in (0, 1) for r in (0, 1)))
    b.update({"mau": {"chinh": "#12AB34", "nhan": "#3456CD"}, "font": {"tieu_de": "Anton"},
              "phu_de": {"co": 100, "mau": "#00FF00", "font": "Be Vietnam Pro Bold", "le_duoi": 400},
              "hieu_ung_chu": {"mau_nhan": "#FF00FF"}, "am_thanh": {"lufs": -20, "true_peak": -2},
              "logo": {"file": "logo_thu.png", "nho_nhat_px": 240, "vi_tri": "duoi-trai", "le_px": 20},
              "mau_anh": {"lut": "tong_thu.cube", "manh_lut": 1.0}, "xuat": {"preset": ["vuong-1x1"]}})
    json.dump(b, open(os.path.join(du_an, "brand.json"), "w", encoding="utf-8"), ensure_ascii=False)
    shutil.copy(os.path.join(d, "noi_chu.json"), os.path.join(du_an, "loi_chu.json"))
    shutil.copy(os.path.join(d, "noi.mp4"), os.path.join(du_an, "sach.mp4"))
    # phụ đề: cỡ, màu từ brand (khung dọc 1080x1920: cỡ 100 giữ nguyên)
    ch(tim("phu_de.py"), "dung", "loi_chu.json", "--kt", "1080x1920")
    ass = open(os.path.join(du_an, "loi.ass"), encoding="utf-8-sig").read()
    if "Style: Chinh,Be Vietnam Pro Bold,100,&H0000FF00" not in ass:
        raise Loi("phụ đề không lấy kiểu từ brand.json: " + [x for x in ass.splitlines() if x.startswith("Style:")][0])
    # motion và mẫu web: màu chính, font tiêu đề đè lên chủ đề
    ma = ("import sys,json; sys.path.insert(0, %r); import motion_dung as M; D = M.Dung(sys.argv[1], 'nhap'); "
          "print(json.dumps([D.ctx['cd']['mau']['nhan'], D.ctx['cd']['mau']['nhan_2'], D.ctx['cd']['font']['tieu_de']]))"
          % os.path.dirname(tim("motion_dung.py")))
    json.dump({"khung": {"rong": 320, "cao": 180, "fps": 10}, "canh": [{"dai": 1, "lop": []}]},
              open(os.path.join(du_an, "canh_thu.json"), "w"))
    out = ch("-c", ma, "canh_thu.json")
    if json.loads(out.strip().splitlines()[-1]) != ["#12AB34", "#3456CD", "Anton"]:
        raise Loi("motion không đè màu/font từ brand.json: " + out[-200:])
    # cổng soát: mục tiêu độ lớn tiếng từ brand
    out = ch(tim("cong_soat.py"), "sach.mp4")
    if "mục tiêu -20" not in out:
        raise Loi("cổng soát không lấy LUFS từ brand.json: " + out[-300:])
    # hoàn thiện một lượt: preset, logo, LUT, độ lớn tiếng từ brand
    out = ch(tim("xuat_nen_tang.py"), "sach.mp4", "--hoan-thien", "--phu-de", "loi_chu.json", "--ra", "xuat_thu")
    f = os.path.join(du_an, "xuat_thu", "sach_vuong-1x1.mp4")
    if not os.path.isfile(f) or "logo" not in out or "phụ đề" not in out:
        raise Loi("hoàn thiện một lượt không dùng brand.json: " + out[-300:])
    i = probe(f)
    if (i["w"], i["h"]) != (1080, 1080) or abs(i["dai"] - 6) > 0.1:
        raise Loi("hoàn thiện: %dx%d %.2fs" % (i["w"], i["h"], i["dai"]))
    lufs = chay(PY, "-c", "import sys; sys.path.insert(0, %r); import hk_chung as C; print(C.do_lufs(%r))"
                % (os.path.join(GOC, "skills", "hk-chung"), f)).strip()
    if abs(float(lufs) + 20) > 1.0:
        raise Loi("hoàn thiện: độ lớn tiếng %s LUFS, brand.json đặt -20" % lufs)
    px = subprocess.run(["ffmpeg", "-v", "error", "-ss", "3", "-i", f, "-frames:v", "1", "-vf",
                         "crop=8:8:60:1000", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if not px or not (px[0] > 200 and px[1] < 60 and px[2] < 60):
        raise Loi("hoàn thiện: không thấy logo ở góc dưới trái (%s)" % list(px[:3]))
    kq["vong_hoc"] = "khép: phụ đề, motion, soát, xuất đọc brand.json"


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
    os.environ["HKV_KHONG_BRAND"] = "1"  # kết quả không phụ thuộc brand.json nằm đâu đó trên máy; bài thử brand tự bật lại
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
