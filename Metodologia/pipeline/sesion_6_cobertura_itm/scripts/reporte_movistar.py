"""Repite la comparación real vs ITM para Movistar (OTECEL).

Movistar solo reporta un sector representativo por estación (y 700/1900 MHz comparten antena según
Notion); los demás sectores no tienen azimut. Se prueban tres supuestos y se compara cuál se parece más:
  sint120          3 sectores por estación, a 120° del reportado, misma antena/altura/potencia
  solo_reportado   solo el sector que Movistar sí reportó
  omni             el supuesto sint120 pero con diagrama omnidireccional (360°)
Salidas en salidas/: comparacion_movistar_*.png, sensibilidad_movistar.csv
"""
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import calibracion as k  # noqa: E402
import comparar_visual as v  # noqa: E402

SAL = AQUI.parent / "salidas"
filas, cache = [], {}
for nombre, csv, kw in (("3 sectores a 120° (supuesto)", "movistar_sectores_sint120.csv", dict(bw_h=65)),
                        ("3 sectores a 120° (supuesto)", "movistar_sectores_sint120.csv", dict(bw_h=90)),
                        ("solo el sector reportado", "movistar_sectores_solo_reportado.csv", dict(bw_h=65)),
                        ("solo el sector reportado", "movistar_sectores_solo_reportado.csv", dict(bw_h=90)),
                        ("3 sectores, omnidireccional", "movistar_sectores_sint120.csv", dict(bw_h=360))):
    b = cache.setdefault(csv, k.Banco("movistar", sect_csv=csv))
    perd = b.perdidas()
    r = k.evaluar_rapido(b, b.prx(perd, **kw))
    filas.append(dict(supuesto=nombre, haz=kw["bw_h"], iou_alta=r[3][0], iou_alta_media=r[2][0], iou_total=r[1][0],
                      umb_alta=r[3][1], umb_media=r[2][1], umb_baja=r[1][1]))
    print(filas[-1], flush=True)
df = pd.DataFrame(filas).round(3)
df.to_csv(SAL / "sensibilidad_movistar.csv", index=False)

# las diferencias entre supuestos son de milésimas: se fija el físicamente más defendible
mejor = df[(df.supuesto.str.startswith("3 sectores a")) & (df.haz == 90)].iloc[0]
print("elegido:", dict(mejor))
csv = "movistar_sectores_sint120.csv" if mejor.supuesto.startswith("3 sectores a") else "movistar_sectores_solo_reportado.csv"
b = cache[csv]; perd = b.perdidas()
prx = b.prx(perd, bw_h=mejor.haz)
r = k.evaluar_rapido(b, prx)
umb = (r[3][1], r[2][1], r[1][1])
sim = v.clasificar(prx, umb)
print("celdas evaluadas:", int(b.mask.sum()), "cubiertas reales:", int(((b.nivel > 0) & b.mask).sum()), "estructuras:", len(b.sit))
mt = v.figura(b, sim, f"Movistar: real vs simulada con ITM ({mejor.supuesto}, haz {mejor.haz:.0f}°). Umbrales {umb[0]:.0f}/{umb[1]:.0f}/{umb[2]:.0f} dBm",
              SAL / "comparacion_movistar_zona.png")
v.figura_niveles(b, prx, sim, umb, SAL / "comparacion_movistar_niveles.png")
ev = b.sit[b.sit.codigo.isin(["S2021", "S3017", "S3430"])]
cx, cy = ev.x.mean(), ev.y.mean()
v.figura(b, sim, "Movistar en El Valle: real vs simulada", SAL / "comparacion_movistar_el_valle.png",
         recorte=(cx - 5500, cx + 5500, cy - 4500, cy + 4500))
print({a: {m_: round(float(x), 3) for m_, x in d.items()} for a, d in mt.items() if isinstance(d, dict)}, mt["acuerdo_exacto"], mt["acuerdo_pm1"])
