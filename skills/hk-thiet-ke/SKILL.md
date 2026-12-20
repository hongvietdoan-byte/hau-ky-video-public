---
name: hk-thiet-ke
description: Kỹ năng thiết kế giao diện cho video (UI, UX, đồ hoạ thông tin) để chữ, thẻ, popup số liệu, biểu đồ, thanh tên, nút kêu gọi trông chuyên nghiệp - lưới 8 điểm, lề an toàn, thang cỡ chữ, tối đa 2 họ font, màu 60-30-10, tương phản WCAG 4,5:1, thiết kế thẻ và popup (bo góc, bóng nhiều lớp, kính mờ), quy tắc biểu đồ, nhịp chuyển động (thời lượng và đường cong theo Material 3, IBM Carbon), 7 chủ đề có sẵn, tạo chủ đề riêng từ màu thương hiệu, kiểm tương phản. Dùng trước khi dựng bằng hk-motion hoặc hk-bao-cao-so-lieu, khi người dùng nói "cho đẹp hơn", "chuyên nghiệp hơn", "đúng màu thương hiệu", "popup số liệu", "thiết kế thẻ, bảng, biểu đồ", hoặc khi điểm thiết kế của hk-soat-motion thấp.
---

# Thiết kế cho video

Công cụ: `python scripts/thiet_ke.py ...` (Python 3.9+, Pillow; cần skill hk-motion để lấy font và chủ đề).

```
python scripts/thiet_ke.py chu-de --ra bang_chu_de.jpg                    # xem 7 chủ đề, mở ảnh cho người dùng chọn
python scripts/thiet_ke.py bang-mau "#ff4d00" [--nen toi|sang] [--font PlusJakartaSans] --ra thuong_hieu.json --anh xem.jpg
python scripts/thiet_ke.py tuong-phan "#ffffff" "#1d1f2b"
```
Chủ đề riêng dùng ngay: trong canh.json đặt `"chu_de": "thuong_hieu.json"` (hoặc `--chu-de thuong_hieu.json` ở hk-bao-cao-so-lieu). File chỉ cần phần muốn đổi; phần còn lại lấy từ `toi-hien-dai` (hoặc chủ đề ghi ở `"dua_tren"`).

## Chủ đề có sẵn (hk-motion/assets/thiet_ke/chu_de.json)

| Chủ đề | Hợp với | Font |
|---|---|---|
| toi-hien-dai | mặc định, giải thích, phỏng vấn, báo cáo | Plus Jakarta Sans |
| sang-toi-gian | thương hiệu sạch, sản phẩm, giáo dục | Inter Tight |
| neon-dem | sự kiện, giải đấu, âm nhạc | Unbounded + Onest |
| doanh-nghiep | số liệu, báo cáo công ty, tin tức | Archivo |
| am-ap | kể chuyện, ẩm thực, du lịch | Fraunces + Onest |
| tuoi-tre | quảng cáo, giải trí, top list | Bricolage Grotesque |
| cong-nghe | game, esports, ra mắt công nghệ | Tektur + Space Grotesk |

Chọn một chủ đề cho cả video. Đổi chủ đề giữa video chỉ khi có chủ ý (ví dụ phần mở đầu thương hiệu).

## Nguyên tắc (áp dụng khi viết canh.json)

**Bố cục**
- Lưới 8 điểm: khoảng cách, lề, cỡ thẻ là bội số của 8 (24, 32, 48, 56, 64...). Khoảng cách giữa các nhóm lớn hơn khoảng cách trong nhóm.
- Lề an toàn video dọc 1080x1920: chữ quan trọng trong khung x 80 đến 960, y 220 đến 1480 (dưới là chú thích và nút của TikTok, Reels, Shorts; phải có cột nút). Video ngang: chừa 5% mỗi cạnh.
- Mỗi cảnh một điểm nhìn chính. Mắt đi: tiêu đề, số hoặc biểu đồ, rồi một câu nhận xét.
- Căn trái cho khối nhiều dòng, căn giữa cho câu ngắn đứng một mình. Không trộn nhiều kiểu căn trong một thẻ.

