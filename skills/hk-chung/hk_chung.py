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

PHIEN_BAN_THU_VIEN = 2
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


def chay_ra(lenh, cwd=None, cat=2500):
    """Chạy lệnh, giữ lại đầu ra; lỗi thì dừng kèm phần cuối thông báo lỗi (dễ đọc hơn traceback)."""
    r = subprocess.run(lenh, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit("Lỗi khi chạy %s:\n%s\n%s" % (os.path.basename(str(lenh[0])), " ".join(map(str, lenh))[:600],
                                                  r.stderr[-cat:]))
    return r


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


def goc_xoay(v):
    """Góc xoay ghi trong luồng hình (side_data rotation hoặc tag rotate), 0 nếu không có."""
    xoay = 0
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd:
            try:
                xoay = int(float(sd["rotation"]))
            except (TypeError, ValueError):
                pass
    try:
        xoay = int(float((v.get("tags") or {}).get("rotate", xoay) or xoay))
    except (TypeError, ValueError):
        pass
    return xoay


def thong_tin(f, an_toan=False):
    """Một lần ffprobe, trả dict: rong, cao, fps, fps_tb, dai, co_tieng, codec, pix_fmt, so_khung, ty_le_mau,
    v (luồng hình gốc), a (luồng tiếng đầu tiên hoặc None). an_toan=True: lỗi thì trả None thay vì dừng."""
    try:
        d = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,pix_fmt,duration,"
             "sample_rate:stream_tags=rotate:stream_side_data=rotation:format=duration", "-of", "json", f], stderr=subprocess.STDOUT, timeout=120))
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
    xoay = goc_xoay(v)
    rong, cao = v.get("width"), v.get("height")
    if abs(xoay) % 180 == 90:  # video điện thoại quay dọc ghi xoay 90: ffmpeg tự xoay khi giải mã
        rong, cao = cao, rong
    return {"rong": rong, "cao": cao, "xoay": xoay, "fps": _ti_le(v.get("r_frame_rate")),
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


CHU_DE_MAC_DINH = "toi-hien-dai"


def doc_chu_de(bat_buoc=False):
    """Nội dung chu_de.json ({} nếu thiếu; bat_buoc=True thì dừng với lời nhắn cài lại)."""
    try:
        with open(FILE_CHU_DE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        if bat_buoc:
            sys.exit("Không thấy hk-chung/assets/thiet_ke/chu_de.json (bộ skill cài thiếu, cài lại bản đầy đủ).")
        return {}


def chu_de(ten_cd, goc=".", ds=None):
    """Một chủ đề, nhận cả 3 dạng: tên có sẵn, đường dẫn file .json (từ hk-thiet-ke bang-mau), hoặc dict.
    Chủ đề riêng ghép lên chủ đề nó dựa vào (mặc định toi-hien-dai) nên chỉ cần ghi phần muốn đổi.
    None nếu ten_cd rỗng; ValueError nếu tên không có. Mọi skill đọc chủ đề qua hàm này (motion, mẫu web, thiết kế)."""
    if not ten_cd:
        return None
    ds = ds if ds is not None else doc_chu_de().get("chu_de", {})
    if isinstance(ten_cd, str) and ten_cd.lower().endswith(".json"):
        p = ten_cd if os.path.isabs(ten_cd) else os.path.join(goc, ten_cd)
        with open(p, encoding="utf-8") as f:
            ten_cd = json.load(f)
        if isinstance(ten_cd, dict) and "chu_de" in ten_cd and isinstance(ten_cd["chu_de"], dict) and "nen" not in ten_cd:
            ten_cd = ten_cd["chu_de"]  # file brand.json hay file có mục chu_de
    if isinstance(ten_cd, dict):
        goc_cd = json.loads(json.dumps(ds.get(ten_cd.get("dua_tren", CHU_DE_MAC_DINH)) or {}))
        for k, v in ten_cd.items():
            if isinstance(v, dict) and isinstance(goc_cd.get(k), dict):
                goc_cd[k].update(v)
            else:
                goc_cd[k] = v
        return goc_cd
    if ten_cd not in ds and ds:
        raise ValueError("Chủ đề '%s' không có. Có: %s" % (ten_cd, ", ".join(ds)))
    return ds.get(ten_cd)


def fmt_so(v, so_le=0):
    """Số kiểu Việt Nam: 12.500 và 12,5."""
    s = "{:,.{n}f}".format(float(v), n=max(0, int(so_le)))
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def font_pil(co, ten=FONT_MAC_DINH):
    """Font PIL cỡ `co` từ bộ font đi kèm; thiếu thì font mặc định của PIL."""
    from PIL import ImageFont
    p = file_font(ten) or file_font()
    if p:
        return ImageFont.truetype(p, co)
    try:
        return ImageFont.load_default(co)
    except TypeError:
        return ImageFont.load_default()


# ----------------------------------------------------------------------------- thư mục người dùng và hồ sơ học

def thu_muc_nguoi_dung():
    """~/.hau-ky-video: nơi bộ skill giữ dữ liệu riêng của người dùng, không mất khi cập nhật bản mới."""
    return os.path.join(os.path.expanduser("~"), ".hau-ky-video")


def kho_hoc():
    """Nơi lưu những gì học được từ các dự án (skill hk-hoc-tu-gop-y). Đặt biến HKV_KHO_HOC để đổi chỗ."""
    return os.environ.get("HKV_KHO_HOC") or os.path.join(thu_muc_nguoi_dung(), "hoc")


# ----------------------------------------------------------------------------- brand.json của dự án

def tim_brand(*cho, len_toi_da=3):
    """Tìm brand.json cho các file/thư mục đang làm: thư mục của nó rồi lên tối đa 3 cấp (gốc dự án).
    Đặt HKV_KHONG_BRAND=1 để tắt. Trả đường dẫn hoặc None."""
    if os.environ.get("HKV_KHONG_BRAND"):
        return None
    for c in cho:
        if not c:
            continue
        d = os.path.abspath(c)
        if not os.path.isdir(d):
            d = os.path.dirname(d)
        for _ in range(len_toi_da + 1):
            p = os.path.join(d, "brand.json")
            if os.path.isfile(p):
                return p
            cha = os.path.dirname(d)
            if cha == d:
                break
            d = cha
    return None


def doc_brand(p):
    """Nội dung brand.json ({} nếu không có hay lỗi cú pháp: báo một dòng rồi chạy như không có)."""
    if not p:
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception as e:
        print("!! brand.json lỗi, bỏ qua: %s (%s)" % (p, e))
        return {}


def lay(d, khoa, mac_dinh=None):
    """Lấy d["a"]["b"] bằng khoá "a.b"; thiếu thì mac_dinh."""
    for k in khoa.split("."):
        if not isinstance(d, dict) or k not in d:
            return mac_dinh
        d = d[k]
    return d


def brand_cho(*cho, muc=None, file=None):
    """(đường dẫn, dict) brand.json dùng cho lần chạy này: file ghi rõ (--kieu) hoặc tự tìm cạnh file đang làm.
    muc="phu_de" thì trả riêng mục đó (nhận cả file chỉ chứa mục đó). In một dòng để biết đã dùng file nào."""
    p = file or tim_brand(*cho)
    d = doc_brand(p)
    if muc and d:
        d = d.get(muc, d if file else {})  # file ghi rõ (--kieu) có thể chỉ chứa riêng mục đó
    if not isinstance(d, dict):
        d = {}
    if p and d and not file:
        print("Dùng brand.json: %s%s" % (p, (" (mục %s)" % muc) if muc else ""))
    return p, d


def chu_de_theo_brand(cd, brand, p_brand=None):
    """Đè màu và font của brand.json lên một chủ đề (không đổi chủ đề gốc): mau.chinh -> màu nhấn chính,
    mau.nhan -> màu nhấn phụ, mau.chu -> màu chữ, font.tieu_de/noi_dung/so -> font theo vai trò.
    Trả (chủ đề mới, danh sách mục đã đè). Màu/font ghi riêng trong từng lớp vẫn thắng."""
    if not cd or not brand:
        return cd, []
    cd = json.loads(json.dumps(cd))
    da = []
    mau = brand.get("mau") or {}
    cd.setdefault("mau", {})
    for kb, kc in (("chinh", "nhan"), ("nhan", "nhan_2"), ("chu", "chu")):
        if isinstance(mau.get(kb), str) and mau[kb].startswith("#"):
            cd["mau"][kc] = mau[kb]
            da.append("mau." + kb)
    bd = [mau[k] for k in ("chinh", "nhan") if isinstance(mau.get(k), str) and mau[k].startswith("#")]
    if bd and isinstance(cd.get("bieu_do"), list):
        cd["bieu_do"] = bd + [x for x in cd["bieu_do"] if x not in bd]
    goc = os.path.dirname(os.path.abspath(p_brand)) if p_brand else "."
    font = brand.get("font") or {}
    cd.setdefault("font", {})
    for vai in ("tieu_de", "noi_dung", "so"):
        f = font.get(vai)
        if isinstance(f, str) and f.strip() and not f.startswith("Duong/den"):
            if f.lower().endswith((".ttf", ".otf")) and not os.path.isabs(f):
                f = os.path.join(goc, f)
            cd["font"][vai] = f
            da.append("font." + vai)
    return cd, da


# ----------------------------------------------------------------------------- ghi file, đo âm

def ghi_json(p, d, thut=1):
    """Ghi JSON an toàn: ghi ra file tạm rồi thay, mất điện giữa chừng không hỏng file cũ."""
    tam = p + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=thut)
    os.replace(tam, p)


def do_lufs(f):
    """Độ lớn tích hợp (LUFS) của tiếng trong file, None nếu không đo được."""
    import re
    p = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", f, "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p)
    return float(m[-1]) if m else None


