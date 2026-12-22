# Chuyển cảnh có alpha

- Dựng chuyển cảnh thành ProRes 4444 có alpha, phần cuối **trong suốt đủ lâu** (≥ 1 s) để cảnh sau lộ ra. Soát và nối đuôi: skill hk-xuat-file-qc (`soat_alpha.py`, `them_duoi_trong_suot.py`).
- Ghép thử lên nền màu để soát:
  ```
  ffmpeg -f lavfi -i color=0x00c000:s=1920x1080:r=30 -i chuyen_canh.mov -filter_complex "[0][1]overlay=format=auto:shortest=1" thu.mp4
  ```
- Chuyển cảnh đơn giản giữa hai đoạn (mờ, đen, trượt, zoom): skill hk-cat-ghep (`xfade`).

