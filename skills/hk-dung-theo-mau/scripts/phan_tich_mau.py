#!/usr/bin/env python3
"""Đọc một clip mẫu (clip đang hot người dùng muốn bắt chước) thành một file CÔNG THỨC dựng:
nhịp cắt (độ dài từng shot, mật độ cắt đầu/giữa/cuối), chuyển cảnh (cắt thẳng, chớp trắng, chớp đen, hoà tan),
zoom/rung trong shot, cắt trúng beat hay không, BPM, loudness, tông màu; kèm ảnh lưới mỗi shot một khung
để Claude XEM và tự điền phần chữ/phụ đề (vị trí, kiểu, màu, chữ hoa...).

Cần ffmpeg/ffprobe + numpy.
  python phan_tich_mau.py mau.mp4 --ra cong_thuc.json
  python phan_tich_mau.py mau.mp4 --ra cong_thuc.json --nguong 0.35 --anh-luoi mau_luoi.jpg
Đầu ra:
  cong_thuc.json             công thức (sửa tay được) — đưa cho ap_mau.py
  <ten>_khung/               khung mẫu mỗi shot (dùng để khớp màu)
  <ten>_luoi.jpg             ảnh lưới: mỗi ô một shot, có số thứ tự và mốc giây
Giới hạn: không đọc được chữ trong video (Claude đọc bằng mắt từ ảnh lưới); không tách được nhạc khỏi lời.
"""
import argparse, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Hỏi người dùng rồi cài: python -m pip install numpy (Windows: py -m pip install --user numpy)")
for _t in ("ffmpeg", "ffprobe"):
    if not shutil.which(_t):
        sys.exit("Không thấy ffmpeg/ffprobe. Hỏi người dùng rồi cài: Windows `winget install -e --id Gyan.FFmpeg` | "
                 "macOS `brew install ffmpeg` | Ubuntu `sudo apt install ffmpeg`.")

PW, PH = 96, 54  # khung thu nhỏ để phân tích
# những gì của mẫu ap_mau.py làm theo; bỏ khỏi giu_va_thay.giu để tắt từng mục
GIU_MAC_DINH = ("nhip_cat", "cat_theo_beat", "chuyen_canh", "zoom_rung", "tong_mau", "loudness", "kieu_chu")


def probe(f):
    i = C.thong_tin(f)
    return i["rong"], i["cao"], i["fps"], i["dai"], i["co_tieng"]


def doc_khung(f, fps, w=PW, h=PH, mau=False):
    """Đọc mọi khung (đã thu nhỏ) -> mảng (N,h,w) xám hoặc (N,h,w,3) màu, giá trị 0-1."""
    kenh = 3 if mau else 1
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={fps},scale={w}:{h}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24" if mau else "gray", "-"], capture_output=True).stdout
    n = len(raw) // (w * h * kenh)
    a = np.frombuffer(raw[:n * w * h * kenh], np.uint8).astype(np.float32) / 255.0
    return a.reshape((n, h, w, kenh) if mau else (n, h, w))


