"""Figuras del reporte de la red LTE completa de Claro (red_completa/reporte/figuras/).

Reutiliza la base de mapas, la paleta y el relieve de AnalisisResultados/scripts/reporte_figuras.py.
Colores: niveles con la rampa azul del reporte; los tres mapas de A con colores fijos (red completa verde,
Python 700 MHz naranja, Radio Mobile 700 MHz azul); las sesiones con los colores del reporte; las bandas
con una rampa ordinal de baja a alta frecuencia.

Uso (desde la raíz del repositorio, con el Python del sistema):
    python AnalisisResultados\\red_completa\\scripts\\figuras_red.py
"""
import numpy as np
import pandas as pd
import geopandas as gpd
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from red import FIG, NOMBRE_BANDA, RES_A, RES_B, RES_E, RES_RED, ruta_cobertura, comun as C
import reporte_figuras as rf

plt = rf.plt
COLOR_MAPA = {"red_completa": "#1baf7a", "itm_700": rf.COLOR_H["itm"], "rm_700": rf.COLOR_H["rm"]}
NOMBRE_MAPA = {"red_completa": "Python, red completa", "itm_700": "Python, 700 MHz (2 sitios)",
               "rm_700": "Radio Mobile, 700 MHz (2 sitios)"}
COLOR_BANDA = {700: "#0d366b", 850: "#3987e5", 1900: "#86b6ef", 1700: "#cde2fb"}


def datos():
    d = rf.cargar()
    p = gpd.read_file(RES_A / "puntos_A.gpkg")
    cal = pd.read_csv(RES_A / "calibracion.csv").set_index("mapa").perdida_db
    d["cal_red"] = cal
    d["red"] = {m: d["m"](p[f"rsrp_{m}"].values - cal[m]) for m in cal.index}
    d["banda"] = d["m"](p.banda_mejor_red_completa.values.astype(float))
    cal_b = cal["red_completa"]
    d["red_B"] = {}
    for e in C.ESCENARIOS:
        g = pd.read_csv(ruta_cobertura(e))
        s = g.set_index([g.lat.round(5), g.lon.round(5)]).rsrp_dbm
        s = s[~s.index.duplicated()].reindex(pd.MultiIndex.from_arrays([p.lat.round(5), p.lon.round(5)]))
        d["red_B"][e] = d["m"](s.values - cal_b)
    d["sitios_red"] = pd.read_csv(RES_RED / "sitios.csv")
    return d


