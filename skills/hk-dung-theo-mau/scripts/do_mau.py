#!/usr/bin/env python3
"""Đo kỹ một chỗ trong clip (clip mẫu để HỌC cách làm, hoặc footage của chính người dùng), ra số dùng được ngay cho hk-motion.

  python do_mau.py chuyen-dong mau.mp4 --tu 1.0 --den 1.8 --hop 400,820,300,120
      Bám một vật (chữ, logo, khung) đang bay vào. --hop = khung bao vật LÚC ĐÃ ĐỨNG YÊN ở mốc --den (x,y,rộng,cao
      theo pixel của video). Ra: vật đi từ đâu, bao lâu, có vượt rồi về không, easing gần nhất (tên dùng được trong
      motion.py) và đường cong bezier(x1,y1,x2,y2) khớp nhất, kèm gợi ý "vao" cho lớp.
  python do_mau.py co-chu mau.mp4 --t 1.2 --hop 80,300,920,200
      Đo chữ trong khung --hop: chiều cao nét chữ (px và % chiều cao khung), số dòng, màu chữ, màu nền quanh chữ,
      gợi ý "co" cho lớp chữ của motion.py cùng khổ khung.
  python do_mau.py mau-nen mau.mp4 --t 1.2 [--luoi 8x6]
      Đọc nền: màu từng ô lưới, nền phẳng, chuyển màu theo góc hay toả sáng từ tâm, gợi ý "nen" cho cảnh.
  python do_mau.py cat-anh clip.mp4 --tu 2 --den 4 --hop 100,100,400,200 --ra logo.png
      Tìm khung NÉT NHẤT trong khoảng thời gian rồi cắt vùng --hop ra ảnh PNG. Chỉ dùng cho tư liệu người dùng
      có quyền dùng (footage, logo của chính họ); không cắt logo, hình của clip mẫu người khác.
Thêm --ra-json file.json để ghi kết quả. Mọi lệnh cần ffmpeg/ffprobe + numpy.
Mẹo lấy --hop: chụp một khung (ffmpeg -ss 1.8 -i mau.mp4 -frames:v 1 k.png), Claude xem ảnh rồi ước toạ độ.
"""
import argparse, json, math, shutil, subprocess, sys

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Hỏi người dùng rồi cài: python -m pip install numpy (Windows: py -m pip install --user numpy)")
for _t in ("ffmpeg", "ffprobe"):
    if not shutil.which(_t):
        sys.exit("Không thấy ffmpeg/ffprobe. Hỏi người dùng rồi cài: Windows `winget install -e --id Gyan.FFmpeg` | "
                 "macOS `brew install ffmpeg` | Ubuntu `sudo apt install ffmpeg`.")


def probe(f):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate:format=duration", "-of", "json", f],
                                  capture_output=True, text=True).stdout)
    s = o["streams"][0]
    a, b = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(a) / float(b or 1), float(o["format"].get("duration", 0))


def doc(f, tu, den=None, rong=None, xam=True, so=1):
    """Đọc khung LIÊN TIẾP (đủ mọi khung, không bỏ) từ tu đến den; trả mảng (n, h, w[,3]) và fps."""
    W, H, fps, _ = probe(f)
    rong = rong or W
    cao = int(round(H * rong / W / 2)) * 2
    lenh = ["ffmpeg", "-v", "error", "-ss", "%.3f" % tu, "-i", f]
    lenh += (["-t", "%.3f" % (den - tu + 0.5 / fps)] if den is not None else ["-frames:v", str(so)])
    lenh += ["-vf", "scale=%d:%d" % (rong, cao), "-pix_fmt", "gray" if xam else "rgb24", "-f", "rawvideo", "-"]
    b = subprocess.run(lenh, capture_output=True).stdout
    k = rong * cao * (1 if xam else 3)
    n = len(b) // k
    if not n:
        sys.exit("Không đọc được khung nào ở %.2fs. Mốc thời gian có nằm trong clip không?" % tu)
    a = np.frombuffer(b[:n * k], np.uint8).reshape((n, cao, rong) if xam else (n, cao, rong, 3)).astype(np.float64)
    return a, fps, rong / W


