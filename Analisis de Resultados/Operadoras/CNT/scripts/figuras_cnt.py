"""Figuras del reporte de CNT (reporte/figuras/), con el estilo y las piezas de mapa comunes.

Uso (con un Python que tenga geopandas y matplotlib): python "Analisis de Resultados\\Operadoras\\CNT\\scripts\\figuras_cnt.py"
"""
import numpy as np
import pandas as pd

from comun_cnt import (BARRIDO, CNT, FIJO, METRICAS, NIVELES, PERDIDAS, PRINCIPAL, RES_A, RES_B, RES_C, RES_E, RES_Z, SESIONES,
                       base, cl, elegido, unidades)
import figuras_comun as fc  # noqa: E402  (estilo y piezas de mapa comunes)
import geopandas as gpd  # noqa: E402
from figuras_comun import (COLOR_ESC, COLOR_NIVEL, ETIQUETA_NIVEL, REJILLA, TINTA, TINTA2, TINTA3, Line2D, Patch,  # noqa: E402
                           capa, clase, plt, titulo)

FIG = CNT / "reporte" / "figuras"
COLOR_M = {"rfe2020": "#2a78d6", "barrido": "#eb6834", "generico": TINTA3}
COLOR_DIF = {"nivel más bajo": "#eb6834", "mismo nivel": "#dddcd6", "nivel más alto": "#2a78d6"}
NOMBRE_M = {"rfe2020": "Azimuts declarados", "barrido": "Azimuts del barrido", "generico": "0/120/240°"}
# Posición de las etiquetas en el mapa con todas las sesiones, donde varias estrellas están juntas.
ETIQUETA = {"R15512": (-36, 4, "left"), "R15288": (7, 4, "left"), "R21227": (-40, -3, "left"), "R21074": (9, 3, "left"),
            "R16012": (6, -14, "right"), "R16330": (9, 4, "left")}
SES = {s: f"Sesión {s[1]}" for s in SESIONES}
FECHA = {"2020-02": "feb. 2020", "2020-12": "dic. 2020"}


def coma(x, d=1):
    return f"{x:.{d}f}".replace("-", "−").replace(".", ",")


def guardar(fig, nombre):
    fig.savefig(FIG / nombre)
    plt.close(fig)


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
        self.a = unidades("A")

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

    def torres(self, ax, azimuts=None, sesion=None, etiquetas=False):
        s = self.a.drop_duplicates("sitio")
        if azimuts:
            for r in s.itertuples():
                for az in azimuts[r.sitio]:
                    t = np.radians(az)
                    ax.annotate("", (r.lon + 0.0115 * np.sin(t), r.lat + 0.0115 * np.cos(t)), (r.lon, r.lat), zorder=6,
                                arrowprops=dict(arrowstyle="-|>", color=TINTA, lw=1.5, shrinkA=3, shrinkB=0,
                                                mutation_scale=9))
        ax.scatter(s.lon, s.lat, marker="^", s=50, c=TINTA, edgecolor="white", linewidth=1.2, zorder=7)
        if sesion:
            q = unidades(sesion).drop_duplicates("sitio")
            ax.scatter(q.lon, q.lat, marker="*", s=150, c=COLOR_ESC[sesion], edgecolor="white", linewidth=1, zorder=8)
            if etiquetas:
                for r in q.itertuples():
                    ax.annotate(r.sitio[1:], (r.lon, r.lat), xytext=(6, -10), textcoords="offset points", fontsize=7,
                                color=TINTA, zorder=9, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none",
                                                                 alpha=0.8))


def leyenda(fig, y, extra=(), ncol=4):
    h = [Patch(fc=COLOR_NIVEL[n], label=ETIQUETA_NIVEL[n]) for n in NIVELES[:3]]
    h += [Patch(fc="white", ec=TINTA3, label=ETIQUETA_NIVEL["sin"] + " (relieve)"),
          Line2D([], [], color=TINTA, lw=1.1, label="Límite de El Valle"),
          Line2D([], [], marker="^", ls="", mfc=TINTA, mec="white", ms=8, label="Sitio de CNT (700 MHz)"), *extra]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, y), ncol=ncol, frameon=False, fontsize=8,
               handlelength=1.4, columnspacing=1.4)


