"""Pérdida ITM de cada sitio a los 10 000 puntos de la grilla, con las seis configuraciones candidatas.

La pérdida no depende del azimut, así que se calcula una vez por sitio, altura y frecuencia, y con ella se obtiene la
señal de un sector apuntando a cualquier lado. Eso es lo que permite barrer los azimuts sin volver a simular.

Salidas: resultados/perdidas/<configuración>.npz (pérdida, rumbo y ángulo de elevación).

Uso (después de definir_escenarios.py; un minuto):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\perdidas.py
"""
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from comun_movistar import CONFIG, RES_P, SESIONES, ci, cl, red_itm, unidades

PROCESOS = max(1, (os.cpu_count() or 2) - 2)
_P = {}


def _iniciar(caja, la, lo):
    _P.update(rel=ci.Relieve(*caja), itm=ci.ITM(), la=la, lo=lo)


def _sitio(x):
    lat, lon, altura, red = x
    s = ci.perdidas_sitio(_P["itm"], _P["rel"], lat, lon, altura, _P["la"], _P["lo"], red)
    return [s[k].astype(np.float32) for k in ("perdida_db", "rumbo_deg", "elevacion_deg")]


def calcular(u, config):
    """Pérdida, rumbo y elevación de todas las claves (sitio, altura, frecuencia) distintas de ``u``, para comun.Senal."""
    g, t0 = cl.grilla(), time.time()
    la, lo = g.lat.values, g.lon.values
    u = u.drop_duplicates("clave")
    caja = (min(la.min(), u.lat.min()), max(la.max(), u.lat.max()), min(lo.min(), u.lon.min()), max(lo.max(), u.lon.max()))
    tareas = [(f.lat, f.lon, float(f.altura_antena_m), red_itm(config, f.f_mhz)) for f in u.itertuples()]
    with ProcessPoolExecutor(min(PROCESOS, len(tareas)), initializer=_iniciar, initargs=(caja, la, lo)) as ex:
        s = list(ex.map(_sitio, tareas))
    print(f"{config}: {len(u)} perfiles de sitio ({time.time() - t0:.0f} s)", flush=True)
    return dict(clave=np.array(u.clave.tolist(), dtype="U"), vertical=red_itm(config)["diagrama_vertical"],
                **{k: np.array([x[i] for x in s]) for i, k in enumerate(("perdida", "rumbo", "elev"))})


if __name__ == "__main__":
    RES_P.mkdir(parents=True, exist_ok=True)
    todas = pd.concat([unidades(e) for e in ["A", *SESIONES]])
    for c in CONFIG:
        np.savez_compressed(RES_P / f"{c}.npz", **calcular(todas, c))
