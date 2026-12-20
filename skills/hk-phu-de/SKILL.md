---
name: hk-phu-de
description: Làm phụ đề tự động — chép lời bằng Whisper ra mốc từng chữ, sửa chính tả, chia dòng tiếng Việt không tách từ ghép, xuất SRT và ASS, 10 kiểu phụ đề theo trend có tên (chữ nảy vàng, từng chữ to, ô màu sau chữ, karaoke, gõ chữ, tô từ khoá, tối giản, neon game, bản tin, đổi màu), tô màu từ khoá/con số, emoji tự gợi ý theo lời, chữ nằm sau người, font/màu theo brand, burn vào video hoặc giao file riêng. Dùng khi người dùng nhắc phụ đề, sub, caption, subtitle, SRT, ASS, chữ chạy theo lời, karaoke, burn sub, phụ đề TikTok/Reels/Shorts, caption kiểu trend, chữ sau lưng người, hoặc khi video có lời thoại/voice.
---

# Phụ đề

## Chuẩn bị

Cần ffmpeg (có libass — bản full của gyan.dev/Homebrew/apt đều có), Python 3.9+; chép lời cần faster-whisper. Kiểm: `ffmpeg -filters | findstr ass` (Windows) / `grep ass`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user faster-whisper`; macOS `brew install ffmpeg` + pip trong venv; Ubuntu `sudo apt install ffmpeg` + pip. Lần đầu chạy Whisper sẽ tải mô hình (~0,5 GB với `small`). Đường dẫn `scripts/...` tính từ thư mục skill này. Windows: `py -X utf8 scripts\phu_de.py ...`.

Font: các kiểu dùng Be Vietnam Pro (miễn phí, đủ dấu tiếng Việt). Khi burn, script tự dùng bộ font Việt hoá đi kèm skill hk-motion (`hk-motion/assets/fonts`, 31 họ font giấy phép OFL), không cần cài font vào máy. Font tĩnh dùng được trong phụ đề: Be Vietnam Pro, Barlow, Kanit, Chakra Petch, Charm, Anton, Bungee, Paytone One, Pacifico, Patrick Hand, Lobster, Sriracha, Itim (gọi `"Kanit Black"`, `"Anton"`...). Font riêng: `--thu-muc-font thu_muc`.

## Quy trình

1. **Chép lời** (tạo `<ten>_chu.json`, mỗi chữ có mốc):
   ```
   python scripts/phu_de.py chep video.mp4 --lang vi --model small --mau nay-vang
   ```
   Tiếng ồn/nhạc lớn: `--model medium`, hoặc chép từ stem voice nếu có.
2. **Sửa chính tả** trong `_chu.json`: tên riêng, thuật ngữ, từ lóng game (Whisper hay sai những từ này). Hỏi người dùng danh sách tên riêng nếu chưa có.
3. **Chọn kiểu** (`python scripts/phu_de.py kieu` liệt kê). Người dùng gửi clip mẫu thì Claude xem vài khung có chữ của mẫu rồi chọn kiểu gần nhất, chỉnh màu/font qua `--kieu`.
4. **Dựng lại phụ đề** từ file đã sửa (không chép lại):
   ```
   python scripts/phu_de.py dung video_chu.json --video video.mp4 --mau hop-mau --tu-ghep "Thế Giới Mở,Mùa Giải Mới" --tu-khoa "100 triệu,miễn phí" --emoji
   ```
   Ra `.srt`, `.ass`, `_cau.json` (danh sách dòng + emoji). Khung dọc/ngang tự nhận theo video.
5. **Emoji** (nếu dùng `--emoji`): Claude đọc `_cau.json`, giữ emoji hợp nghĩa, bỏ cái gượng, thêm ở dòng đáng nhấn. Ít thôi: khoảng 1 emoji mỗi 3–5 dòng. Ghi emoji dạng ký tự (🔥) hoặc mã hex (1f525).
6. **Burn**:
   ```
   python scripts/phu_de.py burn video.mp4 video.ass [--tai-emoji] [--ra ra.mp4]
   ```
   Emoji vẽ bằng ảnh Twemoji (libass không vẽ được emoji màu). Ảnh chưa có sẵn thì cần `--tai-emoji` để tải về `assets/emoji/` (hỏi người dùng trước; Twemoji giấy phép CC-BY 4.0, ghi nguồn khi đăng nếu nền tảng yêu cầu), hoặc `--thu-muc-emoji` chứa ảnh `<mã>.png` riêng.
   Giao YouTube/nền tảng có ô phụ đề: gửi `.srt` riêng.

## Kiểu có tên (`--mau`)

| Tên | Dáng | Hợp với |
|---|---|---|
| `nay-vang` | Cả câu, chữ đang nói nảy vàng, in hoa, giữa | Review, nói chuyện, KOL |
| `tung-chu-to` | Mỗi lần một chữ rất to | Hook, nhịp nhanh, câu chốt |
| `hop-mau` | Ô màu sau chữ đang nói | Nền rối, gameplay |
| `karaoke-xanh` | Màu chạy theo lời | MV, kể chuyện |
| `go-chu` | Chữ hiện dần như gõ | Tâm sự, kể chuyện |
| `tu-khoa-do` | Câu đứng yên, từ khoá và số đỏ to | Mẹo, giáo dục, số liệu |
| `toi-gian` | Nhỏ, bóng mềm, chữ thường | Vlog, phim ngắn |
| `game-neon` | Viền phát sáng, chữ nói đổi neon | Gameplay, esports |
| `tin-tuc` | Dải nền đen mờ | Bản tin, thông báo |
| `doi-mau` | Chữ nói đổi vàng/xanh/hồng | Giải trí, trend |

Chỉnh thêm: `--kieu-chu` (thuong, karaoke, nay, tung-chu, hop-nen, go-chu, nhan-tu-khoa, doi-mau), `--vi-tri duoi|giua|tren`, `--hai-dong`, `--toi-da-ky-tu`, `--kieu kieu.json` (nhận cả `brand.json` mục `phu_de`), ví dụ:
```json
{"font": "Be Vietnam Pro ExtraBold", "co": 84, "mau": "#FFFFFF", "mau_nhan": "#FF2D55", "vien": "#000000",
 "do_vien": 6, "bong": 2, "in_hoa": true, "vi_tri": "giua", "vao": "nay", "mo_vien": 0, "mau_tu_khoa": "#FFD400"}
