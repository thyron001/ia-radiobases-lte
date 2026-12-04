"""Figuras de la malla de 100 m, la submalla de 10 m y las variables de relieve (Sección 4.3).

Usa la celda 19179 del dataset (El Valle, centro parroquial); sus valores coinciden con el CSV.
Salidas: met_malla_submalla.png, met_pendiente_subpixel.png, met_tpi.png y met_prominencia.png
"""
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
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


C100, C30, C10 = "black", CNT, MORADO  # mismo color de cada malla en todos los paneles


def rejilla(ax, x_a, x_b, y_a, y_b, paso, origen_x, origen_y, **kw):
    """Líneas de una malla de lado ``paso`` alineada en (origen_x, origen_y), dentro de [x_a, x_b] × [y_a, y_b]."""
    for xv in np.arange(origen_x + np.ceil((x_a - origen_x) / paso) * paso, x_b + 1e-6, paso):
        ax.plot([xv, xv], [y_a, y_b], **kw)
    for yv in np.arange(origen_y + np.ceil((y_a - origen_y) / paso) * paso, y_b + 1e-6, paso):
        ax.plot([x_a, x_b], [yv, yv], **kw)


def malla_submalla(df, z, tr):
    fila = df.loc[df.id_celda == ID_CELDA].iloc[0]
    cx, cy = fila.x, fila.y
    x0, y1 = cx - 50, cy + 50
    res = tr.a
    s10 = a_celda(z, tr, x0, y1)

    # subpíxel de ejemplo (fila i, columna j) y sus cuatro centros de 30 m
    i, j = 2, 6
    xs, ys = x0 + 10 * j + 5, y1 - 10 * i - 5
    ca = int(np.floor((xs - tr.c) / res - 0.5))
    fa = int(np.floor((tr.f - ys) / res - 0.5))
    vec = []
    for df_ in (0, 1):
        for dc in (0, 1):
            xc = tr.c + (ca + dc + 0.5) * res
            yc = tr.f - (fa + df_ + 0.5) * res
            w = (1 - abs(xs - xc) / res) * (1 - abs(ys - yc) / res)
            vec.append((xc, yc, z[fa + df_, ca + dc], w))
    zs = sum(v[2] * v[3] for v in vec)
    print("subpíxel", zs, "rasterio", s10[i, j])

    fig = nueva_fig(6.5)
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1])
    
    # (a) malla de 100 m
    ax = fig.add_subplot(gs[0, 0])
    mitad = 450
    sub, ext = ventana_dem(z, tr, cx, cy, mitad + 60)
    ax.imshow(sombreado(sub, res), extent=ext, cmap="Greys", vmin=0, vmax=1.15, alpha=0.9, interpolation="bilinear")
    rejilla(ax, cx - mitad, cx + mitad, cy - mitad, cy + mitad, 100, x0, y1, color=C100, lw=0.45, zorder=3)
    ax.add_patch(Rectangle((x0, y1 - 100), 100, 100, fc=NARANJA, ec=C100, lw=1.6, alpha=0.85, zorder=4))
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    ax.annotate("celda de ejemplo", (cx, cy + 50), xytext=(cx - 150, cy + 330), fontsize=9.0, ha="center",
                fontweight="bold", arrowprops=dict(arrowstyle="-", color="black", lw=0.7), zorder=9,
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))
    barra_escala(ax, 300, "300 m", x=0.55, y=0.05)
    titulo(ax, "a", "malla de celdas de 100 m")

    # (b) píxeles de 30 m bajo la celda, con las tres mallas
    ax = fig.add_subplot(gs[0, 1])
    m = 80
    sub, ext = ventana_dem(z, tr, cx, cy, m + 30)
    vis, _ = ventana_dem(z, tr, cx, cy, m)
    norm = Normalize(np.floor(np.nanmin(vis)), np.ceil(np.nanmax(vis)))
    im = ax.imshow(sub, extent=ext, cmap="YlOrBr", norm=norm, interpolation="nearest")
    rejilla(ax, cx - m, cx + m, cy - m, cy + m, 10, x0, y1, color=C10, lw=0.35, alpha=0.55, zorder=3)
    rejilla(ax, cx - m, cx + m, cy - m, cy + m, res, tr.c, tr.f, color=C30, lw=1.3, zorder=4)
    rejilla(ax, cx - m, cx + m, cy - m, cy + m, 100, x0, y1, color=C100, lw=1.0, ls=(0, (4, 2)), zorder=5)
    ax.add_patch(Rectangle((x0, y1 - 100), 100, 100, fc="none", ec=C100, lw=2.0, zorder=6))
    ax.set_xlim(cx - m, cx + m)
    ax.set_ylim(cy - m, cy + m)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "b", "píxeles de 30 m del DEM")

    # (c) submalla de 10 m: píxeles de 30 m (bordes) y red que une sus centros
    ax = fig.add_subplot(gs[1, 0])
    ax.imshow(s10, extent=[x0, x0 + 100, y1 - 100, y1], cmap="YlOrBr", norm=norm, interpolation="nearest")
    rejilla(ax, x0, x0 + 100, y1 - 100, y1, 10, x0, y1, color=C10, lw=0.6, zorder=3)
    rejilla(ax, x0 - 15, x0 + 115, y1 - 115, y1 + 15, res, tr.c, tr.f, color=C30, lw=1.3, zorder=4)
    cxs = tr.c + (np.arange(int((x0 - 30 - tr.c) // res), int((x0 + 130 - tr.c) // res)) + 0.5) * res
    cys = tr.f - (np.arange(int((tr.f - y1 - 30) // res), int((tr.f - y1 + 130) // res)) + 0.5) * res
    gx, gy = np.meshgrid(cxs, cys)
    ax.plot(gx.ravel(), gy.ravel(), "o", ms=3.4, color=C30, mec="white", mew=0.5, zorder=5)
    ax.add_patch(Rectangle((x0, y1 - 100), 100, 100, fc="none", ec=C100, lw=2.0, zorder=6))
    ax.add_patch(Rectangle((xs - 5, ys - 5), 10, 10, fc="none", ec=C10, lw=2.2, zorder=7))
    for xc, yc, _, _ in vec:
        ax.plot([xs, xc], [ys, yc], color="black", lw=0.8, zorder=6)
    ax.plot(xs, ys, "o", ms=3, color="black", zorder=8)
    ax.set_xlim(x0 - 12, x0 + 112)
    ax.set_ylim(y1 - 112, y1 + 12)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "c", "submalla de 10 m")

    # (d) ejemplo: los cuatro píxeles de 30 m que rodean al subpíxel
    ax = fig.add_subplot(gs[1, 1])
    xa, ya = min(v[0] for v in vec), min(v[1] for v in vec)   # centro del píxel inferior izquierdo
    for xc, yc, zc, _ in vec:
        ax.add_patch(Rectangle((xc - xa - res / 2, yc - ya - res / 2), res, res, fc=plt.get_cmap("YlOrBr")(norm(zc)),
                               ec=C30, lw=1.4, zorder=1))
    px, py = xs - xa, ys - ya
    rejilla(ax, -15, res + 15, -15, res + 15, 10, x0 - xa, y1 - ya, color=C10, lw=0.5, alpha=0.45, zorder=2)
    ax.add_patch(Rectangle((0, 0), res, res, fc="none", ec=C30, lw=0.8, ls=(0, (2, 2)), zorder=3))
    ax.add_patch(Rectangle((px - 5, py - 5), 10, 10, fc="none", ec=C10, lw=2.0, zorder=4))
    rot = {0: "$z_1$", 1: "$z_2$", 2: "$z_3$", 3: "$z_4$"}
    for k, (xc, yc, _, _) in enumerate(vec):
        qx, qy = xc - xa, yc - ya
        ax.plot([px, qx], [py, qy], color="black", lw=0.8, zorder=4)
        ax.plot(qx, qy, "o", ms=6, color=C30, mec="white", mew=0.8, zorder=5)
        ax.text(qx + (-1.5 if qx < px else 1.5), qy + (-1.5 if qy < py else 1.5), rot[k], fontsize=10,
                ha="right" if qx < px else "left", va="top" if qy < py else "bottom", zorder=6,
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.6))
    ax.plot(px, py, "o", ms=3.5, color="black", zorder=6)
    ax.annotate("", (0, -6), (px, -6), arrowprops=dict(arrowstyle="<->", lw=0.8), zorder=6)
    ax.text(px / 2, -7, f"{px:.1f} m", fontsize=8.6, ha="center", va="top", zorder=6,
            bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.4))
    ax.annotate("", (-6, 0), (-6, py), arrowprops=dict(arrowstyle="<->", lw=0.8), zorder=6)
    ax.text(-7, py / 2, f"{py:.1f} m", fontsize=8.6, ha="right", va="center", rotation=90, zorder=6,
            bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.4))
    ax.plot([px, px], [-6, py], color="black", lw=0.5, ls=":", zorder=4)
    ax.plot([-6, px], [py, py], color="black", lw=0.5, ls=":", zorder=4)
    ax.set_xlim(-res / 2 - 1, res * 1.5 + 1)
    ax.set_ylim(-res / 2 - 1, res * 1.5 + 1)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "d", "ejemplo de un subpíxel")

    cb = fig.colorbar(im, ax=fig.axes[1], orientation="vertical", fraction=0.05, pad=0.03, aspect=25)
    cb.set_label("altitud (m)")
    cb.outline.set_linewidth(0.4)
    man = [Line2D([], [], color=C100, lw=1.6, label="celdas de 100 m"),
           Line2D([], [], color=C30, lw=1.3, label="píxeles de 30 m del DEM"),
           Line2D([], [], color=C30, lw=0.9, ls=(0, (3, 2)), marker="o", ms=3.5, mec="white",
                  label="centros de los píxeles de 30 m\ny líneas entre ellos"),
           Line2D([], [], color=C10, lw=1.2, label="subpíxeles de 10 m")]
    fig.legend(handles=man, loc="outside lower center", ncol=2, fontsize=8.6, frameon=False)
    guardar(fig, "met_malla_submalla.png")
    print("celda de ejemplo: media", round(np.nanmean(s10), 1), "máx", round(np.nanmax(s10), 1), "mín", round(np.nanmin(s10), 1))
    for k, v in enumerate(vec):
        print(f"z{k+1}: centro ({v[0]-xa:.3f}, {v[1]-ya:.3f}) z={v[2]:.3f} dx={abs(xs-v[0]):.3f} dy={abs(ys-v[1]):.3f} w={v[3]:.4f}")
    print("z subpíxel", zs, "suma pesos", sum(v[3] for v in vec))
    print("vecinos", [(round(v[0] - xa, 1), round(v[1] - ya, 1), round(v[2], 2), round(v[3], 4)) for v in vec], "sub", px, py)


def pendiente_subpixel(df, z, tr):
    """Cálculo de la pendiente, en el estilo del gráfico interactivo del análisis del dataset:
    (a) pendiente de los píxeles de 30 m por diferencias centrales; (b) interpolación a los subpíxeles de 10 m."""
    fila = df.loc[df.id_celda == ID_CELDA].iloc[0]
    cx, cy = fila.x, fila.y
    x0, y1 = cx - 50, cy + 50
    res = tr.a
    dy_, dx_ = np.gradient(z, res)
    pend = np.degrees(np.arctan(np.hypot(dx_, dy_)))
    s_pend = a_celda(pend, tr, x0, y1)

    i, j = 2, 6
    xs, ys = x0 + 10 * j + 5, y1 - 10 * i - 5
    ca = int(np.floor((xs - tr.c) / res - 0.5))
    fa = int(np.floor((tr.f - ys) / res - 0.5))
    vec = []
    for df_ in (0, 1):
        for dc in (0, 1):
            f, c = fa + df_, ca + dc
            xc, yc = tr.c + (c + 0.5) * res, tr.f - (f + 0.5) * res
            w = (1 - abs(xs - xc) / res) * (1 - abs(ys - yc) / res)
            vec.append(dict(f=f, c=c, x=xc, y=yc, w=w, p=pend[f, c],
                            N=z[f - 1, c], S=z[f + 1, c], E=z[f, c + 1], O=z[f, c - 1]))
    ps = sum(v["w"] * v["p"] for v in vec)
    print(f"pendiente subpíxel {ps:.4f} | rasterio {s_pend[i, j]:.4f}")
    for k, v in enumerate(vec, 1):
        gx, gy = (v["E"] - v["O"]) / (2 * res), (v["N"] - v["S"]) / (2 * res)
        print(f"p{k}: N {v['N']:.2f} S {v['S']:.2f} E {v['E']:.2f} O {v['O']:.2f} gx {gx:.4f} gy {gy:.4f} "
              f"g {np.hypot(gx, gy):.4f} pend {v['p']:.3f} w {v['w']:.4f}")

    # ventana de píxeles de 30 m que cubre la celda
    m = 70
    c_a, c_b = int((cx - m - tr.c) // res), int((cx + m - tr.c) // res) + 1
    f_a, f_b = int((tr.f - (cy + m)) // res), int((tr.f - (cy - m)) // res) + 1
    ext = [tr.c + c_a * res, tr.c + c_b * res, tr.f - f_b * res, tr.f - f_a * res]
    ventana = pend[f_a:f_b, c_a:c_b]
    norm = Normalize(np.floor(np.nanmin(s_pend)), np.ceil(np.nanmax(s_pend)))   # escala de la celda
    cmap = LinearSegmentedColormap.from_list("pend", plt.get_cmap("Purples")(np.linspace(0.08, 0.95, 256)))
    oscuro = lambda v: norm(v) > 0.5  # noqa: E731

    fig = nueva_fig(3.9)
    gs = fig.add_gridspec(1, 2)

    # (a) pendiente de cada píxel de 30 m
    ax = fig.add_subplot(gs[0])
    ax.imshow(ventana, extent=ext, cmap=cmap, norm=norm, interpolation="nearest")
    rejilla(ax, ext[0], ext[1], ext[2], ext[3], res, tr.c, tr.f, color=C30, lw=0.9, zorder=3)
    v1 = vec[0]
    vecinos = {(v1["f"] - 1, v1["c"]): ("N", v1["N"]), (v1["f"] + 1, v1["c"]): ("S", v1["S"]),
               (v1["f"], v1["c"] + 1): ("E", v1["E"]), (v1["f"], v1["c"] - 1): ("O", v1["O"])}
    for f in range(f_a, f_b):
        for c in range(c_a, c_b):
            xc, yc = tr.c + (c + 0.5) * res, tr.f - (f + 0.5) * res
            color = "white" if oscuro(pend[f, c]) else "#2B1640"
            fondo = dict(fc=cmap(norm(pend[f, c])), ec="none", pad=0.6)
            if (f, c) in vecinos:
                letra, alt = vecinos[(f, c)]
                ax.add_patch(Rectangle((xc - res / 2 + 1.2, yc - res / 2 + 1.2), res - 2.4, res - 2.4, fc="none",
                                       ec=NARANJA, lw=1.6, zorder=5))
                ax.text(xc, yc + 6, letra, fontsize=9, fontweight="bold", ha="center", va="center", color=color, zorder=6,
                        bbox=fondo)
                ax.text(xc, yc - 6, f"{alt:.1f} m", fontsize=6.6, ha="center", va="center", color=color, zorder=6,
                        bbox=fondo)
            elif (f, c) == (v1["f"], v1["c"]):
                ax.text(xc, yc + 7, "$p_1$", fontsize=9, ha="center", va="center", color=color, zorder=6, bbox=fondo)
                ax.text(xc, yc - 7, f"{pend[f, c]:.1f}°", fontsize=7.4, fontweight="bold", ha="center", va="center",
                        color=color, zorder=6, bbox=fondo)
            else:
                ax.text(xc, yc, f"{pend[f, c]:.1f}°", fontsize=7.4, ha="center", va="center", color=color, zorder=6)
    ax.add_patch(Rectangle((v1["x"] - res / 2, v1["y"] - res / 2), res, res, fc="none", ec=NARANJA, lw=2.8, zorder=6))
    ax.plot([v1["x"] - res, v1["x"] + res], [v1["y"]] * 2, color=NARANJA, lw=1.0, ls=(0, (3, 2)), zorder=5)
    ax.plot([v1["x"]] * 2, [v1["y"] - res, v1["y"] + res], color=NARANJA, lw=1.0, ls=(0, (3, 2)), zorder=5)
    ax.add_patch(Rectangle((x0, y1 - 100), 100, 100, fc="none", ec=C100, lw=2.0, zorder=7))
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "a", "pendiente de los píxeles de 30 m")

    # (b) interpolación a los subpíxeles de 10 m
    ax = fig.add_subplot(gs[1])
    im = ax.imshow(s_pend, extent=[x0, x0 + 100, y1 - 100, y1], cmap=cmap, norm=norm, interpolation="nearest")
    rejilla(ax, x0, x0 + 100, y1 - 100, y1, 10, x0, y1, color="white", lw=0.5, zorder=3)
    rejilla(ax, ext[0], ext[1], ext[2], ext[3], res, tr.c, tr.f, color=C30, lw=0.9, zorder=3)
    for k, v in enumerate(vec, 1):
        ax.plot([xs, v["x"]], [ys, v["y"]], color="black", lw=0.8 + 4.5 * v["w"], solid_capstyle="round", zorder=5)
        ax.plot(v["x"], v["y"], "o", ms=5.5, color=C30, mec="white", mew=0.8, zorder=6)
        arr = v["y"] > ys
        ax.text(v["x"], v["y"] + (3.5 if arr else -3.5), f"$p_{k}$\n{v['p']:.1f}°", fontsize=7.6, linespacing=1.1,
                ha="center", va="bottom" if arr else "top", zorder=7,
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5))
    ax.add_patch(Rectangle((xs - 5, ys - 5), 10, 10, fc="none", ec="black", lw=2.2, zorder=6))
    ax.add_patch(Rectangle((x0, y1 - 100), 100, 100, fc="none", ec=C100, lw=2.0, zorder=7))
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "b", "pendiente de los subpíxeles de 10 m")
    cb = fig.colorbar(im, ax=fig.axes, orientation="horizontal", fraction=0.05, pad=0.03, aspect=45, shrink=0.7,
                      extend="both")
    cb.set_label("pendiente (°)")
    cb.outline.set_linewidth(0.4)
    guardar(fig, "met_pendiente_subpixel.png")


