#!/usr/bin/env python3
"""Tự TẠO hiệu ứng âm thanh (SFX) bằng code: whoosh, pop, click, hit, impact, riser, glitch, ding.
Không cần kho SFX có sẵn, không lo bản quyền (âm thanh do máy tạo, dùng tự do cho mọi video).
Ghi thành thư viện đúng cấu trúc mà sfx_tu_dat.py đọc:  <ra>/<loai>/<loai>_01.wav ...

  python tao_sfx.py --ra sfx                      # mọi loại, mỗi loại 3 biến thể
  python tao_sfx.py --ra sfx --loai whoosh pop --so 5
  python tao_sfx.py --ra sfx --loai riser --dai 3  # riser dài 3 giây
  python tao_sfx.py --ra sfx --toc 1.2 --sang 0.3  # nhanh hơn 20%, sáng tiếng hơn
Cùng tham số ra cùng âm thanh (có hạt giống cố định); đổi --hat để ra bộ khác.
Đầu ra WAV 48 kHz 24-bit stereo, đỉnh -1 dBFS. Cần numpy.
"""
import argparse, os, sys, wave

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Hỏi người dùng rồi cài: python -m pip install numpy (Windows: py -m pip install --user numpy)")

SR = 48000
LOAI = ("whoosh", "pop", "click", "hit", "impact", "riser", "glitch", "ding")


def t_(dai):
    return np.arange(int(dai * SR)) / SR


def bao(n, len_, xuong, cong=2.0):
    """Đường bao: lên trong len_ giây, xuống trong xuong giây (mũ cong)."""
    a, b = int(len_ * SR), int(xuong * SR)
    e = np.zeros(n)
    a = min(a, n)
    if a:
        e[:a] = (np.arange(a) / a) ** cong
    b = min(b, n - a)
    if b:
        e[a:a + b] = (1 - np.arange(b) / b) ** cong
    return e


