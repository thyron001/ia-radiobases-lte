# -*- coding: utf-8 -*-
"""
Sesión RF 2 - Métricas: por qué la exactitud engaña.

Repite el ejemplo sintético de `Random Forest/ejemplo_random_forest.py` forzando
la proporción de celdas «adecuadas» al 10, 30, 50 y 70 %. En cada escenario
entrena el mismo bosque, saca la matriz de confusión, calcula a mano exactitud,
precisión, recall y F1 a partir de VP, FP, VN y FN, y los contrasta con
scikit-learn y con un modelo trivial que responde siempre la clase mayoritaria.

Deja en `salidas/sesion2_metricas/`:
  - reporte_sesion2_metricas.pdf   mediciones, matrices y cálculos
  - metricas_sesion2.csv           una fila por escenario
  - salida_sesion2.txt             lo mismo que se imprime en pantalla

Uso:  python scripts/sesion2_metricas.py
"""

import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, precision_recall_fscore_support)
from sklearn.model_selection import train_test_split

PIPELINE = Path(__file__).resolve().parents[1]
SALIDAS = PIPELINE / "salidas" / "sesion2_metricas"
PDF = SALIDAS / "reporte_sesion2_metricas.pdf"

# Proporción de celdas «adecuadas» que se fuerza en cada escenario (%).
PROPORCIONES = (10, 30, 50, 70)
N = 600          # mismas celdas que el ejemplo original
SEMILLA = 42

TEAL = "#1D9E75"
GRIS = "#888780"
TINTA = "#2C2C2A"
BORDE = "#D3D1C7"
FONDO = "#F1EFE8"
# Colores de serie comprobados con el validador de paletas (daltonismo incluido).
AZUL = "#2a78d6"
NARANJA = "#eb6834"
VIOLETA = "#4a3aa7"
AMARILLO = "#eda100"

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


def generar_malla():
    """La misma malla sintética del ejemplo, con el puntaje oculto sin umbralizar."""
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
    return datos, puntaje_oculto


def correr_escenario(datos, puntaje, proporcion):
    """Fuerza la proporción de adecuadas, entrena y mide."""
    # En el ejemplo el corte es fijo (puntaje >= 3,0 -> 46 % de adecuadas). Aquí
    # el corte se mueve hasta que exactamente el `proporcion` % de las celdas
    # con mayor puntaje quede como adecuada. Las variables no cambian.
    cuantas = round(N * proporcion / 100)
    umbral = np.sort(puntaje.to_numpy())[::-1][cuantas - 1]
    y = (puntaje >= umbral).astype(int)

    X_ent, X_pru, y_ent, y_pru = train_test_split(
        datos, y, test_size=0.25, random_state=SEMILLA, stratify=y
    )
    modelo = RandomForestClassifier(n_estimators=200, max_depth=None,
                                    random_state=SEMILLA)
    modelo.fit(X_ent, y_ent)
    y_pred = modelo.predict(X_pru)

    # Modelo trivial: no mira las variables, responde siempre la clase mayoritaria.
    trivial = DummyClassifier(strategy="most_frequent").fit(X_ent, y_ent)
    y_trivial = trivial.predict(X_pru)

    vn, fp, fn, vp = (int(v) for v in confusion_matrix(y_pru, y_pred).ravel())
    total = vn + fp + fn + vp

    # --- cálculo «a mano»: solo aritmética sobre los cuatro números ---
    exactitud = (vp + vn) / total
    precision = vp / (vp + fp)
    recall = vp / (vp + fn)
    f1 = 2 * precision * recall / (precision + recall)

    # --- lo que dice scikit-learn ---
    p_sk, r_sk, f_sk, _ = precision_recall_fscore_support(y_pru, y_pred,
                                                          labels=[0, 1])
    p_tr, r_tr, f_tr, _ = precision_recall_fscore_support(
        y_pru, y_trivial, labels=[0, 1], zero_division=0)

    return {
        "proporcion": proporcion,
        "umbral": float(umbral),
        "adecuadas": int(y.sum()),
        "entrenamiento": len(X_ent),
        "prueba": total,
        "prueba_adecuadas": int(y_pru.sum()),
        "VN": vn, "FP": fp, "FN": fn, "VP": vp,
        "exactitud": exactitud, "precision": precision, "recall": recall, "f1": f1,
        "sk_exactitud": accuracy_score(y_pru, y_pred),
        "sk_precision": p_sk[1], "sk_recall": r_sk[1], "sk_f1": f_sk[1],
        "sk_recall_no": r_sk[0],
        "trivial_clase": int(y_trivial[0]),
        "trivial_exactitud": accuracy_score(y_pru, y_trivial),
        "trivial_recall": r_tr[1], "trivial_f1": f_tr[1],
        "reporte": classification_report(y_pru, y_pred,
                                         target_names=["No adecuada", "Adecuada"]),
    }


