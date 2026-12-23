---
name: hk-dung-theo-mau
description: Đọc một clip mẫu thành công thức dựng (nhịp cắt từng shot, chớp, zoom, beat, BPM, tông màu, kiểu chữ) rồi áp lên footage và nhạc mới. Dùng khi nói edit giống clip này, làm theo mẫu, bắt trend, cùng nhịp với video kia, copy style.
---

# Dựng theo clip mẫu

Đọc **cấu trúc** của clip mẫu (nhịp, chuyển cảnh, chuyển động, màu, chữ) — không lấy hình, nhạc hay chữ của người ta.

## Chuẩn bị

Cần ffmpeg và Python 3.9+ (kiểm, cài bằng skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này; Windows chạy `py -X utf8 scripts\...`. Gói riêng của skill này và lệnh cài: `references/chuan-bi.md`.

## Quy trình

Clip mẫu dài hoặc nhiều clip: giao tác tử phụ `hk-doc-mau` đọc và trả công thức gọn (giữ ngữ cảnh phiên chính).


1. **Đọc mẫu**
   ```
   python scripts/phan_tich_mau.py mau.mp4 --ra du_an/cong_thuc.json
   ```
   Ra `cong_thuc.json`, thư mục `cong_thuc_khung/` (mỗi shot một khung) và `cong_thuc_luoi.jpg`.
2. **Claude xem ảnh lưới và vài khung** (`Read` file ảnh), rồi điền phần `chu` trong công thức:
   - có phụ đề theo lời không, kiểu (`thuong`, `karaoke`, `nay`, `tung-chu`, `hop-nen`, `nhan-tu-khoa`, `go-chu`, `doi-mau`; hoặc tên kiểu có sẵn của skill phụ đề như `nay-vang`, `hop-mau`, `game-neon`), vị trí (`tren`/`giua`/`duoi`), in hoa, màu chữ, màu nhấn;
   - chữ hook 3 giây đầu (nội dung kiểu gì: câu hỏi, con số, "chờ đến cuối...").
   Cần nhìn kỹ chữ: `ffmpeg -ss 1.2 -i mau.mp4 -frames:v 1 khung.png`.
   Đo kỹ một chỗ để dựng lại bằng hk-motion (`do_mau.py chuyen-dong|co-chu|mau-nen`: easing, quãng trượt, cỡ chữ, màu nền) và tờ phân cảnh (`phan_canh.py`): `references/do-ky-va-phan-canh.md`.
3. **Bảng giữ và thay** (`giu_va_thay`): bỏ mục khỏi `giu` thì ap_mau.py không theo mẫu ở mục đó; Claude điền `vi_sao` và `can_soat` (ap_mau.py in ra cuối).
4. **Báo người dùng công thức đọc được** bằng lời thường: bao nhiêu shot, nhịp (vd "3 giây đầu cắt 4 lần, sau đó chậm lại"), có chớp trắng/zoom không, cắt theo beat không, kiểu chữ. Hỏi lại nếu họ muốn đổi gì trước khi dựng.
5. **Áp lên footage mới**
   ```
   python scripts/ap_mau.py du_an/cong_thuc.json --nguon footage/ --nhac nhac.mp3 --ra xuat/ban_v1.mp4 --hook-chu "Pha xử lý đỉnh nhất mùa"
   ```
   - Mặc định giữ nguyên độ dài từng shot của mẫu và lặp nhịp phần giữa khi bản mới dài hơn (`--dai 30`). `--keo-dan` kéo dãn cả nhịp thay vì lặp.
   - Nếu mẫu cắt trúng beat (`cat_trung_beat` ≥ 0.4), điểm cắt được dời về beat của nhạc mới.
   - Footage được chọn đoạn có độ động hợp với từng shot mẫu (shot mẫu động mạnh → đoạn footage động mạnh). Muốn giữ thứ tự kể chuyện: `--theo-thu-tu`. Đã lọc source bằng skill khác thì đưa đúng danh sách file đã chọn vào `--nguon`.
   - Màu khớp về tông khung mẫu (`--manh-mau 0.7`; `0` để tắt). Loudness theo mẫu, kẹp trong -14 đến -9 LUFS.
   - Không có nhạc: bỏ `--nhac`, thêm `--giu-tieng-goc 0`.
6. **Chữ và phụ đề** theo phần `chu` đã điền: `--hook-chu` đóng sẵn chữ hook 3 giây đầu. Phụ đề theo lời: nếu có skill phụ đề (vd hk-phu-de) thì dùng kiểu đã điền; không có thì đóng bằng file ASS + `ffmpeg -vf subtitles=...`.
7. **So với mẫu**: đọc `ban_v1_bao_cao.json` (số shot, độ dài TB, tỉ lệ cắt trúng beat của bản mới so với mẫu). Muốn chắc: chạy lại `phan_tich_mau.py` trên bản dựng và so hai công thức. Xem ảnh lưới của bản dựng trước khi gửi người dùng.
8. **Sửa theo góp ý**: sửa `cong_thuc.json` (độ dài shot, zoom, chớp) hoặc `ban_v1_ds.json` (đoạn footage) rồi chạy lại. `ban_v1_ds.json` cùng định dạng danh sách cắt của hk-cat-ghep nếu có skill đó.

## Bản quyền

Chỉ học nhịp và phong cách. Không dùng lại hình, nhạc, chữ hay logo của clip mẫu trong bản giao. Nhạc dùng cho bản mới phải là nhạc người dùng có quyền dùng hoặc nhạc trong thư viện của nền tảng.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Công thức (cong_thuc.json) — các mục chính: `references/cong-thuc-cong-thuc-json-cac-muc-chinh.md`
- Giới hạn: `references/gioi-han.md`
- Đo kỹ (chuyển động, cỡ chữ, nền, cắt ảnh) và tờ phân cảnh: `references/do-ky-va-phan-canh.md`
