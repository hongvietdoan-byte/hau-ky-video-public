#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""So bản đồ bộ skill (BAN-DO.json) với code thật, chỉ ra mắt xích yếu, và viết lại BAN-DO.md.

  python kiem-thu/kiem_ban_do.py            # kiểm: mã thoát 1 nếu bản đồ lệch code
  python kiem-thu/kiem_ban_do.py --viet     # kiểm rồi viết lại BAN-DO.md (bảng mảng, sơ đồ, điểm yếu)

Kiểm:
  - mọi thư mục trong skills/ có trong bản đồ và ngược lại; mỗi skill thuộc đúng một mảng
  - mỗi skill (trừ hk-chung) có SKILL.md
  - code gọi sang skill nào (đường dẫn tới thư mục skill khác) thì bản đồ phải khai trong "goi"
Điểm yếu (chỉ báo, không lỗi): skill được nhiều skill khác gọi, file code quá dài, skill chưa có trong bộ chạy thử,
skill chưa dùng thư viện chung hk-chung.
Chỉ dùng thư viện chuẩn của Python.
"""
import argparse, ast, json, os, re, sys

GOC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SKILLS = os.path.join(GOC, "skills")
DAI_QUA = 900  # dòng


def cac_skill():
    return sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)) and not d.startswith((".", "_")))


def file_py(s):
    for r, _, fs in os.walk(os.path.join(SKILLS, s)):
        if "node_modules" in r or "__pycache__" in r:
            continue
        for f in sorted(fs):
            if f.endswith(".py"):
                yield os.path.join(r, f)


def goi_that(s, ds):
    """Skill khác mà code của s trỏ tới bằng đường dẫn (os.path.join(..., "hk-x", ...) hoặc chuỗi "hk-x/...")."""
    out = set()
    for p in file_py(s):
        try:
            cay = ast.parse(open(p, encoding="utf-8").read())
        except SyntaxError as e:
            raise SystemExit("Lỗi cú pháp %s: %s" % (p, e))
        for n in ast.walk(cay):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "join":
                for a in n.args:
                    if isinstance(a, ast.Constant) and a.value in ds:
                        out.add(a.value)
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                for m in re.finditer(r"(hk-[a-z-]+)[/\\]", n.value):
                    if m.group(1) in ds:
                        out.add(m.group(1))
    out.discard(s)
    return out


def nhac_trong_skill_md(s, ds):
    p = os.path.join(SKILLS, s, "SKILL.md")
    if not os.path.exists(p):
        return set()
    t = open(p, encoding="utf-8").read()
    return {o for o in ds if o != s and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(o), t)}


def dong_code(s):
    return {os.path.relpath(p, SKILLS): sum(1 for _ in open(p, encoding="utf-8")) for p in file_py(s)}


def co_thu(ds):
    """Script nào được bộ chạy thử gọi (tim("x.py")) -> skill nào có chạy thử."""
    p = os.path.join(GOC, "kiem-thu", "chay_thu.py")
    if not os.path.exists(p):
        return set()
    ten = set(re.findall(r'tim\("([\w.]+\.py)"\)', open(p, encoding="utf-8").read()))
    return {s for s in ds if any(os.path.basename(f) in ten for f in file_py(s))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--viet", action="store_true", help="viết lại BAN-DO.md")
    a = ap.parse_args()
    bd = json.load(open(os.path.join(GOC, "BAN-DO.json"), encoding="utf-8"))
    ds = cac_skill()
    loi, canh_bao = [], []
    thuoc = {}
    for m, v in bd["mang"].items():
        for s in v["skill"]:
            if s in thuoc:
                loi.append("%s nằm ở cả mảng %s và %s" % (s, thuoc[s], m))
            thuoc[s] = m
    for s in ds:
        if s not in bd["skill"]:
            loi.append("thư mục skills/%s chưa có trong bản đồ (mục skill)" % s)
        if s not in thuoc:
            loi.append("skills/%s chưa thuộc mảng nào" % s)
        if s != "hk-chung" and not os.path.exists(os.path.join(SKILLS, s, "SKILL.md")):
            loi.append("skills/%s thiếu SKILL.md" % s)
    for s in list(bd["skill"]) + list(thuoc):
        if s not in ds:
            loi.append("bản đồ có %s nhưng không thấy thư mục skills/%s" % (s, s))
    goi = {}
    for s in ds:
        that = goi_that(s, ds)
        goi[s] = that
        khai = set(bd["skill"].get(s, {}).get("goi", []))
        for x in sorted(that - khai):
            loi.append("%s gọi code của %s nhưng bản đồ chưa khai (thêm vào \"goi\")" % (s, x))
        for x in sorted(khai - that):
            canh_bao.append("%s khai gọi %s nhưng code không thấy gọi (bỏ khỏi \"goi\" nếu đã thôi dùng)" % (s, x))
    bi_goi = {s: sorted(o for o in ds if s in goi[o]) for s in ds}
    thu = co_thu(ds)
    yeu = []
    for s in ds:
        n = len([o for o in bi_goi[s]])
        if s != "hk-chung" and n >= 2:
            yeu.append("%s được %d skill khác gọi code: sửa skill này phải chạy thử cả %s" % (s, n, ", ".join(bi_goi[s])))
        for f, d in dong_code(s).items():
            if d > DAI_QUA:
                yeu.append("%s dài %d dòng, nên tách nhỏ" % (f, d))
        if s != "hk-chung" and any(True for _ in file_py(s)) and s not in thu:
            yeu.append("%s chưa có trong bộ chạy thử (kiem-thu/chay_thu.py)" % s)
        if s not in ("hk-chung", "hk-moi-truong") and any(True for _ in file_py(s)) and "hk-chung" not in goi[s]:
            yeu.append("%s chưa dùng thư viện chung hk-chung" % s)
    for x in loi:
        print("LỖI   ", x)
    for x in canh_bao:
        print("LƯU Ý ", x)
    print("Bản đồ: %d skill (cùng thư viện chung hk-chung), %d mảng, %s." % (len([s for s in ds if s != "hk-chung"]), len(bd["mang"]), "KHỚP code" if not loi else "%d chỗ lệch" % len(loi)))
    if yeu:
        print("Mắt xích cần để ý:")
        for x in yeu:
            print("  -", x)
    if a.viet:
        viet_md(bd, ds, goi, bi_goi, thu, yeu)
    sys.exit(1 if loi else 0)


def viet_md(bd, ds, goi, bi_goi, thu, yeu):
    L = ["# Bản đồ bộ skill hau-ky-video", "",
         "File này do `python kiem-thu/kiem_ban_do.py --viet` viết từ `BAN-DO.json` và code thật; sửa `BAN-DO.json` rồi chạy lại, "
         "đừng sửa tay file này.", "",
         "Muốn update một mảng: đọc mục của mảng đó dưới đây (skill, việc chờ, ai gọi ai), sửa, rồi chạy "
         "`python kiem-thu/chay_thu.py --mang <số>` và `python kiem-thu/kiem_ban_do.py`.", "",
         "## 9 mảng", "", "| Mảng | Skill | Việc |", "|---|---|---|"]
    for m, v in bd["mang"].items():
        L.append("| %s. %s | %s | %s |" % (m, v["ten"], ", ".join("`%s`" % s for s in v["skill"]), v["viec"]))
    L += ["", "## Ai gọi code của ai", "", "Mũi tên A --> B: code của A gọi code của B (sửa B thì chạy thử cả A). "
          "Gần như mọi skill gọi thư viện chung `hk-chung`, nên sơ đồ chỉ vẽ các đường còn lại.", "", "```mermaid", "flowchart LR"]
    for m, v in bd["mang"].items():
        L.append('  subgraph M%s["%s. %s"]' % (m, m, v["ten"]))
        for s in v["skill"]:
            L.append('    %s["%s"]' % (s.replace("-", "_"), s))
        L.append("  end")
    for s in ds:
        for o in sorted(goi[s]):
            if o != "hk-chung":
                L.append("  %s --> %s" % (s.replace("-", "_"), o.replace("-", "_")))
    L += ["```", "", "## Định dạng file dùng chung", ""]
    for k, v in bd.get("dinh_dang", {}).items():
        dung = [s for s in ds if k in bd["skill"].get(s, {}).get("dinh_dang", [])]
        L.append("- **%s:** %s. Skill dùng: %s." % (k, v, ", ".join(dung) or "chưa khai"))
    L += ["", "## Từng mảng: skill và việc còn chờ", ""]
    for m, v in bd["mang"].items():
        L += ["### %s. %s" % (m, v["ten"]), ""]
        for s in v["skill"]:
            info = bd["skill"].get(s, {})
            n_dong = sum(dong_code(s).values())
            L.append("- `%s`: %s. Code %d dòng%s%s." % (
                s, info.get("viec", ""), n_dong, "; có chạy thử" if s in thu else ("" if s == "hk-chung" else "; chưa có chạy thử"),
                ("; được gọi bởi " + ", ".join(bi_goi[s])) if bi_goi[s] and s != "hk-chung" else ""))
        if v.get("cho"):
            L += ["", "Việc chờ:"] + ["- [ ] %s" % c for c in v["cho"]]
        L.append("")
    L += ["## Mắt xích cần để ý", ""] + (["- %s" % y for y in yeu] or ["- Không có."]) + [""]
    with open(os.path.join(GOC, "BAN-DO.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("Đã viết BAN-DO.md")


if __name__ == "__main__":
    main()
