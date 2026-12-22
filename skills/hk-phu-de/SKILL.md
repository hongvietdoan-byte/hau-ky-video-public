---
name: hk-phu-de
description: Phụ đề: chép lời Whisper có mốc từng chữ, sửa chính tả theo dòng, chia dòng tiếng Việt không tách từ ghép, SRT, ASS, 10 kiểu trend, emoji, chữ sau người, burn. Dùng khi nhắc phụ đề, sub, caption, SRT, karaoke, burn sub, hoặc video có lời.
---

# Phụ đề

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

## Quy trình

1. **Chép lời** (tạo `<ten>_chu.json`, mỗi chữ có mốc):
   ```
   python scripts/phu_de.py chep video.mp4 --lang vi --model small --mau nay-vang
   ```
   Tiếng ồn/nhạc lớn: `--model medium`, hoặc chép từ stem voice nếu có.
2. **Sửa chính tả**: tên riêng, thuật ngữ, từ lóng game (Whisper hay sai những từ này). Hỏi người dùng danh sách tên riêng nếu chưa có. **Không mở thẳng `_chu.json`** (mốc từng chữ, rất dài); đọc theo câu và sửa theo dòng:
   `python scripts/loi_chep.py van video_chu.json` (mỗi câu một dòng có số; `--tim "từ"`, `--tu 40 --den 80`), rồi `python scripts/loi_chep.py sua video_chu.json --thay "the gioi mo=>Thế Giới Mở"` (sửa mọi chỗ) hoặc `--dong 12 "câu đúng"`. Dùng cho cả `_chu.json` của hk-lam-gon-loi-noi và hk-cat-clip-ngan.
3. **Chọn kiểu** (`python scripts/phu_de.py kieu` liệt kê). Người dùng gửi clip mẫu thì Claude xem vài khung có chữ của mẫu rồi chọn kiểu gần nhất, chỉnh màu/font qua `--kieu`.
4. **Dựng lại phụ đề** từ file đã sửa (không chép lại):
   ```
   python scripts/phu_de.py dung video_chu.json --video video.mp4 --mau hop-mau --tu-ghep "Thế Giới Mở,Mùa Giải Mới" --tu-khoa "100 triệu,miễn phí" --emoji
   ```
   Ra `.srt`, `.ass`, `_cau.json` (danh sách dòng + emoji). Khung dọc/ngang tự nhận theo video.
5. **Emoji** (nếu dùng `--emoji`): Claude đọc `_cau.json`, giữ emoji hợp nghĩa, bỏ cái gượng, thêm ở dòng đáng nhấn. Ít thôi: khoảng 1 emoji mỗi 3–5 dòng. Ghi emoji dạng ký tự (🔥) hoặc mã hex (1f525).
6. **Burn**:
   ```
   python scripts/phu_de.py burn video.mp4 video.ass [--tai-emoji] [--ra ra.mp4]
   ```
   Emoji vẽ bằng ảnh Twemoji (libass không vẽ được emoji màu). Ảnh chưa có sẵn thì cần `--tai-emoji` để tải về `assets/emoji/` (hỏi người dùng trước; Twemoji giấy phép CC-BY 4.0, ghi nguồn khi đăng nếu nền tảng yêu cầu), hoặc `--thu-muc-emoji` chứa ảnh `<mã>.png` riêng.
   Giao YouTube/nền tảng có ô phụ đề: gửi `.srt` riêng.

## Ngắt dòng tiếng Việt

Không tách từ ghép (`vô địch`, `đội tuyển`, `giải thưởng`… danh sách ở `references/tu_ghep.txt`, thêm của dự án bằng `--tu-ghep`), không tách tên riêng viết hoa liền nhau, không tách số khỏi đơn vị (`100 triệu`), không để giới từ cuối dòng (`của`, `cho`, `với`…) hay trợ từ đầu dòng (`nhé`, `luôn`, `rồi`…); ưu tiên ngắt ở dấu phẩy, chỗ ngừng nói, trước liên từ. Một dòng hiện tối đa 3,5 s, không vắt qua chỗ nghỉ dài. Thấy dòng ngắt sai: thêm cụm đó vào `--tu-ghep` rồi chạy lại `dung`.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Kiểu có tên (--mau): `references/kieu-co-ten-mau.md`
- Chữ nằm sau người: `references/chu-nam-sau-nguoi.md`
- Soát: `references/soat.md`
