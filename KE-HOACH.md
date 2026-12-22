# Kế hoạch bộ skill hau-ky-video

Cập nhật 21/12/2026. Bản sao của tài liệu kế hoạch, để đi kèm kho.

Bộ skill đang ở bản 0.7.0 với 22 skill, chạy trong Claude Code trên Windows và Mac, không cần phần mềm dựng. Bản 0.7.0 xong 12 mục đã chọn (1 đến 7, 9, 10, 11, 13, 14); 5 mục giai đoạn 4 để đợt sau.

## Cải tổ 0.8: 9 mảng (xong, nhánh cai-to-9-mang)

- [x] Bản đồ `BAN-DO.json`: 9 mảng, mỗi skill gọi code của skill nào, định dạng file dùng chung, việc chờ từng mảng. `BAN-DO.md` do `kiem-thu/kiem_ban_do.py --viet` viết.
- [x] Thư viện chung `skills/hk-chung`: hàm kiểm công cụ, đọc thông tin video, đường dẫn, font, chủ đề màu, hồ sơ học; 20 script gọi về đây.
- [x] Tách file chính hk-motion thành 7 phần; gộp hk-hieu-ung-chu vào hk-motion.
- [x] Skill hk-thich-nghi (mảng 9): học sở thích người đang dùng, tự áp vào brand.json dự án mới. Phần tự gửi góp ý và tổng hợp báo cáo: chưa cần (22/12/2026).
- [x] Bộ chạy thử `kiem-thu/chay_thu.py` cho 9 mảng, so kết quả với bản trước bằng `--chup` / `--so`.

**Từ 0.8, việc chờ của từng mảng nằm trong `BAN-DO.json` (mục `cho`) và hiện trong `BAN-DO.md`.** Các mục dưới đây giữ làm lịch sử.

## Đã làm

| Ngày | Bản | Đã làm |
| --- | --- | --- |
| 21/12/2026 | 0.7.0 | Sửa cảnh nào dựng lại cảnh đó (motion, cắt ghép, phim AI); máy dựng web seek2mp4 bản ghim có nhoè thật, tự nhận máy, đo 2 giây, 3 mức chất lượng, dự phòng Playwright; 6 mẫu web động; tờ storyboard in được, animatic, sổ take, tự ghép từ take đã duyệt. |
| 20/12/2026 | 0.6.0 | Motion mượt có nhịp (Material 3, Carbon, lò xo, so le, khớp phách); 7 chủ đề, 10 font mới, 3 hiệu ứng chữ, thẻ kính mờ; 6 khối số liệu; 11 mẫu; soát thêm đường cong, nhịp, font, màu; skill báo cáo số liệu và thiết kế UI/UX. |
| 20/12/2026 | 0.5.0 | 12 khối, 24 chuyển cảnh, 9 hiệu ứng khung hình, 10 mẫu; chấm điểm thiết kế motion; b-roll có giấy phép; duyệt kế hoạch cắt; máy dựng web (Playwright, Lottie); cài hết một lần và tự cập nhật. |
| 20/12/2026 | 0.4.1 | File zip tự cài: giải nén, mở bằng Claude Code, gõ "cài đặt". |
| 20/12/2026 | 0.4.0 | 20 skill: kịch bản sang storyboard, hình ảnh, motion từ JSON, soát motion; bỏ hết phần Adobe. |
| 11/12/2026 | 0.3.0 | 17 skill: dựng theo clip mẫu, cắt clip ngắn, đổi khung dọc, làm gọn lời nói; phụ đề 10 kiểu. |
| 11/12/2026 | 0.2.1 | 12 skill độc lập; lọc source, cắt ghép, phụ đề, chữ, cài ffmpeg và Python. |
| 11/12/2026 | 0.1.0 | Bản phác 6 skill. |

## Chưa thử trên máy thật

- [ ] Cài trọn trên Windows thật: winget, cai_dat_windows.ps1, luồng giải nén rồi gõ "cài đặt"
- [ ] Cài trọn trên Mac thật: Homebrew, chip M và Intel
- [ ] Máy dựng web với Chromium thật: chữ CSS, Lottie, shader; seek2mp4 trên Windows có GPU và Mac chip M, Intel (đã chạy thật trên Linux)
- [ ] Chép lời bằng faster-whisper với giọng tiếng Việt thật
- [ ] Tìm ảnh, b-roll thật qua Openverse, Wikimedia, Pexels, Pixabay
- [ ] Tạo ảnh AI qua OpenAI hoặc Gemini (trả phí, hỏi trước)
- [ ] Đọc Google Sheet thật bằng đường link chia sẻ
- [ ] Tách lớp 2.5D và bám mặt trên video thật

