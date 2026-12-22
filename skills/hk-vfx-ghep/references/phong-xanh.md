# Phông xanh

```
ffmpeg -i xanh.mp4 -vf "chromakey=0x00b140:0.12:0.08,despill=type=green" -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -alpha_bits 16 key.mov
```
Luôn despill, soát tóc/viền trên cả nền tối lẫn sáng (ghép lên `color=white` và `color=black`).

