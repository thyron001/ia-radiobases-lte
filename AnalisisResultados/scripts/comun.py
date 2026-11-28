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
from scipy.stats import rankdata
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

# Configuraciones de la herramienta ITM (cambios sobre cobertura_itm.RED). Todas se simulan; para el
# análisis se elige la candidata con mayor kappa de nivel en la zona servida (comparacion_A.py).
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
    # Zona de control: El Valle sin la zona servida (donde se calibra), para que el veredicto no
    # salga de los mismos puntos con los que se ajustó la pérdida.
    p["control"] = p.el_valle & ~p.zona_servida
    return p, paso


def rsrp(herramienta, esc, base, config=None):
    """RSRP sin calibrar (dBm) de una herramienta y un escenario, alineada con ``base`` (NaN si falta).

    Para ITM, ``config`` es una clave de CONFIG_ITM; sin ella se usa la elegida en la Comparación A."""
    if herramienta == "rm":
        g = leer_rm(grilla_rm(esc))
    else:
        g = pd.read_csv(ruta_itm(esc, config or config_elegida()))
    # Se empareja por coordenadas: Radio Mobile a veces omite algún punto de la grilla.
    s = g.set_index([g.lat.round(5), g.lon.round(5)]).rsrp_dbm
    s = s[~s.index.duplicated()]
    return s.reindex(pd.MultiIndex.from_arrays([base.lat.round(5), base.lon.round(5)])).values


def calibracion():
    """Pérdida fija calibrada (dB) por herramienta, de resultados/comparacion_A/calibracion.csv."""
    t = pd.read_csv(RES_A / "calibracion.csv")
    return dict(zip(t.herramienta, t.perdida_extra_db.astype(float)))


def config_elegida():
    """Configuración de ITM elegida en la Comparación A (resultados/comparacion_A/calibracion.csv)."""
    t = pd.read_csv(RES_A / "calibracion.csv")
    return t.loc[t.herramienta == "itm", "configuracion"].iloc[0]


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
