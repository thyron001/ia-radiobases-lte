"""Figura del diagnóstico de cobertura 4G de El Valle (Sección 4.2) y porcentajes por nivel.

Salida: met_cobertura_elvalle.png
"""
import geopandas as gpd
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from etapa2_comun import *  # noqa: F401,F403

NIVELES = {"alta": 3, "media": 2, "baja": 1}


def main():
    lim = gpd.read_file(LIMITES).to_crs(CRS)
    valle = lim[lim.parroquia == "El Valle"].geometry.iloc[0]
    sitios = gpd.read_file(NORMALIZADO / "radiobases_lte_periurbanas.gpkg", layer="sitios").to_crs(CRS)
    en_valle = sitios[sitios.within(valle)]
    area_valle = valle.area / 1e6

    fig = nueva_fig(3.3)
    axs = fig.subplots(1, 3)
    minx, miny, maxx, maxy = valle.bounds
    for ax, op in zip(axs, ("claro", "movistar", "cnt")):
        bandas = gpd.read_file(NORMALIZADO / "cobertura4g_periurbanas.gpkg", layer=f"cobertura4g_{op}").to_crs(CRS)
        ax.add_patch(plt.Polygon(np.array(valle.exterior.coords), closed=True, fc=GRIS_FONDO, ec="none", zorder=0))
        for nivel in ("baja", "media", "alta"):
            g = bandas[bandas.nivel == nivel].clip(valle)
            if not g.empty:
                g.plot(ax=ax, color=NIVEL_COLOR[NIVELES[nivel]], edgecolor="none", linewidth=0, zorder=2)
        gpd.GeoSeries([valle], crs=CRS).boundary.plot(ax=ax, color="black", linewidth=1.0, zorder=4)
        s = en_valle[en_valle.operadora == op]
        ax.scatter(s.geometry.x, s.geometry.y, s=26, marker="o", color="white", edgecolor="black", linewidth=1.0, zorder=6)
        ax.set_xlim(minx - 200, maxx + 200)
        ax.set_ylim(miny - 200, maxy + 200)
        ax.set_aspect("equal")
        limpiar(ax)
        ax.set_title(NOMBRE_OP[op], fontsize=11.4, fontweight="bold", color=OPER[op], pad=3)
    barra_escala(axs[0], 2000, "2 km", x=0.05, y=0.02)
    manijas = [Patch(facecolor=NIVEL_COLOR[n], label=NIVEL_NOMBRE[n]) for n in (3, 2, 1)]
    manijas += [Patch(facecolor=GRIS_FONDO, edgecolor=GRIS_CLARO, label="Sin cobertura (< −140 dBm)"),
                Line2D([], [], marker="o", color="w", markerfacecolor="white", markeredgecolor="black",
                       markersize=5.5, label="Radiobase LTE"),
                Line2D([], [], color="black", lw=1.0, label="Límite de El Valle")]
    fig.legend(handles=manijas, loc="outside lower center", ncol=3, title="Nivel de RSRP", title_fontsize=9.0)
    guardar(fig, "met_cobertura_elvalle.png")


if __name__ == "__main__":
    main()
