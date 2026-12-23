#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""motion.py: dựng video motion graphics từ một file JSON. Không cần phần mềm dựng nào.

Chỉ cần: Python 3.9+, numpy, Pillow, ffmpeg. Tuỳ chọn: resvg-py (đọc ảnh .svg).
Chạy được trên Windows, macOS, Linux.

  python motion.py kiem  canh.json                 # soát file JSON, in dòng thời gian
  python motion.py xem   canh.json [--t 1,3.5]     # ảnh xem nhanh vài khung (mặc định giữa mỗi cảnh)
  python motion.py dung  canh.json --ra video.mp4  [--chat-luong nhap|chuan|cao] [--luong 4]
        mặc định dựng theo từng cảnh, lưu đoạn ở .motion_tam/: sửa cảnh nào chỉ dựng lại cảnh đó và chuyển cảnh kề nó
        [--canh 3] chỉ dựng quanh cảnh 3 để xem | [--ca-video] dựng một mạch | [--tu 0 --den 5] một khúc
  python motion.py don-tam canh.json [--xoa]       # đoạn lưu cũ không còn dùng (chỉ xoá khi người dùng đồng ý)
  python motion.py tu-storyboard sb.json --mau giai-thich --ra canh.json
  python motion.py phuong-an canh.json --canh 3     # dựng các phương án ("phuong_an" trong cảnh 3) đặt cạnh nhau
  python motion.py chon canh.json --canh 3 --pa B    # áp phương án B vào cảnh 3
  python motion.py chinh-tay canh.json             # trang chỉnh tay trong trình duyệt (kéo chữ, cỡ, màu, mốc), lưu thẳng vào file
  python motion.py mau                             # liệt kê easing, hiệu ứng chữ, chuyển cảnh, mẫu

