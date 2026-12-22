# Giấy phép máy dựng web (seek2mp4)

Bộ skill KHÔNG chép mã của các gói dưới đây. Lệnh `may_dung.py cai` tải đúng các bản ghim trong
`package-lock.json` từ npm vào `~/.hau-ky-video/may-web2` (sau khi người dùng đồng ý).

| Gói | Phiên bản | Giấy phép |
| --- | --- | --- |
| seek2mp4 | 0.2.9 | Apache-2.0 |
| electron | 45.0.0 | MIT (Chromium bên trong: BSD-3-Clause và các giấy phép mở đi kèm) |
| @electron/get, @electron-internal/extract-zip, debug, env-paths, ms, progress, undici, undici-types, @types/node | theo lock | MIT |
| semver | theo lock | ISC |
| sumchecker | theo lock | Apache-2.0 |
| graceful-fs | theo lock | BlueOak-1.0.0 (giấy phép mở, được OSI duyệt) |

Không dùng GSAP, không dùng Remotion. seek2mp4 có bộ chuyển cho Remotion nhưng bộ skill không gọi tới.
