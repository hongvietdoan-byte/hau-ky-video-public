#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""motion.py: dựng video motion graphics từ một file JSON. Không cần phần mềm dựng nào.

Chỉ cần: Python 3.9+, numpy, Pillow, ffmpeg. Tuỳ chọn: resvg-py (đọc ảnh .svg).
Chạy được trên Windows, macOS, Linux.

  python motion.py kiem  canh.json                 # soát file JSON, in dòng thời gian
  python motion.py xem   canh.json [--t 1,3.5]     # ảnh xem nhanh vài khung (mặc định giữa mỗi cảnh)
  python motion.py dung  canh.json --ra video.mp4  [--chat-luong nhap|chuan|cao] [--tu 0 --den 5]
  python motion.py tu-storyboard sb.json --mau giai-thich --ra canh.json
  python motion.py mau                             # liệt kê easing, hiệu ứng chữ, chuyển cảnh, mẫu

Định dạng JSON xem references/dinh_dang_json.md.
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile, unicodedata, wave

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError as e:  # pragma: no cover
    sys.exit("Thiếu thư viện: %s. Cài: python -m pip install numpy pillow" % e)

THU_MUC = os.path.dirname(os.path.abspath(__file__))
THU_MUC_FONT = os.path.normpath(os.path.join(THU_MUC, "..", "assets", "fonts"))
try:
    with open(os.path.join(THU_MUC, "..", "assets", "thiet_ke", "chu_de.json"), encoding="utf-8") as _f:
        _TK = json.load(_f)
    CHU_DE, BANG_PHAN_LOAI = _TK["chu_de"], _TK["bang_phan_loai"]
except Exception:  # thiếu file chủ đề: chạy như bản cũ
    CHU_DE, BANG_PHAN_LOAI = {}, {}
CHU_DE_MAC_DINH = "toi-hien-dai"
RS = Image.Resampling if hasattr(Image, "Resampling") else Image
TF = Image.Transform if hasattr(Image, "Transform") else Image

# ----------------------------------------------------------------------------- easing

def _bezier(x1, y1, x2, y2):
    def bx(u):
        return 3 * x1 * u * (1 - u) ** 2 + 3 * x2 * u * u * (1 - u) + u ** 3

    def by(u):
        return 3 * y1 * u * (1 - u) ** 2 + 3 * y2 * u * u * (1 - u) + u ** 3

    def f(t):
        lo, hi, u = 0.0, 1.0, t
        for _ in range(28):  # chia đôi: chắc chắn hội tụ
            x = bx(u)
            if abs(x - t) < 1e-5:
                break
            if x < t:
                lo = u
            else:
                hi = u
            u = (lo + hi) / 2
        return by(u)
    return f


def _out_back(t, s=1.70158):
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def _out_bounce(t):
    n, d = 7.5625, 2.75
    if t < 1 / d:
        return n * t * t
    if t < 2 / d:
        t -= 1.5 / d
        return n * t * t + 0.75
    if t < 2.5 / d:
        t -= 2.25 / d
        return n * t * t + 0.9375
    t -= 2.625 / d
    return n * t * t + 0.984375


EASING = {
    "linear": lambda t: t,
    "inQuad": lambda t: t * t,
    "outQuad": lambda t: 1 - (1 - t) ** 2,
    "inOutQuad": lambda t: 2 * t * t if t < .5 else 1 - (-2 * t + 2) ** 2 / 2,
    "inCubic": lambda t: t ** 3,
    "outCubic": lambda t: 1 - (1 - t) ** 3,
    "inOutCubic": lambda t: 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2,
    "outQuart": lambda t: 1 - (1 - t) ** 4,
    "inOutQuart": lambda t: 8 * t ** 4 if t < .5 else 1 - (-2 * t + 2) ** 4 / 2,
    "outQuint": lambda t: 1 - (1 - t) ** 5,
    "inOutQuint": lambda t: 16 * t ** 5 if t < .5 else 1 - (-2 * t + 2) ** 5 / 2,
    "inSine": lambda t: 1 - math.cos(t * math.pi / 2),
    "outSine": lambda t: math.sin(t * math.pi / 2),
    "inOutSine": lambda t: -(math.cos(math.pi * t) - 1) / 2,
    "inExpo": lambda t: 0 if t == 0 else 2 ** (10 * t - 10),
    "outExpo": lambda t: 1 if t == 1 else 1 - 2 ** (-10 * t),
    "inOutExpo": lambda t: 0 if t == 0 else 1 if t == 1 else (2 ** (20 * t - 10) / 2 if t < .5 else (2 - 2 ** (-20 * t + 10)) / 2),
    "inBack": lambda t: 2.70158 * t ** 3 - 1.70158 * t * t,
    "outBack": _out_back,
    "outBackNhe": lambda t: _out_back(t, 1.0),
    "outElastic": lambda t: 0 if t == 0 else 1 if t == 1 else 2 ** (-10 * t) * math.sin((t * 10 - .75) * (2 * math.pi / 3)) + 1,
    "outBounce": _out_bounce,
    "muot": _bezier(0.4, 0.0, 0.2, 1.0),     # đường cong chuẩn của motion UI
    "vut": _bezier(0.7, 0.0, 0.2, 1.0),      # tăng tốc mạnh rồi hãm êm (chuyển cảnh)
    "ham": _bezier(0.05, 0.7, 0.1, 1.0),     # lao vào rồi hãm dài (chữ đập)
    # Đường cong của các hệ thiết kế lớn (chỉ là số đo, học từ tài liệu mở):
    # Material Design 3 (Apache-2.0), IBM Carbon (Apache-2.0), Open Props (MIT).
    "nhan-manh": _bezier(0.2, 0.0, 0.0, 1.0),      # M3 emphasized: chuyển động chính, hầu hết mọi thứ
    "nhan-manh-vao": _bezier(0.05, 0.7, 0.1, 1.0),  # M3 emphasized decelerate: vật đi VÀO khung
    "nhan-manh-ra": _bezier(0.3, 0.0, 0.8, 0.15),   # M3 emphasized accelerate: vật đi RA khỏi khung
    "chuan-vao": _bezier(0.0, 0.0, 0.0, 1.0),       # M3 standard decelerate
    "chuan-ra": _bezier(0.3, 0.0, 1.0, 1.0),        # M3 standard accelerate
    "bieu-cam": _bezier(0.4, 0.14, 0.3, 1.0),       # Carbon expressive: chuyển cảnh, khoảnh khắc lớn
    "bieu-cam-vao": _bezier(0.0, 0.0, 0.3, 1.0),    # Carbon expressive entrance
    "bieu-cam-ra": _bezier(0.4, 0.14, 1.0, 1.0),    # Carbon expressive exit
    "nay-nhe": _bezier(0.5, 1.25, 0.75, 1.25),      # Open Props elastic-out-3: vượt nhẹ rồi về
    "lay-da": _bezier(0.5, -0.3, 0.1, 1.5),         # Open Props squish-2: lùi nhẹ lấy đà, vượt, về
}


def lo_xo(tat=0.5, dao=1.0):
    """Lò xo tắt dần (vật lý dao động điều hoà có cản), chuẩn hoá về 0..1 theo thời lượng.
    tat: hệ số cản 0.2 (nảy nhiều) .. 1 (không nảy). dao: số lần dao động thêm."""
    tat = max(0.05, min(tat, 1.0))
    w = 2 * math.pi * (0.6 + 0.4 * dao)
    T = math.log(400.0) / (tat * w)  # thời gian để biên độ còn 1/400 (coi như đứng yên)
    if tat >= 0.999:
        return lambda t: 1 - (1 + w * T * t) * math.exp(-w * T * t) if t < 1 else 1.0
    wd = w * math.sqrt(1 - tat * tat)

    def f(t):
        if t >= 1:
            return 1.0
        x = t * T
        return 1 - math.exp(-tat * w * x) * (math.cos(wd * x) + tat * w / wd * math.sin(wd * x))
    return f


EASING.update({"lo-xo": lo_xo(0.6), "lo-xo-nhe": lo_xo(0.7), "lo-xo-nay": lo_xo(0.28, 1.4), "lo-xo-cung": lo_xo(0.9)})
_CACHE_EASE = {}


def ease(ten):
    if callable(ten):
        return ten
    ten = ten or "muot"
    if ten in EASING:
        return EASING[ten]
    if ten in _CACHE_EASE:
        return _CACHE_EASE[ten]
    ms = re.match(r"lo-?xo\(\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)", ten)
    if ms:
        _CACHE_EASE[ten] = lo_xo(float(ms.group(1)), float(ms.group(2) or 1.0))
        return _CACHE_EASE[ten]
    m = re.match(r"bezier\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)", ten)
    if not m:
        raise ValueError("Không biết easing '%s'. Xem: motion.py mau" % ten)
    _CACHE_EASE[ten] = _bezier(*[float(v) for v in m.groups()])
    return _CACHE_EASE[ten]


def kep(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def noi_suy(kf, t, mac_dinh=None):
    """kf = [[t, giá trị, easing?], ...]; easing ghi ở khung đích áp cho đoạn đi tới nó."""
    if kf is None:
        return mac_dinh
    if not isinstance(kf, list):
        return kf
    if not kf:
        return mac_dinh
    if t <= kf[0][0]:
        return kf[0][1]
    for i in range(1, len(kf)):
        if t <= kf[i][0]:
            t0, v0 = kf[i - 1][0], kf[i - 1][1]
            t1, v1 = kf[i][0], kf[i][1]
            p = ease(kf[i][2] if len(kf[i]) > 2 else "muot")(kep((t - t0) / max(t1 - t0, 1e-9)))
            if isinstance(v0, list):
                return [a + (b - a) * p for a, b in zip(v0, v1)]
            return v0 + (v1 - v0) * p
    return kf[-1][1]


def nhieu_muot(t, hat, tan=1.0):
    """Nhiễu mượt -1..1 (tổng vài sóng sin lệch pha), dùng cho lắc tay, rung."""
    r = np.random.RandomState(int(hat) % (2 ** 31))
    f = r.uniform(0.6, 1.7, 3) * tan
    ph = r.uniform(0, 2 * math.pi, 3)
    return float(sum(math.sin(2 * math.pi * f[i] * t + ph[i]) for i in range(3)) / 2.2)

# ----------------------------------------------------------------------------- màu, font

TEN_MAU = {"trang": "#ffffff", "den": "#000000", "do": "#ff3b30", "vang": "#ffd60a", "xanh": "#0a84ff",
           "xanh-la": "#30d158", "cam": "#ff9f0a", "tim": "#bf5af2", "hong": "#ff375f", "xam": "#8e8e93"}


def mau(v, mo=1.0):
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        c = list(v) + [255] * (4 - len(v))
        return (int(c[0]), int(c[1]), int(c[2]), int(c[3] * mo))
    s = TEN_MAU.get(str(v).lower(), str(v)).lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    a = int(s[6:8], 16) if len(s) == 8 else 255
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(a * mo))


BIET_DANH_FONT = {"thuong": "BeVietnamPro-Regular", "vua": "BeVietnamPro-SemiBold", "dam": "BeVietnamPro-Bold",
                  "rat-dam": "BeVietnamPro-ExtraBold", "den": "BeVietnamPro-Black"}
DO_DAM = {"thin": 100, "extralight": 200, "light": 300, "regular": 400, "medium": 500, "semibold": 600, "bold": 700,
          "extrabold": 800, "black": 900}
_FONT = {}


def _chuan_ten(s):
    return re.sub(r"[\s_\-]+", "", s.lower())


def ds_font(thu_muc_goc="."):
    """Mọi file font dùng được: trong bộ đi kèm + thư mục fonts/ của dự án."""
    out = []
    for d in (THU_MUC_FONT, os.path.join(thu_muc_goc, "fonts")):
        if os.path.isdir(d):
            out += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith((".ttf", ".otf"))]
    return out


def tim_font(ten, thu_muc_goc="."):
    """Tên font -> 'đường_dẫn' hoặc 'đường_dẫn@độ_đậm' (font biến thiên).
    Nhận: 'Montserrat-ExtraBold', 'Montserrat ExtraBold', 'Montserrat:800', 'Anton', đường dẫn file, hoặc biệt danh."""
    ten = BIET_DANH_FONT.get(ten or "rat-dam", ten or "BeVietnamPro-ExtraBold")
    for c in (ten, os.path.join(thu_muc_goc, ten)):
        if os.path.isfile(c):
            return c
    ds = ds_font(thu_muc_goc)
    for f in ds:  # trùng tên file tĩnh
        if _chuan_ten(os.path.splitext(os.path.basename(f))[0]) == _chuan_ten(ten):
            return f
    m = re.match(r"^(.*?)(?:[\s:\-]+(\d{3}|[A-Za-z]+))?$", ten.strip())
    ho, kieu = m.group(1), (m.group(2) or "regular")
    dam = int(kieu) if kieu.isdigit() else DO_DAM.get(kieu.lower())
    if dam is None:
        ho, dam = ten, 400
    for f in ds:  # font biến thiên: Ho[wght].ttf
        g = os.path.basename(f)
        if "[" in g and _chuan_ten(g.split("[")[0]) == _chuan_ten(ho):
            return "%s@%d" % (f, dam)
    if dam != 400:  # họ tĩnh có Regular nhưng thiếu độ đậm này -> báo rõ
        co = [os.path.splitext(os.path.basename(f))[0] for f in ds if _chuan_ten(os.path.basename(f)).startswith(_chuan_ten(ho))]
        if co:
            raise FileNotFoundError("Font '%s' không có độ đậm '%s'. Có: %s" % (ho, kieu, ", ".join(co)))
    for f in ds:
        if _chuan_ten(os.path.basename(f)).startswith(_chuan_ten(ho) + "regular"):
            return f
    raise FileNotFoundError("Không thấy font '%s'. Xem danh sách: motion.py font" % ten)


VAI_FONT = {"tieu-de": "tieu_de", "noi-dung": "noi_dung", "so": "so", "nhan": "nhan"}
VAI_FONT_CU = {"tieu-de": "rat-dam", "noi-dung": "vua", "so": "den", "nhan": "dam"}


def ten_font(ten, ctx):
    """Vai trò font của chủ đề (tieu-de, noi-dung, so, nhan) -> tên font thật."""
    if ten in VAI_FONT:
        cd = (ctx or {}).get("cd")
        return cd["font"][VAI_FONT[ten]] if cd else VAI_FONT_CU[ten]
    return ten


def font(duong, co):
    k = (duong, int(round(co)))
    if k not in _FONT:
        p, _, dam = duong.partition("@")
        f = ImageFont.truetype(p, k[1])
        if dam:
            try:
                axes = f.get_variation_axes()
                vals = []
                for ax in axes:
                    ten = ax.get("name", b"")
                    ten = ten.decode("latin-1", "ignore") if isinstance(ten, bytes) else str(ten)
                    if "eight" in ten or "wght" in ten.lower():
                        vals.append(max(ax["minimum"], min(ax["maximum"], int(dam))))
                    elif "ptical" in ten or "opsz" in ten.lower():  # cỡ quang học: chữ lớn dùng nét thiết kế cho chữ lớn
                        vals.append(max(ax["minimum"], min(ax["maximum"], k[1] * 0.75)))
                    else:
                        vals.append(ax.get("default", ax["minimum"]))
                f.set_variation_by_axes(vals)
            except Exception as e:  # FreeType không hỗ trợ font biến thiên -> dùng độ đậm mặc định
                print("! Không chỉnh được độ đậm của %s (%s), dùng mặc định." % (os.path.basename(p), e))
        _FONT[k] = f
    return _FONT[k]


def ImageChops_multiply(a, b):
    from PIL import ImageChops
    return ImageChops.multiply(a, b)


def nfc(s):
    return unicodedata.normalize("NFC", str(s))

# ----------------------------------------------------------------------------- ma trận 2D

def doc_chu_de_spec(ten_cd, goc="."):
    """'chu_de' trong canh.json: tên chủ đề có sẵn, đường dẫn file .json (từ hk-thiet-ke bang-mau), hoặc dict.
    Chủ đề riêng được ghép lên chủ đề mặc định nên chỉ cần ghi phần muốn đổi."""
    if not ten_cd:
        return None
    if isinstance(ten_cd, str) and ten_cd.lower().endswith(".json"):
        p = ten_cd if os.path.isabs(ten_cd) else os.path.join(goc, ten_cd)
        with open(p, encoding="utf-8") as f:
            ten_cd = json.load(f)
    if isinstance(ten_cd, dict):
        goc_cd = json.loads(json.dumps(CHU_DE.get(ten_cd.get("dua_tren", CHU_DE_MAC_DINH)) or {}))
        for k, v in ten_cd.items():
            if isinstance(v, dict) and isinstance(goc_cd.get(k), dict):
                goc_cd[k].update(v)
            else:
                goc_cd[k] = v
        return goc_cd
    if ten_cd not in CHU_DE and CHU_DE:
        raise ValueError("Chủ đề '%s' không có. Có: %s" % (ten_cd, ", ".join(CHU_DE)))
    return CHU_DE.get(ten_cd)


def fmt_so(v, so_le=0):
    """Số kiểu Việt Nam: 12.500 và 12,5."""
    s = "{:,.{n}f}".format(float(v), n=max(0, int(so_le)))
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_pt(x):
    """Phần trăm gọn: 8 -> '8', 4,2 -> '4,2', 32,4 -> '32' (từ 10 trở lên làm tròn)."""
    x = float(x)
    if abs(x) >= 10 or abs(x - round(x)) < 0.05:
        return fmt_so(round(x), 0)
    return fmt_so(x, 1)


def doc_so(s):
    """'12.500' -> 12500, '12,5' -> 12.5, '1,234.5' (kiểu Anh) cũng đọc được. Trả (số, số chữ số thập phân)."""
    s = str(s).strip().replace(" ", "")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):  # 1.234,5
            s2 = s.replace(".", "").replace(",", ".")
        else:  # 1,234.5
            s2 = s.replace(",", "")
    elif "," in s:
        s2 = s.replace(",", ".") if len(s.split(",")[-1]) != 3 or s.count(",") == 1 and len(s.split(",")[0]) > 3 else s.replace(",", "")
    elif s.count(".") == 1 and len(s.split(".")[-1]) != 3:
        s2 = s
    else:
        s2 = s.replace(".", "")
    v = float(s2)
    tp = len(s2.split(".")[1]) if "." in s2 else 0
    return v, tp


def do_sang(c):
    """Độ sáng tương đối (WCAG) của màu."""
    def k(x):
        x = x / 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = mau(c)[:3]
    return 0.2126 * k(r) + 0.7152 * k(g) + 0.0722 * k(b)


def chu_tren(c_nen, sang="#ffffff", toi="#111111"):
    """Chọn màu chữ đọc rõ trên nền c_nen."""
    L = do_sang(c_nen)
    return toi if (L + 0.05) / 0.05 > 1.05 / (L + 0.05) else sang


def M_dich(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], dtype=np.float64)


def M_ti_le(sx, sy=None):
    return np.array([[sx, 0, 0], [0, sx if sy is None else sy, 0], [0, 0, 1]], dtype=np.float64)


def M_xoay(do):
    a = math.radians(do)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float64)


class Sprite:
    """Ảnh RGBA + bản thu nhỏ sẵn (mip) để thu nhỏ mạnh vẫn nét, không răng cưa."""

    def __init__(self, img):
        self.img = img if img.mode == "RGBA" else img.convert("RGBA")
        self.w, self.h = self.img.size
        self._mip = {0: self.img}

    def muc_nhan(self, k):
        """Bản đã nhân alpha (RGBa) của mức k, tính một lần rồi giữ lại (dùng khi phải xoay)."""
        if not hasattr(self, "_nhan"):
            self._nhan = {}
        if k not in self._nhan:
            self._nhan[k] = self.muc(k).convert("RGBa")
        return self._nhan[k]

    def muc(self, k):
        if k not in self._mip:
            src = self.muc(k - 1)
            self._mip[k] = src.resize((max(1, src.width // 2), max(1, src.height // 2)), RS.LANCZOS)
        return self._mip[k]


def ve_sprite(canvas, sp, M, mo=1.0, cat=None):
    """Vẽ sprite lên canvas (RGBA) theo ma trận M (pixel sprite -> pixel canvas), vị trí lẻ pixel vẫn mượt.
    cat = (x0, y0, x1, y1) trong toạ độ sprite: chỉ vẽ phần này (mặt nạ lộ dần)."""
    if mo <= 0.003:
        return None
    W, H = canvas.size
    x0s, y0s, x1s, y1s = cat if cat else (0, 0, sp.w, sp.h)
    if x1s - x0s < 0.5 or y1s - y0s < 0.5:
        return None
    goc = np.array([[x0s, y0s, 1], [x1s, y0s, 1], [x1s, y1s, 1], [x0s, y1s, 1]], dtype=np.float64).T
    p = M @ goc
    bx0, by0 = math.floor(p[0].min()), math.floor(p[1].min())
    bx1, by1 = math.ceil(p[0].max()), math.ceil(p[1].max())
    hop = (bx0, by0, bx1, by1)
    X0, Y0, X1, Y1 = max(bx0, 0), max(by0, 0), min(bx1, W), min(by1, H)
    if X1 - X0 < 1 or Y1 - Y0 < 1:
        return hop
    sx = math.hypot(M[0, 0], M[1, 0])
    sy = math.hypot(M[0, 1], M[1, 1])
    k = int(max(0, math.floor(math.log2(1.0 / max(min(sx, sy), 1e-6))))) if min(sx, sy) < 0.5 else 0
    k = min(k, 6)
    f = 2 ** k
    src = sp.muc(k)
    Mk = M @ M_ti_le(f)
    Minv = np.linalg.inv(Mk)
    thang = abs(M[0, 1]) < 1e-6 and abs(M[1, 0]) < 1e-6 and M[0, 0] > 0 and M[1, 1] > 0
    if thang:  # không xoay: resize có box lẻ -> lọc đẹp, nhanh, tự nhân alpha trước
        a, c = Minv[0, 0], Minv[0, 2]
        d, e = Minv[1, 1], Minv[1, 2]
        box = (a * X0 + c, d * Y0 + e, a * X1 + c, d * Y1 + e)
        cx0, cy0 = x0s / f, y0s / f
        cx1, cy1 = min(x1s / f, src.width), min(y1s / f, src.height)
        bb = (max(box[0], cx0), max(box[1], cy0), min(box[2], cx1), min(box[3], cy1))
        if bb[2] - bb[0] <= 0 or bb[3] - bb[1] <= 0:
            return hop
        # phần box nằm ngoài vùng cắt -> thu hẹp vùng đích tương ứng
        nX0 = X0 + (bb[0] - box[0]) / a
        nY0 = Y0 + (bb[1] - box[1]) / d
        nX1 = X1 - (box[2] - bb[2]) / a
        nY1 = Y1 - (box[3] - bb[3]) / d
        iX0, iY0, iX1, iY1 = int(round(nX0)), int(round(nY0)), int(round(nX1)), int(round(nY1))
        if iX1 - iX0 < 1 or iY1 - iY0 < 1:
            return hop
        bb = (a * iX0 + c, d * iY0 + e, a * iX1 + c, d * iY1 + e)
        bb = (max(bb[0], cx0), max(bb[1], cy0), min(bb[2], cx1), min(bb[3], cy1))
        if bb[2] - bb[0] <= 0 or bb[3] - bb[1] <= 0:
            return hop
        tile = src.resize((iX1 - iX0, iY1 - iY0), RS.BICUBIC, box=bb)
        X0, Y0 = iX0, iY0
    else:
        srcn = sp.muc_nhan(k)
        if cat:
            srcn = srcn.crop((int(x0s / f), int(y0s / f), int(math.ceil(x1s / f)), int(math.ceil(y1s / f))))
            Minv = M_dich(-int(x0s / f), -int(y0s / f)) @ Minv
        a, b, c = Minv[0]
        d, e, g = Minv[1]
        data = (a, b, a * X0 + b * Y0 + c, d, e, d * X0 + e * Y0 + g)
        tile = srcn.transform((X1 - X0, Y1 - Y0), TF.AFFINE, data, resample=RS.BILINEAR if (X1 - X0) * (Y1 - Y0) > 1.5e6 else RS.BICUBIC).convert("RGBA")
    if mo < 0.997:
        r, gg, bb_, al = tile.split()
        al = al.point(lambda v: int(v * mo + 0.5))
        tile = Image.merge("RGBA", (r, gg, bb_, al))
    canvas.alpha_composite(tile, (X0, Y0))
    return hop

# ----------------------------------------------------------------------------- dựng hình

def doc_anh(duong, can_rong=None, can_cao=None):
    if duong.lower().endswith((".svg", ".svgz")):
        try:
            import resvg_py
        except ImportError:
            raise SystemExit("Đọc .svg cần resvg-py: python -m pip install resvg-py (hoặc đổi svg sang png bằng hk-hinh-anh)")
        kw = {"svg_path": duong}
        if can_rong:
            kw["width"] = int(can_rong)
        elif can_cao:
            kw["height"] = int(can_cao)
        import io
        return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(**kw)))).convert("RGBA")
    im = Image.open(duong)
    im.load()
    return im.convert("RGBA")


