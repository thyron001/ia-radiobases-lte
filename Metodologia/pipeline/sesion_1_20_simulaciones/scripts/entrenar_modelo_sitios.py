"""Entrenamiento del modelo de sitios LTE (Random Forest, presencia / pseudo-ausencia).

Corre las simulaciones en tandas. Cada simulación cambia una "perilla" respecto de la anterior,
guarda sus métricas, la matriz de confusión y las probabilidades fuera de muestra en
pipeline/sesion_1_20_simulaciones/salidas/simulaciones/. La justificación de cada cambio está en
reporte_modelo_sitios.py.

Uso:
    python entrenar_modelo_sitios.py tanda1        # o tanda2, tanda3, final
"""
import sys

import json

from modelo_sitios_comun import (COBERTURA, PREDICTORES, PREDICTORES_CTX, SALIDAS, cargar,
                                 importancia_permutacion, simular)

RF_BASE = {"n_estimators": 300, "max_depth": None, "min_samples_leaf": 1, "max_features": "sqrt",
           "class_weight": None}


def tanda1(df):
    P = PREDICTORES + ["control_ruido"]
    simular(df, "S01_azar", P, {"buffer_negativos_m": 0}, RF_BASE, cv="azar",
            descripcion="Punto de partida: positivos = celdas con torre, negativos = todas las demás; "
                        "validación cruzada al azar celda por celda.")
    simular(df, "S02_espacial", P, {"buffer_negativos_m": 0}, RF_BASE,
            descripcion="Igual que S01 pero con validación cruzada espacial por bloques de 2 km.")
    simular(df, "S03_buffer500", P, {"buffer_negativos_m": 500}, RF_BASE,
            descripcion="Pseudo-ausencias solo a más de 500 m de toda radiobase.")
    simular(df, "S04_balanceado", P, {"buffer_negativos_m": 500}, {**RF_BASE, "class_weight": "balanced_subsample"},
            descripcion="S03 con pesos de clase balanceados en cada árbol.")
    simular(df, "S05_radio150", P, {"buffer_negativos_m": 500, "radio_positivo_m": 150},
            {**RF_BASE, "class_weight": "balanced_subsample"},
            descripcion="S04 con positivos ampliados a las celdas vecinas (≤ 150 m) de cada torre.")


ET_BASE = {"buffer_negativos_m": 500, "radio_positivo_m": 150}


def tanda2(df):
    P = PREDICTORES + ["control_ruido"]
    ens = {**ET_BASE, "ratio_negativos": 10}
    simular(df, "S06_ensamble", P, ens, RF_BASE, repeticiones=10,
            descripcion="Ensamble de 10 bosques; cada uno con todos los positivos y 10 pseudo-ausencias por "
                        "positivo, tomadas al azar.")
    for hoja in (5, 10, 20):
        simular(df, f"S07_hoja{hoja}", P, ens, {**RF_BASE, "min_samples_leaf": hoja}, repeticiones=10,
                descripcion=f"S06 con min_samples_leaf = {hoja}: hojas más grandes, probabilidades más suaves.")
    for prof in (6, 12):
        simular(df, f"S08_prof{prof}", P, ens, {**RF_BASE, "min_samples_leaf": 5, "max_depth": prof}, repeticiones=10,
                descripcion=f"Profundidad máxima {prof}.")
    simular(df, "S09_maxfeat05", P, ens, {**RF_BASE, "min_samples_leaf": 5, "max_features": 0.5}, repeticiones=10,
            descripcion="max_features = 0,5 (cada división mira la mitad de las variables).")
    for buf in (300, 1000):
        simular(df, f"S10_buffer{buf}", P, {**ens, "buffer_negativos_m": buf}, {**RF_BASE, "min_samples_leaf": 5},
                repeticiones=10, descripcion=f"Pseudo-ausencias a más de {buf} m.")
    for rad in (100, 250):
        simular(df, f"S11_radio{rad}", P, {**ens, "radio_positivo_m": rad}, {**RF_BASE, "min_samples_leaf": 5},
                repeticiones=10, descripcion=f"Positivos ampliados a {rad} m.")
    for ratio in (3, 30):
        simular(df, f"S12_ratio{ratio}", P, {**ens, "ratio_negativos": ratio}, {**RF_BASE, "min_samples_leaf": 5},
                repeticiones=10, descripcion=f"{ratio} pseudo-ausencias por positivo.")


