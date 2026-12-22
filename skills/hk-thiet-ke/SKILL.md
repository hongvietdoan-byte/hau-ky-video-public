---
name: hk-thiet-ke
description: Thiết kế UI cho video: lưới, thang chữ, màu 60-30-10, tương phản, thẻ và popup số liệu, quy tắc biểu đồ, nhịp chuyển động, chủ đề riêng từ màu thương hiệu. Dùng trước khi dựng motion hoặc báo cáo, khi muốn đẹp hơn, đúng màu thương hiệu, hoặc điểm thiết kế thấp.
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

## Kiểm tra

Sau khi dựng, hk-soat-motion chấm điểm thiết kế (số font, số màu chữ, phân cấp cỡ, đường cong vào/ra, nhịp). Từ 80/100 là ổn.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Nguyên tắc (áp dụng khi viết canh.json): `references/nguyen-tac-ap-dung-khi-viet-canh-json.md`
