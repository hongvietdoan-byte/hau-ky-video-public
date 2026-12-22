# Mẫu web động và máy dựng web

Cho thứ máy Python khó làm đẹp (chữ có mặt nạ và lò xo mượt ở độ phân giải cao, thẻ 3D thật, hàng nghìn hạt, biểu đồ SVG, Lottie, shader GPU), dùng **mẫu web**: mỗi mẫu là một trang HTML có `window.seek(t)`, cùng đường cong, chủ đề, font với motion.py.

1. `python scripts/web_mau.py ds` xem mẫu và dữ liệu nhận: `chu_dong` (chữ động: `mat-na`, `lo-xo`, `tung-chu`), `the_3d` (thẻ 3D xếp quạt, nổi từng thẻ), `hat` (`no`, `tia-lua`, `troi`), `bieu_do` (`cot`, `duong`, số đếm lên), `lottie` (file .json Lottie, đúng tới khung), `shader` (5 nền GPU).
2. Viết `dl.json` (chỉ các trường muốn đổi) rồi `python scripts/web_mau.py tao chu_dong --du-lieu dl.json --ra web/trang.html [--chu-de neon-dem]`. Lệnh chép font của chủ đề (OFL), ảnh, Lottie vào `web/hk_tai_nguyen/`: trang chạy không cần mạng.
3. `python scripts/web_mau.py xem web/trang.html --giay 6 [--rong 1920 --cao 1080]`: ảnh 6 khung để Claude tự duyệt bố cục, nhịp.
4. Dựng: `python scripts/may_dung.py dung web/trang.html --ra video.mp4 --giay 6 --rong 1080 --cao 1920 [--chat-luong nhap|chuan|cao] [--am-thanh nhac.mp3]`. Video ra rồi ghép như mọi clip (hk-cat-ghep, hoặc lớp `video` trong canh.json).

**Máy dựng web** (`scripts/may_dung.py`): tự chọn seek2mp4 (nhanh, nhoè chuyển động thật bằng khung con) rồi tới Playwright (chậm hơn, máy nào cũng chạy). Chất lượng: `nhap` nửa độ phân giải không nhoè; `chuan` đủ độ phân giải, 4 khung con nếu máy đủ nhanh; `cao` 8 khung con. `kiem` cho biết chip, macOS, Node, card đồ hoạ, pin; `cai` cài seek2mp4 bản ghim 0.2.9 (sau khi người dùng đồng ý, cai-het đã làm sẵn); `do` đo 2 giây để chọn máy, số luồng, có bật nhoè ở mức chuẩn hay không.

- seek2mp4 cần Node.js 22.12+ và Windows 10/11, macOS 13 Ventura trở lên hoặc Linux. Mac (chip M hay Intel) và Linux dựng bằng CPU, cần ffmpeg; Windows có card NVIDIA, Intel, AMD thì mã hoá bằng GPU. Mac Intel và macOS 12 trở xuống: tự dùng Playwright, tắt nhoè ở mức chuẩn. Tác giả seek2mp4 chưa thử trên Mac Intel.
- **An toàn**: máy dựng chạy trang không có hộp cát, nên chỉ dựng trang do `web_mau.py` tạo (có thẻ `<meta name="hau-ky-video">`), không nhận địa chỉ web, không nhận trang tải mã từ mạng. Trang người dùng tự viết: chỉ thêm `--trang-cua-toi` khi họ xác nhận trang là của họ.
- Tên file có dấu trên Mac (dạng tách dấu) vẫn tìm được. Máy đang chạy pin mà video dài thì máy dựng nhắc cắm sạc.
- Kết quả giống hệt nhau giữa các lần dựng và số luồng (đã thử: cùng mã băm). Âm thanh Web Audio trong trang không được thu: nhạc, giọng đưa vào bằng `--am-thanh`.

