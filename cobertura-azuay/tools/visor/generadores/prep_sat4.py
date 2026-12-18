"""Cobertura propuesta con ITM (sesión 6 calibrada) en los sitios recomendados, ganancia y cifras.

Marco: el mismo de prep_sat2 (satélite ampliado, 2x la zona). Niveles: 0 sin, 1 baja, 2 media, 3 alta.
Se reemplaza cuando exista la corrida ITM de los sitios recomendados.
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw
import geopandas as gpd

OUT, GPKG, SRC, DATA, NPZ = sys.argv[1:6]
ITM = np.load(NPZ)
from pyproj import Transformer
TR = Transformer.from_crs(4326, 32717, always_xy=True)
meta = json.load(open(f"{OUT}/sat_meta.json", encoding="utf-8"))
lo0, la0, lo1, la1 = meta["bounds"]
my = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
dl = lo1 - lo0; dm = my(la1) - my(la0)
E = dict(lo0=lo0 - dl / 2, lo1=lo1 + dl / 2, m0=my(la0) - dm / 2, m1=my(la1) + dm / 2)
CW = 1800; CH = 1264
px = lambda lon, lat: ((lon - E["lo0"]) / (E["lo1"] - E["lo0"]) * CW, (E["m1"] - my(lat)) / (E["m1"] - E["m0"]) * CH)
LATC = (la0 + la1) / 2
M_PX = (E["lo1"] - E["lo0"]) * 111320 * math.cos(math.radians(LATC)) / CW   # m por píxel (Mercator, conforme)
A_PX = M_PX ** 2 / 1e6                                                          # km² por píxel

def raster(polys_fill):
    im = Image.new("L", (CW, CH), 0); dr = ImageDraw.Draw(im)
    for geom, v in polys_fill:
        for poly in getattr(geom, "geoms", [geom]):
            dr.polygon([px(*c[:2]) for c in poly.exterior.coords], fill=v)
            for h in poly.interiors:
                dr.polygon([px(*c[:2]) for c in h.coords], fill=0)
    return np.array(im)

# zona y parroquias (del mapa del modelo final)
s = open(SRC, encoding="utf-8").read()
def grab(name, nxt):
    i = s.index(name + "=") + len(name) + 1; j = s.index(nxt, i)
    return json.loads(s[i:j].rstrip().rstrip(","))
from shapely.geometry import shape
ZONA = [shape(f["geometry"]) for f in grab("const ZONA", ", PARR=")["features"]]
PARR = [(f["properties"]["parroquia"], shape(f["geometry"])) for f in grab("PARR", ", RASTERS=")["features"]]
zona = raster([(g, 1) for g in ZONA]) > 0
parr = {n: (raster([(g, 1)]) > 0) & zona for n, g in PARR}

_D = json.load(open(DATA, encoding="utf-8")); rec = _D["rec"]; EX = _D["ex"]
OPS = {"claro": "claro", "tigo": "movistar", "cnt": "cnt"}
COL = {"claro": (218, 41, 28), "tigo": (0, 132, 61), "cnt": (0, 98, 184), "todas": (83, 170, 255)}
ALPHA = np.array([0, 80, 140, 200], dtype=np.uint8)

def png(levels, col, name):
    a = ALPHA[levels]
    rgba = np.zeros((CH, CW, 4), np.uint8); rgba[..., :3] = col; rgba[..., 3] = a
    Image.fromarray(rgba, "RGBA").save(f"{OUT}/{name}.png", optimize=True)

def gain_png(cur, prop, col, name):
    g = (prop >= 2) & (cur < 2) & zona
    rgba = np.zeros((CH, CW, 4), np.uint8); rgba[..., :3] = col; rgba[..., 3] = np.where(g, 215, 0)
    Image.fromarray(rgba, "RGBA").save(f"{OUT}/{name}.png", optimize=True)

cur_all = {}; prop_all = {}; stats = {}
for op, lay in OPS.items():
    g = gpd.read_file(GPKG, layer=f"cobertura4g_{lay}").to_crs(4326)
    cur = np.zeros((CH, CW), np.uint8)
    for lv, nivel in ((1, "baja"), (2, "media"), (3, "alta")):
        m = raster([(x, 1) for x in g[g["nivel"] == nivel].geometry]) > 0
        cur = np.maximum(cur, np.where(m, lv, 0).astype(np.uint8))
    sitios = [r for r in rec if OPS[op] == r["op"]]
    yy, xx = np.mgrid[0:CH, 0:CW]
    lon = E["lo0"] + (xx + .5) / CW * (E["lo1"] - E["lo0"])
    mm = E["m1"] - (yy + .5) / CH * (E["m1"] - E["m0"])
    lat = np.degrees(2 * np.arctan(np.exp(mm)) - np.pi / 2)
    X, Y = TR.transform(lon, lat)
    g_ = ITM[f"prop_{OPS[op]}"]; c = float(ITM["celda"])
    j = np.floor((X - float(ITM["x0"])) / c).astype(int); i = np.floor((float(ITM["y1"]) - Y) / c).astype(int)
    ok = (i >= 0) & (i < g_.shape[0]) & (j >= 0) & (j < g_.shape[1])
    itm = np.zeros((CH, CW), np.uint8); itm[ok] = g_[i[ok], j[ok]]
    prop = np.maximum(cur, itm).astype(np.uint8)
    cur_all[op] = cur; prop_all[op] = prop
    stats[op] = dict(n=len(sitios))
cur_all["todas"] = np.maximum.reduce([cur_all[o] for o in OPS]); prop_all["todas"] = np.maximum.reduce([prop_all[o] for o in OPS])
stats["todas"] = dict(n=len(rec))

zkm = zona.sum() * A_PX
for op in list(OPS) + ["todas"]:
    cur, prop = cur_all[op], prop_all[op]
    if op == "todas":
        png(cur, COL[op], "cobertura_todas")
    png(prop, COL[op], f"cobertura_prop_{op}")
    gain_png(cur, prop, COL[op], f"ganancia_{op}")
    pc = lambda a, m: round(100 * ((a >= 2) & m).sum() / max(m.sum(), 1), 1)
    st = stats[op]
    st.update(antes=pc(cur, zona), despues=pc(prop, zona),
              km_nuevos=round(((prop >= 2) & (cur < 2) & zona).sum() * A_PX, 1),
              parr=[dict(n=n, a=pc(cur, m), d=pc(prop, m), km=round(m.sum() * A_PX, 1),
                         km_nuevos=round(((prop >= 2) & (cur < 2) & m).sum() * A_PX, 1),
                         ns=sum(1 for r in rec if r["par"] == n and (op == "todas" or OPS[op] == r["op"])),
                         nex=sum(1 for e in EX if e["par"] == n and (op == "todas" or OPS[op] == e["op"]))) for n, m in parr.items()])
    st["parr"].sort(key=lambda p: -(p["d"] - p["a"]))
json.dump(dict(zona_km2=round(zkm, 1), modelo="ITM calibrado (sesion 6)", ops=stats), open(f"{OUT}/cifras.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(round(zkm, 1), M_PX, {o: (v["antes"], v["despues"], v["km_nuevos"], v["n"]) for o, v in stats.items()})
