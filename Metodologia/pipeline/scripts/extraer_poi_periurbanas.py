"""Puntos de interés (PoI) crudos de las 11 parroquias periurbanas de Cuenca: OSM + AMIE + MSP.

Amplía fuentes/manual_el_valle/osm_poi.py (El Valle) a El Valle, Baños, Turi, Paccha, Nulti, Llacao, Ricaurte, Sidcay,
Sinincay, Sayausí y San Joaquín, y le suma dos registros oficiales. Este script solo descarga y
junta las tres fuentes por parroquia (poi_crudo.csv); la limpieza y la deduplicación las hace
deduplicar_poi.py. El encargo está en Metodologia/Puntos de Interes/handoff_poi.md.

Fuentes (Metodologia/Puntos de Interes/fuentes/):
  limites/limites_parroquias.gpkg   polígonos OSM de las 11 parroquias (admin_level=8; Ricaurte
                                    admin_level=9), EPSG:32717. Se arman de los que descargó la
                                    sesión de población (Poblacion Periurbana/fuentes/osm/) y se
                                    comprueba el display_name de Nominatim de cada relación.
  osm/<Parroquia>_osm.gpkg          crudo OSM (osmnx.features_from_polygon) con todas las
                                    etiquetas, element, osm_id y fecha_descarga; geometría original.
  amie/2MINEDEC_RegistrosAdministrativos_2025-2026-Inicio.csv
                                    Registro administrativo MINEDEC 2025-2026 Inicio (corte
                                    2026-04-08), educacion.gob.ec/base-de-datos/. Sin coordenadas.
  amie/amie_filtrado.csv            Azuay / Cuenca / 11 parroquias, instituciones activas.
  msp/geosalud_canton_cuenca.json   GeoSalud (geosalud.msp.gob.ec), "Oferta Actual", búsqueda
                                    avanzada del cantón Cuenca. Sin coordenadas.
  msp/msp_filtrado.csv              las 11 parroquias.

Salidas:
  <Parroquia>/poi_crudo.csv         las 3 fuentes juntas, antes de limpiar. Los registros
                                    oficiales van sin lat/lon (se ubican en deduplicar_poi.py).

Las descargas se guardan y no se repiten si el archivo ya existe; ``--descargar`` las fuerza.

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\extraer_poi_periurbanas.py
"""
import json
import sys
from datetime import date
from pathlib import Path

import geopandas as gpd
import osmnx as ox
import pandas as pd
import requests
from shapely.geometry import LineString, shape
from shapely.ops import polygonize, unary_union

METODOLOGIA = Path(__file__).resolve().parents[2]
BASE = METODOLOGIA / "Puntos de Interes"
FUENTES = BASE / "fuentes"
POB_OSM = METODOLOGIA / "Poblacion Periurbana" / "fuentes" / "osm"

CRS = "EPSG:32717"
USER_AGENT = "tesis-ucuenca-poi/1.0 (Universidad de Cuenca)"
AMIE_CSV = FUENTES / "amie" / "2MINEDEC_RegistrosAdministrativos_2025-2026-Inicio.csv"
AMIE_FECHA = "2025-2026 Inicio (corte 2026-04-08)"
GEOSALUD = "https://geosalud.msp.gob.ec/geovisualizador/index.php"
# Servidores Overpass en orden de preferencia. El 13-oct-2026 overpass-api.de dejó de responder un
# rato: Ricaurte, Sidcay, Sinincay, Sayausí y San Joaquín salieron del espejo de maps.mail.ru (columna
# overpass_url del crudo; las primeras descargas no la tienen y vienen de overpass-api.de).
OVERPASS = ["https://overpass-api.de/api", "https://maps.mail.ru/osm/tools/overpass/api",
            "https://overpass.private.coffee/api"]

