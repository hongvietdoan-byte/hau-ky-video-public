#!/usr/bin/env python3
"""Cắt các ứng viên đã chọn trong ung_vien.json ra clip ngắn: cắt chính xác khung, (tuỳ chọn) đổi sang 9:16,
đóng chữ hook 3 giây đầu, chuẩn loudness, và tách lời từng chữ của riêng clip để làm phụ đề.

  python cat_clip.py ung_vien.json --chon 1 3 4 --ra clips/
  python cat_clip.py ung_vien.json --dat --ra clips/ --doc mo           # mọi ứng viên ĐẠT, 9:16 nền mờ
  python cat_clip.py ung_vien.json --chon 2 --ra clips/ --doc cat --tam-x 0.4 --chu live_chu.json
  --doc cat|mo     đổi sang 9:16: cắt giữa (chỉnh --tam-x 0-1) hoặc giữ cả khung trên nền mờ
                   (bám người/vật thông minh hơn: dùng skill đổi khung dọc nếu có)
  --khong-hook     bỏ chữ hook (mặc định đóng 'hook_chu' của ứng viên nếu có)
  --lufs -14       mức loudness (mặc định -14)
  --dem 0.3        thêm giây ở đầu/cuối để không cụt
Cần ffmpeg/ffprobe (libass để đóng chữ).
"""
import argparse, json, os, re, shutil, subprocess, sys


def can():
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            sys.exit("Không thấy ffmpeg/ffprobe. Hỏi người dùng rồi cài: Windows `winget install -e --id Gyan.FFmpeg` | "
                     "macOS `brew install ffmpeg` | Ubuntu `sudo apt install ffmpeg`.")


def kt(f):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                 "-of", "csv=p=0", f], text=True).strip().split(",")
    return int(o[0]), int(o[1])


def loc_duong(p):
    return os.path.abspath(p).replace("\\", "/").replace(":", "\\:")


def ghi_hook(p, chu, W, H, font):
    co = int(min(W, H) * 0.075)
    with open(p, "w", encoding="utf-8-sig") as fh:
        fh.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,{font},{co},&H00FFFFFF,&H0000D4FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{max(3, co // 11)},0,8,{int(W * 0.07)},{int(W * 0.07)},{int(H * 0.14)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:03.00,Hook,,0,0,0,,{{\\fscx125\\fscy125\\t(0,160,\\fscx100\\fscy100)\\fad(0,200)}}{chu}
""")


def chinh_loudness(f, muc):
    """loudnorm một lượt hay lệch vài LU khi clip có đoạn lặng + đoạn bùng: đo lại và bù gain (có limiter)."""
    p = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", f, "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p)
    if not m or abs(float(m[-1]) - muc) <= 0.5:
        return
    t = f + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-c:v", "copy", "-af",
                    f"volume={muc - float(m[-1]):.2f}dB,alimiter=limit=0.89:level=false", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", t], check=True)
    os.replace(t, f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ung_vien")
    ap.add_argument("--chon", nargs="*", type=int, default=[])
    ap.add_argument("--dat", action="store_true", help="lấy mọi ứng viên có dat=true sau lệnh xep")
    ap.add_argument("--ra", default="clips")
    ap.add_argument("--doc", choices=["cat", "mo"])
    ap.add_argument("--tam-x", type=float, default=0.5)
    ap.add_argument("--khong-hook", action="store_true")
    ap.add_argument("--font", default="Arial")
    ap.add_argument("--lufs", type=float, default=-14)
    ap.add_argument("--dem", type=float, default=0.3)
    ap.add_argument("--chu", help="file lời từng chữ của video gốc -> tách lời riêng cho từng clip")
    a = ap.parse_args()
    can()
    with open(a.ung_vien, encoding="utf-8") as fh:
        d = json.load(fh)
    video = d["video"]
    uv = {x["id"]: x for x in d["ung_vien"]}
    chon = [uv[i] for i in a.chon if i in uv] + ([x for x in d["ung_vien"] if x.get("dat")] if a.dat else [])
    if not chon:
        sys.exit("Chưa chọn ứng viên nào (--chon 1 3 ... hoặc --dat sau lệnh xep).")
    tu = []
    if a.chu:
        with open(a.chu, encoding="utf-8") as fh:
            tu = json.load(fh)
    os.makedirs(a.ra, exist_ok=True)
    W0, H0 = kt(video)
    goc = os.path.splitext(os.path.basename(video))[0]
    for x in chon:
        s = max(0.0, x["bat_dau"] - a.dem)
        e = min(d.get("dai_video", 1e9), x["ket_thuc"] + a.dem)
        ten = os.path.join(a.ra, f"{goc}_clip{x['id']:02d}" + ("_doc" if a.doc else ""))
        vf = []
        W, H = W0, H0
        if a.doc:
            W, H = 1080, 1920
            if a.doc == "cat":
                vf.append(f"scale=-2:{H}:flags=lanczos,crop={W}:{H}:'max(0,min(iw-{W},iw*{a.tam_x}-{W}/2))':0")
            else:
                vf.append(f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3[n];"
                          f"[b]scale={W}:-2:flags=lanczos[t];[n][t]overlay=0:(H-h)/2")
            vf.append("setsar=1")
        hook = None if a.khong_hook else x.get("hook_chu")
        if hook:
            p_ass = ten + "_hook.ass"
            ghi_hook(p_ass, hook, W, H, a.font)
            vf.append(f"subtitles='{loc_duong(p_ass)}'")
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", video, "-t", f"{e - s:.3f}"]
        if vf:
            cmd += ["-vf", ",".join(vf)]
        cmd += ["-af", f"loudnorm=I={a.lufs}:TP=-1.0:LRA=11,aresample=48000", "-c:v", "libx264", "-crf", "18",
                "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                ten + ".mp4"]
        subprocess.run(cmd, check=True)
        chinh_loudness(ten + ".mp4", a.lufs)
        if tu:
            rieng = [{"w": w["w"], "s": round(w["s"] - s, 3), "e": round(w["e"] - s, 3)} for w in tu if s <= w["s"] < e]
            with open(ten + "_chu.json", "w", encoding="utf-8") as fh:
                json.dump(rieng, fh, ensure_ascii=False)
        print(f"-> {ten}.mp4 ({e - s:.1f}s{', 9:16 ' + a.doc if a.doc else ''}{', hook: ' + hook if hook else ''})"
              f"{' + lời ' + ten + '_chu.json' if tu else ''}")


if __name__ == "__main__":
    main()
