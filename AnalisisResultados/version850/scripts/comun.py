"""Rutas, datos y funciones comunes a todo el análisis a 850 MHz.

El análisis compara la cobertura LTE de Claro en El Valle calculada con Radio Mobile y con la herramienta en
Python (ITM), a 850 MHz: la única banda (junto con AWS) que tienen los tres sitios de Claro en la parroquia
(S1394 VALLEAZUAY, S2680 ELAGUACATE y S3825 ELVALLE).

Todas las herramientas y escenarios se evalúan en los mismos puntos: la grilla de Radio Mobile (100 × 100 puntos
cada ~150 m sobre el mapa de 15 km de El Valle), guardada en resultados/grilla.csv.

De Metodologia/ solo se leen datos (formularios de CONECEL, sitios recomendados, cobertura declarada, límites de
parroquia, relieve y la plantilla .net de Radio Mobile); no se modifica nada.
"""
import os
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint, box

V850 = Path(__file__).resolve().parents[1]
ANALISIS = V850.parent
RAIZ = ANALISIS.parent
METODOLOGIA = RAIZ / "Metodologia"
DATOS = METODOLOGIA / "pipeline" / "00_preparacion" / "datos"
PARROQUIAS = METODOLOGIA / "Topografia Periurbana" / "limites_parroquias.gpkg"
RADIOMOBILE = V850 / "radiomobile"
RESULTADOS = V850 / "resultados"
RES_RED = RESULTADOS / "red"
SIMULACIONES = RESULTADOS / "simulaciones"
RES_A = RESULTADOS / "comparacion_A"
RES_B = RESULTADOS / "comparacion_B"
RES_E = RESULTADOS / "estabilidad"
RES_C = RESULTADOS / "red_completa"
GRILLA = RESULTADOS / "grilla.csv"
UTM = "EPSG:32717"

# Para probar los scripts sin las coberturas de Radio Mobile: una carpeta con cobertura_<esc>.txt de prueba.
RM_PRUEBA = os.environ.get("V850_RM_PRUEBA")

BANDA_MHZ = 850
F_MIN_MHZ, F_MAX_MHZ = 869.0, 894.0  # banda 5, enlace de bajada
F_MHZ = (F_MIN_MHZ + F_MAX_MHZ) / 2
SITIOS_A = ["S1394", "S2680", "S3825"]
NOMBRES_SITIOS = {"S1394": "VALLEAZUAY", "S2680": "ELAGUACATE", "S3825": "ELVALLE"}
NIVELES = ["alta", "media", "baja", "sin"]
ORDEN = {n: k for k, n in enumerate(reversed(NIVELES))}  # sin 0 … alta 3
HERRAMIENTAS = {"rm": "Radio Mobile", "itm": "Python (ITM)"}

# Escenarios: A y un B por sesión. Carpeta de Radio Mobile y nombre de la cobertura que se exporta.
ESCENARIOS = {
    "A": {"carpeta": "escenario_A", "cobertura": "cobertura_A", "nombre": "A actual",
          "sesion": None},
    "S2": {"carpeta": "escenario_B_sesion2", "cobertura": "cobertura_B_sesion2", "nombre": "B sesión 2",
           "sesion": "sesion_2_modelo_final_S16"},
    "S3": {"carpeta": "escenario_B_sesion3", "cobertura": "cobertura_B_sesion3", "nombre": "B sesión 3",
           "sesion": "sesion_3_fuera_de_bloque"},
    "S4": {"carpeta": "escenario_B_sesion4", "cobertura": "cobertura_B_sesion4", "nombre": "B sesión 4",
           "sesion": "sesion_4_sin_distancias"},
    "S5": {"carpeta": "escenario_B_sesion5", "cobertura": "cobertura_B_sesion5", "nombre": "B sesión 5",
           "sesion": "sesion_5_con_vias"},
}
SESIONES = ["S2", "S3", "S4", "S5"]

