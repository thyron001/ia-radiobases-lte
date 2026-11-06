"""Applet HTML que explica, paso a paso y con datos reales, cómo el modelo de sitios califica cada celda.

Parte del dataframe ya etiquetado (explicacion_etiquetado.html cubre el etiquetado) y sigue a tres
celdas reales por todo el proceso de config_final.json:

  bloques de 2 km → 5 pliegues → tapar el pliegue y 500 m alrededor → sorteo de pseudo-ausencias
  (ratio 1) → bootstrap → crecimiento de cada árbol (Gini, sqrt(21) = 4 variables por nodo, hoja 5)
  → 300 árboles = 1 bosque → 10 bosques × 4 particiones → prob_sitio → percentil → filtro de déficit
  y supresión de no máximos → 15 sitios; y el modelo final (20 bosques con todas las etiquetas).

Repite exactamente modelo_sitios_comun.prob_fuera_de_bloque (mismas semillas) y comprueba que la
probabilidad reproducida es la de salidas/prediccion_celdas.csv.

Tarda unos 25 min (200 bosques). Los datos quedan en salidas/explicacion_entrenamiento_datos.json;
con --solo-html se reutilizan y solo se vuelve a armar la página desde la plantilla.

Uso:  python explicacion_entrenamiento_html.py [--solo-html]   →  salidas/explicacion_modelo_sin_distancias.html
"""
import json
import sys

import joblib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble._forest import _generate_sample_indices
from sklearn.tree import DecisionTreeClassifier

from modelo_sitios_comun import SALIDAS, SEMILLA, cargar, etiquetar

CONFIG = json.loads((SALIDAS / "config_final.json").read_text(encoding="utf-8"))
PRED = CONFIG["predictores"]
EKW = CONFIG["etiqueta_sin_ratio"]
RFKW = CONFIG["rf_final"]
RATIO = CONFIG["ratio_negativos"]
BOSQUES, PARTICIONES, BUFFER = (CONFIG["prediccion"][k] for k in ("bosques", "particiones", "buffer_m"))
N_PLIEGUES = 5
PLANTILLA = SALIDAS.parent / "scripts" / "explicacion_entrenamiento_plantilla.html"
SALIDA = SALIDAS / "explicacion_modelo_sin_distancias.html"
CACHE = SALIDAS / "explicacion_entrenamiento_datos.json"
PROF_DIBUJO = 4          # niveles del árbol real que se dibujan completos


def r(v, n=3):
    return float(round(float(v), n))


def gini(p1):
    return 1 - p1 ** 2 - (1 - p1) ** 2


def mejor_corte(v, yb, w):
    """Mejor umbral de una variable (como sklearn: punto medio entre valores distintos), con pesos."""
    o = np.argsort(v, kind="stable")
    v, yb, w = v[o], yb[o], w[o]
    W, P = w.sum(), (w * yb).sum()
    wl, pl = np.cumsum(w)[:-1], np.cumsum(w * yb)[:-1]
    ok = v[1:] > v[:-1]
    if not ok.any():
        return None
    wr, pr = W - wl, P - pl
    gl = 1 - (pl / wl) ** 2 - (1 - pl / wl) ** 2
    gr = 1 - (pr / wr) ** 2 - (1 - pr / wr) ** 2
    dec = gini(P / W) - (wl / W) * gl - (wr / W) * gr
    dec[~ok] = -1
    i = int(np.argmax(dec))
    return {"umbral": (v[i] + v[i + 1]) / 2, "dec": float(dec[i]), "gl": float(gl[i]), "gr": float(gr[i]),
            "wl": float(wl[i]), "wr": float(wr[i]), "pl": float(pl[i]), "pr": float(pr[i])}


def nodo(t, i, nombres):
    w = t.weighted_n_node_samples[i]
    p1 = float(t.value[i, 0, 1])
    return {"i": int(i), "f": (nombres[t.feature[i]] if t.children_left[i] >= 0 else None),
            "u": (r(t.threshold[i], 3) if t.children_left[i] >= 0 else None), "n": int(t.n_node_samples[i]),
            "w": int(round(w)), "p1": r(p1, 4), "g": r(t.impurity[i], 4),
            "L": int(t.children_left[i]), "R": int(t.children_right[i])}


