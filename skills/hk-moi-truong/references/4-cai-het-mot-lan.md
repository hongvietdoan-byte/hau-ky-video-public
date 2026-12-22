# 4. Cài hết một lần

Bộ cài `cai-dat/cai_dat.py` (ở gốc bộ skill: `../../cai-dat/cai_dat.py` tính từ thư mục skill này, hoặc `~/.hau-ky-video/bo-skill/cai-dat/cai_dat.py`):
- `cai_dat.py kiem`: chỉ đọc, in máy có gì, thiếu gì, dung lượng nếu cài hết.
- `cai_dat.py cai-het`: sau **một** câu đồng ý, cài mọi gói Python (bắt buộc + tuỳ chọn), tải Chromium, và nếu máy có Node.js 22.12+ thì cài máy dựng web nhanh seek2mp4 bản ghim 0.2.9 (Electron 45, gọn trong `~/.hau-ky-video/may-web2`, không đụng Node toàn máy) rồi đo 2 giây để chọn cấu hình (khoảng 900 MB, 10 đến 25 phút). Một nhóm lỗi không chặn nhóm khác; máy dựng Python vẫn chạy khi thiếu Chromium hay seek2mp4.
- Chưa có Node.js: `kiem` in lệnh gợi ý (Windows `winget install --id OpenJS.NodeJS.LTS -e`, Mac `brew install node`). Đây là cài phần mềm lên máy: hỏi người dùng trước, trên Windows để họ tự chạy (winget hỏi điều khoản). Cài xong mở terminal mới rồi chạy lại `cai-het`.

### Mac: chip M, chip Intel, bản macOS
`python ../hk-motion/scripts/may_dung.py kiem` (tính từ thư mục skill này) cho biết chip, bản macOS, số nhân hiệu năng, Node bản nào, có chạy qua Rosetta không, máy đang dùng pin không.
- seek2mp4 cần macOS 13 Ventura trở lên (Electron 45). macOS 12 trở xuống: bộ skill tự dùng Playwright, mọi thứ khác chạy bình thường.
- Chip M: Node và Python nên là bản arm64 (Homebrew ở `/opt/homebrew`). Node bản Intel chạy qua Rosetta chậm hơn nhiều: `kiem` sẽ nhắc.
- Chip Intel: chạy được nhưng chậm hơn và tác giả seek2mp4 chưa thử; bộ skill tắt nhoè ở mức `chuan`, lỗi thì tự lùi về Playwright.
- Mac và Linux dựng web bằng CPU nên cần ffmpeg; Windows có card NVIDIA, Intel, AMD thì mã hoá bằng GPU.

