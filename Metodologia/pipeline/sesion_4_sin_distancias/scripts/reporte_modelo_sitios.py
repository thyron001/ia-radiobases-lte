"""Reporte PDF del modelo de sitios LTE: dataset, 20 simulaciones, decisiones y modelo final.

Lee lo que dejaron construir_dataset_periurbano.py, entrenar_modelo_sitios.py y
finalizar_modelo_sitios.py y arma salidas/reporte_modelo_sitios.pdf (A4 vertical,
coma decimal). Las páginas de cada simulación enlazan a sus mapas HTML (salidas/mapas/).

Uso:  python reporte_modelo_sitios.py
"""
import json
import textwrap
from pathlib import Path
from urllib.parse import quote

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

from modelo_sitios_comun import GRUPO, METODOLOGIA, PREDICTORES_CTX, SALIDAS, cargar  # noqa: E402

SIM = SALIDAS / "simulaciones"
MAPAS = SALIDAS / "mapas"
PDF = SALIDAS / "reporte_modelo_sitios.pdf"
A4 = (8.27, 11.69)
TINTA, GRIS, BORDE, FONDO = "#2C2C2A", "#888780", "#D3D1C7", "#F6F5F1"
AZUL, NARANJA, VERDE, ROJO, VIOLETA, AMBAR = "#2a78d6", "#eb6834", "#2e9e5b", "#d64541", "#4a3aa7", "#e0a100"
plt.rcParams.update({"font.size": 8.5, "text.color": TINTA, "axes.labelcolor": TINTA, "axes.edgecolor": GRIS,
                     "xtick.color": TINTA, "ytick.color": TINTA, "font.family": "DejaVu Sans"})


def es(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def miles(n):
    return f"{n:,.0f}".replace(",", " ")


def percentil(p):
    """Percentil (0–100) de cada celda dentro de la zona: lo que importa para ordenar."""
    return (np.argsort(np.argsort(p)) / (len(p) - 1) * 100)


def pct(v, d=0):
    return f"{v * 100:.{d}f} %".replace(".", ",")


def url_mapa(nombre):
    return "file:///" + quote(str((MAPAS / f"{nombre}.html").resolve()).replace("\\", "/"), safe="/:")


def cargar_sim(nombre):
    r = json.loads((SIM / f"{nombre}.json").read_text(encoding="utf-8"))
    r["prob"] = np.load(SIM / f"{nombre}_prob.npy")
    return r


# ---------------------------------------------------------------------------
# Maquetación
# ---------------------------------------------------------------------------
class Reporte:
    def __init__(self, ruta):
        self.pdf = PdfPages(ruta)
        self.n = 0

    def pagina(self, titulo, seccion=""):
        self.n += 1
        fig = plt.figure(figsize=A4)
        fig.patches.append(FancyBboxPatch((0, 0.955), 1, 0.045, boxstyle="square,pad=0", transform=fig.transFigure,
                                          color=TINTA, zorder=-1))
        fig.text(0.05, 0.972, titulo, color="white", fontsize=13, weight="bold", va="center")
        if seccion:
            fig.text(0.95, 0.972, seccion, color="#cfcfc8", fontsize=8.5, va="center", ha="right")
        fig.text(0.05, 0.018, "Modelo de sitios LTE · parroquias periurbanas de Cuenca", color=GRIS, fontsize=7)
        fig.text(0.95, 0.018, str(self.n), color=GRIS, fontsize=7, ha="right")
        return fig

    def cerrar(self, fig):
        self.pdf.savefig(fig)
        plt.close(fig)

    def fin(self):
        self.pdf.close()


def texto(fig, x, y, s, ancho=95, size=8.6, color=TINTA, interlineado=1.42, weight="normal"):
    """Párrafos con ajuste de línea. Devuelve la y final (fracción de figura)."""
    alto = size / 72 / A4[1] * interlineado
    for parrafo in s.strip().split("\n"):
        if not parrafo.strip():
            y -= alto * 0.6
            continue
        sangria = parrafo.startswith("• ")
        lineas = textwrap.wrap(parrafo, ancho - (2 if sangria else 0))
        for i, l in enumerate(lineas):
            fig.text(x + (0.012 if sangria and i else 0), y, l, fontsize=size, color=color, va="top", weight=weight)
            y -= alto
        y -= alto * 0.25
    return y


def titulo2(fig, x, y, s, color=VIOLETA):
    fig.text(x, y, s.upper(), fontsize=9, weight="bold", color=color, va="top")
    return y - 0.022


def enlace(fig, x, y, s, url, size=8.6):
    t = fig.text(x, y, "↗ " + s, fontsize=size, color=AZUL, va="top", url=url)
    t.set_url(url)
    return y - 0.02


def tarjeta(fig, x, y, w, h, valor, etiqueta, color=VIOLETA):
    fig.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.008",
                                      transform=fig.transFigure, facecolor=FONDO, edgecolor=BORDE))
    fig.text(x + w / 2, y + h * 0.62, valor, ha="center", va="center", fontsize=17, weight="bold", color=color)
    fig.text(x + w / 2, y + h * 0.24, etiqueta, ha="center", va="center", fontsize=7.5, color=GRIS)


def tabla(fig, rect, filas, columnas, anchos=None, size=7.4, resaltar=None):
    ax = fig.add_axes(rect)
    ax.axis("off")
    t = ax.table(cellText=filas, colLabels=columnas, loc="upper left", cellLoc="left", colLoc="left",
                 colWidths=anchos)
    t.auto_set_font_size(False)
    t.set_fontsize(size)
    t.scale(1, 1.32)
    for (i, j), c in t.get_celld().items():
        c.set_edgecolor(BORDE)
        c.set_linewidth(0.5)
        if i == 0:
            c.set_facecolor(TINTA)
            c.get_text().set_color("white")
            c.get_text().set_weight("bold")
        elif resaltar and (i - 1) in resaltar:
            c.set_facecolor("#efeafc")
    return ax


def matriz(ax, mc, titulo="Matriz de confusión"):
    m = np.array(mc)
    norm = m / m.sum(axis=1, keepdims=True)
    ax.imshow(norm, cmap="Purples", vmin=0, vmax=1)
    etiquetas = [["VN", "FP"], ["FN", "VP"]]
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{etiquetas[i][j]}\n{m[i, j]:,}".replace(",", " ") + f"\n{pct(norm[i, j])}", ha="center",
                    va="center", fontsize=7.5, color="white" if norm[i, j] > 0.55 else TINTA, weight="bold")
    ax.set_xticks([0, 1], ["no apta", "apta (10 % sup.)"], fontsize=7)
    ax.set_yticks([0, 1], ["fondo", "torre"], fontsize=7)
    ax.set_xlabel("predicho", fontsize=7)
    ax.set_ylabel("real", fontsize=7)
    ax.set_title(titulo, fontsize=8, weight="bold")


def roc(ax, sims, colores):
    ax.plot([0, 1], [0, 1], color=BORDE, lw=1, ls="--")
    for s, c in zip(sims, colores):
        ax.plot(s["roc"]["fpr"], s["roc"]["tpr"], color=c, lw=1.6, label=f"{s['nombre'][:3]} · AUC {es(s['auc'], 3)}")
    ax.set_xlabel("falsos positivos (fondo marcado apto)", fontsize=7)
    ax.set_ylabel("torres encontradas", fontsize=7)
    ax.legend(fontsize=6.5, frameon=False, loc="lower right")
    ax.set_title("Curva ROC", fontsize=8, weight="bold")
    for e in ax.spines.values():
        e.set_color(BORDE)


