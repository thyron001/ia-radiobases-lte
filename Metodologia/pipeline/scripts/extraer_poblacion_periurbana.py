"""Población por barrio/comunidad de las parroquias periurbanas de Cuenca, llevada a 2022 y 2026.

Amplía el dato de población de El Valle (Tabla 4-51 del PDOT) a las 10 parroquias periurbanas
(Baños, Turi, Paccha, Nulti, Llacao, Ricaurte, Sidcay, Sinincay, Sayausí, San Joaquín) y le
agrega a las 11 la tasa de crecimiento y la proyección a 2026. Cada fila es un barrio o
comunidad con un punto (para el Voronoi de construir_dataset_prueba.py) y una población.

Fuentes (todas en Metodologia/Poblacion Periurbana/fuentes/, ver README.md de esa carpeta):
  censo/01_2022_CPV_Estructura_poblacional.xlsx   INEC, tabla 5.2: P2010 (límites 2022), P2022
  censo/Cantonal.zip                              INEC, proyecciones cantonales rev. 2024
  censo/sectores_anonimizados_2022_periurbanas.gpkg  INEC, sectores 2022 con pob_t (plan B)
  ide_cuenca/dahp_limites_comunidades_ccuenca.geojson    GAD Cuenca, polígonos de comunidades
  ide_cuenca/dgpt_limites_limite_parroquias_rurales.geojson  GAD Cuenca, límites parroquiales
  ide_cuenca/ide_jerarquia_asentamientos.geojson  GAD Cuenca, puntos de centros poblados
  osm/osm_parroquias_admin8_cuenca.json, osm/osm_ricaurte_admin9_nominatim.geojson  límites OSM
  Tablas de los PDOT: transcritas abajo en TABLAS, con documento, página y tabla.
  El Valle: Metodologia/Poblacion El Valle/poblacion_comunidades.csv y
            pipeline/datos/normalizado/poblacion_comunidades_pdot.csv (no se modifican).

Método (detalle en README.md):
  1. Población base: tabla del PDOT (oficial). Si no hay tabla por comunidad (Llacao, Sinincay,
     Paccha, Nulti, Sidcay), se reparte la población de los sectores INEC 2022 entre los
     polígonos de comunidad del GAD por proporción de área (estimado).
  2. Ajuste al Censo 2022: pob_2022 = pob_fuente × P2022 / suma_fuente (factor anotado).
  3. r = (P2022 / P2010)^(1/12) − 1 por parroquia (INEC, tabla 5.2).
  4. pob_2026 = pob_2022 × (1 + r)^4.
  5. Punto: en Ricaurte, centroide del polígono del barrio en el mapa del PDOT (Power BI); en el
     resto, centro poblado del GAD (jerarquia_asentamientos) dentro del polígono de la comunidad
     (recortado al límite OSM); si no hay, centroide ponderado por población de los sectores INEC
     dentro del polígono; sin polígono, nodo OSM. El Valle conserva sus puntos. Un punto que cae
     fuera del límite OSM de su parroquia se mueve al interior (el desplazamiento se anota).
  Los enteros se redondean por restos mayores para que cada parroquia sume su total exacto.

Salidas (Metodologia/Poblacion Periurbana/):
  <Parroquia>/poblacion_barrios.csv                      una tabla por parroquia
  consolidado/poblacion_barrios_periurbanas.csv          las 11 juntas
  consolidado/poblacion_barrios_periurbanas.gpkg         capa ``barrios`` (puntos) y
                                                         ``comunidades_gad`` (polígonos), EPSG:32717
  consolidado/crecimiento_parroquias.csv                 P2010, P2022, r, proyección INEC cantonal
  consolidado/validacion_plan_b.csv                      plan B contra las tablas oficiales
  consolidado/verificacion.csv                           sumas y punto-en-parroquia por fila

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\extraer_poblacion_periurbana.py
"""
import io
import json
import re
import unicodedata
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import voronoi_polygons
from shapely.geometry import LineString, MultiPoint, Point, shape
from shapely.ops import polygonize, unary_union

METODOLOGIA = Path(__file__).resolve().parents[2]
BASE = METODOLOGIA / "Poblacion Periurbana"
FUENTES = BASE / "fuentes"
CONSOLIDADO = BASE / "consolidado"
VALLE_PUNTOS = METODOLOGIA / "Poblacion El Valle" / "poblacion_comunidades.csv"
VALLE_PDOT = METODOLOGIA / "pipeline" / "datos" / "normalizado" / "poblacion_comunidades_pdot.csv"

CRS = "EPSG:32717"
ANIOS_INTERCENSO = 12   # 28-nov-2010 → 30-nov-2022
ANIOS_PROYECCION = 4    # 2022 → 2026

