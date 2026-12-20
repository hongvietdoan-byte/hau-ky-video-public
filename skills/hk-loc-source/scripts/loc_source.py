#!/usr/bin/env python3
"""Quét một thư mục footage, chấm điểm từng clip và đánh dấu clip nên loại:
hỏng (không đọc được), quá ngắn, tối, mờ/nhòe, im lặng, trùng nhau (hình gần giống clip khác).
Tuỳ chọn: tìm điểm chuyển cảnh, lưu ảnh lưới từng clip để Claude xem nội dung hình.

  python loc_source.py D:/footage                       # ra bang_source.csv trong thư mục đó
  python loc_source.py D:/footage --anh --canh 0.35     # + ảnh lưới + mốc chuyển cảnh
  python loc_source.py D:/footage --ra ket_qua.csv --toi 40 --mo 60 --ngan 1.0
Cần ffmpeg/ffprobe và numpy. KHÔNG xoá/di chuyển file nào — chỉ ghi bảng.
"""
import argparse, csv, json, os, shutil, subprocess, sys

try:
    import numpy as np
except ImportError:
    sys.exit("Thiếu numpy. Cài (sau khi người dùng đồng ý): python -m pip install numpy")

DUOI = (".mp4", ".mov", ".mkv", ".avi", ".mxf", ".m4v", ".webm", ".mts", ".ts", ".wmv", ".flv")
W, H = 160, 90


def can(t):
    if not shutil.which(t):
        sys.exit(f"Không thấy {t} (Windows: winget install -e --id Gyan.FFmpeg | macOS: brew install ffmpeg).")


def probe(f):
    try:
        d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration", "-of", "json", f],
            stderr=subprocess.STDOUT, timeout=60))
    except Exception:
        return None
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        return None
    n, m = (v.get("r_frame_rate") or "0/1").split("/")
    return {"dai": float(d.get("format", {}).get("duration") or 0), "w": v.get("width"), "h": v.get("height"),
            "fps": round(float(n) / float(m), 3) if float(m) else 0, "codec": v.get("codec_name"),
            "tieng": any(s.get("codec_type") == "audio" for s in d["streams"])}


def lay_khung(f, dai, so):
    """Lấy `so` khung xám 160x90 rải đều cả clip."""
    buoc = max(dai / (so + 1), 0.04)
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps=1/{buoc:.4f},scale={W}:{H},format=gray",
                        "-frames:v", str(so), "-f", "rawvideo", "-"], capture_output=True, timeout=600)
    if p.returncode != 0 or not p.stdout:
        return None, p.stderr.decode("utf-8", "replace")[-200:]
    a = np.frombuffer(p.stdout, np.uint8)
    n = len(a) // (W * H)
    return a[: n * W * H].reshape(n, H, W).astype(np.float32), ""


def do_net(k):
    """Phương sai Laplacian: thấp = mờ/nhòe."""
    lap = -4 * k[1:-1, 1:-1] + k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:]
    return float(lap.var())


def dhash(k):
    nho = k[::10, ::10]  # lưới 9x16
    return (nho[:, 1:] > nho[:, :-1]).flatten()


def am_luong(f):
    p = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", f, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    for l in p.stderr.splitlines():
        if "mean_volume" in l:
            return float(l.split(":")[1].split()[0])
    return None


