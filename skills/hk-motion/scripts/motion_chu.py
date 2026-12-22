# -*- coding: utf-8 -*-
"""motion_chu.py: Lớp chữ: các hiệu ứng chữ động tiếng Việt (mặt nạ, gõ chữ, tung chữ, số chạy...).

Một phần của máy dựng motion (hk-motion). Chạy bằng motion.py; các phần nạp nối tiếp nhau:
motion_nen -> motion_chu -> motion_lop -> motion_khoi -> motion_chuyen -> motion_dung -> motion_mau -> motion.py
"""
from motion_nen import *  # noqa: F401,F403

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
        if kw and not (ctx.get("may_web") or TRANG_THAI["may_web"]):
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


__all__ = [_n for _n in list(globals()) if not _n.startswith("__")]  # cho phần sau nạp cả tên có dấu _
