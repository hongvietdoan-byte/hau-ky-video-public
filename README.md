# hau-ky-video: bộ skill dựng và hậu kỳ video cho Claude Code

Bản 0.6.0 (20/12/2026). 22 skill, **mỗi skill dùng riêng được**, không gắn thương hiệu, **không cần phần mềm dựng nào** (không Premiere, không After Effects). Chạy trên Windows, macOS, Linux. Người dùng không cần biết dựng: đưa thư mục clip hoặc một kịch bản, nói muốn video kiểu gì, rồi xem bản nháp và góp ý; Claude làm phần còn lại, tự soát lỗi trước khi gửi.

## Bắt đầu nhanh cho người không chuyên

Sau khi cài (mục dưới), mở Claude Code trong thư mục dự án và nói, ví dụ:
- "Kiểm tra máy để làm video" (lần đầu trên máy mới).
- "Làm video dọc 30 giây kiểu top list từ kịch bản trong file kich_ban.txt."
- "Dựng clip highlight 9:16 từ thư mục source này, phụ đề kiểu trend."
- "Cắt 5 clip ngắn hay nhất từ buổi live này."
- "Làm video báo cáo dọc từ file doanh_thu.xlsx, màu theo thương hiệu #ff4d00."

## 22 skill

| Skill | Làm gì |
|---|---|
| `hk-moi-truong` | kiểm tra/cài ffmpeg, Python, gói Python, máy dựng web; cài hết một lần; cập nhật bộ skill lên bản mới (chỉ làm khi người dùng đồng ý) |
| `hk-quy-trinh-du-an` | khung thư mục dự án, công thức theo loại video, vòng góp ý theo phiên bản |
| `hk-kich-ban` | kịch bản → storyboard có thời lượng, khớp theo giọng đọc và nhịp nhạc |
| `hk-hinh-anh` | tìm ảnh và **video b-roll** được dùng thương mại (ghi nguồn), Claude tự vẽ SVG, nền tự tạo, tách lớp 2.5D, ảnh AI (trả phí, hỏi trước) |
| `hk-motion` | dựng video motion từ JSON: 22 hiệu ứng chữ tiếng Việt, đường cong chuyển động chuẩn Material 3 / IBM Carbon, lò xo, so le có nhịp, khớp nhịp nhạc; 7 chủ đề thiết kế; chữ chuyển màu/vân ảnh/phát sáng; 18 khối dựng sẵn (thanh tên, thẻ KPI, biểu đồ cột, đường, tròn, đua cột, so sánh hai kỳ, bảng, đếm ngược, nút đăng ký...); thẻ kính mờ; camera giật theo nhịp, parallax, 24 chuyển cảnh, 9 hiệu ứng khung hình, âm thanh tự trộn; 11 mẫu; 41 họ font Việt hoá; máy dựng web tuỳ chọn (chữ CSS, Lottie, shader) |
| `hk-bao-cao-so-lieu` | **Excel, CSV, Google Sheet → video báo cáo động**: tự đọc số kiểu Việt, tự chọn biểu đồ, tự viết nhận xét, dữ liệu chỉ đọc trên máy |
| `hk-thiet-ke` | **UI/UX cho video**: lưới, thang chữ, màu 60-30-10, tương phản, thẻ và popup số liệu, quy tắc biểu đồ, nhịp chuyển động; chủ đề riêng từ màu thương hiệu |
| `hk-soat-motion` | soát giật khung, tốc độ, chữ đủ thời gian đọc, cỡ chữ, vùng an toàn TikTok/Reels/Shorts, tương phản, chớp sáng nguy hiểm, **chấm điểm thiết kế motion** (như slide, đơn điệu, lộn xộn, nhịp đều, đường cong vào/ra, lệch nhịp nhạc, quá nhiều font hoặc màu chữ, cỡ chữ không phân cấp), tờ duyệt khoanh đỏ |
| `hk-loc-source` | lọc clip hỏng/mờ/tối/trùng, tách cảnh, ảnh lưới để chọn theo nội dung, tìm theo lời nói |
| `hk-cat-ghep` | dựng từ danh sách cắt, chuyển cảnh, cắt khoảng lặng, bắt beat, EDL |
| `hk-phu-de` | Whisper → SRT/ASS, 10 kiểu trend, ngắt dòng tiếng Việt không tách từ ghép, emoji, chữ sau người, burn |
| `hk-dung-theo-mau` | đọc công thức từ clip mẫu rồi dựng source mới theo đúng công thức |
| `hk-cat-clip-ngan` | tìm đoạn hay trong live/video dài, chấm hook, cắt clip có chữ hook |
| `hk-doi-khung-doc` | 16:9 → 9:16 bám mặt, chuyển động, con trỏ; chia gameplay + facecam |
| `hk-lam-gon-loi-noi` | cắt ờ à ừm, lặp chữ, lặng dài, câu nói lại; **kế hoạch cắt để duyệt trước khi dựng**; zoom nhấn |
| `hk-hieu-ung-chu` | tiêu đề, lower third, chữ theo nhịp; nền trong suốt hoặc đè lên video |
| `hk-am-thanh` | ducking, SFX tự đặt, loudness, cắt ở điểm êm, soát lời |
| `hk-mau-anh-sang` | HDR→SDR, LUT, khớp màu shot theo shot chuẩn, brand.json |
| `hk-vfx-ghep` | popup, che mờ/khảm bám vật, ổn định, ghép màn hình, phông xanh, hiệu ứng beat |
| `hk-xuat-nen-tang` | một lệnh ra YouTube/TikTok/Shorts/Reels/vuông/bản xem nhanh/ProRes |
| `hk-xuat-file-qc` | cổng soát tự động + báo cáo, ProRes alpha, soát alpha |
| `hk-phim-ai` | phim AI: kịch bản → storyboard → nhân vật → keyframe → bản cao, sổ chi phí |

