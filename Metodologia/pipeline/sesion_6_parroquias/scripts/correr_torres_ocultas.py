"""Prueba de torres ocultas (como la de las sesiones 3-5) para los 4 escenarios.

Se esconde una quinta parte de las torres de la zona actual (salen de la etiqueta y de dist_radiobase_m; las torres de las
parroquias nuevas se conservan), se predice fuera de bloque con buffer de 500 m y se mide en qué percentil quedan las
torres escondidas cuya celda es una pseudo-ausencia válida (> 500 m de toda otra torre). Mismos grupos de torres y mismos
pliegues en los 4 escenarios. Percentil respecto de las celdas de la zona actual (y respecto de todas las celdas).
Guarda salidas/torres_ocultas.csv (una fila por torre escondida × tanda × escenario).

Uso:  python correr_torres_ocultas.py [--tandas 3]
"""
import argparse
import time

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

import modelo_s6 as M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tandas", type=int, default=3)
    a = ap.parse_args()
    D = M.Datos()
    df = D.df
    tor = gpd.read_file(M.DATOS / "radiobases_lte_canton.gpkg", layer="sitios")
    sx, sy = tor.x.to_numpy(), tor.y.to_numpy()
    celdas = np.flatnonzero(D.torre & D.actual)
    pos0, neg0, torre0, dist0 = D.pos.copy(), D.neg.copy(), D.torre.copy(), df.dist_radiobase_m.to_numpy().copy()
    from modelo_sitios_comun import etiquetar
    filas, t0 = [], time.time()
    for t in range(a.tandas):
        grupo = np.random.default_rng(M.SEMILLA + t).permutation(len(celdas)) % 5
        for k in range(5):
            oculta = celdas[grupo == k]
            torre = torre0.copy()
            torre[oculta] = False
            fuera = np.zeros(len(tor), bool)
            for c in oculta:
                fuera |= (np.abs(sx - D.xy[c, 0]) <= 50) & (np.abs(sy - D.xy[c, 1]) <= 50)
            d2 = df.copy()
            d2["hay_radiobase"] = torre.astype(int)
            d2["dist_radiobase_m"] = cKDTree(np.c_[sx[~fuera], sy[~fuera]]).query(D.xy)[0]
            idx, y = etiquetar(d2, **M.ETIQUETA)
            D.pos[:], D.neg[:] = False, False
            D.pos[idx[y == 1]], D.neg[idx[y == 0]] = True, True
            elegibles = np.intersect1d(oculta, idx[y == 0])
            sem = M.SEMILLA + 10000 * t + 100 * k
            pl = D.pliegues(sem)
            cache = [D.tapado(pl == f, 500) for f in range(5)]
            for esc in M.ESCENARIOS:
                p = M.cv_espacial(D, esc, sem, 500, 3, 1, pliegue=pl, tap_cache=cache)
                for c in elegibles:
                    filas.append({"escenario": esc, "tanda": t, "grupo": k, "celda": int(c), "parroquia": D.parr[c],
                                  "prob": float(p[c]), "percentil_base": float((p[D.actual] <= p[c]).mean() * 100),
                                  "percentil_todas": float((p <= p[c]).mean() * 100)})
            print(f"tanda {t} grupo {k}: {len(elegibles)} torres · {(time.time() - t0) / 60:.1f} min", flush=True)
            pd.DataFrame(filas).to_csv(M.SALIDAS / "torres_ocultas.csv", index=False, encoding="utf-8-sig")
    D.pos[:], D.neg[:] = pos0, neg0


if __name__ == "__main__":
    main()
