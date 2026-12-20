---
name: hk-quy-trinh-du-an
description: Quy trình để Claude Code tự dựng trọn một sản phẩm video tới bản final, người dùng chỉ góp ý — đặt thư mục, đánh số script để dựng lại được, đặt tên phiên bản, gói duyệt mỗi phiên bản (bản xem nhẹ có mốc giờ, ảnh lưới, danh sách thay đổi), ghi góp ý theo mốc thời gian, sửa và render lại, bàn giao giữa các phiên/máy, dọn file an toàn; kèm công thức cho trailer game, gameplay highlight, video MXH dọc 9:16, intro/stinger sự kiện, phim AI. Dùng khi người dùng bắt đầu, tiếp tục, góp ý hoặc chốt một dự án video, nói "làm tiếp", "bản mới", "sửa theo góp ý", "chốt bản", "bàn giao".
---

# Quy trình dự án video (Claude dựng trọn, người dùng góp ý)

Vai trò: **Claude làm hết** — lọc source, cắt ghép, âm thanh, màu, chữ, hiệu ứng, xuất file, tự soát. **Người dùng chỉ xem và góp ý.** Vì vậy mỗi lần gửi phải là bản đã tự soát sạch lỗi kỹ thuật, kèm thứ giúp người dùng góp ý nhanh.

## Chuẩn bị

Cần ffmpeg/ffprobe và Python 3.9+ (script ở đây không cần numpy). Kiểm: `ffmpeg -version` và `python --version`. Thiếu thì hỏi người dùng rồi cài: Windows `winget install -e --id Gyan.FFmpeg` / `winget install -e --id Python.Python.3.12`; macOS `brew install ffmpeg python`; Ubuntu `sudo apt install ffmpeg python3`. Đường dẫn `scripts/...` tính từ thư mục skill này. Windows: chạy Python bằng `py -X utf8`.

## 1. Thư mục chuẩn

```
<DU_AN>/
  YEU_CAU.md        # brief: mục đích, nền tảng, độ dài, tông, chữ bắt buộc, hạn
  CHOT_HIEN_TAI.md  # bản mới nhất + khối "LÀM TIẾP TỪ ĐÂY" (đọc đầu tiên)
  PHIEN_BAN.md      # nhật ký: mỗi bản thay đổi gì (script tự ghi)
  GOP_Y.md          # bảng góp ý theo mốc thời gian (script tự ghi)
  brand.json        # tuỳ chọn: font, màu, LUT, logo, loudness, preset xuất (mẫu: hk-mau-anh-sang/references/brand_mau.json)
  nguon/            # file gốc (không sửa tại chỗ)
  _lam_viec/        # script pNNN_..., file trung gian
  _duyet/<ban>/     # gói xem gửi người dùng
  xuat/             # bản giao
```
Chưa có thì hỏi rồi tạo; không tự dời file của người dùng.

## 2. Đầu phiên

Đọc `CHOT_HIEN_TAI.md` → `GOP_Y.md` (ý còn mở: `python scripts/vong_gop_y.py mo`) → script pNNN mới nhất. Tóm 2–3 dòng: bản hiện tại, việc mở, việc sẽ làm.

Kiểm bản mới của bộ skill (chỉ đọc, tối đa mỗi tuần một lần, im lặng nếu không có gì): `python ../../cai-dat/cai_dat.py cap-nhat --kiem --moi-tuan` (cài kiểu chép skill thì dùng `~/.hau-ky-video/bo-skill/cai-dat/cai_dat.py`). In "CÓ BẢN MỚI" thì nói một dòng với người dùng và hỏi có cập nhật không; chỉ chạy `cap-nhat` khi họ đồng ý (xem skill hk-moi-truong mục 5).

## 3. Dựng lại được

- Mọi thao tác là script đánh số `_lam_viec/pNNN_ten.py|sh`; sửa thì tạo số mới, không ghi đè.
- Bản dựng mô tả bằng dữ liệu (danh sách cắt JSON, mốc chữ, mốc SFX), render từ dữ liệu — sửa góp ý = sửa dữ liệu rồi chạy lại, không chỉnh tay giữa chừng.
- Nháp nhỏ (540–720p, preset nhanh) cho vòng đầu; bản đủ khi nhịp/bố cục đã ổn.
- **Thứ tự dựng khi giao nhiều khung** (16:9 + 9:16…): lọc source → cắt ghép → màu/VFX → **bản sạch không chữ** → âm thanh (SFX, mix, loudness, ghép tiếng) → đổi khung từng nền tảng (hk-xuat-nen-tang) → chữ/phụ đề **riêng cho từng khung** → cổng soát từng file. Đóng chữ vào bản ngang rồi mới đổi sang dọc thì chữ bị co nhỏ (nền mờ) hoặc bị cắt (cắt tâm) — đã gặp khi chạy thử.

## 4. Phiên bản & vòng góp ý

Tên bản `v1, v2…` (hướng song song: `v3A`, `v3B`). Mỗi lần gửi:

