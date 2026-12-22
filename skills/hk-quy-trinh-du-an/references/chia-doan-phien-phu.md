# Chia video cho nhiều phiên phụ làm song song

Dùng khi video có từ 3 đoạn trở lên và mỗi đoạn đủ nặng (motion nhiều cảnh, phim AI dài, bản cắt dài). Video ngắn thì làm một mạch: mỗi phiên phụ tốn token để khởi động.

Cái được: phiên chính giữ ngữ cảnh gọn (chỉ đọc tóm tắt của từng đoạn), các đoạn được viết và soát cùng lúc. Phần render không nhanh hơn nhờ chia: hk-motion đã dựng song song theo cảnh, hk-cat-ghep đã xử lý song song từng đoạn, và cả hai dùng lại phần không đổi.

## Ba lớp giữ nhất quán

1. **Khung chung khoá trước** (`chia_doan/khung_chung.json`, chỉ phiên chính sửa): khung, fps, chủ đề, font, màu, nhịp nhạc, âm thanh, hiệu ứng cả video, chuyển cảnh nối giữa các đoạn, thời lượng từng đoạn.
2. **Mỗi phiên phụ một đoạn** (tác tử `hk-lam-doan`): chỉ sửa `chia_doan/dNN/canh.json` (hoặc `ds.json`), tự kiểm với khung chung, xem ảnh duyệt đúng như khi đã ghép, trả tối đa 10 dòng.
3. **Phiên chính ghép và soát chỗ nối**: ghép thành một file rồi dựng một lần; nhạc, giọng, màu tổng, phụ đề làm trên cả video; soát chỗ nối giữa các đoạn.

Không chia: nhạc nền, chỉnh màu tổng, căn phụ đề, mix âm thanh. Những việc này làm một lần trên cả video sau khi ghép.

## Các bước (phiên chính)

```
python scripts/chia_doan.py khoa canh.json --doan 3 [--kich-ban sb.json] [--luu-y "tiêu đề viết hoa"]
python scripts/chia_doan.py giao chia_doan d02 "thêm biểu đồ cột cho số liệu quý"     # yêu cầu riêng từng đoạn
```
Từ kịch bản: `motion.py tu-storyboard sb.json --mau <mẫu> --ra canh.json` trước, rồi `khoa canh.json --kich-ban sb.json`. Phim AI: `phim_ai.py ghep ... --ra ds.json` rồi `khoa ds.json`. `--moc 4,7` để tự chọn cảnh mở đầu mỗi đoạn.

Gọi các tác tử `hk-lam-doan` **trong cùng một lượt** (mỗi đoạn một lời gọi) để chúng chạy song song. Lời giao ngắn: "Làm đoạn d02. Thư mục chia đoạn: <đường dẫn>. Đọc d02/GIAO_VIEC.md." Không có tác tử này thì dùng tác tử chung với lời giao tương tự.

```
python scripts/chia_doan.py trang-thai chia_doan          # mỗi đoạn một dòng
python scripts/chia_doan.py ghep chia_doan --dung ban_v1.mp4 --chat-luong nhap
python scripts/chia_doan.py soat-noi chia_doan ban_v1.mp4  # xem soat_noi_nho.jpg nếu có dòng NÊN XEM
```
`ghep` dừng nếu đoạn nào còn lỗi: giao lại cho tác tử của đoạn đó. Sau ghép, soát như thường (hk-soat-motion, hk-xuat-file-qc).

## Góp ý về sau

Góp ý chạm một đoạn: sửa trong `chia_doan/dNN/` (tự sửa hoặc giao lại tác tử), `kiem`, rồi `ghep --dung`: máy dựng chỉ dựng lại cảnh đổi. Đổi thứ thuộc khung chung (chủ đề, font, nhịp, độ dài đoạn) thì sửa `khung_chung.json` hoặc `khoa ... --lam-lai` (ghi đè các đoạn, nên ghép trước để giữ phần đã làm).

## Kiểm gì

- Lỗi (phải sửa): khoá gốc trong file đoạn, lệch thời lượng quá 1 khung, font ngoài danh sách, file thiếu, máy dựng không đọc được.
- Lưu ý: màu lạ so với chủ đề, kiểu chuyển cảnh chưa dùng trong bản gốc, chuyển cảnh vào đoạn bị sửa (khi ghép dùng của khung chung).
- Soát chỗ nối: nhảy độ sáng, độ đậm màu, tông nóng lạnh, âm lượng lớn hơn hẳn các chỗ nối bên trong đoạn.
