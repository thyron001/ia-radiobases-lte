"""Visor de radiobases LTE de las parroquias periurbanas de Cuenca (tesisucuenca.com).

Una sola página estática (todo el cálculo está hecho de antemano):
  /  Resultados en 4 pasos: cobertura de hoy, modelo, propuesta (ITM) y comparación,
     en mapa 2D satelital o relieve 3D, con las radiobases actuales y los sitios recomendados.
     /resultados redirige aquí.

La página sale del tablero del lienzo de diseño con tools/visor/convertir_tableros.py.
"""
import os

from flask import Flask, jsonify, redirect, send_from_directory

AQUI = os.path.dirname(os.path.abspath(__file__))
PAGINAS = os.path.join(AQUI, "templates")  # HTML ya armado; no pasa por Jinja (usa {{ }} de Vue)
app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 3600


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
