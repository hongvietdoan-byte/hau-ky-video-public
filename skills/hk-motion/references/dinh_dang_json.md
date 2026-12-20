# Định dạng file cảnh (canh.json)

Toạ độ tính bằng pixel của khung (gốc trên trái). Thời gian tính bằng giây, **trong cảnh** (0 = lúc cảnh bắt đầu). Đường dẫn file tính từ thư mục chứa JSON.

```json
{
 "khung": {"rong": 1080, "cao": 1920, "fps": 30, "nen": "#0b0d14"},
 "chu_de": "toi-hien-dai",
 "vignette": 0.3, "hat_phim": 0.03, "nhoe_chuyen_dong": 0.5, "phong_anh": 1.0,
 "nhip": [0.25, 0.75, 1.25],
 "am_thanh": {"giong": "giong.wav", "giong_tu": 0, "nhac": "nhac.mp3", "am_luong_nhac": 0.25,
              "giam_nhac_khi_noi": true, "sfx_tu_dong": true, "am_luong_sfx": 0.5, "lufs": -14},
 "canh": [
  {"dai": 4.0,
   "nen": {"toa_sang": ["#2a3a8a", "#07080f"], "tam": [0.5, 0.35]},
   "chuyen_canh": {"kieu": "truot-trai", "dai": 0.45},
   "camera": {"tu": {"zoom": 1.0, "x": 0, "y": 0}, "den": {"zoom": 1.12, "y": -30}, "easing": "inOutSine",
              "lac_tay": 3, "rung": [{"bd": 1.2, "dai": 0.3, "muc": 14}]},
   "lop": [ ... ]}
 ]
}
```

## Gốc
| Khoá | Ý nghĩa |
|---|---|
| `khung` | kích thước, fps, màu nền mặc định |
| `chu_de` | chủ đề thiết kế: `toi-hien-dai` (mặc định), `sang-toi-gian`, `neon-dem`, `doanh-nghiep`, `am-ap`, `tuoi-tre`, `cong-nghe`, đường dẫn file `.json` (hk-thiet-ke `bang-mau`), hoặc dict chỉ ghi phần muốn đổi (`"dua_tren": "neon-dem"`, `"mau": {"nhan": "#ff4d00"}`) |
| `font` | font mặc định của chữ (mặc định: font tiêu đề của chủ đề) |
| `khop_nhip` | `true` (hoặc số giây, mặc định 0,15): kéo mốc `bd` của chữ, khối, hình về phách gần nhất trong `nhip` |
| `vignette` 0..1, `hat_phim` 0..0.1 | tối góc, hạt phim toàn video |
| `nhoe_chuyen_dong` 0..1 | độ mở màn trập khi dựng `--chat-luong cao` |
| `phong_anh` | >1 khi camera zoom mạnh, để ảnh không vỡ |
| `nhip` | mốc beat nhạc (giây, toàn video) cho hiệu ứng `nhip` và camera `dap_nhip` |
| `hieu_ung` | hiệu ứng khung hình cho cả video (list, xem mục Hiệu ứng khung hình) |

## Cảnh
| Khoá | Ý nghĩa |
|---|---|
| `dai` | thời lượng cảnh, **gồm** phần chồng lên cảnh sau khi chuyển |
| `nen` | bỏ trống thì lấy nền của chủ đề; `"#màu"`, `{"chuyen_mau": [màu...], "goc": độ}`, `{"toa_sang": [giữa, rìa], "tam": [x, y] 0..1}`, `{"anh": "file"}` |
| `chuyen_canh` | cách **vào** cảnh này (24 kiểu): `cat`, `mo`, `mo-den`, `chop-trang`, `truot-trai/phai/len/xuong`, `quet-trai/phai/len/xuong` (có nhoè), `zoom-vao`, `zoom-ra`, `tron`, `xoay` (`goc`), `mo-nhoe`, `cheo`, `rem` (`so_dai`), `khoi-vuong` (`co_o`), `quet-mau` (`mau`: dải màu quét qua), `cua` (hai cánh mở từ giữa), `glitch`, `luma` (cảnh mới hiện theo độ sáng); `dai`, `easing` |
| `camera` | `tu`/`den` (zoom, x, y, xoay) đi suốt cảnh theo `easing`; hoặc `kf` từng thuộc tính; `lac_tay` (px); `rung` (list); `dap` (list giây: zoom giật nhẹ), `dap_nhip: true` (giật theo `nhip`, `moi_nhip` 2 = mỗi 2 beat), `muc_dap` (mặc định 0.06) |
| `hieu_ung` | hiệu ứng khung hình riêng cảnh này (list) |

