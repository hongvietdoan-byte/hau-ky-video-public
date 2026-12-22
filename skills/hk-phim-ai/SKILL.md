---
name: hk-phim-ai
description: Quy trình phim AI từ kịch bản tới bản dựng: storyboard, Character Bible, keyframe, video gen nháp rồi bản cao, tờ storyboard in được, animatic, sổ take, tự ghép, sổ chi phí. Dùng khi nhắc phim AI, video AI, Seedance, Kling, Veo, Runway, keyframe, prompt, nhân vật nhất quán.
---

# Phim AI: từ kịch bản tới bản dựng

Nguyên tắc: **rẻ trước, đắt sau** — mọi thứ duyệt ở bản rẻ (chữ, ảnh tĩnh, video nháp độ phân giải thấp) rồi mới sinh bản đắt. Người dùng góp ý ở mỗi cổng duyệt theo vòng của skill hk-quy-trinh-du-an (nếu có).

## Các bước

1. **Kịch bản & storyboard JSON** — mỗi cảnh một mục theo `references/storyboard_mau.json`: `shot`, `lens`, `goc_may`, `anh_sang`, `mood`, `nhan_vat`, `hanh_dong`, `keyframe`, `thoai`, `thoi_luong`, `prompt`, `rui_ro_ip`, `trang_thai`. Cổng duyệt 1: người dùng đọc bảng cảnh (thời lượng tổng, nhịp).
2. **Character Bible** — mỗi nhân vật: ngoại hình cố định (tóc, mắt, dáng, trang phục, phụ kiện), câu mô tả chuẩn dùng lại **nguyên văn** trong mọi prompt, ảnh tham chiếu, điều cấm đổi. Ánh sáng chung của phim cũng viết thành câu chuẩn (giờ trong ngày, hướng nguồn sáng, nhiệt độ màu) — giúp các shot khớp màu.
3. **Ảnh keyframe** cho khung mở đầu mỗi shot. **Không đặt keyframe ở đỉnh hành động** (đang đấm, đang nhảy) — đặt ở tư thế chuẩn bị để video gen có chỗ chuyển động; keyframe ở đỉnh hay cho clip đơ hoặc giật ngược. Cổng duyệt 2: tờ storyboard (`phim_ai.py to`) và animatic (`phim_ai.py animatic`).
4. **Nháp video độ phân giải thấp** cho mọi shot. Cổng duyệt 3: `phim_ai.py ghep --dung` ghép nháp theo storyboard rồi gửi bản xem — người dùng duyệt nhịp, diễn xuất, liền mạch.
5. **Bản chất lượng cao chỉ cho take đã duyệt**. Ghi vào sổ take bằng `phim_ai.py nhan-take --loai cao` (shot, take, seed, prompt, mô hình, độ phân giải, trạng thái, đường dẫn file).
6. **Lọc take hỏng tự động** trước khi người dùng xem: skill hk-loc-source (mờ, đứng hình, khung đen, trùng lặp) + Claude xem ảnh lưới từng take (tay/mặt méo, chữ rác, vật biến dạng).
7. **Âm thanh**: voice/TTS theo câu → đặt và khớp miệng (skill hk-am-thanh: `quiet_cut.py`, atempo ≤ 1,15); SFX/nhạc; chuẩn loudness. Clip có tiếng sẵn thì tách lời trước khi mix.
8. **Màu**: khớp màu các shot theo shot chuẩn (skill hk-mau-anh-sang, `khop_mau.py`), hạt chung cho cả phim.
9. **Che/kiểm duyệt** nếu cần (skill hk-vfx-ghep, `che_mo.py`); chữ/logo/phụ đề thật ghép ở hậu kỳ (hk-motion `tao_chu.py`, hk-phu-de).
10. **Xuất & cổng soát**: skill hk-xuat-file-qc / hk-xuat-nen-tang.

## Quy tắc prompt tránh rủi ro bản quyền / nhận diện

- Không đưa **tên game, tên thương hiệu, logo, HUD, chữ đọc được** vào prompt; dùng ảnh tham chiếu cho nhân vật/trang phục.
- Không mô tả người thật/người nổi tiếng bằng tên; không dùng ảnh người thật làm tham chiếu khi chưa có sự đồng ý của họ.
- Chữ, logo, HUD thật ghép ở hậu kỳ, không để AI vẽ.
- Ghi rủi ro IP vào từng cảnh (`rui_ro_ip`); điều khoản sử dụng thương mại của từng dịch vụ sinh — hỏi người dùng đã kiểm chưa.

## Token & dữ liệu

- Khoá API đọc từ biến môi trường (`os.environ[...]`), không bao giờ ghi vào script, log, JSON, manifest hay ghi chú.
- Gửi kịch bản/ảnh/nhân vật **chưa phát hành** lên một dịch vụ sinh mà dự án chưa dùng trước đó → hỏi người dùng trước.
- Sinh hàng loạt qua API: giới hạn số job mỗi đợt theo mức người dùng đã duyệt; dừng và báo nếu lỗi lặp (đừng thử lại vô hạn — mỗi lần thử là tiền).

## Đọc thêm khi cần

Chi tiết nằm trong `references/` của skill này; chỉ mở file của phần đang làm:
- Máy làm hộ: scripts/phim_ai.py: `references/may-lam-ho-scripts-phim-ai-py.md`
- Sổ chi phí CHI_PHI.md (bắt buộc): `references/so-chi-phi-chi-phi-md-bat-buoc.md`
- Sổ lỗ hổng LO_HONG.md: `references/so-lo-hong-lo-hong-md.md`
- Mẫu: `references/mau.md`
- Video dài chia cho nhiều phiên phụ làm song song: skill hk-quy-trinh-du-an, `references/chia-doan-phien-phu.md`
