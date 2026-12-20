---
name: hk-hinh-anh
description: Chuẩn bị hình cho video motion, luôn ghi rõ nguồn và giấy phép: tìm ảnh được dùng thương mại (Openverse, Wikimedia Commons không cần khoá; Pexels, Pixabay với khoá miễn phí), Claude tự vẽ hình minh hoạ SVG rồi đổi sang PNG, tạo nền chuyển màu/đốm màu/lưới, tách chủ thể khỏi nền để làm parallax 2.5D (vá chỗ trống), tìm video b-roll được dùng thương mại (Pexels, Pixabay video), tạo ảnh bằng AI qua khoá API của người dùng (chỉ khi họ đồng ý trả phí), tờ xem ứng viên và file ghi nguồn để dán vào mô tả video. Dùng khi cần ảnh, video b-roll, cảnh quay minh hoạ, stock footage, hình minh hoạ, icon, nền, ảnh stock, vẽ hình, ảnh AI, tách nền, 2.5D, parallax ảnh, hoặc khi storyboard có cảnh chưa có hình.
---

# Hình cho video motion

Cần Python 3.9+, numpy, Pillow. Tuỳ chọn (hỏi người dùng trước khi cài): `resvg-py` (vẽ SVG), `rembg onnxruntime` (tách lớp; lần đầu tự tải mô hình), `opencv-python` (vá nền đẹp hơn). Đường dẫn `scripts/...` tính từ thư mục skill này. Mọi lệnh ghi vào `nguon_hinh.json` trong thư mục hình.

## Chọn cách lấy hình (theo thứ tự ưu tiên)

1. **Hình người dùng đưa** (ảnh chụp, ảnh game, logo của họ): dùng trước.
2. **Claude tự vẽ SVG** cho icon, minh hoạ phẳng, sơ đồ, biểu đồ, nhân vật đơn giản: không lo bản quyền, chỉnh được ngay. Xem `references/ve_svg.md`.
3. **Ảnh có giấy phép** cho cảnh thật (phong cảnh, đồ vật, người): `tim`.
4. **Ảnh AI** khi cần cảnh đặc thù không tìm được: chỉ khi người dùng có khoá API và đồng ý trả phí.
5. **Nền tự tạo** (`nen`) cho cảnh chỉ có chữ.

Không dùng ảnh lấy từ Google Images, Pinterest, mạng xã hội, ảnh game/nhân vật của hãng khác, logo thương hiệu khác: không rõ quyền dùng.

## Tìm ảnh có giấy phép

```
python scripts/hinh_anh.py tim "gamer neon room" --ra hinh/ --huong doc --so 8
```
- Từ khoá **tiếng Anh**, 2 đến 4 từ (Claude tự dịch từ mô tả cảnh).
- Nguồn: tự chọn Pexels nếu có `PEXELS_API_KEY`, Pixabay nếu có `PIXABAY_API_KEY`, không thì Openverse. `--nguon wikimedia` cho ảnh sự kiện, địa danh, lịch sử.
- Mặc định chỉ lấy ảnh **được dùng thương mại và được chỉnh sửa** (bỏ CC NC, ND). `--ca-phi-thuong-mai` chỉ cho dự án cá nhân, phải nói rõ với người dùng.
- Claude mở `hinh/_ung_vien.jpg`, chọn ảnh hợp cảnh (chủ thể rõ, có chỗ trống cho chữ, đúng hướng khung), rồi tải bản lớn: `python scripts/hinh_anh.py lay hinh/ --chon 3 --ten canh2`.
- Khoá Pexels/Pixabay: miễn phí, người dùng tự tạo trên trang của họ rồi đặt biến môi trường. Claude không tự đăng ký hộ.

## Video b-roll có giấy phép

```
python scripts/hinh_anh.py tim-video "city night drone" --ra broll/ --huong doc --so 8 [--dai-toi-da 20] [--nguon pexels|pixabay]
python scripts/hinh_anh.py lay broll/ --chon 2 --ten mo_dau      # tải bản mp4 (cạnh dài gần 1920, không quá 4K cho nhẹ máy)
```
- Cần khoá miễn phí Pexels hoặc Pixabay (như tìm ảnh). Cả hai cho dùng thương mại, chỉnh sửa, không bắt ghi nguồn; vẫn ghi vào `NGUON_HINH.txt` cho minh bạch.
- Claude mở `broll/_ung_vien.jpg` (ảnh đại diện, thời lượng, kích thước), chọn clip hợp cảnh rồi đưa vào hk-motion bằng lớp `{"loai": "video", "file": "broll/mo_dau.mp4", "vua": "phu"}`, hoặc vào timeline của hk-cat-ghep.
- Không lấy clip có logo thương hiệu, người nổi tiếng hoặc nội dung nhạy cảm làm cảnh chính.

## Vẽ, nền, tách lớp

```
python scripts/hinh_anh.py ve icon.svg --ra icon.png --rong 1200
python scripts/hinh_anh.py nen --kieu dom-mau --mau "#ff375f,#3a1d6e,#07080f" --kt 1080x1920 --ra hinh/nen1.jpg
python scripts/hinh_anh.py tach-lop hinh/canh2.jpg --ra hinh/canh2_lop/ [--mo-hinh u2net_human_seg]
```
- Kiểu nền: `chuyen-mau`, `toa-sang`, `dom-mau`, `luoi`.
- `tach-lop` cho `lop_truoc.png` (chủ thể) + `nen_va.jpg` (nền đã vá). Hợp với ảnh có chủ thể rõ ở giữa (người, nhân vật, xe, sản phẩm). Báo "không có chủ thể rõ" thì dùng ảnh phẳng + Ken Burns. Người: `--mo-hinh u2net_human_seg`.
- hk-motion cũng đọc thẳng `.svg` nếu máy có resvg-py.

## Ảnh AI (trả phí, phải hỏi trước)

```
python scripts/hinh_anh.py ai "mô tả tiếng Anh chi tiết" --ra hinh/canh4.png --nha-cung-cap openai|gemini --ti-le 9:16 --dong-y-tra-phi
```
- Mỗi ảnh tính tiền vào tài khoản API của người dùng (`OPENAI_API_KEY` hoặc `GEMINI_API_KEY`). **Trước khi chạy**: nói số ảnh sẽ tạo, hỏi một câu, chỉ thêm `--dong-y-tra-phi` sau khi họ đồng ý cho đúng số ảnh đó.
- Không tạo ảnh người thật có thật, logo, nhân vật có bản quyền.

## Ghi nguồn

```
python scripts/hinh_anh.py nguon hinh/        # -> hinh/NGUON_HINH.txt
python scripts/hinh_anh.py xem hinh/          # tờ xem các ảnh đã chọn
```
Ảnh CC BY / CC BY-SA **bắt buộc** ghi nguồn: đưa nội dung `NGUON_HINH.txt` cho người dùng dán vào mô tả video. Báo riêng ảnh CC BY-SA.
