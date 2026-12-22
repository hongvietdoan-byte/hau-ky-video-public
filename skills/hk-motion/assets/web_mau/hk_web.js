/* hk_web.js: thư viện chung cho mẫu web của bộ skill hau-ky-video (tự viết, không dùng thư viện ngoài).
   Quy tắc: mọi hình ảnh chỉ phụ thuộc thời gian t (giây). Không Date.now, không Math.random, không animation CSS chạy theo đồng hồ thật.
   Máy dựng (seek2mp4 hoặc Playwright) gọi window.seek(t) cho từng khung, theo bất kỳ thứ tự nào.
   Đường cong lấy cùng số đo với motion.py (Material 3, IBM Carbon, Open Props: chỉ là số, học từ tài liệu mở). */
(function (G) {
  'use strict';
  function bezier(x1, y1, x2, y2) {
    function bx(u) { return 3 * x1 * u * (1 - u) * (1 - u) + 3 * x2 * u * u * (1 - u) + u * u * u; }
    function by(u) { return 3 * y1 * u * (1 - u) * (1 - u) + 3 * y2 * u * u * (1 - u) + u * u * u; }
    return function (t) {
      var lo = 0, hi = 1, u = t, i, x;
      for (i = 0; i < 28; i++) { x = bx(u); if (Math.abs(x - t) < 1e-5) break; if (x < t) lo = u; else hi = u; u = (lo + hi) / 2; }
      return by(u);
    };
  }
  function loXo(tat, dao) { /* lò xo tắt dần, chuẩn hoá về 0..1 trong thời lượng (giống motion.py lo_xo) */
    tat = Math.max(0.05, Math.min(tat, 1)); dao = dao || 1;
    var w = 2 * Math.PI * (0.6 + 0.4 * dao), T = Math.log(400) / (tat * w);
    if (tat >= 0.999) return function (t) { return t >= 1 ? 1 : 1 - (1 + w * T * t) * Math.exp(-w * T * t); };
    var wd = w * Math.sqrt(1 - tat * tat);
    return function (t) { if (t >= 1) return 1; var x = t * T; return 1 - Math.exp(-tat * w * x) * (Math.cos(wd * x) + tat * w / wd * Math.sin(wd * x)); };
  }
  function outBack(s) { return function (t) { return 1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2); }; }
  var E = {
    linear: function (t) { return t; },
    outCubic: function (t) { return 1 - Math.pow(1 - t, 3); },
    inOutCubic: function (t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; },
    outQuint: function (t) { return 1 - Math.pow(1 - t, 5); },
    outExpo: function (t) { return t === 1 ? 1 : 1 - Math.pow(2, -10 * t); },
    inOutExpo: function (t) { return t === 0 ? 0 : t === 1 ? 1 : t < .5 ? Math.pow(2, 20 * t - 10) / 2 : (2 - Math.pow(2, -20 * t + 10)) / 2; },
    outSine: function (t) { return Math.sin(t * Math.PI / 2); },
    inOutSine: function (t) { return -(Math.cos(Math.PI * t) - 1) / 2; },
    outBack: outBack(1.70158), outBackNhe: outBack(1.0),
    muot: bezier(0.4, 0, 0.2, 1), vut: bezier(0.7, 0, 0.2, 1), ham: bezier(0.05, 0.7, 0.1, 1),
    'nhan-manh': bezier(0.2, 0, 0, 1), 'nhan-manh-vao': bezier(0.05, 0.7, 0.1, 1), 'nhan-manh-ra': bezier(0.3, 0, 0.8, 0.15),
    'chuan-vao': bezier(0, 0, 0, 1), 'chuan-ra': bezier(0.3, 0, 1, 1),
    'bieu-cam': bezier(0.4, 0.14, 0.3, 1), 'bieu-cam-vao': bezier(0, 0, 0.3, 1), 'bieu-cam-ra': bezier(0.4, 0.14, 1, 1),
    'nay-nhe': bezier(0.5, 1.25, 0.75, 1.25), 'lay-da': bezier(0.5, -0.3, 0.1, 1.5),
    'lo-xo': loXo(0.6), 'lo-xo-nhe': loXo(0.7), 'lo-xo-nay': loXo(0.28, 1.4), 'lo-xo-cung': loXo(0.9)
  };
  function clamp(x, a, b) { return x < a ? a : x > b ? b : x; }
  function lerp(a, b, p) { return a + (b - a) * p; }
  /* tiến độ đã làm mượt của một chuyển động bắt đầu lúc bd, dài dai giây */
  function p(t, bd, dai, ten) { var x = clamp((t - bd) / Math.max(dai, 1e-6), 0, 1); return (E[ten || 'nhan-manh'] || E['nhan-manh'])(x); }
  /* vào rồi ra: 0 -> 1 (vào) ... 1 -> 0 (ra) */
  function vaoRa(t, bd, kt, vao, ra, eVao, eRa) { return Math.min(p(t, bd, vao, eVao || 'nhan-manh-vao'), 1 - p(t, kt - ra, ra, eRa || 'nhan-manh-ra')); }
  function soNgauNhien(hat) { /* mulberry32: cùng hạt, cùng dãy số */
    var a = (hat >>> 0) || 1;
    return function () { a = (a + 0x6D2B79F5) >>> 0; var t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function nhieu(t, hat) { var r = soNgauNhien(hat), s = 0, i; for (i = 0; i < 3; i++) { s += Math.sin(2 * Math.PI * (0.6 + r() * 1.1) * t + r() * 6.283); } return s / 2.2; }
  function tachChu(el, chu, kieu) { /* tách chữ thành span theo từ hoặc theo ký tự (giữ dấu tiếng Việt đi cùng chữ) */
    chu = String(chu).normalize('NFC'); el.innerHTML = ''; var ds = [];
    var phan = kieu === 'chu' ? (G.Intl && Intl.Segmenter ? Array.from(new Intl.Segmenter('vi', { granularity: 'grapheme' }).segment(chu), function (s) { return s.segment; }) : Array.from(chu))
      : chu.split(/(\s+)/);
    phan.forEach(function (x) {
      if (/^\s+$/.test(x)) { el.appendChild(document.createTextNode(x)); return; }
      if (!x) return;
      var o = document.createElement('span'); o.className = 'hk-mat'; var s = document.createElement('span'); s.className = 'hk-phan'; s.textContent = x;
      o.appendChild(s); el.appendChild(o); ds.push(s);
    });
    return ds;
  }
  function dinhSo(n, le) { return Number(n).toLocaleString('vi-VN', { minimumFractionDigits: le || 0, maximumFractionDigits: le || 0 }); }
  function apChuDe(cd) { /* chủ đề (assets/thiet_ke/chu_de.json) -> biến CSS */
    var r = document.documentElement.style, m = (cd && cd.mau) || {}, k;
    for (k in m) r.setProperty('--' + k.replace(/_/g, '-'), m[k]);
    var n0 = cd && cd.nen && cd.nen[0], c;
    if (n0 && n0.toa_sang) { c = n0.toa_sang; var tam = n0.tam || [0.5, 0.25];
      r.setProperty('--nen-css', 'radial-gradient(120% 90% at ' + tam[0] * 100 + '% ' + tam[1] * 100 + '%, ' + c[0] + ', ' + c[c.length - 1] + ')'); }
    else if (n0 && n0.chuyen_mau) { c = n0.chuyen_mau;
      r.setProperty('--nen-css', 'linear-gradient(' + (n0.goc == null ? 180 : n0.goc) + 'deg, ' + c.join(', ') + ')'); }
    if (c) { r.setProperty('--nen-1', c[0]); r.setProperty('--nen-2', c[c.length - 1]); }
    if (cd && cd.bo_goc != null) r.setProperty('--bo-goc', cd.bo_goc + 'px');
    (cd && cd.bieu_do || []).forEach(function (c, i) { r.setProperty('--bd-' + i, c); });
  }
  var canh = [], viec = [];
  var HK = {
    ease: E, bezier: bezier, loXo: loXo, clamp: clamp, lerp: lerp, p: p, vaoRa: vaoRa, soNgauNhien: soNgauNhien, nhieu: nhieu,
    tachChu: tachChu, dinhSo: dinhSo,
    du_lieu: G.HK_DU_LIEU || {}, chu_de: G.HK_CHU_DE || {},
    ve: function (fn) { canh.push(fn); },          /* đăng ký hàm vẽ fn(t, W, H) */
    cho: function (pr) { viec.push(pr); return pr; }, /* đăng ký việc phải xong trước khung đầu (ảnh, dữ liệu) */
    rong: function () { return G.innerWidth; }, cao: function () { return G.innerHeight; }
  };
  apChuDe(HK.chu_de);
  G.HK = HK;
  G.seek = function (t) { var W = G.innerWidth, H = G.innerHeight, i; for (i = 0; i < canh.length; i++) canh[i](t, W, H); };
  /* window.ready: chờ phông trong máy và ảnh, rồi vẽ khung 0 */
  G.ready = new Promise(function (ok) { setTimeout(ok, 0); }).then(function () {
    var ho = (G.HK_FONT || []).map(function (f) { return document.fonts.load(f.trong_luong + ' 64px "' + f.ho + '"', 'Tiếng Việt'); });
    return Promise.all(ho.concat(viec));
  }).then(function () { return document.fonts.ready; }).then(function () { G.seek(0); });
})(window);