def fig_red(d, sombra):
    s = d["sitios_red"]
    fig, ax = plt.subplots(figsize=(7.4, 6.4))
    ax.imshow(sombra, extent=rf.EXT, cmap="gray", vmin=0, vmax=1.15, alpha=0.55, zorder=0)
    d["valle"].boundary.plot(ax=ax, color=rf.TINTA, linewidth=1.1, zorder=5)
    ax.add_patch(plt.Rectangle((d["caja"][0], d["caja"][2]), d["caja"][1] - d["caja"][0],
                               d["caja"][3] - d["caja"][2], fill=False, ec=rf.TINTA3, lw=0.8, ls=":", zorder=3))
    con700 = s.bandas.astype(str).str.split("/").apply(lambda b: "700" in b)  # "1700" (AWS) no cuenta como 700
    ax.scatter(s.lon[~con700], s.lat[~con700], s=22, marker="o", c="white", edgecolor=rf.TINTA2, linewidth=1, zorder=6)
    ax.scatter(s.lon[con700], s.lat[con700], s=26, marker="o", c=rf.TINTA2, edgecolor="white", linewidth=0.8, zorder=6)
    a = d["sitios"]["A"]
    ax.scatter(a.lon, a.lat, marker="^", s=70, c=rf.TINTA, edgecolor="white", linewidth=1.2, zorder=7)
    for r in s[s.sitio == "S3825"].itertuples():
        ax.annotate("S3825", (r.lon, r.lat), xytext=(6, -10), textcoords="offset points", fontsize=7, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    for r in a.itertuples():
        ax.annotate(r.sitio, (r.lon, r.lat), xytext=(6, 4), textcoords="offset points", fontsize=7, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.set_xlim(s.lon.min() - 0.01, s.lon.max() + 0.01)
    ax.set_ylim(s.lat.min() - 0.01, s.lat.max() + 0.01)
    ax.set_aspect(1 / np.cos(np.radians(2.95)))
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    h = [Line2D([], [], marker="^", ls="", mfc=rf.TINTA, mec="white", ms=9, label="S1394 y S2680 (red de 700 MHz)"),
         Line2D([], [], marker="o", ls="", mfc=rf.TINTA2, mec="white", ms=6, label="Otro sitio de Claro con 700 MHz"),
         Line2D([], [], marker="o", ls="", mfc="white", mec=rf.TINTA2, ms=6, label="Sitio de Claro sin 700 MHz"),
         Line2D([], [], color=rf.TINTA, lw=1.1, label="Límite de El Valle"),
         Line2D([], [], color=rf.TINTA3, lw=0.8, ls=":", label="Grilla común")]
    ax.legend(handles=h, loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92, edgecolor="#d6d5d0")
    fig.savefig(FIG / "fig01_red.png")
    plt.close(fig)


def fig_validacion(d, sombra):
    fig, axs = plt.subplots(1, 4, figsize=(12.4, 4.0))
    paneles = [("Declarado por Claro", d["declarado"])] + \
        [(f"{NOMBRE_MAPA[m]}\n(− {d['cal_red'][m]:g} dB)", rf.clase(d["red"][m]))
         for m in ("red_completa", "itm_700", "rm_700")]
    for ax, (t, c) in zip(axs, paneles):
        rf.base(ax, d, sombra)
        rf.capa(ax, d, c, cmap=rf.CMAP_NIVEL, vmin=-0.5, vmax=3.5, alpha=0.92)
        rf.torres(ax, d)
        rf.titulo(ax, t)
    rf.leyenda_niveles(fig, y=-0.06, ncol=6)
    fig.subplots_adjust(wspace=0.04)
    fig.savefig(FIG / "fig02_validacion.png")
    plt.close(fig)


def fig_banda(d, sombra):
    fig, ax = plt.subplots(figsize=(5.6, 5.0))
    rf.base(ax, d, sombra, zoom=False)
    orden = [700, 850, 1900, 1700]
    z = d["banda"].copy()
    idx = np.full(z.shape, np.nan)
    for k, b in enumerate(orden):
        idx[z == b] = k
    rf.capa(ax, d, idx, cmap=ListedColormap([COLOR_BANDA[b] for b in orden]), vmin=-0.5, vmax=3.5, alpha=0.85)
    rf.torres(ax, d)
    t = pd.read_csv(RES_A / "banda_mejor_servidor.csv").query("zona == 'el_valle'").set_index("banda_mhz").pct
    ax.legend(handles=[Patch(fc=COLOR_BANDA[b], label=f"{NOMBRE_BANDA[b]} · {t[b]:.0f} % de El Valle") for b in orden],
              loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92, edgecolor="#d6d5d0")
    fig.savefig(FIG / "fig03_banda.png")
    plt.close(fig)


def fig_intervalos():
    i = pd.read_csv(RES_A / "intervalos.csv").query("zona == 'el_valle'")
    dd = pd.read_csv(RES_A / "diferencias.csv").query("zona == 'el_valle' and bloque_m == 1000")
    fig, axs = plt.subplots(2, 5, figsize=(11.4, 4.6), gridspec_kw=dict(height_ratios=[1.25, 1]))
    mapas = ["red_completa", "itm_700", "rm_700"]
    for k, (met, nombre) in enumerate(rf.NOMBRE_METRICA.items()):
        ax = axs[0, k]
        for y, m in enumerate(mapas):
            f = i[(i.mapa == m) & (i.metrica == met)].iloc[0]
            ax.plot([f.ic_inf, f.ic_sup], [-y, -y], color=COLOR_MAPA[m], lw=2.2, solid_capstyle="round")
            ax.scatter([f.valor], [-y], s=42, color=COLOR_MAPA[m], edgecolor="white", linewidth=1.5, zorder=3)
            ax.text(f.valor, -y + 0.28, f"{f.valor:.2f}" if f.valor < 2 else f"{f.valor:.1f}", ha="center",
                    fontsize=7, color=rf.TINTA)
        ax.set_ylim(-2.6, 0.6)
        rf.titulo(ax, nombre)
        ax = axs[1, k]
        for y, (comp, m) in enumerate([("red_completa − itm_700", "itm_700"), ("red_completa − rm_700", "rm_700")]):
            f = dd[(dd.comparacion == comp) & (dd.metrica == met)].iloc[0]
            ax.plot([f.ic_inf, f.ic_sup], [-y, -y], color=COLOR_MAPA[m], lw=2.2, solid_capstyle="round")
            ax.scatter([f.diferencia], [-y], s=42, color=COLOR_MAPA[m], edgecolor="white", linewidth=1.5, zorder=3)
        ax.axvline(0, color=rf.TINTA, lw=1)
        ax.set_ylim(-1.6, 0.6)
        lim = max(abs(dd[dd.metrica == met][["ic_inf", "ic_sup"]].values).max() * 1.15, 1e-3)
        ax.set_xlim(-lim, lim)
        for a in axs[:, k]:
            a.set_yticks([])
            a.spines["left"].set_visible(False)
            a.grid(axis="x", color=rf.REJILLA, lw=0.8)
            a.set_axisbelow(True)
            a.tick_params(axis="x", labelsize=7)
    axs[0, 0].set_ylabel("Valor e\nintervalo 95 %", fontsize=8)
    axs[1, 0].set_ylabel("Red completa\nmenos 700 MHz", fontsize=8)
    h = [Line2D([], [], color=COLOR_MAPA[m], lw=2.2, marker="o", mec="white", label=NOMBRE_MAPA[m]) for m in mapas]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, -0.04), ncol=3, frameon=False, fontsize=8)
    fig.text(0.5, 0.455, "Fila inferior: a la derecha del 0 favorece a la red completa; si la barra cruza el 0, "
             "no hay diferencia demostrable", ha="center", fontsize=7.5, color=rf.TINTA2)
    fig.subplots_adjust(wspace=0.12, hspace=0.62)
    fig.savefig(FIG / "fig04_intervalos.png")
    plt.close(fig)