def coincide(e):
    """True si el cálculo a mano y scikit-learn dan lo mismo."""
    return all(np.isclose(e[m], e[f"sk_{m}"])
               for m in ("exactitud", "precision", "recall", "f1"))


def lineas_calculo(e):
    """El cálculo a mano escrito con los números sustituidos."""
    vn, fp, fn, vp, total = e["VN"], e["FP"], e["FN"], e["VP"], e["prueba"]
    p, r = es(e["precision"]), es(e["recall"])
    return [
        f"Exactitud = (VP + VN) / total   = ({vp} + {vn}) / {total}"
        f" = {vp + vn} / {total} = {es(e['exactitud'])}",
        f"Precisión = VP / (VP + FP)      = {vp} / ({vp} + {fp})"
        f" = {vp} / {vp + fp} = {p}",
        f"Recall    = VP / (VP + FN)      = {vp} / ({vp} + {fn})"
        f" = {vp} / {vp + fn} = {r}",
        f"F1        = 2 · P · R / (P + R) = 2 · {p} · {r} / ({p} + {r})"
        f" = {es(e['f1'])}",
    ]


def frase_trivial(e):
    """Qué responde el modelo trivial y cuánto acierta."""
    respuesta = ("siempre «adecuada»" if e["trivial_clase"] == 1
                 else "siempre «no adecuada»")
    if e["proporcion"] == 50:
        respuesta += " (con 50/50 da igual cuál elija)"
    return respuesta


def imprimir(e):
    """Salida de consola de un escenario."""
    print("\n" + "=" * 70)
    print(f"ESCENARIO: {e['proporcion']} % de celdas adecuadas")
    print("=" * 70)
    print(f"Celdas: {N} | adecuadas: {e['adecuadas']} | "
          f"umbral del puntaje oculto: {e['umbral']:.3f}")
    print(f"Entrenamiento: {e['entrenamiento']} celdas | Prueba: {e['prueba']} celdas "
          f"({e['prueba_adecuadas']} adecuadas)")
    print("\nMatriz de confusión (filas = real, columnas = predicho):")
    print(pd.DataFrame(
        [[e["VN"], e["FP"]], [e["FN"], e["VP"]]],
        index=["Real: no adecuada", "Real: adecuada"],
        columns=["Pred: no adecuada", "Pred: adecuada"],
    ).to_string())
    print(f"\nVP = {e['VP']}   FP = {e['FP']}   VN = {e['VN']}   FN = {e['FN']}")
    print("\nCálculo a mano (clase adecuada):")
    for linea in lineas_calculo(e):
        print("  " + linea)
    print("\nReporte de scikit-learn:")
    print(e["reporte"])
    print(f"¿Coincide el cálculo a mano con scikit-learn? "
          f"{'sí' if coincide(e) else 'NO'}")
    print(f"Modelo trivial ({frase_trivial(e)}): "
          f"exactitud {e['trivial_exactitud']:.3f}")


def estilo_tabla(tabla, tamano=8):
    tabla.auto_set_font_size(False)
    tabla.set_fontsize(tamano)
    for (fila, _), celda in tabla.get_celld().items():
        celda.set_edgecolor(BORDE)
        if fila == 0:
            celda.set_facecolor(FONDO)
            celda.set_text_props(color=TINTA)