def loc_dai(x, tam, rong):
    """Lọc dải thay đổi theo thời gian bằng STFT: giữ quanh tần số tam[t] (Hz), độ rộng rong (Hz, số hoặc mảng)."""
    N, H = 1024, 256
    cua = np.hanning(N)
    pad = np.concatenate([np.zeros(N), x, np.zeros(N)])
    ra = np.zeros(len(pad)); w = np.zeros(len(pad))
    f = np.fft.rfftfreq(N, 1 / SR)
    rong = np.broadcast_to(np.asarray(rong, float), x.shape)
    for i in range(0, len(pad) - N, H):
        k = min(max(i - N + N // 2, 0), len(x) - 1)
        g = np.exp(-0.5 * ((f - tam[k]) / rong[k]) ** 2)
        y = np.fft.irfft(np.fft.rfft(pad[i:i + N] * cua) * g)
        ra[i:i + N] += y * cua; w[i:i + N] += cua ** 2
    return (ra / np.maximum(w, 1e-6))[N:N + len(x)]


def thap_qua(x, fc):
    """Lọc thông thấp 1 cực (đủ cho đuôi tiếng)."""
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x):
        s = (1 - a) * v + a * s
        y[i] = s
    return y


def vang(x, dai=0.6, tron=0.25, rng=None, toi=3000):
    """Vang giả: chập với đuôi nhiễu tắt dần, đã lọc bớt cao (toi Hz) cho đỡ xì."""
    n = int(dai * SR)
    ir = thap_qua(thap_qua(rng.standard_normal(n), toi), toi) * np.exp(-np.arange(n) / (n / 5))
    ir[0] = 0
    y = np.fft.irfft(np.fft.rfft(x, len(x) + n) * np.fft.rfft(ir, len(x) + n))[:len(x) + n]
    y /= np.max(np.abs(y)) + 1e-9
    x2 = np.concatenate([x, np.zeros(n)])
    return x2 + tron * y * np.max(np.abs(x))


def am_stereo(m, quet=0.0, rong=0.15, rng=None):
    """Tạo stereo: quét trái-phải (quet: -1..1 đi từ trái sang phải) + độ rộng nhẹ."""
    n = len(m)
    p = np.linspace(-quet, quet, n) if quet else np.zeros(n)
    tre = int(0.0006 * SR)
    m2 = np.concatenate([np.zeros(tre), m[:-tre]]) if tre else m
    L = m * np.sqrt((1 - p) / 2) * 1.414 * (1 - rong) + m2 * rong
    R = m * np.sqrt((1 + p) / 2) * 1.414 * (1 - rong) + m * rong
    return np.stack([L, R], 1)


def whoosh(rng, dai, sang):
    t = t_(dai); n = len(t)
    dinh = rng.uniform(0.45, 0.6)
    tam = 400 + (3200 + 2400 * sang) * np.exp(-((t / dai - dinh) / 0.22) ** 2)
    x = loc_dai(rng.standard_normal(n), tam, 900 + 700 * sang)
    x *= bao(n, dai * dinh, dai * (1 - dinh), 2.2)
    return am_stereo(x, quet=rng.choice([-0.8, 0.8]), rng=rng)


def pop(rng, dai, sang):
    d = min(dai, 0.12); t = t_(d)
    f0 = rng.uniform(500, 900) * (1 + sang)
    f = f0 * np.exp(-t / 0.03) + f0 * 0.35
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035)
    x[:int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
    return am_stereo(x, rng=rng)


def click(rng, dai, sang):
    d = 0.03; t = t_(d)
    x = rng.standard_normal(len(t)) * np.exp(-t / 0.0025)
    x = x - thap_qua(x, 1500 - 800 * sang)  # bỏ trầm, giữ tiếng tách
    x += 0.4 * np.sin(2 * np.pi * rng.uniform(2500, 4000) * t) * np.exp(-t / 0.004)
    return am_stereo(x, rng=rng)


def hit(rng, dai, sang):
    d = max(dai, 0.5); t = t_(d)
    f = 45 + 110 * np.exp(-t / 0.05)
    trau = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.18)
    nz = rng.standard_normal(len(t)) * np.exp(-t / (0.02 + 0.02 * sang))
    x = trau + 0.5 * nz
    return am_stereo(np.tanh(1.6 * x), rng=rng)


def impact(rng, dai, sang):
    d = max(dai, 1.2); t = t_(d)
    f = 35 + 90 * np.exp(-t / 0.08)
    trau = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.45)
    fc = 1800 + 2500 * sang
    nz = thap_qua(thap_qua(rng.standard_normal(len(t)), fc), fc) * np.exp(-t / 0.2)
    nz /= np.max(np.abs(nz)) + 1e-9
    x = np.tanh(1.8 * trau) + 0.45 * nz
    x = vang(x, 0.9, 0.3, rng, toi=fc)
    return am_stereo(x, rong=0.3, rng=rng)


def riser(rng, dai, sang):
    d = max(dai, 1.0); t = t_(d); n = len(t)
    u = t / d
    tam = 200 + (5000 + 3000 * sang) * u ** 2
    nz = loc_dai(rng.standard_normal(n), tam, 600 + 800 * u)
    f = 110 * 2 ** (3 * u ** 1.5)
    ton = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + dt)) / SR) for dt in (-0.006, 0, 0.007)) / 3
    x = (0.7 * nz + 0.35 * ton) * u ** 2.2
    x[-int(0.01 * SR):] *= np.linspace(1, 0, int(0.01 * SR))  # kết thúc gọn để canh "cuoi"
    return am_stereo(x, rong=0.25, rng=rng)


