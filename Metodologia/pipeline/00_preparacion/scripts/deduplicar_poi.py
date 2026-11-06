"""Limpieza, ubicación de registros oficiales y deduplicación de los PoI de las 11 parroquias.

Lee los <Parroquia>/poi_crudo.csv de extraer_poi_periurbanas.py (OSM + AMIE + MSP) y aplica los
pasos 3 a 5 de Metodologia/Puntos de Interes/handoff_poi.md:
  3. Limpieza (por parroquia y en este orden): fuera del polígono, sin nombre, no es punto de
     aglomeración, normalización del nombre (columna nombre_norm; el original se conserva).
  2/4. Los registros AMIE y MSP no traen coordenadas: se emparejan con el elemento OSM equivalente
     (mismo tipo, nombre parecido); si no hay, se geocodifican con Nominatim
     (metodo_coord=geocodificado); si tampoco, se ubican en la comunidad cuyo nombre aparece en el
     del registro (Poblacion Periurbana). Ningún registro oficial se descarta.
  4a. Detección de candidatos a duplicado (reglas del handoff, ver detectar()).
  4b. Resolución: de cada grupo queda un punto; si hay registro oficial queda el oficial.
  4c. Barrido final: se repite la detección sobre el resultado (debe dar 0 sin resolver) y se
      comprueba que no haya osm_id ni códigos repetidos ni puntos en dos parroquias.
  5. Comparación de El Valle con la limpieza manual (poi_el_valle.csv).

Fuentes:
  Metodologia/Puntos de Interes/<Parroquia>/poi_crudo.csv
  Metodologia/Puntos de Interes/fuentes/osm/<Parroquia>_osm.gpkg   (geometrías OSM)
  Metodologia/Puntos de Interes/fuentes/limites/limites_parroquias.gpkg
  Metodologia/Puntos de Interes/fuentes/manual_el_valle/poi_el_valle.csv  (limpieza manual, no se toca)
  Metodologia/Poblacion Periurbana/consolidado/poblacion_barrios_periurbanas.csv (comunidades)
  Nominatim (nominatim.openstreetmap.org); respuestas guardadas en
  fuentes/geocodificacion_nominatim.json para que el resultado sea reproducible.

Salidas (Metodologia/Puntos de Interes/):
  <Parroquia>/poi_limpio.csv, duplicados.csv, notas.md
  consolidado/poi_periurbanas.csv, poi_periurbanas.gpkg (EPSG:32717), resumen_conteos.csv,
  consolidado/comparacion_el_valle.csv, barrido_final.csv, ubicacion_registros_oficiales.csv,
  consolidado/oficiales_no_incluidos.csv (registros AMIE/MSP que no entran, con la razón)

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\deduplicar_poi.py
"""
import json
import re
import time
import unicodedata
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
from rapidfuzz import fuzz
from shapely.geometry import Point

from extraer_poi_periurbanas import PARROQUIAS, USER_AGENT

METODOLOGIA = Path(__file__).resolve().parents[3]
BASE = METODOLOGIA / "Puntos de Interes"
FUENTES = BASE / "fuentes"
CONSOLIDADO = BASE / "consolidado"
COMUNIDADES = METODOLOGIA / "Poblacion Periurbana" / "consolidado" / "poblacion_barrios_periurbanas.csv"
CACHE_NOMINATIM = FUENTES / "geocodificacion_nominatim.json"
CRS = "EPSG:32717"

UMBRAL_NOMBRE = 85        # rapidfuzz token_set_ratio
DIST_NOMBRE_M = 200       # nombre parecido y a menos de 200 m
DIST_CATEGORIA_M = 50     # misma categoría y a menos de 50 m
DIST_BARRIO_M = 1500      # comunidad con el mismo nombre a menos de 1,5 km
UMBRAL_BARRIO = 90        # token_sort_ratio: exige las mismas palabras ('San Martín de Ricaute'
                          # no es 'San Martín', 'Buenos Aires' no es 'Praderas de Buenos Aires')
BARRIO = "residencial/barrio"

COLUMNAS = ["parroquia", "id_poi", "nombre", "nombre_norm", "categoria", "subcategoria", "lat",
            "lon", "fuente", "osm_element", "osm_id", "codigo_oficial", "metodo_coord",
            "fusionado_con", "fecha_fuente", "notas"]

# ---------------------------------------------------------------------------
# Paso 3.3: lo que no es un punto de aglomeración aunque haya entrado por el filtro.
# ---------------------------------------------------------------------------
NO_AGLOMERACION_NOMBRE = [
    (r"^(via|calle|avenida|av|autopista|subida|bajada|camino|carretera|panamericana)\b",
     "nombre de una vía, no de un lugar (p. ej. 'Vía a Rayoloma')"),
    (r"\b(sub ?estacion|antena|tanque de agua|reservorio|planta de tratamiento)\b",
     "infraestructura sin concurrencia de personas"),
    (r"\b(deposito de|maderas?)\b", "depósito o venta de madera (etiquetado como refugio turístico)"),
    (r"^paso \d+ hacia", "marca de un sendero, no un lugar"),
]
# tourism=information: solo se quedan las oficinas (information=office o 'oficina'/'infocentro').
# tourism=artwork: obras de arte en el espacio público.

# Exclusiones decididas al revisar la lista a mano (id_fuente → motivo).
EXCLUSIONES_MANUALES = {}

# Categoría por el nombre cuando la etiqueta OSM no corresponde (p. ej. 'Iglesia ...' etiquetada
# tourism=hostel). Solo se aplica si el nombre EMPIEZA con una de estas palabras y la etiqueta que
# hizo entrar al elemento es "débil" (place, landuse, tourism, building o community_centre): una
# 'Escuela de fútbol' con leisure=pitch sigue siendo una cancha.
ETIQUETAS_DEBILES = ("place=", "landuse=", "tourism=", "building=", "amenity=community_centre")
CATEGORIA_POR_NOMBRE = [
    (r"^(iglesia|capilla|templo|santuario)\b", "culto"),
    (r"^(escuela|colegio|unidad educativa|centro de educacion inicial|cdi|centro de desarrollo "
     r"infantil|jardin de infantes|guarderia)\b", "educación"),
    (r"^(centro de salud|subcentro|sub centro|puesto de salud|punto de salud|dispensario|hospital"
     r"|clinica)\b", "salud"),
    (r"^(cancha|complejo deportivo|coliseo|estadio)\b", "recreación/deporte"),
    (r"^(casa comunal|junta parroquial|gad parroquial|unidad de policia|upc)\b", "servicios públicos"),
]