def ve_sieu_mau(w, h, ham, ss=3):
    """Vẽ ở kích thước x3 rồi thu nhỏ -> cạnh mịn (Pillow không khử răng cưa hình)."""
    big = Image.new("RGBA", (max(1, int(w * ss)), max(1, int(h * ss))), (0, 0, 0, 0))
    ham(ImageDraw.Draw(big), ss)
    return big.resize((max(1, int(w)), max(1, int(h))), RS.LANCZOS)


def lam_nen(spec_nen, W, H, goc_dir):
    """Nền cảnh: màu, chuyển màu, toả sáng, hoặc ảnh tĩnh -> ảnh RGBA đúng kích thước khung."""
    if spec_nen is None:
        spec_nen = "#0b0d14"
    if isinstance(spec_nen, str):
        return Image.new("RGBA", (W, H), mau(spec_nen))
    if "anh" in spec_nen:
        im = doc_anh(os.path.join(goc_dir, spec_nen["anh"]))
        s = max(W / im.width, H / im.height)
        im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), RS.LANCZOS)
        return im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if "chuyen_mau" in spec_nen:
        cs = [np.array(mau(c), np.float32) for c in spec_nen["chuyen_mau"]]
        g = math.radians(spec_nen.get("goc", 90))
        dx, dy = math.sin(g), -math.cos(g)
        proj = (xx - W / 2) * dx + (yy - H / 2) * dy
        L = abs(W / 2 * dx) + abs(H / 2 * dy)
        p = np.clip((proj / max(L, 1) + 1) / 2, 0, 1)
    else:
        tt = spec_nen.get("toa_sang", ["#2a3a8a", "#07080f"])
        cs = [np.array(mau(c), np.float32) for c in tt]
        cx, cy = spec_nen.get("tam", [0.5, 0.35])
        r = math.hypot(max(cx, 1 - cx) * W, max(cy, 1 - cy) * H)
        p = np.clip(np.hypot(xx - cx * W, yy - cy * H) / r, 0, 1) ** spec_nen.get("mu", 0.9)
    n = len(cs) - 1
    seg = np.minimum((p * n).astype(np.int32), n - 1)
    u = (p * n - seg)[..., None]
    a = np.stack(cs)[seg]
    b = np.stack(cs)[seg + 1]
    arr = a + (b - a) * u
    arr += np.random.RandomState(7).uniform(-1.2, 1.2, arr.shape[:2] + (1,)).astype(np.float32)  # chống sọc dải màu
    arr[..., 3] = 255
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

# ----------------------------------------------------------------------------- lớp chữ

def tach_tu(s):
    return [w for w in re.split(r"[ \t]+", s) if w]


def la_tu_khoa(w, tk):
    g = re.sub(r"[^\w%]+", "", w.lower())
    return any(g == re.sub(r"[^\w%]+", "", k.lower()) for k in tk)


class LopChu:
    """Chữ chuyển động: tách thành đơn vị (từ / ký tự / dòng) để mỗi đơn vị có chuyển động riêng."""

    HIEU_UNG = {
        "khong": ("khoi", 0.0),
        "hien-tung-tu": ("tu", 0.07),
        "nay-tung-tu": ("tu", 0.07),
        "go-chu": ("ky_tu", 0.035),
        "truot-dong": ("dong", 0.12),
        "dap": ("khoi", 0.0),
        "chu-chay": ("ky_tu", 0.0),
        "dem-so": ("khoi", 0.0),
        "nhan-tu-khoa": ("tu", 0.06),
        "mo-dan": ("khoi", 0.0),
        "xao-tron": ("ky_tu", 0.03),
        "song": ("ky_tu", 0.035),
        "lat-chu": ("tu", 0.08),
        "nhoe-vao": ("tu", 0.07),
        "roi-tung-tu": ("tu", 0.08),
        "phong-tung-tu": ("tu", 0.08),
        "bay-tung-chu": ("ky_tu", 0.02),
        "gach-chan": ("tu", 0.06),
        "nhieu": ("tu", 0.04),
        "hien-mat-na": ("tu", 0.07),
        "tach-dong": ("dong", 0.1),
        "phong-chu-mo": ("ky_tu", 0.022),
    }
    DAI_DV = {"go-chu": 0.02, "dap": 0.5, "truot-dong": 0.7, "chu-chay": 0.75, "xao-tron": 0.5, "lat-chu": 0.6,
              "nhoe-vao": 0.65, "roi-tung-tu": 0.9, "bay-tung-chu": 0.8, "nhieu": 0.45, "hien-tung-tu": 0.6, "nay-tung-tu": 0.7,
              "hien-mat-na": 0.65, "tach-dong": 0.75, "phong-chu-mo": 0.6, "phong-tung-tu": 0.6, "gach-chan": 0.55}
    # cách rải thời điểm vào giữa các đơn vị: đều, nhanh dần (dồn về cuối), từ giữa ra, ngẫu nhiên
    SO_LE_MAC_DINH = {"ky_tu": "nhanh-dan", "tu": "deu", "dong": "deu", "khoi": "deu"}
    KY_TU_XAO = "ABCDEFGHKLMNPQRSTUVXYZ0123456789#$%&@*+=?"

    def __init__(self, L, ctx):
        kw = L.get("kieu_web")
        if kw and not (ctx.get("may_web") or MAY_WEB):
            ten = kw if isinstance(kw, str) else kw.get("mau_san", "")
            L = dict(XAP_XI_WEB.get(ten, {}), **L)
        self.L, self.ctx = L, ctx
        self.hu = L.get("hieu_ung", "hien-tung-tu")
        if self.hu not in self.HIEU_UNG:
            raise ValueError("Hiệu ứng chữ '%s' không có. Xem: motion.py mau" % self.hu)
        self.don_vi, tre = self.HIEU_UNG[self.hu]
        self.tre = L.get("tre_moi_don_vi", tre)
        self.so_le = L.get("so_le", self.SO_LE_MAC_DINH.get(self.don_vi, "deu"))
        self.dai_dv = L.get("dai_don_vi", self.DAI_DV.get(self.hu, 0.45))
        self.co = float(L.get("co", 96))
        self.fpath = tim_font(ten_font(L.get("font", ctx["font"]), ctx), ctx["goc"])
        self.f = font(self.fpath, self.co)
        cd = ctx.get("cd") or {}
        self.mau = mau(L.get("mau", cd.get("mau", {}).get("chu", "#ffffff")))
        self.mau_nhan = mau(L.get("mau_nhan", "#ffd60a"))
        self.tk = [nfc(k) for k in L.get("tu_khoa", [])]
        v = L.get("vien")
        self.vien = (mau(v.get("mau", "#000000")), int(v.get("day", max(2, self.co * 0.06)))) if v else None
        b = L.get("bong")
        self.bong = None
        bcd = cd.get("bong_chu", {"mo": 0.55, "nhoe_ti_le": 0.08, "lech_ti_le": 0.06})
        if b is None and bcd is False:
            b = False
        if b is not False and (b or L.get("bong_mac_dinh", True)):
            b = b if isinstance(b, dict) else {}
            bcd = bcd or {}
            self.bong = (mau(b.get("mau", "#000000"), b.get("mo", bcd.get("mo", 0.55))),
                         b.get("lech", [0, self.co * bcd.get("lech_ti_le", 0.06)]), b.get("nhoe", self.co * bcd.get("nhoe_ti_le", 0.08)))
        self.nen = L.get("nen_chu")  # {"mau","bo_goc","dem":[x,y]} hộp sau từng dòng
        self.to_mau = L.get("to_chuyen_mau")  # ["#màu trên", "#màu dưới", ...]: chữ tô chuyển màu
        self.to_anh = None
        if L.get("to_anh"):  # chữ tô bằng ảnh (mặt nạ chữ)
            self.to_anh = doc_anh(os.path.join(ctx["goc"], L["to_anh"]))
        ps = L.get("phat_sang")
        self.sang = (mau(ps.get("mau", "#ffd60a"), ps.get("mo", 0.9)), ps.get("do_lan", self.co * 0.18)) if ps else None
        v2 = L.get("vien_ngoai")
        self.vien2 = (mau(v2.get("mau", "#ffffff")), int(v2.get("day", max(3, self.co * 0.08)))) if v2 else None
        self.dong_cach = L.get("dong_cach", 1.12)
        self.gian_chu = L.get("gian_chu", 0)
        self.can = L.get("can", "giua")
        self.rong_toi_da = L.get("rong_toi_da", ctx["W"] * 0.84)
        if L.get("mot_dong"):  # thu nhỏ cỡ chữ cho vừa một dòng (số liệu, nhãn)
            for _ in range(30):
                if max(self.f.getlength(d) for d in nfc(str(L.get("noi_dung", ""))).split("\n")) <= self.rong_toi_da or self.co < 12:
                    break
                self.co *= 0.94
                self.f = font(self.fpath, self.co)
            self.rong_toi_da = 1e9
        self.noi_dung = nfc(L.get("noi_dung", ""))
        self._cache = {}
        self.dung(self.noi_dung)

    # -- dựng ảnh từng đơn vị
    def _anh_doan(self, s, c):
        key = (s, c)
        if key in self._cache:
            return self._cache[key]
        asc, desc = self.f.getmetrics()
        sw = self.vien[1] if self.vien else 0
        pad = int(sw + (self.bong[2] * 2 + max(abs(self.bong[1][0]), abs(self.bong[1][1])) if self.bong else 0) + self.co * 0.12) + 2
        w = int(math.ceil(self.f.getlength(s))) + 2 * pad
        h = int(asc + desc + self.co * 0.3) + 2 * pad
        top = pad + int(self.co * 0.3)
        if self.sang:
            pad += int(self.sang[1] * 2)
            w += int(self.sang[1] * 4)
            h += int(self.sang[1] * 4)
            top += int(self.sang[1] * 2)
        if self.vien2:
            pad += self.vien2[1]
            w += 2 * self.vien2[1]
            h += 2 * self.vien2[1]
            top += self.vien2[1]
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        goc_chu = (pad, top + asc)
        if self.sang:  # phát sáng: bản chữ màu sáng, làm mờ, đặt dưới
            gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(gl).text(goc_chu, s, font=self.f, fill=self.sang[0], anchor="ls", stroke_width=sw + 2, stroke_fill=self.sang[0])
            gl = gl.filter(ImageFilter.GaussianBlur(self.sang[1]))
            im.alpha_composite(gl)
            im.alpha_composite(gl)
        if self.bong:
            sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(sh).text((pad + self.bong[1][0], top + asc + self.bong[1][1]), s, font=self.f, fill=self.bong[0],
                                    anchor="ls", stroke_width=sw, stroke_fill=self.bong[0])
            if self.bong[2] > 0.5:
                sh = sh.filter(ImageFilter.GaussianBlur(self.bong[2]))
            im.alpha_composite(sh)
        if self.vien2:  # viền ngoài thứ hai (kiểu sticker)
            ImageDraw.Draw(im).text(goc_chu, s, font=self.f, fill=self.vien2[0], anchor="ls",
                                    stroke_width=sw + self.vien2[1], stroke_fill=self.vien2[0])
        if self.to_mau or self.to_anh:
            if self.vien:
                ImageDraw.Draw(im).text(goc_chu, s, font=self.f, fill=self.vien[0], anchor="ls", stroke_width=sw, stroke_fill=self.vien[0])
            mk = Image.new("L", (w, h), 0)
            ImageDraw.Draw(mk).text(goc_chu, s, font=self.f, fill=255, anchor="ls")
            if self.to_anh is not None:
                tx = self.to_anh
                sc_ = max(w / tx.width, h / tx.height)
                fill = tx.resize((max(1, int(tx.width * sc_ + 1)), max(1, int(tx.height * sc_ + 1))), RS.LANCZOS).crop((0, 0, w, h))
            else:
                l_, t2, r_, b_ = self.f.getbbox(s, anchor="ls")
                y0, y1 = top + asc + t2, top + asc + b_
                cs = [np.array(mau(x), np.float32) for x in self.to_mau]
                yy = np.clip((np.arange(h, dtype=np.float32) - y0) / max(y1 - y0, 1), 0, 1)
                n = len(cs) - 1
                seg = np.minimum((yy * n).astype(np.int32), n - 1)
                u = (yy * n - seg)[:, None]
                st = np.stack(cs)
                col = st[seg] + (st[seg + 1] - st[seg]) * u
                fill = Image.fromarray(np.repeat(col[:, None, :], w, axis=1).astype(np.uint8), "RGBA")
            fill = fill.convert("RGBA")
            fill.putalpha(ImageChops_multiply(fill.split()[3], mk))
            im.alpha_composite(fill)
        else:
            ImageDraw.Draw(im).text(goc_chu, s, font=self.f, fill=c, anchor="ls",
                                    stroke_width=sw, stroke_fill=self.vien[0] if self.vien else None)
        spr = Sprite(im)
        l, t_, r, b = self.f.getbbox(s, anchor="ls")
        spr.muc_chu = (pad + l, top + asc + t_, pad + r, top + asc + b)
        spr.chu = s  # hộp mực chữ thật (kể cả dấu)
        sp = (spr, pad, top)
        self._cache[key] = sp
        return sp

    def dung(self, noi_dung):
        """Xếp chữ thành dòng; trả về đơn vị với toạ độ trong khối chữ."""
        f, asc, desc = self.f, *self.f.getmetrics()
        lh = (asc + desc) * self.dong_cach
        space = f.getlength(" ") + self.gian_chu
        def xep(gioi_han):
            out = []
            for doan in noi_dung.split("\n"):
                cur, cur_w = [], 0.0
                for w in tach_tu(doan):
                    ww = f.getlength(w)
                    if cur and cur_w + space + ww > gioi_han:
                        out.append(cur)
                        cur, cur_w = [], 0.0
                    cur.append(w)
                    cur_w += (space if len(cur) > 1 else 0) + ww
                out.append(cur)
            return out
        dong = xep(self.rong_toi_da)
        if self.L.get("can_dong", True) and len(dong) > 1:
            # cân dòng: thu hẹp dần bề rộng mà không tăng số dòng -> không bị một chữ lẻ ở dòng cuối
            lo, hi = self.rong_toi_da * 0.4, self.rong_toi_da
            for _ in range(14):
                mid = (lo + hi) / 2
                if len(xep(mid)) > len(dong):
                    lo = mid
                else:
                    hi = mid
            dong = xep(hi)
        rong = [sum(f.getlength(w) for w in d) + space * max(0, len(d) - 1) for d in dong]
        bw = max(rong + [1])
        bh = lh * len(dong)
        self.bw, self.bh, self.lh = bw, bh, lh
        dv, chi_so = [], 0
        for i, d in enumerate(dong):
            x = {"trai": 0, "phai": bw - rong[i]}.get(self.can, (bw - rong[i]) / 2)
            y = i * lh
            if self.nen:
                dem = self.nen.get("dem", [self.co * 0.28, self.co * 0.12])
                nw, nh = rong[i] + 2 * dem[0], lh * 0.92 + dem[1]
                bo = self.nen.get("bo_goc", self.co * 0.18)
                cn = mau(self.nen.get("mau", "#000000cc"))
                im = ve_sieu_mau(nw, nh, lambda dr, ss: dr.rounded_rectangle([0, 0, nw * ss - 1, nh * ss - 1], radius=bo * ss, fill=cn))
                dv.append({"sp": Sprite(im), "ox": x - dem[0], "oy": y - dem[1] * 0.3 + lh * 0.04, "k": i, "dong": i, "loai": "nen"})
            if self.don_vi == "dong":
                s = " ".join(d)
                sp, pad, top = self._anh_doan(s, self.mau)
                dv.append({"sp": sp, "ox": x - pad, "oy": y - top + (lh - (asc + desc)) / 2 - self.co * 0.0, "k": i, "dong": i, "loai": "chu",
                           "o": (x, y, rong[i], lh)})
                continue
            for w in d:
                c = self.mau_nhan if (self.tk and la_tu_khoa(w, self.tk)) else self.mau
                ww = f.getlength(w)
                if self.hu == "nhan-tu-khoa" and self.tk and la_tu_khoa(w, self.tk):
                    pw, ph = ww + self.co * 0.3, lh * 0.82
                    cn = mau(self.L.get("mau_vach", "#ff375f"))
                    im = ve_sieu_mau(pw, ph, lambda dr, ss, pw=pw, ph=ph: dr.rounded_rectangle([0, 0, pw * ss - 1, ph * ss - 1], radius=self.co * 0.12 * ss, fill=cn))
                    dv.append({"sp": Sprite(im), "ox": x - self.co * 0.15, "oy": y + lh * 0.07, "k": chi_so, "dong": i, "loai": "vach"})
                    c = mau(self.L.get("mau_chu_tren_vach", "#ffffff"))
                if self.don_vi == "ky_tu":
                    cx = x
                    for ch in w:
                        sp, pad, top = self._anh_doan(ch, c)
                        dv.append({"sp": sp, "ox": cx - pad, "oy": y - top + (lh - (asc + desc)) / 2, "k": chi_so, "dong": i, "loai": "chu",
                                   "chu": ch, "mau": c, "cx": cx + f.getlength(ch) / 2})
                        cx += f.getlength(ch) + self.gian_chu
                        chi_so += 1
                    chi_so += 1  # khoảng trắng = một nhịp gõ
                else:
                    sp, pad, top = self._anh_doan(w, c)
                    dv.append({"sp": sp, "ox": x - pad, "oy": y - top + (lh - (asc + desc)) / 2, "k": chi_so, "dong": i, "loai": "chu"})
                    chi_so += 1
                x += ww + space
            if self.hu == "gach-chan":  # gạch chân cả dòng, vẽ dần sau khi chữ hiện
                gw, gh = rong[i] + self.co * 0.1, max(4, self.co * 0.09)
                cg = mau(self.L.get("mau_vach", "#ffd60a"))
                im = ve_sieu_mau(gw, gh, lambda dr, ss, gw=gw, gh=gh: dr.rounded_rectangle([0, 0, gw * ss - 1, gh * ss - 1], radius=gh * ss / 2, fill=cg))
                x0 = {"trai": 0, "phai": bw - rong[i]}.get(self.can, (bw - rong[i]) / 2)
                dv.append({"sp": Sprite(im), "ox": x0 - self.co * 0.05, "oy": y + lh * 0.9, "k": -1, "dong": i, "loai": "gach"})
        self.dv = dv
        self.n = max([u["k"] for u in dv] + [0]) + 1
        self._hat = np.random.RandomState(len(noi_dung) * 7 + 3).uniform(-1, 1, (max(self.n, 1), 3))
        return dv

    def thoi_gian_vao(self):
        """Thời gian hiện hết chữ (để chọn lúc chụp kiểm tra, và để ước lượng tốc độ đọc)."""
        t = self.tre * max(self.n - 1, 0) + self.dai_dv
        return t + 0.45 if self.hu == "gach-chan" else t

    def _mo(self, sp, r):
        """Bản làm mờ của sprite (đã lưu sẵn theo mức) cho hiệu ứng nhoè vào."""
        if r < 0.6:
            return sp
        key = ("mo", id(sp), int(r))
        if key not in self._cache:
            n = Sprite(sp.img.filter(ImageFilter.GaussianBlur(int(r))))
            for k_ in ("muc_chu", "chu"):
                if hasattr(sp, k_):
                    setattr(n, k_, getattr(sp, k_))
            self._cache[key] = n
        return self._cache[key]

    def _bd_dv(self, k):
        """Lúc đơn vị thứ k bắt đầu vào. Tổng khoảng rải vẫn là tre*(n-1) nên thời gian hiện hết không đổi."""
        n = max(self.n, 1)
        if n <= 1 or k <= 0:
            return self.tre * max(k, 0) if self.so_le == "deu" else 0.0
        T = self.tre * (n - 1)
        u = k / (n - 1)
        kieu = self.so_le
        if kieu == "nhanh-dan":
            return T * ease("nhan-manh")(u) * 0.85 + T * 0.15 * u
        if kieu == "cham-dan":
            return T * u * u
        if kieu == "giua-ra":
            c = (n - 1) / 2.0
            return T * abs(k - c) / max(c, 1e-6) * 0.6
        if kieu == "ngau-nhien":
            return T * 0.7 * ((k * 0.618034) % 1.0)
        return self.tre * k

    def don_vi_tai(self, tl):
        """Trả về list (unit, dx, dy, scale, rot, mo, cat) theo thời gian cục bộ tl (giây từ lúc chữ bắt đầu)."""
        out = []
        if self.hu == "dem-so":
            m = re.search(r"\d[\d.,]*\d|\d", self.noi_dung)
            if m:
                so, tp = doc_so(m.group(0))
                p = ease(self.L.get("easing_dem", "nhan-manh"))(kep(tl / max(self.L.get("dai_dem", 1.2), 1e-3)))
                v = so * p
                s_so = fmt_so(v, tp) if (so >= 1000 or tp) else str(int(round(v)))
                s = self.noi_dung[:m.start()] + s_so + self.noi_dung[m.end():]
                if s != getattr(self, "_s_dem", None):
                    self._s_dem = s
                    self.dung(s)
        for u in self.dv:
            k = u["k"]
            st = self._bd_dv(k) if u["loai"] in ("chu", "vach") else self.tre * k
            p = kep((tl - st) / max(self.dai_dv, 1e-4))
            dx = dy = rot = 0.0
            sc, mo, cat = 1.0, 1.0, None
            hu = self.hu
            if u["loai"] == "vach":
                e = ease("outQuart")(kep((tl - st - 0.1) / 0.35))
                cat = (0, 0, u["sp"].w * e, u["sp"].h)
                mo = 1.0 if e > 0 else 0.0
            elif u["loai"] == "nen":
                e = ease("outQuart")(kep((tl - self.tre * k) / 0.4))
                cat = (0, 0, u["sp"].w * e, u["sp"].h)
            elif hu in ("hien-tung-tu", "nhan-tu-khoa"):
                e = ease("nhan-manh-vao")(p)
                mo, dy = ease("chuan-vao")(kep(p * 1.6)), (1 - e) * self.co * 0.5
            elif hu == "nay-tung-tu":
                e = ease("lo-xo")(p)
                sc = max(0.0, 0.35 + 0.65 * e)
                dy = (1 - min(e, 1.0)) * self.co * 0.25
                mo = kep(p * 4)
            elif hu == "hien-mat-na":  # từng từ trồi lên sau một mép che vô hình
                e = ease("nhan-manh-vao")(p)
                d = (1 - e) * u["sp"].h
                cat = (0, 0, u["sp"].w, u["sp"].h - d)
                dy = d
            elif hu == "tach-dong":  # các dòng lướt vào từ hai bên xen kẽ, hơi nhoè khi đang chạy
                e = ease("nhan-manh-vao")(p)
                dx = (1 if u["dong"] % 2 == 0 else -1) * (1 - e) * self.co * 4
                mo = ease("chuan-vao")(kep(p * 1.5))
                if e < 0.97:
                    u = dict(u, sp=self._mo(u["sp"], round((1 - e) * self.co * 0.12 / 2) * 2))
            elif hu == "phong-chu-mo":  # từng ký tự từ to, mờ, trong suốt về rõ nét
                e = ease("nhan-manh-vao")(p)
                sc, mo = 1 + 0.5 * (1 - e), ease("chuan-vao")(kep(p * 1.4))
                if e < 0.97:
                    u = dict(u, sp=self._mo(u["sp"], round((1 - e) * self.co * 0.14 / 2) * 2))
            elif hu == "go-chu":
                mo = 1.0 if tl >= st else 0.0
            elif hu == "truot-dong":
                e = ease("nhan-manh")(p)
                d = (1 - e) * u["sp"].h
                cat = (0, 0, u["sp"].w, u["sp"].h - d)
                dy = d
            elif hu == "dap":
                e = ease("lo-xo-nhe")(p)
                sc = 1 + 0.9 * (1 - e)
                mo = kep(p * 5)
            elif hu == "chu-chay":
                e = ease("nhan-manh-vao")(p)
                dx = (u["ox"] - self.bw / 2) * 0.9 * (1 - e)
                mo = e
            elif hu == "mo-dan":
                e = ease("nhan-manh")(p)
                mo, sc = e, 1.08 - 0.08 * e
            elif u["loai"] == "gach":
                st2 = self.tre * max(self.n - 1, 0) + self.dai_dv * 0.6
                e = ease("nhan-manh")(kep((tl - st2) / 0.5))
                cat = (0, 0, u["sp"].w * e, u["sp"].h)
                mo = 1.0 if e > 0 else 0.0
            elif hu in ("gach-chan",):
                e = ease("nhan-manh-vao")(p)
                mo, dy = ease("chuan-vao")(kep(p * 1.6)), (1 - e) * self.co * 0.4
            elif hu == "xao-tron":
                mo = 1.0 if tl >= st else 0.0
                if 0 < p < 1 and u.get("chu", " ").strip():
                    r = np.random.RandomState(int(tl * 24) * 131 + k)
                    ch = self.KY_TU_XAO[r.randint(len(self.KY_TU_XAO))]
                    u = dict(u, sp=self._anh_doan(ch, u.get("mau", self.mau))[0])
                    mo = 0.75
            elif hu == "song":
                e = ease("outCubic")(p)
                mo = e
                dy = (1 - e) * self.co * 0.6 + self.co * 0.07 * math.sin(2 * math.pi * 1.1 * tl - k * 0.5) * e
            elif hu == "lat-chu":
                sy = max(0.0, ease("lo-xo")(p))
                sc = (1.0, sy)
                mo = kep(p * 3)
            elif hu == "nhoe-vao":
                e = ease("nhan-manh-vao")(p)
                mo, sc = e, 1.06 - 0.06 * e
                u = dict(u, sp=self._mo(u["sp"], round((1 - e) * self.co * 0.16 / 2) * 2))
            elif hu == "roi-tung-tu":
                dy = -(1 - ease("lo-xo-nay")(p)) * self.co * 1.4
                mo = kep(p * 4)
            elif hu == "phong-tung-tu":
                e = ease("nhan-manh-vao")(p)
                sc, mo = 1 + 1.2 * (1 - e), ease("chuan-vao")(kep(p * 2.2))
            elif hu == "bay-tung-chu":
                e = ease("nhan-manh-vao")(p)
                hs = self._hat[k % len(self._hat)]
                dx = hs[0] * self.co * 3 * (1 - e)
                dy = hs[1] * self.co * 3 * (1 - e)
                rot, mo = hs[2] * 120 * (1 - e), e
            elif hu == "nhieu":
                mo = 1.0 if tl >= st else 0.0
                if 0 < p < 1:
                    r = np.random.RandomState(int(tl * 30) * 17 + k)
                    dx = r.uniform(-1, 1) * self.co * 0.35 * (1 - p)
                    dy = r.uniform(-1, 1) * self.co * 0.08 * (1 - p)
                    mo = 1.0 if r.rand() > 0.3 * (1 - p) else 0.25
            out.append((u, dx, dy, sc, rot, mo, cat))
        return out