```
Cỡ chữ và lề trong kiểu tính cho 1080x1920; khung khác tự quy đổi. Vị trí `duoi` ở khung dọc đặt cao hơn mép dưới 520 px để tránh nút bấm của app.

## Ngắt dòng tiếng Việt

Không tách từ ghép (`vô địch`, `đội tuyển`, `giải thưởng`… danh sách ở `references/tu_ghep.txt`, thêm của dự án bằng `--tu-ghep`), không tách tên riêng viết hoa liền nhau, không tách số khỏi đơn vị (`100 triệu`), không để giới từ cuối dòng (`của`, `cho`, `với`…) hay trợ từ đầu dòng (`nhé`, `luôn`, `rồi`…); ưu tiên ngắt ở dấu phẩy, chỗ ngừng nói, trước liên từ. Một dòng hiện tối đa 3,5 s, không vắt qua chỗ nghỉ dài. Thấy dòng ngắt sai: thêm cụm đó vào `--tu-ghep` rồi chạy lại `dung`.

## Chữ nằm sau người

Chữ to đặt giữa khung, người đi qua phía trước chữ:
```
python scripts/tach_nen.py video.mp4 --ra video_nguoi.mp4          # cần rembg, hỏi trước khi cài
python scripts/phu_de.py burn video.mp4 video.ass --sau-nguoi video_nguoi.mp4
```
Hợp với kiểu `tung-chu-to` hoặc chữ hook vị trí `giua`/`tren`, người đứng trước nền rõ. Tách chậm (0,1–0,5 s mỗi khung trên CPU): làm cho clip ngắn hoặc chỉ đoạn hook (`--tu`, `--den`). Mô hình `u2net_human_seg` (mặc định) tách người tốt hơn `u2netp`. Xem khung kết quả: viền tóc lem hoặc chữ biến mất hẳn sau người là dấu hiệu cần đổi vị trí chữ.

## Soát

- Lấy vài khung có phụ đề: `ffmpeg -ss 12 -i video_phude.mp4 -frames:v 1 kt.png` và mở xem: dấu tiếng Việt đủ, không tràn mép, không đè logo/chữ khác, emoji không che mặt.
- Phụ đề lệch lời: sửa mốc trong `_chu.json`, không sửa file ASS.
