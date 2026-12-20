---
name: hk-bao-cao-so-lieu
description: Biến bảng số liệu (Excel .xlsx, CSV, hoặc link Google Sheet đã chia sẻ) thành video báo cáo động kiểu trang chiếu - mỗi trang một tiêu đề, một biểu đồ trong thẻ và một dòng nhận xét tiếng Việt. Tự đọc số kiểu Việt (12.500 và 12,5), tự nhận cột thời gian, cột nhãn, cột số, tự chọn biểu đồ (đường khi có chuỗi thời gian, cột khi so hạng mục, tròn khi là tỉ lệ, đua cột khi nhiều mục qua nhiều kỳ, so sánh hai kỳ, thẻ KPI có % tăng giảm, bảng hiện từng dòng), rồi xuất canh.json cho hk-motion dựng. Dữ liệu chỉ đọc trên máy. Dùng khi người dùng đưa file Excel/CSV/Google Sheet và muốn video báo cáo, video số liệu, infographic động, tổng kết tháng/quý/năm, bảng xếp hạng đua, hoặc popup số liệu đẹp trong video.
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

## Bảng nào ra biểu đồ nào

| Dạng bảng | Trang tạo ra |
|---|---|
| Thời gian + 1 cột số | thẻ KPI kỳ cuối (+/-% so kỳ trước), biểu đồ đường (từ 5 điểm) hoặc cột |
| Thời gian + nhiều cột số (mỗi cột một mục), hoặc dạng dài Thời gian, Mục, Số | KPI tổng, đường tổng (từ 5 kỳ), **đua cột** qua các kỳ, so sánh hai kỳ cuối |
| Nhãn + 1 cột số | cột xếp hạng (tối đa 8), hoặc **tròn** nếu là tỉ lệ (%, tổng gần 100, tên cột có "tỷ lệ, cơ cấu") |
| Nhãn + 2 cột số dạng hai kỳ (2024, 2025 / kế hoạch, thực tế / tháng trước, tháng này) | KPI tổng, so sánh hai kỳ có % từng mục, bảng chi tiết |
| Thêm cột số | bảng chi tiết hiện từng dòng (6 dòng đầu) |

Đơn vị lấy từ ô (`15%`, `2.000đ`, `24,1 tỷ`) hoặc tên cột (`Doanh thu (tỷ)`). Số lớn tự gọn: 1.240.000 hiện 1,2 tr.

## Thiết kế

Trang dùng khối của hk-motion (thẻ kính mờ, lưới mảnh, số tự đếm, cột mọc lần lượt, đường vẽ dần có chấm chạy theo), màu và font theo chủ đề (`--chu-de`, xem hk-thiet-ke). Mỗi trang một ý: tiêu đề trên, biểu đồ giữa, một câu nhận xét dưới. Muốn chỉnh tay, sửa canh.json theo `hk-motion/references/dinh_dang_json.md` (mục khối số liệu).