# carpeta, nombre, código DPA (INEC/AMIE/GeoSalud), relación OSM
PARROQUIAS = [
    ("El_Valle", "El Valle", "010170", 3693191),
    ("Banos", "Baños", "010151", 3693325),
    ("Turi", "Turi", "010169", 3693196),
    ("Paccha", "Paccha", "010160", 3693192),
    ("Nulti", "Nulti", "010158", 3693132),
    ("Llacao", "Llacao", "010156", 3693131),
    ("Ricaurte", "Ricaurte", "010162", 3842916),
    ("Sidcay", "Sidcay", "010166", 3693287),
    ("Sinincay", "Sinincay", "010167", 3755369),
    ("Sayausi", "Sayausí", "010165", 3693327),
    ("San_Joaquin", "San Joaquín", "010163", 3694808),
]

# Etiquetas: exactamente las de osm_poi.py (El Valle). No se agrega ni se quita ninguna.
TAGS = {
    "amenity": ["hospital", "clinic", "doctors", "school", "kindergarten",
                "college", "university", "place_of_worship", "marketplace",
                "community_centre", "townhall", "police", "fire_station",
                "bus_station", "bank", "restaurant"],
    "healthcare": True,
    "leisure": ["pitch", "stadium", "park", "sports_centre"],
    "shop": ["mall", "supermarket"],
    "tourism": True,
    "place": ["neighbourhood", "suburb", "hamlet", "quarter"],
    "landuse": ["residential"],
    "building": ["church", "chapel", "school", "hospital", "apartments"],
}

# Categoría a partir de la etiqueta que hizo entrar al elemento. Se revisa en este orden:
# la primera clave del filtro que tenga un valor aceptado decide.
CATEGORIA_OSM = [
    ("amenity", {"school": "educación", "kindergarten": "educación", "college": "educación",
                 "university": "educación", "hospital": "salud", "clinic": "salud",
                 "doctors": "salud", "place_of_worship": "culto", "marketplace": "comercio",
                 "restaurant": "comercio", "bank": "comercio",
                 "community_centre": "servicios públicos", "townhall": "servicios públicos",
                 "police": "servicios públicos", "fire_station": "servicios públicos",
                 "bus_station": "transporte"}),
    ("healthcare", "salud"),
    ("shop", {"mall": "comercio", "supermarket": "comercio"}),
    ("leisure", {"pitch": "recreación/deporte", "stadium": "recreación/deporte",
                 "park": "recreación/deporte", "sports_centre": "recreación/deporte"}),
    ("tourism", "turismo"),
    ("building", {"church": "culto", "chapel": "culto", "school": "educación",
                  "hospital": "salud", "apartments": "residencial/barrio"}),
    ("place", {"neighbourhood": "residencial/barrio", "suburb": "residencial/barrio",
               "hamlet": "residencial/barrio", "quarter": "residencial/barrio"}),
    ("landuse", {"residential": "residencial/barrio"}),
]

COLUMNAS_CRUDO = ["parroquia", "id_fuente", "fuente", "nombre", "categoria", "subcategoria",
                  "lat", "lon", "osm_element", "osm_id", "es_poligono", "n_etiquetas",
                  "codigo_oficial", "parroquia_registro", "nivel", "sostenimiento",
                  "estudiantes", "tipo", "nivel_atencion", "institucion", "fecha_fuente",
                  "etiquetas"]


