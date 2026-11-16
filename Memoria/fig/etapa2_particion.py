"""Figuras del etiquetado y de la partición espacial en bloques de 2 km (Sección 4.3).

Reproduce las reglas de modelo_sitios_comun.py de la sesión 5 (etiquetar y evaluar_fuera_de_bloque).
Salidas: met_etiquetado.png, met_particion_azar_bloques.png, met_particion_pliegues.png
"""
import sys

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from scipy.spatial import cKDTree

from etapa2_comun import *  # noqa: F401,F403

sys.path.insert(0, str(S5 / "scripts"))
from modelo_sitios_comun import SEMILLA, etiquetar  # noqa: E402

POS, NEG, EXC = NARANJA, CIAN, GRIS_CLARO
PLIEGUE_COLOR = [NARANJA, MORADO, CIAN, "#5D6D7E", "#A04000"]
PRUEBA = "#C0392B"
BUFFER_M = 500
RADIO_POS = 250


def raster(df, valores, x0, y1, ncol, nfil):
    a = np.full((nfil, ncol), np.nan, dtype=float)
    fila = ((y1 - df.y) // 100).astype(int).to_numpy()
    col = ((df.x - x0) // 100).astype(int).to_numpy()
    a[fila, col] = valores
    return a


def malla_geom(df):
    x0, y1 = df.x.min() - 50, df.y.max() + 50
    ncol = int((df.x.max() + 50 - x0) // 100)
    nfil = int((y1 - (df.y.min() - 50)) // 100)
    return x0, y1, ncol, nfil


def torres(xa, xb, ya, yb):
    s = gpd.read_file(NORMALIZADO / "radiobases_lte_periurbanas.gpkg", layer="sitios").to_crs(CRS)
    return s[(s.geometry.x > xa) & (s.geometry.x < xb) & (s.geometry.y > ya) & (s.geometry.y < yb)]


def etiquetado(df):
    idx, y = etiquetar(df, buffer_negativos_m=BUFFER_M, radio_positivo_m=RADIO_POS)
    clase = np.full(len(df), 2)
    clase[idx[y == 1]] = 1
    clase[idx[y == 0]] = 0
    n_pos, n_neg, n_exc = int((clase == 1).sum()), int((clase == 0).sum()), int((clase == 2).sum())
    print("positivos", n_pos, "pseudo-ausencias", n_neg, "sin etiqueta", n_exc)
    x0, y1, ncol, nfil = malla_geom(df)

    fig = nueva_fig(3.2)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.05])
    ax = fig.add_subplot(gs[0])
    t = df[df.hay_radiobase == 1].iloc[5]
    cx, cy, mitad = t.x, t.y, 1000
    ax.imshow(np.ma.masked_invalid(raster(df, clase, x0, y1, ncol, nfil)), extent=[x0, x0 + ncol * 100, y1 - nfil * 100, y1],
              cmap=ListedColormap([NEG, POS, EXC]), vmin=0, vmax=2, interpolation="nearest")
    for rad, ls in ((RADIO_POS, "-"), (BUFFER_M, (0, (4, 3)))):
        ax.add_patch(plt.Circle((cx, cy), rad, fc="none", ec="black", lw=1.0, ls=ls, zorder=5))
    s = torres(cx - mitad, cx + mitad, cy - mitad, cy + mitad)
    ax.scatter(s.geometry.x, s.geometry.y, s=60, marker="*", color="black", edgecolor="white", linewidth=0.6, zorder=8)
    ax.text(cx + RADIO_POS * 0.72, cy + RADIO_POS * 0.78, "250 m", fontsize=8.4, ha="left", va="bottom", zorder=9,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.8))
    ax.text(cx + BUFFER_M * 0.75, cy - BUFFER_M * 0.75, "500 m", fontsize=8.4, ha="left", va="top", zorder=9,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.8))
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "a", "clases alrededor de una radiobase")
    barra_escala(ax, 500, "500 m", x=0.55, y=0.05)
    ax.legend(handles=[Patch(facecolor=POS, label="positivo"), Patch(facecolor=EXC, label="sin etiqueta"),
                       Patch(facecolor=NEG, label="pseudo-ausencia"),
                       Line2D([], [], marker="*", color="w", markerfacecolor="black", markersize=9, label="radiobase LTE")],
              loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=8.4, columnspacing=1.0)

    ax = fig.add_subplot(gs[1])
    nombres = ["positivos", "pseudo-ausencias\ndisponibles", "sin etiqueta", "pseudo-ausencias\nde un bosque"]
    vals = [n_pos, n_neg, n_exc, n_pos]
    cols = [POS, NEG, EXC, NEG]
    ys = [3, 2, 1, -0.3]
    ax.barh(ys, vals, color=cols, edgecolor="white", height=0.62)
    for yv, v in zip(ys, vals):
        ax.text(v + 500, yv, f"{v:,}".replace(",", " "), va="center", fontsize=9.6, fontweight="bold")
    ax.axhline(0.4, color=GRIS_CLARO, lw=0.6, ls=":")
    ax.set_yticks(ys)
    ax.set_yticklabels(nombres, fontsize=9.0)
    ax.set_xlim(0, 32000)
    ax.set_xlabel("número de celdas")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)
    titulo(ax, "b", "celdas por clase")
    guardar(fig, "met_etiquetado.png")
    return clase


