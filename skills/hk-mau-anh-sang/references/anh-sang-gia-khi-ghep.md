# Ánh sáng giả khi ghép

- **Glow** chữ/logo: `split[a][b];[b]gblur=sigma=12,eq=brightness=0.05[g];[a][g]blend=all_mode=screen`.
- **Light wrap**: làm mờ nền, nhân với viền alpha của lớp trước, cộng lên — vật ghép "ăn" vào nền. Lệnh ghép chi tiết: skill hk-vfx-ghep.
- Nội dung ghép lên màn hình/billboard trong cảnh thường quá sạch: giảm bão hoà 5–10%, thêm chút hạt, khớp độ sáng biển thật.
- Phông xanh: khử tràn xanh (`despill`) sau key, rồi mới chỉnh màu người.

