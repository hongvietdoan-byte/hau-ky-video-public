---
name: hk-xuat-file-qc
description: Xuất master và tự soát trước khi gửi: kích thước, fps, lệch tiếng hình, loudness, khung đen, khung đứng; ProRes 4444 nền trong suốt, soát alpha. Dùng khi nhắc xuất file, render, master, ProRes, alpha, nền trong suốt, soát lỗi kỹ thuật, trước khi gửi bản nào.
---

# Xuất file & soát chất lượng

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

Soát từ 3 bản xuất trở lên: giao tác tử phụ `hk-soat-ban-xuat`, chỉ nhận danh sách lỗi gọn.

## Cổng soát tự động — chạy trước MỌI lần gửi

```
python scripts/cong_soat.py ban_v3.mp4 --lufs -14 --tp -1 --toi-da-mb 200
python scripts/cong_soat.py stinger.mov --alpha-cuoi 0.5 --cho-phep-den "0,0.4"
```
Kiểm: kích thước/fps, thời lượng hình so với tiếng (lệch ≤ 1 khung), loudness ±1 LU, true peak, khoảng lặng > 2 s, khung đen (bỏ qua đuôi trong suốt của file alpha), khung đứng hình, dung lượng; `--alpha-cuoi` đòi N giây cuối trong suốt. Ra `<ten>_soat.md` + `<ten>_luoi.jpg` (ảnh lưới 4x4 có mốc giờ). Thoát mã 1 nếu có lỗi.

Sau khi script qua, **Claude mở ảnh lưới để soát mắt**: chữ cắt mép, logo đọc được, khung lỗi, sai màu giữa các cảnh, phụ đề đè UI. Lỗi kỹ thuật phải sửa xong trước khi gửi — người dùng chỉ góp ý nội dung.

Cổng chốt (bản cuối): cong_soat qua; alpha đúng ý đồ (nếu có); soát lời (`hk-am-thanh/scripts/soat_loi_whisper.py`) nếu có voice; mọi dòng GOP_Y.md liên quan đã ✅. Báo người dùng điều gì **chưa** soát được (vd chưa thử trên phần mềm phát thật).

## Công thức xuất

**ProRes 4444 có alpha** (chuyển cảnh, stinger, overlay):
```
ffmpeg -i vao -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -alpha_bits 16 -vendor apl0 -c:a pcm_s24le ra_alpha.mov
```
`-vendor apl0` giúp các phần mềm dựng và vMix/OBS nhận như file Apple. ffprobe đọc lại thấy `yuva444p12le` — bình thường.

**ProRes 422 HQ** (master không alpha): `-c:v prores_ks -profile:v 3 -pix_fmt yuv422p10le -c:a pcm_s24le`.

**MP4 phát** : `-c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 320k -movflags +faststart`.

**Bản xem nhanh nhỏ dung lượng**: `scale=-2:720`, bitrate = `(MB_muc_tieu*8192/giay) - kbps_tieng`, chừa 5%. Bản xem có mốc giờ cho góp ý: `hk-quy-trinh-du-an/scripts/vong_gop_y.py goi`.

## Soát alpha — đừng tin mỗi pix_fmt

File đúng định dạng alpha vẫn có thể chỉ trong suốt vài khung cuối → người xem thấy "nền vẫn đen". Đo alpha từng khung:
```
python scripts/soat_alpha.py ra_alpha.mov --cuoi 2 --anh soat.png
```
In min/max alpha và % điểm trong suốt mỗi khung, thời lượng trong suốt cuối clip, cảnh báo nếu < 0,5 s; `--anh` ghép khung lên nền xanh lá (xanh = trong suốt).

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Nối đuôi trong suốt (không nén lại hình): `references/noi-duoi-trong-suot-khong-nen-lai-hinh.md`
- Đặt file alpha khi dùng: `references/dat-file-alpha-khi-dung.md`
