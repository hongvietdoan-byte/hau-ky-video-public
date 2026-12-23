---
name: hk-xuat-nen-tang
description: Một lệnh xuất nhiều bản cho từng nền tảng: YouTube, TikTok, Shorts, Reels 9:16, vuông, 4:5, bản nhẹ dưới 30 MB, ProRes; tự đổi khung, vẽ vùng an toàn, preset riêng. Dùng khi nhắc xuất cho nền tảng, bản dọc, 9:16, vùng an toàn, nhiều định dạng, bản nhẹ để gửi.
---

# Xuất theo nền tảng

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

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

## Hoàn thiện một lượt (nên dùng cho bản giao)

Từ **bản sạch không chữ** (sau cắt ghép, VFX), một lệnh làm màu, logo, phụ đề đúng cỡ từng khung, chuẩn độ lớn tiếng, đổi khung và mã hoá **một lần cho mỗi nền tảng** (thay vì 5 đến 6 lần nén lại qua từng skill: nhanh hơn, không mất chất lượng dần):

```
python scripts/xuat_nen_tang.py ban_sach.mp4 --hoan-thien --phu-de loi_chu.json --ra xuat
```

`--hoan-thien` lấy mặc định từ `brand.json` của dự án (`mau_anh.lut`, `manh_lut`, `logo.*`, `am_thanh.lufs`, `xuat.preset`); ghi rõ thì thắng: `--lut`, `--manh-lut`, `--logo`, `--logo-vi-tri`, `--logo-px`, `--lufs`, `--phu-de x_chu.json|x.ass`, `--phu-de-mau nay-vang`. Bản dọc bám mặt: `doi_khung.py ... --chi-bo-loc` rồi `--khung-file x_bo_loc.json`. Emoji của phụ đề và chữ sau người vẫn đóng bằng hk-phu-de `burn`. Chi tiết: `references/hoan-thien-mot-luot.md`.

## Ảnh bìa

```
python scripts/anh_bia.py chon ban.mp4 [--so 6]
python scripts/anh_bia.py tao --anh ban_bia/ung_vien_02.png --chu "PHA XỬ LÝ *ĐỈNH NHẤT*" --khung 16:9 --ra bia_yt.jpg
```
`chon` ra tờ khung ứng viên (nét, đủ sáng, không đang chuyển cảnh); Claude xem, chọn khung có chủ thể rõ và chỗ trống cho chữ. `tao`: khổ `16:9`, `9:16`, `1:1`, `4:5`; `*...*` tô màu nhấn; màu, font theo brand.json; `--vi-tri`, `--tam x,y`. Soát `_xem_nho.jpg` (cỡ lưới video). Chữ 2 đến 6 từ.

## Đổi khung (`--khung`)

- `mo` (mặc định): hình gốc ở giữa, nền là chính nó phóng to + làm mờ. An toàn cho mọi cảnh, nhưng hình chính nhỏ.
- `cat`: cắt đầy khung; `--tam-x`/`--tam-y` (0–1) chọn tâm, ví dụ 0.62 lệch phải. Dùng khi hành động nằm một chỗ. Hành động di chuyển: tách đoạn theo cảnh (hk-cat-ghep), mỗi đoạn một tâm, rồi ghép.
- `vua`: giữ trọn hình, thêm viền đen.

Cách tốt nhất cho bản dọc: dựng chữ/phụ đề **riêng cho 9:16** (hk-phu-de `--doc`, hk-motion `tao_chu.py --kt 1080x1920`) chứ không co bản ngang. Chữ của bản ngang bị cắt khi `cat`.

## Vùng an toàn

`--soat-vung-an-toan` xuất ảnh PNG tại một thời điểm: khung vàng = vùng an toàn, đỏ = vùng giao diện app che (tên kênh, nút like, mô tả). Claude mở ảnh để soát chữ, logo, phụ đề không nằm trong vùng đỏ. Mốc vùng an toàn trong script là ước lượng chung; nền tảng đổi giao diện thường xuyên — người dùng có ảnh chụp app thật thì chỉnh lại trong file preset riêng.

## Sau khi xuất

Chạy cổng soát cho từng bản (skill hk-xuat-file-qc, `cong_soat.py`): loudness, kích thước, khung đen. Đăng lên nền tảng là việc công khai — chỉ làm khi người dùng đồng ý rõ ràng cho đúng bản đó.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- File preset riêng: `references/file-preset-rieng.md`
- Hoàn thiện một lượt (thứ tự lọc, brand.json, đổi khung bám mặt): `references/hoan-thien-mot-luot.md`
