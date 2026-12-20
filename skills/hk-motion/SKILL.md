---
name: hk-motion
description: Dựng video motion graphics từ một file JSON, không cần phần mềm dựng: nhiều lớp ảnh, video, hình vẽ SVG, 22 hiệu ứng chữ động tiếng Việt (hiện qua mặt nạ, tách dòng, phóng chữ mờ, hiện từng từ, nảy lò xo, gõ chữ, xáo trộn, uốn sóng, lật, rơi, bay từng ký tự, gạch chân, đập, đếm số...) có so le theo nhịp, chữ chuyển màu, vân ảnh, phát sáng, viền đôi; 18 khối dựng sẵn (thanh tên, biểu đồ cột, đường, tròn nhiều phần, đua cột theo thời gian, so sánh hai kỳ, % tăng giảm, thẻ KPI, bảng, đếm ngược, so sánh VS, danh sách, trích dẫn, nút đăng ký, logo, thanh tiến độ); 7 chủ đề thiết kế (font, màu, thẻ kính mờ); đường cong chuyển động chuẩn Material 3 và IBM Carbon, lò xo, khớp nhịp nhạc; camera đẩy/kéo/lia/lắc tay/rung/giật theo nhịp, parallax 2.5D, hạt bụi, 24 kiểu chuyển cảnh (trượt, quét nhoè, zoom, xoay, chéo, rèm, ô vuông, quét màu, cửa, glitch, luma...), 9 hiệu ứng khung hình (glitch, tách màu, rò sáng, VHS, chớp, màu phim, thanh đen điện ảnh...), nhoè chuyển động, tự trộn giọng + nhạc + tiếng động tự tạo. 11 mẫu dựng sẵn (thêm báo cáo dạng trang chiếu), 41 họ font Việt hoá; máy dựng web tuỳ chọn (Chromium) cho chữ kiểu CSS, Lottie, shader. Dùng khi người dùng muốn làm video motion, giải thích, top list, tin nhanh, trailer, quảng cáo, số liệu, sự kiện, phỏng vấn, kể chuyện từ kịch bản hoặc từ ảnh, hoặc nhắc motion, animation, kinetic text, lower third, infographic, parallax, Ken Burns, Lottie.
---

# Dựng motion từ JSON

Chạy trên Windows, macOS, Linux. Cần Python 3.9+, `numpy`, `Pillow`, ffmpeg (kiểm bằng skill hk-moi-truong). Tuỳ chọn `resvg-py` để dùng thẳng file `.svg`; Playwright + Chromium cho máy dựng web. Đường dẫn `scripts/...` tính từ thư mục skill này. Windows: chạy `py -X utf8 scripts\motion.py ...`.

## Quy trình (Claude làm, người dùng chỉ duyệt)

1. **Có storyboard** (skill hk-kich-ban) và hình (skill hk-hinh-anh) → tạo file cảnh từ mẫu:
   `python scripts/motion.py tu-storyboard sb.json --mau giai-thich --ra canh.json`
   Không có storyboard thì viết thẳng `canh.json` theo `references/dinh_dang_json.md`.
2. **Soát file**: `python scripts/motion.py kiem canh.json` (dòng thời gian, thiếu ảnh/font, chữ hiện quá ngắn).
3. **Xem nhanh** (vài giây): `python scripts/motion.py xem canh.json` → ảnh `canh_xem.jpg` (đầu, giữa, cuối mỗi cảnh). Claude tự mở ảnh xem, sửa JSON, xem lại đến khi ổn. Sửa bằng mắt trước, dựng sau.
4. **Bản nháp** cho người dùng xem: `python scripts/motion.py dung canh.json --ra nhap.mp4 --chat-luong nhap` (nửa độ phân giải, nhanh).
5. **Bản cuối**: `--chat-luong chuan` (mặc định) hoặc `cao` (thêm nhoè chuyển động ở chỗ chuyển động nhanh, lâu hơn khoảng 3 lần). Dựng một đoạn: `--tu 5 --den 9`.
6. **Soát motion** bằng skill hk-soat-motion (đọc `<tên>_motion_log.json` tự sinh khi dựng). Sửa hết lỗi nặng trước khi giao; điểm thiết kế dưới 80 thì sửa các mục `tk_` (cảnh như slide, lặp một kiểu, nhịp đều như máy...).