### Video motion từ kịch bản
kịch bản → `hk-kich-ban` (chia cảnh, thời lượng, khớp giọng/nhạc) → `hk-hinh-anh` (ảnh, b-roll có giấy phép, hình tự vẽ, tách lớp 2.5D) → `hk-motion` (chọn một trong 11 mẫu và một chủ đề, Claude chỉnh từng cảnh, thêm khối biểu đồ/thanh tên/nút đăng ký, xem ảnh nhanh, dựng nháp rồi bản cuối) → `hk-soat-motion` (sửa đến khi không còn lỗi nặng và điểm thiết kế từ 80) → `hk-phu-de` nếu cần phụ đề lời đọc.

**Mới ở 0.6**: chuyển động mượt có nhịp (đường cong vào/ra theo Material 3 và IBM Carbon, lò xo tự tính, so le dồn tới hoặc lắng xuống, chữ và khối tự khớp phách nhạc); 7 chủ đề thiết kế với 10 font hiện đại mới (Plus Jakarta Sans, Inter Tight, Space Grotesk, Bricolage Grotesque, Unbounded, Archivo, Onest, Epilogue, Fraunces, Tektur) và bảng màu học từ Radix Colors, d3 (Observable10, Tableau10), Okabe-Ito; 3 hiệu ứng chữ mới (hiện qua mặt nạ, tách dòng, phóng chữ mờ); thẻ kính mờ có bóng nhiều lớp; 6 khối số liệu mới (biểu đồ đường, đua cột, so sánh hai kỳ, % tăng giảm, thẻ KPI, bảng) và biểu đồ tròn nhiều phần; 10 mẫu cũ chỉnh lại theo chủ đề + mẫu `bao-cao`; skill `hk-bao-cao-so-lieu` và `hk-thiet-ke`; soát motion kiểm thêm đường cong, nhịp, font, màu, phân cấp chữ.

