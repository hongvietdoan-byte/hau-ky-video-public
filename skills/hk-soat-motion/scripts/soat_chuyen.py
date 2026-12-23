#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""soat_chuyen.py: soát kỹ từng chỗ chuyển cảnh, xem từng khung một quanh mỗi chỗ chuyển.

  python soat_chuyen.py video.mp4 [--spec canh.json|ds.json] [--moc 3.2,7.5] [--truoc 0.2 --sau 0.2] [--ra ten]

Chỗ chuyển lấy theo thứ tự: --spec (file cảnh của hk-motion hoặc danh sách cắt của hk-cat-ghep, biết cả kiểu và độ dài
chuyển), --moc (giây, cách nhau dấu phẩy), hoặc tự dò chỗ cắt trên video.
Mỗi chỗ chuyển được đọc từng khung, từ trước lúc chuyển (--truoc giây) đến sau khi chuyển xong (--sau giây), rồi kiểm:
  - khung lạc: một khung khác hẳn cả khung trước lẫn khung sau (sót một khung của cảnh cũ, nháy) -> lỗi nặng
  - khựng: khung đứng yên giữa lúc chuyển đang chạy (khung trùng)
  - giật: một bước nhảy lớn hơn hẳn các bước khác trong lúc chuyển (chuyển không đều)
  - lệch mốc: chỗ cắt thật lệch quá 1 khung so với mốc trong file cảnh
  - khung đen, trắng không thuộc kiểu chuyển qua đen, chớp trắng
Ra: tờ duyệt <ten>_chuyen.jpg (mỗi chỗ chuyển một hàng, khung lỗi viền đỏ, kèm bản _nho.jpg cho Claude tự soát) và
báo cáo <ten>_chuyen.json. In mỗi chỗ chuyển một dòng. Mã thoát: 0 đạt, 1 có lỗi nặng, 2 chỉ có lưu ý.
"""
import argparse, json, math, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:  # pragma: no cover
    sys.exit("Thiếu thư viện: %s. Cài: python -m pip install numpy pillow" % e)

RONG = 240                 # bề rộng khung khi đọc để soát
CO_KHUNG_TREN_HANG = 10    # số khung hiện trên mỗi hàng của tờ duyệt
HANG_MOI_TRANG = 10
KIEU_DEN = {"mo-den", "den"}
KIEU_TRANG = {"chop-trang", "trang"}


def so(x):
    return ("%.2f" % x).rstrip("0").rstrip(".").replace(".", ",")


def thong_so(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", video],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    s = (d.get("streams") or [{}])[0]
    a, b = (s.get("r_frame_rate") or "30/1").split("/")
    return int(s.get("width", 1920)), int(s.get("height", 1080)), float(a) / float(b or 1), float(d.get("format", {}).get("duration", 0))


def doc_khung(video, t0, t1, w, h):
    """Mọi khung trong [t0, t1): danh sách (giây, mảng RGB float 0..1)."""
    cao = max(2, int(RONG * h / w) // 2 * 2)
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.4f" % max(t0, 0), "-i", video, "-t", "%.4f" % (t1 - max(t0, 0)),
                        "-vf", "scale=%d:%d" % (RONG, cao), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    n = len(r.stdout) // (RONG * cao * 3)
    a = np.frombuffer(r.stdout[:n * RONG * cao * 3], dtype=np.uint8).reshape(n, cao, RONG, 3).astype(np.float32) / 255
    return a


def do_cat(video, nguong=0.3):
    """Tự dò chỗ cắt (đổi cảnh mạnh) bằng bộ lọc scene của ffmpeg."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vf", "select='gt(scene,%g)',showinfo" % nguong,
                        "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    moc = []
    for dong in r.stderr.splitlines():
        if "pts_time:" in dong:
            try:
                moc.append(float(dong.split("pts_time:")[1].split()[0]))
            except (IndexError, ValueError):
                pass
    return moc


