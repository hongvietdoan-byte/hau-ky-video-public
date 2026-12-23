#!/usr/bin/env python3
"""Tờ phân cảnh từ công thức clip mẫu: mỗi shot một thẻ (khung hình, mốc giây, độ dài, cách vào, máy, cỡ cảnh,
vì sao cắt ở đó, vai trò trong câu chuyện). Dùng để hiểu VÌ SAO mẫu cuốn, và để brief quay/dựng theo.

  python phan_canh.py cong_thuc.json                 # tờ <ten>_phan_canh.jpg + bảng <ten>_phan_canh.md
  python phan_canh.py cong_thuc.json --tu 1 --den 12  # chỉ shot 1..12 (mẫu nhiều shot thì chia nhiều tờ)

Số đo (mốc, độ dài, zoom, rung, chớp/hoà tan) lấy từ phan_tich_mau.py. Ô chữ lấy từ shot[].phan_canh trong công thức:
co_canh (toàn, trung, cận, đặc tả...), may (đứng yên, đẩy vào, lia, cầm tay...), vi_sao_cat, vai_tro.
Ô trống: Claude xem khung từng shot trong <ten>_khung/ rồi điền vào công thức, chạy lại lệnh này.
Câu chốt cả đoạn (một hai câu, quy tắc để quay/dựng theo): giu_va_thay.vi_sao.quy_tac.
Cần Pillow.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Thiếu Pillow. Hỏi người dùng rồi cài: python -m pip install pillow")

NEN, THE, CHU, MO, NHAN = "#131518", "#1c1f24", "#ede6d6", "#8f8a80", "#f2a541"
O = (("co_canh", "Cỡ cảnh"), ("may", "Máy"), ("vi_sao_cat", "Vì sao cắt"), ("vai_tro", "Vai trò"))


def tc(t):
    return "%02d:%05.2f" % (int(t // 60), t % 60)


def bo_dong(dr, chu, ft, rong):
    tu, dong, cur = str(chu).split(), [], ""
    for w in tu:
        thu = (cur + " " + w).strip()
        if cur and dr.textlength(thu, font=ft) > rong:
            dong.append(cur); cur = w
        else:
            cur = thu
    if cur:
        dong.append(cur)
    return dong or [""]


def main():
    ap = argparse.ArgumentParser(description="Tờ phân cảnh từ cong_thuc.json")
    ap.add_argument("cong_thuc")
    ap.add_argument("--tu", type=int, default=1); ap.add_argument("--den", type=int)
    ap.add_argument("--ra")
    a = ap.parse_args()
    with open(a.cong_thuc, encoding="utf-8") as f:
        ct = json.load(f)
    shot = ct.get("shot") or []
    if not shot:
        sys.exit("Công thức không có shot nào (chạy phan_tich_mau.py trước).")
    den = a.den or min(len(shot), a.tu + 19)
    ds = [s for s in shot if a.tu <= s["so"] <= den]
    if len(shot) > 20 and not a.den:
        print("Mẫu có %d shot; tờ này vẽ shot %d..%d. Vẽ tiếp: --tu %d --den %d" % (len(shot), a.tu, den, den + 1, min(len(shot), den + 20)))
    goc = os.path.dirname(os.path.abspath(a.cong_thuc))
    km = os.path.join(goc, (ct.get("mau_sac") or {}).get("khung_mau", ""))
    chuyen = {round(x["t"], 2): x for x in (ct.get("chuyen_canh") or {}).get("chi_tiet", [])}
    ten = os.path.splitext(os.path.abspath(a.cong_thuc))[0]
    ra = a.ra or ten + "_phan_canh.jpg"
    # khổ thẻ
    cot = 3 if len(ds) > 4 else max(2, len(ds))
    TW, PAD = 420, 16
    W0, H0 = map(int, (ct.get("kt") or "1080x1920").split("x"))
    IH = int(TW * H0 / W0)
    if IH > 420:
        IH = 420
    ft_so, ft, ft_nho = C.font_pil(24, "BeVietnamPro-Bold.ttf"), C.font_pil(19, "BeVietnamPro-Regular.ttf"), C.font_pil(16, "BeVietnamPro-Regular.ttf")
    nhap = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    the = []
    for s in ds:
        pc = s.get("phan_canh") or {}
        hang = []
        for k, nhan in O:
            v = pc.get(k)
            hang.append((nhan, bo_dong(nhap, v if v else "(Claude điền)", ft, TW - 2 * PAD - 110), bool(v)))
        cao = IH + 54 + 30 + sum(len(h[1]) * 25 + 6 for h in hang) + PAD
        the.append((s, hang, cao))
    hang_cao = [max(c for _, _, c in the[i:i + cot]) for i in range(0, len(the), cot)]
    vi = ct.get("giu_va_thay", {}).get("vi_sao", {}) or {}
    quy_tac = vi.get("quy_tac") if isinstance(vi, dict) else None
    dau = 120
    cuoi = 70 if quy_tac else 20
    WW = cot * (TW + PAD) + PAD
    HH = dau + sum(h + PAD for h in hang_cao) + cuoi
    im = Image.new("RGB", (WW, HH), NEN)
    dr = ImageDraw.Draw(im)
    dr.text((PAD, 18), "Phân cảnh: %s" % ct.get("nguon_mau", ""), font=C.font_pil(32, "BeVietnamPro-Bold.ttf"), fill=CHU)
    nh = ct.get("nhip", {})
    beat = nh.get("cat_trung_beat")
    beat = "không đo được (mẫu không có tiếng)" if beat is None else "%d%%" % round(100 * beat)
    dr.text((PAD, 66), "%d shot, %ss, shot dài trung bình %ss, cắt trúng beat %s. Viền cam: shot trong 3 giây đầu (hook)." % (
        len(shot), C.fmt_so(ct.get("dai", 0), 1), C.fmt_so(nh.get("dai_tb", 0), 2), beat), font=ft, fill=MO)
    # dải tất cả shot (độ dài theo tỉ lệ)
    x, y0 = PAD, dau - 22
    tong = float(ct.get("dai") or sum(s["dai"] for s in shot))
    for s in shot:
        w = max(2, int((WW - 2 * PAD) * s["dai"] / tong))
        dr.rectangle((x, y0, x + w - 2, y0 + 10), fill=NHAN if s["bat_dau"] < 3 else ("#5a5f69" if s in ds else "#2c3038"))
        x += w
    y = dau
    for r in range(0, len(the), cot):
        for c, (s, hang, cao) in enumerate(the[r:r + cot]):
            x = PAD + c * (TW + PAD)
            hook = s["bat_dau"] < 3
            dr.rounded_rectangle((x, y, x + TW, y + hang_cao[r // cot]), 10, fill=THE, outline=NHAN if hook else None, width=3)
            f = os.path.join(km, "shot%03d.jpg" % s["so"])
            if os.path.isfile(f):
                k = Image.open(f).convert("RGB")
                k.thumbnail((TW - 2 * PAD, IH - 2 * PAD))
                im.paste(k, (x + (TW - k.width) // 2, y + PAD))
            yy = y + IH + 4
            ck = chuyen.get(round(s["bat_dau"], 2))
            vao = {"chop-trang": "chớp trắng", "chop-den": "chớp đen", "hoa-tan": "hoà tan"}.get(ck["loai"], ck["loai"]) if ck else ("mở đầu" if s["so"] == 1 else "cắt thẳng")
            dr.text((x + PAD, yy), "#%d" % s["so"], font=ft_so, fill=NHAN if hook else CHU)
            dr.text((x + PAD + 56, yy + 4), "%s đến %s  ·  %ss" % (tc(s["bat_dau"]), tc(s["bat_dau"] + s["dai"]), C.fmt_so(s["dai"], 2)), font=ft, fill=CHU)
            do = "vào: %s · zoom %s · rung %s · động %s" % (vao, s.get("zoom"), s.get("rung"), s.get("chuyen_dong"))
            dr.text((x + PAD, yy + 34), do, font=ft_nho, fill=MO)
            yy += 64
            for nhan, dong, co in hang:
                dr.text((x + PAD, yy), nhan, font=ft, fill=MO)
                for i, d in enumerate(dong):
                    dr.text((x + PAD + 110, yy + i * 25), d, font=ft, fill=CHU if co else "#5d6068")
                yy += len(dong) * 25 + 6
        y += hang_cao[r // cot] + PAD
    if quy_tac:
        dr.text((PAD, HH - 56), "Quy tắc: " + quy_tac, font=C.font_pil(22, "BeVietnamPro-Bold.ttf"), fill=NHAN)
    im.save(ra, quality=88)
    C.ban_nho(ra)
    md = [("# Phân cảnh: %s\n" % ct.get("nguon_mau", "")), "| # | Mốc | Dài | Vào | Cỡ cảnh | Máy | Vì sao cắt | Vai trò |", "|---|---|---|---|---|---|---|---|"]
    for s in ds:
        pc = s.get("phan_canh") or {}
        ck = chuyen.get(round(s["bat_dau"], 2))
        md.append("| %d | %s | %ss | %s | %s |" % (s["so"], tc(s["bat_dau"]), C.fmt_so(s["dai"], 2), ck["loai"] if ck else "cắt",
                                                  " | ".join(str(pc.get(k) or "") for k, _ in O)))
    if quy_tac:
        md.append("\nQuy tắc: " + quy_tac)
    p_md = os.path.splitext(ra)[0] + ".md"
    with open(p_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    trong = sum(1 for s in ds for k, _ in O if not (s.get("phan_canh") or {}).get(k))
    print("Tờ phân cảnh: %s (%d shot) | bảng: %s" % (ra, len(ds), p_md))
    if trong:
        print("Còn %d ô trống: Claude xem khung trong %s rồi điền shot[].phan_canh trong công thức, chạy lại lệnh này." % (trong, km))
    if not quy_tac:
        print("Thêm câu chốt cả đoạn vào giu_va_thay.vi_sao.quy_tac (một hai câu để quay/dựng theo).")


if __name__ == "__main__":
    main()
