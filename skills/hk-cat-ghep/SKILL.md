---
name: hk-cat-ghep
description: Cắt ghép video tự động từ danh sách cắt JSON — rough cut từ nhiều clip khác kích thước/fps, chuyển cảnh (cắt thẳng, hoà tan, qua đen, chớp trắng, trượt, zoom), đổi tốc độ, cắt bỏ khoảng lặng (jump cut cho phỏng vấn/vlog), dò nhịp nhạc và đặt điểm cắt trúng beat, xuất EDL khi cần mở lại trong DaVinci. Dùng khi người dùng nhắc cắt, ghép, dựng thô, rough cut, nối clip, chuyển cảnh, cắt theo nhạc/beat, bỏ khoảng lặng, jump cut, tua nhanh/chậm, hoặc sau khi đã lọc source.
---

# Cắt ghép

## Chuẩn bị

Cần ffmpeg/ffprobe, Python 3.9+; lệnh `beat` cần thêm numpy. Kiểm: `ffmpeg -version`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` (+ `py -m pip install --user numpy`); macOS `brew install ffmpeg`; Ubuntu `sudo apt install ffmpeg python3-numpy`. Đường dẫn `scripts/...` tính từ thư mục skill này.

## 1. Danh sách cắt là nguồn sự thật

Mọi bản dựng là một file `ds.json`; sửa góp ý = sửa file này rồi render lại.
```json
{"kt": "1920x1080", "fps": 30,
 "doan": [
  {"file": "nguon/a.mp4", "vao": 12.4, "ra": 15.0},
  {"file": "nguon/b.mp4", "vao": 3.0, "ra": 5.2, "chuyen": "mo", "dai_chuyen": 0.3},
  {"file": "nguon/c.mp4", "vao": 0.0, "ra": 2.0, "toc": 0.5, "chuyen": "trang", "dai_chuyen": 0.15, "db": -3},
  {"file": "nguon/d.mp4", "vao": 1.0, "ra": 3.0, "lut": "luts/d_khop.cube", "loc": "eq=brightness=0.06"}
 ]}
```
`chuyen`: `cat` (mặc định), `mo`, `den`, `trang`, `truot-trai`, `truot-phai`, `phong`. `toc`: 0.5 = chậm 2 lần. `db`: chỉnh tiếng đoạn. `lut`: LUT .cube riêng cho đoạn (vd từ `khop_mau.py` của hk-mau-anh-sang). `loc`: bộ lọc ffmpeg thêm cho đoạn (sửa sáng, crop...). Đường dẫn tương đối tính từ thư mục chứa ds.json.

## 2. Lệnh

```
python scripts/cat_ghep.py dung ds.json --ra xuat/ban_v1.mp4            # render
python scripts/cat_ghep.py khoang-lang phong_van.mp4 --ra ds_pv.json    # bỏ khoảng lặng -> ds
python scripts/cat_ghep.py beat nhac.wav --ra beat.json                 # dò nhịp
python scripts/cat_ghep.py khop-beat ds.json beat.json --ra ds_beat.json # dời điểm cắt trúng nhịp
python scripts/cat_ghep.py edl ds.json --ra ban.edl --fps 30            # tuỳ chọn, mở trong NLE
```
- Clip khác kích thước/fps được đưa về chung (giữ tỉ lệ, viền đen nếu lệch). Clip không tiếng được chèn im lặng nên ghép không lỗi.
- Có chuyển cảnh: thời lượng tổng ngắn đi bằng tổng `dai_chuyen`.
- Mỗi đoạn được làm tròn theo khung; bản dựng ra có hình và tiếng dài bằng nhau (lệch < 1 khung), qua được cổng soát.
- `khoang-lang`: `--nguong -35` (dB, phòng ồn thì nâng lên -30), `--toi-thieu 0.35` (khoảng lặng ngắn nhất bị cắt), `--dem 0.08` (chừa hơi thở). Nghe lại chỗ nối; cắt quá sát nghe "giật".
- `beat`: dò onset từ phổ (không cần mô hình AI), báo BPM ước lượng. `--nhay` cao = ít mốc hơn. `khop-beat` dời điểm **ra** của từng đoạn sao cho chỗ nối rơi trúng beat: cắt thẳng thì khung đầu của đoạn sau trúng beat, có chuyển cảnh thì **giữa** chuyển cảnh trúng beat. Đoạn mà `ra` vượt độ dài clip thì bị giữ ở cuối clip và có cảnh báo — xem cảnh báo, đổi `vao` hoặc chọn clip dài hơn.

## 3. Nguyên tắc nhịp

- Cắt trúng kick/snare hoặc ngay trước beat 1 khung; không cắt giữa câu thoại.
- Nhịp nhanh dần về cao trào; đoạn cảm xúc giữ lâu hơn.
- Chuyển cảnh mềm (`mo`) cho đổi thời gian/không gian; cắt thẳng cho hành động; chớp trắng/zoom tiết chế (≤ 1 lần mỗi 5–10 s).
- Highlight: bắt đầu bằng pha mạnh nhất, kết bằng pha đẹp thứ hai.
- Sau render: dùng ảnh lưới / gói duyệt để soát trước khi gửi.

## 4. Kết hợp

- Chọn đoạn từ bảng lọc source / tìm theo lời → ds.json.
- Âm thanh (nhạc nền, ducking, SFX ở điểm cắt), chữ, phụ đề, màu: làm sau khi khoá nhịp, trên bản đã ghép.