def portada(pdf, escenarios):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.94, "Sesión RF 2 · Métricas: por qué la exactitud engaña",
             fontsize=17, color=TINTA)
    fig.text(0.08, 0.915,
             "Ejemplo didáctico con datos sintéticos · Ubicación de radiobases LTE "
             "en El Valle", fontsize=9.5, color=GRIS)
    fig.text(0.08, 0.895, f"Tyrone Novillo · {date.today().strftime('%d/%m/%Y')}",
             fontsize=9.5, color=GRIS)

    planteo = (
        "Qué se hizo\n\n"
        f"Se tomó la malla sintética del ejemplo ({N} celdas, seis variables) y se movió el\n"
        "corte del puntaje oculto para que exactamente el 10, 30, 50 y 70 % de las celdas\n"
        "quede etiquetado como «adecuada». Las variables, el reparto 75/25 estratificado,\n"
        "el bosque (200 árboles) y las semillas son los mismos en los cuatro escenarios:\n"
        "lo único que cambia es cuántas celdas adecuadas hay."
    )
    fig.text(0.08, 0.865, planteo, fontsize=9.5, color=TINTA, va="top", linespacing=1.5)

    encabezados = ["Adecuadas", "Prueba\n(adec. / total)", "VN", "FP", "FN", "VP",
                   "Exactitud", "Exactitud\nmodelo trivial", "Precisión*", "Recall*",
                   "F1*"]
    anchos = [0.09, 0.12, 0.06, 0.06, 0.06, 0.06, 0.09, 0.12, 0.09, 0.08, 0.07]
    filas = [[f"{e['proporcion']} %",
              f"{e['prueba_adecuadas']} / {e['prueba']}",
              e["VN"], e["FP"], e["FN"], e["VP"],
              es(e["exactitud"]), es(e["trivial_exactitud"]),
              es(e["precision"]), es(e["recall"]), es(e["f1"])] for e in escenarios]

    eje = fig.add_axes([0.05, 0.50, 0.90, 0.20])
    eje.axis("off")
    tabla = eje.table(cellText=filas, colLabels=encabezados, loc="upper center",
                      cellLoc="center", colWidths=anchos)
    estilo_tabla(tabla)
    tabla.scale(1, 1.7)
    for columna in range(len(encabezados)):
        tabla[0, columna].set_height(tabla[0, columna].get_height() * 1.5)

    fig.text(0.08, 0.535,
             "* Precisión, recall y F1 corresponden a la clase «adecuada». El modelo "
             "trivial no mira las variables:\n   responde siempre la clase mayoritaria.",
             fontsize=8.5, color=GRIS, va="top", linespacing=1.5)

    diez, cincuenta = escenarios[0], escenarios[2]
    lectura = (
        "Lo que muestran los números\n\n"
        f"•  La exactitud más alta ({es(diez['exactitud'])}) aparece en el escenario del "
        f"{diez['proporcion']} %, que es justo donde el\n"
        f"   bosque peor encuentra las celdas adecuadas: recall {es(diez['recall'])} y F1 "
        f"{es(diez['f1'])}.\n\n"
        f"•  En ese mismo escenario, responder siempre «no adecuada» ya da "
        f"{es(diez['trivial_exactitud'])} de exactitud\n"
        "   sin detectar una sola celda. El bosque solo añade "
        f"{es((diez['exactitud'] - diez['trivial_exactitud']) * 100, 1)} puntos porcentuales "
        "sobre ese piso.\n\n"
        f"•  Con clases equilibradas (50 %) la exactitud baja a {es(cincuenta['exactitud'])}, "
        f"pero el modelo es mejor:\n   F1 {es(cincuenta['f1'])} y "
        f"{es((cincuenta['exactitud'] - cincuenta['trivial_exactitud']) * 100, 1)} puntos "
        "sobre el modelo trivial.\n\n"
        "•  La exactitud depende de la proporción de clases; por sí sola no dice si el\n"
        "   modelo sirve. Hay que leerla junto al piso del modelo trivial y a las métricas\n"
        "   de la clase que interesa.\n\n"
        "Advertencia metodológica: los datos son sintéticos y la etiqueta proviene de una\n"
        "regla conocida con ruido. Las cifras no son resultados de la tesis. Con 150 celdas\n"
        "de prueba, en el escenario del 10 % solo hay 15 adecuadas: cada una vale 6,7\n"
        "puntos de recall."
    )
    fig.text(0.08, 0.47, lectura, fontsize=9.5, color=TINTA, va="top", linespacing=1.5)
    pdf.savefig(fig)
    plt.close(fig)