# ----------------------------------------------------------------------------- lớp

VAO_RA = ("mo", "truot-len", "truot-xuong", "truot-trai", "truot-phai", "phong-to", "thu-nho", "nay", "xoay-vao", "quet-phai", "quet-len")


def hieu_vao_ra(kieu, p, W, H, dist=None):
    """p = 0 (chưa vào) .. 1 (đã vào hẳn). Trả về dx, dy, scale, rot, mo, lo (phần lộ 0..1, hướng)."""
    d = dist if dist is not None else H * 0.06
    dx = dy = rot = 0.0
    sc, mo, lo = 1.0, 1.0, None
    if kieu == "mo":
        mo = p
    elif kieu == "truot-len":
        dy, mo = (1 - p) * d, kep(p * 1.6)
    elif kieu == "truot-xuong":
        dy, mo = -(1 - p) * d, kep(p * 1.6)
    elif kieu == "truot-trai":
        dx, mo = (1 - p) * d * 1.4, kep(p * 1.6)
    elif kieu == "truot-phai":
        dx, mo = -(1 - p) * d * 1.4, kep(p * 1.6)
    elif kieu == "phong-to":
        sc, mo = 0.55 + 0.45 * p, kep(p * 1.5)
    elif kieu == "thu-nho":
        sc, mo = 1.5 - 0.5 * p, kep(p * 1.5)
    elif kieu == "nay":
        sc, mo = max(0.0, 0.3 + 0.7 * p), kep(p * 4)
    elif kieu == "xoay-vao":
        rot, sc, mo = -14 * (1 - p), 0.8 + 0.2 * p, kep(p * 1.5)
    elif kieu == "quet-phai":
        lo = ("ngang", p)
    elif kieu == "quet-len":
        lo = ("doc", p)
    else:
        raise ValueError("Kiểu vào/ra '%s' không có. Có: %s" % (kieu, ", ".join(VAO_RA)))
    return dx, dy, sc, rot, mo, lo


def duong_cong_mem(pts, n=12):
    """Đường cong mềm đi qua các điểm (Catmull-Rom, kẹp để không vọt quá đáy/đỉnh)."""
    if len(pts) < 3:
        return list(pts)
    ys = [p[1] for p in pts]
    lo, hi = min(ys), max(ys)
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(n):
            t = j / n
            t2, t3 = t * t, t * t * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, min(max(y, lo), hi)))
    out.append(pts[-1])
    return out


def cat_duong(pts, q):
    """Phần đầu của đường gấp khúc ứng với tỉ lệ độ dài q (0..1)."""
    if q >= 1 or len(pts) < 2:
        return list(pts)
    seg = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    can = sum(seg) * max(q, 0)
    ve = [pts[0]]
    for i, s_ in enumerate(seg):
        if can <= 0:
            break
        if can >= s_:
            ve.append(pts[i + 1])
            can -= s_
        else:
            f = can / max(s_, 1e-9)
            ve.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
            can = 0
    return ve


