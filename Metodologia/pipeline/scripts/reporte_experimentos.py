# -*- coding: utf-8 -*-
"""
Arma un PDF comparativo con los resultados de todas las variantes ejecutadas.

Lee los .txt de `salidas/experimentos_rf/` y escribe
`salidas/experimentos_rf/reporte_experimentos.pdf`.

Uso:  python scripts/reporte_experimentos.py
"""

import json
import re
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

PIPELINE = Path(__file__).resolve().parents[1]
VARIANTES = PIPELINE / "scripts" / "variantes"
SALIDAS = PIPELINE / "salidas" / "experimentos_rf"
PDF = SALIDAS / "reporte_experimentos.pdf"

TEAL = "#1D9E75"
GRIS = "#888780"
ROJO = "#E24B4A"
TINTA = "#2C2C2A"

plt.rcParams.update({
    "font.size": 9,
    "text.color": TINTA,
    "axes.labelcolor": TINTA,
    "axes.edgecolor": GRIS,
    "xtick.color": TINTA,
    "ytick.color": TINTA,
})


def leer(nombre):
    """Extrae los números de la salida de una corrida."""
    texto = (SALIDAS / f"{nombre}.txt").read_text(encoding="utf-8")
    d = {"nombre": nombre}

    d["celdas"] = int(re.search(r"Celdas candidatas: (\d+)", texto).group(1))
    m = re.search(r"adecuadas: (\d+) \(([\d.]+) %\)", texto)
    d["positivas"], d["positivas_pct"] = int(m.group(1)), float(m.group(2))

    m = re.search(r"Entrenamiento: (\d+) celdas \| Prueba: (\d+) celdas", texto)
    d["entrenamiento"], d["prueba"] = int(m.group(1)), int(m.group(2))

    d["arboles"] = int(re.search(r"Bosque con (\d+) árboles", texto).group(1))
    d["exactitud"] = float(re.search(r"Exactitud \(accuracy\): ([\d.]+)", texto).group(1))

    m = re.search(r"Real: no adecuada\s+(\d+)\s+(\d+)", texto)
    n = re.search(r"Real: adecuada\s+(\d+)\s+(\d+)", texto)
    d["matriz"] = np.array([[int(m.group(1)), int(m.group(2))],
                            [int(n.group(1)), int(n.group(2))]])

    m = re.search(r"Adecuada\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)", texto)
    d["precision"], d["recall"], d["f1"] = (float(m.group(1)), float(m.group(2)),
                                            float(m.group(3)))

    d["importancias"] = {v: float(i) for v, i in
                         re.findall(r"^\s+(\w+)\s+([\d.]+)\s+█", texto, flags=re.M)}
    return d


NOMBRE_CORTO = {"N": "N", "random_state": "semilla", "n_estimators": "árboles"}


def etiqueta_cambio(cambios):
    return ", ".join(f"{NOMBRE_CORTO.get(k, k)} = {v}"
                     for k, v in cambios.items()) or "sin cambios"


def portada(pdf, corridas, config):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.94, "Random Forest: comparación de experimentos",
             fontsize=17, color=TINTA)
    fig.text(0.08, 0.915,
             "Ejemplo didáctico con datos sintéticos · Ubicación de radiobases LTE "
             "en El Valle", fontsize=9.5, color=GRIS)
    fig.text(0.08, 0.895, f"Tyrone Novillo · {date.today().strftime('%d/%m/%Y')}",
             fontsize=9.5, color=GRIS)

    encabezados = ["Variante", "Cambio", "Celdas", "Entren./prueba", "Árboles",
                   "Exactitud", "Precisión*", "Recall*"]
    anchos = [0.15, 0.15, 0.10, 0.16, 0.10, 0.12, 0.12, 0.10]
    filas = [[c["nombre"].replace("rf_", "").replace("_", " "),
              etiqueta_cambio(config[c["nombre"]]),
              f"{c['celdas']}",
              f"{c['entrenamiento']} / {c['prueba']}",
              f"{c['arboles']}",
              f"{c['exactitud']:.3f}",
              f"{c['precision']:.2f}",
              f"{c['recall']:.2f}"] for c in corridas]

    eje = fig.add_axes([0.06, 0.62, 0.88, 0.22])
    eje.axis("off")
    tabla = eje.table(cellText=filas, colLabels=encabezados, loc="upper center",
                      cellLoc="center", colWidths=anchos)
    tabla.auto_set_font_size(False)
    tabla.set_fontsize(8)
    tabla.scale(1, 1.6)
    for (fila, _), celda in tabla.get_celld().items():
        celda.set_edgecolor("#D3D1C7")
        if fila == 0:
            celda.set_facecolor("#F1EFE8")
            celda.set_text_props(color=TINTA)

    fig.text(0.08, 0.60, "* Precisión y recall corresponden a la clase «adecuada».",
             fontsize=8.5, color=GRIS)

    lectura = (
        "Cómo leer estos resultados\n\n"
        "•  Exactitud: porcentaje de celdas del examen clasificadas correctamente.\n"
        "   Es la métrica más citada y la más engañosa: depende del tamaño del examen.\n\n"
        "•  Precisión (clase adecuada): de las celdas que el modelo recomienda, qué\n"
        "   fracción lo era de verdad. Mide el costo de recomendar un mal sitio.\n\n"
        "•  Recall (clase adecuada): de las celdas realmente adecuadas, qué fracción\n"
        "   detecta el modelo. Mide el costo de dejar una zona sin cobertura.\n\n"
        "•  El conjunto de prueba nunca participa en el entrenamiento: simula celdas\n"
        "   nuevas y permite estimar el desempeño en datos que el modelo no ha visto.\n\n"
        "Advertencia metodológica: los datos son sintéticos y la etiqueta proviene de\n"
        "una regla conocida con ruido. Las cifras no son resultados de la tesis; sirven\n"
        "para verificar el flujo del algoritmo y la sensibilidad a sus parámetros."
    )
    fig.text(0.08, 0.20, lectura, fontsize=9.5, color=TINTA, va="bottom",
             linespacing=1.5)
    pdf.savefig(fig)
    plt.close(fig)


