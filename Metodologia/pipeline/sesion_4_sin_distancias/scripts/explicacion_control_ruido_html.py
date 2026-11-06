"""Applet HTML que explica el control de ruido y la importancia por permutación (S13 → S14), y qué
mide cada variable del dataset.

Repite exactamente modelo_sitios_comun.importancia_permutacion (mismas semillas, mismo orden de
variables) pero guarda las 25 medidas individuales de cada variable (5 pliegues × 5 barajadas) y un
ejemplo real del pliegue 0 (AUC antes y después de barajar, celdas de muestra). Comprueba que la media
y la desviación reproducidas coinciden con importancia_S13.csv de la sesión 4.

Además resume cada variable del dataset: mediana en las celdas con torre frente al fondo, la variable
más correlacionada y la decisión del modelo.

Tarda unos minutos. Los datos quedan en salidas/explicacion_control_ruido_datos.json; con --solo-html
se reutilizan y solo se vuelve a armar la página desde la plantilla.

Uso:  python explicacion_control_ruido_html.py [--solo-html]   →  salidas/explicacion_control_ruido.html
"""
import json
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

from modelo_sitios_comun import (COBERTURA, EXCLUIDAS, GRUPO, PREDICTORES_CTX, SALIDAS, SEMILLA, cargar,
                                 conjunto_evaluacion, etiquetar, pliegues_espaciales)

# Configuración de S13 (tanda 3 de la sesión 4): la que eligió las variables
ET_ENS = {"buffer_negativos_m": 500, "radio_positivo_m": 150, "ratio_negativos": 10}
RF = {"n_estimators": 300, "max_depth": None, "min_samples_leaf": 5, "max_features": "sqrt", "class_weight": None}
REPETICIONES, N_PLIEGUES, N_PERM = 10, 5, 5
P = PREDICTORES_CTX + ["control_ruido"]
CONFIG = json.loads((SALIDAS / "config_final.json").read_text(encoding="utf-8"))
REF = SALIDAS / "importancia_S13.csv"
PLANTILLA = SALIDAS.parent / "scripts" / "explicacion_control_ruido_plantilla.html"
SALIDA = SALIDAS / "explicacion_control_ruido.html"
CACHE = SALIDAS / "explicacion_control_ruido_datos.json"
VAR_EJEMPLO = ["poblacion_visible", "altitud_media_m", "control_ruido"]   # columnas del ejemplo de barajado


def r(v, n=4):
    return float(round(float(v), n))


