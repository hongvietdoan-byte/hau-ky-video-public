#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đo phần bộ skill chiếm trong ngữ cảnh (context) của Claude Code, báo khi vượt ngưỡng.

  python kiem-thu/do_token.py               # bảng đo, mã thoát 1 nếu vượt ngưỡng cứng
  python kiem-thu/do_token.py --chup t.json # ghi số đo; --so t.json để so với lần trước

Đo:
  - Mô tả skill (description): Claude Code nạp mô tả của MỌI skill vào MỌI phiên, nên đây là phần đắt nhất.
  - Thân SKILL.md: nạp khi Claude dùng skill đó.
  - references/: chỉ đọc khi cần (không tính ngưỡng, chỉ liệt kê).
Lượng chữ mỗi lệnh in ra thì bộ chạy thử (chay_thu.py) đo khi chạy.
Token chỉ là ước tính (tiếng Việt có dấu khoảng 2,5 ký tự một token); ngưỡng tính theo ký tự cho dễ kiểm.
"""
import argparse, glob, json, os, re, sys

GOC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NGUONG = {
    "mo_ta_cung": 1024,      # giới hạn của định dạng skill
    "mo_ta": 350,            # mỗi skill
    "mo_ta_tong": 6000,      # cả bộ
    "than": 4000,            # thân SKILL.md mỗi skill
    "claude_md": 6000,
    "lenh_in": 2500,         # mỗi lệnh in ra (chay_thu.py dùng)
}
KY_TU_MOI_TOKEN = 2.5


def uoc_token(n):
    return int(round(n / KY_TU_MOI_TOKEN))


def do():
    kq = {"skill": {}}
    for p in sorted(glob.glob(os.path.join(GOC, "skills", "*", "SKILL.md"))):
        t = open(p, encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", t, re.S)
        dau, than = (m.group(1), m.group(2)) if m else ("", t)
        d = re.search(r"^description:\s*(.*)$", dau, re.M)
        ref = sum(os.path.getsize(f) for f in glob.glob(os.path.join(os.path.dirname(p), "references", "*")))
        kq["skill"][os.path.basename(os.path.dirname(p))] = {"mo_ta": len(d.group(1)) if d else 0, "than": len(than),
                                                            "tham_khao": ref}
    kq["tac_tu"] = {}
    for p in sorted(glob.glob(os.path.join(GOC, "agents", "*.md"))):
        d = re.search(r"^description:\s*(.*)$", open(p, encoding="utf-8").read(), re.M)
        kq["tac_tu"][os.path.basename(p)[:-3]] = len(d.group(1)) if d else 0
    kq["mo_ta_tong"] = sum(v["mo_ta"] for v in kq["skill"].values()) + sum(kq["tac_tu"].values())
    kq["than_tong"] = sum(v["than"] for v in kq["skill"].values())
    cm = os.path.join(GOC, "CLAUDE.md")
    kq["claude_md"] = len(open(cm, encoding="utf-8").read()) if os.path.exists(cm) else 0
    return kq


def kiem(kq):
    loi, luu_y = [], []
    for s, v in kq["skill"].items():
        if v["mo_ta"] > NGUONG["mo_ta_cung"]:
            loi.append("%s: mô tả %d ký tự, vượt giới hạn %d của định dạng skill" % (s, v["mo_ta"], NGUONG["mo_ta_cung"]))
        elif v["mo_ta"] > NGUONG["mo_ta"]:
            loi.append("%s: mô tả %d ký tự, ngưỡng %d" % (s, v["mo_ta"], NGUONG["mo_ta"]))
        if v["than"] > NGUONG["than"]:
            loi.append("%s: thân SKILL.md %d ký tự, ngưỡng %d (dời chi tiết sang references/)" % (s, v["than"], NGUONG["than"]))
    if kq["mo_ta_tong"] > NGUONG["mo_ta_tong"]:
        loi.append("tổng mô tả %d ký tự, ngưỡng %d" % (kq["mo_ta_tong"], NGUONG["mo_ta_tong"]))
    if kq["claude_md"] > NGUONG["claude_md"]:
        luu_y.append("CLAUDE.md %d ký tự (chỉ nạp khi mở thư mục bộ skill)" % kq["claude_md"])
    return loi, luu_y


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chup")
    ap.add_argument("--so")
    ap.add_argument("--im", action="store_true", help="chỉ in dòng tổng và lỗi")
    a = ap.parse_args()
    kq = do()
    if not a.im:
        print("%-22s %7s %7s %9s" % ("skill", "mô tả", "thân", "tham khảo"))
        for s, v in sorted(kq["skill"].items(), key=lambda x: -x[1]["than"]):
            print("%-22s %7d %7d %9d" % (s, v["mo_ta"], v["than"], v["tham_khao"]))
    print("Luôn nạp mỗi phiên: mô tả skill và %d tác tử phụ %d ký tự (~%d token). Thân SKILL.md cả bộ: %d ký tự (~%d token), mỗi skill nạp khi dùng."
          % (len(kq["tac_tu"]), kq["mo_ta_tong"], uoc_token(kq["mo_ta_tong"]), kq["than_tong"], uoc_token(kq["than_tong"])))
    if a.so:
        cu = json.load(open(a.so, encoding="utf-8"))
        print("So với %s: mô tả %d -> %d, thân %d -> %d" % (a.so, cu["mo_ta_tong"], kq["mo_ta_tong"], cu["than_tong"],
                                                          kq["than_tong"]))
    if a.chup:
        json.dump(kq, open(a.chup, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    loi, luu_y = kiem(kq)
    for x in loi:
        print("VƯỢT ", x)
    for x in luu_y:
        print("LƯU Ý", x)
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
