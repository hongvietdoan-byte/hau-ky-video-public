# Chuẩn bị

Cần ffmpeg/ffprobe, Python 3.9+, numpy. Bám mặt cần thêm `opencv-python-headless` (4.5.4 trở lên); mô hình dò mặt YuNet đã có sẵn trong `models/` (giấy phép MIT), không phải tải gì. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy opencv-python-headless`; macOS `brew install ffmpeg` + `python3 -m pip install numpy opencv-python-headless`; Ubuntu `sudo apt install ffmpeg python3-numpy` + `python3 -m pip install --user opencv-python-headless`. Không có opencv thì chế độ bám mặt tự chuyển sang bám chuyển động. Windows: `py -X utf8 scripts\doi_khung.py ...`.

