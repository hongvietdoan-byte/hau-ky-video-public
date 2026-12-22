# 4. Phiên bản & vòng góp ý

Tên bản `v1, v2…` (hướng song song: `v3A`, `v3B`). Mỗi lần gửi:

1. Render bản đủ → **tự soát** (cổng soát: skill hk-xuat-file-qc `cong_soat.py`, hoặc tối thiểu: ffprobe, loudness, khung đen, ảnh lưới). Có lỗi thì sửa trước, không gửi.
2. Đóng gói duyệt:
   ```
   python scripts/vong_gop_y.py goi xuat/ban_v3.mp4 --ban v3 --thay-doi "Rút intro còn 4s" "Phụ đề karaoke" --toi-da-mb 25
   ```
   → `_duyet/v3/v3_xem.mp4` (nhẹ, có tên bản + mốc giờ in trên hình để người dùng chỉ đúng chỗ), `v3_luoi.jpg` (lưới khung có mốc giờ), dòng mới trong `PHIEN_BAN.md`.
3. Gửi người dùng: bản xem, ảnh lưới, 3–5 dòng thay đổi, và 1 câu hỏi nếu có chỗ cần họ chọn.
4. Ghi góp ý **nguyên lời**, theo mốc:
   ```
   python scripts/vong_gop_y.py gop-y --ban v3 "00:12 logo nhỏ quá" "00:45-00:52 nhạc lấn lời" "- màu hơi tối"
   ```
5. Sửa từng ý → render → soát → `vong_gop_y.py xong 4 5 --ban v4 --cach "..."` → gói v4. Ý mơ hồ thì hỏi lại (đánh ❓), đừng đoán to.

