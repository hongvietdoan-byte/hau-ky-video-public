# Kiểu có tên (`--mau`)

| Tên | Dáng | Hợp với |
|---|---|---|
| `nay-vang` | Cả câu, chữ đang nói nảy vàng, in hoa, giữa | Review, nói chuyện, creator |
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