def limites(descargar):
    """Polígonos de las 11 parroquias (EPSG:32717) con el display_name de Nominatim comprobado."""
    salida = FUENTES / "limites" / "limites_parroquias.gpkg"
    if salida.exists() and not descargar:
        return gpd.read_file(salida)
    d = json.loads((POB_OSM / "osm_parroquias_admin8_cuenca.json").read_text(encoding="utf-8"))
    rels = {r["id"]: r for r in d["elements"]}
    ids = ",".join(f"R{rel}" for *_, rel in PARROQUIAS)
    r = requests.get("https://nominatim.openstreetmap.org/lookup",
                     params={"osm_ids": ids, "format": "json"},
                     headers={"User-Agent": USER_AGENT}, timeout=60)
    display = {x["osm_id"]: x["display_name"] for x in r.json()}
    filas = []
    for carpeta, nombre, dpa, rel in PARROQUIAS:
        disp = display[rel]
        print(f"  {nombre:12s} R{rel}: {disp}")
        if ", Cuenca, Azuay" not in disp:
            sys.exit(f"{nombre}: la relación {rel} no es una parroquia del cantón Cuenca")
        if rel in rels:
            m = rels[rel]["members"]
            lineas = [LineString([(p["lon"], p["lat"]) for p in w["geometry"]])
                      for w in m if w["type"] == "way" and w.get("role") == "outer"]
            geom = unary_union(list(polygonize(unary_union(lineas))))
            nivel = rels[rel]["tags"].get("admin_level")
        else:  # Ricaurte: admin_level=9, geometría de Nominatim (sesión de población)
            ric = json.loads((POB_OSM / "osm_ricaurte_admin9_nominatim.geojson").read_text(encoding="utf-8"))
            geom = shape(ric["features"][0]["geometry"])
            nivel = "9"
        filas.append(dict(carpeta=carpeta, parroquia=nombre, dpa=dpa, osm_relacion=rel,
                          admin_level=nivel, display_name=disp, geometry=geom))
    g = gpd.GeoDataFrame(filas, crs="EPSG:4326").to_crs(CRS)
    g["area_km2"] = (g.area / 1e6).round(2)
    salida.parent.mkdir(parents=True, exist_ok=True)
    g.to_file(salida, driver="GPKG")
    return g


def osm_crudo(carpeta, poligono_4326, descargar):
    """Elementos OSM con las etiquetas de osm_poi.py dentro (o tocando) el polígono."""
    salida = FUENTES / "osm" / f"{carpeta}_osm.gpkg"
    if salida.exists() and not descargar:
        return gpd.read_file(salida)
    ox.settings.use_cache = False
    ox.settings.requests_timeout = 120
    # Si la consulta con el polígono exacto es demasiado grande para el servidor (413), se repite
    # con el polígono ampliado 50 m y simplificado: contiene a la parroquia entera, y lo que cae
    # fuera se quita en la limpieza (paso 3.1).
    simple = poligono_4326.buffer(0.00045).simplify(0.0002)
    gdf = None
    for etiqueta, pol in (("exacto", poligono_4326), ("ampliado 50 m y simplificado", simple)):
        for url in OVERPASS:
            ox.settings.overpass_url = url
            try:
                gdf = ox.features_from_polygon(pol, TAGS).reset_index()
                break
            except Exception as e:  # noqa: BLE001 (errores de red y de osmnx)
                print(f"    {url} ({etiqueta}): {type(e).__name__}, se prueba otro servidor")
        if gdf is not None:
            break
    if gdf is None:
        sys.exit(f"{carpeta}: ningún servidor Overpass respondió")
    gdf["overpass_url"] = ox.settings.overpass_url
    gdf["poligono_consulta"] = etiqueta
    gdf["element"] = gdf["element"].astype(str)
    gdf["fecha_descarga"] = date.today().isoformat()
    # Centroides en UTM 17S, igual que el original.
    centros = gdf.to_crs(CRS).geometry.centroid.to_crs(4326)
    gdf["lat"], gdf["lon"] = centros.y, centros.x
    # Columnas de lista (p. ej. nodos de una vía) no caben en GPKG.
    for c in gdf.columns:
        if c != "geometry" and gdf[c].map(lambda v: isinstance(v, (list, dict))).any():
            gdf[c] = gdf[c].map(lambda v: json.dumps(v) if isinstance(v, (list, dict)) else v)
    salida.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(salida, driver="GPKG")
    gdf.drop(columns="geometry").to_csv(salida.with_suffix(".csv"), index=False, encoding="utf-8-sig")
    return gpd.read_file(salida)


def categoria_osm(fila):
    for clave, valores in CATEGORIA_OSM:
        v = fila.get(clave)
        if v is None or pd.isna(v):
            continue
        if isinstance(valores, str):
            return valores, f"{clave}={v}"
        if v in valores:
            return valores[v], f"{clave}={v}"
    return None, None