# Configuraciones de la herramienta ITM (cambios sobre cobertura_itm.RED). Todas se simulan; para el
# análisis se elige la candidata con mayor kappa de nivel en El Valle (elegir_configuracion.py).
# La original con el error de 0,5 % se simula solo como referencia: es un fallo del código, no una
# elección de modelo, y no entra en la elección.
CONFIG_ITM = {
    "ajustada": {"nombre": "Ajustada a Radio Mobile", "cambios": {}, "candidata": True},
    "sin_vertical": {"nombre": "Ajustada, sin diagrama vertical", "cambios": {"diagrama_vertical": False},
                     "candidata": True},
    "clima2": {"nombre": "Ajustada, clima 2", "cambios": {"clima": 2}, "candidata": True},
    "mdvar2": {"nombre": "Ajustada, modo móvil (mdvar 2)", "cambios": {"mdvar": 2}, "candidata": True},
    "sit50": {"nombre": "Ajustada, 50 % de situaciones", "cambios": {"situaciones": 50.0}, "candidata": True},
    "original": {"nombre": "Como la original, corregida (clima 2, modo móvil, mediana, sin vertical)",
                 "cambios": {"clima": 2, "mdvar": 2, "situaciones": 50.0, "diagrama_vertical": False},
                 "candidata": True},
    "original_error": {"nombre": "La original, con el error de 0,5 % (modo CR)",
                       "cambios": {"clima": 2, "mdvar": 2, "modo": "CR", "confianza": 0.5, "confiabilidad": 0.5,
                                   "diagrama_vertical": False},
                       "candidata": False},
}


def carpeta_rm(esc):
    return RADIOMOBILE / ESCENARIOS[esc]["carpeta"]


def ruta_unidades(esc):
    return carpeta_rm(esc) / ("unidades_A.csv" if esc == "A" else "unidades_B.csv")


def unidades(esc):
    return pd.read_csv(ruta_unidades(esc))


def grilla_rm(esc):
    """La cobertura exportada por Radio Mobile (.txt) de un escenario."""
    nombre = ESCENARIOS[esc]["cobertura"] + ".txt"
    return Path(RM_PRUEBA) / nombre if RM_PRUEBA else carpeta_rm(esc) / nombre


def hay_radio_mobile():
    return all(grilla_rm(e).exists() for e in ESCENARIOS)


def leer_rm(ruta):
    """Grilla de Radio Mobile: lat, lon y RSRP (dBm) = umbral del receptor + Rx(dB)."""
    lineas = Path(ruta).read_text(encoding="latin-1").splitlines()
    umbral = float(lineas[0].split("\t")[2].replace("dBm", ""))
    ini = next(i for i, l in enumerate(lineas) if l.startswith("Latitud"))
    filas = [l.split("\t") for l in lineas[ini + 1:] if l.strip()]
    return pd.DataFrame({"lat": [float(f[0]) for f in filas], "lon": [float(f[1]) for f in filas],
                         "rsrp_dbm": [umbral + float(f[2]) for f in filas]})


def grilla():
    return pd.read_csv(GRILLA)


def ruta_itm(esc, config):
    return SIMULACIONES / f"itm_{config}" / f"cobertura_{esc}.csv"


def ruta_matriz_itm(esc, config):
    """RSRP de cada sector (sectores × puntos), para degradar los mapas en estabilidad.py."""
    return SIMULACIONES / f"itm_{config}" / f"sectores_{esc}.npz"


def nivel(rsrp):
    rsrp = np.asarray(rsrp, dtype=float)
    n = np.select([rsrp >= -100, rsrp >= -120, rsrp >= -140], NIVELES[:3], "sin").astype(object)
    n[np.isnan(rsrp)] = None
    return n


def kappa(m):
    """Kappa de Cohen a partir de una matriz de conteos."""
    v = np.asarray(m, dtype=float)
    n = v.sum()
    po = np.trace(v) / n
    pe = (v.sum(axis=1) * v.sum(axis=0)).sum() / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def matriz(filas, columnas, nombres=("fila", "columna"), categorias=NIVELES):
    return pd.crosstab(pd.Categorical(filas, categorias), pd.Categorical(columnas, categorias),
                       rownames=[nombres[0]], colnames=[nombres[1]], dropna=False)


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


def el_valle():
    v = gpd.read_file(PARROQUIAS).to_crs(UTM)
    return v[v.parroquia == "El Valle"].union_all()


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


def codigo_declarado(p):
    """Nivel declarado como entero (sin 0 … alta 3)."""
    return p.declarado.map({"sin": 0, "baja": 1, "media": 2, "alta": 3}).values.astype(int)


