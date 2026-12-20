---
name: hk-lam-gon-loi-noi
description: Làm gọn video nói chuyện trước máy (talking head, review, vlog, podcast, livestream tâm sự, video KOL) — tự cắt tiếng đệm tiếng Việt (ờ, à, ừm, ừ...), chữ lặp ("mình là mình là"), khoảng lặng dài, câu nói hỏng và câu nói lại nhiều lần (giữ lần nói sạch cuối cùng), rồi zoom nhấn để che vết cắt nhảy hình và nhấn ý quan trọng. Xuất kèm file lời đã dời mốc để làm phụ đề. Luôn lập kế hoạch cắt (bảng + ảnh vết cắt) để người dùng duyệt trước khi dựng. Dùng khi người dùng nói cắt ờ à, bỏ khoảng lặng, jump cut, cắt chỗ nói vấp, chọn take, làm gọn lời nói, rút ngắn video nói, zoom nhấn, punch in.
---

# Làm gọn video nói chuyện

## Chuẩn bị

Cần ffmpeg/ffprobe, Python 3.9+, numpy; chép lời cần faster-whisper. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy faster-whisper`; macOS `brew install ffmpeg` + `python3 -m pip install numpy faster-whisper`; Ubuntu `sudo apt install ffmpeg python3-numpy` + pip. Lần đầu Whisper tải mô hình (~0,5 GB với `small`). Windows: `py -X utf8 scripts\lam_gon.py ...`.

## Quy trình

1. **Chép lời giữ tiếng đệm** (Whisper hay tự lược "ờ, à"; lệnh này gợi ý để nó ghi lại):
   ```
   python scripts/lam_gon.py chep video.mp4            # -> video_chu.json
   ```
   Đã có `_chu.json` từ skill phụ đề thì dùng luôn.
2. **Tìm câu nói hỏng, nói lại**:
   ```
   python scripts/lam_gon.py chon-take video_chu.json   # -> video_take.json
   ```
   Claude đọc `video_take.json`: mỗi câu có `giu` và `ly_do`. Kiểm từng câu đề xuất bỏ (có phải nói lại thật không, câu sau có trọn ý hơn không). Thêm `giu: false` cho câu lạc đề, câu người nói tự bảo "cắt đoạn này". Báo người dùng các câu sẽ bỏ nếu nhiều hoặc dài.
3. **Lập kế hoạch cắt, người dùng duyệt, rồi mới dựng** (luôn làm bước này, trừ khi người dùng bảo cắt luôn):
   ```
   python scripts/lam_gon.py cat video.mp4 --chu video_chu.json --take video_take.json --chi-xem [--zoom-noi --bat-dem-an]
   ```
   Ra `video_gon_ke_hoach.md` (bảng đánh số: từ, đến, dài, lý do, nội dung bỏ), `video_gon_vet_cat.jpg` (khung trước/sau các vết cắt lớn nhất), `video_gon_cat.json`. Claude mở ảnh xem, rồi báo người dùng ngắn gọn: dài bao nhiêu, còn bao nhiêu, bỏ những loại gì, các đoạn dài nhất là gì; hỏi một câu "cắt theo kế hoạch này nhé, hay giữ lại đoạn nào?". Người dùng muốn giữ đoạn nào (nói theo số) thì sửa `"bo": false` ở đoạn đó trong `_cat.json`. Sau khi họ đồng ý:
   ```
   python scripts/lam_gon.py cat video.mp4 --chu video_chu.json --theo-ke-hoach video_gon_cat.json [--zoom-noi]
   ```
   Ra `video_gon.mp4`, `video_gon_chu.json` (lời đã dời mốc, dùng thẳng cho phụ đề).
   - `--zoom-noi`: đoạn xen kẽ phóng 1,12 lần, vết cắt nhìn như đổi góc máy thay vì giật hình.
   - `--bat-dem-an`: cắt cả chỗ có tiếng mà lời không ghi chữ nào (tiếng đệm Whisper bỏ sót).
   - `--nghi-toi-da 0.45` / `--giu-nghi 0.18`: nhịp nhanh kiểu TikTok thì giảm (0.3 / 0.12); phỏng vấn, tâm sự thì tăng (0.8 / 0.3).
   - `--them-dem-rieng "thì,kiểu"`: người nói có tật đệm riêng.
   - Không có lời (không cài được Whisper): `cat video.mp4 --nghi-toi-da 0.5` chỉ rút khoảng lặng theo âm lượng.
4. **Zoom nhấn ý** (sau khi cắt):
   ```
   python scripts/lam_gon.py zoom video_gon.mp4 --chu video_gon_chu.json --tu-khoa "quan trọng nhất,miễn phí" --kieu muot --tam 0.5,0.35
   ```
   `--kieu cat` phóng ngay (punch in), `muot` phóng dần. `--moi-cau 4` thêm zoom mỗi 4 câu cho video dài đỡ đều đều. `--tam` là vị trí mặt người nói (Claude xem một khung để lấy).
5. **Phụ đề**: dùng `video_gon_chu.json` với skill phụ đề nếu có. Đổi khung dọc thì đổi khung trước, phụ đề sau. Kiểu phụ đề đặt giữa khung dễ che mặt người nói: thêm `--vi-tri duoi`.
6. **Soát**: xem 3–4 chỗ cắt trong `_cat.json` (mở video ở đúng giây mới), nghe có bị mất chữ đầu/cuối, hụt hơi giữa câu không. Bị cụt chữ: tăng `--giu-nghi` hoặc sửa mốc trong `_chu.json` rồi cắt lại.

## Ghi chú

- Từ "à", "ừ" chỉ bị cắt khi đứng riêng (có ngừng trước và sau); "vậy à?" giữ nguyên. Từ láy ("từ từ", "luôn luôn") không bị coi là lặp: chỉ cụm 2–4 chữ lặp liền nhau mới bị cắt.
- Cắt dựa vào mốc từng chữ: Whisper đặt mốc lệch thì vết cắt lệch theo. Video quan trọng thì chạy `--chi-xem` và nghe lại các chỗ cắt trước khi giao.
- Âm thanh mỗi vết cắt có fade 8–12 ms để không lụp bụp. Có nhạc nền liền mạch thì nên cắt bản chỉ có giọng rồi trộn nhạc sau.
