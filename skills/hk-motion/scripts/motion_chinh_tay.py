# -*- coding: utf-8 -*-
"""motion_chinh_tay.py: trang chỉnh tay kiểu CapCut cho canh.json, chạy trong trình duyệt trên chính máy này.

  motion.py chinh-tay canh.json [--cong 8765] [--khong-mo]

Người dùng kéo chữ, icon, khối trên khung xem trước, đổi cỡ, màu, font, hiệu ứng, mốc hiện và tắt trên dòng thời gian,
đổi nền và chuyển cảnh. Khung xem trước do chính máy dựng hk-motion vẽ (đúng như bản dựng thật, ở mức nháp).
Bấm "Lưu" thì ghi thẳng vào canh.json (bản cũ chép vào .chinh_tay/), kèm nhật ký thay đổi .chinh_tay/nhat_ky.md
để Claude đọc. Ô "Lệnh nhanh" ghi vào LENH_CHO_CLAUDE.md cạnh canh.json.

An toàn: chỉ nghe ở 127.0.0.1, mọi lệnh cần mã ngẫu nhiên trong địa chỉ, chỉ đọc và ghi đúng file canh.json đã mở
và các file ghi chú cạnh nó. Tự tắt khi bấm "Đóng" trên trang hoặc sau 3 giờ không dùng.
"""
import copy, hashlib, http.server, io, json, os, secrets, shutil, socketserver, sys, threading, time, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_mau import *  # noqa: F401,F403,E402
import motion_mau as M  # noqa: E402
import hk_chung as HK  # noqa: E402

THU_MUC_TRANG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "chinh_tay")
FILE_TRANG = {"/": ("index.html", "text/html; charset=utf-8"),
              "/chinh_tay.js": ("chinh_tay.js", "text/javascript; charset=utf-8"),
              "/chinh_tay.css": ("chinh_tay.css", "text/css; charset=utf-8")}
VI_TRI_SAN = {"tren": [0.5, 0.2], "giua": [0.5, 0.5], "duoi": [0.5, 0.72], "duoi-cung": [0.5, 0.82]}
NGHI_TOI_DA = 3 * 3600
GIU_BAN_CU = 20


ghi_json = HK.ghi_json


class XungDot(Exception):
    """File đã bị sửa ở nơi khác sau khi trang tải: không ghi đè."""