def pagina_escenario(pdf, e):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.945, f"Escenario: {e['proporcion']} % de celdas adecuadas",
             fontsize=14, color=TINTA)
    fig.text(0.08, 0.925,
             f"{N} celdas · {e['adecuadas']} adecuadas · corte del puntaje oculto en "
             f"{es(e['umbral'])} · entrenamiento {e['entrenamiento']} / prueba "
             f"{e['prueba']} ({e['prueba_adecuadas']} adecuadas)",
             fontsize=9, color=GRIS)

    # --- matriz de confusión ---
    fig.text(0.08, 0.885, "Matriz de confusión del conjunto de prueba", fontsize=10.5)
    matriz = np.array([[e["VN"], e["FP"]], [e["FN"], e["VP"]]])
    siglas = [["VN", "FP"], ["FN", "VP"]]
    pct = matriz / matriz.sum(axis=1, keepdims=True) * 100

    eje = fig.add_axes([0.16, 0.655, 0.30, 0.21])
    eje.imshow(pct, cmap="Greens", vmin=0, vmax=100)
    for i in range(2):
        for j in range(2):
            color = "white" if pct[i, j] > 55 else TINTA
            eje.text(j, i - 0.18, siglas[i][j], ha="center", va="center",
                     fontsize=9, color=color)
            eje.text(j, i + 0.08, f"{matriz[i, j]}", ha="center", va="center",
                     fontsize=16, color=color)
            eje.text(j, i + 0.32, f"{es(pct[i, j], 0)} % de la fila", ha="center",
                     va="center", fontsize=7.5, color=color)
    eje.set_xticks([0, 1], ["predicho:\nno adecuada", "predicho:\nadecuada"],
                   fontsize=8.5)
    eje.set_yticks([0, 1], ["real:\nno adecuada", "real:\nadecuada"], fontsize=8.5)
    eje.tick_params(length=0)
    for lado in eje.spines.values():
        lado.set_visible(False)

    cuatro = (
        "Los cuatro números\n\n"
        f"VP = {e['VP']:<4} adecuadas que el bosque detectó\n\n"
        f"FP = {e['FP']:<4} falsas alarmas: recomendó una\n"
        "          celda que no era adecuada\n\n"
        f"VN = {e['VN']:<4} no adecuadas bien descartadas\n\n"
        f"FN = {e['FN']:<4} omisiones: descartó una celda\n"
        "          que sí era adecuada"
    )
    fig.text(0.54, 0.86, cuatro, fontsize=9, color=TINTA, va="top",
             family="monospace", linespacing=1.35)

    # --- cálculo a mano ---
    fig.text(0.08, 0.60, "Cálculo a mano (clase «adecuada»)", fontsize=10.5)
    fig.text(0.08, 0.575, "\n\n".join(lineas_calculo(e)), fontsize=8.6, color=TINTA,
             va="top", family="monospace", linespacing=1.3)

    # --- comprobación contra scikit-learn ---
    fig.text(0.08, 0.435, "Comprobación contra scikit-learn", fontsize=10.5)
    metricas = [("Exactitud", "exactitud"), ("Precisión", "precision"),
                ("Recall", "recall"), ("F1", "f1")]
    filas = [[nombre, es(e[clave]), es(e[f"sk_{clave}"]),
              "sí" if np.isclose(e[clave], e[f"sk_{clave}"]) else "NO"]
             for nombre, clave in metricas]
    eje_t = fig.add_axes([0.08, 0.315, 0.40, 0.11])
    eje_t.axis("off")
    tabla = eje_t.table(cellText=filas,
                        colLabels=["Métrica", "A mano", "scikit-learn", "¿Coincide?"],
                        loc="upper left", cellLoc="center",
                        colWidths=[0.27, 0.22, 0.27, 0.24])
    estilo_tabla(tabla, 8.5)
    tabla.scale(1, 1.35)

    fig.text(0.54, 0.425, "classification_report(y_pru, y_pred)", fontsize=8,
             color=GRIS, va="top")
    fig.text(0.54, 0.405, e["reporte"].strip("\n"), fontsize=6.6, color=TINTA,
             va="top", family="monospace", linespacing=1.25)

    # --- contraste con el modelo trivial ---
    fig.text(0.08, 0.275, "Contraste con el modelo trivial", fontsize=10.5)
    ganancia = (e["exactitud"] - e["trivial_exactitud"]) * 100
    if e["trivial_clase"] == 1:
        efecto = (f"Como dice «adecuada» a todo, su recall es {es(e['trivial_recall'])} "
                  f"y su F1 {es(e['trivial_f1'])}, pero no descarta\nninguna celda: "
                  "acierta 0 de las "
                  f"{e['prueba'] - e['prueba_adecuadas']} no adecuadas (el bosque acierta "
                  f"{e['VN']}, recall de esa clase {es(e['sk_recall_no'])}).")
    else:
        efecto = (f"No detecta ninguna de las {e['prueba_adecuadas']} celdas adecuadas: "
                  "recall 0 y F1 0. Como herramienta para\nubicar radiobases es "
                  "inservible, y aun así su exactitud es la que se ve arriba.")
    contraste = (
        f"Un modelo que no mira las variables y responde {frase_trivial(e)}\n"
        f"acierta {round(e['trivial_exactitud'] * e['prueba'])} de {e['prueba']} "
        f"celdas: exactitud {es(e['trivial_exactitud'])}. El bosque llega a "
        f"{es(e['exactitud'])}, es decir, {es(ganancia, 1)} puntos\n"
        f"porcentuales por encima de ese piso.\n\n{efecto}"
    )
    fig.text(0.08, 0.255, contraste, fontsize=9.3, color=TINTA, va="top",
             linespacing=1.5)

    lectura = (
        f"Lectura: de las {e['prueba_adecuadas']} celdas realmente adecuadas, el bosque "
        f"encontró {e['VP']} y dejó escapar {e['FN']} (recall {es(e['recall'])}).\n"
        f"De las {e['VP'] + e['FP']} que recomendó, {e['VP']} eran adecuadas y {e['FP']} "
        f"no (precisión {es(e['precision'])})."
    )
    fig.text(0.08, 0.135, lectura, fontsize=9.3, color=TINTA, va="top", linespacing=1.5)
    pdf.savefig(fig)
    plt.close(fig)


