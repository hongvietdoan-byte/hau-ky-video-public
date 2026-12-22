#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""may_dung.py: chọn và chạy máy dựng cho TRANG WEB động (mẫu web của bộ skill), hợp với từng máy Windows, Mac, Linux.

Ba máy dựng, tự chọn theo thứ tự:
  1. seek2mp4 (Apache-2.0, bản ghim 0.2.9, chạy bằng Electron 45): nhanh nhất, có nhoè chuyển động thật (subframes).
     Windows có card đồ hoạ thì mã hoá bằng GPU; Mac và Linux dùng CPU (libx264, cần ffmpeg).
     Cần Node.js 22.12 trở lên và Windows 10/11, macOS 13 Ventura trở lên hoặc Linux.
  2. Playwright + Chromium (máy dựng web cũ của bộ): chụp từng khung rồi ghép bằng ffmpeg. Chậm hơn, máy nào cũng chạy.
  3. Không có máy web: báo rõ cần cài gì. File canh.json (motion.py) không cần máy web, vẫn dựng được.

  python may_dung.py kiem [--json]            # CHỈ ĐỌC: chip, hệ điều hành, Node, GPU, pin, máy dựng nào dùng được
  python may_dung.py cai [--thu]              # cài seek2mp4 bản ghim vào ~/.hau-ky-video/may-web2 (chỉ sau khi người dùng đồng ý)
  python may_dung.py do                       # đo 2 giây: chọn máy, số luồng, có nên bật nhoè ở mức chuẩn
  python may_dung.py dung trang.html --ra video.mp4 --giay 6 [--rong 1080 --cao 1920 --fps 30]
                     [--chat-luong nhap|chuan|cao] [--am-thanh nhac.mp3] [--may tu-dong|seek2mp4|playwright]

An toàn: chỉ dựng trang HTML trên máy do bộ skill tạo (có thẻ <meta name="hau-ky-video">). Không nhận địa chỉ web.
seek2mp4 chạy trang không có hộp cát, nên trang lạ có thể làm hại máy: thêm --trang-cua-toi CHỈ khi người dùng nói trang là của họ.
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, tempfile, time, unicodedata

HDH = platform.system()  # Windows / Darwin / Linux
THU_MUC = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(THU_MUC, "..", "assets", "may_web2"))
NHA_HKV = os.path.join(os.path.expanduser("~"), ".hau-ky-video")
MAY_WEB2 = os.path.join(NHA_HKV, "may-web2")
FILE_CAU_HINH = os.path.join(NHA_HKV, "may_dung.json")
SEEK2MP4_PB = "0.2.9"
NODE_TOI_THIEU = (22, 12)
MAC_TOI_THIEU = (13, 0)  # Electron 45 bỏ macOS 12 trở xuống

MUC = {  # mức chất lượng: chia kích thước, subframes (nhoè), preset mã hoá, crf cho x264
    "nhap": {"chia": 2, "sub": 1, "preset": "fast", "crf": 23},
    "chuan": {"chia": 1, "sub": 4, "preset": "balanced", "crf": 18},
    "cao": {"chia": 1, "sub": 8, "preset": "quality", "crf": 16},
}


# ---------- tiện ích ----------
def chay(cmd, timeout=600, env=None, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env, cwd=cwd)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 1, str(e)


def doc_cau_hinh():
    try:
        with open(FILE_CAU_HINH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def ghi_cau_hinh(d):
    os.makedirs(NHA_HKV, exist_ok=True)
    tam = FILE_CAU_HINH + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, FILE_CAU_HINH)


