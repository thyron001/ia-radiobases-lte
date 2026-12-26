/* Mapa 3D del visor (three.js + WebGL 2): el mismo mapa 2D puesto sobre el relieve.
   - Terreno: teselas en árbol (como el mapa 2D, hasta el nivel 19) con la altitud de relieve.webp (Copernicus, 30 m).
   - Satélite: las mismas teselas de Esri y el mismo tono; mientras llegan, la foto con que abre el mapa 2D.
   - Capas: cobertura y rásteres se combinan en una textura; la cortina usa dos, una por lado.
   - Límites y vías: se dibujan por tesela con los datos y estilos de mapa.js. Los nombres van en un canvas aparte.
   Trabaja en las coordenadas del tablero (1312 x 780, 1 unidad = unos 30 m). La cámara {z, px, py, az, inc, rel} es la del
   mapa 2D más giro, inclinación y relieve: con los tres en 0 la imagen coincide con la del mapa 2D. */
import * as THREE from "./lib/three-0.180.0/three.module.min.js?v=0.180.0";

THREE.ColorManagement.enabled = false;   // los colores de las operadoras se usan tal cual
const ALTO = { rc: 46, ex: 34 };   // altura mínima de las torres en pantalla (px): de lejos se exageran para que se vean
const FOV = 32 * Math.PI / 180, TAN = Math.tan(FOV / 2), EXAG = 1.6, BASE = 2500, SEG = 32, L = 512;
const sujetar = (v, a, b) => Math.max(a, Math.min(b, v)), suave = (a, b, v) => { const t = sujetar((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const VACIA = new THREE.DataTexture(new Uint8Array(4), 1, 1); VACIA.needsUpdate = true;

const ALTURA = `
uniform highp sampler2D cerca, lejos; uniform vec4 cajaC, cajaL; uniform float rel;
float cub(highp sampler2D t, vec2 uv) {
  vec2 n = vec2(textureSize(t, 0)), q = uv * n - 0.5, i = floor(q), f = q - i; ivec2 m = ivec2(n) - 1;
  vec4 X = vec4(((-0.5*f.x+1.)*f.x-0.5)*f.x, (1.5*f.x-2.5)*f.x*f.x+1., ((-1.5*f.x+2.)*f.x+0.5)*f.x, (0.5*f.x-0.5)*f.x*f.x);
  vec4 Y = vec4(((-0.5*f.y+1.)*f.y-0.5)*f.y, (1.5*f.y-2.5)*f.y*f.y+1., ((-1.5*f.y+2.)*f.y+0.5)*f.y, (0.5*f.y-0.5)*f.y*f.y);
  float s = 0.;
  for (int b = 0; b < 4; b++) for (int a = 0; a < 4; a++) s += X[a] * Y[b] * texelFetch(t, clamp(ivec2(i) + ivec2(a - 1, b - 1), ivec2(0), m), 0).r;
  return s;
}
float altura(vec2 p) {
  vec2 u = (p - cajaC.xy) / cajaC.zw, e = min(u, 1. - u); float k = smoothstep(0., 0.04, min(e.x, e.y));
  float a = 0., b = 0.;
  if (k > 0.) a = cub(cerca, u);
  if (k < 1.) b = cub(lejos, (p - cajaL.xy) / cajaL.zw);
  return mix(b, a, k);
}`;

const TERRENO_V = `
${ALTURA}
uniform vec4 rect; uniform vec3 ojo; varying vec2 P; varying vec2 U; varying float D;
void main() {
  U = position.xy; P = rect.xy + U * rect.zw;
  vec3 w = vec3(P.x, (altura(P) - position.z * rect.z * 0.05) * rel, P.y);
  D = distance(w, ojo); gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
}`;

const TERRENO_F = `
uniform sampler2D texA, texB, lineas, izq, der, sombra, mascara;
uniform vec4 rA, rB, rL, cajaC, cajaL; uniform float tA, tB, mezcla, corte, velo, rel, hayL, fase; uniform vec2 niebla; uniform vec4 onda; uniform float ondaR; uniform sampler2D cobertura;
varying vec2 P; varying vec2 U; varying float D;
// Mismo tono claro del mapa 2D: aclarar() en mapa.js (tono < 0: la foto de inicio ya lo trae)
vec3 satura(vec3 c, float k) { return mix(vec3(dot(c, vec3(0.213, 0.715, 0.072))), c, k); }
vec3 tono(vec3 c, float r) {
  if (r < 0.) return c;
  float a = 0.55 + 0.35 * r; c = clamp(satura(c, a) * (0.82 + 0.12 * r), 0., 1.);
  return clamp(satura(pow(c, vec3(0.62)), 0.9 / a) * 1.2 * vec3(1.02, 1.04, 0.94), 0., 1.);
}
// Ondas de la antena elegida, sobre el terreno. onda: x, y, alcance, fuerza
float ondas() {
  vec2 d = P - onda.xy; float r = length(d) / onda.z; if (r >= 1.) return 0.;
  float g = (fase - r) / 0.147, a = smoothstep(0., 0.1, g) * pow(max(0., 1. - g), 1.6);
  return a * 0.45 * onda.w * (1. - r * r) * smoothstep(0.7, 0.95, texture2D(cobertura, d / (2. * ondaR) + 0.5).a);   // solo dentro de la cobertura alta
}
void main() {
  vec3 c = vec3(0.);
  if (mezcla < 1.) c = tono(texture2D(texA, rA.xy + U * rA.zw).rgb, tA);
  if (tA < 0. && mezcla < 1.) { vec2 z = rA.xy + U * rA.zw; z = min(z, 1. - z); if (min(z.x, z.y) < 0.) c = vec3(0.41, 0.42, 0.26); }   // fuera de la foto, un tono parejo
  if (mezcla > 0.) c = mix(c, tono(texture2D(texB, rB.xy + U * rB.zw).rgb, tB), mezcla);
  vec2 u = (P - cajaC.xy) / cajaC.zw, e = min(u, 1. - u); float dentro = step(0., min(e.x, e.y));
  vec4 o = texture2D(der, u); if (corte > 0.) { vec4 i = texture2D(izq, u); if (gl_FragCoord.x < corte) o = i; } o *= dentro;
  c = c * (1. - o.a) + o.rgb;
  float s = mix(0.5, texture2D(sombra, u).r, dentro * smoothstep(0., 0.04, min(e.x, e.y)));
  c *= 1. + (s - 0.5) * (s < 0.5 ? 0.75 : 1.1) * rel;   // sombras suaves: el relieve se lee sin apagar el mapa
  if (onda.w > 0.) c = mix(c, vec3(1.), ondas());
  if (hayL > 0.) { vec4 l = texture2D(lineas, rL.xy + U * rL.zw); c = c * (1. - l.a) + l.rgb; }
  if (velo > 0.) c = mix(c, vec3(0.02, 0.055, 0.11), 0.74 * velo * (1. - dentro * smoothstep(0.35, 0.65, texture2D(mascara, u).r)));
  vec2 g = (P - cajaL.xy) / cajaL.zw; g = min(g, 1. - g);
  float a = 1. - rel * max(smoothstep(niebla.x, niebla.y, D), 1. - smoothstep(0., 0.1, min(g.x, g.y)));
  gl_FragColor = vec4(c * a, a);
}`;

/* Imagen -> textura. Todo va sin voltear: v = 0 es el norte */
async function bitmap(url, premultiplicar) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + " " + r.status);
  return createImageBitmap(await r.blob(), { premultiplyAlpha: premultiplicar ? "premultiply" : "none", colorSpaceConversion: "none" });
}
function textura(img, mips, aniso) {
  const t = new THREE.Texture(img); t.flipY = false; t.generateMipmaps = mips; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  t.anisotropy = aniso || 1; t.needsUpdate = true;
  t.onUpdate = () => { if (img.close) img.close(); t.onUpdate = null; };   // ya está en la GPU: se libera la copia
  return t;
}

export class Mapa3D {
  static async crear(caja, cfg) { const m = new Mapa3D(caja, cfg); try { await m.cargar(); } catch (e) { m.fin(); throw e; } return m; }

  constructor(caja, cfg) {
    Object.assign(this, cfg);                       // mapa (el 2D), cerca, lejos, foto, ext, quieto, alCambiar
    this.el = caja;
    const m = this.mapa; m.avisar = () => this.sucio();
    this.K = m.K; this.Ky = m.Ky; this.X0 = m.X0; this.Y0 = m.Y0; this.cx = m.cx; this.cy = m.cy;
    const [x, y, w, h] = this.ext; this.extL = [x - w / 2, y - h / 2, w * 2, h * 2];
    const lat = (m.marco[1] + m.marco[3]) / 2 * Math.PI / 180;
    this.u = EXAG / (360 / this.K * 111320 * Math.cos(lat));   // metros de altitud -> unidades del tablero
    this.r = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    if (!this.r.capabilities.isWebGL2) throw new Error("sin WebGL 2");
    this.r.debug.checkShaderErrors = false; this.r.autoClear = false; this.r.setClearColor(0, 0);
    this.aniso = Math.min(4, this.r.capabilities.getMaxAnisotropy());
    this.cv = document.createElement("canvas"); this.cv.className = "rotulos"; this.g = this.cv.getContext("2d");
    caja.append(this.r.domElement, this.cv);
    this.r.domElement.addEventListener("webglcontextlost", (e) => { e.preventDefault(); this.perdido = true; if (this.alPerder) this.alPerder(); });
    this.esc = new THREE.Scene(); this.c = new THREE.PerspectiveCamera(32, 1, 1, 1000); this.c.matrixAutoUpdate = false;
    this.nodos = new Map(); this.cola = []; this.bajando = 0; this.cuadroN = 0; this.mallas = [];
    this.caps = new Map(); this.act = false; this.velo = 0; this.rot = []; this.tR = 0; this.tor = []; this.verL = 0; this.op = { lim: true, vias: true };
    this.topeD = 1.5; this.ro = new ResizeObserver(() => { this.W = 0; this.alCambiar(); }); this.ro.observe(caja);
  }
  fin() {
    this.muerto = true; this.mapa.avisar = null; if (this.hilo) this.hilo.terminate(); cancelAnimationFrame(this.raf); this.ro.disconnect();
    for (const n of this.nodos.values()) this.soltar(n);
    this.r.dispose(); this.r.forceContextLoss(); this.r.domElement.remove(); this.cv.remove();
  }

  // ---------- preparación ----------
  async cargar() {
    // El relieve y sus sombras los calcula el hilo aparte
    this.trazando = 0; this.hilo = new Worker(this.hiloUrl);
    const abs = (u) => new URL(u, location.href).href, rel = new Promise((ok, mal) => {
      this.hilo.onerror = (e) => mal(new Error("hilo del mapa 3D: " + e.message));
      this.hilo.onmessage = ({ data: d }) => { if (d.t === "lineas") this.llegaron(d); else if (d.t === "relieve") ok(d); else mal(new Error(d.error)); };
    });
    this.hilo.postMessage({ t: "relieve", cerca: abs(this.cerca), lejos: abs(this.lejos), base: BASE, u: this.u, ext: this.ext, limite: this.limite });
    const [d, f] = await Promise.all([rel, bitmap(this.foto)]), c = d.cerca, l = d.lejos;
    for (const m of [c, l]) { m.t = new THREE.DataTexture(m.a, m.w, m.h, THREE.RedFormat, THREE.FloatType); m.t.needsUpdate = true; }
    const som = new THREE.DataTexture(d.sombra, c.w, c.h, THREE.RedFormat); som.unpackAlignment = 1; som.generateMipmaps = true;
    som.minFilter = THREE.LinearMipmapLinearFilter; som.magFilter = THREE.LinearFilter; som.anisotropy = this.aniso; som.needsUpdate = true;
    this.hc = c; this.hl = l; this.tFoto = textura(f, true, this.aniso);
    const v4 = (a) => new THREE.Vector4(...a);
    this.comun = { cerca: { value: c.t }, lejos: { value: l.t }, cajaC: { value: v4(this.ext) }, cajaL: { value: v4(this.extL) }, rel: { value: 0 } };
    this.rt = [0, 1].map(() => new THREE.WebGLRenderTarget(2050, 1440, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: this.aniso }));
    this.uT = Object.assign({ rect: { value: v4([0, 0, 1, 1]) }, ojo: { value: new THREE.Vector3() }, texA: { value: VACIA }, texB: { value: VACIA }, lineas: { value: VACIA },
      izq: { value: this.rt[0].texture }, der: { value: this.rt[1].texture }, sombra: { value: som }, mascara: { value: VACIA },
      rA: { value: v4([0, 0, 1, 1]) }, rB: { value: v4([0, 0, 1, 1]) }, rL: { value: v4([0, 0, 1, 1]) }, tA: { value: 0 }, tB: { value: 0 }, mezcla: { value: 0 },
      corte: { value: -1 }, velo: { value: 0 }, hayL: { value: 0 }, fase: { value: 0 }, onda: { value: new THREE.Vector4() }, ondaR: { value: 1 }, cobertura: { value: VACIA }, niebla: { value: new THREE.Vector2(1, 2) } }, this.comun);
    this.mat = new THREE.ShaderMaterial({ uniforms: this.uT, vertexShader: TERRENO_V, fragmentShader: TERRENO_F, blending: THREE.NoBlending, side: THREE.DoubleSide });
    this.geo = this.rejilla();
    // Combinador de capas: un rectángulo por imagen
    this.escC = new THREE.Scene(); this.camC = new THREE.Camera();
    this.matC = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, transparent: true, premultipliedAlpha: true, uniforms: { t: { value: VACIA }, r: { value: v4([0, 0, 1, 1]) }, op: { value: 1 } },
      vertexShader: "uniform vec4 r; varying vec2 U; void main() { U = uv; gl_Position = vec4((r.xy + uv * r.zw) * 2. - 1., 0., 1.); }",
      fragmentShader: "uniform sampler2D t; uniform float op; varying vec2 U; void main() { gl_FragColor = texture2D(t, U) * op; }", side: THREE.DoubleSide });
    this.cuad = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), this.matC); this.cuad.frustumCulled = false; this.escC.add(this.cuad);
    this.raices = []; const Z = 9, e = 2 ** Z, [x, y, w, h] = this.extL;
    for (let j = Math.floor((y - this.Y0) / this.Ky * e); j <= (y + h - this.Y0) / this.Ky * e; j++)
      for (let i = Math.floor((x - this.X0) / this.K * e); i <= (x + w - this.X0) / this.K * e; i++) this.raices.push(this.nodo(Z, i, j, null));
    // El horizonte: pocas teselas grandes que siempre quedan debajo de las demás
    this.fijas = this.raices.flatMap((n) => [0, 1, 2, 3].map((i) => this.nodo(10, n.x * 2 + i % 2, n.y * 2 + (i >> 1), n))).filter((n) => n.X < x + w && n.Y < y + h && n.X + n.w > x && n.Y + n.h > y);
    this.armarTorres(); this.malla(0);
    // Se deja todo listo antes de mostrarlo: programas compilados sin bloquear la página y texturas en la GPU, una por cuadro
    const r = this.r, p1 = r.compileAsync(this.esc, this.c); r.setRenderTarget(this.rt[0]); const p2 = r.compileAsync(this.escC, this.camC); r.setRenderTarget(null); await Promise.all([p1, p2]);
    for (const t of [c.t, l.t, som, this.tFoto]) { await new Promise((s) => setTimeout(s, 20)); if (this.muerto) return; r.initTexture(t); }
    this.combinar(); this.mallas[0].visible = false;
  }
  malla(i) {
    if (this.mallas[i]) return this.mallas[i];
    const m = this.mallas[i] = new THREE.Mesh(this.geo, this.mat); m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = 1; this.esc.add(m);
    m.onBeforeRender = () => {
      const n = m.n, v = n.v, u = this.uT; u.rect.value.set(n.X, n.Y, n.w, n.h); u.texA.value = v.A; u.rA.value.set(...v.rA); u.tA.value = v.tA; u.mezcla.value = v.m;
      u.texB.value = v.m ? v.B : VACIA; u.tB.value = v.tB || 0; u.hayL.value = v.L ? 1 : 0; u.lineas.value = v.L || VACIA; if (v.L) u.rL.value.set(...v.rL); this.mat.uniformsNeedUpdate = true;
    };
    return m;
  }
  rejilla() {                                       // cuadrícula de SEG x SEG con faldones que tapan las juntas entre niveles
    const p = [], ix = [], n = SEG + 1;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) p.push(i / SEG, j / SEG, 0);
    for (let j = 0; j < SEG; j++) for (let i = 0; i < SEG; i++) { const a = j * n + i; ix.push(a, a + n, a + 1, a + 1, a + n, a + n + 1); }
    for (const f of [(k) => k, (k) => SEG * n + k, (k) => k * n, (k) => k * n + SEG]) for (let k = 0; k < n; k++) {
      const a = f(k), b = p.length / 3; p.push(p[a * 3], p[a * 3 + 1], 1);
      if (k < SEG) ix.push(a, b, f(k + 1), f(k + 1), b, b + 1);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); return g;
  }

  // ---------- altura y cámara ----------
  bil(m, u, v) {
    const x = sujetar(u * m.w - 0.5, 0, m.w - 1.001), y = sujetar(v * m.h - 0.5, 0, m.h - 1.001), i = x | 0, j = y | 0, f = x - i, g = y - j, o = j * m.w + i, a = m.a;
    return (a[o] * (1 - f) + a[o + 1] * f) * (1 - g) + (a[o + m.w] * (1 - f) + a[o + m.w + 1] * f) * g;
  }
  cub(m, u, v) {
    const x = u * m.w - 0.5, y = v * m.h - 0.5, i = Math.floor(x), j = Math.floor(y), p = (f) => [((-0.5 * f + 1) * f - 0.5) * f, (1.5 * f - 2.5) * f * f + 1, ((-1.5 * f + 2) * f + 0.5) * f, (0.5 * f - 0.5) * f * f];
    const X = p(x - i), Y = p(y - j); let s = 0;
    for (let b = 0; b < 4; b++) for (let a = 0; a < 4; a++) s += X[a] * Y[b] * m.a[sujetar(j + b - 1, 0, m.h - 1) * m.w + sujetar(i + a - 1, 0, m.w - 1)];
    return s;
  }
  alto(X, Y, fino) {                                // la misma cuenta del shader, sin el factor de relieve
    const c = this.ext, l = this.extL, u = (X - c[0]) / c[2], v = (Y - c[1]) / c[3], k = suave(0, 0.04, Math.min(u, v, 1 - u, 1 - v)), f = fino ? "cub" : "bil";
    if (k >= 1) return this[f](this.hc, u, v);
    const h = this[f](this.hl, (X - l[0]) / l[2], (Y - l[1]) / l[3]);
    return k <= 0 ? h : h + (this[f](this.hc, u, v) - h) * k;
  }
  medir() {
    const W = this.W || this.el.clientWidth, H = this.W ? this.H : this.el.clientHeight; if (!W || !H) return false;   // leer el tamaño obliga a recalcular la página: solo si cambió
    const s = parseFloat(this.mapa.w.style.getPropertyValue("--s")) || 1, dpr = Math.min(this.topeD, devicePixelRatio || 1);
    this.inv = parseFloat(this.mapa.w.style.getPropertyValue("--inv")) || 1;
    if (W === this.Wr && H === this.Hr && s === this.s && dpr === this.dpr) { this.W = W; this.H = H; return true; }
    Object.assign(this, { W: W, H: H, Wr: W, Hr: H, s: s, dpr: dpr, esT: sujetar(H / 740, 0.75, 1.15) }); this.r.setPixelRatio(dpr); this.r.setSize(W, H, false);
    this.cv.width = Math.round(W * dpr); this.cv.height = Math.round(H * dpr); return true;
  }
  base(cam) {                                       // ojo y ejes de la cámara para un estado {z, px, py, az, inc, rel}
    const D = this.H / (this.s * cam.z) / 2 / TAN, X = this.cx - cam.px / cam.z, Y = this.cy - cam.py / cam.z, q = D * 0.12;
    let h = 0; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) h += this.alto(X + i * q, Y + j * q) / 9;   // altura media: la cámara no da saltos
    h *= cam.rel;
    const sa = Math.sin(cam.az), ca = Math.cos(cam.az), si = Math.sin(cam.inc), ci = Math.cos(cam.inc);
    const o = [X + sa * si * D, h + ci * D, Y + ca * si * D], piso = this.alto(o[0], o[2]) * cam.rel + D * 0.06;
    let f, d = D;
    if (cam.rel > 0 && o[1] < piso) { o[1] = piso; f = [X - o[0], h - o[1], Y - o[2]]; d = Math.hypot(...f); f = f.map((v) => v / d); }   // no se mete bajo una loma
    else f = [-sa * si, -ci, -ca * si];
    const r = [ca, 0, -sa], a = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    return { o: o, f: f, r: r, a: a, D: d, X: X, Y: Y, rel: cam.rel };
  }
  /* Punto del mundo -> tablero {x, y, d}; d: distancia en el eje de la vista */
  proy(b, X, h, Y) {
    const x = X - b.o[0], y = h - b.o[1], z = Y - b.o[2], d = x * b.f[0] + y * b.f[1] + z * b.f[2], k = this.H / 2 / TAN / this.s / Math.max(d, 1e-3);
    return { x: this.cx + (x * b.r[0] + z * b.r[2]) * k, y: this.cy - (x * b.a[0] + y * b.a[1] + z * b.a[2]) * k, d: d };
  }
  rayo(b, x, y) {
    const k = 2 * TAN * this.s / this.H, u = (x - this.cx) * k, v = (this.cy - y) * k, d = [0, 1, 2].map((i) => b.f[i] + b.r[i] * u + b.a[i] * v), l = Math.hypot(...d);
    return d.map((c) => c / l);
  }
  /* Punto del terreno bajo una posición del tablero, o null si ahí hay cielo */
  suelo(cam, x, y) {
    const b = this.base(cam), d = this.rayo(b, x, y), en = (t) => b.o[1] + d[1] * t - this.alto(b.o[0] + d[0] * t, b.o[2] + d[2] * t) * b.rel;
    let t = 0, a = 0;
    for (let i = 0; i < 160 && t < 6000; i++) {
      const h = en(t);
      if (h <= 0) { for (let j = 0; j < 14; j++) { const m = (a + t) / 2; if (en(m) > 0) a = m; else t = m; } return { X: b.o[0] + d[0] * t, Y: b.o[2] + d[2] * t, h: b.o[1] + d[1] * t }; }
      a = t; t += Math.max(b.D * 0.012, h * 0.5);
    }
    return null;
  }
  enPlano(cam, x, y, h) {                           // el mismo rayo contra un plano horizontal: para arrastrar
    const b = this.base(cam), d = this.rayo(b, x, y); if (d[1] > -0.03) return null;
    const t = (h - b.o[1]) / d[1]; return t > 0 && t < b.D * 8 ? { X: b.o[0] + d[0] * t, Y: b.o[2] + d[2] * t } : null;
  }
  /* Inclinación para mirar un sitio desde el giro az: casi a ras del suelo, y más alta solo si una loma lo tapa */
  despejada(X, Y, z, az) {
    const D = this.H / (this.s * z) / 2 / TAN, h = this.alto(X, Y, true), a = Math.max(1.9, ALTO.ex * this.esT * D * 2 * TAN / this.H) * 0.6;
    const libre = (az, inc) => {                    // ¿se ve la antena desde donde quedaría la cámara?
      const o = this.base({ z: z, px: (this.cx - X) * z, py: (this.cy - Y) * z, az: az, inc: inc, rel: 1 }).o, dx = o[0] - X, dy = o[1] - h - a, dz = o[2] - Y;
      for (let j = 1; j <= 24; j++) { const t = j / 24; if (this.alto(X + dx * t, Y + dz * t) > h + a + dy * t - 0.01 * D * t) return false; }
      return true;
    };
    for (let inc = 1.46; inc > 0.8; inc -= 0.04) if (libre(az - 0.12, inc) && libre(az, inc) && libre(az + 0.12, inc)) return inc;
    return 0.8;
  }
  tapado(X, h, Y) {                                 // ¿hay una loma entre el punto y la cámara?
    const o = this.b.o, dx = o[0] - X, dy = o[1] - h, dz = o[2] - Y, l = Math.hypot(dx, dy, dz); if (this.b.rel < 0.5) return false;
    for (let i = 1; i <= 22; i++) { const t = (i / 22) ** 2 * 0.95; if (h + dy * t < this.alto(X + dx * t, Y + dz * t) * this.b.rel - 0.002 * l * t) return true; }
    return false;
  }

  // ---------- teselas ----------
  nodo(Z, x, y, padre) {
    const k = Z + "/" + x + "/" + y; let n = this.nodos.get(k); if (n) return n;
    const e = 2 ** Z, X = this.X0 + x / e * this.K, Y = this.Y0 + y / e * this.Ky, w = this.K / e, h = this.Ky / e; let a = 1e9, b = -1e9;
    const q = Z < 14 ? 6 : Z < 16 ? 4 : 3;
    for (let j = 0; j <= q; j++) for (let i = 0; i <= q; i++) { const v = this.alto(X + w * i / q, Y + h * j / q); if (v < a) a = v; if (v > b) b = v; }
    const m = Math.min(w * 0.12, 12) + 0.5;
    n = { k: k, Z: Z, x: x, y: y, X: X, Y: Y, w: w, h: h, a: a - m, b: b + m, padre: padre, t: null, est: 0, uso: 0, mez: 0, lin: null, linV: -1 };
    this.nodos.set(k, n); return n;
  }
  elegir() {
    const o = this.b.o, rel = this.b.rel, pf = this.H / 2 / TAN, tope = 256 * 1.45 / Math.min(1.25, this.dpr), hojas = [], cx = this.extL, far = this.uT.niebla.value.y, caja = new THREE.Box3();
    const ver = (n) => {
      if (n.X > cx[0] + cx[2] || n.Y > cx[1] + cx[3] || n.X + n.w < cx[0] || n.Y + n.h < cx[1]) return;
      caja.min.set(n.X, n.a * rel, n.Y); caja.max.set(n.X + n.w, n.b * rel, n.Y + n.h);
      if (!this.fr.intersectsBox(caja)) return;
      const dx = Math.max(n.X - o[0], 0, o[0] - n.X - n.w), dz = Math.max(n.Y - o[2], 0, o[2] - n.Y - n.h), dy = Math.max(n.a * rel - o[1], 0, o[1] - n.b * rel), d = Math.max(0.01, Math.hypot(dx, dy, dz));
      if (rel > 0.5 && d > far) return;
      n.uso = this.cuadroN; n.d = d;
      if (n.Z < 19 && n.w * pf / d > tope) { for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) ver(this.nodo(n.Z + 1, n.x * 2 + i, n.y * 2 + j, n)); return; }
      hojas.push(n);
    };
    this.raices.forEach(ver); hojas.sort((a, b) => a.d - b.d); this.hojas = hojas;
  }
  enFoto(n) { const e = this.ext; return n.X >= e[0] && n.Y >= e[1] && n.X + n.w <= e[0] + e[2] && n.Y + n.h <= e[1] + e[3]; }
  pedirTeselas() {
    this.cola = this.fijas.filter((n) => n.est === 0); const antes = new Set();
    for (let n of this.hojas) {
      // De lejos basta la foto con que abre el mapa, igual que en 2D
      if (n.Z < 13 && this.enFoto(n)) continue;
      while (n && n.est === 3) n = n.padre;         // Esri no tiene ese nivel: se usa el anterior
      if (n && n.est === 0) this.cola.push(n);
      // Donde no hay nada parecido, primero una tesela tres niveles más general: cubre 64 de golpe
      let m = n && n.padre, k = 0; while (m && !m.t && !m.img && k < 3) { k++; if (k < 3) m = m.padre; }
      if (m && k === 3 && m.est === 0 && m.Z > 11) antes.add(m);
    }
    if (antes.size) this.cola = [...antes, ...this.cola.filter((n) => !antes.has(n))];
    if (!this.enMov) for (const n of this.hojas) for (let m = n.padre; m && m.Z > 12; m = m.padre) if (m.est === 0 && !this.cola.includes(m)) this.cola.push(m);   // los niveles de encima, para cuando se aleje
    this.bajar();
  }
  bajar() {
    while (this.bajando < (this.enMov && !this.paseo ? 6 : 16) && this.cola.length) {
      const n = this.cola.shift(); if (n.est || (this.enMov && n.uso < this.cuadroN - 1 && !this.fijas.includes(n))) continue; n.est = 1; this.bajando++;
      bitmap(`https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${n.Z}/${n.y}/${n.x}?blankTile=false`)
        .then((b) => { if (this.muerto) return b.close(); n.img = b; n.est = 2; }, () => { n.est = 3; })
        .finally(() => { this.bajando--; if (this.muerto) return; if (n.est === 3) this.pedirTeselas(); this.bajar(); this.sucio(); });
    }
  }
  /* Subir texturas a la GPU es lo que más frena. En movimiento entra una cada tanto y solo si los cuadros van a tiempo;
     lo demás espera a que el mapa se detenga. Primero las de adelante */
  subir(t, dt) {
    const mov = this.enMov, espera = dt > 21 ? 280 : this.paseo ? 32 : 60;   // paseo: dando vueltas a una antena
    if (mov && t - (this.tS || 0) < espera) return true;
    let k = mov ? 1 : 3; const listo = () => { this.tS = t; return --k <= 0 || performance.now() - t > 8; };
    const foto = (n) => { n.t = textura(n.img, true, this.aniso); this.r.initTexture(n.t); n.img = null; n.mez = 0; n.t0 = 0; return listo(); };
    const trazo = (n) => { if (n.lin) n.lin.dispose(); n.lin = textura(n.linImg, true, this.aniso); this.r.initTexture(n.lin); n.linImg = null; return listo(); };
    for (const n of this.hojas) { if (n.img && foto(n)) return true; if (n.linImg && trazo(n)) return true; }
    if (mov) return true;
    for (const n of this.fijas) if (n.img && foto(n)) return true;
    for (const n of this.hojas) for (let m = n.padre; m; m = m.padre) { if (m.img && foto(m)) return true; if (m.linImg && trazo(m)) return true; }
    return false;
  }
  soltar(n) { if (n.img) { n.img.close(); n.img = null; } if (n.t) { n.t.dispose(); } if (n.lin) n.lin.dispose(); if (n.linImg) { n.linImg.close(); n.linImg = null; } n.t = n.lin = null; n.est = n.est === 3 ? 3 : 0; n.linV = n.linL = -1; }
  limpiar() {
    const v = [...this.nodos.values()].filter((n) => (n.t || n.lin || n.img || n.linImg) && n.uso < this.cuadroN && !this.fijas.includes(n)); if (v.length < 260) return;
    v.sort((a, b) => a.uso - b.uso).slice(0, v.length - 180).forEach((n) => this.soltar(n));
  }
  sub(n, m) { const k = 2 ** (n.Z - m.Z); return [n.x / k - m.x, n.y / k - m.y, 1 / k, 1 / k]; }   // recorte de n dentro de su antecesor m
  /* La imagen de abajo (antecesor o foto) y la propia, que aparece con un fundido */
  vestir(n, t) {
    const v = n.v = n.v || {}; let sigue = false;
    let m = n.padre; while (m && !m.t) m = m.padre;
    const e = this.ext;
    if (m && !(m.Z < 13 && this.enFoto(n))) { v.A = m.t; v.rA = this.sub(n, m); v.tA = this.tonoZ(m.Z); }
    else { v.A = this.tFoto; v.rA = [(n.X - e[0]) / e[2], (n.Y - e[1]) / e[3], n.w / e[2], n.h / e[3]]; v.tA = -1; }
    if (n.t) {
      n.t0 = n.t0 || t; n.mez = this.quieto ? 1 : Math.min(1, (t - n.t0) / 250); if (n.mez < 1) sigue = true;
      v.B = n.t; v.tB = this.tonoZ(n.Z); v.m = n.mez;
    } else v.m = 0;
    m = n; while (m && !m.lin) m = m.padre;
    if (m && n.Z - m.Z > 3) m = null;               // muy ampliadas, las líneas estorban: se espera a las propias
    v.L = m && m.lin; if (m) v.rL = this.sub(n, m);
    return sigue;
  }
  tonoZ(Z) { return sujetar((Z - 13) / 4, 0, 1); }

  // ---------- límites y vías, por tesela ----------
  opciones(o) { if (o.lim !== this.op.lim || o.vias !== this.op.vias) { this.op = o; this.verL++; this.tR = 0; this.sucio(); } }
  /* Las dibuja el hilo aparte (mapa3d-hilo.js) y llegan como imagen: aquí solo se piden */
  pedirLineas() {
    if (this.dV && this.mapa.v !== this.dV) this.verL++;   // llegaron más vías
    const m = this.mapa, ver = this.verL * 4 + (m.v.length ? 1 : 0) + (m.lim.length ? 2 : 0), tope = this.enMov ? (this.paseo ? 3 : 1) : 4;
    if (ver !== this._verT) { this._verT = ver; this.tR = 0; }
    if (m.v !== this.dV || m.lim !== this.dL || this.foco !== this.dF) {
      const d = { t: "datos", foco: this.foco ? m.parrL[m.par] || [] : null };
      if (m.v !== this.dV) d.v = m.v.map((r) => ({ c: r.c, q: r.q, x0: r.x0, y0: r.y0, x1: r.x1, y1: r.y1 }));
      if (m.lim !== this.dL) d.lim = m.lim.map((l) => ({ l: l.l, w: l.w, d: l.d }));
      this.hilo.postMessage(d); this.dV = m.v; this.dL = m.lim; this.dF = this.foco;
    }
    const e = this.ext, pedir = (n) => {
      if (n.linV === ver) return; n.linV = ver;
      if (n.X > e[0] + e[2] || n.Y > e[1] + e[3] || n.X + n.w < e[0] || n.Y + n.h < e[1]) { n.linL = ver; return; }
      this.trazando++;
      this.hilo.postMessage({ t: "lineas", k: n.k, ver: ver, n: { X: n.X, Y: n.Y, w: n.w, h: n.h, Z: n.Z }, dpr: this.dpr, s: this.s, K: this.K, op: this.op, lado: L });
    };
    for (const n of this.hojas) { if (this.trazando >= tope) return; pedir(n); }
    if (!this.enMov) for (const n of this.hojas) for (let m = n.padre; m && m.Z > 10; m = m.padre) { if (this.trazando >= tope) return; pedir(m); }   // para cuando se aleje
  }
  llegaron({ k, ver, img }) {
    this.trazando--; const n = this.nodos.get(k); if (this.muerto) { if (img) img.close(); return; }
    if (ver !== this._verT) { if (img) img.close(); }
    else { if (n.linImg) n.linImg.close(); n.linImg = img; if (!img) { if (n.lin) n.lin.dispose(); n.lin = null; } n.linL = ver; }
    this.sucio();
  }

  // ---------- cobertura y rásteres ----------
  /* capas: [{url, op, k, caja}] en orden de dibujo; act: la cortina está a la vista */
  capas(lista, act) {
    if (act !== this.act) { this.act = act; this.capS = true; }
    const vistas = new Set();
    lista.forEach((l, i) => {
      if (!l.url) return; vistas.add(l.url);
      let c = this.caps.get(l.url); if (!c) { if (!l.op) return; this.caps.set(l.url, c = { op: 0, t: null }); }
      c.k = l.k; c.caja = l.caja; c.i = i;
      if (c.meta !== l.op) { c.de = c.op; c.meta = l.op; c.t0 = 0; this.capS = true; }
      if (!c.pide && l.op) { c.pide = true; bitmap(l.url, true).then((b) => { if (this.muerto) return; c.t = textura(b, false); c.op = c.de = 0; c.t0 = 0; this.capS = true; this.sucio(); }, () => { c.pide = false; }); }
    });
    for (const [u, c] of this.caps) if (!vistas.has(u) && c.meta) { c.de = c.op; c.meta = 0; c.t0 = 0; this.capS = true; }
    if (this.capS) this.sucio();
  }
  listas() { for (const c of this.caps.values()) if (c.meta && (!c.t || c.op < c.meta)) return false; return true; }
  animarCapas(t) {
    if (!this.capS) return false; let sigue = false;
    for (const c of this.caps.values()) {
      if (!c.t || c.op === c.meta) continue;
      c.t0 = c.t0 || t; const k = this.quieto || this.deUna ? 1 : Math.min(1, (t - c.t0) / 500); c.op = c.de + (c.meta - c.de) * (1 - (1 - k) ** 3);
      if (k < 1) sigue = true; else c.op = c.meta;
    }
    this.combinar(); this.capS = sigue; return sigue;
  }
  combinar() {
    const e = this.ext, u = this.matC.uniforms, r = this.r, v = [...this.caps.values()].filter((c) => c.t && c.op > 0).sort((a, b) => a.i - b.i);
    for (const lado of this.act ? [0, 1] : [1]) {
      r.setRenderTarget(this.rt[lado]); r.clear();
      const cs = v.filter((c) => !this.act || c.k !== (lado ? "cov" : "prop"));
      cs.forEach((c, i) => {
        u.t.value = c.t; u.op.value = c.op; u.r.value.set((c.caja[0] - e[0]) / e[2], (c.caja[1] - e[1]) / e[3], c.caja[2] / e[2], c.caja[3] / e[3]);
        this.matC.uniformsNeedUpdate = true; r.render(this.escC, this.camC);
      });
    }
    r.setRenderTarget(null);
  }

  // ---------- parroquia elegida ----------
  enfocar() {                                       // sigue al mapa 2D, que lleva la animación del velo
    const m = this.mapa;
    if (m.foco !== this.foco) {
      this.foco = m.foco; this.verL++; this.tR = 0;
      if (this.foco) {
        const c = document.createElement("canvas"); c.width = 2050; c.height = 1440; const g = c.getContext("2d"), e = this.ext;
        g.fillRect(0, 0, 2050, 1440); g.setTransform(2050 / e[2], 0, 0, 1440 / e[3], -e[0] * 2050 / e[2], -e[1] * 1440 / e[3]); g.fillStyle = "#FFF"; g.fill(this.foco);
        if (this.tM) this.tM.dispose(); this.tM = this.uT.mascara.value = textura(c, true);
      }
    }
    this.uT.velo.value = m.velo;
  }

  // ---------- torres ----------
  armarTorres() {
    // Dos modelos: de cerca, celosía fina; de lejos, la misma torre con pocas vigas gruesas para que se lea en pequeño
    const e = [[1, 1], [1, -1], [-1, -1], [-1, 1]], torre = (ys, pata, cruz, base, panel) => {
      const p = [], n = [], ix = [], op = [], viga = (a, b, g, esPanel) => {   // prisma sin tapas: 8 triángulos
        const A = new THREE.Vector3(...a), d = new THREE.Vector3(...b).sub(A), Q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()), v = new THREE.Vector3(), N = new THREE.Vector3();
        for (let c = 0; c < 4; c++) {
          const o = p.length / 3, w = c * Math.PI / 2, x = Math.cos(w), z = Math.sin(w); N.set(x, 0, z).applyQuaternion(Q);
          for (const [l, y] of [[-1, 0], [1, 0], [-1, 1], [1, 1]]) { v.set((x - z * l) * g / 2, 0, (z + x * l) * g / 2).applyQuaternion(Q).add(A).addScaledVector(d, y); p.push(v.x, v.y, v.z); n.push(N.x, N.y, N.z); op.push(esPanel || 0); }
          ix.push(o, o + 2, o + 1, o + 1, o + 2, o + 3);
        }
      };
      const r = (y) => base * (1 - 0.78 * y), q = (i, y) => [e[i % 4][0] * r(y), y, e[i % 4][1] * r(y)];
      for (let i = 0; i < 4; i++) {
        viga(q(i, -0.08), q(i, 1), pata);
        for (let k = 0; k < ys.length - 1; k++) { viga(q(i, ys[k]), q(i + 1, ys[k + 1]), cruz); viga(q(i + 1, ys[k]), q(i, ys[k + 1]), cruz); viga(q(i, ys[k + 1]), q(i + 1, ys[k + 1]), cruz); }
      }
      for (let i = 0; i < 3; i++) { const a = i * 2.094, x = Math.sin(a) * panel * 1.35, z = Math.cos(a) * panel * 1.35; viga([x, 0.7, z], [x, 0.87, z], panel, 0.5); viga([x, 0.87, z], [x, 1.04, z], panel, 1); }   // tres paneles, en dos mitades
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(n, 3)); g.setAttribute("panel", new THREE.Float32BufferAttribute(op, 1)); g.setIndex(ix); return g;
    };
    const celosia = torre([0, 0.26, 0.47, 0.64, 0.78, 0.89, 1], 0.021, 0.011, 0.14, 0.075), lejana = torre([0, 0.42, 0.74], 0.042, 0.024, 0.19, 0.12);
    // El tamaño de cada torre lo calcula la GPU: así sus datos solo se envían cuando cambian y no en cada cuadro
    this.uTo = { rel: this.comun.rel, pf: { value: 1 } };
    const inst = (n) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(600 * n), n); a.setUsage(THREE.DynamicDrawUsage); return a; };
    this.aT = { sitio: inst(4), talla: inst(3), tinte: inst(4) };   // x, altitud, y, alto real | alto mínimo en pantalla, aparición, es nueva | color
    this.insT = [celosia, lejana].map((g, j) => {
      const q = new THREE.InstancedBufferGeometry(); q.index = g.index; Object.assign(q.attributes, g.attributes, this.aT); q.instanceCount = 0;
      const mat = new THREE.ShaderMaterial({ uniforms: { rel: this.uTo.rel, pf: this.uTo.pf, cual: { value: j } }, transparent: true, premultipliedAlpha: true,
        vertexShader: `attribute vec4 sitio, tinte; attribute vec3 talla; attribute float panel; uniform float rel, pf, cual; varying vec4 C; varying vec3 N;
void main() {
  // La nueva lleva la estructura ámbar y los paneles grandes a todo color; la actual, estructura blanca y paneles pequeños con media cara gris
  vec3 cara = panel > 0.75 || talla.z > 0.5 ? tinte.rgb : vec3(0.66, 0.71, 0.77);
  C = vec4(panel > 0.25 ? cara : talla.z > 0.5 ? vec3(1., 0.69, 0.13) : vec3(1.), tinte.a); N = normal; vec3 q = position; if (panel > 0.25 && talla.z > 0.5) q = vec3(q.x * 1.3, q.y * 1.12 - 0.12, q.z * 1.3); vec3 p = vec3(sitio.x, sitio.y * rel, sitio.z); float d = -(viewMatrix * vec4(p, 1.)).z;
  float a = max(sitio.w, talla.x * max(1., d) / pf) * rel * talla.y, px = a * pf / max(d, 1.);
  gl_Position = projectionMatrix * viewMatrix * vec4(p + q * a, 1.);
  if (a <= 0. || d < 1. || (px > 95.) != (cual < 0.5)) gl_Position = vec4(2., 2., 2., 1.);   // de cerca un modelo, de lejos el otro
}`,
        fragmentShader: "varying vec4 C; varying vec3 N; void main() { vec3 c = C.rgb * (0.9 + 0.28 * dot(normalize(N), vec3(-0.55, 0.45, 0.6))); gl_FragColor = vec4(c * C.a, C.a); }" });
      const m = new THREE.Mesh(q, mat); m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = 2; this.esc.add(m); return m;
    });
  }
  /* pts: los marcadores del visor {x, y, t (lleva torre), rc, vis, lejos, col}; devuelve si alguna sigue apareciendo */
  torres(pts, t) {
    const b = this.b, pf = this.H / 2 / TAN, { sitio, talla, tinte } = this.aT, C = new THREE.Color(); let sigue = false, k = 0, cerca = false, nuevo = false;
    const pon = (a, i, v) => { for (let j = 0; j < v.length; j++) { const w = Math.fround(v[j]); if (a.array[i * v.length + j] !== w) { a.array[i * v.length + j] = w; nuevo = true; } } };
    const turno = this.cuadroN % 12;
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i], revisar = !this.enMov || i % 12 === turno, e = this.tor[i] = this.tor[i] || { a: 0 }; if (e.X !== p.x || e.Y !== p.y) { e.X = p.x; e.Y = p.y; e.h = this.alto(p.x, p.y, true); }
      const h = e.h * b.rel; let q = this.proy(b, p.x, h, p.y); e.d = q.d;
      if (!p.t) { e.x = q.x; e.y = q.y; if (revisar) e.tapa = p.vis && this.tapado(p.x, h + b.D * 0.004, p.y); continue; }
      const meta = p.vis && !(p.rc && this.act && q.x < this.cutX) ? 1 : 0;
      if (e.a !== meta) { const dt = Math.min(50, t - (e.t || t - 16)); e.a = this.quieto ? meta : sujetar(e.a + (meta ? dt : -dt) / 380, 0, 1); if (e.a !== meta) sigue = true; }
      e.t = t;
      const gr = this.paseo && this.paseo.i === i ? 2.2 : p.sel ? 1.45 : 1; if (e.gr && Math.abs(gr - e.gr) > 0.01) sigue = true;   // la elegida se agranda; la que se rodea, más
      const real = p.rc ? 2.5 : 1.9, mp = (p.rc ? ALTO.rc : ALTO.ex) * this.esT * (e.gr = this.quieto ? gr : e.gr ? e.gr + (gr - e.gr) * 0.06 : gr), min = mp * Math.max(1, q.d) / pf, a = Math.max(real, min) * b.rel * (1 - (1 - e.a) ** 3);
      q = this.proy(b, p.x, h + a, p.y); e.x = q.x; e.y = q.y; e.al = a * pf / Math.max(1, q.d);
      if (!this.enMov || p.sel) e.tapa = p.vis && this.tapado(p.x, h + a, p.y);   // solo para el botón que se toca
      if (k >= 600) continue;
      if (a * pf / Math.max(1, e.d) > 90) cerca = true;
      if (e.col !== p.col) { C.set(e.col = p.col); e.rgb = [C.r, C.g, C.b]; }
      pon(sitio, k, [p.x, e.h, p.y, real]); pon(talla, k, [mp, 1 - (1 - e.a) ** 3, p.rc ? 1 : 0]); pon(tinte, k++, [...e.rgb, p.lejos ? 0.2 : 1]);
    }
    this.tor.length = pts.length; this.uTo.pf.value = pf;
    if (nuevo) sitio.needsUpdate = talla.needsUpdate = tinte.needsUpdate = true;
    for (const m of this.insT) m.geometry.instanceCount = k;
    this.insT[0].visible = cerca && k > 0; this.insT[1].visible = k > 0;
    return sigue;
  }

  // ---------- nombres ----------
  nivel(d) { return Math.log2(this.K * this.H / 2 / TAN / Math.max(d, 1e-3) / 256); }   // nivel de detalle local: baja con la distancia
  css(q) { return [this.W / 2 + (q.x - this.cx) * this.s, this.H / 2 + (q.y - this.cy) * this.s]; }
  rotular() {
    const m = this.mapa, g = this.g, b = this.b, caj = [], sal = [], W = this.W, H = this.H; this.rot = sal; if (!this.op.vias) return;
    this.anchos = this.anchos || new Map();
    const ancho = (t, f) => { const c = f + t; let a = this.anchos.get(c); if (a === undefined) { g.font = f; a = g.measureText(t).width; this.anchos.set(c, a); } return a; };
    const cabe = (x0, y0, x1, y1) => { for (const q of caj) if (x0 < q[2] && x1 > q[0] && y0 < q[3] && y1 > q[1]) return false; caj.push([x0, y0, x1, y1]); return true; };
    const punto = (X, Y) => { const h = this.alto(X, Y) * b.rel, q = this.proy(b, X, h, Y), c = this.css(q); return { h: h, d: q.d, x: c[0], y: c[1], ok: q.d > 1 && c[0] > 0 && c[0] < W && c[1] > 0 && c[1] < H }; };
    const fuera = (X, Y) => !!this.foco && !g.isPointInPath(this.foco, X, Y), R = this.uT.niebla.value.x;
    g.setTransform(1, 0, 0, 1, 0, 0);
    this.tor.forEach((e, i) => { const p = this.pts[i]; if (p && p.vis && !e.tapa) { const c = this.css(e), r = p.an / 2; caj.push([c[0] - r, c[1] - 15 - (p.t ? 8 : 0), c[0] + r, c[1] + (p.t ? (p.rc ? ALTO.rc : ALTO.ex) * this.esT : 15)]); } });
    const FB = "600 12px Inter, sans-serif", FL = "500 11px Inter, sans-serif";
    const partir = (t) => { if (t.length < 20) return [t]; const p = t.split(" "); let a = ""; while (p.length > 1 && (a + p[0]).length <= t.length / 2 + 2) a += (a ? " " : "") + p.shift(); return a ? [a, p.join(" ")] : [t]; };
    for (const barrio of [true, false]) for (const o of m.p) {
      if ((o.c === 0) !== barrio) continue;
      const q = punto(o.x, o.y); if (!q.ok || q.d > R || this.nivel(q.d) < (barrio ? 13.7 : 15.2)) continue;
      const f = barrio ? FB : FL, l = partir(o.n), a = Math.max(...l.map((x) => ancho(x, f))) / 2 + 5;
      if (this.tapado(o.x, q.h + 0.3, o.y)) continue;
      if (cabe(q.x - a, q.y - (barrio ? 9 : 22), q.x + a, q.y + (barrio ? 9 : 16) + (l.length - 1) * 13)) sal.push({ X: o.x, Y: o.y, h: q.h, t: l, f: f, i: o.c, col: barrio ? "#FFFFFF" : "#E8F2FF", o: fuera(o.x, o.y) });
    }
    // Calles: el nombre va sobre el tramo recto más largo, con la inclinación que tiene en pantalla
    const vistos = new Map(), MIN = [14.8, 15.2, 16, 16.8, 17.5], N0 = this.nivel(b.D) + 1.2, rad = b.D * 2.2;
    for (let c = 0; c < 5; c++) {
      if (N0 < MIN[c]) break;
      for (const r of m.v) {
        if (r.c !== c || !r.n || r.x1 < b.X - rad || r.x0 > b.X + rad || r.y1 < b.Y - rad || r.y0 > b.Y + rad) continue;
        const T = r.r || (r.r = m.recta(r.q)); let dx = T[2] - T[0], dy = T[3] - T[1]; const l = Math.hypot(dx, dy); if (!l) continue;
        const pr = sujetar(((b.X - T[0]) * dx + (b.Y - T[1]) * dy) / l / l, 0.15, 0.85), X = T[0] + dx * pr, Y = T[1] + dy * pr, q = punto(X, Y);   // la parte más cercana al centro
        if (!q.ok || this.nivel(q.d) < MIN[c]) continue;
        const e = Math.min(l * Math.min(pr, 1 - pr), q.d * 0.05), u = punto(X - dx / l * e, Y - dy / l * e), v = punto(X + dx / l * e, Y + dy / l * e), an = ancho(r.n, FL) + 14;
        if (Math.hypot(v.x - u.x, v.y - u.y) / (2 * e) * l * Math.min(pr, 1 - pr) * 2 < an) continue;
        const ya = vistos.get(r.n); if (ya && ya.some((p) => Math.hypot(p[0] - q.x, p[1] - q.y) < 300)) continue;
        const g2 = Math.atan2(v.y - u.y, v.x - u.x), bx = Math.abs(Math.cos(g2)) * an / 2 + 7, by = Math.abs(Math.sin(g2)) * an / 2 + 7;
        if (this.tapado(X, q.h + 0.3, Y) || !cabe(q.x - bx, q.y - by, q.x + bx, q.y + by)) continue;
        (ya || vistos.set(r.n, []).get(r.n)).push([q.x, q.y]);
        sal.push({ X: X, Y: Y, h: q.h, d: [dx / l * e, dy / l * e], t: [r.n], f: FL, i: 0, col: "#FFF3D6", o: fuera(X, Y) });
      }
    }
  }
  nombres() {
    const g = this.g, b = this.b, D = this.dpr; g.setTransform(D, 0, 0, D, 0, 0); g.clearRect(0, 0, this.W, this.H);
    if (!this.rot.length) return;
    g.lineJoin = "round"; g.textAlign = "center"; g.textBaseline = "middle";
    for (const r of this.rot) {
      const q = this.proy(b, r.X, r.h, r.Y), [x, y] = this.css(q); if (q.d < 1 || x < -80 || y < -40 || x > this.W + 80 || y > this.H + 40) continue;
      g.save(); g.translate(x, y); if (r.o) g.globalAlpha = 1 - 0.74 * this.mapa.velo;
      if (r.d) { const [x2, y2] = this.css(this.proy(b, r.X + r.d[0], this.alto(r.X + r.d[0], r.Y + r.d[1]) * b.rel, r.Y + r.d[1])); let a = Math.atan2(y2 - y, x2 - x); if (a > Math.PI / 2) a -= Math.PI; else if (a <= -Math.PI / 2) a += Math.PI; g.rotate(a); }
      if (r.i) {
        g.save(); g.translate(-9, -20); g.scale(0.75, 0.75); const p = this.mapa.ico[r.i];
        g.strokeStyle = "rgba(5,14,28,.8)"; g.lineWidth = 5.5; g.stroke(p); g.strokeStyle = "#FFFFFF"; g.lineWidth = 2; g.stroke(p); g.restore();
      }
      g.font = r.f; g.strokeStyle = "rgba(5,14,28,.82)"; g.lineWidth = 3.2; g.fillStyle = r.col;
      r.t.forEach((l, i) => { const o = (r.i ? 7 : 0) + i * 13; g.strokeText(l, 0, o); g.fillText(l, 0, o); }); g.restore();
    }
  }

  // ---------- un cuadro ----------
  /* Coloca la cámara; después de esto proy() y las torres usan este encuadre */
  camara(cam) {
    if (!this.medir()) return false;
    this.cam = Object.assign({}, cam); const b = this.b = this.base(cam), c = this.c;
    c.matrix.set(b.r[0], b.a[0], -b.f[0], b.o[0], b.r[1], b.a[1], -b.f[1], b.o[1], b.r[2], b.a[2], -b.f[2], b.o[2], 0, 0, 0, 1);
    c.matrixWorldNeedsUpdate = true; c.aspect = this.W / this.H; c.near = Math.max(0.05, b.D * 0.03); c.far = b.D * 2 + 5000; c.updateProjectionMatrix(); c.updateMatrixWorld(true);
    this.fr = this.fr || new THREE.Frustum(); this.fr.setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse));
    this.zc = cam.z; this.comun.rel.value = cam.rel; this.uT.ojo.value.set(...b.o); this.uT.niebla.value.set(800 + b.D * 0.8, 2300 + b.D * 1.1);
    return true;
  }
  sucio() { if (this.raf || this.muerto || !this.visible) return; this.raf = requestAnimationFrame(() => { this.raf = 0; if (this.visible) this.alCambiar(); }); }
  /* pts: marcadores; corte: x de la cortina en el tablero (si act); quieto: la cámara está detenida */
  dibujar(pts, corte, quieto) {
    if (!this.b || this.perdido) return;
    const t = performance.now(), dt = t - (this.tU || 0); this.tU = t; this.cuadroN++; this.pts = pts; this.cutX = corte; this.enMov = !quieto;
    this.vigilar(dt, quieto);
    let sigue = this.animarCapas(t);
    this.uT.corte.value = this.act ? (this.W / 2 + (corte - this.cx) * this.s) * this.dpr : -1;
    this.elegir();
    if (quieto || t - (this.tP || 0) > 260) { this.tP = t; this.pedirTeselas(); }   // al pasar de largo no se piden todos los niveles
    if (this.subir(t, dt)) sigue = true; this.pedirLineas();
    this.hojas.forEach((n, i) => {
      if (this.vestir(n, t)) sigue = true;
      const m = this.malla(i);
      m.n = n; m.visible = true;
    });
    for (let i = this.hojas.length; i < this.mallas.length; i++) this.mallas[i].visible = false;
    if (this.torres(pts, t)) sigue = true;
    this.ondear(); this.r.clear(); this.r.render(this.esc, this.c);
    if (quieto || t - this.tR > 450) { this.rotular(); this.tR = t; }
    this.nombres();
    if (quieto || this.cuadroN % 240 === 0) this.limpiar();
    if (sigue) this.sucio();
  }
  /* Ondas de la antena elegida: solo cambian unos números del sombreador */
  ondear() {
    const o = this.onda, u = this.uT; if (!o || !o.cob) { u.onda.value.w = 0; return; }
    if (this.ondaC !== o.cob) {
      if (this.tOnda) this.tOnda.dispose();
      this.ondaC = o.cob; const t = this.tOnda = new THREE.CanvasTexture(o.cob); t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; u.cobertura.value = t;
    }
    u.onda.value.set(o.X, o.Y, Math.min(o.R, 190 / this.zc), o.f * (1 + 0.8 * Math.max(0, 1 - o.R * this.zc / 190))); u.ondaR.value = o.R; u.fase.value = o.fase;
  }
  /* Con el mapa quieto, las ondas repiten el dibujo sin rehacer nada más */
  pulso(t, ya) {
    if (!this.b || this.perdido || !this.visible || (!ya && t - (this.tO || 0) < 15)) return;
    this.tO = t; this.ondear(); this.r.clear(); this.r.render(this.esc, this.c);
  }
  /* Si el equipo no alcanza, se dibuja con menos resolución: el cambio se hace con el mapa quieto */
  vigilar(dt, quieto) {
    if (!quieto && dt < 250) { this.nC = (this.nC || 0) + 1; if (dt > 21) this.nL = (this.nL || 0) + 1; }
    else if (quieto && this.nC > 45) { if (this.nL > this.nC * 0.5 && this.dpr > 1) { this.topeD = Math.max(1, this.dpr - 0.25); this.Wr = 0; } this.nC = this.nL = 0; }
  }
  completo() { return this.listas() && this.hojas && this.hojas.every((n) => n.linL === this._verT && !n.linImg && ((n.est > 1 && !n.img) || (n.Z < 13 && this.enFoto(n)))); }
}