def hop(s):
    v = [float(x) for x in s.replace(" ", "").split(",")]
    if len(v) != 4 or v[2] <= 2 or v[3] <= 2:
        sys.exit("--hop cần 4 số x,y,rộng,cao (pixel), vd 400,820,300,120")
    return v


def hexm(c):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, round(x)))) for x in c[:3])


# ---------- easing ----------
def _bz(x1, y1, x2, y2):
    s = np.linspace(0, 1, 400)
    bx = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s ** 2 * x2 + s ** 3
    by = 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3
    return lambda u: np.interp(u, bx, by)


def _back(u, k=1.70158):
    return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2


# tên trùng với bảng easing của motion.py (hk-motion)
EASING = {
    "linear": lambda u: u, "outQuad": lambda u: 1 - (1 - u) ** 2, "outCubic": lambda u: 1 - (1 - u) ** 3,
    "outQuart": lambda u: 1 - (1 - u) ** 4, "outQuint": lambda u: 1 - (1 - u) ** 5,
    "outExpo": lambda u: np.where(u >= 1, 1.0, 1 - 2.0 ** (-10 * u)), "outSine": lambda u: np.sin(u * np.pi / 2),
    "inOutSine": lambda u: -(np.cos(np.pi * u) - 1) / 2,
    "inOutQuad": lambda u: np.where(u < .5, 2 * u * u, 1 - (-2 * u + 2) ** 2 / 2),
    "inOutCubic": lambda u: np.where(u < .5, 4 * u ** 3, 1 - (-2 * u + 2) ** 3 / 2),
    "inQuad": lambda u: u * u, "inCubic": lambda u: u ** 3,
    "outBack": _back, "outBackNhe": lambda u: _back(u, 1.0),
    "muot": _bz(0.4, 0.0, 0.2, 1.0), "vut": _bz(0.7, 0.0, 0.2, 1.0), "ham": _bz(0.05, 0.7, 0.1, 1.0),
    "nhan-manh": _bz(0.2, 0.0, 0.0, 1.0), "nhan-manh-vao": _bz(0.05, 0.7, 0.1, 1.0), "chuan-vao": _bz(0.0, 0.0, 0.0, 1.0),
    "bieu-cam-vao": _bz(0.0, 0.0, 0.3, 1.0), "nay-nhe": _bz(0.5, 1.25, 0.75, 1.25),
}


def khop_bezier(u, p):
    """Tìm bezier(x1,y1,x2,y2) khớp đường tiến trình p(u) nhất: lưới thô rồi tinh chỉnh."""
    s = np.linspace(0, 1, 160)[None, :]
    a1 = 3 * (1 - s) ** 2 * s; a2 = 3 * (1 - s) * s ** 2; a3 = s ** 3

    def sai(C):
        bx = C[:, :1] * a1 + C[:, 2:3] * a2 + a3
        by = C[:, 1:2] * a1 + C[:, 3:4] * a2 + a3
        y = np.array([np.interp(u, bx[i], by[i]) for i in range(len(C))])
        return np.sqrt(np.mean((y - p[None, :]) ** 2, 1))

    g = np.array(np.meshgrid(np.linspace(0, 1, 11), np.linspace(-0.4, 1.6, 11), np.linspace(0, 1, 11),
                             np.linspace(0, 1.6, 9), indexing="ij")).reshape(4, -1).T
    e = sai(g)
    tot = g[np.argsort(e)[:6]]
    rng = np.random.default_rng(1)
    buoc = 0.06
    for _ in range(6):
        ung = np.concatenate([tot, (tot[:, None, :] + rng.normal(0, buoc, (len(tot), 40, 4))).reshape(-1, 4)])
        ung[:, 0] = ung[:, 0].clip(0, 1); ung[:, 2] = ung[:, 2].clip(0, 1)
        e = sai(ung)
        tot = ung[np.argsort(e)[:6]]
        buoc *= 0.6
    b = tot[0]
    return [round(float(v), 2) for v in b], float(sai(tot[:1])[0])


