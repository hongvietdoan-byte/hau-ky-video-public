---
name: hk-vfx-ghep
description: Hiệu ứng và ghép hình tự động bằng ffmpeg/Python — chuyển cảnh có alpha, overlay/popup (thẻ người chơi, bản đồ, vé, logo nhà tài trợ), che mờ/khảm/tô kín vùng chạy theo vật thể (kiểm duyệt, biển số, mặt người, chữ chưa công bố), ổn định hình, ghép nội dung lên màn hình/billboard trong cảnh, parallax từ layer PSD, tách phông xanh, rung/flash/zoom theo beat; motion nhiều lớp thì dùng skill hk-motion. Dùng khi người dùng nhắc hiệu ứng, VFX, ghép, composite, overlay, popup, che/blur/kiểm duyệt, tracking, ổn định, parallax, PSD, phông xanh, key, shake/flash theo nhạc.
---

# Hiệu ứng & ghép

## Chuẩn bị

Cần ffmpeg/ffprobe. Tự bám theo vật thể cần thêm `opencv-python`; đọc layer PSD cần `psd-tools` — **hỏi người dùng trước khi cài** (`pip install opencv-python`, `pip install psd-tools`). Đường dẫn `scripts/...` tính từ thư mục skill này. Mọi bước làm bằng script để dựng lại được khi người dùng góp ý.

**Windows — đường dẫn trong bộ lọc ffmpeg** (`lut3d=`, `subtitles=`, `ass=`, `movie=`, `drawtext=fontfile=`): dùng `/` và thoát dấu hai chấm của ổ đĩa, `lut3d='C\:/du_an/luts/a.cube'`; hoặc `cd` vào thư mục dự án rồi dùng đường dẫn tương đối (`lut3d='luts/a.cube'`). Script trong bộ này tự làm việc đó.

## Chuyển cảnh có alpha

- Dựng chuyển cảnh thành ProRes 4444 có alpha, phần cuối **trong suốt đủ lâu** (≥ 1 s) để cảnh sau lộ ra. Soát và nối đuôi: skill hk-xuat-file-qc (`soat_alpha.py`, `them_duoi_trong_suot.py`).
- Ghép thử lên nền màu để soát:
  ```
  ffmpeg -f lavfi -i color=0x00c000:s=1920x1080:r=30 -i chuyen_canh.mov -filter_complex "[0][1]overlay=format=auto:shortest=1" thu.mp4
  ```
- Chuyển cảnh đơn giản giữa hai đoạn (mờ, đen, trượt, zoom): skill hk-cat-ghep (`xfade`).

## Overlay, popup

PNG/MOV alpha + `overlay` có `enable`; nảy vào bằng scale theo thời gian:
```
ffmpeg -i nen.mp4 -loop 1 -i the.png -filter_complex "[1]scale=640:-1,format=rgba,fade=in:st=12:d=0.25:alpha=1[p];[0][p]overlay=x=(W-w)/2:y=H-h-80:enable='between(t,12.0,15.5)'" -c:a copy ra.mp4
```
Chữ chuyển động (title, lower third): skill hk-hieu-ung-chu. Ghi mốc mỗi popup vào JSON để skill hk-am-thanh đặt SFX pop trúng lúc hiện.

## Che vùng chạy theo vật thể

```
python scripts/che_mo.py vao.mp4 --hop hop.json --ra ra.mp4 --kieu mo --muc 25
python scripts/che_mo.py vao.mp4 --hop hop.json --ra ra.mp4 --kieu kham --muc 18
python scripts/che_mo.py vao.mp4 --theo-doi 1.0:800,400,220,120 --den 6.0 --ghi-hop hop.json
```
`hop.json`: `[{"t":1.0,"x":800,"y":400,"w":220,"h":120}, {"t":2.5,"x":1100,"y":380,"w":220,"h":120}]` (pixel của video gốc), giữa hai mốc nội suy thẳng. Kiểu: `mo` (mờ), `kham` (khảm ô), `kin` (tô màu `--mau`). Lấy toạ độ: Claude xem ảnh lưới khung (`fps=2,scale=...,tile`) và đọc vị trí, hoặc `--theo-doi` tự bám (cần OpenCV) rồi soát/sửa `hop.json`.
- Script xuất `<ra>_soat_che.jpg` (khung đỏ = vị trí vùng che, chỉ có trên ảnh soát) — **mở xem** vật cần che nằm trọn trong khung đỏ ở mọi ô; vật đổi hướng nhanh thì thêm mốc dày hơn. Chữ/logo bị khảm vẫn đọc được thì tăng `--muc` (khảm: 30–50).
- Che theo đối tượng (mọi cảnh có nhân vật/logo X), không theo danh sách khung gõ tay — danh sách tay hay sót.

