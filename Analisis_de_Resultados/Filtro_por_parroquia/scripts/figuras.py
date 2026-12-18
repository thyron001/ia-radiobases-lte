"""Figuras de la Etapa 4 y del Capítulo 5 con el filtro por parroquia (mismo estilo que las anteriores).

Lee resultados/ y escribe en resultados/figuras/:
    fig_e4_modelos_claro.png   Claro en El Valle: red actual y red ampliada con los sitios de cada modelo
    fig_c5_<op>.png            red actual, red ampliada y zona donde sube el nivel (Tigo, con sus azimuts)
    fig_c5_comparticion.png    radiobases actuales y sitios recomendados de las tres operadoras
    fig_c5_paccha.png, fig_c5_nulti.png
    fig_c5_caida.png           coincidencia de nivel según la distancia del desplazamiento
En las figuras, Movistar se identifica como Tigo.
"""
import itertools
from types import SimpleNamespace

import comun_filtro as cf
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, Patch  # noqa: E402
from PIL import Image  # noqa: E402

RES = cf.RES
SAL = RES / "figuras"
SAL.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.formatter.use_locale": False})
NIVEL_COLOR = {"alta": "#0f3f80", "media": "#3584e4", "baja": "#9cc3f2"}
OP_COLOR = {"claro": (192 / 255, 57 / 255, 43 / 255), "movistar": (39 / 255, 134 / 255, 66 / 255),
            "cnt": (46 / 255, 117 / 255, 182 / 255)}
