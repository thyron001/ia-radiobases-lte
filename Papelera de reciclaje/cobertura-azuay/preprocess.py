"""
==========================================================================================
 Cobertura Azuay — Pipeline de preprocesamiento de datos (se ejecuta UNA vez)
==========================================================================================
 Convierte los shapefiles crudos de cobertura (Claro/CONECEL y Movistar/OTECEL, 2G/3G/4G)
 en los artefactos LIGEROS que consume la app web en producción:

   data/processed/
     ├── cobertura.geojson          Bandas de señal normalizadas (EPSG:4326). Sirve de
     │                              entrada a tippecanoe y de fuente para las consultas
     │                              punto→operador en memoria (shapely).
     ├── cobertura.pmtiles          Teselas vectoriales (las genera make_tiles, vía tippecanoe).
     ├── parroquias_azuay.geojson   Límites parroquiales del Azuay (GADM nivel 3).
     ├── mejor_tecnologia.geojson    Mapa "mejor red disponible" + zonas sin cobertura.
     ├── ranking_parroquias.json    % de área cubierta por operador/tecnología y parroquia.
     └── meta.json                  Metadatos + tablas de atributos crudas para /archivos.

 CLAVE DE DISEÑO — semántica de polígonos (ver investigación previa):
   · MOVISTAR codifica polígonos ANIDADOS  (señal ≥ umbral; el más débil contiene a todos).
   · CLARO    codifica BANDAS DISJUNTAS    (cada polígono = solo ese rango de señal).
   Para poder comparar y sumar áreas correctamente, AMBOS se normalizan a bandas disjuntas
   con un único algoritmo: ordenar por umbral descendente y restar la unión de los más
   fuertes. Así una "banda" siempre representa exactamente un rango [umbral_i, umbral_{i+1}).
==========================================================================================
"""

from __future__ import annotations
import os
import io
import json
import zipfile
import urllib.request
import warnings

import geopandas as gpd
import pandas as pd
from shapely.ops import unary_union
from shapely.geometry import mapping

warnings.filterwarnings("ignore")

# --------------------------------------------------------------------------------------
# Rutas
# --------------------------------------------------------------------------------------
AQUI = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(AQUI, "data", "raw")
OUT = os.path.join(AQUI, "data", "processed")
os.makedirs(OUT, exist_ok=True)

CRS_METRICO = 32717   # WGS84 / UTM 17S — para cálculos de área en metros
CRS_WEB = 4326        # WGS84 lat/lon — para mapas web

# Tolerancia de simplificación (metros). Las predicciones de cobertura traen resolución de
# 20-50 m; simplificar a ~30 m es imperceptible (son predicciones RF aproximadas, no
# fronteras exactas) y reduce vértices.
SIMPLIFY_TOL = 30.0

# Área mínima de un fragmento (m²). Cada capa de cobertura es un MultiPolygon con MILES de
# fragmentos diminutos (Movistar 2G: ~48.000), lo que hace lentísimas las operaciones
# geométricas (unión/diferencia). Descartar los fragmentos < 5.000 m² (1 hectárea, ruido de
# predicción) retiene ~99.7% del área y acelera el proceso de minutos a segundos.
MIN_PART_AREA = 5000.0

# --------------------------------------------------------------------------------------
# Catálogo de capas: qué archivo es cada operador/tecnología y su tabla de umbrales.
# Los umbrales (dBm) y la métrica dependen de la tecnología, no del operador.
# --------------------------------------------------------------------------------------
# nivel -> (etiqueta, color de "semáforo")  — verde alta, ámbar media, rojo baja
NIVELES = {
    "alta":  {"label": "Alta",  "color": "#18A34B", "rank": 3},
    "media": {"label": "Media", "color": "#E8B400", "rank": 2},
    "baja":  {"label": "Baja",  "color": "#E0492F", "rank": 1},
}

# Umbrales por tecnología: lista [(dbm, nivel)] de más fuerte a más débil.
UMBRALES = {
    "2G": {"metric": "Best Signal Level (dBm)", "bandas": [(-85, "alta"), (-95, "media"), (-105, "baja")]},
    "3G": {"metric": "Best Signal Level (dBm)", "bandas": [(-85, "alta"), (-95, "media"), (-105, "baja")]},
    "4G": {"metric": "RSRP (DL) (dBm)",         "bandas": [(-100, "alta"), (-120, "media"), (-140, "baja")]},
}