def khop_mo_hinh(T, kenh, w, fps, som_nhat=None):
    """Khớp mô hình: g(t) = A * (1 - E((t - t0) / d)) trên mọi kênh (dx, dy hoặc tỉ lệ...), tìm easing E, t0, d, A.
    Không cần thấy khung đầu (vật còn mờ): biên độ A được ước luôn. Trả (sai, tên, t0, d, A, {tên: sai})."""
    G = np.array(kenh)
    nen = float((w * (G ** 2)).sum()) + 1e-9
    buoc = 0.5 / fps
    t0s = np.arange(T[0] - 0.4 if som_nhat is None else som_nhat, T[-1], buoc)
    ds_ = np.arange(2 * buoc, T[-1] - T[0] + 0.4, buoc)
    t0g, dg = np.meshgrid(t0s, ds_, indexing="ij")
    t0g, dg = t0g.ravel(), dg.ravel()
    U = np.clip((T[None, :] - t0g[:, None]) / dg[:, None], 0, 1)
    tot, moi = None, {}
    for ten, f in EASING.items():
        Q = 1 - np.asarray(f(U), float).reshape(U.shape)
        mau_ = (w * Q * Q).sum(1) + 1e-9
        A = (G[:, None, :] * w * Q[None]).sum(2) / mau_[None]
        e = (w * (G[:, None, :] - A[:, :, None] * Q[None]) ** 2).sum((0, 2))
        e[(t0g + dg) > T[-1] + 1e-6] = np.inf  # phải vào xong trong khoảng đo
        i = int(np.argmin(e))
        sai = math.sqrt(e[i] / nen)
        moi[ten] = sai
        if tot is None or sai < tot[0]:
            tot = (sai, ten, float(t0g[i]), float(dg[i]), [float(v) for v in A[:, i]])
    return tot + (moi,)


# ---------- bám vật ----------
def tong_cua_so(a, h, w):
    s = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return s[h:, w:] - s[:-h, w:] - s[h:, :-w] + s[:-h, :-w]


def ncc(anh, mau):
    """Tương quan chuẩn hoá (NCC) của mẫu trên ảnh, nhanh bằng FFT. Trả (điểm, x, y) của chỗ khớp nhất."""
    h, w = mau.shape
    H, W = anh.shape
    if h >= H or w >= W:
        return -1.0, 0, 0
    m0 = mau - mau.mean()
    nm = math.sqrt(float((m0 ** 2).sum())) + 1e-9
    F = np.fft.rfft2(anh, (H + h, W + w))
    G = np.fft.rfft2(m0[::-1, ::-1], (H + h, W + w))
    c = np.fft.irfft2(F * G, (H + h, W + w))[h - 1:H, w - 1:W]
    s1 = tong_cua_so(anh, h, w); s2 = tong_cua_so(anh * anh, h, w)
    var = np.maximum(s2 - s1 * s1 / (h * w), 1e-6)
    r = c / (np.sqrt(var) * nm)
    r[var < 1e-2 * h * w] = -1
    i = int(np.argmax(r))
    y, x = divmod(i, r.shape[1])
    fx, fy = float(x), float(y)  # tinh dưới 1 pixel bằng parabol quanh đỉnh
    if 0 < x < r.shape[1] - 1:
        a_, b_, c_ = r[y, x - 1], r[y, x], r[y, x + 1]
        fx += 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_ - 1e-12) if a_ - 2 * b_ + c_ < 0 else 0
    if 0 < y < r.shape[0] - 1:
        a_, b_, c_ = r[y - 1, x], r[y, x], r[y + 1, x]
        fy += 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_ - 1e-12) if a_ - 2 * b_ + c_ < 0 else 0
    return float(r[y, x]), fx, fy


