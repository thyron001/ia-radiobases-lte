# -*- coding: utf-8 -*-
"""
Sesión RF 3 - Las perillas del bosque.

Sobre el ejemplo sintético de `Random Forest/ejemplo_random_forest.py` (600 celdas,
corte fijo en 3,0, 46 % de adecuadas) barre una perilla cada vez, dejando las demás
como en el ejemplo (200 árboles, max_depth=None, min_samples_leaf=1):

  - n_estimators      5, 25, 100, 500
  - max_depth         2, 5, 10, None
  - min_samples_leaf  1, 5, 20

En cada punto mide el F1 de la clase «adecuada» de tres formas:
  - prueba          el reparto 75/25 del ejemplo (lo que pide la sesión)
  - entrenamiento   sobre las mismas celdas con que aprendió: la distancia entre
                    este y el de prueba es el sobreajuste
  - VC 5 pliegues   validación cruzada estratificada sobre las 600 celdas, media y
                    desviación: dice si una diferencia es real o es ruido del reparto
y el tiempo de entrenamiento.

Deja:
  - figuras/rf_hiperparámetros_demo.png
  - salidas/sesion3_hiperparametros/metricas_sesion3.csv
  - salidas/sesion3_hiperparametros/salida_sesion3.txt

Uso:  python scripts/sesion3_hiperparametros.py
"""

import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import (StratifiedKFold, cross_val_score,
                                     train_test_split)

PIPELINE = Path(__file__).resolve().parents[1]
SALIDAS = PIPELINE / "salidas" / "sesion3_hiperparametros"
FIGURA = PIPELINE / "figuras" / "rf_hiperparámetros_demo.png"

N = 600
SEMILLA = 42
# Configuración del ejemplo; cada barrido cambia solo una de estas claves.
BASE = {"n_estimators": 200, "max_depth": None, "min_samples_leaf": 1}
BARRIDOS = {
    "n_estimators": [5, 25, 100, 500],
    "max_depth": [2, 5, 10, None],
    "min_samples_leaf": [1, 5, 20],
}
# Repeticiones para el tiempo: una sola medición de milisegundos es ruido.
REPETICIONES_TIEMPO = 3

GRIS = "#888780"
TINTA = "#2C2C2A"
BORDE = "#D3D1C7"
# Colores de serie comprobados con el validador de paletas (daltonismo incluido).
AZUL = "#2a78d6"
NARANJA = "#eb6834"
VIOLETA = "#4a3aa7"

plt.rcParams.update({
    "font.size": 9,
    "text.color": TINTA,
    "axes.labelcolor": TINTA,
    "axes.edgecolor": GRIS,
    "xtick.color": TINTA,
    "ytick.color": TINTA,
})


