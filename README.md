# hau-ky-video: bộ skill dựng và hậu kỳ video cho Claude Code

Bản 1.0.0 (24/12/2026). 22 skill chia 9 mảng, **mỗi skill dùng riêng được**, không gắn thương hiệu, **không cần phần mềm dựng nào** (không Premiere, không After Effects). Chạy trên Windows, macOS, Linux. Người dùng không cần biết dựng: đưa thư mục clip hoặc một kịch bản, nói muốn video kiểu gì, rồi xem bản nháp và góp ý; Claude làm phần còn lại, tự soát lỗi trước khi gửi.

## Bắt đầu nhanh cho người không chuyên

Sau khi cài (mục dưới), mở Claude Code trong thư mục dự án và nói, ví dụ:
- "Kiểm tra máy để làm video" (lần đầu trên máy mới).
- "Làm video dọc 30 giây kiểu top list từ kịch bản trong file kich_ban.txt."
- "Dựng clip highlight 9:16 từ thư mục source này, phụ đề kiểu trend."
- "Cắt 5 clip ngắn hay nhất từ buổi live này."
- "Làm video báo cáo dọc từ file doanh_thu.xlsx, màu theo thương hiệu #ff4d00."

## 22 skill, 9 mảng

Bản đồ đầy đủ (skill nào gọi skill nào, việc còn chờ từng mảng, mắt xích cần để ý): `BAN-DO.md`. Code và tài nguyên dùng chung (hàm đọc video, 41 font, chủ đề màu) nằm ở `skills/hk-chung/` (không phải skill).

### 1. Nền tảng

| Skill | Làm gì |
|---|---|
| `hk-moi-truong` | kiểm tra/cài ffmpeg, Python, gói Python, máy dựng web; cài hết một lần; cập nhật bộ skill lên bản mới (chỉ làm khi người dùng đồng ý) |

### 2. Nguồn và tiền kỳ

| Skill | Làm gì |
|---|---|
| `hk-loc-source` | lọc clip hỏng/mờ/tối/trùng, tách cảnh, ảnh lưới để chọn theo nội dung, tìm theo lời nói |
| `hk-kich-ban` | kịch bản → storyboard có thời lượng, khớp theo giọng đọc và nhịp nhạc |
| `hk-hinh-anh` | tìm ảnh và **video b-roll** được dùng thương mại (ghi nguồn), Claude tự vẽ SVG, nền tự tạo, tách lớp 2.5D, ảnh AI (trả phí, hỏi trước) |
| `hk-dung-theo-mau` | đọc công thức từ clip mẫu rồi dựng source mới theo đúng công thức |

### 3. Cắt dựng

| Skill | Làm gì |
|---|---|
| `hk-cat-ghep` | dựng từ danh sách cắt, chuyển cảnh, cắt khoảng lặng, bắt beat, EDL |
| `hk-lam-gon-loi-noi` | cắt ờ à ừm, lặp chữ, lặng dài, câu nói lại; **kế hoạch cắt để duyệt trước khi dựng**; zoom nhấn |
| `hk-cat-clip-ngan` | tìm đoạn hay trong live/video dài, chấm hook, cắt clip có chữ hook |
| `hk-doi-khung-doc` | 16:9 → 9:16 bám mặt, chuyển động, con trỏ; chia gameplay + facecam |

### 4. Motion và thiết kế

| Skill | Làm gì |
|---|---|
| `hk-motion` | dựng video motion từ JSON: 22 hiệu ứng chữ tiếng Việt, đường cong chuyển động chuẩn Material 3 / IBM Carbon, lò xo, so le có nhịp, khớp nhịp nhạc; 7 chủ đề thiết kế; chữ chuyển màu/vân ảnh/phát sáng; 18 khối dựng sẵn (thanh tên, thẻ KPI, biểu đồ cột, đường, tròn, đua cột, so sánh hai kỳ, bảng, đếm ngược, nút đăng ký...); thẻ kính mờ; camera giật theo nhịp, parallax, 24 chuyển cảnh, 9 hiệu ứng khung hình, âm thanh tự trộn; 11 mẫu; 41 họ font Việt hoá; máy dựng web tuỳ chọn (chữ CSS, Lottie, shader); chữ động nhanh nền trong suốt (tiêu đề, lower third, chữ theo nhịp) |
| `hk-thiet-ke` | **UI/UX cho video**: lưới, thang chữ, màu 60-30-10, tương phản, thẻ và popup số liệu, quy tắc biểu đồ, nhịp chuyển động; chủ đề riêng từ màu thương hiệu |
| `hk-bao-cao-so-lieu` | **Excel, CSV, Google Sheet → video báo cáo động**: tự đọc số kiểu Việt, tự chọn biểu đồ, tự viết nhận xét, dữ liệu chỉ đọc trên máy |

### 5. Âm thanh và phụ đề

| Skill | Làm gì |
|---|---|
| `hk-am-thanh` | ducking, SFX tự đặt, loudness, cắt ở điểm êm, soát lời |
| `hk-phu-de` | Whisper → SRT/ASS, 10 kiểu trend, ngắt dòng tiếng Việt không tách từ ghép, emoji, chữ sau người, burn |

### 6. Màu và VFX

| Skill | Làm gì |
|---|---|
| `hk-mau-anh-sang` | HDR→SDR, LUT, khớp màu shot theo shot chuẩn, brand.json |
| `hk-vfx-ghep` | popup, che mờ/khảm bám vật, ổn định, ghép màn hình, phông xanh, hiệu ứng beat |

