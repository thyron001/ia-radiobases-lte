"""CV espacial por bloques de 2 km SIN fuga (buffer de 500 m), 4 escenarios, varias repeticiones.

Cada repetición = otro reparto de los bloques en 5 pliegues + otras muestras de pseudo-ausencias + otras semillas del RF,
común a los 4 escenarios (comparación en pareja). Guarda salidas/cv_espacial_repeticiones.csv y la probabilidad media de
cada escenario (prob_cv_<escenario>.npy, usada para los sitios recomendados). Con --control agrega la validación SIN
corrección (buffer 0) del escenario base, que reproduce la fuga detectada el 30-oct.

Uso:  python correr_cv_espacial.py [--reps 20] [--ratio 1] [--control]
"""
import argparse
import time

import numpy as np
import pandas as pd

import modelo_s6 as M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--ratio", type=int, default=1)
    ap.add_argument("--bosques", type=int, default=4)
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    D = M.Datos()
    print(f"celdas {D.n}: positivos {int(D.pos.sum())} (actual {int((D.pos & D.actual).sum())}), pseudo-ausencias "
          f"{int(D.neg.sum())}; torres {int(D.torre.sum())}", flush=True)
    filas, acum = [], {e: np.zeros(D.n) for e in M.ESCENARIOS}
    t0 = time.time()
    for r in range(a.reps):
        sem = M.SEMILLA + 100 * r
        pl = D.pliegues(sem)
        cache = [D.tapado(pl == k, 500) for k in range(5)]
        for esc in M.ESCENARIOS:
            prob = M.cv_espacial(D, esc, sem, 500, a.bosques, a.ratio, pliegue=pl, tap_cache=cache)
            acum[esc] += prob
            filas.append({"ratio": a.ratio, "rep": r, "escenario": esc, "validacion": "con buffer 500 m", **M.metricas(D, prob),
                          "positivos_vecinos_en_entrenamiento": M.auditar_fuga(D, esc, sem, 500)})
        if a.control:
            cache0 = [D.tapado(pl == k, 0) for k in range(5)]
            prob = M.cv_espacial(D, "E1_base", sem, 0, a.bosques, a.ratio, pliegue=pl, tap_cache=cache0)
            filas.append({"ratio": a.ratio, "rep": r, "escenario": "E1_base", "validacion": "sin buffer (con fuga)",
                          **M.metricas(D, prob), "positivos_vecinos_en_entrenamiento": M.auditar_fuga(D, "E1_base", sem, 0)})
        pd.DataFrame(filas).to_csv(M.SALIDAS / f"cv_espacial_repeticiones_ratio{a.ratio}.csv", index=False, encoding="utf-8-sig")
        u = pd.DataFrame(filas)
        u = u[(u.rep == r) & (u.validacion == "con buffer 500 m")]
        print(f"rep {r + 1}/{a.reps} · {(time.time() - t0) / 60:.1f} min · " +
              " | ".join(f"{e[:2]} AUCb={x.auc_base:.3f} c10={x.captura10_base:.2f}" for e, x in zip(u.escenario, u.itertuples())), flush=True)
    if a.ratio == 1:
        for esc, s in acum.items():
            np.save(M.SALIDAS / f"prob_cv_{esc}.npy", (s / a.reps).astype("float32"))


if __name__ == "__main__":
    main()
