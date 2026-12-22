#!/usr/bin/env python3
"""Che (làm mờ / khảm / tô kín) một vùng chạy theo vật thể: biển số, mặt người, logo không được phép,
HUD lộ thông tin, chữ chưa công bố...

Vị trí vùng che cho theo mốc (giây + hộp x,y,w,h theo pixel của video gốc); giữa hai mốc nội suy thẳng.
  python che_mo.py vao.mp4 --hop hop.json --ra ra.mp4 [--kieu mo|kham|kin] [--muc 25] [--mau 000000]
  hop.json: [{"t":1.0,"x":800,"y":400,"w":220,"h":120}, {"t":2.5,"x":1100,"y":380,"w":220,"h":120}]
Nhiều vùng: gọi lại trên file ra, hoặc --hop nhiều file.
Tuỳ chọn tự bám theo (cần opencv-python — hỏi người dùng trước khi cài):
  python che_mo.py vao.mp4 --theo-doi 1.0:800,400,220,120 --den 6.0 --ghi-hop hop.json   (chỉ sinh hop.json)
Soát: script xuất ảnh lưới các khung có che (<ra>_soat_che.jpg) — mở xem không lộ khung nào.
Chỉ cần ffmpeg cho phần che.
"""
import argparse, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

if not shutil.which("ffmpeg"):
    sys.exit("Không thấy ffmpeg. Cài (hỏi người dùng trước): winget install -e --id Gyan.FFmpeg | brew install ffmpeg | sudo apt install ffmpeg")


def bieu_thuc(moc, khoa):
    """Biểu thức ffmpeg nội suy thẳng giá trị khoa theo t."""
    if len(moc) == 1:
        return str(moc[0][khoa])
    bt = str(moc[-1][khoa])
    for i in range(len(moc) - 2, -1, -1):
        a, b = moc[i], moc[i + 1]
        dt = max(b["t"] - a["t"], 1e-3)
        doan = f"({a[khoa]}+({b[khoa]}-{a[khoa]})*(t-{a['t']})/{dt:.4f})"
        bt = f"if(lt(t,{b['t']}),{doan},{bt})"
    return f"if(lt(t,{moc[0]['t']}),{moc[0][khoa]},{bt})"