class PhienChinh:
    """Giữ file đang sửa, bản nháp trên trang và máy dựng để vẽ khung xem trước."""

    def __init__(self, spec_path):
        self.spec_path = os.path.abspath(spec_path)
        self.goc = os.path.dirname(self.spec_path)
        self.tm = os.path.join(self.goc, ".chinh_tay")
        os.makedirs(self.tm, exist_ok=True)
        self.doc_dia()
        self.khoa = threading.Lock()
        self._D, self._D_cua = None, None
        self.lan_cuoi = time.time()

    def phien_ban_dia(self):
        """Dấu của file trên đĩa (đổi khi có ai sửa file: Claude, trình soạn thảo, trang khác)."""
        try:
            with open(self.spec_path, "rb") as f:
                return hashlib.sha1(f.read()).hexdigest()[:12]
        except OSError:
            return ""

    def doc_dia(self):
        """Đọc lại file trên đĩa làm bản gốc và bản nháp (bỏ phần nháp chưa lưu)."""
        with open(self.spec_path, encoding="utf-8") as f:
            self.spec = json.load(f)
        self.nhap = copy.deepcopy(self.spec)
        self.phien_ban = self.phien_ban_dia()

    # máy dựng cho bản nháp hiện tại (dựng lại khi nháp đổi)
    def may(self):
        vt = json.dumps(self.nhap, sort_keys=True, ensure_ascii=False)
        if self._D is None or self._D_cua != vt:
            g = copy.deepcopy(self.nhap)
            g.setdefault("thu_muc_goc", self.goc)
            p = os.path.join(self.tm, "_dang_sua.json")
            ghi_json(p, g)
            self._D = M.Dung(p, "chuan")  # khung đủ nét; một khung chỉ mất khoảng 0,1 giây
            self._D_cua = vt
        return self._D

    def thong_tin(self):
        D = self.may()
        cd = D.ctx.get("cd") or {}
        font = sorted(set(["tieu-de", "noi-dung", "so", "nhan"] + list((cd.get("font") or {}).values())))
        canh = []
        for i, c in enumerate(self.nhap.get("canh", [])):
            lop = []
            for j, L in enumerate(c.get("lop", [])):
                vt = L.get("vi_tri")
                if isinstance(vt, str) and vt in VI_TRI_SAN:
                    x, y = VI_TRI_SAN[vt][0] * D.W, VI_TRI_SAN[vt][1] * D.H
                elif isinstance(vt, list) and len(vt) == 2:
                    x, y = vt
                else:
                    x, y = L.get("x", D.W / 2), L.get("y", D.H / 2)
                lop.append({"j": j, "x": x, "y": y, "co_kf_vi_tri": bool((L.get("kf") or {}).get("x") or (L.get("kf") or {}).get("y"))})
            canh.append({"i": i, "bd": D.bd[i], "dai": D.canh[i].dai, "lop": lop})
        return {"ten_file": os.path.basename(self.spec_path), "W": D.W, "H": D.H, "fps": D.fps, "tong": D.tong,
                "spec": self.nhap, "canh": canh, "da_luu": self.nhap == self.spec, "phien_ban": self.phien_ban,
                "danh_sach": {"font": font, "hieu_ung_chu": list(M.LopChu.HIEU_UNG), "vao_ra": list(M.VAO_RA),
                              "chuyen": list(M.CHUYEN), "khoi": list(M.KHOI), "easing": sorted(M.EASING)[:60]},
                "mau_chu_de": sorted(set(str(v) for v in (cd.get("mau") or {}).values() if str(v).startswith("#")))}

    def khung_jpg(self, t, rong=None):
        from PIL import Image
        import numpy as np
        D = self.may()
        t = min(max(float(t), 0.0), max(D.tong - 1e-3, 0))
        arr, ci, _, _ = D.khung(t)
        im = Image.fromarray(np.asarray(D.hoan_thien(arr, int(t * D.fps))))
        if rong and im.width > rong:
            im = im.resize((int(rong), int(im.height * rong / im.width)))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=82)
        return b.getvalue(), ci

    def dat_nhap(self, spec):
        if not isinstance(spec, dict) or not isinstance(spec.get("canh"), list) or not spec["canh"]:
            raise ValueError("dữ liệu sửa không hợp lệ: cần có danh sách cảnh")
        cu = self.nhap
        self.nhap = spec
        try:
            self.may()
        except Exception as e:
            self.nhap = cu
            self._D = None
            raise ValueError("máy dựng không đọc được bản sửa: %s" % str(e)[:200])

    def thay_doi(self, cu, moi):
        """Tóm tắt thay đổi theo cảnh, lớp, khoá (để Claude đọc)."""
        dong = []
        for k in sorted(set(cu) | set(moi)):
            if k == "canh" or cu.get(k) == moi.get(k):
                continue
            dong.append("gốc: %s đổi thành %s" % (k, json.dumps(moi.get(k), ensure_ascii=False)[:120]))
        cc, cm = cu.get("canh", []), moi.get("canh", [])
        if len(cc) != len(cm):
            dong.append("số cảnh: %d thành %d" % (len(cc), len(cm)))
        for i in range(min(len(cc), len(cm))):
            a, b = cc[i], cm[i]
            for k in sorted(set(a) | set(b)):
                if k == "lop" or a.get(k) == b.get(k):
                    continue
                dong.append("cảnh %d: %s = %s" % (i + 1, k, json.dumps(b.get(k), ensure_ascii=False)[:120]))
            la, lb = a.get("lop", []), b.get("lop", [])
            for j in range(len(la), len(lb)):
                dong.append("cảnh %d: thêm lớp %d: %s" % (i + 1, j + 1, json.dumps(lb[j], ensure_ascii=False)[:160]))
            for j in range(len(lb), len(la)):
                ten = la[j].get("ten") or la[j].get("noi_dung") or la[j].get("khoi") or la[j].get("loai")
                dong.append("cảnh %d: bỏ lớp %d (%s)" % (i + 1, j + 1, str(ten)[:30].replace("\n", " ")))
            for j in range(min(len(la), len(lb))):
                for k in sorted(set(la[j]) | set(lb[j])):
                    if la[j].get(k) != lb[j].get(k):
                        ten = lb[j].get("ten") or lb[j].get("noi_dung") or lb[j].get("khoi") or lb[j].get("loai")
                        dong.append("cảnh %d, lớp %d (%s): %s = %s" % (i + 1, j + 1, str(ten)[:30].replace("\n", " "), k,
                                                                    json.dumps(lb[j].get(k), ensure_ascii=False)[:100]))
        return dong

    def luu(self, phien_ban=None, ghi_de=False):
        """Ghi bản nháp vào file. Chống ghi đè: nếu file trên đĩa đã đổi kể từ lúc trang tải (phien_ban trang gửi lên,
        hoặc bản máy chủ đọc lần cuối) thì không ghi, cất bản nháp sang .chinh_tay và báo XungDot."""
        dia = self.phien_ban_dia()
        goc = phien_ban or self.phien_ban
        if dia != goc and not ghi_de:
            ten = os.path.splitext(os.path.basename(self.spec_path))[0]
            cat = os.path.join(self.tm, "%s_nhap_chua_luu_%s.json" % (ten, time.strftime("%Y%m%d_%H%M%S")))
            ghi_json(cat, self.nhap)
            raise XungDot(cat)
        moi = copy.deepcopy(self.nhap)
        if moi.get("thu_muc_goc") == self.goc and "thu_muc_goc" not in self.spec:
            moi.pop("thu_muc_goc")
        dong = self.thay_doi(self.spec, moi)
        if not dong:
            return []
        ten = os.path.splitext(os.path.basename(self.spec_path))[0]
        shutil.copy2(self.spec_path, os.path.join(self.tm, "%s_%s.json" % (ten, time.strftime("%Y%m%d_%H%M%S"))))
        cu = sorted(x for x in os.listdir(self.tm) if x.startswith(ten + "_2") and x.endswith(".json"))
        for x in cu[:-GIU_BAN_CU]:
            os.remove(os.path.join(self.tm, x))
        ghi_json(self.spec_path, moi)
        self.phien_ban = self.phien_ban_dia()
        with open(os.path.join(self.tm, "nhat_ky.md"), "a", encoding="utf-8") as f:
            f.write("\n## %s: người dùng chỉnh tay %s\n" % (time.strftime("%Y-%m-%d %H:%M"), os.path.basename(self.spec_path)))
            f.write("".join("- %s\n" % d for d in dong[:80]))
        self.spec = moi
        self.nhap = copy.deepcopy(moi)
        return dong

    def ghi_lenh(self, noi_dung, canh=None, t=None):
        noi_dung = " ".join(str(noi_dung or "").split())[:2000]
        if not noi_dung:
            raise ValueError("lệnh trống")
        p = os.path.join(self.goc, "LENH_CHO_CLAUDE.md")
        moi = not os.path.exists(p)
        with open(p, "a", encoding="utf-8") as f:
            if moi:
                f.write("# Lệnh nhanh từ trang chỉnh tay\n\nClaude: làm từng dòng chưa có dấu [x], làm xong thì đánh dấu [x].\n\n")
            vi = ("cảnh %s" % canh) if canh else ""
            if t is not None:
                vi += (", " if vi else "") + M.tc(float(t))
            f.write("- [ ] %s%s: %s\n" % (time.strftime("%H:%M "), ("(" + vi + ")") if vi else "", noi_dung))
        return os.path.basename(p)


