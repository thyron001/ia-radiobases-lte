"""Figura de la selección de variables por importancia de permutación con variable de control (Sección 4.3).

Lee Metodologia/pipeline/sesion_1_20_simulaciones/salidas/importancia_S13.csv (33 variables candidatas y la
variable de control, 5 pliegues × 5 mezclas aleatorias = 25 medidas por variable). Es la selección que usa el modelo
final de la sesión 3 (21 variables).
Salida: met_seleccion_variables.png
"""
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from etapa2_comun import *  # noqa: F401,F403

IMPORTANCIA = MET / "pipeline" / "sesion_1_20_simulaciones" / "salidas" / "importancia_S13.csv"

ETIQ = {
    "altitud_media_m": "altitud media", "altitud_max_m": "altitud máxima", "altitud_min_m": "altitud mínima",
    "desnivel_celda_m": "desnivel de la celda", "pendiente_media_deg": "pendiente media",
    "pendiente_max_deg": "pendiente máxima", "tpi_300m": "TPI a 300 m", "tpi_1000m": "TPI a 1000 m",
    "prominencia_2km_m": "prominencia a 2 km", "bajo_cumbre_2km_m": "distancia bajo la cumbre",
    "rugosidad_330m_m": "rugosidad", "area_visible_km2": "área visible", "poblacion_visible": "población visible",
    "poblacion": "población de la celda", "densidad_hab_km2": "densidad de la celda", "poblacion_1km": "población a 1 km",
    "poblacion_2km": "población a 2 km", "poblacion_5km": "población a 5 km", "dist_barrio_m": "distancia al barrio",
    "dist_poi_m": "distancia al PoI", "n_poi_500m": "PoI a 500 m", "n_poi_1000m": "PoI a 1 km", "n_poi_2000m": "PoI a 2 km",
    "n_poi_educacion_1km": "PoI de educación", "n_poi_salud_1km": "PoI de salud", "n_poi_comercio_1km": "PoI de comercio",
    "n_poi_culto_1km": "PoI de culto", "n_poi_recreacion_1km": "PoI de recreación",
    "n_poi_servicios_1km": "PoI de servicios públicos", "dist_cauce_m": "distancia al cauce",
    "pct_cuerpo_agua": "cuerpo de agua", "dist_area_urbana_m": "distancia al área urbana",
    "dist_centro_cuenca_m": "distancia al centro de Cuenca", "control_ruido": "variable de control",
}
GRUPO = {**{k: "relieve" for k in ("altitud_media_m", "altitud_max_m", "altitud_min_m", "desnivel_celda_m",
                                   "pendiente_media_deg", "pendiente_max_deg", "tpi_300m", "tpi_1000m",
                                   "prominencia_2km_m", "bajo_cumbre_2km_m", "rugosidad_330m_m")},
         "area_visible_km2": "visibilidad", "poblacion_visible": "visibilidad",
         **{k: "población" for k in ("poblacion", "densidad_hab_km2", "poblacion_1km", "poblacion_2km",
                                     "poblacion_5km", "dist_barrio_m")},
         **{k: "PoI" for k in ETIQ if k.startswith(("n_poi", "dist_poi"))},
         "dist_cauce_m": "hidrografía", "pct_cuerpo_agua": "hidrografía",
         "dist_area_urbana_m": "contexto urbano", "dist_centro_cuenca_m": "contexto urbano"}
COLOR = {"relieve": MORADO, "visibilidad": CIAN, "población": NARANJA, "PoI": "#8A9A2B",
         "hidrografía": CNT, "contexto urbano": CLARO}


def main():
    imp = pd.read_csv(IMPORTANCIA, index_col=0, encoding="utf-8-sig").sort_values("permutacion")
    ruido = imp.loc["control_ruido"]
    umbral = ruido.permutacion + ruido.permutacion_std
    elegidas = imp[(imp.index != "control_ruido") & (imp.permutacion > umbral)]
    print(f"umbral {umbral:.5f}; elegidas {len(elegidas)} de {len(imp) - 1}")

    fig = nueva_fig(6.4)
    ax = fig.add_subplot()
    y = np.arange(len(imp))
    colores, bordes = [], []
    for k, v in imp.permutacion.items():
        if k == "control_ruido":
            colores.append("black")
        elif v > umbral:
            colores.append(COLOR[GRUPO[k]])
        else:
            colores.append("white")
        bordes.append("black" if k == "control_ruido" else COLOR.get(GRUPO.get(k), GRIS))
    v = imp.permutacion * 100
    ax.barh(y, v, color=colores, edgecolor=bordes, linewidth=0.8, height=0.7, zorder=3)
    ax.errorbar(v, y, xerr=imp.permutacion_std * 100, fmt="none", ecolor=GRIS, elinewidth=0.6, capsize=1.6, zorder=4)
    ax.axvline(umbral * 100, color="black", ls="--", lw=0.9, zorder=2)
    ax.axvline(0, color=GRIS, lw=0.5, zorder=1)
    ax.text(umbral * 100 + 0.08, len(imp) - 0.4, f"umbral = {umbral * 100:.2f} puntos", fontsize=8.4, va="center")
    ax.set_yticks(y)
    ax.set_yticklabels([ETIQ[k] for k in imp.index], fontsize=8.4)
    for t, k in zip(ax.get_yticklabels(), imp.index):
        if k == "control_ruido":
            t.set_fontweight("bold")
    ax.set_ylim(-0.7, len(imp) - 0.3 + 0.6)
    ax.set_xlabel("caída del AUC al mezclar la variable (puntos porcentuales)")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)
    man = [Patch(facecolor=c, edgecolor=c, label=g) for g, c in COLOR.items()]
    man += [Patch(facecolor="white", edgecolor=GRIS_OSC, label="descartada"),
            Patch(facecolor="black", label="variable de control"),
            Line2D([], [], color=GRIS, lw=0.8, label="desviación estándar"),
            Line2D([], [], color="black", ls="--", lw=0.9, label="umbral (media + desviación\nde la variable de control)")]
    ax.legend(handles=man, loc="lower right", fontsize=8.4, title="se conserva (relleno)", title_fontsize=8.4)
    guardar(fig, "met_seleccion_variables.png")


if __name__ == "__main__":
    main()