OP_NOMBRE = {"claro": "Claro", "cnt": "CNT", "movistar": "Tigo"}
SITIOS_OP = {"claro": ["S1394", "S2680", "S3825"], "cnt": ["S1391", "S1913"], "movistar": ["S2021", "S3017", "S3430"]}
AMARILLO, SUBE, IGUAL = "#ffd43b", "#e8602c", "#e4e4df"
rb = pd.read_csv(cf.PIPE / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.csv")
_im = Image.open(cf.RAIZ / "Metodologia" / "Topografia Periurbana" / "dem_periurbanas_utm17s_30m.tif")
_x0, _y0 = _im.tag_v2[33922][3], _im.tag_v2[33922][4]
_arr = np.array(_im, dtype=float)
_arr[_arr < -1000] = np.nan


def sombreado(ext):
    c0, c1 = int((ext[0] - _x0) // 30), int(np.ceil((ext[1] - _x0) / 30))
    r0, r1 = int((_y0 - ext[3]) // 30), int(np.ceil((_y0 - ext[2]) / 30))
    dem = _arr[r0:r1, c0:c1]
    tr = SimpleNamespace(c=_x0 + c0 * 30, f=_y0 - r0 * 30)
    dy, dx = np.gradient(dem, 30, 30)
    az, alt = np.radians(315), np.radians(45)
    pend = np.arctan(np.hypot(dx, dy))
    aspecto = np.arctan2(-dx, dy)
    s = np.sin(alt) * np.cos(pend) + np.cos(alt) * np.sin(pend) * np.cos(az - aspecto)
    return s, (tr.c, tr.c + 30 * dem.shape[1], tr.f - 30 * dem.shape[0], tr.f)


def extension(pol, xs=(), ys=(), m=700):
    x0, y0, x1, y1 = pol.bounds
    xs, ys = list(xs), list(ys)
    return (min([x0] + xs) - m, max([x1] + xs) + m, min([y0] + ys) - m, max([y1] + ys) + m)


def base(ax, pol, ext, letra=None):
    s, e = sombreado(ext)
    ax.imshow(np.ma.masked_invalid(s), extent=e, cmap="Greys_r", vmin=-0.2, vmax=1.1, alpha=0.55, zorder=0)
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#bbbbbb")
    gpd.GeoSeries([pol]).boundary.plot(ax=ax, color="black", lw=1.0, zorder=5)
    if letra:
        ax.text(0.03, 0.97, f"({letra})", transform=ax.transAxes, va="top", ha="left", fontsize=10,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9), zorder=10)


def celdas(ax, x, y, colores, lado=158.0):
    h = lado / 2
    verts = [[(a - h, b - h), (a + h, b - h), (a + h, b + h), (a - h, b + h)] for a, b in zip(x, y)]
    ax.add_collection(PolyCollection(verts, facecolors=colores, edgecolors="none", zorder=2))


def niveles(ax, x, y, nivel, lado=158.0):
    nivel = np.asarray(nivel)
    m = np.isin(nivel, list(NIVEL_COLOR))
    celdas(ax, np.asarray(x)[m], np.asarray(y)[m], [NIVEL_COLOR[n] for n in nivel[m]], lado)


def actuales(ax, op):
    d = rb[rb.codigo.isin(SITIOS_OP[op]) & (rb.operadora == op)]
    ax.scatter(d.x, d.y, marker="^", s=55, c="white", edgecolors="black", linewidths=1.2, zorder=8)


def estrellas(ax, s):
    for vec, color in ((False, AMARILLO), (True, "white")):
        t = s[s.vecino == vec]
        ax.scatter(t.x, t.y, marker="*", s=150, c=color, edgecolors="black", linewidths=0.9, zorder=9)


LEY_NIVEL = [Patch(fc=NIVEL_COLOR["alta"], label="Alta (≥ −100 dBm)"),
             Patch(fc=NIVEL_COLOR["media"], label="Media (−120 a −100 dBm)"),
             Patch(fc=NIVEL_COLOR["baja"], label="Baja (−140 a −120 dBm)"),
             Patch(fc="white", ec="#999999", label="Sin cobertura (< −140 dBm)")]
TRIANGULO = Line2D([], [], marker="^", ls="", mfc="white", mec="black", ms=8, label="Radiobase actual")
ESTRELLA = Line2D([], [], marker="*", ls="", mfc=AMARILLO, mec="black", ms=12, label="Sitio recomendado en la parroquia")
ESTRELLA_V = Line2D([], [], marker="*", ls="", mfc="white", mec="black", ms=12,
                    label="Sitio recomendado en una parroquia vecina")
LIMITE = Line2D([], [], color="black", lw=1, label="Límite de la parroquia")
LEY_SUBE = [Patch(fc=SUBE, label="Sube de nivel"), Patch(fc=IGUAL, label="Sin cambio de nivel")]

valle = cf.poligono("El Valle")
sit = pd.read_csv(RES / "el_valle" / "sitios.csv")
gpkg = RES / "el_valle" / "puntos.gpkg"
EXT = extension(valle, sit[sit.sesion == "S3"].x, sit[sit.sesion == "S3"].y)


def puntos(ses, op):
    g = gpd.read_file(gpkg, layer=f"{ses}_{op}")
    return g.geometry.x.to_numpy(), g.geometry.y.to_numpy(), g


# ---------- Etapa 4: Claro con los sitios de cada modelo ----------
ext4 = extension(valle, sit[sit.operadora == "claro"].x, sit[sit.operadora == "claro"].y)
fig, axs = plt.subplots(2, 3, figsize=(9.6, 6.9))
x, y, g = puntos("S3", "claro")
base(axs[0, 0], valle, ext4, "a")
niveles(axs[0, 0], x, y, g.nivel_A)
actuales(axs[0, 0], "claro")
for k, (ses, ax) in enumerate(zip(cf.SESIONES, [axs[0, 1], axs[0, 2], axs[1, 0], axs[1, 1]])):
    x, y, g = puntos(ses, "claro")
    base(ax, valle, ext4, "bcde"[k])
    niveles(ax, x, y, g.nivel_B)
    actuales(ax, "claro")
    estrellas(ax, sit[(sit.sesion == ses) & (sit.operadora == "claro")])
axs[1, 2].axis("off")
axs[1, 2].legend(handles=LEY_NIVEL + [TRIANGULO, ESTRELLA, ESTRELLA_V, LIMITE], loc="center", frameon=False,
                 fontsize=8.5)
fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01, wspace=0.03, hspace=0.03)
fig.savefig(SAL / "fig_e4_modelos_claro.png", dpi=200)
plt.close(fig)

# ---------- Capítulo 5: una figura por operadora ----------
az = pd.read_csv(cf.ANALISIS / "Operadoras" / "Movistar" / "resultados" / "comparacion_A" / "mejor_servidor.csv")
pos_mov = rb[rb.operadora == "movistar"].set_index("codigo")
TINTA, BARRIDO = "#1a1a1a", "#eb6834"


def azimuts(ax):
    for f in az.itertuples():
        x0, y0 = pos_mov.loc[f.sitio, "x"], pos_mov.loc[f.sitio, "y"]
        t = np.radians(f.azimut_deg)
        col = TINTA if f.azimut == "declarado" else BARRIDO
        ax.annotate("", (x0 + 900 * np.sin(t), y0 + 900 * np.cos(t)), (x0, y0), zorder=7,
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=1.4, shrinkA=4, shrinkB=0, mutation_scale=8))


