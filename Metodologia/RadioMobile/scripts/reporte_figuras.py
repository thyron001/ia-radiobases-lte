"""Figuras del reporte de Radio Mobile (El Valle, Claro LTE 700 MHz).

Lee las grillas que exporta Radio Mobile (cobertura_A.txt y cobertura_B_sesionN.txt), la
pérdida calibrada, la cobertura declarada de Claro y los resultados de comparar_A_declarada.py
y comparar_B_A.py, y dibuja las figuras en RadioMobile/reporte/figuras/.

Colores: los cuatro niveles son una escala ordinal de un solo tono (azul, más oscuro = mejor
señal) y "sin cobertura" queda transparente sobre el relieve. Cada sesión tiene un color fijo
(sesión 2 naranja, 3 aguamarina, 4 violeta) en todas las figuras.

Uso (desde la raíz del repositorio, con un Python que tenga geopandas, matplotlib y reportlab):
    python Metodologia\\RadioMobile\\scripts\\reporte_figuras.py
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, LightSource
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comparar_A_declarada import (CALIBRACION, COBERTURA, DATOS, METODOLOGIA, NIVELES, RADIOMOBILE,
                                  leer_cobertura, nivel_simulado)
from comparar_B_A import SESIONES
from definir_escenarios import cota  # noqa: F401  (asegura que dem/ exista)

FIG = RADIOMOBILE / "reporte" / "figuras"
EXT = (-79.0359, -78.90073, -3.013505, -2.878522)  # mapa de Radio Mobile (oeste, este, sur, norte)

# Paleta (dataviz: rampa azul ordinal, categóricos en orden fijo).
TINTA, TINTA2, TINTA3 = "#0b0b0b", "#52514e", "#8a8984"
SUPERFICIE = "#fcfcfb"
COLOR_NIVEL = {"alta": "#104281", "media": "#3987e5", "baja": "#86b6ef"}
ETIQUETA_NIVEL = {"alta": "Alta (≥ −100 dBm)", "media": "Media (−120 a −100)",
                  "baja": "Baja (−140 a −120)", "sin": "Sin cobertura (< −140)"}
COLOR_SESION = {"A": "#52514e", "S2": "#eb6834", "S3": "#1baf7a", "S4": "#6250d6"}
NOMBRE_SESION = {"A": "A actual", "S2": "B sesión 2", "S3": "B sesión 3", "S4": "B sesión 4"}
CLAVE = dict(zip(SESIONES, ["S2", "S3", "S4"]))
# Desplazamiento de etiquetas (puntos) para sitios que quedan muy cerca entre sí.
DESPLAZA = {"R24973": (-38, 6), "R24987": (7, -11), "R22463": (-40, 4), "R23237": (7, -11)}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": TINTA, "axes.labelcolor": TINTA2,
    "axes.edgecolor": TINTA3, "xtick.color": TINTA2, "ytick.color": TINTA2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
    "axes.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight",
})


# ---------------------------------------------------------------- datos
def rejilla(g):
    """Puntos de Radio Mobile → matriz (filas norte→sur, columnas oeste→este)."""
    lats = np.sort(g.lat.round(5).unique())[::-1]
    lons = np.sort(g.lon.round(5).unique())
    n = int(round(np.sqrt(len(g)))) if abs(np.sqrt(len(g)) - round(np.sqrt(len(g)))) < 0.01 else None
    n = n or 100
    fila = np.clip(np.round((lats[0] - g.lat) / ((lats[0] - lats[-1]) / (n - 1))).astype(int), 0, n - 1)
    col = np.clip(np.round((g.lon - lons[0]) / ((lons[-1] - lons[0]) / (n - 1))).astype(int), 0, n - 1)
    z = np.full((n, n), np.nan)
    z[fila, col] = g.rsrp_dbm.values
    return z, (lons[0], lons[-1], lats[-1], lats[0])


def cargar():
    perdida = float(pd.read_csv(CALIBRACION).perdida_extra_db.iloc[0])
    a = leer_cobertura(COBERTURA)
    za, caja = rejilla(a)
    rsrp = {"A": za}
    for carpeta in SESIONES:
        ruta = sorted((RADIOMOBILE / carpeta / "escenario_B").glob("cobertura_B*.txt"))[0]
        rsrp[CLAVE[carpeta]] = rejilla(leer_cobertura(ruta))[0]
    # Punto que Radio Mobile no escribió en la sesión 3 (en el propio sitio R22463): se toma de A.
    for k in ("S2", "S3", "S4"):
        rsrp[k] = np.where(np.isnan(rsrp[k]), rsrp["A"], rsrp[k])
    valle = gpd.read_file(METODOLOGIA / "Topografia Periurbana" / "limites_parroquias.gpkg")
    valle = valle[valle.parroquia == "El Valle"].to_crs(4326)
    puntos = gpd.read_file(RADIOMOBILE / "escenario_A_actual" / "validacion" / "puntos_A.gpkg")
    puntos = puntos.to_crs(4326)
    puntos["lat"], puntos["lon"] = puntos.geometry.y, puntos.geometry.x
    dentro = rejilla(puntos.assign(rsrp_dbm=puntos.el_valle.astype(float)))[0] == 1
    servida = rejilla(puntos.assign(rsrp_dbm=puntos.zona_servida.astype(float)))[0] == 1
    declarado = rejilla(puntos.assign(rsrp_dbm=puntos.declarado.map({n: k for k, n in enumerate(NIVELES)})))[0]
    sitios = {"A": pd.read_csv(RADIOMOBILE / "escenario_A_actual" / "unidades_A.csv").drop_duplicates("sitio")}
    for carpeta in SESIONES:
        u = pd.read_csv(RADIOMOBILE / carpeta / "escenario_B" / "unidades_B.csv")
        sitios[CLAVE[carpeta]] = u[u.origen != "claro"].drop_duplicates("sitio")
    return dict(perdida=perdida, rsrp=rsrp, caja=caja, valle=valle, dentro=dentro, servida=servida,
                declarado=declarado, sitios=sitios)


def relieve():
    """Sombreado del relieve a partir de las teselas .hgt (las mismas que usa Radio Mobile)."""
    # Mosaico de las 4 teselas (el mapa cruza los 3° S y los 79° O). Esquina noroeste: (−2, −80).
    def tesela(lat, lon):
        return np.memmap(RADIOMOBILE / "dem" / f"S{abs(lat):02d}W{abs(lon):03d}.hgt", dtype=">i2", mode="r",
                         shape=(3601, 3601))[:3600, :3600]
    mosaico = np.block([[tesela(-3, -80), tesela(-3, -79)], [tesela(-4, -80), tesela(-4, -79)]])
    f0, f1 = round((-2 - EXT[3]) * 3600), round((-2 - EXT[2]) * 3600)
    c0, c1 = round((EXT[0] + 80) * 3600), round((EXT[1] + 80) * 3600)
    bloque = np.asarray(mosaico[f0:f1 + 1, c0:c1 + 1], dtype=float)
    return LightSource(azdeg=315, altdeg=40).hillshade(bloque, vert_exag=2, dx=30, dy=30)


def clase(rsrp_cal):
    """0 alta, 1 media, 2 baja, 3 sin (NaN fuera de la grilla)."""
    c = np.select([rsrp_cal >= -100, rsrp_cal >= -120, rsrp_cal >= -140], [0, 1, 2], 3).astype(float)
    c[np.isnan(rsrp_cal)] = np.nan
    return c


CMAP_NIVEL = ListedColormap([COLOR_NIVEL["alta"], COLOR_NIVEL["media"], COLOR_NIVEL["baja"], (0, 0, 0, 0)])


# ---------------------------------------------------------------- piezas de mapa
def base(ax, d, sombra, zoom=True):
    ax.imshow(sombra, extent=EXT, cmap="gray", vmin=0, vmax=1.15, alpha=0.55, zorder=0)
    d["valle"].boundary.plot(ax=ax, color=TINTA, linewidth=1.1, zorder=5)
    ax.set_aspect(1 / np.cos(np.radians(2.95)))
    if zoom:
        x0, y0, x1, y1 = d["valle"].total_bounds
        m = 0.006
        ax.set_xlim(x0 - m, x1 + m)
        ax.set_ylim(y0 - m, y1 + m)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color("#d6d5d0")


def niveles(ax, c, caja):
    ax.imshow(c, extent=caja, cmap=CMAP_NIVEL, vmin=-0.5, vmax=3.5, interpolation="nearest",
              alpha=0.92, zorder=2)


def torres(ax, d, sesion=None, etiquetas=True):
    a = d["sitios"]["A"]
    ax.scatter(a.lon, a.lat, marker="^", s=55, c=TINTA, edgecolor="white", linewidth=1.2, zorder=7)
    if etiquetas:
        for r in a.itertuples():
            ax.annotate(r.sitio, (r.lon, r.lat), xytext=(5, 3), textcoords="offset points", fontsize=7,
                        color=TINTA, zorder=8,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    if sesion:
        s = d["sitios"][sesion]
        ax.scatter(s.lon, s.lat, marker="*", s=150, c=COLOR_SESION[sesion], edgecolor="white",
                   linewidth=1.0, zorder=7)
        if etiquetas:
            for r in s.itertuples():
                ax.annotate(r.sitio.lstrip("R"), (r.lon, r.lat), xytext=DESPLAZA.get(r.sitio, (6, -9)),
                            textcoords="offset points",
                            fontsize=7, color=TINTA, zorder=8,
                            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))


def leyenda_niveles(fig, y=0.0, extra=()):
    h = [Patch(fc=COLOR_NIVEL[n], ec="none", label=ETIQUETA_NIVEL[n]) for n in ("alta", "media", "baja")]
    h.append(Patch(fc="white", ec=TINTA3, label=ETIQUETA_NIVEL["sin"] + " (relieve)"))
    h.append(Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"))
    h.append(Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Torre de Claro (700 MHz)"))
    h += list(extra)
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, y), ncol=4, frameon=False, fontsize=8,
               handlelength=1.4, columnspacing=1.4)


# ---------------------------------------------------------------- figuras
def fig_zona(d, sombra):
    fig, ax = plt.subplots(figsize=(7.2, 6.2))
    base(ax, d, sombra, zoom=False)
    ax.contour(np.flipud(d["servida"].astype(float)), levels=[0.5], extent=d["caja"], origin="lower",
               colors=[TINTA2], linewidths=1.0, linestyles="--", zorder=4)
    torres(ax, d)
    # 24973 es de las sesiones 3 y 4: se dibuja con los dos colores, uno junto al otro.
    for k in ("S2", "S3", "S4"):
        s = d["sitios"][k]
        dx = np.where(s.sitio.eq("R24973"), {"S3": -0.0006, "S4": 0.0006}.get(k, 0), 0)
        ax.scatter(s.lon + dx, s.lat, marker="*", s=170, c=COLOR_SESION[k], edgecolor="white",
                   linewidth=1.0, zorder=7)
    vistos = set()
    for k in ("S2", "S3", "S4"):
        for r in d["sitios"][k].itertuples():
            if r.sitio in vistos:
                continue
            vistos.add(r.sitio)
            ax.annotate(r.sitio.lstrip("R"), (r.lon, r.lat), xytext=DESPLAZA.get(r.sitio, (7, -10)),
                        textcoords="offset points",
                        fontsize=7.5, color=TINTA, zorder=8,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    h = [Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"),
         Line2D([], [], color=TINTA2, lw=1.0, ls="--", label="Zona servida por S1394 y S2680"),
         Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Torre de Claro (700 MHz)")]
    h += [Line2D([], [], marker="*", ls="", mfc=COLOR_SESION[k], mec="white", ms=12,
                 label=f"Recomendado, {NOMBRE_SESION[k].replace('B ', '')}") for k in ("S2", "S3", "S4")]
    ax.legend(handles=h, loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92, edgecolor="#d6d5d0")
    km = 2 / (111.32 * np.cos(np.radians(2.95)))
    x0, y0 = EXT[1] - 0.004 - km, EXT[2] + 0.004
    ax.plot([x0, x0 + km], [y0, y0], color=TINTA, lw=2.5, solid_capstyle="butt", zorder=9)
    ax.text(x0 + km / 2, y0 + 0.0015, "2 km", ha="center", fontsize=7.5, zorder=9)
    fig.savefig(FIG / "fig1_zona.png")
    plt.close(fig)


def fig_validacion(d, sombra):
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 4.3))
    dec = d["declarado"].copy()
    paneles = [("Declarado por Claro", dec),
               ("Simulado sin calibrar", clase(d["rsrp"]["A"])),
               (f"Simulado calibrado (− {d['perdida']:g} dB)", clase(d["rsrp"]["A"] - d["perdida"]))]
    for ax, (titulo, c) in zip(axs, paneles):
        base(ax, d, sombra)
        niveles(ax, c, d["caja"])
        ax.contour(np.flipud(d["servida"].astype(float)), levels=[0.5], extent=d["caja"], origin="lower",
                   colors=[TINTA2], linewidths=0.9, linestyles="--", zorder=4)
        torres(ax, d, etiquetas=False)
        ax.set_title(titulo, fontsize=9.5, loc="left", color=TINTA)
    leyenda_niveles(fig, y=-0.08, extra=[Line2D([], [], color=TINTA2, lw=0.9, ls="--", label="Zona servida")])
    fig.subplots_adjust(wspace=0.04)
    fig.savefig(FIG / "fig2_validacion.png")
    plt.close(fig)


def fig_calibracion(d):
    t = pd.read_csv(RADIOMOBILE / "escenario_A_actual" / "validacion" / "desplazamiento.csv")
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    estilos = {"zona_servida": ("#2a78d6", "Zona servida (ajuste)"),
               "el_valle": ("#8a8984", "El Valle (control)")}
    for zona, (color, nombre) in estilos.items():
        s = t[t.zona == zona]
        ax.plot(s.perdida_extra_db, s.kappa_nivel, color=color, lw=2, label=nombre)
        ax.annotate(nombre, (s.perdida_extra_db.iloc[-1], s.kappa_nivel.iloc[-1]), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=8, color=TINTA2)
    p = d["perdida"]
    k = t[(t.zona == "zona_servida") & (t.perdida_extra_db == p)].kappa_nivel.iloc[0]
    ax.axvline(p, color=TINTA3, lw=1, ls=":")
    ax.scatter([p], [k], s=40, color="#2a78d6", edgecolor="white", linewidth=1.5, zorder=5)
    ax.annotate(f"{p:g} dB → kappa {k:.2f}", (p, k), xytext=(-8, 8), textcoords="offset points",
                ha="right", fontsize=8, color=TINTA)
    ax.set_xlabel("Pérdida fija restada a la RSRP simulada (dB)")
    ax.set_ylabel("Kappa de nivel")
    ax.set_xlim(0, 58)
    ax.grid(axis="y", color="#ecebe7", lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(FIG / "fig3_calibracion.png")
    plt.close(fig)


def fig_escenarios(d, sombra):
    fig, axs = plt.subplots(2, 2, figsize=(8.6, 8.4))
    for ax, k in zip(axs.flat, ("A", "S2", "S3", "S4")):
        base(ax, d, sombra)
        c = clase(d["rsrp"][k] - d["perdida"])
        niveles(ax, c, d["caja"])
        torres(ax, d, None if k == "A" else k, etiquetas=k != "A")
        cub = np.nanmean(c[d["dentro"]] < 3) * 100
        ax.set_title(f"{NOMBRE_SESION[k]}  ·  {cub:.0f} % de El Valle con cobertura", fontsize=9.5,
                     loc="left", color=TINTA)
    extra = [Line2D([], [], marker="*", ls="", mfc=COLOR_SESION[k], mec="white", ms=12,
                    label=f"Recomendado, {NOMBRE_SESION[k].replace('B ', '')}") for k in ("S2", "S3", "S4")]
    leyenda_niveles(fig, y=0.0, extra=extra)
    fig.subplots_adjust(wspace=0.03, hspace=0.1)
    fig.savefig(FIG / "fig4_escenarios.png")
    plt.close(fig)


def fig_mejora(d, sombra):
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 4.3))
    rampa = ListedColormap(["#f6b394", "#eb6834", "#a83a10"])  # 1, 2 y 3 niveles (naranja, ordinal)
    ca = clase(d["rsrp"]["A"] - d["perdida"])
    for ax, k in zip(axs, ("S2", "S3", "S4")):
        base(ax, d, sombra)
        sube = ca - clase(d["rsrp"][k] - d["perdida"])
        sube[sube <= 0] = np.nan
        ax.imshow(sube, extent=d["caja"], cmap=rampa, vmin=0.5, vmax=3.5, interpolation="nearest",
                  alpha=0.92, zorder=2)
        torres(ax, d, etiquetas=True)
        s = d["sitios"][k]
        ax.scatter(s.lon, s.lat, marker="*", s=150, c=TINTA2, edgecolor="white", linewidth=1.0, zorder=7)
        for r in s.itertuples():
            ax.annotate(r.sitio.lstrip("R"), (r.lon, r.lat), xytext=DESPLAZA.get(r.sitio, (6, -9)),
                        textcoords="offset points", fontsize=7, color=TINTA, zorder=8,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
        km2 = np.nansum(~np.isnan(sube[d["dentro"]])) * 0.149 ** 2
        ax.set_title(f"{NOMBRE_SESION[k]}  ·  {km2:.1f} km² suben de nivel", fontsize=9.5, loc="left")
    h = [Patch(fc=c, ec="none", label=t) for c, t in
         zip(["#f6b394", "#eb6834", "#a83a10"], ["Sube 1 nivel", "Sube 2 niveles", "Sube 3 niveles (de sin cobertura a alta)"])]
    h += [Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"),
          Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Torre de Claro"),
          Line2D([], [], marker="*", ls="", mfc=TINTA2, mec="white", ms=12, label="Sitio recomendado")]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=3, frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.04)
    fig.savefig(FIG / "fig5_mejora.png")
    plt.close(fig)


def fig_barras(d):
    filas = []
    for k in ("A", "S2", "S3", "S4"):
        c = clase(d["rsrp"][k] - d["perdida"])[d["dentro"]]
        filas.append([np.mean(c == i) * 100 for i in range(4)])
    t = np.array(filas)
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    y = np.arange(4)[::-1]
    izq = np.zeros(4)
    colores = [COLOR_NIVEL["alta"], COLOR_NIVEL["media"], COLOR_NIVEL["baja"], "#e4e3de"]
    for i, (n, col) in enumerate(zip(NIVELES, colores)):
        ax.barh(y, t[:, i], left=izq, color=col, height=0.62, edgecolor="white", linewidth=2)
        for j in range(4):
            if t[j, i] >= 5:
                ax.text(izq[j] + t[j, i] / 2, y[j], f"{t[j, i]:.0f}", ha="center", va="center", fontsize=8,
                        color="white" if i < 2 else TINTA)
        izq += t[:, i]
    ax.set_yticks(y, [NOMBRE_SESION[k] for k in ("A", "S2", "S3", "S4")])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% del área de El Valle")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    h = [Patch(fc=c, label=ETIQUETA_NIVEL[n]) for n, c in zip(NIVELES, colores)]
    ax.legend(handles=h, loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=4, frameon=False, fontsize=7.5)
    fig.savefig(FIG / "fig6_niveles.png")
    plt.close(fig)


def fig_cdf(d):
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    for k in ("A", "S2", "S3", "S4"):
        v = np.sort((d["rsrp"][k] - d["perdida"])[d["dentro"]])
        v = v[~np.isnan(v)]
        frac = 1 - np.arange(len(v)) / len(v)  # % del área con RSRP ≥ x
        ax.plot(v, frac * 100, color=COLOR_SESION[k], lw=2 if k != "A" else 2.4,
                ls="-" if k != "A" else (0, (4, 2)), label=NOMBRE_SESION[k])
    for u, n in ((-100, "alta"), (-120, "media"), (-140, "baja")):
        ax.axvline(u, color="#d6d5d0", lw=1, zorder=0)
        ax.text(u + 1, 101, f"{u}".replace("-", "−"), fontsize=7, color=TINTA3, va="bottom")
    ax.set_xlim(-170, -60)
    ax.set_ylim(0, 105)
    ax.set_xlabel("RSRP calibrada (dBm)")
    ax.set_ylabel("% de El Valle con RSRP ≥ x")
    ax.grid(axis="y", color="#ecebe7", lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", frameon=False, fontsize=8)
    fig.savefig(FIG / "fig7_rsrp.png")
    plt.close(fig)


def fig_ganancia():
    r = pd.read_csv(RADIOMOBILE / "comparacion_B_vs_A.csv")
    r["k"] = r.sesion.map(CLAVE)
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.6))
    for ax, col, titulo in ((axs[0], "sube_de_nivel_km2", "Área que sube de nivel (km²)"),
                            (axs[1], "sube_de_nivel_km2_por_sitio", "Por sitio nuevo (km²)")):
        x = np.arange(len(r))
        ax.bar(x, r[col], color=[COLOR_SESION[k] for k in r.k], width=0.6)
        for xi, v in zip(x, r[col]):
            ax.text(xi, v + 0.2, f"{v:.1f}", ha="center", fontsize=8.5)
        ax.set_xticks(x, [f"{NOMBRE_SESION[k]}\n({n} sitio{'s' if n > 1 else ''})"
                          for k, n in zip(r.k, r.sitios_nuevos)], fontsize=8)
        ax.set_title(titulo, fontsize=9.5, loc="left")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_ylim(0, r[col].max() * 1.18)
    fig.subplots_adjust(wspace=0.15)
    fig.savefig(FIG / "fig8_ganancia.png")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    d = cargar()
    sombra = relieve()
    fig_zona(d, sombra)
    fig_validacion(d, sombra)
    fig_calibracion(d)
    fig_escenarios(d, sombra)
    fig_mejora(d, sombra)
    fig_barras(d)
    fig_cdf(d)
    fig_ganancia()
    print(f"Figuras en {FIG.relative_to(RADIOMOBILE)}: {', '.join(sorted(p.name for p in FIG.glob('*.png')))}")
    return d


if __name__ == "__main__":
    main()
