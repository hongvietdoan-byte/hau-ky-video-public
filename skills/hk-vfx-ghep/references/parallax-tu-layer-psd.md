# Parallax từ layer PSD

Tách layer (nền, nhân vật, logo) thành PNG bằng `psd-tools`, rồi mỗi layer di chuyển/zoom khác tốc độ, layer gần nhanh hơn:
```
ffmpeg -loop 1 -t 4 -i nen.png -loop 1 -t 4 -i nhan_vat.png -filter_complex "[0]scale=2112:-2,crop=1920:1080:x='96*t/4':y=60[b];[1]scale=iw*1.08:-2[c];[b][c]overlay=x='(W-w)/2-40*t/4':y=H-h" -r 30 parallax.mp4
```
Phần nền bị lộ sau nhân vật khi dịch: vá nền trước (inpaint ảnh), giữ độ dịch nhỏ.

