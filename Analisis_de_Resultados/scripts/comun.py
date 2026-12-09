"""Rutas, datos y funciones comunes a los análisis de las tres operadoras (Operadoras/Claro, CNT y Movistar).

Aquí está lo que no depende de la operadora: la grilla de puntos, los escenarios, las configuraciones de la herramienta
ITM, los niveles de cobertura, las métricas frente a lo declarado, la calibración, los bloques espaciales y el error de
los mapas degradados. Lo propio de cada una (red, frecuencia, cobertura declarada y rutas de sus resultados) está en
Operadoras/<operadora>/scripts/comun_<operadora>.py.

Todas las operadoras, herramientas y escenarios se evalúan en los mismos puntos: la grilla de Radio Mobile (100 × 100
puntos cada ~150 m sobre el mapa de 15 km de El Valle), guardada en datos/grilla.csv (crear_grilla.py).

De Metodologia/ solo se leen datos (formularios de las operadoras, sitios recomendados, cobertura declarada, límites de
parroquia, relieve y la plantilla .net de Radio Mobile); no se modifica nada.
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter
from scipy.stats import rankdata

ANALISIS = Path(__file__).resolve().parents[1]
METODOLOGIA = ANALISIS.parent / "Metodologia"
DATOS = METODOLOGIA / "pipeline" / "00_preparacion" / "datos"
PARROQUIAS = METODOLOGIA / "Topografia Periurbana" / "limites_parroquias.gpkg"
GRILLA = ANALISIS / "datos" / "grilla.csv"
UTM = "EPSG:32717"
NIVELES = ["alta", "media", "baja", "sin"]
ORDEN = {n: k for k, n in enumerate(reversed(NIVELES))}  # sin 0 … alta 3

# Escenarios: A es la red actual y cada B le suma los sitios que recomienda una sesión del pipeline.
ESCENARIOS = {
    "A": {"nombre": "A actual", "sesion": None},
    "S2": {"nombre": "B sesión 2", "sesion": "sesion_2_modelo_final_S16"},
    "S3": {"nombre": "B sesión 3", "sesion": "sesion_3_fuera_de_bloque"},
    "S4": {"nombre": "B sesión 4", "sesion": "sesion_4_sin_distancias"},
    "S5": {"nombre": "B sesión 5", "sesion": "sesion_5_con_vias"},
}
SESIONES = ["S2", "S3", "S4", "S5"]

# Configuraciones de la herramienta ITM (cambios sobre cobertura_itm.RED). Con cada operadora se elige la candidata con
# mayor kappa de nivel en El Valle frente a lo declarado. La original con el error de 0,5 % solo se simula con Claro, como
# referencia: es un fallo del código, no una elección de modelo, y no entra en la elección.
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


def el_valle():
    v = gpd.read_file(PARROQUIAS).to_crs(UTM)
    return v[v.parroquia == "El Valle"].union_all()


def codigo_declarado(p):
    """Nivel declarado como entero (sin 0 … alta 3)."""
    return p.declarado.map({"sin": 0, "baja": 1, "media": 2, "alta": 3}).values.astype(int)


def alinear(g, base, columna="rsrp_dbm"):
    """Valores de ``g`` (con lat, lon) en el orden de ``base``; NaN donde falta el punto."""
    s = g.set_index([g.lat.round(5), g.lon.round(5)])[columna]
    s = s[~s.index.duplicated()]
    return s.reindex(pd.MultiIndex.from_arrays([base.lat.round(5), base.lon.round(5)])).values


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


# ---------------------------------------------------------------- mapas degradados (estabilidad)
# Error que se suma a la pérdida de cada sitio para imitar un modelo peor: desviaciones (dB), repeticiones de cada una y
# longitud de correlación del error.
ERRORES_DB = [2, 4, 6, 8, 10, 12, 16]
REPETICIONES = 30
CORRELACION_M = 1000


def posicion(p, paso):
    """Fila y columna de cada punto en la grilla regular (para los campos de error)."""
    x, y = p.geometry.x.values, p.geometry.y.values
    return np.rint((y - y.min()) / paso).astype(int), np.rint((x - x.min()) / paso).astype(int)


def campo(forma, filas, cols, sigma_db, rng, paso):
    """Error espacialmente correlacionado (dB) en los puntos de la grilla."""
    s = CORRELACION_M / (2 * paso)
    c = gaussian_filter(rng.standard_normal(forma), s, mode="reflect")
    return sigma_db * (c / c.std())[filas, cols]
