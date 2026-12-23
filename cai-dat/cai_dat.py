#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cai_dat.py: cài bộ skill hau-ky-video vào Claude Code trên máy này và kiểm tra những gì còn thiếu.
Chỉ dùng thư viện chuẩn của Python 3.9+. Claude Code chạy script này theo hướng dẫn trong CLAUDE.md.

  python cai_dat.py kiem                 # CHỈ ĐỌC: máy có gì, thiếu gì, lệnh cài gợi ý (in JSON với --json)
  python cai_dat.py cai-bo-skill         # chép bộ skill vào chỗ cố định + cài plugin vào Claude Code
  python cai_dat.py cai-het              # cài MỘT LẦN mọi gói Python (bắt buộc + tuỳ chọn) + máy dựng web (Chromium, seek2mp4)
  python cai_dat.py cai-goi numpy pillow # cài gói Python lẻ (Windows: pip --user; macOS/Linux: môi trường riêng)
  python cai_dat.py cap-nhat --kiem      # CHỈ ĐỌC: có bản mới hơn không
  python cai_dat.py cap-nhat             # cập nhật lên bản mới nhất (sau khi người dùng đồng ý)
  python cai_dat.py cap-nhat --tu-zip hau-ky-video-1.0.0.zip   # cài bản mới từ file zip tải về

