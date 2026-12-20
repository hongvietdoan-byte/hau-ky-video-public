#!/usr/bin/env python3
"""Nghe lại bản mix bằng faster-whisper để soát: lời có đủ, đúng chỗ, không bị nhạc nền nuốt.

Chép lời bản mix cuối (model small/medium, int8, word_timestamps=True), so với kịch bản,
xem từng câu bắt đầu/kết thúc lúc nào. --lang đặt ngôn ngữ (vi, en, ...).

  pip install faster-whisper   (cài trên máy người dùng: phải hỏi trước)
  python soat_loi_whisper.py mix.wav [--model small] [--kich-ban kich_ban.txt]
"""
import argparse, difflib, sys



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--model", default="small")
    ap.add_argument("--lang", default="vi")
    ap.add_argument("--kich-ban")
    a = ap.parse_args()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Chưa có faster-whisper. Hỏi người dùng trước khi cài: pip install faster-whisper")
    m = WhisperModel(a.model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(a.file, language=a.lang, word_timestamps=True, vad_filter=False)
    nghe = []
    for s in segs:
        print(f"{s.start:7.2f}-{s.end:7.2f}  {s.text.strip()}")
        nghe.append(s.text.strip())
    if a.kich_ban:
        kb = open(a.kich_ban, encoding="utf-8").read().split()
        nh = " ".join(nghe).split()
        tl = difflib.SequenceMatcher(None, [w.lower() for w in kb], [w.lower() for w in nh]).ratio()
        print(f"# Khớp kịch bản: {tl*100:.1f}% (dưới ~85% thì nghe lại đoạn lệch, thường do nhạc nền lấn lời)")


if __name__ == "__main__":
    main()