for op in cf.OPERADORAS:
    x, y, g = puntos("S3", op)
    s = sit[(sit.sesion == "S3") & (sit.operadora == op)]
    fig, axs = plt.subplots(1, 3, figsize=(9.6, 3.6))
    base(axs[0], valle, EXT, "a")
    niveles(axs[0], x, y, g.nivel_A)
    actuales(axs[0], op)
    base(axs[1], valle, EXT, "b")
    niveles(axs[1], x, y, g.nivel_B)
    actuales(axs[1], op)
    estrellas(axs[1], s)
    base(axs[2], valle, EXT, "c")
    celdas(axs[2], x, y, np.where(g.sube.to_numpy().astype(bool), SUBE, IGUAL))
    actuales(axs[2], op)
    estrellas(axs[2], s)
    ley = LEY_NIVEL + [TRIANGULO, ESTRELLA, ESTRELLA_V]
    if op == "movistar":
        azimuts(axs[0])
        azimuts(axs[1])
        flecha = lambda c, t: Line2D([], [], color=c, lw=1.4, marker=">", ms=5, markevery=[1], label=t)  # noqa: E731
        ley += [flecha(TINTA, "Azimut declarado"), flecha(BARRIDO, "Azimut del barrido")]
    fig.legend(handles=ley + LEY_SUBE, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.25 if op == "movistar" else 0.22, wspace=0.03)
    fig.savefig(SAL / f"fig_c5_{op}.png", dpi=200)
    plt.close(fig)

# ---------- Capítulo 5: radiobases actuales y sitios recomendados de las tres operadoras ----------
s3 = sit[sit.sesion == "S3"]
fig, ax = plt.subplots(figsize=(6.8, 6.4))
base(ax, valle, EXT)
desp = {"claro": (-90, 0), "cnt": (90, 0), "movistar": (0, 90)}
for op in cf.OPERADORAS:
    a = rb[rb.codigo.isin(SITIOS_OP[op]) & (rb.operadora == op)]
    ax.scatter(a.x + desp[op][0], a.y + desp[op][1], marker="^", s=70, color=OP_COLOR[op], edgecolors="black",
               linewidths=0.8, zorder=8)
    s = s3[s3.operadora == op]
    comp = s.compartido_con.notna()
    ax.scatter(s.x[~comp], s.y[~comp], marker="*", s=190, color=OP_COLOR[op], edgecolors="black", linewidths=0.8,
               zorder=9)
    ax.scatter(s.x[comp] + desp[op][0] * 1.6, s.y[comp] + desp[op][1] * 1.6, marker="*", s=190, color=OP_COLOR[op],
               edgecolors="black", linewidths=0.8, zorder=9)
for r in s3[s3.compartido_con.notna()].drop_duplicates("id_celda").itertuples():
    ax.add_patch(Circle((r.x, r.y + 40), 330, fill=False, lw=1.3, ec="black", zorder=7))
pares = {}
for _, a in s3.iterrows():
    otros = s3[s3.operadora != a.operadora]
    d = np.hypot(otros.x - a.x, otros.y - a.y)
    j = d.idxmin()
    b = otros.loc[j]
    if 0 < d[j] < 700 and not (a.vecino and b.vecino):
        pares[tuple(sorted((a.name, j)))] = (a, b, d[j])
