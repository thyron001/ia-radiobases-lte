"""Figuras del reporte de Movistar (reporte/figuras/), con el estilo y las piezas de mapa comunes.

Uso (con un Python que tenga geopandas y matplotlib):
    python "Analisis de Resultados\\Operadoras\\Movistar\\scripts\\figuras_movistar.py"
"""
import numpy as np
import pandas as pd

from comun_movistar import (MOVISTAR, NIVELES, PASO_AZ, PERDIDAS, RES_A, RES_B, RES_C, RES_E, RES_RED, RES_Z, SESIONES, SITIOS,
                            base, cl, elegido, red_a, unidades)
import figuras_comun as fc  # noqa: E402  (estilo y piezas de mapa comunes)
import geopandas as gpd  # noqa: E402
from figuras_comun import (COLOR_ESC, COLOR_NIVEL, ETIQUETA_NIVEL, REJILLA, TINTA, TINTA2, TINTA3, Line2D, Patch,  # noqa: E402
                           capa, clase, plt, titulo)

FIG = MOVISTAR / "reporte" / "figuras"
DECLARADO, BARRIDO = "#2a78d6", "#eb6834"                                  # azimuts declarados y del barrido
COLOR_DIF = {"nivel más bajo": "#eb6834", "mismo nivel": "#dddcd6", "nivel más alto": "#2a78d6"}
# Posición de las etiquetas donde hay sitios muy juntos: (dx, dy, alineación) en puntos.
ETIQUETA_SITIO = {"S2021": (9, 13, "left"), "S3017": (10, -12, "left"), "S3430": (-10, -11, "right")}
ETIQUETA_REC = {"R20417": (-9, "right"), "R20264": (9, "left"), "R24973": (-9, "right"), "R24987": (9, "left"), "R21228": (9, "left"),
                "R23237": (9, "left")}
CORRE_REC = {"R20417": -0.0010, "R20264": 0.0010, "R24973": -0.0028, "R24987": 0.0006}     # grados, para que no se encimen
SES = {s: f"Sesión {s[1]}" for s in SESIONES}


def coma(x, d=1):
    return f"{x:.{d}f}".replace("-", "−").replace(".", ",")


def guardar(fig, nombre):
    fig.savefig(FIG / nombre)
    plt.close(fig)


def caja_texto(alfa=0.85):
    return dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=alfa)


class Mapa:
    """Grilla regular, límites y sitios para dibujar los mapas."""

    def __init__(self):
        self.p, paso = base()
        self.km2 = paso ** 2 / 1e6
        g = self.p
        self.n = n = int(round(np.sqrt(len(g))))
        la0, la1, lo0, lo1 = g.lat.max(), g.lat.min(), g.lon.min(), g.lon.max()
        self.f = np.round((la0 - g.lat.values) / ((la0 - la1) / (n - 1))).astype(int)
        self.c = np.round((g.lon.values - lo0) / ((lo1 - lo0) / (n - 1))).astype(int)
        assert len(set(zip(self.f, self.c))) == len(g)
        dl, do = (la0 - la1) / (n - 1) / 2, (lo1 - lo0) / (n - 1) / 2
        v = gpd.read_file(cl.PARROQUIAS)
        self.d = {"caja": (lo0 - do, lo1 + do, la1 - dl, la0 + dl),
                  "valle": v[v.parroquia == "El Valle"].to_crs(4326)}
        self.sombra = fc.relieve()
        self.a = red_a()
        r = pd.read_csv(RES_RED / "unidades_red.csv").drop_duplicates("sitio")
        self.otros = r[~r.sitio.isin(SITIOS)]

    def m(self, v):
        z = np.full((self.n, self.n), np.nan)
        z[self.f, self.c] = np.asarray(v, dtype=float)
        return z

    def niveles(self, ax, rsrp=None):
        """Mapa de niveles de una RSRP; sin ella, el de lo declarado."""
        fc.base(ax, self.d, self.sombra)
        # La paleta sigue el orden de NIVELES (alta 0 … sin 3), el inverso de los códigos con que se calculan las métricas.
        z = clase(self.m(rsrp)) if rsrp is not None else self.m(self.p.declarado.map({n: k for k, n in enumerate(NIVELES)}))
        capa(ax, self.d, z, cmap=fc.CMAP_NIVEL, vmin=-0.5, vmax=3.5)

    def azimuts(self, ax, barrido=True):
        """Flechas de los sectores: en negro los declarados y en naranja los del barrido."""
        for f in self.a.itertuples():
            if not (f.declarado or barrido):
                continue
            t, col = np.radians(f.azimut_deg), TINTA if f.declarado else BARRIDO
            ax.annotate("", (f.lon + 0.0105 * np.sin(t), f.lat + 0.0105 * np.cos(t)), (f.lon, f.lat), zorder=6,
                        arrowprops=dict(arrowstyle="-|>", color=col, lw=1.6, shrinkA=3, shrinkB=0, mutation_scale=9))

    def torres(self, ax, sesion=None, otros=False, tam=1.0):
        if otros:
            ax.scatter(self.otros.lon, self.otros.lat, marker="^", s=26 * tam, c=TINTA3, edgecolor="white", linewidth=0.6, zorder=6)
        s = self.a.drop_duplicates("sitio")
        ax.scatter(s.lon, s.lat, marker="^", s=50 * tam, c=TINTA, edgecolor="white", linewidth=1, zorder=7)
        if sesion:
            q = unidades(sesion).drop_duplicates("sitio")
            ax.scatter(q.lon, q.lat, marker="*", s=150 * tam, c=COLOR_ESC[sesion], edgecolor="white", linewidth=0.9, zorder=8)


