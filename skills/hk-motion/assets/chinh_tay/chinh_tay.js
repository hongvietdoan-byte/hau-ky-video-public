// Trang chỉnh tay cho canh.json của hk-motion. Mã tự viết, không dùng thư viện ngoài.
// Dữ liệu sửa nằm ở `spec` (đúng định dạng canh.json); máy chủ trên máy này vẽ khung xem trước và ghi file khi Lưu.
"use strict";
const MA = new URLSearchParams(location.search).get("k") || "";
const VI_TRI_SAN = { tren: [0.5, 0.2], giua: [0.5, 0.5], duoi: [0.5, 0.72], "duoi-cung": [0.5, 0.82] };
const $ = (id) => document.getElementById(id);
const S = { tt: null, spec: null, canh: 0, lop: -1, t: 0, phat: false, lich_su: [], lam_lai: [], da_luu: true, ve: 0, cho_anh: false };

function api(duong, du) {
  const url = duong + (duong.includes("?") ? "&" : "?") + "k=" + encodeURIComponent(MA);
  const tuy = du === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(du) };
  return fetch(url, tuy).then(async (r) => {
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.loi || ("lỗi " + r.status));
    return j;
  });
}
function bao(chu, loi) {
  const b = $("bao"); b.textContent = chu; b.className = "bao hien" + (loi ? " loi" : "");
  clearTimeout(bao._t); bao._t = setTimeout(() => (b.className = "bao"), loi ? 7000 : 3500);
}
function gio(t) { const m = Math.floor(t / 60), s = t - m * 60; return String(m).padStart(2, "0") + ":" + s.toFixed(2).padStart(5, "0"); }
function sao(x) { return JSON.parse(JSON.stringify(x)); }
function canhHienTai() { return S.spec.canh[S.canh]; }
function lopHienTai() { const c = canhHienTai(); return S.lop >= 0 ? (c.lop || [])[S.lop] : null; }
function tenLop(L, j) {
  const chu = L.noi_dung || L.tieu_de || L.ten_nguoi || L.so || L.khoi || (L.file || "").split("/").pop() || L.loai;
  return (L.ten || String(chu)).replace(/\n/g, " ") || ("lớp " + (j + 1));
}
function viTri(L) {
  const W = S.tt.W, H = S.tt.H, v = L.vi_tri;
  if (typeof v === "string" && VI_TRI_SAN[v]) return [VI_TRI_SAN[v][0] * W, VI_TRI_SAN[v][1] * H];
  if (Array.isArray(v) && v.length === 2) return v;
  return [L.x !== undefined ? L.x : W / 2, L.y !== undefined ? L.y : H / 2];
}

// ---------------------------------------------------------------- sửa và lịch sử
function sua(ham, gop) {
  // gop: gộp các thay đổi liên tiếp cùng loại (kéo, gõ) thành một bước hoàn tác
  if (!(gop && S.lich_su.length && S.lich_su[S.lich_su.length - 1].gop === gop)) {
    S.lich_su.push({ spec: sao(S.spec), gop: gop || null });
    if (S.lich_su.length > 200) S.lich_su.shift();
  }
  S.lam_lai = [];
  ham(S.spec);
  S.da_luu = false;
  veLai();
  guiNhap();
}
function hoanTac() {
  if (!S.lich_su.length) return;
  S.lam_lai.push(sao(S.spec)); S.spec = S.lich_su.pop().spec; S.da_luu = false; chinhChon(); veLai(); guiNhap();
}
function lamLai() {
  if (!S.lam_lai.length) return;
  S.lich_su.push({ spec: sao(S.spec), gop: null }); S.spec = S.lam_lai.pop(); S.da_luu = false; chinhChon(); veLai(); guiNhap();
}
function chinhChon() {
  S.canh = Math.min(S.canh, S.spec.canh.length - 1);
  const n = (canhHienTai().lop || []).length;
  if (S.lop >= n) S.lop = n - 1;
}
let hen = null;
function guiNhap() {
  clearTimeout(hen);
  hen = setTimeout(() => {
    api("/api/nhap", { spec: S.spec }).then((j) => { S.tt = j.thong_tin; S.tt.spec = undefined; veDongTg(); taiKhung(); trangThai(); })
      .catch((e) => { bao("Máy dựng chưa đọc được bản sửa: " + e.message, true); trangThai(true); });
  }, 220);
}
function trangThai(loi) {
  const e = $("trang-thai");
  e.className = "trang-thai" + (loi ? " loi" : S.da_luu ? "" : " chua");
  e.textContent = loi ? "Bản sửa có lỗi" : S.da_luu ? "Đã lưu (Claude đọc được)" : "Chưa lưu";
  $("nut-hoan-tac").disabled = !S.lich_su.length; $("nut-lam-lai").disabled = !S.lam_lai.length;
}

