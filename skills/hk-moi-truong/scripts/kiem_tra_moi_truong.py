#!/usr/bin/env python3
"""Kiểm tra máy có đủ công cụ cho bộ skill hậu kỳ video chưa. CHỈ ĐỌC, không cài gì.

Chỉ dùng thư viện chuẩn của Python (chạy được cả khi chưa có numpy).
  python kiem_tra_moi_truong.py          # bảng kết quả + lệnh cài gợi ý cho đúng hệ điều hành
  python kiem_tra_moi_truong.py --json   # cho Claude đọc
Mã thoát: 0 = đủ phần bắt buộc, 1 = thiếu phần bắt buộc.
"""
import glob, importlib.util, json, os, platform, re, shutil, subprocess, sys

HDH = platform.system()  # Windows / Darwin / Linux


def chay(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20).stdout
    except Exception:
        return ""


def tim_ffmpeg(ten):
    p = shutil.which(ten)
    if p:
        return p
    env = os.environ.get("FFMPEG_DIR")  # cho phép trỏ thư mục ffmpeg không nằm trong PATH
    if env:
        for c in (os.path.join(env, ten), os.path.join(env, ten + ".exe")):
            if os.path.isfile(c):
                return c
    if HDH == "Windows":  # vị trí winget/choco hay đặt
        for g in (os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg-*\bin") + "\\" + ten + ".exe",
                  r"C:\ProgramData\chocolatey\bin\%s.exe" % ten, r"C:\ffmpeg\bin\%s.exe" % ten):
            h = glob.glob(g)
            if h:
                return h[0]
    return None


def kiem_ffmpeg():
    kq = {"ffmpeg": tim_ffmpeg("ffmpeg"), "ffprobe": tim_ffmpeg("ffprobe")}
    if not kq["ffmpeg"]:
        return kq
    v = chay([kq["ffmpeg"], "-hide_banner", "-version"])
    m = re.search(r"ffmpeg version (\S+)", v)
    kq["phien_ban"] = m.group(1) if m else "?"
    enc = chay([kq["ffmpeg"], "-hide_banner", "-encoders"])
    flt = chay([kq["ffmpeg"], "-hide_banner", "-filters"])
    kq["encoder"] = {e: (" %s " % e) in enc for e in
                     ("prores_ks", "libx264", "libx265", "h264_nvenc", "hevc_nvenc", "h264_videotoolbox", "h264_qsv", "h264_amf", "aac", "pcm_s24le")}
    kq["filter"] = {f: (" %s " % f) in flt for f in
                    ("loudnorm", "sidechaincompress", "zscale", "lut3d", "chromakey", "despill", "vidstabdetect", "alphaextract", "subtitles")}
    return kq


def kiem_python():
    kq = {"phien_ban": platform.python_version(), "duong_dan": sys.executable,
          "du_moi": sys.version_info >= (3, 9)}
    for mod in ("numpy", "PIL", "faster_whisper", "cv2", "psd_tools", "resvg_py", "rembg", "playwright"):
        kq[mod] = importlib.util.find_spec(mod) is not None
    return kq


def kiem_app():
    g = {}
    if HDH == "Windows":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        g["davinci"] = sorted(glob.glob(pf + r"\Blackmagic Design\DaVinci Resolve\Resolve.exe"))
        g["winget"] = [shutil.which("winget")] if shutil.which("winget") else []
        g["choco"] = [shutil.which("choco")] if shutil.which("choco") else []
    elif HDH == "Darwin":
        g["davinci"] = sorted(glob.glob("/Applications/DaVinci Resolve/DaVinci Resolve.app"))
        g["brew"] = [shutil.which("brew")] if shutil.which("brew") else []
    else:
        g["davinci"] = sorted(glob.glob("/opt/resolve/bin/resolve"))
        g["apt"] = [shutil.which("apt-get")] if shutil.which("apt-get") else []
    return g


def goi_y(ff, py):
    thieu = []
    if not ff.get("ffmpeg") or not ff.get("ffprobe"):
        thieu.append("ffmpeg")
    if not py["du_moi"]:
        thieu.append("python>=3.9")
    if not py["numpy"]:
        thieu.append("numpy")
    if not py["PIL"]:
        thieu.append("pillow")
    lenh = []
    if HDH == "Windows":
        if "ffmpeg" in thieu:
            lenh.append("winget install -e --id Gyan.FFmpeg")
        if "python>=3.9" in thieu:
            lenh.append("winget install -e --id Python.Python.3.12")
        goi = [g for g in ("numpy", "pillow") if g in thieu]
        if goi:
            lenh.append("py -m pip install --user " + " ".join(goi))
        if thieu:
            lenh.append("# hoặc chạy cả gói: powershell -ExecutionPolicy Bypass -File scripts\\cai_dat_windows.ps1")
    else:
        if thieu:
            lenh.append("bash scripts/cai_dat_unix.sh   # macOS: Homebrew; Ubuntu/Debian: apt")
    return thieu, lenh


def main():
    ff, py, app = kiem_ffmpeg(), kiem_python(), kiem_app()
    thieu, lenh = goi_y(ff, py)
    if "--json" in sys.argv:
        print(json.dumps({"he_dieu_hanh": HDH, "ffmpeg": ff, "python": py, "ung_dung": app,
                          "thieu_bat_buoc": thieu, "lenh_goi_y": lenh}, ensure_ascii=False, indent=1))
        sys.exit(1 if thieu else 0)
    ok = lambda b: "OK " if b else "-- "
    print("Hệ điều hành:", HDH, platform.release())
    print("\n[Bắt buộc]")
    print(ok(ff.get("ffmpeg")), "ffmpeg ", ff.get("phien_ban", ""), ff.get("ffmpeg") or "KHÔNG THẤY")
    print(ok(ff.get("ffprobe")), "ffprobe", ff.get("ffprobe") or "KHÔNG THẤY")
    print(ok(py["du_moi"]), "Python ", py["phien_ban"], py["duong_dan"])
    print(ok(py["numpy"]), "numpy")
    print(ok(py["PIL"]), "Pillow (dựng motion, ảnh)")
    if ff.get("ffmpeg"):
        print("\n[ffmpeg có gì]")
        for k, v in list(ff["encoder"].items()) + list(ff["filter"].items()):
            print(" ", ok(v), k)
        if not ff["filter"].get("zscale"):
            print("  (thiếu zscale: không tone-map HDR được; bản ffmpeg 'full' của gyan.dev / Homebrew có sẵn)")
    print("\n[Tuỳ chọn]")
    for mod, dung in (("faster_whisper", "chép lời, phụ đề"), ("cv2", "bám mặt, che mờ bám vật, vá nền"), ("psd_tools", "tách layer PSD"),
                      ("resvg_py", "đọc hình vẽ SVG cho motion"), ("rembg", "tách người/vật cho 2.5D, chữ sau người"), ("playwright", "máy dựng web: chữ CSS, Lottie, shader (cần thêm Chromium)")):
        print(ok(py[mod]), mod, "-", dung)
    for k, v in app.items():
        print(ok(v), k, (v[-1] if v else ""))
    print()
    if thieu:
        print("THIẾU:", ", ".join(thieu))
        print("Lệnh gợi ý (chỉ chạy khi người dùng đồng ý):")
        for l in lenh:
            print("  ", l)
        sys.exit(1)
    print("Đủ phần bắt buộc.")


if __name__ == "__main__":
    main()