# carpeta, nombre, código DPA (INEC), nombre en OSM
PARROQUIAS = [
    ("Banos", "Baños", "010151", "Baños"),
    ("Llacao", "Llacao", "010156", "Llacao"),
    ("Nulti", "Nulti", "010158", "Nulti"),
    ("Paccha", "Paccha", "010160", "Paccha"),
    ("Ricaurte", "Ricaurte", "010162", "Ricaurte"),
    ("San_Joaquin", "San Joaquín", "010163", "San Joaquín"),
    ("Sayausi", "Sayausí", "010165", "Sayausí"),
    ("Sidcay", "Sidcay", "010166", "Sidcay"),
    ("Sinincay", "Sinincay", "010167", "Sinincay"),
    ("Turi", "Turi", "010169", "Turi"),
    ("El_Valle", "El Valle", "010170", "El Valle"),
]

# ---------------------------------------------------------------------------
# Tablas de los PDOT. Cada fila: (barrio, población, área_ha de la fuente o None,
# códigos de comunidad del GAD (2 dígitos) o None, notas). Sin código → coordenada fija (PUNTOS_FIJOS).
# ---------------------------------------------------------------------------
TABLAS = {
    "Turi": dict(
        anio=2022,
        fuente="PDOT parroquia Turi, actualización 2024 (fuentes/Turi/PDOT2024F.pdf)",
        pagina="p. 134 del PDF, Cuadro 2.2.4 'Población de las comunidades de la parroquia Turi' (INEC 2022)",
        filas=[
            ("Agua Santa", 748, 68.31, ["05"], ""),
            ("Ascención", 219, 78.69, ["03"], ""),
            ("Asunción", 667, 97.25, ["24"], ""),
            ("Bella Vista", 780, 146.26, ["01"], ""),
            ("Chaguarcorral", 131, 81.31, ["11"], ""),
            ("Corazón de Jesús", 506, 147.66, ["20"], ""),
            ("El Calvario", 920, 105.97, ["21"], ""),
            ("El Carmen del Guzho", 377, 19.11, None, "sin polígono propio en la capa del GAD"),
            ("El Cisne", 644, 182.40, ["08"], ""),
            ("El Recreo", 186, 155.99, ["14"], ""),
            ("Guariviña", 385, 50.22, ["16"], ""),
            ("Hierba Buena", 328, 88.61, ["04"], ""),
            ("La Merced", 442, 133.78, ["19"], ""),
            ("La Pradera", 30, 14.78, ["18"], ""),
            ("Patapamba", 496, 240.41, ["10"], ""),
            ("Playa la Paz", 648, 63.64, ["06"], ""),
            ("Punta Corral", 1259, 266.45, ["09"], ""),
            ("Rumiloma", 361, 107.51, ["17"], ""),
            ("Santa Anita", 307, 111.85, ["12"], ""),
            ("Tres Claveles", 163, 83.08, ["13"], ""),
            ("Trinidad", 372, 78.22, ["02"], ""),
            ("Turi Centro Parroquial", 3937, 268.39, ["07", "22", "23"],
             "polígonos GAD Turi Centro + Virgen de la Nube + San Isidro (no figuran aparte en el PDOT)"),
        ],
    ),
    "Sayausi": dict(
        anio=2022,
        fuente="PDOT Sayausí 2023-2027, Registro Oficial Edición Especial Nº 1124, 3-mar-2026 "
               "(fuentes/Sayausi/3-PUBLICACION-REGISTRO-OFICIAL-ALINEACION-PDOT-2023-2027.pdf)",
        pagina="p. 241, Tabla 80 'Número de habitantes por barrios' (INEC-CPV 2022); áreas: p. 245, Tabla 83",
        filas=[
            ("Bellavista", 976, 6092, ["09"], ""),
            ("Buenos Aires", 2260, 216.22, ["10"], ""),
            ("Corazón de Jesús", 355, 152.19, ["06"], ""),
            ("La Libertad", 612, 29.72, ["11"], ""),
            ("Llulluchas", 161, 237.74, ["13"], ""),
            ("Marianza", 454, 17879.92, ["01"], ""),
            ("Los Ramales", 235, 8.3, ["03"], ""),
            ("San Miguel de Putushí", 2239, 2896.22, ["07"], "polígono GAD 'SAN MIGUEL'"),
            ("Gulag", 392, 107.39, ["02"], ""),
            ("San Vicente", 253, 18.82, ["04"], ""),
            ("Centro Parroquial", 2415, 58.34, ["05"], ""),
        ],
    ),
    "Ricaurte": dict(
        anio=2022,
        fuente="Informe Power BI 'Mapeo de Ricaurte – Plan de Desarrollo y Ordenamiento Territorial' "
               "(TEC Azuay), enlazado como PDOT vigente en ricaurte.gob.ec; transcrito en "
               "fuentes/Ricaurte/powerbi_poblacion_barrial_ricaurte.csv",
        pagina="pág. 12 de 21 'Población barrial', visual 'Población total por barrio' (total 26 924); "
               "polígonos: pág. 2 de 21 'Mapeo de Ricaurte'",
        csv=FUENTES / "Ricaurte" / "powerbi_poblacion_barrial_ricaurte.csv",
        metodo_coord="mapa del PDOT (Power BI pág. 2): centroide del polígono del barrio",
    ),
    "Banos": dict(
        anio=2010,
        fuente="PDOT Baños 2020-2025, alineación (fuentes/Banos/PDOT_BANOS_2020_2025_Alineacion.pdf); "
               "el PDOT 2024 no trae población por comunidad (dice que los sectores 2022 no coinciden con ellas)",
        pagina="pp. 212-213 del PDF (198-199 impresas), Tabla 96 'Población por comunidades según sexo' y "
               "Tabla 97 'Densidad poblacional por comunidades' (CPV 2010)",
        filas=[
            ("Minas", 1941, 3119.24, ["12"], "polígono GAD rotulado 'GUADALUPANO' (3 121 ha = área de Minas en la Tabla 97)"),
            ("Guadalupano", 700, 71.65, ["11"], "polígono GAD 'CABECERA PARROQU...' (65 ha), emparejado por área"),
            ("Nero", 1544, 20380.92, ["02"], ""),
            ("Huizhil", 3217, 486.51, ["04"], ""),
            ("Misicata", 2577, 124.70, ["03", "07"], "polígonos GAD Misicata + Misicata Centro"),
            ("La Unión", 849, 65.69, ["09", "10"], "polígonos GAD Unión Alta + Unión Baja"),
            ("Zhucay", 80, 50.48, ["08"], ""),
            ("Baños Centro", 3603, 133.01, ["01"], "el texto del PDOT dice 4 303, la tabla 3 603 (la tabla suma 16 851)"),
            ("Narancay", 1440, 160.15, ["05"], ""),
            ("Ucholoma", 900, 551.97, ["06"], "polígono GAD 'UCHUGLOMA'"),
        ],
    ),
    "San_Joaquin": dict(
        anio=2010,
        fuente="PDOT San Joaquín 2019-2023 (fuentes/San_Joaquin/PDOT-SAN-JOAQUIN.pdf)",
        pagina="p. 118, Tabla 21 'Población por comunidades' (INEC 2010) y p. 153, Tabla 36 "
               "'Población y superficie por comunidad' (REDATAM-INEC 2010)",
        filas=[
            ("Balzay Alto", 447, 44.82, ["11"], ""),
            ("Balzay Bajo", 585, 22.45, ["12"], ""),
            ("Barabón Chico Alto", 293, 16.22, ["18"], ""),
            ("Barabón Chico Bajo", 526, 53.35, ["23"], ""),
            ("Cañaro", 249, 399.22, ["07"], ""),
            ("Centro Parroquial", 728, 98.17, ["17"], ""),
            ("Chacarrumi", 170, 19.59, ["20"], ""),
            ("Chugchuguzo", 103, 55.01, ["04"], ""),
            ("Cristo del Consuelo", 138, 1.69, ["14"], ""),
            ("Cruz Verde", 463, 23.89, ["15"], ""),
            ("Florida", 261, 5.74, ["22"], ""),
            ("Francisco Xavier", 455, 12.98, ["19"], ""),
            ("Juan Pablo", 285, 20.96, ["13"], ""),
            ("La Inmaculada", 305, 479.93, ["05"], ""),
            ("Las Palmeras", 431, 23.09, ["16"], ""),
            ("Liguiña", 265, 841.49, ["03"], ""),
            ("Medio Ejido", 261, 15.35, ["21"], ""),
            ("Pinchizana Alto", 142, 448.91, ["09"], ""),
            ("Pinchizana Bajo", 206, 27.59, ["08"], ""),
            ("San José", 395, 406.04, ["06"], ""),
            ("Santa Teresita", 510, 183.95, ["24"], ""),
            ("Soldados", 257, 8311.86, ["01"], ""),
            ("Sustag", 166, 6072.93, ["02"], ""),
            ("Turupamba", 174, 1128.10, ["10"], ""),
        ],
    ),
}