// ---------------------------------------------------------------- khung xem trước
function taiKhung() {
  if (S.cho_anh) { S.can_tai_lai = true; return; }
  S.cho_anh = true;
  const rong = Math.min(1280, Math.max(360, Math.round($("khung").clientWidth * (window.devicePixelRatio || 1))));
  $("anh").src = "/api/khung?t=" + S.t.toFixed(3) + "&rong=" + rong + "&v=" + (++S.ve) + "&k=" + encodeURIComponent(MA);
}
function anhXong() {
  S.cho_anh = false;
  if (S.can_tai_lai) { S.can_tai_lai = false; taiKhung(); return; }
  if (S.phat) {
    const buoc = 1 / 8;
    S.t += buoc;
    if (S.t >= S.tt.tong) { S.t = 0; datPhat(false); }
    capNhatThoiGian(true); taiKhung();
  }
}
function datPhat(b) { S.phat = b; $("nut-phat").textContent = b ? "Dừng" : "Phát"; if (b) taiKhung(); }
function canhTai(t) {
  let k = 0;
  S.tt.canh.forEach((c, i) => { if (c.bd <= t + 1e-6) k = i; });
  return k;
}
function capNhatThoiGian(khongTai) {
  $("gio").textContent = gio(S.t) + " / " + gio(S.tt.tong);
  const k = canhTai(S.t);
  if (k !== S.canh) { S.canh = k; S.lop = -1; veDanhSach(); veThuocTinh(); veDongTg(); }
  veCham(); viTriDauPhat();
  if (!khongTai) taiKhung();
}
function coKhung() {
  const ngoai = $("khung-ngoai"), W = S.tt.W, H = S.tt.H;
  const s = Math.min(ngoai.clientWidth / W, ngoai.clientHeight / H);
  $("khung").style.width = Math.floor(W * s) + "px"; $("khung").style.height = Math.floor(H * s) + "px";
  veCham();
}

// ---------------------------------------------------------------- chấm kéo trên khung
function veCham() {
  const phu = $("lop-phu"); phu.innerHTML = "";
  if (!S.spec) return;
  const c = canhHienTai(), tc = S.tt.canh[S.canh], ty = $("khung").clientWidth / S.tt.W;
  const tl = S.t - (tc ? tc.bd : 0);
  (c.lop || []).forEach((L, j) => {
    const [x, y] = viTri(L);
    const bd = +L.bd || 0, kt = L.kt !== undefined ? +L.kt : (+c.dai || 3);
    const e = document.createElement("div");
    e.className = "cham" + (j === S.lop ? " chon" : "") + (tl < bd || tl > kt ? " tat" : "") + (L.kf && (L.kf.x || L.kf.y) ? " kf" : "");
    e.style.left = x * ty + "px"; e.style.top = y * ty + "px";
    e.innerHTML = '<div class="diem"></div><div class="nhan"></div>';
    e.querySelector(".nhan").textContent = (j + 1) + ". " + tenLop(L, j).slice(0, 24);
    e.addEventListener("pointerdown", (ev) => batDauKeoCham(ev, j, e));
    phu.appendChild(e);
  });
}
function batDauKeoCham(ev, j, e) {
  ev.preventDefault(); chonLop(j);
  const khung = $("khung").getBoundingClientRect(), ty = S.tt.W / khung.width;
  try { e.setPointerCapture(ev.pointerId); } catch (_) { /* sự kiện giả khi chạy thử */ }
  e.classList.add("keo");
  const di = (m) => {
    const x = Math.round(Math.min(Math.max((m.clientX - khung.left) * ty, 0), S.tt.W));
    const y = Math.round(Math.min(Math.max((m.clientY - khung.top) * ty, 0), S.tt.H));
    sua((sp) => { sp.canh[S.canh].lop[j].vi_tri = [x, y]; }, "keo-" + j);
  };
  const tha = () => { e.removeEventListener("pointermove", di); e.removeEventListener("pointerup", tha); e.classList.remove("keo"); };
  e.addEventListener("pointermove", di); e.addEventListener("pointerup", tha);
}

