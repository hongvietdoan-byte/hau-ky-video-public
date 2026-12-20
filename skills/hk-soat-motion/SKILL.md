---
name: hk-soat-motion
description: Soát video motion trước khi giao để người không chuyên không phải tự soi: khung trùng gây giật, khung nhảy, chuyển động quá nhanh, bắt đầu/dừng cứng, chữ hiện quá ngắn để đọc, chữ quá nhỏ trên điện thoại, chữ nằm ngoài vùng an toàn hoặc dưới nút bấm của TikTok/Reels/Shorts, chữ thiếu tương phản, cảnh quá ngắn, đứng hình lâu, fps không đều, độ lớn tiếng, chớp sáng nguy hiểm (quá 3 lần/giây); chấm điểm thiết kế motion (cảnh như slide, lặp một kiểu, quá nhiều kiểu chuyển cảnh, nhịp đều như máy, easing tuyến tính, vào quá giật hoặc quá lừ đừ, ra chậm hơn vào, đường cong ngược chiều, cắt cảnh và chữ lệch nhịp nhạc, quá nhiều font, quá nhiều màu chữ, cỡ chữ không phân cấp, quá nhiều chữ, nhiều lớp vào cùng lúc); xuất báo cáo có mốc thời gian và tờ duyệt khoanh đỏ chỗ lỗi. Dùng cho mọi video, soát sâu hơn khi có nhật ký từ hk-motion. Dùng khi người dùng nhắc soát, kiểm tra, QC video motion, xem có giật không, chữ có bị che không, hoặc ngay sau khi hk-motion dựng xong.
---

# Soát motion

Cần Python 3.9+, numpy, Pillow, ffmpeg. Đường dẫn `scripts/...` tính từ thư mục skill này.

```
python scripts/soat_motion.py video.mp4 [--nen-tang doc-mxh|youtube|khong] [--ban-xem]
```
- Tự đọc `video_motion_log.json` nếu có (hk-motion ghi khi dựng) để soát chữ, vùng an toàn, tốc độ từng lớp. Video bất kỳ vẫn soát được phần giật, tốc độ, đứng hình, kỹ thuật.
- Ra: `video_soat.txt` (đọc được ngay), `video_soat.json`, tờ duyệt `video_soat.jpg` (khung giữa mỗi cảnh + khung lỗi viền đỏ, khung xanh là vùng an toàn và cột nút bấm của app dọc), `--ban-xem` thêm bản 540p nhẹ để gửi duyệt.
- Mã thoát: 0 đạt, 1 có lỗi nặng, 2 chỉ có lưu ý.

## Cách dùng kết quả

1. Claude đọc `_soat.txt` và mở `_soat.jpg` xem bằng mắt.
2. **Lỗi nặng phải sửa trước khi giao**: khung trùng (giật), fps không đều, đỉnh âm sát 0 dB, chữ hiện chưa tới 60% thời gian cần đọc, chớp sáng quá 3 lần mỗi giây.
3. **Điểm thiết kế motion** (khi có nhật ký hk-motion): từ 80 là ổn. Dưới 80 thì sửa các mục `tk_` trước khi giao, trừ khi người dùng muốn đúng phong cách đó.
4. **Lưu ý**: Claude tự quyết sửa hay giữ, và nói ngắn với người dùng những cái giữ lại có chủ ý (ví dụ chớp nhanh trong trailer).
5. Sửa ở file JSON của hk-motion rồi dựng lại, soát lại đến khi không còn lỗi nặng.

## Sửa nhanh theo lỗi

| Báo | Sửa trong hk-motion |
|---|---|
| chữ hiện ngắn | tăng `dai` cảnh, bớt chữ, hoặc cho chữ vào sớm hơn (`bd`) |
| chữ nhỏ | tăng `co` (dọc 1080x1920: chữ chính từ 70 px, phụ từ 50 px) |
| ngoài vùng an toàn / dưới nút | dời `vi_tri` vào giữa, giảm `rong_toi_da` để chữ không lấn cột phải |
| tương phản thấp | thêm `vien`, `nen_chu`, hoặc lớp `hinh` dạng `mo-dan` sau chữ |
| khung cứng | đổi easing sang `nhan-manh-vao` / `lo-xo-nhe`, kéo dài `dai` của vào/ra |
| camera nhanh | giảm khoảng zoom/lia, hoặc dựng `--chat-luong cao` để có nhoè |
| đứng hình | thêm camera đẩy nhẹ, `lac_tay`, hạt bụi, hoặc tách cảnh |
| độ lớn tiếng | chỉnh `am_luong_nhac`, `lufs` trong `am_thanh` |
| chớp nguy hiểm | bớt `chop`/`glitch`, giãn các lần chớp trắng ra hơn 0,35 giây |
| `tk_nhu_slide` | thêm camera `tu`/`den`, `lien_tuc` cho ảnh, hạt bụi, hoặc một khối động |
| `tk_don_dieu` | xen kiểu chữ hoặc chuyển cảnh khác ở cảnh nhấn |
| `tk_lon_xon` | giữ 2 đến 3 kiểu chuyển cảnh chủ đạo |
| `tk_nhip_deu` | cảnh nhấn ngắn (1,5 đến 2 giây), cảnh kể dài hơn; đặt chuyển cảnh trúng nhịp nhạc |
| `tk_tuyen_tinh` | đổi `easing` của vào/ra sang `nhan-manh-vao` / `nhan-manh-ra` (hoặc bỏ trống để dùng mặc định) |
| `tk_nhieu_chu` | tách thành 2 cảnh hoặc rút gọn câu |
| `tk_don_dap` | so le `bd` các lớp 0,1 đến 0,2 giây |
| `tk_vao_giat` / `tk_vao_lu` | để `vao.dai` 0,2 đến 0,6 giây (thẻ, chữ 0,4 đến 0,6) |
| `tk_ra_cham` | `ra.dai` khoảng 70% `vao.dai` |
| `tk_sai_duong_cong` | vào dùng `nhan-manh-vao` (hoặc `lo-xo`), ra dùng `nhan-manh-ra` |
| `tk_lech_nhip` / `tk_chu_lech_nhip` | dời mốc cảnh về phách; đặt `"khop_nhip": true` ở gốc canh.json |
| `tk_nhieu_font` | dùng vai font của chủ đề (`tieu-de`, `noi-dung`, `so`, `nhan`), bỏ font gọi tên riêng |
| `tk_nhieu_mau_chu` | để chữ lấy màu chủ đề; chỉ một màu nhấn cho từ khoá |
| `tk_phan_cap_yeu` | tiêu đề to hơn nội dung ít nhất 1,5 lần (92 và 56 ở khung dọc) |

Tóm tắt trong `_soat.json` mục `thiet_ke` có thêm: chủ đề, các họ font, màu chữ, tỉ lệ cắt cảnh và chữ trúng nhịp (`nhip`). Nguyên tắc thiết kế đầy đủ: skill hk-thiet-ke.

Vùng an toàn `doc-mxh`: chữ trong khoảng 4% đến 96% bề ngang, 9% đến 80% chiều cao, tránh cột nút bên phải (từ 86% bề ngang, 45% đến 86% chiều cao). App thay giao diện thường xuyên: đây là mức an toàn chung, không phải số chính xác của một app.
