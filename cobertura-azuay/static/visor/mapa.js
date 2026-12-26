/* Mapa base del visor: se vuelve a dibujar según el acercamiento.
   - Satélite: teselas de Esri World Imagery (hasta el nivel 19) encima de la foto con que abre el mapa.
   - Trazos: límites, vías y lugares como vectores en un canvas, nítidos a cualquier escala.
   Trabaja en las coordenadas del tablero (caja del mapa de 1312 x 780) con la cámara {z, px, py} del visor. */
const LIMITE = { color: "#FFA01F", contorno: "#002856" };   // límites parroquiales: ámbar, combina con el azul UCuenca y no es de ninguna operadora
/* Tono claro del satélite, el mismo de la foto de inicio (aclarar() en convertir_tableros.py) y del 3D (tono() en mapa3d.js).
   Es un filtro SVG que se aplica una sola vez a cada tesela, al llegar. r: 0 de lejos, 1 de cerca */
function aclarar(r) {
  const id = "claro" + Math.round(r * 4);
  if (!document.getElementById(id)) {
    const L = [0.213, 0.715, 0.072], a = 0.55 + 0.35 * r;
    const m = (k, f) => f.map((v, i) => L.map((l, j) => (v * (l * (1 - k) + (i === j ? k : 0))).toFixed(5)).join(" ") + " 0 0").join(" ") + " 0 0 0 1 0", b = 0.82 + 0.12 * r;
    const gama = ["R", "G", "B"].map((x) => `<feFunc${x} type="gamma" exponent="0.62"/>`).join("");
    document.body.insertAdjacentHTML("beforeend", `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="${id}" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">` +
      `<feColorMatrix values="${m(a, [b, b, b])}"/><feComponentTransfer>${gama}</feComponentTransfer><feColorMatrix values="${m(0.9 / a, [1.224, 1.248, 1.128])}"/></filter></svg>`);
  }
  return `url(#${id})`;
}
class Mapa {
  constructor(ventana, cfg) {
    Object.assign(this, cfg);                       // marco, caja, cx, cy, iconos, vias, bordes
    this.w = ventana;
    this.tes = ventana.querySelector(".teselas");
    this.cv = ventana.querySelector(".trazos");
    this.g = this.cv.getContext("2d");
    const [lo0, la0, lo1, la1] = this.marco, c = this.caja;
    const yn = (la) => (1 - Math.asinh(Math.tan(la * Math.PI / 180)) / Math.PI) / 2;
    this.K = 360 * c[2] / (lo1 - lo0);              // ancho del mundo en píxeles del tablero
    this.Ky = c[3] / (yn(la0) - yn(la1));
    this.X0 = c[0] - (lo0 + 180) / 360 * this.K;
    this.Y0 = c[1] - yn(la1) * this.Ky;
    this.niv = new Map(); this.op = { sat: true, lim: true, vias: true }; this.evitar = () => [];
    this.v = []; this.p = []; this.lim = []; this.rot = []; this.r = null; this.costo = 0; this.tT = this.tC = this.tR = 0;
    this.ico = this.iconos.map((d) => new Path2D(d));
    this.foco = null; this.par = ""; this.velo = 0; this.cargarBordes(); this.cargarParroquias();
    this.ro = new ResizeObserver(() => { this.r = null; if (this.cam) this.mover(this.cam, true); });
    this.ro.observe(ventana);
  }
  fin() { cancelAnimationFrame(this.fv); this.ro.disconnect(); clearTimeout(this.tt); }

