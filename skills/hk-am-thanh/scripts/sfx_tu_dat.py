#!/usr/bin/env python3
"""Tự đặt hiệu ứng âm thanh (SFX) vào video: whoosh ở điểm chuyển cảnh, hit/pop khi chữ/popup hiện, riser trước drop...
Đỉnh của SFX được canh TRÚNG mốc (không phải đầu file SFX), mỗi loại xoay vòng nhiều file để không lặp.

Thư viện SFX: một thư mục có thư mục con theo loại, vd
  sfx/whoosh/*.wav  sfx/hit/*.wav  sfx/pop/*.wav  sfx/riser/*.wav  sfx/glitch/*.wav  sfx/impact/*.wav
Mốc đặt (JSON):  [{"t": 3.20, "loai": "whoosh", "db": -6}, {"t": 7.5, "loai": "riser", "canh": "cuoi"}]
  canh: "dinh" (mặc định: đỉnh SFX trúng t) | "dau" (đầu file trúng t) | "cuoi" (riser: kết thúc trúng t)

  python sfx_tu_dat.py video.mp4 --thu-vien sfx --moc moc.json --ra video_sfx.mp4
  python sfx_tu_dat.py video.mp4 --thu-vien sfx --tu-ds ds.json --loai whoosh --ra video_sfx.mp4   # whoosh ở mọi điểm cắt
  python sfx_tu_dat.py video.mp4 --moc moc.json --ra video_sfx.mp4   # không có thư viện: tự tạo SFX bằng code (tao_sfx.py)
Thiếu --thu-vien, hoặc thư viện thiếu loại nào, thì loại đó được tạo bằng code vào <thư mục --ra>/sfx_tu_tao.
Cần ffmpeg; numpy (nếu có) để tìm đỉnh SFX, không có thì coi đỉnh ở 30% độ dài file.
"""
import argparse, glob, json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

DUOI = (".wav", ".mp3", ".aif", ".aiff", ".flac", ".ogg", ".m4a")


def can(t):
    C.can(t)


dai = C.thoi_luong


def dinh(f):
    try:
        import numpy as np
    except ImportError:
        return dai(f) * 0.3
    y = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True).stdout
    y = np.abs(np.frombuffer(y, np.float32))
    if not len(y):
        return 0.0
    k = 80  # 10 ms
    e = np.convolve(y, np.ones(k) / k, mode="same")
    return float(np.argmax(e)) / 8000


def tu_tao(loai, ra):
    """Tạo SFX bằng code cho loại còn thiếu (tao_sfx.py), ghi cạnh file ra."""
    import tao_sfx
    if loai not in tao_sfx.LOAI:
        sys.exit(f"Không có SFX loại '{loai}' trong thư viện, và loại này không tạo bằng code được. Có sẵn: {', '.join(tao_sfx.LOAI)}")
    thu = os.path.join(os.path.dirname(os.path.abspath(ra)), "sfx_tu_tao")
    f = sorted(glob.glob(os.path.join(thu, loai, "*.wav"))) or tao_sfx.tao(thu, [loai])
    print(f"Thư viện thiếu loại '{loai}': dùng SFX tạo bằng code trong {thu}")
    return f


def moc_tu_ds(p):
    with open(p, encoding="utf-8") as fh:
        ds = json.load(fh)
    t, moc = 0.0, []
    for i, d in enumerate(ds["doan"]):
        dd = (d["ra"] - d["vao"]) / float(d.get("toc", 1.0))
        if i > 0:
            dc = float(d.get("dai_chuyen", 0.3)) if d.get("chuyen", "cat") != "cat" else 0.04
            t -= dc
            moc.append(t + dc / 2)
        t += dd
    return moc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--thu-vien", help="thư mục SFX theo loại; bỏ trống = tự tạo bằng code")
    ap.add_argument("--moc"); ap.add_argument("--tu-ds"); ap.add_argument("--loai", default="whoosh")
    ap.add_argument("--db", type=float, default=-8, help="mức SFX mặc định")
    ap.add_argument("--ra", required=True)
    a = ap.parse_args()
    can("ffmpeg"); can("ffprobe")
    if a.moc:
        with open(a.moc, encoding="utf-8") as fh:
            moc = json.load(fh)
    elif a.tu_ds:
        moc = [{"t": t, "loai": a.loai} for t in moc_tu_ds(a.tu_ds)]
    else:
        sys.exit("Cần --moc hoặc --tu-ds")
    kho, dem, inp, fc, nhan = {}, {}, ["-i", a.video], [], []
    for i, m in enumerate(moc):
        loai = m["loai"]
        if loai not in kho:
            kho[loai] = sorted(f for f in glob.glob(os.path.join(a.thu_vien, loai, "*")) if f.lower().endswith(DUOI)) if a.thu_vien else []
            if not kho[loai]:
                kho[loai] = tu_tao(loai, a.ra)
        f = kho[loai][dem.get(loai, 0) % len(kho[loai])]; dem[loai] = dem.get(loai, 0) + 1
        canh = m.get("canh", "dinh")
        lech = dinh(f) if canh == "dinh" else (dai(f) if canh == "cuoi" else 0.0)
        bat = m["t"] - lech
        cat_dau = max(0.0, -bat)
        ms = int(max(0.0, bat) * 1000)
        inp += ["-i", f]
        fc.append(f"[{i+1}:a]atrim=start={cat_dau:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                  f"volume={m.get('db', a.db)}dB,adelay={ms}|{ms}[s{i}]")
        nhan.append(f"[s{i}]")
        print(f"{m['t']:7.2f}s {loai:8s} {os.path.basename(f)} (canh {canh}, lệch {lech:.2f}s)")
    if C.co_tieng(a.video):
        fc.append("[0:a]aresample=48000,aformat=channel_layouts=stereo[g]")
    else:  # video câm: lót nền im lặng đủ dài
        fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{dai(a.video):.3f}[g]")
    fc.append("[g]" + "".join(nhan) + f"amix=inputs={len(nhan)+1}:normalize=0:duration=first[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(fc), "-map", "0:v?", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac" if a.ra.lower().endswith((".mp4", ".m4v")) else "pcm_s24le", "-b:a", "256k", a.ra], check=True)
    print("Đã ghi", a.ra, "— nhớ đo lại loudness sau khi thêm SFX.")


if __name__ == "__main__":
    main()