### 7. Soát và xuất

| Skill | Làm gì |
|---|---|
| `hk-soat-motion` | soát giật khung, tốc độ, chữ đủ thời gian đọc, cỡ chữ, vùng an toàn TikTok/Reels/Shorts, tương phản, chớp sáng nguy hiểm, **chấm điểm thiết kế motion** (như slide, đơn điệu, lộn xộn, nhịp đều, đường cong vào/ra, lệch nhịp nhạc, quá nhiều font hoặc màu chữ, cỡ chữ không phân cấp), tờ duyệt khoanh đỏ |
| `hk-xuat-file-qc` | cổng soát tự động + báo cáo, ProRes alpha, soát alpha |
| `hk-xuat-nen-tang` | một lệnh ra YouTube/TikTok/Shorts/Reels/vuông/bản xem nhanh/ProRes |

### 8. Quy trình trọn gói

| Skill | Làm gì |
|---|---|
| `hk-quy-trinh-du-an` | khung thư mục dự án, công thức theo loại video, vòng góp ý theo phiên bản |
| `hk-phim-ai` | phim AI: kịch bản → storyboard → nhân vật → keyframe → bản cao, sổ chi phí |

### 9. Học từ dự án

| Skill | Làm gì |
|---|---|
| `hk-thich-nghi` | **học sở thích của người đang dùng** từ góp ý sau mỗi dự án và từ lời họ nói (cỡ phụ đề, logo, nhạc so với lời, tông màu, nhịp cắt...), tự áp vào dự án sau; dữ liệu chỉ trên máy họ |

### Video motion từ kịch bản
kịch bản → `hk-kich-ban` (chia cảnh, thời lượng, khớp giọng/nhạc) → `hk-hinh-anh` (ảnh, b-roll có giấy phép, hình tự vẽ, tách lớp 2.5D) → `hk-motion` (chọn một trong 11 mẫu và một chủ đề, Claude chỉnh từng cảnh, thêm khối biểu đồ/thanh tên/nút đăng ký, xem ảnh nhanh, dựng nháp rồi bản cuối) → `hk-soat-motion` (sửa đến khi không còn lỗi nặng và điểm thiết kế từ 80) → `hk-phu-de` nếu cần phụ đề lời đọc.

**Mới ở 1.0.0** (học ý từ hai dự án mã nguồn mở về video, tự viết lại, không chép mã): **SFX tạo bằng code** (whoosh, pop, click, hit, impact, riser, glitch, ding; `tao_sfx.py`, và `sfx_tu_dat.py` không có thư viện thì tự tạo loại thiếu), không lo bản quyền; **soát chữ tràn mép khung, chữ đè chữ, hình đóng băng giữa video** trong `soat_motion.py`; **đo kỹ clip mẫu** (`do_mau.py`: cách vật bay vào ra easing và bezier dùng ngay cho motion, cỡ chữ, nền chuyển màu hay toả sáng, cắt vùng nét nhất của tư liệu người dùng); **bảng giữ và thay** trong công thức mẫu (bỏ mục nào thì áp mẫu không theo mục đó, kèm danh sách soát); **tờ phân cảnh** từ clip mẫu (`phan_canh.py`); **ảnh bìa** từ video (`anh_bia.py`: chọn khung đẹp, 4 khổ, chữ to tự vừa, màu nhấn, bản xem nhỏ); **trang chỉnh tay chống ghi đè** (file bị sửa ở nơi khác thì không ghi đè, cất bản nháp, hỏi tải bản mới).

**Mới ở 0.9.1** (soát lại toàn bộ code và quy trình): bản xuất cuối làm màu, logo, phụ đề riêng từng khung, chuẩn độ lớn tiếng và đổi khung (cả bám mặt) trong **một lần mã hoá** mỗi nền tảng (`xuat_nen_tang.py --hoan-thien`, thay cho 5 đến 6 lần nén lại qua từng skill); script tự tìm `brand.json` của dự án nên sở thích hk-thich-nghi học được có tác dụng thật (phụ đề, chữ động, màu và font motion, mẫu web, độ lớn tiếng, logo, LUT, preset); mẫu web nhận file chủ đề riêng; hàm trùng gom về hk-chung (đọc video có góc xoay của điện thoại, chủ đề, font, ghi JSON, đo LUFS, mở Whisper); khối motion mỗi loại một hàm; bộ chạy thử phủ thêm 12 script và cả vòng học. Sửa lỗi: tìm ffmpeg trên Windows khi không có trong PATH bị văng lỗi; `phu_de.py burn` bị lỗi tên hàm; Whisper không tải được mô hình thì báo rõ thay vì văng lỗi.

**Mới ở 0.9.0** (học từ cách làm video bằng Claude có app chỉnh tay riêng, đưa thẳng vào bộ skill): `hk-soat-motion/scripts/soat_chuyen.py` đọc từng khung quanh mỗi chỗ chuyển cảnh (lấy mốc từ file cảnh, danh sách cắt, mốc nhập tay hoặc tự dò) và bắt khung lạc (sót khung cảnh cũ, nháy), khựng, giật giữa lúc chuyển, cắt lệch mốc, khung đen trắng không chủ ý, kèm tờ duyệt mỗi chỗ chuyển một hàng; `motion.py phuong-an` dựng 2 đến 4 phương án của một cảnh (khoá `phuong_an` trong canh.json, mỗi phương án chỉ ghi phần khác) ra tờ so sánh và video chạy cạnh nhau, `motion.py chon` áp phương án đã chọn; `motion.py chinh-tay` mở trang chỉnh tay kiểu CapCut trong trình duyệt trên máy (kéo chữ, icon, khối trên khung xem trước do chính máy dựng vẽ, đổi cỡ, màu, font, hiệu ứng, mốc hiện tắt trên dòng thời gian, nền, chuyển cảnh, hoàn tác), bấm Lưu là ghi thẳng vào canh.json kèm nhật ký thay đổi cho Claude đọc, ô Lệnh nhanh ghi việc cho Claude vào `LENH_CHO_CLAUDE.md`. Trang tự viết, không thư viện ngoài, chỉ chạy ở 127.0.0.1 với mã riêng. Hướng dẫn: `hk-motion/references/phuong-an-va-chinh-tay.md`.

