---
name: hk-dung-theo-mau
description: Dựng video theo một clip mẫu — đọc clip đang hot người dùng đưa (TikTok/Reels/Shorts/trailer) thành công thức dựng (nhịp cắt từng shot, mật độ cắt 3 giây đầu/giữa/cuối, chớp trắng/đen, hoà tan, zoom trong shot, cắt trúng beat, BPM, loudness, tông màu, kiểu chữ), rồi áp công thức đó lên footage và nhạc mới để ra bản dựng cùng nhịp, cùng cảm giác. Dùng khi người dùng nói "edit giống clip này", "làm theo mẫu", "bắt trend", "cùng nhịp với video kia", "template clip", "copy style", đưa link/file clip tham khảo kèm footage của họ, hoặc muốn làm hàng loạt clip cùng một khuôn.
---

# Dựng theo clip mẫu

Đọc **cấu trúc** của clip mẫu (nhịp, chuyển cảnh, chuyển động, màu, chữ) — không lấy hình, nhạc hay chữ của người ta.

## Chuẩn bị

Cần ffmpeg/ffprobe (có libass để đóng chữ), Python 3.9+, numpy. Kiểm: `ffmpeg -version`, `python -c "import numpy"`. Thiếu thì **hỏi người dùng** rồi cài: Windows `winget install -e --id Gyan.FFmpeg` + `py -m pip install --user numpy`; macOS `brew install ffmpeg` + `python3 -m pip install numpy`; Ubuntu `sudo apt install ffmpeg python3-numpy`. Windows: chạy `py -X utf8 scripts\...` để in tiếng Việt đúng. Đường dẫn `scripts/...` tính từ thư mục skill này.

Clip mẫu: người dùng tự tải về máy (file .mp4). Không tự tải từ nền tảng thay họ. Clip mẫu càng gốc (không quay màn hình, không chèn khung) thì đọc càng đúng.

## Quy trình

1. **Đọc mẫu**
   ```
   python scripts/phan_tich_mau.py mau.mp4 --ra du_an/cong_thuc.json
   ```
   Ra `cong_thuc.json`, thư mục `cong_thuc_khung/` (mỗi shot một khung) và `cong_thuc_luoi.jpg`.
2. **Claude xem ảnh lưới và vài khung** (`Read` file ảnh), rồi điền phần `chu` trong công thức:
   - có phụ đề theo lời không, kiểu (`thuong`, `karaoke`, `nay`, `tung-chu`, `hop-nen`, `nhan-tu-khoa`, `go-chu`, `doi-mau`; hoặc tên kiểu có sẵn của skill phụ đề như `nay-vang`, `hop-mau`, `game-neon`), vị trí (`tren`/`giua`/`duoi`), in hoa, màu chữ, màu nhấn;
   - chữ hook 3 giây đầu (nội dung kiểu gì: câu hỏi, con số, "chờ đến cuối...").
   Cần nhìn kỹ chữ: `ffmpeg -ss 1.2 -i mau.mp4 -frames:v 1 khung.png`.
3. **Báo người dùng công thức đọc được** bằng lời thường: bao nhiêu shot, nhịp (vd "3 giây đầu cắt 4 lần, sau đó chậm lại"), có chớp trắng/zoom không, cắt theo beat không, kiểu chữ. Hỏi lại nếu họ muốn đổi gì trước khi dựng.
4. **Áp lên footage mới**
   ```
   python scripts/ap_mau.py du_an/cong_thuc.json --nguon footage/ --nhac nhac.mp3 --ra xuat/ban_v1.mp4 --hook-chu "Pha xử lý đỉnh nhất mùa"
   ```
   - Mặc định giữ nguyên độ dài từng shot của mẫu và lặp nhịp phần giữa khi bản mới dài hơn (`--dai 30`). `--keo-dan` kéo dãn cả nhịp thay vì lặp.
   - Nếu mẫu cắt trúng beat (`cat_trung_beat` ≥ 0.4), điểm cắt được dời về beat của nhạc mới.
   - Footage được chọn đoạn có độ động hợp với từng shot mẫu (shot mẫu động mạnh → đoạn footage động mạnh). Muốn giữ thứ tự kể chuyện: `--theo-thu-tu`. Đã lọc source bằng skill khác thì đưa đúng danh sách file đã chọn vào `--nguon`.
   - Màu khớp về tông khung mẫu (`--manh-mau 0.7`; `0` để tắt). Loudness theo mẫu, kẹp trong -14 đến -9 LUFS.
   - Không có nhạc: bỏ `--nhac`, thêm `--giu-tieng-goc 0`.
5. **Chữ và phụ đề** theo phần `chu` đã điền: `--hook-chu` đóng sẵn chữ hook 3 giây đầu. Phụ đề theo lời: nếu có skill phụ đề (vd hk-phu-de) thì dùng kiểu đã điền; không có thì đóng bằng file ASS + `ffmpeg -vf subtitles=...`.
6. **So với mẫu**: đọc `ban_v1_bao_cao.json` (số shot, độ dài TB, tỉ lệ cắt trúng beat của bản mới so với mẫu). Muốn chắc: chạy lại `phan_tich_mau.py` trên bản dựng và so hai công thức. Xem ảnh lưới của bản dựng trước khi gửi người dùng.
7. **Sửa theo góp ý**: sửa `cong_thuc.json` (độ dài shot, zoom, chớp) hoặc `ban_v1_ds.json` (đoạn footage) rồi chạy lại. `ban_v1_ds.json` cùng định dạng danh sách cắt của hk-cat-ghep nếu có skill đó.

## Công thức (cong_thuc.json) — các mục chính

| Mục | Ý nghĩa |
|---|---|
| `nhip.ti_le_do_dai`, `shot[].dai` | độ dài từng shot |
| `nhip.cat_moi_10s` | mật độ cắt 3 giây đầu / giữa / cuối — hook thường cắt dày nhất |
| `nhip.cat_trung_beat` | tỉ lệ điểm cắt rơi trong ±70 ms quanh beat |
| `chuyen_canh` | số lần chớp trắng, chớp đen, hoà tan và mốc của từng lần |
| `shot[].zoom` | >1 zoom vào trong shot, <1 zoom ra; `rung` > 0.6 là shot có rung |
| `am_thanh` | BPM ước, LUFS |
| `mau_sac` | độ sáng, tương phản, bão hoà, ấm/lạnh; khung mẫu để khớp màu |
| `chu` | Claude điền sau khi xem ảnh |

Một công thức tốt dùng lại được cho cả loạt clip: lưu vào `mau/ten_trend.json` của dự án.

## Giới hạn

- Không đọc được chữ trong video bằng script; Claude đọc bằng mắt từ ảnh.
- Hiệu ứng phức tạp (mask, chữ 3D, chuyển cảnh đặc biệt) chỉ được ghi nhận như một điểm cắt; mô tả lại cho người dùng và làm bằng skill VFX/chữ nếu cần.
- Hoà tan rất ngắn hoặc cắt trên cảnh tối/động mạnh có thể bị đếm thiếu/thừa; chỉnh `--nguong` (0.2 nhạy hơn, 0.4 chặt hơn) và xem ảnh lưới để kiểm.

## Bản quyền

Chỉ học nhịp và phong cách. Không dùng lại hình, nhạc, chữ hay logo của clip mẫu trong bản giao. Nhạc dùng cho bản mới phải là nhạc người dùng có quyền dùng hoặc nhạc trong thư viện của nền tảng.
