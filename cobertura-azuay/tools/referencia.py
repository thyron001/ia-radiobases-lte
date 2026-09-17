# -*- coding: utf-8 -*-
"""
Lee tools/referencia_latex.svg —la salida real de LaTeX del mismo diagrama, obtenida con

    latex diagrama_metodologia.tex && dvisvgm --exact-bbox diagrama_metodologia.dvi

— y devuelve la geometría exacta que calculó TeX: el rectángulo de cada figura y la línea
base de cada línea de texto, en centímetros y en las coordenadas del TikZ.

Sirve para que el SVG generado calce con el PDF hasta la décima de milímetro, en vez de
depender de una estimación de las métricas de las fuentes.
"""
from __future__ import annotations
import io
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
REFERENCIA = os.path.join(AQUI, "referencia_latex.svg")

# El SVG de dvisvgm está en bp, con el origen del dibujo desplazado. Estas dos constantes
# salen de la banda de la Etapa 1, cuyas esquinas en TikZ son (0,0) y (25.9,-7.5).
BP_POR_CM = 28.3465
OFFSET_X = -65.625
OFFSET_Y = -28.8242

NUM = re.compile(r"[-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?")


def _numeros(txt):
    return [float(n) for n in NUM.findall(txt)]


def _bbox_de_path(d):
    """Caja de un trazo. Sigue los comandos de dvisvgm (M, L, H, V, C y sus variantes
    relativas); en estas figuras —rectángulos redondeados, rombos y círculos— los extremos
    siempre caen en los puntos finales de los segmentos."""
    xs, ys = [], []
    x = yy = x0 = y0 = 0.0
    for cmd, args in re.findall(r"([MLHVCSQTAZmlhvcsqtaz])([^MLHVCSQTAZmlhvcsqtaz]*)", d):
        v = _numeros(args)
        rel = cmd.islower()
        c = cmd.upper()
        if c == "Z":
            x, yy = x0, y0
            continue
        i = 0
        paso = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}[c]
        primero = True
        while i + paso <= len(v):
            t = v[i:i + paso]
            if c in ("M", "L"):
                x, yy = (x + t[0], yy + t[1]) if rel else (t[0], t[1])
                if c == "M" and primero:
                    x0, y0 = x, yy
            elif c == "H":
                x = x + t[0] if rel else t[0]
            elif c == "V":
                yy = yy + t[0] if rel else t[0]
            elif c == "C":
                x, yy = (x + t[4], yy + t[5]) if rel else (t[4], t[5])
            elif c in ("S", "Q"):
                x, yy = (x + t[2], yy + t[3]) if rel else (t[2], t[3])
            elif c == "T":
                x, yy = (x + t[0], yy + t[1]) if rel else (t[0], t[1])
            elif c == "A":
                x, yy = (x + t[5], yy + t[6]) if rel else (t[5], t[6])
            xs.append(x); ys.append(yy)
            i += paso
            primero = False
    if not xs or not ys:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _a_cm(x, yy):
    return (x - OFFSET_X) / BP_POR_CM, (yy - OFFSET_Y) / BP_POR_CM


