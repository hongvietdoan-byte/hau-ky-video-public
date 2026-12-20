#!/usr/bin/env bash
# cai_dat_unix.sh - Cài những gì còn thiếu cho bộ skill hậu kỳ video trên macOS (Homebrew) hoặc Ubuntu/Debian (apt).
# Script HỎI trước mỗi lần cài. Chạy trong terminal của BẠN:
#   bash cai_dat_unix.sh              # kiểm tra + hỏi cài
#   bash cai_dat_unix.sh --kiem-tra   # chỉ kiểm tra
#   bash cai_dat_unix.sh --tuy-chon   # hỏi cả gói tuỳ chọn
# Python trên macOS (Homebrew) không cho pip cài thẳng (PEP 668) -> dùng môi trường riêng ~/.hau-ky-video/venv.
set -u
KT=0; TC=0
for a in "$@"; do case "$a" in --kiem-tra) KT=1;; --tuy-chon) TC=1;; esac; done
co() { command -v "$1" >/dev/null 2>&1; }
hoi() { read -r -p "$1 (y/n) " t; [ "$t" = "y" ] || [ "$t" = "Y" ]; }
VENV="$HOME/.hau-ky-video/venv"
PY=python3; [ -x "$VENV/bin/python" ] && PY="$VENV/bin/python"

ff=0; co ffmpeg && co ffprobe && ff=1
py=0; co python3 && python3 -c 'import sys;sys.exit(0 if sys.version_info>=(3,9) else 1)' && py=1
np=0; [ $py = 1 ] && "$PY" -c 'import numpy, PIL' 2>/dev/null && np=1
echo "ffmpeg: $ff   python>=3.9: $py   numpy: $np   (python dùng: $PY)"
[ $KT = 1 ] && { [ $ff$py$np = 111 ] && exit 0 || exit 1; }

OS=$(uname -s)
if [ "$OS" = "Darwin" ]; then
  if ! co brew; then
    echo "Chưa có Homebrew. Cài theo hướng dẫn ở https://brew.sh rồi chạy lại script này."; exit 1
  fi
  [ $ff = 0 ] && hoi "Cài ffmpeg bằng Homebrew?" && brew install ffmpeg
  [ $py = 0 ] && hoi "Cài Python 3.12 bằng Homebrew?" && brew install python@3.12 && py=1
elif co apt-get; then
  [ $ff = 0 ] && hoi "Cài ffmpeg bằng apt (cần sudo)?" && sudo apt-get update && sudo apt-get install -y ffmpeg
  [ $py = 0 ] && hoi "Cài python3 + venv bằng apt (cần sudo)?" && sudo apt-get install -y python3 python3-venv python3-pip && py=1
else
  echo "Không nhận ra trình quản lý gói. Cài ffmpeg và Python 3.9+ bằng cách của hệ điều hành bạn."; exit 1
fi

if [ $py = 1 ] && [ $np = 0 ] && hoi "Tạo môi trường riêng $VENV và cài numpy?"; then
  python3 -m venv "$VENV" && "$VENV/bin/python" -m pip install -q --upgrade pip numpy pillow && PY="$VENV/bin/python"
fi
if [ $TC = 1 ] && [ -x "$VENV/bin/python" ]; then
  hoi "Cài faster-whisper (soát lời)?" && "$VENV/bin/python" -m pip install faster-whisper
  hoi "Cài opencv-python (che mờ bám vật, ổn định)?" && "$VENV/bin/python" -m pip install opencv-python
  hoi "Cài psd-tools (tách layer PSD)?" && "$VENV/bin/python" -m pip install psd-tools
fi
echo
echo "Xong. Chạy script của bộ skill bằng: $PY <script.py>"
echo "Kiểm tra lại: $PY kiem_tra_moi_truong.py"
