# Chữ nằm sau người

Chữ to đặt giữa khung, người đi qua phía trước chữ:
```
python scripts/tach_nen.py video.mp4 --ra video_nguoi.mp4          # cần rembg, hỏi trước khi cài
python scripts/phu_de.py burn video.mp4 video.ass --sau-nguoi video_nguoi.mp4
```
Hợp với kiểu `tung-chu-to` hoặc chữ hook vị trí `giua`/`tren`, người đứng trước nền rõ. Tách chậm (0,1–0,5 s mỗi khung trên CPU): làm cho clip ngắn hoặc chỉ đoạn hook (`--tu`, `--den`). Mô hình `u2net_human_seg` (mặc định) tách người tốt hơn `u2netp`. Xem khung kết quả: viền tóc lem hoặc chữ biến mất hẳn sau người là dấu hiệu cần đổi vị trí chữ.