## Ổn định hình và ghép lên màn hình trong cảnh

- Rung cả khung:
  ```
  ffmpeg -i rung.mp4 -vf vidstabdetect=shakiness=6:result=tf.trf -f null -
  ffmpeg -i rung.mp4 -vf vidstabtransform=input=tf.trf:smoothing=20,unsharp=5:5:0.8 on_dinh.mp4
  ```
  (cần ffmpeg có libvidstab; bản Gyan full và Homebrew có sẵn — kiểm `ffmpeg -filters | findstr vidstab`.)
- Ghép nội dung vào màn hình/billboard tĩnh: `perspective` với 4 góc (đo từ ảnh khung):
  ```
  ffmpeg -i canh.mp4 -i noi_dung.mp4 -filter_complex "[1]scale=1920:1080,format=rgba,pad=iw:ih:0:0:color=black@0,perspective=x0=0:y0=0:x1=1920:y1=0:x2=0:y2=1080:x3=1920:y3=1080:sense=destination[n];[0][n]overlay" ra.mp4
  ```
  Đổi `x0..y3` thành 4 góc màn hình trong cảnh (trên trái, trên phải, dưới trái, dưới phải). Màn hình di chuyển: bám 4 góc bằng OpenCV (`findHomography` + `warpPerspective`), hỏi trước khi cài. Sau khi ghép: khớp sáng/màu và thêm hạt (skill hk-mau-anh-sang).

## Parallax từ layer PSD

Tách layer (nền, nhân vật, logo) thành PNG bằng `psd-tools`, rồi mỗi layer di chuyển/zoom khác tốc độ, layer gần nhanh hơn:
```
ffmpeg -loop 1 -t 4 -i nen.png -loop 1 -t 4 -i nhan_vat.png -filter_complex "[0]scale=2112:-2,crop=1920:1080:x='96*t/4':y=60[b];[1]scale=iw*1.08:-2[c];[b][c]overlay=x='(W-w)/2-40*t/4':y=H-h" -r 30 parallax.mp4
```
Phần nền bị lộ sau nhân vật khi dịch: vá nền trước (inpaint ảnh), giữ độ dịch nhỏ.

## Phông xanh

```
ffmpeg -i xanh.mp4 -vf "chromakey=0x00b140:0.12:0.08,despill=type=green" -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -alpha_bits 16 key.mov
```
Luôn despill, soát tóc/viền trên cả nền tối lẫn sáng (ghép lên `color=white` và `color=black`).

## Hiệu ứng theo beat

Mốc beat: `hk-cat-ghep/scripts/cat_ghep.py beat nhac.wav` (DSP, không cần AI). Từ mốc:
- **Flash**: `eq=brightness=0.25:enable='between(t,4.00,4.06)+between(t,8.00,8.06)'`.
- **Zoom đập**: `zoompan` hoặc `scale` theo biểu thức quanh mốc, rồi `crop` về khung gốc.
- **Rung**: `crop=iw-40:ih-40:x='20+16*sin(t*90)*between(t,4.0,4.2)':y='20+12*cos(t*80)*between(t,4.0,4.2)',scale=1920:1080`.
Rơi vào kick/snare, không rơi trên hi-hat; tối đa ~3 flash/giây (khó chịu, rủi ro với người nhạy cảm ánh sáng).

## Motion graphics nhiều lớp

Particles, camera, parallax 2.5D, chữ động: dùng skill hk-motion (JSON sang video, chạy trên mọi máy có Python và ffmpeg).
