"""Vías (OSM, sesión 5), lugares de interés y parroquias -> vias.json y parroquias.json (static/visor/), que mapa.js dibuja.

Coordenadas en el marco del mapa del visor (caja de 1025 x 720 en Mercator), en enteros de 1/50 de píxel
(unos 0,6 m); cada vía guarda su primer punto y las diferencias siguientes.

Uso:  python tools/visor/generadores/prep_vias.py
"""
import glob
import json
import math
from pathlib import Path

import geopandas as gpd
import pandas as pd

AQUI = Path(__file__).resolve().parent
APP = AQUI.parents[2]
RAIZ = APP.parent
VIAS = RAIZ / "Metodologia/pipeline/sesion_5_con_vias/datos/vias_osm.gpkg"
PARR = RAIZ / "Metodologia/pipeline/sesion_2_modelo_final_S16/salidas/mapas/modelo_final.html"   # mismos polígonos que prep_sat4
POI = RAIZ / "Metodologia/Puntos de Interes"
CLASE = {}
for i, tipos in enumerate(["motorway trunk primary", "secondary tertiary", "residential unclassified living_street",
                           "service track pedestrian", "footway path steps cycleway bridleway"]):
    for t in tipos.split():
        CLASE[t] = CLASE[t + "_link"] = i
CATS = ["residencial/barrio", "culto", "recreación/deporte", "educación", "turismo", "comercio", "servicios públicos", "salud", "transporte"]
U, ANCHO, ALTO = 50, 1025, 720
lo0, la0, lo1, la1 = json.loads((AQUI / "sat_meta.json").read_text(encoding="utf-8"))["bounds"]
merc = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2))
m0, m1 = merc(la0), merc(la1)
px = lambda lo, la: (round((lo - lo0) / (lo1 - lo0) * ANCHO * U), round((m1 - merc(la)) / (m1 - m0) * ALTO * U))
MENORES = {"de", "del", "la", "las", "los", "y", "el", "en", "a"}


def titulo(s):
    """Los nombres escritos en mayúsculas pasan a mayúscula inicial."""
    s = " ".join(str(s).split())
    if not s.isupper() or len(s) < 5:
        return s[:1].upper() + s[1:]
    p = [w if i and w in MENORES else w[:1].upper() + w[1:] for i, w in enumerate(s.lower().split())]
    return " ".join(p)


def main():
    v = gpd.read_file(VIAS)
    v = v[v["highway"].isin(CLASE)].copy()
    v["geometry"] = v.geometry.simplify(1.0)        # metros
    v = v.to_crs(4326)
    nombres, idx, vias = [], {}, []
    for t, n, g in zip(v["highway"], v["name"], v.geometry):
        k = -1
        if isinstance(n, str) and n.strip().upper() not in ("", "SN", "S/N", "S.N", "S.N."):
            n = titulo(n)
            k = idx.setdefault(n, len(nombres))
            if k == len(nombres):
                nombres.append(n)
        for linea in getattr(g, "geoms", [g]):
            if linea.geom_type == "Polygon":
                linea = linea.exterior
            if linea.geom_type not in ("LineString", "LinearRing"):
                continue
            pts = [px(*c[:2]) for c in linea.coords]
            d = [*pts[0]]
            for a, b in zip(pts, pts[1:]):
                if a != b:
                    d += [b[0] - a[0], b[1] - a[1]]
            if len(d) > 2:
                vias.append([CLASE[t], k, d])
    vias.sort(key=lambda w: -w[0])                  # las principales se dibujan al final, encima
    p = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(POI / "*/poi_limpio.csv")))])
    lug = [[*px(lo, la), CATS.index(c), titulo(n)] for lo, la, c, n in zip(p["lon"], p["lat"], p["categoria"], p["nombre"])
           if isinstance(n, str) and lo == lo and la == la]
    sal = APP / "static/visor/vias.json"
    sal.write_text(json.dumps(dict(u=U, n=nombres, v=vias, p=lug), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    s = PARR.read_text(encoding="utf-8")
    fs = json.JSONDecoder().raw_decode(s[s.index("PARR=") + 5:])[0]["features"]
    p = gpd.GeoDataFrame.from_features(fs, crs=4326).to_crs(32717)
    p["geometry"] = p.geometry.simplify(3)
    p = p.to_crs(4326)
    parr = {n: [[v for c in r.coords for v in px(*c[:2])] for q in getattr(g, "geoms", [g]) for r in (q.exterior, *q.interiors)]
            for n, g in zip(p["parroquia"], p.geometry)}
    sp = APP / "static/visor/parroquias.json"
    sp.write_text(json.dumps(dict(u=U, p=parr), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(parr), "parroquias", sp.stat().st_size)
    print(len(vias), "vías", len(nombres), "nombres", len(lug), "lugares", sal.stat().st_size)


if __name__ == "__main__":
    main()
