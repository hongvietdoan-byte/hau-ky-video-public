# Chuẩn bị

Cần ffmpeg (có libass — bản full của gyan.dev/Homebrew/apt đều có), Python 3.9+; chép lời cần faster-whisper. Kiểm: `ffmpeg -filters | findstr ass` (Windows) / `grep ass`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user faster-whisper`; macOS `brew install ffmpeg` + pip trong venv; Ubuntu `sudo apt install ffmpeg` + pip. Lần đầu chạy Whisper sẽ tải mô hình (~0,5 GB với `small`). Đường dẫn `scripts/...` tính từ thư mục skill này. Windows: `py -X utf8 scripts\phu_de.py ...`.

Font: các kiểu dùng Be Vietnam Pro (miễn phí, đủ dấu tiếng Việt). Khi burn, script tự dùng bộ font Việt hoá đi kèm skill hk-motion (`hk-motion/assets/fonts`, 31 họ font giấy phép OFL), không cần cài font vào máy. Font tĩnh dùng được trong phụ đề: Be Vietnam Pro, Barlow, Kanit, Chakra Petch, Charm, Anton, Bungee, Paytone One, Pacifico, Patrick Hand, Lobster, Sriracha, Itim (gọi `"Kanit Black"`, `"Anton"`...). Font riêng: `--thu-muc-font thu_muc`.

