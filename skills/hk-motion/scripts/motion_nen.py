# -*- coding: utf-8 -*-
"""motion_nen.py: Nền của máy dựng motion: easing, màu, font, chủ đề, ma trận 2D, sprite, nền cảnh.

Một phần của máy dựng motion (hk-motion). Chạy bằng motion.py; các phần nạp nối tiếp nhau:
motion_nen -> motion_chu -> motion_lop -> motion_khoi -> motion_chuyen -> motion_dung -> motion_mau -> motion.py
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile, unicodedata, wave
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError as e:  # pragma: no cover
    sys.exit("Thiếu thư viện: %s. Cài: python -m pip install numpy pillow" % e)

THU_MUC = os.path.dirname(os.path.abspath(__file__))
PHAN_MAY_DUNG = ["motion_nen.py", "motion_chu.py", "motion_lop.py", "motion_khoi.py", "motion_chuyen.py",
                 "motion_dung.py", "motion_mau.py", "motion.py"]  # đổi code phần nào thì đoạn lưu tạm dựng lại
THU_MUC_FONT = C.THU_MUC_FONT
try:
    with open(C.FILE_CHU_DE, encoding="utf-8") as _f:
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


nfc = C.nfc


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


# ----------------------------------------------------------------------------- dùng chung cho chữ, lớp, khối

LOP_CHI_WEB = ("lottie", "shader")
TRANG_THAI = {"may_web": False}  # motion_web.py bật lên khi dựng bằng trình duyệt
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


def _gon_so(v, dv=""):
    """12500000 -> 12,5 tr; giữ ngắn cho nhãn trục."""
    a = abs(v)
    for nguong, hau in ((1e9, " tỷ"), (1e6, " tr"), (1e3, "k")):
        if a >= nguong:
            x = v / nguong
            return fmt_so(x, 0 if x == int(x) else 1) + hau + dv
    return fmt_so(v, 0 if v == int(v) else 1) + dv


__all__ = [_n for _n in list(globals()) if not _n.startswith("__")]  # cho phần sau nạp cả tên có dấu _
