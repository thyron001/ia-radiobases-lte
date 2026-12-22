"""Rutas, datos y funciones comunes al análisis de Movistar a 700 MHz en El Valle (solo con la herramienta en Python).

La grilla, las métricas, la calibración, los bloques y la herramienta ITM son comunes a las tres operadoras: se importan
de Analisis de Resultados/scripts/comun.py y herramienta_itm/scripts/cobertura_itm.py. Aquí solo
está lo propio de Movistar: cobertura declarada, red, frecuencia y los azimuts que se buscan con el barrido.
"""
import itertools
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no dejar __pycache__ en las carpetas comunes
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

MOVISTAR = Path(__file__).resolve().parents[1]
ANALISIS = MOVISTAR.parents[1]
sys.path += [str(ANALISIS / "scripts"), str(ANALISIS / "herramienta_itm" / "scripts")]
import cobertura_itm as ci  # noqa: E402
import comun as cl  # noqa: E402  (lo común a las tres operadoras)

DATOS = MOVISTAR / "datos"
RES = MOVISTAR / "resultados"
RES_RED, RES_P, RES_Z = RES / "red", RES / "perdidas", RES / "barrido"
RES_A, RES_B, RES_E, RES_C = RES / "comparacion_A", RES / "comparacion_B", RES / "estabilidad", RES / "red_completa"
RFE, TRES_SECTORES = DATOS / "rfe1a_movistar.csv", DATOS / "tres_sectores.csv"
CATASTRO = cl.DATOS / "radiobases_lte_periurbanas.gpkg"

# Centro del enlace de bajada de cada banda, las mismas frecuencias de la red completa de Claro.
FRECUENCIA_MHZ = {700: 780.5, 1900: 1960.0}
BANDA_MHZ = 700
SITIOS = ["S2021", "S3017", "S3430"]              # EL_VALLE_CUENCA, BAGUANCHI y EL_AGUACATE_CUENCA, los LTE de El Valle
SESIONES = cl.SESIONES
ESCENARIOS = cl.ESCENARIOS
NIVELES = cl.NIVELES
METRICAS = list(cl.METRICAS_A)
# Las mismas configuraciones candidatas de ITM del análisis de Claro (sin la del error de 0,5 %).
CONFIG = {c: v for c, v in cl.CONFIG_ITM.items() if v["candidata"]}

# Sitios recomendados: la configuración típica de Movistar a 700 MHz en El Valle (ganancia y potencia más repetidas y
# altura mediana de los tres sitios; definir_escenarios.py lo comprueba).
REC_AZIMUTS = (0, 120, 240)
REC_GANANCIA_DBI, REC_ALTURA_M, REC_POTENCIA_DBM = 15.3, 24.0, 44.8

# Barrido: cada sitio tiene declarado el azimut del sector A y faltan los de B y C. Se buscan los seis a la vez, cada 10° (los
# declarados en El Valle son múltiplos de 10) y con al menos 60° entre sectores vecinos: la separación que se usó con CNT y la
# que cumplen casi todos los sitios del país donde Movistar declara los tres azimuts (datos/tres_sectores.csv).
PASO_AZ, SEP_MIN = 10, 60
PERDIDAS = cl.PERDIDAS
BLOQUE_M = 1000
SEMILLA = 2026


def red_itm(config, f_mhz=FRECUENCIA_MHZ[BANDA_MHZ]):
    return dict(ci.RED, f_mhz=f_mhz, **CONFIG[config]["cambios"])


def base():
    """La grilla común de 10 000 puntos con lo declarado por Movistar, y el paso (m)."""
    g = cl.grilla()[["lat", "lon"]]
    p = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs=4326).to_crs(cl.UTM)
    d = gpd.read_file(cl.DATOS / "cobertura4g_periurbanas.gpkg", layer="cobertura4g_movistar").to_crs(cl.UTM)
    j = p.sjoin(d[["nivel", "geometry"]], how="left", predicate="within")
    p["declarado"] = j[~j.index.duplicated()].nivel.fillna("sin")
    p["el_valle"] = p.within(cl.el_valle())
    x0, y0, x1, y1 = p.total_bounds
    return p, math.sqrt((x1 - x0) * (y1 - y0) / len(p))


def unidades(esc="A"):
    """Sectores de A (B y C sin azimut), o solo los sectores nuevos de un B."""
    return pd.read_csv(RES_RED / f"unidades_{esc}.csv")


# ---------------------------------------------------------------- señal de cada sector
class Senal:
    """RSRP de cualquier sector de un sitio a partir de las pérdidas ITM que da perdidas.calcular()."""

    def __init__(self, z):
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
    return Senal(np.load(RES_P / f"{config}.npz"))


# ---------------------------------------------------------------- azimuts que faltan
def pares(a, paso=PASO_AZ, sep=SEP_MIN):
    """Todas las parejas de azimuts (B, C) que dejan al menos ``sep`` grados entre los tres sectores, con A en ``a``.

    B es el sector que sigue a A en el sentido de las agujas del reloj; el mapa no distingue cuál de los dos es cuál. Van de
    más a menos separadas: si varias empatan en el barrido gana la primera, la de sectores más repartidos."""
    d = [(x, y) for x, y in itertools.combinations(range(sep, 360 - sep + 1, paso), 2) if y - x >= sep]
    return np.array([((a + x) % 360, (a + y) % 360) for x, y in sorted(d, key=lambda q: -min(q[0], q[1] - q[0], 360 - q[1]))], int)


def con_azimuts(u, azimuts):
    """Copia de las unidades de A con los azimuts de B y C; ``azimuts`` es {sitio: (B, C)}."""
    u = u.copy()
    for s, bc in azimuts.items():
        for x, a in zip("BC", bc):
            u.loc[(u.sitio == s) & (u.sector.str[-1] == x), "azimut_deg"] = float(a)
    assert u.azimut_deg.notna().all()
    return u


def elegido():
    """Configuración de ITM, azimuts {sitio: (B, C)} y pérdida del mapa del análisis (barrido.py)."""
    t = pd.read_csv(RES_Z / "configuraciones.csv").query("elegida").iloc[0]
    return t.configuracion, {s: (int(t[f"{s}_B"]), int(t[f"{s}_C"])) for s in SITIOS}, float(t.perdida_db)


def red_a():
    """Unidades del Escenario A con los azimuts del análisis: A declarado, B y C del barrido."""
    return con_azimuts(unidades("A"), elegido()[1])


# ---------------------------------------------------------------- métricas
def kappas(m):
    """Kappa de matrices de conteo con los ejes (simulado, declarado, …)."""
    n = m.sum(axis=(0, 1))
    po = np.einsum("ii...->...", m) / n
    pe = (m.sum(axis=1) * m.sum(axis=0)).sum(axis=0) / n ** 2
    return (po - pe) / np.where(pe < 1, 1 - pe, np.nan)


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


def guardar(t, ruta, dec=3):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(t).round(dec).to_csv(ruta, index=False, encoding="utf-8")