## Kế hoạch 0.7

### Giai đoạn 1: sửa cảnh nào, dựng lại cảnh đó (xong)
- [x] 1. Dựng lại từng cảnh: đoạn riêng có dấu mọi thứ cảnh dùng; chuyển cảnh thành đoạn riêng; nối không nén lại, âm thanh một lần; soát số khung chỗ nối; dựng song song; xem nhanh riêng cảnh vừa sửa; áp dụng cho motion, cắt ghép, phim AI; dọn đoạn cũ sau khi người dùng đồng ý.

### Giai đoạn 2: nền máy dựng web seek2mp4 (xong)
- [x] 2. Chia việc theo máy dựng: canh.json giữ máy Python; mẫu web đi seek2mp4, lỗi thì lùi Playwright.
- [x] 4. Cài một lần, khoá phiên bản: Node 22.12+, seek2mp4 0.2.9 theo package-lock, Electron vào thư mục riêng (khoảng 400 MB).
- [x] 5. Tự nhận máy: chip M hay Intel, bản macOS, Node chạy qua Rosetta, card đồ hoạ Windows, pin.
- [x] 6. Đo thử 2 giây khi cài: chọn máy dựng, số luồng, có bật nhoè ở mức chuẩn.
- [x] 7. Ba mức chất lượng: nháp nửa độ phân giải; chuẩn 4 khung con nếu đủ nhanh; cao 8 khung con; Mac Intel mặc định không nhoè.
- [x] 9. An toàn và Mac: chỉ dựng trang do bộ tạo, không nhận địa chỉ web; tên file có dấu kiểu Mac; nhắc cắm sạc.

### Giai đoạn 3: mẫu web và quy trình phim AI (xong)
- [x] 3. Bộ mẫu web: chữ động, thẻ 3D, hạt, biểu đồ, Lottie, shader.
- [x] 10. Tờ storyboard in được (PDF A4).
- [x] 11. Animatic từ keyframe, giọng tạm, nhạc tạm.
- [x] 13. Sổ take: đặt tên theo shot, bỏ file trùng, proxy, dọn take bỏ sau khi đồng ý.
- [x] 14. Tự ghép từ sổ take: bản cao thay bản nháp, chỉ xử lý lại shot đó.

### Giai đoạn 4: đợt sau
- [ ] 8. Nền trong suốt qua seek2mp4: dựng hai lượt (màu và mặt nạ) rồi ghép ProRes 4444.
- [ ] 12. Ảnh tĩnh thành cảnh 3D chuyển động: Depth Anything V2 bản nhỏ (Apache-2.0).
- [ ] 15. Real-ESRGAN, RIFE, khử nhấp nháy, chấm take AI méo (kiểm giấy phép file mô hình trước).
- [ ] 16. 3D nhẹ bằng three.js trong máy dựng web.
- [ ] 17. 3D nặng bằng Blender, tuỳ chọn: giấy phép GPL, chỉ gọi như phần mềm ngoài; cần quyết có giữ không.

## Để sau
- [ ] Xuất dòng thời gian sang DaVinci Resolve, Premiere, After Effects (OpenTimelineIO, Apache-2.0) cho người dùng dựng bằng các phần mềm đó.
- [ ] Nhánh dựng thẳng trên CapCut PC: chỉ làm khi có cách thật sự ổn.
- [ ] Giọng đọc tự tạo từ kịch bản: TTS tiếng Việt có giấy phép thương mại rõ.
- [ ] Trang duyệt video có góp ý theo mốc thời gian.
- [ ] Máy tự chạy thử bộ skill trên Windows và Mac mỗi lần ra bản mới.
- [ ] Đổi người theo giọng nói khi hai người ngồi xa nhau.
- [ ] Thư viện LUT và tông màu riêng khai trong brand.json.

## Quy tắc giữ nguyên
- Chỉ dùng thư viện có giấy phép mở rõ ràng (MIT, Apache-2.0, BSD, ISC, OFL); có nghi vấn giấy phép thì không dùng. Không GSAP, không Remotion.
- Cài một lần là xong; về sau cập nhật bằng bản mới hoặc tự cập nhật.
- Chạy trên Windows và Mac, viết cho người không chuyên.
- Mọi lần cài lên máy người dùng đều hỏi trước; không tự đồng ý điều khoản thay người dùng.
- Tạo ảnh hay video AI trả phí chỉ làm khi người dùng đồng ý.
- Người dùng tự mang clip mẫu, nhạc và hình.
- Kho chính giữ riêng tư; kho công khai chỉ để thử.