**Mới ở 0.8.2** (chia video cho nhiều phiên phụ): `hk-quy-trinh-du-an/scripts/chia_doan.py` khoá khung chung của cả video (khung, chủ đề, font, màu, nhịp nhạc, âm thanh, chuyển cảnh nối đoạn, thời lượng từng đoạn), chia file cảnh motion hoặc danh sách cắt thành các đoạn, viết giao việc cho từng đoạn; tác tử phụ mới `hk-lam-doan` làm một đoạn, tự kiểm với khung chung và xem ảnh duyệt đúng như khi đã ghép; phiên chính ghép thành một file, dựng một lần (máy dựng vẫn song song theo cảnh, dùng lại cảnh không đổi) và soát chỗ nối giữa các đoạn (nhảy sáng, màu, âm lượng). Nhạc, màu tổng, phụ đề vẫn làm một lần trên cả video. Hướng dẫn: `hk-quy-trinh-du-an/references/chia-doan-phien-phu.md`.

**Mới ở 0.8.1** (tiết kiệm token và ngữ cảnh của phiên Claude Code): mô tả 22 skill, phần Claude Code nạp vào mọi phiên, gọn từ 14.792 còn 5.536 ký tự (cả 3 tác tử phụ: 5.970), mô tả hk-motion không còn vượt giới hạn 1.024 ký tự; thân SKILL.md chia hai tầng, cả bộ từ 100.418 còn 60.826 ký tự, mỗi skill dưới 4.000 (hk-motion từ 13.654), chi tiết dời sang `references/` chỉ đọc khi cần; `hk-phu-de/scripts/loi_chep.py` xem lời chép theo câu và sửa theo dòng hoặc thay cả bài (1.500 chữ: đọc khoảng 6.600 ký tự thay vì 63.000), file lời chép ghi gọn mỗi chữ một dòng; soát motion in tối đa 15 lỗi nặng và 8 lưu ý (đủ trong file .txt), `motion.py mau` in gọn; ảnh lưới, tờ duyệt có thêm bản `_nho.jpg` rộng 800 px cho Claude tự soát; `vong_gop_y.py trang-thai` và `ghi-tiep` để mở phiên mới chỉ cần khoảng 10 dòng; 3 tác tử phụ đi kèm (`agents/`: lọc source nhiều clip, đọc clip mẫu, soát nhiều bản xuất) và hướng dẫn chạy nền (`hk-quy-trinh-du-an/references/tiet-kiem-ngu-canh.md`); `kiem-thu/do_token.py` đo và chặn khi bộ skill phình lại. Kết quả dựng giống hệt 0.8.0.

**Mới ở 0.8**: cải tổ bộ skill thành 9 mảng để dễ sắp xếp và update từng nhánh. Bản đồ `BAN-DO.json` ghi mỗi skill thuộc mảng nào, gọi code của skill nào, việc còn chờ; `python kiem-thu/kiem_ban_do.py --viet` so bản đồ với code thật và viết `BAN-DO.md`. Thư viện chung `skills/hk-chung` thay cho các hàm chép lặp ở 20 script; font và chủ đề màu chuyển về đây. File chính của hk-motion (3.520 dòng) tách thành 7 phần, dài nhất 764 dòng; skill hk-hieu-ung-chu gộp vào hk-motion (`tao_chu.py`). Skill mới `hk-thich-nghi` (mảng 9) học sở thích của người đang dùng rồi tự áp cho dự án sau. Bộ chạy thử `kiem-thu/chay_thu.py` tự tạo dữ liệu thử và chạy từng mảng. Kết quả dựng giống hệt 0.7.1 (so mã băm từng khung của 24 mẫu motion và đầu ra của 9 mảng). Đoạn lưu tạm của motion từ bản cũ sẽ dựng lại một lần.

**Mới ở 0.7.1**: bước nối của cắt ghép cũng làm theo đoạn (sửa 1 trong 5 clip: 9 giây thay vì 27 giây làm lại từ đầu, kết quả giống hệt dựng lại từ đầu); máy web cho canh.json dựng theo từng cảnh và lưu khung Lottie, shader; sửa lỗi cũ làm video cắt ghép có chuyển cảnh và từ 3 clip trở lên bị cụt hình (tiếng vẫn đủ).

**Mới ở 0.7**: sửa một cảnh chỉ dựng lại cảnh đó (video motion 5 cảnh sửa 1 cảnh: 8 giây thay vì 28 giây; cắt ghép và phim AI lấy lại đoạn không đổi); máy dựng web nhanh seek2mp4 bản ghim (Apache-2.0) với nhoè chuyển động thật, tự chọn theo máy (Windows có GPU, Mac chip M hay Intel, macOS cũ, Node chạy qua Rosetta), đo 2 giây khi cài để chọn cấu hình, 3 mức chất lượng, dự phòng Playwright; 6 mẫu web động (chữ động, thẻ 3D, hạt nổ/tia lửa/bụi sáng, biểu đồ, Lottie, shader); phim AI có tờ storyboard in được, animatic từ keyframe, sổ take (đặt tên theo shot, bỏ file trùng, proxy) và tự ghép bản dựng từ take đã duyệt. Kế hoạch các bản sau: `KE-HOACH.md`.

