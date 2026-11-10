"""Incertidumbre por el número de torres: bootstrap sobre las celdas con torre de la zona actual (40).

Las repeticiones de la CV solo mueven el reparto de bloques y el azar del RF; no reflejan que la evaluación descansa en
40 torres. Aquí se remuestrean las torres (con reposición, 5000 veces) y se recalculan sobre la probabilidad media de cada
escenario el AUC (torres frente a las celdas a > 500 m de toda torre, fijas) y la captura del 10 % superior; las
diferencias contra E1 se calculan con el mismo remuestreo (en pareja). Fuentes: prob_cv_<esc>.npy (CV espacial sin
fuga) y prob_pf_<esc>.npy (parroquia fuera).
Salida: salidas/bootstrap_torres.csv
"""
import numpy as np
import pandas as pd

import modelo_s6 as M

B = 5000


def contribuciones(D, prob):
    """Por torre: P(prob de pseudo-ausencia < prob de la torre) (+ ½ empates) y si cae en el 10 % superior de la zona actual."""
    cel = D.actual & ~np.isnan(prob)
    neg = np.sort(prob[D.ev & cel & ~D.torre])
    t = np.flatnonzero(D.ev & cel & D.torre)
    lo, hi = np.searchsorted(neg, prob[t], "left"), np.searchsorted(neg, prob[t], "right")
    a = (lo + 0.5 * (hi - lo)) / len(neg)
    corte = np.quantile(prob[cel], 0.9)
    return t, a, (prob[t] >= corte).astype(float)


def main():
    D = M.Datos()
    rng = np.random.default_rng(2026)
    filas = []
    for fuente, pref in [("CV espacial", "prob_cv"), ("Parroquia fuera", "prob_pf")]:
        res = {}
        for esc in M.ESCENARIOS:
            res[esc] = contribuciones(D, np.load(M.SALIDAS / f"{pref}_{esc}.npy").astype(float))
        t0 = res["E1_base"][0]
        idx = rng.integers(0, len(t0), (B, len(t0)))
        for esc, (t, a, c) in res.items():
            assert (t == t0).all()
            for met, v, v1 in [("auc", a, res["E1_base"][1]), ("captura10", c, res["E1_base"][2])]:
                est = v[idx].mean(1)
                dif = (v - v1)[idx].mean(1)
                filas.append({"fuente": fuente, "escenario": esc, "metrica": met, "estimado": v.mean(),
                              "ic95_inf": np.quantile(est, 0.025), "ic95_sup": np.quantile(est, 0.975),
                              "dif_vs_E1": (v - v1).mean(), "dif_ic95_inf": np.quantile(dif, 0.025),
                              "dif_ic95_sup": np.quantile(dif, 0.975), "P_dif_mayor_0": float((dif > 0).mean()),
                              "torres": len(t0)})
    r = pd.DataFrame(filas)
    r.to_csv(M.SALIDAS / "bootstrap_torres.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    print(r.round(3).to_string())


if __name__ == "__main__":
    main()
