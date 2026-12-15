"""Figuras del ejemplo de entrenamiento de un árbol y un bosque (Sección 4.3.2 del Capítulo 4).

Lee etapa3_arbol_datos.json (generado por etapa3_arbol_datos.py) y genera:
    met_arbol_ronda.png       pliegue apartado y sorteo de pseudo-ausencias de una ronda
    met_arbol_bootstrap.png   muestra bootstrap del árbol 1
    met_arbol_corte.png       corte de la raíz con el índice de Gini
    met_arbol_real.png        primeros cinco niveles del árbol 1 y camino de la celda
    met_arbol_300.png         probabilidad de los 300 árboles y promedio acumulado
    met_arbol_40.png          probabilidad de los 40 bosques
    met_arbol_distribucion.png  distribución de la probabilidad en la zona
    met_arbol_gini.png        (a) mejor ganancia de cada variable en la raíz; (b) importancia de Gini del modelo final
    met_arbol_juguete.png     árbol de 2 variables y 3 niveles: (a) partición del plano; (b) diagrama
"""
import json

from matplotlib.colors import LinearSegmentedColormap
import geopandas as gpd
from matplotlib.patches import FancyBboxPatch, Rectangle

from etapa2_comun import *  # noqa: F401,F403
from etapa2_seleccion import ETIQ, GRUPO, COLOR

D = json.loads((FIG / "etapa3_arbol_datos.json").read_text(encoding="utf-8"))
AZUL, ROJO = "#2E75B6", "#C0392B"
CMAP = LinearSegmentedColormap.from_list("p1", ["#D6E6F5", "#F7F4EC", "#F2B8AE"])


def barras(ax, valores, resaltar=None, fmt="{:.3f}"):
    orden = sorted(valores, key=valores.get)
    y = np.arange(len(orden))
    cols = [COLOR[GRUPO[f]] for f in orden]
    ax.barh(y, [valores[f] for f in orden], color=cols, height=0.7,
            edgecolor=["black" if f == resaltar else "none" for f in orden], linewidth=1.0)
    ax.set_yticks(y, [ETIQ[f] for f in orden], fontsize=7.5)
    ax.set_ylim(-0.6, len(orden) - 0.4)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig_gini():
    gan = {f: v["mejor"]["ganancia"] for f, v in D["cortes"].items()}
    imp = {f: v * 100 for f, v in D["imp_final"].items()}
    fig = nueva_fig(4.3)
    a1, a2 = fig.subplots(1, 2)
    barras(a1, gan, resaltar=D["arbol"]["raiz"])
    a1.set_xlabel("Ganancia de Gini del mejor umbral")
    titulo(a1, "a", "Raíz del árbol 1")
    barras(a2, imp)
    a2.set_xlabel("Importancia de Gini (%)")
    titulo(a2, "b", "Modelo final")
    grupos = ["contexto urbano", "población", "relieve", "visibilidad", "PoI", "hidrografía"]
    fig.legend(handles=[Rectangle((0, 0), 1, 1, color=COLOR[g]) for g in grupos], labels=grupos,
               loc="outside lower center", ncol=6, fontsize=7.5, handlelength=1, columnspacing=1)
    guardar(fig, "met_arbol_gini.png")


