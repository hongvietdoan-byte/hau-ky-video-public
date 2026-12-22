# Nối đuôi trong suốt (không nén lại hình)

```
python scripts/them_duoi_trong_suot.py ban_alpha.mov ban_alpha_duoi.mov --duoi 1.5 --cat-tu 88.0 --ra-ngan chuyen_canh.mov
```
Hình cũ copy nguyên (concat demuxer), đuôi `color=black@0` ProRes 4444; tiếng fade-out ngắn ở điểm hết hình cũ, đệm im lặng tới hết đuôi; `--ra-ngan` cắt riêng đoạn chuyển cảnh làm stinger. Soát lossless:
```
ffmpeg -i cu.mov -map 0:v -f framemd5 a.md5
ffmpeg -i moi.mov -map 0:v -frames:v <N> -f framemd5 b.md5
```