def soat_mot(khung, fps, t0, bd, dai, kieu):
    """Kiểm các khung quanh một chỗ chuyển. Trả (lỗi nặng, lưu ý, chỉ số khung lỗi)."""
    nang, luu, xau = [], [], set()
    n = len(khung)
    if n < 3:
        return ["không đọc được đủ khung quanh chỗ chuyển"], [], xau
    d = np.array([float(np.abs(khung[i + 1] - khung[i]).mean()) for i in range(n - 1)])  # d[i]: khung i -> i+1
    tg = lambda i: t0 + i / fps  # noqa: E731
    i_bd = int(round((bd - t0) * fps))
    i_kt = int(round((bd + dai - t0) * fps))
    # khung lạc: khác hẳn hai khung kề, trong khi hai khung kề giống nhau
    nen = float(np.median(d))
    nguong = max(0.03, 3 * nen)
    nhay = [k for k in range(len(d)) if d[k] > nguong]
    for x, i in enumerate(nhay):  # 1 đến 2 khung kẹp giữa hai bước nhảy lớn, hai bên giống nhau: khung lạc
        for j in nhay[x + 1:]:
            if j - i > 2:
                break
            ab = float(np.abs(khung[j + 1] - khung[i]).mean())
            if ab < 0.4 * min(d[i], d[j]):
                so_k = j - i
                nang.append("khung lạc lúc %s s (%d khung khác hẳn hai bên, như sót khung hoặc nháy)" % (so(tg(i + 1)), so_k))
                xau.update(range(i + 1, j + 1))
                break
    if dai <= 1.0 / fps + 1e-6:  # cắt thẳng: đúng một bước nhảy lớn, gần mốc
        if len(d):
            j = int(np.argmax(d))
            lon = [k for k in range(len(d)) if d[k] > max(0.06, 0.5 * d[j])]
            if d[j] > 0.06 and abs(j + 1 - i_bd) > 1 and kieu != "tu-do":
                luu.append("cắt thật lúc %s s, file ghi %s s (lệch %d khung)" % (so(tg(j + 1)), so(bd), abs(j + 1 - i_bd)))
                xau.add(j + 1)
            if len(lon) > 1 and not xau:
                luu.append("có %d bước nhảy lớn quanh chỗ cắt (xem có khung thừa không)" % len(lon))
    else:  # chuyển có thời lượng: đều, không khựng
        a, b = max(i_bd, 0), min(i_kt, len(d))
        trong = d[a:b]
        if len(trong) >= 3:
            gua = float(np.median(trong))
            for k in range(a, b):
                if gua > 0.004 and d[k] < 0.0015 and 0 < k - a < len(trong) - 1:
                    luu.append("khựng lúc %s s (khung trùng giữa lúc chuyển)" % so(tg(k + 1)))
                    xau.add(k + 1)
                    break
            k = a + int(np.argmax(trong))
            if trong.max() > max(0.05, 4 * gua) and gua > 0.002:
                luu.append("giật lúc %s s (bước nhảy %.1f lần bình thường)" % (so(tg(k + 1)), trong.max() / max(gua, 1e-6)))
                xau.add(k + 1)
    sang = [float(f.mean()) for f in khung]
    for i, s in enumerate(sang):
        if kieu == "tu-do":
            break
        if s < 0.03 and kieu not in KIEU_DEN and min(sang) < 0.03 and max(sang) > 0.15:
            luu.append("khung đen lúc %s s (kiểu chuyển %s không qua đen)" % (so(tg(i)), kieu))
            xau.add(i)
            break
        if s > 0.97 and kieu not in KIEU_TRANG and max(sang) > 0.97 and min(sang) < 0.85:
            luu.append("khung trắng lúc %s s (kiểu chuyển %s không chớp trắng)" % (so(tg(i)), kieu))
            xau.add(i)
            break
    return nang, luu, xau


def font(co):
    try:
        return ImageFont.truetype(C.file_font(), co)
    except Exception:
        return ImageFont.load_default()


