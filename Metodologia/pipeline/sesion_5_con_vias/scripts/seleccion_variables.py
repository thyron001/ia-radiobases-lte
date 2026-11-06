"""Selección de variables por eliminación hacia atrás guiada por la ganancia de Gini.

Parte de todas las candidatas y, en cada paso, evalúa el conjunto sin fuga (bloques de 2 km con
buffer de 500 m, 4 repartos de bloques, 3 bosques por pliegue), mide la ganancia de Gini de cada
variable y quita la de menor Gini. Se repite hasta quedar 4 variables. Guarda la trayectoria
(variables, AUC, captura 10 %, Gini medio y mínimo) en salidas/seleccion_<pista>.json.

Pistas:
  con_vias  todas las candidatas (originales sin las distancias a la ciudad + vías + terreno nuevo)
  sin_vias  las mismas pero sin las 5 variables de vías

Uso:  python seleccion_variables.py con_vias     (o sin_vias)
"""
import json
import sys
import time

from modelo_sitios_comun import (NUEVAS_TERRENO, PREDICTORES_CTX, SALIDAS, VIAS, cargar,
                                 evaluar_fuera_de_bloque)

ETIQUETA = dict(buffer_negativos_m=500, radio_positivo_m=250)
RF = dict(n_estimators=300, max_depth=None, min_samples_leaf=5, max_features="sqrt", class_weight=None)
EXCLUIDAS = {"dist_area_urbana_m", "dist_centro_cuenca_m"}


def candidatas(pista):
    base = [c for c in PREDICTORES_CTX if c not in EXCLUIDAS] + NUEVAS_TERRENO
    return base + VIAS if pista == "con_vias" else base


def main(pista):
    df = cargar()
    vars_ = candidatas(pista)
    pasos = []
    t0 = time.time()
    while len(vars_) >= 4:
        r = evaluar_fuera_de_bloque(df, vars_, ETIQUETA, RF, bosques=3, particiones=4)
        g = r["gini"]
        # Gini de una columna de ruido puro agregada al conjunto (referencia: lo que "aporta" sin información)
        ruido = evaluar_fuera_de_bloque(df, vars_ + ["control_ruido"], ETIQUETA, RF, bosques=1,
                                        particiones=1)["gini"]["control_ruido"] if len(vars_) in (candidatas(pista).__len__(),) else None
        peor = min(g, key=g.get)
        pasos.append({"n": len(vars_), "variables": list(vars_), "auc": r["auc"], "auc_std": r["auc_std"],
                      "captura10": r["captura10"], "captura10_std": r["captura10_std"], "gini": g,
                      "gini_ruido": ruido, "gini_medio": 1 / len(vars_), "gini_min": g[peor],
                      "sale": peor})
        print(f"{pista} n={len(vars_):>2} AUC={r['auc']:.3f}±{r['auc_std']:.3f} cap10={r['captura10']:.3f} "
              f"Gini min={g[peor]:.3f} ({peor}) ruido={ruido} · {(time.time() - t0) / 60:.1f} min",
              flush=True)
        vars_.remove(peor)
        (SALIDAS / f"seleccion_{pista}.json").write_text(json.dumps(pasos, ensure_ascii=False, indent=1),
                                                        encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
