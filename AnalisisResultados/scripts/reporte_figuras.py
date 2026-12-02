"""Figuras del reporte de la Comparación A y B (Radio Mobile frente a Python con ITM).

Lee los resultados de comparacion_A.py y comparacion_B.py y dibuja en reporte/figuras/.

Colores: los cuatro niveles de cobertura usan la misma rampa azul ordinal del reporte de Radio
Mobile ("sin cobertura" transparente sobre el relieve). Cada herramienta tiene un color fijo en todas
las figuras: Radio Mobile azul y Python (ITM) naranja (las dos primeras ranuras categóricas de la
paleta). Las diferencias ITM − RM usan una escala divergente azul–gris–rojo.

Uso (desde la raíz del repositorio, con un Python que tenga geopandas y matplotlib):
    python AnalisisResultados\\scripts\\reporte_figuras.py
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, LinearSegmentedColormap, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import (ANALISIS, ESCENARIOS, HERRAMIENTAS, NIVELES, PARROQUIAS, RADIOMOBILE, RES_A, RES_B, SESIONES,
                   calibracion, rsrp, unidades)

FIG = ANALISIS / "reporte" / "figuras"
ESTAB = ANALISIS / "resultados" / "estabilidad"
EXT = (-79.0359, -78.90073, -3.013505, -2.878522)  # mapa de Radio Mobile (oeste, este, sur, norte)

TINTA, TINTA2, TINTA3 = "#0b0b0b", "#52514e", "#8a8984"
REJILLA = "#ecebe7"
COLOR_NIVEL = {"alta": "#104281", "media": "#3987e5", "baja": "#86b6ef"}
ETIQUETA_NIVEL = {"alta": "Alta (≥ −100 dBm)", "media": "Media (−120 a −100)",
                  "baja": "Baja (−140 a −120)", "sin": "Sin cobertura (< −140)"}
COLOR_H = {"rm": "#2a78d6", "itm": "#eb6834"}
NOMBRE_H = HERRAMIENTAS
COLOR_ESC = {"A": "#52514e", "S2": "#eb6834", "S3": "#1baf7a", "S4": "#6250d6"}
NOMBRE_ESC = {k: v["nombre"] for k, v in ESCENARIOS.items()}
COLOR_ACUERDO = {"ambas": "#1baf7a", "solo_rm": COLOR_H["rm"], "solo_itm": COLOR_H["itm"]}
DIVERGENTE = LinearSegmentedColormap.from_list("div", ["#184f95", "#6da7ec", "#f0efec", "#ef8f8e", "#b42d2c"])
SECUENCIAL = LinearSegmentedColormap.from_list("seq", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
DESPLAZA = {"R24973": (-38, 6), "R24987": (7, -11), "R22463": (-40, 4), "R23237": (7, -11)}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": TINTA, "axes.labelcolor": TINTA2,
    "axes.edgecolor": TINTA3, "xtick.color": TINTA2, "ytick.color": TINTA2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
    "axes.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight",
})


# ---------------------------------------------------------------- datos
def cargar():
    p = gpd.read_file(RES_A / "puntos_A.gpkg")
    cal = calibracion()
    # Grilla regular de n × n: Radio Mobile redondea las coordenadas a 5 decimales, así que el
    # índice de fila y columna se obtiene por posición y no por valores únicos.
    n = int(round(np.sqrt(len(p))))
    la0, la1, lo0, lo1 = p.lat.max(), p.lat.min(), p.lon.min(), p.lon.max()
    fila = np.clip(np.round((la0 - p.lat.values) / ((la0 - la1) / (n - 1))).astype(int), 0, n - 1)
    col = np.clip(np.round((p.lon.values - lo0) / ((lo1 - lo0) / (n - 1))).astype(int), 0, n - 1)
    assert len(set(zip(fila, col))) == len(p), "la grilla no es regular"
    dl, do = (la0 - la1) / (n - 1) / 2, (lo1 - lo0) / (n - 1) / 2
    caja = (lo0 - do, lo1 + do, la1 - dl, la0 + dl)

    def m(v):
        z = np.full((n, n), np.nan)
        z[fila, col] = v
        return z

    r = {(h, e): m(rsrp(h, e, p) - cal[h]) for h in HERRAMIENTAS for e in ESCENARIOS}
    cruda = {h: m(p[f"rsrp_{h}"].values) for h in HERRAMIENTAS}
    valle = gpd.read_file(PARROQUIAS)
    valle = valle[valle.parroquia == "El Valle"].to_crs(4326)
    sitios = {e: unidades(e).drop_duplicates("sitio") for e in ESCENARIOS}
    for e in SESIONES:
        sitios[e] = sitios[e][sitios[e].origen != "claro"]
    acuerdo = {}
    for s in SESIONES:
        b = gpd.read_file(RES_B / "puntos_B.gpkg", layer=s)
        idx = pd.MultiIndex.from_arrays([b.lat.round(5), b.lon.round(5)])
        cat = pd.Series(b.acuerdo_sube.values, index=idx).reindex(
            pd.MultiIndex.from_arrays([p.lat.round(5), p.lon.round(5)]))
        acuerdo[s] = m(cat.map({"ambas": 0, "solo_rm": 1, "solo_itm": 2, "ninguna": 3}).values)
    return dict(p=p, cal=cal, r=r, cruda=cruda, caja=caja, valle=valle, sitios=sitios, m=m,
                dentro=m(p.el_valle.astype(float).values) == 1,
                servida=m(p.zona_servida.astype(float).values) == 1,
                declarado=m(p.declarado.map({n: k for k, n in enumerate(NIVELES)}).values),
                acuerdo=acuerdo)


def relieve():
    """Sombreado del relieve a partir de las teselas .hgt de Radio Mobile."""
    def tesela(lat, lon):
        return np.memmap(RADIOMOBILE / "dem" / f"S{abs(lat):02d}W{abs(lon):03d}.hgt", dtype=">i2", mode="r",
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


CMAP_NIVEL = ListedColormap([COLOR_NIVEL["alta"], COLOR_NIVEL["media"], COLOR_NIVEL["baja"], (0, 0, 0, 0)])


# ---------------------------------------------------------------- piezas de mapa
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


def servida(ax, d):
    ax.contour(np.flipud(d["servida"].astype(float)), levels=[0.5], extent=d["caja"], origin="lower",
               colors=[TINTA2], linewidths=0.9, linestyles="--", zorder=4)


def torres(ax, d, sesion=None, etiquetas=False, color_estrella=None):
    a = d["sitios"]["A"]
    ax.scatter(a.lon, a.lat, marker="^", s=50, c=TINTA, edgecolor="white", linewidth=1.2, zorder=7)
    if sesion:
        s = d["sitios"][sesion]
        ax.scatter(s.lon, s.lat, marker="*", s=140, c=color_estrella or COLOR_ESC[sesion], edgecolor="white",
                   linewidth=1.0, zorder=7)
        if etiquetas:
            for r in s.itertuples():
                ax.annotate(r.sitio.lstrip("R"), (r.lon, r.lat), xytext=DESPLAZA.get(r.sitio, (6, -9)),
                            textcoords="offset points", fontsize=7, color=TINTA, zorder=8,
                            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))


def leyenda_niveles(fig, y=0.0, extra=(), ncol=4):
    h = [Patch(fc=COLOR_NIVEL[n], ec="none", label=ETIQUETA_NIVEL[n]) for n in ("alta", "media", "baja")]
    h.append(Patch(fc="white", ec=TINTA3, label=ETIQUETA_NIVEL["sin"] + " (relieve)"))
    h.append(Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"))
    h.append(Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Torre de Claro (700 MHz)"))
    h += list(extra)
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, y), ncol=ncol, frameon=False, fontsize=8,
               handlelength=1.4, columnspacing=1.4)


def titulo(ax, t):
    ax.set_title(t, fontsize=9.5, loc="left", color=TINTA)


# ---------------------------------------------------------------- figuras
def fig_flujo():
    """Esquema del procedimiento: dos herramientas, mismas entradas, misma calibración."""
    fig, ax = plt.subplots(figsize=(9.8, 3.5))
    ax.set_xlim(0, 114)
    ax.set_ylim(0, 40)
    ax.axis("off")

    def bloque(x, y, w, h, texto, borde=TINTA3, fondo="#f3f2ee", negrita=False):
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=fondo, ec=borde, lw=1.2, zorder=2))
        ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=7.6, zorder=3,
                fontweight="bold" if negrita else "normal", color=TINTA, linespacing=1.35)

    def flecha(x0, y0, x1, y1):
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=TINTA2, lw=1.0), zorder=1)

    bloque(1, 13, 23, 14, "Entradas comunes\nsectores (unidades_*.csv)\nrelieve .hgt\nparámetros del .net\ngrilla de 100 × 100")
    bloque(31, 25, 24, 11, "Radio Mobile\nLongley-Rice (ITM 1.2.2)\ncobertura cartesiana", borde=COLOR_H["rm"])
    bloque(31, 4, 24, 11, "Python\nITM de NTIA (itm.dll)\nla mejor de\n6 configuraciones", borde=COLOR_H["itm"])
    bloque(62, 14, 21, 12, "Calibración igual\npérdida fija 0–100 dB\nmáx. kappa en la\nzona servida")
    bloque(90, 25, 23, 11, "Comparación A\ndeclarado vs RM vs ITM\n(Escenario A)", negrita=False)
    bloque(90, 4, 23, 11, "Comparación B\nmejora B − A de cada\nherramienta y RM vs ITM")
    flecha(24, 20, 31, 30)
    flecha(24, 20, 31, 9.5)
    flecha(55, 30.5, 62, 22)
    flecha(55, 9.5, 62, 18)
    flecha(83, 22, 90, 30)
    flecha(83, 18, 90, 9.5)
    ax.text(72.5, 34, "Cobertura declarada\npor Claro", ha="center", fontsize=7.4, color=TINTA2)
    flecha(72.5, 33, 72.5, 26.3)
    fig.savefig(FIG / "fig01_procedimiento.png")
    plt.close(fig)


def fig_zona(d, sombra):
    fig, ax = plt.subplots(figsize=(7.2, 6.2))
    base(ax, d, sombra, zoom=False)
    servida(ax, d)
    torres(ax, d)
    for r in d["sitios"]["A"].itertuples():
        ax.annotate(r.sitio, (r.lon, r.lat), xytext=(5, 3), textcoords="offset points", fontsize=7, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    for k in SESIONES:
        s = d["sitios"][k]
        dx = np.where(s.sitio.eq("R24973"), {"S3": -0.0006, "S4": 0.0006}.get(k, 0), 0)
        ax.scatter(s.lon + dx, s.lat, marker="*", s=170, c=COLOR_ESC[k], edgecolor="white", linewidth=1.0, zorder=7)
    vistos = set()
    for k in SESIONES:
        for r in d["sitios"][k].itertuples():
            if r.sitio not in vistos:
                vistos.add(r.sitio)
                ax.annotate(r.sitio.lstrip("R"), (r.lon, r.lat), xytext=DESPLAZA.get(r.sitio, (7, -10)),
                            textcoords="offset points", fontsize=7.5, zorder=8,
                            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.add_patch(plt.Rectangle((d["caja"][0], d["caja"][2]), d["caja"][1] - d["caja"][0], d["caja"][3] - d["caja"][2],
                               fill=False, ec=TINTA3, lw=0.8, ls=":", zorder=3))
    h = [Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"),
         Line2D([], [], color=TINTA2, lw=1.0, ls="--", label="Zona servida por S1394 y S2680"),
         Line2D([], [], color=TINTA3, lw=0.8, ls=":", label="Grilla común (100 × 100 puntos)"),
         Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Torre de Claro (700 MHz)")]
    h += [Line2D([], [], marker="*", ls="", mfc=COLOR_ESC[k], mec="white", ms=12,
                 label=f"Recomendado, {NOMBRE_ESC[k].replace('B ', '')}") for k in SESIONES]
    ax.legend(handles=h, loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92, edgecolor="#d6d5d0")
    km = 2 / (111.32 * np.cos(np.radians(2.95)))
    x0, y0 = EXT[1] - 0.004 - km, EXT[2] + 0.004
    ax.plot([x0, x0 + km], [y0, y0], color=TINTA, lw=2.5, solid_capstyle="butt", zorder=9)
    ax.text(x0 + km / 2, y0 + 0.0015, "2 km", ha="center", fontsize=7.5, zorder=9)
    fig.savefig(FIG / "fig02_zona.png")
    plt.close(fig)


def fig_rsrp_cruda(d, sombra):
    """RSRP sin calibrar de las dos herramientas y su diferencia, en todo el mapa."""
    fig, axs = plt.subplots(1, 3, figsize=(10.8, 4.1))
    for ax, h in zip(axs[:2], HERRAMIENTAS):
        base(ax, d, sombra, zoom=False)
        im = ax.imshow(d["cruda"][h], extent=d["caja"], cmap=SECUENCIAL, vmin=-150, vmax=-50,
                       interpolation="nearest", alpha=0.9, zorder=2)
        torres(ax, d)
        titulo(ax, f"{NOMBRE_H[h]}, sin calibrar")
    c1 = fig.colorbar(im, ax=axs[:2], orientation="horizontal", fraction=0.05, pad=0.04, aspect=40)
    c1.set_label("RSRP sin calibrar (dBm)", fontsize=8)
    ax = axs[2]
    base(ax, d, sombra, zoom=False)
    dif = d["cruda"]["itm"] - d["cruda"]["rm"]
    im2 = ax.imshow(dif, extent=d["caja"], cmap=DIVERGENTE, vmin=-15, vmax=15, interpolation="nearest",
                    alpha=0.95, zorder=2)
    torres(ax, d)
    titulo(ax, "Diferencia ITM − Radio Mobile")
    c2 = fig.colorbar(im2, ax=axs[2], orientation="horizontal", fraction=0.05, pad=0.04, aspect=20, extend="both")
    c2.set_label("dB (azul: ITM da menos señal)", fontsize=8)
    fig.savefig(FIG / "fig03_rsrp_sin_calibrar.png")
    plt.close(fig)


def fig_dispersion(d):
    p = d["p"]
    fig, axs = plt.subplots(1, 2, figsize=(9.2, 3.8), gridspec_kw=dict(width_ratios=[1, 1.15]))
    ax = axs[0]
    hb = ax.hexbin(p.rsrp_rm, p.rsrp_itm, gridsize=55, cmap=SECUENCIAL, mincnt=1, bins="log",
                   extent=(-170, -40, -170, -40), linewidths=0.2, edgecolors="white")
    ax.plot([-170, -40], [-170, -40], color=TINTA2, lw=1, ls="--")
    ax.text(-52, -47, "1:1", fontsize=7.5, color=TINTA2, ha="right")
    ax.set_xlim(-170, -40)
    ax.set_ylim(-170, -40)
    ax.set_aspect("equal")
    ax.set_xlabel("Radio Mobile, RSRP sin calibrar (dBm)")
    ax.set_ylabel("Python (ITM), RSRP sin calibrar (dBm)")
    cb = fig.colorbar(hb, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("Puntos por hexágono", fontsize=7.5, labelpad=2)
    ax = axs[1]
    a = pd.read_csv(RES_A / "acuerdo_herramientas.csv").set_index("zona")
    bins = np.arange(-30, 30.5, 1)
    for zona, color, nombre in (("el_valle", COLOR_H["rm"], "El Valle"), ("zona_servida", COLOR_H["itm"], "Zona servida")):
        z = p[p[zona]]
        ax.hist(np.clip(z.rsrp_itm - z.rsrp_rm, -30, 30), bins=bins, density=True, histtype="step", lw=2,
                color=color, label=f"{nombre} (mediana {a.loc[zona, 'sesgo_mediano_db']:+.1f} dB)".replace("-", "−"))
    ax.axvline(0, color=TINTA3, lw=1, ls=":")
    ax.set_xlabel("Diferencia ITM − Radio Mobile (dB)")
    ax.set_ylabel("Densidad")
    ax.legend(frameon=False, fontsize=7.8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1)
    ax.grid(axis="y", color=REJILLA, lw=0.8)
    ax.set_axisbelow(True)
    fig.subplots_adjust(wspace=0.5)
    fig.savefig(FIG / "fig04_dispersion.png")
    plt.close(fig)


def fig_calibracion(d):
    t = pd.read_csv(RES_A / "desplazamiento.csv")
    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    for h in HERRAMIENTAS:
        for zona, ls, nombre in (("zona_servida", "-", "zona servida"), ("control", (0, (4, 2)), "control")):
            s = t[(t.herramienta == h) & (t.zona == zona)]
            ax.plot(s.perdida_extra_db, s.kappa_nivel, color=COLOR_H[h], lw=2, ls=ls)
        k = t[(t.herramienta == h) & (t.zona == "zona_servida") & (t.perdida_extra_db == d["cal"][h])].kappa_nivel.iloc[0]
        ax.scatter([d["cal"][h]], [k], s=40, color=COLOR_H[h], edgecolor="white", linewidth=1.5, zorder=5)
        ax.annotate(f"{NOMBRE_H[h]}: {d['cal'][h]:g} dB · κ {k:.2f}", (d["cal"][h], k),
                    xytext=(-60, 20) if h == "rm" else (-120, -2), textcoords="offset points",
                    ha="right",
                    fontsize=7.8, color=TINTA,
                    arrowprops=dict(arrowstyle="-", color=TINTA3, lw=0.8))
    ax.set_xlabel("Pérdida fija restada a la RSRP simulada (dB)")
    ax.set_ylabel("Kappa de nivel frente a lo declarado")
    ax.set_xlim(0, 70)
    ax.set_ylim(-0.1, 0.5)
    ax.grid(axis="y", color=REJILLA, lw=0.8)
    ax.set_axisbelow(True)
    h = [Line2D([], [], color=COLOR_H[k], lw=2, label=NOMBRE_H[k]) for k in HERRAMIENTAS]
    h += [Line2D([], [], color=TINTA2, lw=2, label="Zona servida (ajuste)"),
          Line2D([], [], color=TINTA2, lw=2, ls=(0, (4, 2)), label="Control (El Valle fuera de la zona servida)")]
    ax.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=7.5)
    fig.savefig(FIG / "fig05_calibracion.png")
    plt.close(fig)


def fig_validacion(d, sombra):
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 4.3))
    paneles = [("Declarado por Claro", d["declarado"])] + \
        [(f"{NOMBRE_H[h]}, calibrado (− {d['cal'][h]:g} dB)", clase(d["r"][h, "A"])) for h in HERRAMIENTAS]
    for ax, (t, c) in zip(axs, paneles):
        base(ax, d, sombra)
        capa(ax, d, c, cmap=CMAP_NIVEL, vmin=-0.5, vmax=3.5, alpha=0.92)
        servida(ax, d)
        torres(ax, d)
        titulo(ax, t)
    leyenda_niveles(fig, y=-0.08, extra=[Line2D([], [], color=TINTA2, lw=0.9, ls="--", label="Zona servida")])
    fig.subplots_adjust(wspace=0.04)
    fig.savefig(FIG / "fig06_validacion.png")
    plt.close(fig)


def fig_matrices():
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.4))
    pares = [("declarado_vs_rm_zona_servida_calibrado.csv", "Declarado → Radio Mobile", "Declarado", "Radio Mobile"),
             ("declarado_vs_itm_zona_servida_calibrado.csv", "Declarado → Python (ITM)", "Declarado", "Python (ITM)"),
             ("rm_vs_itm_zona_servida_calibrado.csv", "Radio Mobile → Python (ITM)", "Radio Mobile", "Python (ITM)")]
    for ax, (arch, t, fy, fx) in zip(axs, pares):
        m = pd.read_csv(RES_A / "matrices" / arch, index_col=0).values
        ax.imshow(m, cmap=SECUENCIAL, vmin=0, vmax=max(40, m.max()))
        for i in range(4):
            for j in range(4):
                ax.text(j, i, f"{m[i, j]:.1f}", ha="center", va="center", fontsize=8,
                        color="white" if m[i, j] > 22 else TINTA)
        ax.set_xticks(range(4), [n.capitalize() for n in NIVELES], fontsize=7.5)
        ax.set_yticks(range(4), [n.capitalize() for n in NIVELES], fontsize=7.5)
        ax.set_xlabel(fx, fontsize=8)
        ax.set_ylabel(fy, fontsize=8)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        diag = np.trace(m)
        titulo(ax, f"{t}\n{diag:.1f} % en la diagonal")
    fig.subplots_adjust(wspace=0.45)
    fig.savefig(FIG / "fig07_matrices.png")
    plt.close(fig)


def fig_escenarios(d, sombra):
    fig, axs = plt.subplots(2, 4, figsize=(11.6, 6.6))
    for fila, h in zip(axs, HERRAMIENTAS):
        for ax, e in zip(fila, ESCENARIOS):
            base(ax, d, sombra)
            c = clase(d["r"][h, e])
            capa(ax, d, c, cmap=CMAP_NIVEL, vmin=-0.5, vmax=3.5, alpha=0.92)
            torres(ax, d, None if e == "A" else e)
            cub = np.nanmean(c[d["dentro"]] < 3) * 100
            titulo(ax, f"{NOMBRE_ESC[e]} · {cub:.0f} % cubierto")
        fila[0].set_ylabel(NOMBRE_H[h], fontsize=10, color=COLOR_H[h], fontweight="bold")
    extra = [Line2D([], [], marker="*", ls="", mfc=COLOR_ESC[k], mec="white", ms=12,
                    label=f"Recomendado, {NOMBRE_ESC[k].replace('B ', '')}") for k in SESIONES]
    leyenda_niveles(fig, y=0.0, extra=extra, ncol=5)
    fig.subplots_adjust(wspace=0.03, hspace=0.12)
    fig.savefig(FIG / "fig08_escenarios.png")
    plt.close(fig)


def fig_niveles():
    t = pd.read_csv(RES_B / "niveles.csv")
    colores = [COLOR_NIVEL["alta"], COLOR_NIVEL["media"], COLOR_NIVEL["baja"], "#e4e3de"]
    filas, etiquetas = [], []
    for e in ESCENARIOS:
        for h in HERRAMIENTAS:
            s = t[(t.herramienta == h) & (t.escenario == e)].set_index("nivel").pct.reindex(NIVELES)
            filas.append(s.values)
            etiquetas.append(f"{NOMBRE_ESC[e]} · {'RM' if h == 'rm' else 'ITM'}")
    v = np.array(filas)
    y = []
    pos = 0
    for k in range(len(v)):
        y.append(pos)
        pos += 1 if k % 2 == 0 else 1.6
    y = -np.array(y)
    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    izq = np.zeros(len(v))
    for i, (n, col) in enumerate(zip(NIVELES, colores)):
        ax.barh(y, v[:, i], left=izq, color=col, height=0.82, edgecolor="white", linewidth=2)
        for j in range(len(v)):
            if v[j, i] >= 5:
                ax.text(izq[j] + v[j, i] / 2, y[j], f"{v[j, i]:.0f}", ha="center", va="center", fontsize=7.5,
                        color="white" if i < 2 else TINTA)
        izq += v[:, i]
    ax.set_yticks(y, etiquetas, fontsize=8)
    ax.set_xlim(0, 100)
    ax.set_xlabel("% del área de El Valle")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(handles=[Patch(fc=c, label=ETIQUETA_NIVEL[n]) for n, c in zip(NIVELES, colores)],
              loc="lower center", bbox_to_anchor=(0.42, 1.0), ncol=4, frameon=False, fontsize=7.5)
    fig.savefig(FIG / "fig09_niveles.png")
    plt.close(fig)


def fig_ganancia():
    r = pd.read_csv(RES_B / "resumen.csv")
    metricas = [("cubierto_B_pct", "Con cobertura en B (% de El Valle)", "{:.1f}"),
                ("sube_de_nivel_km2", "Área que sube de nivel (km²)", "{:.1f}"),
                ("sube_de_nivel_km2_por_sitio", "Por sitio nuevo (km²)", "{:.1f}")]
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 2.9))
    x = np.arange(len(SESIONES))
    w = 0.36
    for ax, (col, t, fmt) in zip(axs, metricas):
        for k, h in enumerate(HERRAMIENTAS):
            v = r[r.herramienta == h].set_index("sesion")[col].reindex(SESIONES).values
            xs = x + (k - 0.5) * (w + 0.03)
            ax.bar(xs, v, width=w, color=COLOR_H[h], label=NOMBRE_H[h])
            for xi, vi in zip(xs, v):
                ax.text(xi, vi * 1.01 + 0.1, fmt.format(vi), ha="center", va="bottom", fontsize=7.2, color=TINTA)
        ax.set_ylim(0, r[col].max() * 1.15)
        ax.set_xticks(x, [NOMBRE_ESC[s] for s in SESIONES], fontsize=7.8)
        titulo(ax, t)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
    fig.legend(handles=[Patch(fc=COLOR_H[h], label=NOMBRE_H[h]) for h in HERRAMIENTAS], loc="lower center",
               bbox_to_anchor=(0.5, -0.08), ncol=2, frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.12)
    fig.savefig(FIG / "fig10_ganancia.png")
    plt.close(fig)


def fig_acuerdo_mejora(d, sombra):
    a = pd.read_csv(RES_B / "acuerdo_mejora.csv").set_index("sesion")
    cmap = ListedColormap([COLOR_ACUERDO["ambas"], COLOR_ACUERDO["solo_rm"], COLOR_ACUERDO["solo_itm"], (0, 0, 0, 0)])
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 4.3))
    for ax, s in zip(axs, SESIONES):
        base(ax, d, sombra)
        z = d["acuerdo"][s].copy()
        capa(ax, d, z, cmap=cmap, vmin=-0.5, vmax=3.5, alpha=0.9)
        torres(ax, d, s, etiquetas=True, color_estrella=TINTA2)
        titulo(ax, f"{NOMBRE_ESC[s]} · κ {a.loc[s, 'kappa_sube']:.2f}")
    h = [Patch(fc=COLOR_ACUERDO["ambas"], label="Sube de nivel en las dos"),
         Patch(fc=COLOR_ACUERDO["solo_rm"], label="Sube solo en Radio Mobile"),
         Patch(fc=COLOR_ACUERDO["solo_itm"], label="Sube solo en Python (ITM)"),
         Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"),
         Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Torre de Claro"),
         Line2D([], [], marker="*", ls="", mfc=TINTA2, mec="white", ms=12, label="Sitio recomendado")]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=3, frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.04)
    fig.savefig(FIG / "fig11_acuerdo_mejora.png")
    plt.close(fig)


def fig_cdf(d):
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.4), sharey=True)
    for ax, h in zip(axs, HERRAMIENTAS):
        for e in ESCENARIOS:
            v = np.sort(d["r"][h, e][d["dentro"]])
            v = v[~np.isnan(v)]
            ax.plot(v, (1 - np.arange(len(v)) / len(v)) * 100, color=COLOR_ESC[e], lw=2,
                    ls="-" if e != "A" else (0, (4, 2)), label=NOMBRE_ESC[e])
        for u in (-100, -120, -140):
            ax.axvline(u, color="#d6d5d0", lw=1, zorder=0)
            ax.text(u + 1, 101, f"{u}".replace("-", "−"), fontsize=7, color=TINTA3, va="bottom")
        ax.set_xlim(-175, -60)
        ax.set_ylim(0, 107)
        ax.set_xlabel("RSRP calibrada (dBm)")
        ax.grid(axis="y", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        titulo(ax, NOMBRE_H[h])
    axs[0].set_ylabel("% de El Valle con RSRP ≥ x")
    axs[1].legend(loc="lower left", frameon=False, fontsize=7.8)
    fig.subplots_adjust(wspace=0.08)
    fig.savefig(FIG / "fig12_rsrp.png")
    plt.close(fig)


def fig_orden_perdida(d):
    """Área que sube de nivel por sesión según la pérdida restada (resultados/estabilidad/)."""
    t = pd.read_csv(ESTAB / "orden_por_perdida.csv")
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.2), sharey=True)
    for ax, h in zip(axs, HERRAMIENTAS):
        s = t[t.herramienta == h]
        for e in SESIONES:
            ax.plot(s.perdida_db, s[f"sube_{e}_km2"], color=COLOR_ESC[e], lw=2, label=NOMBRE_ESC[e])
        ax.axvline(d["cal"][h], color=TINTA3, lw=1, ls=":")
        ax.text(d["cal"][h] + 0.8, 0.4, f"calibrada: {d['cal'][h]:g} dB",
                fontsize=7.2, color=TINTA2)
        ax.set_xlim(0, 100)
        ax.set_xlabel("Pérdida fija restada (dB)")
        ax.grid(axis="y", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        titulo(ax, NOMBRE_H[h])
    axs[0].set_ylabel("Área de El Valle que sube de nivel (km²)")
    axs[0].set_ylim(0, None)
    axs[1].legend(loc="lower left", frameon=False, fontsize=7.8)
    fig.subplots_adjust(wspace=0.08)
    fig.savefig(FIG / "fig13_orden_perdida.png")
    plt.close(fig)


COLOR_MAPA = {"rm": COLOR_H["rm"], "itm": COLOR_H["itm"], "itm_ajustada": TINTA3}
NOMBRE_MAPA = {"rm": "Radio Mobile", "itm": "Python (ITM), elegida", "itm_ajustada": "Python (ITM), ajustada a RM"}
NOMBRE_METRICA = {"coincidencia_nivel_pct": "Coincidencia\nde nivel (%)", "kappa_nivel": "Kappa de nivel",
                  "kappa_ponderado": "Kappa ponderado", "coincidencia_cobertura_pct": "Coincidencia\nde cobertura (%)",
                  "spearman": "Spearman"}


def etiqueta_tramo(x):
    return {"(-1.0, 0.1]": "≤ 0,1", "(0.35, 1.0]": "> 0,35"}.get(
        x, x.strip("(]").replace(", ", "–").replace(".", ","))


def fig_intervalos():
    """Métricas con intervalo del 95 % (validación cruzada en la zona servida) y diferencias con RM."""
    i = pd.read_csv(RES_A / "intervalos.csv").query("zona == 'zona_servida_cv'")
    d = pd.read_csv(RES_A / "diferencias.csv").query("zona == 'zona_servida_cv' and bloque_m == 1000")
    fig, axs = plt.subplots(2, 5, figsize=(11.4, 4.6), gridspec_kw=dict(height_ratios=[1.25, 1]))
    mapas = ["rm", "itm", "itm_ajustada"]
    for k, (met, nombre) in enumerate(NOMBRE_METRICA.items()):
        ax = axs[0, k]
        for y, m in enumerate(mapas):
            f = i[(i.mapa == m) & (i.metrica == met)].iloc[0]
            ax.plot([f.ic_inf, f.ic_sup], [-y, -y], color=COLOR_MAPA[m], lw=2.2, solid_capstyle="round")
            ax.scatter([f.valor], [-y], s=42, color=COLOR_MAPA[m], edgecolor="white", linewidth=1.5, zorder=3)
            ax.text(f.valor, -y + 0.28, f"{f.valor:.2f}" if f.valor < 2 else f"{f.valor:.1f}", ha="center",
                    fontsize=7, color=TINTA)
        ax.set_ylim(-2.6, 0.6)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelsize=7)
        titulo(ax, nombre)
        ax = axs[1, k]
        for y, comp in enumerate(["itm − rm", "itm_ajustada − rm"]):
            f = d[(d.comparacion == comp) & (d.metrica == met)].iloc[0]
            c = COLOR_MAPA["itm" if y == 0 else "itm_ajustada"]
            ax.plot([f.ic_inf, f.ic_sup], [-y, -y], color=c, lw=2.2, solid_capstyle="round")
            ax.scatter([f.diferencia], [-y], s=42, color=c, edgecolor="white", linewidth=1.5, zorder=3)
        ax.axvline(0, color=TINTA, lw=1)
        ax.set_ylim(-1.6, 0.6)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelsize=7)
        lim = max(abs(d[d.metrica == met][["ic_inf", "ic_sup"]].values).max() * 1.15, 1e-3)
        ax.set_xlim(-lim, lim)
    axs[0, 0].set_ylabel("Valor e\nintervalo 95 %", fontsize=8)
    axs[1, 0].set_ylabel("Diferencia con\nRadio Mobile", fontsize=8)
    h = [Line2D([], [], color=COLOR_MAPA[m], lw=2.2, marker="o", mec="white", label=NOMBRE_MAPA[m]) for m in mapas]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, -0.04), ncol=3, frameon=False, fontsize=8)
    fig.text(0.5, 0.455, "Fila inferior: a la derecha del 0 favorece a Python; si la barra cruza el 0, "
             "no hay diferencia demostrable", ha="center", fontsize=7.5, color=TINTA2)
    fig.subplots_adjust(wspace=0.12, hspace=0.62)
    fig.savefig(FIG / "fig14_intervalos.png")
    plt.close(fig)


def fig_estabilidad():
    """Área que sube de nivel por sesión frente al kappa del mapa A, y su dispersión por tramo."""
    t = pd.read_csv(ESTAB / "mapas.csv")
    tr = pd.read_csv(ESTAB / "tramos.csv")
    fig = plt.figure(figsize=(10.4, 4.6))
    g = fig.add_gridspec(2, 2, width_ratios=[1.7, 1], wspace=0.25, hspace=0.6)
    ax = fig.add_subplot(g[:, 0])
    deg = t[t.error_db > 0]
    sin_error = t[t.error_db == 0]
    for s in SESIONES:
        ax.scatter(deg.kappa_nivel_cv, deg[f"sube_{s}_km2"], s=9, color=COLOR_ESC[s], alpha=0.3, linewidth=0)
        m = sin_error[sin_error.mapa.str.startswith("itm")]
        ax.scatter(m.kappa_nivel_cv, m[f"sube_{s}_km2"], s=34, marker="D", color=COLOR_ESC[s], edgecolor="white",
                   linewidth=1, zorder=4)
        r = sin_error[sin_error.mapa == "rm"]
        ax.scatter(r.kappa_nivel_cv, r[f"sube_{s}_km2"], s=70, marker="s", color=COLOR_ESC[s], edgecolor=TINTA,
                   linewidth=1.2, zorder=5)
        ax.plot(tr.kappa_medio, tr[f"sube_{s}_media_km2"], color=COLOR_ESC[s], lw=2, zorder=3)
    ax.set_xlabel("Kappa de nivel del mapa A frente a lo declarado (validación cruzada)")
    ax.set_ylabel("Área de El Valle que sube de nivel (km²)")
    ax.grid(color=REJILLA, lw=0.8)
    ax.set_axisbelow(True)
    h = [Line2D([], [], color=COLOR_ESC[s], lw=2, label=NOMBRE_ESC[s]) for s in SESIONES]
    h += [Line2D([], [], marker="o", ls="", mfc=TINTA3, mec="none", ms=4, alpha=0.6, label="Mapa degradado"),
          Line2D([], [], marker="D", ls="", mfc=TINTA3, mec="white", ms=6, label="Configuración de ITM"),
          Line2D([], [], marker="s", ls="", mfc=TINTA3, mec=TINTA, ms=7, label="Radio Mobile"),
          Line2D([], [], color=TINTA3, lw=2, label="Media por tramo")]
    ax.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=7, frameon=False, ncol=4)
    etiquetas = [etiqueta_tramo(x) for x in tr.tramo_kappa]
    x = np.arange(len(tr))
    ax2 = fig.add_subplot(g[0, 1])
    w = 0.26
    for k, s in enumerate(SESIONES):
        ax2.bar(x + (k - 1) * (w + 0.02), tr[f"sube_{s}_desv_km2"], width=w, color=COLOR_ESC[s])
    ax2.set_xticks(x, etiquetas, fontsize=6.8)
    titulo(ax2, "Dispersión del área que sube (desv., km²)")
    ax2.grid(axis="y", color=REJILLA, lw=0.8)
    ax2.set_axisbelow(True)
    ax2.tick_params(axis="y", labelsize=7)
    ax3 = fig.add_subplot(g[1, 1])
    ax3.bar(x, tr.pct_orden_referencia, width=0.6, color=COLOR_ESC["S3"])
    for xi, v, n in zip(x, tr.pct_orden_referencia, tr.mapas):
        ax3.text(xi, v + 3, f"{v:.0f} %", ha="center", fontsize=7, color=TINTA)
        ax3.text(xi, 8, f"n={n}", ha="center", fontsize=6.3, color="white")
    ax3.set_ylim(0, 118)
    ax3.set_yticks([0, 50, 100])
    ax3.set_xticks(x, etiquetas, fontsize=6.8)
    ax3.set_xlabel("Tramo de kappa", fontsize=7.5)
    titulo(ax3, "Mapas con el orden S3 > S4 > S2")
    ax3.tick_params(axis="y", labelsize=7)
    ax3.grid(axis="y", color=REJILLA, lw=0.8)
    ax3.set_axisbelow(True)
    fig.savefig(FIG / "fig15_estabilidad.png")
    plt.close(fig)


def fig_estabilidad_metricas():
    """El mismo resultado con cada métrica de parecido en el eje horizontal."""
    t = pd.read_csv(ESTAB / "mapas.csv")
    fig, axs = plt.subplots(1, 5, figsize=(11.6, 2.9), sharey=True)
    r = t[t.mapa == "rm"]
    for ax, (met, nombre) in zip(axs, NOMBRE_METRICA.items()):
        for s in SESIONES:
            ax.scatter(t[f"{met}_cv"], t[f"sube_{s}_km2"], s=6, color=COLOR_ESC[s], alpha=0.3, linewidth=0)
            ax.scatter(r[f"{met}_cv"], r[f"sube_{s}_km2"], s=40, marker="s", color=COLOR_ESC[s], edgecolor=TINTA,
                       linewidth=1, zorder=5)
        ax.set_xlabel(nombre.replace("\n", " "), fontsize=7.8)
        ax.grid(color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(labelsize=7)
    axs[0].set_ylabel("Área que sube (km²)", fontsize=8)
    h = [Line2D([], [], marker="o", ls="", mfc=COLOR_ESC[s], mec="none", ms=6, label=NOMBRE_ESC[s]) for s in SESIONES]
    h.append(Line2D([], [], marker="s", ls="", mfc=TINTA3, mec=TINTA, ms=7, label="Radio Mobile"))
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=4, frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.08)
    fig.savefig(FIG / "fig16_estabilidad_metricas.png")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    d = cargar()
    sombra = relieve()
    fig_flujo()
    fig_zona(d, sombra)
    fig_rsrp_cruda(d, sombra)
    fig_dispersion(d)
    fig_calibracion(d)
    fig_validacion(d, sombra)
    fig_matrices()
    fig_escenarios(d, sombra)
    fig_niveles()
    fig_ganancia()
    fig_acuerdo_mejora(d, sombra)
    fig_cdf(d)
    fig_orden_perdida(d)
    fig_intervalos()
    fig_estabilidad()
    fig_estabilidad_metricas()
    print(f"Figuras en {FIG.relative_to(ANALISIS)}: {', '.join(sorted(p.name for p in FIG.glob('*.png')))}")


if __name__ == "__main__":
    main()