def tim_duong(p):
    """Tìm file khi tên có dấu tiếng Việt: macOS hay lưu tên dạng tách dấu (NFD), người gõ thì dạng dựng sẵn (NFC)."""
    if not p or os.path.exists(p):
        return p
    for dang in ("NFC", "NFD"):
        q = unicodedata.normalize(dang, p)
        if os.path.exists(q):
            return q
    tm, ten = os.path.split(p)
    tm = tim_duong(tm) if tm else "."
    if tm and os.path.isdir(tm):
        chuan = unicodedata.normalize("NFC", ten).casefold()
        for x in os.listdir(tm):
            if unicodedata.normalize("NFC", x).casefold() == chuan:
                return os.path.join(tm, x)
    return p


def tim_ffmpeg():
    p = os.environ.get("SEEK2MP4_FFMPEG") or shutil.which("ffmpeg")
    if p:
        return p
    for q in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if os.path.isfile(q):
            return q
    return None


def tim_node():
    p = shutil.which("node")
    if p:
        return p
    for q in ("/opt/homebrew/bin/node", "/usr/local/bin/node", r"C:\Program Files\nodejs\node.exe"):
        if os.path.isfile(q):
            return q
    return None


def _so(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)


# ---------- 1. nhận biết máy ----------
def kiem_may():
    m = {"he_dieu_hanh": HDH, "kien_truc": platform.machine(), "python": platform.python_version(),
         "so_nhan": os.cpu_count() or 2}
    if HDH == "Darwin":
        m["macos"] = platform.mac_ver()[0]
        rc, out = chay(["sysctl", "-n", "hw.optional.arm64"], 10)
        m["chip"] = "apple" if rc == 0 and out.strip() == "1" else "intel"
        rc, out = chay(["sysctl", "-n", "sysctl.proc_translated"], 10)
        m["python_qua_rosetta"] = rc == 0 and out.strip() == "1"
        rc, out = chay(["sysctl", "-n", "hw.perflevel0.physicalcpu"], 10)  # nhân hiệu năng (chip M)
        if rc == 0 and out.strip().isdigit():
            m["nhan_hieu_nang"] = int(out.strip())
        rc, out = chay(["sysctl", "-n", "hw.memsize"], 10)
        if rc == 0 and out.strip().isdigit():
            m["ram_gb"] = round(int(out.strip()) / 2 ** 30)
    elif HDH == "Windows":
        m["windows"] = platform.release()
        rc, out = chay(["powershell", "-NoProfile", "-Command",
                        "(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join ';'"], 30)
        m["gpu"] = [x.strip() for x in out.split(";") if x.strip()] if rc == 0 else []
        m["gpu_nvidia"] = any("nvidia" in x.lower() for x in m["gpu"])
    else:
        rc, out = chay(["sh", "-c", "lspci 2>/dev/null | grep -i -E 'vga|3d'"], 10)
        m["gpu"] = [l.split(":", 2)[-1].strip() for l in out.splitlines() if l.strip()] if rc == 0 else []
    node = tim_node()
    m["node"] = None
    if node:
        rc, out = chay([node, "-p", "process.version+' '+process.arch"], 20)
        if rc == 0 and out.strip():
            v, arch = (out.strip().split() + ["?"])[:2]
            m["node"] = {"duong_dan": node, "phien_ban": v, "kien_truc": arch, "du_moi": _so(v)[:2] >= NODE_TOI_THIEU}
            if HDH == "Darwin" and m.get("chip") == "apple" and arch == "x64":
                m["node"]["qua_rosetta"] = True
    m["npm"] = shutil.which("npm")
    m["ffmpeg"] = tim_ffmpeg()
    m["chay_pin"] = dang_chay_pin()
    return m


def dang_chay_pin():
    """True khi máy đang chạy bằng pin (không cắm sạc). None khi không biết."""
    try:
        if HDH == "Darwin":
            rc, out = chay(["pmset", "-g", "batt"], 10)
            return ("Battery Power" in out) if rc == 0 else None
        if HDH == "Windows":
            rc, out = chay(["powershell", "-NoProfile", "-Command",
                            "(Get-CimInstance Win32_Battery | Select-Object -First 1 -ExpandProperty BatteryStatus)"], 20)
            s = out.strip()
            return (s == "1") if (rc == 0 and s.isdigit()) else None
        for d in sorted(os.listdir("/sys/class/power_supply")):
            f = os.path.join("/sys/class/power_supply", d, "status")
            if d.startswith("BAT") and os.path.isfile(f):
                return open(f).read().strip() == "Discharging"
    except Exception:
        pass
    return None


