"""Visor de radiobases LTE de las parroquias periurbanas de Cuenca (tesisucuenca.com).

Dos páginas, ambas estáticas (todo el cálculo está hecho de antemano):
  /            Visor: mapa 2D satelital con las capas del modelo y la cobertura 4G, y relieve 3D,
               con las radiobases actuales y los sitios recomendados.
  /resultados  Resultados en 4 pasos: cobertura de hoy, modelo, propuesta (ITM) y comparación.

Las páginas salen de los tableros del lienzo de diseño con tools/visor/convertir_tableros.py.
"""
import os

from flask import Flask, jsonify, send_from_directory

AQUI = os.path.dirname(os.path.abspath(__file__))
PAGINAS = os.path.join(AQUI, "templates")  # HTML ya armado; no pasa por Jinja (usa {{ }} de Vue)
app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 3600


@app.route("/")
def visor():
    return send_from_directory(PAGINAS, "visor.html", max_age=0)


@app.route("/resultados")
def resultados():
    return send_from_directory(PAGINAS, "resultados.html", max_age=0)


@app.route("/favicon.ico")
def favicon():
    return send_from_directory(os.path.join(AQUI, "static"), "favicon.ico", mimetype="image/vnd.microsoft.icon")


@app.route("/health")
def health():
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