**Mới ở 0.6**: chuyển động mượt có nhịp (đường cong vào/ra theo Material 3 và IBM Carbon, lò xo tự tính, so le dồn tới hoặc lắng xuống, chữ và khối tự khớp phách nhạc); 7 chủ đề thiết kế với 10 font hiện đại mới (Plus Jakarta Sans, Inter Tight, Space Grotesk, Bricolage Grotesque, Unbounded, Archivo, Onest, Epilogue, Fraunces, Tektur) và bảng màu học từ Radix Colors, d3 (Observable10, Tableau10), Okabe-Ito; 3 hiệu ứng chữ mới (hiện qua mặt nạ, tách dòng, phóng chữ mờ); thẻ kính mờ có bóng nhiều lớp; 6 khối số liệu mới (biểu đồ đường, đua cột, so sánh hai kỳ, % tăng giảm, thẻ KPI, bảng) và biểu đồ tròn nhiều phần; 10 mẫu cũ chỉnh lại theo chủ đề + mẫu `bao-cao`; skill `hk-bao-cao-so-lieu` và `hk-thiet-ke`; soát motion kiểm thêm đường cong, nhịp, font, màu, phân cấp chữ.

**Mới ở 0.5**: 9 hiệu ứng chữ mới (xáo trộn, uốn sóng, lật, nhoè vào, rơi, phóng, bay từng ký tự, gạch chân, nhiễu), chữ chuyển màu, chữ vân ảnh, phát sáng, viền đôi; 12 khối dựng sẵn; 12 chuyển cảnh mới (xoay, mờ nhoè, chéo, rèm, ô vuông, quét màu, cửa, glitch, zoom ra, luma...); 9 hiệu ứng khung hình (glitch, tách màu, rò sáng, VHS, chớp, màu phim, thanh đen điện ảnh, nhoè viền, rung); camera giật theo nhịp; 5 mẫu mới (`quang-cao`, `so-lieu`, `su-kien`, `phong-van`, `vui-nhon`); cổng chấm điểm thiết kế motion; tìm video b-roll; duyệt kế hoạch cắt trước khi dựng; máy dựng web tuỳ chọn; cài hết một lần và tự cập nhật.

**Hai máy dựng, cùng một file JSON**:
- **Máy Python** (mặc định): Python + Pillow + numpy + ffmpeg, cài được một lệnh trên Windows và Mac, chạy giống nhau trên mọi máy.
- **Mẫu web động** (`web_mau.py`, dựng bằng `may_dung.py`): trang HTML có `window.seek(t)` dựng bằng seek2mp4 (nhanh, nhoè chuyển động thật) hoặc Playwright. Cùng đường cong, chủ đề, font với máy Python. Kết quả giống hệt giữa các lần dựng và số luồng.
- **Máy web cho canh.json** (tuỳ chọn, thử nghiệm): Chromium vẽ những thứ máy Python khó làm đẹp (chữ kiểu CSS neon, kim loại, vàng, lửa, kẹo, 3D, kính; hoạt hoạ Lottie; nền shader GPU). Mọi chuyển động, thời gian, chuyển cảnh, âm thanh vẫn do máy Python tính nên kết quả giống hệt nhau giữa hai máy ở phần còn lại. Máy web lỗi thì tự lùi về máy Python.
- Chỉ dùng thư viện giấy phép mở rõ ràng: Playwright (Apache-2.0), Chromium (BSD-3-Clause), lottie-web (MIT), seek2mp4 0.2.9 (Apache-2.0) với Electron 45 (MIT) và các gói npm đi kèm (MIT, ISC, Apache-2.0, BlueOak-1.0.0; bảng trong `hk-motion/assets/may_web2/GIAY-PHEP.md`). seek2mp4 không chép vào bộ: `cai-het` tải đúng bản ghim theo `package-lock.json`. **Không dùng** GSAP (giấy phép riêng của Webflow, cấm dùng trong công cụ cạnh tranh, không phải giấy phép mở) và Remotion (phải mua giấy phép khi công ty trên 3 người).

## Cài đặt

### Cách dễ nhất: file zip tự cài (người không chuyên)
1. Giải nén file zip ra đâu cũng được.
2. Mở thư mục vừa giải nén bằng Claude Code (ứng dụng Claude trên máy tính, mục Code, chọn thư mục; hoặc vào thư mục đó trong Terminal rồi gõ `claude`).
3. Gõ `cài đặt`. Claude đọc `CLAUDE.md`, tự kiểm tra máy, nói còn thiếu gì và cần tải khoảng bao nhiêu, **hỏi một câu duy nhất** rồi cài **tất cả một lần**: bộ skill vào Claude Code, ffmpeg, Python, mọi gói Python (cả chép lời, tách người, bám mặt, SVG, PSD) và máy dựng web (Chromium). Khoảng 500 MB, 10 đến 20 phút tuỳ mạng. Muốn cài gọn thì trả lời "chỉ cài phần chính".
4. Thoát Claude Code rồi mở lại. Xong.

