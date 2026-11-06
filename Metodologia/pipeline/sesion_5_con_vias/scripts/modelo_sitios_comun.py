"""Funciones comunes del modelo de sitios LTE (presencia / pseudo-ausencia con Random Forest).

La etiqueta no sale de ninguna fórmula: 1 = celda con una radiobase LTE real, 0 = celda de la
zona lejos de toda radiobase (pseudo-ausencia). Lo usan entrenar_modelo_sitios.py y
reporte_modelo_sitios.py.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_recall_curve, roc_auc_score, roc_curve)
from sklearn.model_selection import GroupKFold

METODOLOGIA = Path(__file__).resolve().parents[3]
DATASET = METODOLOGIA / "pipeline" / "sesion_5_con_vias" / "datos" / "dataset_sesion5.csv"
SALIDAS = METODOLOGIA / "pipeline" / "sesion_5_con_vias" / "salidas"
SEMILLA = 42

TERRENO = ["altitud_media_m", "altitud_max_m", "altitud_min_m", "desnivel_celda_m", "pendiente_media_deg",
           "pendiente_max_deg", "tpi_300m", "tpi_1000m", "prominencia_2km_m", "bajo_cumbre_2km_m",
           "rugosidad_330m_m"]
VISIBILIDAD = ["area_visible_km2", "poblacion_visible"]
POBLACION = ["poblacion", "densidad_hab_km2", "poblacion_1km", "poblacion_2km", "dist_barrio_m"]
POI = ["dist_poi_m", "n_poi_500m", "n_poi_1000m", "n_poi_educacion_1km", "n_poi_salud_1km",
       "n_poi_comercio_1km", "n_poi_culto_1km", "n_poi_recreacion_1km", "n_poi_servicios_1km"]
HIDRO = ["dist_cauce_m", "pct_cuerpo_agua"]
# Rama modelo-sin-distancias-urbanas: se quitan dist_area_urbana_m y dist_centro_cuenca_m del contexto
# urbano (decisión de Tyrone, 5-nov-2026): la distancia a la ciudad no es un criterio para ubicar una
# radiobase. Siguen en el dataset, pero ningún modelo las usa.
EXCLUIDAS = ["dist_area_urbana_m", "dist_centro_cuenca_m"]
CONTEXTO = ["poblacion_5km", "n_poi_2000m"]
# Sesión 5: variables nuevas (extraer_vias_osm.py y agregar_variables.py)
VIAS = ["dist_via_m", "dist_via_arterial_m", "long_vias_500m", "long_vias_1km", "long_vias_2km"]
NUEVAS_TERRENO = ["pct_plano_500m", "pendiente_media_500m", "tpi_3000m", "frac_pob_visible"]
SESION4 = ["n_poi_educacion_1km", "area_visible_km2", "poblacion_2km", "poblacion_visible", "densidad_hab_km2",
           "poblacion_1km", "dist_barrio_m", "tpi_1000m", "poblacion_5km", "altitud_media_m", "n_poi_1000m",
           "n_poi_salud_1km", "poblacion", "bajo_cumbre_2km_m", "prominencia_2km_m", "tpi_300m"]
PREDICTORES = TERRENO + VISIBILIDAD + POBLACION + POI + HIDRO          # conjunto inicial (S01–S12)
PREDICTORES_CTX = PREDICTORES + CONTEXTO                               # con contexto urbano (S13+)
COBERTURA = ["pct_deficit_claro", "pct_deficit_movistar", "pct_deficit_cnt", "pct_deficit_todas",
             "pct_alta_claro", "pct_alta_movistar", "pct_alta_cnt", "n_operadoras_servicio"]
GRUPO = {**{c: "Terreno" for c in TERRENO}, **{c: "Visibilidad" for c in VISIBILIDAD},
         **{c: "Población" for c in POBLACION}, **{c: "PoI" for c in POI}, **{c: "Hidrografía" for c in HIDRO}, **{c: "Contexto urbano" for c in CONTEXTO},
         **{c: "Vías" for c in VIAS}, **{c: "Terreno (nuevas)" for c in NUEVAS_TERRENO},
         **{c: "Cobertura (fuga)" for c in COBERTURA}, "control_ruido": "Control"}


def cargar():
    df = pd.read_csv(DATASET, encoding="utf-8-sig")
    rng = np.random.default_rng(SEMILLA)
    df["control_ruido"] = rng.normal(0, 1, len(df))
    return df


def etiquetar(df, buffer_negativos_m=0, radio_positivo_m=0, ratio_negativos=None, semilla=SEMILLA):
    """Devuelve (índices, y) del conjunto de entrenamiento.

    - positivos: celdas con radiobase; con ``radio_positivo_m`` > 0 también las celdas cuyo
      centro está a esa distancia de una celda con radiobase (error de coordenadas ≈ 30 m y un
      sitio no es un punto exacto).
    - negativos (pseudo-ausencias): celdas a más de ``buffer_negativos_m`` de toda radiobase
      (``dist_radiobase_m`` incluye las torres fuera de la zona). ``ratio_negativos`` = n
      negativos por positivo (muestreo al azar); None = todas.
    - las celdas entre medio no se usan (ni 1 ni 0).
    """
    pos_xy = df.loc[df.hay_radiobase == 1, ["x", "y"]].to_numpy()
    d_pos = cKDTree(pos_xy).query(df[["x", "y"]].to_numpy())[0]
    positivo = d_pos <= radio_positivo_m + 1e-6
    negativo = (~positivo) & (df.dist_radiobase_m.to_numpy() > buffer_negativos_m) & (df.hay_radiobase.to_numpy() == 0)
    idx_pos = np.flatnonzero(positivo)
    idx_neg = np.flatnonzero(negativo)
    if ratio_negativos is not None and len(idx_neg) > ratio_negativos * len(idx_pos):
        rng = np.random.default_rng(semilla)
        idx_neg = np.sort(rng.choice(idx_neg, size=int(ratio_negativos * len(idx_pos)), replace=False))
    idx = np.concatenate([idx_pos, idx_neg])
    y = np.concatenate([np.ones(len(idx_pos), int), np.zeros(len(idx_neg), int)])
    orden = np.argsort(idx)
    return idx[orden], y[orden]


def captura(prob_todas, df, fraccion=0.10):
    """% de sitios reales (celdas con radiobase) que caen en el ``fraccion`` de celdas con más
    probabilidad. Es la métrica natural de presencia: no penaliza que el modelo marque buenos
    sitios donde todavía no hay torre."""
    corte = np.quantile(prob_todas, 1 - fraccion)
    sitios = df.hay_radiobase.to_numpy() == 1
    return float((prob_todas[sitios] >= corte).mean())


def boyce(prob_todas, df, n_clases=10):
    """Índice de Boyce continuo simplificado (Spearman entre P/E y la clase de probabilidad)."""
    from scipy.stats import spearmanr
    bordes = np.quantile(prob_todas, np.linspace(0, 1, n_clases + 1))
    clase = np.clip(np.searchsorted(bordes, prob_todas, side="right") - 1, 0, n_clases - 1)
    sitios = df.hay_radiobase.to_numpy() == 1
    p = np.bincount(clase[sitios], minlength=n_clases) / sitios.sum()
    e = np.bincount(clase, minlength=n_clases) / len(clase)
    pe = np.divide(p, e, out=np.zeros_like(p), where=e > 0)
    return float(spearmanr(np.arange(n_clases), pe).statistic), pe.tolist()


def conjunto_evaluacion(df, buffer_m=500):
    """Conjunto fijo para comparar simulaciones: celdas con torre (1) frente a todo el fondo a
    más de ``buffer_m`` de una radiobase (0). No cambia aunque cambie la forma de etiquetar."""
    ev = (df.hay_radiobase.to_numpy() == 1) | (df.dist_radiobase_m.to_numpy() > buffer_m)
    return np.flatnonzero(ev), df.hay_radiobase.to_numpy()[ev]


def crear_modelo(rf_kw, semilla):
    """RandomForest por defecto; ``algoritmo`` = "extra" (Extra Trees) o "hgb" (gradient boosting) para comparar."""
    kw = dict(rf_kw)
    alg = kw.pop("algoritmo", "rf")
    if alg == "extra":
        from sklearn.ensemble import ExtraTreesClassifier
        return ExtraTreesClassifier(random_state=semilla, n_jobs=-1, **kw)
    if alg == "hgb":
        from sklearn.ensemble import HistGradientBoostingClassifier
        return HistGradientBoostingClassifier(random_state=semilla, **kw)
    return RandomForestClassifier(random_state=semilla, n_jobs=-1, **kw)


def simular(df, nombre, predictores, etiqueta_kw, rf_kw, cv="espacial", n_pliegues=5, guardar=True,
            descripcion="", repeticiones=1, semilla_cv=SEMILLA):
    """Validación cruzada (espacial por bloques de 2 km o al azar) y probabilidad fuera de muestra
    de **todas** las celdas. Con ``repeticiones`` > 1 y ``ratio_negativos`` se promedia un ensamble
    de bosques, cada uno con todos los positivos y otra muestra de pseudo-ausencias.

    Evaluación fija (conjunto_evaluacion): AUC, AP, captura del 10 % y 20 % superior, Boyce, y la
    matriz de confusión al marcar como "apta" el 10 % de la zona con más probabilidad.
    """
    idx, y = etiquetar(df, **etiqueta_kw)
    X = df[predictores].to_numpy(dtype=float)
    rng = np.random.default_rng(semilla_cv)
    if cv == "espacial":
        bloques = np.unique(df.bloque_2km)
        asign = dict(zip(bloques, rng.permutation(len(bloques)) % n_pliegues))
        pliegue_todas = df.bloque_2km.map(asign).to_numpy()
    elif cv == "parroquia":   # se deja fuera una parroquia entera en cada pliegue
        parrs = sorted(df.parroquia.unique())
        pliegue_todas = df.parroquia.map({p: i for i, p in enumerate(parrs)}).to_numpy()
        n_pliegues = len(parrs)
    else:
        pliegue_todas = rng.integers(0, n_pliegues, len(df))
    pliegue = pliegue_todas[idx]
    prob = np.zeros(len(df))
    importancias = []
    for k in range(n_pliegues):
        ent = pliegue != k
        pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
        todas_k = pliegue_todas == k
        acum = np.zeros(todas_k.sum())
        for r in range(repeticiones):
            ratio = etiqueta_kw.get("ratio_negativos")
            if ratio is not None and repeticiones > 1:
                rr = np.random.default_rng(SEMILLA + 1000 * k + r)
                neg_r = rr.choice(neg_k, size=min(len(neg_k), int(ratio * len(pos_k))), replace=False)
            else:
                neg_r = neg_k
            ii = np.concatenate([pos_k, neg_r])
            yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
            rf = crear_modelo(rf_kw, SEMILLA + r)
            rf.fit(X[ii], yy)
            if hasattr(rf, "feature_importances_"):
                importancias.append(rf.feature_importances_)
            acum += rf.predict_proba(X[todas_k])[:, 1]
        prob[todas_k] = acum / repeticiones
    # desempate: muchas celdas comparten probabilidad (p. ej. 0); un orden aleatorio ínfimo evita
    # que un corte por cuantil "capture" todas las celdas empatadas
    prob = prob + np.random.default_rng(SEMILLA).uniform(0, 1e-9, len(prob))

    ev, y_ev = conjunto_evaluacion(df)
    p_ev = prob[ev]
    auc = roc_auc_score(y_ev, p_ev)
    ap = average_precision_score(y_ev, p_ev)
    corte10 = float(np.quantile(prob, 0.90))
    mc = confusion_matrix(y_ev, (p_ev >= corte10).astype(int), labels=[0, 1])
    prec, rec, _ = precision_recall_curve(y_ev, p_ev)
    fpr, tpr, _ = roc_curve(y_ev, p_ev)
    b, pe = boyce(prob, df)
    por_parr = {}
    for parr, g in df.groupby("parroquia"):
        if g.hay_radiobase.sum() == 0:
            continue
        p = prob[g.index]
        corte = np.quantile(p, 0.9)
        por_parr[parr] = {"sitios": int(g.hay_radiobase.sum()),
                          "capturados_top10": int((p[g.hay_radiobase.to_numpy() == 1] >= corte).sum())}
    res = {
        "nombre": nombre, "descripcion": descripcion, "cv": cv, "predictores": predictores,
        "etiqueta": etiqueta_kw, "rf": rf_kw, "repeticiones": repeticiones,
        "n_pos": int(y.sum()), "n_neg": int((1 - y).sum()),
        "auc": float(auc), "ap": float(ap), "base_ap": float(y_ev.mean()),
        "umbral_top10": corte10, "matriz": mc.tolist(),
        "recall": float(mc[1, 1] / max(mc[1].sum(), 1)), "precision": float(mc[1, 1] / max(mc[:, 1].sum(), 1)),
        "f1": float(f1_score(y_ev, (p_ev >= corte10).astype(int))),
        "captura_top10": captura(prob, df, 0.10), "captura_top20": captura(prob, df, 0.20),
        "captura_top5": captura(prob, df, 0.05), "boyce": b, "boyce_pe": pe, "por_parroquia": por_parr,
        "importancia_gini": (dict(zip(predictores, np.mean(importancias, axis=0).round(5).tolist()))
                             if importancias else {}),
        "roc": {"fpr": fpr[::max(1, len(fpr) // 300)].round(4).tolist(),
                "tpr": tpr[::max(1, len(tpr) // 300)].round(4).tolist()},
        "pr": {"precision": prec[::max(1, len(prec) // 300)].round(4).tolist(),
               "recall": rec[::max(1, len(rec) // 300)].round(4).tolist()},
    }
    if guardar:
        (SALIDAS / "simulaciones").mkdir(parents=True, exist_ok=True)
        (SALIDAS / "simulaciones" / f"{nombre}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                                                 encoding="utf-8")
        np.save(SALIDAS / "simulaciones" / f"{nombre}_prob.npy", prob.astype("float32"))
    print(f"{nombre:<26} pos={res['n_pos']:>4} neg={res['n_neg']:>6}  AUC={auc:.3f}  AP={ap:.4f} "
          f"(base {y_ev.mean():.4f})  captura5/10/20={res['captura_top5']:.2f}/{res['captura_top10']:.2f}/"
          f"{res['captura_top20']:.2f}  Boyce={b:.2f}")
    return res


def pliegues_espaciales(df, n_pliegues=5):
    rng = np.random.default_rng(SEMILLA)
    bloques = np.unique(df.bloque_2km)
    asign = dict(zip(bloques, rng.permutation(len(bloques)) % n_pliegues))
    return df.bloque_2km.map(asign).to_numpy()


def prob_fuera_de_bloque(df, predictores, etiqueta_kw, rf_kw, ratio_negativos, bosques=5, particiones=1,
                         buffer_m=0, n_pliegues=5, semilla=SEMILLA):
    """Probabilidad de **todas** las celdas, cada una predicha por modelos que no vieron su bloque.

    Una celda sin torre puede ser un buen sitio aunque su etiqueta sea 0. Si el modelo que la
    califica vio esa etiqueta (y la de sus vecinas), la repite. Aquí cada pliegue de bloques de 2 km
    se tapa y lo predice un ensamble entrenado con el resto; ``buffer_m`` tapa además las etiquetas a
    esa distancia del pliegue. Con ``particiones`` > 1 se repite con otro reparto de bloques.
    """
    idx, y = etiquetar(df, **etiqueta_kw)
    X = df[predictores].to_numpy(dtype=float)
    xy = df[["x", "y"]].to_numpy()
    bloques = np.unique(df.bloque_2km)
    suma = np.zeros(len(df))
    for p in range(particiones):
        rng = np.random.default_rng(semilla + 7 * p)
        pliegue_todas = df.bloque_2km.map(dict(zip(bloques, rng.permutation(len(bloques)) % n_pliegues))).to_numpy()
        for k in range(n_pliegues):
            tapado = pliegue_todas == k
            if buffer_m > 0:
                tapado = tapado | (cKDTree(xy[tapado]).query(xy, distance_upper_bound=buffer_m + 1)[0] <= buffer_m)
            ent = ~tapado[idx]
            pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
            acum = np.zeros((pliegue_todas == k).sum())
            for r in range(bosques):
                rr = np.random.default_rng(semilla + 100000 * p + 1000 * k + r)
                neg_r = rr.choice(neg_k, size=min(len(neg_k), int(ratio_negativos * len(pos_k))), replace=False)
                ii = np.concatenate([pos_k, neg_r])
                yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
                m = RandomForestClassifier(random_state=semilla + r, n_jobs=-1, **rf_kw).fit(X[ii], yy)
                acum += m.predict_proba(X[pliegue_todas == k])[:, 1]
            suma[pliegue_todas == k] += acum / bosques
    return suma / particiones


def importancia_permutacion(df, predictores, etiqueta_kw, rf_kw, repeticiones=10, n_pliegues=5, n_perm=5):
    """Caída del AUC (conjunto de evaluación del pliegue de prueba) al barajar cada variable.

    Se calcula fuera de muestra, pliegue por pliegue de la validación espacial, y se promedia.
    """
    idx, y = etiquetar(df, **etiqueta_kw)
    X = df[predictores].to_numpy(dtype=float)
    pliegue_todas = pliegues_espaciales(df, n_pliegues)
    pliegue = pliegue_todas[idx]
    ev, y_ev = conjunto_evaluacion(df)
    caidas = {c: [] for c in predictores}
    gini = []
    for k in range(n_pliegues):
        ent = pliegue != k
        pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
        modelos = []
        for r in range(repeticiones):
            rr = np.random.default_rng(SEMILLA + 1000 * k + r)
            neg_r = rr.choice(neg_k, size=min(len(neg_k), int(etiqueta_kw["ratio_negativos"] * len(pos_k))),
                              replace=False)
            ii = np.concatenate([pos_k, neg_r])
            yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
            m = RandomForestClassifier(random_state=SEMILLA + r, n_jobs=-1, **rf_kw).fit(X[ii], yy)
            modelos.append(m)
            gini.append(m.feature_importances_)
        ev_k = ev[pliegue_todas[ev] == k]
        yk = df.hay_radiobase.to_numpy()[ev_k]
        if yk.sum() == 0:
            continue
        pred = lambda Z: np.mean([m.predict_proba(Z)[:, 1] for m in modelos], axis=0)  # noqa: E731
        base = roc_auc_score(yk, pred(X[ev_k]))
        rng = np.random.default_rng(SEMILLA + k)
        for j, c in enumerate(predictores):
            for _ in range(n_perm):
                Z = X[ev_k].copy()
                Z[:, j] = rng.permutation(Z[:, j])
                caidas[c].append(base - roc_auc_score(yk, pred(Z)))
    out = pd.DataFrame({"permutacion": {c: np.mean(v) for c, v in caidas.items()},
                        "permutacion_std": {c: np.std(v) for c, v in caidas.items()},
                        "gini": dict(zip(predictores, np.mean(gini, axis=0)))})
    return out.sort_values("permutacion", ascending=False)


def evaluar_fuera_de_bloque(df, predictores, etiqueta_kw, rf_kw, ratio_negativos=1, bosques=3, particiones=4,
                            buffer_m=500, n_pliegues=5, semilla=SEMILLA):
    """Evaluación sin fuga: cada pliegue de bloques de 2 km se tapa junto con las etiquetas a ``buffer_m``
    de él (así los vecinos de una torre de prueba no están en el entrenamiento). Se repite con
    ``particiones`` repartos distintos de bloques. Devuelve AUC y captura del 10 % superior (promedio y
    desviación entre particiones), la ganancia de Gini media (feature_importances_ de todos los
    bosques entrenados) y la probabilidad promedio de todas las celdas.
    """
    idx, y = etiquetar(df, **etiqueta_kw)
    X = df[predictores].to_numpy(dtype=float)
    xy = df[["x", "y"]].to_numpy()
    bloques = np.unique(df.bloque_2km)
    ev, y_ev = conjunto_evaluacion(df)
    aucs, caps, gini = [], [], []
    suma = np.zeros(len(df))
    for p in range(particiones):
        rng = np.random.default_rng(semilla + 7 * p)
        pliegue_todas = df.bloque_2km.map(dict(zip(bloques, rng.permutation(len(bloques)) % n_pliegues))).to_numpy()
        prob = np.zeros(len(df))
        for k in range(n_pliegues):
            en_k = pliegue_todas == k
            tapado = en_k.copy()
            if buffer_m > 0:
                tapado |= (cKDTree(xy[en_k]).query(xy, distance_upper_bound=buffer_m + 1)[0] <= buffer_m)
            ent = ~tapado[idx]
            pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
            acum = np.zeros(en_k.sum())
            for r in range(bosques):
                rr = np.random.default_rng(semilla + 100000 * p + 1000 * k + r)
                neg_r = rr.choice(neg_k, size=min(len(neg_k), int(ratio_negativos * len(pos_k))), replace=False)
                ii = np.concatenate([pos_k, neg_r])
                yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
                m = RandomForestClassifier(random_state=semilla + r, n_jobs=-1, **rf_kw).fit(X[ii], yy)
                acum += m.predict_proba(X[en_k])[:, 1]
                gini.append(m.feature_importances_)
            prob[en_k] = acum / bosques
        prob = prob + np.random.default_rng(semilla).uniform(0, 1e-9, len(prob))
        aucs.append(roc_auc_score(y_ev, prob[ev]))
        caps.append(captura(prob, df, 0.10))
        suma += prob
    return {"auc": float(np.mean(aucs)), "auc_std": float(np.std(aucs)), "aucs": [float(a) for a in aucs],
            "captura10": float(np.mean(caps)), "captura10_std": float(np.std(caps)),
            "gini": dict(zip(predictores, np.mean(gini, axis=0).tolist())), "prob": suma / particiones}