class Lop:
    def __init__(self, L, ctx, idx, canh_dai):
        self.L, self.ctx, self.idx = L, ctx, idx
        W, H = ctx["W"], ctx["H"]
        self.loai = L.get("loai", "anh")
        self.ten = L.get("ten", "%s_%d" % (self.loai, idx))
        self.bd = float(L.get("bd", 0))
        self.kt = float(L.get("kt", canh_dai))
        self.z = float(L.get("z", 1.0))
        vt = L.get("vi_tri")
        if isinstance(vt, str):
            vt = {"tren": [0.5, 0.2], "giua": [0.5, 0.5], "duoi": [0.5, 0.72], "duoi-cung": [0.5, 0.82]}[vt]
            self.x0, self.y0 = vt[0] * W, vt[1] * H
        elif isinstance(vt, list):
            self.x0, self.y0 = vt
        else:
            self.x0, self.y0 = L.get("x", W / 2), L.get("y", H / 2)
        self.tl0 = float(L.get("tl", 1.0))
        self.xoay0 = float(L.get("xoay", 0.0))
        self.mo0 = float(L.get("mo", 1.0))
        self.kf = L.get("kf", {})
        self.vao, self.ra = L.get("vao"), L.get("ra")
        self.lien_tuc = L.get("lien_tuc", [])
        if isinstance(self.lien_tuc, dict):
            self.lien_tuc = [self.lien_tuc]
        self.chu = None
        self.video = None
        self.hat = None
        self.neo = L.get("neo", [0.5, 0.5])
        goc = ctx["goc"]
        if self.loai == "chu":
            self.chu = LopChu(L, ctx)
            self.neo = L.get("neo", [{"trai": 0, "phai": 1}.get(self.chu.can, 0.5), 0.5])
        elif self.loai == "anh":
            p = os.path.join(goc, L["file"])
            if not os.path.isfile(p):
                raise FileNotFoundError("Không thấy ảnh: %s" % p)
            im = doc_anh(p, L.get("rong", W * 1.6) if p.lower().endswith(".svg") else None)
            self.sp = Sprite(self._co_kich_thuoc(im))
        elif self.loai == "hinh":
            self.sp = Sprite(self._ve_hinh())
        elif self.loai == "hat":
            self._tao_hat()
        elif self.loai == "video":
            self._mo_video()
        elif self.loai == "dua-cot":  # biểu đồ cột đua theo thời gian (vẽ lại mỗi khung)
            self._chuan_bi_dua()
            self.ve_dong = self._ve_dua
            self.sp = Sprite(self._ve_dua(self.bd))
        elif self.loai == "chuoi-anh":  # chuỗi ảnh PNG (có nền trong) chạy theo khung hình
            d = os.path.join(goc, L["thu_muc"])
            self.video = sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith((".png", ".jpg", ".webp")))
            if not self.video:
                raise RuntimeError("Thư mục chuỗi ảnh trống: %s" % d)
            self._vid_k = -1
            self.sp = Sprite(Image.open(self.video[0]).convert("RGBA"))
            if L.get("rong"):
                self.ti_le_dung = float(L["rong"]) / self.sp.w
        else:
            raise ValueError("Loại lớp '%s' không có (anh, chu, hinh, hat, video, chuoi-anh, dua-cot, khoi; lottie và shader cần máy dựng web)" % self.loai)

    def _co_kich_thuoc(self, im):
        W, H = self.ctx["W"], self.ctx["H"]
        L = self.L
        vua = L.get("vua")
        if vua in ("phu", "vua"):
            du = L.get("du_phong", 0.12 if vua == "phu" else 0.0)
            # lớp xa (z lớn) ít bị camera đẩy hơn nhưng vẫn cần dư một chút
            s = (max if vua == "phu" else min)(W / im.width, H / im.height) * (1 + du)
        elif "rong" in L:
            s = L["rong"] / im.width
        elif "cao" in L:
            s = L["cao"] / im.height
        else:
            s = 1.0
        s *= self.ctx.get("phong_anh", 1.0)  # dựng ảnh lớn hơn khi camera zoom mạnh để không vỡ
        if abs(s - 1) > 1e-3:
            im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), RS.LANCZOS)
        self.ti_le_dung = 1.0 / self.ctx.get("phong_anh", 1.0)
        return im

    def _ve_hinh(self):
        L = self.L
        dang = L.get("dang", "chu-nhat")
        c = mau(L.get("mau", "#ffffff"))
        v = L.get("vien")
        vc, vd = (mau(v.get("mau", "#000")), v.get("day", 4)) if v else (None, 0)
        if dang in ("chu-nhat", "thanh"):
            w, h = L.get("rong", 400), L.get("cao", 120)
            bo = L.get("bo_goc", 0)
            return ve_sieu_mau(w, h, lambda d, s: d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=bo * s, fill=c,
                                                                      outline=vc, width=int(vd * s)))
        if dang == "the":  # thẻ hiện đại: bo góc, bóng mềm nhiều lớp, viền sáng mảnh, có thể kính mờ phía sau
            cd = self.ctx.get("cd") or {}
            cm = cd.get("mau", {})
            w, h = float(L.get("rong", 600)), float(L.get("cao", 300))
            bo = L.get("bo_goc", cd.get("bo_goc", 24))
            c = mau(L.get("mau", cm.get("the", "#1a1b2ecc")))
            vien = L.get("vien_sang", cm.get("vien_the", "#ffffff1f"))
            bg = L.get("bong", {"mo": 0.38, "nhoe": max(12, min(w, h) * 0.09), "lech": [0, max(6, min(w, h) * 0.05)]})
            P = int((bg.get("nhoe", 30) * 2 + max(abs(v) for v in bg.get("lech", [0, 0])) + 4) if bg else 2)
            self.pad_the = P
            W2, H2 = int(w + 2 * P), int(h + 2 * P)
            im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            if bg:
                sh = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
                lx, ly = bg.get("lech", [0, 12])
                ImageDraw.Draw(sh).rounded_rectangle([P + lx, P + ly, P + lx + w, P + ly + h], radius=bo,
                                                     fill=mau(bg.get("mau", "#000000"), bg.get("mo", 0.38)))
                sh = sh.filter(ImageFilter.GaussianBlur(bg.get("nhoe", 30)))
                im.alpha_composite(sh)
            cm2 = L.get("chuyen_mau")
            if cm2:  # nền thẻ chuyển màu từ trên xuống
                cs = [np.array(mau(x), np.float32) for x in cm2]
                yy = np.linspace(0, 1, max(int(h), 2), dtype=np.float32)
                n_ = len(cs) - 1
                seg = np.minimum((yy * n_).astype(np.int32), n_ - 1)
                uu = (yy * n_ - seg)[:, None]
                st = np.stack(cs)
                col = st[seg] + (st[seg + 1] - st[seg]) * uu
                fill = Image.fromarray(np.repeat(col[:, None, :], max(int(w), 2), axis=1).astype(np.uint8), "RGBA")
                mk = ve_sieu_mau(w, h, lambda d, s_: d.rounded_rectangle([0, 0, w * s_ - 1, h * s_ - 1], radius=bo * s_, fill=(255, 255, 255, 255)))
                fill = fill.resize(mk.size)
                fill.putalpha(ImageChops_multiply(fill.split()[3], mk.split()[3]))
                im.alpha_composite(fill, (P, P))
            else:
                im.alpha_composite(ve_sieu_mau(w, h, lambda d, s_: d.rounded_rectangle([0, 0, w * s_ - 1, h * s_ - 1], radius=bo * s_, fill=c)), (P, P))
            if vien:
                vd_ = L.get("day_vien", 1.5)
                im.alpha_composite(ve_sieu_mau(w, h, lambda d, s_: d.rounded_rectangle([0, 0, w * s_ - 1, h * s_ - 1], radius=bo * s_,
                                                                                         outline=mau(vien), width=max(1, int(vd_ * s_)))), (P, P))
            self.kinh = float(L.get("kinh", cd.get("kinh", 0) if L.get("kinh_mac_dinh", True) else 0))
            if self.kinh > 0:  # mặt nạ bo góc cho phần kính mờ
                self.mat_na_the = ve_sieu_mau(w, h, lambda d, s_: d.rounded_rectangle([0, 0, w * s_ - 1, h * s_ - 1], radius=bo * s_,
                                                                                     fill=(255, 255, 255, 255))).split()[3]
                self.kt_the = (w, h)
            return im
        if dang == "tam-giac":  # mũi tên tam giác (tăng: lên, giảm: xuống)
            w = float(L.get("rong", 40))
            h = float(L.get("cao", w * 0.86))
            len_ = L.get("huong", "len") == "len"
            bo = w * 0.12
            def ham(d, s_):
                pts = [(w / 2, 0), (w, h), (0, h)] if len_ else [(0, 0), (w, 0), (w / 2, h)]
                d.polygon([(x * s_, y * s_) for x, y in pts], fill=c)
                d.line([(x * s_, y * s_) for x, y in pts + [pts[0]]], fill=c, width=int(bo * s_), joint="curve")
            return ve_sieu_mau(w + 2, h + 2, ham)
        if dang == "do-thi":  # đường biểu đồ cong mềm, vẽ dần, có vùng màu mờ bên dưới
            self.diem_dt = [tuple(p_) for p_ in L["diem"]]
            self.kt_dt = (float(L.get("rong", 800)), float(L.get("cao", 500)))
            self._duong_mem = duong_cong_mem(self.diem_dt, 14)
            self._cache_dt = {}
            self.ve_dong = lambda t: self._ve_do_thi(noi_suy(self.kf.get("ve"), t, 1.0))
            return self._ve_do_thi(1.0)
        if dang == "mo-dan":  # dải màu mờ dần (đặt sau chữ trên ảnh rối)
            w, h = int(L.get("rong", 1080)), int(L.get("cao", 600))
            c4 = np.array(mau(L.get("mau", "#000000cc")), np.float32)
            g = np.linspace(1, 0, h, dtype=np.float32) if L.get("huong", "tren") == "tren" else np.linspace(0, 1, h, dtype=np.float32)
            if L.get("huong") == "giua":
                g = 1 - np.abs(np.linspace(-1, 1, h, dtype=np.float32))
            g = g ** 1.4
            arr = np.zeros((h, w, 4), np.uint8)
            arr[..., :3] = c4[:3].astype(np.uint8)
            arr[..., 3] = (g[:, None] * c4[3]).astype(np.uint8)
            return Image.fromarray(arr, "RGBA")
        if dang == "tron":
            r = L.get("ban_kinh", 100)
            return ve_sieu_mau(2 * r, 2 * r, lambda d, s: d.ellipse([0, 0, 2 * r * s - 1, 2 * r * s - 1], fill=c, outline=vc, width=int(vd * s)))
        if dang == "cung":
            self._cache_cung = {}
            return self._ve_cung(1.0)
        if dang == "duong":
            self.diem = [tuple(p) for p in L.get("diem", [[0, 0], [300, 0]])]
            xs, ys = [p[0] for p in self.diem], [p[1] for p in self.diem]
            day = L.get("day", 10)
            self.goc_duong = (min(xs) - day, min(ys) - day)
            self.kt_duong = (max(xs) - min(xs) + 2 * day, max(ys) - min(ys) + 2 * day)
            self._cache_duong = {}
            return self._ve_duong(1.0)
        raise ValueError("Dạng hình '%s' không có (chu-nhat, thanh, the, tron, duong, cung, tam-giac, do-thi, mo-dan)" % dang)

    def _ve_cung(self, phan):
        """Cung tròn (vòng) vẽ dần từ góc bắt đầu theo chiều kim đồng hồ."""
        q = round(kep(phan) * 1440) / 1440  # 0,25 độ: đủ mịn để cung chạy chậm cuối đà vẫn nhích mỗi khung
        if q in self._cache_cung:
            return self._cache_cung[q]
        if len(self._cache_cung) > 48:
            self._cache_cung.clear()
        L = self.L
        r, day = L.get("ban_kinh", 160), L.get("day", 28)
        c = mau(L.get("mau", "#ffd60a"))
        g0 = L.get("goc_bd", -90)

        def ham(d, ss):
            if q > 0.001:
                d.arc([day / 2 * ss, day / 2 * ss, (2 * r - day / 2) * ss, (2 * r - day / 2) * ss], g0, g0 + 360 * q, fill=c, width=int(day * ss))
                if L.get("dau_tron", True):
                    for gg in (g0, g0 + 360 * q):
                        a = math.radians(gg)
                        cx, cy = r + (r - day / 2) * math.cos(a), r + (r - day / 2) * math.sin(a)
                        d.ellipse([(cx - day / 2) * ss, (cy - day / 2) * ss, (cx + day / 2) * ss, (cy + day / 2) * ss], fill=c)
        im = ve_sieu_mau(2 * r, 2 * r, ham)
        self._cache_cung[q] = im
        return im

    def _chuan_bi_dua(self):
        L, ctx = self.L, self.ctx
        cd = ctx.get("cd") or {}
        cm = cd.get("mau", {})
        self.dua_ky = [str(k) for k in L["ky"]]
        self.dua_muc = L["muc"]
        pal = L.get("bang_mau") or cd.get("bieu_do") or BANG_PHAN_LOAI.get("observable10") or ["#8b8dff"]
        self.dua_mau = [mau(m.get("mau") or pal[i % len(pal)]) for i, m in enumerate(self.dua_muc)]
        self.dua_n = int(L.get("so_hien", min(8, len(self.dua_muc))))
        self.dua_w, self.dua_h = float(L.get("rong", ctx["W"] * 0.86)), float(L.get("cao", ctx["H"] * 0.42))
        self.dua_moi = float(L.get("moi_ky", 1.2))
        fs = ten_font("nhan", ctx), ten_font("so", ctx)
        hang = self.dua_h / self.dua_n
        self.dua_f_ten = font(tim_font(fs[0], ctx["goc"]), max(18, hang * 0.38))
        self.dua_f_so = font(tim_font(fs[1], ctx["goc"]), max(18, hang * 0.4))
        self.dua_f_ky = font(tim_font(fs[1], ctx["goc"]), self.dua_h * 0.16)
        self.dua_c_chu, self.dua_c_phu = mau(cm.get("chu", "#ffffff")), mau(cm.get("chu_phu", "#b0b4ba"), 0.55)
        self.dua_tp = max([doc_so(v)[1] if isinstance(v, str) else (0 if float(v) == int(float(v)) else 1)
                           for m in self.dua_muc for v in m["gia_tri"]] + [0])
        tat_ca = [abs(float(doc_so(v)[0]) if isinstance(v, str) else float(v)) for m in self.dua_muc for v in m["gia_tri"]] or [0]
        self.dua_gon = max(tat_ca) >= 10000  # số lớn: hiện gọn 1,2 tr / 860k
        self.dua_dv = str(L.get("don_vi", ""))
        mau_so = [self._so_dua(v) for v in tat_ca] + [("888,8" if self.dua_gon else "8" * len(str(int(max(tat_ca))))) + "k" * self.dua_gon]
        self.dua_cho_so = max(self.dua_f_so.getlength(x) for x in mau_so) + 40  # chừa chỗ bên phải cho số dài nhất

    def _so_dua(self, v):
        if self.dua_gon:
            return _gon_so(v, self.dua_dv)
        return fmt_so(v, self.dua_tp) + self.dua_dv

    def _ve_dua(self, t):
        nk = len(self.dua_ky)
        pk = kep((t - self.bd - 0.3) / self.dua_moi, 0, nk - 1)
        i0 = int(math.floor(pk))
        i1 = min(i0 + 1, nk - 1)
        e = ease("inOutSine")(pk - i0)
        vals = []
        for m in self.dua_muc:
            gv = [float(doc_so(v)[0]) if isinstance(v, str) else float(v) for v in m["gia_tri"]]
            vals.append(gv[i0] + (gv[i1] - gv[i0]) * e)
        def hang(i):
            gv = [(float(doc_so(m["gia_tri"][i])[0]) if isinstance(m["gia_tri"][i], str) else float(m["gia_tri"][i]), j)
                  for j, m in enumerate(self.dua_muc)]
            return {j: r for r, (_, j) in enumerate(sorted(gv, key=lambda x: -x[0]))}
        h0, h1 = hang(i0), hang(i1)
        eh = ease("nhan-manh")(kep((pk - i0) * 1.4))
        vmax = max(vals + [1e-9])
        w, h = self.dua_w, self.dua_h
        n = self.dua_n
        hg = h / n
        dai_ky = h * 0.2  # dải riêng bên dưới cho nhãn kỳ, không đè lên cột
        ss = 2
        im = Image.new("RGBA", (int(w * ss), int((h + dai_ky) * ss)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        bo = hg * 0.18
        # nhãn kỳ: chữ lớn mờ ở dải dưới, đổi kỳ bằng mờ chéo; thanh tiến trình mảnh bên trái
        fk = font(tim_font(ten_font("so", self.ctx), self.ctx["goc"]), dai_ky * 0.78 * ss)
        yk = (h + dai_ky * 0.55) * ss
        for nhan_ky, a in ((self.dua_ky[i0], 1 - kep((e - 0.42) / 0.16)), (self.dua_ky[i1], kep((e - 0.42) / 0.16))):
            if a > 0.01 and (i1 != i0 or nhan_ky == self.dua_ky[i0]):
                d.text((w * ss - 4, yk), nhan_ky, font=fk, fill=self.dua_c_phu[:3] + (int(self.dua_c_phu[3] * a),), anchor="rm")
        wtt = w * 0.45
        ytt = (h + dai_ky * 0.55) * ss
        d.rounded_rectangle([0, ytt - 3 * ss, wtt * ss, ytt + 3 * ss], radius=3 * ss, fill=self.dua_c_phu[:3] + (60,))
        d.rounded_rectangle([0, ytt - 3 * ss, max(6, wtt * pk / max(nk - 1, 1)) * ss, ytt + 3 * ss], radius=3 * ss,
                            fill=self.dua_c_chu[:3] + (200,))
        ftn = font(tim_font(ten_font("nhan", self.ctx), self.ctx["goc"]), self.dua_f_ten.size * ss)
        fso = font(tim_font(ten_font("so", self.ctx), self.ctx["goc"]), self.dua_f_so.size * ss)
        thu_tu = sorted(range(len(self.dua_muc)), key=lambda j: -(h0[j] + (h1[j] - h0[j]) * eh))
        for j in thu_tu[::-1]:
            r = h0[j] + (h1[j] - h0[j]) * eh
            if r > n - 0.01:
                continue
            y = r * hg + hg * 0.12
            bh = hg * 0.76
            lw = max(bh, min(w * 0.8, w - self.dua_cho_so) * vals[j] / vmax)
            mo_ = kep(n - r)  # mục đang rơi khỏi top mờ dần
            c = self.dua_mau[j][:3] + (int(255 * mo_),)
            d.rounded_rectangle([0, y * ss, lw * ss, (y + bh) * ss], radius=bo * ss, fill=c)
            ten = str(self.dua_muc[j].get("ten", ""))
            ct = chu_tren("#%02x%02x%02x" % self.dua_mau[j][:3])
            if ftn.getlength(ten) + 30 * ss < lw * ss:
                d.text((16 * ss, (y + bh / 2) * ss), ten, font=ftn, fill=mau(ct)[:3] + (int(255 * mo_),), anchor="lm")
                xs = lw * ss + 14 * ss
            else:
                d.text((lw * ss + 14 * ss, (y + bh / 2) * ss), ten, font=ftn, fill=self.dua_c_chu[:3] + (int(255 * mo_),), anchor="lm")
                xs = lw * ss + 14 * ss + ftn.getlength(ten) + 14 * ss
            d.text((xs, (y + bh / 2) * ss), self._so_dua(vals[j]), font=fso, fill=self.dua_c_chu[:3] + (int(255 * mo_),), anchor="lm")
        return im.resize((int(w), int(h + dai_ky)), RS.LANCZOS)

    def _ve_do_thi(self, phan):
        q = round(kep(phan) * 600) / 600
        if q in self._cache_dt:
            return self._cache_dt[q]
        if len(self._cache_dt) > 40:
            self._cache_dt.clear()
        L = self.L
        w, h = self.kt_dt
        day = L.get("day", 8)
        c = mau(L.get("mau", "#8b8dff"))
        pts = cat_duong(self._duong_mem, q)
        ss = 2
        im = Image.new("RGBA", (int(w * ss), int(h * ss)), (0, 0, 0, 0))
        if len(pts) > 1:
            if L.get("vung", True):  # vùng màu dưới đường, mờ dần xuống đáy
                mk = Image.new("L", im.size, 0)
                poly = [(x * ss, y * ss) for x, y in pts] + [(pts[-1][0] * ss, h * ss), (pts[0][0] * ss, h * ss)]
                ImageDraw.Draw(mk).polygon(poly, fill=255)
                a0 = float(L.get("do_dam_vung", 0.35))
                grad = (np.linspace(a0, 0.0, im.size[1], dtype=np.float32) ** 1.2 * 255).astype(np.uint8)
                gi = Image.fromarray(np.repeat(grad[:, None], im.size[0], axis=1), "L")
                fill = Image.new("RGBA", im.size, c[:3] + (255,))
                fill.putalpha(ImageChops_multiply(gi, mk))
                im.alpha_composite(fill)
            d = ImageDraw.Draw(im)
            d.line([(x * ss, y * ss) for x, y in pts], fill=c, width=int(day * ss), joint="curve")
            for x, y in (pts[0], pts[-1]):
                r = day * ss / 2
                d.ellipse([x * ss - r, y * ss - r, x * ss + r, y * ss + r], fill=c)
        im = im.resize((int(w), int(h)), RS.LANCZOS)
        self._cache_dt[q] = im
        return im

    def _ve_duong(self, phan):
        q = round(kep(phan) * 120) / 120
        if q in getattr(self, "_cache_duong", {}):
            return self._cache_duong[q]
        L = self.L
        day = L.get("day", 10)
        c = mau(L.get("mau", "#ffffff"))
        pts = [(x - self.goc_duong[0], y - self.goc_duong[1]) for x, y in self.diem]
        seg = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
        tong, can = sum(seg), sum(seg) * q
        ve = [pts[0]]
        for i, s in enumerate(seg):
            if can <= 0:
                break
            if can >= s:
                ve.append(pts[i + 1])
                can -= s
            else:
                f = can / s
                ve.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
                can = 0

        def ham(d, s):
            if len(ve) > 1:
                d.line([(x * s, y * s) for x, y in ve], fill=c, width=int(day * s), joint="curve")
                for x, y in (ve[0], ve[-1]):
                    r = day * s / 2
                    d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=c)
        im = ve_sieu_mau(self.kt_duong[0], self.kt_duong[1], ham)
        self._cache_duong[q] = im
        return im

    def _tao_hat(self):
        L, W, H = self.L, self.ctx["W"], self.ctx["H"]
        n = int(L.get("so", 40))
        r = np.random.RandomState(L.get("hat_giong", 11 + self.idx))
        co = L.get("co", [4, 14])
        self.hat = {"x": r.uniform(0, W, n), "y": r.uniform(0, H, n), "co": r.uniform(co[0], co[1], n),
                    "mo": r.uniform(*L.get("do_mo", [0.25, 0.8]), n), "z": r.uniform(*L.get("do_sau", [1.0, 3.0]), n),
                    "pha": r.uniform(0, 6.28, n), "toc": L.get("toc_do", [0, -30])}
        c = mau(L.get("mau", "#ffffff"))
        R = 32
        yy, xx = np.mgrid[0:2 * R, 0:2 * R].astype(np.float32)
        d = np.hypot(xx - R + .5, yy - R + .5) / R
        a = np.clip(1 - d, 0, 1) ** L.get("mem", 1.6)
        arr = np.zeros((2 * R, 2 * R, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = c[0], c[1], c[2]
        arr[..., 3] = (a * c[3]).astype(np.uint8)
        self.sp = Sprite(Image.fromarray(arr, "RGBA"))

    def _mo_video(self):
        L, W, H = self.L, self.ctx["W"], self.ctx["H"]
        p = os.path.join(self.ctx["goc"], L["file"])
        if not os.path.isfile(p):
            raise FileNotFoundError("Không thấy video: %s" % p)
        fps = self.ctx["fps"]
        d = tempfile.mkdtemp(prefix="motion_vid_")
        self.ctx["tam"].append(d)
        vua = L.get("vua", "phu")
        s = 1 + (L.get("du_phong", 0.12) if vua == "phu" else 0)
        sc = ("scale=%d:%d:force_original_aspect_ratio=%s" % (W * s, H * s, "increase" if vua == "phu" else "decrease")) if vua in ("phu", "vua") \
            else "scale=%d:-2" % int(L.get("rong", W))
        lenh = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(L.get("tu", 0)), "-t", str(self.kt - self.bd + 0.5), "-i", p,
                "-vf", "fps=%g,%s" % (fps, sc), "-q:v", "3", os.path.join(d, "%05d.jpg")]
        subprocess.run(lenh, check=True)
        self.video = sorted(os.path.join(d, f) for f in os.listdir(d))
        if not self.video:
            raise RuntimeError("Không đọc được khung nào từ %s" % p)
        self._vid_k = -1
        self.sp = Sprite(Image.open(self.video[0]).convert("RGBA"))

    # -- trạng thái theo thời gian
    def song(self, t):
        return self.bd <= t < self.kt

    def bien_doi(self, t, beats):
        """Biến đổi cấp lớp tại thời gian cảnh t: (x, y, scale, rot, mo, lo)."""
        W, H = self.ctx["W"], self.ctx["H"]
        x = noi_suy(self.kf.get("x"), t, self.x0)
        y = noi_suy(self.kf.get("y"), t, self.y0)
        sc = noi_suy(self.kf.get("tl"), t, self.tl0)
        rot = noi_suy(self.kf.get("xoay"), t, self.xoay0)
        mo = noi_suy(self.kf.get("mo"), t, self.mo0)
        lo = None
        lo_kf = self.kf.get("lo")
        if lo_kf is not None:
            lo = ("ngang", noi_suy(lo_kf, t, 1.0))
        for vr, la_ra in ((self.vao, False), (self.ra, True)):
            if not vr:
                continue
            vr = vr if isinstance(vr, dict) else {"kieu": vr}
            dai = vr.get("dai", 0.5)
            if la_ra:
                p = kep((self.kt - t) / dai)
                e = 1 - ease(vr.get("easing", "nhan-manh-ra"))(1 - p) if p < 1 else 1
            else:
                st = self.bd + vr.get("tre", 0)
                p = kep((t - st) / dai)
                e = ease(vr.get("easing", "lo-xo" if vr.get("kieu") == "nay" else "nhan-manh-vao"))(p)
            ddx, ddy, dsc, drot, dmo, dlo = hieu_vao_ra(vr.get("kieu", "mo"), e, W, H, vr.get("khoang"))
            x += ddx
            y += ddy
            sc *= dsc
            rot += drot
            mo *= dmo
            if dlo:
                lo = dlo
        tl = t - self.bd
        for lt in self.lien_tuc:
            k = lt.get("kieu")
            if k == "troi":
                m, ck = lt.get("muc", 12), lt.get("chu_ky", 4.0)
                y += m * math.sin(2 * math.pi * tl / ck + self.idx)
                x += m * 0.4 * math.sin(2 * math.pi * tl / (ck * 1.7) + self.idx * 2)
            elif k == "phong-dan":
                p = kep(tl / max(self.kt - self.bd, 1e-3))
                sc *= lt.get("tu", 1.0) + (lt.get("den", 1.08) - lt.get("tu", 1.0)) * ease(lt.get("easing", "inOutSine"))(p)
            elif k == "tho":  # phồng xẹp rất nhẹ như đang thở: vật đứng yên vẫn có sự sống
                sc *= 1 + lt.get("muc", 0.015) * math.sin(2 * math.pi * tl / lt.get("chu_ky", 3.0) + self.idx)
            elif k == "xoay-cham":
                rot += lt.get("toc_do", 6) * tl
            elif k == "lac":
                m = lt.get("muc", 6)
                x += m * nhieu_muot(tl, self.idx * 7 + 1, lt.get("tan", 0.5))
                y += m * nhieu_muot(tl, self.idx * 7 + 2, lt.get("tan", 0.5))
                rot += lt.get("xoay", 0.6) * nhieu_muot(tl, self.idx * 7 + 3, lt.get("tan", 0.5))
            elif k == "nhip":
                m = lt.get("muc", 0.06)
                truoc = [b for b in beats if b <= self.ctx["_t_toan"]]
                if truoc:
                    dt = self.ctx["_t_toan"] - truoc[-1]
                    sc *= 1 + m * math.exp(-dt * lt.get("tat", 9))
        return x, y, sc, rot, mo, lo


# ----------------------------------------------------------------------------- cảnh

# ----------------------------------------------------------------------------- khối dựng sẵn

LOP_CHI_WEB = ("lottie", "shader")
MAY_WEB = False  # motion_web.py bật lên khi dựng bằng trình duyệt
# kiểu chữ của máy dựng web (CSS): khi dựng bằng máy Python thì vẽ gần giống bằng các trường sẵn có
XAP_XI_WEB = {
    "neon": {"phat_sang": {"mau": "#ff2d95", "mo": 0.9, "do_lan": 16}},
    "kim-loai": {"to_chuyen_mau": ["#ffffff", "#b8b8b8", "#6e6e6e", "#e5e5e5"], "vien": {"mau": "#3a3a3a", "day": 3}},
    "vang": {"to_chuyen_mau": ["#fff6c8", "#f5c542", "#b07a12", "#ffe08a"], "vien": {"mau": "#5a3a00", "day": 3}},
    "lua": {"to_chuyen_mau": ["#fff3b0", "#ffb000", "#ff4d00"], "phat_sang": {"mau": "#ff6a00", "mo": 0.7, "do_lan": 14}},
    "keo": {"to_chuyen_mau": ["#ff9ad5", "#a78bfa"], "vien_ngoai": {"mau": "#ffffff", "day": 8}},
    "3d": {"vien": {"mau": "#111111", "day": 4}, "bong": {"mau": "#000000", "lech": [8, 10], "mo": 0.9, "nhoe": 0}},
    "kinh": {"mau": "#ffffffaa", "vien": {"mau": "#ffffff", "day": 2}},
    "vien-net": {"mau": "#00000000", "vien": {"mau": "#ffffff", "day": 4}},
}


KHOI = ("thanh-ten", "tieu-de-hop", "bieu-do-cot", "bieu-do-tron", "dem-nguoc", "so-sanh", "danh-sach", "trich-dan",
        "nut-dang-ky", "logo-hien", "thanh-tien-do", "the-so-lieu", "bieu-do-duong", "dua-cot", "phan-tram-doi", "so-sanh-ky",
        "bang", "the-kpi")


def _rong_chu(ctx, noi_dung, co, ten_f):
    f = font(tim_font(ten_font(ten_f, ctx), ctx["goc"]), co)
    return max(f.getlength(d) for d in nfc(str(noi_dung)).split("\n"))


def _so(v):
    return float(doc_so(v)[0]) if isinstance(v, str) else float(v)


def _moc_dep(vmax, n=4):
    """Các vạch chia trục 'tròn số' (0, 25, 50...) để lưới dễ đọc."""
    if vmax <= 0:
        return [0, 1]
    tho = vmax / n
    mu = 10 ** math.floor(math.log10(tho))
    for k in (1, 2, 2.5, 5, 10):
        if tho <= k * mu:
            buoc = k * mu
            break
    top = buoc * math.ceil(vmax / buoc - 1e-9)
    return [buoc * i for i in range(int(round(top / buoc)) + 1)]


def _gon_so(v, dv=""):
    """12500000 -> 12,5 tr; giữ ngắn cho nhãn trục."""
    a = abs(v)
    for nguong, hau in ((1e9, " tỷ"), (1e6, " tr"), (1e3, "k")):
        if a >= nguong:
            x = v / nguong
            return fmt_so(x, 0 if x == int(x) else 1) + hau + dv
    return fmt_so(v, 0 if v == int(v) else 1) + dv


def mo_khoi(K, ctx, canh_dai):
    """Một khối (thanh tên, biểu đồ, đếm ngược...) -> các lớp thường, đã chỉnh sẵn thời gian, easing, màu và chữ theo chủ đề."""
    W, H = ctx["W"], ctx["H"]
    doc = H > W
    kieu = K.get("khoi")
    if kieu not in KHOI:
        raise ValueError("Khối '%s' không có. Có: %s" % (kieu, ", ".join(KHOI)))
    cd = ctx.get("cd") or CHU_DE.get(CHU_DE_MAC_DINH) or {"mau": {}, "bieu_do": ["#8b8dff"], "bo_goc": 24}
    C = cd.get("mau", {})
    bd = float(K.get("bd", 0.2))
    nhan_hex = K.get("mau_chinh", C.get("nhan", "#ffd60a"))
    nhan2 = C.get("nhan_2", "#3dd6c6")
    chu_mau = K.get("mau_chu", C.get("chu", "#ffffff"))
    phu = C.get("chu_phu", "#b0b4ba")
    luoi = C.get("luoi", "#ffffff1a")
    tang, giam = C.get("tang", "#3dd68c"), C.get("giam", "#ff6369")
    pal = K.get("bang_mau") or cd.get("bieu_do") or ["#8b8dff"]
    k = float(K.get("ti_le", 1.0)) * (1.0 if doc else 0.75)
    # thang cỡ chữ (tỉ lệ ~1.33): đủ lớn để đọc trên điện thoại khi video dọc
    CO = {"so_lon": 150 * k, "h1": 92 * k, "h2": 68 * k, "than": 56 * k, "nhan": 52 * k, "nho": 50 * k}  # "nho": cỡ nhỏ nhất đọc được trên điện thoại
    ten = K.get("ten", kieu)
    out = []
    VAO = "nhan-manh-vao"

    def them(L):
        L.setdefault("z", K.get("z", 0))
        L["ten"] = "%s_%d" % (ten, len(out))
        L["_khoi"] = kieu
        if "kt" in K:
            L.setdefault("kt", K["kt"])
            L.setdefault("ra", {"kieu": "mo", "dai": 0.25})
        out.append(L)
        return L

    def the(cx, cy, w, h, t0, **kw):
        L = {"loai": "hinh", "dang": "the", "rong": w, "cao": h, "vi_tri": [cx, cy], "bd": t0,
             "vao": {"kieu": kw.pop("vao_kieu", "truot-len"), "dai": 0.6, "khoang": H * 0.03, "easing": VAO}}
        L.update(kw)
        return them(L)

    def tieu_de(x, y, t0, can="giua", rong=None):
        if K.get("tieu_de"):
            them({"loai": "chu", "noi_dung": K["tieu_de"], "co": CO["h2"], "font": "tieu-de", "mau": chu_mau, "can": can,
                  "vi_tri": [x, y], "hieu_ung": "hien-mat-na", "bd": t0, "bong": False, "rong_toi_da": rong or W * 0.84, "mot_dong": True})

    if kieu == "thanh-ten":
        co1, co2 = CO["h2"] * 0.92, CO["nhan"]
        x0, y0 = K.get("vi_tri", [W * 0.07, H * (0.64 if doc else 0.74)])
        tw = max(_rong_chu(ctx, K.get("ten_nguoi", "Tên người"), co1, "tieu-de"), _rong_chu(ctx, K.get("chuc_danh", " "), co2, "noi-dung"))
        h1, h2 = co1 * 1.45, (co2 * 1.4 if K.get("chuc_danh") else 0)
        dem = co1 * 0.55
        wc, hc = tw + dem * 2 + 14 * k, h1 + h2 + dem * 0.9
        them({"loai": "hinh", "dang": "the", "rong": wc, "cao": hc, "neo": [0, 0], "vi_tri": [x0, y0], "bd": bd,
              "vao": {"kieu": "quet-phai", "dai": 0.65, "easing": "nhan-manh"}})
        them({"loai": "hinh", "dang": "chu-nhat", "rong": 10 * k, "cao": hc - dem * 0.9, "bo_goc": 5 * k, "mau": nhan_hex, "neo": [0, 0],
              "vi_tri": [x0 + dem * 0.6, y0 + dem * 0.45], "bd": bd + 0.15, "vao": {"kieu": "quet-len", "dai": 0.5, "easing": "nhan-manh"}})
        tx = x0 + dem * 0.6 + 10 * k + dem * 0.6
        them({"loai": "chu", "noi_dung": K.get("ten_nguoi", "Tên người"), "co": co1, "font": "tieu-de", "can": "trai", "mau": chu_mau,
              "vi_tri": [tx, y0 + dem * 0.45 + h1 * 0.5], "hieu_ung": "hien-mat-na", "bd": bd + 0.25, "bong": False})
        if K.get("chuc_danh"):
            them({"loai": "chu", "noi_dung": K["chuc_danh"], "co": co2, "font": "noi-dung", "can": "trai", "mau": phu,
                  "vi_tri": [tx, y0 + dem * 0.45 + h1 + h2 * 0.45], "hieu_ung": "hien-mat-na", "bd": bd + 0.4, "bong": False})
    elif kieu == "tieu-de-hop":
        co = K.get("co", CO["h1"])
        nd = K.get("noi_dung", "TIÊU ĐỀ")
        tw = _rong_chu(ctx, nd, co, "tieu-de")
        cx, cy = K.get("vi_tri", [W / 2, H * 0.3])
        nen_hop = K.get("mau_hop", nhan_hex)
        them({"loai": "hinh", "dang": "the", "rong": tw + co * 1.0, "cao": co * 1.6, "bo_goc": co * 0.8, "mau": nen_hop, "vien_sang": None,
              "kinh": 0, "vi_tri": [cx, cy], "bd": bd, "vao": {"kieu": "nay", "dai": 0.7}})
        them({"loai": "chu", "noi_dung": nd, "co": co, "font": "tieu-de", "mau": K.get("mau_chu", chu_tren(nen_hop)), "vi_tri": [cx, cy],
              "hieu_ung": "hien-mat-na", "bd": bd + 0.18, "bong": False, "rong_toi_da": W, "mot_dong": True})
    elif kieu in ("bieu-do-cot", "so-sanh-ky"):
        dl = K.get("du_lieu", [{"nhan": "A", "gia_tri": 3}, {"nhan": "B", "gia_tri": 5}])
        hai = kieu == "so-sanh-ky"
        rong, cao = K.get("rong", W * (0.78 if doc else 0.7)), K.get("cao", H * (0.3 if doc else 0.42))
        cx, cy = K.get("vi_tri", [W * 0.5, H * 0.56])
        co_the = K.get("the", True)
        dem = 56 * k
        o_tam = rong / max(len(dl), 1)
        # nhãn dài không vừa một dòng ở cỡ đọc được: xuống 2 dòng (không thu nhỏ quá mức đọc được)
        xuong = any(_rong_chu(ctx, str(d.get("nhan", "")), CO["nho"], "noi-dung") > o_tam * 0.96 for d in dl)
        them_cao = CO["nhan"] * 1.1 if xuong else 0
        if co_the:
            the(cx, cy + them_cao / 2, rong + dem * 2, cao + dem * 2 + CO["nhan"] * 2.6 + them_cao + (CO["h2"] * 1.4 if K.get("tieu_de") else 0), bd)
        tieu_de(cx, cy - cao / 2 - CO["nhan"] * 1.3 - CO["h2"] * 0.4, bd + 0.15)
        day_y = cy + cao / 2
        n = len(dl)
        gt = [_so(d["nay"] if hai else d["gia_tri"]) for d in dl]
        gt0 = [_so(d["truoc"]) for d in dl] if hai else []
        moc = _moc_dep(max(gt + gt0 + [1e-9]))
        vmax = moc[-1]
        dv = K.get("don_vi", "")
        x_trai = cx - rong / 2
        for j, mv in enumerate(moc[1:], 1):  # đường lưới ngang mảnh + nhãn trục
            yy = day_y - cao * mv / vmax
            them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 2, "mau": luoi, "neo": [0, 0.5], "vi_tri": [x_trai, yy],
                  "bd": bd + 0.1 + 0.05 * j, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
        them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 3, "mau": phu, "neo": [0, 0.5], "vi_tri": [x_trai, day_y],
              "bd": bd + 0.1, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
        imax = int(np.argmax(gt))
        o = rong / n
        bw = o * (0.3 if hai else 0.56)
        for i, d in enumerate(dl):
            x = x_trai + o * (i + 0.5)
            t0 = bd + 0.3 + 0.09 * i ** 0.85
            cot = [(x + (bw * 0.55 if hai else 0), gt[i], d.get("mau", nhan_hex if (hai or i == imax) else phu))]
            if hai:
                cot.insert(0, (x - bw * 0.55, gt0[i], luoi if do_sang(luoi) > 0.5 else phu))
            for (xx, v, cc) in cot:
                hgt = max(6, cao * v / vmax)
                them({"loai": "hinh", "dang": "chu-nhat", "rong": bw, "cao": hgt, "bo_goc": min(bw * 0.22, 18 * k), "mau": cc, "neo": [0.5, 1],
                      "vi_tri": [xx, day_y], "bd": t0, "mo": 1.0 if cc != phu else 0.55,
                      "vao": {"kieu": "quet-len", "dai": 0.8, "easing": "nhan-manh"}})
            hgt = max(6, cao * gt[i] / vmax)
            if hai:  # nhãn % thay đổi phía trên cặp cột
                dt = (gt[i] - gt0[i]) / gt0[i] * 100 if gt0[i] else 0
                them({"loai": "chu", "noi_dung": ("+" if dt >= 0 else "") + fmt_pt(dt) + "%", "co": max(CO["nhan"] * 0.92, CO["nho"]),
                      "font": "so", "mau": tang if dt >= 0 else giam, "vi_tri": [x, day_y - max(hgt, cao * gt0[i] / vmax) - CO["nhan"] * 0.9],
                      "hieu_ung": "nay-tung-tu", "bd": t0 + 0.55, "bong": False, "mot_dong": True, "rong_toi_da": o * 0.98})
            else:
                them({"loai": "chu", "noi_dung": fmt_so(gt[i], doc_so(str(d["gia_tri"]))[1] if isinstance(d["gia_tri"], str) else
                                                       (0 if gt[i] == int(gt[i]) else 1)) + dv,
                      "hieu_ung": "dem-so", "dai_dem": 0.9, "co": CO["nhan"], "font": "so", "mau": chu_mau if i == imax else phu,
                      "vi_tri": [x, day_y - hgt - CO["nhan"] * 0.85], "bd": t0 + 0.1, "vao": {"kieu": "mo", "dai": 0.3}, "bong": False,
                      "mot_dong": True, "rong_toi_da": o * 0.98})
            them({"loai": "chu", "noi_dung": d.get("nhan", ""), "hieu_ung": "hien-mat-na", "co": CO["nho"] if xuong else max(CO["nhan"] * 0.9, CO["nho"]),
                  "font": "noi-dung", "mau": phu, "vi_tri": [x, day_y + CO["nhan"] * (1.5 if xuong else 0.95)], "bd": t0 + 0.15,
                  "rong_toi_da": o * 0.98, "bong": False, "mot_dong": not xuong, "dong_cach": 1.05})
        if hai:  # chú thích hai kỳ
            ky = K.get("ky", ["Kỳ trước", "Kỳ này"])
            yy = day_y + CO["nhan"] * 2.45 + them_cao
            for j, (lab, cc) in enumerate(((ky[0], phu), (ky[1], nhan_hex))):
                xx = cx + (-1 if j == 0 else 1) * rong * 0.22
                them({"loai": "hinh", "dang": "tron", "ban_kinh": CO["nhan"] * 0.22, "mau": cc, "vi_tri": [xx - CO["nhan"] * 0.7, yy],
                      "bd": bd + 0.5, "vao": {"kieu": "nay", "dai": 0.5}})
                them({"loai": "chu", "noi_dung": lab, "co": max(CO["nhan"] * 0.85, CO["nho"]), "font": "noi-dung", "mau": phu, "can": "trai",
                      "vi_tri": [xx - CO["nhan"] * 0.25, yy], "hieu_ung": "hien-mat-na", "bd": bd + 0.55, "bong": False})
    elif kieu == "bieu-do-tron":
        r = K.get("ban_kinh", W * (0.22 if doc else 0.13))
        cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
        day = r * 0.2
        dl = K.get("du_lieu")
        tieu_de(cx, cy - r - CO["h2"] * 1.3, bd)
        them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": day, "mau": luoi, "dau_tron": False, "vi_tri": [cx, cy], "bd": bd,
              "vao": {"kieu": "mo", "dai": 0.4}})
        if dl:  # nhiều phần: các cung nối nhau + chú thích
            tong = sum(_so(d["gia_tri"]) for d in dl) or 1
            g = -90.0
            for i, d in enumerate(dl):
                ph = _so(d["gia_tri"]) / tong
                t0 = bd + 0.2 + 0.25 * i
                them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": day, "mau": d.get("mau", pal[i % len(pal)]), "dau_tron": False,
                      "goc_bd": g + 1.2, "vi_tri": [cx, cy], "bd": t0, "kf": {"ve": [[t0, 0], [t0 + 0.7, max(ph - 0.007, 0.001), "nhan-manh"]]}})
                g += 360 * ph
                yy = cy + r + CO["nhan"] * (1.4 + 1.25 * i) if doc else cy - r * 0.6 + CO["nhan"] * 1.25 * i
                xx = cx - W * 0.25 if doc else cx + r * 1.4
                them({"loai": "hinh", "dang": "tron", "ban_kinh": CO["nhan"] * 0.24, "mau": d.get("mau", pal[i % len(pal)]),
                      "vi_tri": [xx, yy], "bd": t0, "vao": {"kieu": "nay", "dai": 0.5}})
                them({"loai": "chu", "noi_dung": "%s  %s%%" % (d.get("nhan", ""), fmt_pt(ph * 100)), "co": max(CO["nhan"] * 0.9, CO["nho"]),
                      "font": "noi-dung", "mau": chu_mau, "can": "trai", "vi_tri": [xx + CO["nhan"] * 0.55, yy], "hieu_ung": "hien-mat-na",
                      "bd": t0 + 0.1, "bong": False})
            imax = max(range(len(dl)), key=lambda i: _so(dl[i]["gia_tri"]))
            them({"loai": "chu", "noi_dung": fmt_so(_so(dl[imax]["gia_tri"]) / tong * 100, 0) + "%", "hieu_ung": "dem-so", "dai_dem": 1.1,
                  "co": r * 0.42, "font": "so", "mau": chu_mau, "vi_tri": [cx, cy - r * 0.08], "bd": bd + 0.2, "vao": {"kieu": "mo", "dai": 0.2},
                  "bong": False, "mot_dong": True, "rong_toi_da": r * 1.4})
            them({"loai": "chu", "noi_dung": str(dl[imax].get("nhan", "")), "co": max(CO["nhan"] * 0.85, CO["nho"]), "font": "noi-dung", "mau": phu,
                  "vi_tri": [cx, cy + r * 0.3], "hieu_ung": "hien-mat-na", "bd": bd + 0.5, "bong": False, "mot_dong": True, "rong_toi_da": r * 1.3})
        else:
            v = float(K.get("gia_tri", 75))
            them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": day, "mau": nhan_hex, "vi_tri": [cx, cy], "bd": bd,
                  "kf": {"ve": [[bd, 0], [bd + 1.3, v / 100.0, "nhan-manh"]]}})
            them({"loai": "chu", "noi_dung": fmt_so(v, 0 if v == int(v) else 1) + "%", "hieu_ung": "dem-so", "dai_dem": 1.3, "co": r * 0.46,
                  "font": "so", "mau": chu_mau, "vi_tri": [cx, cy], "bd": bd, "vao": {"kieu": "mo", "dai": 0.2}, "bong": False,
                  "mot_dong": True, "rong_toi_da": r * 1.4})
            if K.get("nhan"):
                them({"loai": "chu", "noi_dung": K["nhan"], "hieu_ung": "hien-mat-na", "co": CO["than"], "font": "noi-dung", "mau": phu,
                      "vi_tri": [cx, cy + r + CO["than"] * 1.5], "bd": bd + 0.5, "rong_toi_da": W * 0.85, "bong": False})
    elif kieu == "dem-nguoc":
        tu, moi = int(K.get("tu", 3)), float(K.get("moi", 1.0))
        cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
        r = K.get("ban_kinh", W * (0.22 if doc else 0.13))
        them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": r * 0.08, "mau": luoi, "dau_tron": False, "vi_tri": [cx, cy], "bd": bd,
              "kt": bd + tu * moi, "vao": {"kieu": "mo", "dai": 0.3}})
        for j, so in enumerate(range(tu, 0, -1)):
            t0 = bd + j * moi
            them({"loai": "hinh", "dang": "cung", "ban_kinh": r, "day": r * 0.08, "mau": nhan_hex, "vi_tri": [cx, cy], "bd": t0, "kt": t0 + moi,
                  "kf": {"ve": [[t0, 1.0], [t0 + moi, 0.0, "inOutSine"]]}})
            them({"loai": "chu", "noi_dung": str(so), "hieu_ung": "nay-tung-tu", "co": r * 1.05, "font": "so", "mau": chu_mau,
                  "vi_tri": [cx, cy], "bd": t0, "kt": t0 + moi * 0.96, "ra": {"kieu": "mo", "dai": 0.12, "easing": "nhan-manh-ra"}, "bong": False})
        if K.get("chu_cuoi", "BẮT ĐẦU!"):
            them({"loai": "chu", "noi_dung": K.get("chu_cuoi", "BẮT ĐẦU!"), "hieu_ung": "dap", "co": CO["h1"] * 1.2, "font": "tieu-de",
                  "mau": nhan_hex, "vi_tri": [cx, cy], "bd": bd + tu * moi, "rong_toi_da": W * 0.9, "mot_dong": True})
    elif kieu == "so-sanh":
        A, B = K.get("trai", {"ten": "ĐỘI A"}), K.get("phai", {"ten": "ĐỘI B"})
        ca, cb = A.get("mau", pal[0]), B.get("mau", pal[1 % len(pal)])
        if doc:
            o = [(A, [W / 2, H * 0.25], ca, "truot-phai", 0.36), (B, [W / 2, H * 0.75], cb, "truot-trai", 0.66)]
            kt_pn = (W, H / 2 + 2)
        else:
            o = [(D, [x, H / 2], cc, vk, None) for D, x, cc, vk in ((A, W * 0.25, ca, "truot-phai"), (B, W * 0.75, cb, "truot-trai"))]
            kt_pn = (W / 2 + 2, H)
        for D, vt, cc, vk, yt in o:
            them({"loai": "hinh", "dang": "chu-nhat", "rong": kt_pn[0], "cao": kt_pn[1], "mau": cc, "vi_tri": vt, "bd": bd,
                  "vao": {"kieu": vk, "dai": 0.7, "khoang": W, "easing": "nhan-manh"}})
            if D.get("anh"):
                them({"loai": "anh", "file": D["anh"], "rong": W * (0.4 if doc else 0.36), "vi_tri": [vt[0], vt[1] - (H * 0.04 if doc else H * 0.08)],
                      "bd": bd + 0.4, "vao": {"kieu": "nay", "dai": 0.7}})
            them({"loai": "chu", "noi_dung": D.get("ten", ""), "hieu_ung": "hien-mat-na", "co": CO["h1"], "font": "tieu-de", "mau": chu_tren(cc),
                  "vi_tri": [vt[0], H * yt] if doc else [vt[0], H * 0.75], "bd": bd + 0.55, "rong_toi_da": W * (0.8 if doc else 0.44), "bong": False})
        nen_vs = K.get("mau_giua", "#111111")
        them({"loai": "hinh", "dang": "tron", "ban_kinh": CO["h1"] * 1.0, "mau": nen_vs, "vien": {"mau": "#ffffff", "day": 6}, "vi_tri": [W / 2, H / 2],
              "bd": bd + 0.65, "vao": {"kieu": "nay", "dai": 0.7}})
        them({"loai": "chu", "noi_dung": K.get("chu_giua", "VS"), "hieu_ung": "dap", "co": CO["h1"] * 0.9, "font": "so", "mau": "#ffffff",
              "vi_tri": [W / 2, H / 2], "bd": bd + 0.75, "bong": False})
    elif kieu == "danh-sach":
        muc = K.get("muc", ["Mục 1", "Mục 2"])
        co = K.get("co", CO["than"])
        x0, y0 = K.get("vi_tri", [W * 0.1, H * 0.35])
        gian = K.get("gian", co * 2.05)
        rong_the = K.get("rong", W - 2 * x0)
        for i, m_ in enumerate(muc):
            t0 = bd + i * K.get("cach", 0.18)
            yy = y0 + i * gian
            them({"loai": "hinh", "dang": "the", "rong": rong_the, "cao": co * 1.6, "bo_goc": co * 0.4, "neo": [0, 0.5], "vi_tri": [x0, yy],
                  "bd": t0, "bong": {"mo": 0.25, "nhoe": 14, "lech": [0, 6]}, "vao": {"kieu": "truot-phai", "dai": 0.55, "khoang": W * 0.06}})
            them({"loai": "hinh", "dang": "tron", "ban_kinh": co * 0.48, "mau": nhan_hex, "vi_tri": [x0 + co * 0.8, yy], "bd": t0 + 0.08,
                  "vao": {"kieu": "nay", "dai": 0.6}})
            them({"loai": "chu", "noi_dung": str(i + 1), "co": co * 0.62, "font": "so", "mau": chu_tren(nhan_hex), "vi_tri": [x0 + co * 0.8, yy],
                  "hieu_ung": "khong", "bd": t0 + 0.12, "vao": {"kieu": "mo", "dai": 0.3}, "bong": False})
            them({"loai": "chu", "noi_dung": m_, "co": co, "font": "nhan", "can": "trai", "mau": chu_mau, "vi_tri": [x0 + co * 1.6, yy],
                  "hieu_ung": "hien-mat-na", "bd": t0 + 0.12, "rong_toi_da": rong_the - co * 2.2, "bong": False, "mot_dong": True})
    elif kieu == "trich-dan":
        cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
        co = K.get("co", CO["h2"])
        them({"loai": "chu", "noi_dung": "\u201c", "co": co * 3.4, "font": "Fraunces:900", "mau": nhan_hex, "bong": False,
              "vi_tri": [cx, cy - co * 2.4], "bd": bd, "hieu_ung": "nay-tung-tu"})
        them({"loai": "chu", "noi_dung": K.get("noi_dung", "Trích dẫn"), "co": co, "font": K.get("font", "tieu-de"), "mau": chu_mau,
              "vi_tri": [cx, cy], "hieu_ung": "hien-mat-na", "bd": bd + 0.3, "rong_toi_da": W * 0.8, "bong": False})
        if K.get("tac_gia"):
            them({"loai": "hinh", "dang": "chu-nhat", "rong": co * 1.4, "cao": 4, "mau": nhan_hex, "vi_tri": [cx, cy + co * 2.0], "bd": bd + 0.8,
                  "vao": {"kieu": "quet-phai", "dai": 0.5, "easing": "nhan-manh"}})
            them({"loai": "chu", "noi_dung": K["tac_gia"], "co": CO["nhan"], "font": "nhan", "mau": phu, "vi_tri": [cx, cy + co * 2.6],
                  "hieu_ung": "hien-mat-na", "bd": bd + 0.9, "bong": False})
    elif kieu == "nut-dang-ky":
        cx, cy = K.get("vi_tri", [W / 2, H * 0.62])
        co = CO["than"] * 1.1
        c1, c2 = K.get("chu", "ĐĂNG KÝ"), K.get("chu_sau", "ĐÃ ĐĂNG KÝ")
        bw = max(_rong_chu(ctx, c1, co, "tieu-de"), _rong_chu(ctx, c2, co, "tieu-de")) + co * 1.8
        bh = co * 2.0
        tc_ = bd + K.get("luc_bam", 1.4)
        bam = [[tc_, 1.0], [tc_ + 0.09, 0.9, "nhan-manh"], [tc_ + 0.55, 1.0, "lo-xo"]]
        mau_nut = K.get("mau_nut", "#ff2d55")
        them({"loai": "hinh", "dang": "the", "rong": bw, "cao": bh, "bo_goc": bh / 2, "mau": mau_nut, "vien_sang": "#ffffff40", "kinh": 0,
              "vi_tri": [cx, cy], "bd": bd, "kt": tc_ + 0.1, "vao": {"kieu": "nay", "dai": 0.7}, "kf": {"tl": bam}})
        them({"loai": "hinh", "dang": "the", "rong": bw, "cao": bh, "bo_goc": bh / 2, "mau": "#2b2b30", "vien_sang": "#ffffff26", "kinh": 0,
              "vi_tri": [cx, cy], "bd": tc_ + 0.05, "kf": {"tl": bam}})
        them({"loai": "chu", "noi_dung": c1, "co": co, "font": "tieu-de", "mau": chu_tren(mau_nut), "bong": False, "vi_tri": [cx, cy],
              "hieu_ung": "khong", "bd": bd + 0.15, "kt": tc_ + 0.1, "vao": {"kieu": "mo", "dai": 0.25}, "kf": {"tl": bam}})
        them({"loai": "chu", "noi_dung": c2, "co": co, "font": "tieu-de", "mau": "#d1d1d6", "bong": False, "vi_tri": [cx, cy], "hieu_ung": "khong",
              "bd": tc_ + 0.05, "kf": {"tl": bam}})
        them({"loai": "hinh", "dang": "tron", "ban_kinh": 22 * k, "mau": "#ffffff", "vien": {"mau": "#000000", "day": 4}, "z": 0,
              "bd": bd + 0.5, "kt": tc_ + 0.9, "ra": {"kieu": "mo", "dai": 0.2},
              "kf": {"x": [[bd + 0.5, cx + bw * 0.9], [tc_ - 0.05, cx + bw * 0.18, "nhan-manh"]],
                     "y": [[bd + 0.5, cy + bh * 2.2], [tc_ - 0.05, cy + bh * 0.15, "nhan-manh"]],
                     "tl": [[tc_ - 0.05, 1], [tc_, 0.75], [tc_ + 0.3, 1, "lo-xo"]]}})
    elif kieu == "logo-hien":
        cx, cy = K.get("vi_tri", [W / 2, H / 2])
        rong = K.get("rong", W * (0.42 if doc else 0.25))
        for j in range(2):
            t0 = bd + 0.1 + j * 0.2
            them({"loai": "hinh", "dang": "tron", "ban_kinh": rong * 0.55, "mau": "#00000000", "vien": {"mau": nhan_hex, "day": 5},
                  "vi_tri": [cx, cy], "bd": t0, "kt": t0 + 1.0, "kf": {"tl": [[t0, 0.6], [t0 + 1.0, 1.9, "nhan-manh"]], "mo": [[t0, 1], [t0 + 1.0, 0, "inQuad"]]}})
        them({"loai": "anh", "file": K["file"], "rong": rong, "vi_tri": [cx, cy], "bd": bd, "vao": {"kieu": "nay", "dai": 0.8}})
        if K.get("khau_hieu"):
            them({"loai": "chu", "noi_dung": K["khau_hieu"], "co": CO["than"], "font": "nhan", "mau": chu_mau, "vi_tri": [cx, cy + rong * 0.72],
                  "hieu_ung": "hien-mat-na", "bd": bd + 0.6, "bong": False})
    elif kieu == "thanh-tien-do":
        v = float(K.get("gia_tri", 70))
        rong, cao = K.get("rong", W * (0.62 if doc else 0.6)), K.get("cao", 26 * k)
        cx, cy = K.get("vi_tri", [W / 2 - (W * 0.03 if doc else 0), H * 0.6])
        them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": cao, "bo_goc": cao / 2, "mau": luoi, "vi_tri": [cx, cy], "bd": bd,
              "vao": {"kieu": "mo", "dai": 0.3}})
        them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": cao, "bo_goc": cao / 2, "mau": nhan_hex, "vi_tri": [cx, cy], "bd": bd,
              "kf": {"lo": [[bd + 0.2, 0.0], [bd + 1.4, v / 100.0, "nhan-manh"]]}})
        them({"loai": "chu", "noi_dung": fmt_so(v, 0 if v == int(v) else 1) + "%", "hieu_ung": "dem-so", "dai_dem": 1.2, "co": CO["than"], "font": "so",
              "mau": chu_mau, "can": "phai", "vi_tri": [cx + rong / 2, cy - cao - CO["than"] * 0.6], "bd": bd + 0.2, "bong": False})
        if K.get("nhan"):
            them({"loai": "chu", "noi_dung": K["nhan"], "co": CO["nhan"], "font": "nhan", "mau": phu, "can": "trai",
                  "vi_tri": [cx - rong / 2, cy - cao - CO["than"] * 0.6], "hieu_ung": "hien-mat-na", "bd": bd, "bong": False})
    elif kieu in ("the-so-lieu", "the-kpi", "phan-tram-doi"):
        cx, cy = K.get("vi_tri", [W / 2, H * 0.45])
        rong = K.get("rong", W * (0.78 if doc else 0.42))
        tdoi = K.get("thay_doi")  # % so với kỳ trước, ví dụ 12.5 hoặc -4
        if kieu == "phan-tram-doi":
            tdoi = float(K.get("gia_tri", 12))
        co_so = CO["so_lon"] if kieu != "phan-tram-doi" else CO["so_lon"] * 1.05
        cao = K.get("cao", co_so * 1.3 + CO["nhan"] * 1.8 + (CO["than"] * 1.9 if tdoi is not None or K.get("ghi_chu") else 0) + 70 * k)
        the(cx, cy, rong, cao, bd, vao_kieu="nay", **({"vao": {"kieu": "nay", "dai": 0.75}}))
        y_nhan = cy - cao / 2 + 35 * k + CO["nhan"] * 0.7
        them({"loai": "chu", "noi_dung": K.get("nhan", ""), "co": CO["nhan"], "font": "nhan", "mau": phu, "vi_tri": [cx, y_nhan],
              "hieu_ung": "hien-mat-na", "bd": bd + 0.25, "rong_toi_da": rong * 0.86, "bong": False, "mot_dong": True})
        y_so = y_nhan + CO["nhan"] * 0.8 + co_so * 0.62
        if kieu == "phan-tram-doi":
            len_ = tdoi >= 0
            cc = tang if len_ else giam
            so_txt = ("+" if len_ else "-") + fmt_pt(abs(tdoi)) + "%"
            tw = _rong_chu(ctx, so_txt, co_so, "so")
            them({"loai": "hinh", "dang": "tam-giac", "huong": "len" if len_ else "xuong", "rong": co_so * 0.5, "mau": cc,
                  "vi_tri": [cx - tw / 2 - co_so * 0.18, y_so + co_so * 0.04], "bd": bd + 0.35,
                  "vao": {"kieu": "truot-len" if len_ else "truot-xuong", "dai": 0.7, "khoang": co_so * 0.6, "easing": "lo-xo"}})
            them({"loai": "chu", "noi_dung": so_txt, "hieu_ung": "dem-so", "dai_dem": 1.1, "co": co_so, "font": "so", "mau": cc,
                  "vi_tri": [cx + co_so * 0.22, y_so], "bd": bd + 0.3, "bong": False, "mot_dong": True, "rong_toi_da": rong * 0.7})
        else:
            them({"loai": "chu", "noi_dung": str(K.get("so", "1.000")), "hieu_ung": "dem-so", "dai_dem": 1.2, "co": co_so, "font": "so",
                  "mau": chu_mau, "to_chuyen_mau": K.get("chuyen_mau_so"), "vi_tri": [cx, y_so], "bd": bd + 0.3, "bong": False,
                  "mot_dong": True, "rong_toi_da": rong * 0.88})
        y3 = y_so + co_so * 0.62 + CO["than"] * 0.95
        if tdoi is not None and kieu != "phan-tram-doi":
            len_ = float(tdoi) >= 0
            cc = tang if len_ else giam
            txt = ("+" if len_ else "-") + fmt_pt(abs(float(tdoi))) + "%"
            txt2 = K.get("so_voi", "so với kỳ trước")
            cn = max(CO["nhan"] * 0.88, CO["nho"])
            pw = _rong_chu(ctx, txt, cn, "so") + cn * 1.9
            w2 = _rong_chu(ctx, txt2, cn, "noi-dung")
            xp = cx - (pw + cn * 0.5 + w2) / 2 + pw / 2  # viên thuốc % + chú thích, canh giữa cả cụm
            them({"loai": "hinh", "dang": "the", "rong": pw, "cao": cn * 1.7, "bo_goc": cn * 0.85, "mau": cc + "2e" if len(cc) == 7 else cc,
                  "vien_sang": None, "kinh": 0, "bong": None, "vi_tri": [xp, y3], "bd": bd + 0.7, "vao": {"kieu": "nay", "dai": 0.6}})
            them({"loai": "hinh", "dang": "tam-giac", "huong": "len" if len_ else "xuong", "rong": cn * 0.5, "mau": cc,
                  "vi_tri": [xp - pw / 2 + cn * 0.65, y3], "bd": bd + 0.78, "vao": {"kieu": "nay", "dai": 0.5}})
            them({"loai": "chu", "noi_dung": txt, "co": cn, "font": "so", "mau": cc, "can": "trai",
                  "vi_tri": [xp - pw / 2 + cn * 1.1, y3], "hieu_ung": "khong", "bd": bd + 0.78, "vao": {"kieu": "mo", "dai": 0.3}, "bong": False})
            them({"loai": "chu", "noi_dung": txt2, "co": cn, "font": "noi-dung", "mau": phu, "can": "trai",
                  "vi_tri": [xp + pw / 2 + cn * 0.5, y3], "hieu_ung": "hien-mat-na", "bd": bd + 0.85, "bong": False})
        elif K.get("ghi_chu") or kieu == "phan-tram-doi":
            them({"loai": "chu", "noi_dung": K.get("ghi_chu", K.get("so_voi", "so với kỳ trước")), "co": max(CO["nhan"] * 0.9, CO["nho"]), "font": "noi-dung",
                  "mau": phu, "vi_tri": [cx, y3], "hieu_ung": "hien-mat-na", "bd": bd + 0.7, "bong": False, "rong_toi_da": rong * 0.86})
    elif kieu == "bieu-do-duong":
        dl = K.get("du_lieu", [])
        gt = [_so(d["gia_tri"]) for d in dl]
        if len(gt) < 2:
            raise ValueError("bieu-do-duong cần ít nhất 2 điểm trong du_lieu")
        rong, cao = K.get("rong", W * (0.74 if doc else 0.68)), K.get("cao", H * (0.26 if doc else 0.4))
        cx, cy = K.get("vi_tri", [W * 0.5 + W * 0.04, H * 0.55])
        dem = 56 * k
        if K.get("the", True):
            the(cx - W * 0.04, cy - CO["nhan"] * 0.35, rong + dem * 2 + W * 0.08,
                cao + dem * 2 + CO["nhan"] * 3.1 + (CO["h2"] * 1.4 if K.get("tieu_de") else 0), bd)
        tieu_de(cx - W * 0.04, cy - cao / 2 - CO["nhan"] * 1.9 - CO["h2"] * 0.4, bd + 0.15)  # chừa chỗ cho nhãn giá trị cuối
        lo_, hi_ = min(gt), max(gt)
        moc = _moc_dep(hi_)
        if lo_ > hi_ * 0.5:  # dữ liệu nằm cao: trục không cần bắt đầu từ 0 (đường biểu đồ, khác cột)
            b0 = _moc_dep(hi_ - lo_)[1]
            day0 = b0 * math.floor(lo_ / b0)
            moc = [day0 + b0 * i for i in range(int(math.ceil((hi_ - day0) / b0)) + 1)]
        v0, v1 = moc[0], moc[-1]
        x_trai, y_day = cx - rong / 2, cy + cao / 2
        dv = K.get("don_vi", "")
        for j, mv in enumerate(moc):
            yy = y_day - cao * (mv - v0) / max(v1 - v0, 1e-9)
            them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 2, "mau": luoi, "neo": [0, 0.5], "vi_tri": [x_trai, yy],
                  "bd": bd + 0.1 + 0.05 * j, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
            them({"loai": "chu", "noi_dung": _gon_so(mv), "co": max(CO["nhan"] * 0.72, CO["nho"]), "font": "noi-dung", "mau": phu, "can": "phai",
                  "vi_tri": [x_trai - 16 * k, yy], "hieu_ung": "khong", "bd": bd + 0.15 + 0.05 * j, "vao": {"kieu": "mo", "dai": 0.4}, "bong": False})
        n = len(gt)
        pts = [(rong * i / (n - 1), cao * (1 - (v - v0) / max(v1 - v0, 1e-9))) for i, v in enumerate(gt)]
        dur = float(K.get("dai_ve", 1.6))
        t0 = bd + 0.35
        them({"loai": "hinh", "dang": "do-thi", "diem": pts, "rong": rong, "cao": cao, "day": 7 * k, "mau": nhan_hex, "neo": [0, 0],
              "vi_tri": [x_trai, y_day - cao], "bd": t0, "kf": {"ve": [[t0, 0.0], [t0 + dur, 1.0, "nhan-manh"]]}})
        # chấm đầu bút chạy theo đường (đồng bộ với độ dài đã vẽ)
        mem = duong_cong_mem(pts, 14)
        e_ = ease("nhan-manh")
        kx, ky = [], []
        for i in range(41):
            q = i / 40
            p_ = cat_duong(mem, e_(q))[-1]
            kx.append([t0 + dur * q, x_trai + p_[0], "linear"])
            ky.append([t0 + dur * q, y_day - cao + p_[1], "linear"])
        them({"loai": "hinh", "dang": "tron", "ban_kinh": 13 * k, "mau": chu_mau, "vien": {"mau": nhan_hex, "day": 6 * k}, "vi_tri": [x_trai, y_day],
              "bd": t0, "kf": {"x": kx, "y": ky}, "lien_tuc": [{"kieu": "tho", "muc": 0.08, "chu_ky": 1.2}]})
        them({"loai": "chu", "noi_dung": fmt_so(gt[-1], doc_so(str(dl[-1]["gia_tri"]))[1] if isinstance(dl[-1]["gia_tri"], str) else
                                                (0 if gt[-1] == int(gt[-1]) else 1)) + dv,
              "hieu_ung": "nay-tung-tu", "co": CO["than"], "font": "so", "mau": chu_mau, "can": "phai",
              "vi_tri": [x_trai + rong, y_day - cao + pts[-1][1] - CO["than"] * 0.95], "bd": t0 + dur - 0.1, "bong": False})
        # nhãn trục ngang: đầu, giữa, cuối (hoặc tất cả nếu ít)
        chon = range(n) if n <= 7 else sorted({0, n // 2, n - 1})
        for i in chon:
            them({"loai": "chu", "noi_dung": str(dl[i].get("nhan", "")), "co": max(CO["nhan"] * 0.78, CO["nho"]), "font": "noi-dung", "mau": phu,
                  "vi_tri": [x_trai + pts[i][0], y_day + CO["nhan"] * 0.85], "hieu_ung": "khong", "bd": t0 + dur * i / max(n - 1, 1),
                  "vao": {"kieu": "mo", "dai": 0.4}, "bong": False, "mot_dong": True, "rong_toi_da": rong / min(n, 7) * 1.1})
    elif kieu == "dua-cot":
        so_hien = int(K.get("so_hien", min(6, len(K["muc"]))))
        rong = K.get("rong", W * (0.84 if doc else 0.7))
        cao = K.get("cao", min(H * (0.42 if doc else 0.56), so_hien * H * (0.072 if doc else 0.1)))
        cx, cy = K.get("vi_tri", [W / 2, H * 0.5])
        tieu_de(cx, cy - cao * 0.6 - CO["h2"] * 0.9, bd)
        them({"loai": "dua-cot", "ky": K["ky"], "muc": K["muc"], "so_hien": so_hien, "moi_ky": K.get("moi_ky", 1.2),
              "don_vi": K.get("don_vi", ""),
              "rong": rong, "cao": cao, "vi_tri": [cx, cy], "bd": bd + 0.2, "bang_mau": K.get("bang_mau"),
              "vao": {"kieu": "mo", "dai": 0.4}})
    elif kieu == "bang":
        cot = K.get("cot", [])
        dong = K.get("dong", [])
        nc = max(len(cot), max((len(r) for r in dong), default=0))
        rong = K.get("rong", W * (0.88 if doc else 0.7))
        co = K.get("co", CO["nhan"] * 0.95)
        hh = co * 1.9
        cao = hh * (len(dong) + 1)
        cx, cy = K.get("vi_tri", [W / 2, H * 0.52])
        dem = 40 * k
        the(cx, cy, rong + dem * 2, cao + dem * 2 + (CO["h2"] * 1.4 if K.get("tieu_de") else 0), bd)
        tieu_de(cx, cy - cao / 2 - CO["h2"] * 0.5, bd + 0.12)
        x0, y0 = cx - rong / 2, cy - cao / 2
        # độ rộng cột: cột đầu (nhãn) rộng gấp rưỡi
        tl_ = [1.6] + [1.0] * (nc - 1)
        bw = [rong * t / sum(tl_) for t in tl_]
        xs = [x0 + sum(bw[:i]) for i in range(nc)]
        so_cot = [all(re.match(r"^[-+]?[\d.,]+%?$", str(r[i]).strip() or "x") for r in dong if i < len(r)) for i in range(nc)]
        noi = K.get("noi_bat")
        for i, h_ in enumerate(cot):
            can = "phai" if so_cot[i] and i > 0 else "trai"
            them({"loai": "chu", "noi_dung": str(h_).upper(), "co": co * 0.78, "font": "nhan", "mau": phu, "can": can,
                  "vi_tri": [xs[i] + (bw[i] - 16 * k if can == "phai" else 16 * k), y0 + hh / 2], "hieu_ung": "hien-mat-na",
                  "bd": bd + 0.2, "bong": False, "mot_dong": True, "rong_toi_da": bw[i] - 24 * k})
        them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": 2, "mau": phu, "neo": [0, 0.5], "vi_tri": [x0, y0 + hh], "bd": bd + 0.25,
              "mo": 0.5, "vao": {"kieu": "quet-phai", "dai": 0.6, "easing": "nhan-manh"}})
        for r_, row in enumerate(dong):
            t0 = bd + 0.35 + 0.12 * r_
            yy = y0 + hh * (r_ + 1.5)
            if noi == r_:
                them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": hh * 0.92, "bo_goc": hh * 0.25, "mau": nhan_hex + "33" if len(nhan_hex) == 7 else nhan_hex,
                      "neo": [0, 0.5], "vi_tri": [x0, yy], "bd": t0, "vao": {"kieu": "quet-phai", "dai": 0.5, "easing": "nhan-manh"}})
            elif r_ % 2 == 1:
                them({"loai": "hinh", "dang": "chu-nhat", "rong": rong, "cao": hh * 0.92, "bo_goc": hh * 0.25, "mau": luoi, "neo": [0, 0.5],
                      "vi_tri": [x0, yy], "bd": t0, "mo": 0.7, "vao": {"kieu": "mo", "dai": 0.4}})
            for i in range(nc):
                if i >= len(row):
                    continue
                can = "phai" if so_cot[i] and i > 0 else "trai"
                txt = str(row[i])
                cc = chu_mau
                if so_cot[i] and txt.strip().startswith(("+", "-")) and txt.strip().endswith("%"):
                    cc = tang if txt.strip().startswith("+") else giam
                them({"loai": "chu", "noi_dung": txt, "co": co, "font": "so" if so_cot[i] and i > 0 else "noi-dung", "mau": cc, "can": can,
                      "vi_tri": [xs[i] + (bw[i] - 16 * k if can == "phai" else 16 * k), yy], "hieu_ung": "hien-mat-na", "bd": t0 + 0.04 * i,
                      "bong": False, "mot_dong": True, "rong_toi_da": bw[i] - 24 * k})
    return out