def terreno_variables(df, z, tr):
    """Figura del TPI y de la posición en la ventana de 4020 m, en una fila: (a) ventanas sobre el relieve;
    (b) perfil oeste-este con el TPI; (c) perfil de 4020 m con la prominencia y la distancia bajo la cumbre."""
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
    prom, cumbre = float(fila.prominencia_2km_m), float(fila.bajo_cumbre_2km_m)
    print("pendiente", round(np.nanmean(s_pend), 2), round(np.nanmax(s_pend), 2), "| TPI", round(tpi_c[300], 2),
          round(tpi_c[1000], 2), "| prominencia", prom, "bajo cumbre", cumbre)
    col = int((cx - tr.c) // res)
    fil = int((tr.f - cy) // res)
    caja = dict(fc="white", ec="none", alpha=0.85, pad=0.8)

    def formato(ax, ylabel):
        """Mismo recuadro cuadrado, ejes y rótulos en todas las partes."""
        ax.set_aspect("auto")
        ax.set_box_aspect(1)
        ax.set_xlabel("oeste a este (m)")
        ax.set_ylabel(ylabel)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)

    def relieve(ax, mitad, ticks):
        sub, ext = ventana_dem(z, tr, cx, cy, mitad + 60)
        ext = (ext[0] - cx, ext[1] - cx, ext[2] - cy, ext[3] - cy)
        ax.imshow(sombreado(sub, res), extent=ext, cmap="Greys", vmin=0, vmax=1.15, alpha=0.95,
                  interpolation="bilinear")
        ax.plot(0, 0, "o", ms=4.5, color=NARANJA, mec="white", mew=0.6, zorder=7)
        ax.set_xlim(-mitad, mitad)
        ax.set_ylim(-mitad, mitad)
        ax.set_xticks(ticks)
        ax.set_yticks(ticks)
        formato(ax, "sur a norte (m)")

    def perfil_oe(ax, n):
        cols = np.arange(col - n, col + n + 1)
        xs = tr.c + (cols + 0.5) * res - cx
        p = z[fil, cols]
        return xs, p

    celda = Line2D([], [], marker="o", color="w", markerfacecolor=NARANJA, markersize=6, label="celda de ejemplo")

    # ---- Figura del TPI ----
    fig = nueva_fig(3.65)
    gs = fig.add_gridspec(1, 2)
    colores = {2010: MORADO, 630: CIAN}
    ax = fig.add_subplot(gs[0])
    relieve(ax, 1150, [-1000, 0, 1000])
    for lado, color in colores.items():
        ax.add_patch(Rectangle((-lado / 2, -lado / 2), lado, lado, fc="none", ec=color, lw=1.5, zorder=4))
    ax.axhline(0, color=GRIS_OSC, lw=0.8, ls=":", zorder=3)
    titulo(ax, "a", "ventanas de cálculo")

    ax = fig.add_subplot(gs[1])
    xs, perfil = perfil_oe(ax, 40)
    r1000, r300 = zc - tpi_c[1000], zc - tpi_c[300]
    base = perfil.min() - 20
    ax.fill_between(xs, perfil, base, color=GRIS_FONDO, zorder=1)
    ax.plot(xs, perfil, color=GRIS_OSC, lw=1.0, zorder=2)
    ax.hlines(r1000, -1005, 1005, color=MORADO, ls="--", lw=1.1, zorder=3)
    ax.hlines(r300, -315, 315, color=CIAN, ls="--", lw=1.1, zorder=3)
    ax.plot(0, zc, "o", ms=5.5, color=NARANJA, mec="white", mew=0.7, zorder=5)
    ax.text(-1180, perfil.max() + 12, f"TPI a 1000 m = −{abs(tpi_c[1000]):.1f} m", fontsize=7.6, color=MORADO,
            ha="left", va="top", zorder=6, bbox=caja)
    ax.text(0, r300 - 4, f"TPI a 300 m = +{tpi_c[300]:.1f} m", fontsize=7.6, color=CIAN, ha="center", va="top",
            zorder=6, bbox=caja)
    ax.set_xlim(-1250, 1250)
    ax.set_ylim(base, perfil.max() + 15)
    ax.set_xticks([-1000, 0, 1000])
    formato(ax, "altitud (m)")
    titulo(ax, "b", "perfil oeste a este y TPI")
    man = [Line2D([], [], color=c, lw=1.5, label=f"ventana de {l} m") for l, c in colores.items()]
    man += [Line2D([], [], color=c, ls="--", lw=1.1, label=f"altitud media de la ventana de {l} m")
            for l, c in colores.items()]
    man += [celda, Line2D([], [], color=GRIS_OSC, ls=":", lw=0.8, label="línea del perfil")]
    fig.legend(handles=man, loc="outside lower center", ncol=3, fontsize=8.0, frameon=False, columnspacing=1.4,
               handlelength=2.0)
    guardar(fig, "met_tpi.png")

    # ---- Figura de la prominencia y la distancia bajo la cumbre ----
    fig = nueva_fig(3.65)
    gs = fig.add_gridspec(1, 2)
    ax = fig.add_subplot(gs[0])
    relieve(ax, 2150, [-2000, 0, 2000])
    ax.add_patch(Rectangle((-2010, -2010), 4020, 4020, fc="none", ec=GRIS_OSC, lw=1.5, zorder=4))
    w = z[fil - 67:fil + 67, col - 67:col + 67]
    wx, wy = tr.c + (col - 67) * res, tr.f - (fil - 67) * res
    imin = np.unravel_index(np.nanargmin(w), w.shape)
    imax = np.unravel_index(np.nanargmax(w), w.shape)
    ax.plot(wx + (imax[1] + 0.5) * res - cx, wy - (imax[0] + 0.5) * res - cy, "^", ms=7, color=CLARO, mec="white",
            mew=0.7, zorder=6)
    ax.plot(wx + (imin[1] + 0.5) * res - cx, wy - (imin[0] + 0.5) * res - cy, "v", ms=7, color=CNT, mec="white",
            mew=0.7, zorder=6)
    ax.axhline(0, color=GRIS_OSC, lw=0.8, ls=":", zorder=3)
    titulo(ax, "a", "ventana de 4020 m")

    ax = fig.add_subplot(gs[1])
    zmin, zmax = zc - prom, zc + cumbre
    xs, perfil = perfil_oe(ax, 67)
    base = zmin - 20
    ax.fill_between(xs, perfil, base, color=GRIS_FONDO, zorder=1)
    ax.plot(xs, perfil, color=GRIS_OSC, lw=1.0, zorder=2)
    ax.hlines(zmax, -2010, 2010, color=CLARO, ls="--", lw=1.1, zorder=3)
    ax.hlines(zmin, -2010, 2010, color=CNT, ls="--", lw=1.1, zorder=3)
    ax.plot(0, zc, "o", ms=5.5, color=NARANJA, mec="white", mew=0.7, zorder=5)
    xa = 1300
    ax.hlines(zc, 0, xa, color=NARANJA, lw=0.6, ls=":", zorder=3)
    ax.annotate("", (xa, zmax), (xa, zc), arrowprops=dict(arrowstyle="<->", color=CLARO, lw=1.1), zorder=5)
    ax.text(xa - 80, (zmax + zc) / 2 + 20, f"bajo cumbre\n{cumbre:.1f} m", ha="right", va="center", fontsize=7.6,
            color=CLARO, fontweight="bold", linespacing=1.1, zorder=6, bbox=caja)
    ax.annotate("", (xa, zmin), (xa, zc), arrowprops=dict(arrowstyle="<->", color=CNT, lw=1.1), zorder=5)
    ax.text(xa - 80, (zmin + zc) / 2, f"prominencia\n{prom:.1f} m", ha="right", va="center", fontsize=7.6,
            color=CNT, fontweight="bold", linespacing=1.1, zorder=6, bbox=caja)
    ax.set_xlim(-2050, 2050)
    ax.set_ylim(base, zmax + 20)
    ax.set_xticks([-2000, 0, 2000])
    formato(ax, "altitud (m)")
    titulo(ax, "b", "perfil oeste a este")
    man = [Line2D([], [], color=GRIS_OSC, lw=1.5, label="ventana de 4020 m"), celda,
           Line2D([], [], marker="^", color=CLARO, ls="--", lw=1.1, markersize=6, label="punto más alto de la ventana"),
           Line2D([], [], marker="v", color=CNT, ls="--", lw=1.1, markersize=6, label="punto más bajo de la ventana"),
           Line2D([], [], color=GRIS_OSC, ls=":", lw=0.8, label="línea del perfil")]
    fig.legend(handles=man, loc="outside lower center", ncol=3, fontsize=8.0, frameon=False, columnspacing=1.4,
               handlelength=2.0)
    guardar(fig, "met_prominencia.png")


def main():
    df = cargar_dataset()
    z, tr = leer_dem()
    malla_submalla(df, z, tr)
    pendiente_subpixel(df, z, tr)
    terreno_variables(df, z, tr)


if __name__ == "__main__":
    main()