Tốc độ tham khảo (máy 4 nhân, 1080x1920): bản chuẩn 3 đến 4 giây máy cho mỗi giây video.

## Mẫu dựng sẵn (`motion.py mau`)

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

## Khối dựng sẵn, hiệu ứng khung hình, chuyển cảnh

Đừng tự vẽ từng lớp cho những thứ phổ biến: dùng `{"loai": "khoi", "khoi": "bieu-do-cot", ...}` (xem bảng trong `references/dinh_dang_json.md`). Khối đã canh sẵn thời gian vào, easing, cỡ chữ đọc được trên điện thoại và vùng an toàn cho video dọc. Hiệu ứng khung hình (`hieu_ung` ở cảnh hoặc gốc) dùng tiết chế: một hai cảnh nhấn, không phủ cả video. Chọn 2 đến 3 kiểu chuyển cảnh chủ đạo cho mỗi video.

## Chủ đề thiết kế

`"chu_de"` ở gốc canh.json: `toi-hien-dai` (mặc định), `sang-toi-gian`, `neon-dem`, `doanh-nghiep`, `am-ap`, `tuoi-tre`, `cong-nghe`, hoặc file chủ đề riêng tạo từ màu thương hiệu (skill **hk-thiet-ke** `bang-mau`). Chủ đề quyết định nền cảnh (khi cảnh không ghi `nen`), font theo vai (`"font": "tieu-de" | "noi-dung" | "so" | "nhan"`), màu chữ, màu nhấn, màu tăng giảm, bảng màu biểu đồ, bo góc, kính mờ của thẻ. Nguyên tắc bố cục, chữ, màu, popup số liệu: xem SKILL.md của hk-thiet-ke.

## Máy dựng web (tuỳ chọn, thử nghiệm)

`python scripts/motion_web.py kiem` cho biết máy có dùng được không. Có thì dựng `python scripts/motion_web.py dung canh.json --ra video.mp4` (hoặc `motion.py dung ... --may web`). Cùng file JSON, mọi chuyển động và thời gian vẫn do máy Python tính; trình duyệt chỉ vẽ: chữ `kieu_web` (neon, kim loại, vàng, lửa, kẹo, 3D, kính, viền nét), lớp `lottie`, lớp `shader`. Máy web lỗi hoặc chưa cài thì tự dựng lại bằng máy Python (bỏ lottie/shader, chữ web vẽ gần giống) và báo rõ. Thư viện: Playwright (Apache-2.0), Chromium (BSD), lottie-web (MIT, kèm sẵn trong `assets/web/`). Không dùng GSAP hay Remotion vì giấy phép không mở hoàn toàn.

## Nguyên tắc để motion trông chuyên nghiệp