Người dùng phải tự làm: bấm đồng ý khi Claude Code hỏi quyền chạy lệnh; trên Mac chưa có Homebrew thì dán một lệnh vào Terminal và nhập mật khẩu máy; trên Windows nếu winget đòi đồng ý điều khoản thì tự chạy lệnh đó trong PowerShell. Hướng dẫn ngắn có trong `BAT_DAU.txt`.

Bên dưới, `cai-dat/cai_dat.py` làm phần cài (chỉ thư viện chuẩn Python): `kiem` (chỉ đọc), `cai-bo-skill` (chép vào `~/.hau-ky-video/bo-skill` rồi cài plugin bằng lệnh `claude plugin`; không có lệnh đó thì chép skill vào `~/.claude/skills`), `cai-het` (mọi gói Python + Chromium), `cai-goi` (gói lẻ; Mac/Linux cài vào môi trường riêng `~/.hau-ky-video/venv`), `cap-nhat` (cập nhật bản mới).

### Cài từ GitHub (repo công khai, không cần đăng nhập)
```
/plugin marketplace add hongvietdoan-byte/hau-ky-video-public
/plugin install hau-ky-video@hau-ky-video-tools
```
Sau đó nói với Claude "kiểm tra máy để làm video, cài hết một lần" để cài ffmpeg, Python, các gói và máy dựng web.

### Cập nhật bản mới
Chỉ cần cài một lần; về sau cập nhật theo một trong hai cách:
- **Tự cập nhật**: nói với Claude "cập nhật bộ skill" (hoặc để Claude tự kiểm mỗi tuần một lần khi bắt đầu dự án). Claude chạy `cai_dat.py cap-nhat --kiem` (chỉ đọc); có bản mới thì báo số bản và hỏi một câu, đồng ý mới cập nhật. Cài từ GitHub: cập nhật plugin qua Claude Code. Cài từ zip: tự tải bản mới từ kho GitHub công khai (không cần đăng nhập), chép đè và cập nhật plugin. Bản mới cần gói mới thì Claude cài thêm sau khi hỏi.
- **Cài bản mới từ zip** (máy không vào được GitHub): nhận file zip bản mới, giải nén, mở bằng Claude Code và gõ `cài đặt`; hoặc nói "cập nhật từ file zip này" (`cai_dat.py cap-nhat --tu-zip <file.zip>`). Cài đè lên bản cũ, không cần gỡ.

Khoá API (Pexels, Pixabay miễn phí cho ảnh và video b-roll; OpenAI/Gemini trả phí cho ảnh AI) do người dùng tự tạo và đặt biến môi trường; tạo ảnh AI luôn hỏi trước vì tốn tiền.

## Đi kèm sẵn (đã kiểm giấy phép)
- 41 họ font tiếng Việt giấy phép SIL OFL (`hk-chung/assets/fonts`, giấy phép trong `giay-phep/`): Plus Jakarta Sans, Inter Tight, Space Grotesk, Bricolage Grotesque, Unbounded, Archivo, Onest, Epilogue, Fraunces, Tektur, Be Vietnam Pro, Montserrat, Roboto, Inter, Nunito, Lexend, Manrope, Open Sans, Quicksand, Barlow, Anton, Oswald, Big Shoulders Display, Roboto Condensed, Bungee, Paytone One, Chakra Petch, Exo 2, Saira, Kanit, Lora, Playfair Display, Baloo 2, Comfortaa, Dancing Script, Pacifico, Patrick Hand, Lobster, Charm, Sriracha, Itim. Không đưa các bộ font UTM/VNI/SVN Việt hoá (giấy phép không rõ hoặc thương mại). Xem `hk-motion/references/font.md`.
- Mô hình dò mặt YuNet (MIT), 31 emoji Twemoji (CC-BY 4.0), lottie-web 5.13.0 (MIT, `hk-motion/assets/web/`, giấy phép kèm theo).

### Học từ đâu (chỉ lấy thông số, không chép mã)
Đường cong và thời lượng chuyển động: Material Design 3 (`@material/web`, Apache-2.0), IBM Carbon (`@carbon/motion`, Apache-2.0), Open Props (MIT). Lò xo: tự viết theo công thức dao động tắt dần. Màu: Radix Colors (MIT), d3-scale-chromatic (ISC), bảng Okabe-Ito. Màu tạo từ màu thương hiệu tính bằng OKLCH (công thức công khai). Ý tưởng SFX tạo bằng code và soát chữ đè, đóng băng: một dự án video giải thích (MIT); đo clip mẫu, bảng giữ và thay, tờ phân cảnh: một studio video mã nguồn mở (Apache-2.0). Không chép mã nguồn của thư viện nào; đã kiểm giấy phép từng gói trên npm.

## Đã chạy thử (ffmpeg 6.1.1, Python 3.13, Pillow 13, trên Linux; clip và âm thanh tổng hợp)

**Bản 1.0.0:**
- So với 0.9.1 trên cùng máy: 9 mảng đạt, chỉ công thức mẫu đổi (thêm bảng giữ và thay, ô phân cảnh); mã băm khung 26 file cảnh motion giống hệt.
- Đo clip motion biết trước: chữ trượt lên 200 px trong 0,6 giây (outCubic) đo ra trượt lên 192 px, 0,7 giây, outQuart rồi outCubic; phóng to nảy (outBack) đo ra outBack, vượt đích 9%. Cỡ chữ của 5 mẫu (hoa, thường, có dấu) lệch dưới 5%. Nền chuyển màu ra đúng góc.
- Soát: chữ tràn mép và chữ đè 66% bị báo lỗi nặng; hình đứng im 2 giây giữa video bị báo đóng băng. Trang chỉnh tay: file sửa ở nơi khác thì lưu bị từ chối, bản nháp được cất, tải lại rồi lưu được.
- Chưa thử: nghe SFX tạo bằng code trên loa thật (mới soát bằng phổ âm); Windows và Mac thật.