# ---------------------------------------------------------------------------
# Mapas estáticos
# ---------------------------------------------------------------------------
class Geo:
    def __init__(self, df):
        self.df = df
        self.x0, self.y1 = df.x.min() - 50, df.y.max() + 50
        self.nc = int(round((df.x.max() + 50 - self.x0) / 100))
        self.nf = int(round((self.y1 - (df.y.min() - 50)) / 100))
        self.f = ((self.y1 - df.y) // 100).astype(int).to_numpy()
        self.c = ((df.x - self.x0) // 100).astype(int).to_numpy()
        self.ext = (self.x0, self.x0 + self.nc * 100, self.y1 - self.nf * 100, self.y1)
        self.parr = gpd.read_file(METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg").to_crs(32717)
        self.zona = gpd.read_file(METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg", layer="zona").to_crs(32717)
        s = gpd.read_file(METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg",
                          layer="sitios").to_crs(32717)
        self.sitios = s[s.within(self.zona.union_all())]

    def raster(self, v):
        a = np.full((self.nf, self.nc), np.nan)
        a[self.f, self.c] = v
        return a

    def dibujar(self, ax, valores, cmap="magma", vmin=None, vmax=None, torres=True, titulo="", leyenda=None,
                prob_torres=None):
        ax.imshow(self.raster(valores), extent=self.ext, cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest")
        self.parr.boundary.plot(ax=ax, color=GRIS, lw=0.5, linestyle="--")
        self.zona.boundary.plot(ax=ax, color=TINTA, lw=0.6)
        if torres:
            if prob_torres is None:
                ax.scatter(self.sitios.geometry.x, self.sitios.geometry.y, s=9, c="#33cc66", edgecolor="white", lw=0.4,
                           zorder=5)
            else:
                ok = prob_torres
                ax.scatter(self.sitios.geometry.x[ok], self.sitios.geometry.y[ok], s=10, c=VERDE, edgecolor="white",
                           lw=0.4, zorder=5)
                ax.scatter(self.sitios.geometry.x[~ok], self.sitios.geometry.y[~ok], s=10, c=ROJO, edgecolor="white",
                           lw=0.4, zorder=5)
        ax.set_xlim(self.ext[0] - 300, self.ext[1] + 300)
        ax.set_ylim(self.ext[2] - 300, self.ext[3] + 300)
        ax.set_axis_off()
        if titulo:
            ax.set_title(titulo, fontsize=8, weight="bold")

    def torres_en_top10(self, prob):
        corte = np.quantile(prob, 0.9)
        from scipy.spatial import cKDTree
        celda = cKDTree(self.df[["x", "y"]].to_numpy()).query(np.c_[self.sitios.geometry.x, self.sitios.geometry.y])[1]
        return (prob[celda] >= corte)


# ---------------------------------------------------------------------------
# Textos de cada simulación: qué cambió, por qué y qué se decidió
# ---------------------------------------------------------------------------
NOTAS = {
    "S01_azar": ("Punto de partida ingenuo: positivos = las 40 celdas con radiobase; negativos = las otras 25 029 "
                 "celdas; un bosque de 300 árboles; validación cruzada al azar (cada celda cae en un pliegue "
                 "cualquiera).",
                 "Es lo que haría cualquiera la primera vez. Sirve de referencia.",
                 "AUC de {auc} y {c10} de las torres en el 10 % superior: apenas mejor que lanzar una moneda "
                 "(10 %). Además, la validación al azar es engañosa: una celda de prueba tiene a su vecina de 100 m "
                 "en el entrenamiento y ambas son casi iguales.",
                 "Validar por bloques espaciales de 2 km, para que el modelo nunca vea el vecindario de la celda "
                 "que predice."),
    "S02_espacial": ("Igual que S01, pero la validación separa bloques de 2 × 2 km completos (5 pliegues).",
                     "Es la única forma honesta de medir si el modelo sirve en un lugar que no conoce.",
                     "Con la validación honesta el modelo se cae: AUC {auc} y solo {c10} de torres en el 10 % "
                     "superior, lo mismo que el azar. Hay dos causas: (1) desbalance extremo, 40 torres frente a "
                     "25 000 celdas, así que los árboles casi nunca votan «torre» y la probabilidad queda en cero "
                     "casi en todas partes; (2) negativos contaminados: las celdas vecinas de una torre tienen el "
                     "mismo terreno y se etiquetan 0.",
                     "Limpiar las pseudo-ausencias: no usar como 0 las celdas a menos de 500 m de una torre."),
    "S03_buffer500": ("Pseudo-ausencias solo a más de 500 m de toda radiobase (también de las del margen urbano). "
                      "Las celdas entre medio no se usan.",
                      "Una celda a 200 m de una torre probablemente también es buen sitio: llamarla «0» le "
                      "enseña al modelo lo contrario. 500 m es del orden del radio de una celda LTE periurbana.",
                      "Sube a AUC {auc} y {c10} en el 10 % superior. Mejora, pero sigue siendo débil.",
                      "Mantener el buffer de 500 m. Probar compensar el desbalance."),
    "S04_balanceado": ("S03 con class_weight = «balanced_subsample» (cada árbol pesa más las torres).",
                       "Es la corrección estándar del desbalance en scikit-learn.",
                       "No cambia nada: AUC {auc}, {c10} en el 10 % superior. Con 40 ejemplos, pesarlos más no "
                       "agrega información: los árboles siguen viendo las mismas 40 celdas.",
                       "Descartar el reponderado. El problema es que hay muy pocos positivos."),
    "S05_radio150": ("Positivos ampliados: además de la celda de la torre, las celdas cuyo centro está a ≤ 150 m "
                     "(el anillo de 8 vecinas). Pasan de 40 a 311 positivos.",
                     "Las coordenadas de los formularios tienen hasta 30 m de error y un sitio no es un punto: el "
                     "terreno que hace buena a una torre es el de su entorno inmediato.",
                     "AUC {auc} y {c10} en el 10 % superior: el mayor salto hasta aquí. Pero el índice de Boyce "
                     "({boyce}) dice que las probabilidades todavía están mal ordenadas.",
                     "Mantener el radio de 150 m. Atacar el desbalance con un ensamble."),
    "S06_ensamble": ("Ensamble de 10 bosques: cada uno ve todos los positivos y 10 pseudo-ausencias por positivo, "
                     "tomadas al azar (otra muestra en cada bosque); se promedia la probabilidad.",
                     "Es la técnica estándar de los modelos de presencia (como MaxEnt o los modelos de distribución "
                     "de especies): cada bosque aprende con clases equilibradas y el promedio cubre todo el fondo.",
                     "AUC {auc} (+0,05) y Boyce {boyce}: ahora las probabilidades sí ordenan bien la zona.",
                     "Adoptar el ensamble con 10 pseudo-ausencias por positivo. Afinar las perillas del bosque."),
    "S07_hoja5": ("S06 con min_samples_leaf = 5 (cada hoja necesita al menos 5 celdas).",
                  "Hojas de una sola celda memorizan; hojas más grandes dan probabilidades más suaves y generalizan mejor.",
                  "AUC {auc} (igual) y Boyce {boyce} (sube de 0,83). La captura del 10 % baja un poco ({c10}), "
                  "dentro del ruido (una torre = 2,5 puntos).",
                  "Usar hoja de 5. Hojas de 10 y 20 dan lo mismo (ver tabla)."),
    "S08_prof6": ("Profundidad máxima de los árboles de 6 y de 12 niveles (antes ilimitada).",
                  "Comprobar si el bosque está sobreajustando.",
                  "Sin cambio (AUC {auc}). La profundidad no es lo que limita.",
                  "Dejar la profundidad libre."),
    "S09_maxfeat05": ("Cada división mira la mitad de las variables (antes √n ≈ 6).",
                      "Más variables por división = árboles más parecidos entre sí; menos = más diversidad.",
                      "Sin cambio (AUC {auc}).",
                      "Dejar √n (el valor por defecto)."),
    "S10_buffer300": ("Buffer de pseudo-ausencias de 300 m y de 1000 m (antes 500 m).",
                      "Ver si el modelo es sensible a este único parámetro de la etiqueta.",
                      "300 m: AUC {auc}; 1000 m: 0,808. Casi igual: el resultado no depende de este valor.",
                      "Mantener 500 m (el punto medio; se justifica por el radio de celda)."),
    "S11_radio250": ("Radio de positivos de 100 m y de 250 m (antes 150 m).",
                     "Ver cuánto «entorno» de la torre conviene usar.",
                     "100 m: AUC 0,802; 250 m: AUC {auc} y la mejor captura del 20 % ({c20}).",
                     "Candidato para el final; se vuelve a probar en S16 con las variables definitivas."),
    "S12_ratio3": ("3 y 30 pseudo-ausencias por positivo (antes 10).",
                   "Ver si el equilibrio de cada bosque importa.",
                   "3: AUC {auc}; 30: 0,801. Sin cambio.",
                   "Mantener 10. Conclusión de la tanda 2: ninguna perilla del bosque o de la etiqueta mueve el "
                   "techo de AUC ≈ 0,81; lo que falta es información."),
    "S13_contexto": ("Dos variables nuevas de contexto: población a 5 km y PoI a 2 km. Las distancias al borde urbano "
                     "y al centro de Cuenca están en el dataset pero no se usan: la cercanía a la ciudad no es, por sí "
                     "sola, un criterio para ubicar una radiobase.",
                     "Una torre sirve a la población de un radio amplio; el contexto a 5 km mide la demanda alrededor "
                     "sin premiar estar pegado a Cuenca. Ninguna de estas variables usa las torres (no hay fuga).",
                     "AUC {auc} y {c20} de torres en el 20 % superior: apenas por encima de S07 (0,806). Sin las "
                     "distancias a la ciudad, el contexto urbano aporta poco.",
                     "Mantener las dos variables de contexto. Medir la importancia de cada variable por permutación."),
    "S14_seleccion": ("Solo las {n} variables cuya importancia por permutación supera la del control de ruido "
                      "(media + 1 desviación); salen las otras {fuera}.",
                      "Variables que no aportan solo agregan ruido; el control de ruido (una columna aleatoria) da "
                      "el umbral objetivo. Ver la página de importancia.",
                      "AUC {auc} (el mejor sin fuga) y {c10} de torres en el 10 % superior. Con 40 torres, cada "
                      "torre mueve 2,5 puntos: hace falta medir la estabilidad.",
                      "Quedarse con las {n} variables; medir la estabilidad con varias particiones."),
    "S15_fuga_cobertura": ("Demostración: S13 + las capas de cobertura 4G (% de déficit y de señal alta por operadora).",
                           "Mostrar por qué la cobertura no puede ser una variable del modelo.",
                           "AUC {auc} y {c10} de torres en el 10 % superior: parece perfecto, pero es trampa. Junto a "
                           "una torre la señal es alta porque la torre está ahí; el modelo aprende «señal alta = "
                           "torre» y recomendaría los lugares que ya tienen servicio.",
                           "Rechazado. La cobertura solo se usa al final, para filtrar las celdas con déficit."),
    "S16_seleccion_radio250": ("S14 ({n} variables) con positivos ampliados a 250 m.",
                               "En la tanda 2, el radio de 250 m dio la mejor captura; se confirma con las variables "
                               "definitivas.",
                               "AUC {auc} y {c10} en el 10 % superior. En la prueba de estabilidad es la configuración "
                               "con mayor AUC, mayor captura del 20 % y la captura del 10 % más estable.",
                               "CONFIGURACIÓN ELEGIDA para el modelo final."),
    "S17_mas_arboles": ("S14 con 600 árboles por bosque y 20 bosques (antes 300 y 10).",
                        "Ver si un modelo más grande mejora.",
                        "AUC {auc}, igual que S14.",
                        "El tamaño del modelo no limita. El final usa 300 árboles y 20 bosques (más estable, mismo costo)."),
    "S18_extra_trees": ("Mismo dataset y etiqueta, pero con Extra Trees (cortes al azar).",
                        "Comparar con un algoritmo hermano del Random Forest.",
                        "AUC {auc}: algo peor que el RF ({auc_rf}).",
                        "Se queda el Random Forest."),
    "S19_gradient_boosting": ("Mismo dataset y etiqueta, con gradient boosting (HistGradientBoosting).",
                              "Comparar con el algoritmo que suele ganar en datos tabulares.",
                              "AUC {auc}: peor que el RF. Con tan pocos positivos, el boosting sobreajusta.",
                              "Se queda el Random Forest, que además es el algoritmo de la tesis."),
    "S20_por_parroquia": ("La validación deja fuera una parroquia entera cada vez (11 pliegues).",
                          "Es la prueba más dura: ¿sirve el modelo para una parroquia que nunca vio?",
                          "AUC {auc} (con las distancias a la ciudad era 0,798). Torres encontradas en el 10 % "
                          "superior de su parroquia: {parr}. Donde no encuentra ninguna, una hipótesis (no verificable: "
                          "el dataset no tiene vías) es que esas torres siguen las vías principales más que el terreno.",
                          "Es la prueba que más cae sin las distancias a la ciudad y la limitación principal del modelo."),
}
GRUPOS_SIM = [
    ("Tanda 1 · Etiqueta y validación", ["S01_azar", "S02_espacial", "S03_buffer500", "S04_balanceado", "S05_radio150"]),
    ("Tanda 2 · Ensamble y perillas", ["S06_ensamble", "S07_hoja5", "S08_prof6", "S09_maxfeat05", "S10_buffer300",
                                        "S11_radio250", "S12_ratio3"]),
    ("Tanda 3 · Variables", ["S13_contexto", "S14_seleccion", "S15_fuga_cobertura"]),
    ("Tanda 4 · Confirmación", ["S16_seleccion_radio250", "S17_mas_arboles", "S18_extra_trees", "S19_gradient_boosting",
                                "S20_por_parroquia"]),
]
CON_MAPA = {"S02_espacial", "S06_ensamble", "S13_contexto", "S15_fuga_cobertura", "S16_seleccion_radio250",
            "S20_por_parroquia"}
ETIQUETAS_SIM = {"S07_hoja5": "S07 · Hoja mínima de 5 (también 10 y 20)", "S08_prof6": "S08 · Profundidad 6 y 12",
                 "S10_buffer300": "S10 · Buffer de 300 y 1000 m", "S11_radio250": "S11 · Radio de 100 y 250 m",
                 "S12_ratio3": "S12 · 3 y 30 pseudo-ausencias por positivo"}


def pagina_sim(rep, geo, s, tanda):
    fig = rep.pagina(ETIQUETAS_SIM.get(s["nombre"], s["nombre"].replace("_", " · ", 1).replace("_", " ")), tanda)
    cambio, porque, resultado, decision = NOTAS[s["nombre"]]
    fmt = {"auc": es(s["auc"], 3), "c10": pct(s["captura_top10"]), "c20": pct(s["captura_top20"]),
           "boyce": es(s["boyce"]), "n": len([c for c in s["predictores"] if c != "control_ruido"]),
           "fuera": len(PREDICTORES_CTX) - len([c for c in s["predictores"] if c != "control_ruido"]),
           "auc_rf": es(json.loads((SIM / "S14_seleccion.json").read_text(encoding="utf-8"))["auc"], 3),
           "parr": "; ".join(f"{k} {v['capturados_top10']}/{v['sitios']}" for k, v in s.get("por_parroquia", {}).items())}
    y = 0.93
    y = titulo2(fig, 0.05, y, "Qué cambió")
    y = texto(fig, 0.05, y, cambio.format(**fmt))
    y = titulo2(fig, 0.05, y - 0.005, "Por qué")
    y = texto(fig, 0.05, y, porque)
    y = titulo2(fig, 0.05, y - 0.005, "Qué pasó")
    y = texto(fig, 0.05, y, resultado.format(**fmt))
    y = titulo2(fig, 0.05, y - 0.005, "Decisión", color=VERDE if "ELEGIDA" in decision else VIOLETA)
    y = texto(fig, 0.05, y, decision.format(**fmt), weight="bold" if "ELEGIDA" in decision else "normal")
    if s["nombre"] in CON_MAPA:
        y = enlace(fig, 0.05, y - 0.004, f"Abrir el mapa interactivo de {s['nombre'][:3]} (probabilidad y torres "
                                          "encontradas / no encontradas)", url_mapa(s["nombre"]))
    # tarjetas
    yt = 0.555
    for i, (v, e, c) in enumerate([(es(s["auc"], 3), "AUC torres vs. fondo", VIOLETA),
                                   (pct(s["captura_top10"]), "torres en el 10 % sup.", VERDE),
                                   (pct(s["captura_top20"]), "torres en el 20 % sup.", AZUL),
                                   (es(s["boyce"]), "índice de Boyce", NARANJA)]):
        tarjeta(fig, 0.05 + i * 0.228, yt, 0.21, 0.065, v, e, c)
    # matriz, ROC, mapa
    ax1 = fig.add_axes([0.1, 0.33, 0.3, 0.2])
    matriz(ax1, s["matriz"], "Matriz de confusión (10 % sup. = «apta»)")
    ax2 = fig.add_axes([0.57, 0.335, 0.37, 0.195])
    roc(ax2, [s], [VIOLETA])
    ax3 = fig.add_axes([0.05, 0.05, 0.9, 0.225])
    p = s["prob"]
    geo.dibujar(ax3, percentil(p), "magma", 0, 100, prob_torres=geo.torres_en_top10(p))
    fig.text(0.5, 0.282, "Percentil de probabilidad fuera de muestra (claro = más probable) · verde = torre en el "
                         "10 % superior, rojo = no encontrada", ha="center", fontsize=7.5, weight="bold")
    conf = (f"Configuración: {len(s['predictores'])} variables · positivos {s['n_pos']} (radio "
            f"{s['etiqueta'].get('radio_positivo_m', 0)} m) · pseudo-ausencias {s['n_neg']} (> "
            f"{s['etiqueta'].get('buffer_negativos_m', 0)} m) · bosques {s['repeticiones']} · "
            f"hoja mín. {s['rf'].get('min_samples_leaf', '—')} · validación {s['cv']}")
    fig.text(0.05, 0.035, conf, fontsize=6.6, color=GRIS)
    rep.cerrar(fig)


def pagina_comparacion(rep, geo, df, ref, sims, est, ocultas, auc_final, cap_final, rec, p_final, cfg):
    """Antes (21 variables, con distancias a la ciudad) frente a ahora (sin dist_area_urbana_m ni dist_centro_cuenca_m)."""
    fig = rep.pagina("8b. Sin distancias a la ciudad", "Comparación con el modelo de 21 variables")
    quitadas = set(ref["predictores"]) - set(cfg["predictores"])
    nuevas = set(cfg["predictores"]) - set(ref["predictores"])
    texto(fig, 0.05, 0.93, f"""
Esta versión quita la distancia al borde del área urbana y la distancia al centro de Cuenca: la cercanía a la ciudad no debería ser, por sí sola, un criterio para ubicar una radiobase. Todo lo que depende de las variables se rehízo igual que antes (S13 en adelante, selección por permutación contra el ruido, estabilidad, torres ocultas, modelo final y sitios). La selección deja {len(cfg['predictores'])} variables (antes {len(ref['predictores'])}). Salen: {', '.join(sorted(quitadas)) or '—'}. Entran: {', '.join(sorted(nuevas)) or '—'}.""", ancho=100)
    e_ref, e_new = ref["estabilidad"]["S16"], {m: [est.loc["S16", (m, "mean")], est.loc["S16", (m, "std")]]
                                               for m in ("auc", "captura_top10", "captura_top20")}
    filas = [["S13 · AUC", es(ref["S13_contexto"]["auc"], 3), es(sims["S13_contexto"]["auc"], 3)],
             ["S14 · AUC", es(ref["S14_seleccion"]["auc"], 3), es(sims["S14_seleccion"]["auc"], 3)],
             ["S16 · AUC (5 particiones)", f"{es(e_ref['auc'][0], 3)} ± {es(e_ref['auc'][1], 3)}",
              f"{es(e_new['auc'][0], 3)} ± {es(e_new['auc'][1], 3)}"],
             ["S16 · captura 10 %", f"{pct(e_ref['captura_top10'][0], 1)} ± {pct(e_ref['captura_top10'][1], 1)}",
              f"{pct(e_new['captura_top10'][0], 1)} ± {pct(e_new['captura_top10'][1], 1)}"],
             ["S16 · captura 20 %", f"{pct(e_ref['captura_top20'][0], 1)}", f"{pct(e_new['captura_top20'][0], 1)}"],
             ["S20 · AUC dejando parroquias", es(ref["S20_por_parroquia"]["auc"], 3), es(sims["S20_por_parroquia"]["auc"], 3)],
             ["Final fuera de bloque · AUC", es(ref["final"]["auc"], 3), es(auc_final, 3)],
             ["Final fuera de bloque · captura 10 %", pct(ref["final"]["captura_top10"], 1), pct(cap_final, 1)],
             ["Torres ocultas · 10 % superior", pct(ref["torres_ocultas"]["bloque_1_buffer500"]["top10"], 1),
              pct(ocultas["bloque_1_buffer500"]["top10"], 1)]]
    tabla(fig, [0.05, 0.6, 0.9, 0.23], filas, ["Métrica", "Con distancias (21 var.)", f"Sin distancias ({len(cfg['predictores'])} var.)"],
          [0.44, 0.28, 0.28], size=7.2)
    p_ref = np.array(ref["prob_sitio"])
    pr_ref, pr_new = percentil(p_ref), percentil(p_final)
    from scipy.stats import spearmanr
    rho = spearmanr(p_ref, p_final).statistic
    ax = fig.add_axes([0.07, 0.31, 0.36, 0.24])
    ax.hexbin(pr_ref, pr_new, gridsize=40, cmap="Greys", mincnt=1, bins="log")
    ax.plot([0, 100], [0, 100], color=ROJO, lw=0.8, ls="--")
    ax.set_xlabel("percentil con distancias", fontsize=7)
    ax.set_ylabel("percentil sin distancias", fontsize=7)
    ax.set_title(f"¿Mismo orden de celdas? (Spearman {es(rho, 2)})", fontsize=8, weight="bold")
    ax.tick_params(labelsize=6.5)
    ax = fig.add_axes([0.5, 0.29, 0.46, 0.28])
    geo.dibujar(ax, pr_new - pr_ref, "RdBu_r", -50, 50, titulo="Cambio de percentil (rojo = sube sin distancias)")
    ids_ref = {s["id_celda"] for s in ref["sitios"]}
    xy = df[["x", "y"]].to_numpy()
    cerca = [min(np.hypot(*(xy[r.id_celda] - xy[s["id_celda"]])) for s in ref["sitios"]) <= 1500 for _, r in rec.iterrows()]
    texto(fig, 0.05, 0.25, f"""
Sitios recomendados: {sum(r.id_celda in ids_ref for _, r in rec.iterrows())} de los {len(rec)} son exactamente la misma celda que antes y {sum(cerca)} quedan a menos de 1,5 km de algún sitio anterior. Torres reales en el 10 % superior del modelo final: {pct(cap_final, 0)} (antes {pct(ref['final']['captura_top10'], 0)}). {"En la validación de las simulaciones (S13–S20) el modelo pierde algo, pero en las dos pruebas sin fuga —la probabilidad final fuera de bloque con franja de " + str(cfg['prediccion']['buffer_m']) + " m y las torres ocultas— rinde igual o mejor. La validación de las simulaciones deja en el entrenamiento a las vecinas de una torre de prueba cuando cruzan el borde del bloque; las distancias a la ciudad, que cambian muy suave en el espacio, probablemente aprovechaban esa fuga. Conclusión: quitarlas no le cuesta al modelo en lo que importa y lo hace más defendible." if auc_final >= ref['final']['auc'] - 0.005 and ocultas['bloque_1_buffer500']['top10'] >= ref['torres_ocultas']['bloque_1_buffer500']['top10'] - 0.02 else "Sin las distancias el modelo también pierde en las pruebas sin fuga (probabilidad final fuera de bloque y torres ocultas): las operadoras sí construyen siguiendo la mancha urbana y las demás variables no lo reemplazan del todo."}""",
          ancho=100, size=8.2)
    rep.cerrar(fig)


def main():
    df = cargar()
    geo = Geo(df)
    sims = {p.stem: cargar_sim(p.stem) for p in sorted(SIM.glob("S*.json"))}
    cfg = json.loads((SALIDAS / "config_final.json").read_text(encoding="utf-8"))
    imp = pd.read_csv(SALIDAS / "importancia_S13.csv", index_col=0, encoding="utf-8-sig")
    estab = pd.read_csv(SALIDAS / "estabilidad.csv", encoding="utf-8-sig")
    rec = pd.read_csv(SALIDAS / "sitios_recomendados.csv", encoding="utf-8-sig")
    pred = pd.read_csv(SALIDAS / "prediccion_celdas.csv", encoding="utf-8-sig")
    resumen = json.loads((SALIDAS / "resumen_final.json").read_text(encoding="utf-8"))
    final = sims[cfg["simulacion_base"]]
    est = estab.groupby("sim").agg(["mean", "std"])
    rep = Reporte(PDF)

    # 1. Portada ------------------------------------------------------------
    fig = rep.pagina("Modelo de sitios LTE con Random Forest", "Reporte de entrenamiento")
    fig.text(0.05, 0.9, "¿Dónde pondría una operadora su próxima radiobase LTE?", fontsize=16, weight="bold")
    fig.text(0.05, 0.872, "Parroquias periurbanas de Cuenca · malla de 100 m · 20 simulaciones", fontsize=10, color=GRIS)
    y = texto(fig, 0.05, 0.84, f"""
Este reporte documenta cómo se construyó el dataset sobre la zona de estudio nueva y cómo se entrenó el Random Forest con una etiqueta que no inventamos nosotros. El tutor pidió que no hubiera pesos ni umbrales puestos a mano (la fórmula 2,0 × déficit + 1,5 × población…). Por eso la etiqueta es de presencia: 1 = celda donde Claro, Movistar o CNT ya instalaron una radiobase LTE; 0 = celda de la zona lejos de toda radiobase (pseudo-ausencia). El modelo aprende, solo, qué terreno, visibilidad, población y contexto tienen los lugares que las operadoras eligieron.

Se corrieron 20 simulaciones en 4 tandas. Cada una cambia una sola cosa respecto de la anterior, y la decisión de seguir o volver atrás sale de sus resultados. Para cada una hay una matriz de confusión, una curva ROC y un mapa; seis tienen además un mapa interactivo en HTML.
""", ancho=100, size=9)
    y -= 0.01
    for i, (v, e, c) in enumerate([
            (f"{es(est.loc['S16', ('auc', 'mean')], 2)} ± {es(est.loc['S16', ('auc', 'std')], 2)}", "AUC espacial (5 particiones)", VIOLETA),
            (pct(est.loc["S16", ("captura_top10", "mean")]), "torres en el 10 % sup. (azar: 10 %)", VERDE),
            (pct(est.loc["S16", ("captura_top20", "mean")]), "torres en el 20 % sup. (azar: 20 %)", AZUL),
            (f"{len(rec)}", "sitios recomendados", AMBAR)]):
        tarjeta(fig, 0.05 + i * 0.228, y - 0.085, 0.21, 0.075, v, e, c)
    y -= 0.12
    y = titulo2(fig, 0.05, y, "Resultado en una frase")
    y = texto(fig, 0.05, y, f"""
El modelo final encuentra el {pct(est.loc['S16', ('captura_top10', 'mean')])} de las torres reales marcando solo el 10 % de la zona ({es(est.loc['S16', ('captura_top10', 'mean')] / 0.1, 1)} veces el azar), validado en bloques de 2 km que nunca vio. Es un modelo útil y honesto: no usa la cobertura (eso sería trampa, ver S15), sus variables salieron de una prueba objetiva contra ruido, y le gana a otros dos algoritmos con los mismos datos.""", ancho=100, size=9)
    y = titulo2(fig, 0.05, y - 0.01, "Contenido")
    y = texto(fig, 0.05, y, """
1. El cambio de etiqueta: de la fórmula a la presencia
2. El dataset: 25 069 celdas, 33 variables
3. Cómo se evalúa cada simulación
4. Resumen de las 20 simulaciones
5. Las simulaciones, una por página (tandas 1 a 4)
6. Importancia de variables: permutación frente a Gini
7. Estabilidad y comparación de algoritmos
8. Modelo final y sitios recomendados
9. ¿Hace falta ajustar la zona? Limitaciones y siguientes pasos
10. Archivos y mapas interactivos""", ancho=100, size=9)
    rep.cerrar(fig)

    # 2. Etiqueta -----------------------------------------------------------
    fig = rep.pagina("1. El cambio de etiqueta", "De la fórmula a la presencia")
    ax = fig.add_axes([0.05, 0.53, 0.9, 0.38])
    ax.set_xlim(-0.15, 10.15)
    ax.set_ylim(0, 10)
    ax.axis("off")

    def caja(x, y, w, h, s, c, tc="white"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.25", fc=c, ec="none"))
        ax.text(x + w / 2, y + h / 2, s, ha="center", va="center", color=tc, fontsize=8, weight="bold", wrap=True)

    def flecha(x1, y1, x2, y2, c=GRIS):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.4))
    ax.text(0, 9.6, "ANTES (rechazado por el tutor)", fontsize=9, weight="bold", color=ROJO)
    caja(0, 7.4, 2.3, 1.5, "Variables\n(señal, población,\npendiente, vía…)", "#bdbab0", TINTA)
    caja(3.1, 7.4, 2.6, 1.5, "Fórmula con pesos\n2,0·déficit + 1,5·pob…\n≥ 3,0 → «adecuada»", ROJO)
    caja(6.5, 7.4, 1.4, 1.5, "Etiqueta", "#bdbab0", TINTA)
    caja(8.6, 7.4, 1.4, 1.5, "RF copia\nla fórmula", ROJO)
    flecha(2.35, 8.15, 3.05, 8.15); flecha(5.75, 8.15, 6.45, 8.15); flecha(7.95, 8.15, 8.55, 8.15)
    ax.annotate("", (1.15, 7.3), (9.3, 7.3), arrowprops=dict(arrowstyle="-|>", color=ROJO, lw=1.2,
                                                              connectionstyle="arc3,rad=-0.18"))
    ax.text(5.2, 5.75, "circular: el modelo recibe las mismas variables con las que se armó la etiqueta",
            ha="center", fontsize=7.5, color=ROJO, style="italic")
    ax.text(0, 5.2, "AHORA (presencia / pseudo-ausencia)", fontsize=9, weight="bold", color=VERDE)
    caja(0, 2.9, 2.3, 1.6, "Radiobases LTE reales\n(53 estructuras,\n40 celdas)", VERDE)
    caja(0, 0.6, 2.3, 1.6, "Terreno, visibilidad,\npoblación, PoI,\ncontexto urbano", VIOLETA)
    caja(3.1, 2.9, 2.6, 1.6, "Etiqueta = hecho\n1 = hay torre\n0 = lejos de torres", VERDE)
    caja(3.1, 0.6, 2.6, 1.6, "Random Forest\n(ensamble de 10–20\nbosques)", VIOLETA)
    caja(6.5, 1.7, 1.6, 1.8, "Probabilidad\nde sitio por\ncelda", AZUL)
    caja(8.6, 2.9, 1.4, 1.6, "Cobertura 4G\n(solo filtro)", NARANJA)
    caja(8.6, 0.6, 1.4, 1.6, "Sitios\nrecomendados", AMBAR, TINTA)
    flecha(2.35, 3.7, 3.05, 3.7); flecha(2.35, 1.4, 3.05, 1.4); flecha(4.4, 2.85, 4.4, 2.25)
    flecha(5.75, 1.4, 6.45, 2.3); flecha(8.15, 2.6, 8.55, 1.4); flecha(9.3, 2.85, 9.3, 2.25)
    y = texto(fig, 0.05, 0.5, """
Por qué este cambio responde al tutor
• No hay pesos: el bosque decide cuánto importa cada variable al ajustar sus árboles, y eso se mide después (página de importancia).
• No hay umbrales de criterio: no decimos «pendiente < 20°» ni «población > 600»; el modelo descubre el perfil de los sitios reales.
• No es circular: la etiqueta es un hecho (dónde hay torres), no una función de las variables de entrada.
• Es verificable: se puede esconder un bloque de 2 km o una parroquia entera y ver si el modelo encuentra las torres que hay ahí.
• Tiene respaldo: es la lógica de los modelos de presencia (MaxEnt, modelos de distribución de especies, PU learning) usados para ubicar estaciones, parques eólicos o cargadores eléctricos.

Los únicos parámetros de la etiqueta y por qué no son pesos
• Buffer de pseudo-ausencias (500 m): una celda pegada a una torre no se llama «0», porque probablemente también es buen sitio. Se probó 300 y 1000 m y el resultado casi no cambia (S10).
• Radio de positivos (250 m): las coordenadas de los formularios tienen hasta 30 m de error y una torre se elige por su entorno; se probó 0, 100, 150 y 250 m (S02 a S16).
• Ambos se fijaron por sensibilidad, no por criterio: se eligió el valor con que el modelo encuentra más torres que no vio.

Por qué la cobertura 4G no es una variable
Junto a una torre la señal es fuerte porque la torre está ahí. Si se la da al modelo, aprende «señal alta = torre» y recomendaría lugares que ya tienen servicio (S15 lo demuestra: AUC 0,985, falso). La cobertura entra solo al final: se recomiendan celdas con déficit (RSRP < −120 dBm en las tres operadoras, nivel de la norma).""", ancho=100)
    rep.cerrar(fig)

    # 3. Dataset -----------------------------------------------------------
    fig = rep.pagina("2. El dataset", "Malla de 100 m sobre la zona de estudio")
    y = texto(fig, 0.05, 0.93, f"""
Dataset/dataset_periurbano_100m.csv: {miles(len(df))} celdas de 100 × 100 m cuyo centro cae en la zona de estudio (Baños, San Joaquín y Sayausí recortadas al perfil de El Valle; sin el Cajas; sin Sustag). Las 53 estructuras LTE de la zona ocupan 40 celdas (las torres compartidas cuentan una vez). Población total {miles(df.poblacion.sum())} hab. (2026), repartida con polígonos de Voronoi de los 270 barrios recortados a la zona.""", ancho=100)
    filas = []
    for g, desc in [("Terreno", "altitud, desnivel, pendiente, TPI 300/1000 m, prominencia, bajo cumbre, rugosidad"),
                    ("Visibilidad", "área y población visibles desde una antena de 27 m (rayos sobre DEM 30 m, 8 km)"),
                    ("Población", "población y densidad de la celda, población a 1 y 2 km, distancia al barrio"),
                    ("PoI", "distancia al PoI, PoI a 500 m y 1 km, PoI por categoría a 1 km"),
                    ("Hidrografía", "distancia al cauce, % de cuerpo de agua"),
                    ("Contexto urbano", "población 5 km, PoI 2 km (S13); las distancias al borde urbano y al centro de Cuenca están en el dataset pero no se usan"),
                    ("Cobertura 4G", "% por nivel y operadora, déficit de las tres; NO predictor (fuga), solo filtro"),
                    ("Radiobases", "hay_radiobase (etiqueta), n.º de estructuras, distancia (solo pseudo-ausencias)")]:
        n = sum(1 for c, gg in GRUPO.items() if gg.startswith(g.split()[0])) if g not in ("Radiobases",) else 4
        filas.append([g, str(n), desc])
    tabla(fig, [0.05, 0.62, 0.9, 0.22], filas, ["Grupo", "Col.", "Variables"], [0.17, 0.06, 0.77], size=7)
    vars_box = [("pendiente_media_deg", "Pendiente media (°)"), ("tpi_300m", "TPI 300 m (m)"),
                ("area_visible_km2", "Área visible (km²)"), ("poblacion_2km", "Población a 2 km"),
                ("poblacion_5km", "Población a 5 km"), ("altitud_media_m", "Altitud (m)")]
    for i, (c, t) in enumerate(vars_box):
        ax = fig.add_axes([0.07 + (i % 3) * 0.31, 0.43 - (i // 3) * 0.17, 0.25, 0.12])
        a = df.loc[df.hay_radiobase == 0, c]
        b = df.loc[df.hay_radiobase == 1, c]
        bp = ax.boxplot([a, b], vert=False, widths=0.6, showfliers=False, patch_artist=True)
        for patch, col in zip(bp["boxes"], [BORDE, VERDE]):
            patch.set_facecolor(col)
        ax.set_yticks([1, 2], ["sin torre", "con torre"], fontsize=7)
        ax.set_title(t, fontsize=7.5, weight="bold")
        ax.tick_params(labelsize=6.5)
        for e in ax.spines.values():
            e.set_color(BORDE)
    texto(fig, 0.05, 0.2, "Las celdas con torre (verde) tienen menos pendiente, están en lomas locales (TPI positivo), ven "
                            "más territorio y tienen más población alrededor. El modelo "
                            "tiene señal de dónde aprender.", ancho=100, size=8)
    rep.cerrar(fig)

    fig = rep.pagina("2. El dataset", "Mapas de variables")
    for i, (c, t, cm, vmax) in enumerate([("altitud_media_m", "Altitud media (m)", "terrain", None),
                                          ("pendiente_media_deg", "Pendiente media (°)", "viridis", 35),
                                          ("area_visible_km2", "Área visible (km²)", "cividis", None),
                                          ("poblacion_2km", "Población a 2 km", "inferno", None),
                                          ("poblacion_5km", "Población a 5 km", "inferno", None),
                                          ("pct_deficit_todas", "Déficit 4G de las tres operadoras (%) — solo filtro", "Blues", 100)]):
        ax = fig.add_axes([0.04 + (i % 2) * 0.47, 0.64 - (i // 2) * 0.3, 0.45, 0.28])
        v = df[c].to_numpy()
        geo.dibujar(ax, v, cm, None, vmax if vmax else float(np.nanquantile(v, 0.99)), titulo=t)
    fig.text(0.05, 0.045, "Puntos verdes: las 53 estructuras LTE de la zona. Línea continua: zona de estudio; punteada: "
                          "límite parroquial real.", fontsize=7.5, color=GRIS)
    rep.cerrar(fig)

    # 4. Evaluación ----------------------------------------------------------
    fig = rep.pagina("3. Cómo se evalúa cada simulación", "Validación espacial y métricas")
    ax = fig.add_axes([0.04, 0.62, 0.47, 0.32])
    from modelo_sitios_comun import pliegues_espaciales
    geo.dibujar(ax, pliegues_espaciales(df).astype(float), "Set2", 0, 7, titulo="Pliegues de la validación (bloques de 2 km)")
    texto(fig, 0.53, 0.92, """
Validación cruzada espacial
La zona se divide en bloques de 2 × 2 km, repartidos al azar en 5 pliegues (colores). Cada pliegue se predice con un modelo entrenado solo con los otros cuatro. Así ninguna celda se predice con su vecina en el entrenamiento: es la diferencia entre S01 (al azar) y S02.

Conjunto de evaluación fijo
Para que las simulaciones sean comparables, todas se evalúan igual: las 40 celdas con torre frente a todo el fondo a más de 500 m de una radiobase (22 449 celdas), aunque cambie la forma de etiquetar el entrenamiento.""", ancho=46)
    texto(fig, 0.05, 0.58, """
Métricas
• AUC (0,5 = azar, 1 = perfecto): probabilidad de que una celda con torre quede por encima de una celda del fondo. En modelos de presencia, 0,7–0,8 es aceptable y 0,8–0,9 es bueno.
• Captura del 10 % y del 20 % superior: si marcamos como «apta» el 10 % (o 20 %) de la zona con más probabilidad, ¿qué % de las torres reales cae ahí? El azar da 10 % (o 20 %). Es la métrica más directa para recomendar sitios.
• Índice de Boyce (−1 a 1): mide si las celdas con más probabilidad tienen proporcionalmente más torres. Cerca de 1 = la probabilidad ordena bien.
• Matriz de confusión: se marca «apta» el 10 % superior de la zona. Filas = realidad (fondo / torre); columnas = predicción. VP = torres encontradas; FN = torres no encontradas; FP = celdas del fondo marcadas aptas; VN = fondo no apto.

Cómo leer la matriz en un modelo de presencia
Los «falsos positivos» no son necesariamente errores: son celdas que se parecen a donde hay torres pero donde todavía no hay una. Ese es justamente el resultado que buscamos para recomendar sitios. Por eso la precisión no es la métrica guía; lo es la captura de torres (VP / (VP + FN)) con el menor % de zona marcada.

Una advertencia sobre el ruido
Hay solo 40 celdas con torre: cada torre mueve la captura en 2,5 puntos. Por eso las diferencias pequeñas entre simulaciones no son reales, y en la tanda 4 se repite la validación con 5 particiones distintas para medir la estabilidad.""", ancho=100)
    rep.cerrar(fig)

    # 5. Resumen de simulaciones ----------------------------------------------
    fig = rep.pagina("4. Resumen de las 20 simulaciones", "Tabla y evolución")
    orden = [n for _, ns in GRUPOS_SIM for n in ns]
    extra = {"S07_hoja5": ["S07_hoja10", "S07_hoja20"], "S08_prof6": ["S08_prof12"], "S10_buffer300": ["S10_buffer1000"],
             "S11_radio250": ["S11_radio100"], "S12_ratio3": ["S12_ratio30"]}
    filas, nombres = [], []
    for n in orden:
        for m in [n] + extra.get(n, []):
            s = sims[m]
            filas.append([m.replace("_", " ", 1), NOTAS.get(m, NOTAS.get(n))[0][:58] + ("…" if len(NOTAS.get(m, NOTAS.get(n))[0]) > 58 else "") if m == n else "variante",
                          es(s["auc"], 3), pct(s["captura_top10"]), pct(s["captura_top20"]), es(s["boyce"])])
            nombres.append(m)
    resaltar = [i for i, m in enumerate(nombres) if m == cfg["simulacion_base"]]
    tabla(fig, [0.05, 0.38, 0.9, 0.55], filas, ["Simulación", "Qué cambió", "AUC", "Cap. 10 %", "Cap. 20 %", "Boyce"],
          [0.2, 0.47, 0.08, 0.085, 0.085, 0.08], size=6.3, resaltar=resaltar)
    ax = fig.add_axes([0.08, 0.07, 0.86, 0.25])
    xs = np.arange(len(orden))
    ax.plot(xs, [sims[n]["auc"] for n in orden], "-o", color=VIOLETA, ms=4, label="AUC")
    ax.plot(xs, [sims[n]["captura_top10"] for n in orden], "-s", color=VERDE, ms=4, label="Captura 10 %")
    ax.plot(xs, [sims[n]["captura_top20"] for n in orden], "-^", color=AZUL, ms=4, label="Captura 20 %")
    ax.axhline(0.5, color=BORDE, lw=1, ls="--")
    ax.text(0, 0.47, "AUC del azar", fontsize=6.5, color=GRIS, ha="left", va="top")
    i15 = orden.index("S15_fuga_cobertura")
    ax.axvspan(i15 - 0.4, i15 + 0.4, color="#fde2e1")
    ax.text(i15 - 0.5, 0.12, "fuga (descartada)", ha="right", fontsize=6.5, color=ROJO)
    ifin = orden.index(cfg["simulacion_base"])
    ax.axvspan(ifin - 0.4, ifin + 0.4, color="#e5f5ea")
    ax.text(ifin + 0.5, 0.12, "elegida", ha="left", fontsize=6.5, color=VERDE, weight="bold")
    ax.set_xticks(xs, [n[:3] for n in orden], fontsize=7)
    ax.set_ylim(0, 1.02)
    ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper left")
    ax.set_title("Evolución de las métricas a lo largo de las simulaciones", fontsize=8, weight="bold")
    for e in ax.spines.values():
        e.set_color(BORDE)
    rep.cerrar(fig)

    # 6. Simulaciones -------------------------------------------------------
    conclusiones = {
        "Tanda 1 · Etiqueta y validación": "Validar al azar engaña; con validación espacial el modelo ingenuo no sirve. Limpiar las pseudo-ausencias y ampliar los positivos a su entorno son las dos correcciones que funcionan; reponderar las clases no.",
        "Tanda 2 · Ensamble y perillas": "El ensamble de pseudo-ausencias sube el AUC a ≈ 0,81 y ordena bien las probabilidades. Ninguna otra perilla (hoja, profundidad, variables por división, buffer, radio, proporción) mueve el techo: el límite es la información, no el bosque.",
        "Tanda 3 · Variables": f"Sin las distancias a la ciudad, el contexto urbano casi no mejora (S13: AUC {es(sims['S13_contexto']['auc'], 3)}). La permutación contra un control de ruido deja {len(cfg['predictores'])} variables. La cobertura como variable da un modelo «perfecto» pero falso: se descarta.",
        "Tanda 4 · Confirmación": f"Con las {len(cfg['predictores'])} variables, positivos a 250 m es la configuración más estable. Más árboles no ayudan; Extra Trees y gradient boosting rinden menos que el Random Forest. Dejando fuera parroquias enteras el AUC baja a {es(sims['S20_por_parroquia']['auc'], 2)}: es la prueba que más pierde al quitar las distancias.",
    }
    for tanda, nombres_t in GRUPOS_SIM:
        for n in nombres_t:
            pagina_sim(rep, geo, sims[n], tanda)
        fig = rep.pagina(f"Qué aprendimos · {tanda}", tanda)
        y = texto(fig, 0.05, 0.92, conclusiones[tanda], ancho=100, size=9.5)
        ax = fig.add_axes([0.1, 0.45, 0.8, 0.35])
        ns = [m for n in nombres_t for m in [n] + extra.get(n, [])]
        xs = np.arange(len(ns))
        ax.bar(xs - 0.2, [sims[m]["auc"] for m in ns], 0.4, color=VIOLETA, label="AUC")
        ax.bar(xs + 0.2, [sims[m]["captura_top10"] for m in ns], 0.4, color=VERDE, label="Captura 10 %")
        ax.set_xticks(xs, [m.replace("_", "\n", 1) for m in ns], fontsize=6.5)
        ax.set_ylim(0, 1)
        ax.axhline(0.1, color=VERDE, ls=":", lw=1)
        ax.axhline(0.5, color=VIOLETA, ls=":", lw=1)
        ax.legend(fontsize=7, frameon=False)
        for e in ax.spines.values():
            e.set_color(BORDE)
        ax2 = fig.add_axes([0.1, 0.08, 0.8, 0.3])
        roc(ax2, [sims[m] for m in ns[:6]], [VIOLETA, VERDE, AZUL, NARANJA, ROJO, AMBAR])
        rep.cerrar(fig)

    # 7. Importancia -------------------------------------------------------
    fig = rep.pagina("6. Importancia de variables", "Permutación frente a Gini (S13)")
    texto(fig, 0.05, 0.93, """
La importancia de Gini (la que reporta scikit-learn por defecto) está sesgada: favorece a las variables continuas con muchos valores distintos, aunque no ayuden a predecir. La importancia por permutación es la recomendada: se baraja una variable en las celdas de prueba (fuera de muestra) y se mide cuánto cae el AUC. Una columna de ruido puro sirve de umbral objetivo: lo que no supera al ruido (media + 1 desviación) se elimina. Así salieron las variables del modelo final, sin decidirlo a mano (las distancias al borde urbano y al centro de Cuenca ya no participan).""", ancho=100)
    ax = fig.add_axes([0.32, 0.1, 0.62, 0.7])
    t = imp.sort_values("permutacion")
    umbral = imp.loc["control_ruido", "permutacion"] + imp.loc["control_ruido", "permutacion_std"]
    colores = [GRIS if c == "control_ruido" else (VERDE if v > umbral else ROJO) for c, v in zip(t.index, t.permutacion)]
    ax.barh(range(len(t)), t.permutacion, xerr=t.permutacion_std, color=colores, ecolor=BORDE, capsize=1.5)
    ax.plot(t.gini / t.gini.max() * t.permutacion.max(), range(len(t)), "D", color=NARANJA, ms=3.5,
            label="Gini (reescalado)")
    ax.axvline(umbral, color=GRIS, ls="--", lw=1)
    ax.text(umbral, len(t) - 0.3, " umbral del ruido", fontsize=6.5, color=GRIS)
    ax.set_yticks(range(len(t)), [f"{c}  ({GRUPO.get(c, '')})" for c in t.index], fontsize=6.3)
    ax.set_xlabel("caída del AUC al barajar la variable (permutación)", fontsize=7)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    for e in ax.spines.values():
        e.set_color(BORDE)
    fuera = imp[(imp.permutacion <= umbral) & (imp.index != "control_ruido")]
    ej = fuera.gini.idxmax()
    fig.text(0.05, 0.04, f"Verde: se queda (supera al ruido). Rojo: se elimina. Ejemplo del sesgo de Gini: {ej} "
                         f"tiene Gini alto (puesto {int((imp.gini > imp.loc[ej, 'gini']).sum()) + 1} de {len(imp)}) pero "
                         "su permutación no supera al ruido (no ayuda).", fontsize=7.2, color=GRIS)
    rep.cerrar(fig)

    # 8. Estabilidad y algoritmos ---------------------------------------------
    fig = rep.pagina("7. Estabilidad y algoritmos", "¿Las diferencias son reales?")
    texto(fig, 0.05, 0.93, """
Con 40 torres, una sola partición espacial puede favorecer a una configuración por suerte. Se repitió la validación de S13, S14 y S16 con 5 particiones distintas de los bloques. Las tres quedan a menos de una desviación en AUC; S16 tiene el AUC y la captura del 20 % más altos y la captura del 10 % más estable (menor desviación). Por eso sigue siendo la configuración elegida.""", ancho=100)
    for i, (m, t) in enumerate([("auc", "AUC"), ("captura_top10", "Captura 10 %"), ("captura_top20", "Captura 20 %")]):
        ax = fig.add_axes([0.08 + i * 0.31, 0.56, 0.25, 0.26])
        datos = [estab.loc[estab.sim == s, m] for s in ("S13", "S14", "S16")]
        bp = ax.boxplot(datos, widths=0.55, patch_artist=True)
        for patch, col in zip(bp["boxes"], [AZUL, VIOLETA, VERDE]):
            patch.set_facecolor(col)
            patch.set_alpha(0.7)
        ax.set_xticks([1, 2, 3], ["S13", "S14", "S16"])
        ax.set_title(t, fontsize=8, weight="bold")
        for e in ax.spines.values():
            e.set_color(BORDE)
    filas = [[s, f"{es(est.loc[s, ('auc', 'mean')], 3)} ± {es(est.loc[s, ('auc', 'std')], 3)}",
              f"{pct(est.loc[s, ('captura_top10', 'mean')], 1)} ± {pct(est.loc[s, ('captura_top10', 'std')], 1)}",
              f"{pct(est.loc[s, ('captura_top20', 'mean')], 1)} ± {pct(est.loc[s, ('captura_top20', 'std')], 1)}"]
             for s in ("S13", "S14", "S16")]
    tabla(fig, [0.05, 0.4, 0.9, 0.1], filas, ["Simulación", "AUC", "Captura 10 %", "Captura 20 %"], size=7.5,
          resaltar=[2])
    ax = fig.add_axes([0.1, 0.08, 0.38, 0.25])
    alg = [("Random Forest", sims["S14_seleccion"]["auc"], VERDE), ("Extra Trees", sims["S18_extra_trees"]["auc"], AZUL),
           ("Gradient Boosting", sims["S19_gradient_boosting"]["auc"], NARANJA)]
    ax.bar([a[0] for a in alg], [a[1] for a in alg], color=[a[2] for a in alg])
    for i, a in enumerate(alg):
        ax.text(i, a[1] + 0.01, es(a[1], 3), ha="center", fontsize=7.5)
    ax.set_ylim(0.5, 0.95)
    ax.set_title("Mismo dataset, tres algoritmos (AUC)", fontsize=8, weight="bold")
    ax.tick_params(labelsize=7)
    for e in ax.spines.values():
        e.set_color(BORDE)
    ax = fig.add_axes([0.57, 0.08, 0.38, 0.25])
    pp = sims["S20_por_parroquia"]["por_parroquia"]
    nom = list(pp)
    ax.barh(nom, [pp[n]["sitios"] for n in nom], color=BORDE, label="torres")
    ax.barh(nom, [pp[n]["capturados_top10"] for n in nom], color=VERDE, label="encontradas (10 % sup.)")
    ax.set_title("S20: dejando fuera cada parroquia", fontsize=8, weight="bold")
    ax.legend(fontsize=6.5, frameon=False)
    ax.tick_params(labelsize=7)
    for e in ax.spines.values():
        e.set_color(BORDE)
    rep.cerrar(fig)

    # 9. Modelo final ------------------------------------------------------
    ocultas = json.loads((SALIDAS / "prueba_torres_ocultas.json").read_text(encoding="utf-8"))
    torre = df.hay_radiobase.to_numpy() == 1
    fondo = torre | (df.dist_radiobase_m.to_numpy() > 500)
    p_final = pred.prob_sitio.to_numpy()
    auc_final = roc_auc_score(torre[fondo], p_final[fondo])
    cap_final = float((p_final[torre] >= np.quantile(p_final, 0.9)).mean())
    fig = rep.pagina("8. Modelo final", "Configuración y probabilidad")
    texto(fig, 0.05, 0.93, f"""
Variante sin distancias a la ciudad: dist_area_urbana_m y dist_centro_cuenca_m no entran a ningún modelo (S13 en adelante), porque la cercanía a Cuenca no es un criterio para ubicar una radiobase. El modelo final repite las variables y la etiqueta de {cfg['simulacion_base'][:3]} con {cfg['ratio_negativos']} pseudo-ausencia por positivo. Está guardado en salidas/modelo_final.joblib, entrenado con todas las celdas, y es el que se aplica a zonas nuevas. La probabilidad de las {miles(len(df))} celdas de prediccion_celdas.csv no sale de ese modelo: cada celda la califican modelos que no vieron su bloque de 2 km ni las etiquetas a {cfg['prediccion']['buffer_m']} m de él. Una pseudo-ausencia es un lugar sin torre, no un lugar malo; si el modelo que califica un buen sitio vio ese 0 y los de sus vecinas, lo repite. La prueba de torres ocultas lo mide en prueba_torres_ocultas.json.""", ancho=100)
    filas = [["Algoritmo", "Random Forest (scikit-learn 1.9), ensamble de bosques promediados"],
             ["Bosques / árboles", f"{cfg['repeticiones_final']} bosques × {cfg['rf_final']['n_estimators']} árboles"],
             ["Predicción", f"fuera de bloque: {cfg['prediccion']['particiones']} repartos de bloques × 5 pliegues × "
                            f"{cfg['prediccion']['bosques']} bosques, buffer {cfg['prediccion']['buffer_m']} m"],
             ["Hiperparámetros", f"min_samples_leaf {cfg['rf_final']['min_samples_leaf']}, max_features √n, profundidad libre"],
             ["Positivos", f"celdas a ≤ {cfg['etiqueta_sin_ratio']['radio_positivo_m']} m de una celda con torre"],
             ["Pseudo-ausencias", f"celdas a > {cfg['etiqueta_sin_ratio']['buffer_negativos_m']} m de toda radiobase; "
                                  f"{cfg['ratio_negativos']} por positivo, otra muestra en cada bosque"],
             [f"Variables ({len(cfg['predictores'])})", ", ".join(cfg["predictores"][:5])],
             ["", ", ".join(cfg["predictores"][5:10])],
             ["", ", ".join(cfg["predictores"][10:15])],
             ["", ", ".join(cfg["predictores"][15:])],
             ["Validación", f"AUC {es(est.loc['S16', ('auc', 'mean')], 3)} ± {es(est.loc['S16', ('auc', 'std')], 3)}; "
                            f"captura 10 % {pct(est.loc['S16', ('captura_top10', 'mean')], 1)}; dejando parroquias: AUC "
                            f"{es(sims['S20_por_parroquia']['auc'], 3)}"],
             ["Probabilidad final", f"AUC {es(auc_final, 3)}; captura 10 % {pct(cap_final, 1)} (fuera de bloque con buffer, "
                                    f"más exigente que la validación)"],
             ["Torres ocultas", f"10 % superior: {pct(ocultas['bloque_1_buffer500']['top10'], 1)} frente a "
                                f"{pct(ocultas['en_muestra_10']['top10'], 1)} al predecir en muestra"]]
    tabla(fig, [0.05, 0.6, 0.9, 0.22], filas, ["", "Valor"], [0.18, 0.82], size=6.6)
    ax = fig.add_axes([0.04, 0.07, 0.92, 0.48])
    p = pred.prob_sitio.to_numpy()
    geo.dibujar(ax, percentil(p), "magma", 0, 100, titulo="Percentil de probabilidad del modelo final "
                                                           "(estrellas = sitios recomendados)")
    rx = gpd.GeoSeries(gpd.points_from_xy(rec.lon, rec.lat), crs=4326).to_crs(32717)
    ax.scatter(rx.x, rx.y, s=60, marker="*", c=AMBAR, edgecolor=TINTA, lw=0.6, zorder=6)
    for (_, r), q in zip(rec.iterrows(), rx):
        ax.annotate(str(r.rango), (q.x, q.y), xytext=(4, 4), textcoords="offset points", fontsize=6.5, weight="bold")
    enlace(fig, 0.05, 0.045, "Abrir el mapa interactivo del modelo final (capas de probabilidad, déficit, altitud, "
                             "pendiente, población y sitios recomendados)", url_mapa("modelo_final"))
    rep.cerrar(fig)

    fig = rep.pagina("8. Sitios recomendados", "Probabilidad alta + déficit 4G")
    texto(fig, 0.05, 0.93, f"""
Cómo se eligen, sin pesos: (1) se toman las celdas con déficit 4G de las tres operadoras (RSRP < −120 dBm en al menos la mitad de la celda) y a más de 1 km de toda radiobase: {miles(resumen['n_candidatas'])} celdas; (2) se ordenan por la probabilidad del modelo; (3) se eligen de mayor a menor, separadas al menos 1,5 km entre sí para no recomendar dos veces el mismo sitio. El percentil indica en qué lugar de la zona queda la celda (90 = entre el 10 % más probable).""", ancho=100)
    filas = [[str(r.rango), r.parroquia, r.barrio_cercano, f"{r.lat:.5f}, {r.lon:.5f}", es(r.prob_sitio, 3),
              es(r.percentil_zona, 0), f"{r.pct_deficit_todas:.0f}", f"{r.dist_radiobase_m:.0f}",
              f"{r.altitud_media_m:.0f}", es(r.pendiente_media_deg, 1), f"{r.poblacion_2km:.0f}"]
             for _, r in rec.iterrows()]
    tabla(fig, [0.03, 0.42, 0.94, 0.44], filas, ["#", "Parroquia", "Cerca de", "Lat, lon", "Prob.", "Perc.",
                                                  "Déf. %", "Torre (m)", "Alt. (m)", "Pend. °", "Pob. 2 km"],
          [0.04, 0.1, 0.15, 0.16, 0.065, 0.06, 0.065, 0.08, 0.07, 0.07, 0.085], size=6.6)
    texto(fig, 0.05, 0.4, """
Cómo leer la probabilidad
Los valores dependen de cuántas pseudo-ausencias se usan por positivo (aquí 1) y no son la probabilidad real de que haya una torre; lo que importa es el orden. Un percentil 88 significa que la celda se parece a los sitios reales más que el 88 % de la zona.

Qué falta antes de proponerlos en la tesis
• Validarlos con Radio Mobile: simular una antena de 27 m en cada sitio y medir cuánta población con déficit cubre.
• Revisarlos en el mapa (accesibilidad, predios, cercanía a vías): el modelo no conoce las vías, por decisión del alcance.
• Comparar con el plan de expansión de las operadoras, si está disponible.""", ancho=100)
    enlace(fig, 0.05, 0.16, "Abrir el mapa interactivo con los 15 sitios (clic en cada estrella para ver sus datos)",
           url_mapa("modelo_final"))
    rep.cerrar(fig)

    # 9b. Comparación con el modelo de 21 variables (rama modelo-fuera-de-bloque) ---------------
    ref_p = SALIDAS / "referencia_21_variables.json"
    if ref_p.exists():
        pagina_comparacion(rep, geo, df, json.loads(ref_p.read_text(encoding="utf-8")), sims, est, ocultas,
                           auc_final, cap_final, rec, p_final, cfg)

    # 10. Ajuste de zona y limitaciones ---------------------------------------
    fig = rep.pagina("9. ¿Hace falta ajustar la zona?", "Limitaciones y siguientes pasos")
    texto(fig, 0.05, 0.93, f"""
¿Está bien entrenado el modelo?
Sí, para lo que tiene que hacer. Con validación espacial honesta tiene AUC {es(est.loc['S16', ('auc', 'mean')], 2)} ± {es(est.loc['S16', ('auc', 'std')], 2)}, dentro del rango «bueno» de los modelos de presencia, y encuentra el {pct(est.loc['S16', ('captura_top10', 'mean')])} de las torres marcando el 10 % de la zona ({es(est.loc['S16', ('captura_top10', 'mean')] / 0.1, 1)} veces el azar). El ajuste se detuvo cuando ninguna perilla mejoraba (tanda 2), cuando un modelo más grande no mejoraba (S17) y cuando otros algoritmos rendían menos (S18, S19).

¿Hace falta ajustar la zona de estudio?
No. Se revisó qué pasa por parroquia (S20):
• Sin haberlas visto, el modelo encuentra al menos la mitad de las torres en: {', '.join(k for k, v in sims['S20_por_parroquia']['por_parroquia'].items() if v['capturados_top10'] * 2 >= v['sitios']) or 'ninguna'}.
• No encuentra ninguna en: {', '.join(k for k, v in sims['S20_por_parroquia']['por_parroquia'].items() if v['capturados_top10'] == 0) or 'ninguna'}. La hipótesis más probable (no verificada: no hay vías en el dataset) es que esas torres siguen las vías principales. Recortar la zona no arreglaría eso, porque el problema sería una variable que falta, no el territorio.
• Paccha y Nulti no tienen torres, pero se mantienen: sus celdas son pseudo-ausencias realistas y son candidatas a recibir sitios (aparecen {int(rec.parroquia.isin(['Paccha', 'Nulti']).sum())} recomendaciones en ellas).
• Recortar más el páramo no hace falta: con el perfil de El Valle ya no quedan celdas de páramo, y el modelo no las confunde con sitios.

Limitaciones
• Solo 40 celdas con torre: las métricas tienen ±2–6 puntos de ruido; por eso se midió la estabilidad.
• Sin vías (decisión del alcance): probablemente es la variable que más ayudaría con Sinincay, Llacao y San Joaquín.
• El modelo aprende las decisiones históricas de las operadoras, que incluyen factores que no observamos (arriendo de predios, permisos municipales, la red de transporte). Recomienda «lugares parecidos a donde las operadoras ya construyen y que tienen déficit», no un óptimo de ingeniería.
• La cobertura de CNT es de 2025 y la de Claro y Movistar de 2026.
• La población es una estimación por barrio repartida con Voronoi.

Siguientes pasos
• Validar los 15 sitios con Radio Mobile (población con déficit que cubriría cada uno).
• Analizar la sensibilidad de las recomendaciones al umbral de déficit (−120 frente a −100 dBm).
• Redactar en la memoria el cambio de etiqueta (página 2) y la validación espacial (página 3).""", ancho=100)
    rep.cerrar(fig)

    # 11. Archivos ----------------------------------------------------------
    fig = rep.pagina("10. Archivos y mapas interactivos", "Dónde está cada cosa")
    y = titulo2(fig, 0.05, 0.93, "Mapas interactivos (HTML, mismo estilo que mapa_radiobases_periurbanas.html)")
    for nombre, titulo_m, _ in cfg["mapas"]:
        y = enlace(fig, 0.05, y, titulo_m, url_mapa(nombre), size=8.3)
    y = enlace(fig, 0.05, y, "Modelo final y sitios recomendados", url_mapa("modelo_final"), size=8.3)
    texto(fig, 0.05, y - 0.02, """
Los mapas están en Metodologia/pipeline/sesion_4_sin_distancias/salidas/mapas/. Si el enlace no abre desde el visor de PDF, abre el archivo directamente en el navegador (necesita internet para la imagen satelital).

Datos y scripts
• Dataset/dataset_periurbano_100m.csv y .gpkg — el dataset (capa celdas_100m y voronoi_poblacion); Dataset/README.md — diccionario.
• pipeline/scripts/construir_dataset_periurbano.py — arma el dataset (≈ 2 min).
• pipeline/scripts/modelo_sitios_comun.py — etiqueta, validación, métricas e importancia por permutación.
• pipeline/scripts/entrenar_modelo_sitios.py — las tandas de simulaciones (tanda1 … tanda4).
• pipeline/scripts/finalizar_modelo_sitios.py — modelo final, recomendaciones y mapas.
• pipeline/scripts/mapas_modelo_sitios.py — generador de los mapas HTML.
• pipeline/scripts/reporte_modelo_sitios.py — este reporte.

Resultados (pipeline/sesion_4_sin_distancias/salidas/)
• simulaciones/*.json y *_prob.npy — métricas, matrices y probabilidades de cada simulación.
• importancia_S13.csv, variables_elegidas.json, estabilidad.csv, config_final.json.
• modelo_final.joblib — el modelo entrenado (cargar con joblib.load).
• prediccion_celdas.csv — probabilidad de sitio de cada celda.
• sitios_recomendados.csv — los 15 sitios.

Cómo usar el modelo
import joblib, numpy as np
m = joblib.load("modelo_final.joblib")
df = pd.read_csv("Dataset/dataset_periurbano_100m.csv")
X = df[m["predictores"]].to_numpy(float)
p = np.mean([b.predict_proba(X)[:, 1] for b in m["modelos"]], axis=0)""", ancho=100)
    rep.cerrar(fig)
    rep.fin()
    print(f"{rep.n} páginas → {PDF}")


if __name__ == "__main__":
    main()
