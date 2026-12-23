# Sửa nhanh theo lỗi

| Báo | Sửa trong hk-motion |
|---|---|
| chữ hiện ngắn | tăng `dai` cảnh, bớt chữ, hoặc cho chữ vào sớm hơn (`bd`) |
| chữ nhỏ | tăng `co` (dọc 1080x1920: chữ chính từ 70 px, phụ từ 50 px) |
| ngoài vùng an toàn / dưới nút | dời `vi_tri` vào giữa, giảm `rong_toi_da` để chữ không lấn cột phải |
| chữ tràn mép khung | giảm `co` hoặc `rong_toi_da` để chữ xuống dòng, dời `vi_tri` vào trong; chữ cố ý trượt ra ngoài thì đặt `ra` (lúc đó không bị tính) |
| chữ đè chữ | dời một khối (`vi_tri`), hoặc lệch mốc: khối sau `bd` sau khi khối trước tắt (`kt`); tiêu đề và phụ đề cách nhau ít nhất nửa cỡ chữ |
| hình đóng băng | xem cảnh đó có lớp video/ảnh bị thiếu, hiệu ứng không chạy, hay cảnh dài hơn nội dung; cố ý giữ khung (màn kết) thì bỏ qua |
| tương phản thấp | thêm `vien`, `nen_chu`, hoặc lớp `hinh` dạng `mo-dan` sau chữ |
| khung cứng | đổi easing sang `nhan-manh-vao` / `lo-xo-nhe`, kéo dài `dai` của vào/ra |
| camera nhanh | giảm khoảng zoom/lia, hoặc dựng `--chat-luong cao` để có nhoè |
| đứng hình | thêm camera đẩy nhẹ, `lac_tay`, hạt bụi, hoặc tách cảnh |
| độ lớn tiếng | chỉnh `am_luong_nhac`, `lufs` trong `am_thanh` |
| chớp nguy hiểm | bớt `chop`/`glitch`, giãn các lần chớp trắng ra hơn 0,35 giây |
| `tk_nhu_slide` | thêm camera `tu`/`den`, `lien_tuc` cho ảnh, hạt bụi, hoặc một khối động |
| `tk_don_dieu` | xen kiểu chữ hoặc chuyển cảnh khác ở cảnh nhấn |
| `tk_lon_xon` | giữ 2 đến 3 kiểu chuyển cảnh chủ đạo |
| `tk_nhip_deu` | cảnh nhấn ngắn (1,5 đến 2 giây), cảnh kể dài hơn; đặt chuyển cảnh trúng nhịp nhạc |
| `tk_tuyen_tinh` | đổi `easing` của vào/ra sang `nhan-manh-vao` / `nhan-manh-ra` (hoặc bỏ trống để dùng mặc định) |
| `tk_nhieu_chu` | tách thành 2 cảnh hoặc rút gọn câu |
| `tk_don_dap` | so le `bd` các lớp 0,1 đến 0,2 giây |
| `tk_vao_giat` / `tk_vao_lu` | để `vao.dai` 0,2 đến 0,6 giây (thẻ, chữ 0,4 đến 0,6) |
| `tk_ra_cham` | `ra.dai` khoảng 70% `vao.dai` |
| `tk_sai_duong_cong` | vào dùng `nhan-manh-vao` (hoặc `lo-xo`), ra dùng `nhan-manh-ra` |
| `tk_lech_nhip` / `tk_chu_lech_nhip` | dời mốc cảnh về phách; đặt `"khop_nhip": true` ở gốc canh.json |
| `tk_nhieu_font` | dùng vai font của chủ đề (`tieu-de`, `noi-dung`, `so`, `nhan`), bỏ font gọi tên riêng |
| `tk_nhieu_mau_chu` | để chữ lấy màu chủ đề; chỉ một màu nhấn cho từ khoá |
| `tk_phan_cap_yeu` | tiêu đề to hơn nội dung ít nhất 1,5 lần (92 và 56 ở khung dọc) |

Tóm tắt trong `_soat.json` mục `thiet_ke` có thêm: chủ đề, các họ font, màu chữ, tỉ lệ cắt cảnh và chữ trúng nhịp (`nhip`). Nguyên tắc thiết kế đầy đủ: skill hk-thiet-ke.

Vùng an toàn `doc-mxh`: chữ trong khoảng 4% đến 96% bề ngang, 9% đến 80% chiều cao, tránh cột nút bên phải (từ 86% bề ngang, 45% đến 86% chiều cao). App thay giao diện thường xuyên: đây là mức an toàn chung, không phải số chính xác của một app.
