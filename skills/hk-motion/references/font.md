# Font Việt hoá đi kèm

Tất cả lấy từ kho Google Fonts, giấy phép **SIL Open Font License 1.1**: dùng miễn phí cả cho video thương mại, được phát hành lại cùng phần mềm, chỉ không được bán riêng file font. Giấy phép từng họ ở `assets/fonts/giay-phep/`. Đã kiểm bằng máy: mọi font có đủ chữ cái và dấu tiếng Việt (ă â đ ê ô ơ ư và 5 dấu thanh, cả chữ hoa).

Font "biến thiên" (tên file có `[wght]`) chọn được mọi độ đậm 100 đến 900 bằng tên: `Montserrat-Black`, `Montserrat:850`. Font có trục cỡ quang học (Bricolage Grotesque, Fraunces) tự chỉnh nét theo cỡ chữ.

Trong canh.json nên gọi theo vai của chủ đề (`tieu-de`, `noi-dung`, `so`, `nhan`) để cả video chỉ 1 đến 2 họ font; gọi tên font cụ thể khi cần một điểm nhấn riêng.

| Nhóm | Font | Gợi ý dùng |
|---|---|---|
| Hiện đại (thêm ở 0.6, dùng trong 7 chủ đề) | Plus Jakarta Sans, Inter Tight, Space Grotesk, Bricolage Grotesque, Unbounded, Archivo, Onest, Epilogue, Fraunces (có chân, mềm), Tektur (công nghệ) | tiêu đề và số kiểu thiết kế 2024 đến 2025, giao diện, số liệu |
| Không chân, đa dụng | Be Vietnam Pro (5 độ đậm), Montserrat, Roboto, Inter, Nunito, Lexend, Manrope, Open Sans, Quicksand, Barlow (5 độ đậm) | chữ thường, phụ đề, giải thích |
| Tiêu đề đậm, hẹp | Anton, Oswald, Big Shoulders Display, Roboto Condensed, Bungee, Paytone One | tiêu đề lớn, số đếm, thumbnail |
| Game, công nghệ | Chakra Petch (3), Exo 2, Saira, Kanit (5) | game, esports, công nghệ |
| Có chân | Lora, Playfair Display | kể chuyện, trích dẫn, sang trọng |
| Tròn, vui | Baloo 2, Comfortaa | thiếu nhi, vui nhộn, dễ thương |
| Viết tay | Dancing Script, Pacifico, Patrick Hand, Lobster, Charm (2), Sriracha, Itim | lời nhắn, chữ ký, cảm xúc |

Phụ đề (skill hk-phu-de, đóng chữ bằng libass) chọn font theo **tên họ + kiểu**, chỉ nhận đúng các font tĩnh: Be Vietnam Pro, Barlow, Kanit, Chakra Petch, Charm (đủ độ đậm có sẵn) và các font chỉ một kiểu (Anton, Bungee, Paytone One, Pacifico, Patrick Hand, Lobster, Sriracha, Itim). Font biến thiên trong phụ đề chỉ ra độ đậm mặc định.

## Không đi kèm, và lý do
- **Bộ font UTM, VNI, SVN... "Việt hoá" bán hoặc chia sẻ trên mạng**: phần lớn là font thương mại được thêm dấu, giấy phép không rõ hoặc không cho phát hành lại. Người dùng có bản quyền thì tự để vào thư mục `fonts/` của dự án.
- **Bebas Neue, Archivo Black, Sora, Outfit, DM Sans, Figtree, Red Hat Display, Rubik, Bodoni Moda**: bản trên Google Fonts không có dấu tiếng Việt. Thay bằng Anton, Oswald, Big Shoulders Display.
- **Arial, Times New Roman, Segoe UI, SF Pro**: của Microsoft/Apple, không được phát hành lại. Roboto, Open Sans, Inter dùng thay được.
- **Merriweather, Noto Sans, Noto Serif**: giấy phép ổn nhưng file nặng (2 đến 4,6 MB mỗi họ); Lora, Playfair Display, Roboto đã đủ dùng.
