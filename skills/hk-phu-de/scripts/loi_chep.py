#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""loi_chep.py: xem và sửa lời chép từng chữ (<video>_chu.json) mà không phải mở cả file.

File _chu.json có mốc từng chữ nên rất dài (video nói 10 phút khoảng 1.500 chữ). Claude đọc theo câu và sửa theo dòng:
  python loi_chep.py van video_chu.json                    # mỗi câu một dòng: số, mốc, lời
  python loi_chep.py van video_chu.json --tu 40 --den 80    # chỉ câu 40 đến 80
  python loi_chep.py van video_chu.json --tim "mùa giải"   # chỉ câu có cụm này
  python loi_chep.py sua video_chu.json --dong 12 "Chào mừng tới mùa giải mới"
  python loi_chep.py sua video_chu.json --thay "the gioi mo=>Thế Giới Mở" --thay "mua giai=>Mùa Giải"
Mốc giữ nguyên khi số chữ không đổi; đổi số chữ thì chia lại mốc trong khoảng của câu hoặc cụm theo độ dài chữ.
Dùng được cho _chu.json của hk-phu-de, hk-lam-gon-loi-noi, hk-cat-clip-ngan. Chỉ dùng thư viện chuẩn.
"""
import argparse, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

HET_CAU = ".?!…"
NGHI_CAU = 0.8      # giây lặng thì coi như hết câu
TOI_DA_TU = 25      # câu quá dài thì cắt
IN_TOI_DA = 60      # số câu in mặc định


def doc(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def chia_cau(tu):
    """Danh sách (đầu, cuối) chỉ số chữ của từng câu."""
    cau, a = [], 0
    for i, x in enumerate(tu):
        het = x["w"][-1:] in HET_CAU or i == len(tu) - 1 or i - a + 1 >= TOI_DA_TU \
            or (i + 1 < len(tu) and tu[i + 1]["s"] - x["e"] > NGHI_CAU)
        if het:
            cau.append((a, i + 1))
            a = i + 1
    return cau


def tg(t):
    return "%02d:%04.1f" % (int(t // 60), t % 60)


def chuan(w):
    return re.sub(r"[^\w]+", "", unicodedata.normalize("NFC", w).lower())


def chia_moc(s, e, chu):
    """Chia [s, e] cho các chữ mới theo độ dài."""
    dai = [max(1, len(c)) for c in chu]
    tong = float(sum(dai))
    out, t = [], s
    for c, d in zip(chu, dai):
        t2 = t + (e - s) * d / tong
        out.append({"w": c, "s": round(t, 3), "e": round(t2, 3)})
        t = t2
    return out


def thay_doan(tu, a, b, chu_moi):
    """Thay tu[a:b] bằng các chữ trong chu_moi, giữ mốc nếu cùng số chữ."""
    if len(chu_moi) == b - a:
        moi = [dict(tu[a + k], w=c) for k, c in enumerate(chu_moi)]
    else:
        moi = chia_moc(tu[a]["s"], tu[b - 1]["e"], chu_moi)
    return tu[:a] + moi + tu[b:]


def lenh_van(g):
    tu = doc(g.file)
    cau = chia_cau(tu)
    chon = list(enumerate(cau, 1))
    if g.tim:
        k = [chuan(x) for x in g.tim.split()]
        chon = [(n, (a, b)) for n, (a, b) in chon
                if any([chuan(tu[j + q]["w"]) for q in range(len(k))] == k for j in range(a, b - len(k) + 1))]
    if g.tu or g.den:
        chon = [(n, c) for n, c in chon if (g.tu or 1) <= n <= (g.den or 10 ** 9)]
    print("%d chữ, %d câu%s" % (len(tu), len(cau), (", %d câu khớp" % len(chon)) if (g.tim or g.tu or g.den) else ""))
    het = len(chon) > IN_TOI_DA and not (g.tu or g.den or g.het)
    for n, (a, b) in chon[:IN_TOI_DA] if het else chon:
        print("%d [%s] %s" % (n, tg(tu[a]["s"]), " ".join(x["w"] for x in tu[a:b])))
    if het:
        print("... còn %d câu: dùng --tu %d để xem tiếp (hoặc --het)" % (len(chon) - IN_TOI_DA, chon[IN_TOI_DA][0]))


def lenh_sua(g):
    tu = doc(g.file)
    doi = 0
    if g.dong is not None:
        cau = chia_cau(tu)
        if not 1 <= g.dong <= len(cau):
            sys.exit("Không có câu %d (có %d câu)." % (g.dong, len(cau)))
        a, b = cau[g.dong - 1]
        cu = " ".join(x["w"] for x in tu[a:b])
        tu = thay_doan(tu, a, b, g.cau.split())
        print("Câu %d: %s\n    -> %s" % (g.dong, cu, g.cau))
        doi += 1
    for cap in g.thay or []:
        if "=>" not in cap:
            sys.exit('--thay cần dạng "sai=>đúng"')
        sai, dung = [x.strip() for x in cap.split("=>", 1)]
        k, moi = [chuan(x) for x in sai.split()], dung.split()
        n, i = 0, 0
        while i <= len(tu) - len(k):
            if [chuan(tu[i + q]["w"]) for q in range(len(k))] == k:
                cuoi = re.search(r"[^\w]+$", tu[i + len(k) - 1]["w"])  # giữ dấu câu cuối cụm
                chu = list(moi)
                if cuoi and not chu[-1].endswith(cuoi.group(0)):
                    chu[-1] += cuoi.group(0)
                tu = thay_doan(tu, i, i + len(k), chu)
                i += len(chu)
                n += 1
            else:
                i += 1
        print('Thay "%s" -> "%s": %d chỗ' % (sai, dung, n))
        doi += n
    if not doi:
        print("Không có gì đổi.")
        return
    C.ghi_chu_tung_tu(g.file, tu)
    print("Đã lưu", g.file)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lenh", required=True)
    x = sub.add_parser("van")
    x.add_argument("file")
    x.add_argument("--tu", type=int)
    x.add_argument("--den", type=int)
    x.add_argument("--tim")
    x.add_argument("--het", action="store_true", help="in hết, không giới hạn %d câu" % IN_TOI_DA)
    x = sub.add_parser("sua")
    x.add_argument("file")
    x.add_argument("cau", nargs="?", help="câu đúng (với --dong)")
    x.add_argument("--dong", type=int)
    x.add_argument("--thay", action="append", help='"sai=>đúng", lặp được')
    g = ap.parse_args()
    if g.lenh == "sua" and g.dong is not None and not g.cau:
        sys.exit("--dong cần câu đúng.")
    {"van": lenh_van, "sua": lenh_sua}[g.lenh](g)


if __name__ == "__main__":
    main()
