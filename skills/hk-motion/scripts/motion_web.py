#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""motion_web.py: máy dựng NÂNG CAO (tuỳ chọn, thử nghiệm) dùng trình duyệt Chromium để vẽ những thứ máy Python khó làm đẹp:

  - Chữ kiểu CSS ("kieu_web"): neon, kim loại, vàng, lửa, kẹo, 3D nổi khối, kính, viền nét, hoặc tự đặt (chuyển màu nhiều điểm,
    vân ảnh, viền thật, bóng nhiều lớp, bộ lọc CSS).
  - Lớp "lottie": hoạt hoạ Lottie (.json, xuất từ After Effects/LottieFiles...) vẽ bằng lottie-web (giấy phép MIT, có sẵn trong bộ).
  - Lớp "shader": nền động vẽ bằng GPU (plasma, song-mau, tia-sang, luoi-neon, sao-bay), mã shader tự viết trong bộ.

Mọi chuyển động, thời gian, chuyển cảnh, hiệu ứng khung hình, âm thanh vẫn do motion.py tính: cùng một file canh.json, cùng kết quả,
chỉ đẹp hơn ở các phần trên. Trình duyệt chỉ vẽ ra ảnh, không chạy dòng thời gian riêng, nên khung nào cũng giống hệt nhau mỗi lần dựng.

Cần: pip install playwright && python -m playwright install chromium (bộ cài đặt làm sẵn việc này). Thiếu thì tự lùi về máy Python.

  python motion_web.py kiem
  python motion_web.py dung canh.json --ra video.mp4 [--chat-luong nhap|chuan|cao] [--canh 3] [--ca-video]
      (theo từng cảnh như motion.py: khung Lottie/shader và đoạn đã dựng lưu ở .motion_tam/<tên>_web_*/, cảnh không đổi được lấy lại)
  python motion_web.py xem  canh.json [--ra xem.jpg] [--t 1,2.5]
  python motion_web.py mau                    # liệt kê kiểu chữ web và shader