def azimuts(u):
    return u.groupby("sitio").azimut_deg.apply(list).to_dict()


def estrellas():
    return [Line2D([], [], marker="*", ls="", mfc=COLOR_ESC[s], mec="white", ms=12, label=f"Recomendado, {SES[s].lower()}")
            for s in SESIONES]


def fig_zona(M):
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 4.5))
    M.niveles(axs[0])
    M.torres(axs[0], azimuts(M.a))
    for r in M.a.drop_duplicates("sitio").itertuples():
        axs[0].annotate(f"{r.sitio}\nRFE-1A de {FECHA[r.fecha_rfe]}", (r.lon, r.lat),
                        xytext=(20, -32) if r.sitio == BARRIDO else (14, 4), textcoords="offset points", fontsize=7.5, zorder=9,
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    titulo(axs[0], "Cobertura 4G declarada por CNT (ene. 2025)")
    fc.base(axs[1], M.d, M.sombra)
    for s in SESIONES:
        M.torres(axs[1], sesion=s)
    q = pd.concat([unidades(s).assign(sesion=s[1]) for s in SESIONES]).drop_duplicates(["sitio", "sesion"])
    for s, x in q.groupby("sitio"):
        dx, dy, ha = ETIQUETA.get(s, (7, -11, "left"))
        axs[1].annotate(s[1:] + (f" (sesiones {' y '.join(x.sesion)})" if len(x) > 1 else ""), (x.lon.iloc[0], x.lat.iloc[0]),
                        xytext=(dx, dy), textcoords="offset points", fontsize=7, ha=ha, zorder=9,
                        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8))
    titulo(axs[1], "Sitios recomendados para CNT en El Valle")
    leyenda(fig, -0.1, estrellas(), 4)
    fig.subplots_adjust(wspace=0.05)
    guardar(fig, "fig01_zona.png")