# Prefijos y palabras genéricas que no cuentan al comparar nombres (paso 4a).
GENERICOS = [
    "unidad educativa", "escuela de educacion basica", "escuela fiscal mixta", "escuela fiscal",
    "escuela particular", "escuela", "colegio de bachillerato", "colegio", "centro de educacion inicial",
    "cecib de educacion basica", "cecib", "centro de desarrollo infantil", "cdi", "cei",
    "jardin de infantes", "educacion basica", "particular", "fiscomisional", "fiscal", "municipal",
    "mixta", "binacional", "bilingue", "esc bas", "esc", "u e",
    "centro de salud tipo [abc]", "centro de salud [abc]", "centro de salud", "subcentro de salud",
    "sub centro de salud", "subcentro", "sub centro", "centro salud", "puesto salud", "iess",
    "puesto de salud", "punto de salud", "dispensario del seguro social campesino",
    "dispensario del seguro campesino", "dispensario ssc", "dispensario", "seguro social campesino",
    "seguro campesino", "ssc", "hospital basico", "hospital", "clinica", "laboratorio de",
    "laboratorio", "consultorio",
    "iglesia catolica", "iglesia", "capilla", "templo", "santuario",
    "parque", "cancha", "complejo deportivo", "coliseo", "estadio", "barrio", "urbanizacion",
    "ciudadela", "condominio", "comunidad", "sector", "casa comunal", "mercado",
    "unidad de policia comunitaria", "upc", "cooperativa", "agencia",
]
RE_GENERICOS = re.compile(r"\b(" + "|".join(sorted(GENERICOS, key=len, reverse=True)) + r")\b")

# Decisiones de la revisión a mano (4c): pares que la regla no capta y sí son el mismo lugar,
# y pares que la regla marca pero no lo son. Cada uno con su motivo.
FUSIONES_MANUALES = [       # (id_fuente_a, id_fuente_b, motivo)
    ("osm:node/10825143305", "osm:node/4320626189",
     "'San Antonio de Gapal' (El Valle): el handoff lo da como repetido en la limpieza manual; el "
     "centro comunal lleva solo el nombre de la comunidad (a 580 m, categorías distintas)"),
    ("osm:node/6365984406", "osm:way/1078550858",
     "'Viola' y 'Viola (Pacccha)' (Paccha): la misma comunidad; 'Pacccha' es una errata"),
    ("osm:node/6367692686", "osm:node/4737190922",
     "'Estación 7 Bomberos de Cuenca' y 'Estación N7 bomberos Ricaurte': la misma estación, a 60 m"),
]
NO_FUSIONAR = []            # (id_fuente_a, id_fuente_b, motivo)
# Emparejamientos oficiales → OSM decididos a mano (id oficial → id OSM o None para no emparejar).
EMPAREJAMIENTOS_MANUALES = {
    # 'Miguel Cherres M' (edificio escolar, Nulti): abreviatura del apellido materno.
    "amie:01H00705": "osm:way/685740846",
    # 'Seguro Campesino' (amenity=hospital, Llacao): el dispensario del SSC; el nombre OSM es
    # solo genérico y la regla no lo puede comparar.
    "msp:2435": "osm:way/665092525",
}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def norm(s):
    """Minúsculas, sin tildes, sin signos, espacios simples."""
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return ""
    s = unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def nucleo(nombre_norm):
    """Nombre sin prefijos ni palabras genéricas (para comparar)."""
    s = nombre_norm.replace("norte america", "norteamerica")
    s = RE_GENERICOS.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"^((de|del|la|las|los|el|y)\s+)+", "", s)
    return s


PALABRAS_PARROQUIA = {"el valle", "valle", "banos", "turi", "paccha", "nulti", "llacao", "ricaurte",
                      "sidcay", "sinincay", "sayausi", "san joaquin"}
RE_PARROQUIA = re.compile(r"\b((de|del)\s+)?(" + "|".join(sorted(PALABRAS_PARROQUIA, key=len, reverse=True))
                          + r")\b")


def nucleo_barrio(nucleo_):
    """Para comparar comunidades: además se quita el nombre de la parroquia ('Naranjos (Paccha)'
    = 'Los Naranjos'). Si no queda nada, se usa el núcleo tal cual."""
    s = re.sub(r"\s+", " ", RE_PARROQUIA.sub(" ", nucleo_)).strip()
    s = re.sub(r"(\s+(de|del|la|las|los|el|y))+$", "", s)
    s = re.sub(r"^((de|del|la|las|los|el|y)\s+)+", "", s)
    return s or nucleo_


def similitud(a, b):
    """token_set_ratio; si un nombre tiene una sola palabra se exige el nombre completo (ratio),
    para que 'paccha' no empate con 'jose ochoa serrano paccha' por estar contenido."""
    if not a or not b:
        return 0.0
    if min(len(a.split()), len(b.split())) < 2:
        return fuzz.ratio(a, b)
    return fuzz.token_set_ratio(a, b)


def categoria_nombre(nombre_norm):
    for patron, cat in CATEGORIA_POR_NOMBRE:
        if re.search(patron, nombre_norm):
            return cat
    return None


