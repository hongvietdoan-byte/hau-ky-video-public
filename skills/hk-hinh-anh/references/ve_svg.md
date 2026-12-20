# Claude tự vẽ hình SVG cho video

Viết SVG bằng tay cho: icon, minh hoạ phẳng (flat), sơ đồ, biểu đồ, nhân vật đơn giản, khung/hộp trang trí, huy hiệu. Không cố vẽ ảnh chân thực (người thật, phong cảnh chi tiết): dùng ảnh có giấy phép.

## Quy tắc
- Có `viewBox`, không đặt `width/height` cố định: `hinh_anh.py ve --rong` sẽ quyết định độ phân giải. Icon: `viewBox="0 0 200 200"`; hình cho khung dọc: `0 0 1080 1920`.
- Màu khối phẳng, 3 đến 5 màu, theo bảng màu của video; viền tròn (`stroke-linecap="round"`, `stroke-linejoin="round"`).
- Không dùng chữ trong SVG (font máy khác nhau): chữ để hk-motion vẽ.
- Muốn parallax: tách **mỗi lớp một file** (nen.svg, giua.svg, truoc.svg, nền trong suốt) rồi đặt `z` khác nhau trong hk-motion.
- Muốn từng phần chuyển động riêng (kim đồng hồ, cánh quạt, mũi tên): tách phần đó thành file riêng, xoay/trượt bằng `kf` trong hk-motion.
- Kiểm bằng mắt: đổi sang PNG rồi mở ảnh xem trước khi dùng.

## Mẫu icon
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <circle cx="100" cy="100" r="90" fill="#ffd60a"/>
  <path d="M60 105 L90 135 L145 70" stroke="#111" stroke-width="18" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
```

## Mẫu cảnh phẳng nhiều lớp (lớp trước, nền trong suốt)
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">
  <path d="M0 1500 Q270 1380 540 1460 T1080 1420 V1920 H0 Z" fill="#1d2b53"/>
  <rect x="400" y="1180" width="280" height="300" rx="24" fill="#ff375f"/>
  <circle cx="540" cy="1100" r="90" fill="#ffd1a6"/>
</svg>
```