def co_gian(a, tl):
    h, w = a.shape
    nh, nw = max(2, int(round(h * tl))), max(2, int(round(w * tl)))
    yi = np.linspace(0, h - 1, nh); xi = np.linspace(0, w - 1, nw)
    y0 = np.floor(yi).astype(int); x0 = np.floor(xi).astype(int)
    y1 = np.minimum(y0 + 1, h - 1); x1 = np.minimum(x0 + 1, w - 1)
    fy = (yi - y0)[:, None]; fx = (xi - x0)[None, :]
    return (a[y0][:, x0] * (1 - fy) * (1 - fx) + a[y0][:, x1] * (1 - fy) * fx + a[y1][:, x0] * fy * (1 - fx) + a[y1][:, x1] * fy * fx)


def lenh_chuyen_dong(a):
    W, H, fps, _ = probe(a.video)
    F, fps, k = doc(a.video, a.tu, a.den, rong=min(W, 640))
    x, y, w, h = [v * k for v in hop(a.hop)]
    mau = F[-1][int(y):int(y + h), int(x):int(x + w)]
    if mau.std() < 3:
        sys.exit("Vùng --hop ở mốc --den gần như một màu: chọn lại khung bao quanh vật (chữ, logo) lúc nó đứng yên.")
    TL = np.geomspace(0.3, 1.6, 17)
    ds, tl_truoc = [], 1.0
    for i, f in enumerate(F):
        tl = tl_truoc
        d, xx, yy = ncc(f, mau if abs(tl - 1) < 1e-3 else co_gian(mau, tl))
        if d < 0.97:  # dò cỡ quanh cỡ khung trước (phóng to, thu nhỏ, nảy); khớp kém thì dò rộng
            thu = [1.0] + list(tl_truoc * np.geomspace(0.92, 1.08, 5)) + ([s for s in TL if abs(math.log(s / tl_truoc)) > 0.1] if d < 0.75 else [])
            for s in thu:
                if abs(s - tl_truoc) < 1e-3 or not 0.15 < s < 3:
                    continue
                d2, x2, y2 = ncc(f, mau if abs(s - 1) < 1e-3 else co_gian(mau, s))
                if d2 > d + 0.005:
                    d, xx, yy, tl = d2, x2, y2, float(s)
        cx, cy = (xx + mau.shape[1] * tl / 2) / k, (yy + mau.shape[0] * tl / 2) / k
        vung = f[int(yy):int(yy + mau.shape[0] * tl), int(xx):int(xx + mau.shape[1] * tl)]
        ds.append({"t": round(a.tu + i / fps, 3), "x": round(cx, 1), "y": round(cy, 1), "ti_le": round(tl, 3),
                   "khop": round(d, 2), "tuong_phan": round(float(vung.std()) if vung.size else 0.0, 1)})
        tl_truoc = tl
    cuoi = ds[-1]
    tin = [r for r in ds if r["khop"] > 0.6]
    if len(tin) < 3:
        sys.exit("Không bám được vật (khớp yếu ở hầu hết khung). Thu --hop sát quanh vật, hoặc rút ngắn khoảng --tu/--den.")
    T = np.array([r["t"] for r in ds])
    dx = np.array([r["x"] - cuoi["x"] for r in ds]); dy = np.array([r["y"] - cuoi["y"] for r in ds])
    dtl = np.array([r["ti_le"] for r in ds]); tp = np.array([r["tuong_phan"] for r in ds])
    wk = np.array([1.0 if r["khop"] > 0.6 else 0.0 for r in ds])
    xa = np.hypot(dx, dy)
    tl_lech = np.log(np.maximum(dtl, 1e-3))
    mo_lech = 1 - tp / max(tp[-1], 1e-6)
    diem = {"vi_tri": (xa * wk).max() / (W * 0.02), "ti_le": np.abs(tl_lech * wk).max() / 0.05, "do_mo": mo_lech.max() / 0.2}
    chinh = max(diem, key=diem.get)
    if diem[chinh] < 1:
        print("Vật gần như không đổi vị trí, cỡ hay độ rõ trong khoảng này. Chọn khoảng --tu/--den lúc vật đang vào.")
        kq = {"khung": ds, "ket_luan": "dung_yen"}
    else:
        kenh = {"vi_tri": [dx, dy], "ti_le": [tl_lech], "do_mo": [mo_lech]}[chinh]
        w = wk if chinh != "do_mo" else np.ones(len(ds))
        thay = np.where(w > 0)[0]
        # vật chưa thấy ở các khung đầu (đang mờ): không cho mô hình bắt đầu sớm hơn lúc thấy vật quá 1,5 khung
        som = T[thay[0]] - 1.5 / fps if len(thay) and thay[0] > 0 else None
        tot = khop_mo_hinh(T, kenh, w, fps, som)
        e_ten, ten, t0, d, A = tot[:5]
        u_all = (T - t0) / d
        trong = (u_all > 0) & (u_all < 1) & (w > 0)
        huong = np.array(A) / (np.linalg.norm(A) + 1e-9)
        g = sum(h * c for h, c in zip(huong, kenh))
        pp = np.concatenate([[0.0], 1 - g[trong] / (np.linalg.norm(A) + 1e-9), [1.0]])
        uu = np.concatenate([[0.0], u_all[trong], [1.0]])
        bz, sai_bz = khop_bezier(uu, pp) if trong.sum() >= 3 else ([0, 0, 0, 1], 9.0)
        goi_bz = not (e_ten <= 0.08 or e_ten <= sai_bz * 1.5)  # tên quen thuộc dễ đọc hơn, chỉ dùng bezier khi khớp hơn hẳn
        f = (_bz(*bz) if goi_bz else EASING[ten])(np.linspace(0, 1, 200))
        vuot = float(np.max(f) - 1)
        xep = sorted(((e, t_) for t_, e in tot[5].items()))
        kq = {"chinh": chinh, "bat_dau": round(t0, 3), "xong": round(t0 + d, 3), "dai": round(d, 3), "vuot_dich": round(max(vuot, 0), 3),
              "easing_gan_nhat": [{"ten": t_, "sai": round(e, 3)} for e, t_ in xep[:4]],
              "bezier": "bezier(%s)" % ",".join(str(v) for v in bz), "sai_bezier": round(sai_bz, 3), "khung": ds}
        goi_y = {"dai": round(d, 2), "easing": kq["bezier"] if goi_bz else ten}
        if chinh == "vi_tri":
            ddx, ddy = A
            if abs(ddy) >= abs(ddx):
                goi_y.update(kieu="truot-len" if ddy > 0 else "truot-xuong", khoang=round(abs(ddy)))
                huong_c = "từ dưới lên" if ddy > 0 else "từ trên xuống"
            else:
                goi_y.update(kieu="truot-trai" if ddx > 0 else "truot-phai", khoang=round(abs(ddx) / 1.4))
                huong_c = "từ phải sang trái" if ddx > 0 else "từ trái sang phải"
            mo_ta = "trượt %s %.0f px" % (huong_c, math.hypot(ddx, ddy))
        elif chinh == "ti_le":
            t_dau = math.exp(A[0])
            goi_y["kieu"] = "phong-to" if t_dau < 1 else "thu-nho"
            if vuot > 0.12:
                goi_y["kieu"] = "nay"
            mo_ta = "%s từ %.0f%% cỡ cuối" % ("phóng to" if t_dau < 1 else "thu nhỏ", t_dau * 100)
        else:
            goi_y["kieu"] = "mo"
            mo_ta = "hiện dần (độ rõ tăng)"
        kq["goi_y_vao"] = goi_y
        print("Vật %s, bắt đầu %.2fs, vào xong %.2fs (%.2f giây)%s." % (
            mo_ta, t0, t0 + d, d, (", vượt đích %.0f%% rồi về" % (vuot * 100)) if vuot > 0.03 else ""))
        print("Easing gần nhất: %s (sai %.3f); kế: %s. Đường cong khớp nhất: %s (sai %.3f)." % (
            ten, e_ten, ", ".join(t_ for _, t_ in xep[1:3]), kq["bezier"], sai_bz))
        print("Gợi ý cho lớp trong canh.json: \"vao\": %s" % json.dumps(goi_y, ensure_ascii=False))
        if len(tin) < len(ds) * 0.7:
            print("Lưu ý: %d/%d khung bám yếu (vật mờ, bị che hoặc biến dạng): xem lại vài khung trước khi dùng số." % (len(ds) - len(tin), len(ds)))
    return kq