def co_seek2mp4():
    """Đường dẫn cli.js nếu đã cài ĐÚNG bản ghim (bộ skill cập nhật bản ghim thì cai-het cài lại)."""
    goc = os.path.join(MAY_WEB2, "node_modules", "seek2mp4")
    cli = os.path.join(goc, "dist", "cli.js")
    try:
        with open(os.path.join(goc, "package.json"), encoding="utf-8") as f:
            if json.load(f).get("version") != SEEK2MP4_PB:
                return None
    except Exception:
        return None
    return cli if os.path.isfile(cli) else None


def co_playwright():
    try:
        import playwright.sync_api  # noqa: F401
        return True
    except ImportError:
        return False


def du_dieu_kien_seek2mp4(m):
    """(được không, lý do) theo hệ điều hành và Node."""
    if HDH == "Darwin":
        if _so(m.get("macos"))[:2] < MAC_TOI_THIEU:
            return False, "macOS %s cũ hơn 13 Ventura (Electron 45 không chạy), dùng máy Playwright" % m.get("macos")
    elif HDH == "Windows":
        if m.get("windows") not in ("10", "11"):
            return False, "cần Windows 10 hoặc 11"
    if not m.get("node"):
        return False, "chưa có Node.js 22.12 trở lên"
    if not m["node"]["du_moi"]:
        return False, "Node.js %s cũ, cần 22.12 trở lên" % m["node"]["phien_ban"]
    if HDH != "Windows" and not m.get("ffmpeg"):
        return False, "Mac và Linux cần ffmpeg cho máy seek2mp4"
    return True, ""