- **Đường cong** (học từ Material 3 và IBM Carbon): vật đi **vào** dùng `nhan-manh-vao` (lao nhanh rồi đậu êm), đi **ra** dùng `nhan-manh-ra` (rời chậm rồi vút đi), đổi vị trí trong khung dùng `nhan-manh`, cảm xúc mạnh dùng `bieu-cam`. Nảy vui dùng lò xo `lo-xo` (vượt 9%), `lo-xo-nhe`, `lo-xo-nay`, hoặc tự chỉnh `lo-xo(0.5,1.2)` (độ tắt dần, tốc độ). Không dùng `linear` cho vật (trừ trôi liên tục). Lớp không ghi easing đã tự dùng các đường này.
- **Thời lượng**: nhỏ 0,15 đến 0,25 giây, chữ và thẻ 0,4 đến 0,6, cả màn hình 0,5 đến 0,7; lúc ra ngắn hơn lúc vào (khoảng 70%). Chữ đứng yên đủ đọc 2 lần (~0,3 giây/từ + 0,5). Chuyển cảnh 0,3 đến 0,5 giây (kể chuyện 0,6 đến 0,9).
- **So le có nhịp**: từng từ cách 0,04 đến 0,08 giây, từng dòng hoặc cột 0,08 đến 0,15; `"so_le": "nhanh-dan"` (dồn tới), `"cham-dan"` (lắng xuống), `"giua-ra"` (từ giữa toả ra), `"ngau-nhien"`.
- **Chiều sâu**: nền xa `z` 2 đến 3, chủ thể `z` 1, chữ và UI `z` 0 (không theo camera). Ảnh có chủ thể rõ → tách lớp (hk-hinh-anh `tach-lop`) để có parallax thật.
- **Luôn có chuyển động nhẹ**: mỗi cảnh camera đẩy/kéo 5 đến 15% hoặc `lac_tay` 2 đến 4; cảnh đứng im quá 3 giây trông như lỗi.
- **Một điểm nhấn mỗi lúc**: không cho mọi lớp cùng vào một lúc; lệch nhau 0,1 đến 0,3 giây theo thứ tự đọc.
- **Chữ trên ảnh rối**: đặt dải tối `mo-dan` sau chữ, hoặc `nen_chu`, hoặc `vien`. Video dọc: giữ chữ trong khoảng 10% đến 78% chiều cao, tránh cột nút bên phải.
- **Nhịp nhạc**: có `nhip` (từ hk-kich-ban `khop-nhac`) thì đặt `"khop_nhip": true` ở gốc để chữ, khối, hình xuất hiện đúng phách (kéo tối đa 0,15 giây); lớp nhấn `{"kieu": "nhip"}` nảy theo beat; chuyển cảnh đặt trúng beat. Bước soát báo tỉ lệ cắt cảnh và chữ trúng nhịp.
- **Chớp trắng**: tối đa 3 lần/giây (an toàn cho người nhạy cảm ánh sáng).

## Font Việt hoá đi kèm

41 họ font giấy phép SIL Open Font License, đã kiểm đủ dấu tiếng Việt, nằm trong `assets/fonts/` (giấy phép từng font trong `assets/fonts/giay-phep/`). Không cần cài vào máy. Gọi bằng tên: `"font": "Montserrat-ExtraBold"`, `"Montserrat:800"`, `"Anton"`, biệt danh `thuong`, `vua`, `dam`, `rat-dam`, `den` (Be Vietnam Pro), hoặc vai theo chủ đề `tieu-de`, `noi-dung`, `so`, `nhan` (nên dùng vai để cả video chỉ 1 đến 2 họ font). `python scripts/motion.py font --ra mau_font.jpg` in danh sách và ảnh mẫu. Gợi ý theo việc: xem `references/font.md`.

Người dùng có font riêng (đã mua bản quyền) thì để file `.ttf/.otf` trong thư mục `fonts/` cạnh file JSON và gọi theo tên file. Không đưa font thương mại vào repo.

## Âm thanh

`"am_thanh": {"giong": "giong.wav", "nhac": "nhac.mp3", "am_luong_nhac": 0.25, "sfx_tu_dong": true}`: nhạc tự lặp, mờ vào/ra, tự giảm khi có lời (sidechain), tiếng vút ở chuyển cảnh chuyển động, tiếng rè ở glitch, tiếng bóp khi chữ nảy, tiếng đập khi chữ đập hoặc chớp (tự tạo, không bản quyền). Chuẩn độ lớn -14 LUFS cho mạng xã hội. Nhạc phải là nhạc người dùng có quyền dùng.

## Khi có lỗi

- `Không thấy font`: `motion.py font` xem tên đúng.
- `Đọc .svg cần resvg-py`: hỏi người dùng rồi `python -m pip install resvg-py`, hoặc đổi SVG sang PNG bằng hk-hinh-anh `ve`.
- Ảnh vỡ khi camera zoom mạnh: đặt `"phong_anh": 1.5` ở gốc JSON (dựng ảnh lớn hơn), hoặc dùng ảnh gốc lớn hơn.
- Dựng chậm: dựng `--chat-luong nhap` để duyệt; giảm số hạt (`so`) và số lớp ảnh toàn khung.