TECH_LABEL = {"2G": "GSM (2G)", "3G": "UMTS (3G)", "4G": "LTE (4G)"}
OP_LABEL = {"claro": "CLARO (CONECEL)", "movistar": "MOVISTAR (OTECEL)"}
OP_COLOR = {"claro": "#E2231A", "movistar": "#0066CC"}  # color de marca para acentos

CAPAS = [
    {"id": "claro_2g",    "op": "claro",    "tech": "2G", "file": "claro_2g"},
    {"id": "claro_3g",    "op": "claro",    "tech": "3G", "file": "claro_3g"},
    {"id": "claro_4g",    "op": "claro",    "tech": "4G", "file": "claro_4g"},
    {"id": "movistar_2g", "op": "movistar", "tech": "2G", "file": "movistar_2g"},
    {"id": "movistar_3g", "op": "movistar", "tech": "3G", "file": "movistar_3g"},
    {"id": "movistar_4g", "op": "movistar", "tech": "4G", "file": "movistar_4g"},
]


def _valida(geom):
    """Repara geometrías inválidas (auto-intersección) sin perder cobertura."""
    if geom is None or geom.is_empty:
        return geom
    if not geom.is_valid:
        geom = geom.buffer(0)
    return geom


def _limpia(geom):
    """Valida y descarta los fragmentos minúsculos (< MIN_PART_AREA) que ralentizan las
    operaciones geométricas. Devuelve la unión de los fragmentos relevantes."""
    from shapely.geometry import MultiPolygon
    geom = _valida(geom)
    if geom is None or geom.is_empty:
        return MultiPolygon()
    partes = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    grandes = [p for p in partes if p.area >= MIN_PART_AREA]
    if not grandes:
        return MultiPolygon()
    return _valida(unary_union(grandes))


# --------------------------------------------------------------------------------------
# 1) Normalización a bandas disjuntas
# --------------------------------------------------------------------------------------
def normalizar_capa(capa):
    """Lee un shapefile y devuelve (gdf_bandas, info_cruda).

    gdf_bandas: GeoDataFrame en CRS métrico con 1 fila por nivel (alta/media/baja),
                geometrías DISJUNTAS, listo para área y para exportar.
    info_cruda: dict con las columnas y filas originales del .dbf (para /archivos).
    """
    ruta = os.path.join(RAW, capa["file"] + ".shp")
    g = gpd.read_file(ruta).to_crs(CRS_METRICO)

    # Columna de umbral: Movistar usa THRESHOLD; Claro usa Float.
    col_umbral = "THRESHOLD" if "THRESHOLD" in g.columns else "Float"
    g[col_umbral] = g[col_umbral].astype(float)
    # Simplificar (rápido) y descartar fragmentos diminutos: clave para la velocidad.
    g["geometry"] = g["geometry"].simplify(SIMPLIFY_TOL, preserve_topology=False).apply(_limpia)

    # Tabla cruda original (sin geometría) para la sección didáctica /archivos.
    cols_crudas = [c for c in g.columns if c != "geometry"]
    info_cruda = {
        "columnas": cols_crudas,
        "filas": json.loads(g[cols_crudas].to_json(orient="records", force_ascii=False)),
        "n_features": int(len(g)),
        "columna_umbral": col_umbral,
    }

    tabla = UMBRALES[capa["tech"]]["bandas"]   # [(dbm, nivel)] de más fuerte a más débil
    geom_por_umbral = {float(r[col_umbral]): r.geometry for _, r in g.iterrows()}

    filas = []
    stronger = None  # unión acumulada de las bandas más fuertes ya procesadas
    for dbm, nivel in tabla:                    # recorre de más fuerte a más débil
        poly = geom_por_umbral.get(float(dbm))
        if poly is None or poly.is_empty:
            continue
        banda = poly if stronger is None else _valida(poly.difference(stronger))
        stronger = poly if stronger is None else _valida(unary_union([stronger, poly]))
        if banda.is_empty:
            continue
        filas.append({
            "layer_id": capa["id"],
            "op": capa["op"],
            "op_label": OP_LABEL[capa["op"]],
            "tech": capa["tech"],
            "tech_label": TECH_LABEL[capa["tech"]],
            "metric": UMBRALES[capa["tech"]]["metric"],
            "nivel": nivel,
            "nivel_label": NIVELES[nivel]["label"],
            "rank": NIVELES[nivel]["rank"],
            "dbm": int(dbm),
            "color": NIVELES[nivel]["color"],
            "geometry": banda,
        })

    gdf = gpd.GeoDataFrame(filas, geometry="geometry", crs=CRS_METRICO)
    gdf["area_km2"] = (gdf.geometry.area / 1e6).round(2)
    # footprint total = unión de todos los polígonos = 'stronger' ya acumulado en el bucle.
    info_cruda["footprint"] = _valida(stronger) if stronger is not None else gdf.unary_union
    info_cruda["area_total_km2"] = round(info_cruda["footprint"].area / 1e6, 2)
    return gdf, info_cruda