# Plan B: parroquias sin tabla por comunidad en su PDOT.
PLAN_B = {
    "Llacao": "PDOT Llacao 2023-2027 (fuentes/Llacao/PDOT-Llacao_merged.pdf): solo totales parroquiales y "
              "densidad por sector censal (Mapa 30, p. 340), sin población por comunidad",
    "Sinincay": "PDOT Sinincay 2023-2027 (fuentes/Sinincay/PDOT-FINAL-IMPRESION.pdf): solo rangos de población "
                "por asentamiento (pp. 148-150, Mapa 37), sin cifras",
    "Paccha": "No se encontró PDOT publicado (paccha.gob.ec no lo tiene; búsqueda web sin resultado)",
    "Nulti": "No se encontró PDOT publicado (el GAD no tiene sitio web; búsqueda web sin resultado)",
    "Sidcay": "No se encontró PDOT descargable (solo una copia 2020 en Scribd, no oficial; el GAD no tiene sitio web)",
}

# Barrios sin polígono del GAD: (lat, lon, método)
PUNTOS_FIJOS = {
    ("Turi", "El Carmen del Guzho"): (-2.92535, -79.03655, "OSM nodo place=hamlet 'Carmen de Guzho'"),
}
MARGEN_LIMITE_M = 20  # al mover un punto al interior del límite OSM

