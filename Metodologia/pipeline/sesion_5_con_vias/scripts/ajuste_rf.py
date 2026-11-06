"""Ajuste fino del Random Forest sobre el conjunto elegido (ConVias_10_b): max_features y hoja mínima.

Semilla 7 (distinta de la de selección, 42, y de la de comparación, 2026). Guarda salidas/ajuste_rf.json.
"""
import itertools
import json

from modelo_sitios_comun import SALIDAS, cargar, evaluar_fuera_de_bloque

ETIQUETA = dict(buffer_negativos_m=500, radio_positivo_m=250)


def main():
    comp = json.loads((SALIDAS / "comparacion.json").read_text(encoding="utf-8"))
    pred = comp["ConVias_10_b"]["variables"]
    df = cargar()
    res = []
    for mf, hoja in itertools.product(["sqrt", 0.5, 1.0], [3, 5, 10]):
        rf = dict(n_estimators=300, max_depth=None, min_samples_leaf=hoja, max_features=mf, class_weight=None)
        r = evaluar_fuera_de_bloque(df, pred, ETIQUETA, rf, bosques=3, particiones=6, semilla=7)
        res.append({"max_features": mf, "min_samples_leaf": hoja, "auc": r["auc"], "auc_std": r["auc_std"],
                    "captura10": r["captura10"], "captura10_std": r["captura10_std"]})
        print(f"max_features={mf} hoja={hoja:>2} AUC={r['auc']:.3f} cap10={r['captura10']:.3f}", flush=True)
    (SALIDAS / "ajuste_rf.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
