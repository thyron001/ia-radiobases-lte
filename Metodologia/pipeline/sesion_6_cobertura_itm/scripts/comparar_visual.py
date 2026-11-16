"""Figura de comparación: cobertura real de ARCOTEL (Claro) contra la simulada con ITM.

Paneles: (1) real, (2) simulada, (3) coincidencia por celda. Se dibujan solo las celdas evaluadas
(zona de estudio, atendidas por las estructuras de Claro documentadas).
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

COL = ["#ffffff", "#f08080", "#7ec8f5", "#7fe08a"]   # fuera, baja, media, alta (como el mapa de Claro)
NOMBRES = ["sin cobertura", "baja", "media", "alta"]


def clasificar(prx, umbrales):
    """umbrales = (alta, media, baja) en dBm; devuelve 0..3."""
    n = np.zeros(prx.shape, dtype=np.int8)
    for k, u in zip((1, 2, 3), (umbrales[2], umbrales[1], umbrales[0])):
        n[prx >= u] = k
    return n


def metricas(b, sim_n):
    m = b.mask
    out = {}
    for n, nombre in ((3, "alta"), (2, "alta+media"), (1, "cobertura total")):
        r, s = (b.nivel >= n) & m, (sim_n >= n) & m
        tp, fp, fn = (r & s).sum(), (~r & s).sum(), (r & ~s).sum()
        out[nombre] = dict(iou=tp / max(tp + fp + fn, 1), recall=tp / max(tp + fn, 1),
                           precision=tp / max(tp + fp, 1), real_km2=r.sum() * 0.01, sim_km2=s.sum() * 0.01)
    out["acuerdo_exacto"] = float(((b.nivel == sim_n) & m).sum() / m.sum())
    out["acuerdo_pm1"] = float(((np.abs(b.nivel.astype(int) - sim_n.astype(int)) <= 1) & m).sum() / m.sum())
    return out


def figura(b, sim_n, titulo, salida, recorte=None):
    """recorte = (xmin, xmax, ymin, ymax) en UTM, o None para toda la zona evaluada."""
    m = b.mask
    ext = (b.x0, b.x0 + b.w * 100.0, b.y1 - b.h * 100.0, b.y1)
    if recorte is None:
        ys, xs = np.nonzero(m)
        recorte = (b.x0 + xs.min() * 100 - 500, b.x0 + (xs.max() + 1) * 100 + 500,
                   b.y1 - (ys.max() + 1) * 100 - 500, b.y1 - ys.min() * 100 + 500)
    real = np.where(m, b.nivel, 0)
    sim = np.where(m, sim_n, 0)
    cm = ListedColormap(COL)
    fig, ax = plt.subplots(1, 3, figsize=(21, 7.6))
    for a, d, t in ((ax[0], real, f"Real (ARCOTEL / {b.op.capitalize()})"), (ax[1], sim, "Simulada (ITM)")):
        a.imshow(np.where(m, d, np.nan), cmap=cm, vmin=0, vmax=3, extent=ext, interpolation="nearest")
        a.set_title(t, fontsize=13)
    # coincidencia
    r_t, s_t = (b.nivel > 0), (sim_n > 0)
    c = np.full(m.shape, np.nan)
    c[m & r_t & s_t] = 1          # ambos cubren
    c[m & ~r_t & ~s_t] = 0        # ambos sin cobertura
    c[m & ~r_t & s_t] = 2         # simulada de más
    c[m & r_t & ~s_t] = 3         # simulada de menos
    cm2 = ListedColormap(["#e8e8e8", "#3b9c5a", "#e6862a", "#2b5fb0"])
    ax[2].imshow(c, cmap=cm2, vmin=0, vmax=3, extent=ext, interpolation="nearest")
    ax[2].set_title("Coincidencia de cobertura (cualquier nivel)", fontsize=13)
    for a in ax:
        a.plot(b.sit.x, b.sit.y, "k^", ms=6, mec="white", mew=0.8)
        a.set_xlim(recorte[0], recorte[1]); a.set_ylim(recorte[2], recorte[3])
        a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
    h1 = [Patch(fc=COL[i], ec="grey", label=NOMBRES[i]) for i in (3, 2, 1, 0)]
    ax[0].legend(handles=h1, loc="lower left", fontsize=9, title="nivel")
    h2 = [Patch(fc="#3b9c5a", label="ambas cubren"), Patch(fc="#e6862a", label="simulada de más"),
          Patch(fc="#2b5fb0", label="simulada de menos"), Patch(fc="#e8e8e8", label="ambas sin cobertura")]
    ax[2].legend(handles=h2, loc="lower left", fontsize=9)
    mt = metricas(b, sim_n)
    fig.suptitle(titulo + "\n" + "  |  ".join(
        f"{k}: IoU {v['iou']:.2f}" for k, v in mt.items() if isinstance(v, dict))
        + f"  |  acuerdo exacto de nivel {mt['acuerdo_exacto']:.0%}, ±1 nivel {mt['acuerdo_pm1']:.0%}", fontsize=13)
    fig.tight_layout()
    fig.savefig(salida, dpi=110)
    plt.close(fig)
    return mt


def figura_niveles(b, prx, sim, umb, salida):
    """Matriz de confusión (real vs simulado) y distribución de la señal simulada por nivel real."""
    m = b.mask
    conf = np.zeros((4, 4), dtype=int)
    for i in range(4):
        for j in range(4):
            conf[i, j] = ((b.nivel == i) & (sim == j) & m).sum()
    fig, ax = plt.subplots(1, 2, figsize=(14, 5.6))
    nom = ["sin cob.", "baja", "media", "alta"]
    pct = conf / conf.sum(axis=1, keepdims=True)
    im = ax[0].imshow(pct, cmap="Blues", vmin=0, vmax=1)
    for i in range(4):
        for j in range(4):
            ax[0].text(j, i, f"{pct[i,j]:.0%}\n({conf[i,j]})", ha="center", va="center",
                       color="white" if pct[i, j] > .5 else "black", fontsize=10)
    ax[0].set_xticks(range(4)); ax[0].set_xticklabels(nom); ax[0].set_yticks(range(4)); ax[0].set_yticklabels(nom)
    ax[0].set_xlabel("nivel simulado"); ax[0].set_ylabel("nivel real")
    ax[0].set_title("Matriz de confusión (fila = real, % de celdas)")
    datos = [np.clip(prx[m & (b.nivel == n)], -90, None) for n in (0, 1, 2, 3)]
    bp = ax[1].boxplot(datos, tick_labels=nom, showfliers=False, patch_artist=True)
    for pch, c in zip(bp["boxes"], COL):
        pch.set_facecolor(c)
    for u, lab in zip(umb, ("alta", "media", "baja")):
        ax[1].axhline(u, ls="--", c="k", lw=.8); ax[1].text(4.45, u, f" umbral {lab}\n {u:.0f} dBm", va="center", fontsize=8)
    ax[1].set_xlabel("nivel real (ARCOTEL)"); ax[1].set_ylabel("potencia simulada (dBm)")
    ax[1].set_title("Señal simulada dentro de cada nivel real")
    ax[1].set_xlim(0.4, 5.3)
    fig.tight_layout(); fig.savefig(salida, dpi=110); plt.close(fig)