  async cargarBordes() {
    const t = new DOMParser().parseFromString(await (await fetch(this.bordes)).text(), "image/svg+xml");
    const vb = t.documentElement.getAttribute("viewBox").split(" ").map(Number), c = this.caja;
    this.lim = [...t.querySelectorAll("path")].map((p) => {
      const q = new Path2D(); q.addPath(new Path2D(p.getAttribute("d")), new DOMMatrix([c[2] / vb[2], 0, 0, c[3] / vb[3], c[0], c[1]]));
      // Los mismos trazos como listas de puntos (el SVG solo usa M, L y Z): el mapa 3D dibuja solo el tramo que necesita
      const l = p.getAttribute("d").split(/(?=M)/).map((s) => { const n = (s.match(/-?[\d.]+/g) || []).map((v, i) => i % 2 ? c[1] + v * c[3] / vb[3] : c[0] + v * c[2] / vb[2]); return /z/i.test(s) ? n.concat(n.slice(0, 2)) : n; }).filter((n) => n.length > 3);
      return { p: q, l: l, a: +(p.getAttribute("stroke-opacity") || 1), w: +p.getAttribute("stroke-width"), d: (p.getAttribute("stroke-dasharray") || "").split(" ").filter(Boolean).map(Number) };
    });
    this.repintar();
  }
  /* Al abrir, solo las vías principales (vias.json); calles, caminos y lugares (vias_detalle.json), al acercar */
  async cargarVias() {
    if (this.pedidas) return; this.pedidas = true;
    try {
      const j = await (await fetch(this.vias)).json();
      this.v = await this.trazar(j); this.detalle = this.vias.replace(/vias\.json.*/, "vias_detalle.json?v=" + j.r);
      this.repintar(); this.cargarDetalle();
    } catch (_) { this.pedidas = false; }           // sin red: el mapa sigue con lo que ya tiene
  }
  async cargarDetalle() {
    // Las calles se ven desde el nivel 14: se piden un poco antes. El mapa 3D (sat: false) las usa todas
    if (!this.detalle || !this.op.vias || (this.op.sat && (!this.cam || this.nivel() < 12.6))) return;
    const url = this.detalle; this.detalle = "";
    try {
      const j = await (await fetch(url)).json(), v = await this.trazar(j), [bx, by] = this.caja;
      this.v = v.concat(this.v); this.p = j.p.map(([x, y, c, n]) => ({ x: bx + x / j.u, y: by + y / j.u, c: c, n: n }));
      this.repintar();
    } catch (_) { setTimeout(() => { this.detalle = url; }, 3000); }   // se vuelve a intentar con el siguiente movimiento
  }
  /* Pasa las vías a coordenadas del tablero, por tandas cortas para no trabar el mapa */
  async trazar(j) {
    const u = j.u, [bx, by] = this.caja, sal = []; let t = performance.now();
    for (const [c, n, d] of j.v) {
      if (performance.now() - t > 6) { await new Promise((r) => setTimeout(r)); t = performance.now(); }
      const q = new Float32Array(d.length); let x = 0, y = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (let i = 0; i < d.length; i += 2) {
        x += d[i]; y += d[i + 1]; const X = q[i] = bx + x / u, Y = q[i + 1] = by + y / u;
        if (X < x0) x0 = X; if (X > x1) x1 = X; if (Y < y0) y0 = Y; if (Y > y1) y1 = Y;
      }
      sal.push({ c: c, n: n < 0 ? "" : j.n[n], q: q, x0: x0, y0: y0, x1: x1, y1: y1 });
    }
    return sal;
  }
  /* Formas de las parroquias: se piden al abrir, en segundo plano, para que la primera elección sea inmediata */
  cargarParroquias() {
    return this.pidiendo ||= (async () => {
      try {
        const j = await (await fetch(this.parroquias, { priority: "low" })).json(), [bx, by] = this.caja, f = {}, l = {};
        for (const k in j.p) {
          const q = f[k] = new Path2D();
          l[k] = j.p[k].map((a) => a.concat(a.slice(0, 2)).map((v, i) => (i % 2 ? by : bx) + v / j.u));   // como puntos, para el mapa 3D
          for (const a of j.p[k]) { for (let i = 0; i < a.length; i += 2) q[i ? "lineTo" : "moveTo"](bx + a[i] / j.u, by + a[i + 1] / j.u); q.closePath(); }
        }
        this.parr = f; this.parrL = l;
      } catch (_) { this.pidiendo = null; }
    })();
  }
  /* Parroquia elegida: lo que queda fuera se apaga con un fundido corto */
  async enfocar(n) {
    if (n === this.par) return; this.par = n;
    if (n && !this.parr) {
      await this.cargarParroquias();
      if (this.par !== n) return;
      if (!this.parr) { this.par = ""; return; }    // sin red: se vuelve a intentar en la próxima elección
    }
    if (n) this.foco = this.parr[n] || null;
    cancelAnimationFrame(this.fv);
    const a = this.velo, b = n && this.foco ? 1 : 0, t0 = performance.now();
    const paso = (t) => {
      const k = Math.min(1, Math.max(0, (t - t0) / 320)); this.velo = a + (b - a) * (1 - (1 - k) ** 3);
      if (k === 1 && !b) this.foco = null;
      this.repintar(); if (k < 1) this.fv = requestAnimationFrame(paso);
    };
    this.fv = requestAnimationFrame(paso);
  }
  opciones(o) { this.op = Object.assign({}, this.op, o); this.r = null; this.cargarDetalle(); }
  repintar() { this.r = null; if (this.cam) this.mover(this.cam, true); if (this.avisar) this.avisar(); }   // avisar: el mapa 3D usa los mismos datos