# ---------------------------------------------------------------------------
# Paso 3: limpieza de OSM
# ---------------------------------------------------------------------------
def limpiar_osm(crudo, poligono, geoms, notas):
    """Pasos 3.1 a 3.4 sobre el OSM de una parroquia. Devuelve (limpio, candidatos_emparejar):
    el segundo son los elementos con nombre que no se excluyen en 3.3, estén o no dentro del
    polígono; sirven para ubicar los registros oficiales (una escuela que el AMIE pone en la
    parroquia pero que cae fuera de ella se ubica igual, y luego se trata según dónde cae)."""
    o = crudo[crudo.fuente == "osm"].copy()
    o["geom"] = o.id_fuente.map(geoms)
    pts = gpd.GeoSeries(gpd.points_from_xy(o.lon, o.lat), crs=4326).to_crs(CRS)
    o["x"], o["y"] = pts.x.values, pts.y.values
    n0 = len(o)
    # 3.1 fuera del polígono
    o["dentro"] = [poligono.contains(Point(x, y)) for x, y in zip(o.x, o.y)]
    fuera = o[~o.dentro]
    notas["3.1"] = (n0, len(fuera), fuera)
    # 3.2 sin nombre
    sin = o.nombre.isna() | (o.nombre.astype(str).str.strip() == "")
    notas["3.2"] = o[o.dentro & sin].groupby("categoria").size().to_dict()
    o = o[~sin].copy()
    # 3.4 (se adelanta porque 3.3 usa el nombre normalizado)
    o["nombre_norm"] = o.nombre.map(norm)
    # 3.3 no es punto de aglomeración
    quitar = {}
    for i, f in o.iterrows():
        tags = json.loads(f.etiquetas)
        for patron, motivo in NO_AGLOMERACION_NOMBRE:
            if re.search(patron, f.nombre_norm):
                quitar[i] = motivo
        if tags.get("tourism") == "information" and not (
                tags.get("information") == "office" or re.search(r"oficina|infocentro", f.nombre_norm)):
            quitar[i] = "tourism=information que no es oficina (letrero o panel)"
        if tags.get("tourism") == "artwork":
            quitar[i] = "tourism=artwork (obra en el espacio público)"
        if f.id_fuente in EXCLUSIONES_MANUALES:
            quitar[i] = "revisión a mano: " + EXCLUSIONES_MANUALES[f.id_fuente]
    notas["3.3"] = [(o.at[i, "id_fuente"], o.at[i, "nombre"], o.at[i, "subcategoria"], m)
                    for i, m in quitar.items() if o.at[i, "dentro"]]
    # Motivo de exclusión de cada elemento (para la comparación con la limpieza manual).
    motivos = notas.setdefault("motivo", {})
    for idf in fuera.id_fuente:
        motivos[idf] = "3.1 fuera del polígono parroquial"
    for idf in crudo.loc[(crudo.fuente == "osm") & crudo.nombre.isna(), "id_fuente"]:
        motivos.setdefault(idf, "3.2 sin nombre")
    for i, m in quitar.items():
        motivos.setdefault(o.at[i, "id_fuente"], "3.3 " + m)
    o = o.drop(list(quitar))
    # Categoría por el nombre
    cambios = []
    for i, f in o.iterrows():
        c = categoria_nombre(f.nombre_norm) if str(f.subcategoria).startswith(ETIQUETAS_DEBILES) else None
        if c and c != f.categoria:
            if f.dentro:
                cambios.append((f.id_fuente, f.nombre, f.subcategoria, f.categoria, c))
            o.at[i, "categoria"] = c
    notas["categoria_por_nombre"] = cambios
    o["metodo_coord"] = "osm_centroide"
    o["notas"] = ""
    candidatos = o.drop(columns="dentro")
    return o[o.dentro].drop(columns="dentro"), candidatos


# ---------------------------------------------------------------------------
# Ubicación de los registros oficiales
# ---------------------------------------------------------------------------
def cargar_cache():
    if CACHE_NOMINATIM.exists():
        return json.loads(CACHE_NOMINATIM.read_text(encoding="utf-8"))
    return {}


def nominatim(q, viewbox, cache):
    clave = f"{q}|{viewbox}"
    if clave not in cache:
        time.sleep(1.1)  # política de uso: 1 consulta por segundo
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params=dict(q=q, format="jsonv2", countrycodes="ec", viewbox=viewbox,
                                     bounded=1, limit=5),
                         headers={"User-Agent": USER_AGENT}, timeout=60)
        cache[clave] = dict(fecha=date.today().isoformat(), respuesta=r.json())
        CACHE_NOMINATIM.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return cache[clave]["respuesta"]


def tipo_msp(tipo):
    t = str(tipo).upper()
    if t.startswith("CENTRO DE SALUD"):
        return "centro"
    if t.startswith("PUESTO DE SALUD"):
        return "puesto"
    if t.startswith("LABORATORIO"):
        return "laboratorio"
    if t.startswith("HOSPITAL"):
        return "hospital"
    return None


def tipo_osm(nombre_norm, subcategoria):
    """Tipo de establecimiento de salud según el nombre (o la etiqueta) del elemento OSM."""
    if subcategoria == "healthcare=pharmacy" or re.search(r"\bfarmac", nombre_norm):
        return "farmacia"
    if subcategoria == "healthcare=dentist" or re.search(r"consultorio|odont|dental", nombre_norm):
        return "consultorio"
    if re.search(r"dispensario|puesto|punto de salud|seguro campesino", nombre_norm):
        return "puesto"
    if re.search(r"(sub ?)?centro (de )?salud|subcentro", nombre_norm):
        return "centro"
    if re.search(r"hospital|clinica", nombre_norm):
        return "hospital"
    if re.search(r"laboratorio", nombre_norm):
        return "laboratorio"
    return None


def compatibles(t_oficial, t_osm):
    """Un laboratorio del MSP/IESS funciona dentro de un centro o dispensario: se acepta con
    cualquiera de ellos. Si el nombre OSM no dice el tipo, se acepta."""
    if t_osm is None or t_oficial is None:
        return t_osm not in ("farmacia", "consultorio")
    if t_oficial == "laboratorio":
        return t_osm in ("centro", "puesto", "hospital", "laboratorio")
    return t_oficial == t_osm


CLASES_ACEPTADAS = {
    "educación": {("amenity", "school"), ("amenity", "kindergarten"), ("amenity", "college"),
                  ("amenity", "university"), ("building", "school")},
    "salud": {("amenity", "clinic"), ("amenity", "hospital"), ("amenity", "doctors"),
              ("building", "hospital"), ("healthcare", None)},
}