def fig_juguete():
    j = D["juguete"]
    X, y, nd = np.array(j["x"]) / 1000, np.array(j["y"]), j["nodos"]
    fig = nueva_fig(3.5)
    a1, a2 = fig.subplots(1, 2, width_ratios=[1, 1.25])
    x0, x1 = 0, np.percentile(X[:, 0], 99.5) * 1.02
    y0, y1 = 0, np.percentile(X[:, 1], 99.5) * 1.02

    def rect(i, xa, xb, ya, yb):
        n = nd[i]
        if n["f"] is None:
            a1.add_patch(Rectangle((xa, ya), xb - xa, yb - ya, color=CMAP(n["p1"]), zorder=0))
            if yb - ya < 0.45:
                return
            a1.text((xa + xb) / 2, (ya + yb) / 2, f"{n['p1']:.2f}", ha="center", va="center", fontsize=8,
                    fontweight="bold", color=GRIS_OSC, zorder=4,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))
            return
        u = n["u"] / 1000
        if n["f"] == 0:
            a1.plot([u, u], [ya, yb], color="black", lw=0.9, zorder=3)
            rect(n["L"], xa, u, ya, yb), rect(n["R"], u, xb, ya, yb)
        else:
            a1.plot([xa, xb], [u, u], color="black", lw=0.9, zorder=3)
            rect(n["L"], xa, xb, ya, u), rect(n["R"], xa, xb, u, yb)

    rect(0, x0, x1, y0, y1)
    a1.scatter(*X[y == 0].T, s=3, color=AZUL, alpha=0.55, lw=0, zorder=2)
    a1.scatter(*X[y == 1].T, s=3, color=ROJO, alpha=0.7, lw=0, zorder=2)
    cx, cy = np.array(j["celda"]) / 1000
    a1.plot(cx, cy, marker="*", ms=11, color="#F2C14E", mec="black", mew=0.6, zorder=6)
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], ls="", marker="o", ms=4, color=AZUL),
                        Line2D([], [], ls="", marker="o", ms=4, color=ROJO),
                        Line2D([], [], ls="", marker="*", ms=9, color="#F2C14E", mec="black", mew=0.6),
                        Line2D([], [], color="#F2C14E", lw=3, alpha=0.6)],
               labels=["pseudo-ausencia", "positivo", "celda 19179", "camino de la celda 19179"],
               loc="outside lower center", ncol=4, fontsize=7.5)
    a1.set_xlim(x0, x1), a1.set_ylim(y0, y1)
    a1.set_xlabel("Distancia al centro de Cuenca (km)")
    a1.set_ylabel("Distancia al área urbana (km)")
    titulo(a1, "a", "Partición del plano")

    # diagrama
    a2.set_xlim(0, 8), a2.set_ylim(-0.3, 4.3)
    a2.axis("off")
    nombre = ["dist. centro", "dist. urbana"]
    pos = {0: (4, 3.7), 1: (2, 2.5), 8: (6, 2.5), 2: (1, 1.3), 5: (3, 1.3), 9: (5, 1.3), 12: (7, 1.3),
           3: (0.5, 0.1), 4: (1.5, 0.1), 6: (2.5, 0.1), 7: (3.5, 0.1), 10: (4.5, 0.1), 11: (5.5, 0.1),
           13: (6.5, 0.1), 14: (7.5, 0.1)}
    for i, (px, py) in pos.items():
        n = nd[i]
        if n["f"] is not None:
            for h, lado in ((n["L"], "sí"), (n["R"], "no")):
                hx, hy = pos[h]
                a2.annotate("", (hx, hy + 0.28), (px, py - 0.3),
                            arrowprops=dict(arrowstyle="-|>", color=GRIS, lw=0.7, mutation_scale=7))
                a2.text((px + hx) / 2 + (-0.12 if lado == "sí" else 0.12), (py + hy) / 2 + 0.05, lado,
                        fontsize=6.5, color=GRIS_OSC, ha="right" if lado == "sí" else "left")
            txt = f"{nombre[n['f']]}\n≤ {n['u'] / 1000:.2f} km"
            a2.text(px, py, txt, ha="center", va="center", fontsize=6.5,
                    bbox=dict(boxstyle="round,pad=0.25", fc=CMAP(n["p1"]), ec=GRIS_OSC, lw=0.6))
        else:
            a2.text(px, py, f"{n['p1']:.2f}\nn={n['n']}", ha="center", va="center", fontsize=6.3,
                    bbox=dict(boxstyle="round,pad=0.2", fc=CMAP(n["p1"]), ec="none"))
    # camino de la celda: raíz no (6.26 > 5.94) -> nodo 8: urbana 2.68 <= 4.39 sí -> 9: centro 6.26 <= 9.66 sí -> 10
    for a, b in ((0, 8), (8, 9), (9, 10)):
        (ax_, ay), (bx, by) = pos[a], pos[b]
        a2.plot([ax_, bx], [ay - 0.3, by + 0.28], color="#F2C14E", lw=3, alpha=0.6, zorder=0)
    titulo(a2, "b", "Diagrama del árbol")
    guardar(fig, "met_arbol_juguete.png")


def miles(v):
    return f"{v:,.0f}".replace(",", " ")