def osm_a_crudo(nombre, g):
    no_tag = {"element", "id", "geometry", "fecha_descarga", "overpass_url", "poligono_consulta",
              "lat", "lon", "nodes", "ways"}
    filas = []
    for _, f in g.iterrows():
        tags = {k: v for k, v in f.items() if k not in no_tag and v is not None and not pd.isna(v)}
        cat, sub = categoria_osm(tags)
        filas.append(dict(
            parroquia=nombre, id_fuente=f"osm:{f['element']}/{f['id']}", fuente="osm",
            nombre=tags.get("name"), categoria=cat, subcategoria=sub, lat=f["lat"], lon=f["lon"],
            osm_element=f["element"], osm_id=int(f["id"]),
            es_poligono=f.geometry.geom_type in ("Polygon", "MultiPolygon"),
            n_etiquetas=len(tags), fecha_fuente=f"OSM descargado {f['fecha_descarga']}",
            etiquetas=json.dumps(tags, ensure_ascii=False, default=str)))
    return pd.DataFrame(filas)


def amie(descargar):
    """AMIE 2025-2026 Inicio: Azuay, Cuenca, 11 parroquias, solo instituciones activas."""
    salida = FUENTES / "amie" / "amie_filtrado.csv"
    if salida.exists() and not descargar:
        return pd.read_csv(salida, dtype=str, encoding="utf-8-sig")
    d = pd.read_csv(AMIE_CSV, sep=";", encoding="utf-8-sig", dtype=str)
    dpas = {int(dpa): nombre for _, nombre, dpa, _ in PARROQUIAS}
    d = d[(d["Provincia"].str.upper() == "AZUAY") & (d["Cantón"].str.upper() == "CUENCA")]
    d = d[d["Cod_Parroquia"].astype(int).isin(dpas)].copy()
    # El registro administrativo de Inicio solo trae las instituciones que reportaron en el
    # período; además se exige al menos un estudiante matriculado.
    # El CSV usa punto como separador de miles ("1.335" = 1335) y " - " para el cero.
    for c in ("Total_Estudiantes", "Total_Docentes"):
        d[c] = pd.to_numeric(d[c].str.replace(".", "", regex=False).str.strip().replace("-", "0"))
    d["activa"] = d["Total_Estudiantes"] > 0
    d["parroquia"] = d["Cod_Parroquia"].astype(int).map(dpas)
    cols = ["parroquia", "AMIE", "Nombre_Institución", "Parroquia", "Cod_Parroquia",
            "Nivel Educación", "Tipo Educación", "Sostenimiento", "Área", "Jornada",
            "Total_Estudiantes", "Total_Docentes", "activa", "Año lectivo"]
    d = d[cols].sort_values(["parroquia", "AMIE"])
    d.to_csv(salida, index=False, encoding="utf-8-sig")
    return pd.read_csv(salida, dtype=str, encoding="utf-8-sig")