Cảnh sau bắt đầu trước khi cảnh trước hết đúng bằng thời lượng chuyển cảnh.

## Lớp (vẽ theo thứ tự: trước là dưới)
Chung cho mọi lớp:

| Khoá | Ý nghĩa |
|---|---|
| `loai` | `anh`, `chu`, `hinh`, `hat`, `video`, `chuoi-anh`, `khoi` (khối dựng sẵn); máy dựng web thêm `lottie`, `shader` |
| `vi_tri` | `[x, y]` hoặc `"tren"`, `"giua"`, `"duoi"`, `"duoi-cung"` |
| `neo` | điểm neo trong lớp, `[0.5, 0.5]` = tâm |
| `z` | độ sâu: 0 = cố định màn hình (chữ, UI); 1 = theo camera; 2..3 = xa, chạy chậm hơn (parallax) |
| `tl`, `xoay`, `mo` | tỉ lệ, góc (độ), độ đục 0..1 |
| `bd`, `kt` | lúc lớp hiện / tắt trong cảnh |
| `vao`, `ra` | `{"kieu": "...", "dai": 0.5, "tre": 0, "easing": "...", "khoang": px}` (easing mặc định: vào `nhan-manh-vao`, `nay` dùng `lo-xo`, ra `nhan-manh-ra`); kiểu: `mo`, `truot-len/xuong/trai/phai`, `phong-to`, `thu-nho`, `nay`, `xoay-vao`, `quet-phai`, `quet-len` (lộ dần) |
| `lien_tuc` | list: `{"kieu": "troi", "muc": 12, "chu_ky": 4}`, `{"kieu": "phong-dan", "tu": 1, "den": 1.08}` (Ken Burns), `{"kieu": "xoay-cham", "toc_do": 6}`, `{"kieu": "lac", "muc": 6}`, `{"kieu": "nhip", "muc": 0.06}`, `{"kieu": "tho", "muc": 0.02, "chu_ky": 3}` (phồng xẹp nhẹ như thở) |
| `kf` | khung khoá riêng: `{"x": [[0, 100], [1.2, 540, "outCubic"]], "y": ..., "tl": ..., "xoay": ..., "mo": ..., "lo": ...}`; easing ghi ở khung đích |
| `ten` | tên lớp (hiện trong báo cáo soát) |

**anh**: `file` (png, jpg, webp, svg), `vua: "phu"` (phủ kín khung, dư 12% cho camera), `vua: "vua"`, hoặc `rong`/`cao`.

**video**: `file`, `tu` (giây bắt đầu trong clip), `vua`, `lap`. B-roll có giấy phép: hk-hinh-anh `tim-video`.

**chuoi-anh**: `thu_muc` chứa PNG (có nền trong) chạy mỗi ảnh một khung hình; `rong` để đổi cỡ.

**chu**: `noi_dung` (xuống dòng bằng `\n`), `co`, `font` (tên font hoặc vai `tieu-de`, `noi-dung`, `so`, `nhan`), `mau` (mặc định màu chữ của chủ đề), `mau_nhan` + `tu_khoa` (list từ tô màu), `vien {mau, day}`, `bong {mau, mo, lech, nhoe}` (mặc định có bóng mềm; `false` để tắt), `nen_chu {mau, bo_goc, dem}` (hộp sau từng dòng), `can` (trai/giua/phai), `rong_toi_da`, `can_dong` (cân độ dài dòng, mặc định bật), `mot_dong: true` (tự thu cỡ cho vừa một dòng), `dong_cach`, `gian_chu`, `hieu_ung`, `tre_moi_don_vi`, `dai_don_vi`, `so_le` (`deu`, `nhanh-dan`, `cham-dan`, `giua-ra`, `ngau-nhien`), `easing_dem` (cho `dem-so`; số giữ phần lẻ kiểu Việt 12,5).

