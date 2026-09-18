# -*- coding: utf-8 -*-
"""
Genera templates/_diagrama.svg: el diagrama metodológico del trabajo de titulación como
SVG, con las MISMAS coordenadas, figuras y textos que la versión en LaTeX/TikZ
(Documentos/Diagrama metodologia/diagrama_metodologia.tex).

Cada bloque sale como <g class="bloque" id="..."> para poder darle interacciones desde
la página /roadmap.

    python tools/generar_diagrama.py
"""
from __future__ import annotations
import io
import os
import re

from referencia import Referencia

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "templates", "_diagrama.svg")

# --------------------------------------------------------------------------------------
# Unidades: el lienzo trabaja en centímetros, igual que el TikZ.
# --------------------------------------------------------------------------------------
PT = 2.54 / 72.27           # 1 pt de TeX en cm (LaTeX usa pt, no bp)

FS_SCRIPT = 7 * PT          # \scriptsize  (clase de 10 pt)
FS_FOOT = 8 * PT            # \footnotesize
LS_SCRIPT = 8 * PT          # interlineado de \scriptsize
LS_FOOT = 9.5 * PT
# Alto y profundidad de una línea respecto del cuerpo de la letra. Calibrados contra la
# salida real de LaTeX (dvisvgm del mismo .tex): con estos valores las cajas y las líneas
# de texto caen donde las pone TeX, con un error menor a 0.05 mm.
ASC = 0.7129
DESC = 0.2252

SEP = 3 * PT                # inner sep de los nodos
SEP_DEC = 0.5 * PT          # inner sep de los rombos
GROSOR = 0.7 * PT           # line width de cajas y flechas
GROSOR_BANDA = 0.8 * PT
R_CAJA = 2 * PT             # rounded corners de las cajas
R_BANDA = 5 * PT
R_TERM = 9 * PT

# --------------------------------------------------------------------------------------
# Colores (los mismos \definecolor del .tex)
# --------------------------------------------------------------------------------------
COLORES = {
    "datos":  (46, 117, 182),
    "capas":  (39, 134, 66),
    "modelo": (112, 48, 160),
    "eval":   (204, 102, 0),
    "web":    (192, 57, 43),
    "gris":   (90, 90, 90),
}


def mezcla(rgb, pct):
    """Equivalente a color!pct de xcolor: pct % de color y el resto blanco."""
    f = pct / 100.0
    return "#%02X%02X%02X" % tuple(round(c * f + 255 * (1 - f)) for c in rgb)


def negro(pct):
    v = round(255 * (1 - pct / 100.0))
    return "#%02X%02X%02X" % (v, v, v)


# Geometría exacta de la salida de LaTeX; si el archivo no está, se usa la estimación.
REF = Referencia()

LINEA = negro(65)       # black!65 de las flechas
TXT_LBL = negro(75)     # black!75 de las etiquetas Sí/No

# --------------------------------------------------------------------------------------
# Texto: markup mínimo  **negrita**  *cursiva*  `monoespaciado`
# --------------------------------------------------------------------------------------
TOKEN = re.compile(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)")


