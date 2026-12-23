#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đổi khung video ngang sang dọc 9:16 (hoặc 1:1, 4:5) có bám đối tượng.

Chế độ:
  mat          bám mặt người nói (YuNet đi kèm skill, cần opencv); 2 người gần nhau thì giữ cả hai
  chuyen-dong  bám vùng chuyển động mạnh nhất (chỉ cần numpy)
  con-tro      bám vật nhỏ đang di chuyển: con trỏ chuột, nhân vật nhỏ, bóng; dùng --zoom
  chia         gameplay một nửa, facecam một nửa (cần --vung-cam)
  mo           giữ nguyên khung, nền mờ phía sau
  co-dinh      cắt cố định theo --tam-x / --tam-y

Ví dụ:
  python doi_khung.py vao.mp4 --ra doc.mp4 --che-do mat
  python doi_khung.py vao.mp4 --ra doc.mp4 --che-do con-tro --zoom 1.6
  python doi_khung.py vao.mp4 --ra doc.mp4 --che-do chia --vung-cam 0.72,0.70,0.27,0.28
  python doi_khung.py vao.mp4 --ra doc.mp4 --che-do mat --chi-phan-tich   (chỉ xem trước khung cắt)
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Cài (sau khi người dùng đồng ý): python -m pip install --user numpy")

