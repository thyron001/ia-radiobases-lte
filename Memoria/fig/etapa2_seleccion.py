"""Figura de la selección de variables por eliminación hacia atrás (Sección 4.3).

Lee Metodologia/pipeline/sesion_5_con_vias/salidas/seleccion_con_vias.json (trayectoria de 40 a 4 variables).
Salida: met_seleccion_variables.png
"""
import json

from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from etapa2_comun import *  # noqa: F401,F403

ETIQ = {"tpi_1000m": "TPI 1000 m", "prominencia_2km_m": "prominencia 2 km", "bajo_cumbre_2km_m": "bajo cumbre 2 km",
        "poblacion": "población de la celda", "poblacion_2km": "población a 2 km", "poblacion_5km": "población a 5 km",
        "pendiente_media_500m": "pendiente media 500 m", "long_vias_500m": "vías a 500 m",
        "long_vias_1km": "vías a 1 km", "long_vias_2km": "vías a 2 km"}
GRUPO_COLOR = {"tpi_1000m": MORADO, "prominencia_2km_m": MORADO, "bajo_cumbre_2km_m": MORADO, "pendiente_media_500m": MORADO,
               "poblacion": NARANJA, "poblacion_2km": NARANJA, "poblacion_5km": NARANJA,
               "long_vias_500m": CIAN, "long_vias_1km": CIAN, "long_vias_2km": CIAN}


def main():
    pasos = json.loads((S5 / "salidas" / "seleccion_con_vias.json").read_text(encoding="utf-8"))
    n = [p["n"] for p in pasos]
    auc = np.array([p["auc"] for p in pasos])
    sd = np.array([p["auc_std"] for p in pasos])
    cap = np.array([p["captura10"] for p in pasos]) * 100
    p10 = next(p for p in pasos if p["n"] == 10)

    fig = nueva_fig(3.1)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1])
    ax = fig.add_subplot(gs[0])
    ax.fill_between(n, auc - sd, auc + sd, color=NARANJA, alpha=0.18, lw=0)
    ax.plot(n, auc, color=NARANJA, lw=1.4, marker="o", ms=3.5, mec="white", mew=0.4)
    ax.invert_xaxis()
    ax.set_ylim(0.74, 0.87)
    ax.set_xlabel("número de variables que quedan")
    ax.set_ylabel("AUC fuera de bloque", color=NARANJA)
    ax.tick_params(axis="y", colors=NARANJA)
    ax.axvline(10, color=GRIS, ls=":", lw=0.9)
    ax.plot(10, p10["auc"], "o", ms=7, color="black", mec="white", mew=0.9, zorder=5)
    ax.annotate(f"10 variables\nAUC {p10['auc']:.3f}", (10, p10["auc"]), xytext=(24, 0.775), fontsize=9.0, fontweight="bold",
                ha="center", arrowprops=dict(arrowstyle="-", color="black", lw=0.7))
    ax2 = ax.twinx()
    ax2.plot(n, cap, color=MORADO, lw=1.2, marker="s", ms=3, mec="white", mew=0.3)
    ax2.set_ylim(25, 55)
    ax2.set_ylabel("captura del 10 % superior (%)", color=MORADO)
    ax2.tick_params(axis="y", colors=MORADO)
    ax2.spines["top"].set_visible(False)
    for sp in ("top",):
        ax.spines[sp].set_visible(False)
    ax.legend(handles=[Line2D([], [], color=NARANJA, lw=1.4, marker="o", ms=4, label="AUC y su desviación"),
                       Line2D([], [], color=MORADO, lw=1.2, marker="s", ms=3.5, label="captura del 10 %")],
              loc="lower left", fontsize=8.4, bbox_to_anchor=(0.0, 0.0))
    titulo(ax, "a", "trayectoria de la eliminación")

    ax = fig.add_subplot(gs[1])
    g = p10["gini"]
    orden = sorted(g, key=g.get)
    ax.barh(range(len(orden)), [g[k] * 100 for k in orden], color=[GRUPO_COLOR[k] for k in orden], edgecolor="white", height=0.72)
    for i, k in enumerate(orden):
        ax.text(g[k] * 100 + 0.3, i, f"{g[k] * 100:.1f}", va="center", fontsize=9.0)
    ax.set_yticks(range(len(orden)))
    ax.set_yticklabels([ETIQ[k] for k in orden], fontsize=9.0)
    ax.set_xlabel("importancia de Gini (%)")
    ax.set_xlim(0, 28)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(handles=[Patch(facecolor=MORADO, label="relieve"), Patch(facecolor=NARANJA, label="población"),
                       Patch(facecolor=CIAN, label="vías")], loc="lower right", fontsize=9.0)
    titulo(ax, "b", "las 10 variables elegidas")
    guardar(fig, "met_seleccion_variables.png")


if __name__ == "__main__":
    main()