def es(valor, decimales=3):
    """Número con coma decimal."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def generar_ejemplo():
    """La misma malla y la misma etiqueta del ejemplo original."""
    rng = np.random.default_rng(SEMILLA)
    datos = pd.DataFrame({
        "senal_actual_dbm": rng.uniform(-125, -70, N).round(1),
        "dist_radiobase_km": rng.uniform(0.2, 8.0, N).round(2),
        "altitud_m": rng.uniform(2500, 3200, N).round(0),
        "pendiente_grados": rng.uniform(0, 45, N).round(1),
        "poblacion_servida": rng.integers(0, 2000, N),
        "dist_via_km": rng.uniform(0.0, 3.0, N).round(2),
    })
    puntaje_oculto = (
          2.0 * (datos["senal_actual_dbm"] < -105)
        + 1.5 * (datos["poblacion_servida"] > 600)
        + 1.0 * (datos["pendiente_grados"] < 20)
        + 0.5 * (datos["dist_via_km"] < 1.5)
        + 0.5 * (datos["dist_radiobase_km"] > 2.0)
        + rng.normal(0, 0.6, N)
    )
    return datos, (puntaje_oculto >= 3.0).astype(int)


def medir(X, y, particion, perilla, valor):
    """Entrena con una perilla cambiada y devuelve las tres mediciones de F1."""
    X_ent, X_pru, y_ent, y_pru = particion
    parametros = {**BASE, perilla: valor, "random_state": SEMILLA}

    tiempos = []
    for _ in range(REPETICIONES_TIEMPO):
        modelo = RandomForestClassifier(**parametros)
        inicio = time.perf_counter()
        modelo.fit(X_ent, y_ent)
        tiempos.append(time.perf_counter() - inicio)

    pliegues = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
    f1_vc = cross_val_score(RandomForestClassifier(**parametros), X, y,
                            cv=pliegues, scoring="f1")

    # Profundidad real alcanzada: con max_depth=None no hay tope.
    profundidad = np.mean([arbol.get_depth() for arbol in modelo.estimators_])

    return {
        "perilla": perilla,
        "valor": "None" if valor is None else valor,
        "f1_prueba": f1_score(y_pru, modelo.predict(X_pru)),
        "f1_entrenamiento": f1_score(y_ent, modelo.predict(X_ent)),
        "f1_vc_media": f1_vc.mean(),
        "f1_vc_desv": f1_vc.std(),
        "tiempo_s": min(tiempos),
        "profundidad_media": profundidad,
    }


def imprimir(filas):
    for perilla, valores in BARRIDOS.items():
        print("\n" + "=" * 78)
        print(f"PERILLA: {perilla}   (resto como en el ejemplo: {BASE})")
        print("=" * 78)
        print(f"{'valor':>6} | {'F1 prueba':>9} | {'F1 entren.':>10} | "
              f"{'brecha':>6} | {'F1 VC (media ± desv.)':>21} | {'tiempo':>8} | "
              f"{'prof. media':>11}")
        for f in (f for f in filas if f["perilla"] == perilla):
            brecha = f["f1_entrenamiento"] - f["f1_prueba"]
            print(f"{str(f['valor']):>6} | {f['f1_prueba']:9.3f} | "
                  f"{f['f1_entrenamiento']:10.3f} | {brecha:6.3f} | "
                  f"{f['f1_vc_media']:13.3f} ± {f['f1_vc_desv']:.3f} | "
                  f"{f['tiempo_s']:7.3f}s | {f['profundidad_media']:11.1f}")
        de_esta = [f for f in filas if f["perilla"] == perilla]
        rango_pru = (max(f["f1_prueba"] for f in de_esta)
                     - min(f["f1_prueba"] for f in de_esta))
        rango_vc = (max(f["f1_vc_media"] for f in de_esta)
                    - min(f["f1_vc_media"] for f in de_esta))
        print(f"Rango del F1: prueba {rango_pru:.3f} | VC {rango_vc:.3f}")


def graficar(filas):
    fig, ejes = plt.subplots(1, 3, figsize=(12, 4.6), sharey=True)
    fig.subplots_adjust(top=0.80, bottom=0.24, left=0.06, right=0.98, wspace=0.08)
    fig.text(0.06, 0.95, "Las perillas del bosque: F1 de la clase «adecuada»",
             fontsize=13, color=TINTA)
    fig.text(0.06, 0.905,
             "Ejemplo sintético, 600 celdas. Se mueve una perilla cada vez; el resto "
             "queda como en el ejemplo (200 árboles, max_depth=None, "
             "min_samples_leaf=1).", fontsize=9, color=GRIS)

    titulos = {
        "n_estimators": "n_estimators (número de árboles)",
        "max_depth": "max_depth (profundidad máxima)",
        "min_samples_leaf": "min_samples_leaf (celdas mínimas por hoja)",
    }
    for eje, (perilla, valores) in zip(ejes, BARRIDOS.items()):
        de_esta = [f for f in filas if f["perilla"] == perilla]
        x = np.arange(len(valores))
        entren = [f["f1_entrenamiento"] for f in de_esta]
        prueba = [f["f1_prueba"] for f in de_esta]
        vc = np.array([f["f1_vc_media"] for f in de_esta])
        desv = np.array([f["f1_vc_desv"] for f in de_esta])

        eje.fill_between(x, vc - desv, vc + desv, color=VIOLETA, alpha=0.12,
                         linewidth=0)
        eje.plot(x, entren, color=NARANJA, linewidth=2, linestyle="--", marker="s",
                 markersize=7, label="Entrenamiento (celdas ya vistas)")
        eje.plot(x, vc, color=VIOLETA, linewidth=2, marker="^", markersize=7,
                 label="Validación cruzada, 5 pliegues (± 1 desv.)")
        eje.plot(x, prueba, color=AZUL, linewidth=2, marker="o", markersize=7,
                 label="Prueba (reparto 75/25 del ejemplo)")
        for xi, p in zip(x, prueba):
            eje.annotate(es(p), (xi, p), textcoords="offset points", xytext=(0, -15),
                         ha="center", fontsize=8, color=TINTA)

        etiquetas = [str(v) for v in valores]
        if perilla == "n_estimators":
            # El costo va en las etiquetas del eje: un segundo eje y no se usa.
            etiquetas = [f"{v}\n{es(f['tiempo_s'], 2)} s"
                         for v, f in zip(valores, de_esta)]
        eje.set_xticks(x, etiquetas)
        eje.set_xlim(-0.4, len(valores) - 0.6)
        eje.set_title(titulos[perilla], fontsize=10, loc="left", color=TINTA)
        for lado in ("top", "right"):
            eje.spines[lado].set_visible(False)
        eje.grid(axis="y", color=BORDE, linewidth=0.6)
        eje.set_axisbelow(True)
        eje.set_ylim(0.6, 1.02)
        eje.set_yticks(np.arange(0.6, 1.01, 0.1))
        eje.yaxis.set_major_formatter(lambda valor, _: es(valor, 1))

    ejes[0].set_ylabel("F1 de la clase «adecuada»")
    ejes[0].set_xlabel("árboles · tiempo de entrenamiento", fontsize=8.5)
    manejadores, nombres = ejes[0].get_legend_handles_labels()
    fig.legend(manejadores, nombres, loc="lower center", ncol=3, frameon=False,
               fontsize=8.5, bbox_to_anchor=(0.52, 0.0))
    fig.text(0.06, 0.08,
             "La distancia entre la línea de entrenamiento y las otras dos es el "
             "sobreajuste. La banda violeta es el ruido esperable de una sola medición.",
             fontsize=8.5, color=GRIS)

    FIGURA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURA, dpi=200)
    plt.close(fig)


class Tee:
    """Escribe a la consola y al archivo al mismo tiempo."""

    def __init__(self, archivo):
        self.archivo = archivo

    def write(self, texto):
        sys.__stdout__.write(texto)
        self.archivo.write(texto)

    def flush(self):
        sys.__stdout__.flush()
        self.archivo.flush()


def main():
    # La consola de Windows usa cp1252 y no sabe escribir «±» ni las comillas.
    try:
        sys.__stdout__.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    SALIDAS.mkdir(parents=True, exist_ok=True)

    X, y = generar_ejemplo()
    particion = train_test_split(X, y, test_size=0.25, random_state=SEMILLA,
                                 stratify=y)
    filas = [medir(X, y, particion, perilla, valor)
             for perilla, valores in BARRIDOS.items() for valor in valores]

    with open(SALIDAS / "salida_sesion3.txt", "w", encoding="utf-8") as archivo:
        sys.stdout = Tee(archivo)
        print("SESIÓN RF 3 - Las perillas del bosque")
        print(f"Ejemplo sintético: {N} celdas, {int(y.sum())} adecuadas "
              f"({100 * y.mean():.1f} %). F1 de la clase «adecuada».")
        print("El tiempo es el mínimo de "
              f"{REPETICIONES_TIEMPO} entrenamientos; depende de la máquina.")
        imprimir(filas)
        sys.stdout = sys.__stdout__

    pd.DataFrame(filas).round(4).to_csv(SALIDAS / "metricas_sesion3.csv", index=False)
    graficar(filas)
    print(f"\nFigura en {FIGURA}")


if __name__ == "__main__":
    main()
