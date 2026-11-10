"""Sitios recomendados por escenario (misma regla de la sesión 5) a partir de la probabilidad fuera de bloque promedio
de la CV espacial (prob_cv_<escenario>.npy = media de las repeticiones).

Regla de la sesión 5 (finalizar_modelo_sitios.recomendar): celdas con déficit 4G de las tres operadoras ≥ 50 % y a > 1 km
de toda radiobase, ordenadas por probabilidad, 15 sitios separados 1,5 km. El déficit 4G solo existe en la zona actual
(no hay mapas de cobertura de las parroquias nuevas), así que esa lista se arma sobre la zona actual. Para las parroquias
nuevas se agrega una lista SIN filtro de cobertura (solo > 1 km de toda torre), claramente marcada.

Salidas: salidas/sitios_recomendados_<escenario>.csv, salidas/sitios_nuevas_<escenario>.csv (solo escenarios ampliados) y
salidas/sitios_resumen.csv (candidatas, probabilidad media, coincidencia con E1 y con la lista de la sesión 5).
"""
import numpy as np
import pandas as pd

import modelo_s6 as M


def elegir(df, prob, cand_mask, n=15, sep=1500):
    cand = np.flatnonzero(cand_mask)
    cand = cand[np.argsort(-prob[cand])]
    sel = []
    xy = df[["x", "y"]].to_numpy()
    for i in cand:
        if all(np.hypot(*(xy[i] - xy[j])) >= sep for j in sel):
            sel.append(i)
        if len(sel) == n:
            break
    return np.array(sel, int), len(cand)


def main():
    D = M.Datos()
    df = D.df
    s5 = pd.read_csv(M.RAIZ / "sesion_5_con_vias" / "salidas" / "sitios_recomendados.csv", encoding="utf-8-sig")
    xy5 = s5[["rango", "id_celda"]].merge(df[["id_celda", "x", "y"]], on="id_celda")[["x", "y"]].to_numpy()
    cand_base = D.actual & (df.pct_deficit_todas.to_numpy() >= 50) & (df.dist_radiobase_m.to_numpy() > 1000)
    filas, listas = [], {}
    for esc in M.ESCENARIOS:
        prob = np.load(M.SALIDAS / f"prob_cv_{esc}.npy").astype(float)
        sel, ncand = elegir(df, prob, cand_base)
        listas[esc] = sel
        rec = df.iloc[sel][["id_celda", "parroquia", "lat", "lon", "dist_radiobase_m", "pct_deficit_todas", "altitud_media_m"]].copy()
        rec.insert(0, "rango", range(1, len(rec) + 1))
        rec["prob_sitio"] = prob[sel].round(4)
        rec["percentil_zona_actual"] = [(prob[D.actual] <= p).mean() * 100 for p in prob[sel]]
        rec.to_csv(M.SALIDAS / f"sitios_recomendados_{esc}.csv", index=False, encoding="utf-8-sig")
        fila = {"escenario": esc, "celdas_candidatas": ncand, "prob_media_top15": float(prob[sel].mean()),
                "parroquias_distintas": int(rec.parroquia.nunique()),
                "coinciden_con_sesion5_1km": int(sum((np.hypot(*(xy5 - df.iloc[i][["x", "y"]].to_numpy(float)).T) < 1000).any() for i in sel))}
        if M.ESCENARIOS[esc][0]:
            cand_n = ~D.actual & (df.dist_radiobase_m.to_numpy() > 1000)
            sn, nn = elegir(df, prob, cand_n)
            rn = df.iloc[sn][["id_celda", "parroquia", "lat", "lon", "dist_radiobase_m", "altitud_media_m"]].copy()
            rn.insert(0, "rango", range(1, len(rn) + 1))
            rn["prob_sitio"] = prob[sn].round(4)
            rn["nota"] = "sin filtro de cobertura 4G (no hay mapas)"
            rn.to_csv(M.SALIDAS / f"sitios_nuevas_{esc}.csv", index=False, encoding="utf-8-sig")
            fila["sitios_en_parroquias_nuevas_sin_filtro"] = int(len(sn))
            fila["prob_media_top15_nuevas"] = float(prob[sn].mean())
        filas.append(fila)
    e1 = listas["E1_base"]
    xy = df[["x", "y"]].to_numpy()
    for f in filas:
        s = listas[f["escenario"]]
        f["coinciden_con_E1_1km"] = int(sum((np.hypot(*(xy[e1] - xy[i]).T) < 1000).any() for i in s))
    pd.DataFrame(filas).to_csv(M.SALIDAS / "sitios_resumen.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(filas).round(3).to_string())


if __name__ == "__main__":
    main()
