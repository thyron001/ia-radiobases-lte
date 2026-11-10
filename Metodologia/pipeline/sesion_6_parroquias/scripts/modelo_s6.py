"""Motor del experimento de la sesión 6: escenarios, validaciones sin fuga y métricas.

Reutiliza de la sesión 5 (sin modificarla): las 10 variables y los hiperparámetros (salidas/config_final.json:
Random Forest de 300 árboles, hoja mínima 10, max_features = sqrt), la etiqueta (positivo = celda a ≤ 250 m de una celda
con radiobase LTE; pseudo-ausencia = celda a > 500 m de toda radiobase; 1 pseudo-ausencia por positivo en cada bosque) y
las funciones ``etiquetar`` y ``conjunto_evaluacion``.

Escenarios (el entrenamiento cambia; la predicción y la evaluación siempre cubren todas las celdas):
  E1  base       celdas de las 11 parroquias actuales
  E2  ampliada   + celdas de las parroquias parecidas a El Valle
  E3  base_sinNP como E1 pero sin las pseudo-ausencias de Nulti y Paccha
  E4  amp_sinNP  como E2 pero sin las pseudo-ausencias de Nulti y Paccha

Validación espacial sin fuga: la malla se reparte en 5 pliegues por bloques de 2 km (un reparto distinto por
repetición, común a los 4 escenarios para comparar en pareja). Para predecir un pliegue se quitan del entrenamiento sus
celdas y todas las que están a ≤ 500 m de él: así ningún positivo vecino de una torre de prueba (≤ 250 m) queda en el
entrenamiento aunque cruce el límite del bloque. ``auditar_fuga`` lo comprueba contando esos positivos (debe dar 0).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "sesion_5_con_vias" / "scripts"))
from modelo_sitios_comun import conjunto_evaluacion, etiquetar  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
DATOS, SALIDAS = BASE / "datos", BASE / "salidas"
CFG5 = json.loads((RAIZ / "sesion_5_con_vias" / "salidas" / "config_final.json").read_text(encoding="utf-8"))
PREDICTORES = CFG5["predictores"]
RF = CFG5["rf_final"]
ETIQUETA = CFG5["etiqueta_sin_ratio"]            # buffer_negativos_m = 500, radio_positivo_m = 250
SEMILLA = 42
NP = ["Nulti", "Paccha"]
ESCENARIOS = {"E1_base": (False, False), "E2_ampliada": (True, False),
              "E3_base_sinNP": (False, True), "E4_ampliada_sinNP": (True, True)}   # (ampliar, sacar Nulti/Paccha)


class Datos:
    """Dataset unido y máscaras que no dependen del escenario."""

    def __init__(self):
        self.df = pd.read_csv(DATOS / "dataset_sesion6.csv", encoding="utf-8-sig")
        df = self.df
        self.n = len(df)
        self.xy = df[["x", "y"]].to_numpy()
        self.X = df[PREDICTORES].to_numpy(float)
        idx, y = etiquetar(df, **ETIQUETA)
        self.pos = np.zeros(self.n, bool)
        self.neg = np.zeros(self.n, bool)
        self.pos[idx[y == 1]] = True
        self.neg[idx[y == 0]] = True
        ev, _ = conjunto_evaluacion(df)
        self.ev = np.zeros(self.n, bool)
        self.ev[ev] = True
        self.torre = df.hay_radiobase.to_numpy() == 1
        self.actual = (df.origen == "actual").to_numpy()
        self.region = {"base": self.actual, "nueva": ~self.actual, "todas": np.ones(self.n, bool)}
        self.parr = df.parroquia.to_numpy()
        self.bloques = np.unique(df.bloque_2km)
        self.bloque_i = pd.Series(np.arange(len(self.bloques)), index=self.bloques)[df.bloque_2km].to_numpy()

    def pool(self, escenario):
        ampliar, sin_np = ESCENARIOS[escenario]
        m = np.ones(self.n, bool) if ampliar else self.actual.copy()
        if sin_np:
            m &= ~(np.isin(self.parr, NP) & self.neg)
        return m & (self.pos | self.neg)

    def pliegues(self, semilla, n=5):
        perm = np.random.default_rng(semilla).permutation(len(self.bloques)) % n
        return perm[self.bloque_i]

    def tapado(self, en_k, buffer_m):
        """Celdas del pliegue + las que están a ≤ buffer_m de él."""
        if buffer_m <= 0:
            return en_k.copy()
        d = cKDTree(self.xy[en_k]).query(self.xy, distance_upper_bound=buffer_m + 1)[0]
        return en_k | (d <= buffer_m)


def ajustar_predecir(D, pool_k, en_k, semilla, bosques, ratio, rf=RF, fuera=None):
    """Ensamble de ``bosques`` Random Forest (todos los positivos + una muestra distinta de pseudo-ausencias) entrenado con
    ``pool_k`` y evaluado en las celdas ``en_k``. Devuelve la probabilidad media."""
    pos_k, neg_k = np.flatnonzero(pool_k & D.pos), np.flatnonzero(pool_k & D.neg)
    acum = np.zeros(en_k.sum())
    for r in range(bosques):
        rr = np.random.default_rng(semilla + r)
        neg_r = rr.choice(neg_k, size=min(len(neg_k), int(ratio * len(pos_k))), replace=False)
        ii = np.concatenate([pos_k, neg_r])
        yy = np.concatenate([np.ones(len(pos_k), int), np.zeros(len(neg_r), int)])
        m = RandomForestClassifier(random_state=semilla + r, n_jobs=-1, **rf).fit(D.X[ii], yy)
        acum += m.predict_proba(D.X[en_k])[:, 1]
    return acum / bosques


def cv_espacial(D, escenario, semilla, buffer_m=500, bosques=4, ratio=1, n_pliegues=5, pliegue=None, tap_cache=None):
    """Probabilidad fuera de bloque de todas las celdas (cada una predicha por modelos que no vieron su bloque)."""
    pliegue = D.pliegues(semilla, n_pliegues) if pliegue is None else pliegue
    pool = D.pool(escenario)
    prob = np.zeros(D.n)
    for k in range(n_pliegues):
        en_k = pliegue == k
        tap = tap_cache[k] if tap_cache is not None else D.tapado(en_k, buffer_m)
        prob[en_k] = ajustar_predecir(D, pool & ~tap, en_k, semilla + 1000 * k, bosques, ratio)
    return prob + np.random.default_rng(SEMILLA).uniform(0, 1e-9, D.n)


def cv_parroquia(D, escenario, semilla, buffer_m=500, bosques=4, ratio=1):
    """Una parroquia fuera en cada pliegue (con 500 m de buffer alrededor de ella). Predice solo las parroquias de
    prueba: las 11 actuales y, en los escenarios ampliados, también las nuevas."""
    ampliar, _ = ESCENARIOS[escenario]
    pool = D.pool(escenario)
    prob = np.full(D.n, np.nan)
    parrs = sorted(set(D.parr[D.actual]) | (set(D.parr[~D.actual]) if ampliar else set()))
    for i, p in enumerate(parrs):
        en_k = D.parr == p
        prob[en_k] = ajustar_predecir(D, pool & ~D.tapado(en_k, buffer_m), en_k, semilla + 1000 * i, bosques, ratio)
    return prob + np.random.default_rng(SEMILLA).uniform(0, 1e-9, D.n)


def auditar_fuga(D, escenario, semilla, buffer_m, n_pliegues=5):
    """Positivos de entrenamiento a ≤ 250 m de una torre de prueba (celda con radiobase del pliegue). Con el buffer de
    500 m debe ser 0; sin buffer, los positivos vecinos de la torre de prueba que cruzan el borde del bloque sí entran."""
    pliegue, pool, total = D.pliegues(semilla, n_pliegues), D.pool(escenario), 0
    for k in range(n_pliegues):
        en_k = pliegue == k
        torres_k = D.xy[en_k & D.torre]
        if len(torres_k) == 0:
            continue
        ent = pool & ~D.tapado(en_k, buffer_m) & D.pos
        d = cKDTree(torres_k).query(D.xy[ent])[0]
        total += int((d <= ETIQUETA["radio_positivo_m"] + 1e-6).sum())
    return total


def _auc(y, p):
    return float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else np.nan


def metricas(D, prob, fraccion=0.10):
    """AUC y captura (% de celdas con torre en el 10 % de celdas con más probabilidad) por región: base (zona actual),
    nueva (parroquias añadidas) y todas. Evaluación de la sesión 5: torres frente a celdas a > 500 m de toda torre."""
    out = {}
    for nombre, reg in D.region.items():
        m = D.ev & reg & ~np.isnan(prob)
        out[f"auc_{nombre}"] = _auc(D.torre[m].astype(int), prob[m])
        cel = reg & ~np.isnan(prob)
        if not cel.any():
            out.update({f"auc_{nombre}": np.nan, f"captura10_{nombre}": np.nan, f"torres_{nombre}": 0})
            continue
        corte = np.quantile(prob[cel], 1 - fraccion)
        t = cel & D.torre
        out[f"captura10_{nombre}"] = float((prob[t] >= corte).mean()) if t.sum() else np.nan
        out[f"torres_{nombre}"] = int(t.sum())
    m = D.ev & D.actual & ~np.isnan(prob) & ~np.isin(D.parr, NP)
    out["auc_base_sin_NP"] = _auc(D.torre[m].astype(int), prob[m])     # sin las celdas de Nulti y Paccha en la evaluación
    return out


def por_parroquia(D, prob):
    """AUC y captura 10 % dentro de cada parroquia con torres (ranking solo entre sus celdas)."""
    filas = []
    for p in sorted(set(D.parr)):
        cel = (D.parr == p) & ~np.isnan(prob)
        if not cel.any():
            continue
        t = cel & D.torre
        if t.sum() == 0:
            continue
        m = cel & D.ev
        corte = np.quantile(prob[cel], 0.9)
        filas.append({"parroquia": p, "origen": "actual" if D.actual[cel][0] else "nueva", "torres": int(t.sum()),
                      "auc": _auc(D.torre[m].astype(int), prob[m]), "captura10": float((prob[t] >= corte).mean()),
                      "percentil_medio_torres": float(np.mean([(prob[cel] <= v).mean() * 100 for v in prob[t]]))})
    return pd.DataFrame(filas)
