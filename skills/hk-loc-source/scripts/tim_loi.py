#!/usr/bin/env python3
"""Lọc source theo LỜI NÓI: chép lời mọi clip trong thư mục (lưu đệm, chỉ chép 1 lần),
rồi tìm từ khoá (không phân biệt dấu/hoa thường) và in clip + mốc giây.

  python tim_loi.py D:/footage --chep --lang vi --model small      # chép lời, lưu vào D:/footage/_loi/
  python tim_loi.py D:/footage "chung kết" "đội trưởng"               # tìm (chạy được khi đã chép)
  python tim_loi.py D:/footage "chung kết" --csv ket_qua.csv --dem 1.0
Mỗi kết quả kèm câu đầy đủ và mốc vào/ra (đã nới --dem giây) để đưa thẳng vào danh sách cắt.
Chép lời cần faster-whisper (hỏi người dùng trước khi cài): python -m pip install faster-whisper
"""
import argparse, csv, json, os, sys, unicodedata

DUOI = (".mp4", ".mov", ".mkv", ".avi", ".mxf", ".m4v", ".webm", ".mts", ".wav", ".mp3", ".m4a")


def bo_dau(s):
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("thu_muc")
    ap.add_argument("tu_khoa", nargs="*")
    ap.add_argument("--chep", action="store_true")
    ap.add_argument("--lang", default="vi")
    ap.add_argument("--model", default="small")
    ap.add_argument("--dem", type=float, default=0.5, help="nới mốc vào/ra (giây)")
    ap.add_argument("--csv")
    a = ap.parse_args()
    dem_dir = os.path.join(a.thu_muc, "_loi")
    files = [os.path.join(r, f) for r, _, fs in os.walk(a.thu_muc) for f in sorted(fs)
             if f.lower().endswith(DUOI) and "_loi" not in r and "_luoi" not in r]
    if a.chep:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            sys.exit("Chưa có faster-whisper. Cài (sau khi người dùng đồng ý): python -m pip install faster-whisper")
        os.makedirs(dem_dir, exist_ok=True)
        m = WhisperModel(a.model, device="auto", compute_type="int8")
        for f in files:
            out = os.path.join(dem_dir, os.path.relpath(f, a.thu_muc).replace(os.sep, "__") + ".json")
            if os.path.exists(out):
                continue
            segs, _ = m.transcribe(f, language=a.lang, word_timestamps=True)
            cau = [{"s": round(s.start, 2), "e": round(s.end, 2), "text": s.text.strip()} for s in segs]
            with open(out, "w", encoding="utf-8") as fh:
                json.dump(cau, fh, ensure_ascii=False)
            print(f"Đã chép {os.path.relpath(f, a.thu_muc)} ({len(cau)} câu)")
    if not a.tu_khoa:
        return
    if not os.path.isdir(dem_dir):
        sys.exit("Chưa có lời đã chép. Chạy trước với --chep.")
    kq = []
    for j in sorted(os.listdir(dem_dir)):
        if not j.endswith(".json"):
            continue
        with open(os.path.join(dem_dir, j), encoding="utf-8") as fh:
            cau = json.load(fh)
        for c in cau:
            for k in a.tu_khoa:
                if bo_dau(k) in bo_dau(c["text"]):
                    kq.append({"file": j[:-5].replace("__", os.sep), "tu_khoa": k, "vao": max(0, c["s"] - a.dem),
                               "ra": c["e"] + a.dem, "cau": c["text"]})
    for r in kq:
        print(f"{r['file']}  {r['vao']:.2f}-{r['ra']:.2f}  [{r['tu_khoa']}]  {r['cau']}")
    print(f"# {len(kq)} kết quả")
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["file", "tu_khoa", "vao", "ra", "cau"]); w.writeheader(); w.writerows(kq)


if __name__ == "__main__":
    main()
