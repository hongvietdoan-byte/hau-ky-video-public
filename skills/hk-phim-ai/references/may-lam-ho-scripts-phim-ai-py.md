# Máy làm hộ: `scripts/phim_ai.py`

Không gọi dịch vụ sinh nào, không cần mạng. Nhận storyboard của skill này hoặc của hk-kich-ban.

| Bước | Lệnh | Ra gì |
|---|---|---|
| 1 duyệt bảng cảnh | `python scripts/phim_ai.py to sb.json [--keyframe kf/]` | `sb_to.pdf` A4 ngang in được + ảnh từng trang: khung keyframe, mã shot, thời lượng, cỡ cảnh, ống kính, góc máy, hành động, thoại, mood |
| 3 duyệt keyframe | `python scripts/phim_ai.py animatic sb.json --ra animatic/canh.json --keyframe kf/ [--giong giong_tam.wav] [--nhac nhac_tam.mp3] [--dung animatic.mp4]` | animatic: keyframe chạy Ken Burns theo cỡ cảnh (cận đẩy vào, toàn lia ngang, cầm tay có lắc), đúng thời lượng, nhãn shot, phụ đề thoại; shot chưa có keyframe hiện khung chữ mô tả. Thay một keyframe thì chỉ dựng lại cảnh đó |
| 4, 5 nhận take | `python scripts/phim_ai.py nhan-take ~/Downloads/ --du-an . [--loai nhap\|cao] [--mo-hinh ten] [--seed 1]` | chép take vào `takes/S03/S03_t02.mp4`, đoán shot từ tên file (S03, shot_3, canh 3; không đoán được thì báo, dùng `--shot`), bỏ file trùng nội dung, làm proxy 540p, ghi `takes.json` |
| duyệt take | `phim_ai.py take --du-an . --anh` · `duyet S03 2` · `bo S03 1` | bảng take, ảnh lưới take theo shot; mỗi shot một take duyệt cho mỗi loại (nháp, cao) |
| ghép | `python scripts/phim_ai.py ghep sb.json --du-an . --ra ds.json --keyframe kf/ [--dung ban_dung.mp4]` | danh sách cắt theo thứ tự storyboard: take cao đã duyệt, không có thì take nháp đã duyệt, không có nữa thì keyframe tĩnh giữ chỗ; báo shot thiếu, take ngắn hơn cảnh. `--dung` dựng bằng hk-cat-ghep, đoạn không đổi được lấy lại |
| dọn | `phim_ai.py don-take --du-an .` | liệt kê file của take đã bỏ (chỉ đọc); `--xoa` **chỉ sau khi người dùng đồng ý**. File gốc trong thư mục tải về không bao giờ bị đụng |

Trường riêng của cảnh trong storyboard cho bước ghép: `keyframe_anh` (đường dẫn ảnh), `chuyen` (kiểu chuyển cảnh của hk-cat-ghep), `lut`, `vao_take` (giây bắt đầu lấy trong take). Sổ take che mọi chuỗi trông như khoá API (prompt, ghi chú).

Nhịp làm việc gợi ý khi sửa: đổi keyframe hay thoại → `animatic --dung` (chỉ cảnh đó dựng lại); có take mới → `nhan-take`, `duyet`, rồi `ghep --dung` (chỉ shot đó xử lý lại).

