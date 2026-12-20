---
name: hk-xuat-file-qc
description: Xuất file master và tự soát chất lượng trước khi gửi người dùng — cổng soát tự động (kích thước, fps, lệch tiếng-hình, loudness, true peak, khoảng lặng, khung đen, khung đứng, dung lượng) ra báo cáo + ảnh lưới; ProRes 4444 có kênh trong suốt (alpha) cho chuyển cảnh/stinger/overlay, đo alpha từng khung, nối đuôi trong suốt không nén lại, soát lossless bằng framemd5. Dùng khi người dùng nhắc xuất file, render, master, ProRes, MOV, alpha, nền trong suốt, "nền vẫn đen", stinger, soát/QC, kiểm lỗi kỹ thuật, hoặc trước khi gửi bất kỳ bản nào.
---

# Xuất file & soát chất lượng

## Chuẩn bị

Cần ffmpeg/ffprobe; `cong_soat.py` và `soat_alpha.py` cần thêm numpy. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài (Windows `winget install -e --id Gyan.FFmpeg`, `py -m pip install --user numpy`; macOS `brew install ffmpeg`; Ubuntu `sudo apt install ffmpeg python3-numpy`). Đường dẫn `scripts/...` tính từ thư mục skill này. Bản cho từng nền tảng (9:16, 1:1, 4K…): skill hk-xuat-nen-tang nếu có.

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

## Nối đuôi trong suốt (không nén lại hình)

```
python scripts/them_duoi_trong_suot.py ban_alpha.mov ban_alpha_duoi.mov --duoi 1.5 --cat-tu 88.0 --ra-ngan chuyen_canh.mov
```
Hình cũ copy nguyên (concat demuxer), đuôi `color=black@0` ProRes 4444; tiếng fade-out ngắn ở điểm hết hình cũ, đệm im lặng tới hết đuôi; `--ra-ngan` cắt riêng đoạn chuyển cảnh làm stinger. Soát lossless:
```
ffmpeg -i cu.mov -map 0:v -f framemd5 a.md5
ffmpeg -i moi.mov -map 0:v -frames:v <N> -f framemd5 b.md5
```

## Đặt file alpha khi dùng

- **Phần mềm dựng (DaVinci Resolve, CapCut bản máy tính...)**: file alpha ở track TRÊN, cảnh sau ở track DƯỚI và bắt đầu trước khi chuyển cảnh mở ra. Trình phát thường (VLC, Windows) hiện nền đen chỗ trong suốt — không phải lỗi.
- **vMix / OBS**: thêm làm Stinger, đặt Transition Point ≈ lúc khung che kín màn hình (đo trên ảnh lưới).
- Gửi kèm ảnh nền xanh từ `soat_alpha.py --anh` để người dùng thấy ngay phần trong suốt.
