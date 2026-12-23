# Phương án A/B/C và trang chỉnh tay

## Phương án cho một cảnh

Dùng khi chưa chắc cách nào hợp (nền, kiểu chữ, camera, khối) hoặc người dùng muốn xem vài cách rồi chọn. Mỗi lần tối đa 4 phương án, gồm cả bản hiện tại (A).

Trong `canh.json`, thêm vào cảnh cần thử:
```json
{"dai": 3.2, "lop": [...],
 "phuong_an": [
   {"ten": "B", "mo_ta": "nền sáng, chữ đập", "nen": "#f2efe8", "lop": [...]},
   {"ten": "C", "mo_ta": "camera đẩy vào", "camera": {"tu": {"zoom": 1}, "den": {"zoom": 1.2}}}]}
```
- Mỗi phương án ghi đè từng khoá của cảnh (`lop`, `nen`, `camera`, `dai`, `hieu_ung`...). Khoá không ghi thì giữ như bản A. Đổi `lop` là thay cả danh sách lớp.
- `mo_ta` ngắn, nói khác ở đâu: hiện trên tờ so sánh cho người dùng đọc.
- Khoá `phuong_an` không làm cảnh bị dựng lại khi dựng cả video.

```
python scripts/motion.py phuong-an canh.json --canh 3 [--chi-anh]
```
Ra `phuong_an_c03.jpg` (mỗi phương án một hàng, 3 khung; Claude xem bản `_nho.jpg`) và `phuong_an_c03.mp4` (các phương án chạy cạnh nhau, có nhãn, không tiếng). Mỗi phương án dựng riêng như trong cả video: cùng chủ đề, nền theo số cảnh, nhịp nhạc dời về đầu cảnh. Gửi người dùng video so sánh và một dòng mỗi phương án, hỏi chọn cái nào.

```
python scripts/motion.py chon canh.json --canh 3 --pa B
```
Áp phương án B vào cảnh 3, bỏ danh sách phương án, ghi `"phuong_an_da_chon": "B"`. Bản trước khi chọn được chép vào `.phuong_an/`. Dựng lại thì chỉ cảnh 3 và chuyển cảnh kề nó dựng lại.

Thử nhiều cảnh cùng lúc: chạy `phuong-an` cho từng cảnh, gửi các video so sánh một lần, ghi lựa chọn bằng `chon` từng cảnh.

## Trang chỉnh tay kiểu CapCut

Dùng khi người dùng muốn tự dời chữ, đổi cỡ, màu, font, mốc hiện tắt, thay vì nói từng chỗ. Trang chạy trong trình duyệt trên chính máy người dùng, không cần mạng, không cài thêm gì.

```
python scripts/motion.py chinh-tay canh.json [--cong 8765] [--khong-mo]
```
- Lệnh chạy đến khi người dùng bấm **Đóng** trên trang (hoặc 3 giờ không dùng), nên chạy nền và đưa người dùng địa chỉ in ra (`http://127.0.0.1:<cổng>/?k=<mã>`, cũng ghi ở `.chinh_tay/dia_chi.txt`). Lệnh tự mở trình duyệt nếu được; `--khong-mo` chỉ in địa chỉ.
- Trên trang: danh sách cảnh và lớp bên trái; khung xem trước ở giữa do chính máy dựng vẽ (đúng như bản dựng thật); chấm trên khung để kéo vị trí (mũi tên nhích 2 px, Shift 20 px); bảng thuộc tính bên phải (nội dung chữ, cỡ, tỉ lệ, font theo vai, màu, từ khoá tô màu, hiệu ứng chữ, căn, hiện lúc, tắt lúc, độ đục, kiểu vào ra; độ dài cảnh, nền, chuyển cảnh); dòng thời gian bên dưới (bấm thước để tua, kéo thanh lớp để dời mốc, kéo mép để đổi lúc hiện, lúc tắt); nút + Chữ, Nhân đôi, Lên, Xuống, Xoá; Hoàn tác, Làm lại; Phát (xem lướt).
- **Lưu** ghi thẳng vào `canh.json`. Bản cũ chép vào `.chinh_tay/` (giữ 20 bản gần nhất). Mỗi lần lưu thêm một mục vào `.chinh_tay/nhat_ky.md`: cảnh nào, lớp nào, khoá nào đổi thành gì.
- **Chống ghi đè**: nếu `canh.json` bị sửa ở nơi khác sau khi trang mở (Claude sửa, trình soạn thảo, trang thứ hai), trang báo ngay (hỏi 5 giây một lần) và khi bấm Lưu thì **không ghi đè**: bản chỉnh của người dùng được cất vào `.chinh_tay/<ten>_nhap_chua_luu_<giờ>.json`, trang hỏi tải bản mới trên đĩa hay giữ nguyên để xem. Giữ Shift khi bấm Lưu (hoặc Ctrl+Shift+S) để cố ý ghi đè. Vì vậy Claude sửa `canh.json` trong lúc trang đang mở vẫn an toàn; nhắc người dùng bấm OK để tải bản mới rồi chỉnh tiếp.
- **Lệnh nhanh**: người dùng gõ việc cần Claude làm (ví dụ "đổi mọi chữ khoá sang trắng"), trang ghi vào `LENH_CHO_CLAUDE.md` cạnh `canh.json`, kèm cảnh và mốc giờ đang xem.

Sau khi người dùng chỉnh xong:
1. Đọc `.chinh_tay/nhat_ky.md` (mục mới nhất) để biết họ đã đổi gì; không mở lại cả `canh.json` nếu không cần.
2. Đọc `LENH_CHO_CLAUDE.md`, làm từng dòng còn `[ ]`, xong thì đổi thành `[x]`.
3. Dựng lại (`motion.py dung`, chỉ cảnh đổi dựng lại), soát (hk-soat-motion), gửi bản mới.
4. Thói quen lặp lại (luôn kéo logo lên trên, luôn tăng cỡ chữ) thì ghi bằng skill hk-thich-nghi.

An toàn: trang chỉ nghe ở 127.0.0.1, mọi lệnh cần mã ngẫu nhiên trong địa chỉ, chỉ đọc và ghi file cảnh đã mở cùng các file ghi chú cạnh nó. Lớp có khung khoá vị trí (`kf.x`, `kf.y`) thì chấm chỉ dời điểm gốc. Khối dựng sẵn (`khoi`) hiện một chấm ở `vi_tri` của khối.
