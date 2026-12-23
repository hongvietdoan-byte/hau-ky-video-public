# Đo kỹ một chỗ trong clip, và tờ phân cảnh

## Đo kỹ (`scripts/do_mau.py`)

Dùng khi người dùng muốn dựng lại một hiệu ứng của mẫu bằng hk-motion (chữ bay vào kiểu đó, cỡ chữ đó, nền đó). Đọc **khung liên tiếp** (không bỏ khung nào) quanh chỗ cần đo; ảnh lưới 1 khung mỗi giây không đủ để nói về chuyển động.

Lấy `--hop` (x,y,rộng,cao theo pixel của video): chụp khung lúc vật đã đứng yên (`ffmpeg -ss 1.8 -i mau.mp4 -frames:v 1 k.png`), Claude xem ảnh, ước khung bao quanh vật, chừa vài pixel.

| Lệnh | Ra | Dùng cho |
|---|---|---|
| `chuyen-dong mau.mp4 --tu 1.0 --den 1.8 --hop x,y,w,h` | vật trượt/phóng to/hiện dần, bắt đầu, vào xong, vượt đích, easing gần nhất trong bảng của motion.py, bezier khớp nhất, gợi ý `"vao"` | `vao` của lớp; `--den` đặt lúc vật đã đứng yên hẳn |
| `co-chu mau.mp4 --t 1.2 --hop ...` | chữ hoa hay thường, chiều cao thân chữ, số dòng, màu chữ, màu nền, gợi ý `co` (theo khổ khung mẫu và khổ chuẩn) | `co`, `mau` của lớp chữ |
| `mau-nen mau.mp4 --t 1.2 [--luoi 8x6]` | nền phẳng, chuyển màu theo góc, hay toả sáng từ tâm; gợi ý `nen` | `nen` của cảnh |
| `cat-anh clip.mp4 --tu 2 --den 4 --hop ... --ra logo.png` | khung nét nhất trong khoảng, cắt vùng ra PNG | logo, sản phẩm, ảnh chụp màn hình **của người dùng** |

Thêm `--ra-json file.json` để giữ số đo (cả số từng khung của `chuyen-dong`).

Đọc kết quả:
- Số là **điểm xuất phát**, không phải bản sao. Dựng thử, xem cạnh mẫu ở cùng mốc, chỉnh tiếp. Không nói là giống hệt khi chưa so khung.
- Vật đang mờ lúc bắt đầu bay vào thì các khung đầu không bám được; mô hình vẫn ước quãng trượt, nhưng nên xem lại 2 đến 3 khung đầu.
- Easing tên quen (outCubic, outBack, nhan-manh-vao...) được ưu tiên khi khớp gần bằng bezier; bezier chỉ dùng khi khớp hơn hẳn.
- `co-chu`: font khác nhau lệch 10 đến 15%; chữ in hoa ước theo thân chữ hoa, chữ thường ước theo chiều cao chữ x.
- Không cắt logo, hình, chữ của clip mẫu người khác để dùng lại (xem mục Bản quyền của SKILL.md).

## Tờ phân cảnh (`scripts/phan_canh.py`)

```
python scripts/phan_canh.py du_an/cong_thuc.json [--tu 1 --den 20]
```
Ra `cong_thuc_phan_canh.jpg` (mỗi shot một thẻ: khung giữa shot, mốc, độ dài, cách vào, zoom, rung, độ động, rồi 4 ô chữ) và `cong_thuc_phan_canh.md`. Dải trên cùng là mọi shot theo tỉ lệ độ dài; viền cam là shot trong 3 giây đầu (hook). Mẫu hơn 20 shot: vẽ từng 20 shot, báo người dùng tổng số và hỏi khúc nào cần.

Claude điền `shot[].phan_canh` trong công thức sau khi **xem khung từng shot** (`cong_thuc_khung/shotNNN.jpg`; cần chắc thì xem vài khung liên tiếp quanh điểm cắt):
- `co_canh`: toàn, trung, cận, đặc tả, góc máy (cao, thấp).
- `may`: đứng yên, đẩy vào, kéo ra, lia, cầm tay rung (đã có ước đoán từ số đo, ghi "(ước)": sửa nếu sai). Không ghi tiêu cự như sự thật khi chỉ ước.
- `vi_sao_cat`: vì sao cắt ở đây (trúng beat, hết câu nói, hành động xong, giấu chỗ nối...). Không chỉ tả hình.
- `vai_tro`: vai trò trong câu chuyện (hook, giới thiệu, đẩy nhịp, lộ diện, kết, kêu gọi).
Rồi ghi `giu_va_thay.vi_sao.quy_tac`: một hai câu quy tắc để quay hoặc dựng theo, và vẽ lại tờ.
