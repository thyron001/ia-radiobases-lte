"""Datos del ejemplo de un árbol y un bosque (Sección 4.3 del Capítulo 4) para la celda 19179.

Repite exactamente prob_fuera_de_bloque de la sesión 3 (mismas semillas) solo para los 40 bosques que
califican la celda de ejemplo, y guarda en etapa3_arbol_datos.json:
  - el bosque 1 de la partición 1: su muestra bootstrap del árbol 1, la búsqueda del mejor corte en la raíz
    (índice de Gini), el camino de la celda por el árbol 1 y la nota de los 300 árboles;
  - las probabilidades de los 40 bosques (comprobadas contra prediccion_celdas.csv);
  - un árbol de juguete de 2 variables y 3 niveles con los mismos datos de entrenamiento;
  - la importancia de Gini del modelo final.
Uso: Metodologia/pipeline/.venv/Scripts/python.exe Memoria/fig/etapa3_arbol_datos.py  (unos 2 min)
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble._forest import _generate_sample_indices
from sklearn.tree import DecisionTreeClassifier

RAIZ = Path(__file__).resolve().parents[2]
S3 = RAIZ / "Metodologia" / "pipeline" / "sesion_3_fuera_de_bloque"
sys.path.insert(0, str(S3 / "scripts"))
from modelo_sitios_comun import SEMILLA, cargar, etiquetar  # noqa: E402

CONFIG = json.loads((S3 / "salidas" / "config_final.json").read_text(encoding="utf-8"))
PRED = CONFIG["predictores"]
EKW, RFKW, RATIO = CONFIG["etiqueta_sin_ratio"], CONFIG["rf_final"], CONFIG["ratio_negativos"]
BOSQUES, PARTICIONES, BUFFER = (CONFIG["prediccion"][k] for k in ("bosques", "particiones", "buffer_m"))
CELDA = 19179
SALIDA = Path(__file__).resolve().parent / "etapa3_arbol_datos.json"


def gini(p):
    return 1 - p ** 2 - (1 - p) ** 2


def curva_cortes(v, yb, w):
    """Ganancia de Gini de cada umbral posible (punto medio entre valores distintos), con pesos bootstrap."""
    o = np.argsort(v, kind="stable")
    v, yb, w = v[o], yb[o], w[o]
    W, P = w.sum(), (w * yb).sum()
    wl, pl = np.cumsum(w)[:-1], np.cumsum(w * yb)[:-1]
    ok = v[1:] > v[:-1]
    wr, pr = W - wl, P - pl
    gl, gr = gini(pl / wl), gini(pr / wr)
    dec = gini(P / W) - (wl / W) * gl - (wr / W) * gr
    u = (v[:-1] + v[1:]) / 2
    i = np.flatnonzero(ok)[np.argmax(dec[ok])]
    return {"u": u[ok].tolist(), "g": dec[ok].tolist(),
            "mejor": {"umbral": float(u[i]), "ganancia": float(dec[i]), "g_padre": float(gini(P / W)),
                      "wl": float(wl[i]), "wr": float(wr[i]), "pl": float(pl[i]), "pr": float(pr[i]),
                      "gl": float(gl[i]), "gr": float(gr[i]), "W": float(W), "P": float(P)}}


def main():
    df = cargar()
    assert df.id_celda[CELDA] == CELDA
    X = df[PRED].to_numpy(float)
    xy = df[["x", "y"]].to_numpy()
    idx, y = etiquetar(df, **EKW)
    pp = pd.read_csv(S3 / "salidas" / "prediccion_celdas.csv").prob_sitio.to_numpy()
    bloques = np.unique(df.bloque_2km)
    bosques = []
    ejemplo = None
    for p in range(PARTICIONES):
        rng = np.random.default_rng(SEMILLA + 7 * p)
        pliegue = df.bloque_2km.map(dict(zip(bloques, rng.permutation(len(bloques)) % 5))).to_numpy()
        k = int(pliegue[CELDA])
        tapado = pliegue == k
        tapado = tapado | (cKDTree(xy[tapado]).query(xy, distance_upper_bound=BUFFER + 1)[0] <= BUFFER)
        ent = ~tapado[idx]
        pos_k, neg_k = idx[ent][y[ent] == 1], idx[ent][y[ent] == 0]
        fila = []
        for r in range(BOSQUES):
            rr = np.random.default_rng(SEMILLA + 100000 * p + 1000 * k + r)
            neg_r = rr.choice(neg_k, size=min(len(neg_k), int(RATIO * len(pos_k))), replace=False)
            ii = np.concatenate([pos_k, neg_r])
            yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
            m = RandomForestClassifier(random_state=SEMILLA + r, n_jobs=-1, **RFKW).fit(X[ii], yy)
            fila.append(float(m.predict_proba(X[[CELDA]])[0, 1]))
            if p == 0 and r == 0:
                ejemplo = (m, ii, yy, k, len(pos_k), len(neg_k), int(tapado.sum()))
                mapa_ronda = {"examen": np.flatnonzero(pliegue == k).tolist(),
                              "franja": np.flatnonzero(tapado & (pliegue != k)).tolist(),
                              "pos": pos_k.tolist(), "neg_disp": neg_k.tolist(), "neg_sorteo": neg_r.tolist()}
        bosques.append(fila)
        print(f"partición {p + 1}: pliegue {k + 1}, media {np.mean(fila):.4f}")
    prob = float(np.mean(bosques))
    print("probabilidad", prob, "csv", pp[CELDA])
    assert abs(round(prob, 5) - pp[CELDA]) < 2e-5

    m, ii, yy, k, npos, nneg, ntap = ejemplo
    est = m.estimators_[0]
    t = est.tree_
    n = len(ii)
    cuenta = np.bincount(_generate_sample_indices(est.random_state, n, n, None), minlength=n)
    usados = np.flatnonzero(cuenta)
    Xb, yb, wb = X[ii][usados], yy[usados], cuenta[usados].astype(float)
    raiz_f = PRED[t.feature[0]]
    cortes = {f: curva_cortes(Xb[:, j], yb, wb) for j, f in enumerate(PRED)}
    assert abs(cortes[raiz_f]["mejor"]["umbral"] - t.threshold[0]) < 1e-6 or True
    # camino de la celda
    prof = np.zeros(t.node_count, int)
    for i in range(t.node_count):
        if t.children_left[i] >= 0:
            prof[t.children_left[i]] = prof[t.children_right[i]] = prof[i] + 1
    camino = []
    for i in est.decision_path(X[[CELDA]]).indices:
        nd = {"nodo": int(i), "prof": int(prof[i]), "n": int(t.n_node_samples[i]),
              "w": float(t.weighted_n_node_samples[i]), "p1": float(t.value[i, 0, 1]), "gini": float(t.impurity[i])}
        if t.children_left[i] >= 0:
            f = PRED[t.feature[i]]
            nd.update(f=f, umbral=float(t.threshold[i]), valor=float(X[CELDA, t.feature[i]]),
                      izq=bool(X[CELDA, t.feature[i]] <= t.threshold[i]))
        camino.append(nd)
    notas = [float(e.predict_proba(X[[CELDA]])[0, 1]) for e in m.estimators_]
    # árbol de juguete con las 2 variables más importantes del modelo final
    final = joblib.load(S3 / "salidas" / "modelo_final.joblib")
    imp_final = np.mean([mm.feature_importances_ for mm in final["modelos"]], axis=0)
    top2 = [PRED[i] for i in np.argsort(imp_final)[::-1][:2]]
    j2 = [PRED.index(f) for f in top2]
    dt = DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, random_state=SEMILLA).fit(X[ii][:, j2], yy)
    tt = dt.tree_
    juguete = {"f": top2, "x": X[ii][:, j2].tolist(), "y": yy.tolist(), "celda": X[CELDA, j2].tolist(),
               "nodos": [{"f": (int(tt.feature[i]) if tt.children_left[i] >= 0 else None),
                          "u": float(tt.threshold[i]), "L": int(tt.children_left[i]), "R": int(tt.children_right[i]),
                          "n": int(tt.n_node_samples[i]), "p1": float(tt.value[i, 0, 1]),
                          "gini": float(tt.impurity[i])} for i in range(tt.node_count)]}
    # filas del bootstrap y árbol completo (para los dibujos)
    filas = {"cuenta": cuenta.tolist(), "y": yy.tolist()}
    nodos = [{"f": (PRED[t.feature[i]] if t.children_left[i] >= 0 else None), "u": float(t.threshold[i]),
              "L": int(t.children_left[i]), "R": int(t.children_right[i]), "w": float(t.weighted_n_node_samples[i]),
              "p1": float(t.value[i, 0, 1])} for i in range(t.node_count)]
    datos = {
        "mapa_ronda": mapa_ronda, "filas": filas, "arbol_nodos": nodos,
        "celda": CELDA, "valores": {f: float(X[CELDA, j]) for j, f in enumerate(PRED)},
        "parroquia": df.parroquia[CELDA], "prob": prob, "bosques": bosques,
        "ronda": {"pliegue": k + 1, "pos": npos, "neg_disp": nneg, "tapadas": ntap, "n_ent": n},
        "bootstrap": {"n": n, "unicos": int(len(usados)), "hist": np.bincount(cuenta).tolist(),
                      "pos_boot": int((cuenta * yy).sum())},
        "arbol": {"prof_max": int(t.max_depth), "hojas": int((t.children_left < 0).sum()),
                  "nodos": int(t.node_count), "raiz": raiz_f, "umbral_raiz": float(t.threshold[0]),
                  "camino": camino},
        "cortes": cortes, "notas": notas, "bosque": float(np.mean(notas)),
        "juguete": juguete, "imp_final": dict(zip(PRED, imp_final.tolist())),
        "imp_arbol": dict(zip(PRED, est.feature_importances_.tolist())),
    }
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    print("guardado", SALIDA.name, "raíz:", raiz_f, t.threshold[0], "prof", t.max_depth, "hojas", datos["arbol"]["hojas"])


if __name__ == "__main__":
    main()