def glitch(rng, dai, sang):
    d = min(max(dai, 0.2), 0.6); n = int(d * SR)
    x = np.zeros(n); i = 0
    while i < n:
        k = int(rng.uniform(0.008, 0.04) * SR)
        kieu = rng.integers(0, 3)
        tt = np.arange(k) / SR
        if kieu == 0:
            m = np.sign(np.sin(2 * np.pi * rng.uniform(150, 1200) * tt))
        elif kieu == 1:
            m = np.repeat(rng.standard_normal(k // 8 + 1), 8)[:k]
        else:
            m = np.zeros(k)
        x[i:i + k] = m[:max(0, min(k, n - i))] * rng.uniform(0.4, 1.0)
        i += k
    return am_stereo(x * np.maximum(bao(n, 0.002, d, 0.6), 0.3), quet=rng.uniform(-0.5, 0.5), rng=rng)


def ding(rng, dai, sang):
    d = max(dai, 0.8); t = t_(d)
    f0 = rng.uniform(880, 1320) * (1 + 0.3 * sang)
    x = sum(a * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t / (0.9 / r ** 0.7))
            for r, a in ((1, 1), (2.76, 0.45), (5.4, 0.25), (8.93, 0.12)))
    x[:int(0.003 * SR)] *= np.linspace(0, 1, int(0.003 * SR))
    return am_stereo(x, rong=0.2, rng=rng)


HAM = dict(whoosh=whoosh, pop=pop, click=click, hit=hit, impact=impact, riser=riser, glitch=glitch, ding=ding)
DAI_MD = dict(whoosh=0.7, pop=0.1, click=0.03, hit=0.7, impact=1.6, riser=2.5, glitch=0.35, ding=1.2)


def ghi_wav(p, y):
    y = y / (np.max(np.abs(y)) + 1e-9) * 10 ** (-1 / 20)
    q = np.clip(np.round(y * 8388607), -8388608, 8388607).astype("<i4")
    b = q.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(p, "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR)
        w.writeframes(b)


def tao(ra, loai=LOAI, so=3, dai=None, toc=1.0, sang=0.0, hat=7):
    """Tạo thư viện SFX; trả danh sách file. toc > 1 = ngắn/nhanh hơn; sang 0..1 = sáng tiếng hơn."""
    xong = []
    for l in loai:
        if l not in HAM:
            sys.exit(f"Không có loại '{l}'. Có: {', '.join(LOAI)}")
        os.makedirs(os.path.join(ra, l), exist_ok=True)
        for k in range(so):
            rng = np.random.default_rng([hat, LOAI.index(l), k])
            d = (dai or DAI_MD[l]) / toc * (1 + 0.12 * (k - (so - 1) / 2) / max(so, 1))
            y = HAM[l](rng, d, max(0.0, min(1.0, sang + 0.15 * (k % 3) - 0.15)))
            p = os.path.join(ra, l, f"{l}_{k + 1:02d}.wav")
            ghi_wav(p, y)
            xong.append(p)
    with open(os.path.join(ra, "NGUON.txt"), "w", encoding="utf-8") as fh:
        fh.write("Âm thanh trong thư mục này do tao_sfx.py tạo bằng code, không lấy từ nguồn nào khác.\n"
                 "Dùng tự do cho mọi video, kể cả thương mại.\n")
    return xong


def main():
    ap = argparse.ArgumentParser(description="Tạo SFX bằng code, ghi thành thư viện cho sfx_tu_dat.py")
    ap.add_argument("--ra", required=True, help="thư mục thư viện SFX")
    ap.add_argument("--loai", nargs="+", default=list(LOAI), help=" ".join(LOAI))
    ap.add_argument("--so", type=int, default=3, help="số biến thể mỗi loại")
    ap.add_argument("--dai", type=float, help="độ dài (giây), mặc định theo loại")
    ap.add_argument("--toc", type=float, default=1.0, help=">1 nhanh/ngắn hơn")
    ap.add_argument("--sang", type=float, default=0.0, help="0..1, sáng tiếng hơn")
    ap.add_argument("--hat", type=int, default=7, help="hạt giống; đổi để ra bộ âm khác")
    a = ap.parse_args()
    f = tao(a.ra, a.loai, a.so, a.dai, a.toc, a.sang, a.hat)
    print(f"Đã tạo {len(f)} file SFX trong {a.ra} ({', '.join(a.loai)}). Dùng: sfx_tu_dat.py ... --thu-vien {a.ra}")


if __name__ == "__main__":
    main()