def pagina_exactitud(pdf, corridas, config):
    fig, (arriba, abajo) = plt.subplots(2, 1, figsize=(8.27, 11.69),
                                        gridspec_kw={"height_ratios": [1, 1.15]})
    fig.subplots_adjust(top=0.90, bottom=0.34, left=0.18, right=0.94, hspace=0.30)
    fig.text(0.08, 0.955, "Exactitud y tamaño del conjunto de prueba",
             fontsize=14, color=TINTA)

    nombres = [c["nombre"].replace("rf_", "").replace("_", " ") for c in corridas]
    y = np.arange(len(corridas))

    arriba.barh(y, [c["exactitud"] for c in corridas], color=TEAL, height=0.6)
    arriba.set_yticks(y, nombres)
    arriba.invert_yaxis()
    arriba.set_xlim(0, 1)
    arriba.set_xlabel("exactitud (escala completa 0 a 1)")
    for i, c in enumerate(corridas):
        arriba.text(c["exactitud"] + 0.015, i, f"{c['exactitud']:.3f}",
                    va="center", fontsize=9)
    for lado in ("top", "right"):
        arriba.spines[lado].set_visible(False)

    abajo.barh(y, [c["prueba"] for c in corridas], color=GRIS, height=0.6)
    abajo.set_yticks(y, nombres)
    abajo.invert_yaxis()
    abajo.set_xlabel("celdas del conjunto de prueba")
    for i, c in enumerate(corridas):
        abajo.text(c["prueba"] * 1.02, i, f"{c['prueba']}", va="center", fontsize=9)
    for lado in ("top", "right"):
        abajo.spines[lado].set_visible(False)

    nota = (
        "La escala de exactitud se muestra completa (0 a 1) para no exagerar las\n"
        "diferencias. Las variantes difieren menos de cuatro puntos porcentuales.\n\n"
        "La comparación directa entre exactitudes no es válida cuando cambia N: con\n"
        "50 celdas de prueba cada acierto vale dos puntos porcentuales, mientras que\n"
        "con 1250 vale 0,08. La exactitud más alta corresponde a la variante con el\n"
        "conjunto de prueba más grande, que es también la estimación más estable."
    )
    fig.text(0.08, 0.10, nota, fontsize=9.5, color=TINTA, va="bottom",
             linespacing=1.5)
    pdf.savefig(fig)
    plt.close(fig)


