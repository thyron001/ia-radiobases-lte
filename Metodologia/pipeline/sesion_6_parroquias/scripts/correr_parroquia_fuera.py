"""Prueba de dejar una parroquia fuera: cada parroquia se predice con modelos que no vieron ninguna de sus celdas ni las
que están a ≤ 500 m de ella. En los escenarios ampliados las parroquias nuevas también se dejan fuera una a una.
Guarda salidas/parroquia_fuera_metricas.csv (AUC/captura de la zona actual, repetición × escenario) y
salidas/parroquia_fuera_por_parroquia.csv (AUC, captura 10 % y percentil medio de las torres dentro de cada parroquia).

Uso:  python correr_parroquia_fuera.py [--reps 10]
"""
import argparse
import time

import numpy as np
import pandas as pd

import modelo_s6 as M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--solo_prob", action="store_true", help="no sobrescribe los CSV; solo guarda prob_pf_<escenario>.npy (para el bootstrap)")
    a = ap.parse_args()
    D = M.Datos()
    glob, parr = [], []
    acum = {e: np.zeros(D.n) for e in M.ESCENARIOS}
    t0 = time.time()
    for r in range(a.reps):
        sem = M.SEMILLA + 100 * r
        for esc in M.ESCENARIOS:
            prob = M.cv_parroquia(D, esc, sem, 500, 4, 1)
            acum[esc] += np.nan_to_num(prob, nan=-1)
            glob.append({"rep": r, "escenario": esc, **M.metricas(D, prob)})
            t = M.por_parroquia(D, prob)
            t.insert(0, "escenario", esc)
            t.insert(0, "rep", r)
            parr.append(t)
        print(f"rep {r + 1}/{a.reps} · {(time.time() - t0) / 60:.1f} min", flush=True)
        if not a.solo_prob:
            pd.DataFrame(glob).to_csv(M.SALIDAS / "parroquia_fuera_metricas.csv", index=False, encoding="utf-8-sig")
            pd.concat(parr).to_csv(M.SALIDAS / "parroquia_fuera_por_parroquia.csv", index=False, encoding="utf-8-sig")
    for esc, s in acum.items():      # probabilidad media de las repeticiones (NaN = celda no predicha en ese escenario)
        m = s / a.reps
        m[m < 0] = np.nan
        np.save(M.SALIDAS / f"prob_pf_{esc}.npy", m.astype("float32"))


if __name__ == "__main__":
    main()