**Bản 0.9.1:**
- So với 0.9.0 trên cùng máy: đầu ra 9 mảng giống hệt, mã băm khung 26 file cảnh motion giống hệt (đủ 18 loại khối).
- Hoàn thiện một lượt, clip thử 6 giây 1080p ra YouTube và TikTok có màu, logo, phụ đề: khoảng 19 giây với 2 lần mã hoá, so với khoảng 31 giây và 6 lần theo chuỗi cũ (máy 4 nhân). Độ lớn tiếng ra đúng mục tiêu, LUT pha 60% ra đúng màu giữa, đổi khung bám chuyển động trong cùng lượt giống bản dựng riêng.
- Vòng học: brand.json đủ khoá trong thư mục dự án, không truyền cờ nào: phụ đề lấy cỡ và màu, motion lấy màu chính và font, cổng soát lấy LUFS, bản xuất lấy preset, logo, LUT, LUFS.
- Chưa thử: Windows và Mac thật (lỗi tìm ffmpeg trên Windows mới sửa theo mã, chưa chạy trên Windows).

**Bản 0.9.0:**
- `soat_chuyen.py`: bản motion và bản cắt ghép sạch không báo lỗi; một khung sót của clip cũ ngay sau chỗ cắt bị bắt là khung lạc (lỗi nặng), cả khi tự dò mốc.
- Phương án: cảnh có 3 phương án ra tờ so sánh và video 3 bản cạnh nhau; chọn B áp đúng nền, bỏ danh sách; thêm phương án vào cảnh không làm cảnh bị dựng lại.
- Trang chỉnh tay chạy thật trong Electron trên màn hình ảo: kéo chấm dời chữ đúng số px, kéo mép thanh đổi lúc tắt, thêm chữ rồi hoàn tác, lưu ghi file và nhật ký, khung xem trước vẽ lại theo bản sửa, không lỗi trong trang; máy chủ từ chối khi sai mã, sai Host hoặc Origin lạ.
- Chưa thử: trang chỉnh tay trên Chrome, Safari, Edge thật của Windows và Mac; video mẫu không nghe được tiếng nên chỉ học từ hình.

**Bản 0.8.2:**
- Chia rồi ghép lại không sửa gì: file cảnh motion ghép ra giống hệt file gốc; danh sách cắt 6 clip chia 2 đoạn rồi ghép ra video cùng mã băm với dựng thẳng.
- Xem riêng một đoạn motion: các khung sau chuyển cảnh nối đoạn giống từng điểm ảnh với cùng khung trong bản ghép, trừ một khung lệch nhẹ đúng lúc một lớp bắt đầu hiện (sai số làm tròn giây).
- Kiểm đoạn bắt được khoá gốc bị thêm, lệch thời lượng, font ngoài danh sách; soát chỗ nối bắt được đoạn đổi nền sáng hẳn.
- So với 0.8.1 trên cùng máy: mã băm khung 24 file cảnh motion và đầu ra 9 mảng giống hệt.
- Chưa thử: Claude Code thật gọi nhiều tác tử `hk-lam-doan` cùng lúc; Windows và Mac.

**Bản 0.8.1:**
- So với 0.8.0 trên cùng máy: mã băm khung của 24 file cảnh motion và đầu ra của 9 mảng giống hệt.
- `loi_chep.py` trên lời chép giả 1.500 chữ: chia 89 câu, thay cụm từ ở 68 chỗ, sửa một câu đổi số chữ, mốc vẫn tăng dần.
- Cài kiểu chép skill vào thư mục người dùng giả: chép thêm 3 tác tử phụ vào `~/.claude/agents`.
- Chưa thử: Claude Code thật gọi tác tử phụ của plugin; Windows và Mac.

**Bản 0.8.0:**
- So với 0.7.1 trên cùng máy: mã băm từng khung của 24 file cảnh motion (10 mẫu, 8 chủ đề, 3 bảng số liệu và các file thử) giống hệt; đầu ra của bộ chạy thử 9 mảng (cắt ghép, làm gọn lời, motion, chữ động, báo cáo số liệu, bảng màu, phụ đề, khớp màu, che mờ, lọc source, phân tích mẫu, soát, xuất) giống hệt.
- Dựng theo cảnh nhiều luồng và máy web cho canh.json (trình vẽ giả) vẫn lấy lại đoạn không đổi sau khi tách file.
- hk-thich-nghi: hai dự án giả, logo bị chê nhỏ và nhạc lấn lời ở cả hai thì được gợi ý ghi nhớ, góp ý chỉ gặp một lần thì không; áp vào brand.json không đè mục dự án đã đặt; quên một điều và quên hết đều đúng.
- Chưa thử: cài kiểu chép từng skill vào Claude Code thật với thư mục hk-chung (không có SKILL.md); Windows và Mac thật.

**Bản 0.7.1:**
- Cắt ghép 5 clip 1080p có 3 chuyển cảnh (26,5 giây): lần đầu 27 giây, chạy lại không đổi 2 giây, sửa 1 clip 9 giây (mã hoá lại 2 trong 8 đoạn); bản sửa ra cùng mã băm với bản làm lại từ đầu; hình và tiếng đều 26,5 giây. Bản 0.6 và 0.7.0 với cùng danh sách chỉ ra 10,5 giây hình.
- Máy web cho canh.json (trình vẽ giả): lần hai dùng lại khung Lottie, shader và cả 5 đoạn; sửa chữ cảnh 2 dựng lại 3 đoạn.

