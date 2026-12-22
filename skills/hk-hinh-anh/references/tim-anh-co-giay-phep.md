# Tìm ảnh có giấy phép

```
python scripts/hinh_anh.py tim "gamer neon room" --ra hinh/ --huong doc --so 8
```
- Từ khoá **tiếng Anh**, 2 đến 4 từ (Claude tự dịch từ mô tả cảnh).
- Nguồn: tự chọn Pexels nếu có `PEXELS_API_KEY`, Pixabay nếu có `PIXABAY_API_KEY`, không thì Openverse. `--nguon wikimedia` cho ảnh sự kiện, địa danh, lịch sử.
- Mặc định chỉ lấy ảnh **được dùng thương mại và được chỉnh sửa** (bỏ CC NC, ND). `--ca-phi-thuong-mai` chỉ cho dự án cá nhân, phải nói rõ với người dùng.
- Claude mở `hinh/_ung_vien.jpg`, chọn ảnh hợp cảnh (chủ thể rõ, có chỗ trống cho chữ, đúng hướng khung), rồi tải bản lớn: `python scripts/hinh_anh.py lay hinh/ --chon 3 --ten canh2`.
- Khoá Pexels/Pixabay: miễn phí, người dùng tự tạo trên trang của họ rồi đặt biến môi trường. Claude không tự đăng ký hộ.

