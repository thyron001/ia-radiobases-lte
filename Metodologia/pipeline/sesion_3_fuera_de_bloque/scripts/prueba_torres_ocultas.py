"""Prueba de torres ocultas: ¿un buen sitio sin torre sobrevive a que su etiqueta sea 0?

Se esconde una quinta parte de las torres como si no existieran: salen de la etiqueta y de
dist_radiobase_m, así que ellas y su entorno pueden ser pseudo-ausencias, igual que un buen sitio
que todavía no tiene estación. Luego se mira en qué percentil de la zona quedan.

Compara predecir en muestra (cada celda con modelos que vieron su etiqueta) frente a predecir fuera
de bloque, con 10 o 1 ceros por cada 1 y con o sin buffer. Guarda prueba_torres_ocultas.csv/.json.

Uso:  python prueba_torres_ocultas.py
"""
import json
import time

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier

from modelo_sitios_comun import METODOLOGIA, SALIDAS, SEMILLA, cargar, etiquetar, prob_fuera_de_bloque

CONFIG = json.loads((SALIDAS / "config_final.json").read_text(encoding="utf-8"))
ETIQUETA = CONFIG["etiqueta_sin_ratio"]
RF = CONFIG["rf_final"]
PRED = CONFIG["predictores"]
TANDAS = 3
BOSQUES = 5
VARIANTES = {   # nombre: (forma, ceros por cada 1, buffer en m)
    "en_muestra_10": ("muestra", 10, 0),
    "en_muestra_1": ("muestra", 1, 0),
    "bloque_10": ("bloque", 10, 0),
    "bloque_1": ("bloque", 1, 0),
    "bloque_10_buffer500": ("bloque", 10, 500),
    "bloque_1_buffer500": ("bloque", 1, 500),
}


def en_muestra(df, ratio, bosques, semilla):
    """Predicción sobre las mismas celdas del entrenamiento."""
    idx, y = etiquetar(df, **ETIQUETA)
    pos, neg = idx[y == 1], idx[y == 0]
    X = df[PRED].to_numpy(float)
    suma = np.zeros(len(df))
    for r in range(bosques):
        rr = np.random.default_rng(semilla + r)
        nr = rr.choice(neg, size=min(len(neg), ratio * len(pos)), replace=False)
        m = RandomForestClassifier(random_state=semilla + r, n_jobs=-1, **RF).fit(
            X[np.r_[pos, nr]], np.r_[np.ones(len(pos), int), np.zeros(len(nr), int)])
        suma += m.predict_proba(X)[:, 1]
    return suma / bosques


def main():
    t0 = time.time()
    df = cargar()
    xy = df[["x", "y"]].to_numpy()
    sitios = gpd.read_file(METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg",
                           layer="sitios").to_crs(32717)
    sx, sy = sitios.geometry.x.to_numpy(), sitios.geometry.y.to_numpy()
    celdas = np.flatnonzero(df.hay_radiobase == 1)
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
            elegibles = np.intersect1d(oculta, ii[yy == 0])   # las que de verdad quedaron como 0
            if len(elegibles) == 0:
                continue
            sem = SEMILLA + 10000 * t + 100 * k
            for nombre, (forma, ratio, buffer_m) in VARIANTES.items():
                p = (en_muestra(d2, ratio, BOSQUES, sem) if forma == "muestra" else
                     prob_fuera_de_bloque(d2, PRED, ETIQUETA, RF, ratio, BOSQUES, buffer_m=buffer_m, semilla=sem))
                for c in elegibles:
                    filas.append({"variante": nombre, "tanda": t, "grupo": k, "celda": int(c), "prob": float(p[c]),
                                  "percentil": float((p <= p[c]).mean() * 100)})
            print(f"tanda {t} grupo {k}: {len(elegibles)} torres · {(time.time() - t0) / 60:.1f} min", flush=True)
    r = pd.DataFrame(filas)
    r.to_csv(SALIDAS / "prueba_torres_ocultas.csv", index=False, encoding="utf-8-sig")
    res = {}
    for nombre, g in r.groupby("variante", sort=False):
        res[nombre] = {"casos": len(g), "torres": int(g.celda.nunique()), "top5": float((g.percentil >= 95).mean()),
                       "top10": float((g.percentil >= 90).mean()), "top20": float((g.percentil >= 80).mean()),
                       "percentil_mediano": float(g.percentil.median()), "prob_mediana": float(g.prob.median())}
    (SALIDAS / "prueba_torres_ocultas.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(pd.DataFrame(res).T.round(3).to_string())


if __name__ == "__main__":
    main()
