"""Estilo y piezas de mapa de las figuras de las tres operadoras.

Colores: los cuatro niveles de cobertura usan una rampa azul ordinal («sin cobertura» transparente sobre el relieve) y
cada escenario tiene el suyo en todas las figuras. Los módulos figuras_<operadora>.py dibujan con estas piezas.
"""
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LightSource, ListedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402,F401
from matplotlib.patches import Patch  # noqa: E402,F401

from comun import METODOLOGIA  # noqa: E402

DEM = METODOLOGIA / "RadioMobile" / "dem"
EXT = (-79.0359, -78.90073, -3.013505, -2.878522)  # mapa de Radio Mobile (oeste, este, sur, norte)

TINTA, TINTA2, TINTA3 = "#0b0b0b", "#52514e", "#8a8984"
REJILLA = "#ecebe7"
COLOR_NIVEL = {"alta": "#104281", "media": "#3987e5", "baja": "#86b6ef"}
ETIQUETA_NIVEL = {"alta": "Alta (≥ −100 dBm)", "media": "Media (−120 a −100)",
                  "baja": "Baja (−140 a −120)", "sin": "Sin cobertura (< −140)"}
COLOR_ESC = {"A": "#52514e", "S2": "#eb6834", "S3": "#1baf7a", "S4": "#6250d6", "S5": "#c2185b"}
NOMBRE_METRICA = {"coincidencia_nivel_pct": "Coincidencia\nde nivel (%)", "kappa_nivel": "Kappa de nivel",
                  "kappa_ponderado": "Kappa ponderado", "coincidencia_cobertura_pct": "Coincidencia\nde cobertura (%)",
                  "spearman": "Spearman"}
CMAP_NIVEL = ListedColormap([COLOR_NIVEL["alta"], COLOR_NIVEL["media"], COLOR_NIVEL["baja"], (0, 0, 0, 0)])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": TINTA, "axes.labelcolor": TINTA2,
    "axes.edgecolor": TINTA3, "xtick.color": TINTA2, "ytick.color": TINTA2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
    "axes.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight",
})


def relieve():
    """Sombreado del relieve a partir de las teselas .hgt de Radio Mobile."""
    def tesela(lat, lon):
        return np.memmap(DEM / f"S{abs(lat):02d}W{abs(lon):03d}.hgt", dtype=">i2", mode="r",
                         shape=(3601, 3601))[:3600, :3600]
    mosaico = np.block([[tesela(-3, -80), tesela(-3, -79)], [tesela(-4, -80), tesela(-4, -79)]])
    f0, f1 = round((-2 - EXT[3]) * 3600), round((-2 - EXT[2]) * 3600)
    c0, c1 = round((EXT[0] + 80) * 3600), round((EXT[1] + 80) * 3600)
    bloque = np.asarray(mosaico[f0:f1 + 1, c0:c1 + 1], dtype=float)
    return LightSource(azdeg=315, altdeg=40).hillshade(bloque, vert_exag=2, dx=30, dy=30)


def clase(v):
    c = np.select([v >= -100, v >= -120, v >= -140], [0, 1, 2], 3).astype(float)
    c[np.isnan(v)] = np.nan
    return c


def base(ax, d, sombra, zoom=True):
    ax.imshow(sombra, extent=EXT, cmap="gray", vmin=0, vmax=1.15, alpha=0.55, zorder=0)
    d["valle"].boundary.plot(ax=ax, color=TINTA, linewidth=1.1, zorder=5)
    ax.set_aspect(1 / np.cos(np.radians(2.95)))
    if zoom:
        x0, y0, x1, y1 = d["valle"].total_bounds
        ax.set_xlim(x0 - 0.006, x1 + 0.006)
        ax.set_ylim(y0 - 0.006, y1 + 0.006)
    else:
        ax.set_xlim(EXT[0], EXT[1])
        ax.set_ylim(EXT[2], EXT[3])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color("#d6d5d0")


def capa(ax, d, z, **kw):
    ax.imshow(z, extent=d["caja"], interpolation="nearest", zorder=2, **kw)


def titulo(ax, t):
    ax.set_title(t, fontsize=9.5, loc="left", color=TINTA)