  medidas() {
    this.W = this.w.clientWidth; this.H = this.w.clientHeight;
    this.s = parseFloat(this.w.style.getPropertyValue("--s")) || 1;
  }
  /* Un cuadro: quieto = el mapa ya se detuvo */
  mover(cam, quieto) {
    this.cam = cam = { z: cam.z, px: cam.px, py: cam.py };
    if (!this.op.sat) return;
    if (quieto || !this.W) this.medidas();
    for (const n of this.niv.values()) this.colocar(n);
    const t = performance.now();
    if (quieto || t - this.tT > 160) { this.tT = t; this.teselar(quieto); }
    if (this.detalle) this.cargarDetalle();
    // En movimiento, el dibujo se desplaza y se estira con el mapa; se rehace al detenerse, o si ya no cubre la ventana o se ve muy estirado
    const r = this.r, k = r ? cam.z / r.z : 1, s = this.s;
    const falta = r && (k > 2 || Math.abs((cam.px - k * r.px) * s) > (this.W / 2 + 90) * k - this.W / 2 || Math.abs((cam.py - k * r.py) * s) > (this.H / 2 + 90) * k - this.H / 2);
    if (quieto || !r || (falta && t - this.tC > (this.velo > 0 ? 0 : 120))) { this.dibujar(quieto || t - this.tR > 260); this.tC = t; }
    else {
      this.cv.style.transform = `translate(${((cam.px - k * r.px) * s).toFixed(2)}px, ${((cam.py - k * r.py) * s).toFixed(2)}px) scale(${k.toFixed(5)})`;
    }
  }
  vista(m) {                                        // lo que se ve, en coordenadas del tablero (m: margen en píxeles)
    const { z, px, py } = this.cam, a = (this.W / 2 + m) / this.s, b = (this.H / 2 + m) / this.s;
    return [this.cx + (-a - px) / z, this.cy + (-b - py) / z, this.cx + (a - px) / z, this.cy + (b - py) / z];
  }
  nivel() { return Math.log2(this.K * this.cam.z * this.s / 256); }

