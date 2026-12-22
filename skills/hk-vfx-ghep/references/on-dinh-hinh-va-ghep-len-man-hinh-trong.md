# Ổn định hình và ghép lên màn hình trong cảnh

- Rung cả khung:
  ```
  ffmpeg -i rung.mp4 -vf vidstabdetect=shakiness=6:result=tf.trf -f null -
  ffmpeg -i rung.mp4 -vf vidstabtransform=input=tf.trf:smoothing=20,unsharp=5:5:0.8 on_dinh.mp4
  ```
  (cần ffmpeg có libvidstab; bản Gyan full và Homebrew có sẵn — kiểm `ffmpeg -filters | findstr vidstab`.)
- Ghép nội dung vào màn hình/billboard tĩnh: `perspective` với 4 góc (đo từ ảnh khung):
  ```
  ffmpeg -i canh.mp4 -i noi_dung.mp4 -filter_complex "[1]scale=1920:1080,format=rgba,pad=iw:ih:0:0:color=black@0,perspective=x0=0:y0=0:x1=1920:y1=0:x2=0:y2=1080:x3=1920:y3=1080:sense=destination[n];[0][n]overlay" ra.mp4
  ```
  Đổi `x0..y3` thành 4 góc màn hình trong cảnh (trên trái, trên phải, dưới trái, dưới phải). Màn hình di chuyển: bám 4 góc bằng OpenCV (`findHomography` + `warpPerspective`), hỏi trước khi cài. Sau khi ghép: khớp sáng/màu và thêm hạt (skill hk-mau-anh-sang).