def limpiar_eje(eje):
    for lado in ("top", "right"):
        eje.spines[lado].set_visible(False)
    eje.grid(axis="y", color=BORDE, linewidth=0.6)
    eje.set_axisbelow(True)
    eje.set_ylim(0, 1.05)
    eje.yaxis.set_major_formatter(lambda valor, _: es(valor, 1))
    eje.set_xticks(PROPORCIONES, [f"{p} %" for p in PROPORCIONES])
    eje.set_xlim(2, 86)
    eje.set_xlabel("celdas adecuadas en la malla")


def pagina_graficos(pdf, escenarios):
    fig, (arriba, abajo) = plt.subplots(2, 1, figsize=(8.27, 11.69))
    fig.subplots_adjust(top=0.87, bottom=0.27, left=0.11, right=0.92, hspace=0.42)
    fig.text(0.08, 0.945, "La exactitud más alta está donde el bosque menos aporta", fontsize=14,
             color=TINTA)
    fig.text(0.08, 0.925, "Mismas celdas, mismo bosque; solo cambia la proporción de "
             "celdas adecuadas. Escala completa de 0 a 1.", fontsize=9, color=GRIS)

    x = list(PROPORCIONES)

    # --- arriba: exactitud del bosque frente al piso del modelo trivial ---
    bosque = [e["exactitud"] for e in escenarios]
    piso = [e["trivial_exactitud"] for e in escenarios]
    arriba.plot(x, bosque, color=AZUL, linewidth=2, marker="o", markersize=7,
                label="Exactitud del bosque")
    arriba.plot(x, piso, color=NARANJA, linewidth=2, linestyle="--", marker="s",
                markersize=7, label="Exactitud del modelo trivial")
    for i, (xi, b, p) in enumerate(zip(x, bosque, piso)):
        arriba.annotate(es(b), (xi, b), textcoords="offset points", xytext=(0, 9),
                        ha="center", fontsize=8.5, color=TINTA)
        # El primer punto se etiqueta a la izquierda para no pisar la línea.
        arriba.annotate(es(p), (xi, p), textcoords="offset points",
                        xytext=(-10, -3) if i == 0 else (0, -15),
                        ha="right" if i == 0 else "center", fontsize=8.5, color=TINTA)
    arriba.annotate("bosque", (x[-1], bosque[-1]), textcoords="offset points",
                    xytext=(12, -3), fontsize=8.5, color=TINTA)
    arriba.annotate("modelo trivial", (x[-1], piso[-1]), textcoords="offset points",
                    xytext=(12, -3), fontsize=8.5, color=TINTA)
    arriba.set_title("Exactitud: bosque frente a responder siempre la clase mayoritaria",
                     fontsize=10, loc="left", color=TINTA)
    arriba.set_ylabel("exactitud")
    arriba.legend(loc="lower left", frameon=False, fontsize=8.5)
    limpiar_eje(arriba)

    # --- abajo: métricas de la clase adecuada ---
    series = [("Precisión", "precision", VIOLETA, "s", (12, 3)),
              ("Recall", "recall", AMARILLO, "^", (12, -3)),
              ("F1", "f1", TEAL, "o", (12, -3))]
    # Las etiquetas del extremo se separan a mano si las tres series terminan juntas.
    finales = sorted(series, key=lambda s: escenarios[-1][s[1]])
    desplazamiento = {s[0]: (12, -12 + 9 * i) for i, s in enumerate(finales)}
    for nombre, clave, color, marcador, _ in series:
        valores = [e[clave] for e in escenarios]
        abajo.plot(x, valores, color=color, linewidth=2, marker=marcador, markersize=7,
                   label=f"{nombre} (clase adecuada)")
        abajo.annotate(f"{nombre} {es(valores[-1], 2)}", (x[-1], valores[-1]),
                       textcoords="offset points", xytext=desplazamiento[nombre],
                       fontsize=8.5, color=TINTA)
    abajo.set_title("Clase «adecuada»: lo que la exactitud no deja ver", fontsize=10,
                    loc="left", color=TINTA)
    abajo.set_ylabel("valor de la métrica")
    abajo.legend(loc="lower right", frameon=False, fontsize=8.5)
    limpiar_eje(abajo)

    diez, setenta = escenarios[0], escenarios[-1]
    nota = (
        f"Arriba: con el {diez['proporcion']} % de adecuadas la exactitud del bosque es "
        f"la más alta ({es(diez['exactitud'])}), pero casi toda es\n"
        f"«regalada»: el modelo trivial ya tiene {es(diez['trivial_exactitud'])}. Lo que "
        "el bosque aporta es la distancia entre las dos\nlíneas, y esa distancia es mínima "
        "justo donde la exactitud es máxima.\n\n"
        f"Abajo: en ese mismo escenario el recall de la clase adecuada es "
        f"{es(diez['recall'])} y el F1 {es(diez['f1'])}, los más bajos\nde los cuatro. "
        "Con pocas celdas adecuadas el bosque tiene pocos ejemplos de los que aprender y "
        "tiende\na quedarse con la clase mayoritaria.\n\n"
        f"Cuidado con el otro extremo: con el {setenta['proporcion']} % de adecuadas, decir "
        f"«adecuada» a todo ya da F1 {es(setenta['trivial_f1'])}. El F1 de\nuna clase "
        "también se infla cuando esa clase es mayoría; por eso se mira siempre la clase "
        "minoritaria\ny se compara con el modelo trivial."
    )
    fig.text(0.08, 0.215, nota, fontsize=9.3, color=TINTA, va="top", linespacing=1.5)
    pdf.savefig(fig)
    plt.close(fig)