def fig_escenarios(d, sombra):
    fig, axs = plt.subplots(1, 4, figsize=(11.6, 3.7))
    for ax, e in zip(axs, C.ESCENARIOS):
        rf.base(ax, d, sombra)
        c = rf.clase(d["red_B"][e])
        rf.capa(ax, d, c, cmap=rf.CMAP_NIVEL, vmin=-0.5, vmax=3.5, alpha=0.92)
        rf.torres(ax, d, None if e == "A" else e)
        cub = np.nanmean(c[d["dentro"]] < 3) * 100
        rf.titulo(ax, f"{rf.NOMBRE_ESC[e]} · {cub:.0f} % cubierto")
    extra = [Line2D([], [], marker="*", ls="", mfc=rf.COLOR_ESC[k], mec="white", ms=12,
                    label=f"Recomendado, {rf.NOMBRE_ESC[k].replace('B ', '')}") for k in C.SESIONES]
    rf.leyenda_niveles(fig, y=-0.1, extra=extra, ncol=5)
    fig.subplots_adjust(wspace=0.03)
    fig.savefig(FIG / "fig05_escenarios.png")
    plt.close(fig)


def fig_frente_700():
    t = pd.read_csv(RES_B / "frente_a_700.csv")
    metricas = [("sube_de_nivel_km2", "Área de El Valle que sube de nivel (km²)"),
                ("cubierto_B_pct", "Con cobertura en B (% de El Valle)")]
    fig, axs = plt.subplots(1, 2, figsize=(10.0, 3.0))
    x = np.arange(len(C.SESIONES))
    w = 0.26
    for ax, (met, titulo) in zip(axs, metricas):
        s = t[t.metrica == met].set_index("sesion")
        for k, m in enumerate(["red_completa", "itm_700", "rm_700"]):
            v = s[m].reindex(C.SESIONES).values
            xs = x + (k - 1) * (w + 0.02)
            ax.bar(xs, v, width=w, color=COLOR_MAPA[m])
            for xi, vi in zip(xs, v):
                ax.text(xi, vi + s[["red_completa", "itm_700", "rm_700"]].values.max() * 0.015, f"{vi:.1f}",
                        ha="center", va="bottom", fontsize=6.8, color=rf.TINTA)
        ax.set_xticks(x, [rf.NOMBRE_ESC[s_] for s_ in C.SESIONES], fontsize=7.8)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_ylim(0, s[["red_completa", "itm_700", "rm_700"]].values.max() * 1.15)
        rf.titulo(ax, titulo)
    fig.legend(handles=[Patch(fc=COLOR_MAPA[m], label=NOMBRE_MAPA[m]) for m in COLOR_MAPA], loc="lower center",
               bbox_to_anchor=(0.5, -0.1), ncol=3, frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.1)
    fig.savefig(FIG / "fig06_frente_700.png")
    plt.close(fig)