THU_MUC = os.path.dirname(os.path.abspath(__file__))
MO_HINH_MAT = os.path.normpath(os.path.join(THU_MUC, "..", "models", "face_detection_yunet_2023mar.onnx"))
KICH_THUOC = {"9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350), "16:9": (1920, 1080)}


# ---------------------------------------------------------------- tiện ích
can_co = C.can
chay = C.chay_ra


def thong_tin(video):
    """Kích thước đã tính góc xoay (video điện thoại), fps trung bình, thời lượng, có tiếng (qua hk_chung)."""
    i = C.thong_tin(video)
    fps = i["fps_tb"] or i["fps"] or 30.0
    if not (1 < fps < 241):
        fps = 30.0
    return {"w": int(i["rong"]), "h": int(i["cao"]), "fps": fps, "dai": i["dai"], "co_tieng": i["co_tieng"]}


def doc_vung(s, w, h):
    """'x,y,w,h' theo tỉ lệ 0-1 hoặc pixel -> pixel nguyên."""
    p = [float(t) for t in s.split(",")]
    if len(p) != 4:
        sys.exit("Vùng phải có dạng x,y,w,h")
    if all(v <= 1.0 for v in p):
        p = [p[0] * w, p[1] * h, p[2] * w, p[3] * h]
    x, y, ww, hh = [int(round(v)) for v in p]
    x = max(0, min(w - 2, x)); y = max(0, min(h - 2, y))
    ww = max(2, min(w - x, ww)); hh = max(2, min(h - y, hh))
    return x, y, ww - ww % 2, hh - hh % 2


def chan(v):
    v = int(round(v))
    return v - v % 2


def mo_hop(a, r):
    """Làm mờ hộp bán kính r bằng ảnh tích phân (numpy thuần)."""
    if r < 1:
        return a.astype(np.float32)
    p = np.pad(a.astype(np.float32), ((r + 1, r), (r + 1, r)), mode="edge")
    c = p.cumsum(0).cumsum(1)
    k = 2 * r + 1
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return s / (k * k)


# ---------------------------------------------------------------- phân tích
class DoMat:
    def __init__(self, rong, cao, nguong):
        try:
            import cv2
        except ImportError:
            self.loi = "chưa có opencv (python -m pip install --user opencv-python-headless)"
            self.ok = False
            return
        self.cv2 = cv2
        self.ok = False
        self.loi = ""
        if hasattr(cv2, "FaceDetectorYN") and os.path.exists(MO_HINH_MAT):
            try:
                self.yn = cv2.FaceDetectorYN.create(MO_HINH_MAT, "", (rong, cao), nguong, 0.3, 5000)
                self.ok = True
                self.kieu = "yunet"
                return
            except Exception as e:  # noqa
                self.loi = f"không nạp được mô hình mặt: {e}"
        if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
            xml = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
            if os.path.exists(xml):
                self.hc = cv2.CascadeClassifier(xml)
                self.ok = True
                self.kieu = "haar"
                return
        self.loi = self.loi or "opencv quá cũ (cần bản 4.5.4 trở lên)"

    def tim(self, bgr):
        if self.kieu == "yunet":
            _, f = self.yn.detect(bgr)
            if f is None:
                return []
            return [(float(r[0] + r[2] / 2), float(r[1] + r[3] / 2), float(r[2]), float(r[3]), float(r[14])) for r in f]
        g = self.cv2.cvtColor(bgr, self.cv2.COLOR_BGR2GRAY)
        f = self.hc.detectMultiScale(g, 1.1, 5, minSize=(20, 20))
        return [(x + w / 2, y + h / 2, w, h, 1.0) for (x, y, w, h) in f]


def phan_tich(video, tt, che_do, fps_pt, rong_pt, nguong_mat):
    W, H = tt["w"], tt["h"]
    rong = rong_pt
    cao = chan(rong * H / W)
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf",
           f"fps={fps_pt},scale={rong}:{cao}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = rong * cao * 3
    do_mat = DoMat(rong, cao, nguong_mat) if che_do == "mat" else None
    ghi_chu = []
    if do_mat is not None and not do_mat.ok:
        ghi_chu.append("Không dò được mặt: " + do_mat.loi + ". Chuyển sang bám chuyển động.")
        do_mat = None
    r_mo = max(1, int(rong * (0.015 if che_do == "con-tro" else 0.03)))
    truoc = None
    nho_truoc = None
    ds = {"t": [], "mat": [], "dong": [], "cat": [], "toan_canh": []}
    i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        bgr = np.frombuffer(b, np.uint8).reshape(cao, rong, 3)
        g = bgr.mean(axis=2).astype(np.float32)
        t = i / fps_pt
        ds["t"].append(t)
        nho = bgr[::4, ::4].astype(np.float32)
        if nho_truoc is not None:
            hd = 0.0
            for k in range(3):
                h1 = np.histogram(nho[..., k], 16, (0, 256))[0] / nho[..., k].size
                h0 = np.histogram(nho_truoc[..., k], 16, (0, 256))[0] / nho[..., k].size
                hd += float(np.abs(h1 - h0).sum()) / 6
            ds["cat"].append(hd + float(np.abs(nho - nho_truoc).mean()) / 255.0)
        else:
            ds["cat"].append(0.0)
        nho_truoc = nho
        if do_mat is not None:
            ds["mat"].append([(x / rong, y / cao, w / rong, h / cao, s) for (x, y, w, h, s) in do_mat.tim(bgr)])
        if truoc is not None:
            d = np.abs(g - truoc)
            ti_le_dong = float((d > 18).mean())
            ds["toan_canh"].append(ti_le_dong)
            dm = mo_hop(d, r_mo)
            if che_do == "con-tro":
                k = int(dm.argmax())
                yy, xx = divmod(k, rong)
                m = float(dm.max())
                ds["dong"].append((xx / rong, yy / cao, m) if m > 6 and ti_le_dong < 0.35 else None)
            else:
                nen = float(np.percentile(dm, 92))
                wgt = np.maximum(dm - nen, 0)
                s = float(wgt.sum())
                if s > 1e-3 and float(dm.max()) > 8 and ti_le_dong < 0.6:
                    ys, xs = np.mgrid[0:cao, 0:rong]
                    ds["dong"].append((float((wgt * xs).sum() / s) / rong, float((wgt * ys).sum() / s) / cao, s))
                else:
                    ds["dong"].append(None)
        else:
            ds["toan_canh"].append(0.0)
            ds["dong"].append(None)
        truoc = g
        i += 1
    p.wait()
    if not ds["t"]:
        sys.exit("Không đọc được hình từ video.")
    if do_mat is not None:
        ds["kieu_do_mat"] = do_mat.kieu
    return ds, ghi_chu


def tim_cat(diem, fps_pt, nguong=0.30, cach=0.5):
    c = np.array(diem)
    ket = []
    k = max(3, int(fps_pt * 2))
    for i in range(1, len(c)):
        nen = np.median(c[max(0, i - k):i]) if i > 1 else 0
        if c[i] > max(nguong, 4 * nen) and (not ket or (i - ket[-1]) / fps_pt >= cach):
            ket.append(i)
    return ket


def chon_mat(ds_mat, cw_ti_le):
    """Mỗi khung chọn tâm cần giữ: mặt lớn nhất (ưu tiên mặt gần tâm trước đó), gom 2 mặt nếu vừa khung."""
    ra = []
    truoc = None
    for mats in ds_mat:
        mats = [m for m in mats if m[2] > 0.02]
        if not mats:
            ra.append(None)
            continue
        def diem(m):
            s = m[2] * m[3] * (0.5 + m[4])
            if truoc is not None and abs(m[0] - truoc[0]) < 0.12:
                s *= 1.6
            return s
        mats = sorted(mats, key=diem, reverse=True)
        a = mats[0]
        x, y = a[0], a[1]
        if len(mats) > 1:
            b = mats[1]
            if b[2] * b[3] > 0.55 * a[2] * a[3]:
                trai = min(a[0] - a[2] * 0.8, b[0] - b[2] * 0.8)
                phai = max(a[0] + a[2] * 0.8, b[0] + b[2] * 0.8)
                if phai - trai <= cw_ti_le:
                    x, y = (trai + phai) / 2, (a[1] + b[1]) / 2
        truoc = (x, y)
        ra.append((x, y, a[3]))
    return ra


def lap_cho_trong(arr):
    """Lấp None bằng giá trị gần nhất phía trước (đầu chuỗi lấy giá trị đầu tiên có)."""
    dau = next((v for v in arr if v is not None), None)
    if dau is None:
        return None
    ra, cu = [], dau
    for v in arr:
        if v is not None:
            cu = v
        ra.append(cu)
    return ra


def chay_camera(doan, fps_pt, vung_chet, toc):
    dt = 1.0 / fps_pt
    c = float(np.median(doan[: max(1, int(fps_pt))]))
    dich = c
    ra = np.zeros(len(doan))
    for i, v in enumerate(doan):
        if abs(v - c) > vung_chet:
            dich = v
        elif abs(dich - c) < vung_chet * 0.25:
            dich = c
        c += max(-toc * dt, min(toc * dt, (dich - c) * 0.35))
        ra[i] = c
    return ra


def lam_muot(muc_tieu, cat, fps_pt, vung_chet, toc, kieu):
    """Camera ảo: vùng chết + giới hạn tốc độ + làm mượt Gauss; đặt lại ở mỗi điểm cắt cảnh."""
    n = len(muc_tieu)
    mt = np.array(muc_tieu, dtype=np.float64)
    ra = np.zeros(n)
    bien = [0] + [c for c in cat if 0 < c < n] + [n]
    for a, b in zip(bien[:-1], bien[1:]):
        doan = mt[a:b]
        if kieu == "co-dinh":
            ra[a:b] = np.median(doan)
            continue
        # chạy xuôi rồi chạy ngược, lấy trung bình: không bị trễ so với đối tượng
        ra[a:b] = (chay_camera(doan, fps_pt, vung_chet, toc)
                   + chay_camera(doan[::-1], fps_pt, vung_chet, toc)[::-1]) / 2
        sig = fps_pt * 0.35
        if b - a > 3 and sig >= 1:
            k = int(sig * 3)
            x = np.arange(-k, k + 1)
            g = np.exp(-x * x / (2 * sig * sig)); g /= g.sum()
            p = np.pad(ra[a:b], k, mode="edge")
            ra[a:b] = np.convolve(p, g, mode="valid")
    return ra


# ---------------------------------------------------------------- kết xuất
def ffmpeg_ma_hoa(tt, ra, crf):
    m = ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if tt["co_tieng"]:
        m += ["-c:a", "aac", "-b:a", "192k"]
    return m + [ra]


def ghi_bo_loc(duong, OW, OH, fc, lenh=None):
    """Chỉ ghi bộ lọc đổi khung (không mã hoá) để xuat_nen_tang.py --khung-file làm màu, logo, phụ đề, đổi khung
    trong MỘT lần mã hoá. fc dạng [0:v]...[v]; lenh là nội dung lenh.txt cho sendcmd (đường bám)."""
    with open(duong, "w", encoding="utf-8") as f:
        json.dump({"w": OW, "h": OH, "fc": fc, "lenh": lenh}, f, ensure_ascii=False)
    print("Đã ghi bộ lọc đổi khung:", duong, "(dùng: xuat_nen_tang.py ... --khung-file %s)" % os.path.basename(duong))


def ket_xuat_bam(video, tt, ra, cw, ch, xs, ys, t_pt, OW, OH, crf, chi_bo_loc=None):
    W, H, fps = tt["w"], tt["h"], tt["fps"]
    so = max(1, int(round(tt["dai"] * fps)) if tt["dai"] > 0 else len(t_pt) * int(fps))
    tk = np.arange(so) / fps
    X = np.clip(np.round(np.interp(tk, t_pt, xs)), 0, W - cw).astype(int)
    Y = np.clip(np.round(np.interp(tk, t_pt, ys)), 0, H - ch).astype(int)
    tam = tempfile.mkdtemp(prefix="doikhung_")
    try:
        dong = []
        cx, cy = None, None
        for t, x, y in zip(tk, X, Y):
            if x != cx or y != cy:
                dong.append(f"{t:.4f} crop x {x}, crop y {y};")
                cx, cy = x, y
        with open(os.path.join(tam, "lenh.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(dong) + "\n")
        vf = (f"sendcmd=f=lenh.txt,crop={cw}:{ch}:{X[0]}:{Y[0]},"
              f"scale={OW}:{OH}:flags=lanczos,setsar=1,format=yuv420p")
        if chi_bo_loc:
            ghi_bo_loc(chi_bo_loc, OW, OH, "[0:v]" + vf + "[v]", "\n".join(dong) + "\n")
            return X, Y, tk
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", os.path.abspath(video), "-vf", vf] + ffmpeg_ma_hoa(tt, os.path.abspath(ra), crf)
        chay(cmd, cwd=tam)  # chạy trong thư mục tạm: đường dẫn lenh.txt ngắn, không lỗi ký tự ổ đĩa Windows
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    return X, Y, tk


def bo_loc_phu(ow, oh, mo=28):
    """[in] -> lấp kín ow x oh: nền mờ + hình giữ nguyên tỉ lệ ở giữa."""
    return (f"split[nn][tt];[nn]scale={ow}:{oh}:force_original_aspect_ratio=increase,crop={ow}:{oh},"
            f"boxblur={mo}:2,eq=brightness=-0.08[nen];[tt]scale={ow}:{oh}:force_original_aspect_ratio=decrease[hinh];"
            f"[nen][hinh]overlay=(W-w)/2:(H-h)/2")


def ket_xuat_mo(video, tt, ra, OW, OH, crf, chi_bo_loc=None):
    fc = "[0:v]" + bo_loc_phu(OW, OH) + ",setsar=1,format=yuv420p[v]"
    if chi_bo_loc:
        return ghi_bo_loc(chi_bo_loc, OW, OH, fc)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video, "-filter_complex", fc, "-map", "[v]"]
    if tt["co_tieng"]:
        cmd += ["-map", "0:a:0"]
    chay(cmd + ffmpeg_ma_hoa(tt, ra, crf))


def phu_kin(ow, oh, vung, tam_x, kieu):
    """Chuỗi lọc đưa vùng nguồn về đúng ow x oh: cat = cắt lấp kín theo tam_x, vua = giữ trọn + nền mờ."""
    x, y, w, h = vung
    goc = f"crop={w}:{h}:{x}:{y}"
    if kieu == "vua":
        return goc + "," + bo_loc_phu(ow, oh, 20)
    a = ow / oh
    if w / h > a:
        cw = chan(h * a); cx = int(round((w - cw) * tam_x))
        return goc + f",crop={cw}:{h}:{cx}:0,scale={ow}:{oh}:flags=lanczos"
    chh = chan(w / a)
    return goc + f",crop={w}:{chh}:0:{(h - chh) // 2},scale={ow}:{oh}:flags=lanczos"


def ket_xuat_chia(video, tt, ra, OW, OH, a, crf, chi_bo_loc=None):
    W, H = tt["w"], tt["h"]
    cam = doc_vung(a.vung_cam, W, H)
    game = doc_vung(a.vung_game, W, H) if a.vung_game else (0, 0, W, H)
    hc = chan(OH * a.phan_cam)
    hg = OH - hc
    loc_cam = phu_kin(OW, hc, cam, 0.5, "cat")
    loc_game = phu_kin(OW, hg, game, a.tam_x, a.kieu_game)
    tren, duoi = ("[c]", "[g]") if a.cam_vi_tri == "tren" else ("[g]", "[c]")
    fc = (f"[0:v]split[v1][v2];[v1]{loc_cam}[c];[v2]{loc_game}[g];"
          f"{tren}{duoi}vstack=2,setsar=1,format=yuv420p[v]")
    if chi_bo_loc:
        ghi_bo_loc(chi_bo_loc, OW, OH, fc)
        return {"vung_cam": cam, "vung_game": game, "cao_cam": hc, "cao_game": hg}
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video, "-filter_complex", fc, "-map", "[v]"]
    if tt["co_tieng"]:
        cmd += ["-map", "0:a:0"]
    chay(cmd + ffmpeg_ma_hoa(tt, ra, crf))
    return {"vung_cam": cam, "vung_game": game, "cao_cam": hc, "cao_game": hg}


def anh_xem_truoc(video, ra_anh, moc, hop=None, rong=360):
    """Ghép 6 khung (vẽ khung cắt đỏ nếu có hop[i]) thành 1 ảnh."""
    tam = tempfile.mkdtemp(prefix="xemkhung_")
    try:
        for i, t in enumerate(moc):
            vf = []
            if hop is not None:
                x, y, w, h = hop[i]
                vf.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=red@0.9:t=6")
            vf.append(f"scale={rong}:-2")
            chay(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                  "-vf", ",".join(vf), os.path.join(tam, f"k{i:02d}.png")])
        chay(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(tam, "k%02d.png"),
              "-vf", f"tile={min(6, len(moc))}x1:padding=6:color=white", "-frames:v", "1", ra_anh])
        C.ban_nho(ra_anh)
    finally:
        shutil.rmtree(tam, ignore_errors=True)