def fig_ronda():
    """Reparto de las celdas en la primera ronda que califica la celda de ejemplo."""
    df, R = cargar_dataset(), D["mapa_ronda"]
    lim = gpd.read_file(LIMITES).to_crs(CRS)
    x0, y0 = df.x.min() - 50, df.y.min() - 50
    nc, nf = int((df.x.max() - x0) // 100) + 1, int((df.y.max() - y0) // 100) + 1
    col = ((df.x - x0) // 100).astype(int).to_numpy()
    fil = ((df.y - y0) // 100).astype(int).to_numpy()
    cols = ["#EDEDED", "#C9DEF0", "#8C8C8C", "#F2C14E", ROJO, "#1B4F8A"]  # gris, 0 disp., franja, examen, 1, sorteado

    def imagen(capas):
        v = np.zeros(len(df), int)
        for clave, codigo in capas:
            v[R[clave]] = codigo
        m = np.full((nf, nc), np.nan)
        m[fil, col] = v
        return m

    fig = nueva_fig(3.4)
    ejes = fig.subplots(1, 2)
    capas = [[("neg_disp", 1), ("franja", 2), ("examen", 3), ("pos", 4)],
             [("neg_disp", 1), ("franja", 2), ("examen", 3), ("pos", 4), ("neg_sorteo", 5)]]
    from matplotlib.colors import ListedColormap
    for ax, c, letra, t in zip(ejes, capas, "ab", ["Pliegue apartado", "Sorteo de pseudo-ausencias"]):
        ax.imshow(imagen(c), origin="lower", extent=[x0, x0 + nc * 100, y0, y0 + nf * 100], cmap=ListedColormap(cols),
                  vmin=-0.5, vmax=5.5, interpolation="nearest")
        ax.plot(df.x[D["celda"]], df.y[D["celda"]], marker="*", ms=10, color="white", mec="black", mew=0.7)
        limpiar(ax)
        ax.set_aspect("equal")
        titulo(ax, letra, t)
    barra_escala(ejes[0], 5000, "5 km", y=0.02)
    nombres = ["sin etiqueta", "pseudo-ausencia disponible", "franja de 500 m", "pliegue apartado", "positivo",
               "pseudo-ausencia sorteada"]
    from matplotlib.lines import Line2D
    man = [Rectangle((0, 0), 1, 1, color=c) for c in cols]
    man.append(Line2D([], [], ls="", marker="*", ms=9, color="white", mec="black", mew=0.7))
    fig.legend(handles=man, labels=nombres + ["celda 19179"], loc="outside lower center", ncol=4, fontsize=7.5)
    guardar(fig, "met_arbol_ronda.png")


def fig_bootstrap():
    cuenta, y = np.array(D["filas"]["cuenta"]), np.array(D["filas"]["y"])
    n = len(cuenta)
    cols = ["#EDEDED", "#5B8DEF", "#8E5BD0", "#E8559B"]
    fig = nueva_fig(3.2)
    a1, a2 = fig.subplots(1, 2, width_ratios=[1.75, 1])
    ancho = 36
    for i in range(n):
        x, f = i % ancho, i // ancho
        a1.add_patch(Rectangle((x + 0.08, f + 0.08), 0.84, 0.84, fc=cols[min(cuenta[i], 3)],
                               ec=ROJO if y[i] else "none", lw=0.7))
    a1.set_xlim(0, ancho), a1.set_ylim(int(np.ceil(n / ancho)), 0)
    a1.set_aspect("equal")
    limpiar(a1)
    titulo(a1, "a", f"Las {n} filas de entrenamiento")
    h = D["bootstrap"]["hist"]
    vals = h[:5] + [sum(h[5:])]
    barras_ = a2.bar(["0", "1", "2", "3", "4", "5+"], vals, color=[GRIS_CLARO, cols[1], cols[2]] + [cols[3]] * 3)
    for r_, v in zip(barras_, vals):
        a2.text(r_.get_x() + r_.get_width() / 2, v + 4, str(v), ha="center", va="bottom", fontsize=8)
    a2.set_ylim(0, max(vals) * 1.15)
    a2.set_xlabel("Veces que se sorteó la fila")
    a2.set_ylabel("Filas")
    for sp in ("top", "right"):
        a2.spines[sp].set_visible(False)
    titulo(a2, "b", "Conteo")
    man = [Rectangle((0, 0), 1, 1, fc=c) for c in cols] + [Rectangle((0, 0), 1, 1, fc="white", ec=ROJO)]
    fig.legend(handles=man, labels=["no salió", "1 vez", "2 veces", "3 o más", "borde rojo: positivo"],
               loc="outside lower center", ncol=5, fontsize=7.5, handlelength=1)
    guardar(fig, "met_arbol_bootstrap.png")


def fig_corte():
    """Corte de la raíz: filas por clase, umbral elegido y ganancia de Gini de cada umbral."""
    df = cargar_dataset()
    R, cuenta, y = D["mapa_ronda"], np.array(D["filas"]["cuenta"]), np.array(D["filas"]["y"])
    ii = np.array(R["pos"] + R["neg_sorteo"])
    f = D["arbol"]["raiz"]
    v = df[f].to_numpy(float)[ii] / 1000
    c = D["cortes"][f]
    m = c["mejor"]
    u = m["umbral"] / 1000
    bordes = np.linspace(0, v.max() * 1.001, 60)
    h1 = np.histogram(v[y == 1], bordes, weights=cuenta[y == 1])[0]
    h0 = np.histogram(v[y == 0], bordes, weights=cuenta[y == 0])[0]
    fig = nueva_fig(4.3)
    a1, a2, a3 = fig.subplots(3, 1, height_ratios=[2.2, 1.1, 0.85])
    ancho = np.diff(bordes)[0] * 0.88
    cent = (bordes[:-1] + bordes[1:]) / 2
    a1.bar(cent, h1, ancho, color=ROJO, label="positivos")
    a1.bar(cent, -h0, ancho, color=AZUL, label="pseudo-ausencias")
    a1.axhline(0, color=GRIS_OSC, lw=0.5)
    a1.axvspan(0, u, color=GRIS_FONDO, zorder=0)
    a1.set_ylabel("Filas (bootstrap)")
    a1.yaxis.set_major_formatter(lambda t, _: f"{abs(t):.0f}")
    a1.legend(loc="upper right", fontsize=7.5)
    a1.set_ylim(-h0.max() * 1.1, max(h1.max(), h0.max()) * 1.15)
    tope = a1.get_ylim()[1]
    a1.text(u - 0.15, tope * 0.9, f"≤ {miles(m['umbral'])} hab: izquierda", ha="right", fontsize=8)
    a1.text(u + 0.15, tope * 0.9, "derecha", ha="left", fontsize=8)
    a2.plot(np.array(c["u"]) / 1000, c["g"], color=NARANJA, lw=1.3)
    a2.plot(u, m["ganancia"], "o", color="black", ms=4)
    a2.annotate(f"máximo = {m['ganancia']:.3f}", (u, m["ganancia"]), xytext=(10, 3), textcoords="offset points",
                fontsize=8, va="bottom")
    a2.set_ylabel("Ganancia de Gini")
    a2.set_ylim(0, m["ganancia"] * 1.3)
    a2.set_xlabel("Población a 1 km (miles de habitantes)")
    for ax in (a1, a2):
        ax.axvline(u, color="black", lw=0.9, ls="--")
        ax.set_xlim(0, bordes[-1])
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    a3.axis("off")
    a3.set_xlim(0, 3), a3.set_ylim(0, 1)
    cajas = [("Nodo izquierdo", f"{m['wl']:.0f} filas, {m['pl']:.0f} positivas ({100 * m['pl'] / m['wl']:.1f} %)\n"
                                f"Gini = {m['gl']:.3f}"),
             ("Nodo derecho", f"{m['wr']:.0f} filas, {m['pr']:.0f} positivas ({100 * m['pr'] / m['wr']:.1f} %)\n"
                              f"Gini = {m['gr']:.3f}"),
             ("Ganancia", f"{m['g_padre']:.3f} − {m['wl'] / m['W']:.3f} × {m['gl']:.3f}\n"
                          f"− {m['wr'] / m['W']:.3f} × {m['gr']:.3f} = {m['ganancia']:.3f}")]
    for k, (t, txt) in enumerate(cajas):
        a3.add_patch(FancyBboxPatch((k + 0.05, 0.08), 0.9, 0.84, boxstyle="round,pad=0,rounding_size=0.04",
                                    fc=GRIS_FONDO, ec=GRIS_CLARO, lw=0.6))
        a3.text(k + 0.5, 0.72, t, ha="center", va="center", fontsize=8.5, fontweight="bold")
        a3.text(k + 0.5, 0.36, txt, ha="center", va="center", fontsize=7.8, linespacing=1.4)
    guardar(fig, "met_arbol_corte.png")


def fig_real():
    """Primeros cinco niveles del árbol 1, de izquierda a derecha, con el camino de la celda."""
    nd = D["arbol_nodos"]
    camino = {c["nodo"] for c in D["arbol"]["camino"]}
    MAX = 4
    pos, hoja = {}, [0]

    def ubicar(i, prof):
        n = nd[i]
        if n["f"] is None or prof == MAX:
            yy = hoja[0]
            hoja[0] += 1
        else:
            yy = (ubicar(n["L"], prof + 1) + ubicar(n["R"], prof + 1)) / 2
        pos[i] = (prof, yy)
        return yy

    ubicar(0, 0)
    fig = nueva_fig(min(8.2, 0.43 * hoja[0] + 0.5))
    ax = fig.subplots()
    ax.axis("off")
    ax.set_xlim(-0.48, MAX + 0.48), ax.set_ylim(hoja[0] - 0.3, -0.9)
    for i, (px, py) in pos.items():
        n = nd[i]
        interno = n["f"] is not None and px < MAX
        if interno:
            for h, lado in ((n["L"], "sí"), (n["R"], "no")):
                hx, hy = pos[h]
                marcado = h in camino and i in camino
                xm = px + 0.5
                ax.plot([px + 0.41, xm, xm, hx - 0.41], [py, py, hy, hy], color="#E0A100" if marcado else GRIS_CLARO,
                        lw=2.4 if marcado else 0.7, zorder=0.6 if marcado else 0.3)
                ax.text(xm + 0.035, hy - 0.06, lado, fontsize=6.3, color=GRIS_OSC, va="bottom", ha="left")
        frac = f"n={n['w']:.0f} · {100 * n['p1']:.0f} % pos."
        if n["f"] is None:
            txt = f"HOJA\nprobabilidad {n['p1']:.2f}\n{frac}"
        else:
            um = n["u"]
            um = miles(um) if abs(um) >= 100 else f"{um:.1f}"
            txt = f"{ETIQ[n['f']]}\n≤ {um} ?\n{frac}" + (" …" if px == MAX else "")
        ax.text(px, py, txt, ha="center", va="center", fontsize=5.9, linespacing=1.25,
                bbox=dict(boxstyle="round,pad=0.25", fc=CMAP(n["p1"]),
                          ec="#E0A100" if i in camino else GRIS_CLARO, lw=1.8 if i in camino else 0.6))
    for k, t in enumerate(["raíz", "nivel 1", "nivel 2", "nivel 3", "nivel 4"]):
        ax.text(k, -0.75, t, ha="center", fontsize=8, color=GRIS_OSC)
    guardar(fig, "met_arbol_real.png")


def fig_300():
    notas = np.array(D["notas"])
    mapa = LinearSegmentedColormap.from_list("n", [AZUL, "#B9B3C4", ROJO])
    fig = nueva_fig(4.0)
    a1, a2 = fig.subplots(2, 1, height_ratios=[1, 1.15])
    x, f = np.arange(300) % 30, np.arange(300) // 30
    sc = a1.scatter(x, f, marker="^", s=62, c=notas, cmap=mapa, vmin=0, vmax=1, linewidths=0)
    a1.set_xlim(-0.7, 29.7), a1.set_ylim(9.7, -0.7)
    limpiar(a1)
    titulo(a1, "a", "Probabilidad que asigna cada árbol")
    fig.colorbar(sc, ax=a1, shrink=0.9, pad=0.01, aspect=14).ax.tick_params(labelsize=7.5)
    n = np.arange(1, 301)
    acum = np.cumsum(notas) / n
    a2.scatter(n, notas, s=6, c=notas, cmap=mapa, vmin=0, vmax=1, alpha=0.6, linewidths=0)
    a2.plot(n, acum, color="black", lw=1.4, label="promedio acumulado")
    a2.text(300, acum[-1] + 0.05, f"{acum[-1]:.3f}", ha="right", fontsize=8.5, fontweight="bold")
    a2.set_xlim(0, 303), a2.set_ylim(-0.04, 1.04)
    a2.set_xlabel("Número de árboles")
    a2.set_ylabel("Probabilidad")
    a2.legend(loc="lower right", bbox_to_anchor=(1, 0.08), fontsize=7.5)
    for sp in ("top", "right"):
        a2.spines[sp].set_visible(False)
    titulo(a2, "b", "Promedio al sumar árboles")
    guardar(fig, "met_arbol_300.png")


def fig_40():
    B = np.array(D["bosques"])
    M = np.c_[B, B.mean(axis=1)]
    mapa = LinearSegmentedColormap.from_list("m", ["#F7F4EC", "#F2C14E", "#D68910", "#A0331F"])
    fig = nueva_fig(1.9)
    ax = fig.subplots()
    xs = list(range(10)) + [10.35]
    for p in range(4):
        for r in range(11):
            val = M[p, r]
            ax.add_patch(Rectangle((xs[r] + 0.04, p + 0.06), 0.92, 0.88, fc=mapa(val),
                                   ec="black" if r == 10 else "none", lw=0.7))
            ax.text(xs[r] + 0.5, p + 0.5, f"{val:.3f}", ha="center", va="center", fontsize=7.5,
                    color="white" if val > 0.58 else "black", fontweight="bold" if r == 10 else "normal")
    ax.set_xlim(0, 11.4), ax.set_ylim(4, 0)
    ax.set_xticks([x + 0.5 for x in xs], [f"B{r + 1}" for r in range(10)] + ["media"], fontsize=7.5)
    ax.xaxis.tick_top()
    ax.set_yticks(np.arange(4) + 0.5, [f"Reparto {p + 1}" for p in range(4)], fontsize=8)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlabel(f"Promedio de los 40 bosques = {B.mean():.3f}", fontsize=9, fontweight="bold")
    guardar(fig, "met_arbol_40.png")


def fig_distribucion():
    prob = pd.read_csv(MET / "pipeline" / "sesion_3_fuera_de_bloque" / "salidas" / "prediccion_celdas.csv").prob_sitio
    corte = np.quantile(prob, 0.9)
    fig = nueva_fig(2.5)
    ax = fig.subplots()
    n, bordes, parches = ax.hist(prob, bins=np.linspace(0, 1, 51), color=GRIS_CLARO, edgecolor="white", lw=0.4)
    for p_, b0 in zip(parches, bordes[:-1]):
        if b0 + 0.01 >= corte:
            p_.set_facecolor(NARANJA)
    ax.axvline(corte, color="black", lw=0.9, ls="--")
    ax.text(corte + 0.01, n.max() * 0.9, f"percentil 90 = {corte:.3f}\n(10 % superior)", fontsize=8, va="top")
    v = prob[D["celda"]]
    ax.axvline(v, color=AZUL, lw=0.9)
    ax.text(v - 0.01, n.max() * 0.6, f"celda 19179\n{v:.3f}", color=AZUL, fontsize=8, ha="right")
    ax.set_xlim(0, 1)
    ax.set_xlabel("Probabilidad fuera de bloque")
    ax.set_ylabel("Número de celdas")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    guardar(fig, "met_arbol_distribucion.png")
    print("corte p90", corte)


def fig_ensamble():
    """(a) Promedio acumulado de los 300 árboles; (b) probabilidad de los 40 bosques por reparto."""
    notas = np.array(D["notas"])
    mapa = LinearSegmentedColormap.from_list("n", [AZUL, "#B9B3C4", ROJO])
    fig = nueva_fig(2.9)
    a1, a2 = fig.subplots(1, 2, width_ratios=[1.45, 1])
    n = np.arange(1, 301)
    acum = np.cumsum(notas) / n
    a1.scatter(n, notas, s=5, c=notas, cmap=mapa, vmin=0, vmax=1, alpha=0.6, linewidths=0)
    a1.plot(n, acum, color="black", lw=1.4)
    a1.text(298, acum[-1] + 0.06, f"promedio = {acum[-1]:.3f}", ha="right", fontsize=8, fontweight="bold")
    a1.set_xlim(0, 303), a1.set_ylim(-0.04, 1.04)
    a1.set_xlabel("Número de árboles")
    a1.set_ylabel("Probabilidad")
    titulo(a1, "a", "300 árboles de un bosque")
    B = np.array(D["bosques"])
    for p in range(4):
        a2.scatter(np.full(10, p + 1) + np.linspace(-0.18, 0.18, 10), B[p], s=11, color=NARANJA, zorder=3)
        a2.plot([p + 0.7, p + 1.3], [B[p].mean()] * 2, color=GRIS_OSC, lw=1.2)
    a2.axhline(B.mean(), color=ROJO, lw=1.1, ls="--")
    a2.text(4.45, B.mean() + 0.012, f"{B.mean():.3f}", color=ROJO, fontsize=8, ha="center", va="bottom")
    a2.set_xticks([1, 2, 3, 4])
    a2.set_xlim(0.5, 4.75)
    a2.set_xlabel("Reparto de los bloques")
    a2.set_ylabel("Probabilidad del bosque")
    titulo(a2, "b", "40 bosques")
    for ax in (a1, a2):
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    guardar(fig, "met_arbol_ensamble.png")


if __name__ == "__main__":
    fig_ronda()
    fig_bootstrap()
    fig_corte()
    fig_gini()
    fig_juguete()
    fig_real()
    fig_300()
    fig_40()
    fig_distribucion()
    fig_ensamble()
