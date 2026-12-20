---
name: hk-hieu-ung-chu
description: Tạo chữ chuyển động cho video mà không cần phần mềm dựng — tiêu đề (nảy, trượt, gõ chữ, hiện mờ), lower third tên/chức danh, chữ nhảy theo nhịp (đếm ngược, từ khoá theo beat), xuất MOV nền trong suốt để chồng lên video hoặc đè thẳng vào video; font/màu theo brand của dự án; motion nhiều lớp, camera, parallax thì dùng skill hk-motion. Dùng khi người dùng nhắc title, tiêu đề, chữ động, kinetic typography, lower third, tên người chơi, đếm ngược, text animation, chữ theo nhạc, hoặc hiệu ứng chữ.
---

# Hiệu ứng chữ

## Chuẩn bị

Cần ffmpeg có libass (bản full), Python 3.9+. Kiểm: `ffmpeg -version`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg`; macOS `brew install ffmpeg`; Ubuntu `sudo apt install ffmpeg`. Đường dẫn `scripts/...` tính từ thư mục skill này.

## Lệnh

```
python scripts/tao_chu.py tieu-de "TRẬN CHUNG KẾT" --hieu-ung nay --dai 3 --ra chu/title.mov
python scripts/tao_chu.py lower-third "Nguyễn Văn A" --phu "Đội trưởng" --dai 4 --ra chu/lt_a.mov
python scripts/tao_chu.py nhip "BA|HAI|MỘT|VÀO TRẬN" --moc 0,0.5,1.0,1.5 --dai 2.5 --ra chu/dem.mov
python scripts/tao_chu.py tieu-de "HIGHLIGHT" --hieu-ung truot --len ban.mp4 --tu 4.0 --ra ban_chu.mp4
```
- Không `--len`: xuất ProRes 4444 nền trong suốt (`--kt 1080x1920` cho dọc) → chồng lên video bằng `overlay` (skill ghép hoặc lệnh dưới).
- `--hieu-ung`: `nay` (bật to rồi về), `truot` (trượt vào + mờ chuyển động), `go` (gõ từng chữ, con trỏ màu nhấn), `mo` (hiện dần, giãn chữ).
- `nhip`: mỗi chữ hiện đúng một mốc — lấy mốc từ dò nhịp (`cat_ghep.py beat`) để chữ trúng beat.
- `--kieu kieu.json` (lấy từ `brand.json` nếu có): `font`, `co`, `mau`, `mau_nhan`, `vien`, `do_vien`, `nen_lt` (màu thanh lower third), `in_hoa`.

Chồng file chữ trong suốt lên video tại giây 4:
```
ffmpeg -i ban.mp4 -itsoffset 4 -i chu/title.mov -filter_complex "[0][1]overlay=format=auto:eof_action=pass" -c:a copy ra.mp4
```

## Quy tắc chữ trên video

- Chữ hiện đủ lâu để đọc 2 lần: ~0,3 s/từ, tối thiểu 1,5 s.
- Chiều cao chữ tối thiểu ~4% chiều cao khung (≈ 45 px ở 1080p) cho MXH/màn lớn; có viền hoặc bóng khi nền nhiều chi tiết.
- Dọc 9:16: giữ chữ trong vùng an toàn (skill hk-xuat-nen-tang vẽ khung kiểm).
- Một khung tối đa 2 cỡ chữ, 2 màu chính + 1 màu nhấn; theo `brand.json` nếu dự án có.
- Animation vào 0,2–0,4 s, ra nhanh hơn vào; không để mọi chữ cùng một kiểu bật.

## Motion nhiều lớp

Cần camera, parallax, chữ động từng từ, chuyển cảnh, nhiều lớp ảnh: dùng skill hk-motion (dựng từ file JSON, không cần phần mềm dựng).

## Soát

Ghép thử lên nền xanh và xem vài khung:
```
ffmpeg -f lavfi -i color=0x00a000:s=1920x1080:r=30 -i chu/title.mov -filter_complex "[0][1]overlay=shortest=1,fps=4,scale=480:-2,tile=4x3" -frames:v 1 soat_chu.png
```
Kiểm dấu tiếng Việt (font phải có đủ dấu), không tràn mép, đúng màu.
