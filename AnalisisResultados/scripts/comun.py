"""Rutas, datos y funciones comunes a la Comparación A y la Comparación B.

Las dos herramientas se evalúan en los mismos puntos: la grilla que exportó Radio Mobile para el
Escenario A (escenario_A_actual/cobertura_A.txt, 100 × 100 puntos cada ~150 m). La herramienta
ITM (herramienta_itm/scripts/cobertura_itm.py) calcula la RSRP en esos mismos puntos.

No se modifica nada de Metodologia/: de ahí solo se leen las grillas y los sectores de Radio Mobile,
la cobertura declarada, los límites de parroquia y las radiobases.
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint, box

ANALISIS = Path(__file__).resolve().parents[1]
RAIZ = ANALISIS.parent
METODOLOGIA = RAIZ / "Metodologia"
RADIOMOBILE = METODOLOGIA / "RadioMobile"
DATOS = METODOLOGIA / "pipeline" / "00_preparacion" / "datos"
PARROQUIAS = METODOLOGIA / "Topografia Periurbana" / "limites_parroquias.gpkg"
RESULTADOS = ANALISIS / "resultados"
SIMULACIONES = RESULTADOS / "simulaciones"
RES_A = RESULTADOS / "comparacion_A"
RES_B = RESULTADOS / "comparacion_B"
UTM = "EPSG:32717"

SITIOS_A = ["S1394", "S2680"]
NIVELES = ["alta", "media", "baja", "sin"]
ORDEN = {n: k for k, n in enumerate(reversed(NIVELES))}  # sin 0 … alta 3
HERRAMIENTAS = {"rm": "Radio Mobile", "itm": "Python (ITM)"}

# Escenarios: A y un B por sesión. Carpeta de Radio Mobile y nombre del archivo de cada uno.
ESCENARIOS = {
    "A": {"carpeta": RADIOMOBILE / "escenario_A_actual", "nombre": "A actual"},
    "S2": {"carpeta": RADIOMOBILE / "RM_sesion2_modelo_final_S16" / "escenario_B", "nombre": "B sesión 2"},
    "S3": {"carpeta": RADIOMOBILE / "RM_sesion3_fuera_de_bloque" / "escenario_B", "nombre": "B sesión 3"},
    "S4": {"carpeta": RADIOMOBILE / "RM_sesion4_sin_distancias" / "escenario_B", "nombre": "B sesión 4"},
}
SESIONES = ["S2", "S3", "S4"]


def unidades(esc):
    c = ESCENARIOS[esc]["carpeta"]
    return pd.read_csv(c / ("unidades_A.csv" if esc == "A" else "unidades_B.csv"))


def grilla_rm(esc):
    c = ESCENARIOS[esc]["carpeta"]
    rutas = sorted(c.glob("cobertura_A.txt" if esc == "A" else "cobertura_B*.txt"))
    assert len(rutas) == 1, f"{c}: se esperaba una grilla de Radio Mobile y hay {len(rutas)}"
    return rutas[0]


def leer_rm(ruta):
    """Grilla de Radio Mobile: lat, lon y RSRP (dBm) = umbral del receptor + Rx(dB)."""
    lineas = Path(ruta).read_text(encoding="latin-1").splitlines()
    umbral = float(lineas[0].split("\t")[2].replace("dBm", ""))
    ini = next(i for i, l in enumerate(lineas) if l.startswith("Latitud"))
    filas = [l.split("\t") for l in lineas[ini + 1:] if l.strip()]
    return pd.DataFrame({"lat": [float(f[0]) for f in filas], "lon": [float(f[1]) for f in filas],
                         "rsrp_dbm": [umbral + float(f[2]) for f in filas]})


def ruta_itm(esc):
    return SIMULACIONES / f"cobertura_{esc}_itm.csv"


def nivel(rsrp):
    rsrp = np.asarray(rsrp, dtype=float)
    n = np.select([rsrp >= -100, rsrp >= -120, rsrp >= -140], NIVELES[:3], "sin").astype(object)
    n[np.isnan(rsrp)] = None
    return n


def kappa(m):
    """Kappa de Cohen a partir de una matriz de conteos (DataFrame)."""
    v = np.asarray(m, dtype=float)
    n = v.sum()
    po = np.trace(v) / n
    pe = (v.sum(axis=1) * v.sum(axis=0)).sum() / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def matriz(filas, columnas, nombres=("fila", "columna"), categorias=NIVELES):
    return pd.crosstab(pd.Categorical(filas, categorias), pd.Categorical(columnas, categorias),
                       rownames=[nombres[0]], colnames=[nombres[1]], dropna=False)


def zona_servida(extension):
    """Celdas de Voronoi de S1394 y S2680 entre todos los sitios LTE de Claro."""
    rb = pd.read_csv(DATOS / "radiobases_lte_periurbanas.csv")
    claro = rb[rb.operadora == "claro"].drop_duplicates(["x", "y"])
    celdas = gpd.GeoDataFrame(geometry=list(voronoi_polygons(MultiPoint(list(zip(claro.x, claro.y)))).geoms),
                              crs=UTM)
    sitios = gpd.GeoDataFrame(claro[["codigo"]], geometry=gpd.points_from_xy(claro.x, claro.y), crs=UTM)
    celdas = celdas.sjoin(sitios, predicate="contains")
    return celdas[celdas.codigo.isin(SITIOS_A)].union_all().intersection(extension)


def el_valle():
    v = gpd.read_file(PARROQUIAS).to_crs(UTM)
    return v[v.parroquia == "El Valle"].union_all()


def grilla_base():
    """La grilla de A como GeoDataFrame (UTM) con el nivel declarado y las zonas de comparación.

    Devuelve también el paso de la grilla (m), calculado como en Metodologia/RadioMobile."""
    g = leer_rm(grilla_rm("A"))[["lat", "lon"]]
    p = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs="EPSG:4326").to_crs(UTM)
    declarada = gpd.read_file(DATOS / "cobertura4g_periurbanas.gpkg", layer="cobertura4g_claro").to_crs(UTM)
    p = p.sjoin(declarada[["nivel", "geometry"]], how="left", predicate="within").drop(columns="index_right")
    p = p[~p.index.duplicated()]
    p["declarado"] = p.nivel.fillna("sin")
    p = p.drop(columns="nivel")
    paso = np.sqrt(box(*p.total_bounds).area / len(p))
    extension = box(*p.total_bounds).buffer(paso / 2, join_style="mitre")
    p["el_valle"] = p.within(el_valle())
    p["zona_servida"] = p.within(zona_servida(extension))
    return p, paso


def rsrp(herramienta, esc, base):
    """RSRP sin calibrar (dBm) de una herramienta y un escenario, alineada con ``base`` (NaN si falta)."""
    if herramienta == "rm":
        g = leer_rm(grilla_rm(esc))
    else:
        g = pd.read_csv(ruta_itm(esc))
    # Se empareja por coordenadas: Radio Mobile a veces omite algún punto de la grilla.
    s = g.set_index([g.lat.round(5), g.lon.round(5)]).rsrp_dbm
    s = s[~s.index.duplicated()]
    return s.reindex(pd.MultiIndex.from_arrays([base.lat.round(5), base.lon.round(5)])).values


def calibracion():
    """Pérdida fija calibrada (dB) por herramienta, de resultados/comparacion_A/calibracion.csv."""
    t = pd.read_csv(RES_A / "calibracion.csv")
    return dict(zip(t.herramienta, t.perdida_extra_db.astype(float)))
