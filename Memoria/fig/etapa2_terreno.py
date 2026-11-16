"""Figuras de la malla de 100 m, la submalla de 10 m y las variables de relieve (Sección 4.3).

Usa la celda 19179 del dataset (El Valle, centro parroquial); sus valores coinciden con el CSV.
Salidas: met_malla_submalla.png y met_terreno_variables.png
"""
import numpy as np
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject
from scipy.ndimage import uniform_filter

from etapa2_comun import *  # noqa: F401,F403

ID_CELDA = 19179


def a_celda(banda, tr, x0, y1, n=10, paso=10):
    """Interpola (bilineal) una banda de 30 m a la submalla de 10 m de una celda (n × n)."""
    destino = np.full((n, n), np.nan)
    reproject(banda, destino, src_transform=tr, src_crs=CRS, dst_transform=from_origin(x0, y1, paso, paso),
              dst_crs=CRS, resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
    return destino


def cuadricula(ax, x0, y1, n=10, paso=10, lw=0.4):
    for k in range(n + 1):
        ax.axvline(x0 + paso * k, color="white", lw=lw)
        ax.axhline(y1 - paso * k, color="white", lw=lw)


def malla_submalla(df, z, tr):
    fila = df.loc[df.id_celda == ID_CELDA].iloc[0]
    cx, cy = fila.x, fila.y
    x0, y1 = cx - 50, cy + 50
    fig = nueva_fig(2.9)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.3, 1, 1])

    ax = fig.add_subplot(gs[0])
    mitad = 700
    sub, ext = ventana_dem(z, tr, cx, cy, mitad + 60)
    ax.imshow(sombreado(sub, tr.a), extent=ext, cmap="Greys", vmin=0, vmax=1.15, alpha=0.9, interpolation="bilinear")
    vecinas = df[(abs(df.x - cx) <= mitad) & (abs(df.y - cy) <= mitad)]
    for _, r in vecinas.iterrows():
        ax.add_patch(Rectangle((r.x - 50, r.y - 50), 100, 100, fc="none", ec=NARANJA, lw=0.4, zorder=3))
    ax.add_patch(Rectangle((x0, y1 - 100), 100, 100, fc=NARANJA, ec="black", lw=1.3, alpha=0.7, zorder=4))
    ax.plot(cx, cy, "o", ms=3.5, color="black", mec="white", mew=0.5, zorder=6)
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    ax.annotate("celda de 100 m", (cx, cy + 55), xytext=(cx - 120, cy + 420), fontsize=9.0, ha="center",
                fontweight="bold", arrowprops=dict(arrowstyle="-", color="black", lw=0.7), zorder=9,
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))
    barra_escala(ax, 500, "500 m", x=0.5, y=0.05)
    titulo(ax, "a", "malla de 100 m")

    ax = fig.add_subplot(gs[1])
    m = 75
    sub, ext = ventana_dem(z, tr, cx, cy, m)
    norm = Normalize(np.nanmin(sub), np.nanmax(sub))
    ax.imshow(sub, extent=ext, cmap="YlOrBr", norm=norm, interpolation="nearest")
    for xv in np.arange(ext[0], ext[1] + 1, tr.a):
        ax.axvline(xv, color="white", lw=0.8)
    for yv in np.arange(ext[2], ext[3] + 1, tr.a):
        ax.axhline(yv, color="white", lw=0.8)
    ax.add_patch(Rectangle((x0, y1 - 100), 100, 100, fc="none", ec="black", lw=1.5, zorder=5))
    ax.set_xlim(cx - m, cx + m)
    ax.set_ylim(cy - m, cy + m)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "b", "DEM de 30 m")

    ax = fig.add_subplot(gs[2])
    s10 = a_celda(z, tr, x0, y1)
    im = ax.imshow(s10, extent=[x0, x0 + 100, y1 - 100, y1], cmap="YlOrBr", norm=norm, interpolation="nearest")
    cuadricula(ax, x0, y1)
    for f in (np.nanargmax, np.nanargmin):
        i, j = np.unravel_index(f(s10), s10.shape)
        ax.add_patch(Rectangle((x0 + 10 * j, y1 - 10 * (i + 1)), 10, 10, fc="none", ec="black", lw=1.4, zorder=4))
    ax.set_xlim(x0, x0 + 100)
    ax.set_ylim(y1 - 100, y1)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "c", "submalla de 10 m")
    ax.set_xlabel(f"máx. {np.nanmax(s10):.1f} · mín. {np.nanmin(s10):.1f}\nmedia {np.nanmean(s10):.1f} m",
                  fontsize=9.0, fontweight="bold", linespacing=1.3)
    cb = fig.colorbar(im, ax=[fig.axes[1], fig.axes[2]], orientation="horizontal", fraction=0.08, pad=0.04, aspect=35)
    cb.set_label("altitud (m)")
    cb.outline.set_linewidth(0.4)
    guardar(fig, "met_malla_submalla.png")
    print("celda de ejemplo: media", round(np.nanmean(s10), 1), "máx", round(np.nanmax(s10), 1), "mín", round(np.nanmin(s10), 1))