// ---------------------------------------------------------------- danh sách cảnh và lớp
function veDanhSach() {
  const dc = $("ds-canh"); dc.innerHTML = "";
  S.spec.canh.forEach((c, i) => {
    const m = document.createElement("div"); m.className = "muc" + (i === S.canh ? " chon" : "");
    const t = S.tt.canh[i];
    m.innerHTML = "<span></span><small></small>";
    m.firstChild.textContent = "Cảnh " + (i + 1) + (c.phuong_an ? "  (" + (c.phuong_an.length + 1) + " phương án)" : "");
    m.lastChild.textContent = (+c.dai || 3).toFixed(2) + " s";
    m.onclick = () => { S.canh = i; S.lop = -1; if (t) S.t = t.bd + Math.min(0.5, (+c.dai || 3) / 2); capNhatThoiGian(); veDanhSach(); veThuocTinh(); veDongTg(); };
    dc.appendChild(m);
  });
  const dl = $("ds-lop"); dl.innerHTML = "";
  $("so-canh-chon").textContent = S.canh + 1;
  (canhHienTai().lop || []).forEach((L, j) => {
    const m = document.createElement("div"); m.className = "muc" + (j === S.lop ? " chon" : "");
    m.innerHTML = '<span class="ten-lop"></span><small></small>';
    m.firstChild.textContent = (j + 1) + ". " + tenLop(L, j);
    m.lastChild.textContent = L.loai === "khoi" ? L.khoi : L.loai;
    m.onclick = () => chonLop(j);
    dl.appendChild(m);
  });
}
function chonLop(j) { S.lop = j; veDanhSach(); veThuocTinh(); veCham(); veDongTg(); }

