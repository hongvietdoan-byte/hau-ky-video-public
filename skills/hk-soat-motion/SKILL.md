---
name: hk-soat-motion
description: Soát video motion trước khi giao: giật khung, tốc độ, chữ đủ thời gian đọc, cỡ chữ, vùng an toàn TikTok Reels, tương phản, chớp sáng; chấm điểm thiết kế; tờ duyệt khoanh lỗi. Dùng sau khi hk-motion dựng xong hoặc khi nhắc soát, QC motion, có giật không, chữ có bị che không.
---

# Soát motion

Cần Python 3.9+, numpy, Pillow, ffmpeg. Đường dẫn `scripts/...` tính từ thư mục skill này.

```
python scripts/soat_motion.py video.mp4 [--nen-tang doc-mxh|youtube|khong] [--ban-xem]
```
- Tự đọc `video_motion_log.json` nếu có (hk-motion ghi khi dựng) để soát chữ, vùng an toàn, tốc độ từng lớp. Video bất kỳ vẫn soát được phần giật, tốc độ, đứng hình, kỹ thuật.
- Ra: `video_soat.txt` (đọc được ngay), `video_soat.json`, tờ duyệt `video_soat.jpg` (khung giữa mỗi cảnh + khung lỗi viền đỏ, khung xanh là vùng an toàn và cột nút bấm của app dọc), `--ban-xem` thêm bản 540p nhẹ để gửi duyệt.
- Mã thoát: 0 đạt, 1 có lỗi nặng, 2 chỉ có lưu ý.

## Cách dùng kết quả

1. Claude đọc phần lệnh in ra (đủ cả trong `_soat.txt`) và xem bản nhỏ `_soat_nho.jpg`; bản lớn `_soat.jpg` để gửi người dùng.
2. **Lỗi nặng phải sửa trước khi giao**: khung trùng (giật), fps không đều, đỉnh âm sát 0 dB, chữ hiện chưa tới 60% thời gian cần đọc, chớp sáng quá 3 lần mỗi giây.
3. **Điểm thiết kế motion** (khi có nhật ký hk-motion): từ 80 là ổn. Dưới 80 thì sửa các mục `tk_` trước khi giao, trừ khi người dùng muốn đúng phong cách đó.
4. **Lưu ý**: Claude tự quyết sửa hay giữ, và nói ngắn với người dùng những cái giữ lại có chủ ý (ví dụ chớp nhanh trong trailer).
5. Sửa ở file JSON của hk-motion rồi dựng lại, soát lại đến khi không còn lỗi nặng.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Sửa nhanh theo lỗi: `references/sua-nhanh-theo-loi.md`