# La capa de comunidades del GAD trunca ``nombre`` a 16 caracteres; nombres completos según el
# centro poblado del GAD (jerarquia_asentamientos) o el PDOT de la parroquia.
NOMBRES_COMPLETOS = {
    "CENTRO PARROQUIA": "Centro Parroquial",
    "SAN MIGUEL DE BA": "San Miguel de Baguanchi",
    "PLAYA DEL ROSARI": "Playa del Rosario",
    "EL BALCÓN DEL GU": "El Balcón del Guabo",
    "ALTOS DEL MACHAN": "Altos de Machángara",
    "JESUS DEL GRAN P": "Jesús del Gran Poder",
    "ALISOS - LA DOLO": "Alisos - La Dolorosa",
    "SAN LUIS DE LAS": "San Luis de las Lajas",
    "PLAYAS DEL CARME": "Playas del Carmen",
    "SAN JOSE DEL CAR": "San José del Carmen",
    "MARIA AUXILIADOR": "María Auxiliadora",
    "NUEVOS HORIZONTE": "Nuevos Horizontes",
}


def filas_csv_ricaurte(T):
    t = pd.read_csv(T["csv"], comment="#", encoding="utf-8-sig")
    return [(r.barrio.title(), int(r.total_barrial), round(r.area_m2_mapa / 1e4, 2),
             (r.centroide_lat, r.centroide_lon), "") for r in t.itertuples()]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def restos_mayores(valores, total):
    """Redondea a enteros que suman exactamente ``total`` (método de restos mayores)."""
    v = np.asarray(valores, dtype=float)
    base = np.floor(v).astype(int)
    falta = int(round(total)) - base.sum()
    orden = np.argsort(-(v - base))
    base[orden[:falta]] += 1
    return base


def osm_poligonos():
    """Límites parroquiales de OSM (admin_level=8; Ricaurte es admin_level=9) en EPSG:32717."""
    d = json.loads((FUENTES / "osm" / "osm_parroquias_admin8_cuenca.json").read_text(encoding="utf-8"))
    filas = []
    for rel in d["elements"]:
        lineas = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
                  for m in rel["members"] if m["type"] == "way" and m.get("role") == "outer"]
        geom = unary_union(list(polygonize(unary_union(lineas))))
        filas.append({"nombre": rel["tags"]["name"], "osm_id": rel["id"], "geometry": geom})
    ric = json.loads((FUENTES / "osm" / "osm_ricaurte_admin9_nominatim.geojson").read_text(encoding="utf-8"))
    filas.append({"nombre": "Ricaurte", "osm_id": 3842916, "geometry": shape(ric["features"][0]["geometry"])})
    return gpd.GeoDataFrame(filas, crs="EPSG:4326").to_crs(CRS)


