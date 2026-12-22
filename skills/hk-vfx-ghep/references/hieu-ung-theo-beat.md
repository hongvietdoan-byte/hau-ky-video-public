# Hiệu ứng theo beat

Mốc beat: `hk-cat-ghep/scripts/cat_ghep.py beat nhac.wav` (DSP, không cần AI). Từ mốc:
- **Flash**: `eq=brightness=0.25:enable='between(t,4.00,4.06)+between(t,8.00,8.06)'`.
- **Zoom đập**: `zoompan` hoặc `scale` theo biểu thức quanh mốc, rồi `crop` về khung gốc.
- **Rung**: `crop=iw-40:ih-40:x='20+16*sin(t*90)*between(t,4.0,4.2)':y='20+12*cos(t*80)*between(t,4.0,4.2)',scale=1920:1080`.
Rơi vào kick/snare, không rơi trên hi-hat; tối đa ~3 flash/giây (khó chịu, rủi ro với người nhạy cảm ánh sáng).

