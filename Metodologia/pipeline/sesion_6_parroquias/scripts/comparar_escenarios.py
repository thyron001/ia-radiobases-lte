"""Tabla comparativa de los 4 escenarios: salidas/comparacion_escenarios.csv (+ comparacion_pareada.csv).

Junta: CV espacial sin fuga (ratio 1 y sensibilidad con 10 pseudo-ausencias por positivo), control con fuga, parroquia fuera,
torres ocultas y sitios recomendados. Todas las cifras son media ± desviación entre repeticiones; las diferencias contra E1
se calculan repetición a repetición (mismos pliegues y semillas) y se da cuántas repeticiones mejoran.

Uso:  python comparar_escenarios.py
"""
import numpy as np
import pandas as pd

import modelo_s6 as M

S = M.SALIDAS
NOMBRE = {"E1_base": "E1 base (11 parroquias)", "E2_ampliada": "E2 ampliada (+8 parroquias)",
          "E3_base_sinNP": "E3 base sin Nulti/Paccha", "E4_ampliada_sinNP": "E4 ampliada sin Nulti/Paccha"}


def ms(x, d=3):
    return f"{np.nanmean(x):.{d}f} ± {np.nanstd(x, ddof=1):.{d}f}"


def main():
    cv = pd.read_csv(S / "cv_espacial_repeticiones_ratio1.csv")
    con = cv[cv.validacion == "con buffer 500 m"]
    fuga = cv[cv.validacion != "con buffer 500 m"]
    lo = pd.read_csv(S / "parroquia_fuera_metricas.csv")
    oc = pd.read_csv(S / "torres_ocultas.csv")
    sit = pd.read_csv(S / "sitios_resumen.csv").set_index("escenario")
    try:
        c10 = pd.read_csv(S / "cv_espacial_repeticiones_ratio10.csv")
    except FileNotFoundError:
        c10 = None
    D = M.Datos()
    filas, pareada = [], []
    for esc in M.ESCENARIOS:
        pool = D.pool(esc)
        f = {"escenario": esc, "descripcion": NOMBRE[esc], "entrenamiento_positivos": int((pool & D.pos).sum()),
             "entrenamiento_pseudoausencias_disponibles": int((pool & D.neg).sum())}
        a = con[con.escenario == esc]
        for k, n in [("auc_base", "cv_auc_zona_actual"), ("captura10_base", "cv_captura10_zona_actual"),
                     ("auc_base_sin_NP", "cv_auc_zona_actual_sin_NP"), ("auc_nueva", "cv_auc_parroquias_nuevas"),
                     ("captura10_nueva", "cv_captura10_parroquias_nuevas"), ("auc_todas", "cv_auc_zona_ampliada"),
                     ("captura10_todas", "cv_captura10_zona_ampliada")]:
            f[n] = ms(a[k])
            f[n + "_media"], f[n + "_sd"] = a[k].mean(), a[k].std(ddof=1)
        f["cv_repeticiones"] = len(a)
        b = lo[lo.escenario == esc]
        for k, n in [("auc_base", "pf_auc_zona_actual"), ("captura10_base", "pf_captura10_zona_actual")]:
            f[n] = ms(b[k])
            f[n + "_media"], f[n + "_sd"] = b[k].mean(), b[k].std(ddof=1)
        o = oc[oc.escenario == esc]
        f["ocultas_torres_casos"] = len(o)
        for u, n in [(95, "top5"), (90, "top10"), (80, "top20")]:
            f[f"ocultas_{n}_pct"] = round(100 * (o.percentil_base >= u).mean(), 1)
        f["ocultas_percentil_mediano"] = round(o.percentil_base.median(), 1)
        if c10 is not None:
            d10 = c10[c10.escenario == esc]
            f["ratio10_auc_zona_actual"] = ms(d10.auc_base)
            f["ratio10_captura10_zona_actual"] = ms(d10.captura10_base)
        prob = np.load(S / f"prob_cv_{esc}.npy").astype(float)
        np_m = np.isin(D.parr, M.NP)
        f["np_pct_celdas_en_top10_zona_actual"] = round(100 * float((prob[np_m] >= np.quantile(prob[D.actual], 0.9)).mean()), 2)
        f["np_percentil_medio_zona_actual"] = round(float(np.mean([(prob[D.actual] <= v).mean() * 100 for v in prob[np_m][::10]])), 1)
        for k in ["celdas_candidatas", "prob_media_top15", "coinciden_con_E1_1km", "coinciden_con_sesion5_1km"]:
            f["sitios_" + k] = sit.loc[esc, k]
        filas.append(f)
        # diferencias pareadas contra E1
        if esc != "E1_base":
            e1 = con[con.escenario == "E1_base"].set_index("rep")
            ee = a.set_index("rep")
            for k in ["auc_base", "captura10_base", "auc_base_sin_NP"]:
                d = (ee[k] - e1[k])
                pareada.append({"escenario": esc, "validacion": "CV espacial", "metrica": k, "diferencia_media": d.mean(),
                                "diferencia_sd": d.std(ddof=1), "repeticiones_mejores": int((d > 0).sum()),
                                "repeticiones": len(d), "ic95_inf": d.mean() - 2.093 * d.std(ddof=1) / np.sqrt(len(d)),
                                "ic95_sup": d.mean() + 2.093 * d.std(ddof=1) / np.sqrt(len(d))})
            l1 = lo[lo.escenario == "E1_base"].set_index("rep")
            ll = b.set_index("rep")
            for k in ["auc_base", "captura10_base"]:
                d = ll[k] - l1[k]
                pareada.append({"escenario": esc, "validacion": "parroquia fuera", "metrica": k, "diferencia_media": d.mean(),
                                "diferencia_sd": d.std(ddof=1), "repeticiones_mejores": int((d > 0).sum()),
                                "repeticiones": len(d), "ic95_inf": d.mean() - 2.262 * d.std(ddof=1) / np.sqrt(len(d)),
                                "ic95_sup": d.mean() + 2.262 * d.std(ddof=1) / np.sqrt(len(d))})
    tabla = pd.DataFrame(filas)
    tabla.to_csv(S / "comparacion_escenarios.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(pareada).to_csv(S / "comparacion_pareada.csv", index=False, encoding="utf-8-sig")
    # control: fuga
    ctl = pd.concat([con[con.escenario == "E1_base"].assign(validacion="E1 con corrección (buffer 500 m)"),
                     fuga.assign(validacion="E1 sin corrección (con fuga)")])
    resumen = ctl.groupby("validacion").agg(auc_media=("auc_base", "mean"), auc_sd=("auc_base", "std"),
                                            captura10_media=("captura10_base", "mean"), captura10_sd=("captura10_base", "std"),
                                            positivos_vecinos_en_entrenamiento=("positivos_vecinos_en_entrenamiento", "mean"))
    resumen.to_csv(S / "control_fuga.csv", encoding="utf-8-sig")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(tabla.drop(columns=[c for c in tabla if c.endswith(("_media", "_sd"))]).T.to_string())
    print(pd.DataFrame(pareada).round(4).to_string())
    print(resumen.round(3).to_string())


if __name__ == "__main__":
    main()