def arbol_info(m, X, celdas, ii, yy):
    """Árbol 0 del bosque m: niveles superiores, camino completo de cada celda, bootstrap y nodo raíz."""
    est = m.estimators_[0]
    t = est.tree_
    # niveles superiores
    prof = np.zeros(t.node_count, int)
    arriba = []
    for i in range(t.node_count):
        if t.children_left[i] >= 0:
            prof[t.children_left[i]] = prof[t.children_right[i]] = prof[i] + 1
        if prof[i] <= PROF_DIBUJO:
            arriba.append({**nodo(t, i, PRED), "d": int(prof[i])})
    caminos = {}
    for c in celdas:
        cam = est.decision_path(X[[c]]).indices
        pasos = []
        for i in cam:
            nd = nodo(t, i, PRED)
            nd["d"] = int(prof[i])
            if nd["f"]:
                val = float(X[c, PRED.index(nd["f"])])
                nd["v"] = r(val, 3)
                nd["izq"] = bool(val <= t.threshold[i])
            pasos.append(nd)
        caminos[int(c)] = pasos
    hojas = t.children_left < 0
    # bootstrap (mismas semillas que sklearn)
    n = len(ii)
    muestra = _generate_sample_indices(est.random_state, n, n, None)
    cuenta = np.bincount(muestra, minlength=n)
    usados = np.flatnonzero(cuenta)
    assert abs(t.value[0, 0, 1] * t.weighted_n_node_samples[0] - (cuenta * yy).sum()) < 1e-6
    Xb, yb, wb = X[ii][usados], yy[usados], cuenta[usados].astype(float)
    candidatos = []
    for j, f in enumerate(PRED):
        mc = mejor_corte(Xb[:, j], yb, wb)
        if mc:
            candidatos.append({"f": f, **{k: r(v, 5) for k, v in mc.items()}})
    raiz = nodo(t, 0, PRED)
    # importancia de cada variable en ESTE árbol
    imp = dict(zip(PRED, est.feature_importances_.round(4).tolist()))
    return {
        "arriba": arriba, "caminos": caminos, "prof_max": int(t.max_depth), "n_hojas": int(hojas.sum()),
        "n_nodos": int(t.node_count), "raiz": raiz, "candidatos": candidatos, "imp": imp,
        "boot": {"n": int(n), "unicos": int(len(usados)), "cuenta_hist": np.bincount(cuenta).tolist(),
                 "pos_ent": int(yy.sum()), "pos_boot": int((cuenta * yy).sum()),
                 "X": [[r(v, 2) for v in fila] for fila in Xb], "y": yb.astype(int).tolist(),
                 "w": wb.astype(int).tolist()},
    }


