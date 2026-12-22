---
name: hk-bao-cao-so-lieu
description: Biến Excel, CSV, Google Sheet thành video báo cáo động: tự đọc số kiểu Việt, tự chọn biểu đồ, viết nhận xét, ra canh.json cho hk-motion. Dùng khi có file số liệu và muốn video báo cáo, infographic, tổng kết tháng quý, đua cột, popup số liệu.
---

# Báo cáo số liệu thành video

Cần Python 3.9+ (chỉ thư viện chuẩn; có openpyxl thì đọc Excel tốt hơn). Dựng video bằng skill **hk-motion**. Đường dẫn `scripts/...` tính từ thư mục skill này.

```
python scripts/bao_cao.py doc       du_lieu.xlsx [--trang "Doanh thu"]     # xem bảng đọc được có đúng không
python scripts/bao_cao.py phan-tich du_lieu.csv                            # loại cột, biểu đồ đề xuất, câu nhận xét
python scripts/bao_cao.py tao       du_lieu.csv --ra canh.json --tieu-de "Tổng kết quý 4" [--phu-de ...]
       [--chu-de toi-hien-dai] [--ti-le 9:16|16:9|1:1|4:5] [--nguon-ghi "Số liệu nội bộ"] [--cot "Doanh thu"] [--toi-da 6]
python <hk-motion>/scripts/motion.py dung canh.json --ra bao_cao.mp4
```

## Quy trình cho Claude

1. Chạy `doc` trước, đọc kết quả: dòng tiêu đề đúng chưa, số đọc đúng chưa (12.500 là mười hai nghìn năm trăm, 12,5 là mười hai phẩy năm). Dòng "Tổng/Cộng" tự bỏ để biểu đồ không lệch.
2. Chạy `phan-tich`, nói ngắn với người dùng sẽ có những trang nào và câu nhận xét chính. Nhận xét là phép tính trên số của họ (tăng bao nhiêu %, ai dẫn đầu), không suy diễn nguyên nhân.
3. `tao` ra canh.json, rồi `motion.py xem canh.json` để xem nhanh, sửa nếu cần (đổi tiêu đề, bớt trang, đổi chủ đề), rồi `dung`.
4. Soát bằng hk-soat-motion trước khi giao.

## Nguồn dữ liệu

- **CSV/TSV**: tự nhận dấu phân cách (`,` `;` tab), tự nhận mã hoá (UTF-8, UTF-16, Windows).
- **Excel .xlsx**: trang đầu tiên, hoặc `--trang "Tên trang"`. Đọc giá trị đã tính của công thức. File .xls đời cũ: lưu lại thành .xlsx.
- **Google Sheet**: dán link. Trang tính phải để "Bất kỳ ai có đường liên kết" (Người xem); link có `gid=` thì đọc đúng trang đó. Máy chỉ tải bảng về, giống bấm Tải xuống CSV, không đăng nhập. Nếu người dùng không muốn mở chia sẻ: Tệp > Tải xuống > CSV rồi đưa file.
- Dữ liệu không gửi đi đâu, không dùng dịch vụ ngoài.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Bảng nào ra biểu đồ nào: `references/bang-nao-ra-bieu-do-nao.md`
- Thiết kế: `references/thiet-ke.md`
