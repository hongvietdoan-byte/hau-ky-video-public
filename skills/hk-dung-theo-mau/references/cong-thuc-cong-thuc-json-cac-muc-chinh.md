# Công thức (cong_thuc.json) — các mục chính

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

