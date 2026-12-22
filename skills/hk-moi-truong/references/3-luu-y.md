# 3. Lưu ý

- macOS/Linux: nếu có `~/.hau-ky-video/venv` (do bộ cài tạo), chạy script của mọi skill bằng `~/.hau-ky-video/venv/bin/python`.

- Bản ffmpeg "essentials" thiếu vài filter (zscale…); bản "full" của gyan.dev, Homebrew và apt có đủ.
- Có GPU NVIDIA: dùng `h264_nvenc`/`hevc_nvenc` cho bản nháp nhanh; bản giao vẫn nên `libx264 -preset slow` cho chất lượng ổn định.
- Windows: chạy script Python bằng `py -X utf8` để tên file tiếng Việt không lỗi.
- Ghi kết quả kiểm tra vào ghi chú dự án để phiên sau không phải kiểm lại.
- Font tiếng Việt: không cần cài vào máy. Skill hk-motion mang sẵn 41 họ font giấy phép SIL OFL (đủ dấu); hk-phu-de tự dùng thư mục font đó khi đóng phụ đề.

