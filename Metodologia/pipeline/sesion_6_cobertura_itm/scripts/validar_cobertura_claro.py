"""Compara la cobertura simulada con ITM (mosaico del mejor servidor de Claro) con los polígonos reales.

Real: cobertura4g_periurbanas.gpkg, capa cobertura4g_claro, niveles alta (-100), media (-120), baja (-140).
Los polígonos de Claro son disjuntos (bandas), así que el área cubierta a -100 es 'alta', a -120 es
alta+media y a -140 es alta+media+baja. Se compara dentro de la zona de estudio.

Uso (desde Metodologia/pipeline):
    .venv\\Scripts\\python.exe sesion_6_cobertura_itm\\scripts\\validar_cobertura_claro.py
"""
import glob
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import features
from rasterio.transform import from_origin

AQUI = Path(__file__).resolve().parent
PIPELINE = AQUI.parents[1]
METODOLOGIA = PIPELINE.parent
SAL = AQUI.parent / "salidas"
REAL = PIPELINE / "00_preparacion" / "datos" / "cobertura4g_periurbanas.gpkg"
ZONA = METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg"
CELDA = 100.0
NIVELES = [("alta", -100), ("media", -120), ("baja", -140)]


def main():
    zona = gpd.read_file(ZONA).to_crs(32717)
    x0, y0, x1, y1 = zona.total_bounds
    x0, y0 = np.floor(x0 / CELDA) * CELDA, np.floor(y0 / CELDA) * CELDA
    x1, y1 = np.ceil(x1 / CELDA) * CELDA, np.ceil(y1 / CELDA) * CELDA
    h, w = int((y1 - y0) / CELDA), int((x1 - x0) / CELDA)
    tr = from_origin(x0, y1, CELDA, CELDA)

    mosaico = np.full((h, w), -np.inf, dtype="float32")
    for f in glob.glob(str(SAL / "rsrp_claro_*.tif")):
        with rasterio.open(f) as s:
            a = s.read(1)
            ox = int(round((s.transform.c - x0) / CELDA))
            oy = int(round((y1 - s.transform.f) / CELDA))
            sh, sw = a.shape
            ra, ca = max(0, -oy), max(0, -ox)
            rb, cb = min(sh, h - oy), min(sw, w - ox)
            if rb <= ra or cb <= ca:
                continue
            sub = np.nan_to_num(a[ra:rb, ca:cb], nan=-np.inf)
            v = mosaico[oy + ra:oy + rb, ox + ca:ox + cb]
            np.maximum(v, sub, out=v)

    dentro = features.rasterize(zona.geometry, out_shape=(h, w), transform=tr, fill=0, default_value=1).astype(bool)
    real = gpd.read_file(REAL, layer="cobertura4g_claro")
    filas = []
    for k, (n, umbral) in enumerate(NIVELES):
        acum = real[real["nivel"].isin([m for m, _ in NIVELES[:k + 1]])]
        r = features.rasterize(acum.geometry, out_shape=(h, w), transform=tr, fill=0, default_value=1).astype(bool)
        s = mosaico >= umbral
        r, s = r & dentro, s & dentro
        tp, fp, fn = (r & s).sum(), (~r & s).sum(), (r & ~s).sum()
        filas.append({"umbral_dbm": umbral, "real_km2": r.sum() * CELDA ** 2 / 1e6,
                      "simulado_km2": s.sum() * CELDA ** 2 / 1e6,
                      "interseccion_km2": tp * CELDA ** 2 / 1e6,
                      "iou": tp / max(tp + fp + fn, 1),
                      "recall_real_cubierto": tp / max(tp + fn, 1),
                      "precision": tp / max(tp + fp, 1)})
    df = pd.DataFrame(filas).round(3)
    df.to_csv(SAL / "validacion_claro.csv", index=False)
    print(df.to_string(index=False))

    with rasterio.open(SAL / "mosaico_rsrp_claro.tif", "w", driver="GTiff", height=h, width=w, count=1,
                       dtype="float32", crs=32717, transform=tr, nodata=-9999, compress="deflate") as d:
        d.write(np.where(np.isfinite(mosaico), mosaico, -9999).astype("float32"), 1)


if __name__ == "__main__":
    main()
