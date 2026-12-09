"""Rutas, datos y funciones propias del análisis de Claro a 850 MHz en El Valle (Radio Mobile y Python con ITM).

Se usa 850 MHz porque es la única banda (junto con AWS) que tienen los tres sitios de Claro en la parroquia (S1394
VALLEAZUAY, S2680 ELAGUACATE y S3825 ELVALLE).

La grilla, los escenarios, las métricas, la calibración y la herramienta ITM son comunes a las tres operadoras: están en
Analisis_de_Resultados/scripts/comun.py y herramienta_itm/. Aquí solo está lo propio de Claro: rutas, banda, sitios,
cobertura declarada y la lectura de las dos herramientas. Los nombres comunes se importan aquí para que los scripts de
Claro los tomen de un solo lugar.
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no dejar __pycache__ en las carpetas comunes
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from shapely import voronoi_polygons  # noqa: E402
from shapely.geometry import MultiPoint, box  # noqa: E402

CLARO = Path(__file__).resolve().parents[1]
ANALISIS = CLARO.parents[1]
sys.path += [str(ANALISIS / "scripts"), str(ANALISIS / "herramienta_itm" / "scripts")]
from comun import (CONFIG_ITM, DATOS, ERRORES_DB, ESCENARIOS, METODOLOGIA, METRICAS_A, NIVELES, ORDEN,  # noqa: E402,F401
                   PARROQUIAS, PERDIDAS, REPETICIONES, SESIONES, UTM, alinear, bloques, calibrar, campo, codigo,
                   codigo_declarado, confusion, el_valle, grilla, grupos, kappa, leer_rm, matriz, metricas, nivel,
                   perdida_cv, posicion, redondear, remuestreo)

RADIOMOBILE = CLARO / "radiomobile"
RESULTADOS = CLARO / "resultados"
RES_RED = RESULTADOS / "red"
SIMULACIONES = RESULTADOS / "simulaciones"
RES_A = RESULTADOS / "comparacion_A"
RES_B = RESULTADOS / "comparacion_B"
RES_E = RESULTADOS / "estabilidad"
RES_C = RESULTADOS / "red_completa"

# Para probar los scripts sin las coberturas de Radio Mobile: una carpeta con cobertura_<esc>.txt de prueba.
RM_PRUEBA = os.environ.get("CLARO_RM_PRUEBA")

BANDA_MHZ = 850
F_MIN_MHZ, F_MAX_MHZ = 869.0, 894.0  # banda 5, enlace de bajada
F_MHZ = (F_MIN_MHZ + F_MAX_MHZ) / 2
SITIOS_A = ["S1394", "S2680", "S3825"]
NOMBRES_SITIOS = {"S1394": "VALLEAZUAY", "S2680": "ELAGUACATE", "S3825": "ELVALLE"}
HERRAMIENTAS = {"rm": "Radio Mobile", "itm": "Python (ITM)"}
# Nombre de cada escenario en radiomobile/: la carpeta es escenario_<nombre> y la cobertura que se exporta,
# cobertura_<nombre>.txt.
NOMBRE_RM = {"A": "A", "S2": "B_sesion2", "S3": "B_sesion3", "S4": "B_sesion4", "S5": "B_sesion5"}


def carpeta_rm(esc):
    return RADIOMOBILE / f"escenario_{NOMBRE_RM[esc]}"


def ruta_unidades(esc):
    return carpeta_rm(esc) / ("unidades_A.csv" if esc == "A" else "unidades_B.csv")


def unidades(esc):
    return pd.read_csv(ruta_unidades(esc))


def grilla_rm(esc):
    """La cobertura exportada por Radio Mobile (.txt) de un escenario."""
    nombre = f"cobertura_{NOMBRE_RM[esc]}.txt"
    return Path(RM_PRUEBA) / nombre if RM_PRUEBA else carpeta_rm(esc) / nombre


def hay_radio_mobile():
    return all(grilla_rm(e).exists() for e in ESCENARIOS)


def ruta_itm(esc, config):
    return SIMULACIONES / f"itm_{config}" / f"cobertura_{esc}.csv"


def ruta_matriz_itm(esc, config):
    """RSRP de cada sector (sectores × puntos), para degradar los mapas en estabilidad_claro.py."""
    return SIMULACIONES / f"itm_{config}" / f"sectores_{esc}.npz"


def sitios_claro():
    """Sitios LTE de Claro (código y coordenadas UTM) del catastro del pipeline."""
    rb = pd.read_csv(DATOS / "radiobases_lte_periurbanas.csv")
    return rb[rb.operadora == "claro"].drop_duplicates(["x", "y"])


def zona_tres_sitios(extension):
    """Celdas de Voronoi de S1394, S2680 y S3825 entre todos los sitios LTE de Claro (solo informativa)."""
    claro = sitios_claro()
    celdas = gpd.GeoDataFrame(geometry=list(voronoi_polygons(MultiPoint(list(zip(claro.x, claro.y)))).geoms),
                              crs=UTM)
    sitios = gpd.GeoDataFrame(claro[["codigo"]], geometry=gpd.points_from_xy(claro.x, claro.y), crs=UTM)
    celdas = celdas.sjoin(sitios, predicate="contains")
    return celdas[celdas.codigo.isin(SITIOS_A)].union_all().intersection(extension)


def grilla_base():
    """La grilla como GeoDataFrame (UTM) con el nivel declarado y las zonas. Devuelve también el paso (m).

    Zonas:
        el_valle      la parroquia: aquí se calibra, se decide y se mide la mejora de los Escenarios B
        toda          toda la grilla (15 km × 15 km), como referencia
        tres_sitios   la parte de la grilla más cercana a S1394, S2680 o S3825 que a cualquier otro sitio LTE
                      de Claro (Voronoi); solo para describir qué tanto de El Valle sirven los tres sitios
    """
    g = grilla()[["lat", "lon"]]
    p = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs="EPSG:4326").to_crs(UTM)
    declarada = gpd.read_file(DATOS / "cobertura4g_periurbanas.gpkg", layer="cobertura4g_claro").to_crs(UTM)
    p = p.sjoin(declarada[["nivel", "geometry"]], how="left", predicate="within").drop(columns="index_right")
    p = p[~p.index.duplicated()]
    p["declarado"] = p.nivel.fillna("sin")
    p = p.drop(columns="nivel")
    paso = np.sqrt(box(*p.total_bounds).area / len(p))
    extension = box(*p.total_bounds).buffer(paso / 2, join_style="mitre")
    p["el_valle"] = p.within(el_valle())
    p["toda"] = True
    p["tres_sitios"] = p.within(zona_tres_sitios(extension))
    return p, paso


def rsrp(herramienta, esc, base, config=None):
    """RSRP sin calibrar (dBm) de una herramienta y un escenario, alineada con ``base`` (NaN si falta).

    Para ITM, ``config`` es una clave de CONFIG_ITM; sin ella se usa la elegida."""
    if herramienta == "rm":
        g = leer_rm(grilla_rm(esc))
    else:
        g = pd.read_csv(ruta_itm(esc, config or config_elegida()))
    # Se empareja por coordenadas: Radio Mobile a veces omite algún punto de la grilla.
    return alinear(g, base)


def config_elegida():
    """Configuración de ITM elegida (resultados/comparacion_A/configuraciones_itm.csv)."""
    t = pd.read_csv(RES_A / "configuraciones_itm.csv")
    return t.loc[t.elegida, "configuracion"].iloc[0]


def calibracion():
    """Pérdida fija calibrada (dB) por herramienta, de resultados/comparacion_A/calibracion.csv."""
    t = pd.read_csv(RES_A / "calibracion.csv")
    return dict(zip(t.herramienta, t.perdida_extra_db.astype(float)))
