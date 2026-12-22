# Vẽ, nền, tách lớp

```
python scripts/hinh_anh.py ve icon.svg --ra icon.png --rong 1200
python scripts/hinh_anh.py nen --kieu dom-mau --mau "#ff375f,#3a1d6e,#07080f" --kt 1080x1920 --ra hinh/nen1.jpg
python scripts/hinh_anh.py tach-lop hinh/canh2.jpg --ra hinh/canh2_lop/ [--mo-hinh u2net_human_seg]
```
- Kiểu nền: `chuyen-mau`, `toa-sang`, `dom-mau`, `luoi`.
- `tach-lop` cho `lop_truoc.png` (chủ thể) + `nen_va.jpg` (nền đã vá). Hợp với ảnh có chủ thể rõ ở giữa (người, nhân vật, xe, sản phẩm). Báo "không có chủ thể rõ" thì dùng ảnh phẳng + Ken Burns. Người: `--mo-hinh u2net_human_seg`.
- hk-motion cũng đọc thẳng `.svg` nếu máy có resvg-py.

