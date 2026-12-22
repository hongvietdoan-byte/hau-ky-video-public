# Ghép tiếng vào video

```
ffmpeg -i hinh.mp4 -i mix_chuan.wav -map 0:v -map 1:a -c:v copy -af apad -c:a aac -b:a 256k -shortest ra.mp4
```
`-af apad -shortest`: tiếng được đệm im lặng tới hết hình, hình không bị cắt (chỉ `-shortest` với `-c:v copy` có thể cắt mất vài khung cuối). File alpha/ProRes: `-c:a pcm_s24le`. Mix dài hơn hình thì cắt mix trước (`atrim=duration=<giây hình>`).

