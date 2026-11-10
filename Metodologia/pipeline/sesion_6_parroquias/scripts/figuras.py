"""Figuras de la sesión 6 (salidas/figuras/*.png). Uso: python figuras.py [mapa|criterio|metricas|parroquias|ocultas|sitios|todas]"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import modelo_s6 as M  # noqa: E402

FIG = M.SALIDAS / "figuras"
COL = {"E1_base": "#1f6feb", "E2_ampliada": "#d73a49", "E3_base_sinNP": "#2ea043", "E4_ampliada_sinNP": "#f39c12"}
ETQ = {"E1_base": "E1 base", "E2_ampliada": "E2 ampliada", "E3_base_sinNP": "E3 base\nsin Nulti/Paccha",
       "E4_ampliada_sinNP": "E4 ampliada\nsin Nulti/Paccha"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": 0.25, "figure.dpi": 130, "savefig.bbox": "tight"})


def mapa():
    D = M.Datos()
    df = D.df
    fig, ax = plt.subplots(figsize=(10, 7.5))
    for origen, c, lab in [("actual", "#f2a541", "Zona actual (11 parroquias, 251 km²)"),
                           ("nueva", "#6baed6", "Parroquias añadidas (8)")]:
        m = df.origen == origen
        ax.scatter(df.x[m], df.y[m], s=0.6, c=c, marker="s", linewidths=0, label=lab, rasterized=True)
    t = df[df.hay_radiobase == 1]
    ax.scatter(t.x[t.origen == "actual"], t.y[t.origen == "actual"], marker="^", s=38, c="#c0392b", edgecolors="k", linewidths=0.4,
               label="Torre LTE (zona actual)", zorder=5)
    ax.scatter(t.x[t.origen == "nueva"], t.y[t.origen == "nueva"], marker="^", s=38, c="#08519c", edgecolors="k", linewidths=0.4,
               label="Torre LTE (parroquias añadidas)", zorder=5)
    for p, g in df.groupby("parroquia"):
        ax.annotate(p, (g.x.median(), g.y.median()), ha="center", fontsize=7.5, weight="bold", alpha=0.85)
    ax.set_aspect("equal")
    ax.set_axis_off()
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], marker="s", ls="", color="#f2a541", label="Zona actual (11 parroquias, 251 km²)"),
                       Line2D([], [], marker="s", ls="", color="#6baed6", label="Parroquias añadidas (8, 380 km²)"),
                       Line2D([], [], marker="^", ls="", color="#c0392b", mec="k", label="Torre LTE (zona actual, 40 celdas)"),
                       Line2D([], [], marker="^", ls="", color="#08519c", mec="k", label="Torre LTE (parroquias añadidas, 10 celdas)")],
              loc="lower left", fontsize=8, frameon=True)
    ax.set_title("Zona de estudio actual y ampliada · malla de 100 m", fontsize=11)
    fig.savefig(FIG / "01_mapa_zona_ampliada.png")
    plt.close(fig)


def criterio():
    c = pd.read_csv(M.DATOS / "criterio_parroquias.csv", index_col=0, encoding="utf-8-sig").sort_values("s_parecido")
    c = c.drop(index="El Valle")
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    cols = ["#8b949e" if t == "actual" else ("#2ea043" if p == 1 else "#d73a49")
            for t, p in zip(c.tipo, c.parecida)]
    ax.barh(c.index, c.s_parecido * 100, color=cols)
    ax.axvline(c.s_minimo_actuales.iloc[0] * 100, color="k", ls="--", lw=1)
    ax.text(c.s_minimo_actuales.iloc[0] * 100 + 1, 0.2, f"mínimo de las parroquias\nactuales: {c.s_minimo_actuales.iloc[0] * 100:.0f} %", fontsize=8)
    for i, (v, n) in enumerate(zip(c.s_parecido * 100, c.torres_en_zona if "torres_en_zona" in c else [None] * len(c))):
        ax.text(v + 0.8, i, f"{v:.0f} %", va="center", fontsize=8)
    ax.set_xlabel("% de la zona poblada de la parroquia dentro del rango de El Valle\n(altitud ≤ 3100 m, distancia a barrio ≤ 1678 m, densidad 52–6761 hab/km²)")
    ax.set_title("Parecido a El Valle: gris = ya en el modelo · verde = candidata aceptada · rojo = rechazada", fontsize=9.5)
    ax.set_xlim(0, 112)
    fig.savefig(FIG / "02_criterio_parecido.png")
    plt.close(fig)


def _barras(ax, filas, col, titulo, ylim=None):
    """Puntos por repetición + media ± desviación."""
    for i, e in enumerate(M.ESCENARIOS):
        v = filas[filas.escenario == e][col].to_numpy()
        ax.scatter(np.full(len(v), i) + np.random.default_rng(i).uniform(-0.14, 0.14, len(v)), v, s=10, color=COL[e], alpha=0.45)
        ax.errorbar(i, np.mean(v), yerr=np.std(v, ddof=1), fmt="o", color="k", capsize=5, ms=6, zorder=5)
        ax.text(i + 0.22, np.mean(v), f"{np.mean(v):.3f}", va="center", fontsize=8.5)
    ax.set_xticks(range(4))
    ax.set_xticklabels([ETQ[e] for e in M.ESCENARIOS], fontsize=8)
    ax.set_title(titulo, fontsize=10)
    if ylim:
        ax.set_ylim(*ylim)


def metricas():
    cv = pd.read_csv(M.SALIDAS / "cv_espacial_repeticiones_ratio1.csv")
    con = cv[cv.validacion == "con buffer 500 m"]
    pf = pd.read_csv(M.SALIDAS / "parroquia_fuera_metricas.csv")
    fig, axs = plt.subplots(2, 2, figsize=(11, 8))
    _barras(axs[0, 0], con, "auc_base", "CV espacial · AUC en la zona actual")
    _barras(axs[0, 1], con, "captura10_base", "CV espacial · captura de torres en el 10 % superior")
    _barras(axs[1, 0], pf, "auc_base", "Una parroquia fuera · AUC en la zona actual")
    _barras(axs[1, 1], pf, "captura10_base", "Una parroquia fuera · captura en el 10 % superior")
    fig.suptitle(f"Comparación de los 4 escenarios (cada punto = una repetición; negro = media ± desviación; "
                 f"{con.rep.nunique()} y {pf.rep.nunique()} repeticiones)", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(FIG / "03_metricas_escenarios.png")
    plt.close(fig)
    # diferencias contra E1: bootstrap sobre las 40 torres de la zona actual
    bt = pd.read_csv(M.SALIDAS / "bootstrap_torres.csv")
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    for ax, met, tit in [(axs[0], "auc", "Diferencia de AUC contra E1"), (axs[1], "captura10", "Diferencia de captura 10 % contra E1")]:
        for i, e in enumerate(list(M.ESCENARIOS)[1:]):
            for j, v in enumerate(["CV espacial", "Parroquia fuera"]):
                r = bt[(bt.escenario == e) & (bt.fuente == v) & (bt.metrica == met)].iloc[0]
                ax.errorbar(i + (j - 0.5) * 0.25, r.dif_vs_E1, yerr=[[r.dif_vs_E1 - r.dif_ic95_inf], [r.dif_ic95_sup - r.dif_vs_E1]],
                            fmt="o" if j == 0 else "s", color=COL[e], capsize=4, label=v if i == 0 else None)
        ax.axhline(0, color="k", lw=1)
        ax.set_xticks(range(3))
        ax.set_xticklabels([ETQ[e] for e in list(M.ESCENARIOS)[1:]], fontsize=8)
        ax.set_title(tit + "\n(media e IC 95 % por bootstrap de las 40 torres, en pareja)", fontsize=9)
        ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    fig.tight_layout()
    fig.savefig(FIG / "04_diferencias_pareadas.png")
    plt.close(fig)
    # control de fuga
    ctl = cv[cv.escenario == "E1_base"]
    fig, ax = plt.subplots(figsize=(6, 4))
    for i, (v, c) in enumerate([("sin buffer (con fuga)", "#d73a49"), ("con buffer 500 m", "#2ea043")]):
        x = ctl[ctl.validacion == v].auc_base
        ax.bar(i, x.mean(), yerr=x.std(ddof=1), color=c, capsize=6)
        ax.text(i, x.mean() + 0.02, f"{x.mean():.3f}", ha="center")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["bloques de 2 km\nsin corregir", "bloques de 2 km\ncorregidos (buffer 500 m)"])
    ax.set_ylim(0.5, 1)
    ax.set_ylabel("AUC, escenario base")
    ax.set_title("Efecto de la fuga en la validación por bloques", fontsize=10)
    fig.savefig(FIG / "05_control_fuga.png")
    plt.close(fig)


def parroquias():
    t = pd.read_csv(M.SALIDAS / "parroquia_fuera_por_parroquia.csv")
    g = t.groupby(["parroquia", "escenario"]).agg(auc=("auc", "mean"), sd=("auc", "std"), torres=("torres", "first"),
                                                 origen=("origen", "first")).reset_index()
    orden = g[g.escenario == "E1_base"].sort_values("torres", ascending=False).parroquia.tolist() + \
        sorted(set(g.parroquia) - set(g[g.escenario == "E1_base"].parroquia))
    fig, ax = plt.subplots(figsize=(12, 5))
    w = 0.2
    for j, e in enumerate(M.ESCENARIOS):
        s = g[g.escenario == e].set_index("parroquia")
        xs = [orden.index(p) + (j - 1.5) * w for p in s.index]
        ax.bar(xs, s.auc, w, yerr=s.sd, color=COL[e], label=ETQ[e].replace("\n", " "), capsize=2)
    nt = g.drop_duplicates("parroquia").set_index("parroquia").torres
    ax.set_xticks(range(len(orden)))
    ax.set_xticklabels([f"{p}\n({int(nt[p])} torre{'s' if nt[p] != 1 else ''})" for p in orden], fontsize=7.5, rotation=40, ha="right")
    ax.axhline(0.5, color="k", lw=0.8)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("AUC dentro de la parroquia (parroquia fuera)")
    ax.set_title("Parroquia fuera: AUC por parroquia con torres (media ± desviación entre repeticiones). Las 8 últimas son las añadidas (solo E2 y E4)", fontsize=9.5)
    ax.legend(fontsize=8, ncol=4)
    fig.savefig(FIG / "06_parroquia_fuera.png")
    plt.close(fig)


def ocultas():
    o = pd.read_csv(M.SALIDAS / "torres_ocultas.csv")
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    for e in M.ESCENARIOS:
        x = np.sort(o[o.escenario == e].percentil_base.to_numpy())
        axs[0].plot(x, np.arange(1, len(x) + 1) / len(x), color=COL[e], label=ETQ[e].replace("\n", " "), lw=1.8)
    axs[0].set_xlabel("percentil de la torre escondida en la zona actual")
    axs[0].set_ylabel("fracción acumulada de torres")
    axs[0].set_title("Torres ocultas: distribución del percentil", fontsize=10)
    axs[0].legend(fontsize=8)
    for i, e in enumerate(M.ESCENARIOS):
        x = o[o.escenario == e].percentil_base
        for j, (u, c) in enumerate([(95, "#cfd8dc"), (90, "#90a4ae"), (80, "#546e7a")]):
            axs[1].bar(i + (j - 1) * 0.26, 100 * (x >= u).mean(), 0.25, color=c, label=f"top {100 - u} %" if i == 0 else None)
    axs[1].set_xticks(range(4))
    axs[1].set_xticklabels([ETQ[e] for e in M.ESCENARIOS], fontsize=8)
    axs[1].set_ylabel("% de torres escondidas encontradas")
    axs[1].set_title(f"Torres ocultas encontradas en el top 5/10/20 % ({o.groupby('escenario').size().iloc[0]} casos por escenario)", fontsize=10)
    axs[1].set_ylim(0, 100)
    axs[1].legend(fontsize=8, loc="upper left", ncol=3)
    fig.tight_layout()
    fig.savefig(FIG / "07_torres_ocultas.png")
    plt.close(fig)


def sitios():
    D = M.Datos()
    df = D.df
    fig, axs = plt.subplots(2, 2, figsize=(12, 10.5))
    for ax, e in zip(axs.ravel(), M.ESCENARIOS):
        prob = np.load(M.SALIDAS / f"prob_cv_{e}.npy").astype(float)
        m = D.actual if not M.ESCENARIOS[e][0] else np.ones(D.n, bool)
        ax.scatter(df.x[~m], df.y[~m], c="#e5e5e5", s=1.2, marker="s", linewidths=0, rasterized=True)
        rango = np.zeros(D.n)
        rango[m] = pd.Series(prob[m]).rank(pct=True).to_numpy() * 100
        ax.scatter(df.x[m], df.y[m], c=rango[m], s=1.6, marker="s", cmap="magma", vmin=0, vmax=100, linewidths=0, rasterized=True)
        t = df[(df.hay_radiobase == 1) & m]
        ax.scatter(t.x, t.y, marker="^", s=24, facecolors="none", edgecolors="cyan", linewidths=0.9)
        r = pd.read_csv(M.SALIDAS / f"sitios_recomendados_{e}.csv").merge(df[["id_celda", "x", "y"]], on="id_celda")
        ax.scatter(r.x, r.y, marker="*", s=140, c="#ffd54a", edgecolors="k", linewidths=0.7, zorder=5)
        ax.set_xlim(df.x.min() - 500, df.x.max() + 500)
        ax.set_ylim(df.y.min() - 500, df.y.max() + 500)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(ETQ[e].replace("\n", " ") + (" (gris = fuera del modelo)" if not M.ESCENARIOS[e][0] else ""), fontsize=10)
    fig.suptitle("Percentil de probabilidad fuera de bloque (media de la CV), torres (triángulos cian) y los 15 sitios recomendados\n"
                 "(estrellas; filtro de la sesión 5: déficit 4G ≥ 50 % y > 1 km de una torre; solo existe en la zona actual)", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "08_sitios_recomendados.png")
    plt.close(fig)


if __name__ == "__main__":
    que = sys.argv[1] if len(sys.argv) > 1 else "todas"
    FIG.mkdir(parents=True, exist_ok=True)
    for f in [mapa, criterio, metricas, parroquias, ocultas, sitios]:
        if que in ("todas", f.__name__):
            f()