def theo_doi(vao, seed, den, buoc):
    try:
        import cv2
    except ImportError:
        sys.exit("Tự bám theo cần opencv-python. Hỏi người dùng trước khi cài: pip install opencv-python")
    t0, hop = seed.split(":")
    t0 = float(t0); x, y, w, h = [int(float(v)) for v in hop.split(",")]
    cap = cv2.VideoCapture(vao)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    cap.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000)
    ok, khung = cap.read()
    if not ok:
        sys.exit("Không đọc được khung tại " + str(t0))
    tao = None
    for ten in ("TrackerCSRT_create", "TrackerKCF_create", "TrackerMIL_create"):
        for goc in (cv2, getattr(cv2, "legacy", None)):
            if goc is not None and hasattr(goc, ten):
                tao = getattr(goc, ten)
                break
        if tao:
            break
    if not tao:
        sys.exit("Bản OpenCV này không có tracker (cần opencv-contrib-python cho CSRT).")
    tr = tao()
    tr.init(khung, (x, y, w, h))
    moc = [{"t": round(t0, 3), "x": x, "y": y, "w": w, "h": h}]
    i = 0
    while True:
        ok, khung = cap.read()
        if not ok:
            break
        i += 1
        t = t0 + i / fps
        if den and t > den:
            break
        ok, b = tr.update(khung)
        if i % buoc == 0:
            if not ok:
                print(f"!! Mất dấu tại {t:.2f}s — thêm mốc tay từ đây.")
                break
            moc.append({"t": round(t, 3), "x": int(b[0]), "y": int(b[1]), "w": int(b[2]), "h": int(b[3])})
    return moc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vao"); ap.add_argument("--hop", nargs="*", default=[]); ap.add_argument("--ra")
    ap.add_argument("--kieu", choices=["mo", "kham", "kin"], default="mo")
    ap.add_argument("--muc", type=int, default=25, help="độ mờ (mo) hoặc cỡ ô khảm px (kham)")
    ap.add_argument("--mau", default="000000"); ap.add_argument("--le", type=int, default=12, help="nới hộp thêm px mỗi phía")
    ap.add_argument("--theo-doi", help="t:x,y,w,h hộp ban đầu để tự bám (cần opencv)")
    ap.add_argument("--den", type=float); ap.add_argument("--buoc", type=int, default=3, help="ghi mốc mỗi N khung")
    ap.add_argument("--ghi-hop")
    a = ap.parse_args()

    ds_moc = []
    if a.theo_doi:
        moc = theo_doi(a.vao, a.theo_doi, a.den, a.buoc)
        out = a.ghi_hop or os.path.splitext(a.vao)[0] + "_hop.json"
        with open(out, "w", encoding="utf-8") as fo:
            json.dump(moc, fo, indent=0)
        print(f"Đã ghi {len(moc)} mốc -> {out}. Soát/sửa rồi chạy lại với --hop {out} --ra ...")
        if not a.ra:
            return
        ds_moc.append(moc)
    for f in a.hop:
        with open(f, encoding="utf-8") as fh:
            ds_moc.append(sorted(json.load(fh), key=lambda m: m["t"]))
    if not ds_moc or not a.ra:
        sys.exit("Cần --hop <file.json> và --ra <file ra>.")

    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height", "-of", "csv=p=0", a.vao], text=True).strip().split(",")
    W, H = int(o[0]), int(o[1])
    fc, nhan, vien = [], "0:v", []
    for k, moc in enumerate(ds_moc):
        w = min(W, max(m["w"] for m in moc) + 2 * a.le) // 2 * 2
        h = min(H, max(m["h"] for m in moc) + 2 * a.le) // 2 * 2
        # tâm hộp nội suy -> góc trên trái của vùng che cố định w x h
        for m in moc:
            m["cx"] = m["x"] + m["w"] / 2
            m["cy"] = m["y"] + m["h"] / 2
        bx = f"max(0,min({W - w},{bieu_thuc(moc, 'cx')}-{w / 2}))"
        by = f"max(0,min({H - h},{bieu_thuc(moc, 'cy')}-{h / 2}))"
        bat, tat = moc[0]["t"], moc[-1]["t"] + (moc[-1].get("giu", 0))
        if a.kieu == "mo":
            xl = f"boxblur={a.muc}:2"
        elif a.kieu == "kham":
            o_ = max(2, a.muc)
            xl = f"scale=max(2\\,iw/{o_}):max(2\\,ih/{o_}):flags=neighbor,scale={w}:{h}:flags=neighbor"
        else:
            xl = f"drawbox=x=0:y=0:w=iw:h=ih:color=0x{a.mau}@1:t=fill"
        fc.append(f"[{nhan}]split[g{k}][c{k}];[c{k}]crop={w}:{h}:x='{bx}':y='{by}',{xl}[m{k}];"
                  f"[g{k}][m{k}]overlay=x='{bx}':y='{by}':enable='between(t,{bat},{tat})'[v{k}]")
        nhan = f"v{k}"
        vien.append(f"drawbox=x='{bx}':y='{by}':w={w}:h={h}:color=red@0.9:t=4:enable='between(t,{bat},{tat})'")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.vao, "-filter_complex", ";".join(fc), "-map", f"[{nhan}]",
                    "-map", "0:a?", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", a.ra], check=True)
    print("Đã ghi", a.ra)
    # ảnh lưới soát các khung trong khoảng che
    bat = min(m[0]["t"] for m in ds_moc); tat = max(m[-1]["t"] for m in ds_moc)
    buoc = max((tat - bat) / 11, 0.04)
    anh = os.path.splitext(a.ra)[0] + "_soat_che.jpg"
    # khung đỏ = vị trí vùng che (chỉ trên ảnh soát, không có trong video): kiểm vùng che phủ kín vật cần che
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-copyts", "-ss", f"{bat:.3f}", "-t", f"{tat - bat + 0.01:.3f}", "-i", a.ra,
                    "-vf", ",".join(vien) + f",fps=1/{buoc:.3f},scale=480:-2,tile=4x3", "-frames:v", "1", anh])
    C.ban_nho(anh)
    if os.path.exists(anh):
        print("Ảnh soát:", anh)


if __name__ == "__main__":
    main()
