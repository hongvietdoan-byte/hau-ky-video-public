---
name: hk-am-thanh
description: Hậu kỳ âm thanh tự động bằng ffmpeg + Python — đặt voice/lời thoại theo câu, ducking nhạc nền dưới lời, kéo giãn câu cho kịp drop, cắt lời ở điểm êm, tự đặt SFX (whoosh, hit, pop, riser, impact) trúng điểm cắt/chữ hiện từ thư viện SFX, chuẩn loudness theo nền tảng (-14 LUFS, true peak), xuất stem, soát lời bằng Whisper. Dùng khi người dùng nhắc âm thanh, voice, lồng tiếng, TTS, nhạc nền lấn lời, tiếng nhỏ/to, LUFS, loudness, ducking, SFX, sound effect, mix, master, stem.
---

# Hậu kỳ âm thanh

## Chuẩn bị

Cần ffmpeg/ffprobe, Python 3.9+, numpy (cho `quiet_cut.py`, tìm đỉnh SFX); soát lời cần faster-whisper. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy`; macOS `brew install ffmpeg` + pip trong venv; Ubuntu `sudo apt install ffmpeg python3-numpy`. Đường dẫn `scripts/...` tính từ thư mục skill này.

## Mốc mặc định (đổi theo nền tảng / brand.json)

| Hạng mục | Mốc |
|---|---|
| Loudness tích hợp | -14 LUFS (YouTube, TikTok, Reels, màn sự kiện); -16 podcast/voice; -23 LUFS phát sóng EBU R128 |
| True peak | ≤ -1 dBTP (để dư -1,5 đến -2) |
| Voice so với nhạc nền | voice nổi hơn nhạc +9 đến +12 dB khi đang nói |
| Kéo giãn voice | atempo ≤ 1,10 nghe tự nhiên, tối đa 1,15 |
| SFX so với voice | thấp hơn 6–10 dB |
| Định dạng làm việc | WAV 48 kHz, 24-bit (pcm_s24le) |

## Quy trình mix

1. **Bảng đặt câu** `_bang_dat.json`: mỗi câu voice có `file`, `bat_dau` (giây), `do_sau_duck` (dB), `tempo`. Đặt câu theo mốc hình, tránh đè drop của nhạc.
2. **Cắt câu ở điểm êm** — mốc chữ của Whisper hay lệch, cắt đúng mốc dễ giật giữa âm tiết:
   ```
   python scripts/quiet_cut.py voice.wav 3.20 3.65
   ```
3. **Ducking**. Ít câu: chỉnh theo câu (0,316 = -10 dB; 0,251 = -12 dB; biểu thức volume không nhận đơn vị dB):
   ```
   ffmpeg -i nhac.wav -af "volume='if(between(t,4.2,6.8),0.316,1)':eval=frame" nhac_duck.wav
   ```
   Voice dày: sidechain:
   ```
   ffmpeg -i nhac.wav -i voice.wav -filter_complex "[1:a]asplit=2[sc][v];[0:a][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[bed];[bed][v]amix=inputs=2:normalize=0" mix.wav
   ```
4. **Kịp drop**: câu dài hơn khoảng trống thì `atempo=1.07` (≤ 1,15). Dài hơn nữa: báo người dùng xin bớt chữ.
5. **SFX tự đặt** — thư viện là thư mục con theo loại (`sfx/whoosh`, `sfx/hit`, `sfx/pop`, `sfx/riser`, `sfx/impact`, `sfx/glitch`):
   ```
   python scripts/sfx_tu_dat.py ban.mp4 --thu-vien sfx --tu-ds ds.json --loai whoosh --ra ban_sfx.mp4
   python scripts/sfx_tu_dat.py ban.mp4 --thu-vien sfx --moc moc_sfx.json --ra ban_sfx.mp4
   ```
   Lệnh đầu đặt whoosh ở mọi điểm chuyển cảnh của danh sách cắt `ds.json` (skill hk-cat-ghep). `moc_sfx.json`: `[{"t": 3.2, "loai": "hit", "db": -6}, {"t": 12.0, "loai": "riser", "canh": "cuoi"}]` — đỉnh SFX canh trúng `t` (riser: kết thúc trúng `t`); mỗi loại xoay vòng file để không lặp. Lấy mốc từ điểm cắt, mốc chữ/popup, hoặc mốc beat.
   Gợi ý: whoosh ở chuyển cảnh trượt/zoom; hit/impact ở logo reveal, cú quyết định; pop ở chữ/popup hiện; riser 1–4 s trước drop. Không đặt SFX ở mọi điểm cắt, chỉ ở điểm nhấn.
   SFX phải có quyền dùng (thư viện của dự án/công ty hoặc nguồn miễn bản quyền); hỏi người dùng thư mục SFX.
6. **Stem**: xuất kèm `_voice.wav`, `_nhac_duck.wav`, `_sfx.wav`, `_mix.wav` để đổi voice sau không phải dựng lại.
7. **Chuẩn loudness** (2 lượt, làm sau cùng):
   ```
   python scripts/do_loudness.py mix.wav --chuan mix_chuan.wav --I -14 --TP -1.5
   python scripts/do_loudness.py *.wav
   ```
8. **Soát lời**: `python scripts/soat_loi_whisper.py mix_chuan.wav --kich-ban kich_ban.txt --lang vi` — khớp dưới ~85% thì nghe lại đoạn lệch.

## Ghép tiếng vào video

```
ffmpeg -i hinh.mp4 -i mix_chuan.wav -map 0:v -map 1:a -c:v copy -af apad -c:a aac -b:a 256k -shortest ra.mp4
```
`-af apad -shortest`: tiếng được đệm im lặng tới hết hình, hình không bị cắt (chỉ `-shortest` với `-c:v copy` có thể cắt mất vài khung cuối). File alpha/ProRes: `-c:a pcm_s24le`. Mix dài hơn hình thì cắt mix trước (`atrim=duration=<giây hình>`).

## Lỗi hay gặp

- Chuẩn loudness trước khi duck → voice bị bóp theo nhạc. Duck trước, chuẩn sau cùng.
- `amix` mặc định chia âm lượng theo số input → luôn `normalize=0`.
- Thêm SFX/nhạc sau khi đã chuẩn → đo lại.
- Tách lời khỏi nhạc có sẵn: dùng mô hình tách nguồn (Demucs…) — là cài phần mềm, hỏi trước.