def tim_cat(g, fps, nguong):
    """Điểm cắt + chớp trắng/đen + hoà tan. g: (N,h,w) xám."""
    n = len(g)
    if n < 3:
        return [], []
    sang = g.mean(axis=(1, 2))
    # khác biệt histogram giữa hai khung liên tiếp (ít nhạy với chuyển động hơn trừ điểm ảnh)
    hist = np.stack([np.histogram(x, bins=32, range=(0, 1))[0] for x in g]).astype(np.float32) / (PW * PH)
    dh = np.concatenate([[0], 0.5 * np.abs(np.diff(hist, axis=0)).sum(1)])
    dp = np.concatenate([[0], np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))])
    diem = 0.6 * dh + 0.4 * np.clip(dp * 4, 0, 1)
    nen = np.convolve(diem, np.ones(9) / 9, mode="same")
    cat, su_kien = [], []
    i = 1
    toi_thieu = max(2, int(0.12 * fps))
    while i < n:
        # chớp trắng/đen: vài khung sáng (tối) hẳn rồi quay lại
        if sang[i] > 0.85 and sang[i - 1] < 0.75:
            j = i
            while j < n and sang[j] > 0.8 and j - i < int(0.5 * fps):
                j += 1
            su_kien.append({"t": round(i / fps, 3), "loai": "chop-trang", "dai": round((j - i) / fps, 3)})
            cat.append(i); i = j + toi_thieu; continue
        if sang[i] < 0.06 and sang[i - 1] > 0.15 and g[i].max() < 0.15:
            j = i
            while j < n and sang[j] < 0.08 and g[j].max() < 0.15 and j - i < int(0.8 * fps):
                j += 1
            # chỉ tính là chớp/qua đen khi đen trơn và ngắn rồi sáng lại; cảnh tối dài là một shot thường
            if j < n and sang[j] > 0.12 and j - i < int(0.8 * fps):
                su_kien.append({"t": round(i / fps, 3), "loai": "chop-den", "dai": round((j - i) / fps, 3)})
                cat.append(i); i = j + toi_thieu; continue
        if diem[i] > max(nguong, nen[i] * 2.5) and diem[i] >= diem[i - 1] and (i + 1 >= n or diem[i] >= diem[i + 1]):
            if not cat or i - cat[-1] >= toi_thieu:
                cat.append(i)
        i += 1
    # hoà tan: chuỗi 6-30 khung khác biệt vừa phải liên tục, không có cắt -> đánh dấu
    i = 0
    while i < n:
        if 0.05 < diem[i] < nguong and dp[i] > 0.01:
            j = i
            while j < n and 0.04 < diem[j] < nguong:
                j += 1
            if int(0.2 * fps) <= j - i <= int(1.2 * fps) and abs(sang[j - 1] - sang[i]) > 0.02 and \
                    not any(i <= c <= j for c in cat):
                # hai đầu khác hẳn nhau nhưng giữa đổi đều -> hoà tan
                if np.abs(g[min(j, n - 1)] - g[max(i - 1, 0)]).mean() > 0.12:
                    giua = (i + j) // 2
                    cat.append(giua)
                    su_kien.append({"t": round(giua / fps, 3), "loai": "hoa-tan", "dai": round((j - i) / fps, 3)})
            i = j + 1
        else:
            i += 1
    return sorted(set(cat)), su_kien


def uoc_zoom(a, b):
    """b có phải là a phóng to (zoom in) hay thu nhỏ? Trả hệ số (>1 zoom in) và mức cải thiện."""
    h, w = a.shape
    def phong(x, s):  # cắt giữa 1/s rồi kéo về kích thước cũ (lân cận gần)
        ch, cw = max(4, int(h / s)), max(4, int(w / s))
        y0, x0 = (h - ch) // 2, (w - cw) // 2
        c = x[y0:y0 + ch, x0:x0 + cw]
        yi = (np.arange(h) * ch / h).astype(int); xi = (np.arange(w) * cw / w).astype(int)
        return c[yi][:, xi]
    goc = np.abs(a - b).mean()
    tot, s_tot = goc, 1.0
    for s in np.arange(1.05, 1.61, 0.05):
        e_in = np.abs(phong(a, s) - b).mean()   # cuối = đầu phóng to
        e_out = np.abs(phong(b, s) - a).mean()  # đầu = cuối phóng to -> zoom out
        if e_in < tot: tot, s_tot = e_in, float(s)
        if e_out < tot: tot, s_tot = e_out, float(1 / s)
    return s_tot, (goc - tot) / (goc + 1e-6)