Thư viện dùng (chỉ giấy phép mở rõ ràng): Playwright (Apache-2.0), Chromium (BSD-3-Clause), lottie-web (MIT).
Không dùng GSAP, không dùng Remotion.
"""
import argparse, base64, io, json, os, sys, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hk-chung"))
import hk_chung as C  # noqa: E402  (thư viện dùng chung: skills/hk-chung)

THU_MUC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, THU_MUC)
import motion as M  # noqa: E402
from PIL import Image  # noqa: E402

WEB = os.path.join(THU_MUC, "..", "assets", "web")

KIEU_CHU = {
    # mỗi kiểu: css cho chữ trong (fill), css cho lớp ngoài (bóng/phát sáng bằng filter để chạy được với chữ tô chuyển màu)
    "neon": {"trong": "color:#fff;", "ngoai": "filter:drop-shadow(0 0 3px {m}) drop-shadow(0 0 10px {m}) drop-shadow(0 0 26px {m}) drop-shadow(0 0 48px {m});",
             "mau": "#ff2d95"},
    "kim-loai": {"trong": "background:linear-gradient(180deg,#ffffff 0%,#d7d7d7 38%,#7a7a7a 50%,#c9c9c9 66%,#ffffff 100%);"
                          "-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-stroke:{v}px #2e2e2e;",
                 "ngoai": "filter:drop-shadow(0 {b}px {b2}px rgba(0,0,0,.6));"},
    "vang": {"trong": "background:linear-gradient(180deg,#fff7cc 0%,#ffd75e 30%,#c58a12 52%,#ffe48f 72%,#a86c00 100%);"
                      "-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-stroke:{v}px #4a2f00;",
             "ngoai": "filter:drop-shadow(0 {b}px {b2}px rgba(0,0,0,.55)) drop-shadow(0 0 18px rgba(255,200,80,.35));"},
    "lua": {"trong": "background:linear-gradient(0deg,#ff2a00 0%,#ff8a00 45%,#ffe066 85%,#fffbe0 100%);"
                     "-webkit-background-clip:text;background-clip:text;color:transparent;",
            "ngoai": "filter:drop-shadow(0 0 8px {m}) drop-shadow(0 0 24px {m});", "mau": "#ff5a00"},
    "keo": {"trong": "background:linear-gradient(120deg,#ff9ad5,#ffd36e,#7ee8fa,#a78bfa);"
                     "-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-stroke:{v}px #ffffff;paint-order:stroke fill;",
            "ngoai": "filter:drop-shadow({b}px {b}px 0 #2b1a4a);"},
    "3d": {"trong": "color:{m};text-shadow:{khoi};", "ngoai": "filter:drop-shadow(0 {b2}px {b2}px rgba(0,0,0,.45));", "mau": "#ffd60a"},
    "kinh": {"trong": "color:rgba(255,255,255,.22);-webkit-text-stroke:{v}px rgba(255,255,255,.9);",
             "ngoai": "filter:drop-shadow(0 4px 14px rgba(0,0,0,.35)) drop-shadow(0 0 2px rgba(255,255,255,.6));"},
    "vien-net": {"trong": "color:transparent;-webkit-text-stroke:{v2}px {m};", "ngoai": "", "mau": "#ffffff"},
}

SHADER = {
    "plasma": "vec3 col=0.5+0.5*cos(u_t*0.6+uv.xyx*3.0+vec3(0,2,4));col=mix(u_c1,u_c2,col.r*0.6+col.g*0.4);",
    "song-mau": "float w=sin(uv.x*6.0+u_t*0.9)*0.08+sin(uv.x*13.0-u_t*1.3)*0.04;float k=smoothstep(0.0,1.0,uv.y+w);"
                "vec3 col=mix(u_c1,u_c2,k);col+=0.06*sin(vec3(uv.y*40.0+u_t*2.0));",
    "tia-sang": "vec2 p=uv-vec2(0.5,1.1);float a=atan(p.x,-p.y);float r=length(p);"
                "float tia=pow(abs(sin(a*9.0+u_t*0.5)),8.0)*(1.0-smoothstep(0.1,1.4,r));vec3 col=mix(u_c2,u_c1,tia+0.25*(1.0-smoothstep(0.0,1.2,r)));",
    "luoi-neon": "vec2 g=uv;g.y=1.0/(max(1.0-uv.y,0.02));g.x=(uv.x-0.5)*g.y;g.y+=u_t*0.8;"
                 "vec2 l=abs(fract(g*vec2(4.0,1.0))-0.5);float d=min(l.x,l.y)/max(g.y*0.04,0.01);"
                 "float m=(1.0-smoothstep(0.0,1.0,d))*step(0.45,uv.y);vec3 col=mix(vec3(0.02,0.0,0.06),u_c2*0.25,1.0-uv.y)+u_c1*m;",
    "sao-bay": "vec3 col=u_c2*0.15;for(int i=0;i<3;i++){float s=float(i+1);vec2 q=(uv-0.5)*(8.0*s);q.y+=u_t*(0.6*s);"
               "vec2 id=floor(q);vec2 f=fract(q)-0.5;float h=fract(sin(dot(id,vec2(12.9898,78.233))*s)*43758.5453);"
               "vec2 o=vec2(h-0.5,fract(h*13.7)-0.5)*0.6;float d=length(f-o);col+=u_c1*(1.0-smoothstep(0.0,0.06/s,d))*step(0.6,h);}",
}

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
{fonts}
html,body{{margin:0;padding:0;background:transparent;}}
#san{{position:absolute;left:0;top:0;}}
.dv{{position:absolute;left:{p}px;top:{p}px;white-space:pre;line-height:1;}}
</style><script src="{lottie}"></script></head><body><div id="san"></div>
<script>
window.__veChu = function(html, mo_ta_font){{document.getElementById('san').innerHTML = html;
  return document.fonts.load(mo_ta_font).then(function(){{ return document.fonts.ready; }}).then(function(){{
  var e = document.querySelector('#san .dv'); var r = e.getBoundingClientRect();
  return [r.right, r.bottom];}});}};
window.__lottie = null;
window.__moLottie = function(du_lieu, rong, cao){{
  var s = document.getElementById('san'); s.innerHTML = '<div id="lot" style="width:'+rong+'px;height:'+cao+'px"></div>';
  window.__lottie = lottie.loadAnimation({{container: document.getElementById('lot'), renderer: 'svg', loop: false, autoplay: false,
    animationData: du_lieu, rendererSettings: {{preserveAspectRatio: 'xMidYMid meet'}}}});
  return [window.__lottie.totalFrames, window.__lottie.frameRate];}};
window.__khungLottie = function(k){{ window.__lottie.goToAndStop(k, true); return true; }};
window.__gl = null;
window.__moShader = function(ma, rong, cao, c1, c2){{
  var s = document.getElementById('san'); s.innerHTML = '<canvas id="cv" width="'+rong+'" height="'+cao+'"></canvas>';
  var gl = document.getElementById('cv').getContext('webgl', {{preserveDrawingBuffer: true}});
  function sh(t, src){{ var o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o);
    if(!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; }}
  var pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, 'attribute vec2 a;void main(){{gl_Position=vec4(a,0.0,1.0);}}'));
  gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, 'precision highp float;uniform float u_t;uniform vec2 u_res;uniform vec3 u_c1;uniform vec3 u_c2;'
    + 'void main(){{vec2 uv=gl_FragCoord.xy/u_res;uv.y=1.0-uv.y;' + ma + 'gl_FragColor=vec4(clamp(col,0.0,1.0),1.0);}}'));
  gl.linkProgram(pr); gl.useProgram(pr);
  var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1,1,-1,-1,1,1,1]), gl.STATIC_DRAW);
  var a = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
  gl.uniform2f(gl.getUniformLocation(pr, 'u_res'), rong, cao);
  gl.uniform3fv(gl.getUniformLocation(pr, 'u_c1'), c1); gl.uniform3fv(gl.getUniformLocation(pr, 'u_c2'), c2);
  window.__gl = [gl, gl.getUniformLocation(pr, 'u_t')]; return true;}};
window.__khungShader = function(t){{ var g = window.__gl[0]; g.uniform1f(window.__gl[1], t); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); g.finish(); return true; }};
</script></body></html>"""