class Canh:
    def __init__(self, C, ctx, i):
        self.C, self.ctx, self.i = C, ctx, i
        self.dai = float(C["dai"])
        cc = C.get("chuyen_canh") or {"kieu": "cat"}
        self.chuyen = cc if isinstance(cc, dict) else {"kieu": cc}
        if self.chuyen.get("kieu", "cat") == "cat":
            self.chuyen = {"kieu": "cat", "dai": 0.0}
        self.chuyen.setdefault("dai", 0.45)
        W, H = ctx["W"], ctx["H"]
        nen_cd = ctx["cd"]["nen"][i % len(ctx["cd"]["nen"])] if ctx.get("cd") and "nen" not in C and not ctx.get("nen_rieng") else None
        self.nen = lam_nen(C.get("nen", nen_cd or ctx.get("nen")), W, H, ctx["goc"])
        self.cam = C.get("camera", {})
        ds = []
        for L in C.get("lop", []):
            if L.get("loai") in LOP_CHI_WEB:
                if not ctx.get("_bao_web"):
                    print("  (bỏ qua lớp %s: lớp này chỉ máy dựng web vẽ được; dựng bằng motion_web.py để có)" % L.get("loai"))
                    ctx["_bao_web"] = True
                continue
            ds += mo_khoi(L, ctx, self.dai) if L.get("loai") == "khoi" else [L]
        self.lop = [Lop(L, ctx, i * 100 + k, self.dai) for k, L in enumerate(ds)]
        self.rung = list(self.cam.get("rung", []))
        if isinstance(self.cam.get("rung"), dict):
            self.rung = [self.cam["rung"]]
        for lp in self.lop:  # chữ "đập" tự rung camera khi chạm
            if lp.chu and lp.chu.hu == "dap" and lp.L.get("rung_camera", True):
                self.rung.append({"bd": lp.bd + (lp.vao or {}).get("tre", 0) + lp.chu.dai_dv * 0.35, "dai": 0.35, "muc": lp.L.get("muc_rung", 14)})

    def camera(self, t):
        tu = self.cam.get("tu", {})
        den = self.cam.get("den", tu)
        e = ease(self.cam.get("easing", "inOutSine"))(kep(t / max(self.dai, 1e-3)))
        g = lambda k, d: tu.get(k, d) + (den.get(k, tu.get(k, d)) - tu.get(k, d)) * e
        z, x, y, r = g("zoom", 1.0), g("x", 0.0), g("y", 0.0), g("xoay", 0.0)
        for k, v in self.cam.get("kf", {}).items():
            val = noi_suy(v, t, None)
            if k == "zoom":
                z = val
            elif k == "x":
                x = val
            elif k == "y":
                y = val
            elif k == "xoay":
                r = val
        if self.cam.get("lac_tay"):
            m = self.cam["lac_tay"]
            x += m * nhieu_muot(t, self.i * 13 + 1, 0.35)
            y += m * nhieu_muot(t, self.i * 13 + 2, 0.35)
            r += m * 0.03 * nhieu_muot(t, self.i * 13 + 3, 0.3)
        dap = list(self.cam.get("dap", []))
        if self.cam.get("dap_nhip"):
            bd_canh = getattr(self, "bd_toan", self.ctx["_t_toan"] - t)
            dap += [b - bd_canh for b in self.ctx.get("nhip", [])[::int(self.cam.get("moi_nhip", 1))]]
        truoc = [d for d in dap if d <= t]
        if truoc:
            dt = t - max(truoc)
            # giật zoom: lên đỉnh trong ~3 khung rồi nhả mềm (không nhảy cóc một khung)
            z *= 1 + self.cam.get("muc_dap", 0.06) * (1 - math.exp(-dt * 45)) * math.exp(-dt * 7)
        for rg in self.rung:
            dt = t - rg.get("bd", 0)
            if 0 <= dt <= rg.get("dai", 0.3):
                a = rg.get("muc", 12) * (1 - dt / rg.get("dai", 0.3)) ** 2
                x += a * math.sin(dt * 2 * math.pi * 23 + 1.3)
                y += a * math.sin(dt * 2 * math.pi * 19 + 0.4)
        return z, x, y, r

    def M_cam(self, cam, z_sau):
        if z_sau <= 0:
            return np.eye(3)
        W, H = self.ctx["W"], self.ctx["H"]
        zoom, x, y, r = cam
        f = 1.0 / z_sau
        zf = 1 + (zoom - 1) * f
        return M_dich(W / 2, H / 2) @ M_xoay(r * f) @ M_ti_le(zf) @ M_dich(-W / 2 - x * f, -H / 2 - y * f)

    def ve(self, t, S, log=None):
        """Dựng khung của cảnh tại thời gian cục bộ t. S = hệ số thu nhỏ (bản nháp)."""
        W, H = self.ctx["W"], self.ctx["H"]
        Wc, Hc = int(round(W * S)), int(round(H * S))
        if S != 1 and getattr(self, "_nen_S", (None,))[0] != S:
            self._nen_S = (S, self.nen.resize((Wc, Hc), RS.BILINEAR))
        canvas = (self.nen if S == 1 else self._nen_S[1]).copy()
        cam = self.camera(t)
        MS = M_ti_le(S)
        beats = self.ctx.get("nhip", [])
        for lp in self.lop:
            if not lp.song(t):
                continue
            x, y, sc, rot, mo, lo = lp.bien_doi(t, beats)
            if mo <= 0.003:
                continue
            Mc = MS @ self.M_cam(cam, lp.z)
            if lp.loai == "hat":
                h = lp.hat
                tl = t
                for j in range(len(h["x"])):
                    zf = 1 / h["z"][j]
                    px = (h["x"][j] + h["toc"][0] * tl * zf + 10 * math.sin(tl * 0.7 + h["pha"][j])) % (W + 80) - 40
                    py = (h["y"][j] + h["toc"][1] * tl * zf) % (H + 80) - 40
                    s = h["co"][j] * zf / 32.0
                    Mj = MS @ self.M_cam(cam, lp.z * h["z"][j]) @ M_dich(px, py) @ M_ti_le(s) @ M_dich(-32, -32)
                    ve_sprite(canvas, lp.sp, Mj, mo * h["mo"][j])
                continue
            Ml = Mc @ M_dich(x, y) @ M_xoay(rot) @ M_ti_le(sc)
            if lp.chu:
                ch = lp.chu
                st = lp.bd + (lp.vao or {}).get("tre", 0) if isinstance(lp.vao, dict) else lp.bd
                hops = []
                for (u, dx, dy, usc, urot, umo, cat) in ch.don_vi_tai(t - st):
                    usx, usy = usc if isinstance(usc, tuple) else (usc, usc)
                    if umo <= 0.003 or usx <= 0.001 or usy <= 0.001:
                        continue
                    sp = u["sp"]
                    Mb = M_dich(-lp.neo[0] * ch.bw, -lp.neo[1] * ch.bh)
                    Mu = M_dich(u["ox"] + sp.w / 2 + dx, u["oy"] + sp.h / 2 + dy) @ M_xoay(urot) @ M_ti_le(usx, usy) @ M_dich(-sp.w / 2, -sp.h / 2)
                    M = Ml @ Mb @ Mu
                    if cat is None and lo:
                        cat = (0, 0, sp.w * lo[1], sp.h) if lo[0] == "ngang" else (0, sp.h * (1 - lo[1]), sp.w, sp.h)
                    if cat is not None and u["loai"] == "chu" and ch.hu == "truot-dong":
                        M = Ml @ Mb @ M_dich(u["ox"] + dx, u["oy"] + dy)
                    hop = ve_sprite(canvas, sp, M, mo * umo, cat)
                    if hop and u["loai"] == "chu" and hasattr(sp, "muc_chu"):
                        a0, b0, a1, b1 = sp.muc_chu
                        if cat is not None:
                            b1 = min(b1, cat[3])
                        g4 = M @ np.array([[a0, a1, a1, a0], [b0, b0, b1, b1], [1, 1, 1, 1]], dtype=np.float64)
                        hops.append((g4[0].min(), g4[1].min(), g4[0].max(), g4[1].max()))
                if ch.hu == "go-chu" and lp.L.get("con_tro", True):
                    self._con_tro(canvas, lp, ch, t - st, Ml, mo)
                if log is not None and hops:
                    x0 = min(h[0] for h in hops) / S
                    y0 = min(h[1] for h in hops) / S
                    x1 = max(h[2] for h in hops) / S
                    y1 = max(h[3] for h in hops) / S
                    log.append({"lop": lp.ten, "loai": "chu", "noi_dung": ch.noi_dung, "hop": [x0, y0, x1, y1], "mo": mo,
                                "co_px": ch.co * sc * self._zoom_hieu_dung(cam, lp.z), "mau": ch.mau[:3],
                                "co_vien": bool(ch.vien) or bool(ch.nen), "xong_vao": (t - st) >= ch.thoi_gian_vao(),
                                "dang_dem": ch.hu == "dem-so" and 0 <= t - st <= float(ch.L.get("dai_dem", 1.2)) + 0.05,
                                "tam": [float(v) / S for v in (Ml @ np.array([0, 0, 1.0]))[:2]]})
                continue
            if lp.video:
                k = min(int((t - lp.bd) * self.ctx["fps"]), len(lp.video) - 1)
                if lp.L.get("lap") and t - lp.bd >= len(lp.video) / self.ctx["fps"]:
                    k = int((t - lp.bd) * self.ctx["fps"]) % len(lp.video)
                if k != lp._vid_k:
                    lp._vid_k = k
                    lp.sp = Sprite(Image.open(lp.video[k]).convert("RGBA"))
            sp = lp.sp
            if getattr(lp, "ve_dong", None) is not None:  # lớp vẽ lại mỗi khung (đồ thị, cột đua)
                sp = Sprite(lp.ve_dong(t))
                M = Ml @ M_dich(-lp.neo[0] * sp.w, -lp.neo[1] * sp.h)
            elif lp.loai == "hinh" and lp.L.get("dang") == "duong":
                sp = Sprite(lp._ve_duong(noi_suy(lp.kf.get("ve"), t, 1.0)))
                Ml = Ml @ M_dich(lp.goc_duong[0], lp.goc_duong[1])
                M = Ml
            elif lp.loai == "hinh" and lp.L.get("dang") == "cung":
                sp = Sprite(lp._ve_cung(noi_suy(lp.kf.get("ve"), t, 1.0)))
                M = Ml @ M_dich(-lp.neo[0] * sp.w, -lp.neo[1] * sp.h)
            elif getattr(lp, "pad_the", None) is not None:  # thẻ: neo theo hình thẻ, không theo phần bóng
                P = lp.pad_the
                M = Ml @ M_dich(-P - lp.neo[0] * (sp.w - 2 * P), -P - lp.neo[1] * (sp.h - 2 * P))
                if getattr(lp, "kinh", 0) > 0 and mo > 0.02:
                    self._kinh_mo(canvas, lp, M, P, mo, S)
            else:
                tld = getattr(lp, "ti_le_dung", 1.0)
                M = Ml @ M_ti_le(tld) @ M_dich(-lp.neo[0] * sp.w, -lp.neo[1] * sp.h)
            cat = None
            if lo:
                cat = (0, 0, sp.w * kep(lo[1]), sp.h) if lo[0] == "ngang" else (0, sp.h * (1 - kep(lo[1])), sp.w, sp.h)
            hop = ve_sprite(canvas, sp, M, mo, cat)
            if log is not None and hop:
                log.append({"lop": lp.ten, "loai": lp.loai, "tam": [float(v) / S for v in (Ml @ np.array([0, 0, 1.0]))[:2]],
                            "co": [(hop[2] - hop[0]) / S, (hop[3] - hop[1]) / S]})
        return canvas, cam

    def thiet_ke(self):
        """Tóm tắt thiết kế cảnh cho bước soát chất lượng motion."""
        cam = self.cam
        tu, den = cam.get("tu", {}), cam.get("den", cam.get("tu", {}))
        cam_dong = any(abs(float(tu.get(k, d)) - float(den.get(k, d))) > e for k, d, e in
                       (("zoom", 1, 0.01), ("x", 0, 4), ("y", 0, 4), ("xoay", 0, 0.3))) or bool(cam.get("lac_tay")) or bool(cam.get("dap")) or bool(cam.get("dap_nhip"))
        lop_dong = []
        vao_ = []
        easing = []
        for lp in self.lop:
            L = lp.L
            if L.get("lien_tuc") or L.get("kf") or lp.loai in ("hat", "video") or lp.video:
                lop_dong.append(lp.ten)
            if lp.vao or lp.chu:
                st = lp.bd + ((lp.vao or {}).get("tre", 0) if isinstance(lp.vao, dict) else 0)
                vao_.append(round(st, 3))
                if isinstance(lp.vao, dict) and lp.vao.get("easing"):
                    easing.append(lp.vao["easing"])
        chu = [{"hieu_ung": lp.chu.hu, "so_tu": len(tach_tu(lp.chu.noi_dung)), "bd": round(lp.bd, 3), "khoi": bool(lp.L.get("_khoi"))}
               for lp in self.lop if lp.chu]
        chi_tiet = []  # từng lớp: vào/ra (thời lượng, đường cong thực dùng), font, cỡ, màu chữ
        for lp in self.lop:
            L = lp.L
            if L.get("_noi_bo"):
                continue
            mt = {"ten": lp.ten, "loai": lp.loai, "bd": round(lp.bd, 3), "khoi": L.get("_khoi")}
            for k_, vr, mac in (("vao", lp.vao, None), ("ra", lp.ra, "nhan-manh-ra")):
                if vr:
                    vr = vr if isinstance(vr, dict) else {"kieu": vr}
                    mt[k_] = {"kieu": vr.get("kieu", "mo"), "dai": float(vr.get("dai", 0.5)),
                              "easing": vr.get("easing", mac or ("lo-xo" if vr.get("kieu") == "nay" else "nhan-manh-vao"))}
            if lp.chu:
                ch = lp.chu
                mt["chu"] = {"hieu_ung": ch.hu, "font": os.path.basename(ch.fpath).split("[")[0].split("-")[0].split(".")[0],
                             "co": round(ch.co, 1), "mau": "#%02x%02x%02x" % tuple(ch.mau[:3]),
                             "dai_vao": round(ch.dai_dv + ch.tre * max(len(ch.dv) - 1, 0) if hasattr(ch, "dv") else ch.dai_dv, 3)}
            chi_tiet.append(mt)
        hu = self.C.get("hieu_ung") or []
        return {"camera_dong": cam_dong, "lop_dong": lop_dong, "vao": sorted(vao_), "easing": easing, "chu": chu, "chi_tiet": chi_tiet,
                "khoi": sorted({lp.L["_khoi"] for lp in self.lop if lp.L.get("_khoi")}),
                "hieu_ung_khung": [e.get("kieu") for e in (hu if isinstance(hu, list) else [hu])], "so_lop": len(self.lop)}

    def _kinh_mo(self, canvas, lp, M, P, mo, S):
        """Kính mờ: làm nhoè phần khung nằm dưới thẻ (backdrop blur), cắt theo bo góc của thẻ."""
        w, h = lp.kt_the
        g = M @ np.array([[P, P + w, P + w, P], [P, P, P + h, P + h], [1, 1, 1, 1]], dtype=np.float64)
        x0, y0, x1, y1 = int(math.floor(g[0].min())), int(math.floor(g[1].min())), int(math.ceil(g[0].max())), int(math.ceil(g[1].max()))
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(canvas.width, x1), min(canvas.height, y1)
        if X1 - X0 < 4 or Y1 - Y0 < 4:
            return
        r = max(1, int(lp.kinh * S * (x1 - x0) / max(w * S, 1)))
        le = r * 2
        vung = canvas.crop((max(0, X0 - le), max(0, Y0 - le), min(canvas.width, X1 + le), min(canvas.height, Y1 + le)))
        vung = vung.filter(ImageFilter.GaussianBlur(r))
        ox, oy = X0 - max(0, X0 - le), Y0 - max(0, Y0 - le)
        vung = vung.crop((ox, oy, ox + X1 - X0, oy + Y1 - Y0))
        mk = lp.mat_na_the.resize((max(1, x1 - x0), max(1, y1 - y0)), RS.BILINEAR).crop((X0 - x0, Y0 - y0, X1 - x0, Y1 - y0))
        if mo < 0.999:
            mk = mk.point(lambda v: int(v * mo))
        canvas.paste(vung, (X0, Y0), mk)

    def _zoom_hieu_dung(self, cam, z):
        return 1.0 if z <= 0 else 1 + (cam[0] - 1) / z

    def _con_tro(self, canvas, lp, ch, tl, Ml, mo):
        hien = [u for (u, dx, dy, sc, r, m, c) in ch.don_vi_tai(tl) if m > 0 and u["loai"] == "chu"]
        if not hien:
            return
        het = len(hien) == len([u for u in ch.dv if u["loai"] == "chu"])
        if het and int(tl * 2.2) % 2 == 1:
            return
        u = hien[-1]
        f = ch.f
        asc, desc = f.getmetrics()
        x = u["ox"] + u["sp"].w - (u["sp"].w - f.getlength(" ")) * 0
        pad_x = u["sp"].w - (u["sp"].w - 0)
        bw = max(3, ch.co * 0.07)
        bh = (asc + desc) * 0.9
        if not hasattr(ch, "_sp_tro"):
            c = ch.mau
            ch._sp_tro = Sprite(ve_sieu_mau(bw, bh, lambda d, s: d.rectangle([0, 0, bw * s, bh * s], fill=c)))
        # ký tự cuối đã hiện: con trỏ đặt ngay sau nó (theo bề rộng chữ thật, không tính phần đệm)
        pad = (u["sp"].w - f.getlength(self._chu_cua(ch, u))) / 2
        x = u["ox"] + u["sp"].w - pad + ch.co * 0.04
        y = u["oy"] + (u["sp"].h - bh) / 2 + ch.co * 0.1
        Mb = M_dich(-lp.neo[0] * ch.bw, -lp.neo[1] * ch.bh)
        ve_sprite(canvas, ch._sp_tro, Ml @ Mb @ M_dich(x, y), mo)

    @staticmethod
    def _chu_cua(ch, u):
        for k, v in ch._cache.items():
            if v[0] is u["sp"]:
                return k[0]
        return " "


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

