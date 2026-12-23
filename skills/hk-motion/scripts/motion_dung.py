# -*- coding: utf-8 -*-
"""motion_dung.py: Dựng cả video: theo cảnh, lưu đoạn tạm, nối không mã hoá lại, tiếng; tờ duyệt.

Một phần của máy dựng motion (hk-motion). Chạy bằng motion.py; các phần nạp nối tiếp nhau:
motion_nen -> motion_chu -> motion_lop -> motion_khoi -> motion_chuyen -> motion_dung -> motion_mau -> motion.py
"""
from motion_chuyen import *  # noqa: F401,F403
import hk_chung as HK  # noqa: E402

# ----------------------------------------------------------------------------- dựng cả video

def dem_khung(video):
    """Số khung hình của video (đếm gói, nhanh). None nếu không đọc được."""
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                            "stream=nb_read_packets", "-of", "csv=p=0", video], capture_output=True, text=True, timeout=120).stdout
        return int(o.strip().split(",")[0])
    except Exception:
        return None


def _dung_doan_vao(D, f0, f1, ra, log_path):
    """Dựng một đoạn [f0, f1) không tiếng, ghi nhật ký kèm số khung để kiểm khi nối."""
    tam = ra + ".dang.mp4"
    lg = D.dung_video(tam, f0 / D.fps, f1 / D.fps, None, co_tieng=False, im_lang=True)
    so = dem_khung(tam)
    if so is None:
        so = len(lg["khung"])
    os.replace(tam, ra)
    with open(log_path + ".dang", "w", encoding="utf-8") as f:
        json.dump({"so_khung": so, "khung": lg["khung"]}, f, ensure_ascii=False)
    os.replace(log_path + ".dang", log_path)


def _dung_mot_doan(spec_path, chat_luong, f0, f1, ra, log_path):
    """Chạy trong tiến trình riêng (dựng song song nhiều đoạn)."""
    D = Dung(spec_path, chat_luong)
    _dung_doan_vao(D, f0, f1, ra, log_path)
    return ra


def don_tam(thu_muc_tam, xoa=False):
    """Liệt kê (và xoá khi xoa=True) các đoạn lưu tạm không còn dùng ở lần dựng gần nhất."""
    try:
        with open(os.path.join(thu_muc_tam, "_dang_dung.json"), encoding="utf-8") as f:
            dung = set(x for ds in json.load(f)["theo_chat_luong"].values() for x in ds)
    except Exception:
        dung = set()
    cu = [x for x in os.listdir(thu_muc_tam) if x.endswith((".mp4", ".json")) and not x.startswith("_")
          and x.split(".")[0] not in dung] if os.path.isdir(thu_muc_tam) else []
    dung_luong = sum(os.path.getsize(os.path.join(thu_muc_tam, x)) for x in cu)
    if xoa:
        for x in cu:
            os.remove(os.path.join(thu_muc_tam, x))
    return len(cu), dung_luong


