---
name: hk-kich-ban
description: Biến kịch bản có sẵn thành storyboard có thời lượng cho video motion hoặc video dựng từ ảnh: chia cảnh, tách lời đọc, chữ trên màn hình và mô tả hình; ước thời lượng theo tốc độ đọc tiếng Việt; khớp ranh giới cảnh theo giọng đọc thật (theo chữ chép từng từ, hoặc theo khoảng lặng khi chưa có chữ chép) và theo nhịp nhạc (dò BPM, đặt chuyển cảnh trúng beat). Dùng khi người dùng đưa kịch bản, script, lời thoại, dàn ý video, muốn làm video từ kịch bản, storyboard, phân cảnh, chia cảnh theo voice, khớp cảnh theo nhạc.
---

# Kịch bản sang storyboard

Cần Python 3.9+; `khop-giong`/`khop-nhac` cần thêm numpy và ffmpeg. Không cần mạng. Đường dẫn `scripts/...` tính từ thư mục skill này.

## Quy trình

1. **Đọc kịch bản, hỏi tối thiểu.** Chỉ hỏi khi thiếu thứ đổi hẳn kết quả: khung (dọc 9:16 cho TikTok/Reels/Shorts, ngang 16:9 cho YouTube), có giọng đọc/nhạc chưa. Còn lại Claude tự chọn và nói ra.
2. **Tách cảnh**: `python scripts/storyboard.py tach kich_ban.txt --ra sb.json --ti-le 9:16`
   - Đoạn cách dòng trống = 1 cảnh; hoặc dòng `# ...`, `Cảnh 3`, `[3]`. Trong cảnh có thể ghi `Lời:`, `Chữ:`, `Hình:`.
   - Thời lượng ước theo `--toc-do` (âm tiết/giây; giọng Việt vừa 3,2, nhanh 4). Cảnh đọc quá `--toi-da` 7 giây tự chia theo câu, rồi theo dấu phẩy.
3. **Claude điền storyboard** (sửa thẳng `sb.json`), mỗi cảnh:
   - `chu`: chữ trên màn hình, **ngắn** (3 đến 7 từ), là ý chính của lời, không chép nguyên lời.
   - `tu_khoa`: 1 đến 2 từ cần tô màu.
   - `hinh`: mô tả hình cụ thể (chủ thể, bối cảnh, góc máy, màu chủ đạo) đủ để tìm hoặc vẽ.
   - `nguon`: `tim` (ảnh có giấy phép), `ve` (Claude vẽ SVG), `ai` (tạo ảnh AI, trả phí), `co-san` (ảnh/clip người dùng đưa), `nen` (chỉ nền + chữ).
   - Sau khi có hình (skill hk-hinh-anh): `file_hinh`, và `file_lop_truoc` nếu đã tách lớp 2.5D.
4. **Khớp với giọng đọc** (nếu có file giọng):
   - Tốt nhất: chép lời từng từ trước (skill hk-phu-de `phu_de.py chep`, hoặc faster-whisper) rồi
     `python scripts/storyboard.py khop-giong sb.json --giong giong.wav --chu giong_chu.json`
   - Chưa có chữ chép: `khop-giong sb.json --giong giong.wav` chia theo khoảng lặng gần điểm mong đợi. Báo người dùng là ước lượng.
5. **Khớp nhạc** (nếu có): `python scripts/storyboard.py khop-nhac sb.json --nhac nhac.mp3 --moi 2`. Không có giọng: chuyển cảnh đặt đúng beat. Có giọng: chỉ kéo nhẹ (tối đa 0,25 giây) để không lệch lời. Ghi `nhip` vào storyboard cho hk-motion.
6. **Xem lại**: `python scripts/storyboard.py xem sb.json`. Bảng báo cảnh lời quá dày (trên 4,5 âm tiết/giây) hoặc cảnh quá dài (trên 7 giây). Sửa rồi mới sang dựng.
7. **Dựng**: skill hk-motion `motion.py tu-storyboard sb.json --mau <mẫu> --ra canh.json`.

## Gợi ý cho kịch bản video ngắn

- 3 giây đầu là câu móc: câu hỏi, con số, điều bất ngờ. Chữ cảnh 1 to nhất video.
- Mỗi cảnh một ý. Cảnh dài nên có 2 hình hoặc camera chuyển động rõ.
- Video 15 đến 45 giây cho Shorts/Reels/TikTok; cảnh 2 đến 5 giây.
- Câu kết kêu gọi hành động (theo dõi, bình luận) đặt trong cảnh riêng, 2 đến 3 giây.
- Chưa có giọng đọc: video chữ + nhạc vẫn ổn; dùng `--toc-do 2.6` để chữ đủ lâu cho người đọc.
