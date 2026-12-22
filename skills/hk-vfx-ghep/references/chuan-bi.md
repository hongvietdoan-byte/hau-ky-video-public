# Chuẩn bị

Cần ffmpeg/ffprobe. Tự bám theo vật thể cần thêm `opencv-python`; đọc layer PSD cần `psd-tools` — **hỏi người dùng trước khi cài** (`pip install opencv-python`, `pip install psd-tools`). Đường dẫn `scripts/...` tính từ thư mục skill này. Mọi bước làm bằng script để dựng lại được khi người dùng góp ý.

**Windows — đường dẫn trong bộ lọc ffmpeg** (`lut3d=`, `subtitles=`, `ass=`, `movie=`, `drawtext=fontfile=`): dùng `/` và thoát dấu hai chấm của ổ đĩa, `lut3d='C\:/du_an/luts/a.cube'`; hoặc `cd` vào thư mục dự án rồi dùng đường dẫn tương đối (`lut3d='luts/a.cube'`). Script trong bộ này tự làm việc đó.

