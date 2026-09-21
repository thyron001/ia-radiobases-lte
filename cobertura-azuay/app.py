"""
==========================================================================================
 Cobertura Móvil del Azuay — Backend Flask
==========================================================================================
 App web que muestra la cobertura de Claro y Movistar (2G/3G/4G) en la provincia del Azuay
 sobre un mapa interactivo. Toda la geometría pesada se sirve como teselas vectoriales
 (PMTiles) estáticas; este backend es liviano y solo:

   · Sirve las páginas:  /  (mapa),  /archivos  (datos explicados + explorador),
     /roadmap  (diagrama metodológico del trabajo de titulación)  y  /cronograma
     (el mismo roadmap con fechas y actividades día a día).
   · Sirve los artefactos de data/processed/ con soporte de "range requests" (PMTiles).
   · Expone una pequeña API:
        GET /api/meta                  -> metadatos de capas, niveles, bounds.
        GET /api/punto?lat=&lon=       -> qué operador/tecnología cubre ese punto (y cuál
                                          conviene). Consulta en memoria con índice espacial.
        GET /api/ranking               -> ranking de cobertura por parroquia.

 Los datos se cargan UNA vez al iniciar (las bandas de cobertura en un STRtree para que la
 consulta punto->operador sea inmediata).
==========================================================================================
"""

from __future__ import annotations
import os
import json

from flask import Flask, render_template, jsonify, request, send_from_directory, abort
from markupsafe import Markup, escape
from shapely.geometry import shape, Point
from shapely import STRtree

# --------------------------------------------------------------------------------------
# [0] Configuración y rutas
# --------------------------------------------------------------------------------------
AQUI = os.path.dirname(os.path.abspath(__file__))
PROCESSED = os.path.join(AQUI, "data", "processed")
ESTATICOS = os.path.join(AQUI, "static", "data")

app = Flask(__name__)


def _ruta(fn):
    return os.path.join(PROCESSED, fn)


# --------------------------------------------------------------------------------------
# [1] Carga de datos en memoria (una sola vez al iniciar)
# --------------------------------------------------------------------------------------
def _cargar_json(fn, defecto):
    p = _ruta(fn)
    if not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _cargar_json_estatico(fn, defecto):
    """JSON versionado en static/data/ (no generado por el preprocesamiento)."""
    p = os.path.join(ESTATICOS, fn)
    if not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        return json.load(f)


META = _cargar_json("meta.json", {})
CRONOGRAMA = _cargar_json_estatico("cronograma.json", {})
RANKING = _cargar_json("ranking_parroquias.json", [])

# Bandas de cobertura -> geometrías shapely + índice espacial para consultas punto->operador.
_BANDAS = []        # lista de dicts con props (op, tech, nivel, dbm, ...)
_GEOMS = []         # geometrías shapely paralelas a _BANDAS
_TREE = None        # STRtree sobre _GEOMS


def _cargar_bandas():
    global _TREE
    gj = _cargar_json("cobertura.geojson", {"features": []})
    for feat in gj.get("features", []):
        geom = shape(feat["geometry"])
        if geom.is_empty:
            continue
        _GEOMS.append(geom)
        _BANDAS.append(feat["properties"])
    if _GEOMS:
        _TREE = STRtree(_GEOMS)


_cargar_bandas()

# Orden de tecnologías para "cuál conviene" (mejor = 4G).
_ORDEN_TECH = {"4G": 3, "3G": 2, "2G": 1}


# --------------------------------------------------------------------------------------
# [2] Páginas
# --------------------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html", meta=META)


@app.route("/archivos")
def archivos():
    return render_template("archivos.html", meta=META)


@app.route("/roadmap")
def roadmap():
    """Diagrama metodologico del trabajo de titulacion (planificacion de la fase
    experimental). Es una pagina estatica: no necesita datos."""
    return render_template("roadmap.html", meta=META)


@app.template_filter("codigo")
def _codigo(texto):
    """Convierte los `fragmentos entre comillas invertidas` del cronograma en <code>.
    Todo lo demas se escapa: el JSON es contenido, no plantilla."""
    txt = str(texto)
    partes = txt.split("`")
    if len(partes) % 2 == 0:            # numero impar de comillas: se deja tal cual
        return escape(txt)
    return Markup("".join(
        ("<code>%s</code>" % escape(p)) if i % 2 else str(escape(p))
        for i, p in enumerate(partes)))


