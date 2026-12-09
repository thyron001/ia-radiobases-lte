"""Rutas, datos y funciones comunes al análisis de CNT a 700 MHz en El Valle (solo con la herramienta en Python).

La grilla, las métricas, la calibración, los bloques y la herramienta ITM son comunes a las tres operadoras: se importan
de Analisis_de_Resultados/scripts/comun.py y herramienta_itm/scripts/cobertura_itm.py. Aquí solo
está lo propio de CNT: cobertura declarada, red, frecuencia y barrido de azimuts (solo como comprobación).
"""
import itertools
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no dejar __pycache__ en las carpetas comunes
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

CNT = Path(__file__).resolve().parents[1]
ANALISIS = CNT.parents[1]
sys.path += [str(ANALISIS / "scripts"), str(ANALISIS / "herramienta_itm" / "scripts")]
import cobertura_itm as ci  # noqa: E402
import comun as cl  # noqa: E402  (lo común a las tres operadoras)

DATOS = CNT / "datos"
RES = CNT / "resultados"
RES_RED, RES_P, RES_F, RES_Z = RES / "red", RES / "perdidas", RES / "configuracion", RES / "barrido"
RES_A, RES_B, RES_E, RES_C = RES / "comparacion_A", RES / "comparacion_B", RES / "estabilidad", RES / "red_completa"
RFE = DATOS / "rfe1a_cnt.csv"
CATASTRO = cl.DATOS / "radiobases_lte_periurbanas.gpkg"

# Centro del enlace de bajada de cada banda, las mismas frecuencias de la red completa de Claro.
FRECUENCIA_MHZ = {700: 780.5, 1700: 2132.5}
BANDA_MHZ = 700
# S1913 declaró sus azimuts con los Cell ID actuales; S1391, en febrero de 2020 y con los Cell ID anteriores. El análisis
# usa los declarados en los dos. Solo para comprobar que el resultado no depende de ellos, los de S1391 también se barren.
FIJO, BARRIDO = "S1913", "S1391"
PRINCIPAL = "rfe2020"                             # azimuts de S1391 del análisis
ALTERNATIVAS = ("barrido", "generico")            # comprobaciones: los del barrido y 0/120/240°
NOMBRES_SITIOS = {"S1913": "AZU_CUE_EL_AGUACATE", "S1391": "VALLE"}
SESIONES = cl.SESIONES
ESCENARIOS = cl.ESCENARIOS
NIVELES = cl.NIVELES
METRICAS = list(cl.METRICAS_A)
# Las mismas configuraciones candidatas de ITM del análisis de Claro (sin la del error de 0,5 %).
CONFIG = {c: v for c, v in cl.CONFIG_ITM.items() if v["candidata"]}

# Sitios recomendados: la configuración típica de CNT en El Valle (los dos sitios: A21 de 15,2 dBi, 45,3 dBm, 30 m).
REC_AZIMUTS = (0, 120, 240)
REC_GANANCIA_DBI, REC_ALTURA_M, REC_POTENCIA_DBM = 15.2, 30.0, 45.3

# Barrido: los azimuts que reporta CNT son múltiplos de 5°, y la menor separación entre sectores de un mismo sitio
# de tres sectores en la zona es de 60° (definir_escenarios.py lo comprueba).
PASO_AZ, SEP_MIN = 5, 60
PERDIDAS = cl.PERDIDAS
BLOQUE_M = 1000
SEMILLA = 2026


def red_itm(config, f_mhz=FRECUENCIA_MHZ[BANDA_MHZ]):
    return dict(ci.RED, f_mhz=f_mhz, **CONFIG[config]["cambios"])


def base():
    """La grilla común de 10 000 puntos con lo declarado por CNT, y el paso (m)."""
    g = cl.grilla()[["lat", "lon"]]
    p = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs=4326).to_crs(cl.UTM)
    d = gpd.read_file(cl.DATOS / "cobertura4g_periurbanas.gpkg", layer="cobertura4g_cnt").to_crs(cl.UTM)
    j = p.sjoin(d[["nivel", "geometry"]], how="left", predicate="within")
    p["declarado"] = j[~j.index.duplicated()].nivel.fillna("sin")
    p["el_valle"] = p.within(cl.el_valle())
    x0, y0, x1, y1 = p.total_bounds
    return p, math.sqrt((x1 - x0) * (y1 - y0) / len(p))