def alinear(g, base, columna="rsrp_dbm"):
    """Valores de ``g`` (con lat, lon) en el orden de ``base``; NaN donde falta el punto."""
    s = g.set_index([g.lat.round(5), g.lon.round(5)])[columna]
    s = s[~s.index.duplicated()]
    return s.reindex(pd.MultiIndex.from_arrays([base.lat.round(5), base.lon.round(5)])).values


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


# ---------------------------------------------------------------- métricas frente a lo declarado
# Rápidas (con códigos enteros) porque se repiten miles de veces en los intervalos y en la curva.
METRICAS_A = {
    "coincidencia_nivel_pct": "Coincidencia de nivel (%)",
    "kappa_nivel": "Kappa de nivel",
    "kappa_ponderado": "Kappa ponderado",
    "coincidencia_cobertura_pct": "Coincidencia de cobertura (%)",
    "spearman": "Spearman",
}
PERDIDAS = np.arange(0, 101)


def codigo(rsrp):
    """Nivel como entero: sin 0, baja 1, media 2, alta 3 (−1 si no hay dato)."""
    r = np.asarray(rsrp, dtype=float)
    c = np.select([r >= -100, r >= -120, r >= -140], [3, 2, 1], 0)
    c[np.isnan(r)] = -1
    return c


def confusion(a, b):
    """Matriz 4 × 4 de conteos (filas ``a``, columnas ``b``) con códigos 0…3."""
    return np.bincount(4 * a + b, minlength=16).reshape(4, 4).astype(float)


def kappa_ponderado(m):
    """Kappa con pesos lineales: confundir niveles vecinos cuenta menos que confundir alta con sin."""
    m = np.asarray(m, dtype=float)
    k = m.shape[0]
    w = 1 - np.abs(np.subtract.outer(np.arange(k), np.arange(k))) / (k - 1)
    n = m.sum()
    po = (w * m).sum() / n
    pe = (w * np.outer(m.sum(axis=1), m.sum(axis=0))).sum() / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def spearman_rapido(x, y):
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def metricas(dec, r, perdida):
    """Las cinco métricas de parecido con lo declarado. ``dec`` en códigos, ``r`` RSRP sin calibrar."""
    s = codigo(r - perdida)
    m = confusion(dec, s)
    return {"coincidencia_nivel_pct": 100 * np.trace(m) / m.sum(),
            "kappa_nivel": kappa(m),
            "kappa_ponderado": kappa_ponderado(m),
            "coincidencia_cobertura_pct": 100 * ((s > 0) == (dec > 0)).mean(),
            "spearman": spearman_rapido(r, dec)}


def calibrar(dec, r, perdidas=PERDIDAS):
    """Pérdida fija (dB) con el mayor kappa de nivel; devuelve (pérdida, kappa)."""
    ks = [kappa(confusion(dec, codigo(r - d))) for d in perdidas]
    i = int(np.nanargmax(ks))
    return int(perdidas[i]), ks[i]


def perdida_cv(dec, r, idx, g):
    """Validación cruzada espacial: pérdida de cada punto de ``idx`` calibrada sin su propio bloque."""
    perd = np.full(len(r), np.nan)
    for k, bloque in enumerate(g):
        resto = idx[np.concatenate([b for j, b in enumerate(g) if j != k])]
        perd[idx[bloque]] = calibrar(dec[resto], r[resto])[0]
    return perd


def bloques(p, lado_m):
    """Índice de bloque cuadrado de ``lado_m`` metros para cada punto (para el bootstrap espacial)."""
    x, y = p.geometry.x.values, p.geometry.y.values
    bx = np.floor((x - x.min()) / lado_m).astype(int)
    by = np.floor((y - y.min()) / lado_m).astype(int)
    return bx * 10000 + by


def grupos(ids):
    """Lista con los índices de los puntos de cada bloque."""
    _, inv = np.unique(ids, return_inverse=True)
    return [np.flatnonzero(inv == k) for k in range(inv.max() + 1)]


def remuestreo(g, rng):
    """Índices de una réplica bootstrap: se sortean bloques de ``g`` con reemplazo y se toman sus puntos."""
    return np.concatenate([g[k] for k in rng.integers(0, len(g), len(g))])


def redondear(d, n=3):
    return {k: (round(float(v), n) if isinstance(v, (float, np.floating)) else v) for k, v in d.items()}
