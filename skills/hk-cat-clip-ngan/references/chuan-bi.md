# Chuẩn bị

Cần ffmpeg/ffprobe (có libass để đóng chữ), Python 3.9+, numpy. Có lời thoại thì nên có file lời từng chữ (Whisper, vd từ skill phụ đề; hoặc `faster-whisper` trực tiếp). Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy faster-whisper`; macOS `brew install ffmpeg` + `python3 -m pip install numpy faster-whisper`; Ubuntu `sudo apt install ffmpeg python3-numpy`. Windows: `py -X utf8 scripts\...`. Đường dẫn `scripts/...` tính từ thư mục skill này.

Không có skill phụ đề mà cần lời: chép lời từng chữ bằng faster-whisper rồi ghi `[{"w": chữ, "s": giây_bắt_đầu, "e": giây_kết_thúc}, ...]`:
```python
from faster_whisper import WhisperModel
m = WhisperModel("small", device="auto", compute_type="int8")
segs, _ = m.transcribe("live.mp4", language="vi", word_timestamps=True)
tu = [{"w": w.word.strip(), "s": w.start, "e": w.end} for s in segs for w in s.words]
```