def fig_estabilidad():
    t = pd.read_csv(RES_E / "mapas.csv")
    tr = pd.read_csv(RES_E / "tramos.csv")
    fig = plt.figure(figsize=(10.4, 4.6))
    g = fig.add_gridspec(2, 2, width_ratios=[1.7, 1], wspace=0.25, hspace=0.6)
    ax = fig.add_subplot(g[:, 0])
    deg = t[t.error_db > 0]
    for s in C.SESIONES:
        ax.scatter(deg.kappa_nivel_cv, deg[f"sube_{s}_km2"], s=9, color=rf.COLOR_ESC[s], alpha=0.3, linewidth=0)
        for m, mk in (("red_completa", "D"), ("itm_700", "o"), ("rm_700", "s")):
            r = t[t.mapa == m]
            ax.scatter(r.kappa_nivel_cv, r[f"sube_{s}_km2"], s=60, marker=mk, color=rf.COLOR_ESC[s],
                       edgecolor=rf.TINTA, linewidth=1.1, zorder=5)
        ax.plot(tr.kappa_medio, tr[f"sube_{s}_media_km2"], color=rf.COLOR_ESC[s], lw=2, zorder=3)
    ax.set_xlabel("Kappa de nivel del mapa A en El Valle (validación cruzada)")
    ax.set_ylabel("Área de El Valle que sube de nivel (km²)")
    ax.grid(color=rf.REJILLA, lw=0.8)
    ax.set_axisbelow(True)
    h = [Line2D([], [], color=rf.COLOR_ESC[s], lw=2, label=rf.NOMBRE_ESC[s]) for s in C.SESIONES]
    h += [Line2D([], [], marker="o", ls="", mfc=rf.TINTA3, mec="none", ms=4, alpha=0.6, label="Red completa con error"),
          Line2D([], [], marker="D", ls="", mfc=rf.TINTA3, mec=rf.TINTA, ms=6, label="Red completa"),
          Line2D([], [], marker="o", ls="", mfc=rf.TINTA3, mec=rf.TINTA, ms=6, label="Python 700 MHz"),
          Line2D([], [], marker="s", ls="", mfc=rf.TINTA3, mec=rf.TINTA, ms=6, label="Radio Mobile 700 MHz")]
    ax.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=7, frameon=False, ncol=4)
    etiquetas = [rf.etiqueta_tramo(x).replace("(0.4, 1.0]", "> 0,4").replace("0,35–0,4", "0,35–0,40")
                 for x in tr.tramo_kappa]
    etiquetas = ["> 0,4" if e.startswith("0,4–1") else e for e in etiquetas]
    x = np.arange(len(tr))
    ax2 = fig.add_subplot(g[0, 1])
    w = 0.26
    for k, s in enumerate(C.SESIONES):
        ax2.bar(x + (k - 1) * (w + 0.02), tr[f"sube_{s}_desv_km2"], width=w, color=rf.COLOR_ESC[s])
    ax2.set_xticks(x, etiquetas, fontsize=6.5)
    rf.titulo(ax2, "Dispersión del área que sube (desv., km²)")
    ax2.grid(axis="y", color=rf.REJILLA, lw=0.8)
    ax2.set_axisbelow(True)
    ax2.tick_params(axis="y", labelsize=7)
    ax3 = fig.add_subplot(g[1, 1])
    ax3.bar(x, tr.pct_orden_referencia, width=0.6, color=rf.COLOR_ESC["S3"])
    for xi, v, n in zip(x, tr.pct_orden_referencia, tr.mapas):
        ax3.text(xi, v + 3, f"{v:.0f} %", ha="center", fontsize=7, color=rf.TINTA)
        ax3.text(xi, 8, f"n={n}", ha="center", fontsize=6.2, color="white")
    ax3.set_ylim(0, 118)
    ax3.set_yticks([0, 50, 100])
    ax3.set_xticks(x, etiquetas, fontsize=6.5)
    ax3.set_xlabel("Tramo de kappa", fontsize=7.5)
    rf.titulo(ax3, "Mapas con el orden S3 > S4 > S2")
    ax3.tick_params(axis="y", labelsize=7)
    ax3.grid(axis="y", color=rf.REJILLA, lw=0.8)
    ax3.set_axisbelow(True)
    fig.savefig(FIG / "fig07_estabilidad.png")
    plt.close(fig)


def fig_orden_perdida():
    t = pd.read_csv(RES_E / "orden_por_perdida.csv")
    cal = pd.read_csv(RES_A / "calibracion.csv").set_index("mapa").perdida_db["red_completa"]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    for e in C.SESIONES:
        ax.plot(t.perdida_db, t[f"sube_{e}_km2"], color=rf.COLOR_ESC[e], lw=2, label=rf.NOMBRE_ESC[e])
    ax.axvline(cal, color=rf.TINTA3, lw=1, ls=":")
    ax.text(cal + 0.8, 0.4, f"calibrada: {cal:g} dB", fontsize=7.2, color=rf.TINTA2)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, None)
    ax.set_xlabel("Pérdida fija restada (dB)")
    ax.set_ylabel("Área que sube de nivel (km²)")
    ax.grid(axis="y", color=rf.REJILLA, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", frameon=False, fontsize=7.8)
    fig.savefig(FIG / "fig08_orden_perdida.png")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    d = datos()
    sombra = rf.relieve()
    fig_red(d, sombra)
    fig_validacion(d, sombra)
    fig_banda(d, sombra)
    fig_intervalos()
    fig_escenarios(d, sombra)
    fig_frente_700()
    fig_estabilidad()
    fig_orden_perdida()
    print("Figuras:", ", ".join(sorted(p.name for p in FIG.glob("*.png"))))


if __name__ == "__main__":
    main()