// ---------------------------------------------------------------- thuộc tính
function truong(cha, nhan, html, ghi) {
  const d = document.createElement("div"); d.className = "truong";
  d.innerHTML = "<label></label>" + html; d.firstChild.textContent = nhan;
  if (ghi) { const p = document.createElement("div"); p.className = "ghi-chu"; p.textContent = ghi; d.appendChild(p); }
  cha.appendChild(d); return d.lastElementChild.tagName === "DIV" && ghi ? d.children[1] : d.children[1];
}
function oSo(cha, nhan, gt, dat, buoc, ghi) {
  const e = truong(cha, nhan, '<input type="number">', ghi); e.step = buoc || "0.05"; e.value = gt !== undefined ? gt : "";
  e.oninput = () => { if (e.value === "") return; dat(parseFloat(e.value)); };
  return e;
}
function oChu(cha, nhan, gt, dat, dai) {
  const e = truong(cha, nhan, dai ? "<textarea></textarea>" : "<input>"); e.value = gt || "";
  e.oninput = () => dat(e.value); return e;
}
function oChon(cha, nhan, gt, ds, dat, rong) {
  const e = truong(cha, nhan, "<select></select>");
  (rong ? [""] : []).concat(ds).forEach((x) => { const o = document.createElement("option"); o.value = x; o.textContent = x || "(mặc định)"; e.appendChild(o); });
  if (gt && !ds.includes(gt)) { const o = document.createElement("option"); o.value = gt; o.textContent = gt; e.appendChild(o); }
  e.value = gt || ""; e.onchange = () => dat(e.value); return e;
}
function oMau(cha, nhan, gt, dat) {
  const d = truong(cha, nhan, '<div class="hai"><input type="color"><input placeholder="#rrggbb"></div>');
  const [c, t] = d.querySelectorAll("input");
  const hex = typeof gt === "string" && /^#[0-9a-f]{6}/i.test(gt) ? gt.slice(0, 7) : "#ffffff";
  c.value = hex; t.value = gt || "";
  c.oninput = () => { t.value = c.value; dat(c.value); };
  t.onchange = () => { if (/^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(t.value)) { c.value = t.value.slice(0, 7); dat(t.value); } else if (!t.value) dat(undefined); };
}
function datKhoa(k, v, gop) {
  sua((sp) => { const L = sp.canh[S.canh].lop[S.lop]; if (v === undefined || v === "" || (typeof v === "number" && isNaN(v))) delete L[k]; else L[k] = v; }, gop || ("tt-" + k));
}
function datKieu(k, kieu) {
  sua((sp) => {
    const L = sp.canh[S.canh].lop[S.lop];
    if (!kieu) delete L[k]; else L[k] = Object.assign({}, typeof L[k] === "object" ? L[k] : {}, { kieu: kieu });
  }, "tt-" + k);
}
function veThuocTinh() {
  const o = $("thuoc-tinh"); o.innerHTML = "";
  const L = lopHienTai(), ds = S.tt.danh_sach;
  $("tieu-de-thuoc-tinh").textContent = L ? "Lớp " + (S.lop + 1) + ": " + (L.loai === "khoi" ? "khối " + L.khoi : L.loai) : "Thuộc tính";
  if (!L) { o.innerHTML = '<div class="ghi-chu">Chọn một lớp ở danh sách, trên khung hoặc trên dòng thời gian.</div>'; }
  else {
    if (L.loai === "chu" || L.loai === "khoi") {
      const k = L.loai === "chu" ? "noi_dung" : (L.noi_dung !== undefined ? "noi_dung" : L.tieu_de !== undefined ? "tieu_de" : L.so !== undefined ? "so" : L.ten_nguoi !== undefined ? "ten_nguoi" : null);
      if (k) oChu(o, k === "noi_dung" ? "Nội dung (xuống dòng: Enter)" : k, L[k], (v) => datKhoa(k, v), true);
    }
    const [x, y] = viTri(L);
    const h = document.createElement("div"); h.className = "hai"; o.appendChild(h);
    oSo(h, "Ngang (px)", Math.round(x), (v) => sua((sp) => { const l = sp.canh[S.canh].lop[S.lop]; l.vi_tri = [v, viTri(l)[1]]; }, "vt"), "1");
    oSo(h, "Dọc (px)", Math.round(y), (v) => sua((sp) => { const l = sp.canh[S.canh].lop[S.lop]; l.vi_tri = [viTri(l)[0], v]; }, "vt"), "1");
    if (L.kf && (L.kf.x || L.kf.y)) { const g = document.createElement("div"); g.className = "ghi-chu"; g.textContent = "Lớp này có khung khoá vị trí (kf): chấm chỉ dời điểm gốc."; o.appendChild(g); }
    if (L.loai === "chu") {
      const h2 = document.createElement("div"); h2.className = "hai"; o.appendChild(h2);
      oSo(h2, "Cỡ chữ", L.co, (v) => datKhoa("co", v), "1");
      oSo(h2, "Tỉ lệ", L.tl, (v) => datKhoa("tl", v), "0.05");
      oChon(o, "Font", L.font, ds.font, (v) => datKhoa("font", v || undefined), true);
      oMau(o, "Màu chữ", L.mau, (v) => datKhoa("mau", v));
      oMau(o, "Màu từ khoá", L.mau_nhan, (v) => datKhoa("mau_nhan", v));
      oChu(o, "Từ khoá tô màu (cách nhau dấu phẩy)", (L.tu_khoa || []).join(", "), (v) => datKhoa("tu_khoa", v.split(",").map((s) => s.trim()).filter(Boolean)));
      oChon(o, "Hiệu ứng chữ", L.hieu_ung, ds.hieu_ung_chu, (v) => datKhoa("hieu_ung", v || undefined), true);
      oChon(o, "Căn", L.can, ["trai", "giua", "phai"], (v) => datKhoa("can", v || undefined), true);
    } else {
      oSo(o, "Tỉ lệ", L.tl, (v) => datKhoa("tl", v), "0.05");
      if (L.loai === "khoi") oMau(o, "Màu nhấn của khối", L.mau_chinh, (v) => datKhoa("mau_chinh", v));
      if (L.loai === "hinh") oMau(o, "Màu", L.mau, (v) => datKhoa("mau", v));
    }
    const h3 = document.createElement("div"); h3.className = "hai"; o.appendChild(h3);
    oSo(h3, "Hiện lúc (giây trong cảnh)", L.bd, (v) => datKhoa("bd", v));
    oSo(h3, "Tắt lúc", L.kt, (v) => datKhoa("kt", v));
    oSo(o, "Độ đục 0..1", L.mo, (v) => datKhoa("mo", v), "0.05");
    const h4 = document.createElement("div"); h4.className = "hai"; o.appendChild(h4);
    oChon(h4, "Vào", L.vao && L.vao.kieu, ds.vao_ra, (v) => datKieu("vao", v), true);
    oChon(h4, "Ra", L.ra && L.ra.kieu, ds.vao_ra, (v) => datKieu("ra", v), true);
    oChu(o, "Tên lớp (hiện trong báo cáo soát)", L.ten, (v) => datKhoa("ten", v || undefined));
  }
  const oc = $("thuoc-tinh-canh"); oc.innerHTML = ""; $("so-canh-tt").textContent = S.canh + 1;
  const c = canhHienTai();
  oSo(oc, "Dài (giây, gồm phần chồng chuyển cảnh)", c.dai, (v) => sua((sp) => { sp.canh[S.canh].dai = v; }, "dai"));
  oMau(oc, "Nền (màu)", typeof c.nen === "string" ? c.nen : "", (v) => sua((sp) => { if (v) sp.canh[S.canh].nen = v; else delete sp.canh[S.canh].nen; }, "nen"));
  if (c.nen && typeof c.nen === "object") { const g = document.createElement("div"); g.className = "ghi-chu"; g.textContent = "Nền đang là chuyển màu, toả sáng hoặc ảnh: đặt màu ở đây sẽ thay nền đó."; oc.appendChild(g); }
  const cc = typeof c.chuyen_canh === "string" ? { kieu: c.chuyen_canh } : (c.chuyen_canh || {});
  if (S.canh > 0) {
    const h = document.createElement("div"); h.className = "hai"; oc.appendChild(h);
    oChon(h, "Chuyển vào cảnh", cc.kieu, ds.chuyen, (v) => sua((sp) => {
      const x = sp.canh[S.canh]; if (!v) delete x.chuyen_canh; else x.chuyen_canh = Object.assign({}, typeof x.chuyen_canh === "object" ? x.chuyen_canh : {}, { kieu: v });
    }, "cc"), true);
    oSo(h, "Dài chuyển", cc.dai, (v) => sua((sp) => {
      const x = sp.canh[S.canh]; x.chuyen_canh = Object.assign({}, typeof x.chuyen_canh === "object" ? x.chuyen_canh : { kieu: x.chuyen_canh || "mo" }, { dai: v });
    }, "ccd"));
  }
  if (c.phuong_an) { const g = document.createElement("div"); g.className = "ghi-chu"; g.textContent = "Cảnh có " + (c.phuong_an.length + 1) + " phương án chờ chọn; trang này sửa phương án A (bản hiện tại)."; oc.appendChild(g); }
}

