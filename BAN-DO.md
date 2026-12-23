# Bản đồ bộ skill hau-ky-video

File này do `python kiem-thu/kiem_ban_do.py --viet` viết từ `BAN-DO.json` và code thật; sửa `BAN-DO.json` rồi chạy lại, đừng sửa tay file này.

Muốn update một mảng: đọc mục của mảng đó dưới đây (skill, việc chờ, ai gọi ai), sửa, rồi chạy `python kiem-thu/chay_thu.py --mang <số>` và `python kiem-thu/kiem_ban_do.py`.

## 9 mảng

| Mảng | Skill | Việc |
|---|---|---|
| 1. Nền tảng | `hk-chung`, `hk-moi-truong` | Cài đặt, kiểm máy, cập nhật, thư viện và tài nguyên dùng chung, bộ chạy thử |
| 2. Nguồn và tiền kỳ | `hk-loc-source`, `hk-kich-ban`, `hk-hinh-anh`, `hk-dung-theo-mau` | Lọc footage, kịch bản thành storyboard, tìm và chuẩn bị hình, đọc video mẫu |
| 3. Cắt dựng | `hk-cat-ghep`, `hk-lam-gon-loi-noi`, `hk-cat-clip-ngan`, `hk-doi-khung-doc` | Cắt ghép theo danh sách, làm gọn lời nói, cắt clip ngắn, đổi khung dọc |
| 4. Motion và thiết kế | `hk-motion`, `hk-thiet-ke`, `hk-bao-cao-so-lieu` | Dựng motion từ JSON, chữ động, máy dựng web, mẫu, thiết kế UI, báo cáo số liệu |
| 5. Âm thanh và phụ đề | `hk-am-thanh`, `hk-phu-de` | Ducking, loudness, SFX, chép lời, phụ đề tiếng Việt |
| 6. Màu và VFX | `hk-mau-anh-sang`, `hk-vfx-ghep` | Chuẩn hoá và grade màu, khớp màu, che mờ, overlay, ghép |
| 7. Soát và xuất | `hk-soat-motion`, `hk-xuat-file-qc`, `hk-xuat-nen-tang` | Soát motion, cổng soát kỹ thuật, xuất nhiều nền tảng |
| 8. Quy trình trọn gói | `hk-quy-trinh-du-an`, `hk-phim-ai` | Điều phối cả dự án từ nguồn tới bản giao, quy trình phim AI |
| 9. Học từ dự án | `hk-thich-nghi` | Học sở thích và nhu cầu của người đang dùng, tự áp cho dự án sau |

## Ai gọi code của ai

Mũi tên A --> B: code của A gọi code của B (sửa B thì chạy thử cả A). Gần như mọi skill gọi thư viện chung `hk-chung`, nên sơ đồ chỉ vẽ các đường còn lại.

```mermaid
flowchart LR
  subgraph M1["1. Nền tảng"]
    hk_chung["hk-chung"]
    hk_moi_truong["hk-moi-truong"]
  end
  subgraph M2["2. Nguồn và tiền kỳ"]
    hk_loc_source["hk-loc-source"]
    hk_kich_ban["hk-kich-ban"]
    hk_hinh_anh["hk-hinh-anh"]
    hk_dung_theo_mau["hk-dung-theo-mau"]
  end
  subgraph M3["3. Cắt dựng"]
    hk_cat_ghep["hk-cat-ghep"]
    hk_lam_gon_loi_noi["hk-lam-gon-loi-noi"]
    hk_cat_clip_ngan["hk-cat-clip-ngan"]
    hk_doi_khung_doc["hk-doi-khung-doc"]
  end
  subgraph M4["4. Motion và thiết kế"]
    hk_motion["hk-motion"]
    hk_thiet_ke["hk-thiet-ke"]
    hk_bao_cao_so_lieu["hk-bao-cao-so-lieu"]
  end
  subgraph M5["5. Âm thanh và phụ đề"]
    hk_am_thanh["hk-am-thanh"]
    hk_phu_de["hk-phu-de"]
  end
  subgraph M6["6. Màu và VFX"]
    hk_mau_anh_sang["hk-mau-anh-sang"]
    hk_vfx_ghep["hk-vfx-ghep"]
  end
  subgraph M7["7. Soát và xuất"]
    hk_soat_motion["hk-soat-motion"]
    hk_xuat_file_qc["hk-xuat-file-qc"]
    hk_xuat_nen_tang["hk-xuat-nen-tang"]
  end
  subgraph M8["8. Quy trình trọn gói"]
    hk_quy_trinh_du_an["hk-quy-trinh-du-an"]
    hk_phim_ai["hk-phim-ai"]
  end
  subgraph M9["9. Học từ dự án"]
    hk_thich_nghi["hk-thich-nghi"]
  end
  hk_phim_ai --> hk_cat_ghep
  hk_phim_ai --> hk_motion
  hk_quy_trinh_du_an --> hk_cat_ghep
  hk_quy_trinh_du_an --> hk_motion
  hk_thiet_ke --> hk_motion
  hk_xuat_nen_tang --> hk_phu_de
```