  // ---------- satélite ----------
  colocar(n) {
    const { z, px, py } = this.cam, e = 2 ** n.Z, X = this.X0 + n.ox / e * this.K, Y = this.Y0 + n.oy / e * this.Ky;
    n.div.style.transform = `translate(${(this.cx + (X - this.cx) * z + px).toFixed(2)}px, ${(this.cy + (Y - this.cy) * z + py).toFixed(2)}px) scale(${(this.K / e * z / 256).toFixed(6)}, ${(this.Ky / e * z / 256).toFixed(6)})`;
  }
  teselar(quieto) {
    const [x0, y0, x1, y1] = this.vista(0), f = this.foto;
    const Z = Math.min(19, Math.max(12, Math.round(this.nivel() + Math.log2(Math.min(2, devicePixelRatio || 1)))));
    // De lejos basta la foto con que abre el mapa
    if (Z < 14 && x0 >= f[0] && y0 >= f[1] && x1 <= f[0] + f[2] && y1 <= f[1] + f[3]) { this.quitar(null); return; }
    const e = 2 ** Z, a = Math.floor((x0 - this.X0) / this.K * e), b = Math.floor((x1 - this.X0) / this.K * e),
      c = Math.floor((y0 - this.Y0) / this.Ky * e), d = Math.floor((y1 - this.Y0) / this.Ky * e);
    let n = this.niv.get(Z);
    if (!n) {
      n = { Z: Z, ox: a, oy: c, div: document.createElement("div"), t: new Map() };
      n.div.style.zIndex = Z; this.tes.appendChild(n.div); this.niv.set(Z, n); this.colocar(n);
    }
    const m = quieto ? 1 : 0, cx = (a + b) / 2, cy = (c + d) / 2, pide = [];
    for (let y = c - m; y <= d + m; y++) for (let x = a - m; x <= b + m; x++) if (!n.t.has(x + "," + y)) pide.push([x, y]);
    pide.sort((p, q) => Math.hypot(p[0] - cx, p[1] - cy) - Math.hypot(q[0] - cx, q[1] - cy)).forEach(([x, y]) => this.tesela(n, x, y));
    for (const [k, t] of n.t) if (t.x < a - 4 || t.x > b + 4 || t.y < c - 4 || t.y > d + 4) { t.img.src = ""; t.el.remove(); n.t.delete(k); }
    n.lista = () => { for (let y = c; y <= d; y++) for (let x = a; x <= b; x++) { const t = n.t.get(x + "," + y); if (!t || !t.ok) return false; } return true; };
    this.act = n; this.relevo();
  }
  relevo() { if (this.act && this.niv.get(this.act.Z) === this.act && this.act.lista()) this.quitar(this.act); }
  quitar(queda) {                                   // el nivel anterior se queda debajo hasta que el nuevo está completo
    for (const [Z, n] of this.niv) if (n !== queda) {
      this.niv.delete(Z); for (const t of n.t.values()) if (!t.ok) t.img.src = "";
      if (queda && Z < queda.Z) setTimeout(() => n.div.remove(), 320);
      else { n.div.style.opacity = 0; setTimeout(() => n.div.remove(), 320); }
    }
  }
  tesela(n, x, y) {
    const el = document.createElement("canvas"), t = { x: x, y: y, el: el, img: new Image(), ok: false };
    el.width = el.height = 256;
    el.style.left = (x - n.ox) * 256 + "px"; el.style.top = (y - n.oy) * 256 + "px";
    n.t.set(x + "," + y, t); n.div.appendChild(el);
    const lista = () => { t.ok = true; el.classList.add("on"); this.relevo(); };
    const pedir = (k) => {                          // sin foto a este nivel, se usa el pedazo del nivel anterior
      const img = t.img = new Image(); img.decoding = "async";
      img.onload = () => {
        if (n.t.get(x + "," + y) !== t) return;
        const g = el.getContext("2d"), l = 256 >> k, r = Math.min(1, Math.max(0, (n.Z - 13) / 4)), q = (1 << k) - 1;
        g.filter = aclarar(r);
        g.drawImage(img, (x & q) * l, (y & q) * l, l, l, 0, 0, 256, 256); lista();
      };
      img.onerror = () => { if (n.t.get(x + "," + y) !== t || !img.getAttribute("src")) return; if (k < 4 && n.Z - k > 12) pedir(k + 1); else lista(); };
      img.src = `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${n.Z - k}/${y >> k}/${x >> k}?blankTile=false`;
    };
    pedir(0);
  }

