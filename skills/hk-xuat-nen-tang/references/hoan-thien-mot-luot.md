# Hoàn thiện một lượt

Mỗi lần mã hoá H.264 lại làm mất một chút chất lượng và tốn thời gian. Chuỗi cũ (cắt ghép → màu → logo → đổi khung → phụ đề → xuất) nén lại 5 đến 6 lần. `xuat_nen_tang.py` ở chế độ một lượt gộp phần hoàn thiện thành một lệnh ffmpeg cho mỗi nền tảng.

Đo trên clip thử 6 giây 1080p, xuất YouTube 16:9 và TikTok 9:16 có màu, logo, phụ đề: chuỗi cũ khoảng 31 giây và 6 lần mã hoá; một lượt khoảng 19 giây và 2 lần mã hoá (máy 4 nhân, mỗi máy một khác).

## Thứ tự trong một lệnh

1. Màu: `lut3d` (độ mạnh dưới 1 được pha sẵn vào file .cube tạm, không trộn hai luồng hình).
2. Đổi khung: `--khung mo|cat|vua`, hoặc `--khung-file` (đường bám mặt/chuyển động từ hk-doi-khung-doc).
3. fps của preset.
4. Logo: bề ngang = lớn hơn của `logo.nho_nhat_px` và 11% cạnh ngắn; lề `logo.le_px` tính cho khung 1080, tự quy đổi.
5. Phụ đề: `_chu.json` được dựng lại cho TỪNG khung (cỡ chữ, lề, số chữ một dòng đúng khung dọc hay ngang) bằng hk-phu-de, kiểu lấy từ `brand.json` mục `phu_de`; file `.ass` thì dùng nguyên.
6. Tiếng: loudnorm hai lượt, đo một lần cho mọi đầu ra (`am_thanh.lufs`, `true_peak`).

## brand.json

Không có `--hoan-thien` thì chỉ dùng những gì ghi trên dòng lệnh (tránh áp LUT hai lần khi đã grade trong ds.json). Có `--hoan-thien`: mục nào brand.json có thì dùng. `HKV_KHONG_BRAND=1` hoặc `--khong-brand` để bỏ qua brand.json.

## Khi nào vẫn dùng bước riêng

- Phụ đề có emoji hoặc chữ nằm sau người: hk-phu-de `burn` (một lần nén thêm).
- Chữ động tiêu đề (hk-motion): dựng MOV trong suốt rồi ghép ở bước VFX, trước bản sạch.
- Màu khớp nhiều shot (hk-mau-anh-sang `khop_mau.py`): tạo LUT cho từng shot, áp trong danh sách cắt (ds.json), không áp lại lúc hoàn thiện.

## Đổi khung bám mặt trong cùng lượt

```
python ../hk-doi-khung-doc/scripts/doi_khung.py ban_sach.mp4 --ra doc.mp4 --che-do mat --chi-bo-loc
python scripts/xuat_nen_tang.py ban_sach.mp4 --hoan-thien --preset tiktok-9x16 --khung-file doc_bo_loc.json --phu-de loi_chu.json
```
File `_bo_loc.json` làm cho một kích thước khung; preset khác kích thước cùng tỉ lệ thì tự co, khác tỉ lệ thì báo lỗi.