def unidades(esc="A"):
    """Sectores de A, o solo los sectores nuevos de un B."""
    return pd.read_csv(RES_RED / f"unidades_{esc}.csv")


# ---------------------------------------------------------------- señal de cada sector
class Senal:
    """RSRP de cualquier sector de un sitio a partir de la pérdida ITM guardada (perdidas.py)."""

    def __init__(self, archivo):
        z = np.load(archivo)
        self.perdida, self.rumbo, self.elev = z["perdida"], z["rumbo"], z["elev"]
        self.vertical = bool(z["vertical"])
        self.i = {c: k for k, c in enumerate(z["clave"])}

    def omni(self, clave, potencia, ganancia):
        """Señal en la dirección de máxima radiación (sin el diagrama horizontal)."""
        k = self.i[clave]
        r = (potencia - 10 * math.log10(ci.SUBPORTADORAS) - ci.PERDIDA_LINEA_DB + ganancia + ci.G_RX_DBI
             - self.perdida[k] - (ci.atenuacion_v(self.elev[k]) if self.vertical else 0.0))
        return np.where(np.isnan(r), -999.0, r)

    def sector(self, clave, potencia, ganancia, azimut):
        return self.omni(clave, potencia, ganancia) - ci.atenuacion_h(self.rumbo[self.i[clave]] - azimut)

    def unidades(self, u):
        """Matriz sectores × puntos de una tabla de unidades (columna ``clave``)."""
        return np.array([self.sector(f.clave, f.potencia_dbm, f.ganancia_dbi, f.azimut_deg) for f in u.itertuples()])


def senal(config):
    return Senal(RES_P / f"{config}.npz")


def con_azimuts(u, sitio, azimuts):
    """Copia de las unidades con los azimuts de un sitio cambiados."""
    u = u.copy()
    u.loc[u.sitio == sitio, "azimut_deg"] = np.sort(np.asarray(azimuts, dtype=float))
    return u


def trios(paso=PASO_AZ, sep=SEP_MIN):
    """Todas las ternas de azimuts (sin importar el orden) con al menos ``sep`` grados entre sectores vecinos."""
    a = np.arange(0, 360, paso)
    t = np.array(list(itertools.combinations(a, 3)))
    d = np.column_stack([t[:, 1] - t[:, 0], t[:, 2] - t[:, 1], 360 + t[:, 0] - t[:, 2]])
    return t[d.min(axis=1) >= sep]


