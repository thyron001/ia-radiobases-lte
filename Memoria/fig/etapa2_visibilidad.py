"""Figura de la cuenca visual (visibilidad desde una antena en la celda de ejemplo). Sección 4.4.

Reproduce el trazado de rayos de construir_dataset_periurbano.py para una sola celda y comprueba
que el área y la población visibles coinciden con el CSV.
Salida: met_visibilidad.png
"""
import sys

import numpy as np
from matplotlib.patches import Circle, Rectangle

from etapa2_comun import *  # noqa: F401,F403

sys.path.insert(0, str(MET / "pipeline" / "00_preparacion" / "scripts"))
from construir_dataset_periurbano import (ALTURA_MOVIL_M, K_TIERRA, N_RAYOS, RADIO_VISIBILIDAD_M,  # noqa: E402
                                          cuenca_visual)

ID_CELDA = 19179
ALTURA_ANTENA = 27.0
AZIMUT_PERFIL = 235       # grados desde el norte, en sentido horario


def malla(df):
    zona_p = gpd.read_file(ZONA, layer="zona_por_parroquia").to_crs(CRS)
    x0, y0, x1, y1 = zona_p.union_all().bounds
    x0, y0 = np.floor(x0 / 100) * 100, np.floor(y0 / 100) * 100
    x1, y1 = np.ceil(x1 / 100) * 100, np.ceil(y1 / 100) * 100
    ncol, nfil = int((x1 - x0) / 100), int((y1 - y0) / 100)
    fila = ((y1 - df.y) // 100).astype(int).to_numpy()
    col = ((df.x - x0) // 100).astype(int).to_numpy()
    return x0, y1, ncol, nfil, fila, col


def main():
    df = cargar_dataset()
    z, tr = leer_dem()
    res = tr.a
    x0, y1, ncol, nfil, fila, col = malla(df)
    cel = df.loc[df.id_celda == ID_CELDA].iloc[0]
    cx, cy = cel.x, cel.y

    # mapa de ids de celda sobre el DEM (igual que en el script del dataset)
    mapa = np.full((nfil, ncol), -1)
    mapa[fila, col] = df.id_celda.to_numpy()
    fil_d, col_d = np.mgrid[0:z.shape[0], 0:z.shape[1]]
    px, py = tr.c + (col_d + 0.5) * res, tr.f - (fil_d + 0.5) * res
    c_, f_ = ((px - x0) // 100).astype(int), ((y1 - py) // 100).astype(int)
    id_dem = np.full(z.shape, -1)
    ok = (c_ >= 0) & (c_ < ncol) & (f_ >= 0) & (f_ < nfil)
    id_dem[ok] = mapa[f_[ok], c_[ok]]
    vis = cuenca_visual(z, tr, [(cx, cy)], ALTURA_ANTENA, id_dem, len(df))[0]
    area = len(vis) * 0.01
    pob = df.poblacion.to_numpy()[vis].sum()
    print(f"visibles: {len(vis)} celdas, {area:.2f} km², {pob:.0f} hab | csv {cel.area_visible_km2} km², {cel.poblacion_visible}")

    # raster de visibilidad por celda para dibujar
    visible = np.zeros((nfil, ncol)); visible[:] = np.nan
    visible[fila, col] = 0
    ids_vis = set(vis.tolist())
    en_vis = df.id_celda.isin(ids_vis).to_numpy()
    visible[fila[en_vis], col[en_vis]] = 1

    fig = nueva_fig(3.1)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.0])

    # (a) mapa
    ax = fig.add_subplot(gs[0])
    mitad = 8300
    sub, ext = ventana_dem(z, tr, cx, cy, mitad)
    ax.imshow(sombreado(sub, res), extent=ext, cmap="Greys", vmin=0, vmax=1.15, alpha=0.9, interpolation="bilinear")
    ax.imshow(np.where(np.isnan(visible), np.nan, visible * 1.0), extent=[x0, x0 + ncol * 100, y1 - nfil * 100, y1],
              cmap=matplotlib.colors.ListedColormap(["#FFFFFF00", "#D68910"]), vmin=0, vmax=1, alpha=0.85,
              interpolation="nearest", zorder=3)
    ax.add_patch(Circle((cx, cy), RADIO_VISIBILIDAD_M, fc="none", ec="black", ls=(0, (4, 3)), lw=0.8, zorder=5))
    az = np.radians(AZIMUT_PERFIL)
    ax.plot([cx, cx + RADIO_VISIBILIDAD_M * np.sin(az)], [cy, cy + RADIO_VISIBILIDAD_M * np.cos(az)], color=MORADO, lw=1.3, zorder=6)
    ax.plot(cx, cy, "^", ms=8, color=CLARO, mec="white", mew=0.8, zorder=8)
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "a", "celdas visibles")
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    ax.legend(handles=[Line2D([], [], marker="^", color="w", markerfacecolor=CLARO, markersize=7, label="antena de 27 m"),
                       Patch(facecolor="#D68910", alpha=0.85, label="celda visible"),
                       Line2D([], [], color=MORADO, lw=1.3, label="rayo del perfil (b)"),
                       Line2D([], [], color="black", lw=0.8, ls=(0, (4, 3)), label="radio de 8 km")],
              loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=8.4, columnspacing=1.0)
    ax.text(0.97, 0.03, f"{len(vis):,} celdas\n{area:.1f} km²\n{pob:,.0f} habitantes".replace(",", " "),
            transform=ax.transAxes, ha="right", va="bottom", fontsize=9.0, fontweight="bold", linespacing=1.35,
            bbox=dict(fc="white", ec=GRIS_CLARO, lw=0.5, pad=3), zorder=9)
    barra_escala(ax, 2000, "2 km", x=0.04, y=0.04)

    # (b) perfil de un rayo
    ax = fig.add_subplot(gs[1])
    pasos = np.arange(res, RADIO_VISIBILIDAD_M, res)
    dx, dy = np.sin(az) * pasos, np.cos(az) * pasos
    colr = ((cx + dx - tr.c) / res).astype(int)
    filr = ((tr.f - (cy + dy)) / res).astype(int)
    zr = z[filr, colr]
    curv = pasos ** 2 / (2 * K_TIERRA * 6_371_000)
    z0 = z[int((tr.f - cy) / res), int((cx - tr.c) / res)] + ALTURA_ANTENA
    tan_t = (zr - curv - z0) / pasos
    tan_o = (zr + ALTURA_MOVIL_M - curv - z0) / pasos
    hor = np.fmax.accumulate(np.nan_to_num(tan_t, nan=-np.inf))
    prev = np.concatenate([[-np.inf], hor[:-1]])
    visible_r = tan_o >= prev
    d_km = pasos / 1000
    ax.fill_between(d_km, zr - curv, (zr - curv).min() - 60, color=GRIS_FONDO, zorder=1)
    ax.plot(d_km, zr - curv, color=GRIS_OSC, lw=1.0, zorder=2)
    ax.plot(d_km, np.where(visible_r, zr - curv, np.nan), color="#D68910", lw=2.4, zorder=3, solid_capstyle="butt")
    ax.plot(d_km, z0 + hor * pasos, color=MORADO, lw=1.0, ls="--", zorder=4)
    ax.plot(0, z0, "^", ms=8, color=CLARO, mec="white", mew=0.8, zorder=6)
    ax.set_xlim(0, 8)
    ax.set_ylim((zr - curv).min() - 60, np.nanmax(zr - curv) + 60)
    ax.set_xlabel("distancia a la antena (km)")
    ax.set_ylabel("altitud (m)")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    titulo(ax, "b", "perfil de un rayo")
    ax.legend(handles=[Line2D([], [], color=GRIS_OSC, lw=1.0, label="terreno con curvatura"),
                       Line2D([], [], color="#D68910", lw=2.4, label="tramo visible"),
                       Line2D([], [], color=MORADO, lw=1.0, ls="--", label="horizonte de la antena")],
              loc="upper left", fontsize=8.4)
    guardar(fig, "met_visibilidad.png")


if __name__ == "__main__":
    main()