def rung(g):
    """Độ rung: trung bình dịch chuyển toàn khung giữa các khung liên tiếp (pha tương quan), tính theo % khung."""
    if len(g) < 3:
        return 0.0
    dd = []
    for i in range(1, min(len(g), 90)):
        A, B = np.fft.fft2(g[i - 1]), np.fft.fft2(g[i])
        R = A * np.conj(B); R /= np.abs(R) + 1e-9
        r = np.abs(np.fft.ifft2(R))
        y, x = np.unravel_index(np.argmax(r), r.shape)
        y = y - PH if y > PH // 2 else y; x = x - PW if x > PW // 2 else x
        dd.append((x, y))
    dd = np.array(dd, float)
    if len(dd) < 2:
        return 0.0
    # rung = dao động đổi chiều nhanh (khác pan đều): độ lệch chuẩn của thay đổi dịch chuyển
    return float(np.abs(np.diff(dd, axis=0)).mean() / PW * 100)


def beat(f, dau=0.0):
    sr = 22050
    y = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True).stdout
    y = np.frombuffer(y, np.float32)
    if len(y) < sr:
        return None, []
    n, hop = 1024, 512
    so = 1 + (len(y) - n) // hop
    win = np.hanning(n).astype(np.float32)
    S = np.log1p(np.abs(np.fft.rfft(np.stack([y[i * hop:i * hop + n] * win for i in range(so)]), axis=1)))
    flux = np.concatenate([[0], np.maximum(0, np.diff(S, axis=0)).sum(1)])
    nen = np.convolve(flux, np.ones(16) / 16, mode="same")
    tg, tt = [], int(0.18 * sr / hop)
    for i in range(1, len(flux) - 1):
        if flux[i] > nen[i] * 1.3 and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1] and (not tg or i - tg[-1] >= tt):
            tg.append(i)
    moc = [round(i * hop / sr, 3) for i in tg]
    bpm = None
    if len(moc) > 4:
        kc = np.diff(moc); kc = kc[(kc > 0.25) & (kc < 1.5)]
        if len(kc):
            bpm = round(60 / float(np.median(kc)), 1)
    return bpm, moc


loudness = C.do_lufs