def crecimiento():
    """P2010 (a límites 2022), P2022 y tasa INEC de la tabla 5.2; tasa geométrica propia."""
    t = pd.read_excel(FUENTES / "censo" / "01_2022_CPV_Estructura_poblacional.xlsx", sheet_name="5.2",
                      header=None)
    t = t[(t[1] == "Azuay") & (t[2] == "Cuenca")].iloc[:, 3:7]
    t.columns = ["nom", "P2010", "P2022", "tasa_inec"]
    t["clave"] = t.nom.map(norm).replace({"valle": "el valle"})
    filas = []
    for carpeta, nombre, dpa, _ in PARROQUIAS:
        r = t[t.clave == norm(nombre)].iloc[0]
        p10, p22 = int(r.P2010), int(r.P2022)
        tasa = (p22 / p10) ** (1 / ANIOS_INTERCENSO) - 1
        filas.append(dict(parroquia=nombre, carpeta=carpeta, dpa=dpa, P2010=p10, P2022=p22,
                          tasa_crec_anual=tasa, tasa_inec_tabla52_pct=float(r.tasa_inec),
                          P2026_proyectada=round(p22 * (1 + tasa) ** ANIOS_PROYECCION)))
    df = pd.DataFrame(filas)
    # Proyección cantonal INEC (rev. 2024, base censo 2022, al 30 de junio); no hay nivel parroquial.
    with zipfile.ZipFile(FUENTES / "censo" / "Cantonal.zip") as z:
        x = pd.read_excel(io.BytesIO(z.read("Total_cantonal_2010-2035.xlsx")), sheet_name="Azuay", header=None)
    fila = x[x[1].astype(str).str.strip() == "Cuenca"].iloc[0]
    anios = {2010 + i: float(fila[2 + i]) for i in range(26)}
    df["inec_proy_canton_cuenca_2022"] = anios[2022]
    df["inec_proy_canton_cuenca_2026"] = anios[2026]
    df["inec_proy_canton_tasa_2022_2026"] = (anios[2026] / anios[2022]) ** (1 / 4) - 1
    df["fuente"] = ("INEC CPV 2022, Estructura poblacional, tabla 5.2 (P2010 recalculada a límites 2022); "
                    "proyección: INEC Estimaciones y Proyecciones rev. 2024, Total_cantonal_2010-2035.xlsx")
    return df


# ---------------------------------------------------------------------------
# Geometría
# ---------------------------------------------------------------------------
def comunidades_gad():
    c = gpd.read_file(FUENTES / "ide_cuenca" / "dahp_limites_comunidades_ccuenca.geojson").to_crs(CRS)
    c["dpa"] = c.catastral.str[:6]
    c["cod"] = c.catastral.str[6:8]
    c = c.dissolve(by=["dpa", "cod"], aggfunc={"nombre": "first"}).reset_index()
    c["area_ha_gad"] = (c.area / 1e4).round(2)
    return c


def reparto_sectores(sect, poligonos):
    """Población de los sectores repartida entre ``poligonos`` por proporción de área.

    Los sectores que no tocan ningún polígono van al polígono más cercano, y la parte de un
    sector que cae fuera de todos se reparte entre los que sí toca, así no se pierde población.
    """
    s = sect[["sec_anm", "pob_t", "geometry"]].copy()
    p = poligonos[["clave", "geometry"]]
    inter = gpd.overlay(s, p, how="intersection", keep_geom_type=True)
    inter["a"] = inter.area
    inter["peso"] = inter.a / inter.groupby("sec_anm").a.transform("sum")
    inter["pob"] = inter.pob_t * inter.peso
    sueltos = s[~s.sec_anm.isin(inter.sec_anm)]
    if len(sueltos):
        cerca = gpd.sjoin_nearest(sueltos, p, how="left").drop_duplicates("sec_anm")
        inter = pd.concat([inter, cerca.assign(pob=cerca.pob_t)[["clave", "pob"]]])
    return inter.groupby("clave").pob.sum().reindex(p.clave).fillna(0.0)


def punto_comunidad(region, sect, centros):
    """Punto de la comunidad dentro de ``region`` (y su método)."""
    dentro = centros[centros.within(region)]
    if len(dentro):
        c = dentro.sort_values("poblacion", ascending=False).iloc[0]
        nombre = re.sub(r"^NULL", "", str(c.dpa_desloc)).strip()
        return c.geometry, f"centro poblado GAD Cuenca (jerarquia_asentamientos: {nombre})"
    piezas = sect[["pob_t", "geometry"]].copy()
    piezas["geometry"] = piezas.intersection(region)
    piezas = piezas[~piezas.is_empty & (piezas.area > 0)]
    if len(piezas):
        piezas["w"] = piezas.pob_t * piezas.area / sect.loc[piezas.index].area
        if piezas.w.sum() > 0:
            cx = (piezas.centroid.x * piezas.w).sum() / piezas.w.sum()
            cy = (piezas.centroid.y * piezas.w).sum() / piezas.w.sum()
            pt = Point(cx, cy)
            if pt.within(region):
                return pt, "centroide del polígono GAD ponderado por población de sectores INEC 2022"
            mayor = piezas.loc[piezas.w.idxmax(), "geometry"]
            return mayor.representative_point(), "punto interior del sector INEC 2022 más poblado del polígono GAD"
    return region.representative_point(), "punto interior del polígono de comunidad GAD"


