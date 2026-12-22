---
name: hk-moi-truong
description: Kiểm, cài một lần và cập nhật môi trường trên Windows, macOS, Linux: ffmpeg, Python, gói, máy dựng web; nhận biết Mac chip M, Intel. Dùng trên máy mới, khi script báo thiếu ffmpeg hay gói, khi hỏi cần cài gì, muốn cập nhật hoặc có bản mới không.
---

# Môi trường dựng video

## 1. Kiểm tra (chỉ đọc, không cài)

```
python scripts/kiem_tra_moi_truong.py          # Windows: py -X utf8 scripts\kiem_tra_moi_truong.py
python scripts/kiem_tra_moi_truong.py --json   # để Claude đọc
```
Chỉ dùng thư viện chuẩn, chạy được cả khi chưa có numpy. In: có/thiếu ffmpeg, ffprobe, Python, numpy; ffmpeg có encoder/filter nào (prores_ks, libx264/265, NVENC/QSV/AMF/VideoToolbox, loudnorm, zscale, lut3d, libass…); gói tuỳ chọn; và **lệnh cài gợi ý đúng hệ điều hành**. Mã thoát 1 khi thiếu phần bắt buộc.

Không có Python? Dùng `scripts/cai_dat_windows.ps1 -ChiKiemTra` (Windows) hoặc `bash scripts/cai_dat_unix.sh --kiem-tra`.

## 2. Cài (chỉ khi người dùng đồng ý)

Cài phần mềm là thay đổi máy của người dùng: **liệt kê thứ sẽ cài và hỏi trước**. Script cài hỏi y/n từng món và để winget/Homebrew tự hỏi điều khoản — người dùng nên tự chạy trong terminal của họ.

| Hệ | Lệnh |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File scripts\cai_dat_windows.ps1` (thêm `-TuyChon` cho gói phụ) |
| macOS / Ubuntu | `bash scripts/cai_dat_unix.sh` (thêm `--tu-chon`… xem đầu file) |

Từng lệnh lẻ nếu muốn tự làm:
- Windows: `winget install -e --id Gyan.FFmpeg` · `winget install -e --id Python.Python.3.12` · `py -m pip install --user numpy pillow`
- macOS: `brew install ffmpeg python@3.12` rồi `python3 -m venv ~/.hau-ky-video/venv && ~/.hau-ky-video/venv/bin/pip install numpy pillow`
- Ubuntu/Debian: `sudo apt install ffmpeg python3-numpy python3-pil`
- Tuỳ chọn: `pip install faster-whisper` (chép lời, phụ đề), `opencv-python` (bám mặt, vá nền), `psd-tools` (tách layer PSD), `resvg-py` (hình SVG cho motion), `rembg` (tách người cho 2.5D)

Sau khi cài trên Windows phải **mở terminal mới** để PATH cập nhật. ffmpeg nằm ngoài PATH thì đặt biến `FFMPEG_DIR` trỏ tới thư mục chứa ffmpeg.

## 5. Cập nhật bộ skill

- `cai_dat.py cap-nhat --kiem`: chỉ đọc, so bản đang dùng với bản mới nhất trên kho GitHub công khai (đọc qua web, không cần đăng nhập).
- Có bản mới → nói người dùng bản mới số mấy, hỏi một câu, đồng ý thì `cai_dat.py cap-nhat`. Cài từ GitHub: cập nhật plugin qua Claude Code. Cài từ zip: tải bản mới về, chép đè, cập nhật plugin. Sau đó `kiem` để cài gói mới nếu bản mới cần, và nói người dùng thoát Claude Code rồi mở lại.
- Không có quyền đọc kho (người nhận file zip): nhận file zip bản mới rồi `cai_dat.py cap-nhat --tu-zip <file.zip>`, hoặc giải nén, mở thư mục bằng Claude Code, gõ "cài đặt".

## 6. Cho người không chuyên

Người dùng mới thường chỉ cần nói "kiểm tra máy để làm video". Claude chạy bước 1, rồi nói bằng lời thường: máy thiếu gì, cài mất khoảng bao lâu, và **hỏi một câu** trước khi cài. Trên Windows nên để họ tự chạy lệnh cài trong cửa sổ PowerShell (winget có thể hỏi điều khoản, đó là phần của họ). Sau khi cài, chạy lại bước 1 để xác nhận.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- 3. Lưu ý: `references/3-luu-y.md`
- 4. Cài hết một lần: `references/4-cai-het-mot-lan.md`