## Định dạng file dùng chung

- **storyboard:** sb.json: cảnh, lời, chữ, hình, thời lượng (hk-kich-ban viết; hk-motion, hk-phim-ai đọc). Skill dùng: hk-kich-ban, hk-motion, hk-phim-ai.
- **canh:** canh.json: khung, cảnh, lớp, chuyển cảnh, âm thanh (hk-motion dựng; hk-bao-cao-so-lieu, hk-phim-ai viết). Skill dùng: hk-bao-cao-so-lieu, hk-motion, hk-phim-ai.
- **danh-sach-cat:** ds.json: đoạn, vào, ra, chuyển cảnh, LUT (hk-cat-ghep dựng; hk-dung-theo-mau, hk-phim-ai viết). Skill dùng: hk-cat-ghep, hk-dung-theo-mau, hk-phim-ai.
- **chu-tung-tu:** <video>_chu.json: từng chữ có mốc s, e (hk-phu-de, hk-lam-gon-loi-noi). Skill dùng: hk-lam-gon-loi-noi, hk-phu-de.
- **gop-y:** GOP_Y.md: góp ý theo mốc, cách xử lý (hk-quy-trinh-du-an viết; hk-thich-nghi đọc). Skill dùng: hk-quy-trinh-du-an, hk-thich-nghi.
- **brand:** brand.json của dự án: màu, font, logo, LUT, phụ đề, chữ động, âm thanh, xuất, thoi_quen (hk-thich-nghi viết; script tự tìm cạnh file đang làm: hk-phu-de, hk-motion, hk-am-thanh, hk-xuat-file-qc, hk-xuat-nen-tang). Skill dùng: hk-am-thanh, hk-mau-anh-sang, hk-motion, hk-phu-de, hk-quy-trinh-du-an, hk-thich-nghi, hk-xuat-file-qc, hk-xuat-nen-tang.
- **chia-doan:** chia_doan/khung_chung.json + dNN/canh.json|ds.json: khung chung khoá và từng đoạn cho phiên phụ (hk-quy-trinh-du-an chia và ghép; đoạn theo định dạng của hk-motion, hk-cat-ghep). Skill dùng: hk-cat-ghep, hk-motion, hk-quy-trinh-du-an.

## Từng mảng: skill và việc còn chờ

### 1. Nền tảng

- `hk-chung`: Thư viện dùng chung (không phải skill): kiểm công cụ, đọc thông tin video, font, chủ đề màu, hồ sơ học. Code 451 dòng.
- `hk-moi-truong`: Kiểm và cài ffmpeg, Python, gói; cập nhật bộ skill. Code 144 dòng; có chạy thử.

Việc chờ:
- [ ] Cài trọn và chạy thử trên Windows thật và Mac thật (chip M, Intel)
- [ ] Máy tự chạy bộ chạy thử trên Windows và Mac mỗi lần ra bản mới

### 2. Nguồn và tiền kỳ

- `hk-loc-source`: Lọc clip hỏng, tối, mờ, trùng; tìm lời. Code 238 dòng; có chạy thử.
- `hk-kich-ban`: Kịch bản thành storyboard có thời lượng. Code 367 dòng; có chạy thử.
- `hk-hinh-anh`: Tìm ảnh có giấy phép, ảnh AI, vẽ, tách nền. Code 574 dòng; có chạy thử.
- `hk-dung-theo-mau`: Đọc clip mẫu thành công thức dựng rồi áp. Code 710 dòng; có chạy thử.

Việc chờ:
- [ ] Phân tích video mẫu theo từng cảnh: quay thật, AI hay làm bằng code, và cách dựng lại
- [ ] Thử tìm ảnh, b-roll thật qua Openverse, Wikimedia, Pexels, Pixabay
- [ ] Thử tạo ảnh AI thật (trả phí, hỏi trước)

### 3. Cắt dựng

- `hk-cat-ghep`: Cắt ghép từ danh sách cắt, chuyển cảnh, khớp nhịp, nối theo đoạn. Code 354 dòng; có chạy thử; được gọi bởi hk-phim-ai, hk-quy-trinh-du-an.
- `hk-lam-gon-loi-noi`: Cắt tiếng đệm, lặp, lặng; zoom nhấn. Code 556 dòng; có chạy thử.
- `hk-cat-clip-ngan`: Video dài thành clip ngắn MXH. Code 419 dòng; có chạy thử.
- `hk-doi-khung-doc`: 16:9 sang 9:16 có khung bám đối tượng. Code 525 dòng; có chạy thử.

Việc chờ:
- [ ] Nhỏ dần âm thanh 30 ms ở mỗi chỗ cắt thẳng và tự soát từng chỗ cắt
- [ ] Đổi khung theo người đang nói khi hai người ngồi xa nhau
- [ ] Thử bám mặt và tách lớp 2.5D trên video thật