def chuyen_canh(f, nguong):
    p = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", f, "-vf", f"select='gt(scene,{nguong})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200)
    moc = []
    for l in p.stderr.splitlines():
        if "pts_time:" in l:
            moc.append(round(float(l.split("pts_time:")[1].split()[0]), 2))
    return moc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("thu_muc")
    ap.add_argument("--ra")
    ap.add_argument("--khung", type=int, default=12, help="số khung lấy mẫu mỗi clip")
    ap.add_argument("--toi", type=float, default=35, help="độ sáng trung bình dưới ngưỡng (0-255) = tối")
    ap.add_argument("--mo", type=float, default=40, help="độ nét dưới ngưỡng = mờ")
    ap.add_argument("--mo-tuong-doi", type=float, default=0.3, help="độ nét dưới tỉ lệ này x trung vị cả lô = mờ hơn hẳn")
    ap.add_argument("--ngan", type=float, default=0.8, help="ngắn hơn (giây) = quá ngắn")
    ap.add_argument("--im", type=float, default=-55, help="âm lượng TB dưới (dBFS) = im lặng")
    ap.add_argument("--trung", type=int, default=10, help="khác nhau <= N bit dHash = trùng")
    ap.add_argument("--canh", type=float, help="ngưỡng chuyển cảnh 0-1 (vd 0.35); bỏ trống = không dò")
    ap.add_argument("--anh", action="store_true", help="lưu ảnh lưới mỗi clip vào _luoi/")
    a = ap.parse_args()
    can("ffmpeg"); can("ffprobe")
    files = [os.path.join(r, f) for r, _, fs in os.walk(a.thu_muc) for f in sorted(fs)
             if f.lower().endswith(DUOI) and "_luoi" not in r]
    print(f"Tìm thấy {len(files)} clip.")
    hang, hashes = [], []
    for i, f in enumerate(files, 1):
        rel = os.path.relpath(f, a.thu_muc)
        r = {"file": rel, "loai": ""}
        info = probe(f)
        ly_do = []
        if not info:
            r.update(loai="LOẠI", ly_do="hỏng/không đọc được")
            hang.append(r); hashes.append(None); continue
        r.update(info)
        k, loi = lay_khung(f, info["dai"], a.khung)
        if k is None or len(k) == 0:
            r.update(loai="LOẠI", ly_do="giải mã lỗi: " + loi.strip().replace("\n", " "))
            hang.append(r); hashes.append(None); continue
        sang = float(k.mean()); net = float(np.median([do_net(x) for x in k]))
        r["do_sang"] = round(sang, 1); r["do_net"] = round(net, 1)
        r["am_luong_db"] = am_luong(f) if info["tieng"] else None
        if info["dai"] < a.ngan: ly_do.append("quá ngắn")
        if sang < a.toi: ly_do.append("tối")
        if net < a.mo: ly_do.append("mờ")
        if info["tieng"] and r["am_luong_db"] is not None and r["am_luong_db"] < a.im: ly_do.append("im lặng")
        if not info["tieng"]: ly_do.append("không có tiếng")
        hb = np.stack([dhash(x) for x in k]).mean(axis=0) > 0.5
        # hình phẳng (màn đen, màu trơn) cho dHash gần như toàn 0 -> không dùng để so trùng
        hashes.append(hb if 10 <= int(hb.sum()) <= hb.size - 10 else None)
        if a.canh is not None:
            m = chuyen_canh(f, a.canh); r["so_canh"] = len(m) + 1; r["moc_canh"] = " ".join(map(str, m))
        if a.anh:
            od = os.path.join(a.thu_muc, "_luoi"); os.makedirs(od, exist_ok=True)
            buoc = max(info["dai"] / 13, 0.04)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"fps=1/{buoc:.4f},scale=320:-2,tile=4x3",
                            "-frames:v", "1", os.path.join(od, rel.replace(os.sep, "__") + ".jpg")])
        r["_ly_do"] = ly_do
        hang.append(r)
        print(f"[{i}/{len(files)}] đã quét {rel}")
    # mờ tương đối: độ nét tuyệt đối phụ thuộc loại hình (game, phim, hoạt hình) -> so thêm với cả lô
    net_lo = [r["do_net"] for r in hang if r.get("do_net") is not None]
    if len(net_lo) >= 3:
        trung_vi = float(np.median(net_lo))
        for r in hang:
            if r.get("do_net") is not None and "mờ" not in r["_ly_do"] and r["do_net"] < a.mo_tuong_doi * trung_vi:
                r["_ly_do"].append(f"mờ hơn hẳn các clip khác ({r['do_net']:.0f} so với trung vị {trung_vi:.0f})")
    # trùng: so dHash từng cặp; clip kém hơn (mờ hơn, rồi ngắn hơn) bị đánh dấu
    for i in range(len(hang)):
        if hashes[i] is None: continue
        for j in range(i):
            if hashes[j] is None: continue
            if int((hashes[i] != hashes[j]).sum()) <= a.trung and abs(hang[i]["dai"] - hang[j]["dai"]) < max(1.0, 0.1 * hang[j]["dai"]):
                kem, tot = (i, j) if (hang[i]["do_net"], hang[i]["dai"]) <= (hang[j]["do_net"], hang[j]["dai"]) else (j, i)
                if not any(x.startswith("trùng với") for x in hang[kem]["_ly_do"]):
                    hang[kem]["_ly_do"].append("trùng với " + hang[tot]["file"])
                break
    for r in hang:
        if "_ly_do" in r:
            ly = r.pop("_ly_do")
            r["ly_do"] = ", ".join(ly)
            r["loai"] = "XEM LẠI" if [x for x in ly if x != "không có tiếng"] else "GIỮ"
    for i, r in enumerate(hang, 1):
        print(f"[{i}] {r['file']}: {r['loai']}" + (f" ({r['ly_do']})" if r.get("ly_do") else ""))
    ra = a.ra or os.path.join(a.thu_muc, "bang_source.csv")
    cot = ["loai", "ly_do", "file", "dai", "w", "h", "fps", "codec", "tieng", "do_sang", "do_net", "am_luong_db", "so_canh", "moc_canh"]
    with open(ra, "w", newline="", encoding="utf-8-sig") as fh:   # utf-8-sig để Excel đọc đúng tiếng Việt
        wr = csv.DictWriter(fh, fieldnames=cot, extrasaction="ignore"); wr.writeheader(); wr.writerows(hang)
    dem = {}
    for r in hang: dem[r["loai"]] = dem.get(r["loai"], 0) + 1
    print("Kết quả:", dem, "->", ra)


if __name__ == "__main__":
    main()
