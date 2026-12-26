"""Cobertura 4G con la propuesta: radiobases de hoy (polígonos de ARCOTEL) + sitios recomendados simulados con ITM.

Usa el mismo modelo calibrado de la sesión 6 (Metodologia/pipeline/sesion_6_cobertura_itm):
  - Pérdida ITM punto a punto sobre el DEM Copernicus de 30 m (``cobertura_itm.py``), malla de 100 m,
    radio de 8 km, receptor a 1,5 m.
  - Parámetros calibrados (``salidas/parametros_calibrados.json``): diagrama horizontal de 180° con
    atenuación máxima de 25 dB, +3 dB en 700 MHz, y umbrales de potencia recibida para los niveles
    alta / media / baja.

Cada sitio recomendado es una radiobase hipotética igual para las tres operadoras, con valores típicos de
los sitios documentados (RFE-1A): 700 MHz, tres sectores (0°, 120°, 240°), 43 dBm por sector, 16 dBi y
antena a 28 m (Claro), 33 m (Tigo) o 30 m (CNT).

El nivel final de cada celda es el mayor entre el de hoy (polígonos reales) y el simulado para los sitios
nuevos de esa operadora.

Uso (con el venv del pipeline):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe cobertura-azuay\\tools\\cobertura_propuesta_itm.py
Salida: ``tools/salidas/cobertura_propuesta_itm.npz`` (niveles 0-3 por operadora: hoy, con la propuesta y solo
los sitios nuevos, sin considerar la cobertura actual).
"""
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from pyproj import Transformer

AQUI = Path(__file__).resolve().parent
TESIS = AQUI.parents[1]
PIPE = TESIS / "Metodologia" / "pipeline"
S6 = PIPE / "sesion_6_cobertura_itm"
sys.path.insert(0, str(S6 / "scripts"))
import calibracion as cal  # noqa: E402
import cobertura_itm as ci  # noqa: E402

SITIOS = AQUI / "datos" / "sitios_recomendados.json"
SALIDA = AQUI / "salidas"
F_MHZ = 700.0
ALTURA = {"claro": 28.0, "movistar": 33.0, "cnt": 30.0}
PROCESOS = 6
P_DBM, G_DBI, AZS = 43.0, 16.0, (0.0, 120.0, 240.0)


_w = {}


def iniciar():
    """Cada proceso carga su propio banco (DEM, malla e ITM)."""
    _w["b"] = cal.Banco(op="claro")
    _w["p"] = json.load(open(S6 / "salidas" / "parametros_calibrados.json", encoding="utf-8"))["parametros"]


def simular(tarea):
    """Potencia recibida (dBm) de un sitio nuevo en la malla de 100 m."""
    op, s, sx, sy = tarea
    b, p = _w["b"], _w["p"]
    inv = ~b.dem["transform"]
    t0 = time.time()
    dx, dy = b.X - sx, b.Y - sy
    d = np.hypot(dx, dy)
    L = np.full((b.h, b.w), np.nan, dtype="float32")
    c0, r0 = inv * (sx, sy)
    for i, j in zip(*np.nonzero((d <= cal.RADIO) & (d > 0))):
        dd = d[i, j]
        n = max(int(dd // ci.PASO_DEM), 2) + 1
        t = np.linspace(0, 1, n)
        c1, r1 = inv * (b.X[i, j], b.Y[i, j])
        el = cal.map_coordinates(b.dem["datos"], [r0 + t * (r1 - r0) - .5, c0 + t * (c1 - c0) - .5],
                                 order=1, mode="nearest")
        if np.any(el < -1000):
            continue
        L[i, j] = b.itm.perdida_db(ALTURA[op], 1.5, el, dd / (n - 1), F_MHZ)
    cerca = d <= ci.PASO_DEM
    L = np.where(cerca, 32.45 + 20 * np.log10(F_MHZ) + 20 * np.log10(np.maximum(d, 1.0) / 1000.0), L)
    rum = (np.degrees(np.arctan2(dx, dy)) + 360) % 360
    att = np.min([ci.diagrama_3gpp_db(rum - a, ancho=p["bw_h"], max_db=p["att_max"]) for a in AZS], axis=0)
    print(f"  {op:8s} sitio {s['rk']:2d}  {time.time() - t0:5.1f} s", flush=True)
    return np.nan_to_num(P_DBM + G_DBI - att - L + p["o700"], nan=-np.inf)


def main():
    par = json.load(open(S6 / "salidas" / "parametros_calibrados.json", encoding="utf-8"))
    u_alta, u_media, u_baja = par["umbrales_dbm_alta_media_baja"]
    sitios = json.load(open(SITIOS, encoding="utf-8"))
    to_utm = Transformer.from_crs(4326, 32717, always_xy=True)

    SALIDA.mkdir(exist_ok=True)
    pool = Pool(PROCESOS, iniciar)
    out = {}
    for op in ("claro", "movistar", "cnt"):
        b = cal.Banco(op="claro") if op == "claro" else None
        if b is None:  # el marco y la zona son los mismos; solo cambia la cobertura real
            b = cal.Banco.__new__(cal.Banco)
            ref = out["_banco"]
            for k in ("x0", "y1", "w", "h", "tr", "X", "Y", "zona", "dem", "itm"):
                setattr(b, k, getattr(ref, k))
        else:
            out["_banco"] = b
        import geopandas as gpd
        from rasterio import features
        real = gpd.read_file(PIPE / "00_preparacion" / "datos" / "cobertura4g_periurbanas.gpkg", layer=f"cobertura4g_{op}")
        hoy = np.zeros((b.h, b.w), dtype=np.int8)
        for k, n in enumerate(["baja", "media", "alta"], start=1):
            m = features.rasterize(real[real.nivel == n].geometry, out_shape=(b.h, b.w), transform=b.tr,
                                   fill=0, default_value=1).astype(bool)
            hoy[m] = k

        best = np.full((b.h, b.w), -np.inf, dtype="float32")
        for v in pool.imap_unordered(simular, [(op, s, *to_utm.transform(s["lon"], s["lat"])) for s in sitios if s["op"] == op]):
            np.maximum(best, v, out=best)

        nuevo = np.where(best >= u_alta, 3, np.where(best >= u_media, 2, np.where(best >= u_baja, 1, 0))).astype(np.int8)
        out[op] = (hoy, np.maximum(hoy, nuevo), nuevo)

    pool.close()
    b = out.pop("_banco")
    np.savez_compressed(Path(sys.argv[1]) if len(sys.argv) > 1 else SALIDA / "cobertura_propuesta_itm.npz",
                        x0=b.x0, y1=b.y1, celda=cal.CELDA, zona=b.zona,
                        **{f"hoy_{o}": v[0] for o, v in out.items()}, **{f"prop_{o}": v[1] for o, v in out.items()},
                        **{f"nuevo_{o}": v[2] for o, v in out.items()})
    for o, (h, pr, _) in out.items():
        z = b.zona
        print(o, "4G útil (media o alta) en la zona: hoy", round(100 * ((h >= 2) & z).sum() / z.sum(), 1),
              "% · con la propuesta", round(100 * ((pr >= 2) & z).sum() / z.sum(), 1), "%")


if __name__ == "__main__":
    main()