def ubicar_oficiales(crudos, osm_limpio, limites, comunidades, cache):
    """Da coordenadas a los registros AMIE/MSP. Devuelve el DataFrame y la tabla de emparejamiento."""
    of = crudos[crudos.fuente.isin(["amie", "msp"])].copy()
    of["nombre_norm"] = of.nombre.map(norm)
    of["nucleo"] = of.nombre_norm.map(nucleo)
    osm = osm_limpio.copy()
    osm["nucleo"] = osm.nombre_norm.map(nucleo)
    minx, miny, maxx, maxy = limites.to_crs(4326).total_bounds
    viewbox = f"{minx - 0.02},{maxy + 0.02},{maxx + 0.02},{miny - 0.02}"
    filas, tabla = [], []
    for _, f in of.iterrows():
        r = f.to_dict()
        r.update(osm_element=None, osm_id=None, notas="")
        elegido, metodo, detalle = None, None, ""
        # 1) elemento OSM equivalente: misma categoría, nombre parecido
        if f.id_fuente in EMPAREJAMIENTOS_MANUALES:
            idm = EMPAREJAMIENTOS_MANUALES[f.id_fuente]
            if idm is not None:
                elegido = osm[osm.id_fuente == idm].iloc[0]
                detalle = "emparejado a mano"
        else:
            cand = osm[osm.categoria == f.categoria].copy()
            cand["sim"] = [similitud(f.nucleo, n) for n in cand.nucleo]
            cand = cand[cand.sim >= UMBRAL_NOMBRE]
            if f.fuente == "msp":
                t = tipo_msp(f.tipo)
                cand = cand[[compatibles(t, tipo_osm(n, s)) for n, s in zip(cand.nombre_norm, cand.subcategoria)]]
            if len(cand):
                cand["misma_parr"] = cand.parroquia == f.parroquia
                cand["sim_completo"] = [fuzz.token_set_ratio(f.nombre_norm, n) for n in cand.nombre_norm]
                cand = cand.sort_values(["sim", "misma_parr", "sim_completo", "es_poligono",
                                         "n_etiquetas"], ascending=False)
                elegido = cand.iloc[0]
                detalle = f"similitud {elegido.sim:.0f} con '{elegido.nombre}'"
                lejos = cand[(cand.sim >= elegido.sim - 5) &
                             (np.hypot(cand.x - elegido.x, cand.y - elegido.y) > DIST_NOMBRE_M)]
                if len(lejos):
                    detalle += ("; AMBIGUO, otros candidatos: " +
                                ", ".join(f"{a} '{b}'" for a, b in zip(lejos.id_fuente, lejos.nombre)))
        if elegido is not None:
            metodo = "osm_emparejado"
            r.update(lat=elegido.lat, lon=elegido.lon, x=elegido.x, y=elegido.y,
                     osm_element=elegido.osm_element, osm_id=elegido.osm_id,
                     geom=elegido.geom, es_poligono=elegido.es_poligono)
        # 2) Nominatim
        if metodo is None:
            for q in (f.nombre.title(), f.nucleo.title() + ", " + f.parroquia):
                for res in nominatim(q, viewbox, cache):
                    clase = (res.get("category"), res.get("type"))
                    ok = clase in CLASES_ACEPTADAS[f.categoria] or \
                        (clase[0], None) in CLASES_ACEPTADAS[f.categoria]
                    p = gpd.GeoSeries([Point(float(res["lon"]), float(res["lat"]))], crs=4326).to_crs(CRS)[0]
                    # Se acepta aunque caiga fuera de las 11 parroquias: en ese caso el registro
                    # se excluye después con la razón escrita (no queda como "sin ubicar").
                    if ok:
                        metodo = "geocodificado"
                        detalle = f"Nominatim '{q}' → {res['display_name'][:80]} ({res['osm_type']}/{res['osm_id']})"
                        r.update(lat=float(res["lat"]), lon=float(res["lon"]), x=p.x, y=p.y,
                                 osm_element=res["osm_type"], osm_id=int(res["osm_id"]),
                                 geom=p, es_poligono=False)
                        break
                if metodo:
                    break
        # 3) comunidad cuyo nombre aparece en el del registro
        if metodo is None:
            com = comunidades[comunidades.parroquia == f.parroquia]
            for _, c in com.sort_values("barrio_norm", key=lambda s: -s.str.len()).iterrows():
                if len(c.barrio_norm) > 3 and re.search(rf"\b{re.escape(c.barrio_norm)}\b", f.nombre_norm):
                    p = gpd.GeoSeries([Point(c.lon, c.lat)], crs=4326).to_crs(CRS)[0]
                    metodo = "comunidad"
                    detalle = f"punto de la comunidad '{c.barrio}' (Poblacion Periurbana)"
                    r.update(lat=c.lat, lon=c.lon, x=p.x, y=p.y, geom=p, es_poligono=False)
                    break
        if metodo is None:
            metodo = "sin_ubicar"
            detalle = "sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre"
        r["metodo_coord"] = metodo
        r["notas"] = detalle
        filas.append(r)
        tabla.append(dict(parroquia=f.parroquia, id_fuente=f.id_fuente, nombre=f.nombre,
                          metodo_coord=metodo, detalle=detalle))
    return pd.DataFrame(filas), pd.DataFrame(tabla)


# ---------------------------------------------------------------------------
# Paso 4: deduplicación
# ---------------------------------------------------------------------------
def detectar(d):
    """Pares candidatos a duplicado con sus reglas (4a). ``d`` tiene x, y, geom, nucleo."""
    pares = []
    idx = list(d.index)
    recs = d.to_dict("records")
    xy = d[["x", "y"]].to_numpy(dtype=float)
    osm_key = [(r["osm_element"], int(r["osm_id"])) if pd.notna(r["osm_id"]) else None for r in recs]
    cod = [r["codigo_oficial"] if isinstance(r["codigo_oficial"], str) else None for r in recs]
    contenedor = [bool(r["es_poligono"]) and r["fuente"] == "osm" and r["categoria"] != BARRIO
                  and r["geom"] is not None for r in recs]
    radio = [np.sqrt(r["geom"].area) * 2 if contenedor[k] else 0 for k, r in enumerate(recs)]
    for a in range(len(idx)):
        i = recs[a]
        dist = np.hypot(xy[a + 1:, 0] - xy[a, 0], xy[a + 1:, 1] - xy[a, 1])
        for b, dd in zip(range(a + 1, len(idx)), dist):
            j = recs[b]
            reglas = []
            if osm_key[a] is not None and osm_key[a] == osm_key[b]:
                reglas.append("mismo_osm_id")
            if cod[a] is not None and cod[a] == cod[b]:
                reglas.append("mismo_codigo")
            if dd < DIST_NOMBRE_M and similitud(i["nucleo"], j["nucleo"]) >= UMBRAL_NOMBRE:
                reglas.append("nombre_similar_200m")
            for c, p, k in ((i, j, a), (j, i, b)):
                if contenedor[k] and dd < max(radio[k], DIST_NOMBRE_M) and \
                        c["geom"].contains(Point(p["x"], p["y"])):
                    reglas.append("dentro_de_poligono")
                    break
            if dd < DIST_CATEGORIA_M and i["categoria"] == j["categoria"]:
                reglas.append("misma_categoria_50m")
            if dd < DIST_BARRIO_M and i["categoria"] == BARRIO == j["categoria"] and                     fuzz.token_sort_ratio(nucleo_barrio(i["nucleo"]), nucleo_barrio(j["nucleo"])) >= UMBRAL_BARRIO:
                reglas.append("mismo_barrio_1500m")
            if reglas:
                pares.append((idx[a], idx[b], reglas, float(dd)))
    return pares


def decidir(i, j, reglas):
    """True si el par se fusiona; si no, el motivo por el que se dejan separados."""
    clave = frozenset((i.id_fuente, j.id_fuente))
    for a, b, motivo in NO_FUSIONAR:
        if frozenset((a, b)) == clave:
            return False, "revisión a mano: " + motivo
    if {i.fuente, j.fuente} == {"amie", "msp"}:
        return False, "una escuela (AMIE) y un establecimiento de salud (MSP): instituciones distintas"
    if {"mismo_osm_id", "mismo_codigo", "misma_categoria_50m", "mismo_barrio_1500m"} & set(reglas):
        return True, ""
    if "dentro_de_poligono" in reglas:
        if BARRIO in (i.categoria, j.categoria):
            return False, "un barrio/comunidad dentro de una instalación: son cosas distintas"
        if i.categoria != j.categoria and {i.fuente, j.fuente} & {"amie", "msp"}:
            return False, "registro oficial dentro de una instalación de otro tipo: se conservan los dos"
        return True, ""
    if "nombre_similar_200m" in reglas:
        if i.categoria == j.categoria:
            return True, ""
        return False, f"mismo nombre pero categorías distintas ({i.categoria} / {j.categoria})"
    return False, "sin regla de fusión"


