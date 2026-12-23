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
| `giu_va_thay.giu` | những gì của mẫu ap_mau.py làm theo: `nhip_cat` (bỏ: mọi shot dài bằng trung bình mẫu), `cat_theo_beat`, `chuyen_canh` (bỏ: cắt thẳng hết), `zoom_rung`, `tong_mau`, `loudness` (bỏ: -14 LUFS), `kieu_chu` |
| `giu_va_thay.thay` | luôn là đồ của người dùng: hình, nhạc, chữ, logo, giọng |
| `giu_va_thay.vi_sao` | Claude ghi mẫu hay ở chỗ nào (vd `{"hook": "cận mặt + số to trong 1 giây đầu"}`); `quy_tac`: câu chốt cả đoạn, in cuối tờ phân cảnh |
| `giu_va_thay.can_soat` | danh sách soát bản dựng; ap_mau.py in ra và ghi vào `_bao_cao.json` |
| `shot[].phan_canh` | `co_canh`, `may`, `vi_sao_cat`, `vai_tro` cho tờ phân cảnh (`may` có sẵn ước đoán từ zoom/rung, ghi "(ước)") |

Một công thức tốt dùng lại được cho cả loạt clip: lưu vào `mau/ten_trend.json` của dự án.