def error_azimut(a, b):
    """Error medio (°) entre dos ternas, con el emparejamiento de sectores que lo hace mínimo."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    dif = np.abs((a[:, None] - b[None, :] + 180) % 360 - 180)
    return min(np.mean([dif[i, p[i]] for i in range(len(a))]) for p in itertools.permutations(range(len(b))))


# ---------------------------------------------------------------- barrido
def kappas(m):
    """Kappa de matrices de conteo con los ejes (simulado, declarado, …)."""
    n = m.sum(axis=(0, 1))
    po = np.einsum("ii...->...", m) / n
    pe = (m.sum(axis=1) * m.sum(axis=0)).sum(axis=0) / n ** 2
    return (po - pe) / np.where(pe < 1, 1 - pe, np.nan)


def barrer(fijo, sectores, ternas, dec, bloque):
    """Barrido exhaustivo: cada terna de azimuts con cada pérdida fija de 0 a 100 dB.

    fijo      RSRP de los sectores con azimut conocido (puntos)
    sectores  diccionario azimut → RSRP del sector barrido (puntos)
    bloque    índice 0…B−1 del bloque espacial de cada punto

    Devuelve kappa y pérdida de cada terna con todos los puntos; la matriz de confusión por bloque con esa pérdida;
    y, para la validación cruzada anidada, la mejor terna y pérdida sin cada bloque.
    """
    nb = bloque.max() + 1
    n_int = 143                                   # RSRP entera de −141 a +1 dBm: cubre los tres umbrales + 0…100 dB
    pie = bloque * 4 * n_int + dec * n_int
    tot = np.bincount(bloque * 4 + dec, minlength=nb * 4).reshape(nb, 4)[..., None]
    cortes = [141 - u + PERDIDAS for u in (100, 120, 140)]
    k_t, d_t = np.empty(len(ternas)), np.empty(len(ternas), int)
    conf = np.empty((len(ternas), nb, 4, 4), np.int16)
    k_b, mejor_b = np.full(nb, -np.inf), np.zeros((nb, 2), int)
    for i, (a, b, c) in enumerate(ternas):
        r = np.maximum(np.maximum(sectores[a], sectores[b]), np.maximum(sectores[c], fijo))
        q = np.clip(np.floor(r), -141, 1).astype(int) + 141
        h = np.bincount(pie + q, minlength=nb * 4 * n_int).reshape(nb, 4, n_int)
        ac = h[..., ::-1].cumsum(axis=-1)[..., ::-1]                     # puntos con RSRP ≥ cada entero
        alta, media, baja = (ac[..., x] for x in cortes)                # bloque × declarado × pérdida
        m = np.stack([tot - baja, baja - media, media - alta, alta])    # simulado × bloque × declarado × pérdida
        s = m.sum(axis=1)                                               # simulado × declarado × pérdida
        k = kappas(s)
        d = int(np.argmax(k))
        k_t[i], d_t[i] = k[d], PERDIDAS[d]
        conf[i] = m[..., d].transpose(1, 0, 2)
        kb = kappas(s[:, :, None, :] - m.transpose(0, 2, 1, 3))         # sin cada bloque: bloque × pérdida
        db = kb.argmax(axis=1)
        v = kb[np.arange(nb), db]
        gana = v > k_b
        k_b[gana], mejor_b[gana] = v[gana], np.column_stack([np.full(nb, i), PERDIDAS[db]])[gana]
    return k_t, d_t, conf, mejor_b


def indice_bloque(p, lado=BLOQUE_M):
    return np.unique(cl.bloques(p, lado), return_inverse=True)[1]


def mejora(a, b, km2, sitios):
    """Métricas de la Comparación B a partir de la RSRP calibrada de A y B (las mismas del análisis de Claro)."""
    ca, cb = cl.codigo(a), cl.codigo(b)
    return {"cubierto_A_pct": 100 * (ca > 0).mean(), "cubierto_B_pct": 100 * (cb > 0).mean(),
            "cubierto_gana_km2": ((cb > 0) & (ca == 0)).sum() * km2,
            "alta_A_pct": 100 * (ca == 3).mean(), "alta_B_pct": 100 * (cb == 3).mean(),
            "media_o_mejor_A_pct": 100 * (ca >= 2).mean(), "media_o_mejor_B_pct": 100 * (cb >= 2).mean(),
            "sube_de_nivel_pct": 100 * (cb > ca).mean(), "sube_de_nivel_km2": (cb > ca).sum() * km2,
            "sube_de_nivel_km2_por_sitio": (cb > ca).sum() * km2 / sitios,
            "baja_de_nivel_pct": 100 * (cb < ca).mean(), "rsrp_mediana_A_dbm": np.median(a),
            "rsrp_mediana_B_dbm": np.median(b), "mejora_mediana_db": np.median(b - a),
            "mejora_media_db": np.mean(b - a)}


def orden(v):
    """«S3 > S4 = S2 > S5» a partir de {sesión: valor}; el signo = marca los empates."""
    s = sorted(v, key=lambda x: -v[x])
    t = s[0]
    for x, y in zip(s, s[1:]):
        t += (" = " if np.isclose(v[x], v[y]) else " > ") + y
    return t


def elegido():
    """Configuración de ITM y pérdida calibrada del análisis (configuracion.py)."""
    t = pd.read_csv(RES_F / "configuraciones.csv").query("elegida").iloc[0]
    return t.configuracion, float(t.perdida_db)


def terna_barrido():
    """Azimuts de S1391 que encuentra el barrido (barrido.py)."""
    return [int(a) for a in pd.read_csv(RES_Z / "comprobacion.csv").set_index("sitio").barrido[BARRIDO].split("/")]


def guardar(t, ruta, dec=3):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(t).round(dec).to_csv(ruta, index=False, encoding="utf-8")
