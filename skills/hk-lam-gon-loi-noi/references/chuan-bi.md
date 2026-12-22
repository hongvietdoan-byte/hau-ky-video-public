# Chuẩn bị

Cần ffmpeg/ffprobe, Python 3.9+, numpy; chép lời cần faster-whisper. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy faster-whisper`; macOS `brew install ffmpeg` + `python3 -m pip install numpy faster-whisper`; Ubuntu `sudo apt install ffmpeg python3-numpy` + pip. Lần đầu Whisper tải mô hình (~0,5 GB với `small`). Windows: `py -X utf8 scripts\lam_gon.py ...`.

