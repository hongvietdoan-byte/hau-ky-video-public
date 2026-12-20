---
name: hk-loc-source
description: Tự lọc và chọn footage/source trước khi dựng — quét thư mục, loại clip hỏng, quá ngắn, tối, mờ/nhòe, im lặng, trùng nhau; dò điểm chuyển cảnh; tạo ảnh lưới để xem nội dung hình; chép lời mọi clip rồi tìm theo từ khoá/câu nói; ra bảng chọn clip (CSV) và danh sách đoạn để đưa thẳng vào cắt ghép. Dùng khi người dùng đưa một thư mục footage/gameplay/phỏng vấn/clip AI, nhắc lọc source, chọn clip, tìm đoạn có câu nói X, tìm cảnh có Y, loại clip lỗi, hoặc trước khi dựng từ nhiều nguồn.
---

# Lọc source

## Chuẩn bị

Cần ffmpeg/ffprobe, Python 3.9+, numpy; tìm theo lời cần thêm faster-whisper. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy faster-whisper`; macOS `brew install ffmpeg` + pip trong venv; Ubuntu `sudo apt install ffmpeg python3-numpy`. Đường dẫn `scripts/...` tính từ thư mục skill này. Các script **chỉ đọc** footage, không xoá/di chuyển.

## 1. Quét & chấm điểm kỹ thuật

```
python scripts/loc_source.py <thu_muc> --anh --canh 0.35
```
Ra `bang_source.csv` (mở được bằng Excel) với mỗi clip: GIỮ / XEM LẠI / LOẠI + lý do (hỏng, quá ngắn, tối, mờ, im lặng, không có tiếng, trùng với clip khác), độ dài, kích thước, fps, độ sáng, độ nét, âm lượng, số cảnh và mốc chuyển cảnh. `--anh` lưu ảnh lưới từng clip vào `_luoi/`.

Chỉnh ngưỡng theo loại footage: `--toi` (độ sáng 0–255, mặc định 35; cảnh đêm/game tối hạ xuống ~20), `--mo` (độ nét, mặc định 40; footage cố ý mờ/bokeh hạ xuống), `--ngan`, `--im` (dBFS), `--trung` (độ giống, bit dHash). Ngoài ngưỡng tuyệt đối, clip **mờ hơn hẳn phần còn lại** của lô (dưới `--mo-tuong-doi` 0.3 × trung vị độ nét, cần ≥ 3 clip) cũng bị đánh XEM LẠI — bắt được bản copy bị nhoè mà ngưỡng cố định bỏ sót. Hai clip trùng nhau: clip kém hơn (mờ hơn, rồi ngắn hơn) bị đánh dấu, clip tốt được giữ.

"XEM LẠI" không có nghĩa là bỏ: Claude mở ảnh lưới của các clip đó để quyết, rồi ghi quyết định vào bảng.

## 2. Lọc theo nội dung hình

Claude đọc được ảnh: mở ảnh lưới `_luoi/*.jpg` (12 khung/clip) để mô tả nội dung, nhận cảnh cần (vd "cảnh có xe", "khung chiến thắng", "cận mặt"), đánh giá bố cục. Với footage dài, tách theo cảnh trước (`--canh`), rồi tạo lưới cho từng đoạn:
```
ffmpeg -ss <vao> -to <ra> -i clip.mp4 -vf "fps=1/<buoc>,scale=320:-2,tile=4x3" -frames:v 1 doan.jpg
```
Ghi mô tả vào cột ghi chú của bảng để phiên sau không phải xem lại.

## 3. Lọc theo lời nói

```
python scripts/tim_loi.py <thu_muc> --chep --lang vi --model small      # chép lời 1 lần, lưu _loi/*.json
python scripts/tim_loi.py <thu_muc> "chung kết" "cảm ơn" --csv tim.csv --dem 0.5
```
Tìm không phân biệt dấu và hoa thường. Mỗi kết quả có file, mốc vào/ra (đã nới), câu đầy đủ → đưa thẳng vào danh sách cắt (skill hk-cat-ghep). Phỏng vấn dài: tìm câu theo ý chứ không chỉ từ — Claude đọc `_loi/*.json` để chọn câu hay nhất.

## 4. Đầu ra cho bước dựng

Từ bảng + kết quả tìm, viết danh sách cắt `ds.json`:
```json
{"kt": "1920x1080", "fps": 30, "doan": [{"file": "nguon/a.mp4", "vao": 12.4, "ra": 15.0, "ghi_chu": "pha quyết định"}]}
```
Thứ tự ưu tiên khi chọn: đúng nội dung brief → nét/sáng → có tiếng sạch → không trùng ý với đoạn đã chọn.

## Lưu ý

- Footage lớn: chạy quét qua đêm được; script đọc mẫu 12 khung/clip nên nhanh hơn xem hết.
- Clip quay màn hình game thường "tối" theo ngưỡng mặc định — hạ `--toi`.
- File từ điện thoại (VFR, xoay): kiểm cột fps và kích thước; dựng sẽ được đưa về fps chung.
