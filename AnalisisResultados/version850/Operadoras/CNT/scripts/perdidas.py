"""Pérdida de propagación ITM desde cada sitio (actual y recomendado) a los 10 000 puntos de la grilla.

La pérdida no depende del azimut: se calcula una sola vez por sitio y altura, y luego el barrido solo cambia el
diagrama de antena. Se repite con cada configuración candidata de ITM (las mismas del análisis de Claro).

Salida: resultados/perdidas/<configuración>.npz (pérdida, rumbo y ángulo de elevación, sitios × puntos).

Uso (después de definir_escenarios.py; unos 4 minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\perdidas.py
"""
import time

import numpy as np
import pandas as pd

from comun_cnt import CONFIG, RES_P, SESIONES, ci, cl, red_itm, unidades


def calcular(u, config, archivo):
    """Guarda las pérdidas de todas las claves (sitio, altura, frecuencia) distintas de ``u``."""
    g = cl.grilla()
    la, lo = g.lat.values, g.lon.values
    u = u.drop_duplicates("clave")
    rel = ci.Relieve(min(la.min(), u.lat.min()), max(la.max(), u.lat.max()),
                     min(lo.min(), u.lon.min()), max(lo.max(), u.lon.max()))
    itm, t0 = ci.ITM(), time.time()
    s = [ci.perdidas_sitio(itm, rel, f.lat, f.lon, float(f.altura_antena_m), la, lo, red_itm(config, f.f_mhz))
         for f in u.itertuples()]
    archivo.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(archivo, clave=np.array(u.clave.tolist(), dtype="U"), vertical=red_itm(config)["diagrama_vertical"],
                        perdida=np.array([x["perdida_db"] for x in s], np.float32),
                        rumbo=np.array([x["rumbo_deg"] for x in s], np.float32),
                        elev=np.array([x["elevacion_deg"] for x in s], np.float32))
    print(f"{config}: {len(u)} perfiles de sitio ({time.time() - t0:.0f} s) → {archivo.name}", flush=True)


if __name__ == "__main__":
    todas = pd.concat([unidades(e) for e in ["A", *SESIONES]])
    for c in CONFIG:
        calcular(todas, c, RES_P / f"{c}.npz")