def asignar_pliegues(df, p=0, n_pliegues=5):
    bloques = np.unique(df.bloque_2km)
    rng = np.random.default_rng(SEMILLA + 7 * p)
    return df.bloque_2km.map(dict(zip(bloques, rng.permutation(len(bloques)) % n_pliegues))).to_numpy()


def vecinas_en_entrenamiento(df, prueba):
    xy = df[["x", "y"]].to_numpy()
    d = cKDTree(xy[~prueba]).query(xy[prueba])[0]
    return 100 * float((d <= 150).mean())


def azar_vs_bloques(df, clase):
    rng = np.random.default_rng(SEMILLA)
    azar = rng.integers(0, 5, len(df))
    bloq = asignar_pliegues(df, 0)
    pct_azar = vecinas_en_entrenamiento(df, azar == 0)
    pct_bloq = vecinas_en_entrenamiento(df, bloq == 0)
    print(f"vecina de entrenamiento a ≤ 150 m: azar {pct_azar:.1f} % · bloques {pct_bloq:.1f} %")

    t = df[df.hay_radiobase == 1].iloc[5]
    bx, by = (t.x // 2000) * 2000, (t.y // 2000) * 2000
    xa, xb, ya, yb = bx - 2000, bx + 4000, by - 2000, by + 4000
    sub = df[(df.x > xa) & (df.x < xb) & (df.y > ya) & (df.y < yb)]
    s = torres(xa, xb, ya, yb)
    fig = nueva_fig(4.0)
    axs = fig.subplots(1, 2)
    for ax, (txt, asign, pct, letra) in zip(axs, (("celdas sueltas", azar, pct_azar, "a"), ("bloques de 2 km", bloq, pct_bloq, "b"))):
        prueba = (asign == 0)[sub.index]
        ax.scatter(sub.x[~prueba], sub.y[~prueba], s=2.2, marker="s", color="#D0D0D0", linewidths=0, zorder=2)
        ax.scatter(sub.x[prueba], sub.y[prueba], s=2.2, marker="s", color=PRUEBA, linewidths=0, zorder=3)
        ax.scatter(s.geometry.x, s.geometry.y, s=45, marker="*", color="black", edgecolor="white", linewidth=0.5, zorder=6)
        for g in range(int(xa), int(xb) + 1, 2000):
            ax.plot([g, g], [ya, yb], color=GRIS, lw=0.5, zorder=4)
        for g in range(int(ya), int(yb) + 1, 2000):
            ax.plot([xa, xb], [g, g], color=GRIS, lw=0.5, zorder=4)
        ax.set_xlim(xa, xb)
        ax.set_ylim(ya, yb)
        ax.set_aspect("equal")
        limpiar(ax)
        titulo(ax, letra, txt)
        ax.set_xlabel(f"{pct:.0f} % de las celdas de prueba tiene\nuna vecina de entrenamiento a ≤ 150 m", fontsize=9.0,
                      fontweight="bold", linespacing=1.3)
    barra_escala(axs[1], 2000, "2 km", x=0.05, y=0.03)
    fig.legend(handles=[Patch(facecolor=PRUEBA, label="pliegue de prueba"), Patch(facecolor="#D0D0D0", label="entrenamiento"),
                        Line2D([], [], marker="*", color="w", markerfacecolor="black", markersize=9, label="radiobase LTE"),
                        Line2D([], [], color=GRIS, lw=0.8, label="cuadrícula de 2 km")],
               loc="outside lower center", ncol=4, fontsize=8.4)
    guardar(fig, "met_particion_azar_bloques.png")


def pliegues(df, clase):
    x0, y1, ncol, nfil = malla_geom(df)
    asign = asignar_pliegues(df, 0)
    xy = df[["x", "y"]].to_numpy()
    en_k = asign == 0
    franja = (cKDTree(xy[en_k]).query(xy, distance_upper_bound=BUFFER_M + 1)[0] <= BUFFER_M) & ~en_k
    print("pliegue 1:", int(en_k.sum()), "celdas de prueba;", int(franja.sum()), "en la franja")

    fig = nueva_fig(3.7)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1])
    ax = fig.add_subplot(gs[0])
    ax.imshow(np.ma.masked_invalid(raster(df, asign, x0, y1, ncol, nfil)), extent=[x0, x0 + ncol * 100, y1 - nfil * 100, y1],
              cmap=ListedColormap(PLIEGUE_COLOR), vmin=-0.5, vmax=4.5, interpolation="nearest")
    for b in df.bloque_2km.unique():
        i, j = (int(v) for v in b.split("_"))
        ax.add_patch(Rectangle((i * 2000, j * 2000), 2000, 2000, fc="none", ec="white", lw=0.6, zorder=3))
    ax.set_xlim(df.x.min() - 500, df.x.max() + 500)
    ax.set_ylim(df.y.min() - 500, df.y.max() + 500)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "a", "110 bloques en 5 pliegues")
    t = df[(df.hay_radiobase == 1) & en_k]
    centro = t.iloc[len(t) // 2]
    mitad = 2500
    ax.add_patch(Rectangle((centro.x - mitad, centro.y - mitad), 2 * mitad, 2 * mitad, fc="none", ec="black", lw=1.3, zorder=5))
    ax.legend(handles=[Patch(facecolor=PLIEGUE_COLOR[i], label=f"pliegue {i + 1}") for i in range(5)] +
                      [Line2D([], [], color="black", lw=1.3, label="zona de (b)")],
              loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=8, columnspacing=1.0)
    barra_escala(ax, 5000, "5 km", x=0.04, y=0.02)

    ax = fig.add_subplot(gs[1])
    estado = np.full(len(df), np.nan)
    entren = ~en_k & ~franja
    estado[entren & (clase == 1)] = 1
    estado[entren & (clase == 0)] = 2
    estado[entren & (clase == 2)] = 3
    estado[franja] = 4
    estado[en_k] = 5
    ax.imshow(np.ma.masked_invalid(raster(df, estado, x0, y1, ncol, nfil)), extent=[x0, x0 + ncol * 100, y1 - nfil * 100, y1],
              cmap=ListedColormap([POS, NEG, "#E6E6E6", "#8C8C8C", PRUEBA]), vmin=0.5, vmax=5.5, interpolation="nearest")
    s = torres(centro.x - mitad, centro.x + mitad, centro.y - mitad, centro.y + mitad)
    ax.scatter(s.geometry.x, s.geometry.y, s=45, marker="*", color="black", edgecolor="white", linewidth=0.5, zorder=6)
    ax.set_xlim(centro.x - mitad, centro.x + mitad)
    ax.set_ylim(centro.y - mitad, centro.y + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "b", "una ronda de validación")
    ax.legend(handles=[Patch(facecolor=PRUEBA, label="prueba"),
                       Patch(facecolor="#8C8C8C", label="franja de 500 m"),
                       Patch(facecolor=POS, label="positivo"),
                       Patch(facecolor=NEG, label="pseudo-ausencia"),
                       Patch(facecolor="#E6E6E6", ec=GRIS_CLARO, label="sin etiqueta"),
                       Line2D([], [], marker="*", color="w", markerfacecolor="black", markersize=9, label="radiobase LTE")],
              loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=3, fontsize=8.2, columnspacing=0.8, labelspacing=0.3)
    barra_escala(ax, 1000, "1 km", x=0.55, y=0.04)
    guardar(fig, "met_particion_pliegues.png")


def main():
    df = cargar_dataset()
    clase = etiquetado(df)
    azar_vs_bloques(df, clase)
    pliegues(df, clase)


if __name__ == "__main__":
    main()
