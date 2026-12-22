# -*- coding: utf-8 -*-
"""motion_chuyen.py: Chuyển cảnh, hiệu ứng khung hình, âm thanh tự tạo (vút, bóp, đập).

Một phần của máy dựng motion (hk-motion). Chạy bằng motion.py; các phần nạp nối tiếp nhau:
motion_nen -> motion_chu -> motion_lop -> motion_khoi -> motion_chuyen -> motion_dung -> motion_mau -> motion.py
"""
from motion_khoi import *  # noqa: F401,F403

# ----------------------------------------------------------------------------- chuyển cảnh

CHUYEN = ("cat", "mo", "mo-den", "chop-trang", "truot-trai", "truot-phai", "truot-len", "truot-xuong",
          "quet-trai", "quet-phai", "quet-len", "quet-xuong", "zoom-vao", "zoom-ra", "tron", "xoay", "mo-nhoe", "cheo", "rem",
          "khoi-vuong", "quet-mau", "cua", "glitch", "luma")
CHUYEN_DONG = ("truot", "quet", "zoom", "xoay", "cheo", "rem", "quet-mau", "cua")  # có tiếng vút


def dich_khung(a, dx, dy):
    """Dịch mảng ảnh (H,W,3) đi dx, dy pixel nguyên; phần trống = 0."""
    H, W = a.shape[:2]
    out = np.zeros_like(a)
    xs0, xd0 = max(0, -dx), max(0, dx)
    ys0, yd0 = max(0, -dy), max(0, dy)
    w, h = W - abs(dx), H - abs(dy)
    if w > 0 and h > 0:
        out[yd0:yd0 + h, xd0:xd0 + w] = a[ys0:ys0 + h, xs0:xs0 + w]
    return out


def nhoe_huong(a, k, truc):
    """Nhoè chuyển động một chiều (box blur đúng bằng tổng tích luỹ, không bị bóng lặp)."""
    if k < 2:
        return a
    r = k // 2
    pad = [(0, 0)] * 3
    pad[truc] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis=truc, dtype=np.float32)
    n = a.shape[truc]
    hi = [slice(None)] * 3
    lo = [slice(None)] * 3
    hi[truc] = slice(2 * r + 1, 2 * r + 1 + n)
    lo[truc] = slice(0, n)
    return (c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)


