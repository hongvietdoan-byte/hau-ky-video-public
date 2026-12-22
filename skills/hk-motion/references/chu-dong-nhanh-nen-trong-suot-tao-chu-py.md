# Chữ động nhanh, nền trong suốt (`tao_chu.py`)

Khi chỉ cần một dòng chữ động, không cần cả file cảnh. Dựng bằng phụ đề ASS (libass của ffmpeg bản đầy đủ).
```
python scripts/tao_chu.py tieu-de "TRẬN CHUNG KẾT" --hieu-ung nay --dai 3 --ra chu/title.mov
python scripts/tao_chu.py lower-third "Nguyễn Văn A" --phu "Đội trưởng" --dai 4 --ra chu/lt_a.mov
python scripts/tao_chu.py nhip "BA|HAI|MỘT|VÀO TRẬN" --moc 0,0.5,1.0,1.5 --dai 2.5 --ra chu/dem.mov
python scripts/tao_chu.py tieu-de "HIGHLIGHT" --hieu-ung truot --len ban.mp4 --tu 4.0 --ra ban_chu.mp4
```
- Không `--len`: xuất ProRes 4444 nền trong suốt (`--kt 1080x1920` cho dọc). Chồng lên video tại giây 4: `ffmpeg -i ban.mp4 -itsoffset 4 -i chu/title.mov -filter_complex "[0][1]overlay=format=auto:eof_action=pass" -c:a copy ra.mp4`.
- `--hieu-ung`: `nay` (bật to rồi về), `truot` (trượt vào, mờ chuyển động), `go` (gõ từng chữ), `mo` (hiện dần, giãn chữ).
- `nhip`: mỗi chữ hiện đúng một mốc; lấy mốc từ dò nhịp (`cat_ghep.py beat`) để chữ trúng beat.
- `--kieu kieu.json` (hoặc mục `hieu_ung_chu` trong `brand.json`): `font`, `co`, `mau`, `mau_nhan`, `vien`, `do_vien`, `nen_lt`, `in_hoa`.
- Soát: ghép thử lên nền xanh và xem vài khung; kiểm dấu tiếng Việt, không tràn mép, đúng màu.