def prioridad(f):
    """Orden para elegir el punto que queda en un grupo (mayor = mejor)."""
    oficial = f.fuente in ("amie", "msp")
    try:
        est = float(f.get("estudiantes"))
        est = 0.0 if np.isnan(est) else est
    except (TypeError, ValueError):
        est = 0.0
    principal = 0 if (f.fuente == "msp" and str(f.subcategoria).startswith("MSP LABORATORIO")) else 1
    area = f.geom.area if (f.es_poligono and f.geom is not None) else 0.0
    return (oficial, principal, est, area, f.n_etiquetas or 0)


class Grupos:
    def __init__(self, ids):
        self.p = {i: i for i in ids}

    def raiz(self, i):
        while self.p[i] != i:
            self.p[i] = self.p[self.p[i]]
            i = self.p[i]
        return i

    def unir(self, a, b):
        self.p[self.raiz(a)] = self.raiz(b)


def deduplicar(d, registro):
    """Fusiona los grupos de duplicados hasta que no quede ninguno. Anota cada fusión."""
    d = d.copy()
    for a, b, motivo in FUSIONES_MANUALES:
        ia, ib = d.index[d.id_fuente == a], d.index[d.id_fuente == b]
        if len(ia) and len(ib):
            registro.append(dict(id_a=a, id_b=b, regla="revisión a mano", distancia_m=np.nan,
                                 accion="fusionar", motivo=motivo))
    while True:
        pares = detectar(d)
        g = Grupos(d.index)
        hubo = False
        manuales = {frozenset((a, b)) for a, b, _ in FUSIONES_MANUALES}
        for i, j, reglas, dd in pares:
            ok, _ = decidir(d.loc[i], d.loc[j], reglas)
            if ok:
                g.unir(i, j)
                hubo = True
                registro.append(dict(id_a=d.at[i, "id_fuente"], id_b=d.at[j, "id_fuente"],
                                     regla="+".join(reglas), distancia_m=round(dd, 1),
                                     accion="fusionar", motivo=""))
        for i in d.index:
            for k in d.index:
                if i < k and frozenset((d.at[i, "id_fuente"], d.at[k, "id_fuente"])) in manuales:
                    g.unir(i, k)
                    hubo = True
        if not hubo:
            return d, pares
        nuevas = []
        grupos = {}
        for i in d.index:
            grupos.setdefault(g.raiz(i), []).append(i)
        for miembros in grupos.values():
            if len(miembros) == 1:
                nuevas.append(d.loc[miembros[0]].to_dict())
                continue
            sub = d.loc[miembros]
            orden = sorted(miembros, key=lambda m: prioridad(d.loc[m]), reverse=True)
            queda = d.loc[orden[0]].to_dict()
            otros = [d.at[m, "id_fuente"] for m in orden[1:]]
            previos = [x for x in [queda.get("fusionado_con")] + list(sub.fusionado_con.dropna())
                       if isinstance(x, str) and x]
            todos = []
            for x in previos + otros:
                for y in x.split(";"):
                    if y and y != queda["id_fuente"] and y not in todos:
                        todos.append(y)
            queda["fusionado_con"] = ";".join(todos)
            # Coordenada: si el que queda no es OSM o es peor ubicado, la del mejor elemento OSM
            # del grupo (el polígono más grande, si hay).
            osm = sub[sub.fuente == "osm"]
            if len(osm) and (queda["fuente"] != "osm" and queda["metodo_coord"] != "osm_emparejado"):
                mejor = osm.loc[sorted(osm.index, key=lambda m: prioridad(d.loc[m]), reverse=True)[0]]
                antes = queda["metodo_coord"]
                queda.update(lat=mejor.lat, lon=mejor.lon, x=mejor.x, y=mejor.y, geom=mejor.geom,
                             es_poligono=mejor.es_poligono, osm_element=mejor.osm_element,
                             osm_id=mejor.osm_id, metodo_coord="osm_emparejado")
                queda["notas"] = (queda.get("notas") or "") + \
                    f"; coordenada de {mejor.id_fuente} (antes {antes})"
            elif queda["fuente"] == "osm" and not queda["es_poligono"]:
                pol = osm[osm.es_poligono == True]  # noqa: E712
                if len(pol):
                    mejor = pol.loc[pol.geom.map(lambda g_: g_.area).idxmax()]
                    queda.update(lat=mejor.lat, lon=mejor.lon, x=mejor.x, y=mejor.y)
                    queda["notas"] = (queda.get("notas") or "") + \
                        f"; coordenada: centroide del polígono {mejor.id_fuente}"
            elif queda["fuente"] != "osm" and pd.isna(queda.get("osm_id")) and len(osm):
                mejor = osm.iloc[0]
                queda.update(osm_element=mejor.osm_element, osm_id=mejor.osm_id)
            nuevas.append(queda)
        d = pd.DataFrame(nuevas)
        d.index = range(len(d))


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------
def geometrias_osm():
    geoms = {}
    for carpeta, *_ in PARROQUIAS:
        g = gpd.read_file(FUENTES / "osm" / f"{carpeta}_osm.gpkg").to_crs(CRS)
        for e, i, geom in zip(g["element"], g["id"], g.geometry):
            geoms[f"osm:{e}/{i}"] = geom
    return geoms