def terreno_variables(df, z, tr):
    fila = df.loc[df.id_celda == ID_CELDA].iloc[0]
    cx, cy = fila.x, fila.y
    x0, y1 = cx - 50, cy + 50
    res = tr.a
    dy_, dx_ = np.gradient(z, res)
    pend = np.degrees(np.arctan(np.hypot(dx_, dy_)))
    relleno = np.where(np.isnan(z), np.nanmean(z), z)
    s_pend = a_celda(pend, tr, x0, y1)
    zc = float(np.nanmean(a_celda(z, tr, x0, y1)))
    tpi = {r: z - uniform_filter(relleno, size=int(2 * r / res) + 1, mode="nearest") for r in (300, 1000)}
    tpi_c = {r: float(np.nanmean(a_celda(t, tr, x0, y1))) for r, t in tpi.items()}
    print("pendiente", round(np.nanmean(s_pend), 2), round(np.nanmax(s_pend), 2), "| TPI", round(tpi_c[300], 2), round(tpi_c[1000], 2))

    fig = nueva_fig(5.9)
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.15], height_ratios=[1, 1])

    # (a) pendiente por subpíxel
    ax = fig.add_subplot(gs[0, 0])
    im = ax.imshow(s_pend, extent=[x0, x0 + 100, y1 - 100, y1], cmap="YlOrBr", vmin=np.floor(np.nanmin(s_pend)),
                   vmax=np.ceil(np.nanmax(s_pend)), interpolation="nearest")
    cuadricula(ax, x0, y1)
    i, j = np.unravel_index(np.nanargmax(s_pend), s_pend.shape)
    ax.add_patch(Rectangle((x0 + 10 * j, y1 - 10 * (i + 1)), 10, 10, fc="none", ec="black", lw=1.4))
    ax.set_xlim(x0, x0 + 100)
    ax.set_ylim(y1 - 100, y1)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "a", "pendiente por subpíxel")
    ax.set_xlabel(f"media {np.nanmean(s_pend):.2f}° · máx. {np.nanmax(s_pend):.2f}°", fontsize=9.0, fontweight="bold")
    cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
    cb.set_label("grados")
    cb.outline.set_linewidth(0.4)

    # (b) ventanas de cálculo
    ax = fig.add_subplot(gs[0, 1])
    mitad = 3000
    sub, ext = ventana_dem(z, tr, cx, cy, mitad)
    ax.imshow(sombreado(sub, res), extent=ext, cmap="Greys", vmin=0, vmax=1.15, alpha=0.95, interpolation="bilinear")
    colores = {4020: CLARO, 2010: MORADO, 630: CIAN, 330: NARANJA}
    for lado, color in colores.items():
        ax.add_patch(Rectangle((cx - lado / 2, cy - lado / 2), lado, lado, fc="none", ec=color, lw=1.3, zorder=4))
    col = int((cx - tr.c) // res)
    fil = int((tr.f - cy) // res)
    w = z[fil - 67:fil + 67, col - 67:col + 67]
    wext = [tr.c + (col - 67) * res, tr.c + (col + 67) * res, tr.f - (fil + 67) * res, tr.f - (fil - 67) * res]
    imin = np.unravel_index(np.nanargmin(w), w.shape)
    imax = np.unravel_index(np.nanargmax(w), w.shape)
    pmin = (wext[0] + (imin[1] + 0.5) * res, wext[3] - (imin[0] + 0.5) * res)
    pmax = (wext[0] + (imax[1] + 0.5) * res, wext[3] - (imax[0] + 0.5) * res)
    ax.plot(*pmin, "v", ms=6.5, color=CNT, mec="white", mew=0.7, zorder=6)
    ax.plot(*pmax, "^", ms=6.5, color=CLARO, mec="white", mew=0.7, zorder=6)
    ax.plot(cx, cy, "o", ms=3.5, color="black", mec="white", mew=0.5, zorder=7)
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "b", "ventanas de cálculo")
    man = [Line2D([], [], color=c, lw=1.5, label=f"{l:,} m".replace(",", " ")) for l, c in colores.items()]
    man += [Line2D([], [], marker="^", color="w", markerfacecolor=CLARO, markersize=6, label="punto más alto"),
            Line2D([], [], marker="v", color="w", markerfacecolor=CNT, markersize=6, label="punto más bajo")]
    ax.legend(handles=man, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=3, fontsize=8.4, columnspacing=1.0,
              handlelength=1.4, title="lado de la ventana", title_fontsize=8.4)

    # (c) perfil oeste-este con el TPI
    ax = fig.add_subplot(gs[1, 0])
    cols = np.arange(col - 40, col + 41)
    xs = tr.c + (cols + 0.5) * res
    perfil = z[fil, cols]
    r1000, r300 = zc - tpi_c[1000], zc - tpi_c[300]
    base = perfil.min() - 30
    ax.fill_between(xs - cx, perfil, base, color=GRIS_FONDO, zorder=1)
    ax.plot(xs - cx, perfil, color=GRIS_OSC, lw=1.0, zorder=2)
    ax.hlines(r1000, -1005, 1005, color=MORADO, ls="--", lw=1.1, zorder=3)
    ax.hlines(r300, -315, 315, color=CIAN, ls="--", lw=1.1, zorder=3)
    ax.plot(0, zc, "o", ms=6, color=NARANJA, mec="white", mew=0.7, zorder=5)
    ax.set_xlim(-1250, 1250)
    ax.set_ylim(base, perfil.max() + 75)
    ax.set_xlabel("distancia a la celda, de oeste a este (m)")
    ax.set_ylabel("altitud (m)")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    titulo(ax, "c", "perfil y TPI")
    ax.legend(handles=[Line2D([], [], color=MORADO, ls="--", lw=1.1, label=f"media a 2010 m · TPI = {tpi_c[1000]:.1f} m"),
                       Line2D([], [], color=CIAN, ls="--", lw=1.1, label=f"media a 630 m · TPI = +{tpi_c[300]:.1f} m"),
                       Line2D([], [], marker="o", color="w", markerfacecolor=NARANJA, markersize=6, label=f"celda · {zc:.0f} m")],
              loc="upper left", fontsize=8.4, handlelength=1.6)

    # (d) regla de prominencia y bajo cumbre
    ax = fig.add_subplot(gs[1, 1])
    zmin, zmax = np.nanmin(w), np.nanmax(w)
    prom, cumbre = float(fila.prominencia_2km_m), float(fila.bajo_cumbre_2km_m)
    ax.set_xlim(0, 10)
    ax.set_ylim(zmin - 30, zmax + 30)
    ax.vlines(3.0, zmin, zmax, color=GRIS, lw=1.4)
    for yv, c, t in ((zmax, CLARO, f"punto más alto {zmax:.0f} m"), (zmin, CNT, f"punto más bajo {zmin:.0f} m"),
                     (zc, NARANJA, f"celda {zc:.0f} m")):
        ax.plot(3.0, yv, "o", ms=6.5, color=c, mec="white", mew=0.7, zorder=4)
        ax.text(3.3, yv, t, va="center", fontsize=9.0, color=c, fontweight="bold")
    ax.annotate("", (2.2, zmin), (2.2, zc), arrowprops=dict(arrowstyle="<->", color=CNT, lw=1.0))
    ax.text(2.05, (zmin + zc) / 2, f"prominencia\n{prom:.0f} m", ha="right", va="center", fontsize=9.0, color=CNT,
            fontweight="bold", linespacing=1.2)
    ax.annotate("", (2.2, zmax), (2.2, zc), arrowprops=dict(arrowstyle="<->", color=CLARO, lw=1.0))
    ax.text(2.05, (zmax + zc) / 2, f"bajo cumbre\n{cumbre:.0f} m", ha="right", va="center", fontsize=9.0, color=CLARO,
            fontweight="bold", linespacing=1.2)
    ax.axis("off")
    titulo(ax, "d", "ventana de 4020 m")
    guardar(fig, "met_terreno_variables.png")
    print("prominencia", prom, "bajo cumbre", cumbre)


def main():
    df = cargar_dataset()
    z, tr = leer_dem()
    malla_submalla(df, z, tr)
    terreno_variables(df, z, tr)


if __name__ == "__main__":
    main()