Chữ đẹp hơn: `to_chuyen_mau` (list màu từ trên xuống), `to_anh` (ảnh làm vân trong chữ), `phat_sang {mau, mo, do_lan}`, `vien_ngoai {mau, day}` (viền thứ hai kiểu sticker), `kieu_web` (kiểu CSS của máy dựng web, xem dưới; máy Python vẽ gần giống).

Hiệu ứng chữ (22): `hien-mat-na` (từng từ trồi lên sau mép mặt nạ, kiểu tiêu đề hiện đại), `tach-dong` (các dòng trượt vào xen kẽ trái phải, có nhoè), `phong-chu-mo` (từng ký tự thu về từ to và mờ), `hien-tung-tu`, `nay-tung-tu`, `go-chu` (có con trỏ, `con_tro: false` để tắt), `truot-dong` (từng dòng trồi lên sau mép), `dap` (đập to xuống + rung camera; `rung_camera: false`), `chu-chay` (chữ dồn vào), `dem-so` (đếm số trong câu, `dai_dem`), `nhan-tu-khoa` (vạch màu quét sau từ khoá, `mau_vach`), `mo-dan`, `khong`, `xao-tron` (ký tự nhảy rồi chốt, kiểu máy giải mã), `song` (chữ uốn sóng liên tục), `lat-chu` (lật từng từ), `nhoe-vao` (từ mờ nhoè rồi rõ), `roi-tung-tu` (rơi xuống nảy), `phong-tung-tu` (từ to thu về), `bay-tung-chu` (ký tự bay từ tứ phía về), `gach-chan` (gạch chân vẽ dần sau chữ, `mau_vach`), `nhieu` (rung giật kiểu lỗi tín hiệu).

**hinh**: `dang`: `chu-nhat`/`thanh` (`rong`, `cao`, `bo_goc`, `mau`, `vien`), `tron` (`ban_kinh`), `duong` (`diem` tính từ `vi_tri`, `day`, `kf.ve` 0..1 để vẽ dần), `cung` (vòng cung/vòng tròn tiến độ: `ban_kinh`, `day`, `goc_bd` -90, `dau_tron`, `kf.ve` 0..1), `mo-dan` (dải mờ dần, `huong`: tren/duoi/giua, đặt sau chữ trên ảnh rối), `the` (thẻ UI: `rong`, `cao`, `bo_goc`, `mau`, `chuyen_mau`, `vien_sang` (viền sáng mảnh phía trên), `day_vien`, `bong {mo, nhoe, lech}` bóng nhiều lớp mềm, `kinh` (độ nhoè kính mờ của phần nền phía sau); mặc định lấy từ chủ đề), `tam-giac` (`huong`: len/xuong, `rong`, `cao`), `do-thi` (đường cong mượt qua `diem` [[x, y]...], `rong`, `cao`, `day`, `mau`, `vung: true` tô vùng dưới đường, `do_dam_vung`, `kf.ve` 0..1).

**dua-cot** (biểu đồ cột đua theo thời gian, vẽ lại mỗi khung): `ky` (list tên kỳ), `muc` (list `{"ten", "gia_tri": [số mỗi kỳ], "mau"}`), `so_hien` (số cột hiện), `moi_ky` (giây mỗi kỳ), `rong`, `cao`, `don_vi`, `bang_mau`. Thường dùng qua khối `dua-cot`.

**khoi** (khối dựng sẵn, tự tách thành nhiều lớp đã canh thời gian và easing): `{"loai": "khoi", "khoi": "<tên>", "bd": 0.2, "mau_chinh": "#ffd60a", "vi_tri": [x, y], ...}`