def pagina_conclusiones(pdf, escenarios):
    diez = escenarios[0]
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.945, "Fórmulas, conclusiones y respuesta de la sesión",
             fontsize=14, color=TINTA)

    formulas = (
        "                         predicho: no adecuada    predicho: adecuada\n"
        "real: no adecuada        VN  (bien descartada)    FP  (falsa alarma)\n"
        "real: adecuada           FN  (omisión)            VP  (bien detectada)\n\n"
        "Exactitud = (VP + VN) / (VP + VN + FP + FN)   aciertos sobre el total\n"
        "Precisión = VP / (VP + FP)                    de lo que recomiendo, cuánto sirve\n"
        "Recall    = VP / (VP + FN)                    de lo que sirve, cuánto encuentro\n"
        "F1        = 2 · P · R / (P + R)               media armónica de las dos"
    )
    fig.text(0.08, 0.905, formulas, fontsize=8.6, color=TINTA, va="top",
             family="monospace", linespacing=1.5)

    texto = (
        "Por qué la exactitud puede ser del 90 % con un modelo inservible\n\n"
        "Porque la exactitud cuenta aciertos sin distinguir de qué clase son. Si solo el "
        "10 % de las celdas es\nadecuada, un modelo que responde siempre «no adecuada» "
        "acierta el 90 % de las veces y no encuentra\nningún sitio: los verdaderos "
        "negativos, que son mayoría, tapan el fracaso en la clase que importa.\n\n"
        "El falso negativo está en la casilla inferior izquierda de la matriz: fila "
        "«real: adecuada», columna\n«predicho: no adecuada».\n\n\n"
        "Conclusiones para la tesis\n\n"
        "1.  El caso real se parecerá al escenario del 10 %: pocas celdas adecuadas "
        "frente a muchas que no lo\n     son. Ahí la exactitud no sirve como métrica "
        "principal.\n\n"
        "2.  Se reportará siempre la matriz de confusión completa y, para la clase "
        "«adecuada», precisión,\n     recall y F1, junto a la exactitud del modelo "
        "trivial como referencia.\n\n"
        f"3.  Con el 10 % el bosque omitió {diez['FN']} de {diez['prueba_adecuadas']} "
        "celdas adecuadas usando el umbral de decisión por\n     defecto (0,5). Queda "
        "por probar el ajuste de ese umbral sobre predict_proba y el efecto de\n     "
        "class_weight.\n\n"
        "4.  Con pocas celdas adecuadas en el conjunto de prueba, cada una pesa mucho en "
        "el recall: una sola\n     medición no basta y hará falta validación cruzada "
        "(sesión 6).\n\n\n"
        "Respuesta a la pregunta de la sesión (borrador)\n\n"
        "¿Qué error duele más en esta tesis, un falso positivo o un falso negativo?\n\n"
        "El falso negativo. El modelo no decide dónde se construye: entrega una lista "
        "ordenada de celdas\ncandidatas que después revisa una persona con visita de "
        "campo y estudio de propagación. Un falso\npositivo se filtra en esa revisión y "
        "cuesta evaluar un sitio de más. Un falso negativo no llega a\nninguna revisión: "
        "la celda adecuada desaparece de la lista y la zona con déficit de cobertura "
        "queda\nsin atender. Por eso la métrica a vigilar es el recall de la clase "
        "«adecuada», acompañado del F1\npara que la precisión no se desplome y la lista "
        "no se llene de sitios malos."
    )
    fig.text(0.08, 0.725, texto, fontsize=9.3, color=TINTA, va="top", linespacing=1.5)
    pdf.savefig(fig)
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
    # La consola de Windows usa cp1252 y no sabe escribir «·» ni las comillas.
    try:
        sys.__stdout__.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    SALIDAS.mkdir(parents=True, exist_ok=True)

    datos, puntaje = generar_malla()
    escenarios = [correr_escenario(datos, puntaje, p) for p in PROPORCIONES]

    with open(SALIDAS / "salida_sesion2.txt", "w", encoding="utf-8") as archivo:
        sys.stdout = Tee(archivo)
        print("SESIÓN RF 2 - Métricas: por qué la exactitud engaña")
        print(f"Malla sintética de {N} celdas; proporciones forzadas: "
              f"{', '.join(f'{p} %' for p in PROPORCIONES)}")
        for e in escenarios:
            imprimir(e)
        sys.stdout = sys.__stdout__

    columnas = ["proporcion", "umbral", "adecuadas", "entrenamiento", "prueba",
                "prueba_adecuadas", "VN", "FP", "FN", "VP", "exactitud", "precision",
                "recall", "f1", "trivial_exactitud", "trivial_recall", "trivial_f1"]
    pd.DataFrame(escenarios)[columnas].round(4).to_csv(
        SALIDAS / "metricas_sesion2.csv", index=False)

    with PdfPages(PDF) as pdf:
        portada(pdf, escenarios)
        for e in escenarios:
            pagina_escenario(pdf, e)
        pagina_graficos(pdf, escenarios)
        pagina_conclusiones(pdf, escenarios)
        info = pdf.infodict()
        info["Title"] = "Sesión RF 2 - Métricas: por qué la exactitud engaña"
        info["Author"] = "Tyrone Novillo"

    print(f"\nPDF con {len(escenarios)} escenarios en {PDF}")


if __name__ == "__main__":
    main()