**Bản 0.7.0:**
- Dựng theo cảnh: video 5 cảnh 14,6 giây, dựng một mạch 28 giây; dựng theo cảnh lần đầu 17 giây (3 luồng), cùng 438 khung, khác bản một mạch dưới mức mắt thấy (PSNR thấp nhất 39,8 dB do nén); sửa chữ cảnh 3: dựng lại 3 đoạn trong 8 giây; đổi một ảnh dùng ở cảnh 2 và 4: dựng lại đúng hai cảnh đó và chuyển cảnh kề; `--canh 3` xem trong 2 giây; soát motion bản dựng theo cảnh: đạt, 0 lỗi nặng, điểm 95.
- Cắt ghép: đổi 1 trong 3 clip thì 2 clip được lấy lại. Phim AI: thay bản nháp shot 2 bằng bản cao thì chỉ shot đó xử lý lại; thay keyframe shot 2 thì animatic chỉ dựng lại cảnh 2 (2 giây).
- seek2mp4 thật trên Linux không GPU: `npm ci` đúng bản ghim, `seek2mp4 setup` tự tải Electron 45 và tự thử đạt; đo 2 giây chọn seek2mp4, bật nhoè; dựng trang thử 1080x1920 3 giây có nhoè 4 khung con trong 5,4 giây, ghép nhạc; tìm được file tên có dấu dạng tách dấu kiểu Mac; từ chối địa chỉ web, file không phải HTML, trang không do bộ tạo.
- 6 mẫu web dựng thật bằng seek2mp4, khung dọc và ngang, 5 chủ đề (cả nền sáng), xem bằng mắt từng khung: sửa dấu tiếng Việt chồng bị cắt, thẻ 3D trong suốt lộ chữ thẻ sau, vụ nổ hạt quá nhỏ, nền chủ đề sáng bị tối. Thẻ 3D dựng 1 luồng và 3 luồng ra cùng mã băm.
- Tờ storyboard PDF (cả hai dạng storyboard), animatic có nhạc tạm, sổ take: nhận 5 file, bỏ đúng file trùng nội dung, báo file không đoán được shot, che khoá API trong prompt, duyệt, bỏ, liệt kê file để dọn mà chưa xoá; tự ghép 4 shot (3 take duyệt + 1 keyframe tĩnh).

**Bản 0.6.0:**
- 18 khối dựng trên 3 chủ đề (tối, sáng, neon), xem bằng mắt từng khung: sửa nhãn đè, tiêu đề tràn, số bị cắt ở đua cột, nhãn trục quá nhỏ.
- 11 mẫu dựng từ cùng một storyboard 4 cảnh, xem bằng mắt; mẫu quảng cáo có nhịp tự kéo 4 lớp chữ về đúng phách.
- Báo cáo số liệu: 6 bảng thử (CSV dấu chấm phẩy kiểu Việt, dạng dài tháng × kênh, hai kỳ, chuỗi ngày, tỉ lệ %, Excel tự đọc không cần openpyxl và Excel tạo bằng openpyxl có dòng tên báo cáo và trang thứ hai) chọn đúng biểu đồ và viết đúng nhận xét; video báo cáo mẫu 22 giây 1080x1920 qua soát motion: 0 lỗi nặng, điểm thiết kế 90/100, -14 LUFS.
- Chủ đề riêng từ màu thương hiệu (nền tối và nền sáng) dựng được ngay; công cụ tương phản đúng theo WCAG.
- So sánh 0.5 và 0.6 trên cùng file JSON và cùng storyboard (video đặt cạnh nhau). Bản 0.6 sửa lỗi số thập phân của 0.5 (12,5 tỷ hiện thành 125 tỷ).
- Máy web: phần ghép nối thử lại bằng trình vẽ giả, vẫn chạy.

**Bản 0.5.0:**
- Video trình diễn 32 giây dọc 1080x1920 dùng đủ 12 khối, chữ chuyển màu/vân ảnh/phát sáng/viền đôi, hiệu ứng chữ mới, 10 chuyển cảnh mới, 7 hiệu ứng khung hình, camera giật: soát motion đạt, 0 lỗi nặng, điểm thiết kế 90/100, tiếng -14 LUFS. Xem bằng mắt từng khung.
- 5 mẫu mới dựng từ cùng một storyboard 4 cảnh (có số liệu, tên người nói, đếm ngược mở đầu, nút đăng ký), xem bằng mắt.
- Cổng soát: bắt đúng video chớp 6 lần/giây là lỗi nặng; báo đúng cảnh đứng yên như slide và video lẫn quá nhiều kiểu chuyển cảnh; con số ngắn (đếm ngược, %) không bị báo nhầm là đọc không kịp.
- Tìm video b-roll Pexels/Pixabay: chọn đúng bản mp4 gần 1080p, lọc theo hướng và thời lượng, tải, ghi nguồn (dữ liệu giả lập, máy thử không có khoá API).
- Duyệt kế hoạch cắt: bảng đánh số, gộp đoạn trùng, ảnh trước/sau vết cắt; giữ lại một đoạn theo số rồi dựng ra đúng thời lượng.
- Máy web: phần ghép nối với máy Python (chữ web đặt đúng chỗ, lớp Lottie và shader thành chuỗi khung, lùi về máy Python khi thiếu) thử bằng trình vẽ giả; mã JavaScript qua kiểm cú pháp.
- Cài và cập nhật (thư mục người dùng giả): `cai-het --thu`; cài kiểu zip rồi `cap-nhat` tự tải bản mới từ kho GitHub và nâng 0.3.9 lên 0.4.1; `cap-nhat --tu-zip` nâng 0.4.1 lên 0.5.0; cài từ GitHub rồi `cap-nhat` qua Claude Code; `--kiem --moi-tuan` im lặng trong tuần.