def fig_barrido():
    """Mejor kappa posible con un sector apuntando a cada azimut."""
    ch = pd.read_csv(RES_Z / "comprobacion.csv")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.3), sharey=True)
    for ax, f, arch, t in zip(axs, ch.itertuples(), ("combinaciones.csv", "combinaciones_S1913.csv"),
                              (BARRIDO, f"{FIJO} (control)")):
        c = pd.read_csv(RES_Z / arch)
        az = np.arange(0, 360, 5)
        tiene = lambda a: (c[["az1", "az2", "az3"]] == a).any(axis=1)  # noqa: E731
        k = [c.kappa[tiene(a)].max() for a in az]
        piso = c.kappa[c.equivalente].min()
        ax.axhspan(piso, c.kappa.max(), color="#f3f2ee", zorder=0)
        ax.plot(az, k, color=COLOR_M["barrido"], lw=2, zorder=3)
        for valores, col, mar in ((f.barrido, COLOR_M["barrido"], "o"), (f.real, COLOR_M["rfe2020"], "D")):
            for a in map(int, valores.split("/")):
                ax.axvline(a, color=col, lw=1.1, ls="-" if mar == "o" else "--", zorder=1)
                ax.scatter([a], [k[a // 5]], s=48, marker=mar, color=col, edgecolor="white", linewidth=1.4, zorder=4)
        titulo(ax, t)
        ax.set_xticks(range(0, 361, 45))
        ax.set_xlim(-4, 360)
        ax.set_xlabel("Azimut de uno de los sectores (°)")
        ax.grid(axis="y", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        ax.yaxis.set_major_formatter(lambda v, _: coma(v, 2))
    axs[0].set_ylabel("Mejor kappa posible\ncon ese azimut")
    axs[0].set_ylim(0.42, 0.57)
    fig.legend(handles=[Line2D([], [], color=COLOR_M["barrido"], marker="o", mec="white", lw=2, label="Barrido y su mejor terna"),
                        Line2D([], [], color=COLOR_M["rfe2020"], marker="D", mec="white", ls="--", lw=1.1,
                               label="Azimuts que CNT declaró"),
                        Patch(fc="#e6e4dd", label="Kappas de las ternas equivalentes a la mejor")],
               loc="lower center", bbox_to_anchor=(0.5, -0.13), ncol=3, frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.06)
    guardar(fig, "fig06_barrido.png")


def fig_lobulos():
    """Alcance de la zona alta declarada en cada rumbo, con los azimuts declarados."""
    v = pd.read_csv(RES_Z / "lobulos_perfil.csv")
    lob = pd.read_csv(RES_Z / "lobulos.csv").set_index("sitio")
    fig, axs = plt.subplots(1, 2, figsize=(5.4, 2.35), subplot_kw=dict(projection="polar"))
    for ax, s in zip(axs, (BARRIDO, FIJO)):
        t = np.radians(np.append(v.rumbo_deg, 360))
        y = np.append(v[s], v[s][0])
        ax.fill(t, y, color=COLOR_NIVEL["alta"], alpha=0.18, lw=0)
        ax.plot(t, y, color=COLOR_NIVEL["alta"], lw=1.6)
        for a in map(float, lob.rfe[s].split("/")):
            ax.plot([np.radians(a)] * 2, [0, 1560], color=COLOR_M[PRINCIPAL], lw=2)
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        ax.set_ylim(0, 1600)
        ax.set_yticks([500, 1000, 1500], ["0,5 km", "1", "1,5"], fontsize=6.5)
        ax.set_rlabel_position(168)
        ax.set_xticks(np.radians(range(0, 360, 45)))
        ax.tick_params(axis="x", labelsize=7, pad=-2)
        ax.grid(color="#dcdbd5", lw=0.7)
        ax.spines["polar"].set_color("#d6d5d0")
        ax.set_title(f"{s} · lóbulos: {lob.lobulos[s]}°", fontsize=8.5, color=TINTA, pad=7)
    fig.legend(handles=[Patch(fc=COLOR_NIVEL["alta"], alpha=0.3, label="Zona «alta» declarada en cada rumbo"),
                        Line2D([], [], color=COLOR_M[PRINCIPAL], lw=2, label="Azimuts declarados en el RFE-1A")],
               loc="lower center", bbox_to_anchor=(0.5, -0.11), ncol=2, frameon=False, fontsize=7.5)
    fig.subplots_adjust(wspace=0.3)
    guardar(fig, "fig02_lobulos.png")


def fig_mapas_a(M):
    """Lo declarado, el mapa de Python con los azimuts declarados y en qué se diferencian."""
    q = gpd.read_file(RES_A / "puntos_A.gpkg")
    niv = pd.read_csv(RES_A / "niveles.csv").set_index("fuente").cubierto
    V = M.p.el_valle.values
    dec = cl.codigo_declarado(M.p)
    fig, axs = plt.subplots(1, 3, figsize=(11, 4.2))
    M.niveles(axs[0])
    M.torres(axs[0])
    titulo(axs[0], f"Declarado por CNT · {coma(niv['declarado'], 0)} % cubierto")
    M.niveles(axs[1], q[f"rsrp_{PRINCIPAL}"])
    M.torres(axs[1], azimuts(M.a))
    titulo(axs[1], f"Python (ITM) · {coma(niv[PRINCIPAL], 0)} % cubierto")
    d = np.sign(cl.codigo(q[f"rsrp_{PRINCIPAL}"].values) - dec)
    fc.base(axs[2], M.d, M.sombra)
    capa(axs[2], M.d, M.m(np.where(V, d, np.nan)), cmap=fc.ListedColormap(list(COLOR_DIF.values())), vmin=-1.5, vmax=1.5)
    M.torres(axs[2])
    titulo(axs[2], f"Mismo nivel en el {coma(100 * (d[V] == 0).mean(), 0)} % de El Valle")
    leyenda(fig, -0.08, [Line2D([], [], color=TINTA, marker=">", ms=5, lw=1.5, label="Azimut de cada sector"),
                        *[Patch(fc=c, label=f"Python: {n}") for n, c in COLOR_DIF.items()]], 5)
    fig.subplots_adjust(wspace=0.05)
    guardar(fig, "fig03_mapas_A.png")


def fig_intervalos():
    i = pd.read_csv(RES_A / "intervalos.csv").query("bloque_m == 1000")
    nombres = dict(zip(METRICAS, fc.NOMBRE_METRICA.values()))
    fig, axs = plt.subplots(1, 5, figsize=(11.4, 2.5))
    for ax, (k, t) in zip(axs, nombres.items()):
        for y, m in enumerate(COLOR_M):
            f = i[(i.mapa == m) & (i.metrica == k)].iloc[0]
            ax.plot([f.ic_inf, f.ic_sup], [-y, -y], color=COLOR_M[m], lw=2.2, solid_capstyle="round")
            ax.scatter([f.valor], [-y], s=42, color=COLOR_M[m], edgecolor="white", linewidth=1.5, zorder=3)
            ax.text(f.valor, -y + 0.24, coma(f.valor, 2 if f.valor < 2 else 1), ha="center", fontsize=7.5)
        ax.set_ylim(-2.5, 0.6)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelsize=7)
        if not k.endswith("_pct"):
            ax.xaxis.set_major_formatter(lambda v, _: coma(v, 2))
        titulo(ax, t)
    fig.legend(handles=[Line2D([], [], color=c, lw=2.2, marker="o", mec="white", label=NOMBRE_M[m])
                        for m, c in COLOR_M.items()], loc="lower center", bbox_to_anchor=(0.5, -0.13), ncol=3,
               frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.12)
    guardar(fig, "fig07_intervalos.png")


def fig_escenarios(M, ruta, archivo):
    """Fila 1: niveles de A y de cada B. Fila 2: dónde sube de nivel."""
    c = pd.read_csv(ruta)
    V = M.p.el_valle.values
    fig, axs = plt.subplots(2, 5, figsize=(12.6, 6.3))
    for k, e in enumerate(["A", *SESIONES]):
        r = c[f"rsrp_{e}"].values
        M.niveles(axs[0, k], r)
        M.torres(axs[0, k], sesion=None if e == "A" else e, etiquetas=e != "A")
        titulo(axs[0, k], f"{'A actual' if e == 'A' else 'B ' + SES[e].lower()} · {coma(100 * (r[V] >= -140).mean(), 0)} % cubierto")
        if e == "A":
            axs[1, 0].axis("off")
            continue
        sube = (cl.codigo(r) > cl.codigo(c.rsrp_A.values)) & V
        fc.base(axs[1, k], M.d, M.sombra)
        capa(axs[1, k], M.d, np.where(M.m(sube) == 1, 1, np.nan), cmap=fc.ListedColormap([COLOR_ESC[e]]), alpha=0.85)
        M.torres(axs[1, k], sesion=e)
        km2 = sube.sum() * M.km2
        titulo(axs[1, k], f"Sube de nivel: {coma(km2)} km²")
    leyenda(fig, 0.0, estrellas(), 5)
    fig.subplots_adjust(wspace=0.05, hspace=0.12)
    guardar(fig, archivo)


def fig_ganancia():
    """Cobertura en B, área que sube (con su rango si cambiaran los azimuts) y área por sitio."""
    r = pd.read_csv(RES_B / "resumen.csv").query("mapa == @PRINCIPAL").set_index("sesion")
    e = pd.read_csv(RES_E / "resumen.csv").set_index("grupo").loc["ternas equivalentes"]
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3))
    x = np.arange(4)
    for ax, (col, t) in zip(axs, (("cubierto_B_pct", "Con cobertura en B (% de El Valle)"),
                                  ("sube_de_nivel_km2", "Área que sube de nivel (km²)"),
                                  ("sube_de_nivel_km2_por_sitio", "Por sitio nuevo (km²)"))):
        v = r[col].reindex(SESIONES).values
        ax.bar(x, v, width=0.58, color=[COLOR_ESC[s] for s in SESIONES])
        tope, corre = v.copy(), 0
        if col != "cubierto_B_pct":
            q = r.sitios_nuevos.reindex(SESIONES).values if col.endswith("sitio") else np.ones(4)
            lo, hi = (np.array([e[f"sube_{s}_{z}"] for s in SESIONES]) / q for z in ("p2_5", "p97_5"))
            ax.vlines(x + 0.2, lo, hi, color=TINTA, lw=1.6)
            tope, corre = np.maximum(v, hi), -0.07
        else:
            ax.axhline(r.cubierto_A_pct.iloc[0], color=TINTA2, lw=1.2, ls="--")
            ax.text(3.42, r.cubierto_A_pct.iloc[0] + 1.2, f"A: {coma(r.cubierto_A_pct.iloc[0])} %", fontsize=7.5, ha="left",
                    color=TINTA2)
            ax.set_xlim(-0.5, 4.35)
        for xi, vi in zip(x, v):
            ax.text(xi + corre, vi + 0.015 * tope.max(), coma(vi), ha="center", va="bottom", fontsize=8)
        ax.set_ylim(0, tope.max() * 1.14)
        ax.set_xticks(x, SES.values(), fontsize=8)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        titulo(ax, t)
    fig.legend(handles=[Line2D([], [], color=TINTA, lw=1.4, label="Rango del 95 % con otros azimuts de S1391 (ternas equivalentes)")],
               loc="lower center", bbox_to_anchor=(0.5, -0.08), frameon=False, fontsize=8)
    fig.subplots_adjust(wspace=0.12)
    guardar(fig, "fig05_ganancia.png")


def fig_estabilidad():
    m = pd.read_csv(RES_E / "mapas.csv")
    op = pd.read_csv(RES_E / "orden_por_perdida.csv")
    ref = pd.read_csv(RES_E / "resumen.csv").orden_referencia[0]
    _, perd = elegido()
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 3.4))
    ax = axs[0]
    for s in SESIONES:
        ax.plot(PERDIDAS, op[f"sube_{s}_km2"], color=COLOR_ESC[s], lw=2, label=SES[s])
    ax.axvline(perd, color=TINTA2, lw=1.1, ls="--")
    ax.text(perd + 1.5, 16.6, f"calibrada: {perd:.0f} dB", fontsize=7.5, color=TINTA2)
    ax.set_ylim(0, 18)
    ax.set_xlabel("Pérdida fija restada (dB)")
    titulo(ax, "Área que sube de nivel según la pérdida (km²)")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax = axs[1]
    for o, c, n, mar in (("error", COLOR_M[PRINCIPAL], "Azimuts declarados", "o"),
                         ("error_az", COLOR_M["barrido"], "Azimuts de S1391 al azar", "D")):
        g = m[m.origen == o].groupby("error_db")
        ax.plot(g.kappa_cv.mean().index, 100 * g.orden.apply(lambda x: (x == ref).mean()), color=c, lw=2, marker=mar,
                ms=7, mec="white", mew=1.4, label=f"Orden {ref.replace('S', '')} · a{n[1:]}")
    g = m[m.origen.str.startswith("error")].groupby("error_db")
    ax.plot(g.kappa_cv.mean().index, 100 * g.orden.apply(lambda x: x.str.endswith(ref[-2:]).mean()), color=TINTA2, lw=2,
            marker="s", ms=7, mec="white", mew=1.4, label=f"Sesión {ref[-1]} en último lugar")
    ax.set_ylim(0, 108)
    ax.set_xticks(g.kappa_cv.mean().index)
    ax.set_xlabel("Error agregado al mapa de A (dB)")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    titulo(ax, "Mapas degradados que conservan el resultado (%)")
    for ax in axs:
        ax.grid(axis="y", color=REJILLA, lw=0.8)
        ax.set_axisbelow(True)
    fig.subplots_adjust(wspace=0.15)
    guardar(fig, "fig08_estabilidad.png")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    M = Mapa()
    fig_zona(M)
    fig_lobulos()
    fig_mapas_a(M)
    fig_escenarios(M, RES_B / "cobertura.csv", "fig04_escenarios.png")
    fig_ganancia()
    fig_barrido()
    fig_intervalos()
    fig_estabilidad()
    fig_escenarios(M, RES_C / "cobertura.csv", "fig09_red_completa.png")
    print(f"Figuras: {FIG}")


if __name__ == "__main__":
    main()