# ----------------------------------------------------------------------------- dựng cả video

class Dung:
    def __init__(self, spec_path, chat_luong="chuan"):
        with open(spec_path, encoding="utf-8") as f:
            self.spec = json.load(f)
        sp = self.spec
        k = sp.get("khung", {})
        self.W, self.H = int(k.get("rong", 1080)), int(k.get("cao", 1920))
        self.fps = float(k.get("fps", 30))
        goc = sp.get("thu_muc_goc") or os.path.dirname(os.path.abspath(spec_path))
        cd = doc_chu_de_spec(sp.get("chu_de", CHU_DE_MAC_DINH), goc)
        self.ctx = {"W": self.W, "H": self.H, "fps": self.fps, "goc": goc, "cd": cd,
                    "font": sp.get("font") or (cd["font"]["tieu_de"] if cd else "rat-dam"),
                    "nen": k.get("nen", "#0b0d14"), "nen_rieng": "nen" in k, "tam": [], "nhip": sp.get("nhip", []), "_t_toan": 0.0,
                    "phong_anh": float(sp.get("phong_anh", 1.0))}
        self.cl = chat_luong
        self.S = 0.5 if chat_luong == "nhap" else 1.0
        nhoe = float(sp.get("nhoe_chuyen_dong", 0.5))
        self.n_phu = 4 if (chat_luong == "cao" and nhoe > 0) else 1
        self.nhoe = nhoe
        self.so_khop_nhip = self._khop_nhip(sp) if sp.get("khop_nhip") and sp.get("nhip") else 0
        self.canh = [Canh(C, self.ctx, i) for i, C in enumerate(sp["canh"])]
        t = 0.0
        self.bd = []
        for i, c in enumerate(self.canh):
            d = c.chuyen["dai"] if i > 0 else 0.0
            t -= d
            self.bd.append(max(t, 0.0))
            t = self.bd[-1] + c.dai
        self.tong = t
        for i, c in enumerate(self.canh):
            c.bd_toan = self.bd[i]
        self.vignette = float(sp.get("vignette", 0.0))
        self.hat_phim = float(sp.get("hat_phim", 0.0))
        self._vig = None
        self._noise = None

    @staticmethod
    def _khop_nhip(sp):
        """Kéo mốc xuất hiện của chữ, khối, hình về nhịp nhạc gần nhất (lệch tối đa 'khop_nhip' giây, mặc định 0,15).
        Chỉ đổi các lớp có bd > 0; nền và ảnh giữ nguyên. Trả số lớp đã kéo."""
        tol = sp["khop_nhip"] if isinstance(sp["khop_nhip"], (int, float)) and not isinstance(sp["khop_nhip"], bool) else 0.15
        nhip = sorted(float(b) for b in sp["nhip"])
        t, dem = 0.0, 0
        for i, C in enumerate(sp["canh"]):
            cc = C.get("chuyen_canh") or {}
            cc = cc if isinstance(cc, dict) else {"kieu": cc}
            d = 0.0 if i == 0 or cc.get("kieu", "cat") == "cat" else float(cc.get("dai", 0.45))
            bd_c = max(t - d, 0.0)
            t = bd_c + float(C.get("dai", 3))
            for L in C.get("lop", []):
                if L.get("loai") in ("anh", "video", "hat") or not L.get("bd") or L.get("khong_khop_nhip"):
                    continue
                goc = bd_c + float(L["bd"])
                gan = min(nhip, key=lambda b: abs(b - goc))
                if 0 < abs(gan - goc) <= tol and gan - bd_c >= 0:
                    L["bd"] = round(gan - bd_c, 3)
                    dem += 1
        return dem

    def canh_tai(self, t):
        ds = [i for i, c in enumerate(self.canh) if self.bd[i] <= t < self.bd[i] + c.dai]
        if not ds:
            ds = [len(self.canh) - 1]
        return ds

    def khung(self, t, log=None):
        self.ctx["_t_toan"] = t
        ds = self.canh_tai(t)
        if len(ds) == 1:
            i = ds[0]
            im, cam = self.canh[i].ve(t - self.bd[i], self.S, log)
            arr = self._hu_canh(np.asarray(im.convert("RGB"), np.float32), i, t)
            return self._hu_chung(arr, t), i, cam, None
        a, b = ds[-2], ds[-1]
        A_im, _ = self.canh[a].ve(t - self.bd[a], self.S, None)
        B_im, cam = self.canh[b].ve(t - self.bd[b], self.S, log)
        cb = self.canh[b].chuyen
        d = max(cb["dai"], 1e-3)
        pr = kep((t - self.bd[b]) / d)
        e = ease(cb.get("easing", "vut" if cb["kieu"].startswith(CHUYEN_DONG) else "inOutSine"))
        p = e(pr)
        p2 = e(kep(pr + 1 / (self.fps * d)))
        A = self._hu_canh(np.asarray(A_im.convert("RGB"), np.float32), a, t)
        B = self._hu_canh(np.asarray(B_im.convert("RGB"), np.float32), b, t)
        return self._hu_chung(ghep_chuyen(A, B, cb["kieu"], p, abs(p2 - p), cb), t), b, cam, (cb["kieu"], pr)

    def _hu_canh(self, arr, i, t):
        ds = self.canh[i].C.get("hieu_ung")
        if not ds:
            return arr
        return ap_hieu_ung(arr, ds if isinstance(ds, list) else [ds], t - self.bd[i], self.fps)

    def _hu_chung(self, arr, t):
        ds = self.spec.get("hieu_ung")
        if not ds:
            return arr
        return ap_hieu_ung(arr, ds if isinstance(ds, list) else [ds], t, self.fps)

    def _can_nhoe(self, t, cam, chuyen):
        """Chỉ dựng thêm khung phụ (nhoè chuyển động) khi có chuyển động nhanh: tiết kiệm 3-4 lần thời gian."""
        if chuyen:
            return True
        ci = self.canh_tai(t)[-1]
        c = self.canh[ci]
        dt = 1.0 / self.fps
        a = c.camera(max(t - self.bd[ci] - dt, 0))
        b = cam
        dich = max(abs(b[0] - a[0]) * math.hypot(self.W, self.H) / 2, math.hypot(b[1] - a[1], b[2] - a[2]))
        if dich > self.W * 0.004:
            return True
        tl = t - self.bd[ci]
        for lp in c.lop:  # lớp đang vào/ra hoặc chữ đang đập/nảy
            for vr, ra in ((lp.vao, False), (lp.ra, True)):
                if vr:
                    d = (vr if isinstance(vr, dict) else {}).get("dai", 0.5)
                    st = lp.kt - d if ra else lp.bd + (vr if isinstance(vr, dict) else {}).get("tre", 0)
                    if st <= tl <= st + d:
                        return True
            if lp.chu and lp.chu.hu in ("dap", "nay-tung-tu", "truot-dong", "chu-chay"):
                st = lp.bd + ((lp.vao or {}).get("tre", 0) if isinstance(lp.vao, dict) else 0)
                if st <= tl <= st + lp.chu.thoi_gian_vao():
                    return True
        return False

    def hoan_thien(self, arr, fi):
        H, W = arr.shape[:2]
        if self.vignette > 0:
            if self._vig is None or self._vig.shape[:2] != (H, W):
                yy, xx = np.ogrid[0:H, 0:W]
                d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / math.sqrt(2)
                self._vig = (1 - self.vignette * np.clip((d - 0.35) / 0.65, 0, 1) ** 1.8)[..., None].astype(np.float32)
            arr = arr * self._vig
        if self.hat_phim > 0:
            if self._noise is None or self._noise[0].shape != (H, W):
                r = np.random.RandomState(5)
                self._noise = [(r.normal(0, 1, (H, W)) * 255 * self.hat_phim * 0.35).astype(np.float32) for _ in range(6)]
            arr = arr + self._noise[fi % 6][..., None]
        return np.clip(arr + 0.5, 0, 255).astype(np.uint8)

    def dung_video(self, ra, tu=0.0, den=None, log_path=None, giu_tam=False):
        den = self.tong if den is None else min(den, self.tong)
        n = int(round((den - tu) * self.fps))
        W, H = int(round(self.W * self.S)), int(round(self.H * self.S))
        tam_video = ra if not self._co_am_thanh() else os.path.splitext(ra)[0] + "_khong_tieng.mp4"
        lenh = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "%g" % self.fps,
                "-i", "-", "-c:v", "libx264", "-preset", "medium" if self.cl != "nhap" else "veryfast",
                "-crf", "18" if self.cl != "nhap" else "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tam_video]
        pr = subprocess.Popen(lenh, stdin=subprocess.PIPE)
        log = {"fps": self.fps, "rong": self.W, "cao": self.H, "tong": den - tu, "tu": tu, "doan": tu > 0 or den < self.tong - 1e-6, "chat_luong": self.cl,
               "nhoe_chuyen_dong": self.n_phu > 1, "nhip": [round(b - tu, 3) for b in self.ctx.get("nhip", []) if tu <= b <= den],
               "khop_nhip": self.so_khop_nhip, "chu_de": (lambda c: c if isinstance(c, str) else "rieng")(self.spec.get("chu_de", CHU_DE_MAC_DINH)), "canh": [], "khung": []}
        for i, c in enumerate(self.canh):
            if self.bd[i] + c.dai <= tu or self.bd[i] >= den:
                continue  # dựng một đoạn: nhật ký chỉ ghi cảnh có trong đoạn, thời gian tính theo file ra
            log["canh"].append({"so": i + 1, "bd": round(max(self.bd[i] - tu, 0), 3), "kt": round(min(self.bd[i] + c.dai, den) - tu, 3),
                                "chuyen": c.chuyen["kieu"], "dai_chuyen": c.chuyen["dai"], "thiet_ke": c.thiet_ke()})
        import time
        t0 = time.time()
        try:
            for fi in range(n):
                t = tu + fi / self.fps
                ghi = []
                arr, ci, cam, chuyen = self.khung(t, ghi)
                if self.n_phu > 1 and self._can_nhoe(t, cam, chuyen):
                    acc = arr.copy()
                    for k in range(1, self.n_phu):
                        tk = t + (k / self.n_phu - 0.5) * self.nhoe / self.fps
                        acc += self.khung(max(tk, 0), None)[0]
                    arr = acc / self.n_phu
                out = self.hoan_thien(arr, fi)
                pr.stdin.write(out.tobytes())
                log["khung"].append({"t": round(t - tu, 4), "canh": ci + 1, "cam": [round(v, 3) for v in cam],
                                     "chuyen": chuyen[0] if chuyen else None, "lop": ghi})
                if fi % max(1, int(self.fps * 2)) == 0:
                    el = time.time() - t0
                    con = el / max(fi, 1) * (n - fi)
                    print("  khung %d/%d (%.0f%%), còn khoảng %.0f giây" % (fi, n, 100 * fi / max(n, 1), con), flush=True)
        finally:
            pr.stdin.close()
            pr.wait()
        if pr.returncode != 0:
            raise RuntimeError("ffmpeg ghi video lỗi")
        if self._co_am_thanh():
            self.tron_am_thanh(tam_video, ra, tu, den)
            if not giu_tam:
                os.remove(tam_video)
        if log_path:
            with open(log_path, "w", encoding="utf-8") as f:
                json.dump(log, f, ensure_ascii=False)
        for d in self.ctx["tam"]:
            shutil.rmtree(d, ignore_errors=True)
        print("Xong: %s (%.1f giây, %d khung, %dx%d) trong %.0f giây" % (ra, den - tu, n, W, H, time.time() - t0))
        return log

    # -- âm thanh
    def _co_am_thanh(self):
        a = self.spec.get("am_thanh") or {}
        return bool(a.get("giong") or a.get("nhac") or a.get("sfx_tu_dong"))

    def su_kien_sfx(self):
        ev = []
        for i, c in enumerate(self.canh):
            k = c.chuyen["kieu"]
            if i > 0 and k.startswith(CHUYEN_DONG):
                ev.append(("vut", self.bd[i] - 0.08, c.chuyen["dai"] + 0.15))
            if i > 0 and k == "glitch":
                ev.append(("nhieu", self.bd[i] + c.chuyen["dai"] * 0.3, 0.3))
            for e in (c.C.get("hieu_ung") or []) if isinstance(c.C.get("hieu_ung"), list) else ([c.C["hieu_ung"]] if c.C.get("hieu_ung") else []):
                if e.get("kieu") == "chop":
                    for x in e.get("luc", []):
                        ev.append(("dap", self.bd[i] + x, 0))
                if e.get("kieu") == "glitch" and e.get("luc"):
                    for x in e["luc"]:
                        ev.append(("nhieu", self.bd[i] + x - 0.05, 0.2))
            for lp in c.lop:
                if lp.chu and lp.chu.hu in ("nay-tung-tu",):
                    ev.append(("bop", self.bd[i] + lp.bd + (lp.vao or {}).get("tre", 0) if isinstance(lp.vao, dict) else self.bd[i] + lp.bd, 0))
                if lp.chu and lp.chu.hu == "dap":
                    st = self.bd[i] + lp.bd + ((lp.vao or {}).get("tre", 0) if isinstance(lp.vao, dict) else 0)
                    ev.append(("dap", st + lp.chu.dai_dv * 0.3, 0))
                if lp.vao and isinstance(lp.vao, dict) and lp.vao.get("kieu") == "nay" and not lp.chu:
                    ev.append(("bop", self.bd[i] + lp.bd + lp.vao.get("tre", 0), 0))
        return ev

    def tron_am_thanh(self, video, ra, tu, den):
        a = self.spec["am_thanh"]
        goc = self.ctx["goc"]
        T = den - tu
        vao = ["-i", video]
        loc, nhan = [], []
        k = 1
        giong_nhan = None
        if a.get("giong"):
            vao += ["-i", os.path.join(goc, a["giong"])]
            tre = float(a.get("giong_tu", 0)) - tu
            loc.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,%satrim=0:%g,asetpts=N/SR/TB,volume=%g[g0]" % (
                k, ("adelay=%d|%d," % (tre * 1000, tre * 1000)) if tre > 0 else ("atrim=start=%g,asetpts=N/SR/TB," % -tre if tre < 0 else ""), T, a.get("am_luong_giong", 1.0)))
            giong_nhan = "g0"
            k += 1
        if a.get("nhac"):
            vao += ["-stream_loop", "-1", "-i", os.path.join(goc, a["nhac"])] if a.get("lap_nhac", True) else ["-i", os.path.join(goc, a["nhac"])]
            loc.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=start=%g:duration=%g,asetpts=N/SR/TB,volume=%g,"
                       "afade=t=in:d=%g,afade=t=out:st=%g:d=%g[n0]" % (k, float(a.get("nhac_tu", 0)) + tu, T, a.get("am_luong_nhac", 0.3),
                                                                 min(0.4, T / 4), max(T - min(1.5, T / 3), 0), min(1.5, T / 3)))
            k += 1
            if giong_nhan and a.get("giam_nhac_khi_noi", True):
                loc.append("[g0]asplit=2[g1][gs]")
                loc.append("[n0][gs]sidechaincompress=threshold=0.04:ratio=10:attack=15:release=350:makeup=1[n1]")
                giong_nhan = "g1"
                nhan.append("n1")
            else:
                nhan.append("n0")
        if giong_nhan:
            nhan.append(giong_nhan)
        if a.get("sfx_tu_dong"):
            ev = self.su_kien_sfx()
            if ev:
                buf = np.zeros((int(SR * (self.tong + 1)), 2))
                for loai, t0, d in ev:
                    s = {"vut": lambda: sfx_vut(max(0.25, min(d, 0.8)), int(t0 * 100)), "bop": sfx_bop, "dap": sfx_dap,
                         "nhieu": lambda: sfx_nhieu(max(0.12, min(d, 0.5)), int(t0 * 100))}[loai]()
                    i0 = int(max(t0, 0) * SR)
                    i1 = min(i0 + len(s), len(buf))
                    buf[i0:i1] += s[: i1 - i0] * a.get("am_luong_sfx", 0.5)
                tmp = tempfile.mktemp(suffix=".wav")
                self.ctx["tam_wav"] = tmp
                ghi_wav(tmp, buf)
                vao += ["-i", tmp]
                loc.append("[%d:a]atrim=start=%g:duration=%g,asetpts=N/SR/TB[s0]" % (k, tu, T))
                k += 1
                nhan.append("s0")
        if not nhan:
            shutil.copy(video, ra)
            return
        chuan_hoa = ("loudnorm=I=%g:TP=-1.5:LRA=11," % a.get("lufs", -14)) if T >= 3 else "alimiter=limit=0.89,"  # loudnorm cần >= 3 giây
        loc.append("%samix=inputs=%d:normalize=0:duration=longest,%sapad,atrim=0:%g[a]" % (
            "".join("[%s]" % x for x in nhan), len(nhan), chuan_hoa, T))
        lenh = ["ffmpeg", "-nostdin", "-v", "error", "-y"] + vao + ["-filter_complex", ";".join(loc), "-map", "0:v", "-map", "[a]",
                                                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", "%g" % T, ra]
        r = subprocess.run(lenh, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("ffmpeg trộn tiếng lỗi:\n" + r.stderr[-1500:])
        if self.ctx.get("tam_wav"):
            os.remove(self.ctx["tam_wav"])

# ----------------------------------------------------------------------------- tờ duyệt

def to_duyet(khung_list, ra, cot=4, rong_o=270, tieu_de=None):
    """Ghép nhiều khung (PIL) thành một ảnh duyệt có ghi thời gian."""
    if not khung_list:
        return
    w0, h0 = khung_list[0][1].size
    s = rong_o / w0
    ow, oh = int(w0 * s), int(h0 * s)
    hang = math.ceil(len(khung_list) / cot)
    lab = 30
    top = 44 if tieu_de else 0
    tam = Image.new("RGB", (cot * (ow + 8) + 8, top + hang * (oh + lab + 8) + 8), (24, 24, 28))
    d = ImageDraw.Draw(tam)
    fnt = font(tim_font("dam"), 20)
    if tieu_de:
        d.text((10, 10), tieu_de, font=font(tim_font("dam"), 24), fill=(240, 240, 240))
    for j, (nhan, im) in enumerate(khung_list):
        r, c = divmod(j, cot)
        x, y = 8 + c * (ow + 8), top + 8 + r * (oh + lab + 8)
        tam.paste(im.convert("RGB").resize((ow, oh), RS.LANCZOS), (x, y + lab))
        d.text((x + 2, y + 4), nhan, font=fnt, fill=(255, 214, 10))
    tam.save(ra, quality=90)


def tc(t):
    return "%02d:%05.2f" % (int(t // 60), t % 60)

# ----------------------------------------------------------------------------- mẫu (từ storyboard)

MAU = {
    # Mỗi mẫu gắn một chủ đề (assets/thiet_ke/chu_de.json): font theo vai (tieu-de, noi-dung, so, nhan) và màu lấy từ chủ đề.
    # Mẫu không có "nen" thì dùng nền của chủ đề.
    "giai-thich": {"mo_ta": "Giải thích, chia sẻ mẹo: nền dịu, chữ hiện qua mặt nạ từng từ, chuyển trượt, camera đẩy chậm",
                   "chu_de": "toi-hien-dai",
                   "chu": {"hieu_ung": ["hien-mat-na", "tach-dong"], "co": 92, "font": "tieu-de", "vi_tri": "tren", "so_le": "nhanh-dan"},
                   "chuyen": ["truot-trai", "truot-len"], "dai_chuyen": 0.45, "zoom": [1.0, 1.08],
                   "hat": True, "vignette": 0.25, "hat_phim": 0.0},
    "top-list": {"mo_ta": "Top N: số thứ tự to đập vào, tiêu đề nảy lò xo từng từ, chuyển quét nhanh",
                 "chu_de": "tuoi-tre",
                 "nen": [["#ff375f", "#2a0612"], ["#ff9f0a", "#2b1500"], ["#0a84ff", "#020f24"]],
                 "chu": {"hieu_ung": "nay-tung-tu", "co": 96, "font": "tieu-de", "vi_tri": "tren"},
                 "chuyen": ["quet-trai"], "dai_chuyen": 0.35, "zoom": [1.05, 1.16], "so_thu_tu": True,
                 "hat": False, "vignette": 0.3, "hat_phim": 0.03},
    "tin-nhanh": {"mo_ta": "Tin nhanh: thanh tiêu đề dưới, chữ trượt dòng, ảnh trôi chậm, chuyển mờ",
                  "chu_de": "doanh-nghiep",
                  "nen": [["#202020", "#000000"]],
                  "chu": {"hieu_ung": "truot-dong", "co": 78, "font": "tieu-de", "vi_tri": "duoi",
                          "nen_chu": {"mau": "#d70015", "bo_goc": 10}},
                  "chuyen": ["mo"], "dai_chuyen": 0.4, "zoom": [1.0, 1.06], "hat": False, "vignette": 0.15, "hat_phim": 0.0},
    "trailer-game": {"mo_ta": "Trailer game: tối, tương phản, chữ đập + rung, chớp trắng, hạt bụi, hạt phim",
                     "chu_de": "cong-nghe",
                     "nen": [["#10131c", "#000000"], ["#1d0b0b", "#000000"]],
                     "chu": {"hieu_ung": ["dap", "phong-chu-mo"], "co": 120, "font": "tieu-de", "vi_tri": "giua",
                             "vien": {"mau": "#000000", "day": 6}},
                     "chuyen": ["chop-trang", "zoom-vao"], "dai_chuyen": 0.3, "zoom": [1.0, 1.2], "hat": True,
                     "vignette": 0.45, "hat_phim": 0.05},
    "cau-chuyen": {"mo_ta": "Kể chuyện, trích dẫn: chậm, chữ tách dòng mềm, chuyển mờ, ảnh có chiều sâu",
                   "chu_de": "am-ap",
                   "chu": {"hieu_ung": ["tach-dong", "truot-dong"], "co": 84, "font": "tieu-de", "vi_tri": "duoi", "so_le": "cham-dan"},
                   "chuyen": ["mo"], "dai_chuyen": 0.8, "zoom": [1.0, 1.07], "hat": True, "vignette": 0.35, "hat_phim": 0.025},
    "quang-cao": {"mo_ta": "Quảng cáo sản phẩm: nhịp nhanh, chữ chuyển màu phát sáng, đập theo nhịp, quét màu, cảnh cuối có nút đăng ký",
                  "chu_de": "tuoi-tre",
                  "nen": [["#ff2d55", "#1a0010"], ["#5e5ce6", "#07061c"], ["#ff9f0a", "#1f0d00"]],
                  "chu": {"hieu_ung": ["phong-tung-tu", "bay-tung-chu", "dap"], "co": 110, "font": "tieu-de", "vi_tri": "giua",
                          "vien": {"mau": "#000000", "day": 5}},
                  "phong_chu": {"to_chuyen_mau": ["#ffffff", "#ffd60a"], "phat_sang": {"mau": "#ff375f", "mo": 0.6, "do_lan": 20}},
                  "chuyen": ["quet-mau", "zoom-vao", "cheo"], "dai_chuyen": 0.4, "mau_chuyen": ["#ffd60a", "#ffffff"],
                  "zoom": [1.02, 1.14], "dap_nhip": True, "cta": True, "hat": False, "vignette": 0.3, "hat_phim": 0.0},
    "so-lieu": {"mo_ta": "Số liệu, báo cáo: nền sạch theo chủ đề, chữ hiện qua mặt nạ, biểu đồ và thẻ số tự đếm, chuyển chéo gọn",
                "chu_de": "doanh-nghiep",
                "chu": {"hieu_ung": ["hien-mat-na", "phong-chu-mo"], "co": 88, "font": "tieu-de", "vi_tri": "tren"},
                "chuyen": ["cheo", "truot-trai"], "dai_chuyen": 0.45, "zoom": [1.0, 1.04],
                "hat": False, "vignette": 0.12, "hat_phim": 0.0},
    "bao-cao": {"mo_ta": "Báo cáo dạng trang chiếu: mỗi cảnh một tiêu đề, một biểu đồ trong thẻ và một dòng nhận xét; camera gần như đứng yên",
                "chu_de": "toi-hien-dai",
                "chu": {"hieu_ung": "hien-mat-na", "co": 80, "font": "tieu-de", "vi_tri": "tren"},
                "chuyen": ["truot-trai", "cheo"], "dai_chuyen": 0.5, "zoom": [1.0, 1.02],
                "hat": False, "vignette": 0.1, "hat_phim": 0.0},
    "su-kien": {"mo_ta": "Sự kiện, giải đấu: chữ xáo trộn kiểu máy, glitch, ô vuông, tách màu nhẹ, có thể đếm ngược mở đầu",
                "chu_de": "neon-dem",
                "nen": [["#120024", "#000000"], ["#001a2c", "#000000"]],
                "chu": {"hieu_ung": ["xao-tron", "nhieu", "phong-tung-tu"], "co": 112, "font": "tieu-de", "vi_tri": "giua"},
                "phong_chu": {"vien_ngoai": {"mau": "#bf5af2", "day": 4}, "phat_sang": {"mau": "#0af", "mo": 0.7, "do_lan": 18}},
                "chuyen": ["glitch", "khoi-vuong", "zoom-vao"], "dai_chuyen": 0.35, "zoom": [1.0, 1.18],
                "hieu_ung": [{"kieu": "tach-mau", "muc": 0.5}], "hat": True, "vignette": 0.45, "hat_phim": 0.04},
    "phong-van": {"mo_ta": "Phỏng vấn, chia sẻ: thanh tên người nói, chữ trượt dòng, chuyển mờ, màu phim ấm nhẹ",
                  "chu_de": "toi-hien-dai",
                  "nen": [["#2a2a2a", "#0b0b0b"]],
                  "chu": {"hieu_ung": ["truot-dong", "hien-mat-na"], "co": 82, "font": "tieu-de", "vi_tri": "tren"},
                  "chuyen": ["mo", "mo-nhoe"], "dai_chuyen": 0.5, "zoom": [1.0, 1.05],
                  "hieu_ung": [{"kieu": "mau-phim", "loai": "am", "muc": 0.5}], "hat": False, "vignette": 0.3, "hat_phim": 0.02},
    "vui-nhon": {"mo_ta": "Vui nhộn, giải trí: màu tươi, chữ nảy lò xo, lật, uốn sóng, viền đôi, chuyển tròn, rèm, cửa",
                 "chu_de": "tuoi-tre",
                 "nen": [["#ffcc00", "#ff6b00"], ["#34c759", "#007a3d"], ["#5ac8fa", "#0060df"], ["#ff6ac1", "#b1005f"]],
                 "chu": {"hieu_ung": ["nay-tung-tu", "lat-chu", "song"], "co": 104, "font": "tieu-de", "vi_tri": "giua", "mau": "#ffffff",
                         "vien": {"mau": "#1c1c1e", "day": 8}},
                 "phong_chu": {"vien_ngoai": {"mau": "#ffffff", "day": 5}},
                 "chuyen": ["tron", "rem", "cua"], "dai_chuyen": 0.45, "zoom": [1.0, 1.08], "hat": False, "vignette": 0.0, "hat_phim": 0.0},
}


def tu_storyboard(sb_path, ten_mau, ra):
    with open(sb_path, encoding="utf-8") as f:
        sb = json.load(f)
    M = MAU[ten_mau]
    cd_ten = sb.get("chu_de") or M.get("chu_de", CHU_DE_MAC_DINH)
    CD = doc_chu_de_spec(cd_ten, os.path.dirname(os.path.abspath(sb_path))) or CHU_DE[CHU_DE_MAC_DINH]
    nen_mau = M.get("nen")
    tl = sb.get("ti_le", "9:16")
    W, H = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}[tl]
    doc = H > W
    canh = sb["canh"]
    goc_sb = os.path.dirname(os.path.abspath(sb_path))
    goc_ra = os.path.dirname(os.path.abspath(ra))
    rel = lambda p: os.path.relpath(os.path.join(goc_sb, p), goc_ra).replace("\\", "/")
    out = []
    n = len(canh)
    tong = sb.get("tong") or (canh[-1]["kt"] if canh else 0)
    d_list = [0.0] + [M["dai_chuyen"]] * (n - 1)
    for i, c in enumerate(canh):
        bd_i = c.get("bd", 0)
        kt_i = c.get("kt", bd_i + c.get("dai", 3))
        T_i = max(0.0, bd_i - d_list[i] / 2)
        T_next = (canh[i + 1]["bd"] - d_list[i + 1] / 2) if i + 1 < n else tong
        dai = (T_next + (d_list[i + 1] if i + 1 < n else 0)) - T_i
        if nen_mau and not sb.get("chu_de"):  # mẫu có nền riêng; người dùng chọn chủ đề thì dùng nền chủ đề
            nen = {"toa_sang": nen_mau[i % len(nen_mau)], "tam": [0.5, 0.32]}
        else:
            nen = dict(CD["nen"][i % len(CD["nen"])])
        z0, z1 = M["zoom"]
        if i % 2:
            z0, z1 = z1, z0
        lop = []
        if c.get("file_hinh"):
            if c.get("file_lop_truoc"):  # 2.5D: nền xa + người/vật gần
                lop.append({"loai": "anh", "file": rel(c["file_hinh"]), "vua": "phu", "z": 2.6, "ten": "nen_xa"})
                lop.append({"loai": "anh", "file": rel(c["file_lop_truoc"]), "vua": "phu", "z": 1.0, "ten": "lop_gan",
                            "du_phong": 0.12})
            else:
                lop.append({"loai": "anh", "file": rel(c["file_hinh"]), "vua": "phu", "z": 1.0, "ten": "anh",
                            "lien_tuc": [{"kieu": "phong-dan", "tu": 1.0, "den": 1.04}]})
            vi_chu = "tren" if (M.get("so_thu_tu") or c.get("khoi") or c.get("so_lieu") is not None or c.get("ten")) else M["chu"]["vi_tri"]
            if vi_chu == "tren":
                lop.append({"loai": "hinh", "dang": "mo-dan", "huong": "tren", "rong": W, "cao": int(H * 0.48), "mau": "#000000c0",
                            "vi_tri": [W / 2, H * 0.24], "z": 0, "ten": "lot_toi"})
            elif vi_chu == "duoi":
                lop.append({"loai": "hinh", "dang": "mo-dan", "huong": "duoi", "rong": W, "cao": int(H * 0.5), "mau": "#000000c8",
                            "vi_tri": [W / 2, H * 0.75], "z": 0, "ten": "lot_toi"})
            else:
                lop.append({"loai": "hinh", "dang": "mo-dan", "huong": "giua", "rong": W, "cao": int(H * 0.45), "mau": "#000000a0",
                            "vi_tri": [W / 2, H * 0.5], "z": 0, "ten": "lot_toi"})
        if M.get("hat"):
            lop.append({"loai": "hat", "so": 28, "co": [3, 10], "mau": "#ffffff", "do_mo": [0.15, 0.5], "toc_do": [6, -22], "z": 1.4, "ten": "bui"})
        chu_txt = c.get("chu") or ""
        ch = dict(M["chu"])
        if M.get("so_thu_tu"):
            so = n - i if sb.get("dem_nguoc", True) else i + 1
            lop.append({"loai": "chu", "noi_dung": "#%d" % so, "hieu_ung": "dap", "co": 260 if doc else 200, "font": "so", "z": 0,
                        "vi_tri": [W * 0.5, H * (0.17 if doc else 0.2)], "mau": CD["mau"].get("nhan", "#ffd60a"), "vien": {"mau": "#000000", "day": 10},
                        "bd": 0.15, "ten": "so"})
        if isinstance(ch.get("hieu_ung"), list):
            ch["hieu_ung"] = ch["hieu_ung"][i % len(ch["hieu_ung"])]
        ch.update(M.get("phong_chu", {}))
        khoi = c.get("khoi") or []
        khoi = [khoi] if isinstance(khoi, dict) else list(khoi)
        nhan = M.get("mau_nhan")
        sl = c.get("so_lieu")
        if isinstance(sl, list) and sl:
            khoi.append({"khoi": "bieu-do-cot", "du_lieu": sl, "don_vi": c.get("don_vi", ""), "vi_tri": [W / 2, H * 0.6]})
        elif sl is not None:
            khoi.append({"khoi": "the-so-lieu", "so": str(sl), "nhan": c.get("nhan_so", ""), "vi_tri": [W / 2, H * 0.55]})
        if c.get("ten"):
            khoi.append({"khoi": "thanh-ten", "ten_nguoi": c["ten"], "chuc_danh": c.get("chuc_danh", "")})
        if c.get("nhan_xet"):  # một dòng nhận xét ở dưới (kiểu trang báo cáo)
            lop.append({"loai": "chu", "noi_dung": c["nhan_xet"], "hieu_ung": "hien-mat-na", "co": 54 if doc else 46, "font": "noi-dung",
                        "mau": CD["mau"].get("chu_phu"), "vi_tri": [W / 2, H * (0.86 if doc else 0.88)], "rong_toi_da": W * 0.82,
                        "bd": 1.1, "z": 0, "ten": "nhan_xet", "bong": False})
        if M.get("cta") and i == n - 1 and sb.get("cta", True):
            khoi.append({"khoi": "nut-dang-ky", "chu": sb.get("cta") if isinstance(sb.get("cta"), str) else "ĐĂNG KÝ",
                         "vi_tri": [W / 2, H * (0.68 if doc else 0.72)], "luc_bam": max(1.0, dai * 0.55)})
        for K in khoi:
            K = dict(K)
            if nhan:
                K.setdefault("mau_chinh", nhan)
            K.setdefault("loai", "khoi")
            K["loai"] = "khoi"
            lop.append(K)
        if chu_txt and khoi and M["chu"]["vi_tri"] != "tren":
            ch["vi_tri"] = "tren"
        if chu_txt:
            vi = ch.pop("vi_tri")
            vt = {"tren": [W / 2, H * (0.2 if doc else 0.2)], "giua": [W / 2, H * 0.5], "duoi": [W / 2, H * (0.7 if doc else 0.78)]}[vi]
            if M.get("so_thu_tu"):
                vt = [W / 2, H * (0.3 if doc else 0.4)]
            if not doc:
                ch["co"] = int(ch["co"] * 0.85)
            ch.update({"loai": "chu", "noi_dung": chu_txt, "z": 0, "vi_tri": vt, "bd": 0.25 if i else 0.15, "ten": "chu",
                       "rong_toi_da": W * (0.84 if doc else 0.7), "tu_khoa": c.get("tu_khoa", []),
                       "ra": {"kieu": "mo", "dai": 0.25}})
            lop.append(ch)
        cc = {"kieu": M["chuyen"][i % len(M["chuyen"])], "dai": d_list[i]} if i else None
        if cc and M.get("mau_chuyen"):
            cc["mau"] = M["mau_chuyen"][i % len(M["mau_chuyen"])]
        C = {"dai": round(dai, 3), "nen": nen, "camera": {"tu": {"zoom": z0}, "den": {"zoom": z1, "y": -20 if i % 2 == 0 else 20},
                                                           "easing": "inOutSine", "lac_tay": 3 if ten_mau == "trailer-game" else 0},
             "lop": lop, "ghi_chu": c.get("hinh", "")}
        if M.get("dap_nhip") and sb.get("nhip"):
            C["camera"]["dap_nhip"] = True
            C["camera"]["moi_nhip"] = 2
        if M.get("hieu_ung"):
            C["hieu_ung"] = [dict(e) for e in M["hieu_ung"]]
        if cc:
            C["chuyen_canh"] = cc
        out.append(C)
    lui = 0.0
    if sb.get("dem_nguoc_mo_dau") and out:  # cảnh đếm ngược riêng ở đầu; lời và nhịp lùi lại đúng bằng thời lượng của nó
        so = int(sb["dem_nguoc_mo_dau"])
        lui = round(0.3 + so * 0.7 + 0.2, 3)
        d0 = M["dai_chuyen"]
        mo_dau = {"dai": round(lui + d0, 3), "nen": ({"toa_sang": nen_mau[0], "tam": [0.5, 0.45]} if nen_mau else dict(CD["nen"][0])),
                  "camera": {"tu": {"zoom": 1.0}, "den": {"zoom": 1.06}},
                  "lop": [{"loai": "khoi", "khoi": "dem-nguoc", "tu": so, "moi": 0.7, "bd": 0.3, "chu_cuoi": "",
                           "mau_chinh": CD["mau"].get("nhan", "#ffd60a")}], "ghi_chu": "đếm ngược mở đầu"}
        out[0]["chuyen_canh"] = {"kieu": M["chuyen"][0], "dai": d0}
        if M.get("mau_chuyen"):
            out[0]["chuyen_canh"]["mau"] = M["mau_chuyen"][0]
        out.insert(0, mo_dau)
    spec = {"khung": {"rong": W, "cao": H, "fps": 30, "nen": "#0b0d14"}, "chu_de": cd_ten,
            "vignette": M["vignette"], "hat_phim": M["hat_phim"], "nhoe_chuyen_dong": 0.5, "nhip": [round(x + lui, 3) for x in sb.get("nhip", [])],
            "am_thanh": {"sfx_tu_dong": True}, "canh": out, "_mau": ten_mau}
    if sb.get("nhip") and M.get("dap_nhip"):
        spec["khop_nhip"] = True  # chữ và khối xuất hiện đúng nhịp nhạc
    if sb.get("giong"):
        spec["am_thanh"]["giong"] = rel(sb["giong"])
        if lui:
            spec["am_thanh"]["giong_tu"] = lui
    if sb.get("nhac"):
        spec["am_thanh"]["nhac"] = rel(sb["nhac"])
        spec["am_thanh"]["am_luong_nhac"] = 0.25 if sb.get("giong") else 0.8
    with open(ra, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    print("Đã tạo %s: %d cảnh, mẫu '%s', %dx%d" % (ra, len(out), ten_mau, W, H))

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
    sub.add_parser("mau")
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
        print("Easing:", ", ".join(sorted(EASING)), "+ bezier(x1,y1,x2,y2)")
        print("Hiệu ứng chữ:", ", ".join(LopChu.HIEU_UNG))
        print("Vào/ra lớp:", ", ".join(VAO_RA))
        print("Chuyển động liên tục: troi, phong-dan, xoay-cham, lac, nhip")
        print("Chuyển cảnh:", ", ".join(CHUYEN))
        print("Hiệu ứng khung hình:", ", ".join(HIEU_UNG_KHUNG), "| màu phim:", ", ".join(MAU_PHIM))
        print("Khối dựng sẵn (loai: khoi):", ", ".join(KHOI))
        print("Kiểu chữ thêm: to_chuyen_mau, to_anh, phat_sang, vien_ngoai | Camera: dap, dap_nhip, muc_dap")
        print("Mẫu storyboard:")
        for k, v in MAU.items():
            print("  %-13s %s" % (k, v["mo_ta"]))
        return
    if g.lenh == "tu-storyboard":
        tu_storyboard(g.storyboard, g.mau, g.ra)
        return
    if getattr(g, "may", "python") == "web":
        import motion_web
        sys.exit(motion_web.main(["dung", g.spec, "--ra", g.ra, "--chat-luong", g.chat_luong, "--tu", str(g.tu)]
                                 + (["--den", str(g.den)] if g.den is not None else [])))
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
            ks.append(("%s  c%d" % (tc(t), ci + 1), Image.fromarray(D.hoan_thien(arr, 0))))
        to_duyet(ks, ra, cot=min(len(ks), 3 if D.H > D.W else 3), rong_o=300 if D.H > D.W else 420,
                 tieu_de=os.path.basename(g.spec))
        print("Ảnh xem nhanh:", ra)
        return
    ra = g.ra
    log_path = os.path.splitext(ra)[0] + "_motion_log.json"
    D.dung_video(ra, g.tu, g.den, log_path)
    print("Nhật ký cho bước soát:", log_path)


if __name__ == "__main__":
    main()