def pagina_matrices(pdf, corridas, config):
    fig, ejes = plt.subplots(2, 3, figsize=(8.27, 11.69))
    fig.subplots_adjust(top=0.90, bottom=0.30, left=0.08, right=0.95,
                        hspace=0.45, wspace=0.35)
    fig.text(0.08, 0.945, "Matrices de confusión", fontsize=14, color=TINTA)
    fig.text(0.08, 0.925, "Porcentaje por fila; entre paréntesis, el conteo absoluto.",
             fontsize=9, color=GRIS)

    for eje, c in zip(ejes.flat, corridas):
        m = c["matriz"]
        pct = m / m.sum(axis=1, keepdims=True) * 100
        eje.imshow(pct, cmap="Greens", vmin=0, vmax=100)
        for i in range(2):
            for j in range(2):
                color = "white" if pct[i, j] > 55 else TINTA
                eje.text(j, i, f"{pct[i, j]:.0f} %\n({m[i, j]})", ha="center",
                         va="center", fontsize=8.5, color=color)
        eje.set_xticks([0, 1], ["pred.\nno", "pred.\nsí"], fontsize=8)
        eje.set_yticks([0, 1], ["real\nno", "real\nsí"], fontsize=8)
        eje.set_title(f"{c['nombre'].replace('rf_', '').replace('_', ' ')}\n"
                      f"{etiqueta_cambio(config[c['nombre']])}", fontsize=9)
        for lado in eje.spines.values():
            lado.set_visible(False)

    for eje in ejes.flat[len(corridas):]:
        eje.axis("off")

    nota = (
        "La diagonal contiene los aciertos. Las dos celdas restantes tienen costos\n"
        "muy distintos en el problema real:\n\n"
        "•  Arriba a la derecha (falsa alarma): el modelo recomienda una celda que no\n"
        "   era adecuada. El costo es una inversión mal ubicada.\n\n"
        "•  Abajo a la izquierda (omisión): el modelo descarta una celda que sí era\n"
        "   adecuada. El costo es una zona que permanece sin cobertura.\n\n"
        "En todas las variantes el modelo omite más celdas adecuadas de las que\n"
        "recomienda por error. Para el objetivo de la tesis conviene vigilar el recall\n"
        "de la clase «adecuada» antes que la exactitud global."
    )
    fig.text(0.08, 0.05, nota, fontsize=9, color=TINTA, va="bottom", linespacing=1.5)
    pdf.savefig(fig)
    plt.close(fig)


def pagina_importancias(pdf, corridas, config):
    variables = list(corridas[0]["importancias"].keys())
    datos = np.array([[c["importancias"].get(v, 0) for c in corridas]
                      for v in variables])
    nombres = [c["nombre"].replace("rf_", "").replace("_", " ") for c in corridas]

    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.945, "Importancia de las variables", fontsize=14, color=TINTA)
    fig.text(0.08, 0.925, "Reducción media de impureza, normalizada a uno por corrida.",
             fontsize=9, color=GRIS)

    eje = fig.add_axes([0.28, 0.55, 0.62, 0.32])
    imagen = eje.imshow(datos, cmap="Greens", vmin=0, vmax=datos.max())
    eje.set_xticks(range(len(nombres)), nombres, fontsize=8, rotation=20, ha="right")
    eje.set_yticks(range(len(variables)), variables, fontsize=8.5)
    for i in range(len(variables)):
        for j in range(len(nombres)):
            color = "white" if datos[i, j] > datos.max() * 0.6 else TINTA
            eje.text(j, i, f"{datos[i, j]:.3f}", ha="center", va="center",
                     fontsize=8, color=color)
    for lado in eje.spines.values():
        lado.set_visible(False)
    barra = fig.colorbar(imagen, ax=eje, fraction=0.035, pad=0.03)
    barra.outline.set_visible(False)
    barra.ax.tick_params(labelsize=8)

    nota = (
        "El orden de importancia se mantiene en todas las variantes: la señal actual\n"
        "domina, seguida de la pendiente y la población servida. Esto era esperable,\n"
        "porque la regla que genera la etiqueta asigna a la señal el peso más alto\n"
        "(2,0 frente a 1,5 de población y 1,0 de pendiente).\n\n"
        "Que el modelo recupere esa jerarquía sin conocer la regla es la comprobación\n"
        "de que el flujo funciona. La altitud aparece al final porque no interviene en\n"
        "la regla: actúa como variable de control.\n\n"
        "Advertencia: esta medida de importancia favorece a las variables continuas\n"
        "con muchos valores distintos. Para la tesis conviene contrastarla con\n"
        "importancia por permutación antes de descartar cualquier variable."
    )
    fig.text(0.08, 0.20, nota, fontsize=9.5, color=TINTA, va="bottom", linespacing=1.5)
    pdf.savefig(fig)
    plt.close(fig)


def main():
    config = json.loads((VARIANTES / "variantes.json").read_text(encoding="utf-8"))
    corridas = [leer(nombre) for nombre in config]

    with PdfPages(PDF) as pdf:
        portada(pdf, corridas, config)
        pagina_exactitud(pdf, corridas, config)
        pagina_matrices(pdf, corridas, config)
        pagina_importancias(pdf, corridas, config)
        info = pdf.infodict()
        info["Title"] = "Random Forest: comparación de experimentos"
        info["Author"] = "Tyrone Novillo"

    print(f"PDF con {len(corridas)} variantes en {PDF}")


if __name__ == "__main__":
    main()
