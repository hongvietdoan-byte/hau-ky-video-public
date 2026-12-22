---
name: hk-cat-ghep
description: Cắt ghép từ danh sách cắt JSON: nhiều clip khác cỡ, chuyển cảnh, đổi tốc độ, bỏ khoảng lặng, cắt theo beat, sửa clip nào chỉ dựng lại đoạn đó, xuất EDL. Dùng khi nhắc cắt, ghép, dựng thô, rough cut, nối clip, chuyển cảnh, cắt theo nhạc, jump cut.
---

# Cắt ghép

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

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
- Mỗi đoạn đã xử lý (cắt, đổi cỡ, LUT, tốc độ) được lưu ở `.cat_tam/` cạnh ds.json, và bước nối cũng làm theo đoạn: thân mỗi clip và mỗi chuyển cảnh là một đoạn H.264 riêng (`.cat_tam/noi/`), ghép lại không mã hoá lại, tiếng làm một lượt. Sửa hay thay một clip thì chỉ clip đó, thân của nó và chuyển cảnh kề nó làm lại (thử: video 5 clip sửa 1 clip mất 9 giây thay vì 27 giây làm lại từ đầu, ra giống hệt dựng lại từ đầu). Mỗi đoạn và cả video được đếm khung. `--ca-moi` làm lại tất cả. Thư mục `.cat_tam/` xoá được bất cứ lúc nào, nhưng hỏi người dùng trước.
- Phim AI: `phim_ai.py ghep` của skill hk-phim-ai tự viết ds.json từ sổ take; thay bản nháp bằng bản cao chỉ xử lý lại đúng shot đó.
- Clip khác kích thước/fps được đưa về chung (giữ tỉ lệ, viền đen nếu lệch). Clip không tiếng được chèn im lặng nên ghép không lỗi.
- Có chuyển cảnh: thời lượng tổng ngắn đi bằng tổng `dai_chuyen`. Đoạn `cat` là cắt thẳng, không hoà khung.
- Mỗi đoạn được làm tròn theo khung; bản dựng ra có hình và tiếng dài bằng nhau (lệch < 1 khung), qua được cổng soát.
- `khoang-lang`: `--nguong -35` (dB, phòng ồn thì nâng lên -30), `--toi-thieu 0.35` (khoảng lặng ngắn nhất bị cắt), `--dem 0.08` (chừa hơi thở). Nghe lại chỗ nối; cắt quá sát nghe "giật".
- `beat`: dò onset từ phổ (không cần mô hình AI), báo BPM ước lượng. `--nhay` cao = ít mốc hơn. `khop-beat` dời điểm **ra** của từng đoạn sao cho chỗ nối rơi trúng beat: cắt thẳng thì khung đầu của đoạn sau trúng beat, có chuyển cảnh thì **giữa** chuyển cảnh trúng beat. Đoạn mà `ra` vượt độ dài clip thì bị giữ ở cuối clip và có cảnh báo — xem cảnh báo, đổi `vao` hoặc chọn clip dài hơn.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- 3. Nguyên tắc nhịp: `references/3-nguyen-tac-nhip.md`
- 4. Kết hợp: `references/4-ket-hop.md`
