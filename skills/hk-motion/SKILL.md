---
name: hk-motion
description: Dựng video motion từ JSON không cần phần mềm dựng: chữ động tiếng Việt, khối dựng sẵn (thanh tên, biểu đồ, KPI), chủ đề, camera, chuyển cảnh, 11 mẫu, máy dựng web (Lottie, shader), chữ nền trong suốt. Dùng khi làm video motion, giải thích, top list, tin nhanh, trailer, kinetic text, lower third, infographic.
---

# Dựng motion từ JSON

Chạy trên Windows, macOS, Linux. Cần Python 3.9+, `numpy`, `Pillow`, ffmpeg (kiểm bằng skill hk-moi-truong). Tuỳ chọn `resvg-py` để dùng thẳng file `.svg`; Playwright + Chromium cho máy dựng web. Đường dẫn `scripts/...` tính từ thư mục skill này. Windows: chạy `py -X utf8 scripts\motion.py ...`.

## Quy trình (Claude làm, người dùng chỉ duyệt)

1. **Có storyboard** (skill hk-kich-ban) và hình (skill hk-hinh-anh) → tạo file cảnh từ mẫu:
   `python scripts/motion.py tu-storyboard sb.json --mau giai-thich --ra canh.json`
   Không có storyboard thì viết thẳng `canh.json` theo `references/dinh_dang_json.md`.
2. **Soát file**: `python scripts/motion.py kiem canh.json` (dòng thời gian, thiếu ảnh/font, chữ hiện quá ngắn).
3. **Xem nhanh** (vài giây): `python scripts/motion.py xem canh.json` → ảnh `canh_xem.jpg` (đầu, giữa, cuối mỗi cảnh). Claude tự xem bản nhỏ `canh_xem_nho.jpg` (ít token hơn), sửa JSON, xem lại đến khi ổn. Sửa bằng mắt trước, dựng sau.
4. **Bản nháp** cho người dùng xem: `python scripts/motion.py dung canh.json --ra nhap.mp4 --chat-luong nhap` (nửa độ phân giải, nhanh).
5. **Bản cuối**: `--chat-luong chuan` (mặc định) hoặc `cao` (thêm nhoè chuyển động ở chỗ chuyển động nhanh, lâu hơn khoảng 3 lần). Dựng một đoạn: `--tu 5 --den 9`.
6. **Soát** bằng skill hk-soat-motion (tự đọc `<tên>_motion_log.json`, in tóm tắt; Claude không mở file nhật ký). Sửa hết lỗi nặng; điểm thiết kế dưới 80 thì sửa các mục `tk_`.

Sửa một cảnh chỉ dựng lại cảnh đó (mặc định, đoạn lưu ở `.motion_tam/`); `--canh 3` dựng nhanh quanh cảnh 3. Trước khi viết `canh.json` lần đầu, đọc `references/nguyen-tac-de-motion-trong-chuyen-nghiep.md`.

## Khi có lỗi

- `Không thấy font`: `motion.py font` xem tên đúng.
- `Đọc .svg cần resvg-py`: hỏi người dùng rồi `python -m pip install resvg-py`, hoặc đổi SVG sang PNG bằng hk-hinh-anh `ve`.
- Ảnh vỡ khi camera zoom mạnh: đặt `"phong_anh": 1.5` ở gốc JSON (dựng ảnh lớn hơn), hoặc dùng ảnh gốc lớn hơn.
- Dựng chậm: dựng `--chat-luong nhap` để duyệt; giảm số hạt (`so`) và số lớp ảnh toàn khung.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Sửa một cảnh, dựng lại một cảnh: `references/sua-mot-canh-dung-lai-mot-canh.md`
- Mẫu dựng sẵn (motion.py mau): `references/mau-dung-san-motion-py-mau.md`
- Khối dựng sẵn, hiệu ứng khung hình, chuyển cảnh: `references/khoi-dung-san-hieu-ung-khung-hinh-chuyen.md`
- Chủ đề thiết kế: `references/chu-de-thiet-ke.md`
- Mẫu web động và máy dựng web: `references/mau-web-dong-va-may-dung-web.md`
- Chữ kiểu web trong canh.json (motion_web.py): `references/chu-kieu-web-trong-canh-json-motion-web.md`
- Chữ động nhanh, nền trong suốt (tao_chu.py): `references/chu-dong-nhanh-nen-trong-suot-tao-chu-py.md`
- Nguyên tắc để motion trông chuyên nghiệp: `references/nguyen-tac-de-motion-trong-chuyen-nghiep.md`
- Font Việt hoá đi kèm: `references/font-viet-hoa-di-kem.md`
- Âm thanh: `references/am-thanh.md`
- Video dài chia cho nhiều phiên phụ làm song song: skill hk-quy-trinh-du-an, `references/chia-doan-phien-phu.md`