# ---------- chữ ----------
def otsu(v):
    h, _ = np.histogram(v, 256, (0, 256))
    p = h / max(h.sum(), 1)
    w = np.cumsum(p); m = np.cumsum(p * np.arange(256)); mt = m[-1]
    s = (mt * w - m) ** 2 / np.maximum(w * (1 - w), 1e-9)
    return int(np.argmax(s))


def lenh_co_chu(a):
    W, H, _, _ = probe(a.video)
    F, _, _ = doc(a.video, a.t, xam=False)
    x, y, w, h = [int(round(v)) for v in hop(a.hop)]
    v = F[0][max(0, y):y + h, max(0, x):x + w]
    L = v @ np.array([0.299, 0.587, 0.114])
    t = otsu(L)
    sang = L > t
    vien = np.concatenate([sang[0], sang[-1], sang[:, 0], sang[:, -1]])
    chu = ~sang if vien.mean() > 0.5 else sang  # nền là phần chiếm viền hộp
    if chu.mean() < 0.005 or chu.mean() > 0.6:
        sys.exit("Không tách được chữ khỏi nền trong --hop (chữ quá mảnh, nền rối, hoặc hộp không chứa chữ).")
    hang = chu.mean(1) > 0.01
    dong, i = [], 0
    while i < len(hang):
        if hang[i]:
            j = i
            while j < len(hang) and hang[j]:
                j += 1
            if j - i >= 3:
                dong.append((i, j))
            i = j
        else:
            i += 1
    cot = np.where(chu.mean(0) > 0.01)[0]
    # dấu thanh, dấu mũ, chấm dưới tách thành mảnh mỏng: gộp vào dòng thân chữ gần nhất
    cao_max = max((b - a_ for a_, b in dong), default=0)
    than = [[a_, b] for a_, b in dong if b - a_ >= 0.4 * cao_max]
    for a_, b in dong:
        if b - a_ < 0.4 * cao_max and than:
            g = min(than, key=lambda d_: min(abs(a_ - d_[1]), abs(d_[0] - b)))
            g[0], g[1] = min(g[0], a_), max(g[1], b)
    dong = than
    # lõi = dải nét dày đặc của mỗi dòng (chữ hoa: thân chữ hoa; chữ thường: chiều cao chữ x, không kể nét lên/xuống, dấu)
    loi_, du = [], []
    for a_, b in dong:
        m = np.convolve(chu[a_:b].mean(1), np.ones(3) / 3, "same")
        k_ = np.where(m > 0.5 * np.percentile(m, 95))[0]
        if len(k_):
            loi_.append(k_[-1] - k_[0] + 1); du.append(b - a_)
    cao_loi = float(np.median(loi_)) if loi_ else 0.0
    cao_net = float(np.median(du)) if du else 0.0
    hoa = bool(loi_) and cao_loi / max(cao_net, 1) > 0.58
    mau_chu = np.median(v[chu], 0); mau_nen = np.median(v[~chu], 0)
    # BeVietnam Pro và đa số font tiêu đề: chữ hoa cao ~0,72 cỡ font, chữ x thường ~0,53 cỡ font
    co = cao_loi / (0.72 if hoa else 0.53)
    kq = {"chu_hoa": bool(hoa), "cao_than_chu_px": round(cao_loi, 1), "cao_net_px": round(cao_net, 1), "cao_net_phan_tram": round(100 * cao_net / H, 2), "so_dong": len(dong),
          "rong_chu_px": int(cot[-1] - cot[0] + 1) if len(cot) else 0, "mau_chu": hexm(mau_chu), "mau_nen": hexm(mau_nen),
          "khoang_dong_px": round(float(np.median(np.diff([a_ for a_, _ in dong]))), 1) if len(dong) > 1 else None,
          "goi_y_co": round(co), "goi_y_co_khung_chuan": round(co * 1920 / max(W, H)) if H > W else round(co * 1080 / min(W, H))}
    print("Chữ %s, thân chữ cao %.0f px (cả dấu và nét lên xuống %.0f px, %.1f%% chiều cao khung), %d dòng, chữ %s trên nền %s." % (
        "in hoa" if hoa else "thường", cao_loi, cao_net, kq["cao_net_phan_tram"], len(dong), kq["mau_chu"], kq["mau_nen"]))
    print("Gợi ý \"co\": %d với khung %dx%d (khung %s: %d). Font khác nhau lệch được 10-15%%: dựng thử rồi so." % (
        kq["goi_y_co"], W, H, "1080x1920" if H > W else "1920x1080", kq["goi_y_co_khung_chuan"]))
    return kq


