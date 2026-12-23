---
name: hk-thich-nghi
description: Học sở thích lâu dài của người đang dùng (phụ đề, logo, nhạc so với lời, màu, nhịp cắt) từ góp ý và lời họ nói, tự áp vào brand.json dự án mới; dữ liệu chỉ trên máy. Dùng khi bắt đầu, chốt dự án, khi nghe lần sau cũng vậy, tôi luôn thích, nhớ giúp tôi, đừng bao giờ.
---

# Thích nghi theo người dùng (mảng 9: Học từ dự án)

Mục tiêu: người dùng không phải góp ý cùng một điều ở mỗi dự án. Điều họ đã chê hoặc đã chọn nhiều lần thì bộ skill nhớ và làm đúng ngay từ bản đầu của dự án sau.

Chỉ cần Python 3.9+. Đường dẫn `scripts/...` tính từ thư mục skill này. Dữ liệu ở `~/.hau-ky-video/hoc/` (`so_thich.json`, `lich_su.json`), ngoài thư mục bộ skill nên cập nhật bản mới không mất.

## Khi nào chạy

1. **Đầu dự án** (skill hk-quy-trinh-du-an, mục đầu phiên của dự án mới): `python scripts/thich_nghi.py ap <thư_mục_dự_án>`. Lệnh đưa sở thích đã học vào `brand.json` của dự án, **không ghi đè** mục dự án đã đặt riêng (dự án có quy định thương hiệu thì quy định đó thắng). Nói người dùng một dòng: "Tôi áp theo thói quen của bạn: logo 180 px, nhạc nhỏ hơn lời." Đọc cả mục `thoi_quen` trong brand.json (nhịp, chuyển cảnh, tông màu, ghi chú) và làm theo khi dựng.
   - Các script **tự tìm** `brand.json` cạnh file đang làm (lên tới 3 cấp thư mục), không cần nhớ thêm cờ: phụ đề, chữ động, motion và mẫu web (màu chính, màu nhấn, font), đo và soát độ lớn tiếng, bản xuất (`xuat_nen_tang.py --hoan-thien`: logo, LUT, LUFS, preset). Chỉ mục `thoi_quen` là Claude đọc và làm theo. Tắt: `--khong-brand` hoặc `HKV_KHONG_BRAND=1`.
2. **Khi chốt bản cuối**: `python scripts/thich_nghi.py tong-ket <thư_mục_dự_án>`. Lệnh đọc `GOP_Y.md`, gắn mỗi góp ý với một khoá sở thích nếu có, và nhớ lại để so với các dự án trước. Sau đó:
   - Góp ý **lặp lại từ 2 dự án** mà chưa ghi nhớ: hỏi người dùng một câu gom các điều đó, ví dụ "Hai dự án gần đây bạn đều chê logo nhỏ và nhạc lấn lời. Lần sau tôi để logo 180 px và nhạc nhỏ hơn lời 3 dB luôn nhé?"
   - Góp ý chỉ gặp một lần: không hỏi, không ghi (thường chỉ đúng cho dự án đó). Lịch sử vẫn giữ để lần sau so.
3. **Bất cứ lúc nào người dùng nói một thói quen lâu dài** ("tôi luôn để phụ đề vàng", "đừng bao giờ dùng chuyển cảnh xoay"): ghi ngay, rồi nhắc lại một câu ngắn cho họ ("Đã nhớ: phụ đề vàng"). Không chắc đó là ý cho mọi dự án hay chỉ dự án này thì hỏi một câu.

## Nguyên tắc

- **Chỉ ghi điều người dùng nói rõ hoặc đồng ý.** Không tự suy diễn thói quen từ một lần góp ý.
- Chọn giá trị cụ thể từ cách đã sửa trong `GOP_Y.md` (cột Cách xử lý) khi có, và nói giá trị đó trong câu hỏi để người dùng duyệt đúng con số.
- Quy định của dự án (brand.json do khách hàng hoặc thương hiệu đưa) luôn thắng sở thích chung.
- Người dùng bảo quên thì quên ngay (`quen`), không nhắc lại điều đã quên.
- Không ghi tên khách hàng, nội dung kịch bản, hay thông tin riêng vào sở thích; chỉ ghi cách dựng.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Lệnh: `references/lenh.md`
