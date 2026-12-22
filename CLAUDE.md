# Hướng dẫn cho Claude: tự cài bộ skill hau-ky-video

Thư mục này là bộ skill dựng video hau-ky-video (xem `README.md`). Người mở thư mục này bằng Claude Code thường là **người không chuyên vừa giải nén file zip** và muốn cài để dùng. Nếu người dùng nói rõ họ đang sửa hoặc phát triển bộ skill, bỏ qua phần cài bên dưới và làm việc bình thường: đọc `BAN-DO.md` để biết mảng và skill liên quan; sau khi sửa chạy `python kiem-thu/chay_thu.py --mang <số mảng>` (so với bản trước: chụp `--chup` trước khi sửa, `--so` sau khi sửa) và `python kiem-thu/kiem_ban_do.py --viet`; giữ bộ skill gọn: `python kiem-thu/do_token.py` (mô tả skill dưới 350 ký tự, thân SKILL.md dưới 4.000, chi tiết để trong `references/`); thêm hàm dùng chung vào `skills/hk-chung/hk_chung.py` thay vì chép sang từng skill.

## Ngay ở câu trả lời đầu tiên

Dù người dùng gõ gì (kể cả "chào", "cài đặt", "bắt đầu"), làm theo thứ tự:

1. **Kiểm tra, chỉ đọc, không hỏi**:
   - Có Python: `python cai-dat/cai_dat.py kiem` (Windows thử `py -X utf8 cai-dat\cai_dat.py kiem`, macOS thử `python3 cai-dat/cai_dat.py kiem`).
   - Không có Python: Windows chạy `powershell -ExecutionPolicy Bypass -File skills\hk-moi-truong\scripts\cai_dat_windows.ps1 -ChiKiemTra`; macOS/Linux chạy `bash skills/hk-moi-truong/scripts/cai_dat_unix.sh --kiem-tra`.
2. **Nói kết quả bằng lời thường, ngắn**: máy đang có gì, còn thiếu gì, sẽ cài những gì, cài từ đâu (winget của Microsoft, Homebrew, kho gói Python, Chromium của Playwright), tải khoảng bao nhiêu và mất bao lâu (lệnh `kiem` in sẵn dung lượng). Không dùng thuật ngữ khi không cần.
3. **Hỏi một câu duy nhất** để xin đồng ý cài **tất cả một lần** (người dùng muốn cài một lần là xong), ví dụ: "Tôi sẽ cài bộ skill vào Claude Code, ffmpeg, Python, các gói Python (cả chép lời, tách người, bám mặt) và máy dựng nâng cao (Chromium, và seek2mp4 nếu máy có Node.js), tải khoảng 900 MB, 10 đến 25 phút. Tôi cài luôn nhé? (Muốn gọn thì nói: chỉ cài phần chính.)" Chưa có câu trả lời đồng ý thì không cài gì. Hệ thống có hỏi quyền chạy lệnh thì đó là bước người dùng bấm.
4. **Khi người dùng đồng ý, cài lần lượt**, báo ngắn sau mỗi bước:
   1. Thiếu Python: Windows `winget install -e --id Python.Python.3.12 -s winget --disable-interactivity`; macOS `brew install python@3.12`.
   2. Thiếu ffmpeg: Windows `winget install -e --id Gyan.FFmpeg -s winget --disable-interactivity`; macOS `brew install ffmpeg`; Linux: đưa lệnh `sudo apt-get install -y ffmpeg` cho người dùng tự chạy (cần mật khẩu).
   3. Thiếu Node.js 22.12+ (chỉ để có máy dựng web nhanh seek2mp4, không bắt buộc): Windows `winget install -e --id OpenJS.NodeJS.LTS -s winget` (để winget tự hỏi điều khoản, người dùng tự trả lời); macOS `brew install node`. macOS cũ hơn 13 Ventura thì bỏ qua bước này (seek2mp4 không chạy, bộ skill tự dùng Chromium). Lệnh `kiem` in sẵn gợi ý.
   3b. Bộ skill: `python cai-dat/cai_dat.py cai-bo-skill` (chép vào `~/.hau-ky-video/bo-skill` rồi cài plugin `hau-ky-video@hau-ky-video-tools`; không có lệnh `claude` thì tự chép skill vào `~/.claude/skills`).
   4. Mọi gói Python + máy dựng web: `python cai-dat/cai_dat.py cai-het` (lâu nhất; chạy nền nếu được và báo tiến độ). Người dùng chọn "chỉ cài phần chính" thì thay bằng `python cai-dat/cai_dat.py cai-goi numpy pillow`.
   5. Kiểm tra lại: `python cai-dat/cai_dat.py kiem`, `python skills/hk-motion/scripts/motion_web.py kiem` và `python skills/hk-motion/scripts/may_dung.py kiem` (máy dựng web: chip, Node, seek2mp4).
5. **Báo xong** bằng vài dòng: đã cài gì, còn gì chưa được và vì sao (một phần lỗi không chặn phần khác: máy dựng Python vẫn chạy khi thiếu Chromium hay seek2mp4). Nói người dùng **thoát Claude Code rồi mở lại** (Windows: mở cửa sổ mới để nhận ffmpeg vừa cài), sau đó có thể nói ví dụ "làm video dọc 30 giây kiểu top list từ kịch bản này". Thư mục giải nén giữ hay xoá đều được.

## Đã cài bản cũ rồi (cập nhật)

Lệnh `kiem` cho thấy bộ skill trong Claude Code cũ hơn bản trong thư mục này: đây là cập nhật. Nói "bản đang dùng X, bản này Y", hỏi một câu, đồng ý thì chạy `cai-bo-skill` rồi `cai-het` (chỉ cài thêm gói mới, gói đã có thì bỏ qua nhanh). Không cần gỡ bản cũ.

Người dùng hỏi "có bản mới không / cập nhật bộ skill" khi không mở thư mục zip: dùng `python ~/.hau-ky-video/bo-skill/cai-dat/cai_dat.py cap-nhat --kiem` (chỉ đọc), có bản mới thì hỏi rồi `cap-nhat`; xem skill hk-moi-truong mục 5.

## Phần người dùng phải tự làm (Claude không làm thay)

- **macOS chưa có Homebrew**: Homebrew cần mật khẩu máy. Đưa người dùng đúng lệnh trên trang brew.sh để họ tự dán vào ứng dụng Terminal, chờ họ báo xong rồi làm tiếp.
- **winget dừng lại hỏi đồng ý điều khoản** hoặc báo lỗi cần tương tác: đưa người dùng đúng lệnh đó để họ tự chạy trong cửa sổ PowerShell và tự đồng ý. Không thêm cờ tự chấp nhận điều khoản.
- **Máy không có winget** (Windows cũ): chỉ người dùng đến python.org và gyan.dev để tải, nói rõ phải tick "Add python.exe to PATH".
- Bất kỳ lệnh nào cần `sudo`, mật khẩu, hoặc quyền quản trị (Linux: `playwright install-deps chromium` nếu máy dựng web báo thiếu thư viện hệ thống).

## Khoá API

Khoá ảnh và video b-roll (Pexels, Pixabay miễn phí; OpenAI, Gemini trả phí cho ảnh AI): người dùng tự tạo tài khoản và khoá. Claude không đăng ký hộ.

## Lưu ý khi chạy skill sau khi cài

- macOS/Linux: nếu có `~/.hau-ky-video/venv`, chạy script của các skill bằng `~/.hau-ky-video/venv/bin/python`.
- Windows: chạy bằng `py -X utf8` để tiếng Việt không lỗi.