# ---------------------------------------------------------------- chính
def main():
    ap = argparse.ArgumentParser(description="Đổi khung ngang sang dọc có bám đối tượng")
    ap.add_argument("video")
    ap.add_argument("--ra", required=True, help="file .mp4 ra")
    ap.add_argument("--che-do", default="mat", choices=["mat", "chuyen-dong", "con-tro", "chia", "mo", "co-dinh"])
    ap.add_argument("--ti-le", default="9:16", choices=list(KICH_THUOC))
    ap.add_argument("--kt", help="kích thước ra, vd 1080x1920 (mặc định theo --ti-le)")
    ap.add_argument("--zoom", type=float, default=1.0, help="phóng thêm khi bám (con trỏ nên 1.4-2)")
    ap.add_argument("--kieu-camera", default="muot", choices=["muot", "co-dinh"],
                    help="muot: lia theo; co-dinh: mỗi cảnh một vị trí đứng yên")
    ap.add_argument("--vung-chet", type=float, help="đối tượng lệch quá bao nhiêu (tỉ lệ bề ngang nguồn) mới lia")
    ap.add_argument("--toc-do", type=float, default=0.45, help="tốc độ lia tối đa, bề ngang nguồn mỗi giây")
    ap.add_argument("--tam-x", type=float, default=0.5)
    ap.add_argument("--tam-y", type=float, default=0.5)
    ap.add_argument("--vung-cam", help="chia: vùng facecam x,y,w,h (tỉ lệ 0-1 hoặc pixel)")
    ap.add_argument("--vung-game", help="chia: vùng gameplay (mặc định cả khung)")
    ap.add_argument("--phan-cam", type=float, default=0.38, help="chia: phần chiều cao dành cho facecam")
    ap.add_argument("--cam-vi-tri", default="tren", choices=["tren", "duoi"])
    ap.add_argument("--kieu-game", default="cat", choices=["cat", "vua"], help="chia: cat lấp kín, vua giữ trọn + nền mờ")
    ap.add_argument("--fps-pt", type=float, default=6.0, help="số khung phân tích mỗi giây")
    ap.add_argument("--nguong-mat", type=float, default=0.6)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--chi-phan-tich", action="store_true", help="chỉ tính đường bám + ảnh xem trước, không kết xuất")
    ap.add_argument("--chi-bo-loc", action="store_true",
                    help="không mã hoá: ghi <ra>_bo_loc.json cho xuat_nen_tang.py --khung-file (màu, chữ, xuất một lượt)")
    a = ap.parse_args()

    can_co("ffmpeg"); can_co("ffprobe")
    if not os.path.exists(a.video):
        sys.exit("Không thấy video: " + a.video)
    tt = thong_tin(a.video)
    W, H = tt["w"], tt["h"]
    OW, OH = KICH_THUOC[a.ti_le]
    if a.kt:
        OW, OH = [int(v) for v in a.kt.lower().split("x")]
    goc_ra = os.path.splitext(a.ra)[0]
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)) or ".", exist_ok=True)
    bao = {"video": a.video, "nguon": [W, H], "ra": a.ra, "kt_ra": [OW, OH], "che_do": a.che_do, "ghi_chu": []}
    bl = goc_ra + "_bo_loc.json" if a.chi_bo_loc else None
    if bl:
        a.chi_phan_tich = False

    if a.che_do == "mo":
        if not a.chi_phan_tich:
            ket_xuat_mo(a.video, tt, a.ra, OW, OH, a.crf, bl)
    elif a.che_do == "chia":
        if not a.vung_cam:
            sys.exit("Chế độ chia cần --vung-cam x,y,w,h (xuất 1 khung, xem ảnh để lấy vị trí facecam).")
        if not a.chi_phan_tich:
            bao.update(ket_xuat_chia(a.video, tt, a.ra, OW, OH, a, a.crf, bl))
    else:
        asp = OW / OH
        if W / H > asp:
            cw, ch = H * asp, H
        else:
            cw, ch = W, W / asp
        z = max(1.0, a.zoom)
        cw, ch = chan(cw / z), chan(ch / z)
        cw, ch = min(cw, W - W % 2), min(ch, H - H % 2)
        bao["khung_cat"] = [cw, ch]
        if a.che_do == "co-dinh":
            t_pt = np.array([0.0, max(tt["dai"], 0.1)])
            cx = np.full(2, W * a.tam_x)
            cy = np.full(2, H * a.tam_y)
            cat = []
        else:
            ds, gc = phan_tich(a.video, tt, a.che_do, a.fps_pt, 480, a.nguong_mat)
            bao["ghi_chu"] += gc
            t_pt = np.array(ds["t"])
            cat = tim_cat(ds["cat"], a.fps_pt)
            bao["cat_canh"] = [round(float(t_pt[i]), 2) for i in cat]
            dung = a.che_do
            diem = None
            if a.che_do == "mat" and ds["mat"]:
                chon = chon_mat(ds["mat"], cw / W)
                ti_le = sum(1 for v in chon if v is not None) / len(chon)
                bao["ti_le_thay_mat"] = round(ti_le, 2)
                bao["bo_do_mat"] = ds.get("kieu_do_mat")
                if ti_le >= 0.15:
                    # đặt mặt ở khoảng 40% chiều cao khung cắt
                    diem = [None if v is None else (v[0], v[1] + (0.1 * ch / H)) for v in chon]
                else:
                    bao["ghi_chu"].append(f"Chỉ thấy mặt ở {ti_le:.0%} khung hình, chuyển sang bám chuyển động.")
            if diem is None and a.che_do == "mat":
                dung = "chuyen-dong"
            if diem is None:
                diem = [None if v is None else (v[0], v[1]) for v in ds["dong"]]
            bao["dung_thuc_te"] = dung
            day = lap_cho_trong(diem)
            if day is None:
                bao["ghi_chu"].append("Không thấy đối tượng nào để bám, cắt giữa khung.")
                day = [(a.tam_x, a.tam_y)] * len(t_pt)
            mx = np.array([v[0] for v in day]) * W
            my = np.array([v[1] for v in day]) * H
            vc = a.vung_chet if a.vung_chet is not None else {"mat": 0.05, "con-tro": 0.04}.get(dung, 0.08)
            toc = a.toc_do * (1.8 if dung == "con-tro" else 1.0)
            cx = lam_muot(mx, cat, a.fps_pt, vc * W, toc * W, a.kieu_camera)
            cy = lam_muot(my, cat, a.fps_pt, vc * H, toc * H, a.kieu_camera)
        xs = np.clip(cx - cw / 2, 0, W - cw)
        ys = np.clip(cy - ch / 2, 0, H - ch)
        bao["duong_bam"] = [[round(float(t), 2), int(x), int(y)] for t, x, y in
                            zip(t_pt[:: max(1, int(a.fps_pt // 2))], xs[:: max(1, int(a.fps_pt // 2))],
                                ys[:: max(1, int(a.fps_pt // 2))])]
        dai = tt["dai"] or float(t_pt[-1])
        moc = [dai * (i + 0.5) / 6 for i in range(6)]
        hop = [(int(np.interp(t, t_pt, xs)), int(np.interp(t, t_pt, ys)), cw, ch) for t in moc]
        anh_xem_truoc(a.video, goc_ra + "_khung_cat.jpg", moc, hop)
        bao["anh_khung_cat"] = goc_ra + "_khung_cat.jpg"
        if not a.chi_phan_tich:
            ket_xuat_bam(a.video, tt, a.ra, cw, ch, xs, ys, t_pt, OW, OH, a.crf, bl)

    if bl:
        bao["bo_loc"] = bl
    elif not a.chi_phan_tich:
        dai = tt["dai"] or 1
        anh_xem_truoc(a.ra, goc_ra + "_xem.jpg", [dai * (i + 0.5) / 6 for i in range(6)], None, 240)
        bao["anh_xem"] = goc_ra + "_xem.jpg"
    with open(goc_ra + "_doi_khung.json", "w", encoding="utf-8") as f:
        json.dump(bao, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in bao.items() if k != "duong_bam"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
