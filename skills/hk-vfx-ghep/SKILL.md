---
name: hk-vfx-ghep
description: VFX và ghép bằng ffmpeg: overlay, popup, che mờ bám vật (mặt, biển số), ổn định hình, ghép lên màn hình trong cảnh, parallax từ PSD, phông xanh, rung chớp theo beat. Dùng khi nhắc hiệu ứng, VFX, ghép, overlay, popup, che, blur, tracking, phông xanh.
---

# Hiệu ứng & ghép

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

## Overlay, popup

PNG/MOV alpha + `overlay` có `enable`; nảy vào bằng scale theo thời gian:
```
ffmpeg -i nen.mp4 -loop 1 -i the.png -filter_complex "[1]scale=640:-1,format=rgba,fade=in:st=12:d=0.25:alpha=1[p];[0][p]overlay=x=(W-w)/2:y=H-h-80:enable='between(t,12.0,15.5)'" -c:a copy ra.mp4
```
Chữ chuyển động (title, lower third): skill hk-motion, `tao_chu.py`. Ghi mốc mỗi popup vào JSON để skill hk-am-thanh đặt SFX pop trúng lúc hiện.

## Che vùng chạy theo vật thể

```
python scripts/che_mo.py vao.mp4 --hop hop.json --ra ra.mp4 --kieu mo --muc 25
python scripts/che_mo.py vao.mp4 --hop hop.json --ra ra.mp4 --kieu kham --muc 18
python scripts/che_mo.py vao.mp4 --theo-doi 1.0:800,400,220,120 --den 6.0 --ghi-hop hop.json
```
`hop.json`: `[{"t":1.0,"x":800,"y":400,"w":220,"h":120}, {"t":2.5,"x":1100,"y":380,"w":220,"h":120}]` (pixel của video gốc), giữa hai mốc nội suy thẳng. Kiểu: `mo` (mờ), `kham` (khảm ô), `kin` (tô màu `--mau`). Lấy toạ độ: Claude xem ảnh lưới khung (`fps=2,scale=...,tile`) và đọc vị trí, hoặc `--theo-doi` tự bám (cần OpenCV) rồi soát/sửa `hop.json`.
- Script xuất `<ra>_soat_che.jpg` (khung đỏ = vị trí vùng che, chỉ có trên ảnh soát) — **mở xem** vật cần che nằm trọn trong khung đỏ ở mọi ô; vật đổi hướng nhanh thì thêm mốc dày hơn. Chữ/logo bị khảm vẫn đọc được thì tăng `--muc` (khảm: 30–50).
- Che theo đối tượng (mọi cảnh có nhân vật/logo X), không theo danh sách khung gõ tay — danh sách tay hay sót.

## Motion graphics nhiều lớp

Particles, camera, parallax 2.5D, chữ động: dùng skill hk-motion (JSON sang video, chạy trên mọi máy có Python và ffmpeg).

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Chuyển cảnh có alpha: `references/chuyen-canh-co-alpha.md`
- Ổn định hình và ghép lên màn hình trong cảnh: `references/on-dinh-hinh-va-ghep-len-man-hinh-trong.md`
- Parallax từ layer PSD: `references/parallax-tu-layer-psd.md`
- Phông xanh: `references/phong-xanh.md`
- Hiệu ứng theo beat: `references/hieu-ung-theo-beat.md`