// ---------------------------------------------------------------- dòng thời gian
const PX_GIAY = () => Math.max(60, Math.min(220, ($("dong-tg").clientWidth - 20) / Math.max(S.tt.tong, 1)));
function veDongTg() {
  if (!S.tt) return;
  const p = PX_GIAY(), tong = S.tt.tong;
  const thuoc = $("thuoc"); thuoc.innerHTML = ""; thuoc.style.width = tong * p + "px";
  const buoc = p > 120 ? 0.5 : 1;
  for (let t = 0; t <= tong + 1e-6; t += buoc) { const s = document.createElement("span"); s.style.left = t * p + "px"; s.textContent = t % 1 === 0 ? t + "s" : ""; thuoc.appendChild(s); }
  thuoc.onclick = (e) => { const r = thuoc.getBoundingClientRect(); S.t = Math.min(Math.max((e.clientX - r.left) / p, 0), tong - 1e-3); capNhatThoiGian(); };
  const hc = $("hang-canh"); hc.innerHTML = ""; hc.style.width = tong * p + "px";
  S.tt.canh.forEach((c, i) => {
    const e = document.createElement("div"); e.className = "khoi-canh" + (i === S.canh ? " chon" : "");
    e.style.left = c.bd * p + "px"; e.style.width = Math.max(c.dai * p - 2, 8) + "px"; e.textContent = "Cảnh " + (i + 1);
    e.onclick = () => { S.canh = i; S.lop = -1; S.t = c.bd + Math.min(0.5, c.dai / 2); capNhatThoiGian(); veDanhSach(); veThuocTinh(); veDongTg(); };
    hc.appendChild(e);
  });
  const hl = $("hang-lop"); hl.innerHTML = "";
  const c = canhHienTai(), tc = S.tt.canh[S.canh], lop = c.lop || [];
  hl.style.height = lop.length * 26 + "px"; hl.style.width = tong * p + "px";
  lop.forEach((L, j) => {
    const bd = +L.bd || 0, kt = L.kt !== undefined ? +L.kt : (+c.dai || 3);
    const e = document.createElement("div");
    e.className = "dai-lop " + (L.loai || "") + (j === S.lop ? " chon" : "");
    e.style.top = j * 26 + "px"; e.style.left = (tc.bd + bd) * p + "px"; e.style.width = Math.max((kt - bd) * p, 10) + "px";
    e.innerHTML = '<span></span><div class="mep t"></div><div class="mep p"></div>';
    e.firstChild.textContent = (j + 1) + ". " + tenLop(L, j);
    e.addEventListener("pointerdown", (ev) => keoDai(ev, j, e, ev.target.classList.contains("t") ? "t" : ev.target.classList.contains("p") ? "p" : "ca"));
    hl.appendChild(e);
  });
  viTriDauPhat();
}
function keoDai(ev, j, e, kieu) {
  ev.preventDefault(); chonLop(j);
  const p = PX_GIAY(), x0 = ev.clientX, c = canhHienTai(), L = c.lop[j];
  const bd0 = +L.bd || 0, kt0 = L.kt !== undefined ? +L.kt : (+c.dai || 3), dai = +c.dai || 3;
  try { e.setPointerCapture(ev.pointerId); } catch (_) { /* sự kiện giả khi chạy thử */ }
  const lam = (v) => Math.round(v * 20) / 20;
  const di = (m) => {
    const d = (m.clientX - x0) / p;
    sua((sp) => {
      const l = sp.canh[S.canh].lop[j];
      if (kieu === "t") l.bd = lam(Math.min(Math.max(bd0 + d, 0), kt0 - 0.1));
      else if (kieu === "p") l.kt = lam(Math.min(Math.max(kt0 + d, bd0 + 0.1), dai));
      else { const dd = Math.min(Math.max(d, -bd0), dai - kt0); l.bd = lam(bd0 + dd); if (L.kt !== undefined || dd) l.kt = lam(kt0 + dd); }
    }, "dai-" + j + kieu);
  };
  const tha = () => { e.removeEventListener("pointermove", di); e.removeEventListener("pointerup", tha); };
  e.addEventListener("pointermove", di); e.addEventListener("pointerup", tha);
}
function viTriDauPhat() { if (S.tt) $("dau-phat").style.left = 10 + S.t * PX_GIAY() + "px"; }