def msp(descargar):
    """GeoSalud, oferta actual (establecimientos en funcionamiento) del cantón Cuenca."""
    crudo = FUENTES / "msp" / "geosalud_canton_cuenca.json"
    salida = FUENTES / "msp" / "msp_filtrado.csv"
    if not crudo.exists() or descargar:
        s = requests.Session()
        s.headers["User-Agent"] = USER_AGENT
        s.get(GEOSALUD.replace("index.php", ""), timeout=60)
        base = dict(fbv_txt_establecimiento="", fbv_cmb_redatencion=-1, fbv_cmb_institucion=-1,
                    fbv_cmb_nivelatencion=-1, fbv_cmb_tipologia=-1, fbv_cmb_provincia=1,
                    fbv_cmb_canton=4, fbv_cmb_zona=-1, fbv_cmb_distrito=-1, fbv_cmb_circuito=-1)
        parr = json.loads(s.get(GEOSALUD, params=dict(accion="ObtenerParroquia", fbv_cmb_provincia=1,
                                                      fbv_cmb_canton=4), timeout=60).text)
        registros = []
        for p in parr:
            if p["id"] == "-1":
                continue
            t = s.get(GEOSALUD, params=dict(base, accion="searchAdv", fbv_cmb_parroquia=p["id"]),
                      timeout=120).text.strip()
            for x in (json.loads(t) if t else []):
                x["codparroquia"] = p.get("codparroquia")
                registros.append(x)
        crudo.parent.mkdir(parents=True, exist_ok=True)
        crudo.write_text(json.dumps(dict(fecha_consulta=date.today().isoformat(), fuente=GEOSALUD,
                                         consulta="accion=searchAdv, provincia Azuay, cantón Cuenca, "
                                                  "cada parroquia, demás filtros TODOS",
                                         registros=registros), ensure_ascii=False, indent=1),
                         encoding="utf-8")
    j = json.loads(crudo.read_text(encoding="utf-8"))
    d = pd.DataFrame(j["registros"])
    dpas = {dpa: nombre for _, nombre, dpa, _ in PARROQUIAS}
    d = d[d["codparroquia"].isin(dpas)].copy()
    d.insert(0, "parroquia", d["codparroquia"].map(dpas))
    d["fecha_consulta"] = j["fecha_consulta"]
    d.sort_values(["parroquia", "unicodigo"]).to_csv(salida, index=False, encoding="utf-8-sig")
    return pd.read_csv(salida, dtype=str, encoding="utf-8-sig")


def main():
    descargar = "--descargar" in sys.argv
    print("Límites parroquiales:")
    lim = limites(descargar)
    lim4326 = lim.to_crs(4326)
    a = amie(descargar)
    m = msp(descargar)
    print(f"AMIE: {len(a)} instituciones en las 11 parroquias ({(a.activa == 'True').sum()} activas)")
    print(f"MSP/GeoSalud: {len(m)} establecimientos en las 11 parroquias")
    resumen = []
    for carpeta, nombre, dpa, rel in PARROQUIAS:
        g = osm_crudo(carpeta, lim4326.loc[lim4326.carpeta == carpeta].geometry.iloc[0], descargar)
        o = osm_a_crudo(nombre, g)
        ae = a[(a.parroquia == nombre) & (a.activa == "True")]
        oa = pd.DataFrame(dict(
            parroquia=nombre, id_fuente="amie:" + ae["AMIE"], fuente="amie",
            nombre=ae["Nombre_Institución"], categoria="educación",
            subcategoria="AMIE " + ae["Nivel Educación"], codigo_oficial=ae["AMIE"],
            parroquia_registro=ae["Parroquia"], nivel=ae["Nivel Educación"],
            sostenimiento=ae["Sostenimiento"], estudiantes=ae["Total_Estudiantes"],
            fecha_fuente=f"AMIE {AMIE_FECHA}"))
        me = m[m.parroquia == nombre]
        om = pd.DataFrame(dict(
            parroquia=nombre, id_fuente="msp:" + me["unicodigo"], fuente="msp",
            nombre=me["uninombreoficial"], categoria="salud",
            subcategoria="MSP " + me["tipopubliconombre"], codigo_oficial=me["unicodigo"],
            parroquia_registro=me["parroquianombre"], tipo=me["tipopubliconombre"],
            nivel_atencion=me["nivelpubliconombre"], institucion=me["institucionnombre"],
            fecha_fuente="GeoSalud consultado " + me["fecha_consulta"]))
        crudo = pd.concat([o, oa, om], ignore_index=True).reindex(columns=COLUMNAS_CRUDO)
        (BASE / carpeta).mkdir(exist_ok=True)
        crudo.to_csv(BASE / carpeta / "poi_crudo.csv", index=False, encoding="utf-8-sig")
        resumen.append((nombre, len(o), len(oa), len(om)))
        print(f"  {nombre:12s} OSM {len(o):4d}  AMIE {len(oa):3d}  MSP {len(om):3d}")
    t = pd.DataFrame(resumen, columns=["parroquia", "osm", "amie", "msp"])
    print(t.sum(numeric_only=True).to_dict())


if __name__ == "__main__":
    main()
