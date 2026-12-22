# -*- coding: utf-8 -*-
"""Thư viện dùng chung của bộ skill hau-ky-video (mảng 1: Nền tảng).

Mọi skill gọi về đây thay vì tự chép hàm: sửa một chỗ, mọi skill cùng được sửa.
Thư mục này không phải skill (không có SKILL.md), chỉ là nơi để code và tài nguyên dùng chung:
  hk_chung.py            hàm dùng chung (kiểm công cụ, đọc thông tin video, đường dẫn, font, chủ đề, hồ sơ học)
  assets/fonts/          41 họ font tiếng Việt giấy phép SIL OFL (giấy phép trong giay-phep/)
  assets/thiet_ke/       chủ đề màu và bảng phân loại (chu_de.json)

Cách nạp trong một script của skill (thư mục skills/<skill>/scripts/):
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
    import hk_chung as C
Đường dẫn này đúng cả khi cài dạng plugin lẫn khi chép từng skill vào ~/.claude/skills (các skill nằm cạnh nhau).
Chỉ dùng thư viện chuẩn của Python.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import unicodedata

PHIEN_BAN_THU_VIEN = 1
THU_MUC = os.path.dirname(os.path.abspath(__file__))
THU_MUC_SKILLS = os.path.dirname(THU_MUC)
THU_MUC_FONT = os.path.join(THU_MUC, "assets", "fonts")
FILE_CHU_DE = os.path.join(THU_MUC, "assets", "thiet_ke", "chu_de.json")
FONT_MAC_DINH = "BeVietnamPro-Bold.ttf"

LENH_CAI_FFMPEG = {
    "Windows": "winget install -e --id Gyan.FFmpeg",
    "Darwin": "brew install ffmpeg",
}


# ----------------------------------------------------------------------------- công cụ và lệnh

def can(*cong_cu):
    """Dừng với lời nhắn dễ hiểu nếu máy thiếu công cụ (mặc định ffmpeg và ffprobe)."""
    for t in cong_cu or ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            goi_y = LENH_CAI_FFMPEG.get(platform.system(), "sudo apt install ffmpeg") if t.startswith("ff") else ""
            sys.exit("Không thấy %s. Hỏi người dùng rồi cài%s (hoặc dùng skill hk-moi-truong)." %
                     (t, (": " + goi_y) if goi_y else ""))


def chay(lenh, **kw):
    """Chạy lệnh, lỗi thì báo (check=True)."""
    return subprocess.run(lenh, check=True, **kw)


def loc_duong(p):
    """Đường dẫn an toàn trong chuỗi bộ lọc ffmpeg (Windows: C\\:/...)."""
    return os.path.abspath(p).replace("\\", "/").replace(":", "\\:")


def nfc(s):
    return unicodedata.normalize("NFC", str(s))


# ----------------------------------------------------------------------------- đọc thông tin video

def _ti_le(s):
    try:
        a, b = str(s or "0/1").split("/")
        return float(a) / float(b) if float(b) else 0.0
    except ValueError:
        return 0.0


def thong_tin(f, an_toan=False):
    """Một lần ffprobe, trả dict: rong, cao, fps, fps_tb, dai, co_tieng, codec, pix_fmt, so_khung, ty_le_mau,
    v (luồng hình gốc), a (luồng tiếng đầu tiên hoặc None). an_toan=True: lỗi thì trả None thay vì dừng."""
    try:
        d = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,pix_fmt,duration,"
             "sample_rate:format=duration", "-of", "json", f], stderr=subprocess.STDOUT, timeout=120))
    except Exception:
        if an_toan:
            return None
        raise
    st = d.get("streams", [])
    v = next((s for s in st if s.get("codec_type") == "video"), None)
    a = next((s for s in st if s.get("codec_type") == "audio"), None)
    if v is None:
        if an_toan:
            return None
        raise ValueError("Không có luồng hình: %s" % f)
    dai = d.get("format", {}).get("duration") or v.get("duration") or 0
    return {"rong": v.get("width"), "cao": v.get("height"), "fps": _ti_le(v.get("r_frame_rate")),
            "fps_tb": _ti_le(v.get("avg_frame_rate")), "r_frame_rate": v.get("r_frame_rate"),
            "dai": float(dai), "co_tieng": a is not None, "codec": v.get("codec_name"),
            "pix_fmt": v.get("pix_fmt"), "so_khung": int(v["nb_frames"]) if str(v.get("nb_frames", "")).isdigit() else None,
            "ty_le_mau": int(a["sample_rate"]) if a and a.get("sample_rate") else None, "v": v, "a": a}


def thoi_luong(f):
    """Thời lượng (giây), lỗi thì 0."""
    try:
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", f], text=True).strip() or 0)
    except Exception:
        return 0.0


def co_tieng(f):
    """File có luồng tiếng không."""
    try:
        return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                    "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip())
    except Exception:
        return False


def kich_thuoc(f):
    """(rộng, cao) của luồng hình đầu."""
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                 "-of", "csv=p=0", f], text=True).strip().split(",")
    return int(o[0]), int(o[1])


# ----------------------------------------------------------------------------- font và chủ đề

def file_font(ten=FONT_MAC_DINH):
    """Đường dẫn một font trong bộ đi kèm (None nếu không có)."""
    p = os.path.join(THU_MUC_FONT, ten)
    return p if os.path.isfile(p) else None


def doc_chu_de():
    """Nội dung chu_de.json ({} nếu thiếu)."""
    try:
        with open(FILE_CHU_DE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


# ----------------------------------------------------------------------------- thư mục người dùng và hồ sơ học

def thu_muc_nguoi_dung():
    """~/.hau-ky-video: nơi bộ skill giữ dữ liệu riêng của người dùng, không mất khi cập nhật bản mới."""
    return os.path.join(os.path.expanduser("~"), ".hau-ky-video")


def kho_hoc():
    """Nơi lưu những gì học được từ các dự án (skill hk-hoc-tu-gop-y). Đặt biến HKV_KHO_HOC để đổi chỗ."""
    return os.environ.get("HKV_KHO_HOC") or os.path.join(thu_muc_nguoi_dung(), "hoc")


def doc_so_thich():
    """Sở thích người dùng đã học được (dict theo mảng, vd {"phu_de": {"mau": "nay-vang"}}). Trống nếu chưa có."""
    try:
        with open(os.path.join(kho_hoc(), "so_thich.json"), encoding="utf-8") as f:
            return json.load(f).get("so_thich", {})
    except Exception:
        return {}


# ----------------------------------------------------------------------------- lời chép từng chữ

def ghi_chu_tung_tu(duong, tu):
    """Ghi lời chép từng chữ ([{"w","s","e",...}]) mỗi chữ một dòng: gọn hơn indent, vẫn là JSON chuẩn."""
    with open(duong, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in tu) + "\n]\n")


# ----------------------------------------------------------------------------- ảnh nhỏ cho Claude tự soát

RONG_ANH_NHO = 800


def ban_nho(anh, rong=RONG_ANH_NHO):
    """Tạo <tên>_nho.jpg rộng tối đa `rong` px cạnh ảnh lưới/tờ duyệt. Claude tự soát bằng bản nhỏ (ít token hơn
    khoảng 3 lần); bản lớn để người dùng xem. Trả đường dẫn bản nhỏ, hoặc None nếu không tạo được."""
    if not anh or not os.path.isfile(anh):
        return None
    ra = os.path.splitext(anh)[0] + "_nho.jpg"
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", anh, "-vf", "scale='min(%d,iw)':-2" % rong, "-q:v", "4", ra],
                       check=True, capture_output=True, timeout=60)
        return ra
    except Exception:
        return None
