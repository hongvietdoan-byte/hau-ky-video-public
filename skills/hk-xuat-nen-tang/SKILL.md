---
name: hk-xuat-nen-tang
description: Xuất một video ra nhiều bản cho từng nền tảng bằng một lệnh — YouTube 1080/4K, TikTok/Shorts/Reels 9:16, vuông 1:1, dọc 4:5, bản xem nhanh dưới 30 MB, master ProRes/ProRes alpha — tự đổi khung 16:9 sang 9:16/1:1 (nền mờ, cắt theo tâm, hoặc giữ trọn), vẽ vùng an toàn UI của app để soát chữ/phụ đề, và nhận file preset riêng của người dùng (màn LED sự kiện, kênh riêng). Dùng khi người dùng nhắc xuất cho TikTok/Reels/Shorts/YouTube, bản dọc, 9:16, vuông, đổi khung, reframe, vùng an toàn, safe area, nhiều phiên bản/định dạng, preset xuất, bản nhẹ để gửi.
---

# Xuất theo nền tảng

## Chuẩn bị

Chỉ cần ffmpeg/ffprobe (không cần numpy). Kiểm: `ffmpeg -version`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg`, macOS `brew install ffmpeg`, Ubuntu `sudo apt install ffmpeg`. Đường dẫn `scripts/...` tính từ thư mục skill này.

## Lệnh

```
python scripts/xuat_nen_tang.py --ds
python scripts/xuat_nen_tang.py ban.mp4 --preset youtube-1080 tiktok-9x16 xem-nhanh-30mb --ra xuat
python scripts/xuat_nen_tang.py ban.mp4 --preset tiktok-9x16 --khung cat --tam-x 0.62
python scripts/xuat_nen_tang.py ban.mp4 --preset reels-9x16 --soat-vung-an-toan --thoi-diem 12.5
python scripts/xuat_nen_tang.py ban.mp4 --preset-file preset_cua_toi.json --preset led-su-kien
```

| Preset | Kích thước | Ghi chú |
|---|---|---|
| youtube-1080 / youtube-4k | 1920x1080 / 3840x2160 | H.264 CRF 17–18, AAC 320k |
| tiktok-9x16, shorts-9x16, reels-9x16 | 1080x1920 | có vùng an toàn riêng từng app |
| vuong-1x1 / doc-4x5 | 1080x1080 / 1080x1350 | feed Facebook/Instagram |
| xem-nhanh-30mb | 1280x720 | bitrate tính theo dung lượng mục tiêu |
| master-prores / master-alpha | giữ nguyên | ProRes 422 HQ / 4444 có alpha |

## Đổi khung (`--khung`)

- `mo` (mặc định): hình gốc ở giữa, nền là chính nó phóng to + làm mờ. An toàn cho mọi cảnh, nhưng hình chính nhỏ.
- `cat`: cắt đầy khung; `--tam-x`/`--tam-y` (0–1) chọn tâm, ví dụ 0.62 lệch phải. Dùng khi hành động nằm một chỗ. Hành động di chuyển: tách đoạn theo cảnh (hk-cat-ghep), mỗi đoạn một tâm, rồi ghép.
- `vua`: giữ trọn hình, thêm viền đen.

Cách tốt nhất cho bản dọc: dựng chữ/phụ đề **riêng cho 9:16** (hk-phu-de `--doc`, hk-hieu-ung-chu `--kt 1080x1920`) chứ không co bản ngang. Chữ của bản ngang bị cắt khi `cat`.

## Vùng an toàn

`--soat-vung-an-toan` xuất ảnh PNG tại một thời điểm: khung vàng = vùng an toàn, đỏ = vùng giao diện app che (tên kênh, nút like, mô tả). Claude mở ảnh để soát chữ, logo, phụ đề không nằm trong vùng đỏ. Mốc vùng an toàn trong script là ước lượng chung; nền tảng đổi giao diện thường xuyên — người dùng có ảnh chụp app thật thì chỉnh lại trong file preset riêng.

## File preset riêng

```json
{
  "led-su-kien": {"w": 3840, "h": 1080, "fps": 50, "vcodec": "h264", "kbps": 40000, "akbps": 320},
  "kenh-noi-bo":  {"w": 1920, "h": 1080, "vcodec": "hevc", "muc_tieu_mb": 95, "akbps": 192,
                   "vung_an_toan": [0.05, 0.05, 0.05, 0.10]}
}
```
`vcodec`: h264 | hevc | prores | prores-alpha; chọn một trong `crf`, `kbps`, `muc_tieu_mb`; `vung_an_toan` = tỉ lệ mép trái, trên, phải, dưới. Lưu file này trong thư mục dự án (hoặc trong `brand.json` của dự án) để lần sau dùng lại.

## Sau khi xuất

Chạy cổng soát cho từng bản (skill hk-xuat-file-qc, `cong_soat.py`): loudness, kích thước, khung đen. Đăng lên nền tảng là việc công khai — chỉ làm khi người dùng đồng ý rõ ràng cho đúng bản đó.