**Chữ**
- Tối đa 2 họ font (vai trò sẵn: `tieu-de`, `noi-dung`, `so`, `nhan`). Số dùng font có chữ số đều nét (font `so`).
- Thang cỡ (dọc 1080x1920): số lớn 150, tiêu đề 92, tiêu đề phụ 68, nội dung 56, nhãn 50 (tối thiểu đọc được trên điện thoại). Tiêu đề to hơn nội dung ít nhất 1,5 lần.
- Dòng 20 đến 32 ký tự là dễ đọc; tối đa 2 đến 3 dòng mỗi khối. Chữ dài: tách cảnh.
- Độ đậm: tiêu đề 700 đến 800, nội dung 400 đến 500. Không viết hoa cả câu dài.

**Màu**
- 60-30-10: 60% nền, 30% chữ và thẻ, 10% màu nhấn (một màu, dùng cho số chính, cột nổi bật, nút).
- Tương phản: chữ thường từ 4,5:1, chữ to (từ 40px đậm) từ 3:1. Chữ trên ảnh: thêm lớp tối mờ dần (`mo-dan`) hoặc thẻ kính mờ.
- Tăng xanh, giảm đỏ, luôn kèm mũi tên hoặc dấu +/− (người mù màu vẫn đọc được).
- Biểu đồ: tối đa 6 đến 7 màu; mục chính dùng màu nhấn, còn lại màu trung tính. Bảng màu sẵn: Observable10, Tableau10, Okabe-Ito (an toàn cho người mù màu).

**Thẻ và popup số liệu**
- Thẻ (`"dang": "the"`): bo góc 24 đến 32, viền sáng 1px trên cùng, bóng nhiều lớp nhẹ (không bóng đen đậm), `kinh` (kính mờ) khi đặt trên ảnh hoặc video.
- Đệm trong thẻ 48 đến 64. Một thẻ một ý: nhãn nhỏ, số lớn, ô % thay đổi, ghi chú so với kỳ nào.
- Popup xuất hiện: trượt lên 3% + mờ dần, 0,4 đến 0,6s, đường `nhan-manh-vao`; nội dung trong thẻ vào sau thẻ 0,1 đến 0,2s, so le từng dòng.

**Biểu đồ**
- Cột bắt đầu từ 0; đường được phép bắt đầu gần giá trị nhỏ nhất. Lưới ngang mảnh, mờ, 3 đến 5 mốc số tròn.
- Ghi số trực tiếp trên cột hoặc điểm cuối, bớt trục và chú giải khi đã ghi số.
- Xếp hạng: sắp từ lớn đến nhỏ. Thời gian: theo thứ tự thời gian, trái sang phải.
- Tỉ lệ dùng biểu đồ tròn khi tối đa 5 đến 6 phần; nhiều hơn thì dùng cột.

**Chuyển động có nhịp** (thông số học từ Material 3 và IBM Carbon, giấy phép Apache-2.0)
- Thời lượng: nhỏ 0,15 đến 0,25s, thẻ và chữ 0,4 đến 0,6s, cả màn hình 0,5 đến 0,7s. Ra nhanh hơn vào (khoảng 70%).
- Đường cong: vào `nhan-manh-vao` (giảm tốc), ra `nhan-manh-ra` (tăng tốc), đổi vị trí trong khung `nhan-manh`; nảy vui dùng `lo-xo` (vượt nhẹ 5 đến 10%), không dùng `linear` cho vật thể.
- So le: 0,04 đến 0,08s mỗi chữ, 0,08 đến 0,15s mỗi dòng hoặc mỗi cột; `so_le: "nhanh-dan"` cho cảm giác dồn tới.
- Khớp nhịp nhạc: `"khop_nhip": true` để chữ và khối xuất hiện đúng phách; cắt cảnh trên phách mạnh.

## Kiểm tra

Sau khi dựng, hk-soat-motion chấm điểm thiết kế (số font, số màu chữ, phân cấp cỡ, đường cong vào/ra, nhịp). Từ 80/100 là ổn.
