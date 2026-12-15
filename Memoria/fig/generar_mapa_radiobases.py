"""Figura de la Etapa 1 (Capítulo 4): radiobases LTE por operadora en las 11 parroquias periurbanas.

Muestra el límite de las 11 parroquias, la zona de estudio, El Valle resaltada y las radiobases
LTE de Claro, Movistar y CNT (junio de 2026). Sigue Memoria/ESTILO_FIGURAS.md (sección 6.6).

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Memoria\\fig\\generar_mapa_radiobases.py
"""
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

RAIZ = Path(__file__).resolve().parents[2]
MET = RAIZ / "Metodologia"
LIMITES = MET / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
ZONA = MET / "Zona de Estudio" / "zona_estudio.gpkg"
RADIOBASES = MET / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg"
SALIDA = Path(__file__).resolve().parent / "mapa_radiobases_periurbanas.png"

COLOR = {"claro": "#C0392B", "movistar": "#278642", "cnt": "#2E75B6"}
NOMBRE = {"claro": "Claro", "movistar": "Movistar (Tigo)", "cnt": "CNT"}
MARCA = {"claro": "o", "movistar": "s", "cnt": "^"}

plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]


def main():
    lim = gpd.read_file(LIMITES).to_crs(32717)
    col_nombre = next(c for c in lim.columns if c.lower() in ("parroquia", "nombre", "name"))
    zona = gpd.read_file(ZONA, layer="zona").to_crs(32717)
    cajas = gpd.read_file(ZONA, layer="parque_nacional_cajas").to_crs(32717)
    sitios = gpd.read_file(RADIOBASES, layer="sitios").to_crs(32717)
    sitios = sitios[sitios["parroquia_zona"] != "fuera"]

    fig, ax = plt.subplots(figsize=(6.3, 4.6))
    lim.plot(ax=ax, facecolor="#F0F0F0", edgecolor="#8C8C8C", linewidth=0.5)
    cajas.plot(ax=ax, facecolor="#DDE9DD", edgecolor="none")
    zona.plot(ax=ax, facecolor="#F6D9A8", edgecolor="#D68910", linewidth=0.5, alpha=0.9)
    valle = lim[lim[col_nombre].str.contains("Valle", case=False)]
    valle.boundary.plot(ax=ax, color="black", linewidth=1.4)

    # torres compartidas (mismas coordenadas): se separan unos metros para que se vean todas
    desplaz = {"claro": (-60, 0), "movistar": (60, 0), "cnt": (0, 70)}
    for op in ("claro", "movistar", "cnt"):
        s = sitios[sitios["operadora"] == op]
        dx, dy = desplaz[op]
        ax.scatter(s.geometry.x + dx, s.geometry.y + dy, s=16, marker=MARCA[op],
                   color=COLOR[op], edgecolor="white", linewidth=0.5, zorder=5)

    c = valle.geometry.iloc[0].centroid
    ax.annotate("El Valle", (c.x, c.y), xytext=(c.x + 300, c.y - 5600), fontsize=8,
                fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="-", color="black", lw=0.6, shrinkA=0))

    minx, miny, maxx, maxy = zona.total_bounds
    ax.set_xlim(minx - 500, maxx + 500)
    ax.set_ylim(miny - 1500, maxy + 500)
    ax.set_aspect("equal")
    ax.axis("off")

    manijas = [Patch(facecolor="#F6D9A8", edgecolor="#D68910", label="Zona de estudio"),
               Line2D([], [], color="black", lw=1.4, label="Límite de El Valle")]
    manijas += [Line2D([], [], marker=MARCA[op], color="w", markerfacecolor=COLOR[op],
                       markeredgecolor="white", markersize=6, label=f"Radiobase {NOMBRE[op]}")
                for op in ("claro", "movistar", "cnt")]
    ax.legend(handles=manijas, loc="lower right", fontsize=6.5, frameon=True, edgecolor="black",
              framealpha=1, borderpad=0.6)
    fig.savefig(SALIDA, dpi=300, bbox_inches="tight", facecolor="white")
    print("guardado", SALIDA, len(sitios), "radiobases", sitios.groupby("operadora").size().to_dict())


if __name__ == "__main__":
    main()
