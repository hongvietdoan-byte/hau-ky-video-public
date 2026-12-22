# File preset riêng

```json
{
  "led-su-kien": {"w": 3840, "h": 1080, "fps": 50, "vcodec": "h264", "kbps": 40000, "akbps": 320},
  "kenh-noi-bo":  {"w": 1920, "h": 1080, "vcodec": "hevc", "muc_tieu_mb": 95, "akbps": 192,
                   "vung_an_toan": [0.05, 0.05, 0.05, 0.10]}
}
```
`vcodec`: h264 | hevc | prores | prores-alpha; chọn một trong `crf`, `kbps`, `muc_tieu_mb`; `vung_an_toan` = tỉ lệ mép trái, trên, phải, dưới. Lưu file này trong thư mục dự án (hoặc trong `brand.json` của dự án) để lần sau dùng lại.

