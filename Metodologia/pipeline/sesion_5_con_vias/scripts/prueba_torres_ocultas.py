"""Prueba de torres ocultas (como la de las sesiones 3 y 4) para comparar dos conjuntos de variables.

Se esconde una quinta parte de las torres (salen de la etiqueta y de dist_radiobase_m), se predice fuera de
bloque con buffer de 500 m y 1 pseudo-ausencia por positivo, y se mira en qué percentil de la zona quedan.
Las vías de OSM no cambian al esconder una torre: si el modelo solo hubiera aprendido «el camino que llega a
la torre», esta prueba lo favorecería; por eso se corre también con las vías _b (sin caminos de servicio).

Uso:  python prueba_torres_ocultas.py            (corre S4_16, nuevo y nuevo_c)
"""
import json
import time

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from modelo_sitios_comun import METODOLOGIA, SALIDAS, SEMILLA, SESION4, cargar, etiquetar, prob_fuera_de_bloque

ETIQUETA = dict(buffer_negativos_m=500, radio_positivo_m=250)
RF = dict(n_estimators=300, max_depth=None, min_samples_leaf=5, max_features="sqrt", class_weight=None)
TANDAS, BOSQUES = 3, 5


def conjuntos():
    comp = json.loads((SALIDAS / "comparacion.json").read_text(encoding="utf-8"))
    return {"S4_16": SESION4, "ConVias_10_b": comp["ConVias_10_b"]["variables"],
            "ConVias_10_c": comp["ConVias_10_c"]["variables"], "SinVias_19": comp["SinVias_19"]["variables"]}


def main():
    t0 = time.time()
    df = cargar()
    xy = df[["x", "y"]].to_numpy()
    sitios = gpd.read_file(METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg",
                           layer="sitios").to_crs(32717)
    sx, sy = sitios.geometry.x.to_numpy(), sitios.geometry.y.to_numpy()
    celdas = np.flatnonzero(df.hay_radiobase == 1)
    sets = conjuntos()
    filas = []
    for t in range(TANDAS):
        grupo = np.random.default_rng(SEMILLA + t).permutation(len(celdas)) % 5
        for k in range(5):
            oculta = celdas[grupo == k]
            d2 = df.copy()
            d2.loc[oculta, "hay_radiobase"] = 0
            fuera = np.zeros(len(sitios), bool)
            for c in oculta:
                fuera |= (np.abs(sx - df.x[c]) <= 50) & (np.abs(sy - df.y[c]) <= 50)
            d2["dist_radiobase_m"] = cKDTree(np.c_[sx[~fuera], sy[~fuera]]).query(xy)[0]
            ii, yy = etiquetar(d2, **ETIQUETA)
            elegibles = np.intersect1d(oculta, ii[yy == 0])
            sem = SEMILLA + 10000 * t + 100 * k
            for nombre, pred in sets.items():
                p = prob_fuera_de_bloque(d2, pred, ETIQUETA, RF, 1, BOSQUES, buffer_m=500, semilla=sem)
                for c in elegibles:
                    filas.append({"conjunto": nombre, "tanda": t, "grupo": k, "celda": int(c), "prob": float(p[c]),
                                  "percentil": float((p <= p[c]).mean() * 100)})
            print(f"tanda {t} grupo {k}: {len(elegibles)} torres · {(time.time() - t0) / 60:.1f} min", flush=True)
    r = pd.DataFrame(filas)
    r.to_csv(SALIDAS / "prueba_torres_ocultas.csv", index=False, encoding="utf-8-sig")
    res = {}
    for nombre, g in r.groupby("conjunto", sort=False):
        res[nombre] = {"casos": len(g), "torres": int(g.celda.nunique()), "top5": float((g.percentil >= 95).mean()),
                       "top10": float((g.percentil >= 90).mean()), "top20": float((g.percentil >= 80).mean()),
                       "percentil_mediano": float(g.percentil.median())}
    (SALIDAS / "prueba_torres_ocultas.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(pd.DataFrame(res).T.round(3).to_string())


if __name__ == "__main__":
    main()
