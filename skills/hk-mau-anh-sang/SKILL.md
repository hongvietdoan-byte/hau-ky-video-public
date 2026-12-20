---
name: hk-mau-anh-sang
description: Màu và ánh sáng tự động bằng ffmpeg + numpy — chuẩn hoá nguồn về Rec.709 (tone-map HDR sang SDR), cân màu rồi grade theo tông bộ nhận diện (LUT .cube, brand.json), khớp màu nhiều shot theo shot chuẩn (clip AI, nhiều máy quay, gameplay lệch tông) bằng LUT tự sinh, ánh sáng giả khi ghép (glow, light wrap), giữ chữ/logo đọc được trên nền động và màn LED sự kiện, soát bằng waveform. Dùng khi người dùng nhắc màu, grade, LUT, tông màu, ánh sáng, "màu lệch", "bị tối", "chữ/logo chìm", HDR/SDR, màn LED, khớp màu shot, bộ nhận diện, brand color.
---

# Màu & ánh sáng

## Chuẩn bị

Cần ffmpeg/ffprobe; `khop_mau.py` cần thêm numpy. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài (Windows `winget install -e --id Gyan.FFmpeg`, `py -m pip install --user numpy`; macOS `brew install ffmpeg`; Ubuntu `sudo apt install ffmpeg python3-numpy`). Đường dẫn `scripts/...` tính từ thư mục skill này.

**Windows — đường dẫn trong bộ lọc ffmpeg** (`lut3d=`, `subtitles=`, `ass=`, `movie=`, `drawtext=fontfile=`): dùng `/` và thoát dấu hai chấm của ổ đĩa, `lut3d='C\:/du_an/luts/a.cube'`; hoặc `cd` vào thư mục dự án rồi dùng đường dẫn tương đối (`lut3d='luts/a.cube'`). Script trong bộ này tự làm việc đó.

## Bộ nhận diện (brand.json) — tuỳ chọn

Dự án có quy định màu/font/logo thì đặt `brand.json` ở gốc thư mục dự án, theo mẫu `references/brand_mau.json`. Không có thì dùng mặc định trung tính và hỏi người dùng tông mong muốn. Các skill khác đọc mục của mình trong cùng file: `phu_de.py --kieu brand.json`, `tao_chu.py --kieu brand.json`, `xuat_nen_tang.py --preset-file brand.json`. Màu cấm (`mau.cam`), cỡ chữ tối thiểu, viền logo khi nhỏ cũng nằm ở đây — soát theo đó.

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

## Chữ và logo đọc được

- Logo nhỏ (dưới ~120 px chiều cao ở 1080p) trên nền nhiều chi tiết: thêm viền 4–6 px màu tương phản hoặc tấm nền mờ phía sau.
- Chữ trên nền động: cỡ tối thiểu ~40 px ở 1080p, có viền hoặc bóng; tránh font mảnh; số liệu dùng font số dày.
- Bản dọc 9:16: chữ to hơn ~1,4 lần so với bản ngang, tránh vùng giao diện app (skill hk-xuat-nen-tang).

## Màn LED sự kiện

LED sáng và gắt hơn màn dựng: nâng đen lên ~16–20/255 (`colorlevels=romin=0.07:gomin=0.07:bomin=0.07`), tránh trắng cháy diện lớn, tránh đỏ bão hoà diện lớn (nhấp nháy khi camera quay lại), chữ to hơn mức bình thường. Hỏi người dùng độ phân giải/tỉ lệ màn LED để làm preset riêng.

## Ánh sáng giả khi ghép

- **Glow** chữ/logo: `split[a][b];[b]gblur=sigma=12,eq=brightness=0.05[g];[a][g]blend=all_mode=screen`.
- **Light wrap**: làm mờ nền, nhân với viền alpha của lớp trước, cộng lên — vật ghép "ăn" vào nền. Lệnh ghép chi tiết: skill hk-vfx-ghep.
- Nội dung ghép lên màn hình/billboard trong cảnh thường quá sạch: giảm bão hoà 5–10%, thêm chút hạt, khớp độ sáng biển thật.
- Phông xanh: khử tràn xanh (`despill`) sau key, rồi mới chỉnh màu người.

## Tuỳ chọn: phần mềm dựng

Nếu người dùng muốn chỉnh tiếp trong phần mềm khác (DaVinci Resolve bản miễn phí, CapCut), LUT `.cube` từ skill này nạp thẳng được ở đó; không bắt buộc.