@app.route("/cronograma")
def cronograma():
    """El roadmap con fechas: plan dia a dia del 21 de septiembre al 6 de noviembre de
    2026. Los datos vienen de static/data/cronograma.json, que genera
    tools/gen_cronograma.py a partir de tools/cronograma_datos.py."""
    if not CRONOGRAMA:
        abort(404)
    return render_template("cronograma.html", meta=META, cr=CRONOGRAMA)


# --------------------------------------------------------------------------------------
# [3] API
# --------------------------------------------------------------------------------------
@app.route("/api/meta")
def api_meta():
    return jsonify(META)


@app.route("/api/ranking")
def api_ranking():
    return jsonify(RANKING)


@app.route("/api/punto")
def api_punto():
    """Devuelve, para un punto (lat, lon), qué cubre cada operador/tecnología y una
    recomendación de qué operador conviene allí."""
    try:
        lat = float(request.args.get("lat", ""))
        lon = float(request.args.get("lon", ""))
    except ValueError:
        return jsonify({"error": "lat/lon inválidos"}), 400

    punto = Point(lon, lat)
    # Mejor (mayor dBm) banda por capa que contenga el punto.
    mejor_por_capa = {}   # layer_id -> props
    if _TREE is not None:
        for idx in _TREE.query(punto, predicate="intersects"):
            i = int(idx)
            if not _GEOMS[i].covers(punto):
                continue
            p = _BANDAS[i]
            lid = p["layer_id"]
            if lid not in mejor_por_capa or p["dbm"] > mejor_por_capa[lid]["dbm"]:
                mejor_por_capa[lid] = p

    # Reorganizar por operador.
    operadores = {}
    for capa in META.get("capas", []):
        op = capa["op"]
        operadores.setdefault(op, {
            "op": op, "op_label": capa["op_label"],
            "op_color": META.get("op_color", {}).get(op, "#444"),
            "tecnologias": {},
        })
        hit = mejor_por_capa.get(capa["id"])
        operadores[op]["tecnologias"][capa["tech"]] = None if hit is None else {
            "nivel": hit["nivel"], "nivel_label": hit["nivel_label"],
            "dbm": hit["dbm"], "metric": hit["metric"], "color": hit["color"],
        }

    # Recomendación: operador con la mejor tecnología disponible (4G>3G>2G) y, a igualdad,
    # mejor nivel de señal.
    def puntaje(op_data):
        mejor = 0
        mejor_dbm = -999
        for tech, d in op_data["tecnologias"].items():
            if d is not None:
                t = _ORDEN_TECH.get(tech, 0)
                if t > mejor or (t == mejor and d["dbm"] > mejor_dbm):
                    mejor, mejor_dbm = t, d["dbm"]
        return (mejor, mejor_dbm)

    lista = list(operadores.values())
    lista.sort(key=puntaje, reverse=True)
    cubierto = any(puntaje(o)[0] > 0 for o in lista)
    recomendado = lista[0]["op_label"] if (lista and cubierto) else None

    return jsonify({
        "lat": lat, "lon": lon,
        "dentro_azuay": _punto_en_provincia(punto),
        "cubierto": cubierto,
        "recomendado": recomendado,
        "operadores": lista,
    })


# Provincia (para avisar si el punto cae fuera del Azuay). Se deriva del bounds; si se
# quiere exactitud se podría cargar el polígono, pero el bounds basta para el aviso.
def _punto_en_provincia(punto):
    b = META.get("bounds")
    if not b:
        return True
    return (b[0] <= punto.x <= b[2]) and (b[1] <= punto.y <= b[3])


# --------------------------------------------------------------------------------------
# [4] Servido de artefactos de datos (PMTiles con range requests, GeoJSON, etc.)
# --------------------------------------------------------------------------------------
@app.route("/data/<path:filename>")
def data(filename):
    # send_from_directory usa conditional=True -> habilita Accept-Ranges (PMTiles).
    if not os.path.exists(_ruta(filename)):
        abort(404)
    mimetypes = {
        ".pmtiles": "application/octet-stream",
        ".geojson": "application/geo+json",
        ".json": "application/json",
    }
    ext = os.path.splitext(filename)[1].lower()
    return send_from_directory(
        PROCESSED, filename, conditional=True,
        mimetype=mimetypes.get(ext),
    )


@app.route("/favicon.ico")
def favicon():
    # Los navegadores piden /favicon.ico aunque la página declare otro icono.
    return send_from_directory(os.path.join(AQUI, "static"), "favicon.ico",
                               mimetype="image/vnd.microsoft.icon")


@app.route("/health")
def health():
    return jsonify({"ok": True, "capas": len(META.get("capas", [])), "bandas": len(_BANDAS)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
