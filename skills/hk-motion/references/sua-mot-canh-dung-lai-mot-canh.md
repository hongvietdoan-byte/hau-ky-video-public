# Sửa một cảnh, dựng lại một cảnh

`dung` mặc định dựng **theo từng đoạn** (thân mỗi cảnh và mỗi chuyển cảnh là một đoạn), lưu trong `.motion_tam/` cạnh file JSON, rồi nối lại không mã hoá lại và trộn âm thanh một lần. Sửa chữ, ảnh hay thời lượng của cảnh 3 thì chỉ dựng lại cảnh 3 và hai chuyển cảnh kề nó (thử: 8 giây thay vì 28 giây cho video 5 cảnh). Đổi ảnh, video, font dùng trong cảnh nào thì chỉ cảnh đó dựng lại. Đổi phần chung (khung, chủ đề, hiệu ứng toàn video, bản motion.py mới) thì dựng lại hết. Các đoạn thiếu được dựng song song.

- `--canh 3`: chỉ dựng đoạn quanh cảnh 3 để xem nhanh (vài giây).
- `--luong 4`: số luồng dựng song song (mặc định theo số nhân máy, tối đa 4).
- `--ca-video`: dựng cả video một mạch như cũ (khi nghi đoạn lưu bị lỗi).
- Mỗi mức chất lượng có bộ đoạn riêng. Nối xong luôn tự đếm khung từng đoạn và cả video; lệch là xoá đoạn hỏng và báo.
- `python scripts/motion.py don-tam canh.json` liệt kê đoạn cũ không còn dùng (chỉ đọc); `--xoa` xoá, **chỉ sau khi người dùng đồng ý**.
6. **Soát motion** bằng skill hk-soat-motion (đọc `<tên>_motion_log.json` tự sinh khi dựng). Sửa hết lỗi nặng trước khi giao; điểm thiết kế dưới 80 thì sửa các mục `tk_` (cảnh như slide, lặp một kiểu, nhịp đều như máy...).

Tốc độ tham khảo (máy 4 nhân, 1080x1920): bản chuẩn 3 đến 4 giây máy cho mỗi giây video.