### 4. Motion và thiết kế

- `hk-motion`: Motion từ JSON (7 phần: nền, chữ, lớp, khối, chuyển, dựng, mẫu), chữ động nhanh, máy dựng web, phương án A/B/C cho từng cảnh, trang chỉnh tay kiểu CapCut. Code 5665 dòng; có chạy thử; được gọi bởi hk-phim-ai, hk-quy-trinh-du-an, hk-thiet-ke.
- `hk-thiet-ke`: Chủ đề, bảng màu thương hiệu, tương phản, luật UI. Code 218 dòng; có chạy thử.
- `hk-bao-cao-so-lieu`: Bảng số liệu thành video báo cáo. Code 617 dòng; có chạy thử.

Việc chờ:
- [ ] Nền trong suốt qua seek2mp4: dựng hai lượt màu và mặt nạ rồi ghép ProRes 4444
- [ ] Cảnh 3D nhẹ bằng three.js (MIT) trong máy dựng web
- [ ] Ảnh tĩnh thành cảnh 3D chuyển động (Depth Anything V2 bản nhỏ, Apache-2.0)
- [ ] Sửa 6 lỗi khung trùng ở cảnh cuối mẫu su-kien
- [ ] Luật thiết kế hai mức: lỗi nặng không cho xuất, lỗi thói quen có lý do thì bỏ qua
- [ ] Thử máy dựng web với Chromium thật, seek2mp4 trên Windows GPU và Mac
- [ ] Thử đọc Google Sheet thật

### 5. Âm thanh và phụ đề

- `hk-am-thanh`: Ducking, loudness, cắt lặng, SFX tự đặt. Code 261 dòng; có chạy thử.
- `hk-phu-de`: Chép lời, chia dòng tiếng Việt, 10 kiểu phụ đề. Code 820 dòng; có chạy thử; được gọi bởi hk-xuat-nen-tang.

Việc chờ:
- [ ] Giọng đọc tiếng Việt từ kịch bản, giấy phép thương mại rõ
- [ ] Thử chép lời faster-whisper với giọng tiếng Việt thật

### 6. Màu và VFX

- `hk-mau-anh-sang`: Chuẩn hoá Rec.709, grade, khớp màu. Code 106 dòng; có chạy thử.
- `hk-vfx-ghep`: Che mờ, overlay, ghép alpha. Code 147 dòng; có chạy thử.

Việc chờ:
- [ ] Phóng to ảnh và video, nội suy khung, khử nhấp nháy (Real-ESRGAN, RIFE; kiểm giấy phép mô hình, hỏi trước khi cài)
- [ ] Thư viện LUT và tông màu riêng khai trong brand.json

### 7. Soát và xuất

- `hk-soat-motion`: Soát giật, tốc độ, chữ, vùng an toàn; soát từng khung quanh chỗ chuyển cảnh. Code 821 dòng; có chạy thử.
- `hk-xuat-file-qc`: Cổng soát kỹ thuật, alpha, master. Code 272 dòng; có chạy thử.
- `hk-xuat-nen-tang`: Một lệnh ra nhiều bản cho từng nền tảng; hoàn thiện một lượt (màu, logo, phụ đề, độ lớn tiếng, đổi khung). Code 377 dòng; có chạy thử.

Việc chờ:
- [ ] Trang duyệt video có góp ý theo mốc thời gian

### 8. Quy trình trọn gói

- `hk-quy-trinh-du-an`: Thư mục, phiên bản, vòng góp ý, chốt, bàn giao, chia đoạn cho phiên phụ. Code 987 dòng; có chạy thử.
- `hk-phim-ai`: Phim AI: tờ storyboard, animatic, take, duyệt, tự ghép. Code 587 dòng; có chạy thử.

Việc chờ:
- [ ] Xuất dòng thời gian sang DaVinci, Premiere, After Effects (OpenTimelineIO, Apache-2.0) cho người dùng khác
- [ ] 3D nặng bằng Blender: giấy phép GPL, chỉ gọi như phần mềm ngoài; cần quyết có giữ không
- [ ] Nhánh dựng thẳng trên CapCut PC: đang gác, chỉ làm khi có cách thật sự ổn

### 9. Học từ dự án

- `hk-thich-nghi`: Học sở thích người dùng từ góp ý và lời nói, áp vào brand.json. Code 337 dòng; có chạy thử.

Việc chờ:
- [ ] Để phụ đề, chữ động, xuất nền tảng tự đọc brand.json của dự án, không cần cờ --kieu

## Mắt xích cần để ý

- hk-cat-ghep được 2 skill khác gọi code: sửa skill này phải chạy thử cả hk-phim-ai, hk-quy-trinh-du-an
- hk-motion được 3 skill khác gọi code: sửa skill này phải chạy thử cả hk-phim-ai, hk-quy-trinh-du-an, hk-thiet-ke
