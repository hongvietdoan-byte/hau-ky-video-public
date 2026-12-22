# Video b-roll có giấy phép

```
python scripts/hinh_anh.py tim-video "city night drone" --ra broll/ --huong doc --so 8 [--dai-toi-da 20] [--nguon pexels|pixabay]
python scripts/hinh_anh.py lay broll/ --chon 2 --ten mo_dau      # tải bản mp4 (cạnh dài gần 1920, không quá 4K cho nhẹ máy)
```
- Cần khoá miễn phí Pexels hoặc Pixabay (như tìm ảnh). Cả hai cho dùng thương mại, chỉnh sửa, không bắt ghi nguồn; vẫn ghi vào `NGUON_HINH.txt` cho minh bạch.
- Claude mở `broll/_ung_vien.jpg` (ảnh đại diện, thời lượng, kích thước), chọn clip hợp cảnh rồi đưa vào hk-motion bằng lớp `{"loai": "video", "file": "broll/mo_dau.mp4", "vua": "phu"}`, hoặc vào timeline của hk-cat-ghep.
- Không lấy clip có logo thương hiệu, người nổi tiếng hoặc nội dung nhạy cảm làm cảnh chính.