// ---------------------------------------------------------------- nút
function luu(ghiDe) {
  api("/api/luu", { spec: S.spec, phien_ban: S.tt.phien_ban, ghi_de: !!ghiDe }).then((j) => {
    S.da_luu = true; S.tt.phien_ban = j.phien_ban; S.doi_ngoai = false; trangThai();
    bao(j.thay_doi.length ? "Đã lưu " + j.thay_doi.length + " thay đổi vào " + S.tt.ten_file + ".\nClaude đọc được trong nhật ký .chinh_tay/nhat_ky.md." : "Không có gì đổi để lưu.");
  }).catch((e) => {
    if (!/vừa được sửa ở nơi khác/.test(e.message)) return bao("Chưa lưu được: " + e.message, true);
    // file đã đổi trên đĩa sau khi trang mở: hỏi trước khi ghi đè
    if (confirm(e.message + "\n\nOK: tải bản mới trên đĩa (bản chỉnh của bạn vẫn còn trong file đã cất).\nHuỷ: giữ trang như hiện tại để xem lại.")) taiLaiTuDia();
    else bao("Chưa lưu. Muốn ghi đè bản trên đĩa: giữ Shift rồi bấm Lưu.", true);
  });
}
function taiLaiTuDia() {
  api("/api/tai-lai", {}).then((j) => {
    S.spec = j.thong_tin.spec; S.tt = j.thong_tin; S.lich_su = []; S.lam_lai = []; S.da_luu = true; S.doi_ngoai = false;
    chinhChon(); veLai(); taiKhung(); bao("Đã tải bản mới nhất trên đĩa.");
  }).catch((e) => bao("Chưa tải lại được: " + e.message, true));
}
function canhGacFile() {  // 5 giây hỏi một lần: file có bị sửa ở nơi khác không
  setInterval(() => {
    if (!S.tt || document.hidden) return;
    api("/api/phien-ban").then((j) => {
      if (j.phien_ban && j.phien_ban !== S.tt.phien_ban && !S.doi_ngoai) {
        S.doi_ngoai = true;
        bao("File " + S.tt.ten_file + " vừa được sửa ở nơi khác (có thể Claude vừa sửa). Bấm Lưu sẽ hỏi trước khi ghi đè.", true);
      }
    }).catch(() => {});
  }, 5000);
}
function veLai() { veDanhSach(); veThuocTinh(); veCham(); veDongTg(); trangThai(); }
function batNut() {
  $("nut-luu").onclick = (e) => luu(e.shiftKey); $("nut-hoan-tac").onclick = hoanTac; $("nut-lam-lai").onclick = lamLai;
  $("nut-huy").onclick = () => {
    if (!confirm("Bỏ mọi thay đổi chưa lưu?")) return;
    api("/api/huy", {}).then((j) => { S.spec = j.thong_tin.spec; S.tt = j.thong_tin; S.lich_su = []; S.lam_lai = []; S.da_luu = true; chinhChon(); veLai(); taiKhung(); });
  };
  $("nut-dong").onclick = () => {
    if (!S.da_luu && !confirm("Còn thay đổi chưa lưu. Vẫn đóng?")) return;
    api("/api/dong", {}).then(() => { document.body.innerHTML = '<p style="padding:24px">Đã đóng trang chỉnh tay. Quay lại Claude Code để làm tiếp.</p>'; });
  };
  $("nut-phat").onclick = () => datPhat(!S.phat);
  $("nut-them-chu").onclick = () => sua((sp) => {
    const c = sp.canh[S.canh]; c.lop = c.lop || [];
    c.lop.push({ loai: "chu", noi_dung: "Chữ mới", co: Math.round(S.tt.H * 0.045), vi_tri: "giua", font: "tieu-de", hieu_ung: "hien-mat-na", bd: 0.2 });
    S.lop = c.lop.length - 1;
  });
  $("nut-nhan-doi").onclick = () => { if (S.lop < 0) return; sua((sp) => { const l = sp.canh[S.canh].lop; const m = sao(l[S.lop]); const [x, y] = viTri(m); m.vi_tri = [x + 30, y + 30]; l.splice(S.lop + 1, 0, m); S.lop += 1; }); };
  $("nut-xoa").onclick = () => { if (S.lop < 0) return; sua((sp) => { sp.canh[S.canh].lop.splice(S.lop, 1); S.lop = -1; }); };
  $("nut-len").onclick = () => { const l = canhHienTai().lop || []; if (S.lop < 0 || S.lop >= l.length - 1) return; sua((sp) => { const a = sp.canh[S.canh].lop; [a[S.lop], a[S.lop + 1]] = [a[S.lop + 1], a[S.lop]]; S.lop += 1; }); };
  $("nut-xuong").onclick = () => { if (S.lop <= 0) return; sua((sp) => { const a = sp.canh[S.canh].lop; [a[S.lop], a[S.lop - 1]] = [a[S.lop - 1], a[S.lop]]; S.lop -= 1; }); };
  $("nut-lenh").onclick = guiLenh; $("o-lenh").onkeydown = (e) => { if (e.key === "Enter") guiLenh(); };
  $("anh").onload = anhXong; $("anh").onerror = () => { S.cho_anh = false; };
  window.addEventListener("resize", () => { coKhung(); veDongTg(); });
  window.addEventListener("beforeunload", (e) => { if (!S.da_luu) { e.preventDefault(); e.returnValue = ""; } });
  document.addEventListener("keydown", (e) => {
    if (/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) return;
    const mod = e.ctrlKey || e.metaKey;
    if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); luu(e.shiftKey); return; }
    if (mod && e.key.toLowerCase() === "z") { e.preventDefault(); e.shiftKey ? lamLai() : hoanTac(); return; }
    if (e.key === " ") { e.preventDefault(); datPhat(!S.phat); return; }
    const L = lopHienTai(); if (!L) return;
    const b = e.shiftKey ? 20 : 2, d = { ArrowLeft: [-b, 0], ArrowRight: [b, 0], ArrowUp: [0, -b], ArrowDown: [0, b] }[e.key];
    if (d) { e.preventDefault(); sua((sp) => { const l = sp.canh[S.canh].lop[S.lop]; const [x, y] = viTri(l); l.vi_tri = [Math.round(x + d[0]), Math.round(y + d[1])]; }, "phim"); }
    if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); $("nut-xoa").click(); }
  });
}
function guiLenh() {
  const o = $("o-lenh"), v = o.value.trim(); if (!v) return;
  api("/api/lenh", { noi_dung: v, canh: S.canh + 1, t: S.t }).then((j) => { o.value = ""; bao("Đã ghi vào " + j.file + ". Nhắn Claude: \"làm theo lệnh nhanh\"."); })
    .catch((e) => bao("Chưa ghi được lệnh: " + e.message, true));
}

api("/api/du-lieu").then((tt) => {
  S.spec = tt.spec; S.tt = tt; S.da_luu = tt.da_luu;
  $("ten-file").textContent = tt.ten_file + " · " + tt.W + "x" + tt.H + " · " + tt.tong.toFixed(2) + " s · " + tt.spec.canh.length + " cảnh";
  const c0 = tt.canh[0];
  S.t = c0 ? Math.min(1, c0.dai * 0.5) : 0;  // mở ở giữa cảnh đầu: chữ đã hiện
  batNut(); coKhung(); veLai(); capNhatThoiGian(); canhGacFile();
}).catch((e) => { $("trang-thai").textContent = "Không tải được: " + e.message; $("trang-thai").className = "trang-thai loi"; });