def co_trinh_duyet():
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False, "chưa cài playwright (python -m pip install playwright)"
    return True, ""


def _url(p):
    return "file:///" + os.path.abspath(p).replace("\\", "/").lstrip("/")


def _rgb01(c):
    r = M.mau(c)
    return [r[0] / 255.0, r[1] / 255.0, r[2] / 255.0]


class TrinhVe:
    """Một trang Chromium không giao diện dùng để vẽ ảnh: chữ kiểu CSS, khung Lottie, khung shader."""
    DEM = 160  # lề quanh chữ để phát sáng, bóng không bị cắt

    def __init__(self, goc):
        from playwright.sync_api import sync_playwright
        self.goc = goc
        self._pw = sync_playwright().start()
        try:
            self.br = self._pw.chromium.launch(args=["--disable-gpu-sandbox"])
        except Exception as e:
            self._pw.stop()
            raise RuntimeError("Không mở được Chromium (%s). Chạy: python -m playwright install chromium" % e)
        self.page = self.br.new_page(viewport={"width": 1200, "height": 800}, device_scale_factor=1)
        self.tam = tempfile.mkdtemp(prefix="motion_web_")
        self._font_id = {}
        self._mo_trang()
        self.cache = {}

    def _mo_trang(self):
        fonts = []
        for i, f in enumerate(M.ds_font(self.goc)):
            self._font_id[os.path.abspath(f)] = "f%d" % i
            fonts.append("@font-face{font-family:'f%d';src:url('%s');font-weight:%s;}" % (i, _url(f), "100 900" if "[" in os.path.basename(f) else "400"))
        trang = os.path.join(self.tam, "trang.html")
        with open(trang, "w", encoding="utf-8") as fh:
            fh.write(HTML.format(fonts="\n".join(fonts), p=self.DEM, lottie=_url(os.path.join(WEB, "lottie.min.js"))))
        self.page.goto(_url(trang))

    def dong(self):
        try:
            self.br.close()
            self._pw.stop()
        finally:
            shutil.rmtree(self.tam, ignore_errors=True)

    # -- chữ
    def _css_chu(self, kw, co, mau_chu, goc):
        if isinstance(kw, str):
            kw = {"mau_san": kw}
        ten = kw.get("mau_san")
        d = dict(KIEU_CHU.get(ten, {"trong": "color:{m};", "ngoai": ""}))
        m = kw.get("mau") or d.get("mau") or mau_chu
        v = max(1.5, co * 0.03)
        khoi = ",".join("%dpx %dpx 0 %s" % (k, k, kw.get("mau_khoi", "#7a4b00")) for k in range(1, int(max(4, co * 0.09)) + 1))
        thay = {"m": m, "v": "%.1f" % v, "v2": "%.1f" % max(2, co * 0.045), "b": "%.0f" % max(2, co * 0.05),
                "b2": "%.0f" % max(3, co * 0.1), "khoi": khoi}
        trong, ngoai = d["trong"], d["ngoai"]
        for k, x in thay.items():
            trong = trong.replace("{%s}" % k, x)
            ngoai = ngoai.replace("{%s}" % k, x)
        # tự đặt (ghi đè kiểu có sẵn)
        if kw.get("to"):
            trong += "background:%s;-webkit-background-clip:text;background-clip:text;color:transparent;" % kw["to"]
        if kw.get("anh"):
            trong += "background:url('%s') center/cover;-webkit-background-clip:text;background-clip:text;color:transparent;" % \
                     _url(os.path.join(goc, kw["anh"]))
        if kw.get("vien"):
            trong += "-webkit-text-stroke:%gpx %s;paint-order:stroke fill;" % (kw["vien"].get("day", 3), kw["vien"].get("mau", "#000"))
        if kw.get("bong"):
            ngoai += "filter:%s;" % " ".join("drop-shadow(%s)" % b for b in (kw["bong"] if isinstance(kw["bong"], list) else [kw["bong"]]))
        if kw.get("loc"):
            ngoai += "filter:%s;" % kw["loc"]
        if kw.get("nghieng"):
            trong += "font-style:italic;"
        return trong, ngoai

    def _chup(self, rong, cao):
        vp = self.page.viewport_size
        if rong > vp["width"] or cao > vp["height"]:  # ảnh lớn hơn khung trang: nới khung trước khi chụp
            self.page.set_viewport_size({"width": max(int(rong) + 8, vp["width"]), "height": max(int(cao) + 8, vp["height"])})
        b = self.page.screenshot(clip={"x": 0, "y": 0, "width": max(1, int(rong)), "height": max(1, int(cao))}, omit_background=True)
        return Image.open(io.BytesIO(b)).convert("RGBA")

    def ve_chu(self, s, fpath, co, mau_chu, kw, goc):
        key = (s, fpath, co, json.dumps(kw, sort_keys=True), mau_chu)
        if key in self.cache:
            return self.cache[key]
        tep, _, dam = fpath.partition("@")
        fam = self._font_id.get(os.path.abspath(tep))
        if fam is None:
            raise RuntimeError("font %s chưa nạp vào trình duyệt" % tep)
        trong, ngoai = self._css_chu(kw, co, mau_chu, goc)
        nd = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        base = "font-family:'%s';font-size:%gpx;font-weight:%s;" % (fam, co, dam or "400")
        mo_ta = "%s %gpx '%s'" % (dam or "400", co, fam)
        html = '<div class="dv" style="%s%s"><span style="%s%s">%s</span></div>' % (base, ngoai, base, trong, nd)
        rb = self.page.evaluate("([h, f]) => window.__veChu(h, f)", [html, mo_ta])
        w, h = rb[0] + self.DEM, rb[1] + self.DEM
        dep = self._chup(w, h)
        # bản phẳng (chỉ màu đặc, không hiệu ứng) để biết vị trí nét chữ -> canh đúng chỗ máy Python đặt chữ
        self.page.evaluate("([h, f]) => window.__veChu(h, f)", ['<div class="dv" style="%scolor:#000">%s</div>' % (base, nd), mo_ta])
        phang = self._chup(w, h)
        kq = (dep, phang.split()[3].getbbox())
        self.cache[key] = kq
        return kq

    # -- lottie, shader: kết xuất chuỗi khung PNG
    def ve_lottie(self, L, goc, fps, dai, thu_muc):
        with open(os.path.join(goc, L["file"]), encoding="utf-8") as fh:
            du_lieu = json.load(fh)
        rong = int(L.get("rong") or du_lieu.get("w", 512))
        cao = int(rong * du_lieu.get("h", 512) / max(du_lieu.get("w", 512), 1))
        self.page.set_viewport_size({"width": max(rong, 64), "height": max(cao, 64)})
        tong, fr = self.page.evaluate("([d, w, h]) => window.__moLottie(d, w, h)", [du_lieu, rong, cao])
        lap = L.get("lap", False)
        toc = float(L.get("toc_do", 1.0))
        n = int(round(dai * fps))
        for i in range(n):
            k = (i / fps) * fr * toc
            k = (k % tong) if lap else min(k, tong - 1)
            self.page.evaluate("k => window.__khungLottie(k)", k)
            self._chup(rong, cao).save(os.path.join(thu_muc, "%05d.png" % i))
        self.page.set_viewport_size({"width": 1200, "height": 800})
        return rong

    def ve_shader(self, L, W, H, fps, dai, thu_muc):
        ma = L.get("ma") or SHADER.get(L.get("kieu", "song-mau"))
        if not ma:
            raise ValueError("Shader '%s' không có. Có: %s" % (L.get("kieu"), ", ".join(SHADER)))
        s = float(L.get("ti_le_ve", 0.5))  # vẽ nhỏ rồi phóng: nền mềm, nhanh hơn nhiều
        rong, cao = max(16, int(W * s)), max(16, int(H * s))
        self.page.set_viewport_size({"width": rong, "height": cao})
        self.page.evaluate("([m, w, h, a, b]) => window.__moShader(m, w, h, a, b)",
                           [ma, rong, cao, _rgb01(L.get("mau1", "#ff375f")), _rgb01(L.get("mau2", "#1a0b3d"))])
        toc = float(L.get("toc_do", 1.0))
        n = int(round(dai * fps))
        for i in range(n):
            self.page.evaluate("t => window.__khungShader(t)", i / fps * toc)
            b = self.page.screenshot(clip={"x": 0, "y": 0, "width": rong, "height": cao})
            Image.open(io.BytesIO(b)).convert("RGB").save(os.path.join(thu_muc, "%05d.jpg" % i), quality=92)
        self.page.set_viewport_size({"width": 1200, "height": 800})
        return rong