Định dạng JSON xem references/dinh_dang_json.md.
"""
import argparse, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_mau import *  # noqa: F401,F403,E402  (cả máy dựng, chia theo phần: motion_nen ... motion_mau)
from PIL import Image, ImageDraw  # noqa: E402

# ----------------------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description="Dựng video motion graphics từ JSON")
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("dung")
    a.add_argument("spec")
    a.add_argument("--ra", required=True)
    a.add_argument("--chat-luong", choices=["nhap", "chuan", "cao"], default="chuan")
    a.add_argument("--tu", type=float, default=0.0)
    a.add_argument("--den", type=float)
    a.add_argument("--may", choices=["python", "web"], default="python", help="web: máy dựng nâng cao (Chromium), xem motion_web.py")
    a.add_argument("--ca-video", action="store_true", help="dựng lại cả video từ đầu, không dùng các đoạn đã lưu")
    a.add_argument("--canh", type=int, help="chỉ dựng đoạn quanh cảnh này (đếm từ 1), kèm chuyển cảnh hai bên; hợp để xem nhanh")
    a.add_argument("--luong", type=int, help="số đoạn dựng song song (mặc định: số nhân máy trừ 1, tối đa 4)")
    a = sub.add_parser("don-tam", help="dọn các đoạn lưu tạm không còn dùng")
    a.add_argument("spec")
    a.add_argument("--xoa", action="store_true", help="xoá thật (không có cờ này thì chỉ liệt kê)")
    a = sub.add_parser("xem")
    a.add_argument("spec")
    a.add_argument("--t", help="các mốc giây, cách nhau dấu phẩy; mặc định: đầu, giữa, cuối mỗi cảnh")
    a.add_argument("--ra")
    a.add_argument("--chat-luong", choices=["nhap", "chuan"], default="nhap")
    a = sub.add_parser("kiem")
    a.add_argument("spec")
    a = sub.add_parser("tu-storyboard")
    a.add_argument("storyboard")
    a.add_argument("--mau", choices=sorted(MAU), default="giai-thich")
    a.add_argument("--ra", required=True)
    a = sub.add_parser("mau", help="liệt kê gọn; thêm tên nhóm để xem đủ nhóm đó, --het để xem tất cả")
    a.add_argument("nhom", nargs="?", choices=["easing", "chu", "vao-ra", "chuyen", "khung", "khoi", "mau"])
    a.add_argument("--het", action="store_true")
    a = sub.add_parser("phuong-an", help="dựng các phương án của một cảnh đặt cạnh nhau để chọn")
    a.add_argument("spec")
    a.add_argument("--canh", type=int, required=True, help="số thứ tự cảnh, đếm từ 1")
    a.add_argument("--chi-anh", action="store_true", help="chỉ ra tờ so sánh, không dựng video")
    a.add_argument("--luong", type=int)
    a = sub.add_parser("chon", help="áp phương án đã chọn vào cảnh")
    a.add_argument("spec")
    a.add_argument("--canh", type=int, required=True)
    a.add_argument("--pa", required=True, help="tên phương án, vd B")
    a = sub.add_parser("chinh-tay", help="trang chỉnh tay trong trình duyệt, lưu thẳng vào file cảnh")
    a.add_argument("spec")
    a.add_argument("--cong", type=int, default=8765)
    a.add_argument("--khong-mo", action="store_true", help="không tự mở trình duyệt (chỉ in địa chỉ)")
    a = sub.add_parser("font")
    a.add_argument("--ra", help="ảnh mẫu chữ của mọi font (mặc định: chỉ in danh sách)")
    a.add_argument("--chu", default="Chiến thắng đầu tiên! Ặ ỹ ữ đ 2026")
    g = ap.parse_args()
    if g.lenh == "font":
        ho = {}
        for f in ds_font():
            g2 = os.path.splitext(os.path.basename(f))[0]
            if "[" in g2:
                ho.setdefault(g2.split("[")[0], []).append("100-900 (biến thiên)")
            else:
                h, _, k = g2.partition("-")
                ho.setdefault(h, []).append(k or "Regular")
        for h, ks in ho.items():
            print("%-22s %s" % (h, ", ".join(ks)))
        if g.ra:
            hang = []
            for h, ks in ho.items():
                for k in (["Regular", "Bold", "Black"] if "biến" in ks[0] else ks):
                    try:
                        hang.append(("%s-%s" % (h, k), tim_font("%s-%s" % (h, k))))
                    except FileNotFoundError:
                        pass
            tam = Image.new("RGB", (1500, 64 * len(hang) + 20), (250, 250, 250))
            d = ImageDraw.Draw(tam)
            nho = font(tim_font("thuong"), 20)
            for j, (ten, p) in enumerate(hang):
                y = 10 + j * 64
                d.text((14, y + 18), ten, font=nho, fill=(120, 120, 120))
                d.text((330, y + 6), g.chu, font=font(p, 40), fill=(20, 20, 20))
            tam.save(g.ra, quality=90)
            print("Ảnh mẫu:", g.ra)
        return

    if g.lenh == "mau":
        nhom = {"easing": ("Easing (+ bezier(x1,y1,x2,y2))", sorted(EASING)), "chu": ("Hiệu ứng chữ", list(LopChu.HIEU_UNG)),
                "vao-ra": ("Vào/ra lớp", list(VAO_RA)), "chuyen": ("Chuyển cảnh", list(CHUYEN)),
                "khung": ("Hiệu ứng khung hình", list(HIEU_UNG_KHUNG) + ["màu phim: " + ", ".join(MAU_PHIM)]),
                "khoi": ("Khối dựng sẵn (loai: khoi)", list(KHOI)), "mau": ("Mẫu storyboard", list(MAU))}
        if g.nhom == "mau" or g.het:
            print("Mẫu storyboard:")
            for k, v in MAU.items():
                print("  %-13s %s" % (k, v["mo_ta"]))
        for k, (ten, ds) in nhom.items():
            if k == "mau" or (g.nhom and g.nhom != k):
                continue
            if g.nhom or g.het:
                print("%s: %s" % (ten, ", ".join(ds)))
            else:
                print("%s (%d): %s%s" % (ten, len(ds), ", ".join(ds[:6]), ", ..." if len(ds) > 6 else ""))
        if not g.nhom and not g.het:
            print("Mẫu storyboard (%d): %s" % (len(MAU), ", ".join(MAU)))
            print("Chuyển động liên tục: troi, phong-dan, xoay-cham, lac, nhip | Kiểu chữ thêm: to_chuyen_mau, to_anh, "
                  "phat_sang, vien_ngoai | Camera: dap, dap_nhip, muc_dap")
            print("Xem đủ một nhóm: motion.py mau <easing|chu|vao-ra|chuyen|khung|khoi|mau>")
        return
    if g.lenh == "chinh-tay":
        import motion_chinh_tay
        motion_chinh_tay.chay(g.spec, g.cong, not g.khong_mo)
        return
    if g.lenh in ("phuong-an", "chon"):
        import motion_phuong_an as PA
        if g.lenh == "phuong-an":
            PA.lenh_phuong_an(g.spec, g.canh, g.chi_anh, g.luong)
        else:
            PA.lenh_chon(g.spec, g.canh, g.pa)
        return
    if g.lenh == "tu-storyboard":
        tu_storyboard(g.storyboard, g.mau, g.ra)
        return
    if getattr(g, "may", "python") == "web":
        import motion_web
        sys.exit(motion_web.main(["dung", g.spec, "--ra", g.ra, "--chat-luong", g.chat_luong, "--tu", str(g.tu)]
                                 + (["--den", str(g.den)] if g.den is not None else [])
                                 + (["--ca-video"] if g.ca_video else []) + (["--canh", str(g.canh)] if g.canh else [])))
    if g.lenh == "don-tam":
        goc = os.path.dirname(os.path.abspath(g.spec))
        tm = os.path.join(goc, ".motion_tam", os.path.splitext(os.path.basename(g.spec))[0])
        so, dl = don_tam(tm, g.xoa)
        print("%s %d file đoạn cũ (%.1f MB) trong %s" % ("Đã xoá" if g.xoa else "Có", so, dl / 1e6, tm))
        if so and not g.xoa:
            print("Hỏi người dùng rồi chạy lại với --xoa để xoá.")
        return
    if shutil.which("ffmpeg") is None and g.lenh == "dung":
        sys.exit("Không thấy ffmpeg. Dùng skill hk-moi-truong để kiểm tra và cài.")
    D = Dung(g.spec, getattr(g, "chat_luong", "chuan"))
    if g.lenh == "kiem":
        print("Khung %dx%d @%g fps, tổng %.2f giây, %d cảnh" % (D.W, D.H, D.fps, D.tong, len(D.canh)))
        for i, c in enumerate(D.canh):
            print("  cảnh %d: %s -> %s  (%.2fs)  vào bằng: %s %.2fs  | %d lớp: %s" % (
                i + 1, tc(D.bd[i]), tc(D.bd[i] + c.dai), c.dai, c.chuyen["kieu"], c.chuyen["dai"], len(c.lop),
                ", ".join(l.ten for l in c.lop)))
            for l in c.lop:
                if l.chu:
                    can = len(tach_tu(l.chu.noi_dung)) / 3.0 + 0.5
                    hien = l.kt - l.bd
                    if hien < can:
                        print("    ! chữ '%s' hiện %.1fs, đọc kịp cần ~%.1fs" % (l.chu.noi_dung[:40], hien, can))
        print("OK: file JSON đọc được, đủ ảnh và font.")
        return
    if g.lenh == "xem":
        if g.t:
            ts = [float(x) for x in g.t.split(",")]
        else:
            ts = []
            for i, c in enumerate(D.canh):
                for f in (0.15, 0.5, 0.92):
                    ts.append(D.bd[i] + c.dai * f)
        ts = [min(max(t, 0), D.tong - 1e-3) for t in ts]
        ra = g.ra or os.path.splitext(g.spec)[0] + "_xem.jpg"
        ks = []
        for t in ts:
            arr, ci, cam, ch = D.khung(t)
            ks.append(("%s  c%d" % (tc(t), ci + 1 + int(D.spec.get("so_canh_truoc", 0))), Image.fromarray(D.hoan_thien(arr, 0))))
        to_duyet(ks, ra, cot=min(len(ks), 3 if D.H > D.W else 3), rong_o=300 if D.H > D.W else 420,
                 tieu_de=os.path.basename(g.spec))
        print("Ảnh xem nhanh:", ra)
        return
    ra = g.ra
    log_path = os.path.splitext(ra)[0] + "_motion_log.json"
    if g.ca_video or g.tu or g.den is not None:
        D.dung_video(ra, g.tu, g.den, log_path)
    else:  # mặc định: dựng theo cảnh, lấy lại đoạn không đổi
        D.dung_theo_canh(ra, log_path, luong=g.luong, chi_canh=g.canh, spec_path=g.spec)
    print("Nhật ký cho bước soát:", log_path)


if __name__ == "__main__":
    main()
