"""Utilidades comunes de las figuras de la Etapa 2 (Capítulo 4). Sigue Memoria/ESTILO_FIGURAS.md.

Cada script ``etapa2_*.py`` genera una o varias figuras PNG (300 dpi) en Memoria/fig/.
Se ejecutan con el entorno de Python del pipeline:
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Memoria\\fig\\etapa2_<nombre>.py
"""
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

RAIZ = Path(__file__).resolve().parents[2]
MET = RAIZ / "Metodologia"
FIG = Path(__file__).resolve().parent
CRS = 32717
DATASET_CSV = MET / "Dataset" / "dataset_periurbano_100m.csv"
DATASET_GPKG = MET / "Dataset" / "dataset_periurbano_100m.gpkg"
DATASET5 = MET / "pipeline" / "sesion_5_con_vias" / "datos" / "dataset_sesion5.csv"
S5 = MET / "pipeline" / "sesion_5_con_vias"
DEM = MET / "Topografia Periurbana" / "dem_periurbanas_utm17s_30m.tif"
LIMITES = MET / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
ZONA = MET / "Zona de Estudio" / "zona_estudio.gpkg"
NORMALIZADO = MET / "pipeline" / "00_preparacion" / "datos"
HIDRO = MET / "Topografia Periurbana" / "hidrografia_periurbanas.gpkg"
BARRIOS = MET / "Poblacion Periurbana" / "consolidado" / "poblacion_barrios_periurbanas.gpkg"
POI = MET / "Puntos de Interes" / "consolidado" / "poi_periurbanas.gpkg"
VIAS = S5 / "datos" / "vias_osm.gpkg"

# Colores del documento (ESTILO_FIGURAS.md)
CLARO, MOVISTAR, CNT = "#C0392B", "#278642", "#2E75B6"
OPER = {"claro": CLARO, "movistar": MOVISTAR, "cnt": CNT}
NOMBRE_OP = {"claro": "Claro", "movistar": "Tigo", "cnt": "CNT"}
NARANJA, MORADO, CIAN = "#D68910", "#7D3C98", "#148F77"
GRIS, GRIS_CLARO, GRIS_OSC, GRIS_FONDO = "#8C8C8C", "#B3B3B3", "#666666", "#F0F0F0"
# niveles de cobertura (semáforo, consistente entre mapas)
NIVEL_COLOR = {3: "#2E8B57", 2: "#F2C14E", 1: "#E8836B"}
NIVEL_NOMBRE = {3: "Alta (≥ −100 dBm)", 2: "Media (≥ −120 dBm)", 1: "Baja (≥ −140 dBm)"}

ANCHO = 6.26   # ancho útil de la página (15.9 cm); las figuras se insertan a este ancho, sin escalar
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 9,
                     "axes.edgecolor": GRIS, "axes.linewidth": 0.5, "xtick.color": GRIS_OSC,
                     "ytick.color": GRIS_OSC, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
                     "axes.labelcolor": "black", "axes.labelsize": 9, "axes.titlesize": 10,
                     "axes.titleweight": "normal", "legend.fontsize": 8.5, "legend.frameon": True,
                     "legend.edgecolor": GRIS_CLARO, "legend.framealpha": 1, "figure.facecolor": "white",
                     "savefig.facecolor": "white"})


def nueva_fig(alto, **kw):
    """Figura del ancho útil de la página, con diseño automático para evitar solapes."""
    return plt.figure(figsize=(ANCHO, alto), layout="constrained", **kw)


def guardar(fig, nombre):
    """Se guarda sin recortar para que todas midan lo mismo y la letra tenga el mismo tamaño."""
    ruta = FIG / nombre
    for ax, letra in getattr(fig, "_rotulos", []):  # rótulos (a), (b)... debajo de cada panel (Rev. 8-dic)
        if ax.axison:  # va como segunda línea del rótulo del eje x, para que el diseño automático deje el espacio
            xl = ax.get_xlabel()
            ax.set_xlabel((xl + chr(10) if xl else "") + f"({letra})")
        else:
            ax.text(0.5, -0.02, f"({letra})", transform=ax.transAxes, ha="center", va="top", fontsize=10.5, clip_on=False)
    fig.savefig(ruta, dpi=300)
    plt.close(fig)
    print("guardado", ruta.name)


def titulo(ax, letra, texto="", **kw):
    """Rótulo de panel debajo de cada imagen, centrado: (a). La descripción va en el caption (Rev. 8-dic)."""
    raiz = ax.figure.figure  # figura raíz (los ejes de una subfigura apuntan a la subfigura)
    raiz._rotulos = getattr(raiz, "_rotulos", []) + [(ax, letra)]


def limpiar(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")  # geopandas reciente rotula los ejes con el CRS
    ax.set_ylabel("")
    for s in ax.spines.values():
        s.set_visible(False)


def barra_escala(ax, largo_m, texto, x=0.05, y=0.04, color="black"):
    """Barra de escala discreta en coordenadas del eje."""
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    xa, ya = x0 + (x1 - x0) * x, y0 + (y1 - y0) * y
    ax.plot([xa, xa + largo_m], [ya, ya], color=color, lw=1.6, solid_capstyle="butt", zorder=20)
    ax.text(xa + largo_m / 2, ya + (y1 - y0) * 0.015, texto, ha="center", va="bottom", fontsize=8.5,
            color=color, zorder=20)


def cargar_dataset():
    return pd.read_csv(DATASET_CSV, encoding="utf-8-sig", low_memory=False)


def leer_dem():
    with rasterio.open(DEM) as src:
        z = src.read(1).astype("float64")
        z[z < -9000] = np.nan
        return z, src.transform


def ventana_dem(z, tr, cx, cy, mitad):
    """Recorte del DEM de 30 m centrado en (cx, cy) con ``mitad`` metros de semiancho.
    Devuelve (matriz, extent [x0, x1, y0, y1]) alineado a los píxeles."""
    res = tr.a
    c0 = int((cx - mitad - tr.c) // res)
    c1 = int((cx + mitad - tr.c) // res) + 1
    f0 = int((tr.f - (cy + mitad)) // res)
    f1 = int((tr.f - (cy - mitad)) // res) + 1
    sub = z[f0:f1, c0:c1]
    ext = [tr.c + c0 * res, tr.c + c1 * res, tr.f - f1 * res, tr.f - f0 * res]
    return sub, ext


def sombreado(z, res, azim=315, alt=45):
    """Relieve sombreado simple (hillshade) para mapas base discretos."""
    gy, gx = np.gradient(np.nan_to_num(z, nan=np.nanmean(z)), res)
    pend = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    asp = np.arctan2(-gx, gy)
    az, al = np.radians(360 - azim + 90), np.radians(alt)
    return np.clip(np.sin(al) * np.sin(pend) + np.cos(al) * np.cos(pend) * np.cos(az - asp), 0, 1)