for a, b, d in pares.values():
    ax.plot([a.x, b.x], [a.y, b.y], ls="--", lw=1.1, color="black", zorder=7)
    nx, ny = (b.y - a.y) / d, -(b.x - a.x) / d
    if nx < 0:
        nx, ny = -nx, -ny
    mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
    libre = lambda k: np.hypot(s3.x - (mx + 650 * k * nx), s3.y - (my + 650 * k * ny)).min()  # noqa: E731
    if libre(-1) > libre(1):
        nx, ny = -nx, -ny
    ax.annotate(f"{d:.0f} m", (mx, my), (mx + 650 * nx, my + 650 * ny), fontsize=7.5, ha="center", va="center",
                zorder=10, arrowprops=dict(arrowstyle="-", lw=0.6, color="0.3", shrinkA=0, shrinkB=2),
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="0.6", lw=0.5))
ley = [Line2D([], [], marker="s", ls="", mfc=OP_COLOR[o], mec="none", ms=9, label=OP_NOMBRE[o]) for o in cf.OPERADORAS]
ley += [Line2D([], [], marker="^", ls="", mfc="white", mec="black", ms=8, label="Radiobase actual"),
        Line2D([], [], marker="*", ls="", mfc="white", mec="black", ms=12, label="Sitio recomendado"),
        Line2D([], [], color="black", lw=1.3, label="Sitio compartido (misma celda)"),
        Line2D([], [], color="black", lw=1.1, ls="--", label="Distancia entre sitios cercanos no compartidos")]
ax.legend(handles=ley, loc="lower left", fontsize=8, framealpha=0.92)
fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
fig.savefig(SAL / "fig_c5_comparticion.png", dpi=200)
plt.close(fig)


# ---------- Capítulo 5: Paccha y Nulti ----------
def periurbana(parroquia, salida):
    pol = cf.poligono(parroquia)
    sp = pd.read_csv(RES / parroquia / "sitios.csv")
    sp["x"], sp["y"] = cf.A_UTM.transform(sp.lon.to_numpy(), sp.lat.to_numpy())
    ext = extension(pol, sp.x, sp.y)
    fig, axs = plt.subplots(1, 3, figsize=(9.6, 3.6))
    for ax, letra, op in zip(axs, "abc", cf.OPERADORAS):
        g = gpd.read_file(RES / parroquia / "puntos.gpkg", layer=op)
        g = g[g.dentro]
        base(ax, pol, ext, letra)
        niveles(ax, g.x, g.y, g.nivel, 150.0)
        estrellas(ax, sp[sp.operadora == op])
    fig.legend(handles=LEY_NIVEL + [ESTRELLA, ESTRELLA_V], loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.17, wspace=0.03)
    fig.savefig(SAL / salida, dpi=200, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


periurbana("Paccha", "fig_c5_paccha.png")
periurbana("Nulti", "fig_c5_nulti.png")

# ---------- Capítulo 5: coincidencia según la distancia del desplazamiento ----------
import sys
if "--sin-caida" in sys.argv:
    raise SystemExit
d = pd.read_csv(RES / "desplazamiento" / "desplazamientos.csv")
gr = d.groupby("distancia_m").coincidencia_nivel_pct
r = pd.DataFrame({"med": gr.median(), "min": gr.min(), "max": gr.max()}).reset_index()
n = int(d.groupby("distancia_m").size().iloc[0])
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.fill_between(r.distancia_m, r["min"], r["max"], color="#9cc3f2", alpha=0.6, lw=0,
                label="Rango entre sitios y direcciones")
ax.plot(r.distancia_m, r.med, color="#0f3f80", lw=2, marker="o", ms=4, label=f"Mediana de las {n} posiciones")
ax.axhline(87.1, color="0.35", ls="--", lw=1, label="Umbral de 87.1 %")
ax.set_xscale("log")
ax.set_xticks(r.distancia_m)
ax.set_xticklabels(r.distancia_m.astype(int))
ax.minorticks_off()
ax.set_ylim(0, 100)
ax.set_xlim(27, 1100)
ax.set_xlabel("Distancia del desplazamiento (m)")
ax.set_ylabel("Coincidencia de nivel (%)")
ax.grid(axis="y", color="0.9")
for k in ("top", "right"):
    ax.spines[k].set_visible(False)
ax.legend(loc="lower left", frameon=False)
fig.tight_layout()
fig.savefig(SAL / "fig_c5_caida.png", dpi=200)
plt.close(fig)
print("figuras en", SAL)