def tao_xu_ly(P, ma, dung_lai):
    class XuLy(http.server.BaseHTTPRequestHandler):
        server_version = "hk-chinh-tay"

        def log_message(self, *a):  # không in nhật ký từng yêu cầu
            pass

        def _gui(self, ma_tt, noi_dung, kieu="application/json; charset=utf-8"):
            if isinstance(noi_dung, (dict, list)):
                noi_dung = json.dumps(noi_dung, ensure_ascii=False).encode("utf-8")
            elif isinstance(noi_dung, str):
                noi_dung = noi_dung.encode("utf-8")
            self.send_response(ma_tt)
            self.send_header("Content-Type", kieu)
            self.send_header("Content-Length", str(len(noi_dung)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(noi_dung)

        def _hop_le(self, q, can_ma=True):
            host = (self.headers.get("Host") or "").split(":")[0]
            if host not in ("127.0.0.1", "localhost"):
                return False
            goc = self.headers.get("Origin")
            if goc and urllib.parse.urlparse(goc).hostname not in ("127.0.0.1", "localhost"):
                return False
            return (not can_ma) or secrets.compare_digest((q.get("k") or [""])[0], ma)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            # css, js của trang không chứa dữ liệu nên không cần mã; trang chính và mọi lệnh /api đều cần
            if not self._hop_le(q, can_ma=u.path not in ("/chinh_tay.js", "/chinh_tay.css")):
                return self._gui(403, {"loi": "không có quyền"})
            if u.path == "/api/phien-ban":  # trang hỏi định kỳ: file trên đĩa có bị sửa ở nơi khác không (không tính là đang dùng)
                return self._gui(200, {"phien_ban": P.phien_ban_dia(), "da_doc": P.phien_ban})
            P.lan_cuoi = time.time()
            if u.path in FILE_TRANG:
                ten, kieu = FILE_TRANG[u.path]
                with open(os.path.join(THU_MUC_TRANG, ten), "rb") as f:
                    return self._gui(200, f.read(), kieu)
            try:
                with P.khoa:
                    if u.path == "/api/du-lieu":
                        return self._gui(200, P.thong_tin())
                    if u.path == "/api/khung":
                        anh, ci = P.khung_jpg((q.get("t") or ["0"])[0], int((q.get("rong") or ["720"])[0]))
                        return self._gui(200, anh, "image/jpeg")
            except Exception as e:
                return self._gui(500, {"loi": str(e)[:300]})
            return self._gui(404, {"loi": "không có"})

        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            if not self._hop_le(q):
                return self._gui(403, {"loi": "không có quyền"})
            P.lan_cuoi = time.time()
            n = int(self.headers.get("Content-Length") or 0)
            if n > 20 * 1024 * 1024:
                return self._gui(413, {"loi": "dữ liệu quá lớn"})
            try:
                du = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            except ValueError:
                return self._gui(400, {"loi": "dữ liệu không phải JSON"})
            try:
                with P.khoa:
                    if u.path == "/api/nhap":
                        P.dat_nhap(du.get("spec"))
                        return self._gui(200, {"ok": True, "thong_tin": P.thong_tin()})
                    if u.path == "/api/luu":
                        if du.get("spec") is not None:
                            P.dat_nhap(du["spec"])
                        try:
                            dong = P.luu(du.get("phien_ban"), bool(du.get("ghi_de")))
                        except XungDot as e:
                            return self._gui(409, {"loi": "File %s vừa được sửa ở nơi khác (có thể Claude vừa sửa) sau khi trang mở. "
                                                          "Chưa ghi đè. Bản chỉnh của bạn đã cất ở %s." % (
                                                              os.path.basename(P.spec_path), os.path.relpath(str(e), P.goc)),
                                                   "xung_dot": True})
                        return self._gui(200, {"ok": True, "thay_doi": dong, "phien_ban": P.phien_ban})
                    if u.path == "/api/tai-lai":
                        P.doc_dia()
                        return self._gui(200, {"ok": True, "thong_tin": P.thong_tin()})
                    if u.path == "/api/huy":
                        P.nhap = copy.deepcopy(P.spec)
                        return self._gui(200, {"ok": True, "thong_tin": P.thong_tin()})
                    if u.path == "/api/lenh":
                        f = P.ghi_lenh(du.get("noi_dung"), du.get("canh"), du.get("t"))
                        return self._gui(200, {"ok": True, "file": f})
                    if u.path == "/api/dong":
                        self._gui(200, {"ok": True})
                        dung_lai()
                        return
            except ValueError as e:
                return self._gui(400, {"loi": str(e)})
            except Exception as e:
                return self._gui(500, {"loi": str(e)[:300]})
            return self._gui(404, {"loi": "không có"})
    return XuLy


class MayChu(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def chay(spec_path, cong=8765, mo_trinh_duyet=True):
    P = PhienChinh(spec_path)
    ma = secrets.token_urlsafe(16)
    srv = None
    for c in range(cong, cong + 20):
        try:
            srv = MayChu(("127.0.0.1", c), None)
            break
        except OSError:
            continue
    if srv is None:
        sys.exit("Không mở được cổng nào từ %d đến %d." % (cong, cong + 19))
    dung = threading.Event()

    def dung_lai():
        dung.set()
        threading.Thread(target=srv.shutdown, daemon=True).start()
    srv.RequestHandlerClass = tao_xu_ly(P, ma, dung_lai)
    url = "http://127.0.0.1:%d/?k=%s" % (srv.server_address[1], ma)
    with open(os.path.join(P.tm, "dia_chi.txt"), "w", encoding="utf-8") as f:
        f.write(url + "\n")
    print("Trang chỉnh tay: %s" % url)
    print("Lưu trên trang thì ghi thẳng vào %s; nhật ký thay đổi: .chinh_tay/nhat_ky.md; lệnh nhanh: LENH_CHO_CLAUDE.md"
          % os.path.basename(P.spec_path))
    print("Tắt: bấm Đóng trên trang, Ctrl+C, hoặc tự tắt sau 3 giờ không dùng.")
    sys.stdout.flush()
    if mo_trinh_duyet:
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            pass

    def canh_gac():
        while not dung.is_set():
            time.sleep(30)
            if time.time() - P.lan_cuoi > NGHI_TOI_DA:
                print("Tự tắt: 3 giờ không dùng.")
                dung_lai()
    threading.Thread(target=canh_gac, daemon=True).start()
    try:
        srv.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    print("Đã tắt trang chỉnh tay.%s" % ("" if P.nhap == P.spec else " Có thay đổi chưa lưu đã bỏ."))
