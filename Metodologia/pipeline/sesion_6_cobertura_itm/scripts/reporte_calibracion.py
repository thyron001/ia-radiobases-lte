"""Genera las figuras y tablas de la comparación cobertura real (ARCOTEL/Claro) vs simulada (ITM).

Salidas en salidas/: comparacion_claro_zona.png, comparacion_claro_el_valle.png,
comparacion_claro_niveles.png, sensibilidad_claro.csv
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import calibracion as k  # noqa: E402
import comparar_visual as v  # noqa: E402

SAL = AQUI.parent / "salidas"
b = k.Banco()
perd = b.perdidas()
CONF = dict(bw_h=90)

# ---- configuración final y umbrales
prx = b.prx(perd, **CONF)
r = k.evaluar_rapido(b, prx)
umb = (r[3][1], r[2][1], r[1][1])
sim = v.clasificar(prx, umb)
print("umbrales (alta, media, baja) dBm:", [round(u, 1) for u in umb])

mt = v.figura(b, sim, f"Claro: real vs simulada con ITM (DEM 30 m, 4 bandas, haz 90°). Umbrales {umb[0]:.0f}/{umb[1]:.0f}/{umb[2]:.0f} dBm",
              SAL / "comparacion_claro_zona.png")
ev = b.sit[b.sit.codigo.isin(["S1394", "S2680", "S3825"])]
cx, cy = ev.x.mean(), ev.y.mean()
v.figura(b, sim, "Claro en El Valle: real vs simulada", SAL / "comparacion_claro_el_valle.png",
         recorte=(cx - 5500, cx + 5500, cy - 4500, cy + 4500))
pd.Series({f"{a}_{m}": mt[a][m] for a in ("alta", "alta+media", "cobertura total")
           for m in ("iou", "recall", "precision", "real_km2", "sim_km2")}).to_csv(SAL / "metricas_finales_claro.csv")

v.figura_niveles(b, prx, sim, umb, SAL / "comparacion_claro_niveles.png")

# ---- sensibilidad (todo recombinado desde la misma caché de pérdidas)
filas = []
def reg(grupo, nombre, p):
    rr = k.evaluar_rapido(b, p)
    filas.append(dict(grupo=grupo, config=nombre, iou_alta=rr[3][0], iou_alta_media=rr[2][0], iou_total=rr[1][0],
                      umb_alta=rr[3][1], umb_media=rr[2][1], umb_baja=rr[1][1]))
for bandas in [("700",), ("850",), ("1900",), ("AWS",), ("700", "850"), ("700", "850", "1900", "AWS")]:
    reg("bandas", "+".join(bandas), b.prx(perd, bandas=bandas))
for bw in (45, 65, 90, 120, 180, 360):
    reg("ancho de haz horizontal", f"{bw} grados", b.prx(perd, bw_h=bw))
for tilt in (0, 3, 6, 9):
    reg("tilt (bw vertical 6.5)", f"{tilt} grados", b.prx(perd, bw_h=90, tilt=tilt, bw_v=6.5))
for tag, etq in (("hrx5", "altura Rx 5 m"), ("hrx10", "altura Rx 10 m"), ("rel10", "confiabilidad 10%"), ("rel90", "confiabilidad 90%"),
                 ("clima5", "clima 5"), ("clima1", "clima 1"), ("dem90", "DEM 90 m"), ("dem150", "DEM 150 m")):
    if (SAL / f"cache_perdidas_{tag}.npz").exists():
        reg("modelo ITM / terreno", etq, b.prx(b.perdidas(tag=tag), bw_h=90))
reg("modelo ITM / terreno", "base (DEM 30 m, Rx 1.5 m, conf. 50%, clima 2)", b.prx(perd, bw_h=90))
pd.DataFrame(filas).round(3).to_csv(SAL / "sensibilidad_claro.csv", index=False)
print(pd.DataFrame(filas).round(2).to_string(index=False))
print({a: {m_: round(float(x), 3) for m_, x in d.items()} for a, d in mt.items() if isinstance(d, dict)}, mt["acuerdo_exacto"], mt["acuerdo_pm1"])