  // ---------- ondas de la antena elegida ----------
  /* Recorta de la imagen de cobertura el cuadro que rodea a la antena y deja solo el nivel alto */
  async senal(o, url) {
    const R = o.R = 60, f = this.foto;             // alcance máximo de las ondas, en unidades del tablero
    const cv = document.createElement("canvas"); cv.width = cv.height = 240;
    try {
      const im = await createImageBitmap(await (await fetch(url)).blob()), kx = im.width / f[2], ky = im.height / f[3], g = cv.getContext("2d", { willReadFrequently: true });
      g.drawImage(im, (o.X - R - f[0]) * kx, (o.Y - R - f[1]) * ky, 2 * R * kx, 2 * R * ky, 0, 0, 240, 240); im.close();
      const d = g.getImageData(0, 0, 240, 240);     // la opacidad dice el nivel: baja 222, media 225, alta 228 (paleta.py)
      for (let i = 0; i < d.data.length; i += 4) { const v = d.data[i + 3] >= 227 ? 255 : 0; d.data[i] = d.data[i + 1] = d.data[i + 2] = d.data[i + 3] = v; }
      g.putImageData(d, 0, 0);
    } catch (_) { }                                 // sin la imagen no hay ondas
    o.cob = cv;
  }
  /* Radio que alcanzan las ondas con el acercamiento actual, en unidades del tablero */
  static alcance(o, z) { return Math.min(o.R, 190 / z); }
  ondear(o) {
    const cv = this.on = this.on || this.w.querySelector(".ondas"), g = this.go = this.go || cv.getContext("2d"), c = this.cam;
    if (!o || !o.cob || !o.f || !c) { cv.style.opacity = 0; return; }
    const k = Math.min(1.5, devicePixelRatio || 1) * this.s, L = Math.round(400 * k); if (cv.width !== L) { cv.width = cv.height = L; cv.style.width = cv.style.height = 400 * this.s + "px"; }
    const A = Mapa.alcance(o, c.z), r = A * c.z * k, m = L / 2, fz = 0.4 + 0.75 * Math.max(0, 1 - A * c.z / 190), lado = o.R * c.z * k;
    cv.style.opacity = o.f;
    cv.style.transform = `translate(${(this.W / 2 + ((o.X - this.cx) * c.z + c.px - 200) * this.s).toFixed(2)}px, ${(this.H / 2 + ((o.Y - this.cy) * c.z + c.py - 200) * this.s).toFixed(2)}px)`;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, L, L); g.strokeStyle = "#FFFFFF";
    // Un solo frente, tenue: borde nítido por fuera y estela por dentro (la misma cuenta está en ondas(), en mapa3d.js)
    for (let j = 0; j < 32; j++) {
      const q = o.fase - j * 0.0046; if (q <= 0.01 || q > 1) continue;
      g.globalAlpha = fz * (1 - q * q) * (1 - j / 32) ** 1.6; g.lineWidth = r * 0.0048; g.beginPath(); g.arc(m, m, q * r, 0, 7); g.stroke();
    }
    g.globalAlpha = 1; g.globalCompositeOperation = "destination-in"; g.drawImage(o.cob, m - lado, m - lado, 2 * lado, 2 * lado); g.globalCompositeOperation = "source-over";
  }

  // ---------- límites, vías y lugares ----------
  dibujar(rotular) {
    const t0 = performance.now(), M = 90, dpr = Math.min(2, devicePixelRatio || 1), { z, px, py } = this.cam, s = this.s, g = this.g, cv = this.cv;
    const w = this.W + 2 * M, h = this.H + 2 * M, bw = Math.round(w * dpr), bh = Math.round(h * dpr);
    if (cv.width !== bw || cv.height !== bh) { cv.width = bw; cv.height = bh; cv.style.width = w + "px"; cv.style.height = h + "px"; }
    const k = z * s, ax = w / 2 + (px - this.cx * z) * s, ay = h / 2 + (py - this.cy * z) * s;
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    g.lineJoin = g.lineCap = "round";
    const N = this.nivel(), v = this.vista(M);
    if (this.op.vias && this.v.length) {
      const MIN = [11.8, 12.9, 14, 15.2, 16.2], A = [0.9, 0.8, 0.62, 0.5, 0.5], G = [2.1, 1.6, 1.1, 0.9, 0.8];
      for (let c = 4; c >= 0; c--) {
        const al = Math.min(1, (N - MIN[c]) / 0.8); if (al <= 0) continue;
        g.beginPath();
        for (const r of this.v) {
          if (r.c !== c || r.x1 < v[0] || r.x0 > v[2] || r.y1 < v[1] || r.y0 > v[3]) continue;
          const q = r.q; let ux = q[0] * k + ax, uy = q[1] * k + ay; g.moveTo(ux, uy);
          for (let i = 2; i < q.length; i += 2) {
            const X = q[i] * k + ax, Y = q[i + 1] * k + ay;
            if (i < q.length - 2 && Math.abs(X - ux) + Math.abs(Y - uy) < 1.5) continue;
            g.lineTo(X, Y); ux = X; uy = Y;
          }
        }
        // De cerca la foto ya muestra la calzada: la línea engorda poco y se aclara
        const an = G[c] * Math.min(3.2, Math.max(0.7, 2 ** ((N - 13.5) * 0.36))), cerca = 1 - 0.45 * Math.min(1, Math.max(0, (N - 16) / 2));
        if (c < 2 && N > 13) { g.strokeStyle = "rgba(5,14,28," + 0.4 * al * cerca + ")"; g.lineWidth = an + 2; g.setLineDash([]); g.stroke(); }
        g.setLineDash(c === 4 ? [3, 4] : []);
        g.strokeStyle = "rgba(255,255,255," + A[c] * al * cerca + ")"; g.lineWidth = an; g.stroke();
      }
      g.setLineDash([]);
    }
    if (this.op.lim) {
      // Ámbar con contorno azul UCuenca: no se confunde con las vías (blancas) ni con los colores de cobertura
      g.save(); g.transform(k, 0, 0, k, ax, ay);
      const e = Math.min(1.5, Math.max(1, Math.sqrt(z))) * Math.max(0.8, s) / k;
      for (const [col, mas, al] of [[LIMITE.contorno, 2.6, 0.85], [LIMITE.color, 0.3, 1]]) for (const l of this.lim) {
        g.strokeStyle = col; g.globalAlpha = al * (l.d.length ? 0.9 : 1); g.lineWidth = (l.w + mas) * e; g.setLineDash(l.d.map((x) => x * e)); g.stroke(l.p);
      }
      g.restore();
    }
    if (rotular) { this.rotular(N, k, ax, ay, w, h, v); this.tR = t0; }
    g.lineJoin = "round"; g.textAlign = "center"; g.textBaseline = "middle";
    for (const r of this.rot) {
      const X = r.x * k + ax, Y = r.y * k + ay;
      if (X < -80 || Y < -40 || X > w + 80 || Y > h + 40) continue;
      g.save(); g.translate(X, Y); if (r.a) g.rotate(r.a);
      if (r.i) {
        g.save(); g.translate(-9, -20); g.scale(0.75, 0.75);
        g.strokeStyle = "rgba(5,14,28,.8)"; g.lineWidth = 5.5; g.stroke(this.ico[r.i]); g.strokeStyle = "#FFFFFF"; g.lineWidth = 2; g.stroke(this.ico[r.i]); g.restore();
      }
      g.font = r.f; g.strokeStyle = "rgba(5,14,28,.82)"; g.lineWidth = 3.2; g.fillStyle = r.col;
      r.t.forEach((l, i) => { const o = (r.i ? 7 : 0) + i * 13; g.strokeText(l, 0, o); g.fillText(l, 0, o); });
      g.restore();
    }
    if (this.foco && this.velo > 0) {
      const f = new Path2D(); f.rect(v[0] - 5, v[1] - 5, v[2] - v[0] + 10, v[3] - v[1] + 10); f.addPath(this.foco);
      g.save(); g.transform(k, 0, 0, k, ax, ay);
      g.fillStyle = "rgba(5,14,28," + 0.74 * this.velo + ")"; g.fill(f, "evenodd");
      g.globalAlpha = this.velo; g.strokeStyle = LIMITE.color; g.lineWidth = 2.6 * Math.max(0.8, s) / k; g.stroke(this.foco);
      g.restore();
    }
    cv.style.transform = "none";
    this.r = { z: z, px: px, py: py };
    this.costo = this.costo * 0.6 + (performance.now() - t0) * 0.4;
  }
  /* Elige qué nombres caben sin encimarse: primero barrios y lugares, después calles */
  rotular(N, k, ax, ay, w, h, v) {
    const g = this.g, sal = [], caj = [];
    this.anchos = this.anchos || new Map();
    const ancho = (t, f) => { const c = f + t; let a = this.anchos.get(c); if (a === undefined) { g.font = f; a = g.measureText(t).width; this.anchos.set(c, a); } return a; };
    const cabe = (a, b, c, d) => { for (const q of caj) if (a < q[2] && c > q[0] && b < q[3] && d > q[1]) return false; caj.push([a, b, c, d]); return true; };
    const dentro = (o) => o.x > v[0] && o.x < v[2] && o.y > v[1] && o.y < v[3];
    if (this.op.vias) {
      for (const m of this.evitar()) { const X = m.x * k + ax, Y = m.y * k + ay, r = m.an / 2, [s, i] = m.t ? (m.rc ? [36, 4] : [28, 3]) : [15, 15]; caj.push([X - r, Y - s, X + r, Y + i]); }
      const FB = "600 12px Inter, sans-serif", FL = "500 11px Inter, sans-serif", FV = "500 11px Inter, sans-serif";
      const partir = (t) => {
        if (t.length < 20) return [t];
        const p = t.split(" "); let a = ""; while (p.length > 1 && (a + p[0]).length <= t.length / 2 + 2) a += (a ? " " : "") + p.shift();
        return a ? [a, p.join(" ")] : [t];
      };
      for (const barrio of [true, false]) {
        if (N < (barrio ? 13.7 : 15.2)) continue;
        for (const o of this.p) {
          if ((o.c === 0) !== barrio || !dentro(o)) continue;
          const f = barrio ? FB : FL, l = partir(o.n), a = Math.max(...l.map((x) => ancho(x, f))) / 2 + 5, X = o.x * k + ax, Y = o.y * k + ay;
          if (cabe(X - a, Y - (barrio ? 9 : 22), X + a, Y + (barrio ? 9 : 16) + (l.length - 1) * 13)) sal.push({ x: o.x, y: o.y, t: l, f: f, i: o.c, col: barrio ? "#FFFFFF" : "#E8F2FF" });
        }
      }
      const vistos = new Map(), MIN = [14.8, 15.2, 16, 16.8, 17.5];
      for (let c = 0; c < 5; c++) {
        if (N < MIN[c]) break;
        for (const r of this.v) {
          if (r.c !== c || !r.n || r.x1 < v[0] || r.x0 > v[2] || r.y1 < v[1] || r.y0 > v[3]) continue;
          const T = r.r || (r.r = this.recta(r.q)), a = ancho(r.n, FV) + 14;
          const R = this.recorte(T, k, ax, ay, w, h); if (!R || R.l < a) continue;
          const an = vistos.get(r.n); if (an && an.some((p) => Math.hypot(p[0] - R.x, p[1] - R.y) < 300)) continue;
          let g2 = Math.atan2(T[3] - T[1], T[2] - T[0]); if (g2 > Math.PI / 2) g2 -= Math.PI; else if (g2 <= -Math.PI / 2) g2 += Math.PI;
          const bx = Math.abs(Math.cos(g2)) * a / 2 + 7, by = Math.abs(Math.sin(g2)) * a / 2 + 7;
          if (!cabe(R.x - bx, R.y - by, R.x + bx, R.y + by)) continue;
          (an || vistos.set(r.n, []).get(r.n)).push([R.x, R.y]);
          sal.push({ x: (R.x - ax) / k, y: (R.y - ay) / k, a: g2, t: [r.n], f: FV, i: 0, col: "#FFF3D6" });
        }
      }
    }
    this.rot = sal;
  }
  recta(q) {                                        // el tramo casi recto más largo de una vía: ahí va su nombre
    let m = [q[0], q[1], q[2], q[3]], L = 0;
    for (let i = 0; i < q.length - 2;) {
      const a = Math.atan2(q[i + 3] - q[i + 1], q[i + 2] - q[i]); let j = i + 2;
      while (j < q.length - 2) { let d = Math.abs(Math.atan2(q[j + 3] - q[j + 1], q[j + 2] - q[j]) - a); if (d > Math.PI) d = 2 * Math.PI - d; if (d > 0.22) break; j += 2; }
      const l = Math.hypot(q[j] - q[i], q[j + 1] - q[i + 1]); if (l > L) { L = l; m = [q[i], q[i + 1], q[j], q[j + 1]]; }
      i = j;
    }
    return m;
  }
  recorte(T, k, ax, ay, w, h) {                     // parte visible de ese tramo y su punto medio, en píxeles
    const x = T[0] * k + ax, y = T[1] * k + ay, dx = (T[2] - T[0]) * k, dy = (T[3] - T[1]) * k; let a = 0, b = 1;
    for (const [p, q] of [[-dx, x - 90], [dx, w - 90 - x], [-dy, y - 90], [dy, h - 90 - y]]) {
      if (!p) { if (q < 0) return null; continue; }
      const r = q / p; if (p < 0) { if (r > a) a = r; } else if (r < b) b = r;
    }
    if (a >= b) return null;
    const t = (a + b) / 2; return { x: x + dx * t, y: y + dy * t, l: Math.hypot(dx, dy) * (b - a) };
  }
}
