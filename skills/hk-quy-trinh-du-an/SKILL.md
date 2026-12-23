---
name: hk-quy-trinh-du-an
description: Quy trình để Claude dựng trọn một video tới bản final, người dùng chỉ góp ý: thư mục, phiên bản, gói duyệt, ghi góp ý theo mốc, bàn giao, chia đoạn cho phiên phụ. Dùng khi bắt đầu, tiếp tục, góp ý hoặc chốt dự án, nói làm tiếp, bản mới, sửa theo góp ý, chốt bản.
---

# Quy trình dự án video (Claude dựng trọn, người dùng góp ý)

Vai trò: **Claude làm hết** và tự soát, **người dùng chỉ xem và góp ý**: mỗi lần gửi là bản đã sạch lỗi kỹ thuật.

## Chuẩn bị

Cần ffmpeg, Python 3.9+ (skill hk-moi-truong; chỉ cài khi người dùng đồng ý). Đường dẫn `scripts/...` tính từ thư mục skill này. Gói riêng: `references/chuan-bi.md`.

## 1. Thư mục chuẩn

`YEU_CAU.md` (brief), `CHOT_HIEN_TAI.md` (bản mới nhất, việc làm tiếp), `PHIEN_BAN.md`, `GOP_Y.md` (script tự ghi), `brand.json` (tuỳ chọn), `nguon/` (gốc, không sửa tại chỗ), `_lam_viec/` (script pNNN), `_duyet/<bản>/`, `xuat/`. Chưa có thì hỏi rồi tạo; không tự dời file của người dùng. Sơ đồ đủ: `references/1-thu-muc-chuan.md`.

## 2. Đầu phiên, cuối phiên (giữ ngữ cảnh gọn)

- **Đầu phiên**: `python scripts/vong_gop_y.py trang-thai --du-an <thư_mục>` (khoảng 10 dòng: bản mới nhất, ý còn mở, việc làm tiếp, script mới nhất, thói quen người dùng). Chỉ mở `GOP_Y.md`, `PHIEN_BAN.md` hay script khi việc đang làm cần. Tóm 2 đến 3 dòng cho người dùng.
- **Cuối phiên, hoặc trước khi ngữ cảnh đầy**: `python scripts/vong_gop_y.py ghi-tiep "đang làm gì, script nào, bước tiếp"` để phiên sau chỉ cần `trang-thai`.
- **Dự án mới**: `python ../hk-thich-nghi/scripts/thich_nghi.py ap <thư_mục>` (áp thói quen đã học vào brand.json), nói một dòng đã áp gì; làm theo mục `thoi_quen` khi dựng.
- Kiểm bản mới (chỉ đọc): `python ../../cai-dat/cai_dat.py cap-nhat --kiem --moi-tuan`; có bản mới thì hỏi trước khi `cap-nhat`.
- **Tiết kiệm ngữ cảnh**: không mở file lớn (`_motion_log.json`, `_chu.json`, video, ảnh gốc), dùng lệnh tóm tắt của skill; việc nặng giao tác tử phụ, dựng dài chạy nền (`references/tiet-kiem-ngu-canh.md`).
- **Video từ 3 đoạn nặng trở lên**: `scripts/chia_doan.py` khoá khung chung, tác tử `hk-lam-doan` làm từng đoạn song song, phiên chính ghép và soát chỗ nối (`references/chia-doan-phien-phu.md`).

## 3. Dựng lại được

- Mọi thao tác là script đánh số `_lam_viec/pNNN_ten.py|sh`; sửa thì tạo số mới, không ghi đè. Bản dựng mô tả bằng dữ liệu (danh sách cắt, mốc chữ, mốc SFX): sửa góp ý là sửa dữ liệu rồi chạy lại.
- Nháp nhỏ (540 đến 720p) cho vòng đầu; bản đủ khi nhịp, bố cục đã ổn.
- **Bản giao**: lọc source → cắt ghép → VFX → **bản sạch không chữ** → âm thanh → `xuat_nen_tang.py --hoan-thien` (màu, logo, phụ đề từng khung, tiếng, đổi khung: nén một lần mỗi nền tảng) → soát từng file. Đóng chữ vào bản ngang rồi đổi dọc thì chữ bị cắt.

## 4. Phiên bản & vòng góp ý

Tên bản `v1, v2…` (song song: `v3A`, `v3B`). Mỗi lần gửi: render → **tự soát** (hk-xuat-file-qc `cong_soat.py`; có lỗi thì sửa, không gửi) → `python scripts/vong_gop_y.py goi xuat/ban_v3.mp4 --ban v3 --thay-doi "..."` → gửi bản xem, ảnh lưới, 3 đến 5 dòng thay đổi, tối đa 1 câu hỏi. Góp ý ghi **nguyên lời** theo mốc: `vong_gop_y.py gop-y --ban v3 "00:12 logo nhỏ quá" "- màu hơi tối"`; sửa xong: `vong_gop_y.py xong 4 5 --ban v4 --cach "..."`. Ý mơ hồ thì hỏi lại, đừng đoán. Chi tiết: `references/4-phien-ban-va-vong-gop-y.md`.

## 6. Chốt & bàn giao

Chốt khi người dùng nói chốt và không còn ý mở: cập nhật `CHOT_HIEN_TAI.md` (file giao, thông số, script dựng lại, lưu ý dùng), xuất kèm stem nếu có voice. Sau đó `python ../hk-thich-nghi/scripts/thich_nghi.py tong-ket <thư_mục>`; góp ý lặp từ 2 dự án thì hỏi người dùng có muốn nhớ cho dự án sau không (skill hk-thich-nghi).

## 8. An toàn

- Không cài phần mềm, không đổi cài đặt máy khi chưa hỏi.
- Token dịch vụ đọc từ biến môi trường, không ghi vào file/log/script.
- Không đưa file chưa phát hành lên dịch vụ/repo công khai khi chưa được đồng ý.

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Tiết kiệm token và ngữ cảnh (tác tử phụ, chạy nền, đọc gì): `references/tiet-kiem-ngu-canh.md`
- 5. Công thức theo loại sản phẩm: `references/5-cong-thuc-theo-loai-san-pham.md`
- 7. Dọn file: `references/7-don-file.md`
- Tuỳ chọn: mở lại trong phần mềm dựng: `references/tuy-chon-mo-lai-trong-phan-mem-dung.md`
