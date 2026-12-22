# -*- coding: utf-8 -*-
"""motion_lop.py: Lớp: ảnh, video, hình vẽ, đường, vào/ra lớp, chuyển động liên tục, camera.

Một phần của máy dựng motion (hk-motion). Chạy bằng motion.py; các phần nạp nối tiếp nhau:
motion_nen -> motion_chu -> motion_lop -> motion_khoi -> motion_chuyen -> motion_dung -> motion_mau -> motion.py
"""
from motion_chu import *  # noqa: F401,F403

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


__all__ = [_n for _n in list(globals()) if not _n.startswith("__")]  # cho phần sau nạp cả tên có dấu _
