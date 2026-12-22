# Lệnh

```
python scripts/thich_nghi.py khoa                               # các khoá sở thích và skill nào dùng
python scripts/thich_nghi.py ghi phu_de.co 72 --ly-do "người dùng muốn phụ đề to hơn"
python scripts/thich_nghi.py ghi thoi_quen.nhip "nhanh hơn, cảnh dài trung bình 1,5 giây"
python scripts/thich_nghi.py ghi ghi-chu "Không dùng chuyển cảnh xoay"
python scripts/thich_nghi.py xem                                # đọc cho người dùng nghe khi họ hỏi đã nhớ gì
python scripts/thich_nghi.py goi-y                              # điều lặp lại từ 2 dự án chưa được xác nhận
python scripts/thich_nghi.py quen phu_de.co                     # quên một điều; quen --het để quên tất cả
python scripts/thich_nghi.py ap du_an/ --thu                    # xem sẽ áp gì, chưa ghi
```

Giá trị là số thì ghi số (`72`, `-14`), danh sách thì ghi JSON (`'["youtube-1080","tiktok-9x16"]'`). Khoá không có trong danh sách thì dùng `ghi-chu`.