# ---------- nền ----------
def lenh_mau_nen(a):
    W, H, _, _ = probe(a.video)
    F, _, _ = doc(a.video, a.t, xam=False, rong=min(W, 320))
    f = F[0]
    c, r = [int(v) for v in a.luoi.lower().split("x")]
    h, w = f.shape[0] // r, f.shape[1] // c
    o = np.array([[np.median(f[j * h:(j + 1) * h, i * w:(i + 1) * w].reshape(-1, 3), 0) for i in range(c)] for j in range(r)])
    Lm = o @ np.array([0.299, 0.587, 0.114])
    yy, xx = np.mgrid[0:r, 0:c]
    X = (xx + 0.5) / c - 0.5; Y = ((yy + 0.5) / r - 0.5) * (H / W)
    tong = float(((Lm - Lm.mean()) ** 2).sum()) + 1e-9
    A = np.stack([X.ravel(), Y.ravel(), np.ones(X.size)], 1)
    k1, *_ = np.linalg.lstsq(A, Lm.ravel(), rcond=None)
    r2_thang = 1 - float(((A @ k1 - Lm.ravel()) ** 2).sum()) / tong
    tot = None
    for cx in np.linspace(-0.3, 0.3, 7):
        for cy in np.linspace(-0.3 * H / W, 0.3 * H / W, 7):
            R = np.hypot(X - cx, Y - cy).ravel()
            B = np.stack([R, np.ones(R.size)], 1)
            k2, *_ = np.linalg.lstsq(B, Lm.ravel(), rcond=None)
            e = 1 - float(((B @ k2 - Lm.ravel()) ** 2).sum()) / tong
            if tot is None or e > tot[0]:
                tot = (e, cx, cy, k2)
    r2_tron, cx, cy, k2 = tot
    lech = float(Lm.max() - Lm.min())
    kq = {"luoi": [[hexm(o[j, i]) for i in range(c)] for j in range(r)], "do_chenh_sang": round(lech, 1)}
    if lech < 12:
        kq["kieu"] = "phang"; kq["goi_y_nen"] = hexm(np.median(o.reshape(-1, 3), 0))
        mo_ta = "nền gần như phẳng một màu %s" % kq["goi_y_nen"]
    elif r2_tron > r2_thang + 0.05 and k2[0] < 0:
        tam = [round(cx + 0.5, 2), round(cy * W / H + 0.5, 2)]
        gi = o[min(r - 1, int(tam[1] * r)), min(c - 1, int(tam[0] * c))]
        ria = o[np.unravel_index(int(np.argmin(Lm)), Lm.shape)]
        kq["kieu"] = "toa_sang"; kq["goi_y_nen"] = {"toa_sang": [hexm(gi), hexm(ria)], "tam": tam}
        mo_ta = "toả sáng từ tâm (%.2f, %.2f), giữa %s ra rìa %s" % (tam[0], tam[1], hexm(gi), hexm(ria))
    else:
        # góc theo quy ước của motion.py (như CSS): 0° = hướng lên, 90° = sang phải; màu đầu ở phía tối
        goc = (math.degrees(math.atan2(k1[0], -k1[1])) + 360) % 360
        d = np.array([math.sin(math.radians(goc)), -math.cos(math.radians(goc))])
        chieu = X * d[0] + Y * d[1]
        toi, sang_ = o[np.unravel_index(int(np.argmin(chieu)), chieu.shape)], o[np.unravel_index(int(np.argmax(chieu)), chieu.shape)]
        kq["kieu"] = "chuyen_mau"; kq["goi_y_nen"] = {"chuyen_mau": [hexm(toi), hexm(sang_)], "goc": round(goc)}
        mo_ta = "chuyển màu theo góc %d° (từ %s sang %s)" % (round(goc), hexm(toi), hexm(sang_))
    kq["khop"] = {"thang": round(r2_thang, 2), "toa": round(r2_tron, 2)}
    print("Nền: %s. Gợi ý \"nen\" cho cảnh: %s" % (mo_ta, json.dumps(kq["goi_y_nen"], ensure_ascii=False)))
    if max(r2_thang, r2_tron) < 0.6 and lech >= 12:
        print("Lưu ý: nền có nhiều chi tiết (ảnh, hoạ tiết), gợi ý chỉ là màu chủ đạo; xem ảnh để chắc.")
    return kq


