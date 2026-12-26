"""Visor de radiobases LTE de las parroquias periurbanas de Cuenca (tesisucuenca.com).

Una sola página estática (todo el cálculo está hecho de antemano):
  /  Resultados en 3 pasos: cobertura de hoy, modelo y propuesta (ITM) frente a lo de hoy,
     en mapa 2D satelital o relieve 3D, con las radiobases actuales y los sitios recomendados.
     /resultados redirige aquí.

La página sale del tablero del lienzo de diseño con tools/visor/convertir_tableros.py.
"""
import gzip
import os
from functools import lru_cache

from flask import Flask, jsonify, redirect, request, send_from_directory

AQUI = os.path.dirname(os.path.abspath(__file__))
PAGINAS = os.path.join(AQUI, "templates")  # HTML ya armado; no pasa por Jinja (usa {{ }} de Vue)
app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 3600
TEXTO = {"text/html", "text/css", "text/javascript", "application/javascript", "application/json", "image/svg+xml"}


@lru_cache(maxsize=32)
def comprimido(datos):
    return gzip.compress(datos, 9, mtime=0)


@app.after_request
def acelerar(r):
    """Comprime los textos (cada uno una sola vez) y guarda un año lo que lleva su huella en ?v=."""
    if r.status_code in (200, 304) and request.path.startswith("/static/") and request.args.get("v"):
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    if r.mimetype in TEXTO:
        r.vary.add("Accept-Encoding")
        if r.status_code == 200 and request.method == "GET" and request.accept_encodings["gzip"]:
            r.direct_passthrough = False
            r.set_data(comprimido(r.get_data()))
            r.headers["Content-Encoding"] = "gzip"
            r.headers.pop("Accept-Ranges", None)
    return r


@app.route("/")
def resultados():
    return send_from_directory(PAGINAS, "resultados.html", max_age=0)


@app.route("/resultados")
def resultados_viejo():
    return redirect("/", code=301)


@app.route("/favicon.ico")
def favicon():
    return send_from_directory(os.path.join(AQUI, "static"), "favicon.ico", mimetype="image/vnd.microsoft.icon")


@app.route("/health")
def health():
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
