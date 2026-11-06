"""Compara conjuntos de variables con semillas nuevas (no las usadas para elegirlos).

Conjuntos: los de la sesión 4 (16), los elegidos por Gini sin vías y con vías (trayectoria de
seleccion_*.json) y las variantes de vías _b (sin caminos de servicio) y _c (solo vías jerárquicas).
Evaluación sin fuga: bloques de 2 km + buffer 500 m, 8 repartos, 4 bosques por pliegue, semilla 2026.
Guarda salidas/comparacion.json.
"""
import json
import time

from modelo_sitios_comun import SALIDAS, SESION4, cargar, evaluar_fuera_de_bloque

ETIQUETA = dict(buffer_negativos_m=500, radio_positivo_m=250)
RF = dict(n_estimators=300, max_depth=None, min_samples_leaf=5, max_features="sqrt", class_weight=None)


def conjunto(pista, n):
    d = {p["n"]: p for p in json.loads((SALIDAS / f"seleccion_{pista}.json").read_text(encoding="utf-8"))}
    return d[n]["variables"]


def variante(vars_, suf):
    return [v + "_" + suf if v.startswith(("long_vias", "dist_via_m")) else v for v in vars_]


def main():
    df = cargar()
    conjuntos = {"S4_16": SESION4, "SinVias_12": conjunto("sin_vias", 12), "SinVias_19": conjunto("sin_vias", 19)}
    for n in (10, 12, 23):
        base = conjunto("con_vias", n)
        conjuntos[f"ConVias_{n}"] = base
        conjuntos[f"ConVias_{n}_b"] = variante(base, "b")
        conjuntos[f"ConVias_{n}_c"] = variante(base, "c")
    res = {}
    t0 = time.time()
    for nombre, v in conjuntos.items():
        r = evaluar_fuera_de_bloque(df, v, ETIQUETA, RF, bosques=4, particiones=8, semilla=2026)
        r.pop("prob")
        r["variables"] = v
        res[nombre] = r
        print(f"{nombre:<14} n={len(v):>2} AUC={r['auc']:.3f}±{r['auc_std']:.3f} cap10={r['captura10']:.3f}"
              f"±{r['captura10_std']:.3f} · {(time.time() - t0) / 60:.1f} min", flush=True)
        (SALIDAS / "comparacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
