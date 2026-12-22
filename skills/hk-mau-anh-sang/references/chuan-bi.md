# Chuẩn bị

Cần ffmpeg/ffprobe; `khop_mau.py` cần thêm numpy. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài (Windows `winget install -e --id Gyan.FFmpeg`, `py -m pip install --user numpy`; macOS `brew install ffmpeg`; Ubuntu `sudo apt install ffmpeg python3-numpy`). Đường dẫn `scripts/...` tính từ thư mục skill này.

**Windows — đường dẫn trong bộ lọc ffmpeg** (`lut3d=`, `subtitles=`, `ass=`, `movie=`, `drawtext=fontfile=`): dùng `/` và thoát dấu hai chấm của ổ đĩa, `lut3d='C\:/du_an/luts/a.cube'`; hoặc `cd` vào thư mục dự án rồi dùng đường dẫn tương đối (`lut3d='luts/a.cube'`). Script trong bộ này tự làm việc đó.