def main():
    limites = gpd.read_file(FUENTES / "limites" / "limites_parroquias.gpkg").to_crs(CRS)
    pol = dict(zip(limites.parroquia, limites.geometry))
    carpeta_de = {n: c for c, n, *_ in PARROQUIAS}
    geoms = geometrias_osm()
    com = pd.read_csv(COMUNIDADES, encoding="utf-8-sig")
    com["barrio_norm"] = com.barrio.map(norm)
    cache = cargar_cache()

    crudos, limpios_osm, candidatos, notas = [], [], [], {}
    for carpeta, nombre, *_ in PARROQUIAS:
        c = pd.read_csv(BASE / carpeta / "poi_crudo.csv", encoding="utf-8-sig",
                        dtype={"codigo_oficial": str, "osm_id": "Int64"})
        crudos.append(c)
        notas[nombre] = {"crudo": c.groupby("fuente").size().to_dict()}
        limpio, cand = limpiar_osm(c, pol[nombre], geoms, notas[nombre])
        limpios_osm.append(limpio)
        candidatos.append(cand)
    crudos = pd.concat(crudos, ignore_index=True)
    osm = pd.concat(limpios_osm, ignore_index=True)
    # Un elemento del borde viene en la descarga de dos parroquias: se usa el de la parroquia
    # donde cae su centroide (si cae en alguna).
    cand = pd.concat(candidatos, ignore_index=True)
    cand["en_limpio"] = cand.id_fuente.isin(osm.id_fuente)
    cand = cand.sort_values("en_limpio", ascending=False).drop_duplicates("id_fuente")

    # Registros oficiales → coordenadas
    of, tabla_of = ubicar_oficiales(crudos, cand, limites, com, cache)
    # Parroquia geográfica: donde cae el punto (puede diferir de la del registro).
    def parroquia_geo(x, y):
        if pd.isna(x):
            return None
        for n, g in pol.items():
            if g.contains(Point(x, y)):
                return n
        return None
    of["parroquia_geo"] = [parroquia_geo(x, y) for x, y in zip(of.get("x"), of.get("y"))]
    excluidos_of = []
    for i, f in of.iterrows():
        if f.metodo_coord == "sin_ubicar":
            continue
        if pd.isna(f.parroquia_geo):
            d = min(g.distance(Point(f.x, f.y)) for g in pol.values())
            excluidos_of.append((f.parroquia, f.id_fuente, f.nombre,
                                 f"su coordenada cae fuera de las 11 parroquias, a {d:.0f} m de la "
                                 f"más cercana ({f.metodo_coord}: {f.notas})"))
        elif f.parroquia_geo != f.parroquia:
            of.at[i, "notas"] = f.notas + f"; el registro la ubica en {f.parroquia}, el punto cae en {f.parroquia_geo}"
            of.at[i, "parroquia"] = f.parroquia_geo
    of = of[of.parroquia_geo.notna() | (of.metodo_coord == "sin_ubicar")]
    sin_ubicar = of[of.metodo_coord == "sin_ubicar"]
    of = of[of.metodo_coord != "sin_ubicar"]

    todo = pd.concat([osm, of.drop(columns=["parroquia_geo"])], ignore_index=True)
    todo["nombre_norm"] = todo.nombre.map(norm)
    todo["nucleo"] = todo.nombre_norm.map(nucleo)
    todo["fusionado_con"] = ""
    todo["es_poligono"] = todo.es_poligono.fillna(False).astype(bool)
    todo["n_etiquetas"] = pd.to_numeric(todo.n_etiquetas, errors="coerce").fillna(0)

    # Deduplicación por parroquia y luego entre parroquias (puntos en el límite).
    registros, resultado, pares_finales = {}, [], {}
    for carpeta, nombre, *_ in PARROQUIAS:
        reg = []
        d, pares = deduplicar(todo[todo.parroquia == nombre].reset_index(drop=True), reg)
        registros[nombre] = reg
        pares_finales[nombre] = (d, pares)
        resultado.append(d)
    todo_d = pd.concat(resultado, ignore_index=True)
    reg_global = []
    todo_d, pares_global = deduplicar(todo_d, reg_global)
    for r in reg_global:
        registros.setdefault("_entre_parroquias", []).append(r)

    escribir(todo_d, pares_global, registros, notas, tabla_of, excluidos_of, sin_ubicar,
             crudos, limites, carpeta_de)


def a_limpio(d, carpeta):
    d = d.sort_values(["categoria", "nombre_norm"]).reset_index(drop=True)
    d["id_poi"] = [f"{carpeta}-{k + 1:03d}" for k in range(len(d))]
    d["osm_element"] = d.osm_element.where(d.osm_id.notna(), None)
    d["osm_id"] = pd.to_numeric(d.osm_id).round().astype("Int64")
    d["lat"], d["lon"] = d.lat.astype(float).round(7), d.lon.astype(float).round(7)
    return d