| Khối | Khoá riêng |
|---|---|
| `thanh-ten` (tên người nói) | `ten_nguoi`, `chuc_danh`, `mau_hop` |
| `tieu-de-hop` | `noi_dung`, `co`, `mau_chu` |
| `bieu-do-cot` | `du_lieu: [{"nhan": "T2", "gia_tri": 12}]`, `don_vi`, `rong`, `cao`, `tieu_de`, `the` (mặc định có thẻ) (cột cao nhất tô màu nhấn, số tự đếm, lưới mảnh) |
| `bieu-do-tron` | một phần: `gia_tri` (%), `nhan`; nhiều phần: `du_lieu: [{"nhan", "gia_tri"}]` (vòng nối nhau + chú giải); `ban_kinh`, `tieu_de` |
| `bieu-do-duong` | `du_lieu: [{"nhan": "T1", "gia_tri": 42}]` (từ 2 điểm), `don_vi`, `tieu_de`, `rong`, `cao` (đường cong mượt vẽ dần, vùng tô mờ, chấm chạy theo đầu đường, số cuối) |
| `dua-cot` | `ky`, `muc: [{"ten", "gia_tri": [...]}]`, `so_hien` (6), `moi_ky` (1,2 giây), `tieu_de`, `don_vi` (cột đổi hạng mượt, nhãn kỳ lớn mờ, thanh tiến trình) |
| `so-sanh-ky` | `ky: ["2024", "2025"]`, `du_lieu: [{"nhan", "truoc", "nay"}]`, `tieu_de` (cặp cột, % tăng xanh / giảm đỏ trên mỗi cặp, chú giải) |
| `phan-tram-doi` | `gia_tri` (số %, âm là giảm), `nhan`, `ghi_chu` (mũi tên lớn + % tự đếm, màu theo tăng giảm) |
| `the-kpi` | `so` ("24,1 tỷ"), `nhan`, `thay_doi` (%), `so_voi` ("so với tháng trước") (thẻ kính mờ, số lớn tự đếm, ô % tăng giảm) |
| `bang` | `cot` (tiêu đề cột), `dong` (list dòng), `noi_bat` (chỉ số dòng tô nổi), `tieu_de` (dòng hiện lần lượt, cột số tự căn phải, ô +/−% tô màu) |
| `dem-nguoc` | `tu` (3), `moi` (giây mỗi số), `chu_cuoi` ("BẮT ĐẦU!", rỗng để tắt) |
| `so-sanh` | `trai`/`phai`: `{"ten", "mau", "anh"}`, `chu_giua` ("VS"); khung dọc tự chia trên/dưới |
| `danh-sach` | `muc` (list), `cach` (giây giữa các dòng), `co` |
| `trich-dan` | `noi_dung`, `tac_gia`, `font` |
| `nut-dang-ky` | `chu`, `chu_sau`, `luc_bam` (con trỏ bấm nút) |
| `logo-hien` | `file`, `khau_hieu`, `rong` (vòng sáng loang ra) |
| `thanh-tien-do` | `gia_tri`, `nhan`, `rong` |
| `the-so-lieu` | `so`, `nhan`, `chuyen_mau_so`, `thay_doi` (thẻ số lớn tự đếm) |

Mọi khối lấy màu, font, bo góc từ chủ đề; `mau_chinh` đổi màu nhấn của riêng khối. Số đọc kiểu Việt (`"12,5"`, `"1.240.000"`), số lớn trên trục tự gọn (1,2 tr).

## Hiệu ứng khung hình
`"hieu_ung": [{"kieu": "...", "muc": 1.0, "bd": 0, "dai": 2, "dang": "deu|nhay|tat-dan|hien-dan"}]` ở gốc (cả video) hoặc trong cảnh.

| Kiểu | Khoá riêng |
|---|---|
| `glitch` | `luc` (list giây) hoặc `moi_giay` (đợt mỗi giây); có tiếng rè tự tạo |
| `tach-mau` | `do` (lệch kênh màu) |
| `ro-sang` | `mau` (vệt sáng trôi, hoà kiểu screen) |
| `vhs` | băng từ: dòng quét, sọc lệch, nhiễu |
| `chop` | `luc` (list giây), `mau`: chớp sáng có tiếng đập |
| `mau-phim` | `loai`: `am`, `lanh`, `sepia`, `trang-den`, `duotone` (`mau_toi`, `mau_sang`), `tuong-phan`, `bac-mau` |
| `thanh-den` | `ti_le` (2.39 điện ảnh; khung dọc dùng 1.0 để thành ô vuông) |
| `nhoe-mo` | nhoè viền (`chi_vien: false` để nhoè cả khung) |
| `rung-khung` | `bien_do` (px) |

