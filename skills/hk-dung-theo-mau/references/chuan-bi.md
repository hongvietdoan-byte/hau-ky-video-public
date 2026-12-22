# Chuẩn bị

Cần ffmpeg/ffprobe (có libass để đóng chữ), Python 3.9+, numpy. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy`; macOS `brew install ffmpeg` + `python3 -m pip install numpy`; Ubuntu `sudo apt install ffmpeg python3-numpy`. Windows: chạy `py -X utf8 scripts\...` để in tiếng Việt đúng. Đường dẫn `scripts/...` tính từ thư mục skill này.

Clip mẫu: người dùng tự tải về máy (file .mp4). Không tự tải từ nền tảng thay họ. Clip mẫu càng gốc (không quay màn hình, không chèn khung) thì đọc càng đúng.