**Bản 0.4.0:**
- Kịch bản 4 cảnh → storyboard 5 cảnh (tự tách cảnh đọc dài); khớp theo khoảng lặng giọng thử: đúng cả 4 chỗ chuyển; khớp theo chữ chép từng từ: 5/5 cảnh; nhạc thử 120 BPM đo ra 117 BPM, chuyển cảnh kéo vào nhịp.
- Motion: video thử 9 giây đủ loại lớp (chữ nảy, gõ chữ, nhấn từ khoá, đếm số, đập + rung, đường vẽ dần, icon SVG, ảnh 2.5D, hạt bụi), chuyển quét nhoè và chớp trắng; dựng bản chuẩn 1080x1920 trong 30 giây, tiếng -14 LUFS. Cả 5 mẫu dựng từ cùng storyboard, xem bằng mắt từng cảnh; video 30 giây mẫu top-list qua soát motion không lỗi; bản chất lượng cao có nhoè chuyển động chạy được.
- Font: 31 họ, kiểm máy từng file đủ 78 ký tự có dấu tiếng Việt; chọn độ đậm font biến thiên đúng; phụ đề nhận đúng font tĩnh đi kèm.
- Hình: vẽ SVG ra PNG, 4 kiểu nền, tách lớp 2.5D (mô hình nhẹ) + vá nền, tờ xem, file ghi nguồn; lọc bỏ đúng ảnh CC NC khi tìm (thử bằng dữ liệu giả lập).
- Soát motion: bắt đúng một khung bị lặp cố ý giữa đoạn chuyển động; báo chữ sát cột nút app; không báo nhầm khung đứng yên có chủ ý, đếm số, chuyển cảnh.

**Các bản trước:** xem lịch sử commit (0.2.1 chạy trọn một video 7 clip; 0.3.0 dựng theo mẫu, cắt clip ngắn, đổi khung, phụ đề trend, làm gọn lời nói).

**Bản 0.4.1 (zip tự cài), chạy thử trên Linux với thư mục người dùng giả:** máy trống → `cai_dat.py` báo thiếu đúng, cài numpy + Pillow vào môi trường riêng, chép bộ skill, cài plugin vào Claude Code (bản 0.4.0); cài lại báo đã mới nhất; bản 0.4.1 cập nhật đúng từ 0.4.0; máy không có lệnh `claude` thì chép đủ 20 skill.

**Chưa chạy thử:**
- **seek2mp4 trên Windows và Mac thật** (Windows mã hoá GPU, Mac chip M và Intel, macOS 13+), Playwright dự phòng cho mẫu web với Chromium thật, lệnh `cai-het` cài Node rồi seek2mp4 trên máy thật. Trên máy bạn: `python skills/hk-motion/scripts/may_dung.py kiem`, rồi `do`.
- **Máy dựng web với Chromium thật** (máy thử không được mở trình duyệt): chữ CSS, Lottie, shader cần chạy thử trên máy bạn bằng `motion_web.py kiem` rồi `motion_web.py xem`. `cai-het` thật (tải Chromium và các gói lớn).
- Tìm video b-roll thật (không có khoá Pexels/Pixabay trên máy thử).
- Đọc Google Sheet thật bằng đường link chia sẻ (máy thử không có trang tính được chia sẻ; phần đọc CSV tải về đã thử).
- Trên Windows và Mac thật (mới chạy trên Linux): lệnh winget và Homebrew, `cai_dat_windows.ps1`, `cai_dat.py` trên Windows; trọn luồng "mở thư mục bằng Claude Code, gõ cài đặt" (máy thử không đăng nhập Claude được để chạy một phiên thật).
- Tìm ảnh thật qua Openverse, Wikimedia, Pexels, Pixabay (máy thử bị chặn mạng tới các trang này; phần đọc kết quả mới thử bằng dữ liệu giả); tạo ảnh AI OpenAI/Gemini (không có khoá).
- Mọi phần dùng faster-whisper (máy thử không tải được mô hình); khớp giọng với giọng đọc tiếng Việt thật.
- Video thật, ảnh thật: chất lượng tách lớp với mô hình đầy đủ (`u2net`, `u2net_human_seg`), bám mặt khi hai người nói xen kẽ.

## Để sau
Danh sách đầy đủ, có thứ tự ưu tiên: `KE-HOACH.md`. Tóm tắt:
- Xuất dòng thời gian sang DaVinci Resolve, Premiere, After Effects (qua OpenTimelineIO, Apache-2.0) cho người dùng khác cần.
- Video có nền trong suốt (alpha) qua seek2mp4 hai lượt; ảnh độ sâu Depth Anything V2 Small; Real-ESRGAN, RIFE; three.js; Blender (GPL, chỉ gọi ngoài).
- Giọng đọc tự tạo từ kịch bản (TTS tiếng Việt có giấy phép thương mại rõ).
- Đổi người theo giọng nói khi hai người ngồi xa nhau.
- Thư viện LUT/tông màu riêng (bạn đưa LUT, khai trong `brand.json`).
