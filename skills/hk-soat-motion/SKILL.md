---
name: hk-soat-motion
description: Soát video motion trước khi giao: giật khung, khung lạc ở chỗ chuyển cảnh, tốc độ, chữ đủ thời gian đọc, cỡ chữ, vùng an toàn TikTok Reels, tương phản, chớp sáng; tờ duyệt khoanh lỗi. Dùng sau khi hk-motion dựng xong hoặc khi nhắc soát, QC motion, có giật không, chữ bị che không.
---

# Soát motion

Cần Python 3.9+, numpy, Pillow, ffmpeg. Đường dẫn `scripts/...` tính từ thư mục skill này.

```
python scripts/soat_motion.py video.mp4 [--nen-tang doc-mxh|youtube|khong] [--ban-xem]
```
- Tự đọc `video_motion_log.json` nếu có (hk-motion ghi khi dựng) để soát chữ, vùng an toàn, tốc độ từng lớp, **chữ tràn mép khung** (lỗi nặng) và **chữ đè lên chữ khác** (đè quá 40% là lỗi nặng; bản nhân của cùng một chữ như bóng, chữ vang thì bỏ qua). Video bất kỳ vẫn soát được phần giật, tốc độ, đứng hình, **hình đóng băng giữa video** (đứng im tuyệt đối quá 1,5 giây, thường là cảnh bị kẹt khi dựng), kỹ thuật.
- Ra: `video_soat.txt` (đọc được ngay), `video_soat.json`, tờ duyệt `video_soat.jpg` (khung giữa mỗi cảnh + khung lỗi viền đỏ, khung xanh là vùng an toàn và cột nút bấm của app dọc), `--ban-xem` thêm bản 540p nhẹ để gửi duyệt.
- Mã thoát: 0 đạt, 1 có lỗi nặng, 2 chỉ có lưu ý.

## Soát kỹ từng chỗ chuyển cảnh

```
python scripts/soat_chuyen.py video.mp4 [--spec canh.json|ds.json] [--moc 3.2,7.5]
```
Đọc từng khung quanh mỗi chỗ chuyển (từ file cảnh, mốc nhập tay, hoặc tự dò chỗ cắt) và bắt: khung lạc (sót khung cảnh cũ, nháy: lỗi nặng), khựng, giật giữa lúc chuyển, cắt lệch mốc, khung đen hoặc trắng không chủ ý. Ra tờ `video_chuyen.jpg` (mỗi chỗ chuyển một hàng, khung lỗi viền đỏ) và `video_chuyen.json`. Chạy sau `soat_motion.py` cho mọi bản có chuyển cảnh, cả bản cắt ghép.

## Cách dùng kết quả

1. Claude đọc phần lệnh in ra (đủ cả trong `_soat.txt`) và xem bản nhỏ `_soat_nho.jpg`; bản lớn `_soat.jpg` để gửi người dùng.
2. **Lỗi nặng phải sửa trước khi giao**: khung trùng (giật), fps không đều, chữ tràn mép, chữ đè chữ, đỉnh âm sát 0 dB, chữ hiện chưa tới 60% thời gian cần đọc, chớp sáng quá 3 lần mỗi giây.
3. **Điểm thiết kế motion** (khi có nhật ký hk-motion): từ 80 là ổn. Dưới 80 thì sửa các mục `tk_` trước khi giao, trừ khi người dùng muốn đúng phong cách đó.
4. **Lưu ý**: Claude tự quyết sửa hay giữ, và nói ngắn với người dùng những cái giữ lại có chủ ý (ví dụ chớp nhanh trong trailer).
5. Sửa ở file JSON của hk-motion rồi dựng lại, soát lại đến khi không còn lỗi nặng.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Sửa nhanh theo lỗi: `references/sua-nhanh-theo-loi.md`