def do_loudnorm(f, lufs=-14.0, tp=-1.0, lra=11.0):
    """Lượt đo của loudnorm hai lượt: trả chuỗi bộ lọc lượt hai (tuyến tính, đúng mức hơn một lượt)."""
    import re
    p = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", f, "-vn", "-af",
                        "loudnorm=I=%s:TP=%s:LRA=%s:print_format=json" % (lufs, tp, lra), "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p)
    if not m:
        return "loudnorm=I=%s:TP=%s:LRA=%s" % (lufs, tp, lra)
    j = json.loads(m.group(0))
    if j.get("input_i") in ("-inf", None) or float(j["input_i"]) < -70:
        return None  # tiếng câm
    return ("loudnorm=I=%s:TP=%s:LRA=%s:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:"
            "offset=%s:linear=true" % (lufs, tp, lra, j["input_i"], j["input_tp"], j["input_lra"],
                                       j["input_thresh"], j["target_offset"]))


# ----------------------------------------------------------------------------- chép lời

def mo_whisper(model="small"):
    """Mở mô hình faster-whisper; thiếu gói hay không tải được mô hình (lần đầu cần mạng) thì dừng với lời nhắn rõ."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Chưa có faster-whisper. Cài (sau khi người dùng đồng ý): python -m pip install faster-whisper")
    try:
        return WhisperModel(model, device="auto", compute_type="int8")
    except Exception as e:
        sys.exit("Không mở được mô hình Whisper '%s': %s\nLần đầu dùng, faster-whisper tải mô hình từ Hugging Face "
                 "(cần mạng, khoảng 0,5 GB với small). Máy không vào được mạng đó thì chép mô hình vào thư mục "
                 "~/.cache/huggingface từ máy khác, hoặc đặt HF_ENDPOINT tới bản sao nội bộ." % (model, str(e)[:200]))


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


# ----------------------------------------------------------------------------- dòng thời gian (canh.json, ds.json)

def chuyen_canh_motion(c):
    """(kiểu, độ dài) của chuyển cảnh VÀO một cảnh motion, như máy dựng hk-motion hiểu."""
    cc = c.get("chuyen_canh") or {}
    cc = cc if isinstance(cc, dict) else {"kieu": cc}
    k = cc.get("kieu", "cat")
    return k, (0.0 if k == "cat" else float(cc.get("dai", 0.45)))


def tl_motion(ds):
    """Mốc bắt đầu mỗi cảnh motion và tổng thời lượng (cảnh sau chồng lên cảnh trước đúng bằng chuyển cảnh)."""
    t, bd = 0.0, []
    for i, c in enumerate(ds):
        d = chuyen_canh_motion(c)[1] if i > 0 else 0.0
        b = max(t - d, 0.0)
        bd.append(b)
        t = b + float(c.get("dai", 3))
    return bd, t


def chuyen_cat(d):
    """(kiểu, độ dài) của chuyển cảnh VÀO một đoạn của danh sách cắt hk-cat-ghep."""
    k = d.get("chuyen", "cat")
    return k, (0.0 if k == "cat" else float(d.get("dai_chuyen", 0.3)))


def dai_cat(d):
    return (float(d["ra"]) - float(d["vao"])) / float(d.get("toc", 1.0))


def tl_cat(ds):
    """Mốc bắt đầu mỗi đoạn của danh sách cắt và tổng thời lượng."""
    t, bd = 0.0, []
    for i, d in enumerate(ds):
        o = chuyen_cat(d)[1] if i > 0 else 0.0
        b = max(t - o, 0.0)
        bd.append(b)
        t = b + dai_cat(d)
    return bd, t


def cac_cho_chuyen(spec):
    """Danh sách chỗ chuyển của một canh.json hoặc ds.json: (số thứ tự cảnh vào, giây bắt đầu, độ dài, kiểu)."""
    if "canh" in spec:
        ds, bd = spec["canh"], tl_motion(spec["canh"])[0]
        kd = [chuyen_canh_motion(c) for c in ds]
    else:
        ds, bd = spec["doan"], tl_cat(spec["doan"])[0]
        kd = [chuyen_cat(c) for c in ds]
    return [(i + 1, bd[i], kd[i][1], kd[i][0]) for i in range(1, len(ds))]