def ghep_chuyen(A, B, kieu, p, toc, cb=None):
    """A, B: float32 (H,W,3). p: 0..1 đã qua easing. toc: tốc độ (phần khung / khung hình) để làm nhoè quét.
    cb: tham số thêm của chuyển cảnh (màu, số ô, góc...)."""
    cb = cb or {}
    H, W = A.shape[:2]
    if kieu == "mo":
        return A * (1 - p) + B * p
    if kieu in ("mo-den", "chop-trang"):
        nen = 0.0 if kieu == "mo-den" else 255.0
        w = 1 - abs(2 * p - 1)
        w = w ** (0.6 if kieu == "chop-trang" else 1.0)
        X = A if p < 0.5 else B
        return X * (1 - w) + nen * w
    if (kieu.startswith("truot-") or kieu.startswith("quet-")) and kieu != "quet-mau":
        huong = kieu.split("-")[1]
        vx, vy = {"trai": (-1, 0), "phai": (1, 0), "len": (0, -1), "xuong": (0, 1)}[huong]
        dA = (int(round(vx * p * W)), int(round(vy * p * H)))
        dB = (int(round(vx * (p - 1) * W)), int(round(vy * (p - 1) * H)))
        out = dich_khung(A, *dA) + dich_khung(B, *dB)
        if kieu.startswith("quet-") and toc > 0.01:
            out = nhoe_huong(out, int(toc * (W if vx else H) * 0.9), 1 if vx else 0)
        return out
    if kieu == "zoom-vao":
        def phong(X, s):
            im = Image.fromarray(np.clip(X, 0, 255).astype(np.uint8))
            w2, h2 = W / s, H / s
            return np.asarray(im.resize((W, H), RS.BILINEAR, box=((W - w2) / 2, (H - h2) / 2, (W + w2) / 2, (H + h2) / 2)), np.float32)
        a = phong(A, 1 + 0.6 * p)              # cảnh cũ lao tới
        b = phong(B, 1.3 - 0.3 * p) if p < 0.999 else B  # cảnh mới từ gần lùi về đúng khung
        return a * (1 - p) + b * p
    if kieu == "tron":
        yy, xx = np.ogrid[0:H, 0:W]
        r = p * math.hypot(W, H) / 2
        mem = max(6.0, W * 0.01)
        m = np.clip((r - np.hypot(xx - W / 2, yy - H / 2)) / mem + 0.5, 0, 1)[..., None].astype(np.float32)
        return A * (1 - m) + B * m
    if kieu == "zoom-ra":
        def phong(X, sc):
            im = Image.fromarray(np.clip(X, 0, 255).astype(np.uint8))
            w2, h2 = W / sc, H / sc
            return np.asarray(im.resize((W, H), RS.BILINEAR, box=((W - w2) / 2, (H - h2) / 2, (W + w2) / 2, (H + h2) / 2)), np.float32)
        out = phong(B, 1.35 - 0.35 * p) if p < 0.999 else B.copy()   # cảnh mới từ gần lùi về
        sc = 1 - 0.55 * p                                              # cảnh cũ thu nhỏ vào giữa rồi tan
        w2, h2 = max(2, int(W * sc)), max(2, int(H * sc))
        nho = np.asarray(Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).resize((w2, h2), RS.BILINEAR), np.float32)
        x0, y0 = (W - w2) // 2, (H - h2) // 2
        k = 1 - kep(p * 1.4 - 0.4)
        out[y0:y0 + h2, x0:x0 + w2] = out[y0:y0 + h2, x0:x0 + w2] * (1 - k) + nho * k
        return out
    if kieu == "xoay":
        goc = float(cb.get("goc", 90))
        def quay(X, do, s):
            im = Image.fromarray(np.clip(X, 0, 255).astype(np.uint8))
            im = im.rotate(do, resample=RS.BILINEAR, expand=False)
            w2, h2 = W / s, H / s
            return np.asarray(im.resize((W, H), RS.BILINEAR, box=((W - w2) / 2, (H - h2) / 2, (W + w2) / 2, (H + h2) / 2)), np.float32)
        tl = max(W, H) / min(W, H)
        def phu(do, s):  # đủ phóng để góc xoay không lộ viền đen
            r = math.radians(abs(do))
            return max(s, abs(math.cos(r)) + abs(math.sin(r)) * tl)
        if p < 0.5:
            X = quay(A, -goc * p, phu(goc * p, 1 + 0.8 * p))
        else:
            X = quay(B, goc * (1 - p), phu(goc * (1 - p), 1 + 0.8 * (1 - p)))
        if toc > 0.01:
            X = nhoe_huong(X, int(toc * W * 0.5), 1)
        return X
    if kieu == "mo-nhoe":
        r = int(max(W, H) * 0.03 * (1 - abs(2 * p - 1)))
        X = A * (1 - p) + B * p
        if r >= 2:
            X = nhoe_huong(nhoe_huong(X, r, 1), r, 0)
        return X
    if kieu in ("cheo", "cua", "rem", "khoi-vuong", "quet-mau", "luma"):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        mem = max(4.0, W * 0.004)
        if kieu == "cheo":       # quét chéo có mép mềm
            d = (xx / W + yy / H) / 2  # 0..1
            m = np.clip((p * 1.2 - d) * W / mem / 2 + 0.5, 0, 1)
        elif kieu == "cua":      # hai cánh cửa mở từ giữa
            d = np.abs(xx - W / 2) / (W / 2)
            m = np.clip((p - d) * W / mem / 2 + 0.5, 0, 1)
        elif kieu == "rem":      # các dải rèm lật lần lượt
            n = int(cb.get("so_dai", 8))
            k = np.floor(xx / W * n)
            tre = k / n * 0.5
            q = np.clip((p - tre) / 0.5, 0, 1)
            m = ((xx / W * n - k) < q).astype(np.float32)
        elif kieu == "khoi-vuong":  # ô vuông hiện ngẫu nhiên
            o = int(cb.get("co_o", max(W, H) // 12))
            gy, gx = H // o + 1, W // o + 1
            rnd = np.random.RandomState(7).rand(gy, gx)
            m = (rnd[(yy // o).astype(int), (xx // o).astype(int)] < p).astype(np.float32)
        elif kieu == "luma":     # cảnh mới hiện theo độ sáng của nó
            L = (B[..., 0] * 0.3 + B[..., 1] * 0.59 + B[..., 2] * 0.11) / 255.0
            m = np.clip((p * 1.25 - (1 - L)) * 4 + 0.5, 0, 1)
        else:                    # quét-màu: dải màu che rồi lộ cảnh mới
            c = np.array(mau(cb.get("mau", "#ffd60a"))[:3], np.float32)
            p1 = kep(p * 2)
            p2 = kep(p * 2 - 1)
            phu = (xx < p1 * W * 1.05) & (xx >= p2 * W * 1.05)
            X = np.where((xx < p2 * W * 1.05)[..., None], B, A)
            return np.where(phu[..., None], c, X)
        m = m[..., None]
        return A * (1 - m) + B * m
    if kieu == "glitch":
        X = A if p < 0.5 else B
        w = 1 - abs(2 * p - 1)
        return ap_glitch(X, w, int(p * 40))
    raise ValueError("Chuyển cảnh '%s' không có. Có: %s" % (kieu, ", ".join(CHUYEN)))

# ----------------------------------------------------------------------------- hiệu ứng khung hình

HIEU_UNG_KHUNG = ("glitch", "tach-mau", "ro-sang", "vhs", "chop", "mau-phim", "thanh-den", "nhoe-mo", "rung-khung")
MAU_PHIM = {
    "am": ([1.08, 1.0, 0.88], [8, 2, -6], 1.05),
    "lanh": ([0.9, 1.0, 1.1], [-6, 0, 8], 1.05),
    "sepia": None, "trang-den": None, "duotone": None,
    "tuong-phan": ([1, 1, 1], [0, 0, 0], 1.25),
    "bac-mau": ([1, 1, 1], [0, 0, 0], 0.9),
}


def ap_glitch(a, muc, hat):
    """Lệch dải ngang + tách kênh màu. muc 0..1."""
    if muc <= 0.01:
        return a
    H, W = a.shape[:2]
    r = np.random.RandomState(hat)
    out = a.copy()
    n = int(3 + 10 * muc)
    for _ in range(n):
        y0 = r.randint(0, H)
        h = r.randint(max(2, H // 80), max(3, H // 12))
        dx = int(r.randint(-1, 2) * W * 0.06 * muc * r.rand() + (r.rand() - 0.5) * W * 0.1 * muc)
        out[y0:y0 + h] = np.roll(a[y0:y0 + h], dx, axis=1)
    s = int(W * 0.012 * muc) + 1
    out[..., 0] = np.roll(out[..., 0], s, axis=1)
    out[..., 2] = np.roll(out[..., 2], -s, axis=1)
    return out


def _dang_song(t, kieu, bd, dai):
    if t < bd or t > bd + dai:
        return 0.0
    u = (t - bd) / max(dai, 1e-3)
    return {"tat-dan": 1 - u, "hien-dan": u, "nhay": 1 - abs(2 * u - 1)}.get(kieu, 1.0)


def ap_hieu_ung(arr, ds, t, fps=30):
    """Áp các hiệu ứng khung hình (danh sách dict) lên mảng float32 (H,W,3) tại thời gian t (tính trong cảnh hoặc cả video)."""
    if not ds:
        return arr
    H, W = arr.shape[:2]
    for e in ds:
        k = e.get("kieu")
        bd, dai = float(e.get("bd", 0)), float(e.get("dai", 1e9))
        w = float(e.get("muc", 1.0)) * _dang_song(t, e.get("dang", "deu"), bd, dai)
        if w <= 0.001:
            continue
        if k == "glitch":
            # nổ từng đợt: mặc định 2 đợt mỗi giây, mỗi đợt 0.12 giây
            nhip = float(e.get("moi_giay", 2.0))
            pha = (t * nhip) % 1.0
            if e.get("luc"):
                gan = min([abs(t - x) for x in e["luc"]] + [9])
                g = max(0.0, 1 - gan / 0.12)
            else:
                g = max(0.0, 1 - pha / 0.12) if nhip > 0 else 1.0
            if g > 0:
                arr = ap_glitch(arr, w * g, int(t * fps))
        elif k == "tach-mau":
            s = int(W * 0.006 * w * float(e.get("do", 1))) + 1
            arr = arr.copy()
            arr[..., 0] = np.roll(arr[..., 0], s, axis=1)
            arr[..., 2] = np.roll(arr[..., 2], -s, axis=1)
        elif k == "ro-sang":
            yy, xx = np.ogrid[0:H, 0:W]
            cx = W * (0.15 + 0.7 * (0.5 + 0.5 * math.sin(t * 0.7 + 1.0)))
            cy = H * (0.2 + 0.2 * math.sin(t * 0.5))
            d = np.hypot((xx - cx) / W, (yy - cy) / H)
            c = np.array(mau(e.get("mau", "#ff8a3d"))[:3], np.float32)
            m = (np.clip(1 - d / 0.7, 0, 1) ** 2 * 0.65 * w)[..., None]
            arr = 255 - (255 - arr) * (1 - m * c / 255)  # hoà trộn screen
        elif k == "vhs":
            r = np.random.RandomState(int(t * fps))
            arr = arr.copy()
            s = int(W * 0.004 * w) + 1
            arr[..., 0] = np.roll(arr[..., 0], s, axis=1)
            dong = (np.arange(H) % 3 == 0)[:, None, None]
            arr = np.where(dong, arr * (1 - 0.12 * w), arr)
            y0 = int((t * 0.37 % 1) * H)
            h = max(4, H // 40)
            arr[y0:y0 + h] = np.roll(arr[y0:y0 + h], int(W * 0.02 * w), axis=1) * 1.1
            arr = arr + (r.normal(0, 8 * w, (H, W, 1))).astype(np.float32)
        elif k == "chop":
            luc = e.get("luc", [])
            g = 0.0
            for x in luc:
                if 0 <= t - x < 0.25:
                    g = max(g, (1 - (t - x) / 0.25) ** 2)
            if g > 0:
                c = np.array(mau(e.get("mau", "#ffffff"))[:3], np.float32)
                arr = arr * (1 - g * w) + c * g * w
        elif k == "mau-phim":
            ten = e.get("loai", "am")
            Lm = (arr[..., 0] * 0.3 + arr[..., 1] * 0.59 + arr[..., 2] * 0.11)[..., None]
            if ten == "trang-den":
                X = np.repeat(Lm, 3, axis=2)
            elif ten == "sepia":
                X = Lm * np.array([1.07, 0.87, 0.62], np.float32)
            elif ten == "duotone":
                c1 = np.array(mau(e.get("mau_toi", "#1b1464"))[:3], np.float32)
                c2 = np.array(mau(e.get("mau_sang", "#ff9f0a"))[:3], np.float32)
                X = c1 + (c2 - c1) * (Lm / 255.0)
            else:
                nhan, cong, tp = MAU_PHIM.get(ten) or MAU_PHIM["am"]
                X = (arr - 128) * tp + 128
                X = X * np.array(nhan, np.float32) + np.array(cong, np.float32)
                if ten == "bac-mau":
                    X = Lm + (X - Lm) * 0.55
            arr = arr * (1 - w) + X * w
        elif k == "thanh-den":
            ti = float(e.get("ti_le", 2.39))
            h_can = W / ti
            h = max(0.0, (H - h_can) / 2) * w
            if h >= 1:
                arr = arr.copy()
                hi = int(round(h))
                arr[:hi] = 0
                arr[H - hi:] = 0
        elif k == "nhoe-mo":
            r = int(max(W, H) * 0.012 * w)
            if r >= 2:
                B = nhoe_huong(nhoe_huong(arr, r, 1), r, 0)
                if e.get("chi_vien", True):
                    yy, xx = np.ogrid[0:H, 0:W]
                    d = np.clip((np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) - 0.45) / 0.6, 0, 1)[..., None]
                    arr = arr * (1 - d) + B * d
                else:
                    arr = B
        elif k == "rung-khung":
            a = float(e.get("bien_do", 10)) * w
            dx = int(a * math.sin(t * 37.0))
            dy = int(a * math.sin(t * 29.0 + 1.1))
            arr = dich_khung(arr, dx, dy)
        else:
            raise ValueError("Hiệu ứng khung hình '%s' không có. Có: %s" % (k, ", ".join(HIEU_UNG_KHUNG)))
    return arr

# ----------------------------------------------------------------------------- âm thanh tự tạo

SR = 48000


def _env(n, tan_len=0.1, tan_xuong=0.9):
    t = np.linspace(0, 1, n)
    return np.where(t < tan_len, t / tan_len, np.clip((1 - t) / tan_xuong, 0, 1)) ** 2


def sfx_vut(dai=0.5, hat=1):
    """Tiếng vút: nhiễu qua bộ lọc thông thấp quét lên rồi xuống."""
    sr = SR // 4  # tính ở tần số mẫu thấp cho nhanh rồi nội suy lên
    n = int(sr * dai)
    r = np.random.RandomState(hat)
    x = r.uniform(-1, 1, n)
    t = np.linspace(0, 1, n)
    fc = 250 + 4200 * np.sin(np.pi * t) ** 2
    a = 1 - np.exp(-2 * np.pi * fc / sr)
    y = np.zeros(n)
    s = 0.0
    for i in range(n):  # lọc một cực, hệ số thay đổi theo thời gian
        s += a[i] * (x[i] - s)
        y[i] = s
    y *= np.sin(np.pi * t) ** 2
    N = int(SR * dai)
    y = np.interp(np.linspace(0, n - 1, N), np.arange(n), y)
    y += np.random.RandomState(hat + 1).uniform(-1, 1, N) * 0.08 * np.sin(np.pi * np.linspace(0, 1, N)) ** 4
    t = np.linspace(0, 1, N)
    pan = t  # chạy từ trái sang phải
    return np.stack([y * (1 - pan * 0.7), y * (0.3 + pan * 0.7)], 1) * 0.6


def sfx_bop(dai=0.09):
    n = int(SR * dai)
    t = np.arange(n) / SR
    f = 950 * np.exp(-t * 28) + 260
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)
    return np.stack([y, y], 1) * 0.45


def sfx_nhieu(dai=0.25, hat=1):
    """Tiếng rè điện tử ngắn cho glitch."""
    n = int(SR * dai)
    r = np.random.RandomState(hat)
    x = r.uniform(-1, 1, n)
    cat = (np.sin(np.arange(n) / SR * 2 * np.pi * r.uniform(30, 60)) > 0).astype(float)
    x = x * (0.4 + 0.6 * cat) * _env(n, 0.02, 0.6) * 0.45
    return np.stack([x, np.roll(x, 37)], 1)


def sfx_dap(dai=0.45):
    n = int(SR * dai)
    t = np.arange(n) / SR
    f = 95 * np.exp(-t * 7) + 38
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    y += np.random.RandomState(3).uniform(-1, 1, n) * np.exp(-t * 60) * 0.5
    return np.stack([y, y], 1) * 0.8


def ghi_wav(duong, data):
    d = np.clip(data, -1, 1)
    pcm = (d * 32000).astype("<i2")
    with wave.open(duong, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


__all__ = [_n for _n in list(globals()) if not _n.startswith("__")]  # cho phần sau nạp cả tên có dấu _
