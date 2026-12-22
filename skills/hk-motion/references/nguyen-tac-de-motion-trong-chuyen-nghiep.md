# Nguyên tắc để motion trông chuyên nghiệp

- **Đường cong** (học từ Material 3 và IBM Carbon): vật đi **vào** dùng `nhan-manh-vao` (lao nhanh rồi đậu êm), đi **ra** dùng `nhan-manh-ra` (rời chậm rồi vút đi), đổi vị trí trong khung dùng `nhan-manh`, cảm xúc mạnh dùng `bieu-cam`. Nảy vui dùng lò xo `lo-xo` (vượt 9%), `lo-xo-nhe`, `lo-xo-nay`, hoặc tự chỉnh `lo-xo(0.5,1.2)` (độ tắt dần, tốc độ). Không dùng `linear` cho vật (trừ trôi liên tục). Lớp không ghi easing đã tự dùng các đường này.
- **Thời lượng**: nhỏ 0,15 đến 0,25 giây, chữ và thẻ 0,4 đến 0,6, cả màn hình 0,5 đến 0,7; lúc ra ngắn hơn lúc vào (khoảng 70%). Chữ đứng yên đủ đọc 2 lần (~0,3 giây/từ + 0,5). Chuyển cảnh 0,3 đến 0,5 giây (kể chuyện 0,6 đến 0,9).
- **So le có nhịp**: từng từ cách 0,04 đến 0,08 giây, từng dòng hoặc cột 0,08 đến 0,15; `"so_le": "nhanh-dan"` (dồn tới), `"cham-dan"` (lắng xuống), `"giua-ra"` (từ giữa toả ra), `"ngau-nhien"`.
- **Chiều sâu**: nền xa `z` 2 đến 3, chủ thể `z` 1, chữ và UI `z` 0 (không theo camera). Ảnh có chủ thể rõ → tách lớp (hk-hinh-anh `tach-lop`) để có parallax thật.
- **Luôn có chuyển động nhẹ**: mỗi cảnh camera đẩy/kéo 5 đến 15% hoặc `lac_tay` 2 đến 4; cảnh đứng im quá 3 giây trông như lỗi.
- **Một điểm nhấn mỗi lúc**: không cho mọi lớp cùng vào một lúc; lệch nhau 0,1 đến 0,3 giây theo thứ tự đọc.
- **Chữ trên ảnh rối**: đặt dải tối `mo-dan` sau chữ, hoặc `nen_chu`, hoặc `vien`. Video dọc: giữ chữ trong khoảng 10% đến 78% chiều cao, tránh cột nút bên phải.
- **Nhịp nhạc**: có `nhip` (từ hk-kich-ban `khop-nhac`) thì đặt `"khop_nhip": true` ở gốc để chữ, khối, hình xuất hiện đúng phách (kéo tối đa 0,15 giây); lớp nhấn `{"kieu": "nhip"}` nảy theo beat; chuyển cảnh đặt trúng beat. Bước soát báo tỉ lệ cắt cảnh và chữ trúng nhịp.
- **Chớp trắng**: tối đa 3 lần/giây (an toàn cho người nhạy cảm ánh sáng).