1. Render bản đủ → **tự soát** (cổng soát: skill hk-xuat-file-qc `cong_soat.py`, hoặc tối thiểu: ffprobe, loudness, khung đen, ảnh lưới). Có lỗi thì sửa trước, không gửi.
2. Đóng gói duyệt:
   ```
   python scripts/vong_gop_y.py goi xuat/ban_v3.mp4 --ban v3 --thay-doi "Rút intro còn 4s" "Phụ đề karaoke" --toi-da-mb 25
   ```
   → `_duyet/v3/v3_xem.mp4` (nhẹ, có tên bản + mốc giờ in trên hình để người dùng chỉ đúng chỗ), `v3_luoi.jpg` (lưới khung có mốc giờ), dòng mới trong `PHIEN_BAN.md`.
3. Gửi người dùng: bản xem, ảnh lưới, 3–5 dòng thay đổi, và 1 câu hỏi nếu có chỗ cần họ chọn.
4. Ghi góp ý **nguyên lời**, theo mốc:
   ```
   python scripts/vong_gop_y.py gop-y --ban v3 "00:12 logo nhỏ quá" "00:45-00:52 nhạc lấn lời" "- màu hơi tối"
   ```
5. Sửa từng ý → render → soát → `vong_gop_y.py xong 4 5 --ban v4 --cach "..."` → gói v4. Ý mơ hồ thì hỏi lại (đánh ❓), đừng đoán to.

## 5. Công thức theo loại sản phẩm

| Loại | Độ dài | Nhịp & cấu trúc | Âm thanh | Chữ |
|---|---|---|---|---|
| Trailer game | 60–120s | hook 3–5s → bối cảnh → leo thang → drop/cao trào → logo + CTA; cắt theo beat, nhanh dần | nhạc trailer, riser trước drop, impact ở cắt mạnh | title ngắn, chữ lớn, CTA cuối |
| Gameplay highlight | 30–90s | khoảnh khắc mạnh nhất trước; mỗi pha 3–8s; slow-mo/zoom ở cú quyết định | giữ tiếng game, duck nhạc khi có pha | tên người chơi / tỉ số lower third |
| MXH dọc 9:16 | 15–60s | hook 1–2s, không intro logo dài; cắt 1–2s/lần | -14 LUFS, voice rõ | phụ đề từng chữ, chữ trong vùng an toàn |
| Intro/stinger sự kiện | 5–60s | build-up → reveal logo; stinger có đoạn che kín + đuôi trong suốt | hit đồng bộ reveal | logo, tên giải |
| Phim AI ngắn | 30s–5 phút | theo storyboard; xem skill hk-phim-ai | voice/TTS + nhạc + SFX | phụ đề, tiêu đề |
| Theo clip mẫu (KOC/KOL gửi mẫu) | như mẫu | đọc nhịp, chuyển cảnh, zoom, màu của mẫu rồi áp lên source; xem skill hk-dung-theo-mau | nhạc của người dùng, loudness như mẫu | kiểu chữ gần mẫu (hk-phu-de) |
| Clip ngắn từ live/video dài | 15–60s | chấm hook 3s đầu, trọn ý; xem skill hk-cat-clip-ngan, đổi khung hk-doi-khung-doc | -14 LUFS | chữ hook 3s đầu + phụ đề |
| Video nói chuyện (review, vlog, podcast) | tuỳ | cắt ờ à, lặng, câu nói lại; zoom nhấn; xem skill hk-lam-gon-loi-noi | voice rõ, nhạc nền thấp | phụ đề kiểu trend, từ khoá |
| Video motion từ kịch bản (giải thích, top list, tin nhanh, teaser) | 15–90s | kịch bản → storyboard (hk-kich-ban) → hình (hk-hinh-anh) → dựng theo mẫu (hk-motion) → soát (hk-soat-motion); cảnh 2–5s, luôn có chuyển động camera | giọng đọc hoặc nhạc, tự giảm nhạc khi có lời, -14 LUFS | chữ ngắn trên màn hình, chữ động, font Việt hoá đi kèm |

Mỗi loại: xác định nền tảng giao (tỉ lệ, độ dài, loudness) **trước** khi dựng.

## 6. Chốt & bàn giao

Bản chốt khi người dùng nói chốt và không còn ý mở. Cập nhật `CHOT_HIEN_TAI.md`: file giao, thông số (kích thước, fps, LUFS), cách dựng lại (script nào), lưu ý dùng (vd file alpha đặt track trên). Xuất kèm stem âm thanh nếu có voice.

## 7. Dọn file

Chỉ dọn sau khi hỏi (liệt kê file + dung lượng). Windows đưa vào Thùng rác:
`powershell -c "Add-Type -A Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('<đường dẫn>','OnlyErrorDialogs','SendToRecycleBin')"`
Luôn giữ: nguồn, bản chốt, stem, dữ liệu dựng (JSON) và script.

## 8. An toàn

- Không cài phần mềm, không đổi cài đặt máy khi chưa hỏi.
- Token dịch vụ đọc từ biến môi trường, không ghi vào file/log/script.
- Không đưa file chưa phát hành lên dịch vụ/repo công khai khi chưa được đồng ý.

## Tuỳ chọn: mở lại trong phần mềm dựng

Không bắt buộc: bộ skill ra bản cuối mà không cần phần mềm dựng. Nếu người dùng muốn mở timeline: xuất EDL (skill hk-cat-ghep `cat_ghep.py edl`), DaVinci Resolve bản miễn phí import được. Xem `references/phan_mem_dung.md`.
