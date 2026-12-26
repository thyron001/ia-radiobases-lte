"""Icono de las antenas en el mapa 2D: monoposte con tres paneles con volumen (propuesta E1 del lienzo).

css(temas) devuelve la regla .ant con una sola imagen que trae las 24 variantes, y la posición de cada una:
.ant-<rc|ex>-<operadora>-<l|d>, y con .sel la elegida. Van ya dibujadas (WebP a triple resolución) y no como SVG
porque el navegador redibuja los SVG en cada cuadro del zoom: así el mapa gana cerca de un tercio de cuadros.
rc: sitio recomendado, a todo color. ex: radiobase actual, más pequeña y con la mitad de cada panel gris.
El pie del poste queda en el punto exacto (CAJA: x, y, ancho y alto del dibujo medidos desde ese punto).
"""
import base64
import io

from PIL import Image, ImageDraw

CAJA = (-18, -46, 46, 54)
RES, SUP = 3, 4          # resolución final y sobremuestreo para suavizar los bordes
OSCURO = {"claro": "#8E1209", "tigo": "#00522A", "cnt": "#003C78"}
VIVO = {"claro": "#F2685C", "tigo": "#2FB46C", "cnt": "#3F97E6"}


def mezcla(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02X}" for i in (1, 3, 5))


def panel(x, y, a, b, h, caras, borde):
    """Caja vista en diagonal: a y b son los anchos de la cara izquierda y de la derecha."""
    izq = [(x - a, y - a / 2), (x, y), (x, y - h), (x - a, y - a / 2 - h)]
    der = [(x, y), (x + b, y - b / 2), (x + b, y - b / 2 - h), (x, y - h)]
    tapa = [(x - a, y - a / 2 - h), (x, y - h), (x + b, y - b / 2 - h), (x + b - a, y - (a + b) / 2 - h)]
    silueta = [(x - a, y - a / 2), (x, y), (x + b, y - b / 2), (x + b, y - b / 2 - h), (x + b - a, y - (a + b) / 2 - h), (x - a, y - a / 2 - h)]
    return silueta, [(silueta, borde, 2.2)] + [(d, c, 0) for d, c in zip((izq, der, tapa), caras)]


def dibujo(rc, op, color, borde, tinta, sel):
    """Imagen de una variante. Cada pieza es (puntos, color, grosor del contorno del mismo color)."""
    caras = (color if rc else "#C9D3E0", mezcla(color, OSCURO[op], .85) if rc else color, mezcla(VIVO[op], "#FFFFFF", .25))
    poste = [(-2, -.8), (0, .6), (2, -.8), (1.5, -24), (-1.5, -24)]
    partes = [(poste, [([(-2, -.8), (0, .6), (0, -24), (-1.5, -24)], "#F3F6FA", 0), ([(0, .6), (2, -.8), (1.5, -24), (0, -24)], "#97A3B3", 0)]),
              panel(0, -21, 2.6, 2.6, 15.5, caras, borde), panel(-5.4, -16.5, 6, 2.4, 16, caras, borde), panel(5.4, -16.5, 2.4, 6, 16, caras, borde)]
    piezas = [(s, tinta, 9) for s, _ in partes] if sel else []
    piezas += [(s, borde, 4.4) for s, _ in partes] + [p for _, ps in partes for p in ps]
    x, y, w, h = CAJA
    f = RES * SUP
    k = f * (1 if rc else .76)
    pt = lambda q: (q[0] * k - x * f, q[1] * k - y * f)
    im = Image.new("RGBA", (w * f, h * f), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([pt(q) for q in [(-1, 1), (2, 1.6), (22, -9.2), (15, -9.8)]], fill=(4, 16, 31, 82))   # sombra
    for puntos, c, g in piezas:
        q = [pt(a) for a in puntos]
        d.polygon(q, fill=c)
        r = g * k / 2
        if r:
            d.line(q + q[:1], fill=c, width=round(2 * r))
            for a, b in q:
                d.ellipse((a - r, b - r, a + r, b + r), fill=c)
    return im.resize((w * RES, h * RES), Image.BOX)


def css(temas):
    """temas: {"l": colores del modo claro, "d": del oscuro}, con claro, tigo, cnt, exRing (borde) e ink (elegido)."""
    x, y, w, h = CAJA
    lista = [(t, rc, op, sel) for t in temas for rc in (True, False) for op in OSCURO for sel in (False, True)]
    col = len(lista) // 2
    hoja = Image.new("RGBA", (col * w * RES, 2 * h * RES), (0, 0, 0, 0))
    reglas = []
    for i, (t, rc, op, sel) in enumerate(lista):
        c, fila = i % col, i // col
        hoja.paste(dibujo(rc, op, temas[t][op], temas[t]["exRing"], temas[t]["ink"], sel), (c * w * RES, fila * h * RES))
        reglas.append(f'{".sel>" if sel else ""}.ant-{"rc" if rc else "ex"}-{op}-{t}{{background-position:{-c * w}px {-fila * h}px}}')
    b = io.BytesIO()
    hoja.save(b, "WEBP", quality=90, method=6)
    img = base64.b64encode(b.getvalue()).decode()
    return "\n".join([f".ant{{position:absolute;left:50%;top:50%;width:{w}px;height:{h}px;margin:{y}px 0 0 {x}px;pointer-events:none;"
                      f'background:url("data:image/webp;base64,{img}") 0 0/{col * w}px {2 * h}px no-repeat}}'] + reglas)