def ve_to(hang, ra):
    """hang: list (nhãn, có lỗi, [(giây, khung, xấu)]). Ghi một hay nhiều trang ảnh, trả danh sách file."""
    files = []
    for p in range(0, len(hang), HANG_MOI_TRANG):
        trang = hang[p:p + HANG_MOI_TRANG]
        h0 = trang[0][2][0][1].shape[0]
        w0 = RONG
        o_w, o_h, lab, nhan = int(w0 * 0.75), int(h0 * 0.75), 20, 28
        W = 8 + CO_KHUNG_TREN_HANG * (o_w + 6)
        H = 8 + len(trang) * (nhan + o_h + lab + 10)
        im = Image.new("RGB", (W, H), (22, 22, 26))
        dr = ImageDraw.Draw(im)
        f1, f2 = font(18), font(13)
        y = 8
        for ten, loi, ds in trang:
            dr.text((8, y + 4), ten, font=f1, fill=(255, 110, 90) if loi else (255, 214, 10))
            y += nhan
            for j, (t, k, xau) in enumerate(ds[:CO_KHUNG_TREN_HANG]):
                x = 8 + j * (o_w + 6)
                anh = Image.fromarray((k * 255).astype(np.uint8)).resize((o_w, o_h))
                im.paste(anh, (x, y))
                if xau:
                    dr.rectangle([x - 2, y - 2, x + o_w + 1, y + o_h + 1], outline=(255, 50, 50), width=3)
                dr.text((x + 2, y + o_h + 2), so(t) + "s", font=f2, fill=(220, 220, 220))
            y += o_h + lab + 10
        f = ra if len(hang) <= HANG_MOI_TRANG else ra.replace(".jpg", "_%d.jpg" % (p // HANG_MOI_TRANG + 1))
        im.save(f, quality=88)
        C.ban_nho(f)
        files.append(f)
    return files


def chon_khung(n, xau, toi_da=CO_KHUNG_TREN_HANG):
    """Chọn tối đa toi_da khung rải đều, luôn giữ khung lỗi."""
    if n <= toi_da:
        return list(range(n))
    deu = [int(round(i * (n - 1) / (toi_da - 1))) for i in range(toi_da)]
    for x in sorted(xau):
        if x not in deu:
            gan = min(range(len(deu)), key=lambda k: abs(deu[k] - x))
            deu[gan] = x
    return sorted(set(deu))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--spec", help="canh.json (hk-motion) hoặc ds.json (hk-cat-ghep) đã dựng ra video này")
    ap.add_argument("--moc", help="các giây có chỗ chuyển, cách nhau dấu phẩy")
    ap.add_argument("--truoc", type=float, default=0.2)
    ap.add_argument("--sau", type=float, default=0.2)
    ap.add_argument("--ra", help="tên file ra (mặc định cạnh video)")
    a = ap.parse_args()
    C.can("ffmpeg", "ffprobe")
    if not os.path.exists(a.video):
        sys.exit("Không thấy video " + a.video)
    w, h, fps, tong = thong_so(a.video)
    if a.spec:
        with open(a.spec, encoding="utf-8") as f:
            cho = C.cac_cho_chuyen(json.load(f))
        nguon = "file cảnh"
    elif a.moc:
        cho = [(i + 2, float(x), 0.0, "tu-do") for i, x in enumerate(a.moc.split(",")) if x.strip()]
        nguon = "mốc nhập tay"
    else:
        moc = []
        for t in do_cat(a.video):
            if not moc or t - moc[-1] > 0.3:  # gộp các lần dò sát nhau của cùng một chỗ chuyển
                moc.append(t)
        cho = [(i + 2, t, 0.0, "tu-do") for i, t in enumerate(moc)]
        nguon = "tự dò trên video"
    goc = os.path.splitext(a.ra or a.video)[0]
    if not cho:
        print("Không có chỗ chuyển nào để soát (%s)." % nguon)
        sys.exit(0)
    ket, hang, nang_tong, luu_tong = [], [], 0, 0
    for so_canh, bd, dai, kieu in cho:
        t0 = max(bd - a.truoc, 0)
        t1 = min(bd + dai + a.sau, tong) if tong else bd + dai + a.sau
        khung = doc_khung(a.video, t0, t1, w, h)
        nang, luu, xau = soat_mot(khung, fps, t0, bd, dai, kieu)
        nang_tong += len(nang)
        luu_tong += len(luu)
        nhan = "Cảnh %d lúc %s s, %s%s" % (so_canh, so(bd), kieu if kieu != "tu-do" else "chỗ cắt",
                                         (" %s s" % so(dai)) if dai > 0 else "")
        ket.append({"canh": so_canh, "giay": round(bd, 3), "dai": dai, "kieu": kieu, "loi_nang": nang, "luu_y": luu,
                    "so_khung": len(khung)})
        chon = chon_khung(len(khung), xau)
        hang.append((nhan + ("   " + "; ".join(nang + luu) if nang or luu else ""), bool(nang or luu),
                     [(t0 + i / fps, khung[i], i in xau) for i in chon]))
    files = ve_to(hang, goc + "_chuyen.jpg")
    with open(goc + "_chuyen.json", "w", encoding="utf-8") as f:
        json.dump({"video": os.path.basename(a.video), "nguon_moc": nguon, "fps": fps, "cho_chuyen": ket}, f,
                  ensure_ascii=False, indent=1)
    print("Soát %d chỗ chuyển (%s): %d lỗi nặng, %d lưu ý." % (len(ket), nguon, nang_tong, luu_tong))
    in_ra = 0
    for k in ket:
        if k["loi_nang"] or k["luu_y"]:
            if in_ra < 15:
                print("  cảnh %d lúc %s s: %s" % (k["canh"], so(k["giay"]), "; ".join(k["loi_nang"] + k["luu_y"])))
            in_ra += 1
    if in_ra > 15:
        print("  ... còn %d chỗ: xem %s" % (in_ra - 15, os.path.basename(goc + "_chuyen.json")))
    print("Tờ duyệt: " + ", ".join(os.path.basename(f).replace(".jpg", "_nho.jpg") for f in files))
    sys.exit(1 if nang_tong else (2 if luu_tong else 0))


if __name__ == "__main__":
    main()