def leyenda(fig, y, extra=(), ncol=4):
    h = [Patch(fc=COLOR_NIVEL[n], label=ETIQUETA_NIVEL[n]) for n in NIVELES[:3]]
    h += [Patch(fc="white", ec=TINTA3, label=ETIQUETA_NIVEL["sin"] + " (relieve)"),
          Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"),
          Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Sitio de Movistar en El Valle"), *extra]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, y), ncol=ncol, frameon=False, fontsize=8,
               handlelength=1.4, columnspacing=1.4)


def vacio():
    """Hueco en la leyenda, para que cada columna lleve un solo tema."""
    return Line2D([], [], ls="", label=" ")


def flecha(color, texto):
    return Line2D([], [], color=color, marker=">", ms=5, lw=1.6, label=texto)


def estrellas():
    return [Line2D([], [], marker="*", ls="", mfc=COLOR_ESC[s], mec="white", ms=12, label=f"Recomendado, {SES[s].lower()}")
            for s in SESIONES]


def fig_zona(M):
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 4.5))
    M.niveles(axs[0])
    M.azimuts(axs[0], barrido=False)
    M.torres(axs[0])
    for r in M.a[M.a.declarado].itertuples():
        dx, dy, ha = ETIQUETA_SITIO[r.sitio]
        axs[0].annotate(f"{r.sitio}\nsector A: {r.azimut_deg:.0f}°", (r.lon, r.lat), xytext=(dx, dy), textcoords="offset points",
                        fontsize=7.5, ha=ha, va="center", zorder=9, bbox=caja_texto())
    t = M.otros[M.otros.sitio == "S148"].iloc[0]
    axs[0].scatter(t.lon, t.lat, marker="^", s=40, c=TINTA3, edgecolor="white", linewidth=1, zorder=7)
    axs[0].annotate("S148 Turi", (t.lon, t.lat), xytext=(-2, 9), textcoords="offset points", fontsize=7, ha="center", zorder=9,
                    color=TINTA2, bbox=caja_texto())
    titulo(axs[0], "Cobertura 4G declarada por Movistar (2026)")
    fc.base(axs[1], M.d, M.sombra)
    M.torres(axs[1])
    q = pd.concat([unidades(s).assign(sesion=s) for s in SESIONES]).drop_duplicates(["sitio", "sesion"])
    for s, x in q.groupby("sitio"):
        lon, lat, n = x.lon.iloc[0] + CORRE_REC.get(s, 0), x.lat.iloc[0], len(x)
        for k, e in enumerate(x.sesion):                                # los sitios de dos sesiones llevan dos estrellas
            axs[1].scatter(lon, lat + ((n - 1) / 2 - k) * 0.0048, marker="*", s=130, c=COLOR_ESC[e], edgecolor="white", linewidth=0.8,
                           zorder=8)
        axs[1].annotate(s[1:], (lon, lat), xytext=(ETIQUETA_REC[s][0], 0), textcoords="offset points", fontsize=7,
                        ha=ETIQUETA_REC[s][1], va="center", zorder=9, bbox=caja_texto(0.8))
    titulo(axs[1], "Sitios recomendados para Movistar en El Valle")
    leyenda(fig, -0.11, [Line2D([], [], marker="^", ls="", mfc=TINTA3, mec="white", ms=7, label="Sitio de Movistar fuera"),
                         flecha(TINTA, "Azimut declarado (sector A)"), *estrellas()], 3)
    fig.subplots_adjust(wspace=0.05)
    guardar(fig, "fig01_zona.png")