# --------------------------------------------------------------------------------------
# 2) Parroquias del Azuay (GADM nivel 3)
# --------------------------------------------------------------------------------------
GADM_URL = "https://geodata.ucdavis.edu/gadm/gadm4.1/shp/gadm41_ECU_shp.zip"
GADM_ZIP = os.path.join(RAW, "gadm41_ECU_shp.zip")


def cargar_parroquias_azuay():
    if not os.path.exists(GADM_ZIP):
        print("  · Descargando límites GADM Ecuador (~60 MB)...")
        urllib.request.urlretrieve(GADM_URL, GADM_ZIP)
    extract_dir = os.path.join(RAW, "gadm")
    os.makedirs(extract_dir, exist_ok=True)
    with zipfile.ZipFile(GADM_ZIP) as z:
        z.extractall(extract_dir)
    shp = os.path.join(extract_dir, "gadm41_ECU_3.shp")  # nivel 3 = parroquias
    g = gpd.read_file(shp)
    az = g[g["NAME_1"] == "Azuay"].copy()
    az = az.to_crs(CRS_METRICO)
    az["geometry"] = az["geometry"].simplify(40.0, preserve_topology=True).apply(_valida)
    az = az.rename(columns={"NAME_2": "canton", "NAME_3": "parroquia"})
    az["area_km2"] = (az.geometry.area / 1e6).round(2)
    return az[["canton", "parroquia", "area_km2", "geometry"]].reset_index(drop=True)