Mọi lệnh cài chỉ chạy sau khi người dùng đã đồng ý trong cuộc trò chuyện.
"""
import glob, importlib.util, json, os, platform, shutil, subprocess, sys

HDH = platform.system()  # Windows / Darwin / Linux
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # thư mục bộ skill (đã giải nén)
NHA = os.path.expanduser("~")
CHO_CO_DINH = os.path.join(NHA, ".hau-ky-video", "bo-skill")      # bản chép cố định, xoá thư mục tải về vẫn dùng được
VENV = os.path.join(NHA, ".hau-ky-video", "venv")
PLUGIN = "hau-ky-video@hau-ky-video-tools"
MARKET = "hau-ky-video-tools"
GOI_BAT_BUOC = ["numpy", "pillow"]
GOI_TUY_CHON = {"faster-whisper": "chép lời, phụ đề", "opencv-python-headless": "bám mặt, vá nền",
                "rembg": "tách người cho 2.5D và chữ sau người (kèm onnxruntime)", "resvg-py": "dùng thẳng hình SVG",
                "psd-tools": "tách layer PSD"}
GOI_WEB = ["playwright"]  # máy dựng nâng cao: Playwright (Apache-2.0) + Chromium (BSD-3-Clause)
REPO = "hongvietdoan-byte/hau-ky-video-public"  # kho GitHub công khai của bộ skill (đọc không cần đăng nhập)
FILE_NGUON = os.path.join(NHA, ".hau-ky-video", "nguon.json")
FILE_LAN_KIEM = os.path.join(NHA, ".hau-ky-video", "lan_kiem_cap_nhat.json")
DUNG_LUONG = ("khoảng 900 MB tải về (Chromium ~170 MB, gói AI và xử lý ảnh ~300 MB, máy dựng web seek2mp4 + Electron ~400 MB "
              "nếu máy có Node.js 22.12+), 10 đến 25 phút tuỳ mạng")
SKILL_DA_GOP = ["hk-hieu-ung-chu"]  # 0.8.0: gộp vào hk-motion (tao_chu.py)
MAY_DUNG = os.path.join(GOC, "skills", "hk-motion", "scripts", "may_dung.py")  # máy dựng trang web: seek2mp4 bản ghim, dự phòng Playwright
TEN_IMPORT = {"playwright": "playwright", "numpy": "numpy", "pillow": "PIL", "faster-whisper": "faster_whisper", "opencv-python-headless": "cv2",
              "rembg": "rembg", "resvg-py": "resvg_py", "psd-tools": "psd_tools", "onnxruntime": "onnxruntime"}


def chay(cmd, timeout=600):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 1, str(e)


def doc_phien_ban(thu_muc):
    try:
        with open(os.path.join(thu_muc, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            return json.load(f).get("version")
    except Exception:
        return None


def python_dung():
    """Python mà các skill nên dùng: venv riêng nếu có (macOS/Linux), không thì python hiện tại."""
    p = os.path.join(VENV, "Scripts" if HDH == "Windows" else "bin", "python.exe" if HDH == "Windows" else "python")
    return p if os.path.isfile(p) else sys.executable


def co_goi(goi, py=None):
    py = py or python_dung()
    if py == sys.executable:
        return importlib.util.find_spec(TEN_IMPORT.get(goi, goi)) is not None
    return chay([py, "-c", "import %s" % TEN_IMPORT.get(goi, goi)], 60)[0] == 0


def tim_claude():
    p = shutil.which("claude")
    if p:
        return p
    for g in (os.path.join(NHA, ".local", "bin", "claude"), os.path.join(NHA, ".claude", "local", "claude"),
              os.path.join(NHA, ".local", "bin", "claude.exe"), os.path.join(os.environ.get("APPDATA", ""), "npm", "claude.cmd")):
        if os.path.isfile(g):
            return g
    return None


def plugin_da_cai():
    p = os.path.join(NHA, ".claude", "plugins", "installed_plugins.json")
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        ds = d.get("plugins", {}).get(PLUGIN)
        if ds:
            return ds[0].get("version") or "?"
    except Exception:
        pass
    if os.path.isdir(os.path.join(NHA, ".claude", "skills", "hk-motion")):
        return "skills-chep-tay"
    return None


def tim_ffmpeg():
    for ten in ("ffmpeg", "ffprobe"):
        if not shutil.which(ten):
            if HDH == "Windows":
                h = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg-*\bin\ffmpeg.exe"))
                if h:
                    return "co-nhung-chua-vao-PATH"
            return None
    return shutil.which("ffmpeg")


def lenh_goi_y(thieu):
    out = []
    if HDH == "Windows":
        if "ffmpeg" in thieu:
            out.append("winget install -e --id Gyan.FFmpeg -s winget --disable-interactivity")
        if "python" in thieu:
            out.append("winget install -e --id Python.Python.3.12 -s winget --disable-interactivity")
    elif HDH == "Darwin":
        if "homebrew" in thieu:
            out.append('/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"   # người dùng tự chạy trong Terminal, cần mật khẩu máy')
        if "ffmpeg" in thieu:
            out.append("brew install ffmpeg")
        if "python" in thieu:
            out.append("brew install python@3.12")
    else:
        if "ffmpeg" in thieu:
            out.append("sudo apt-get install -y ffmpeg   # cần mật khẩu, người dùng tự chạy")
        if "python" in thieu:
            out.append("sudo apt-get install -y python3 python3-venv python3-pip")
    goi = [g for g in GOI_BAT_BUOC if g in thieu]
    if goi:
        out.append('python "%s" cai-goi %s' % (os.path.abspath(__file__), " ".join(goi)))
    return out


def lenh_kiem(a):
    thieu = []
    kq = {"he_dieu_hanh": HDH, "thu_muc_bo_skill": GOC, "phien_ban_goi_nay": doc_phien_ban(GOC),
          "python": {"duong_dan": sys.executable, "phien_ban": platform.python_version(), "du_moi": sys.version_info >= (3, 9)},
          "python_cho_skill": python_dung()}
    if not kq["python"]["du_moi"]:
        thieu.append("python")
    c = tim_claude()
    kq["claude_cli"] = c
    kq["plugin_da_cai"] = plugin_da_cai()
    kq["can_cai_bo_skill"] = kq["plugin_da_cai"] != kq["phien_ban_goi_nay"]
    ff = tim_ffmpeg()
    kq["ffmpeg"] = ff
    if not ff:
        thieu.append("ffmpeg")
    if HDH == "Darwin":
        kq["homebrew"] = shutil.which("brew") or (os.path.isfile("/opt/homebrew/bin/brew") and "/opt/homebrew/bin/brew") or None
        if not kq["homebrew"] and ("ffmpeg" in thieu or "python" in thieu):
            thieu.insert(0, "homebrew")
    if HDH == "Windows":
        kq["winget"] = shutil.which("winget")
    kq["goi"] = {g: co_goi(g) for g in GOI_BAT_BUOC + list(GOI_TUY_CHON) + GOI_WEB}
    kq["chromium"] = co_chromium()
    kq["may_dung_web"] = bool(kq["goi"]["playwright"] and kq["chromium"])
    kq["may_dung_web2"] = kiem_may_web2()
    kq["dung_luong_cai_het"] = DUNG_LUONG
    thieu += [g for g in GOI_BAT_BUOC if not kq["goi"][g]]
    kq["thieu_bat_buoc"] = thieu
    kq["lenh_goi_y"] = lenh_goi_y(thieu)
    kq["tuy_chon_chua_co"] = {g: GOI_TUY_CHON[g] for g in GOI_TUY_CHON if not kq["goi"][g]}
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
        return
    ok = lambda b: "OK " if b else "-- "
    print("Máy: %s | bộ skill trong gói: %s" % (HDH, kq["phien_ban_goi_nay"]))
    print(ok(kq["plugin_da_cai"] == kq["phien_ban_goi_nay"]), "bộ skill trong Claude Code:", kq["plugin_da_cai"] or "chưa cài")
    print(ok(c), "lệnh claude:", c or "không thấy (sẽ chép skill trực tiếp)")
    print(ok(kq["python"]["du_moi"]), "Python", kq["python"]["phien_ban"])
    print(ok(ff and ff != "co-nhung-chua-vao-PATH"), "ffmpeg:", ff or "chưa có")
    for g in GOI_BAT_BUOC:
        print(ok(kq["goi"][g]), g)
    print("Tuỳ chọn chưa có:", ", ".join("%s (%s)" % kv for kv in kq["tuy_chon_chua_co"].items()) or "không")
    print(ok(kq["may_dung_web"]), "máy dựng nâng cao (Chromium):", "có" if kq["may_dung_web"] else "chưa cài (cai-het cài luôn)")
    w2 = kq["may_dung_web2"]
    print(ok(w2.get("da_cai")), "máy dựng web nhanh (seek2mp4):", "có" if w2.get("da_cai") else (
        "chưa cài (cai-het cài luôn)" if w2.get("du_dieu_kien") else "chưa dùng được: %s" % w2.get("ly_do")))
    for g in w2.get("goi_y") or []:
        print("   gợi ý:", g)
    if kq["tuy_chon_chua_co"] or not kq["may_dung_web"]:
        print("Cài hết một lần (cai-het):", DUNG_LUONG)
    if thieu:
        print("\nThiếu bắt buộc:", ", ".join(thieu))
        print("Lệnh gợi ý (chỉ chạy sau khi người dùng đồng ý):")
        for l in kq["lenh_goi_y"]:
            print("  ", l)


def lenh_cai_bo_skill(a):
    pb = doc_phien_ban(GOC)
    # 1. chép vào chỗ cố định (bỏ qua .git), để người dùng xoá thư mục tải về vẫn không sao
    if os.path.abspath(GOC) != os.path.abspath(CHO_CO_DINH):
        if os.path.isdir(CHO_CO_DINH):
            shutil.rmtree(CHO_CO_DINH)
        shutil.copytree(GOC, CHO_CO_DINH, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    print("Đã chép bộ skill %s vào %s" % (pb, CHO_CO_DINH))
    try:
        with open(FILE_NGUON, "w", encoding="utf-8") as f:
            json.dump({"phien_ban": pb, "tu": GOC, "kho": REPO}, f, ensure_ascii=False)
    except Exception:
        pass
    c = tim_claude()
    if c:
        rc, out = chay([c, "plugin", "marketplace", "add", CHO_CO_DINH], 180)
        if rc != 0 and "already" not in out.lower():
            print(out.strip())
        chay([c, "plugin", "marketplace", "update", MARKET], 180)
        cu = plugin_da_cai()
        rc, out = chay([c, "plugin", "update" if cu and cu != "skills-chep-tay" else "install", PLUGIN], 300)
        if rc != 0:
            rc, out = chay([c, "plugin", "install", PLUGIN], 300)
        print(out.strip()[-600:])
        if rc == 0:
            print("XONG: đã cài plugin %s bản %s. Thoát Claude Code rồi mở lại để nạp skill." % (PLUGIN, pb))
            return
        print("Lệnh claude plugin lỗi, chuyển sang chép skill trực tiếp.")
    # 2. dự phòng: chép từng skill vào ~/.claude/skills
    dich = os.path.join(NHA, ".claude", "skills")
    os.makedirs(dich, exist_ok=True)
    for cu in SKILL_DA_GOP:  # skill của bản cũ đã gộp vào skill khác: gỡ để khỏi trùng
        if os.path.isdir(os.path.join(dich, cu)):
            shutil.rmtree(os.path.join(dich, cu))
            print("Đã gỡ skill cũ %s (đã gộp vào skill khác ở bản này)" % cu)
    n = 0
    for s in sorted(os.listdir(os.path.join(CHO_CO_DINH, "skills"))):
        nguon = os.path.join(CHO_CO_DINH, "skills", s)
        if os.path.isdir(nguon):
            d = os.path.join(dich, s)
            if os.path.isdir(d):
                shutil.rmtree(d)
            shutil.copytree(nguon, d)
            n += os.path.exists(os.path.join(nguon, "SKILL.md"))  # hk-chung là thư viện chung, không đếm
    nguon_tt = os.path.join(CHO_CO_DINH, "agents")  # tác tử phụ (việc nặng) cũng chép theo
    if os.path.isdir(nguon_tt):
        dich_tt = os.path.join(NHA, ".claude", "agents")
        os.makedirs(dich_tt, exist_ok=True)
        for f in sorted(os.listdir(nguon_tt)):
            if f.startswith("hk-") and f.endswith(".md"):
                shutil.copyfile(os.path.join(nguon_tt, f), os.path.join(dich_tt, f))
    print("XONG: đã chép %d skill vào %s. Thoát Claude Code rồi mở lại để nạp skill." % (n, dich))


def co_chromium():
    """Chromium của Playwright đã tải chưa (chỉ xem thư mục, không mở trình duyệt)."""
    ds = [os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")]
    if HDH == "Windows":
        ds.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), "ms-playwright"))
    elif HDH == "Darwin":
        ds.append(os.path.join(NHA, "Library", "Caches", "ms-playwright"))
    else:
        ds.append(os.path.join(NHA, ".cache", "ms-playwright"))
    for d in ds:
        if d and os.path.isdir(d) and any(x.startswith("chromium") for x in os.listdir(d)):
            return d
    return None


def kiem_may_web2():
    """Hỏi may_dung.py: máy có chạy được seek2mp4 không (Node 22.12+, macOS 13+, Windows 10/11), đã cài chưa."""
    if not os.path.isfile(MAY_DUNG):
        return {}
    rc, out = chay([sys.executable, MAY_DUNG, "kiem", "--json"], 120)
    try:
        d = json.loads(out[out.index("{"):out.rindex("}") + 1])
    except Exception:
        return {"ly_do": "không đọc được kết quả kiểm tra"}
    s = d.get("seek2mp4", {})
    return {"da_cai": s.get("da_cai"), "du_dieu_kien": s.get("du_dieu_kien"), "ly_do": s.get("ly_do"), "goi_y": d.get("goi_y"),
            "may": {k: d.get("may", {}).get(k) for k in ("chip", "macos", "windows", "gpu", "node")}}


def lenh_cai_het(a):
    """Cài một lần: gói bắt buộc + mọi gói tuỳ chọn + Playwright, rồi tải Chromium cho máy dựng nâng cao."""
    goi = GOI_BAT_BUOC + list(GOI_TUY_CHON) + GOI_WEB
    print("Sẽ cài:", ", ".join(goi), "+ Chromium + seek2mp4 (nếu máy có Node.js 22.12+).", DUNG_LUONG)
    if a.thu:
        print("(chạy thử: không cài gì)")
        return
    loi = []
    for nhom in (GOI_BAT_BUOC, list(GOI_TUY_CHON), GOI_WEB):  # cài theo nhóm: một nhóm lỗi không chặn nhóm khác
        thieu = [g for g in nhom if not co_goi(g)]  # gói đã có thì bỏ qua (cài lại / cập nhật nhanh)
        if not thieu:
            continue
        try:
            cai_goi(thieu)
        except SystemExit as e:
            loi.append("%s: %s" % (", ".join(thieu), e))
    if co_goi("playwright") and co_chromium():
        print("Chromium đã có, bỏ qua.")
    elif co_goi("playwright"):
        print("Tải Chromium cho máy dựng nâng cao...")
        rc, out = chay([python_dung(), "-m", "playwright", "install", "chromium"], 1800)
        print(out.strip()[-800:])
        if rc != 0:
            loi.append("Chromium: tải lỗi (mã %d)" % rc)
        elif HDH == "Linux":
            print("Linux: nếu máy dựng web báo thiếu thư viện hệ thống, người dùng tự chạy: sudo %s -m playwright install-deps chromium"
                  % python_dung())
    # máy dựng web nhanh seek2mp4 (bản ghim): chỉ khi máy có Node.js 22.12+; không có thì bỏ qua, Playwright vẫn dùng được
    w2 = kiem_may_web2()
    if w2.get("da_cai"):
        print("seek2mp4 đã có, bỏ qua.")
    elif w2.get("du_dieu_kien"):
        rc, out = chay([sys.executable, MAY_DUNG, "cai"], 2400)
        print(out.strip()[-1200:])
        if rc != 0:
            loi.append("seek2mp4: cài lỗi (mã %d), máy dựng web dùng Playwright thay" % rc)
        else:
            rc, out = chay([python_dung(), MAY_DUNG, "do"], 600)
            print(out.strip()[-400:])
    else:
        print("Bỏ qua seek2mp4: %s." % (w2.get("ly_do") or "không kiểm tra được"))
        for g in w2.get("goi_y") or []:
            print("  gợi ý (chỉ làm khi người dùng đồng ý):", g)
    if loi:
        print("CHƯA XONG HẾT:\n  " + "\n  ".join(loi))
        print("Các phần còn lại vẫn dùng được; máy dựng Python không cần Chromium hay seek2mp4.")
        sys.exit(1)
    print("XONG: đã cài mọi gói và máy dựng nâng cao.")


def _so_pb(v):
    try:
        return tuple(int(x) for x in str(v).split(".")[:3])
    except Exception:
        return (0,)


def nguon_cai():
    """Bộ skill được cài từ đâu: 'github' (marketplace trỏ thẳng kho GitHub) hay 'zip' (thư mục chép trên máy)."""
    p = os.path.join(NHA, ".claude", "plugins", "known_marketplaces.json")
    try:
        with open(p, encoding="utf-8") as f:
            src = json.load(f).get(MARKET, {}).get("source", {})
        if src.get("source") == "github":
            return "github", src.get("repo", REPO)
        if src.get("source") in ("git", "url"):
            return "github", REPO
        if src.get("source") == "directory":
            return "zip", src.get("path")
    except Exception:
        pass
    return ("zip" if os.path.isdir(CHO_CO_DINH) else "chua-cai"), None


def ban_moi_nhat():
    """Đọc số phiên bản mới nhất trên kho GitHub. Kho công khai: đọc thẳng qua web, không cần gh hay git. Trả (phiên bản, cách đọc)."""
    try:  # kho công khai: đọc plugin.json qua web
        import urllib.request
        with urllib.request.urlopen("https://raw.githubusercontent.com/%s/main/.claude-plugin/plugin.json" % REPO, timeout=30) as r:
            return json.loads(r.read().decode("utf-8")).get("version"), "web"
    except Exception:
        pass
    gh = shutil.which("gh")
    if gh:
        rc, out = chay([gh, "api", "repos/%s/contents/.claude-plugin/plugin.json" % REPO, "-H", "Accept: application/vnd.github.raw"], 60)
        if rc == 0:
            try:
                return json.loads(out[out.index("{"):]).get("version"), "gh"
            except Exception:
                pass
    git = shutil.which("git")
    if git:
        import tempfile
        d = tempfile.mkdtemp(prefix="hkv_")
        rc, out = chay([git, "clone", "-q", "--depth", "1", "https://github.com/%s.git" % REPO, d], 180)
        if rc == 0:
            return doc_phien_ban(d), d
        shutil.rmtree(d, ignore_errors=True)
    return None, None


def lenh_cap_nhat(a):
    import time
    dang = plugin_da_cai() or "chưa cài"
    if a.tu_zip:  # cài bản mới từ file zip người dùng đã tải về
        import tempfile, zipfile
        d = tempfile.mkdtemp(prefix="hkv_zip_")
        with zipfile.ZipFile(a.tu_zip) as z:
            z.extractall(d)
        goc_moi = next((os.path.dirname(os.path.dirname(p)) for p in glob.glob(os.path.join(d, "**", ".claude-plugin", "plugin.json"),
                                                                                  recursive=True)), None)
        if not goc_moi:
            sys.exit("File zip không phải bộ skill hau-ky-video.")
        return _cai_tu_thu_muc(goc_moi, dang)
    if a.kiem and a.moi_tuan:  # kiểm lặng lẽ tối đa mỗi tuần một lần
        try:
            with open(FILE_LAN_KIEM, encoding="utf-8") as f:
                if time.time() - json.load(f).get("luc", 0) < 7 * 86400:
                    return
        except Exception:
            pass
    kieu, _ = nguon_cai()
    moi, cach = ban_moi_nhat()
    try:
        os.makedirs(os.path.dirname(FILE_LAN_KIEM), exist_ok=True)
        with open(FILE_LAN_KIEM, "w", encoding="utf-8") as f:
            json.dump({"luc": time.time(), "dang_dung": dang, "moi_nhat": moi}, f)
    except Exception:
        pass
    if a.kiem:
        if cach and cach not in ("gh", "web"):
            shutil.rmtree(cach, ignore_errors=True)
        if not moi:
            if not a.moi_tuan:
                print("Không đọc được bản mới nhất (máy không vào được kho %s)." % REPO)
                print("Cách cập nhật khi không có quyền: nhận file zip bản mới, giải nén, mở bằng Claude Code và gõ 'cài đặt';"
                      " hoặc: cai_dat.py cap-nhat --tu-zip <file.zip>")
            return
        if _so_pb(moi) > _so_pb(dang):
            print("CÓ BẢN MỚI: %s (đang dùng %s). Cập nhật: cai_dat.py cap-nhat (hỏi người dùng trước)." % (moi, dang))
        elif not a.moi_tuan:
            print("Đang dùng bản mới nhất (%s)." % dang)
        return
    # cập nhật thật (người dùng đã đồng ý)
    if moi and _so_pb(moi) <= _so_pb(dang) and not a.ep:
        if cach and cach not in ("gh", "web"):
            shutil.rmtree(cach, ignore_errors=True)
        print("Đang dùng bản mới nhất (%s), không cần cập nhật." % dang)
        return
    c = tim_claude()
    if kieu == "github" and c:
        chay([c, "plugin", "marketplace", "update", MARKET], 300)
        rc, out = chay([c, "plugin", "update", PLUGIN], 300)
        print(out.strip()[-600:])
        if cach and cach not in ("gh", "web"):
            shutil.rmtree(cach, ignore_errors=True)
        if rc != 0:
            sys.exit("Cập nhật plugin lỗi.")
        print("XONG: đã cập nhật qua GitHub lên %s. Thoát Claude Code rồi mở lại." % (moi or "bản mới nhất"))
        return
    if not moi:
        sys.exit("Không tải được bản mới (cần quyền đọc kho %s qua gh hoặc git). Nhận file zip bản mới rồi chạy: "
                 "cai_dat.py cap-nhat --tu-zip <file.zip>" % REPO)
    if _so_pb(moi) <= _so_pb(dang) and not a.ep:
        print("Đang dùng bản mới nhất (%s)." % dang)
        return
    if cach in ("gh", "web"):  # tải bản đầy đủ (gói nén của nhánh chính): qua web với kho công khai, qua gh nếu cần đăng nhập
        import tempfile, tarfile, io
        d = tempfile.mkdtemp(prefix="hkv_")
        du_lieu = None
        if cach == "web":
            try:
                import urllib.request
                with urllib.request.urlopen("https://codeload.github.com/%s/tar.gz/refs/heads/main" % REPO, timeout=600) as r:
                    du_lieu = r.read()
            except Exception as e:
                loi = str(e)
        if du_lieu is None and shutil.which("gh"):
            r = subprocess.run([shutil.which("gh"), "api", "repos/%s/tarball" % REPO], capture_output=True, timeout=600)
            du_lieu = r.stdout if r.returncode == 0 and r.stdout else None
            loi = r.stderr.decode("utf-8", "replace")[-300:]
        if not du_lieu:
            shutil.rmtree(d, ignore_errors=True)
            sys.exit("Tải bản mới lỗi: " + locals().get("loi", "không rõ"))
        with tarfile.open(fileobj=io.BytesIO(du_lieu), mode="r:gz") as t:
            for m in t.getmembers():  # chỉ giải nén tệp thường nằm trong thư mục tạm
                if (m.isfile() or m.isdir()) and not m.name.startswith(("/", "..")) and ".." not in m.name.split("/"):
                    t.extract(m, d)
        con = [os.path.join(d, x) for x in os.listdir(d)]
        cach = con[0] if len(con) == 1 and os.path.isdir(con[0]) else d
        cach_xoa = d
    try:
        _cai_tu_thu_muc(cach, dang)
    finally:
        shutil.rmtree(locals().get("cach_xoa") or cach, ignore_errors=True)


def _cai_tu_thu_muc(goc_moi, dang):
    pb = doc_phien_ban(goc_moi)
    print("Cài bản %s (đang dùng %s) từ %s" % (pb, dang, goc_moi))
    rc = subprocess.call([sys.executable, os.path.join(goc_moi, "cai-dat", "cai_dat.py"), "cai-bo-skill"])
    if rc != 0:
        sys.exit("Cài bản mới lỗi.")
    print("Kiểm tra gói mới mà bản này cần:")
    subprocess.call([sys.executable, os.path.join(goc_moi, "cai-dat", "cai_dat.py"), "kiem"])
    print("Nếu còn thiếu gói, chạy: cai_dat.py cai-het (bản mới có thể thêm gói). Xong thì thoát Claude Code rồi mở lại.")


def lenh_cai_goi(a):
    cai_goi(a.goi)


def cai_goi(goi):
    goi = list(goi)
    if "rembg" in goi and "onnxruntime" not in goi:
        goi.append("onnxruntime")
    if HDH == "Windows":
        cmd = [sys.executable, "-m", "pip", "install", "--user", "--upgrade"] + goi
    else:  # macOS/Linux: Python hệ thống thường cấm pip cài thẳng -> môi trường riêng
        if not os.path.isfile(os.path.join(VENV, "bin", "python")):
            rc, out = chay([sys.executable, "-m", "venv", VENV], 300)
            if rc != 0:
                sys.exit("Không tạo được môi trường riêng: " + out[-400:])
            chay([os.path.join(VENV, "bin", "python"), "-m", "pip", "install", "-q", "--upgrade", "pip"], 300)
        cmd = [os.path.join(VENV, "bin", "python"), "-m", "pip", "install", "--upgrade"] + goi
    print("Chạy:", " ".join(cmd))
    rc, out = chay(cmd, 1800)
    print(out.strip()[-1200:])
    if rc != 0:
        sys.exit("Cài gói lỗi (mã %d)." % rc)
    print("XONG: đã cài %s. Python cho các skill: %s" % (", ".join(goi), python_dung()))


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Cài bộ skill hau-ky-video")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--json", action="store_true")
    sub.add_parser("cai-bo-skill")
    g = sub.add_parser("cai-goi")
    g.add_argument("goi", nargs="+")
    h = sub.add_parser("cai-het")
    h.add_argument("--thu", action="store_true", help="chỉ in sẽ cài gì")
    u = sub.add_parser("cap-nhat")
    u.add_argument("--kiem", action="store_true", help="chỉ xem có bản mới không")
    u.add_argument("--moi-tuan", action="store_true", help="cùng --kiem: tối đa mỗi tuần một lần, im lặng nếu không có gì mới")
    u.add_argument("--tu-zip", help="cài bản mới từ file zip đã tải")
    u.add_argument("--ep", action="store_true", help="cài lại kể cả khi cùng phiên bản")
    a = ap.parse_args()
    {"kiem": lenh_kiem, "cai-bo-skill": lenh_cai_bo_skill, "cai-goi": lenh_cai_goi, "cai-het": lenh_cai_het,
     "cap-nhat": lenh_cap_nhat}[a.lenh](a)


if __name__ == "__main__":
    main()
