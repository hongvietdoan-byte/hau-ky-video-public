# Mẫu dựng sẵn (`motion.py mau`)

| Mẫu | Hợp với | Nhịp |
|---|---|---|
| `giai-thich` | mẹo, hướng dẫn, chia sẻ | chữ hiện từng từ, chuyển trượt, camera đẩy chậm, bụi sáng |
| `top-list` | top N, xếp hạng | số thứ tự đập + rung, tiêu đề nảy từng từ, chuyển quét nhoè |
| `tin-nhanh` | tin tức, cập nhật, thông báo | thanh tiêu đề đỏ, chữ trượt dòng, chuyển mờ |
| `trailer-game` | teaser, giới thiệu game, sự kiện | tối, chữ đập + rung, chớp trắng, zoom xuyên, hạt phim |
| `cau-chuyen` | kể chuyện, trích dẫn, cảm xúc | chậm, chữ trượt dòng, chuyển mờ dài, 2.5D |
| `quang-cao` | quảng cáo sản phẩm, khuyến mãi | nhanh, chữ chuyển màu phát sáng, giật theo nhịp, quét màu, cảnh cuối có nút đăng ký |
| `so-lieu` | báo cáo, thành tích, so sánh số | nền sạch, biểu đồ và thẻ số tự đếm, chuyển chéo |
| `su-kien` | giải đấu, sự kiện, ra mắt | chữ xáo trộn, glitch, ô vuông, tách màu, có thể đếm ngược mở đầu |
| `phong-van` | phỏng vấn, chia sẻ, review | thanh tên người nói, chữ trượt dòng, màu phim ấm |
| `vui-nhon` | giải trí, meme, trẻ em | màu tươi, chữ nảy/lật/uốn sóng, viền đôi, chuyển tròn/rèm/cửa |
| `bao-cao` | báo cáo, tổng kết, số liệu dạng trang | mỗi cảnh tiêu đề + biểu đồ trong thẻ + một dòng nhận xét, camera gần đứng yên |

Mỗi mẫu gắn sẵn một chủ đề thiết kế (font và màu): `so-lieu` dùng `doanh-nghiep`, `su-kien` dùng `neon-dem`, `cau-chuyen` dùng `am-ap`... Đổi bằng `"chu_de"` ở gốc storyboard. Mẫu có nhạc và `nhip` thì chữ, khối tự khớp phách (`khop_nhip`).

Storyboard thêm được cho từng cảnh: `so_lieu` (số hoặc list `{nhan, gia_tri}` → thẻ số hoặc biểu đồ), `ten` + `chuc_danh` (thanh tên), `khoi` (khối bất kỳ), `nhan_xet` (một dòng nhận xét dưới cùng); gốc storyboard: `chu_de`, `dem_nguoc_mo_dau: 3`, `cta: "THEO DÕI"` (mẫu quảng cáo).

Có bảng Excel, CSV, Google Sheet: dùng skill **hk-bao-cao-so-lieu** để tự tạo canh.json báo cáo.

Mẫu chỉ là điểm xuất phát: sau `tu-storyboard`, Claude chỉnh từng cảnh trong JSON (vị trí chữ tránh mặt người, cảnh quan trọng đổi camera, thêm icon SVG...).

