---
name: hk-doi-khung-doc
description: Đổi video ngang sang dọc 9:16 (hoặc 1:1, 4:5) với khung bám mặt, chuyển động, con trỏ; chia gameplay và facecam; nền mờ. Dùng khi nói đổi khung dọc, reframe, crop 9:16 bám người, làm TikTok Shorts từ video ngang, layout facecam.
---

# Đổi khung dọc có bám đối tượng

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

## Chọn chế độ

| Nội dung | Chế độ | Ghi chú |
|---|---|---|
| Phỏng vấn, podcast, vlog, creator nói trước máy | `mat` | 2 người ngồi gần thì giữ cả hai, xa thì theo mặt lớn hơn |
| Thể thao, hành động, cảnh có một vật chính di chuyển | `chuyen-dong` | Vật quá nhỏ thì dùng `con-tro` |
| Quay màn hình, hướng dẫn phần mềm, game góc nhìn từ trên | `con-tro --zoom 1.5` | Zoom 1.4–2 cho chữ đọc được |
| Clip stream có facecam | `chia --vung-cam ...` | Facecam trên (mặc định) hoặc dưới |
| Cần thấy cả khung: trailer, cảnh rộng, chữ hai bên | `mo` | Nền mờ phía sau |
| Biết sẵn chỗ cần giữ | `co-dinh --tam-x 0.3` | |

## Quy trình

1. Lấy một khung để xem: `ffmpeg -ss 5 -i vao.mp4 -frames:v 1 khung.png`. Claude xem ảnh để chọn chế độ, và với `chia` thì đọc vị trí facecam (`x,y,w,h` theo tỉ lệ 0–1 hoặc pixel).
2. Xem trước đường bám, chưa kết xuất (vài giây):
   ```
   python scripts/doi_khung.py vao.mp4 --ra ra/doc.mp4 --che-do mat --chi-phan-tich
   ```
   Mở `ra/doc_khung_cat.jpg`: 6 khung nguồn có ô đỏ là phần sẽ giữ. Ô đỏ phải chứa người/vật chính, không cắt ngang mặt.
3. Kết xuất:
   ```
   python scripts/doi_khung.py vao.mp4 --ra ra/doc.mp4 --che-do mat
   python scripts/doi_khung.py man_hinh.mp4 --ra ra/doc.mp4 --che-do con-tro --zoom 1.6
   python scripts/doi_khung.py stream.mp4 --ra ra/doc.mp4 --che-do chia --vung-cam 0.78,0.6,0.2,0.38 --vung-game 0,0,0.77,1
   ```
   Ra: video, `_xem.jpg` (6 khung kết quả), `_doi_khung.json` (chế độ thực dùng, tỉ lệ thấy mặt, điểm cắt cảnh, đường bám). Đọc `ghi_chu` trong json: nếu đã tự chuyển chế độ thì báo người dùng.
4. Xem `_xem.jpg` trước khi giao. Lỗi thường gặp và cách chỉnh:
   - Lia nhiều, chóng mặt: `--kieu-camera co-dinh` (mỗi cảnh một vị trí) hoặc tăng `--vung-chet 0.1`.
   - Theo không kịp vật nhanh: tăng `--toc-do 0.8`.
   - Mặt người nói nhỏ trong khung dọc: thêm `--zoom 1.3` (zoom dùng được cho mọi chế độ bám).
   - Bám sai người: chỉnh `--nguong-mat` hoặc cắt riêng đoạn đó bằng `co-dinh`.
   - Facecam bị lọt vào phần gameplay: đặt `--vung-game` chừa ô facecam ra.
   - Gameplay bị cắt mất HUD hai bên: `--kieu-game vua`.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Ghi chú: `references/ghi-chu.md`