def escapar(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tspans(linea):
    partes = []
    for trozo in TOKEN.split(linea):
        if not trozo:
            continue
        if trozo.startswith("**"):
            partes.append('<tspan font-weight="bold">%s</tspan>' % escapar(trozo[2:-2]))
        elif trozo.startswith("*"):
            partes.append('<tspan font-style="italic">%s</tspan>' % escapar(trozo[1:-1]))
        elif trozo.startswith("`"):
            partes.append('<tspan class="mono">%s</tspan>' % escapar(trozo[1:-1]))
        else:
            partes.append(escapar(trozo))
    return "".join(partes)


def alto_texto(n, ls=LS_SCRIPT, fs=FS_SCRIPT):
    """Alto de un bloque de n líneas, como lo calcula TeX."""
    return (n - 1) * ls + (ASC + DESC) * fs


def bloque_texto(cx, cy, lineas, fs=FS_SCRIPT, ls=LS_SCRIPT, anclaje="middle", x_izq=None,
                 bases=None):
    """Devuelve los <text> de un bloque centrado verticalmente en cy. Si se conocen las
    líneas base reales de LaTeX (bases), se usan esas."""
    h = alto_texto(len(lineas), ls, fs)
    y0 = cy - h / 2 + ASC * fs
    x = cx if x_izq is None else x_izq
    out = []
    for i, linea in enumerate(lineas):
        yb = bases[i] if bases else y0 + i * ls
        out.append(
            '<text x="%.4f" y="%.4f" font-size="%.4f" text-anchor="%s">%s</text>'
            % (x, yb, fs, anclaje, tspans(linea))
        )
    return out


def medidas(cx, cy, w, h, lineas):
    """Ajusta tamaño y líneas base a lo que produjo LaTeX, si hay referencia."""
    fig = REF.figura(cx, cy)
    if fig:
        w, h = fig["w"], fig["h"]
    bases = REF.lineas_en(cx, cy, w, h, len(lineas)) if lineas else None
    return w, h, bases


# --------------------------------------------------------------------------------------
# Piezas del diagrama
# --------------------------------------------------------------------------------------
partes = []          # fragmentos SVG de la capa principal
fondo = []           # bandas de etapa (se dibujan primero)
NODOS = {}           # id -> (cx, cy, w, h, forma)


def y(v):
    """De coordenada TikZ (y hacia arriba) a coordenada SVG (y hacia abajo)."""
    return -v


def registrar(nid, cx, cy, w, h, forma="caja"):
    NODOS[nid] = dict(cx=cx, cy=cy, w=w, h=h, forma=forma)


def rect_redondeado(x0, y0, w, h, r):
    """Rectángulo redondeado dibujado como lo hace TikZ: empieza en la esquina superior
    derecha y recorre el contorno en sentido antihorario. Importa para que el guionado
    de las cajas punteadas caiga en los mismos sitios."""
    k = 0.5523                      # aproximación de un cuarto de círculo con Bézier
    x1, y1 = x0 + w, y0 + h
    d = ["M %.4f %.4f" % (x1 - r, y0)]
    d.append("H %.4f" % (x0 + r))
    d.append("C %.4f %.4f %.4f %.4f %.4f %.4f" % (x0 + r * (1 - k), y0, x0, y0 + r * (1 - k), x0, y0 + r))
    d.append("V %.4f" % (y1 - r))
    d.append("C %.4f %.4f %.4f %.4f %.4f %.4f" % (x0, y1 - r * (1 - k), x0 + r * (1 - k), y1, x0 + r, y1))
    d.append("H %.4f" % (x1 - r))
    d.append("C %.4f %.4f %.4f %.4f %.4f %.4f" % (x1 - r * (1 - k), y1, x1, y1 - r * (1 - k), x1, y1 - r))
    d.append("V %.4f" % (y0 + r))
    d.append("C %.4f %.4f %.4f %.4f %.4f %.4f" % (x1, y0 + r * (1 - k), x1 - r * (1 - k), y0, x1 - r, y0))
    d.append("Z")
    return " ".join(d)


def caja(nid, x, yy, lineas, color, estilo="proc", tw=None, minh=0.0, minw=0.0, etapa=""):
    """Nodo rectangular: proc (blanco), res (relleno) o conf (punteado)."""
    rgb = COLORES[color]
    w = max(minw, (tw or 0) + 2 * SEP)
    h = max(minh, alto_texto(len(lineas)) + 2 * SEP)
    cx, cy = x, y(yy)
    w, h, bases = medidas(cx, cy, w, h, lineas)
    relleno = {"proc": "#FFFFFF", "res": mezcla(rgb, 20), "conf": mezcla(rgb, 6)}[estilo]
    trazo = "#%02X%02X%02X" % rgb
    guion = ' stroke-dasharray="%.3f %.3f"' % (3 * PT, 3 * PT) if estilo == "conf" else ""
    g = ['<g class="bloque %s" id="%s"%s>' % (estilo, nid, (' data-etapa="%s"' % etapa) if etapa else "")]
    g.append(
        '<path class="forma" d="%s" fill="%s" stroke="%s" stroke-width="%.4f"%s/>'
        % (rect_redondeado(cx - w / 2, cy - h / 2, w, h, R_CAJA),
           relleno, trazo, GROSOR, guion)
    )
    g += bloque_texto(cx, cy, lineas, bases=bases)
    g.append("</g>")
    partes.append("\n".join(g))
    registrar(nid, cx, cy, w, h)


def rombo(nid, x, yy, lineas, color, tw=2.3, aspecto=2.2, etapa=""):
    rgb = COLORES[color]
    w_txt = tw + 2 * SEP_DEC
    h_txt = alto_texto(len(lineas)) + 2 * SEP_DEC
    h = h_txt + w_txt / aspecto          # forma diamond de TikZ
    w = aspecto * h
    cx, cy = x, y(yy)
    w, h, bases = medidas(cx, cy, w, h, lineas)
    pts = "%.4f,%.4f %.4f,%.4f %.4f,%.4f %.4f,%.4f" % (
        cx, cy - h / 2, cx + w / 2, cy, cx, cy + h / 2, cx - w / 2, cy)
    g = ['<g class="bloque decision" id="%s"%s>' % (nid, (' data-etapa="%s"' % etapa) if etapa else "")]
    g.append('<polygon class="forma" points="%s" fill="%s" stroke="#%02X%02X%02X" stroke-width="%.4f"/>'
             % (pts, mezcla(rgb, 10), rgb[0], rgb[1], rgb[2], GROSOR))
    g += bloque_texto(cx, cy, lineas, bases=bases)
    g.append("</g>")
    partes.append("\n".join(g))
    registrar(nid, cx, cy, w, h, "rombo")


def terminal(nid, x, yy, texto, minw=2.4, minh=0.7):
    cx, cy = x, y(yy)
    w, h, bases = medidas(cx, cy, minw, minh, [texto])
    g = ['<g class="bloque terminal" id="%s">' % nid]
    g.append('<rect class="forma" x="%.4f" y="%.4f" width="%.4f" height="%.4f" rx="%.4f" '
             'fill="%s" stroke="%s" stroke-width="%.4f"/>'
             % (cx - w / 2, cy - h / 2, w, h, R_TERM, negro(10), negro(60), GROSOR))
    g += bloque_texto(cx, cy, ["**%s**" % texto], fs=FS_FOOT, ls=LS_FOOT, bases=bases)
    g.append("</g>")
    partes.append("\n".join(g))
    registrar(nid, cx, cy, w, h)


def conector(nid, x, yy, texto="A"):
    cx, cy = x, y(yy)
    w, h, bases = medidas(cx, cy, 0.36, 0.36, [texto])
    r = w / 2
    g = ['<g class="bloque conector" id="%s">' % nid]
    g.append('<circle class="forma" cx="%.4f" cy="%.4f" r="%.4f" fill="#FFFFFF" stroke="%s" stroke-width="%.4f"/>'
             % (cx, cy, r, negro(70), GROSOR))
    g += bloque_texto(cx, cy, ["**%s**" % texto], bases=bases)
    g.append("</g>")
    partes.append("\n".join(g))
    registrar(nid, cx, cy, 2 * r, 2 * r, "circulo")


def suelto(x, yy, anclaje):
    """Ajusta un texto suelto (etiqueta o nota) a la línea base que le puso LaTeX.
    Cuando hay coincidencia se ancla por la izquierda, que es como la coloca TeX."""
    ref = REF.linea_cerca(x, yy)
    if ref:
        return ref["x"], ref["y"], "start"
    return x, yy, anclaje


def etiqueta(x, yy, texto, anclaje="middle", dy=0.0, color=TXT_LBL, negrita=True, fs=FS_SCRIPT):
    px, py, anc = suelto(x, y(yy) + dy, anclaje)
    partes.append('<text class="etiqueta" x="%.4f" y="%.4f" font-size="%.4f" text-anchor="%s" '
                  'fill="%s"%s>%s</text>'
                  % (px, py, fs, anc, color,
                     ' font-weight="bold"' if negrita else "", escapar(texto)))


def nota(x, yy, lineas, anclaje="middle"):
    """Texto gris de las notas junto a los bucles (anclado por su base, como en TikZ)."""
    for i, linea in enumerate(lineas):
        px, py, anc = suelto(x, y(yy) + i * LS_SCRIPT, anclaje)
        partes.append('<text class="nota" x="%.4f" y="%.4f" font-size="%.4f" text-anchor="%s" '
                      'fill="#%02X%02X%02X">%s</text>'
                      % (px, py, FS_SCRIPT, anc,
                         COLORES["gris"][0], COLORES["gris"][1], COLORES["gris"][2],
                         escapar(linea)))


def banda(color, arriba, abajo, titulo, subtitulo, etapa):
    rgb = COLORES[color]
    y1, y2 = y(arriba), y(abajo)
    fondo.append(
        '<g class="banda" data-etapa="%s">'
        '<rect x="0" y="%.4f" width="25.9" height="%.4f" rx="%.4f" fill="%s" stroke="%s" stroke-width="%.4f"/>'
        '<rect class="barra" x="0" y="%.4f" width="1.05" height="%.4f" rx="%.4f" fill="#%02X%02X%02X"/>'
        "</g>"
        % (etapa, y1, y2 - y1, R_BANDA, mezcla(rgb, 4), mezcla(rgb, 55), GROSOR_BANDA,
           y1, y2 - y1, R_BANDA, rgb[0], rgb[1], rgb[2])
    )
    cy = (y1 + y2) / 2
    lineas = ["**%s**" % titulo, subtitulo]
    origenes = REF.rotulo(cy, len(lineas))
    if not origenes:
        # Sin referencia: se centra el bloque a ojo dentro de la barra de color.
        h = alto_texto(2, LS_FOOT, FS_FOOT)
        base = 0.52 - h / 2 + ASC * FS_FOOT
        origenes = [(cy + alto_texto(len(lineas), LS_FOOT, FS_FOOT) / 2, base + i * LS_FOOT)
                    for i in range(len(lineas))]
    t = ['<g class="rotulo" data-etapa="%s">' % etapa]
    for linea, (oy, ox) in zip(lineas, origenes):
        # Cada renglón se gira sobre su propio origen, como hace TeX.
        t.append('<text transform="translate(%.4f,%.4f) rotate(-90)" x="0" y="0" '
                 'font-size="%.4f" text-anchor="start" fill="#FFFFFF">%s</text>'
                 % (ox, oy, FS_FOOT, tspans(linea)))
    t.append("</g>")
    fondo.append("\n".join(t))


# --------------------------------------------------------------------------------------
# Anclajes y trazos
# --------------------------------------------------------------------------------------
def borde(nid, lado):
    n = NODOS[nid]
    if n["forma"] == "circulo":
        r = n["w"] / 2
        return {"n": (n["cx"], n["cy"] - r), "s": (n["cx"], n["cy"] + r),
                "e": (n["cx"] + r, n["cy"]), "w": (n["cx"] - r, n["cy"])}[lado]
    return {"n": (n["cx"], n["cy"] - n["h"] / 2), "s": (n["cx"], n["cy"] + n["h"] / 2),
            "e": (n["cx"] + n["w"] / 2, n["cy"]), "w": (n["cx"] - n["w"] / 2, n["cy"])}[lado]


def P(*coords):
    """Puntos en coordenadas TikZ -> lista de puntos SVG."""
    return [(c[0], y(c[1])) for c in coords]


def trazo(puntos, flecha=True, clase="arista"):
    d = "M %.4f %.4f " % puntos[0] + " ".join("L %.4f %.4f" % p for p in puntos[1:])
    partes.append('<path class="%s" d="%s" fill="none" stroke="%s" stroke-width="%.4f"%s/>'
                  % (clase, d, LINEA, GROSOR, ' marker-end="url(#punta)"' if flecha else ""))


def linea(*coords):
    trazo(P(*coords), flecha=False)


def flecha(*coords):
    trazo(P(*coords), flecha=True)


def de(nid, lado):
    return borde(nid, lado)


def flecha_nodos(desde, lado1, hasta, lado2, intermedios=()):
    pts = [de(desde, lado1)] + [(c[0], y(c[1])) for c in intermedios] + [de(hasta, lado2)]
    trazo(pts, flecha=True)


# ======================================================================================
# 1. INICIO + ETAPA 1
# ======================================================================================
banda("datos", 0, -7.5, "Etapa 1 (OE1)", "Adquisición y estructuración de datos", "1")
terminal("inicio", 13.5, 0.95, "INICIO")

ENTRADAS = [
    (3.225, "in-mapas", ["**Mapas de cobertura**", "predictivos 2G, 3G y 4G",
                         "de Movistar y Claro (SHP)", "entregados a la ARCOTEL"]),
    (7.335, "in-radiobases", ["**Radiobases existentes**", "ubicación, tecnología",
                              "y altura de antena", "(ARCOTEL)"]),
    (11.445, "in-topografia", ["**Topografía**", "DEM Copernicus GLO-30",
                               "(30 m) y curvas de nivel", "de 10 y 25 m"]),
    (15.555, "in-poblacion", ["**Población**", "Censo INEC 2022",
                              "por sector censal", "(densidad, viviendas)"]),
    (19.665, "in-infraestructura", ["**Infraestructura clave**", "escuelas, centros de salud,",
                                    "urbanizaciones, vías", "y red eléctrica (OSM)"]),
    (23.775, "in-suelo", ["**Suelo y límites**", "conductividad (ITU-R P.527),",
                          "uso del suelo y límite", "parroquial de El Valle"]),
]
for x, nid, txt in ENTRADAS:
    caja(nid, x, -1.55, txt, "datos", "res", tw=3.55, minh=1.75, etapa="1")

linea((3.225, -0.3), (23.775, -0.3))
linea((13.5, 0.95 - 0.35), (13.5, -0.3))
for x, nid, _ in ENTRADAS:
    flecha((x, -0.3), (x, -0.675))
    linea((x, -2.425), (x, -2.85))
linea((3.225, -2.85), (23.775, -2.85))

caja("n-inventario", 4.2, -4.6,
     ["**Inventario de capas**", "formato, sistema de referencia,",
      "resolución y fecha de cada fuente"], "datos", tw=5.2, etapa="1")
flecha((4.2, -2.85), (4.2, -4.6 + NODOS["n-inventario"]["h"] / 2))

caja("n-manual", 10.6, -3.85,
     ["**Componente manual (QGIS)**", "verificación visual, corrección de geometrías",
      "y recorte a El Valle con margen de 1.5 km"], "datos", tw=5.8, etapa="1")
caja("n-automatico", 10.6, -5.45,
     ["**Componente automatizado (Python)**", "GeoPandas y Rasterio: reproyección a",
      "EPSG:32717, bandas de señal disjuntas,", "conversión vector–ráster y remuestreo"],
     "datos", tw=5.8, etapa="1")
linea((borde("n-inventario", "e")[0], -4.6), (7.15, -4.6))
linea((7.15, -3.85), (7.15, -5.45))
flecha((7.15, -3.85), (borde("n-manual", "w")[0], -3.85))
flecha((7.15, -5.45), (borde("n-automatico", "w")[0], -5.45))

rombo("d-capas", 16.9, -4.65, ["¿Capas", "consistentes", "y completas?"], "datos", etapa="1")
linea((borde("n-manual", "e")[0], -3.85), (14.15, -3.85))
linea((borde("n-automatico", "e")[0], -5.45), (14.15, -5.45))
linea((14.15, -3.85), (14.15, -5.45))
flecha((14.15, -4.65), (borde("d-capas", "w")[0], -4.65))

caja("n-basedatos", 22.8, -4.65,
     ["**Base de datos geoespacial unificada**", "GeoPackage en EPSG:32717"],
     "datos", "res", tw=5.2, etapa="1")
flecha((borde("d-capas", "e")[0], -4.65), (borde("n-basedatos", "w")[0], -4.65))
etiqueta((borde("d-capas", "e")[0] + borde("n-basedatos", "w")[0]) / 2, -4.65, "Sí", dy=-0.07)
flecha((16.9, -4.65 - NODOS["d-capas"]["h"] / 2), (16.9, -7.0), (4.2, -7.0),
       (4.2, -4.6 - NODOS["n-inventario"]["h"] / 2))
etiqueta(16.95, -5.95, "No", anclaje="start")
nota(10.6, -7.0, ["corregir y volver a procesar las capas"])

# ======================================================================================
# 2. ETAPA 2
# ======================================================================================
banda("capas", -7.9, -21.0, "Etapa 2 (OE1 y OE2)",
      "Diagnóstico de cobertura y procesamiento de capas", "2")

caja("n-diagnostico", 22.8, -9.2,
     ["**Diagnóstico de la cobertura actual**", "área (km²) y porcentaje por nivel",
      "de señal, tecnología y operadora"], "capas", tw=5.2, etapa="2")
flecha((22.8, -4.65 - NODOS["n-basedatos"]["h"] / 2), (22.8, -9.2 + NODOS["n-diagnostico"]["h"] / 2))

caja("n-deficit", 16.6, -9.2,
     ["**Zonas con cobertura 4G deficiente**", "RSRP < −120 dBm o sin servicio;",
      "población y sectores afectados"], "capas", tw=5.2, etapa="2")
flecha((borde("n-diagnostico", "w")[0], -9.2), (borde("n-deficit", "e")[0], -9.2))

caja("n-malla", 10.6, -9.2,
     ["**Discretización del territorio**", "malla regular de celdas sobre",
      "el área de estudio"], "capas", tw=4.8, etapa="2")
flecha((borde("n-deficit", "w")[0], -9.2), (borde("n-malla", "e")[0], -9.2))

CELDAS = [(-8.55, "c-100", "Celda de 100 m"), (-9.2, "c-250", "Celda de 250 m"),
          (-9.85, "c-500", "Celda de 500 m")]
for yy, nid, txt in CELDAS:
    caja(nid, 4.2, yy, [txt], "capas", "conf", tw=3.4, minh=0.5, etapa="2")
linea((borde("n-malla", "w")[0], -9.2), (7.3, -9.2))
linea((7.3, -8.55), (7.3, -9.85))
for yy, nid, _ in CELDAS:
    flecha((7.3, yy), (borde(nid, "e")[0], yy))
    linea((borde(nid, "w")[0], yy), (1.75, yy))

caja("n-extraccion", 13.5, -11.2,
     ["**Extracción de características por celda** (estadística zonal sobre cada capa)"],
     "capas", tw=9.8, etapa="2")
linea((1.75, -8.55), (1.75, -11.2))
flecha((1.75, -11.2), (borde("n-extraccion", "w")[0], -11.2))

linea((13.5, -11.2 - NODOS["n-extraccion"]["h"] / 2), (13.5, -11.95))
linea((4.2, -11.95), (22.8, -11.95))
GRUPOS = [
    (4.2, "g-cobertura", ["**Cobertura**", "nivel de señal 4G, 3G y 2G",
                          "fracción del área con déficit 4G",
                          "distancia a la radiobase más cercana",
                          "número de radiobases en un radio *r*"]),
    (10.4, "g-topografia", ["**Topografía**", "altitud media y máxima",
                            "pendiente media del terreno",
                            "índice de posición topográfica",
                            "visibilidad sobre el entorno"]),
    (16.6, "g-social", ["**Beneficio social**", "población y densidad poblacional",
                        "población sin cobertura 4G", "escuelas y centros de salud",
                        "urbanizaciones"]),
    (22.8, "g-viabilidad", ["**Viabilidad de instalación**", "distancia a vías de acceso",
                            "distancia a la red eléctrica", "uso y conductividad del suelo",
                            "zonas de exclusión"]),
]
for x, nid, txt in GRUPOS:
    caja(nid, x, -13.2, txt, "capas", tw=5.5, minh=1.75, etapa="2")
    flecha((x, -11.95), (x, -13.2 + NODOS[nid]["h"] / 2))
    linea((x, -13.2 - NODOS[nid]["h"] / 2), (x, -14.55))
linea((4.2, -14.55), (22.8, -14.55))

caja("n-exploratorio", 4.2, -15.9,
     ["**Análisis exploratorio**", "distribuciones, valores atípicos",
      "y faltantes; correlación de Spearman"], "capas", tw=5.2, etapa="2")
flecha((4.2, -14.55), (4.2, -15.9 + NODOS["n-exploratorio"]["h"] / 2))

rombo("d-redundantes", 10.4, -15.9, ["¿Variables", "redundantes?", "(|ρ| > 0.9)"],
      "capas", etapa="2")
flecha((borde("n-exploratorio", "e")[0], -15.9), (borde("d-redundantes", "w")[0], -15.9))

caja("n-eliminar", 10.4, -17.65,
     ["Eliminar o combinar las", "variables redundantes"], "capas", tw=4.2, etapa="2")
flecha((10.4, -15.9 - NODOS["d-redundantes"]["h"] / 2), (10.4, -17.65 + NODOS["n-eliminar"]["h"] / 2))
etiqueta(10.5, -16.65, "Sí", anclaje="start")
flecha((borde("n-eliminar", "w")[0], -17.65), (4.2, -17.65),
       (4.2, -15.9 - NODOS["n-exploratorio"]["h"] / 2))

caja("n-etiquetas", 16.6, -15.9,
     ["**Construcción de etiquetas**", "1 = celda adecuada", "0 = celda no adecuada"],
     "capas", tw=5.2, etapa="2")
flecha((borde("d-redundantes", "e")[0], -15.9), (borde("n-etiquetas", "w")[0], -15.9))
etiqueta((borde("d-redundantes", "e")[0] + borde("n-etiquetas", "w")[0]) / 2, -15.9, "No", dy=-0.07)

linea((16.6, -15.9 - NODOS["n-etiquetas"]["h"] / 2), (16.6, -16.85))
linea((16.6, -16.85), (22.8, -16.85))
caja("n-estrategia-a", 16.6, -17.9,
     ["**Estrategia A**", "positivas: celdas con radiobases existentes;",
      "negativas: muestreo de celdas sin radiobase"], "capas", "conf", tw=5.2, etapa="2")
caja("n-estrategia-b", 22.8, -17.9,
     ["**Estrategia B**", "reglas multicriterio: déficit de cobertura,",
      "viabilidad topográfica y beneficio social"], "capas", "conf", tw=5.2, etapa="2")
flecha((16.6, -16.85), (16.6, -17.9 + NODOS["n-estrategia-a"]["h"] / 2))
flecha((22.8, -16.85), (22.8, -17.9 + NODOS["n-estrategia-b"]["h"] / 2))
linea((16.6, -17.9 - NODOS["n-estrategia-a"]["h"] / 2), (16.6, -19.05))
linea((22.8, -17.9 - NODOS["n-estrategia-b"]["h"] / 2), (22.8, -19.05))
linea((16.6, -19.05), (22.8, -19.05))

caja("n-tabla", 19.7, -20.1,
     ["**Tabla de entrenamiento**", "una fila por celda: *p* características y su etiqueta"],
     "capas", "res", tw=6.0, etapa="2")
flecha((19.7, -19.05), (19.7, -20.1 + NODOS["n-tabla"]["h"] / 2))

caja("n-balanceo", 10.4, -20.1,
     ["**Balanceo de clases y partición de datos**",
      "pesos por clase o submuestreo de la clase mayoritaria;",
      "partición estratificada 70 % entrenamiento / 30 % prueba"], "capas", tw=7.8, etapa="2")
flecha((borde("n-tabla", "w")[0], -20.1), (borde("n-balanceo", "e")[0], -20.1))

# ======================================================================================
# 3. ETAPA 3
# ======================================================================================
banda("modelo", -21.4, -32.3, "Etapa 3 (OE2)", "Modelo predictivo Random Forest", "3")

caja("n-configuracion", 4.2, -23.3,
     ["**Configuración experimental**", "tamaño de celda × estrategia",
      "de etiquetado", "(6 combinaciones)"], "modelo", tw=5.2, minh=1.8, etapa="3")
flecha((borde("n-balanceo", "w")[0], -20.1), (4.2, -20.1), (4.2, -23.3 + 0.9))

caja("n-modelo-base", 10.4, -23.3,
     ["**Modelo base Random Forest**", "scikit-learn: *B* = 100 árboles,",
      "*m* = √*p* características por nodo,", "criterio de división de Gini"],
     "modelo", tw=5.2, minh=1.8, etapa="3")
flecha((borde("n-configuracion", "e")[0], -23.3), (borde("n-modelo-base", "w")[0], -23.3))

caja("n-hiperparametros", 16.6, -23.3,
     ["**Ajuste de hiperparámetros**", "búsqueda en malla + validación cruzada",
      "espacial por bloques (*k* = 10)", "`n_estimators`: 100, 300, 500",
      "`max_depth`: 10, 20, sin límite", "`max_features`: √*p*, *p*/3"],
     "modelo", tw=5.2, minh=1.8, etapa="3")
flecha((borde("n-modelo-base", "e")[0], -23.3), (borde("n-hiperparametros", "w")[0], -23.3))

caja("n-entrenamiento", 22.8, -23.3,
     ["**Entrenamiento**", "ajuste del bosque con el 70 %",
      "de las celdas y cálculo del", "error OOB"], "modelo", tw=5.2, minh=1.8, etapa="3")
flecha((borde("n-hiperparametros", "e")[0], -23.3), (borde("n-entrenamiento", "w")[0], -23.3))

conector("con-a2", 16.6, -21.85)
flecha((16.6, -21.85 - 0.18), (16.6, -23.3 + NODOS["n-hiperparametros"]["h"] / 2))

caja("n-evaluacion", 22.8, -26.0,
     ["**Evaluación con el 30 % de prueba**", "matriz de confusión, exactitud,",
      "precisión, exhaustividad, F1,", "AUC-ROC y error OOB"], "modelo", tw=5.2, etapa="3")
flecha((22.8, -23.3 - NODOS["n-entrenamiento"]["h"] / 2), (22.8, -26.0 + NODOS["n-evaluacion"]["h"] / 2))

rombo("d-mejora", 16.6, -26.0, ["¿Mejores resultados", "que en la iteración", "anterior?"],
      "modelo", etapa="3")
flecha((borde("n-evaluacion", "w")[0], -26.0), (borde("d-mejora", "e")[0], -26.0))
flecha((16.6, -26.0 + NODOS["d-mejora"]["h"] / 2), (16.6, -23.3 - NODOS["n-hiperparametros"]["h"] / 2))
etiqueta(16.7, -24.65, "No", anclaje="start")

caja("n-importancia", 10.4, -26.0,
     ["**Importancia de variables**", "reducción media del índice de Gini",
      "y permutación sobre muestras OOB"], "modelo", tw=5.2, etapa="3")
flecha((borde("d-mejora", "w")[0], -26.0), (borde("n-importancia", "e")[0], -26.0))
etiqueta((borde("d-mejora", "w")[0] + borde("n-importancia", "e")[0]) / 2, -26.0, "Sí", dy=-0.07)

caja("n-reduccion", 4.2, -26.0,
     ["**Reducción de variables**", "reentrenamiento con las más",
      "influyentes y comparación con un", "árbol de decisión CART (línea base)"],
     "modelo", tw=5.2, etapa="3")
flecha((borde("n-importancia", "w")[0], -26.0), (borde("n-reduccion", "e")[0], -26.0))

caja("n-registro", 4.2, -28.7,
     ["**Registro de resultados**", "métricas e importancia de variables",
      "de la configuración evaluada"], "modelo", tw=5.2, etapa="3")
flecha((4.2, -26.0 - NODOS["n-reduccion"]["h"] / 2), (4.2, -28.7 + NODOS["n-registro"]["h"] / 2))

rombo("d-configuraciones", 10.4, -28.7, ["¿Se evaluaron", "todas las", "configuraciones?"],
      "modelo", etapa="3")
flecha((borde("n-registro", "e")[0], -28.7), (borde("d-configuraciones", "w")[0], -28.7))
# El retorno sube por el pasillo libre entre la barra de la etapa (x = 1.05) y el borde
# izquierdo de las cajas (x ≈ 1.5), para no cruzarlas.
flecha((10.4, -28.7 - NODOS["d-configuraciones"]["h"] / 2), (10.4, -30.1), (1.27, -30.1),
       (1.27, -23.3), (borde("n-configuracion", "w")[0], -23.3))
etiqueta(10.45, -29.8, "No", anclaje="start")
nota(1.37, -30.1 + 0.07, ["elegir la siguiente configuración"], anclaje="start")

caja("n-mejor-modelo", 16.6, -28.7,
     ["**Selección del mejor modelo**", "mayor F1 y AUC en validación",
      "cruzada espacial"], "modelo", tw=5.2, etapa="3")
flecha((borde("d-configuraciones", "e")[0], -28.7), (borde("n-mejor-modelo", "w")[0], -28.7))
etiqueta((borde("d-configuraciones", "e")[0] + borde("n-mejor-modelo", "w")[0]) / 2, -28.7, "Sí", dy=-0.07)

caja("n-idoneidad", 22.8, -28.7,
     ["**Mapa de idoneidad**", "fracción de votos de cada celda",
      "como puntuación entre 0 y 1"], "modelo", "res", tw=5.2, etapa="3")
flecha((borde("n-mejor-modelo", "e")[0], -28.7), (borde("n-idoneidad", "w")[0], -28.7))

caja("n-filtrado", 22.8, -31.3,
     ["**Filtrado de candidatas**", "celdas con déficit de cobertura 4G",
      "y fuera de zonas de exclusión"], "modelo", tw=5.2, etapa="3")
flecha((22.8, -28.7 - NODOS["n-idoneidad"]["h"] / 2), (22.8, -31.3 + NODOS["n-filtrado"]["h"] / 2))

caja("n-ranking", 16.6, -31.3,
     ["**Ranking de ubicaciones**", "*N* celdas de mayor puntuación con",
      "separación mínima entre sitios"], "modelo", tw=5.2, etapa="3")
flecha((borde("n-filtrado", "w")[0], -31.3), (borde("n-ranking", "e")[0], -31.3))

caja("n-ubicaciones", 10.4, -31.3,
     ["**Ubicaciones recomendadas**", "escenarios con *N* = 1, 2 y 3",
      "nuevas radiobases"], "modelo", "res", tw=5.2, etapa="3")
flecha((borde("n-ranking", "w")[0], -31.3), (borde("n-ubicaciones", "e")[0], -31.3))

# ======================================================================================
# 4. ETAPA 4
# ======================================================================================
banda("eval", -32.7, -42.4, "Etapa 4 (OE3)", "Evaluación frente a planificación tradicional", "4")

caja("n-radiomobile", 4.2, -34.3,
     ["**Configuración de Radio Mobile**", "DEM SRTM de 30 m; modelo",
      "Longley-Rice (ITM); frecuencia LTE,", "PIRE, altura y ganancia de antena;",
      "conductividad y permitividad del", "suelo; umbral de −120 dBm"],
     "eval", tw=5.2, etapa="4")
flecha((borde("n-ubicaciones", "w")[0], -31.3), (4.2, -31.3),
       (4.2, -34.3 + NODOS["n-radiomobile"]["h"] / 2))

caja("n-escenario0", 10.4, -34.3,
     ["**Escenario 0 (referencia)**", "simulación de la cobertura de",
      "las radiobases existentes"], "eval", tw=5.2, etapa="4")
flecha((borde("n-radiomobile", "e")[0], -34.3), (borde("n-escenario0", "w")[0], -34.3))

rombo("d-concuerda", 16.6, -34.3, ["¿Concuerda con", "el mapa de la", "operadora?"],
      "eval", etapa="4")
flecha((borde("n-escenario0", "e")[0], -34.3), (borde("d-concuerda", "w")[0], -34.3))
flecha((16.6, -34.3 - NODOS["d-concuerda"]["h"] / 2), (16.6, -36.0), (4.2, -36.0),
       (4.2, -34.3 - NODOS["n-radiomobile"]["h"] / 2))
etiqueta(16.65, -35.55, "No", anclaje="start")
nota(10.4, -36.0, ["calibrar los parámetros de simulación"])

caja("n-calibrada", 22.8, -34.3,
     ["**Simulación calibrada**", "coincidencia de niveles de cobertura",
      "con el mapa de la operadora"], "eval", "res", tw=5.2, etapa="4")
flecha((borde("d-concuerda", "e")[0], -34.3), (borde("n-calibrada", "w")[0], -34.3))
etiqueta((borde("d-concuerda", "e")[0] + borde("n-calibrada", "w")[0]) / 2, -34.3, "Sí", dy=-0.07)

linea((22.8, -34.3 - NODOS["n-calibrada"]["h"] / 2), (22.8, -36.6))
linea((5.2, -36.6), (22.8, -36.6))
ESCENARIOS = [
    (5.2, "n-escenario1", ["**Escenario 1: modelo propuesto**", "radiobases existentes + ubicaciones",
                           "recomendadas por Random Forest"]),
    (13.5, "n-escenario2", ["**Escenario 2: planificación tradicional**", "radiobases existentes + sitios elegidos",
                            "por criterio del planificador (mayor altitud)"]),
    (21.8, "n-escenario3", ["**Escenario 3: control**", "radiobases existentes + ubicaciones",
                            "aleatorias en la zona deficiente"]),
]
for x, nid, txt in ESCENARIOS:
    caja(nid, x, -37.8, txt, "eval", "conf", tw=7.3, etapa="4")
    flecha((x, -36.6), (x, -37.8 + NODOS[nid]["h"] / 2))
    linea((x, -37.8 - NODOS[nid]["h"] / 2), (x, -38.95))
linea((5.2, -38.95), (21.8, -38.95))

caja("n-metricas", 5.2, -40.85,
     ["**Métricas de cobertura por escenario**",
      "área con señal ≥ −120 dBm (km² y %) e incremento",
      "frente al escenario 0; población, escuelas y centros",
      "de salud cubiertos; señal media en zonas de interés;",
      "solapamiento con la cobertura existente"], "eval", tw=7.3, etapa="4")
flecha((5.2, -38.95), (5.2, -40.85 + NODOS["n-metricas"]["h"] / 2))

caja("n-comparativo", 12.4, -40.85,
     ["**Análisis comparativo**", "diferencias entre escenarios e",
      "inspección visual de los mapas"], "eval", tw=4.8, etapa="4")
flecha((borde("n-metricas", "e")[0], -40.85), (borde("n-comparativo", "w")[0], -40.85))

rombo("d-mejora-cobertura", 18.2, -40.85,
      ["¿El escenario 1", "mejora la cobertura", "satisfactoriamente?"], "eval", etapa="4")
flecha((borde("n-comparativo", "e")[0], -40.85), (borde("d-mejora-cobertura", "w")[0], -40.85))

conector("con-a1", 23.3, -40.85)
flecha((borde("d-mejora-cobertura", "e")[0], -40.85), (23.3 - 0.18, -40.85))
etiqueta((borde("d-mejora-cobertura", "e")[0] + 23.3 - 0.18) / 2, -40.85, "No", dy=-0.07)
nota(23.6, -40.85 + LS_SCRIPT / 2 - 0.02, ["reajustar el", "modelo"], anclaje="start")

# ======================================================================================
# 5. ETAPA 5 + cierre
# ======================================================================================
banda("web", -42.8, -48.5, "Etapa 5 (OE4)", "Plataforma web interactiva", "5")

caja("n-exportacion", 18.2, -44.5,
     ["**Exportación de resultados**", "capas en GeoJSON y teselas",
      "vectoriales PMTiles"], "web", tw=5.2, etapa="5")
flecha((18.2, -40.85 - NODOS["d-mejora-cobertura"]["h"] / 2),
       (18.2, -44.5 + NODOS["n-exportacion"]["h"] / 2))
etiqueta(18.3, -42.1, "Sí", anclaje="start")

caja("n-servidor", 11.2, -43.75,
     ["**Servidor (Flask)**", "API de capas, escenarios y métricas"], "web", tw=6.8, etapa="5")
caja("n-interfaz", 11.2, -45.35,
     ["**Interfaz (MapLibre GL JS)**", "cobertura por operadora, mapa de idoneidad,",
      "ubicaciones recomendadas y comparador", "de la cobertura antes y después"],
     "web", tw=6.8, etapa="5")
linea((borde("n-exportacion", "w")[0], -44.5), (15.1, -44.5))
linea((15.1, -43.75), (15.1, -45.35))
flecha((15.1, -43.75), (borde("n-servidor", "e")[0], -43.75))
flecha((15.1, -45.35), (borde("n-interfaz", "e")[0], -45.35))

caja("n-despliegue", 4.2, -44.5,
     ["**Despliegue**", "servidor privado virtual con", "Dokploy (tesisucuenca.com)"],
     "web", tw=4.8, etapa="5")
linea((borde("n-servidor", "w")[0], -43.75), (7.25, -43.75))
linea((borde("n-interfaz", "w")[0], -45.35), (7.25, -45.35))
linea((7.25, -43.75), (7.25, -45.35))
flecha((7.25, -44.5), (borde("n-despliegue", "e")[0], -44.5))

rombo("d-pruebas", 4.2, -47.1, ["¿Pruebas en", "escritorio y móvil", "correctas?"],
      "web", etapa="5")
flecha((4.2, -44.5 - NODOS["n-despliegue"]["h"] / 2), (4.2, -47.1 + NODOS["d-pruebas"]["h"] / 2))
flecha((borde("d-pruebas", "e")[0], -47.1), (11.2, -47.1),
       (11.2, -45.35 - NODOS["n-interfaz"]["h"] / 2))
etiqueta(7.0, -47.1, "No", dy=-0.07)
nota(9.6, -47.1 + 0.07, ["corregir errores"])

caja("n-documentacion", 4.2, -49.75,
     ["**Análisis y documentación**", "de resultados (Capítulo 5)"], "gris", tw=4.8)
flecha((4.2, -47.1 - NODOS["d-pruebas"]["h"] / 2), (4.2, -49.75 + NODOS["n-documentacion"]["h"] / 2))
etiqueta(4.3, -48.35, "Sí", anclaje="start")
terminal("fin", 9.4, -49.75, "FIN")
flecha((borde("n-documentacion", "e")[0], -49.75), (borde("fin", "w")[0], -49.75))

# ======================================================================================
# Simbología
# ======================================================================================
partes.append('<g class="simbologia">')
etiqueta(12.4, -49.75, "Simbología:", anclaje="start", dy=0.09, color="#000000")
for x, estilo in ((14.75, "proc"), (17.25, "res"), (20.65, "conf")):
    caja("leg-%s" % estilo, x, -49.75, [], "gris", estilo, tw=0.9 - 2 * SEP, minh=0.45, minw=0.9)
for x, txt in ((15.3, "proceso"), (17.8, "datos o resultado"), (21.2, "configuración experimental")):
    etiqueta(x, -49.75, txt, anclaje="start", dy=0.09, color="#000000", negrita=False)
rombo("leg-decision", 13.15, -50.45, [], "gris", tw=0.7 - 2 * SEP_DEC, aspecto=1.6)
conector("leg-conector", 15.6, -50.45)
for x, txt in ((13.65, "decisión"), (15.9, "conector"), (17.8, "OE: objetivo específico")):
    etiqueta(x, -50.45, txt, anclaje="start", dy=0.09, color="#000000", negrita=False)
partes.append("</g>")

# ======================================================================================
# Ensamblado
# ======================================================================================
VIEWBOX = (-0.2249, -1.5232, 26.3499, 52.4464)   # x, y, ancho, alto (cm)
# Coincide con el recuadro del PDF: caja del dibujo + borde de 6 pt de standalone.

svg = []
svg.append(
    '<svg id="diagrama" xmlns="http://www.w3.org/2000/svg" viewBox="%.2f %.2f %.2f %.2f" '
    'role="img" aria-label="Diagrama metodológico del trabajo de titulación">'
    % VIEWBOX)
svg.append("""<defs>
  <marker id="punta" markerUnits="userSpaceOnUse" markerWidth="0.22" markerHeight="0.18"
          viewBox="0 0 0.2 0.16" refX="0.2" refY="0.08" orient="auto">
    <path d="M0.2,0.08 L0,0 L0.05,0.08 L0,0.16 Z" fill="%s"/>
  </marker>
</defs>""" % LINEA)
svg.append('<g class="fondo">')
svg += fondo
svg.append("</g>")
svg.append('<g class="contenido">')
svg += partes
svg.append("</g>")
svg.append("</svg>")

with io.open(os.path.normpath(SALIDA), "w", encoding="utf-8") as f:
    f.write("\n".join(svg) + "\n")

print("Escrito %s (%d bloques)" % (os.path.normpath(SALIDA), len(NODOS)))