def nhan_khung(w, h):
    r = w / h
    for ten, v in (("9:16", 9 / 16), ("4:5", 0.8), ("1:1", 1.0), ("16:9", 16 / 9), ("21:9", 21 / 9)):
        if abs(r - v) / v < 0.04:
            return ten
    return f"{w}:{h}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mau")
    ap.add_argument("--ra", default="cong_thuc.json")
    ap.add_argument("--nguong", type=float, default=0.30, help="ngưỡng phát hiện cắt (thấp hơn = nhạy hơn)")
    ap.add_argument("--fps-phan-tich", type=float, default=0, help="mặc định = fps clip, tối đa 30")
    ap.add_argument("--anh-luoi")
    a = ap.parse_args()
    W, H, fps_goc, dai, co_tieng = probe(a.mau)
    fps = a.fps_phan_tich or min(30.0, round(fps_goc, 3))
    print(f"Clip mẫu {W}x{H} ({nhan_khung(W, H)}), {fps_goc:.2f} fps, {dai:.2f}s — đang đọc khung...")
    g = doc_khung(a.mau, fps)
    c = doc_khung(a.mau, fps, mau=True)
    n = len(g)
    dai = min(dai, n / fps)
    cat, su_kien = tim_cat(g, fps, a.nguong)
    bien = [0] + cat + [n]
    shot = []
    goc_ra = os.path.splitext(os.path.abspath(a.ra))[0]
    thu_muc_khung = goc_ra + "_khung"
    os.makedirs(thu_muc_khung, exist_ok=True)
    for k in range(len(bien) - 1):
        s, e = bien[k], bien[k + 1]
        if e - s < 1:
            continue
        # bỏ phần khung chớp ở đầu shot khi đo
        s2 = s
        while s2 < e - 1 and (g[s2].mean() > 0.85 or g[s2].mean() < 0.06):
            s2 += 1
        z, tot = uoc_zoom(g[s2], g[e - 1]) if e - s2 >= int(0.3 * fps) else (1.0, 0.0)
        cc = c[s2:e]
        r_, g_, b_ = cc[..., 0].mean(), cc[..., 1].mean(), cc[..., 2].mean()
        mx, mn = cc.max(-1), cc.min(-1)
        bh = float(((mx - mn) / (mx + 1e-6)).mean())
        sh = {"so": len(shot) + 1, "bat_dau": round(s / fps, 3), "dai": round((e - s) / fps, 3),
              "zoom": round(z, 2) if tot > 0.15 and abs(z - 1) > 0.04 else 1.0,
              "rung": round(rung(g[s2:e]), 2), "chuyen_dong": round(float(np.abs(np.diff(g[s2:e], axis=0)).mean()) * 100, 2) if e - s2 > 1 else 0,
              "sang": round(float(g[s2:e].mean()), 3), "bao_hoa": round(bh, 3), "rgb": [round(float(x), 3) for x in (r_, g_, b_)]}
        shot.append(sh)
        giua = (s2 + e) / 2 / fps
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{giua:.3f}", "-i", a.mau, "-frames:v", "1",
                        "-vf", "scale=480:-2", os.path.join(thu_muc_khung, f"shot{sh['so']:03d}.jpg")])
    dais = np.array([s["dai"] for s in shot]) if shot else np.array([dai])
    def mat_do(t0, t1):
        so = sum(1 for s in shot[1:] if t0 <= s["bat_dau"] < t1)
        return round(so / max(0.5, t1 - t0) * 10, 2)  # số lần cắt / 10 giây
    bpm, moc = beat(a.mau) if co_tieng else (None, [])
    trung = None
    if moc and len(shot) > 1:
        cat_t = [s["bat_dau"] for s in shot[1:]]
        arr = np.array(moc)
        trung = round(float(np.mean([np.min(np.abs(arr - t)) <= 0.07 for t in cat_t])), 2)
    allc = c.reshape(-1, 3)
    luma = 0.2126 * allc[:, 0] + 0.7152 * allc[:, 1] + 0.0722 * allc[:, 2]
    mx, mn = allc.max(1), allc.min(1)
    ct = {
        "_huong_dan": "Sửa tay được. ap_mau.py đọc file này. Phần 'chu' Claude điền sau khi xem ảnh lưới.",
        "nguon_mau": os.path.basename(a.mau),
        "khung": nhan_khung(W, H), "kt": f"{W}x{H}", "fps": round(fps_goc, 3), "dai": round(dai, 3),
        "nhip": {
            "so_shot": len(shot), "dai_tb": round(float(dais.mean()), 3), "dai_trung_vi": round(float(np.median(dais)), 3),
            "dai_ngan_nhat": round(float(dais.min()), 3), "dai_dai_nhat": round(float(dais.max()), 3),
            "ti_le_do_dai": [round(s["dai"] / dai, 4) for s in shot],
            "cat_moi_10s": {"3s_dau": mat_do(0, min(3, dai)), "giua": mat_do(min(3, dai), max(3, dai * 0.8)),
                            "cuoi": mat_do(max(3, dai * 0.8), dai)},
            "cat_trung_beat": trung,
        },
        "chuyen_canh": {"chop_trang": sum(1 for x in su_kien if x["loai"] == "chop-trang"),
                        "chop_den": sum(1 for x in su_kien if x["loai"] == "chop-den"),
                        "hoa_tan": sum(1 for x in su_kien if x["loai"] == "hoa-tan"),
                        "chi_tiet": su_kien},
        "chuyen_dong": {"so_shot_zoom_vao": sum(1 for s in shot if s["zoom"] > 1),
                        "so_shot_zoom_ra": sum(1 for s in shot if s["zoom"] < 1),
                        "so_shot_rung": sum(1 for s in shot if s["rung"] > 0.6)},
        "am_thanh": {"co_tieng": co_tieng, "bpm_uoc": bpm, "lufs": loudness(a.mau) if co_tieng else None,
                     "so_beat": len(moc)},
        "mau_sac": {"sang_tb": round(float(luma.mean()), 3), "tuong_phan": round(float(luma.std()), 3),
                    "bao_hoa_tb": round(float(((mx - mn) / (mx + 1e-6)).mean()), 3),
                    "rgb_tb": [round(float(x), 3) for x in allc.mean(0)],
                    "am_lanh": round(float(allc[:, 0].mean() - allc[:, 2].mean()), 3),
                    "khung_mau": os.path.relpath(thu_muc_khung, os.path.dirname(os.path.abspath(a.ra)))},
        "chu": {"_huong_dan": "Claude xem ảnh lưới rồi điền: có phụ đề theo lời không, kiểu (thuong/karaoke/nay/"
                "tung-chu/hop-nen/nhan-tu-khoa/go-chu), vị trí (tren/giua/duoi), in hoa, màu chữ/màu nhấn, hook chữ 3s đầu.",
                "phu_de": None, "kieu": None, "vi_tri": None, "in_hoa": None, "mau": None, "mau_nhan": None,
                "hook_chu": None},
        "giu_va_thay": {
            "_huong_dan": "Bảng giữ và thay. 'giu': những gì của mẫu được giữ khi áp (bỏ mục nào khỏi list thì ap_mau.py không "
                          "làm theo mục đó). 'thay' luôn là đồ của người dùng (bản quyền). Claude điền 'vi_sao' (mẫu hay ở chỗ "
                          "nào) và 'can_soat' (soát gì trên bản dựng) sau khi xem ảnh lưới và tờ phân cảnh.",
            "giu": list(GIU_MAC_DINH),
            "thay": ["hinh", "nhac", "chu", "logo", "giong"],
            "vi_sao": {},
            "can_soat": ["hook 3 giây đầu đủ mạnh như mẫu", "nhịp cắt dày ở đoạn mẫu cắt dày",
                         "điểm cắt trúng beat nhạc mới (nếu mẫu cắt theo beat)", "màu bản dựng gần tông mẫu nhưng không bết da"],
        },
        "shot": shot,
    }
    for sh in shot:  # ô trống cho tờ phân cảnh (phan_canh.py): Claude điền sau khi xem khung từng shot
        may = []
        if sh["zoom"] > 1:
            may.append("đẩy vào (ước)")
        elif sh["zoom"] < 1:
            may.append("kéo ra (ước)")
        if sh["rung"] > 0.6:
            may.append("rung tay (ước)")
        sh["phan_canh"] = {"co_canh": None, "may": ", ".join(may) or None, "vi_sao_cat": None, "vai_tro": None}
    with open(a.ra, "w", encoding="utf-8") as fo:
        json.dump(ct, fo, ensure_ascii=False, indent=1)
    # ảnh lưới: mỗi ô một shot, ghi số + mốc
    luoi = a.anh_luoi or goc_ra + "_luoi.jpg"
    cot = 6 if len(shot) > 12 else 4
    hang = max(1, -(-len(shot) // cot))
    if shot:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-start_number", "1", "-i",
                        os.path.join(thu_muc_khung, "shot%03d.jpg"), "-vf",
                        f"scale=320:-2,pad=iw+8:ih+8:4:4:black,tile={cot}x{hang}", "-frames:v", "1", luoi])
        C.ban_nho(luoi)
    n_cat = len(shot) - 1
    print(f"-> {a.ra}: {len(shot)} shot, dài TB {ct['nhip']['dai_tb']}s, cắt/10s (3s đầu {ct['nhip']['cat_moi_10s']['3s_dau']}, "
          f"giữa {ct['nhip']['cat_moi_10s']['giua']}, cuối {ct['nhip']['cat_moi_10s']['cuoi']}), "
          f"cắt trúng beat {trung}, BPM ~{bpm}, chớp trắng {ct['chuyen_canh']['chop_trang']}, "
          f"zoom vào {ct['chuyen_dong']['so_shot_zoom_vao']}, rung {ct['chuyen_dong']['so_shot_rung']}")
    print(f"   ảnh lưới (xem để điền phần chữ): {luoi} | khung mẫu: {thu_muc_khung}")
    if n_cat == 0:
        print("!! Không thấy điểm cắt nào: clip một shot, hoặc thử --nguong 0.2")


if __name__ == "__main__":
    main()