# ---------- cắt ảnh nét nhất ----------
def lenh_cat_anh(a):
    W, H, _, _ = probe(a.video)
    x, y, w, h = [int(round(v)) for v in hop(a.hop)]
    F, fps, _ = doc(a.video, a.tu, a.den)
    if len(F) > 300:
        F = F[:: len(F) // 300 + 1]
    vung = F[:, max(0, y):y + h, max(0, x):x + w]
    lap = (vung[:, 1:-1, 1:-1] * 4 - vung[:, :-2, 1:-1] - vung[:, 2:, 1:-1] - vung[:, 1:-1, :-2] - vung[:, 1:-1, 2:])
    net = lap.reshape(len(F), -1).var(1)
    i = int(np.argmax(net))
    t = a.tu + i * (a.den - a.tu) / max(len(F) - 1, 1)
    ra = a.ra or "cat_anh.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % t, "-i", a.video, "-frames:v", "1",
                    "-vf", "crop=%d:%d:%d:%d" % (min(w, W - x), min(h, H - y), x, y), ra], check=True)
    print("Khung nét nhất ở %.2fs (độ nét %.0f, trung bình %.0f). Đã cắt %dx%d ra %s" % (t, net[i], net.mean(), w, h, ra))
    print("Cần tách nền (logo trên nền màu): dùng skill hk-vfx-ghep hoặc hk-hinh-anh.")
    return {"t": round(t, 3), "do_net": round(float(net[i]), 1), "ra": ra}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="lenh", required=True)
    p = sp.add_parser("chuyen-dong"); p.add_argument("video"); p.add_argument("--tu", type=float, required=True)
    p.add_argument("--den", type=float, required=True); p.add_argument("--hop", required=True)
    p = sp.add_parser("co-chu"); p.add_argument("video"); p.add_argument("--t", type=float, required=True); p.add_argument("--hop", required=True)
    p = sp.add_parser("mau-nen"); p.add_argument("video"); p.add_argument("--t", type=float, required=True); p.add_argument("--luoi", default="8x6")
    p = sp.add_parser("cat-anh"); p.add_argument("video"); p.add_argument("--tu", type=float, required=True)
    p.add_argument("--den", type=float, required=True); p.add_argument("--hop", required=True); p.add_argument("--ra")
    for q in sp.choices.values():
        q.add_argument("--ra-json")
    a = ap.parse_args()
    if getattr(a, "den", None) is not None and a.den <= a.tu:
        sys.exit("--den phải lớn hơn --tu")
    kq = {"chuyen-dong": lenh_chuyen_dong, "co-chu": lenh_co_chu, "mau-nen": lenh_mau_nen, "cat-anh": lenh_cat_anh}[a.lenh](a)
    if a.ra_json:
        with open(a.ra_json, "w", encoding="utf-8") as fh:
            json.dump(kq, fh, ensure_ascii=False, indent=1)
        print("Đã ghi", a.ra_json)


if __name__ == "__main__":
    main()
