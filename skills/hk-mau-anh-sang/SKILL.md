---
name: hk-mau-anh-sang
description: Màu và ánh sáng: chuẩn hoá Rec.709 (HDR sang SDR), grade theo LUT hoặc brand.json, khớp màu nhiều shot bằng LUT tự sinh, giữ chữ logo đọc được trên nền động. Dùng khi nhắc màu, grade, LUT, màu lệch, bị tối, khớp màu shot, HDR, màn LED.
---

# Màu & ánh sáng

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

## Bộ nhận diện (brand.json) — tuỳ chọn

Dự án có quy định màu/font/logo thì đặt `brand.json` ở gốc thư mục dự án, theo mẫu `references/brand_mau.json`. Không có thì dùng mặc định trung tính và hỏi người dùng tông mong muốn. Các skill tự tìm file này cạnh file đang làm và đọc mục của mình (phụ đề, chữ động, motion, độ lớn tiếng, xuất); LUT và logo áp ở `xuat_nen_tang.py --hoan-thien`. Màu cấm (`mau.cam`), cỡ chữ tối thiểu, viền logo khi nhỏ cũng nằm ở đây — soát theo đó.

## Quy trình

1. **Chuẩn hoá nguồn về Rec.709 SDR**:
   ```
   ffprobe -v error -select_streams v:0 -show_entries stream=color_space,color_transfer,color_primaries -of csv=p=0 clip.mp4
   ```
   `smpte2084` (HDR10) hoặc `arib-std-b67` (HLG) → tone-map (HLG: `tin=arib-std-b67`). Nguồn không gắn nhãn màu thì phải ghi rõ `tin/min/pin` như dưới:
   ```
   ffmpeg -i hdr.mp4 -vf "zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p" sdr.mp4
   ```
2. **Cân màu trước, grade sau**. Cân: trắng/đen/trung tính đúng (`colorbalance`, `eq`, `colorlevels`); grade: tông chung.
   ```
   ffmpeg -i shot.mp4 -vf "eq=contrast=1.05:saturation=1.08,colorbalance=rs=-0.03:bs=0.04" ra.mp4
   ffmpeg -i shot.mp4 -vf "lut3d='tong.cube':interp=tetrahedral" ra.mp4
   ```
   LUT quá mạnh: trộn với bản gốc — `split[a][b];[b]lut3d='tong.cube'[g];[a][g]blend=all_mode=normal:all_opacity=0.8`.
3. **Khớp màu nhiều shot** theo shot chuẩn (hero):
   ```
   python scripts/khop_mau.py hero.mp4 shot2.mp4 shot3.mp4 --ra luts --manh 0.8 --so-sanh
   python scripts/khop_mau.py hero.png shot2.mp4 --ra luts --ap
   ```
   Sinh `luts/<shot>_khop.cube` cho từng shot (khớp trung bình + tương phản từng kênh), `--ap` áp luôn, `--so-sanh` xuất ảnh hero | trước | sau — Claude mở ảnh để soát. Sửa được lệch tông, sáng tối, ám màu chung; không sửa màu từng vật. Áp LUT khớp **trước** LUT tông chung.
4. **Hạt chung** sau grade giúp các nguồn liền nhau: `noise=alls=6:allf=t` (clip AI, ảnh tĩnh, render 3D).
5. **Soát bằng scope** — xuất ảnh waveform để đọc:
   ```
   ffmpeg -ss 12 -i ra.mp4 -frames:v 1 -vf "split[a][b];[b]waveform=g=green:fl=numbers,scale=iw:ih/2[w];[a][w]vstack" scope.png
   ```
   Đen không chìm hết dưới 16, trắng không cháy diện lớn trên 235 (thang 8-bit giới hạn TV).

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Chữ và logo đọc được: `references/chu-va-logo-doc-duoc.md`
- Màn LED sự kiện: `references/man-led-su-kien.md`
- Ánh sáng giả khi ghép: `references/anh-sang-gia-khi-ghep.md`
- Tuỳ chọn: phần mềm dựng: `references/tuy-chon-phan-mem-dung.md`