def unidades_plan_b(c_par, centros, limite):
    """Polígonos de comunidad del GAD (recortados al límite OSM) que reciben población en el plan B.

    El polígono de código 00 (área comunal/urbana sin comunidad asignada; en Sinincay ocupa la
    mitad de la parroquia) se divide en celdas de Voronoi de los centros poblados del GAD que caen
    dentro, para no concentrar miles de habitantes en un solo punto.
    """
    filas = []
    for r in c_par.sort_values("cod").itertuples():
        geom = r.geometry.intersection(limite)
        geom = geom if geom.area > 0.05 * r.geometry.area else r.geometry
        nombre_capa = r.nombre.strip()
        nota = f"polígono GAD {r.dpa}{r.cod} '{nombre_capa}'"
        adentro = centros[centros.within(geom)].sort_values("poblacion", ascending=False)
        if r.cod == "00" and len(adentro) >= 2:
            celdas = voronoi_polygons(MultiPoint(list(adentro.geometry)), extend_to=geom)
            for k, c in enumerate(adentro.itertuples(), 1):
                celda = next(g for g in celdas.geoms if g.contains(c.geometry)).intersection(geom)
                filas.append(dict(clave=f"{r.cod}-{k}", nombre=c.comunidade.strip(), geometry=celda,
                                  centro=c.geometry, nombre_centro=c.dpa_desloc.strip(),
                                  nota=f"{nota} dividido en celdas de Voronoi de sus centros poblados"))
            continue
        nombre = NOMBRES_COMPLETOS.get(nombre_capa, nombre_capa.title())
        if nombre_capa in NOMBRES_COMPLETOS:
            nota += " (la capa trunca el nombre a 16 caracteres)"
        filas.append(dict(clave=r.cod, nombre=nombre, geometry=geom, centro=None, nombre_centro=None, nota=nota))
    return gpd.GeoDataFrame(filas, geometry="geometry", crs=CRS)


def dentro_de(pt, metodo, limite):
    """Si el punto cae fuera del límite OSM de su parroquia, lo mueve al punto interior más cercano."""
    if limite.contains(pt):
        return pt, metodo
    interior = limite.buffer(-MARGEN_LIMITE_M)
    nuevo = interior.exterior.interpolate(interior.exterior.project(pt)) if interior.geom_type == "Polygon" \
        else min((g.exterior.interpolate(g.exterior.project(pt)) for g in interior.geoms), key=pt.distance)
    return nuevo, f"{metodo}; desplazado {pt.distance(nuevo):.0f} m al interior del límite OSM"


