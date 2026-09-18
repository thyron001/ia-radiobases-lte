# -*- coding: utf-8 -*-
"""
Construye el diagrama metodológico a partir de su ÚNICA fuente, el archivo TikZ
Documentos/Diagrama metodologia/diagrama_metodologia.tex:

  1. pdflatex  -> PDF (para la memoria y el botón "Descargar PDF").
  2. latex + dvisvgm -> SVG con las fuentes incrustadas, idéntico al PDF. En modo DVI el
     .tex envuelve cada bloque en <g id="..." class="bloque ..." data-etapa="N">, que es lo
     que usa la página /roadmap para abrir las explicaciones.
  3. Ajusta el SVG para incrustarlo en la página (id, sin ancho/alto fijos) y lo guarda en
     templates/_diagrama.svg.

Uso (desde la carpeta cobertura-azuay):
    python tools/construir_diagrama.py

Requiere una distribución de LaTeX con pdflatex, latex y dvisvgm (MiKTeX o TeX Live).
"""
from __future__ import annotations
import io
import os
import re
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.normpath(os.path.join(AQUI, ".."))
FUENTE_DIR = os.path.normpath(os.path.join(APP, "..", "Documentos", "Diagrama metodologia"))
FUENTE = "diagrama_metodologia.tex"

SALIDA_SVG = os.path.join(APP, "templates", "_diagrama.svg")
SALIDA_PDF = os.path.join(APP, "static", "docs", "diagrama_metodologia.pdf")
COPIA_PDF = os.path.normpath(os.path.join(APP, "..", "Metodologia", "Diagrama metodologia.pdf"))


def ejecutar(cmd):
    r = subprocess.run(cmd, cwd=FUENTE_DIR, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log = os.path.join(FUENTE_DIR, FUENTE.replace(".tex", ".log"))
        errores = ""
        if os.path.exists(log):
            errores = "\n".join(l for l in io.open(log, encoding="latin-1") if l.startswith("!"))
        sys.exit("Falló: %s\n%s\n%s" % (" ".join(cmd), r.stdout[-1500:], errores))
    return r


def ajustar_svg(svg):
    # Sin cabecera XML ni comentario del generador: el SVG va incrustado en el HTML.
    svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
    svg = re.sub(r"<!--.*?-->\s*", "", svg, flags=re.S)
    # Raíz: id fijo, tamaño fluido (lo controla la página) y descripción accesible.
    def raiz(m):
        attrs = m.group(1)
        attrs = re.sub(r"\s(width|height)='[^']*'", "", attrs)
        return ("<svg id='diagrama'%s role='img' "
                "aria-label='Diagrama metodológico del trabajo de titulación'>" % attrs)
    svg = re.sub(r"<svg([^>]*)>", raiz, svg, count=1)
    return svg


def main():
    tex = os.path.join(FUENTE_DIR, FUENTE)
    if not os.path.exists(tex):
        sys.exit("No encuentro %s" % tex)

    print("1/3  pdflatex ...")
    ejecutar(["pdflatex", "-interaction=nonstopmode", FUENTE])
    pdf = os.path.join(FUENTE_DIR, FUENTE.replace(".tex", ".pdf"))
    shutil.copyfile(pdf, SALIDA_PDF)
    if os.path.isdir(os.path.dirname(COPIA_PDF)):
        shutil.copyfile(pdf, COPIA_PDF)

    print("2/3  latex + dvisvgm ...")
    ejecutar(["latex", "-interaction=nonstopmode", FUENTE])
    dvi = FUENTE.replace(".tex", ".dvi")
    svg_crudo = FUENTE.replace(".tex", "_web.svg")
    ejecutar(["dvisvgm", "--font-format=woff2", "--exact-bbox", "--output=" + svg_crudo, dvi])

    print("3/3  ajustando el SVG ...")
    svg = io.open(os.path.join(FUENTE_DIR, svg_crudo), encoding="utf-8").read()
    svg = ajustar_svg(svg)
    io.open(SALIDA_SVG, "w", encoding="utf-8").write(svg)

    bloques = re.findall(r"<g id='([^']+)' class='bloque ([a-z]+)' data-etapa='(\d)'", svg)
    bloques += re.findall(r"<g class='bloque ([a-z]+)' data-etapa='(\d)' id='([^']+)'", svg)
    print("Listo: %s (%d KB, %d bloques)" % (SALIDA_SVG, len(svg) // 1024, len(bloques)))
    print("       %s" % SALIDA_PDF)


if __name__ == "__main__":
    main()