def escribir(todo, pares_global, registros, notas, tabla_of, excluidos_of, sin_ubicar,
             crudos, limites, carpeta_de):
    CONSOLIDADO.mkdir(exist_ok=True)
    id_de = {}
    salidas = []
    for carpeta, nombre, *_ in PARROQUIAS:
        d = a_limpio(todo[todo.parroquia == nombre].copy(), carpeta)
        salidas.append(d)
        id_de.update(dict(zip(d.id_fuente, d.id_poi)))
    final = pd.concat(salidas, ignore_index=True)

    # 4c: barrido final
    barrido = []
    for carpeta, nombre, *_ in PARROQUIAS:
        d = final[final.parroquia == nombre].reset_index(drop=True)
        for i, j, reglas, dd in detectar(d):
            ok, motivo = decidir(d.loc[i], d.loc[j], reglas)
            barrido.append(dict(parroquia=nombre, id_poi_a=d.at[i, "id_poi"], nombre_a=d.at[i, "nombre"],
                                categoria_a=d.at[i, "categoria"], id_poi_b=d.at[j, "id_poi"],
                                nombre_b=d.at[j, "nombre"], categoria_b=d.at[j, "categoria"],
                                regla="+".join(reglas), distancia_m=round(dd, 1),
                                resuelto="sin resolver" if ok else "no son el mismo lugar: " + motivo))
    barrido = pd.DataFrame(barrido)
    barrido.to_csv(CONSOLIDADO / "barrido_final.csv", index=False, encoding="utf-8-sig")
    sin_resolver = int((barrido.resuelto == "sin resolver").sum()) if len(barrido) else 0
    dup_osm = final[final.osm_id.notna()].duplicated(["osm_element", "osm_id"], keep=False).sum()
    dup_cod = final[final.codigo_oficial.notna()].duplicated("codigo_oficial", keep=False).sum()
    fuera = sum(not g.contains(Point(x, y)) for x, y, g in
                zip(final.x, final.y, final.parroquia.map(dict(zip(limites.parroquia, limites.geometry)))))
    # Todos los registros oficiales: en el resultado (como punto o fusionados) o con su razón.
    presentes = set(final.id_fuente) | {x for v in final.fusionado_con.dropna() for x in str(v).split(";") if x}
    con_razon = {i for _, i, _, _ in excluidos_of} | set(sin_ubicar.id_fuente)
    oficiales = set(crudos.loc[crudos.fuente.isin(["amie", "msp"]), "id_fuente"])
    faltan = oficiales - presentes - con_razon
    print(f"Oficiales: {len(oficiales)}; en el resultado {len(oficiales & presentes)}, "
          f"con razón de exclusión {len(oficiales & con_razon)}, sin explicar {len(faltan)} {sorted(faltan)}")
    print(f"4c: {len(barrido)} candidatos en el resultado, {sin_resolver} sin resolver; "
          f"osm_id repetidos {dup_osm}, códigos repetidos {dup_cod}, puntos fuera de su parroquia {fuera}")

    # Por parroquia
    for carpeta, nombre, *_ in PARROQUIAS:
        d = final[final.parroquia == nombre]
        d.reindex(columns=COLUMNAS).to_csv(BASE / carpeta / "poi_limpio.csv", index=False,
                                           encoding="utf-8-sig")
        reg = pd.DataFrame([r for v in registros.values() for r in v])
        if len(reg):
            reg = reg.drop_duplicates(["id_a", "id_b"])
        no_fus = barrido[barrido.parroquia == nombre] if len(barrido) else barrido
        dup = escribir_duplicados(reg, d, no_fus)
        dup.to_csv(BASE / carpeta / "duplicados.csv", index=False, encoding="utf-8-sig")
        escribir_notas(carpeta, nombre, notas[nombre], d, dup, tabla_of, excluidos_of, sin_ubicar,
                       no_fus)

    final["fecha_proceso"] = date.today().isoformat()
    final.reindex(columns=COLUMNAS).to_csv(CONSOLIDADO / "poi_periurbanas.csv", index=False,
                                           encoding="utf-8-sig")
    g = gpd.GeoDataFrame(final.reindex(columns=COLUMNAS),
                         geometry=gpd.points_from_xy(final.x, final.y), crs=CRS)
    g.to_file(CONSOLIDADO / "poi_periurbanas.gpkg", layer="poi", driver="GPKG")
    limites.to_file(CONSOLIDADO / "poi_periurbanas.gpkg", layer="parroquias", driver="GPKG")
    resumen_conteos(crudos, final).to_csv(CONSOLIDADO / "resumen_conteos.csv", index=False,
                                          encoding="utf-8-sig")
    tabla_of.to_csv(CONSOLIDADO / "ubicacion_registros_oficiales.csv", index=False, encoding="utf-8-sig")
    # Registros oficiales que no llegan al resultado, con la razón escrita.
    fuera_res = [dict(parroquia=p, id_fuente=i, nombre=n, razon=m) for p, i, n, m in excluidos_of]
    fuera_res += [dict(parroquia=f.parroquia, id_fuente=f.id_fuente, nombre=f.nombre,
                       razon="sin coordenada: no hay elemento OSM equivalente, Nominatim no lo "
                             "encuentra y su nombre no contiene una comunidad; ubicar a mano")
                  for _, f in sin_ubicar.iterrows()]
    pd.DataFrame(fuera_res, columns=["parroquia", "id_fuente", "nombre", "razon"]).to_csv(
        CONSOLIDADO / "oficiales_no_incluidos.csv", index=False, encoding="utf-8-sig")
    motivos = notas["El Valle"]["motivo"]
    comparar_el_valle(crudos, final, motivos)
    print(final.groupby("parroquia").size().to_string())


def escribir_duplicados(reg, final, no_fus):
    """Una fila por elemento fusionado: qué id quedó, por qué regla y a qué distancia."""
    filas = []
    queda_de = {}
    for _, f in final.iterrows():
        for x in str(f.fusionado_con or "").split(";"):
            if x:
                queda_de[x] = (f.id_fuente, f.id_poi, f.nombre)
    for x, (idq, idp, nom) in queda_de.items():
        r = reg[(reg.id_a == x) | (reg.id_b == x)] if len(reg) else reg
        reglas = sorted(set("+".join(r.regla).split("+"))) if len(r) else []
        dist = r.distancia_m.min() if len(r) else np.nan
        filas.append(dict(id_fusionado=x, id_queda=idq, id_poi=idp, nombre_queda=nom,
                          regla=";".join(reglas), distancia_m=dist,
                          via=";".join(sorted(set(r.id_a) | set(r.id_b) - {x})) if len(r) else "",
                          accion="fusionado", motivo=";".join(m for m in r.motivo if m) if len(r) else ""))
    for _, b in no_fus.iterrows() if len(no_fus) else []:
        filas.append(dict(id_fusionado=b.id_poi_b, id_queda=b.id_poi_a, id_poi=b.id_poi_a,
                          nombre_queda=f"{b.nombre_a} / {b.nombre_b}", regla=b.regla,
                          distancia_m=b.distancia_m, via="", accion="no fusionado",
                          motivo=b.resuelto))
    return pd.DataFrame(filas, columns=["id_fusionado", "id_queda", "id_poi", "nombre_queda", "regla",
                                        "distancia_m", "via", "accion", "motivo"])


