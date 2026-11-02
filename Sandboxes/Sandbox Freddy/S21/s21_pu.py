"""S21 · PU learning en dos pasos (negativos confiables) sobre la configuración S16.

Prueba aislada: lee el dataset y las funciones del pipeline (Metodologia/pipeline/scripts) pero
no escribe nada en el repositorio. Todas las salidas quedan en S21/resultados/.

Qué cambia respecto de S16: antes de entrenar, en cada pliegue espacial se puntúa todo el fondo
con una validación interna por bloques y se quitan de la lista de negativos las celdas que se
parecen tanto a las celdas con torre como las propias torres (umbral = percentil p de la
probabilidad fuera de muestra de los positivos). El resto del modelo es igual a S16.

Corridas:
    S16_repro       S16 tal como está en el repositorio (pool de negativos fijo de 10 por positivo)
    S16_pool        S16 sorteando los negativos de todo el fondo a > 500 m (sin filtro PU)
    S21_pu_pXX      S16_pool + filtro PU con umbral en el percentil XX de los positivos

Uso:
    python s21_pu.py simulaciones     # S16_repro, S16_pool y S21 con 4 umbrales (CV espacial)
    python s21_pu.py extra            # S21 con umbrales en los percentiles 50 y 75
    python s21_pu.py robustez 50      # 5 particiones espaciales y validación por parroquia (percentil elegido)
    python s21_pu.py final 50         # modelo final con todos los datos y 15 sitios recomendados
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score, roc_auc_score, roc_curve)

REPO_SCRIPTS = Path(__file__).resolve().parents[3] / "Metodologia" / "pipeline" / "scripts"
sys.path.insert(0, str(REPO_SCRIPTS))
from modelo_sitios_comun import (SALIDAS, SEMILLA, boyce, captura, cargar, conjunto_evaluacion,  # noqa: E402
                                 crear_modelo, etiquetar)

AQUI = Path(__file__).resolve().parent
RES = AQUI / "resultados"
CONFIG = json.loads((SALIDAS / "config_final.json").read_text(encoding="utf-8"))
P_SIM = CONFIG["predictores"] + ["control_ruido"]          # igual que S16 en entrenar_modelo_sitios.py
P_FINAL = CONFIG["predictores"]                              # igual que el modelo final
RF = CONFIG["rf_final"]
ETIQUETA = CONFIG["etiqueta_sin_ratio"]                      # positivos 250 m, negativos > 500 m
RATIO = CONFIG["ratio_negativos"]                            # 10 negativos por positivo
PERCENTILES = (1, 5, 10, 25)
PERCENTILES_EXTRA = (50, 75)
PU_FINAL = int(sys.argv[2]) if len(sys.argv) > 2 else 5      # percentil del modelo final


def ensamble(X, pos, neg, n_bosques, semilla):
    """Lista de bosques; cada uno con todos los positivos y un sorteo distinto de negativos."""
    modelos = []
    for r in range(n_bosques):
        rr = np.random.default_rng(semilla + r)
        neg_r = rr.choice(neg, size=min(len(neg), RATIO * len(pos)), replace=False)
        ii = np.concatenate([pos, neg_r])
        yy = np.concatenate([np.ones(len(pos), int), np.zeros(len(neg_r), int)])
        modelos.append(crear_modelo(RF, SEMILLA + r).fit(X[ii], yy))
    return modelos


def predecir(modelos, Z):
    return np.mean([m.predict_proba(Z)[:, 1] for m in modelos], axis=0)


def filtro_pu(df, X, pos, neg, percentil, n_bosques, semilla, n_internos=3):
    """Pasos 1 y 2 de la S21. Puntúa positivos y fondo con una validación interna por bloques de
    2 km (cada celda la puntúa un ensamble que no vio su bloque) y devuelve los negativos
    confiables, las celdas quitadas, el umbral y las puntuaciones."""
    bloque = df.bloque_2km.to_numpy()
    bl = np.unique(bloque[np.concatenate([pos, neg])])
    asign = dict(zip(bl, np.random.default_rng(semilla).permutation(len(bl)) % n_internos))
    f_pos = np.array([asign[b] for b in bloque[pos]])
    f_neg = np.array([asign[b] for b in bloque[neg]])
    s_pos, s_neg = np.zeros(len(pos)), np.zeros(len(neg))
    for j in range(n_internos):
        modelos = ensamble(X, pos[f_pos != j], neg[f_neg != j], n_bosques, semilla + 10 * j)
        s_pos[f_pos == j] = predecir(modelos, X[pos[f_pos == j]])
        s_neg[f_neg == j] = predecir(modelos, X[neg[f_neg == j]])
    umbral = float(np.percentile(s_pos, percentil))
    confiable = s_neg < umbral
    return neg[confiable], neg[~confiable], umbral, s_pos, s_neg


def simular(df, nombre, predictores, pool, pu=None, cv="espacial", n_pliegues=5, repeticiones=10,
            semilla_cv=SEMILLA, guardar=True, descripcion=""):
    """Misma validación y métricas que simular() del pipeline, con dos agregados:
    ``pool`` = "fijo" (S16 original: 10 negativos por positivo sorteados una vez para toda la zona)
    o "completo" (todo el fondo a > 500 m), y ``pu`` = percentil del filtro de negativos confiables."""
    if pool == "fijo":
        idx, y = etiquetar(df, **ETIQUETA, ratio_negativos=RATIO)
    else:
        idx, y = etiquetar(df, **ETIQUETA)
    X = df[predictores].to_numpy(dtype=float)
    rng = np.random.default_rng(semilla_cv)
    if cv == "espacial":
        bloques = np.unique(df.bloque_2km)
        asign = dict(zip(bloques, rng.permutation(len(bloques)) % n_pliegues))
        pliegue_todas = df.bloque_2km.map(asign).to_numpy()
    else:
        parrs = sorted(df.parroquia.unique())
        pliegue_todas = df.parroquia.map({p: i for i, p in enumerate(parrs)}).to_numpy()
        n_pliegues = len(parrs)
    pliegue = pliegue_todas[idx]
    prob = np.zeros(len(df))
    veces_quitada = np.zeros(len(df), int)
    veces_candidata = np.zeros(len(df), int)
    detalle = []
    for k in range(n_pliegues):
        ent = pliegue != k
        pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
        info = {"pliegue": k, "positivos": int(len(pos_k)), "fondo_disponible": int(len(neg_k))}
        if pu is not None:
            neg_ok, neg_fuera, umbral, _, _ = filtro_pu(df, X, pos_k, neg_k, pu, repeticiones, SEMILLA + 500 * k)
            veces_candidata[neg_k] += 1
            veces_quitada[neg_fuera] += 1
            info.update({"umbral": umbral, "quitadas": int(len(neg_fuera)), "confiables": int(len(neg_ok))})
            neg_k = neg_ok
        detalle.append(info)
        todas_k = pliegue_todas == k
        modelos = ensamble(X, pos_k, neg_k, repeticiones, SEMILLA + 1000 * k)
        prob[todas_k] = predecir(modelos, X[todas_k])
    prob = prob + np.random.default_rng(SEMILLA).uniform(0, 1e-9, len(prob))

    ev, y_ev = conjunto_evaluacion(df)
    p_ev = prob[ev]
    auc = roc_auc_score(y_ev, p_ev)
    corte10 = float(np.quantile(prob, 0.90))
    mc = confusion_matrix(y_ev, (p_ev >= corte10).astype(int), labels=[0, 1])
    fpr, tpr, _ = roc_curve(y_ev, p_ev)
    b, pe = boyce(prob, df)
    res = {
        "nombre": nombre, "descripcion": descripcion, "cv": cv, "pool": pool, "pu_percentil": pu,
        "predictores": predictores, "etiqueta": {**ETIQUETA, "ratio_negativos": RATIO},
        "rf": RF, "repeticiones": repeticiones, "semilla_cv": semilla_cv,
        "n_pos": int(y.sum()), "n_neg": int((1 - y).sum()), "pliegues": detalle,
        "auc": float(auc), "ap": float(average_precision_score(y_ev, p_ev)), "base_ap": float(y_ev.mean()),
        "matriz": mc.tolist(), "f1": float(f1_score(y_ev, (p_ev >= corte10).astype(int))),
        "captura_top5": captura(prob, df, 0.05), "captura_top10": captura(prob, df, 0.10),
        "captura_top20": captura(prob, df, 0.20), "boyce": b, "boyce_pe": pe,
        "roc": {"fpr": fpr[::max(1, len(fpr) // 300)].round(4).tolist(),
                "tpr": tpr[::max(1, len(tpr) // 300)].round(4).tolist()},
    }
    if guardar:
        RES.mkdir(parents=True, exist_ok=True)
        (RES / f"{nombre}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        np.save(RES / f"{nombre}_prob.npy", prob.astype("float32"))
        if pu is not None:
            np.save(RES / f"{nombre}_quitada.npy", np.divide(veces_quitada, np.maximum(veces_candidata, 1)))
    quit = sum(d.get("quitadas", 0) for d in detalle)
    print(f"{nombre:<24} AUC={auc:.3f} captura5/10/20={res['captura_top5']:.2f}/{res['captura_top10']:.2f}/"
          f"{res['captura_top20']:.2f} Boyce={b:.2f} quitadas(suma pliegues)={quit}", flush=True)
    return res


def simulaciones(df):
    simular(df, "S16_repro", P_SIM, "fijo",
            descripcion="S16 tal como se corrió en el repositorio: control de reproducción.")
    simular(df, "S16_pool", P_SIM, "completo",
            descripcion="S16 sorteando los negativos de todo el fondo a más de 500 m (sin filtro).")
    for p in PERCENTILES:
        simular(df, f"S21_pu_p{p:02d}", P_SIM, "completo", pu=p,
                descripcion=f"S16_pool + filtro PU: se quitan del fondo las celdas que puntúan por encima del "
                            f"percentil {p} de las torres.")


def extra(df):
    for p in PERCENTILES_EXTRA:
        simular(df, f"S21_pu_p{p:02d}", P_SIM, "completo", pu=p,
                descripcion=f"S16_pool + filtro PU: se quitan del fondo las celdas que puntúan por encima del "
                            f"percentil {p} de las torres.")


def robustez(df):
    filas = []
    for nombre, pu in (("S16_pool", None), (f"S21_pu_p{PU_FINAL:02d}", PU_FINAL)):
        for semilla in (1, 2, 3, 4, 5):
            r = simular(df, f"estab_{nombre}_{semilla}", P_SIM, "completo", pu=pu, semilla_cv=semilla, guardar=False)
            filas.append({"sim": nombre, "semilla": semilla, "auc": r["auc"], "captura_top10": r["captura_top10"],
                          "captura_top20": r["captura_top20"], "boyce": r["boyce"]})
        simular(df, f"{nombre}_parroquia", P_SIM, "completo", pu=pu, cv="parroquia")
    pd.DataFrame(filas).to_csv(RES / "estabilidad.csv", index=False, encoding="utf-8-sig")


def recomendar(df, prob, n=15, separacion_m=1500):
    """Igual que finalizar_modelo_sitios.recomendar()."""
    cand = df[(df.pct_deficit_todas >= 50) & (df.dist_radiobase_m > 1000)].copy()
    cand["prob_sitio"] = prob[cand.index]
    cand = cand.sort_values("prob_sitio", ascending=False)
    elegidos = []
    for i, r in cand.iterrows():
        if all(np.hypot(r.x - df.x[j], r.y - df.y[j]) >= separacion_m for j in elegidos):
            elegidos.append(i)
        if len(elegidos) == n:
            break
    rec = df.loc[elegidos].copy()
    rec["prob_sitio"] = prob[elegidos]
    rec["percentil_zona"] = [float((prob <= p).mean() * 100) for p in rec.prob_sitio]
    rec.insert(0, "rango", range(1, len(rec) + 1))
    return rec


def final(df):
    """Modelo final con todas las celdas (20 bosques, 21 variables), como finalizar_modelo_sitios.py,
    con y sin el filtro PU. El filtro usa una validación interna de 5 pliegues por bloques."""
    idx, y = etiquetar(df, **ETIQUETA)
    X = df[P_FINAL].to_numpy(float)
    pos, neg = idx[y == 1], idx[y == 0]
    n = CONFIG["repeticiones_final"]
    prob16 = predecir(ensamble(X, pos, neg, n, SEMILLA), X)
    neg_ok, neg_fuera, umbral, s_pos, s_neg = filtro_pu(df, X, pos, neg, PU_FINAL, 10, SEMILLA, n_internos=5)
    prob21 = predecir(ensamble(X, pos, neg_ok, n, SEMILLA), X)
    rep = pd.read_csv(SALIDAS / "prediccion_celdas.csv", encoding="utf-8-sig")
    cols = ["rango", "id_celda", "parroquia", "barrio_cercano", "lat", "lon", "x", "y", "prob_sitio",
            "percentil_zona", "pct_deficit_todas", "dist_radiobase_m"]
    rec16, rec21 = recomendar(df, prob16), recomendar(df, prob21)
    rec16[cols].to_csv(RES / "sitios_S16_final.csv", index=False, encoding="utf-8-sig")
    rec21[cols].to_csv(RES / "sitios_S21_final.csv", index=False, encoding="utf-8-sig")
    puntuacion = pd.Series(np.nan, index=df.index)
    puntuacion[neg] = s_neg
    puntuacion[pos] = s_pos
    out = df[["id_celda", "x", "y", "lon", "lat", "parroquia", "hay_radiobase", "dist_radiobase_m",
              "dist_area_urbana_m", "pct_deficit_todas"]].copy()
    out["prob_S16"] = prob16.round(5)
    out["prob_S21"] = prob21.round(5)
    out["puntuacion_fondo"] = puntuacion.round(5)
    out["rol"] = "fuera del entrenamiento"
    out.loc[pos, "rol"] = "positivo"
    out.loc[neg_ok, "rol"] = "negativo confiable"
    out.loc[neg_fuera, "rol"] = "quitada (se parece a torre)"
    out.to_csv(RES / "celdas_final.csv", index=False, encoding="utf-8-sig")
    d = np.hypot(rec16.x.to_numpy()[:, None] - rec21.x.to_numpy()[None, :],
                 rec16.y.to_numpy()[:, None] - rec21.y.to_numpy()[None, :])
    resumen = {"percentil": PU_FINAL, "umbral": umbral, "positivos": int(len(pos)), "fondo": int(len(neg)), "quitadas": int(len(neg_fuera)),
               "confiables": int(len(neg_ok)), "puntuacion_positivos_p5_25_50_75": np.percentile(s_pos, [5, 25, 50, 75]).tolist(),
               "repro_vs_repositorio_corr": float(np.corrcoef(prob16, rep.prob_sitio)[0, 1]),
               "sitios_comunes": int(len(set(rec16.id_celda) & set(rec21.id_celda))),
               "sitios_S21_a_1km_de_un_S16": int((d.min(axis=0) <= 1000).sum())}
    (RES / "final_resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    t0 = time.time()
    RES.mkdir(parents=True, exist_ok=True)
    globals()[sys.argv[1]](cargar())
    print(f"listo en {time.time() - t0:.0f} s")