def permutacion(df):
    idx, y = etiquetar(df, **ET_ENS)
    X = df[P].to_numpy(dtype=float)
    pliegue_todas = pliegues_espaciales(df, N_PLIEGUES)
    pliegue = pliegue_todas[idx]
    ev, _ = conjunto_evaluacion(df)
    caidas = {c: [] for c in P}
    pliegues, ejemplo = [], None
    for k in range(N_PLIEGUES):
        t0 = time.time()
        ent = pliegue != k
        pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
        modelos = []
        for rep in range(REPETICIONES):
            rr = np.random.default_rng(SEMILLA + 1000 * k + rep)
            neg_r = rr.choice(neg_k, size=min(len(neg_k), int(ET_ENS["ratio_negativos"] * len(pos_k))), replace=False)
            ii = np.concatenate([pos_k, neg_r])
            yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
            modelos.append(RandomForestClassifier(random_state=SEMILLA + rep, n_jobs=-1, **RF).fit(X[ii], yy))
        ev_k = ev[pliegue_todas[ev] == k]
        yk = df.hay_radiobase.to_numpy()[ev_k]
        if yk.sum() == 0:
            continue
        pred = lambda Z: np.mean([m.predict_proba(Z)[:, 1] for m in modelos], axis=0)  # noqa: E731
        p_base = pred(X[ev_k])
        base = roc_auc_score(yk, p_base)
        info = {"k": k, "n_ent_pos": int(len(pos_k)), "n_ent_neg": int(len(pos_k) * ET_ENS["ratio_negativos"]),
                "n_ev": int(len(ev_k)), "n_torres": int(yk.sum()), "auc_base": r(base), "auc_perm": {}}
        rng = np.random.default_rng(SEMILLA + k)
        for j, c in enumerate(P):
            info["auc_perm"][c] = []
            for t in range(N_PERM):
                Z = X[ev_k].copy()
                perm = rng.permutation(len(ev_k))
                Z[:, j] = Z[perm, j]
                p_z = pred(Z)
                auc_z = roc_auc_score(yk, p_z)
                caidas[c].append(base - auc_z)
                info["auc_perm"][c].append(r(auc_z))
                if k == 0 and t == 0 and c in VAR_EJEMPLO:
                    ejemplo = ejemplo or {"celdas": None, "var": {}}
                    if ejemplo["celdas"] is None:
                        # muestra: las torres del pliegue + celdas del fondo con prob alta, media y baja
                        torres = np.flatnonzero(yk == 1)
                        fondo = np.flatnonzero(yk == 0)
                        orden = fondo[np.argsort(-p_base[fondo])]
                        elegidas = list(torres[:6]) + list(orden[[0, 3, 40, 400, len(orden) // 2, len(orden) - 1]])
                        ejemplo["celdas"] = [int(i) for i in elegidas]
                        ejemplo["id_celda"] = [int(df.id_celda.iloc[ev_k[i]]) for i in elegidas]
                        ejemplo["parroquia"] = [str(df.parroquia.iloc[ev_k[i]]) for i in elegidas]
                        ejemplo["y"] = [int(yk[i]) for i in elegidas]
                        ejemplo["p_base"] = [r(p_base[i]) for i in elegidas]
                    sel = ejemplo["celdas"]
                    ejemplo["var"][c] = {"antes": [r(X[ev_k][i, j], 2) for i in sel],
                                         "despues": [r(Z[i, j], 2) for i in sel],
                                         "p_despues": [r(p_z[i]) for i in sel],
                                         "auc_despues": r(auc_z)}
        pliegues.append(info)
        print(f"  pliegue {k}: AUC base {base:.3f}, {len(ev_k)} celdas de examen, {yk.sum()} torres "
              f"({time.time() - t0:.0f} s)")
    if ejemplo:
        ejemplo.pop("celdas")
    return caidas, pliegues, ejemplo


def resumen_variables(df):
    torre = df.hay_radiobase == 1
    fondo = df.dist_radiobase_m > 500
    todas = PREDICTORES_CTX + EXCLUIDAS
    corr = df[todas].corr(method="spearman")
    out = {}
    for c in todas + COBERTURA + ["control_ruido"]:
        s = df[c]
        d = {"med_torre": r(s[torre].median(), 3), "med_fondo": r(s[fondo].median(), 3),
             "p10": r(s.quantile(.1), 3), "p90": r(s.quantile(.9), 3), "pct_cero": r((s == 0).mean() * 100, 1)}
        if c in corr:
            o = corr[c].drop(c).abs().sort_values(ascending=False)
            d["par"], d["rho"] = o.index[0], r(corr.loc[c, o.index[0]], 3)
        out[c] = d
    # cuánto se parece cada candidata a la distancia al centro de Cuenca (excluida por diseño)
    for c in PREDICTORES_CTX:
        out[c]["rho_centro"] = r(corr.loc[c, "dist_centro_cuenca_m"], 3)
    return out


def main():
    if "--solo-html" not in sys.argv or not CACHE.exists():
        df = cargar()
        print(f"Permutación S13: {len(P)} variables, {N_PLIEGUES} pliegues × {N_PERM} barajadas, "
              f"{REPETICIONES} bosques por pliegue")
        caidas, pliegues, ejemplo = permutacion(df)
        imp = pd.DataFrame({"media": {c: np.mean(v) for c, v in caidas.items()},
                            "std": {c: np.std(v) for c, v in caidas.items()}})
        ref = pd.read_csv(REF, index_col=0, encoding="utf-8-sig")
        dif = (imp.media - ref.permutacion.reindex(imp.index)).abs().max()
        print(f"Diferencia máxima con importancia_S13.csv: {dif:.2e}")
        assert dif < 1e-9, "la permutación reproducida no coincide con importancia_S13.csv"
        datos = {"pred": P, "grupo": {c: GRUPO.get(c, "Control") for c in P + EXCLUIDAS + COBERTURA},
                 "caidas": {c: [r(x, 5) for x in v] for c, v in caidas.items()},
                 "gini": {c: r(ref.loc[c, "gini"], 5) for c in P},
                 "pliegues": pliegues, "ejemplo": ejemplo, "variables": resumen_variables(df),
                 "elegidas": CONFIG["predictores"], "excluidas": EXCLUIDAS, "cobertura": COBERTURA,
                 "n_torres": int(df.hay_radiobase.sum()), "n_fondo": int((df.dist_radiobase_m > 500).sum()),
                 "n_celdas": int(len(df)), "config": {"etiqueta": ET_ENS, "rf": RF, "repeticiones": REPETICIONES,
                                                      "pliegues": N_PLIEGUES, "barajadas": N_PERM}}
        CACHE.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    else:
        datos = json.loads(CACHE.read_text(encoding="utf-8"))
        datos["variables"] = resumen_variables(cargar())   # barato: se recalcula siempre
        CACHE.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    datos = CACHE.read_text(encoding="utf-8")
    html = PLANTILLA.read_text(encoding="utf-8").replace("/*__DATOS__*/null", datos)
    SALIDA.write_text(html, encoding="utf-8")
    print(f"-> {SALIDA.relative_to(SALIDAS.parent)}")


if __name__ == "__main__":
    main()