# --------------------------------------------------------------------------------------
# 3) Ejecución
# --------------------------------------------------------------------------------------
def main():
    print("== Cobertura Azuay :: preprocesamiento ==")

    # --- Normalizar las 6 capas ---
    print("[1/5] Normalizando capas a bandas disjuntas...")
    bandas_all = []
    info_capas = {}
    footprints = {}   # layer_id -> footprint (métrico)
    for capa in CAPAS:
        gdf, info = normalizar_capa(capa)
        bandas_all.append(gdf)
        info_capas[capa["id"]] = info
        footprints[capa["id"]] = info["footprint"]
        areas = ", ".join(f"{r.nivel}={r.area_km2}" for _, r in gdf.iterrows())
        print(f"   · {capa['id']:12} total={info['area_total_km2']:8} km2  [{areas}]")

    bandas = gpd.GeoDataFrame(pd.concat(bandas_all, ignore_index=True), crs=CRS_METRICO)

    # --- Exportar GeoJSON de bandas (4326, precisión recortada) ---
    print("[2/5] Exportando cobertura.geojson...")
    bandas_web = bandas.drop(columns=["area_km2"]).to_crs(CRS_WEB)
    bandas_web.to_file(os.path.join(OUT, "cobertura.geojson"), driver="GeoJSON")

    # --- Parroquias + ranking ---
    print("[3/5] Parroquias del Azuay + ranking de cobertura...")
    parr = cargar_parroquias_azuay()
    cualquiera = _valida(unary_union(list(footprints.values())))  # footprint combinado (una vez)
    ranking = []
    for _, p in parr.iterrows():
        fila = {
            "parroquia": p["parroquia"], "canton": p["canton"],
            "area_km2": p["area_km2"], "cobertura": {},
        }
        for capa in CAPAS:
            fp = footprints[capa["id"]]
            inter = _valida(p.geometry.intersection(fp))
            km2 = inter.area / 1e6
            pct = round(100 * km2 / p["area_km2"], 1) if p["area_km2"] else 0.0
            fila["cobertura"][capa["id"]] = {"pct": pct, "km2": round(km2, 2)}
        # cobertura agregada "cualquier red"
        km2_any = _valida(p.geometry.intersection(cualquiera)).area / 1e6
        fila["cobertura"]["cualquiera"] = {
            "pct": round(100 * km2_any / p["area_km2"], 1) if p["area_km2"] else 0.0,
            "km2": round(km2_any, 2),
        }
        ranking.append(fila)
    ranking.sort(key=lambda r: r["cobertura"]["cualquiera"]["pct"], reverse=True)
    with open(os.path.join(OUT, "ranking_parroquias.json"), "w", encoding="utf-8") as f:
        json.dump(ranking, f, ensure_ascii=False, indent=1)

    parr.to_crs(CRS_WEB).to_file(os.path.join(OUT, "parroquias_azuay.geojson"), driver="GeoJSON")

    # --- Mapa "mejor tecnología disponible" + zonas sin cobertura ---
    print("[4/5] Calculando mejor tecnología disponible y zonas sin cobertura...")
    azuay = _valida(unary_union(list(parr.geometry)))  # provincia (disolución de parroquias)
    foot = {t: _valida(unary_union([footprints[f"claro_{t.lower()}"], footprints[f"movistar_{t.lower()}"]]))
            for t in ["2G", "3G", "4G"]}
    clases = []
    c4 = foot["4G"]
    c3 = _valida(foot["3G"].difference(foot["4G"]))
    c2 = _valida(foot["2G"].difference(_valida(unary_union([foot["3G"], foot["4G"]]))))
    servido = _valida(unary_union([foot["2G"], foot["3G"], foot["4G"]]))
    sin = _valida(azuay.difference(servido))
    for clase, geom, color, label in [
        ("4g",   c4,  "#18A34B", "Mejor disponible: 4G (LTE)"),
        ("3g",   c3,  "#E8B400", "Mejor disponible: 3G (UMTS)"),
        ("2g",   c2,  "#E0492F", "Mejor disponible: 2G (GSM)"),
        ("none", sin, "#8A94A6", "Sin cobertura"),
    ]:
        if geom and not geom.is_empty:
            clases.append({"clase": clase, "color": color, "label": label,
                           "km2": round(geom.area / 1e6, 2), "geometry": geom})
    mejor = gpd.GeoDataFrame(clases, geometry="geometry", crs=CRS_METRICO)
    # Es una capa de resumen: se simplifica más fuerte (75 m) para que cargue ligera.
    mejor["geometry"] = mejor["geometry"].simplify(75.0, preserve_topology=False).apply(_limpia)
    mejor.to_crs(CRS_WEB).to_file(os.path.join(OUT, "mejor_tecnologia.geojson"), driver="GeoJSON")

    # --- meta.json (para /archivos y para la app) ---
    print("[5/5] Escribiendo meta.json...")
    b = bandas.to_crs(CRS_WEB).total_bounds  # minlon, minlat, maxlon, maxlat
    meta = {
        "bounds": [float(b[0]), float(b[1]), float(b[2]), float(b[3])],
        "center": [float((b[0] + b[2]) / 2), float((b[1] + b[3]) / 2)],
        "niveles": NIVELES,
        "umbrales": UMBRALES,
        "op_label": OP_LABEL, "op_color": OP_COLOR,
        "tech_label": TECH_LABEL,
        "capas": [],
        "mejor_tecnologia_km2": {c["clase"]: c["km2"] for c in clases},
        "area_provincia_km2": round(azuay.area / 1e6, 2),
        "n_parroquias": int(len(parr)),
    }
    for capa in CAPAS:
        info = info_capas[capa["id"]]
        sub = bandas[bandas["layer_id"] == capa["id"]]
        bandas_resumen = [
            {"nivel": r.nivel, "nivel_label": r.nivel_label, "dbm": int(r.dbm),
             "color": r.color, "area_km2": float(r.area_km2)}
            for _, r in sub.iterrows()
        ]
        meta["capas"].append({
            "id": capa["id"], "op": capa["op"], "op_label": OP_LABEL[capa["op"]],
            "tech": capa["tech"], "tech_label": TECH_LABEL[capa["tech"]],
            "metric": UMBRALES[capa["tech"]]["metric"],
            "archivo_origen": capa["file"] + ".shp",
            "columnas_originales": info["columnas"],
            "filas_originales": info["filas"],
            "n_features": info["n_features"],
            "columna_umbral": info["columna_umbral"],
            "area_total_km2": info["area_total_km2"],
            "bandas": bandas_resumen,
        })
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    # tamaños
    print("\n== Listo. Artefactos en data/processed/ ==")
    for fn in sorted(os.listdir(OUT)):
        ruta = os.path.join(OUT, fn)
        print(f"   {fn:28} {os.path.getsize(ruta)/1024:9.1f} KB")
    print("\nSiguiente paso: generar teselas con  python make_tiles.py  (usa Docker+tippecanoe)")


if __name__ == "__main__":
    main()