**Mới ở 0.5**: 9 hiệu ứng chữ mới (xáo trộn, uốn sóng, lật, nhoè vào, rơi, phóng, bay từng ký tự, gạch chân, nhiễu), chữ chuyển màu, chữ vân ảnh, phát sáng, viền đôi; 12 khối dựng sẵn; 12 chuyển cảnh mới (xoay, mờ nhoè, chéo, rèm, ô vuông, quét màu, cửa, glitch, zoom ra, luma...); 9 hiệu ứng khung hình (glitch, tách màu, rò sáng, VHS, chớp, màu phim, thanh đen điện ảnh, nhoè viền, rung); camera giật theo nhịp; 5 mẫu mới (`quang-cao`, `so-lieu`, `su-kien`, `phong-van`, `vui-nhon`); cổng chấm điểm thiết kế motion; tìm video b-roll; duyệt kế hoạch cắt trước khi dựng; máy dựng web tuỳ chọn; cài hết một lần và tự cập nhật.

**Hai máy dựng, cùng một file JSON**:
- **Máy Python** (mặc định): Python + Pillow + numpy + ffmpeg, cài được một lệnh trên Windows và Mac, chạy giống nhau trên mọi máy.
- **Máy web** (tuỳ chọn, thử nghiệm): Chromium vẽ những thứ máy Python khó làm đẹp (chữ kiểu CSS neon, kim loại, vàng, lửa, kẹo, 3D, kính; hoạt hoạ Lottie; nền shader GPU). Mọi chuyển động, thời gian, chuyển cảnh, âm thanh vẫn do máy Python tính nên kết quả giống hệt nhau giữa hai máy ở phần còn lại. Máy web lỗi thì tự lùi về máy Python.
- Chỉ dùng thư viện giấy phép mở rõ ràng: Playwright (Apache-2.0), Chromium (BSD-3-Clause), lottie-web (MIT). **Không dùng** GSAP (giấy phép riêng của Webflow, cấm dùng trong công cụ cạnh tranh, không phải giấy phép mở) và Remotion (phải mua giấy phép khi công ty trên 3 người).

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
- 41 họ font tiếng Việt giấy phép SIL OFL (`hk-motion/assets/fonts`, giấy phép trong `giay-phep/`): Plus Jakarta Sans, Inter Tight, Space Grotesk, Bricolage Grotesque, Unbounded, Archivo, Onest, Epilogue, Fraunces, Tektur, Be Vietnam Pro, Montserrat, Roboto, Inter, Nunito, Lexend, Manrope, Open Sans, Quicksand, Barlow, Anton, Oswald, Big Shoulders Display, Roboto Condensed, Bungee, Paytone One, Chakra Petch, Exo 2, Saira, Kanit, Lora, Playfair Display, Baloo 2, Comfortaa, Dancing Script, Pacifico, Patrick Hand, Lobster, Charm, Sriracha, Itim. Không đưa các bộ font UTM/VNI/SVN Việt hoá (giấy phép không rõ hoặc thương mại). Xem `hk-motion/references/font.md`.
- Mô hình dò mặt YuNet (MIT), 31 emoji Twemoji (CC-BY 4.0), lottie-web 5.13.0 (MIT, `hk-motion/assets/web/`, giấy phép kèm theo).

### Học từ đâu (chỉ lấy thông số, không chép mã)
Đường cong và thời lượng chuyển động: Material Design 3 (`@material/web`, Apache-2.0), IBM Carbon (`@carbon/motion`, Apache-2.0), Open Props (MIT). Lò xo: tự viết theo công thức dao động tắt dần. Màu: Radix Colors (MIT), d3-scale-chromatic (ISC), bảng Okabe-Ito. Màu tạo từ màu thương hiệu tính bằng OKLCH (công thức công khai). Không chép mã nguồn của thư viện nào; đã kiểm giấy phép từng gói trên npm.

## Đã chạy thử (ffmpeg 6.1.1, Python 3.13, Pillow 13, trên Linux; clip và âm thanh tổng hợp)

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
- Cài và cập nhật (thư mục người dùng giả): `cai-het --thu`; cài kiểu zip rồi `cap-nhat` tự tải bản mới từ kho GitHub riêng và nâng 0.3.9 lên 0.4.1; `cap-nhat --tu-zip` nâng 0.4.1 lên 0.5.0; cài từ GitHub rồi `cap-nhat` qua Claude Code; `--kiem --moi-tuan` im lặng trong tuần.

