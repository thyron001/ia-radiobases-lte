"""Ajusta los parámetros físicos de la simulación para parecerse a los polígonos reales de Claro.

Búsqueda por coordenadas sobre: ancho de haz horizontal, atenuación máxima del diagrama, tilt y ancho de
haz vertical, y desfase en dB por banda. Los umbrales de los 3 niveles se optimizan solos en cada
evaluación (IoU máximo). Se ajusta con la mitad de las estructuras y se prueba con la otra mitad.
Salida: salidas/parametros_calibrados.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibracion as k  # noqa: E402

b = k.Banco()
perd = b.perdidas()
codigos = sorted(b.sit.codigo)
d = np.stack([np.hypot(b.X - s.x, b.Y - s.y) for _, s in b.sit.iterrows()])
dueno = np.argmin(d, axis=0)
ajuste_idx = [i for i, c in enumerate(b.sit.codigo) if codigos.index(c) % 2 == 0]
ajuste = np.isin(dueno, ajuste_idx)
prueba = ~ajuste

ESPACIO = {
    "bw_h": [45, 65, 90, 120, 180, 360],
    "att_max": [12, 20, 25, 30, 40],
    "bw_v": [0, 4, 6.5, 9, 13],
    "tilt": [0, 2, 4, 6, 8, 10],
    "o700": [-6, -3, 0, 3, 6],
    "o1900": [-6, -3, 0, 3, 6],
    "oAWS": [-6, -3, 0, 3, 6],
}
P = {"bw_h": 65, "att_max": 25, "bw_v": 0, "tilt": 0, "o700": 0, "o1900": 0, "oAWS": 0}


def prx(p):
    return b.prx(perd, bw_h=p["bw_h"], att_max=p["att_max"], bw_v=p["bw_v"], tilt=p["tilt"],
                 off_banda={"700": p["o700"], "1900": p["o1900"], "AWS": p["oAWS"]})


def obj(p, celdas):
    r = k.evaluar_rapido(b, prx(p), celdas)
    return float(np.mean([r[n][0] for n in (3, 2, 1)])), r


mejor, _ = obj(P, ajuste)
print("inicio", round(mejor, 4), flush=True)
for vuelta in range(3):
    cambio = False
    for nombre, vals in ESPACIO.items():
        for v in vals:
            q = dict(P); q[nombre] = v
            if nombre == "bw_v" and v == 0:
                q["tilt"] = 0
            s, _ = obj(q, ajuste)
            if s > mejor + 1e-4:
                mejor, P, cambio = s, q, True
        print(f" vuelta {vuelta+1} {nombre:7s} -> {P[nombre]}  (objetivo {mejor:.4f})", flush=True)
    if not cambio:
        break

# umbrales ajustados en el conjunto de ajuste y prueba con sitios no vistos
_, r_aj = obj(P, ajuste)
umb = {n: r_aj[n][1] for n in (3, 2, 1)}
pr = prx(P)
base = prx({"bw_h": 65, "att_max": 25, "bw_v": 0, "tilt": 0, "o700": 0, "o1900": 0, "oAWS": 0})


def iou_con_umbral(p_, celdas, u, n):
    m = b.mask & celdas
    r, s = (b.nivel >= n) & m, (p_ >= u) & m
    tp = (r & s).sum()
    return tp / max((r | s).sum(), 1)


r_base = k.evaluar_rapido(b, base, ajuste)
tab = {}
for nom, p_, uu in (("calibrado", pr, umb), ("base 65° sin tilt", base, {n: r_base[n][1] for n in (3, 2, 1)})):
    tab[nom] = {"ajuste": {int(n): float(iou_con_umbral(p_, ajuste, uu[n], n)) for n in (3, 2, 1)},
                "prueba": {int(n): float(iou_con_umbral(p_, prueba, uu[n], n)) for n in (3, 2, 1)},
                "umbrales": {int(n): uu[n] for n in (3, 2, 1)}}
print(json.dumps(tab, indent=1))
# reajuste final con todas las celdas
r_all = k.evaluar_rapido(b, pr)
final = {"parametros": P, "umbrales_dbm_alta_media_baja": [r_all[3][1], r_all[2][1], r_all[1][1]],
         "iou_todas_las_celdas": {"alta": r_all[3][0], "alta+media": r_all[2][0], "total": r_all[1][0]},
         "validacion_cruzada": tab}
(Path(__file__).resolve().parents[1] / "salidas" / "parametros_calibrados.json").write_text(
    json.dumps(final, indent=1), encoding="utf-8")
print("FINAL", json.dumps(final["parametros"]), final["umbrales_dbm_alta_media_baja"], final["iou_todas_las_celdas"])
