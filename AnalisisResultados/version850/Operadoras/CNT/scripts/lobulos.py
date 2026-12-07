"""Comprobación externa: ¿qué azimuts delata la forma de la cobertura «alta» que declara CNT alrededor de cada sitio?

Cerca de un sitio, la zona de nivel alto se estira hacia donde apuntan sus sectores. Para cada sitio de 700 MHz con tres
sectores se mide, cada 5° de rumbo, la longitud de zona «alta» declarada en un radio de 1,5 km, y se busca la terna cuyo
diagrama de antena (3GPP, 65°) tiene la mayor correlación con ese perfil. No interviene ITM ni la calibración: solo el
polígono declarado. Como el azimut de estos sitios está en el RFE-1A, se puede medir cuánto acierta el método.

El método supone que el sitio domina su entorno: con vecinos cerca, la zona alta es de varios sitios a la vez. Por eso
los resultados se separan por distancia al vecino más próximo.

Salidas en resultados/barrido/: lobulos.csv (un sitio por fila), lobulos_resumen.csv y lobulos_perfil.csv (los dos
sitios de El Valle).

Uso: Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\lobulos.py
"""
import math

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString

from comun_cnt import (BANDA_MHZ, BARRIDO, CATASTRO, FIJO, RES_RED, RES_Z, ci, cl, elegido, error_azimut, guardar,
                       trios)

RADIO_M = 1500
RUMBO = np.arange(0, 360, 5)


def perfil(p, zona):
    """Metros de ``zona`` en cada rumbo, hasta RADIO_M."""
    return np.array([LineString([p, (p.x + RADIO_M * math.sin(t), p.y + RADIO_M * math.cos(t))])
                     .intersection(zona).length for t in np.radians(RUMBO)])


def main():
    alta = gpd.read_file(cl.DATOS / "cobertura4g_periurbanas.gpkg", layer="cobertura4g_cnt").to_crs(cl.UTM)
    alta = alta[alta.nivel == "alta"].union_all()
    s = gpd.read_file(CATASTRO, layer="sitios")
    s = s[s.operadora == "cnt"].set_index("codigo").to_crs(cl.UTM).geometry
    red = pd.read_csv(RES_RED / "azimuts_declarados.csv").query(f"banda_mhz == {BANDA_MHZ}")
    T = trios()
    g = -np.array([ci.atenuacion_h(RUMBO - a) for a in RUMBO])
    g = np.array([g[t // 5].max(axis=0) for t in T])
    g = (g - g.mean(axis=1, keepdims=True)) / g.std(axis=1, keepdims=True)
    filas, perfiles = [], {"rumbo_deg": RUMBO}
    for cod, q in red.groupby("sitio"):
        v = perfil(s[cod], alta)
        if len(q) != 3 or not alta.contains(s[cod]):
            continue
        r = g @ ((v - v.mean()) / v.std()) / len(v)
        real = q.azimut_deg.values
        i, e = int(r.argmax()), np.array([error_azimut(t, real) for t in T])
        filas.append({"sitio": cod, "nombre": q.nombre.iloc[0], "azimut": q.azimut.iloc[0],
                      "vecino_m": s.drop(cod).distance(s[cod]).min(),
                      "rfe": "/".join(f"{a:.0f}" for a in sorted(real)), "lobulos": "/".join(map(str, T[i])),
                      "correlacion": r[i], "correlacion_rfe": r[T.tolist().index(sorted(real.astype(int)))]
                      if sorted(real.astype(int)) in T.tolist() else np.nan,
                      "error_medio_deg": e[i], "error_azar_deg": e.mean(),
                      "pct_ternas_al_azar_iguales_o_mejores": 100 * (e <= e[i]).mean()})
        if cod in (FIJO, BARRIDO):
            perfiles[cod] = v
        if cod == BARRIDO:
            az = [int(a) for a in elegido()[1]]
            print(f"{BARRIDO}: correlación de los lóbulos con la terna del barrido "
                  f"{r[T.tolist().index(az)]:.2f}, con la de 2020 {filas[-1]['correlacion_rfe']:.2f}")
            filas[-1]["correlacion_barrido"] = r[T.tolist().index(az)]
    t = pd.DataFrame(filas).sort_values("vecino_m", ascending=False)
    guardar(t, RES_Z / "lobulos.csv", 3)
    guardar(perfiles, RES_Z / "lobulos_perfil.csv", 1)
    res = pd.DataFrame([{"vecino_a_mas_de_m": m, "sitios": len(x), "error_mediano_deg": x.error_medio_deg.median(),
                         "error_azar_mediano_deg": x.error_azar_deg.median()}
                        for m in (0, 1000, 2000) for x in [t[t.vecino_m >= m]]])
    guardar(res, RES_Z / "lobulos_resumen.csv", 1)
    print(t.round(2).to_string(index=False), "\n\n", res.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