Chớp và glitch: tối đa 3 lần mỗi giây (bước soát chặn lỗi này).

## Máy dựng web (tuỳ chọn, `motion_web.py` hoặc `motion.py dung ... --may web`)
Cùng file JSON, thêm:
- Chữ: `"kieu_web": "neon" | "kim-loai" | "vang" | "lua" | "keo" | "3d" | "kinh" | "vien-net"` hoặc tự đặt `{"mau_san": "neon", "mau": "#0af", "to": "linear-gradient(...)", "anh": "van.jpg", "vien": {"mau", "day"}, "bong": ["0 4px 12px #000"], "loc": "css filter", "nghieng": true}`.
- `{"loai": "lottie", "file": "hoat_hoa.json", "rong": 600, "lap": true, "toc_do": 1}`: hoạt hoạ Lottie (lottie-web, MIT).
- `{"loai": "shader", "kieu": "plasma|song-mau|tia-sang|luoi-neon|sao-bay", "mau1": "#ff375f", "mau2": "#1a0b3d", "toc_do": 1, "ti_le_ve": 0.5, "z": 3}`: nền động vẽ bằng GPU.
Không có máy web thì máy Python bỏ qua `lottie`/`shader` và vẽ `kieu_web` gần giống.

**hat**: bụi/đốm sáng có chiều sâu riêng: `so`, `co [min, max]`, `mau`, `do_mo [min, max]`, `do_sau [min, max]`, `toc_do [vx, vy]` px/giây, `mem`.

## Easing
Nên dùng (thông số học từ Material 3, IBM Carbon, Open Props; tên tiếng Việt):
- `nhan-manh-vao` (vật đi vào), `nhan-manh-ra` (vật đi ra), `nhan-manh` (đổi chỗ trong khung), `chuan-vao`, `chuan-ra` (chuyển động nhỏ), `bieu-cam`, `bieu-cam-vao`, `bieu-cam-ra` (nhấn cảm xúc, kiểu Carbon expressive).
- Lò xo (tự tính dao động tắt dần): `lo-xo` (vượt khoảng 9%), `lo-xo-nhe`, `lo-xo-nay` (nảy nhiều), `lo-xo-cung` (gần như không vượt); tự chỉnh `lo-xo(0.5,1.2)` = (độ tắt dần 0..1, tốc độ).
- `nay-nhe` (vượt nhẹ rồi về), `lay-da` (lùi lấy đà rồi lao tới).
- Cổ điển: `linear`, `in/out/inOut` + `Quad`, `Cubic`, `Quart`, `Quint`, `Sine`, `Expo`; `outBack`, `outBackNhe`, `inBack`, `outElastic`, `outBounce`; `muot`, `vut` (chuyển cảnh), `ham` (đập); hoặc `bezier(x1,y1,x2,y2)` như CSS.

## Ví dụ cảnh 2.5D
```json
{"dai": 4.5, "chuyen_canh": {"kieu": "quet-trai", "dai": 0.35},
 "camera": {"tu": {"zoom": 1.0, "x": -40}, "den": {"zoom": 1.15, "x": 40}},
 "lop": [
  {"loai": "anh", "file": "hinh/nen_va.jpg", "vua": "phu", "z": 2.6},
  {"loai": "anh", "file": "hinh/lop_truoc.png", "vua": "phu", "z": 1.0},
  {"loai": "hinh", "dang": "mo-dan", "huong": "tren", "rong": 1080, "cao": 900, "mau": "#000000c0", "vi_tri": [540, 450], "z": 0},
  {"loai": "chu", "noi_dung": "Mẹo 1: chọn tướng hợp đội", "hieu_ung": "nhan-tu-khoa", "tu_khoa": ["hợp", "đội"],
   "co": 88, "vi_tri": [540, 380], "z": 0, "bd": 0.4, "ra": {"kieu": "mo", "dai": 0.25}}
 ]}
```
