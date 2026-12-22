# Tiết kiệm token và ngữ cảnh khi dựng video

Một dự án video dài có thể đi qua hàng chục lệnh và nhiều phiên. Ngữ cảnh đầy thì Claude quên quyết định cũ, chậm và tốn. Giữ theo các quy tắc dưới.

## Đọc gì, không đọc gì

| Thay vì đọc | Dùng |
|---|---|
| `GOP_Y.md`, `PHIEN_BAN.md`, `CHOT_HIEN_TAI.md` mỗi đầu phiên | `vong_gop_y.py trang-thai` |
| `<video>_chu.json` (lời từng chữ, rất dài) | `phu_de.py van <chu.json>` (theo câu, có số dòng), sửa bằng `phu_de.py sua` |
| `<video>_motion_log.json` | `soat_motion.py` (đọc giúp và in tóm tắt) |
| `ung_vien.json`, `cong_thuc.json`, `bang_source.csv` dài | lệnh của skill đã in tóm tắt; mở file chỉ để sửa một mục |
| Ảnh lưới cỡ lớn | ảnh `*_nho.jpg` (khoảng 800 px) để tự soát; bản lớn để người dùng xem |
| Video, ảnh gốc, file âm thanh | không mở; dùng ffprobe hoặc lệnh của skill |

Lệnh nào in quá nhiều thì thêm `| head -40` hoặc ghi ra file rồi chỉ đọc phần cần.

## Việc nặng: giao cho tác tử phụ

Bộ skill có sẵn 4 tác tử phụ (thư mục `agents/` của bộ): `hk-quet-source` (lọc thư mục footage nhiều clip), `hk-doc-mau` (đọc clip mẫu thành công thức), `hk-soat-ban-xuat` (soát nhiều bản xuất), `hk-lam-doan` (làm một đoạn của video đã chia, xem `chia-doan-phien-phu.md`). Gọi bằng công cụ tác tử phụ của Claude Code (Task/Agent) với tên đó; không có thì dùng tác tử chung với lời giao tương tự. Giao những việc đọc nhiều mà chỉ cần kết luận:
- quét và xem ảnh lưới của nhiều clip để chọn source (hk-loc-source);
- đọc một hay nhiều clip mẫu thành công thức (hk-dung-theo-mau);
- soát nhiều bản xuất cho nhiều nền tảng (hk-xuat-file-qc, hk-soat-motion);
- tìm đoạn hay trong live dài (hk-cat-clip-ngan).
Viết lời giao đủ để tác tử phụ tự làm: thư mục, lệnh cần chạy, tiêu chí, và yêu cầu trả về gọn (ví dụ: "trả về tối đa 10 dòng: tên clip, điểm, lý do"). Tác tử phụ không hỏi người dùng, không cài gì, không xoá gì; việc cần người dùng đồng ý thì trả về để phiên chính hỏi.

## Dựng lâu: chạy nền

Bản dựng dài (motion cả video, phim AI, xuất nhiều bản) chạy nền nếu công cụ cho phép, ghi nhật ký ra file, rồi chỉ đọc vài dòng cuối (`tail -5`) khi xong. Không theo dõi từng dòng tiến độ.

## Ghi lại để không phải nhớ

Quyết định đã chốt (nhịp, màu, font, đoạn bị bỏ) ghi vào dữ liệu dựng (JSON) hoặc `vong_gop_y.py ghi-tiep`, không chỉ nói trong hội thoại. Thói quen lâu dài của người dùng: skill hk-thich-nghi.