**Bản 0.4.0:**
- Kịch bản 4 cảnh → storyboard 5 cảnh (tự tách cảnh đọc dài); khớp theo khoảng lặng giọng thử: đúng cả 4 chỗ chuyển; khớp theo chữ chép từng từ: 5/5 cảnh; nhạc thử 120 BPM đo ra 117 BPM, chuyển cảnh kéo vào nhịp.
- Motion: video thử 9 giây đủ loại lớp (chữ nảy, gõ chữ, nhấn từ khoá, đếm số, đập + rung, đường vẽ dần, icon SVG, ảnh 2.5D, hạt bụi), chuyển quét nhoè và chớp trắng; dựng bản chuẩn 1080x1920 trong 30 giây, tiếng -14 LUFS. Cả 5 mẫu dựng từ cùng storyboard, xem bằng mắt từng cảnh; video 30 giây mẫu top-list qua soát motion không lỗi; bản chất lượng cao có nhoè chuyển động chạy được.
- Font: 31 họ, kiểm máy từng file đủ 78 ký tự có dấu tiếng Việt; chọn độ đậm font biến thiên đúng; phụ đề nhận đúng font tĩnh đi kèm.
- Hình: vẽ SVG ra PNG, 4 kiểu nền, tách lớp 2.5D (mô hình nhẹ) + vá nền, tờ xem, file ghi nguồn; lọc bỏ đúng ảnh CC NC khi tìm (thử bằng dữ liệu giả lập).
- Soát motion: bắt đúng một khung bị lặp cố ý giữa đoạn chuyển động; báo chữ sát cột nút app; không báo nhầm khung đứng yên có chủ ý, đếm số, chuyển cảnh.

**Các bản trước:** xem lịch sử commit (0.2.1 chạy trọn một video 7 clip; 0.3.0 dựng theo mẫu, cắt clip ngắn, đổi khung, phụ đề trend, làm gọn lời nói).

**Bản 0.4.1 (zip tự cài), chạy thử trên Linux với thư mục người dùng giả:** máy trống → `cai_dat.py` báo thiếu đúng, cài numpy + Pillow vào môi trường riêng, chép bộ skill, cài plugin vào Claude Code (bản 0.4.0); cài lại báo đã mới nhất; bản 0.4.1 cập nhật đúng từ 0.4.0; máy không có lệnh `claude` thì chép đủ 20 skill.

**Chưa chạy thử:**
- **Máy dựng web với Chromium thật** (máy thử không được mở trình duyệt): chữ CSS, Lottie, shader cần chạy thử trên máy bạn bằng `motion_web.py kiem` rồi `motion_web.py xem`. `cai-het` thật (tải Chromium và các gói lớn).
- Tìm video b-roll thật (không có khoá Pexels/Pixabay trên máy thử).
- Đọc Google Sheet thật bằng đường link chia sẻ (máy thử không có trang tính được chia sẻ; phần đọc CSV tải về đã thử).
- Trên Windows và Mac thật (mới chạy trên Linux): lệnh winget và Homebrew, `cai_dat_windows.ps1`, `cai_dat.py` trên Windows; trọn luồng "mở thư mục bằng Claude Code, gõ cài đặt" (máy thử không đăng nhập Claude được để chạy một phiên thật).
- Tìm ảnh thật qua Openverse, Wikimedia, Pexels, Pixabay (máy thử bị chặn mạng tới các trang này; phần đọc kết quả mới thử bằng dữ liệu giả); tạo ảnh AI OpenAI/Gemini (không có khoá).
- Mọi phần dùng faster-whisper (máy thử không tải được mô hình); khớp giọng với giọng đọc tiếng Việt thật.
- Video thật, ảnh thật: chất lượng tách lớp với mô hình đầy đủ (`u2net`, `u2net_human_seg`), bám mặt khi hai người nói xen kẽ.

## Để sau
- Giọng đọc tự tạo từ kịch bản (TTS tiếng Việt có giấy phép thương mại rõ).
- Đổi người theo giọng nói khi hai người ngồi xa nhau.
- Thư viện LUT/tông màu riêng (bạn đưa LUT, khai trong `brand.json`).