def escribir_notas(carpeta, nombre, n, d, dup, tabla_of, excluidos_of, sin_ubicar, no_fus):
    L = [f"# {nombre} — notas de la limpieza de PoI", ""]
    L.append(f"Generado por `pipeline/scripts/deduplicar_poi.py` el {date.today().isoformat()}.")
    L.append("")
    L.append("## Conteos por paso")
    L.append("")
    cr = n["crudo"]
    L.append(f"- Crudo: {sum(cr.values())} (OSM {cr.get('osm', 0)}, AMIE {cr.get('amie', 0)}, "
             f"MSP {cr.get('msp', 0)}).")
    n0, nf, fuera = n["3.1"]
    L.append(f"- 3.1 Fuera del polígono parroquial (OSM): {nf} de {n0}.")
    s = n["3.2"]
    L.append(f"- 3.2 Sin nombre (OSM): {sum(s.values())}" +
             (" — " + ", ".join(f"{k}: {v}" for k, v in sorted(s.items())) if s else "") + ".")
    L.append(f"- 3.3 No son punto de aglomeración: {len(n['3.3'])}.")
    for idf, nom, sub, mot in n["3.3"]:
        L.append(f"  - `{idf}` {nom} ({sub}): {mot}")
    if n["categoria_por_nombre"]:
        L.append(f"- Categoría corregida por el nombre: {len(n['categoria_por_nombre'])}.")
        for idf, nom, sub, a, b in n["categoria_por_nombre"]:
            L.append(f"  - `{idf}` {nom} ({sub}): {a} → {b}")
    t = tabla_of[tabla_of.parroquia == nombre]
    L.append(f"- Registros oficiales: {len(t)}; ubicación: " +
             ", ".join(f"{k} {v}" for k, v in t.metodo_coord.value_counts().items()) + ".")
    for _, f in t[t.metodo_coord != "osm_emparejado"].iterrows():
        extra = " (no entra al resultado; pendiente en el README)" if f.metodo_coord == "sin_ubicar" else ""
        L.append(f"  - `{f.id_fuente}` {f.nombre}: {f.metodo_coord} — {f.detalle}{extra}")
    for p, idf, nom, mot in excluidos_of:
        if p == nombre:
            L.append(f"  - `{idf}` {nom}: EXCLUIDO, {mot}")
    amb = t[t.detalle.str.contains("AMBIGUO")]
    for _, f in amb.iterrows():
        L.append(f"  - Emparejamiento ambiguo `{f.id_fuente}` {f.nombre}: {f.detalle}")
    fus = dup[dup.accion == "fusionado"]
    L.append(f"- 4 Deduplicación: {len(fus)} elementos fusionados en otros.")
    if len(fus):
        reglas = pd.Series(";".join(fus.regla).split(";")).value_counts()
        L.append("  - Reglas que intervinieron: " + ", ".join(f"{k} {v}" for k, v in reglas.items()) + ".")
    L.append(f"- Barrido final (4c): {len(no_fus)} pares todavía candidatos, todos resueltos como "
             "lugares distintos (ver `duplicados.csv`, acción 'no fusionado').")
    L.append(f"- **Limpio: {len(d)} puntos.**")
    L.append("")
    L.append("## Por categoría y fuente")
    L.append("")
    L.append("| categoría | osm | amie | msp | total |")
    L.append("|---|---|---|---|---|")
    pv = d.pivot_table(index="categoria", columns="fuente", values="id_poi", aggfunc="count", fill_value=0)
    for cat, r in pv.iterrows():
        L.append(f"| {cat} | {r.get('osm', 0)} | {r.get('amie', 0)} | {r.get('msp', 0)} | {r.sum()} |")
    L.append("")
    (BASE / carpeta / "notas.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def resumen_conteos(crudos, final):
    c = crudos.copy()
    c["categoria"] = c.categoria.fillna("sin categoría")
    a = c.groupby(["parroquia", "categoria", "fuente"]).size().rename("n_crudo")
    b = final.groupby(["parroquia", "categoria", "fuente"]).size().rename("n_limpio")
    t = pd.concat([a, b], axis=1).fillna(0).astype(int).reset_index()
    return t.sort_values(["parroquia", "categoria", "fuente"])


def comparar_el_valle(crudos, final, motivos):
    """Paso 5: el flujo automático frente a poi_el_valle.csv (limpieza a mano).

    poi_el_valle.csv solo tiene name, lat, lon. Sus filas se enlazan con el crudo OSM por la
    coordenada (el script original exportaba el centroide), y desde ahí se sigue a dónde fue a
    parar cada elemento en el resultado automático (en cualquiera de las 11 parroquias)."""
    m = pd.read_csv(BASE / "fuentes" / "manual_el_valle" / "poi_el_valle.csv", encoding="utf-8-sig")
    o = crudos[(crudos.parroquia == "El Valle") & (crudos.fuente == "osm")].copy()
    k = lambda a, b: (round(a, 6), round(b, 6))  # noqa: E731
    o["k"] = [k(a, b) for a, b in zip(o.lat, o.lon)]
    crudo_de = dict(zip(o.k, o.id_fuente))
    nombre_crudo = dict(zip(o.id_fuente, o.nombre))
    destino = {}
    for _, f in final.iterrows():
        destino[f.id_fuente] = (f.id_poi, f.nombre, "queda")
        for x in str(f.fusionado_con or "").split(";"):
            if x:
                destino[x] = (f.id_poi, f.nombre, "fusionado")

    def estado(idf):
        if idf in destino:
            idp, nom, como = destino[idf]
            return f"en el limpio: {idp} ({'queda' if como == 'queda' else 'fusionado en ' + idp})", idp, nom
        return "quitado: " + motivos.get(idf, "?"), None, None

    filas, usados = [], set()
    for _, f in m.iterrows():
        idf = crudo_de.get(k(f.lat, f.lon))
        r = dict(tabla="manual", nombre_manual=f["name"], lat=f.lat, lon=f.lon, id_fuente=idf,
                 nombre_osm=nombre_crudo.get(idf))
        if idf is None:
            r.update(resultado_auto="no está en el crudo OSM",
                     nota="agregado o reubicado a mano (no hay elemento OSM con esa coordenada)")
        else:
            r["resultado_auto"], idp, nom = estado(idf)
            r.update(id_poi=idp, nombre_auto=nom)
            if idp:
                usados.add(idp)
            if norm(f["name"]) != norm(nombre_crudo.get(idf)):
                r["nota"] = "renombrado a mano"
        filas.append(r)
    v = final[final.parroquia == "El Valle"]
    for _, f in v[~v.id_poi.isin(usados)].iterrows():
        filas.append(dict(tabla="solo automático", id_fuente=f.id_fuente, id_poi=f.id_poi,
                          nombre_auto=f.nombre, lat=f.lat, lon=f.lon, resultado_auto="en el limpio",
                          nota=("registro oficial; la lista manual no lo tiene" if f.fuente != "osm"
                                else "la limpieza manual lo quitó")))
    # Grupos de duplicados del crudo de El Valle: elementos con el mismo nombre normalizado.
    o["nn"] = o.nombre.map(norm)
    en_manual = {crudo_de.get(k(a, b)) for a, b in zip(m.lat, m.lon)}
    for nn, g in o[o.nn != ""].groupby("nn"):
        if len(g) < 2:
            continue
        ids = list(g.id_fuente)
        dest = [destino.get(x, (None,))[0] for x in ids]
        vivos = {d for d in dest if d}
        if len(vivos) == 1 and all(dest):
            res = f"detectado: todos en {vivos.pop()}"
        elif len(vivos) == 1:
            res = f"detectado en lo que queda ({next(iter(vivos))}); el resto: " +                 "; ".join(motivos.get(x, "?") for x, d in zip(ids, dest) if not d)
        elif not vivos:
            res = "todos quitados: " + "; ".join(sorted({motivos.get(x, "?") for x in ids}))
        else:
            res = "NO fusionados: " + ", ".join(sorted(vivos))
        filas.append(dict(tabla="duplicados del crudo", nombre_osm=g.nombre.iloc[0],
                          id_fuente=";".join(ids), resultado_auto=res,
                          nota="la limpieza manual conservó " +
                               (", ".join(x for x in ids if x in en_manual) or "ninguno")))
    pd.DataFrame(filas, columns=["tabla", "nombre_manual", "nombre_osm", "id_fuente", "id_poi",
                                 "nombre_auto", "resultado_auto", "nota", "lat", "lon"]).to_csv(
        CONSOLIDADO / "comparacion_el_valle.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