KHOA_GHI_CHU_CANH = ("phuong_an", "phuong_an_da_chon", "ten_phuong_an", "mo_ta_goc")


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
        # brand.json của dự án (cạnh canh.json hoặc ở thư mục cha): màu chính, màu nhấn, font đè lên chủ đề
        self.brand_da_ap = []
        if sp.get("dung_brand", True) and cd:
            p_brand, brand = HK.brand_cho(os.path.abspath(spec_path) if not sp.get("thu_muc_goc") else goc)
            cd, self.brand_da_ap = HK.chu_de_theo_brand(cd, brand, p_brand)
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
        # so_canh_truoc: số cảnh đứng trước (khi xem riêng một đoạn đã chia), để nền mặc định và rung tay khớp bản ghép
        so0 = int(sp.get("so_canh_truoc", 0))
        self.canh = [Canh(C, self.ctx, so0 + i) for i, C in enumerate(sp["canh"])]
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

    def dung_video(self, ra, tu=0.0, den=None, log_path=None, giu_tam=False, co_tieng=True, im_lang=False):
        den = self.tong if den is None else min(den, self.tong)
        f_dau = int(round(tu * self.fps))  # số khung tuyệt đối: dựng từng đoạn ra đúng từng điểm ảnh như dựng cả video
        n = int(round(den * self.fps)) - f_dau
        W, H = int(round(self.W * self.S)), int(round(self.H * self.S))
        co_tieng = co_tieng and self._co_am_thanh()
        tam_video = ra if not co_tieng else os.path.splitext(ra)[0] + "_khong_tieng.mp4"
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
                t = (f_dau + fi) / self.fps
                ghi = []
                arr, ci, cam, chuyen = self.khung(t, ghi)
                if self.n_phu > 1 and self._can_nhoe(t, cam, chuyen):
                    acc = arr.copy()
                    for k in range(1, self.n_phu):
                        tk = t + (k / self.n_phu - 0.5) * self.nhoe / self.fps
                        acc += self.khung(max(tk, 0), None)[0]
                    arr = acc / self.n_phu
                out = self.hoan_thien(arr, f_dau + fi)
                pr.stdin.write(out.tobytes())
                log["khung"].append({"t": round(t - tu, 4), "canh": ci + 1, "cam": [round(v, 3) for v in cam],
                                     "chuyen": chuyen[0] if chuyen else None, "lop": ghi})
                if fi % max(1, int(self.fps * 2)) == 0 and not im_lang:
                    el = time.time() - t0
                    con = el / max(fi, 1) * (n - fi)
                    print("  khung %d/%d (%.0f%%), còn khoảng %.0f giây" % (fi, n, 100 * fi / max(n, 1), con), flush=True)
        finally:
            pr.stdin.close()
            pr.wait()
        if pr.returncode != 0:
            raise RuntimeError("ffmpeg ghi video lỗi")
        if co_tieng:
            self.tron_am_thanh(tam_video, ra, tu, den)
            if not giu_tam:
                os.remove(tam_video)
        if log_path:
            with open(log_path, "w", encoding="utf-8") as f:
                json.dump(log, f, ensure_ascii=False)
        for d in self.ctx["tam"]:
            shutil.rmtree(d, ignore_errors=True)
        if not im_lang:
            print("Xong: %s (%.1f giây, %d khung, %dx%d) trong %.0f giây" % (ra, den - tu, n, W, H, time.time() - t0))
        return log

    # -- dựng theo từng cảnh: sửa cảnh nào chỉ dựng lại cảnh đó (và chuyển cảnh hai bên)
    def _cac_doan(self):
        """Chia dòng thời gian thành đoạn: thân mỗi cảnh và từng chuyển cảnh. Mỗi đoạn ghi các cảnh nó phụ thuộc."""
        moc = {0.0, self.tong}
        for i, c in enumerate(self.canh):
            moc.add(self.bd[i])
            if i > 0 and c.chuyen["dai"] > 0:
                moc.add(min(self.bd[i] + c.chuyen["dai"], self.tong))
        khung = sorted({int(round(m * self.fps)) for m in moc})
        ds = []
        for f0, f1 in zip(khung, khung[1:]):
            if f1 <= f0:
                continue
            giua = (f0 + f1) / 2 / self.fps
            phu = self.canh_tai(giua)
            ds.append({"f0": f0, "f1": f1, "canh": phu, "chuyen": len(phu) > 1})
        return ds

    def _dau_van_tay(self):
        """Phần chung cho mọi đoạn: bản máy dựng, chủ đề, thiết lập gốc của canh.json (trừ cảnh và âm thanh), chất lượng."""
        import hashlib
        h = hashlib.sha256()
        for p in [os.path.join(THU_MUC, x) for x in PHAN_MAY_DUNG] + [C.FILE_CHU_DE]:
            try:
                with open(p, "rb") as f:
                    h.update(f.read())
            except OSError:
                pass
        h.update(json.dumps(self.ctx.get("cd"), sort_keys=True, ensure_ascii=False).encode("utf-8"))  # chủ đề đã đè brand
        goc = {k: v for k, v in self.spec.items() if k not in ("canh", "am_thanh", "_mau")}
        h.update(json.dumps(goc, sort_keys=True, ensure_ascii=False).encode("utf-8"))
        h.update(("%s|%d|%g" % (self.cl, self.n_phu, self.nhoe)).encode())
        thu_font = os.path.join(self.ctx["goc"], "fonts")
        if os.path.isdir(thu_font):
            for x in sorted(os.listdir(thu_font)):
                st = os.stat(os.path.join(thu_font, x))
                h.update(("%s|%d|%d" % (x, st.st_size, int(st.st_mtime))).encode())
        return h.hexdigest()

    def _van_tay_canh(self, i):
        """Dấu của một cảnh: nội dung JSON của cảnh (sau khi khớp nhịp) và mọi file nó dùng (cỡ + thời điểm sửa)."""
        import hashlib
        C = {k: v for k, v in self.spec["canh"][i].items() if k not in KHOA_GHI_CHU_CANH}  # phương án chờ chọn: không dựng lại
        h = hashlib.sha256(json.dumps(C, sort_keys=True, ensure_ascii=False).encode("utf-8"))
        goc = self.ctx["goc"]

        def duyet(v):
            if isinstance(v, dict):
                for x in v.values():
                    duyet(x)
            elif isinstance(v, list):
                for x in v:
                    duyet(x)
            elif isinstance(v, str) and 0 < len(v) < 400 and ("." in v or "/" in v):
                p = v if os.path.isabs(v) else os.path.join(goc, v)
                if os.path.isfile(p):
                    st = os.stat(p)
                    h.update(("%s|%d|%d" % (v, st.st_size, int(st.st_mtime))).encode())
                elif os.path.isdir(p):  # chuỗi ảnh
                    for x in sorted(os.listdir(p)):
                        st = os.stat(os.path.join(p, x))
                        h.update(("%s|%d|%d" % (x, st.st_size, int(st.st_mtime))).encode())
        duyet(C)
        return h.hexdigest()

    def dung_theo_canh(self, ra, log_path=None, thu_muc_tam=None, luong=None, chi_canh=None, spec_path=None):
        """Dựng video bằng các đoạn đã lưu: đoạn nào đầu vào không đổi thì lấy lại, chỉ dựng đoạn đổi; nối không nén lại.
        chi_canh: chỉ dựng (và xem) đoạn quanh một cảnh, đếm từ 1."""
        import hashlib
        import time
        t0 = time.time()
        thu_muc_tam = thu_muc_tam or os.path.join(self.ctx["goc"], ".motion_tam",
                                                   os.path.splitext(os.path.basename(spec_path or "canh"))[0])
        os.makedirs(thu_muc_tam, exist_ok=True)
        chung = self._dau_van_tay()
        vt_canh = [self._van_tay_canh(i) for i in range(len(self.canh))]
        doan = self._cac_doan()
        if chi_canh:
            k = int(chi_canh) - 1
            if not 0 <= k < len(self.canh):
                raise ValueError("Không có cảnh %s (có %d cảnh)" % (chi_canh, len(self.canh)))
            doan = [d for d in doan if k in d["canh"]]
        for d in doan:
            h = hashlib.sha256((chung + "|%d|%d|" % (d["f0"], d["f1"]) + "|".join(vt_canh[c] for c in d["canh"])).encode())
            d["ma"] = h.hexdigest()[:20]
            d["file"] = os.path.join(thu_muc_tam, d["ma"] + ".mp4")
            d["log"] = os.path.join(thu_muc_tam, d["ma"] + ".json")
            d["co_san"] = os.path.isfile(d["file"]) and os.path.isfile(d["log"])
        can = [d for d in doan if not d["co_san"]]
        ten = lambda d: ("chuyển cảnh %d sang %d" % (d["canh"][0] + 1, d["canh"][1] + 1)) if d["chuyen"] else ("cảnh %d" % (d["canh"][0] + 1))
        print("%d đoạn: dùng lại %d, dựng mới %d%s" % (len(doan), len(doan) - len(can), len(can),
                                                       (" (" + ", ".join(ten(d) for d in can) + ")") if can else ""), flush=True)
        if can:
            luong = luong or max(1, min(len(can), (os.cpu_count() or 2) - 1, 4))
            if luong > 1 and spec_path:
                from concurrent.futures import ProcessPoolExecutor
                with ProcessPoolExecutor(max_workers=luong) as ex:
                    viec = [ex.submit(_dung_mot_doan, spec_path, self.cl, d["f0"], d["f1"], d["file"], d["log"]) for d in can]
                    for v, d in zip(viec, can):
                        v.result()
                        print("  xong %s" % ten(d), flush=True)
            else:
                for d in can:
                    _dung_doan_vao(self, d["f0"], d["f1"], d["file"], d["log"])
                    print("  xong %s" % ten(d), flush=True)
        # kiểm số khung từng đoạn rồi nối thẳng, không nén lại
        for d in doan:
            with open(d["log"], encoding="utf-8") as f:
                lg = json.load(f)
            if lg.get("so_khung") != d["f1"] - d["f0"]:
                os.remove(d["file"])
                raise RuntimeError("Đoạn %s thiếu khung, đã xoá bản lưu; chạy lại lệnh dựng." % ten(d))
            d["lg"] = lg
        danh_sach = os.path.join(thu_muc_tam, "_noi_%d.txt" % os.getpid())
        with open(danh_sach, "w", encoding="utf-8") as f:
            for d in doan:
                f.write("file '%s'\n" % os.path.abspath(d["file"]).replace("\\", "/").replace("'", "'\\''"))
        tu, den = doan[0]["f0"] / self.fps, doan[-1]["f1"] / self.fps
        co_tieng = self._co_am_thanh()
        tam_video = os.path.splitext(ra)[0] + "_khong_tieng.mp4" if co_tieng else ra
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", danh_sach, "-c", "copy",
                            "-movflags", "+faststart", tam_video], capture_output=True, text=True)
        os.remove(danh_sach)
        if r.returncode != 0:
            raise RuntimeError("Nối đoạn lỗi: " + r.stderr[-400:])
        n_ra = dem_khung(tam_video)
        if n_ra is not None and n_ra != doan[-1]["f1"] - doan[0]["f0"]:
            raise RuntimeError("Video nối ra %d khung, cần %d" % (n_ra, doan[-1]["f1"] - doan[0]["f0"]))
        if co_tieng:
            self.tron_am_thanh(tam_video, ra, tu, den)
            os.remove(tam_video)
        log = {"fps": self.fps, "rong": self.W, "cao": self.H, "tong": den - tu, "tu": tu,
               "doan": tu > 0 or den < self.tong - 1e-6, "chat_luong": self.cl, "nhoe_chuyen_dong": self.n_phu > 1,
               "nhip": [round(b - tu, 3) for b in self.ctx.get("nhip", []) if tu <= b <= den], "khop_nhip": self.so_khop_nhip,
               "chu_de": (lambda c: c if isinstance(c, str) else "rieng")(self.spec.get("chu_de", CHU_DE_MAC_DINH)),
               "canh": [], "khung": [], "theo_canh": {"dung_lai": len(doan) - len(can), "dung_moi": len(can)}}
        for i, c in enumerate(self.canh):
            if self.bd[i] + c.dai <= tu or self.bd[i] >= den:
                continue
            log["canh"].append({"so": i + 1, "bd": round(max(self.bd[i] - tu, 0), 3), "kt": round(min(self.bd[i] + c.dai, den) - tu, 3),
                                "chuyen": c.chuyen["kieu"], "dai_chuyen": c.chuyen["dai"], "thiet_ke": c.thiet_ke()})
        for d in doan:
            lech = d["f0"] / self.fps - tu
            for k in d["lg"]["khung"]:
                k = dict(k)
                k["t"] = round(k["t"] + lech, 4)
                log["khung"].append(k)
        if log_path:
            with open(log_path, "w", encoding="utf-8") as f:
                json.dump(log, f, ensure_ascii=False)
        # ghi các đoạn đang dùng theo từng mức chất lượng, để lệnh don-tam chỉ dọn đoạn không còn dùng
        p_dd = os.path.join(thu_muc_tam, "_dang_dung.json")
        try:
            with open(p_dd, encoding="utf-8") as f:
                dd = json.load(f)
            dd = dd if isinstance(dd.get("theo_chat_luong"), dict) else {"theo_chat_luong": {}}
        except Exception:
            dd = {"theo_chat_luong": {}}
        ma = {d["ma"] for d in doan}
        if chi_canh:  # chỉ dựng một cảnh: thêm vào, không bỏ đoạn của cảnh khác
            ma |= set(dd["theo_chat_luong"].get(self.cl, []))
        dd["theo_chat_luong"][self.cl] = sorted(ma)
        dd["luc"] = time.time()
        with open(p_dd, "w", encoding="utf-8") as f:
            json.dump(dd, f)
        print("Xong: %s (%.1f giây, %d đoạn, dựng mới %d) trong %.0f giây" % (ra, den - tu, len(doan), len(can), time.time() - t0))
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
    C.ban_nho(ra)  # bản ~800 px cho Claude tự soát


def tc(t):
    return "%02d:%05.2f" % (int(t // 60), t % 60)


__all__ = [_n for _n in list(globals()) if not _n.startswith("__")]  # cho phần sau nạp cả tên có dấu _
