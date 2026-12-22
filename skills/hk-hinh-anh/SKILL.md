---
name: hk-hinh-anh
description: Chuẩn bị hình cho video, ghi nguồn và giấy phép: tìm ảnh và b-roll dùng thương mại, tự vẽ SVG, nền, tách chủ thể làm 2.5D, ảnh AI (trả phí, hỏi trước). Dùng khi cần ảnh, b-roll, stock, icon, nền, vẽ hình, tách nền, parallax ảnh, hoặc cảnh chưa có hình.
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

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Tìm ảnh có giấy phép: `references/tim-anh-co-giay-phep.md`
- Video b-roll có giấy phép: `references/video-b-roll-co-giay-phep.md`
- Vẽ, nền, tách lớp: `references/ve-nen-tach-lop.md`
