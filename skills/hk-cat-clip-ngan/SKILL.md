---
name: hk-cat-clip-ngan
description: Cắt clip ngắn MXH từ video dài (live, gameplay, podcast): tìm đoạn hay theo tiếng, chuyển động, sự kiện màn hình, lời; chấm hook; cắt kèm chữ hook, đổi 9:16. Dùng khi nói cắt clip ngắn, highlight, pha hay, clip TikTok Shorts từ live, tìm đoạn viral.
---

# Cắt clip ngắn từ video dài

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

## Quy trình

1. **Hỏi nhanh** (nếu chưa rõ): clip dài bao nhiêu (mặc định 15–60 s), bao nhiêu clip, ngang hay dọc, video có kill feed/bảng điểm ở góc nào không.
2. **Tìm ứng viên**
   ```
   python scripts/tim_doan_hay.py tim live.mp4 --ra du_an/ung_vien.json --chu live_chu.json --dai 15-45 --so 10
   ```
   - Gameplay/trận đấu: thêm `--vung-su-kien x,y,w,h` (tỉ lệ 0–1 hoặc pixel) đúng ô kill feed/thông báo. Lấy toạ độ: xuất một khung (`ffmpeg -ss 600 -i live.mp4 -frames:v 1 khung.png`), Claude xem ảnh và đọc vị trí ô. Nhiều sự kiện dồn trong vài giây = pha nhiều mạng.
   - `--kieu noi-chuyen` cho podcast/vlog (lời nói nặng ký hơn), `--kieu gameplay` cho game (tiếng nổ/hét + sự kiện). Mặc định tự đoán theo mật độ lời.
   - Ranh giới: có lời thì đầu clip là đầu câu, cuối clip là hết câu; không lời thì bám chỗ lặng. Không bao giờ cắt giữa chữ.
3. **Claude chấm** từng ứng viên: đọc `loi` + `loi_3s_dau`, xem `anh` (4 khung: đầu, 1/3, đỉnh, cuối). Điền `diem_claude` thang 0–10:
   | Tiêu chí | Trọng số | Hỏi |
   |---|---|---|
   | `hook` | 0,30 | 3 giây đầu có khiến người ta dừng lướt không? |
   | `tron_y` | 0,25 | Xem riêng clip này có hiểu không, không cần bối cảnh? |
   | `cam_xuc` | 0,20 | Có cao trào, bất ngờ, hài, căng không? |
   | `gia_tri` | 0,15 | Có thông tin, mẹo, khoảnh khắc đáng chia sẻ không? |
   | `ket` | 0,10 | Kết có đã không, hay bị cụt/lửng? |
   Viết `hook_chu`: chữ hook ngắn (≤ 7 chữ) đúng nội dung, không câu kéo sai sự thật. Có thể chỉnh `bat_dau`/`ket_thuc` nếu thấy mở hoặc kết chưa đẹp (giữ ở ranh giới câu).
4. **Xếp hạng**: `python scripts/tim_doan_hay.py xep du_an/ung_vien.json` (điểm cuối = 60% điểm Claude + 40% tín hiệu khi có lời; 50/50 khi không lời; ĐẠT từ 60).
5. **Báo người dùng** danh sách ngắn: mốc giờ, độ dài, một câu vì sao hay, chữ hook đề xuất. Họ chọn, hoặc lấy hết các clip ĐẠT.
6. **Cắt**
   ```
   python scripts/cat_clip.py du_an/ung_vien.json --chon 1 3 4 --ra du_an/clips --doc mo --chu live_chu.json
   python scripts/cat_clip.py du_an/ung_vien.json --dat --ra du_an/clips --doc cat --tam-x 0.45
   ```
   Mỗi clip: `.mp4` (-14 LUFS, chữ hook 3 s đầu) + `_chu.json` lời riêng của clip (mốc đã dời về 0) để làm phụ đề. `--doc cat` cắt giữa theo `--tam-x`; `--doc mo` giữ cả khung trên nền mờ. Muốn khung bám người/vật hoặc chia đôi gameplay + facecam: dùng skill đổi khung dọc nếu có.
7. Phụ đề, SFX, màu: làm tiếp bằng các skill tương ứng nếu có. Trước khi giao, xem lại 1–2 khung đầu mỗi clip.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Ghi chú: `references/ghi-chu.md`
