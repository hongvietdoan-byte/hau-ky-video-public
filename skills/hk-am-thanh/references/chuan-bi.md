# Chuẩn bị

Cần ffmpeg/ffprobe, Python 3.9+, numpy (cho `quiet_cut.py`, tìm đỉnh SFX); soát lời cần faster-whisper. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy`; macOS `brew install ffmpeg` + pip trong venv; Ubuntu `sudo apt install ffmpeg python3-numpy`. Đường dẫn `scripts/...` tính từ thư mục skill này.