class Referencia(object):
    """Figuras y líneas de texto tal como las colocó LaTeX."""

    def __init__(self, ruta=REFERENCIA):
        self.figuras = []   # dicts: cx, cy, w, h  (cm, coordenadas SVG del diagrama)
        self.textos = []    # dicts: x, y (línea base) de los textos horizontales
        self.girados = []   # dicts: x, y de los rótulos girados de las bandas
        if not os.path.exists(ruta):
            return
        s = io.open(ruta, encoding="utf-8").read()

        for m in re.finditer(r"<path\b([^>]*)/>", s):
            attrs = m.group(1)
            if "stroke=" not in attrs or "fill='none'" not in attrs:
                continue
            if "stroke='#595959'" in attrs:      # flechas y líneas de unión
                continue
            d = re.search(r"d='([^']+)'", attrs)
            if not d:
                continue
            caja = _bbox_de_path(d.group(1))
            if not caja:
                continue
            x0, y0 = _a_cm(caja[0], caja[1])
            x1, y1 = _a_cm(caja[2], caja[3])
            self.figuras.append(dict(cx=(x0 + x1) / 2, cy=(y0 + y1) / 2,
                                     w=x1 - x0, h=y1 - y0))

        # dvisvgm agrupa varios renglones dentro de un mismo <text>: el primero va en los
        # atributos del elemento y los siguientes en <tspan> con su propia y. Cada y
        # distinta es una línea base.
        for m in re.finditer(r"<text\b([^>]*)>(.*?)</text>", s, flags=re.S):
            attrs, dentro = m.group(1), m.group(2)
            tr = re.search(r"transform='matrix\(([^)]+)\)'", attrs)
            if not tr:
                continue
            a, b, c, dd, e, f = _numeros(tr.group(1))
            girado = (a, b, c, dd) == (0.0, -1.0, 1.0, 0.0)
            if not girado and (a, b, c, dd) != (1.0, 0.0, 0.0, 1.0):
                continue
            xs = re.search(r"x='([-0-9.]+)'", attrs)
            ys = re.search(r"y='([-0-9.]+)'", attrs)
            if not xs or not ys:
                continue
            if girado:
                # Matriz (0 -1 1 0 e f): el punto (x,y) del texto cae en (y+e, f-x).
                x, yy = _a_cm(float(ys.group(1)) + e, f - float(xs.group(1)))
                self.girados.append(dict(x=x, y=yy))
                for t in re.finditer(r"<tspan\b([^>]*)>", dentro):
                    at = t.group(1)
                    tx = re.search(r"x='([-0-9.]+)'", at)
                    if not tx:
                        continue
                    ty = re.search(r"y='([-0-9.]+)'", at)
                    y2 = float(ty.group(1)) if ty else float(ys.group(1))
                    x3, y3 = _a_cm(y2 + e, f - float(tx.group(1)))
                    self.girados.append(dict(x=x3, y=y3))
                continue

            x, yy = _a_cm(float(xs.group(1)) + e, float(ys.group(1)) + f)
            self.textos.append(dict(x=x, y=yy))
            for t in re.finditer(r"<tspan\b([^>]*)>", dentro):
                at = t.group(1)
                ty = re.search(r"y='([-0-9.]+)'", at)
                if not ty:
                    continue                    # mismo renglón: el tspan solo mueve la x
                tx = re.search(r"x='([-0-9.]+)'", at)
                x2 = float(tx.group(1)) if tx else float(xs.group(1))
                x3, y3 = _a_cm(x2 + e, float(ty.group(1)) + f)
                self.textos.append(dict(x=x3, y=y3))

    def figura(self, cx, cy, tol=0.25):
        """Figura cuyo centro coincide con (cx, cy)."""
        mejor, dmin = None, tol
        for f in self.figuras:
            d = abs(f["cx"] - cx) + abs(f["cy"] - cy)
            if d < dmin:
                mejor, dmin = f, d
        return mejor

    def lineas_en(self, cx, cy, w, h, n):
        """Las n líneas base que caen dentro de la figura (ordenadas de arriba abajo).

        Las palabras de un mismo renglón comparten línea base, así que se agrupan; los
        superíndices (km²) quedan absorbidos por su renglón."""
        x0, x1 = cx - w / 2, cx + w / 2
        y0, y1 = cy - h / 2 - 0.05, cy + h / 2 + 0.05
        dentro = sorted(t["y"] for t in self.textos if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1)
        if not dentro:
            return None
        grupos = [[dentro[0]]]
        for v in dentro[1:]:
            if v - grupos[-1][0] <= 0.17:       # mismo renglón (incluye raíces y superíndices)
                grupos[-1].append(v)
            else:
                grupos.append([v])
        # La línea base del renglón es la que comparten más palabras.
        bases = []
        for g in grupos:
            frec = {}
            for v in g:
                frec[round(v, 3)] = frec.get(round(v, 3), 0) + 1
            bases.append(max(frec.items(), key=lambda kv: (kv[1], kv[0]))[0])
        return bases if len(bases) == n else None

    def linea_cerca(self, x, yy, rx=4.0, ry=0.75):
        """Línea base suelta (etiquetas Sí/No, notas) más cercana a (x, yy)."""
        mejor, dmin = None, 1e9
        for t in self.textos:
            if abs(t["x"] - x) > rx or abs(t["y"] - yy) > ry:
                continue
            d = abs(t["y"] - yy) * 3 + abs(t["x"] - x)
            if d < dmin:
                mejor, dmin = t, d
        return mejor

    def rotulo(self, cy, n):
        """Las n líneas base del rótulo girado de una banda centrada en cy."""
        cerca = [g for g in self.girados if abs(g["y"] - cy) < 4.0]
        if not cerca:
            return None
        cerca.sort(key=lambda g: g["x"])
        cols = [[cerca[0]]]
        for g in cerca[1:]:
            if abs(g["x"] - cols[-1][0]["x"]) <= 0.05:
                cols[-1].append(g)
            else:
                cols.append([g])
        if len(cols) != n:
            return None
        # El renglón girado se lee de abajo hacia arriba: su origen es la y mayor.
        return [(max(c, key=lambda g: g["y"])["y"], c[0]["x"]) for c in cols]