class _TreTrinhVe:
    """Mở Chromium khi thật sự cần vẽ (cảnh nào cũng đã lưu thì không mở trình duyệt)."""

    def __init__(self, goc):
        self.goc = goc
        self._tv = None
        self.tam = tempfile.mkdtemp(prefix="motion_web_")

    def _lay(self):
        if self._tv is None:
            self._tv = TrinhVe(self.goc)
        return self._tv

    def __getattr__(self, k):
        return getattr(self._lay(), k)

    def dong(self):
        if self._tv:
            self._tv.dong()
        shutil.rmtree(self.tam, ignore_errors=True)


def _dau_tep(p):
    try:
        st = os.stat(p)
        return "%s|%d|%d" % (os.path.basename(p), st.st_size, int(st.st_mtime))
    except OSError:
        return p + "|thieu"


def ban_may_web():
    """Dấu của máy web (mã motion_web.py): đổi mã thì không dùng lại khung đã vẽ."""
    import hashlib
    with open(os.path.abspath(__file__), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:8]


def gan_may_web(spec_path, thu_muc_luu=None):
    """Chuẩn bị spec cho máy web: lớp lottie/shader -> chuỗi khung; chữ kieu_web -> vẽ bằng trình duyệt. Trả về (spec mới, TrinhVe).
    thu_muc_luu: nơi lưu khung lottie/shader đã vẽ (dùng lại lần sau nếu lớp không đổi) và spec mới."""
    import hashlib
    with open(spec_path, encoding="utf-8") as fh:
        spec = json.load(fh)
    goc = spec.get("thu_muc_goc") or os.path.dirname(os.path.abspath(spec_path))
    k = spec.get("khung", {})
    W, H, fps = int(k.get("rong", 1080)), int(k.get("cao", 1920)), float(k.get("fps", 30))
    tv = _TreTrinhVe(goc)
    noi = thu_muc_luu or tv.tam
    os.makedirs(noi, exist_ok=True)
    M.TRANG_THAI["may_web"] = True  # chữ kieu_web không cần vẽ gần giống nữa
    for ci, C in enumerate(spec["canh"]):
        for li, L in enumerate(C.get("lop", [])):
            if L.get("loai") not in M.LOP_CHI_WEB:
                continue
            bd = float(L.get("bd", 0))
            dai = float(L.get("kt", C["dai"])) - bd
            khoa = json.dumps([L, W, H, fps, round(dai, 4), _dau_tep(os.path.join(goc, L["file"])) if L.get("file") else ""],
                              sort_keys=True, ensure_ascii=False)
            d = os.path.join(noi, "lop_" + hashlib.sha256(khoa.encode("utf-8")).hexdigest()[:20])
            xong = os.path.join(d, "_xong.json")
            if thu_muc_luu and os.path.isfile(xong):
                with open(xong, encoding="utf-8") as fh:
                    rong_ve = json.load(fh)["rong"]
                print("  máy web: dùng lại khung lớp %s cảnh %d" % (L["loai"], ci + 1), flush=True)
            else:
                tam = d + ".dang"
                shutil.rmtree(tam, ignore_errors=True)
                os.makedirs(tam)
                print("  máy web: vẽ lớp %s cảnh %d (%d khung)..." % (L["loai"], ci + 1, int(dai * fps)), flush=True)
                rong_ve = tv.ve_lottie(L, goc, fps, dai, tam) if L["loai"] == "lottie" else tv.ve_shader(L, W, H, fps, dai, tam)
                with open(os.path.join(tam, "_xong.json"), "w", encoding="utf-8") as fh:
                    json.dump({"rong": rong_ve}, fh)
                shutil.rmtree(d, ignore_errors=True)
                os.replace(tam, d)
            if L["loai"] == "lottie":
                L2 = dict(L, loai="chuoi-anh", thu_muc=d)
                L2.setdefault("rong", rong_ve)
            else:
                L2 = dict(L, loai="chuoi-anh", thu_muc=d, rong=W, z=L.get("z", 3.0))
            C["lop"][li] = L2
    spec["thu_muc_goc"] = goc
    p2 = os.path.join(noi, "_spec_web.json")
    with open(p2, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False)

    goc_anh_doan = M.LopChu._anh_doan

    def anh_doan_web(self, s, c):
        kw = self.L.get("kieu_web")
        if not kw:
            return goc_anh_doan(self, s, c)
        key = ("web", s, c)
        if key in self._cache:
            return self._cache[key]
        hex_c = "#%02x%02x%02x" % tuple(c[:3])
        im, bb = tv.ve_chu(s, self.fpath, self.co, hex_c, kw, self.ctx["goc"])
        l, t_, r, b = self.f.getbbox(s, anchor="ls")
        asc, _ = self.f.getmetrics()
        if bb is None:  # chuỗi trắng
            return goc_anh_doan(self, s, c)
        pad = bb[0] - l          # vị trí bút chữ trong ảnh trình duyệt, theo số đo của Pillow
        top = bb[1] - t_ - asc
        if pad < 0 or top < 0:   # lề âm (hiếm): thêm lề cho ảnh
            dx, dy = max(0, -int(pad)) + 1, max(0, -int(top)) + 1
            im2 = Image.new("RGBA", (im.width + dx, im.height + dy), (0, 0, 0, 0))
            im2.paste(im, (dx, dy))
            im, pad, top = im2, pad + dx, top + dy
        spr = M.Sprite(im)
        spr.muc_chu = (pad + l, top + asc + t_, pad + r, top + asc + b)
        spr.chu = s
        kq = (spr, int(round(pad)), int(round(top)))
        self._cache[key] = kq
        return kq

    M.LopChu._anh_doan = anh_doan_web
    return p2, tv


