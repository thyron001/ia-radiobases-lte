"""Vista «Lo ganado»: toda la cobertura de las estaciones nuevas, sin considerar la actual.

Pinta los niveles ITM de los sitios recomendados solos (nuevo_* de tools/cobertura_propuesta_itm.py), sin recortar a la
zona, en static/visor/ganancia_*.png y .webp. Agrega a cifras.json, por operadora y parroquia, el % de la zona (solo) y
los km² (km_solo) que tendrían 4G útil solo con esas estaciones. Se corre después de prep_sat4.py:
    python tools/visor/generadores/solo_nuevas.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from shapely.geometry import shape

from paleta import pintar

AQUI = Path(__file__).resolve().parent
APP = AQUI.parents[2]
MAPA = APP.parent / "Metodologia/pipeline/sesion_2_modelo_final_S16/salidas/mapas/modelo_final.html"
W, H = 1800, 1264                      # mismo marco que prep_sat4: el doble de la zona
lo0, la0, lo1, la1 = json.loads((AQUI / "sat_meta.json").read_text(encoding="utf-8"))["bounds"]
my = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2))
dl, dm = lo1 - lo0, my(la1) - my(la0)


def mascara(geoms):
    px = lambda lo, la: ((lo - lo0 + dl / 2) / (2 * dl) * W, (my(la1) + dm / 2 - my(la)) / (2 * dm) * H)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for g in geoms:
        for p in getattr(g, "geoms", [g]):
            d.polygon([px(*c[:2]) for c in p.exterior.coords], fill=1)
            for h in p.interiors:
                d.polygon([px(*c[:2]) for c in h.coords], fill=0)
    return np.array(im) > 0


def main():
    itm = np.load(APP / "tools/salidas/cobertura_propuesta_itm.npz")
    yy, xx = np.mgrid[0:H, 0:W]
    lat = np.degrees(2 * np.arctan(np.exp(my(la1) + dm / 2 - (yy + .5) / H * 2 * dm)) - np.pi / 2)
    X, Y = Transformer.from_crs(4326, 32717, always_xy=True).transform(lo0 - dl / 2 + (xx + .5) / W * 2 * dl, lat)
    c = float(itm["celda"])
    j, i = np.floor((X - float(itm["x0"])) / c).astype(int), np.floor((float(itm["y1"]) - Y) / c).astype(int)
    niv = {}
    for op, capa in (("claro", "claro"), ("tigo", "movistar"), ("cnt", "cnt")):
        g = itm[f"nuevo_{capa}"]
        ok = (i >= 0) & (i < g.shape[0]) & (j >= 0) & (j < g.shape[1])
        niv[op] = np.zeros((H, W), np.uint8)
        niv[op][ok] = g[i[ok], j[ok]]
    niv["todas"] = np.maximum.reduce(list(niv.values()))

    s = MAPA.read_text(encoding="utf-8")
    leer = lambda n: json.JSONDecoder().raw_decode(s[s.index(n) + len(n):])[0]["features"]
    zona = mascara([shape(f["geometry"]) for f in leer("const ZONA=")])
    parr = {f["properties"]["parroquia"]: mascara([shape(f["geometry"])]) & zona for f in leer("PARR=")}
    km2 = (2 * dl * 111320 * math.cos(math.radians((la0 + la1) / 2)) / W) ** 2 / 1e6
    cif = json.loads((AQUI / "cifras.json").read_text(encoding="utf-8"))
    for op, n in niv.items():
        for ext, k in (("png", dict(optimize=True)), ("webp", dict(lossless=True, method=6))):
            pintar(n, op).save(APP / f"static/visor/ganancia_{op}.{ext}", **k)
        poner = lambda d, m: d.update(solo=round(100 * ((n >= 2) & m).sum() / m.sum(), 1), km_solo=round(((n >= 2) & m).sum() * km2, 1))
        poner(cif["ops"][op], zona)
        for p in cif["ops"][op]["parr"]:
            poner(p, parr[p["n"]])
        print(op, "km² baja, media, alta =", [round((n == v).sum() * km2, 1) for v in (1, 2, 3)],
              "| en la zona, 4G útil:", cif["ops"][op]["solo"], "%", cif["ops"][op]["km_solo"], "km²", "| con hoy:", cif["ops"][op]["despues"], "%")
    (AQUI / "cifras.json").write_text(json.dumps(cif, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