# ---------------------------------------------------------------------------
def main():
    crec = crecimiento()
    com = comunidades_gad()
    osm = osm_poligonos()
    sect = gpd.read_file(FUENTES / "censo" / "sectores_anonimizados_2022_periurbanas.gpkg").to_crs(CRS)
    centros = gpd.read_file(FUENTES / "ide_cuenca" / "ide_jerarquia_asentamientos.geojson").to_crs(CRS)
    centros = centros.explode(index_parts=False)

    filas, validacion = [], []
    for carpeta, nombre, dpa, nombre_osm in PARROQUIAS:
        cr = crec[crec.carpeta == carpeta].iloc[0]
        p22, tasa = int(cr.P2022), float(cr.tasa_crec_anual)
        lim_osm = osm[osm.nombre == nombre_osm].geometry.union_all()
        c_par = com[com.dpa == dpa].copy()
        c_par["clave"] = c_par.cod
        s_par = sect[sect.parroquia == dpa]
        assert s_par.pob_t.sum() == p22, (nombre, s_par.pob_t.sum(), p22)
        est = reparto_sectores(s_par, c_par)   # plan B para todas (validación)

        def region_de(codigos):
            geom = c_par[c_par.cod.isin(codigos)].geometry.union_all()
            recorte = geom.intersection(lim_osm)
            return recorte if recorte.area > 0.05 * geom.area else geom

        if carpeta == "El_Valle":
            pts = pd.read_csv(VALLE_PUNTOS, encoding="utf-8-sig")
            pdot = pd.read_csv(VALLE_PDOT, encoding="utf-8-sig")
            t = pdot.merge(pts[["N", "Latitud", "Longitud"]], on="N", suffixes=("_x", ""))
            base = pd.DataFrame(dict(
                N=t.N, barrio=t.Nombre, lat=t.Latitud, lon=t.Longitud,
                metodo_coord="existente: Metodologia/Poblacion El Valle/poblacion_comunidades.csv",
                area_ha=t.area_ha, poblacion_fuente=t.poblacion, anio_fuente=2010,
                fuente="PDOT El Valle 2019-2022 (Metodologia/Poblacion El Valle/PDOT-EL-Valle_completo.pdf)",
                pagina_tabla="pp. 191-192 del PDF, Tabla 4-51 'Densidad y peso poblacional por comunidades' (CNPV 2010)",
                notas=""))
        elif carpeta in TABLAS:
            T = TABLAS[carpeta]
            reg = []
            for i, (barrio, pob, area, codigos, nota) in enumerate(T.get("filas") or filas_csv_ricaurte(T), 1):
                if isinstance(codigos, tuple):          # coordenada tomada del mapa del PDOT
                    pt = gpd.GeoSeries([Point(codigos[1], codigos[0])], crs="EPSG:4326").to_crs(CRS).iloc[0]
                    pt, metodo = dentro_de(pt, T["metodo_coord"], lim_osm)
                    reg.append(dict(N=i, barrio=barrio, geometry=pt, metodo_coord=metodo, area_ha=area,
                                    poblacion_fuente=pob, notas=nota))
                    continue
                if codigos is None:
                    lat, lon, metodo = PUNTOS_FIJOS.get((carpeta, barrio), (None, None, None))
                    if lat is None:
                        reg.append(dict(N=i, barrio=barrio, geometry=None, metodo_coord=None, area_ha=area,
                                        poblacion_fuente=pob, notas=nota))
                        continue
                    pt = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs(CRS).iloc[0]
                    pt, metodo = dentro_de(pt, metodo, lim_osm)
                    reg.append(dict(N=i, barrio=barrio, geometry=pt, metodo_coord=metodo, area_ha=area,
                                    poblacion_fuente=pob, notas=nota))
                    continue
                region = region_de(codigos)
                pt, metodo = dentro_de(*punto_comunidad(region, s_par, centros), lim_osm)
                area_gad = c_par[c_par.cod.isin(codigos)].area_ha_gad.sum()
                cods = "+".join(f"{dpa}{c}" for c in codigos)
                nota = "; ".join(x for x in [f"polígono GAD {cods}", nota] if x)
                reg.append(dict(N=i, barrio=barrio, geometry=pt, metodo_coord=metodo,
                                area_ha=area if area is not None else round(area_gad, 2),
                                poblacion_fuente=pob, notas=nota))
                validacion.append(dict(parroquia=nombre, barrio=barrio, poblacion_fuente=pob,
                                       anio_fuente=T["anio"], plan_b_2022=round(est[codigos].sum(), 1)))
            base = gpd.GeoDataFrame(reg, geometry="geometry", crs=CRS)
            base = base.assign(anio_fuente=T["anio"], fuente=T["fuente"], pagina_tabla=T["pagina"])
        else:
            uni = unidades_plan_b(c_par, centros, lim_osm)
            est_u = reparto_sectores(s_par, uni)
            reg = []
            for i, r in enumerate(uni.itertuples(), 1):
                if r.centro is not None:
                    pt, metodo = dentro_de(r.centro, "centro poblado GAD Cuenca (jerarquia_asentamientos: "
                                                     f"{r.nombre_centro}); celda de Voronoi", lim_osm)
                else:
                    pt, metodo = dentro_de(*punto_comunidad(r.geometry, s_par, centros), lim_osm)
                reg.append(dict(N=i, barrio=r.nombre, geometry=pt, metodo_coord=metodo,
                                area_ha=round(r.geometry.area / 1e4, 2), poblacion_fuente=round(est_u[r.clave], 1),
                                notas=r.nota))
            base = gpd.GeoDataFrame(reg, geometry="geometry", crs=CRS).assign(
                anio_fuente=2022,
                fuente="INEC sectores anonimizados 2022 (pob_t) repartidos por área entre polígonos de comunidad "
                       "del GAD Cuenca. " + PLAN_B[carpeta],
                pagina_tabla="fuentes/censo/sectores_anonimizados_2022_periurbanas.gpkg × "
                             "fuentes/ide_cuenca/dahp_limites_comunidades_ccuenca.geojson")

        if carpeta != "El_Valle":
            ll = base.to_crs("EPSG:4326")
            base["lat"] = [g.y if g is not None else None for g in ll.geometry]
            base["lon"] = [g.x if g is not None else None for g in ll.geometry]
            base = pd.DataFrame(base.drop(columns="geometry"))

        suma = base.poblacion_fuente.sum()
        factor = p22 / suma
        base["factor_ajuste_2022"] = round(factor, 6)
        base["poblacion_2022"] = restos_mayores(base.poblacion_fuente * factor, p22)
        base["tasa_crec_anual"] = round(tasa, 6)
        p26 = round(p22 * (1 + tasa) ** ANIOS_PROYECCION)
        base["poblacion_2026"] = restos_mayores(base.poblacion_2022 * (1 + tasa) ** ANIOS_PROYECCION, p26)
        if carpeta in PLAN_B:
            base["tipo_dato"] = "estimado"
        else:
            base["tipo_dato"] = "oficial" if abs(factor - 1) < 1e-9 else "ajustado"
        base.insert(0, "parroquia", nombre)
        filas.append(base)

    cols = ["parroquia", "N", "barrio", "lat", "lon", "metodo_coord", "area_ha", "poblacion_fuente",
            "anio_fuente", "fuente", "pagina_tabla", "factor_ajuste_2022", "poblacion_2022",
            "tasa_crec_anual", "poblacion_2026", "tipo_dato", "notas"]
    todo = pd.concat(filas, ignore_index=True)[cols]
    todo["lat"] = todo.lat.astype(float).round(6)
    todo["lon"] = todo.lon.astype(float).round(6)

    # Verificación: punto dentro de su parroquia (OSM y GAD) y sumas contra el censo.
    lim_gad = gpd.read_file(FUENTES / "ide_cuenca" / "dgpt_limites_limite_parroquias_rurales.geojson").to_crs(CRS)
    pts = gpd.GeoDataFrame(todo, geometry=gpd.points_from_xy(todo.lon, todo.lat), crs="EPSG:4326").to_crs(CRS)
    ver = []
    for carpeta, nombre, dpa, nombre_osm in PARROQUIAS:
        g_osm = osm[osm.nombre == nombre_osm].geometry.union_all()
        g_gad = lim_gad[lim_gad.dpa_parroq == dpa].geometry.union_all() if dpa != "010158" else \
            lim_gad[lim_gad.dpa_despar == "NULTI"].geometry.union_all()
        sub = pts[pts.parroquia == nombre]
        for r in sub.itertuples():
            ok = r.geometry is not None and not r.geometry.is_empty
            ver.append(dict(parroquia=nombre, N=r.N, barrio=r.barrio,
                            dentro_osm=bool(ok and g_osm.contains(r.geometry)),
                            dentro_gad=bool(ok and g_gad.contains(r.geometry)),
                            dist_osm_m=round(g_osm.boundary.distance(r.geometry), 1) if ok else None))
    ver = pd.DataFrame(ver)

    CONSOLIDADO.mkdir(parents=True, exist_ok=True)
    for carpeta, nombre, _, _ in PARROQUIAS:
        (BASE / carpeta).mkdir(exist_ok=True)
        todo[todo.parroquia == nombre].to_csv(BASE / carpeta / "poblacion_barrios.csv", index=False,
                                              encoding="utf-8-sig")
    todo.to_csv(CONSOLIDADO / "poblacion_barrios_periurbanas.csv", index=False, encoding="utf-8-sig")
    gpkg = CONSOLIDADO / "poblacion_barrios_periurbanas.gpkg"
    gpkg.unlink(missing_ok=True)
    pts.to_file(gpkg, layer="barrios", driver="GPKG")
    dpas = [p[2] for p in PARROQUIAS]
    com[com.dpa.isin(dpas)].to_file(gpkg, layer="comunidades_gad", driver="GPKG")
    crec.drop(columns="carpeta").to_csv(CONSOLIDADO / "crecimiento_parroquias.csv", index=False,
                                        encoding="utf-8-sig")
    val = pd.DataFrame(validacion)
    val.to_csv(CONSOLIDADO / "validacion_plan_b.csv", index=False, encoding="utf-8-sig")
    ver.to_csv(CONSOLIDADO / "verificacion.csv", index=False, encoding="utf-8-sig")

    # Resumen en consola
    res = todo.groupby("parroquia", sort=False).agg(
        barrios=("N", "size"), tipo=("tipo_dato", "first"), anio=("anio_fuente", "first"),
        factor=("factor_ajuste_2022", "first"), suma_2022=("poblacion_2022", "sum"),
        suma_2026=("poblacion_2026", "sum"), sin_coord=("lat", lambda s: s.isna().sum()))
    res = res.join(crec.set_index("parroquia")[["P2010", "P2022", "tasa_crec_anual"]])
    res["dif_censo_pct"] = (100 * (res.suma_2022 / res.P2022 - 1)).round(3)
    res = res.join(ver.groupby("parroquia")[["dentro_osm", "dentro_gad"]].sum())
    print(res.to_string())
    malos = ver[~ver.dentro_osm]
    print(f"\nPuntos fuera de su parroquia OSM: {len(malos)}")
    if len(malos):
        print(malos.to_string(index=False))


if __name__ == "__main__":
    main()
