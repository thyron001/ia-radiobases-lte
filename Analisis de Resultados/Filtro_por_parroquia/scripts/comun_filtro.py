"""Funciones comunes de la evaluación con el filtro por parroquia (Metodologia/pipeline/comun/recomendacion_operadora.py).

Reutiliza, sin modificarlos, la configuración de cada operadora y la señal de un sitio (Comparticion/scripts/comparticion.py),
la grilla y los indicadores de Paccha y Nulti (Periurbanas/scripts/periurbana.py) y la red actual calibrada de El Valle
(Operadoras/<operadora>/resultados/comparacion_B/puntos_B.gpkg, columna de la red actual, igual en las cuatro capas).

Diferencias con el análisis anterior:
- Los sitios son los del filtro por parroquia: umbral en el percentil 80, 1,5 km entre sitios de la misma operadora en
  toda la zona y sin número fijo de sitios.
- No hay traslados a estructuras existentes: cada sitio se simula en su celda. Un sitio se comparte solo si dos
  operadoras caen en la misma celda.
- Los sitios de otra parroquia a menos de 1,5 km del límite también se simulan, porque su cobertura llega a la parroquia
  (columna ``vecino``).
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parents[1]
ANALISIS = AQUI.parent
RAIZ = ANALISIS.parent
sys.path += [str(ANALISIS / "scripts"), str(ANALISIS / "herramienta_itm" / "scripts"),
             str(ANALISIS / "Comparticion" / "scripts"), str(ANALISIS / "Periurbanas" / "scripts"),
             str(RAIZ / "Metodologia" / "pipeline" / "comun")]
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pyproj import Transformer  # noqa: E402
from shapely.geometry import Point  # noqa: E402

import cobertura_itm as ci  # noqa: E402
import comparticion as cp  # noqa: E402
import comun as cl  # noqa: E402
import periurbana as pu  # noqa: E402

RES = AQUI / "resultados"
PIPE = RAIZ / "Metodologia" / "pipeline"
SESIONES = {"S2": "sesion_2_modelo_final_S16", "S3": "sesion_3_fuera_de_bloque",
            "S4": "sesion_4_sin_distancias", "S5": "sesion_5_con_vias"}
OPERADORAS = ["claro", "cnt", "movistar"]
RADIO_FRONTERA_M = 1500.0
KM2_VALLE = cp.KM2      # 0,0222 km² por punto, el de los reportes de El Valle (Analisis de Resultados/CLAUDE.md)
KM2_PERI = pu.KM2       # 0,0225 km² por punto, el de Periurbanas
A_UTM = Transformer.from_crs(4326, 32717, always_xy=True)


def poligono(parroquia):
    lim = gpd.read_file(cl.PARROQUIAS).to_crs(32717)
    return lim[lim.parroquia == parroquia].union_all()


def recomendados(sesion, op):
    r = pd.read_csv(PIPE / SESIONES[sesion] / "salidas" / f"sitios_recomendados_{op}.csv", encoding="utf-8-sig")
    r["x"], r["y"] = A_UTM.transform(r.lon.to_numpy(), r.lat.to_numpy())
    return r


def sitios_que_afectan(rec, parroquia, pol=None):
    """Sitios de la parroquia y, de otras, los que están a menos de 1,5 km de su límite (``vecino``)."""
    pol = poligono(parroquia) if pol is None else pol
    d = np.array([pol.distance(Point(x, y)) for x, y in zip(rec.x, rec.y)])
    s = rec[(rec.parroquia == parroquia) | (d < RADIO_FRONTERA_M)].copy()
    s["vecino"] = s.parroquia != parroquia
    s["dist_limite_m"] = d[s.index].round(0)
    return s.reset_index(drop=True)


def red_itm(op):
    o = cp.OPS[op]
    return dict(ci.RED, f_mhz=o["f_mhz"], **cl.CONFIG_ITM[o["config"]]["cambios"])


def relieve(lat, lon, margen=0.03):
    return ci.Relieve(lat.min() - margen, lat.max() + margen, lon.min() - margen, lon.max() + margen)


def senales(op, sitios, la, lo, itm, rel, cache):
    """RSRP calibrada del mejor sector de cada sitio en los puntos (la, lo)."""
    red, o = red_itm(op), cp.OPS[op]
    return [cp.senal(red, o, s.lat, s.lon, la, lo, cache, itm, rel) for s in sitios.itertuples()]


def puntos_el_valle(op):
    """Puntos de El Valle (1908) con la RSRP calibrada de la red actual."""
    o = cp.OPS[op]
    p = gpd.read_file(ANALISIS / "Operadoras" / o["carpeta"] / "resultados" / "comparacion_B" / "puntos_B.gpkg",
                      layer="S3")
    return p[["lat", "lon", "geometry"]].assign(rsrp_A=p[o["col_a"]].to_numpy().astype(float))


def indicadores_b(a, b, n_sitios, km2):
    """Indicadores de la Comparación B (red ampliada frente a la red actual) en los puntos dados."""
    ca, cb = cl.codigo(a), cl.codigo(b)
    sube = (cb > ca).sum()
    return dict(sitios_nuevos=n_sitios, cubierto_A_pct=100 * (ca > 0).mean(), cubierto_B_pct=100 * (cb > 0).mean(),
                gana_cobertura_km2=((cb > 0) & (ca == 0)).sum() * km2, medio_A_pct=100 * (ca >= 2).mean(),
                medio_B_pct=100 * (cb >= 2).mean(), sube_km2=sube * km2, sube_pct=100 * sube / len(a),
                sube_por_sitio_km2=sube * km2 / n_sitios if n_sitios else np.nan,
                mejora_media_db=float(np.mean(b - a)))