def main(argv=None):
    ap = argparse.ArgumentParser(description="Máy dựng nâng cao (Chromium) cho motion.py")
    sub = ap.add_subparsers(dest="lenh", required=True)
    sub.add_parser("kiem")
    sub.add_parser("mau")
    a = sub.add_parser("dung")
    a.add_argument("spec")
    a.add_argument("--ra", required=True)
    a.add_argument("--chat-luong", choices=["nhap", "chuan", "cao"], default="chuan")
    a.add_argument("--tu", type=float, default=0.0)
    a.add_argument("--den", type=float)
    a.add_argument("--ca-video", action="store_true", help="dựng một mạch, không dùng đoạn đã lưu")
    a.add_argument("--canh", type=int, help="chỉ dựng đoạn quanh cảnh này (đếm từ 1)")
    a = sub.add_parser("xem")
    a.add_argument("spec")
    a.add_argument("--ra")
    a.add_argument("--t")
    g = ap.parse_args(argv)
    if g.lenh == "mau":
        print("Kiểu chữ web (kieu_web):", ", ".join(KIEU_CHU), "| hoặc tự đặt: to, anh, vien, bong, loc, nghieng")
        print("Shader nền (loai: shader, kieu):", ", ".join(SHADER))
        print("Lottie: {\"loai\": \"lottie\", \"file\": \"x.json\", \"rong\": 600, \"lap\": true}")
        return 0
    ok, ly_do = co_trinh_duyet()
    if g.lenh == "kiem":
        if not ok:
            print("Máy dựng web: CHƯA SẴN SÀNG (%s). Máy Python vẫn dùng bình thường." % ly_do)
            return 1
        try:
            tv = TrinhVe(os.getcwd())
            tv.dong()
        except Exception as e:
            print("Máy dựng web: CHƯA SẴN SÀNG (%s)" % e)
            return 1
        print("Máy dựng web: SẴN SÀNG (Chromium mở được, lottie-web %s)" % ("có" if os.path.isfile(os.path.join(WEB, "lottie.min.js")) else "THIẾU"))
        return 0
    if not ok:
        print("! Máy dựng web chưa có (%s): dựng bằng máy Python, chữ kiểu web vẽ gần giống, bỏ qua lớp lottie/shader." % ly_do)
        argv2 = [g.spec, "--ra", g.ra or os.path.splitext(g.spec)[0] + "_xem.jpg"]
        sys.argv = ["motion.py", g.lenh] + argv2 + (["--chat-luong", g.chat_luong] if g.lenh == "dung" else [])
        M.main()
        return 0
    tv = None
    try:
        luu = None
        if g.lenh == "dung":  # lưu khung lottie/shader và đoạn đã dựng riêng cho máy web, cạnh file JSON
            luu = os.path.join(os.path.dirname(os.path.abspath(g.spec)), ".motion_tam",
                               os.path.splitext(os.path.basename(g.spec))[0] + "_web_" + ban_may_web())
        p2, tv = gan_may_web(g.spec, luu)
        D = M.Dung(p2, getattr(g, "chat_luong", "chuan") if g.lenh == "dung" else "nhap")
        D.ctx["may_web"] = True
        if g.lenh == "xem":
            ts = [float(x) for x in g.t.split(",")] if g.t else \
                [D.bd[i] + c.dai * f for i, c in enumerate(D.canh) for f in (0.2, 0.6)]
            ks = []
            for t in ts:
                arr, ci, cam, ch = D.khung(min(max(t, 0), D.tong - 1e-3))
                ks.append(("%s  c%d" % (M.tc(t), ci + 1), Image.fromarray(D.hoan_thien(arr, 0))))
            ra = g.ra or os.path.splitext(g.spec)[0] + "_xem_web.jpg"
            M.to_duyet(ks, ra, cot=3, rong_o=300 if D.H > D.W else 420, tieu_de=os.path.basename(g.spec) + " (máy web)")
            print("Ảnh xem nhanh:", ra)
            return 0
        log_path = os.path.splitext(g.ra)[0] + "_motion_log.json"
        if g.ca_video or g.tu or g.den is not None:
            D.dung_video(g.ra, g.tu, g.den, log_path)
        else:  # theo từng cảnh, tuần tự (trình duyệt chỉ có trong tiến trình này): cảnh không đổi được lấy lại
            D.dung_theo_canh(g.ra, log_path, thu_muc_tam=luu, luong=1, chi_canh=g.canh)
        print("Nhật ký cho bước soát:", log_path)
        return 0
    except Exception as e:
        print("! Máy dựng web lỗi (%s). Dựng lại bằng máy Python..." % e)
        if tv:
            tv.dong()
            tv = None
        sys.argv = ["motion.py", "dung", g.spec, "--ra", g.ra or "ra.mp4", "--chat-luong", getattr(g, "chat_luong", "chuan")]
        M.main()
        return 0
    finally:
        if tv:
            tv.dong()


if __name__ == "__main__":
    sys.exit(main())