def so_luong_mac_dinh(m):
    if m.get("nhan_hieu_nang"):
        return max(1, min(6, m["nhan_hieu_nang"] - 1))
    return max(1, min(6, (m.get("so_nhan") or 2) // 2))


def lenh_kiem(a):
    m = kiem_may()
    ok_s, ly_do = du_dieu_kien_seek2mp4(m)
    ch = doc_cau_hinh()
    kq = {"may": m, "seek2mp4": {"du_dieu_kien": ok_s, "ly_do": ly_do, "da_cai": bool(co_seek2mp4()), "phien_ban_ghim": SEEK2MP4_PB},
          "playwright": co_playwright(), "da_do": ch.get("do"), "may_chon": ch.get("may")}
    goi_y = []
    if HDH == "Darwin" and m.get("chip") == "apple" and (m.get("node") or {}).get("qua_rosetta"):
        goi_y.append("Node đang chạy bản Intel qua Rosetta trên chip Apple: cài lại Node bản arm64 (brew install node) cho nhanh hơn.")
    if HDH == "Darwin" and m.get("python_qua_rosetta"):
        goi_y.append("Python đang chạy qua Rosetta: nên dùng Python bản arm64 (Homebrew) cho nhanh hơn.")
    if HDH == "Darwin" and m.get("chip") == "intel":
        goi_y.append("Mac chip Intel: seek2mp4 chưa được tác giả thử trên Intel, bộ skill tắt nhoè ở mức chuẩn; lỗi thì tự lùi về Playwright.")
    if not m.get("node") or not m["node"]["du_moi"]:
        goi_y.append({"Windows": "Cài Node.js LTS: winget install --id OpenJS.NodeJS.LTS -e (người dùng tự đồng ý điều khoản trong winget)",
                      "Darwin": "Cài Node.js: brew install node"}.get(HDH, "Cài Node.js 22.12+ từ trình quản lý gói của máy"))
    kq["goi_y"] = goi_y
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
        return 0
    ok = lambda b: "OK " if b else "-- "
    if HDH == "Darwin":
        print("Máy: macOS %s, chip %s, %s nhân%s" % (m.get("macos"), "Apple (M)" if m.get("chip") == "apple" else "Intel", m["so_nhan"],
              (" (%d nhân hiệu năng)" % m["nhan_hieu_nang"]) if m.get("nhan_hieu_nang") else ""))
    elif HDH == "Windows":
        print("Máy: Windows %s, %s nhân, card đồ hoạ: %s" % (m.get("windows"), m["so_nhan"], ", ".join(m.get("gpu") or []) or "không rõ"))
    else:
        print("Máy: Linux %s, %s nhân" % (m["kien_truc"], m["so_nhan"]))
    n = m.get("node")
    print(ok(n and n["du_moi"]), "Node.js:", ("%s (%s)" % (n["phien_ban"], n["kien_truc"])) if n else "chưa có")
    print(ok(m.get("ffmpeg")), "ffmpeg:", m.get("ffmpeg") or "chưa có")
    print(ok(co_seek2mp4()), "seek2mp4 %s:" % SEEK2MP4_PB, "đã cài" if co_seek2mp4() else ("chưa cài" if ok_s else "không dùng được: " + ly_do))
    print(ok(kq["playwright"]), "Playwright (máy web dự phòng):", "có" if kq["playwright"] else "chưa cài")
    if ch.get("do"):
        print("Lần đo gần nhất:", ch["do"].get("luc"), "| chọn máy:", ch.get("may"), "| luồng:", ch.get("luong"),
              "| nhoè ở mức chuẩn:", "bật" if ch.get("blur_chuan") else "tắt")
    if m.get("chay_pin"):
        print("! Máy đang chạy bằng pin: video dài nên cắm sạc trước khi dựng.")
    for g in goi_y:
        print("Gợi ý:", g)
    return 0


# ---------- 2. cài bản ghim ----------
def lenh_cai(a):
    m = kiem_may()
    ok_s, ly_do = du_dieu_kien_seek2mp4(m)
    if not ok_s:
        print("Chưa cài được seek2mp4:", ly_do)
        print("Máy web dự phòng (Playwright) vẫn dùng được nếu đã cài; canh.json không cần máy web.")
        return 2
    npm = m.get("npm") or shutil.which("npm.cmd")
    if not npm:
        print("Không thấy npm (đi kèm Node.js). Cài lại Node.js rồi chạy lại.")
        return 2
    print("Sẽ cài seek2mp4 %s (Apache-2.0) + Electron 45 (MIT) vào %s, khoảng 400 MB, không đụng Node toàn máy." % (SEEK2MP4_PB, MAY_WEB2))
    if a.thu:
        print("(chạy thử: không cài gì)")
        return 0
    os.makedirs(MAY_WEB2, exist_ok=True)
    for f in ("package.json", "package-lock.json"):
        shutil.copyfile(os.path.join(ASSETS, f), os.path.join(MAY_WEB2, f))
    env = dict(os.environ)
    env.setdefault("npm_config_update_notifier", "false")
    env["electron_config_cache"] = os.path.join(MAY_WEB2, "tai-ve")  # Electron tải về nằm gọn trong thư mục riêng
    print("Chạy: npm ci (đúng các bản trong package-lock.json)...", flush=True)
    rc, out = chay([npm, "ci", "--no-audit", "--no-fund"], 1800, env=env, cwd=MAY_WEB2)
    print(out.strip()[-800:])
    if rc != 0:
        print("npm ci lỗi (mã %d). Sau proxy: đặt HTTPS_PROXY; chặn github: đặt ELECTRON_MIRROR." % rc)
        return 1
    return chay_setup(m, env)


def chay_setup(m, env=None):
    cli = co_seek2mp4()
    node = (m.get("node") or {}).get("duong_dan") or tim_node()
    env = env or dict(os.environ, electron_config_cache=os.path.join(MAY_WEB2, "tai-ve"))
    cmd = [node, cli, "setup", "--json"]
    if m.get("ffmpeg"):
        cmd += ["--ffmpeg", m["ffmpeg"]]
    print("Chạy: seek2mp4 setup (tải Electron 45 lần đầu, khoảng 160 MB, rồi tự kiểm tra)...", flush=True)
    rc, out = chay(cmd, 1800, env=env, cwd=MAY_WEB2)
    kq = None
    try:
        kq = json.loads(out[out.index("{"):out.rindex("}") + 1])
    except Exception:
        pass
    if kq:
        checks = kq.get("checks") or kq.get("results") or []
        for c in checks if isinstance(checks, list) else []:
            st = c.get("status", "?")
            print(" %-4s %s: %s" % (st, c.get("id") or c.get("name") or "", str(c.get("summary") or c.get("message") or "")[:160]))
            if st in ("fail", "warn") and c.get("fix"):
                fx = c["fix"]
                print("      cách sửa (chỉ làm khi người dùng đồng ý):", fx.get("command") if isinstance(fx, dict) else fx)
    else:
        print(out.strip()[-1200:])
    ch = doc_cau_hinh()
    ch["seek2mp4"] = {"phien_ban": SEEK2MP4_PB, "setup_ok": rc == 0, "luc": time.strftime("%Y-%m-%d %H:%M")}
    ghi_cau_hinh(ch)
    if rc != 0:
        print("seek2mp4 setup chưa đạt (mã %d). Máy dựng tự dùng Playwright cho tới khi sửa xong." % rc)
        return 1
    print("XONG: seek2mp4 sẵn sàng. Chạy tiếp: python may_dung.py do (đo 2 giây để chọn cấu hình).")
    return 0


# ---------- 3. dựng ----------
class LoiTrang(Exception):
    pass


def kiem_trang(p, trang_cua_toi=False):
    """Chỉ nhận file HTML trên máy. Trang không do bộ skill tạo thì cần người dùng xác nhận là trang của họ."""
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", p) and not p.lower().startswith("file://"):
        raise LoiTrang("Không dựng địa chỉ web (%s): chỉ dựng file HTML trên máy do bộ skill tạo." % p)
    if p.lower().startswith("file://"):
        p = p[7:].lstrip("/") if HDH == "Windows" else p[7:]
    p = tim_duong(p)
    if not os.path.isfile(p):
        raise LoiTrang("Không thấy file trang: %s" % p)
    if not p.lower().endswith((".html", ".htm")):
        raise LoiTrang("Chỉ dựng file .html")
    with open(p, encoding="utf-8", errors="replace") as f:
        s = f.read()
    if not trang_cua_toi and 'name="hau-ky-video"' not in s:
        raise LoiTrang("Trang này không do bộ skill tạo. Máy dựng chạy trang không có hộp cát, nên chỉ dựng khi người dùng xác nhận "
                       "trang là của họ (thêm --trang-cua-toi).")
    xa = re.findall(r"""(?:src|href)\s*=\s*["']\s*(https?:)?//""", s, flags=re.I) + re.findall(r"@import\s+url\(\s*['\"]?https?://", s, re.I)
    if xa and not trang_cua_toi:
        raise LoiTrang("Trang tải mã hoặc phông từ mạng: kết quả mỗi lần dựng có thể khác và không an toàn. Dùng phông trong máy (assets/fonts).")
    if "window.seek" not in s and "hk_web.js" not in s:
        print("! Trang không có window.seek(t): máy dựng tự chạy đồng hồ ảo, nhưng mẫu của bộ skill luôn nên có window.seek.")
    return os.path.abspath(p)


def chon_may(yeu_cau, m, ch):
    co_s = bool(co_seek2mp4()) and du_dieu_kien_seek2mp4(m)[0] and (ch.get("seek2mp4") or {}).get("setup_ok", True)
    co_p = co_playwright()
    if yeu_cau == "seek2mp4":
        return "seek2mp4" if co_s else None
    if yeu_cau == "playwright":
        return "playwright" if co_p else None
    thu_tu = [ch["may"]] if ch.get("may") in ("seek2mp4", "playwright") else []
    thu_tu += ["seek2mp4", "playwright"]
    for x in thu_tu:
        if (x == "seek2mp4" and co_s) or (x == "playwright" and co_p):
            return x
    return None


def tham_so_muc(muc, rong, cao, m, ch):
    d = dict(MUC[muc])
    r, c = rong // d["chia"], cao // d["chia"]
    d["rong"], d["cao"] = r - r % 2, c - c % 2
    if muc == "chuan":
        blur = ch.get("blur_chuan")
        if blur is None:  # chưa đo: Mac Intel tắt nhoè, máy khác bật
            blur = not (HDH == "Darwin" and m.get("chip") == "intel")
        d["sub"] = 4 if blur else 1
    return d


def dung_seek2mp4(trang, ra, giay, fps, d, m, ch, luong):
    cli = co_seek2mp4()
    node = (m.get("node") or {}).get("duong_dan") or tim_node()
    cmd = [node, cli, "render", trang, "-o", ra, "--width", str(d["rong"]), "--height", str(d["cao"]), "--fps", str(fps),
           "--duration", str(giay), "--preset", d["preset"], "--crf", str(d["crf"])]
    if d["sub"] > 1:
        cmd += ["--subframes", str(d["sub"])]
    if luong:
        cmd += ["--workers", str(luong)]
    if m.get("ffmpeg"):
        cmd += ["--ffmpeg", m["ffmpeg"]]
    env = dict(os.environ, electron_config_cache=os.path.join(MAY_WEB2, "tai-ve"))
    rc, out = chay(cmd, max(600, int(giay * 120)), env=env, cwd=MAY_WEB2)
    if rc != 0 or not os.path.isfile(ra):
        raise RuntimeError("seek2mp4 lỗi (mã %d): %s" % (rc, out.strip()[-600:]))
    return out


def dung_playwright(trang, ra, giay, fps, d, m):
    """Dự phòng: gọi window.seek(t) từng khung, chụp, đẩy thẳng vào ffmpeg. Nhoè = trung bình các khung con."""
    from playwright.sync_api import sync_playwright
    ff = m.get("ffmpeg") or tim_ffmpeg()
    if not ff:
        raise RuntimeError("cần ffmpeg để ghép khung")
    n = max(1, int(round(giay * fps)))
    sub = d["sub"]
    np = None
    if sub > 1:
        try:
            import numpy as np  # noqa: F811
            from PIL import Image
            import io
        except ImportError:
            sub = 1
    W, H = d["rong"], d["cao"]
    cmd = [ff, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png" if sub > 1 else "mjpeg",
           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(d["crf"]),
           "-preset", {"fast": "veryfast", "balanced": "medium", "quality": "slow"}[d["preset"]], "-movflags", "+faststart", ra]
    pw = sync_playwright().start()
    br = None
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        br = pw.chromium.launch(args=["--disable-gpu-sandbox"])
        pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto("file:///" + trang.replace("\\", "/").lstrip("/"))
        pg.evaluate("async () => { if (window.ready && window.ready.then) await window.ready; await document.fonts.ready; }")
        co_seek = pg.evaluate("typeof window.seek === 'function'")
        if not co_seek:
            raise RuntimeError("máy Playwright cần trang có window.seek(t)")
        moc = time.time()
        for i in range(n):
            if sub <= 1:
                pg.evaluate("t => Promise.resolve(window.seek(t))", i / fps)
                pr.stdin.write(pg.screenshot(type="jpeg", quality=94))
            else:
                tong = None
                for k in range(sub):
                    pg.evaluate("t => Promise.resolve(window.seek(t))", (i + k / sub) / fps)
                    a = np.asarray(Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB"), dtype=np.float32)
                    tong = a if tong is None else tong + a
                b = io.BytesIO()
                Image.fromarray((tong / sub + 0.5).astype(np.uint8)).save(b, "PNG", compress_level=1)
                pr.stdin.write(b.getvalue())
            if i and i % max(1, int(fps * 2)) == 0:
                print("  playwright: %d/%d khung (%.1f khung/giây)" % (i, n, i / max(1e-6, time.time() - moc)), flush=True)
        pr.stdin.close()
        if pr.wait() != 0:
            raise RuntimeError("ffmpeg ghép khung lỗi")
    finally:
        if pr.poll() is None:
            pr.kill()
        if br:
            br.close()
        pw.stop()


def tron_am(video, am, ra, ff):
    rc, out = chay([ff, "-y", "-loglevel", "error", "-i", video, "-i", am, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", ra], 600)
    if rc != 0:
        raise RuntimeError("ghép âm thanh lỗi: " + out[-300:])


def lenh_dung(a):
    try:
        trang = kiem_trang(a.trang, a.trang_cua_toi)
    except LoiTrang as e:
        print("TỪ CHỐI:", e)
        return 2
    m = kiem_may()
    ch = doc_cau_hinh()
    may = chon_may(a.may, m, ch)
    if not may:
        print("Chưa có máy dựng web nào dùng được.", "Cài: python may_dung.py cai (seek2mp4) hoặc cai_dat.py cai-het (Playwright)."
              if a.may == "tu-dong" else "Máy %s chưa sẵn sàng." % a.may)
        return 3
    d = tham_so_muc(a.chat_luong, a.rong, a.cao, m, ch)
    luong = a.luong or ch.get("luong") or so_luong_mac_dinh(m)
    ra = os.path.abspath(a.ra)
    os.makedirs(os.path.dirname(ra), exist_ok=True)
    uoc_tinh = a.giay * a.fps * d["sub"] * (d["rong"] * d["cao"]) / (1920 * 1080)
    if m.get("chay_pin") and (uoc_tinh > 900 or a.chat_luong == "cao"):
        print("! Máy đang chạy bằng pin: dựng lâu sẽ tốn pin và có thể chậm lại. Nên cắm sạc.")
    print("Dựng %s bằng %s: %dx%d, %g giây, %g khung/giây, mức %s%s, %d luồng" % (os.path.basename(trang), may, d["rong"], d["cao"],
          a.giay, a.fps, a.chat_luong, (", nhoè %d khung con" % d["sub"]) if d["sub"] > 1 else "", luong), flush=True)
    tam = tempfile.mkdtemp(prefix="hkv_web_")
    v = os.path.join(tam, "hinh.mp4")
    moc = time.time()
    try:
        try:
            if may == "seek2mp4":
                dung_seek2mp4(trang, v, a.giay, a.fps, d, m, ch, luong)
            else:
                dung_playwright(trang, v, a.giay, a.fps, d, m)
        except Exception as e:
            if may == "seek2mp4" and a.may == "tu-dong" and co_playwright():
                print("! seek2mp4 lỗi (%s). Dựng lại bằng Playwright..." % str(e)[:300], flush=True)
                may = "playwright"
                dung_playwright(trang, v, a.giay, a.fps, d, m)
            else:
                raise
        if a.am_thanh:
            am = tim_duong(a.am_thanh)
            tron_am(v, am, ra + ".dang.mp4", m.get("ffmpeg") or tim_ffmpeg())
            os.replace(ra + ".dang.mp4", ra)
        else:
            shutil.move(v, ra)
    except Exception as e:
        print("LỖI dựng:", e)
        return 1
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    print("XONG: %s (%s, %.1f giây)" % (ra, may, time.time() - moc))
    return 0


# ---------- 4. đo ----------
def lenh_do(a):
    m = kiem_may()
    ch = doc_cau_hinh()
    trang = os.path.join(ASSETS, "thu.html")
    tam = tempfile.mkdtemp(prefix="hkv_do_")
    kq = {"luc": time.strftime("%Y-%m-%d %H:%M")}
    giay, fps, W, H = 2.0, 30, 960, 540
    luong = so_luong_mac_dinh(m)
    try:
        if co_seek2mp4() and du_dieu_kien_seek2mp4(m)[0]:
            for sub in (1, 4):
                d = {"rong": W, "cao": H, "sub": sub, "preset": "fast", "crf": 23}
                t0 = time.time()
                try:
                    dung_seek2mp4(trang, os.path.join(tam, "s%d.mp4" % sub), giay, fps, d, m, ch, luong)
                    kq["seek2mp4_sub%d" % sub] = round(time.time() - t0, 2)
                except Exception as e:
                    kq["seek2mp4_loi"] = str(e)[:300]
                    break
        if co_playwright():
            d = {"rong": W, "cao": H, "sub": 1, "preset": "fast", "crf": 23}
            t0 = time.time()
            try:
                dung_playwright(trang, os.path.join(tam, "p.mp4"), giay, fps, d, m)
                kq["playwright_sub1"] = round(time.time() - t0, 2)
            except Exception as e:
                kq["playwright_loi"] = str(e)[:300]
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    s1, p1 = kq.get("seek2mp4_sub1"), kq.get("playwright_sub1")
    if s1 and (not p1 or s1 <= p1 * 1.1):
        may = "seek2mp4"
    elif p1:
        may = "playwright"
    else:
        may = None
    s4 = kq.get("seek2mp4_sub4")
    # bật nhoè ở mức chuẩn khi 2 giây 540p có nhoè dựng xong dưới 8 giây (1080p chuẩn sẽ khoảng 4 lần chậm hơn mỗi giây video)
    blur = bool(may == "seek2mp4" and s4 and s4 < 8.0)
    if HDH == "Darwin" and m.get("chip") == "intel" and not a.ep_blur:
        blur = False
    ch.update({"do": kq, "may": may, "luong": luong, "blur_chuan": blur})
    ghi_cau_hinh(ch)
    print("Đo 2 giây 960x540:", ", ".join("%s %s" % (k, v) for k, v in kq.items() if k != "luc"))
    print("Chọn: máy %s, %d luồng, nhoè ở mức chuẩn %s. Lưu ở %s" % (may or "KHÔNG CÓ", luong, "bật" if blur else "tắt", FILE_CAU_HINH))
    return 0 if may else 3


def main(argv=None):
    ap = argparse.ArgumentParser(description="Máy dựng trang web động cho bộ skill")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--json", action="store_true")
    c = sub.add_parser("cai")
    c.add_argument("--thu", action="store_true")
    o = sub.add_parser("do")
    o.add_argument("--ep-blur", action="store_true", help="Mac Intel: vẫn cho bật nhoè nếu đo thấy đủ nhanh")
    d = sub.add_parser("dung")
    d.add_argument("trang")
    d.add_argument("--ra", required=True)
    d.add_argument("--giay", type=float, required=True)
    d.add_argument("--rong", type=int, default=1080)
    d.add_argument("--cao", type=int, default=1920)
    d.add_argument("--fps", type=float, default=30)
    d.add_argument("--chat-luong", choices=list(MUC), default="chuan")
    d.add_argument("--am-thanh")
    d.add_argument("--may", choices=["tu-dong", "seek2mp4", "playwright"], default="tu-dong")
    d.add_argument("--luong", type=int)
    d.add_argument("--trang-cua-toi", action="store_true", help="CHỈ khi người dùng xác nhận trang là của họ")
    a = ap.parse_args(argv)
    return {"kiem": lenh_kiem, "cai": lenh_cai, "do": lenh_do, "dung": lenh_dung}[a.lenh](a)


if __name__ == "__main__":
    sys.exit(main())
