/* Hilo aparte del mapa 3D (mapa3d.js): aquí va lo pesado para que girar y acercar no se trabe.
   - relieve: lee las altitudes y calcula las sombras.
   - lineas: dibuja los límites y las vías de una tesela y devuelve la imagen. */
const sujetar = (v, a, b) => Math.max(a, Math.min(b, v)), D = { v: [], lim: [], foco: null };
let limite, cv;

async function leer(url, base, u) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + " " + r.status);
  const b = await createImageBitmap(await r.blob(), { premultiplyAlpha: "none", colorSpaceConversion: "none" }), w = b.width, h = b.height;
  const g = new OffscreenCanvas(w, h).getContext("2d", { willReadFrequently: true }); g.drawImage(b, 0, 0); b.close();
  const d = g.getImageData(0, 0, w, h).data, a = new Float32Array(w * h);
  for (let i = 0, j = 0; i < a.length; i++, j += 4) a[i] = (d[j] * 256 + d[j + 1] - base) * u;
  return { a: a, w: w, h: h };
}
function sombrear({ a, w, h }, ext) {                           // luz desde el noroeste; 0,5 = terreno plano
  const d = new Uint8Array(w * h), k = w / ext[2] / 2, l = [-0.5, 0.74, -0.45];
  for (let y = 0; y < h; y++) {
    const N = Math.max(0, y - 1) * w, S = Math.min(h - 1, y + 1) * w, O = y * w;
    for (let x = 0; x < w; x++) {
      const nx = (a[O + Math.max(0, x - 1)] - a[O + Math.min(w - 1, x + 1)]) * k, nz = (a[N + x] - a[S + x]) * k;
      d[O + x] = sujetar((0.5 + ((nx * l[0] + l[1] + nz * l[2]) / Math.sqrt(nx * nx + 1 + nz * nz) - l[1]) * 0.75) * 255, 0, 255);
    }
  }
  return d;
}
/* Añade a g los tramos de una línea que tocan la tesela. Con rayas (dash) cada tramo se traza aparte, con su desfase:
   el navegador calcularía las rayas de toda la línea, también las que quedan lejos */
function tramo(g, q, n, b, k, ky, ax, ay, dash) {
  const x0 = n.X - b, y0 = n.Y - b, x1 = n.X + n.w + b, y1 = n.Y + n.h + b; let s = 0, ab = false;
  for (let j = 2; j < q.length; j += 2) {
    const a = q[j - 2], c = q[j - 1], d = q[j], e = q[j + 1], l = dash ? Math.hypot((d - a) * k, (e - c) * ky) : 0;
    if ((a < x0 && d < x0) || (a > x1 && d > x1) || (c < y0 && e < y0) || (c > y1 && e > y1)) { if (ab && dash) g.stroke(); ab = false; s += l; continue; }
    if (!ab) { if (dash) { g.beginPath(); g.lineDashOffset = s; } g.moveTo(a * k + ax, c * ky + ay); ab = true; }
    g.lineTo(d * k + ax, e * ky + ay); s += l;
  }
  if (ab && dash) g.stroke();
}
function lineas({ n, dpr, s, K, op, lado: L }) {
  // Un solo canvas para todas, en la CPU: uno por tesela en la GPU la dejaba sin aire
  const c = cv = cv || new OffscreenCanvas(L, L), g = c.getContext("2d", { willReadFrequently: true }); g.reset ? g.reset() : (g.setTransform(1, 0, 0, 1, 0, 0), g.globalAlpha = 1, g.clearRect(0, 0, L, L));
  const N = n.Z - Math.log2(Math.min(1.5, dpr)) + 0.15, q = L / 256 / 2 ** (N - n.Z) * 1.15, k = L / n.w, ky = L / n.h, ax = -n.X * k, ay = -n.Y * ky, b = 8 * q / k;
  g.lineJoin = g.lineCap = "round";
  if (op.vias) {
    const MIN = [11.8, 12.9, 14, 15.2, 16.2], A = [0.9, 0.8, 0.62, 0.5, 0.5], G = [2.1, 1.6, 1.1, 0.9, 0.8];   // mismos valores de mapa.js
    for (let i = 4; i >= 0; i--) {
      const al = Math.min(1, (N - MIN[i]) / 0.8); if (al <= 0) continue;
      const an = G[i] * sujetar(2 ** ((N - 13.5) * 0.36), 0.7, 3.2), cerca = 1 - 0.45 * sujetar((N - 16) / 2, 0, 1), ray = i === 4;
      g.setLineDash(ray ? [3 * q, 4 * q] : []); g.strokeStyle = `rgba(255,255,255,${A[i] * al * cerca})`; g.lineWidth = an * q; if (!ray) g.beginPath();
      for (const r of D.v) {
        if (r.c !== i || r.x1 < n.X - b || r.x0 > n.X + n.w + b || r.y1 < n.Y - b || r.y0 > n.Y + n.h + b) continue;
        tramo(g, r.q, n, b, k, ky, ax, ay, ray);
      }
      if (ray) continue;
      if (i < 2 && N > 13) { const c = g.strokeStyle; g.strokeStyle = `rgba(5,14,28,${0.4 * al * cerca})`; g.lineWidth = (an + 2) * q; g.stroke(); g.strokeStyle = c; g.lineWidth = an * q; }
      g.stroke();
    }
    g.setLineDash([]);
  }
  const z = 2 ** N * 256 / K / s, ee = sujetar(Math.sqrt(z), 1, 1.5) * Math.max(0.8, s) * q, LI = limite;
  const linea = (ls, dash) => { g.setLineDash(dash); g.lineDashOffset = 0; const r = dash.length > 0; if (!r) g.beginPath(); for (const l of ls) tramo(g, l, n, b, k, ky, ax, ay, r); if (!r) g.stroke(); };
  if (op.lim) for (const [col, mas, al] of [[LI.contorno, 2.6, 0.85], [LI.color, 0.3, 1]]) for (const l of D.lim) {
    g.strokeStyle = col; g.globalAlpha = al * (l.d.length ? 0.9 : 1); g.lineWidth = (l.w + mas) * ee; linea(l.l, l.d.map((x) => x * ee));
  }
  if (D.foco) { g.globalAlpha = 1; g.strokeStyle = LI.color; g.lineWidth = 2.8 * ee; linea(D.foco, []); }
  return c.transferToImageBitmap();
}

onmessage = async ({ data: d }) => {
  if (d.t === "datos") { for (const k of ["v", "lim", "foco"]) if (d[k] !== undefined) D[k] = d[k]; return; }
  if (d.t === "lineas") { const img = lineas(d); postMessage({ t: "lineas", k: d.k, ver: d.ver, img: img }, img ? [img] : []); return; }
  try {
    limite = d.limite;
    const [c, l] = await Promise.all([leer(d.cerca, d.base, d.u), leer(d.lejos, d.base, d.u)]), s = sombrear(c, d.ext);
    postMessage({ t: "relieve", cerca: c, lejos: l, sombra: s }, [c.a.buffer, l.a.buffer, s.buffer]);
  } catch (e) { postMessage({ t: "error", error: String(e) }); }
};