def fig_barrido():
    """Mejor kappa posible con el sector B o C apuntando a cada azimut."""
    f = pd.read_csv(RES_Z / "perfil.csv")
    m = pd.read_csv(RES_Z / "muestra.csv")
    a = red_a()
    piso, tope = m.kappa[m.equivalente].min(), f.kappa_maximo.max()
    fig, axs = plt.subplots(1, 3, figsize=(9.2, 2.8), sharey=True)
    for ax, s in zip(axs, SITIOS):
        k = f[f.sitio == s].set_index("azimut_deg").kappa_maximo
        d = int(a[(a.sitio == s) & a.declarado].azimut_deg.iloc[0])
        ax.axhspan(piso, tope, color="#f3f2ee", zorder=0)
        for c in (d - 360, d, d + 360):                                 # a menos de 60° de A no se prueban B ni C
            ax.axvspan(c - 50, c + 50, color="white", zorder=1)
            ax.axvspan(c - 50, c + 50, facecolor="none", edgecolor="#d6d5d0", hatch="////", lw=0, zorder=1)
        ax.plot(range(0, 360, PASO_AZ), k.reindex(range(0, 360, PASO_AZ)), color=BARRIDO, lw=2, zorder=3)
        ax.axvline(d, color=DECLARADO, lw=1.8, zorder=2)
        for z in a[(a.sitio == s) & ~a.declarado].azimut_deg:
            ax.scatter([z], [k[int(z)]], s=52, color=BARRIDO, edgecolor="white", linewidth=1.4, zorder=4)
        titulo(ax, f"{s}: " + " y ".join(f"{z:.0f}°" for z in sorted(a[(a.sitio == s) & ~a.declarado].azimut_deg)))
        ax.set_xticks(range(0, 360, 60))
        ax.set_xlim(-4, 360)
        ax.set_xlabel("Azimut del sector B o C (°)")
        ax.grid(axis="y", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        ax.yaxis.set_major_formatter(lambda v, _: coma(v, 2))
    axs[0].set_ylabel("Mejor kappa posible\ncon ese azimut")
    axs[0].set_ylim(piso - 0.01, tope + 0.012)
    fig.legend(handles=[Line2D([], [], color=BARRIDO, marker="o", mec="white", lw=2, label="Barrido y azimuts elegidos"),
                        Line2D([], [], color=DECLARADO, lw=1.8, label="Azimut declarado (sector A)"),
                        Patch(fc="white", ec="#c9c8c2", hatch="////", label="A menos de 60° del sector A"),
                        Patch(fc="#e6e4dd", label="Kappas de las combinaciones equivalentes (sección 6)")],
               loc="lower center", bbox_to_anchor=(0.5, -0.24), ncol=2, frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.06)
    guardar(fig, "fig02_barrido.png")


def fig_mapas_a(M):
    """Lo declarado, el mapa de Python y en qué se diferencian."""
    q = gpd.read_file(RES_A / "puntos_A.gpkg")
    niv = pd.read_csv(RES_A / "niveles.csv").set_index("fuente").cubierto
    V = M.p.el_valle.values
    fig, axs = plt.subplots(1, 3, figsize=(9.4, 3.7))
    M.niveles(axs[0])
    M.torres(axs[0])
    titulo(axs[0], f"Declarado · {coma(niv['declarado'], 0)} % cubierto")
    M.niveles(axs[1], q.rsrp)
    M.azimuts(axs[1])
    M.torres(axs[1])
    titulo(axs[1], f"Python (ITM) · {coma(niv['python'], 0)} % cubierto")
    d = np.sign(cl.codigo(q.rsrp.values) - cl.codigo_declarado(M.p))
    fc.base(axs[2], M.d, M.sombra)
    capa(axs[2], M.d, M.m(np.where(V, d, np.nan)), cmap=fc.ListedColormap(list(COLOR_DIF.values())), vmin=-1.5, vmax=1.5)
    M.torres(axs[2])
    titulo(axs[2], f"Mismo nivel en el {coma(100 * (d[V] == 0).mean(), 0)} %")
    leyenda(fig, -0.14, [flecha(TINTA, "Azimut declarado"), flecha(BARRIDO, "Azimut del barrido"), vacio(),
                         *[Patch(fc=c, label=f"Python: {n}") for n, c in COLOR_DIF.items()]], 4)
    fig.subplots_adjust(wspace=0.05)
    guardar(fig, "fig03_mapas_A.png")


def fig_escenarios(M, ruta, archivo, otros=False):
    """Fila 1: niveles de A y de cada B. Fila 2: dónde sube de nivel."""
    c = pd.read_csv(ruta)
    V = M.p.el_valle.values
    fig, axs = plt.subplots(2, 5, figsize=(9.6, 4.9))
    for k, e in enumerate(["A", *SESIONES]):
        r = c[f"rsrp_{e}"].values
        M.niveles(axs[0, k], r)
        M.torres(axs[0, k], None if e == "A" else e, otros, 0.6)
        titulo(axs[0, k], f"{'A actual' if e == 'A' else SES[e]} · {coma(100 * (r[V] >= -140).mean(), 0)} %")
        if e == "A":
            axs[1, 0].axis("off")
            continue
        sube = (cl.codigo(r) > cl.codigo(c.rsrp_A.values)) & V
        fc.base(axs[1, k], M.d, M.sombra)
        capa(axs[1, k], M.d, np.where(M.m(sube) == 1, 1, np.nan), cmap=fc.ListedColormap([COLOR_ESC[e]]), alpha=0.85)
        M.torres(axs[1, k], e, otros, 0.6)
        titulo(axs[1, k], f"Sube: {coma(sube.sum() * M.km2)} km²")
    extra = Line2D([], [], marker="^", ls="", mfc=TINTA3, mec="white", ms=7, label="Sitio de Movistar fuera") if otros else vacio()
    leyenda(fig, -0.07, [extra, vacio(), *estrellas()], 3)
    fig.subplots_adjust(wspace=0.05, hspace=0.12)
    guardar(fig, archivo)


def fig_ganancia():
    """Cobertura en B, área que sube (con su rango si cambiaran los azimuts) y área por sitio."""
    r = pd.read_csv(RES_B / "resumen.csv").set_index("sesion")
    e = pd.read_csv(RES_E / "resumen.csv").set_index("grupo").loc["combinaciones equivalentes"]
    fig, axs = plt.subplots(1, 3, figsize=(9, 2.7))
    x = np.arange(4)
    for ax, (col, t) in zip(axs, (("cubierto_B_pct", "Con cobertura en B (%)"),
                                  ("sube_de_nivel_km2", "Área que sube de nivel (km²)"),
                                  ("sube_de_nivel_km2_por_sitio", "Por sitio nuevo (km²)"))):
        v = r[col].reindex(SESIONES).values
        ax.bar(x, v, width=0.58, color=[COLOR_ESC[s] for s in SESIONES])
        tope, corre = v.copy(), 0
        if col != "cubierto_B_pct":
            q = r.sitios_nuevos.reindex(SESIONES).values if col.endswith("sitio") else np.ones(4)
            lo, hi = (np.array([e[f"sube_{s}_{z}"] for s in SESIONES]) / q for z in ("p2_5", "p97_5"))
            ax.vlines(x + 0.2, lo, hi, color=TINTA, lw=1.6)
            tope, corre = np.maximum(v, hi), -0.13
        else:
            ax.axhline(r.cubierto_A_pct.iloc[0], color=TINTA2, lw=1.2, ls="--")
            ax.text(3.42, r.cubierto_A_pct.iloc[0] + 1.2, f"A: {coma(r.cubierto_A_pct.iloc[0])} %", fontsize=7.5, ha="left",
                    color=TINTA2)
            ax.set_xlim(-0.5, 4.35)
        for xi, vi in zip(x, v):
            ax.text(xi + corre, vi + 0.015 * tope.max(), coma(vi), ha="center", va="bottom", fontsize=8)
        ax.set_ylim(0, tope.max() * 1.14)
        ax.set_xticks(x, [s[1] for s in SESIONES])
        ax.set_xlabel("Sesión")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        titulo(ax, t)
    fig.legend(handles=[Line2D([], [], color=TINTA, lw=1.4, label="Rango del 95 % con otros azimuts de B y C (combinaciones "
                               "equivalentes)")], loc="lower center", bbox_to_anchor=(0.5, -0.17), frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.12)
    guardar(fig, "fig05_ganancia.png")


def fig_estabilidad():
    m = pd.read_csv(RES_E / "mapas.csv")
    op = pd.read_csv(RES_E / "orden_por_perdida.csv")
    ref = pd.read_csv(RES_E / "resumen.csv").orden_referencia[0]
    perd = elegido()[2]
    fig, axs = plt.subplots(1, 2, figsize=(9.2, 3.2))
    ax = axs[0]
    for s in SESIONES:
        ax.plot(PERDIDAS, op[f"sube_{s}_km2"], color=COLOR_ESC[s], lw=2, label=SES[s])
    tope = op[[f"sube_{s}_km2" for s in SESIONES]].values.max()
    ax.axvline(perd, color=TINTA2, lw=1.1, ls="--")
    ax.text(perd - 1.5, tope * 1.06, f"calibrada: {perd:.0f} dB", fontsize=7.5, color=TINTA2, ha="right")
    ax.set_ylim(0, tope * 1.14)
    ax.set_xlabel("Pérdida fija restada (dB)")
    titulo(ax, "Área que sube de nivel según la pérdida (km²)")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax = axs[1]
    for o, c, n, mar in (("error", BARRIDO, "azimuts del barrido", "o"), ("error_az", DECLARADO, "azimuts sorteados", "D")):
        g = m[m.origen == o].groupby("error_db").orden
        ax.plot(g.size().index, 100 * g.apply(lambda x: (x == ref).mean()), color=c, lw=2, marker=mar, ms=7, mec="white", mew=1.4,
                label=f"Orden {ref.replace('S', '')} · {n}")
    g = m[m.origen.str.startswith("error")].groupby("error_db").orden
    ax.plot(g.size().index, 100 * g.apply(lambda x: x.str.startswith(ref[:2]).mean()), color=TINTA2, lw=2, marker="s", ms=7,
            mec="white", mew=1.4, label=f"Sesión {ref[1]} en primer lugar")
    ax.set_ylim(0, 108)
    ax.set_xticks(g.size().index)
    ax.set_xlabel("Error agregado al mapa de A (dB)")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    titulo(ax, "Mapas degradados que conservan el resultado (%)")
    for ax in axs:
        ax.grid(axis="y", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
    fig.subplots_adjust(wspace=0.15)
    guardar(fig, "fig06_estabilidad.png")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    M = Mapa()
    fig_zona(M)
    fig_barrido()
    fig_mapas_a(M)
    fig_escenarios(M, RES_B / "cobertura.csv", "fig04_escenarios.png")
    fig_ganancia()
    fig_estabilidad()
    fig_escenarios(M, RES_C / "cobertura.csv", "fig07_red_completa.png", otros=True)
    print(f"Figuras: {FIG}")


if __name__ == "__main__":
    main()