def main():
    df = cargar()
    X = df[PRED].to_numpy(float)
    xy = df[["x", "y"]].to_numpy()
    idx, y = etiquetar(df, **EKW)
    pos_xy = df.loc[df.hay_radiobase == 1, ["x", "y"]].to_numpy()
    d_torre = cKDTree(pos_xy).query(xy)[0]
    clase = np.where(df.hay_radiobase == 1, "T", np.where(d_torre <= EKW["radio_positivo_m"] + 1e-6, "V",
                     np.where(df.dist_radiobase_m > EKW["buffer_negativos_m"], "N", "G")))
    pred_csv = pd.read_csv(SALIDAS / "prediccion_celdas.csv")
    rec = pd.read_csv(SALIDAS / "sitios_recomendados.csv")

    # --- celdas que se siguen -------------------------------------------------------------
    c_rec = int(rec.id_celda.iloc[0])                                  # sitio recomendado #1
    c_torre = int(df.index[(df.x == 726450) & (df.y == 9674350)][0])  # torre S3825 de El Valle
    pp = pred_csv.prob_sitio.to_numpy()
    cand = np.flatnonzero((clase == "N") & (df.parroquia.to_numpy() == "Sayausí"))
    c_baja = int(cand[np.argmin(pp[cand])])                            # celda poco probable
    celdas = [c_rec, c_torre, c_baja]
    assert all(df.id_celda[c] == c for c in celdas)

    # --- reproducción de prob_fuera_de_bloque registrando todo -----------------------------
    bloques = np.unique(df.bloque_2km)
    suma = np.zeros(len(df))
    particiones, por_bosque, arboles = [], {c: [] for c in celdas}, {}
    tapado_bits = np.zeros((PARTICIONES, len(df)), int)
    for p in range(PARTICIONES):
        rng = np.random.default_rng(SEMILLA + 7 * p)
        asign = dict(zip(bloques, rng.permutation(len(bloques)) % N_PLIEGUES))
        pliegue_todas = df.bloque_2km.map(asign).to_numpy()
        info_p = {"asign": {b: int(k) for b, k in asign.items()}, "pliegues": []}
        filas = {c: [] for c in celdas}
        for k in range(N_PLIEGUES):
            tapado = pliegue_todas == k
            tapado = tapado | (cKDTree(xy[tapado]).query(xy, distance_upper_bound=BUFFER + 1)[0] <= BUFFER)
            tapado_bits[p] |= tapado.astype(int) << k
            ent = ~tapado[idx]
            pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
            prueba = pliegue_todas == k
            acum = np.zeros(prueba.sum())
            muestras = []
            for rr_ in range(BOSQUES):
                rr = np.random.default_rng(SEMILLA + 100000 * p + 1000 * k + rr_)
                neg_r = rr.choice(neg_k, size=min(len(neg_k), int(RATIO * len(pos_k))), replace=False)
                ii = np.concatenate([pos_k, neg_r])
                yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
                m = RandomForestClassifier(random_state=SEMILLA + rr_, n_jobs=-1, **RFKW).fit(X[ii], yy)
                acum += m.predict_proba(X[prueba])[:, 1]
                if p == 0 and rr_ < 3:
                    muestras.append(neg_r.tolist())
                for c in celdas:
                    if prueba[c]:
                        filas[c].append(float(m.predict_proba(X[[c]])[0, 1]))
                        if p == 0 and rr_ == 0:
                            hojas = [float(e.predict_proba(X[[c]])[0, 1]) for e in m.estimators_]
                            arboles[c] = {"hojas": [r(h, 4) for h in hojas], "bosque": r(np.mean(hojas), 5),
                                          "pliegue": k, **arbol_info(m, X, [c], ii, yy)}
                            if c == c_rec:
                                ent_c = (ii, yy)
            suma[prueba] += acum / BOSQUES
            info_p["pliegues"].append({"pos": int(len(pos_k)), "neg_disp": int(len(neg_k)),
                                       "celdas_prueba": int(prueba.sum()),
                                       "torres_prueba": int(df.hay_radiobase.to_numpy()[prueba].sum()),
                                       "tapadas": int(tapado.sum()),
                                       "pos_borrados": int((y[~ent] == 1).sum()),
                                       "neg_borrados": int((y[~ent] == 0).sum())})
            if p == 0:
                info_p["pliegues"][-1]["sorteos"] = muestras
        for c in celdas:
            por_bosque[c].append([r(v, 4) for v in filas[c]])
        particiones.append(info_p)
        print(f"partición {p + 1}/{PARTICIONES} lista")
    prob = suma / PARTICIONES
    dif = np.abs(prob.round(5) - pp).max()
    print("diferencia máxima con prediccion_celdas.csv:", dif)
    assert dif < 2e-5

    # --- ejemplo didáctico en 2 variables (mismo conjunto de entrenamiento) ------------------
    final = joblib.load(SALIDAS / "modelo_final.joblib")
    imp_final = np.mean([mm.feature_importances_ for mm in final["modelos"]], axis=0)
    top2 = [PRED[i] for i in np.argsort(imp_final)[::-1][:2]]
    ii, yy = ent_c
    j2 = [PRED.index(f) for f in top2]
    dt = DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, random_state=SEMILLA).fit(X[ii][:, j2], yy)
    t = dt.tree_
    toy = {"f": top2, "pts": [[r(a, 1), r(b, 1), int(c)] for (a, b), c in zip(X[ii][:, j2], yy)],
           "nodos": [{**nodo(t, i, top2)} for i in range(t.node_count)],
           "celdas": {int(c): [r(X[c, j2[0]], 1), r(X[c, j2[1]], 1)] for c in celdas}}

    # --- mapa: todas las celdas ----------------------------------------------------------------
    x0, y1 = df.x.min(), df.y.max()
    ix = ((df.x - x0) / 100).round().astype(int).to_numpy()
    iy = ((y1 - df.y) / 100).round().astype(int).to_numpy()
    parrs = sorted(df.parroquia.unique())
    pi = df.parroquia.map({p_: i for i, p_ in enumerate(parrs)}).to_numpy()
    blq = df.bloque_2km.map({b: i for i, b in enumerate(bloques)}).to_numpy()
    candidata = ((df.pct_deficit_todas >= 50) & (df.dist_radiobase_m > 1000)).to_numpy()
    cl_cod = pd.Series(clase).map({"T": 0, "V": 1, "G": 2, "N": 3}).to_numpy()
    mapa = {"ix": ix.tolist(), "iy": iy.tolist(), "c": cl_cod.tolist(), "b": blq.tolist(), "pa": pi.tolist(),
            "p": [r(v, 4) for v in prob], "cand": candidata.astype(int).tolist(),
            "def": df.pct_deficit_todas.round().astype(int).tolist(),
            "tap": tapado_bits.tolist(), "W": int(ix.max() + 1), "H": int(iy.max() + 1)}
    centros = df.groupby("parroquia")[["x", "y"]].mean()
    parr_lbl = [[p_, int(round((centros.x[p_] - x0) / 100)), int(round((y1 - centros.y[p_]) / 100))] for p_ in parrs]

    # --- recomendaciones (supresión de no máximos) ----------------------------------------------
    cc = np.flatnonzero(candidata)
    orden = cc[np.argsort(-prob[cc])]
    elegidos, descartes = [], []
    for i in orden:
        if all(np.hypot(*(xy[i] - xy[j])) >= 1500 for j in elegidos):
            elegidos.append(int(i))
        elif len(descartes) < 400:
            descartes.append(int(i))
        if len(elegidos) == 15:
            break
    assert elegidos == rec.id_celda.tolist()

    # --- tabla del dataframe -----------------------------------------------------------------------
    ejemplos = celdas[:]
    for cl in ["T", "V", "V", "N", "N", "G", "N"]:
        opciones = [i for i in np.flatnonzero(clase == cl) if i not in ejemplos]
        ejemplos.append(int(np.random.default_rng(len(ejemplos)).choice(opciones)))
    tabla = []
    for c in ejemplos:
        fila = df.loc[c]
        tabla.append({"id": int(c), "parroquia": fila.parroquia, "bloque": fila.bloque_2km, "clase": clase[c],
                      "y": (1 if clase[c] in "TV" else 0 if clase[c] == "N" else None),
                      "vals": [r(fila[f], 2) for f in PRED]})

    def ficha(c):
        fila = df.loc[c]
        return {"id": int(c), "parroquia": fila.parroquia, "bloque": fila.bloque_2km, "clase": clase[c],
                "ix": int(ix[c]), "iy": int(iy[c]), "lat": r(fila.lat, 5), "lon": r(fila.lon, 5),
                "barrio": fila.barrio_cercano, "prob": r(prob[c], 5),
                "percentil": r((prob <= prob[c]).mean() * 100, 1), "deficit": int(round(fila.pct_deficit_todas)),
                "dist_rb": int(fila.dist_radiobase_m), "codigos": (fila.codigos_celda if clase[c] == "T" else ""),
                "vals": {f: r(fila[f], 3) for f in PRED}, "bosques": por_bosque[c], "arbol": arboles[c],
                "pliegues": [part["asign"][fila.bloque_2km] for part in particiones]}

    datos = {
        "pred": PRED, "config": {"bosques": BOSQUES, "particiones": PARTICIONES, "buffer": BUFFER,
                                 "pliegues": N_PLIEGUES, "ratio": RATIO, **RFKW, **EKW,
                                 "final": CONFIG["repeticiones_final"]},
        "n": len(df), "n_pos": int(y.sum()), "n_neg": int((1 - y).sum()), "n_gris": int((clase == "G").sum()),
        "n_torres_celda": int((clase == "T").sum()), "n_bloques": len(bloques), "bloques": bloques.tolist(),
        "x0": float(x0), "y1": float(y1), "mapa": mapa, "parr": parr_lbl, "particiones": particiones,
        "celdas": [ficha(c) for c in celdas], "tabla": tabla, "toy": toy,
        "elegidos": elegidos, "descartes": descartes, "n_cand": int(candidata.sum()),
        "imp_final": dict(zip(PRED, imp_final.round(4).tolist())),
        "rango_vars": {f: [r(df[f].quantile(0.01), 2), r(df[f].quantile(0.99), 2)] for f in PRED},
    }
    CACHE.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    armar_html()


def armar_html():
    html = PLANTILLA.read_text(encoding="utf-8")
    SALIDA.write_text(html.replace("/*DATOS*/null", CACHE.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"{SALIDA}  ({SALIDA.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    armar_html() if "--solo-html" in sys.argv else main()