ET_ENS = {**ET_BASE, "ratio_negativos": 10}
RF_ELEGIDO = {**RF_BASE, "min_samples_leaf": 5}


def tanda3(df):
    P = PREDICTORES_CTX + ["control_ruido"]
    simular(df, "S13_contexto", P, ET_ENS, RF_ELEGIDO, repeticiones=10,
            descripcion="S07 (hoja 5) + contexto urbano: distancia al borde urbano y al centro de Cuenca, "
                        "población a 5 km y PoI a 2 km.")
    imp = importancia_permutacion(df, P, ET_ENS, RF_ELEGIDO, repeticiones=10)
    imp.to_csv(SALIDAS / "importancia_S13.csv", encoding="utf-8-sig")
    print(imp.round(4).to_string())
    ruido = imp.loc["control_ruido", "permutacion"] + imp.loc["control_ruido", "permutacion_std"]
    elegidas = [c for c in imp.index if c != "control_ruido" and imp.loc[c, "permutacion"] > ruido]
    (SALIDAS / "variables_elegidas.json").write_text(json.dumps(elegidas, ensure_ascii=False), encoding="utf-8")
    print("elegidas:", elegidas)
    simular(df, "S14_seleccion", elegidas + ["control_ruido"], ET_ENS, RF_ELEGIDO, repeticiones=10,
            descripcion="Solo las variables cuya importancia por permutación supera la del control de ruido "
                        "(media + 1 desviación).")
    simular(df, "S15_fuga_cobertura", P + COBERTURA, ET_ENS, RF_ELEGIDO, repeticiones=10,
            descripcion="Demostración: S13 + variables de cobertura 4G. Junto a una torre la señal es alta "
                        "porque la torre está ahí: el modelo «hace trampa».")


def tanda4(df):
    elegidas = json.loads((SALIDAS / "variables_elegidas.json").read_text(encoding="utf-8"))
    P = elegidas + ["control_ruido"]
    simular(df, "S16_seleccion_radio250", P, {**ET_ENS, "radio_positivo_m": 250}, RF_ELEGIDO, repeticiones=10,
            descripcion="S14 con positivos ampliados a 250 m (en la tanda 2 era la mejor captura del 20 %).")
    simular(df, "S17_mas_arboles", P, ET_ENS, {**RF_ELEGIDO, "n_estimators": 600}, repeticiones=20,
            descripcion="S14 con 600 árboles por bosque y 20 bosques en el ensamble: ¿hace falta más modelo?")
    simular(df, "S18_extra_trees", P, ET_ENS, {**RF_ELEGIDO, "algoritmo": "extra"}, repeticiones=10,
            descripcion="Comparación: Extra Trees (árboles con cortes al azar) con la misma configuración.")
    simular(df, "S19_gradient_boosting", P, ET_ENS, {"algoritmo": "hgb", "max_depth": 4, "learning_rate": 0.05,
                                                     "max_iter": 300, "min_samples_leaf": 10}, repeticiones=10,
            descripcion="Comparación: gradient boosting (HistGradientBoosting) con la misma configuración.")
    simular(df, "S20_por_parroquia", P, ET_ENS, RF_ELEGIDO, repeticiones=10, cv="parroquia",
            descripcion="S14 validado dejando fuera una parroquia entera cada vez (11 pliegues).")
    estab = []
    for nombre, pred, et in (("S13", PREDICTORES_CTX + ["control_ruido"], ET_ENS), ("S14", P, ET_ENS),
                             ("S16", P, {**ET_ENS, "radio_positivo_m": 250})):
        for semilla in (1, 2, 3, 4, 5):
            r = simular(df, f"estab_{nombre}_{semilla}", pred, et, RF_ELEGIDO, repeticiones=10, guardar=False,
                        semilla_cv=semilla)
            estab.append({"sim": nombre, "semilla": semilla, "auc": r["auc"], "captura_top10": r["captura_top10"],
                          "captura_top20": r["captura_top20"], "boyce": r["boyce"]})
    import pandas as pd
    t = pd.DataFrame(estab)
    t.to_csv(SALIDAS / "estabilidad.csv", index=False, encoding="utf-8-sig")
    print(t.groupby("sim")[["auc", "captura_top10", "captura_top20", "boyce"]].agg(["mean", "std"]).round(3))


if __name__ == "__main__":
    df = cargar()
    globals()[sys.argv[1]](df)
