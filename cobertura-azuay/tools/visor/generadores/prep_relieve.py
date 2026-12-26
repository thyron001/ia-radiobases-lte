"""Relieve del mapa 3D -> relieve.webp (30 m, marco del satélite ampliado) y relieve_lejos.webp (120 m, el doble de ancho).

Misma fuente que el DEM de la tesis (Copernicus GLO-30, bucket público de AWS), pero sin el hueco de la ciudad.
Cada píxel guarda la altitud en metros: rojo * 256 + verde. Van en Mercator, alineados con las capas del mapa 2D;
los lee static/visor/mapa3d.js.

Uso (con el Python de Metodologia/pipeline/.venv):  python tools/visor/generadores/prep_relieve.py
"""
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import from_bounds as ventana
from scipy.ndimage import gaussian_filter

os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif")
AQUI = Path(__file__).resolve().parent
SAL = AQUI.parents[2] / "static/visor"
URL = ("/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/"
       "Copernicus_DSM_COG_10_{la}_00_{lo}_00_DEM/Copernicus_DSM_COG_10_{la}_00_{lo}_00_DEM.tif")
TESELAS = [(a, b) for a in ("S03", "S04") for b in ("W080", "W079")]
lo0, la0, lo1, la1 = json.loads((AQUI / "sat_meta.json").read_text(encoding="utf-8"))["bounds"]
R = 6378137.0
mx = lambda lo: math.radians(lo) * R
my = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2)) * R


def marco(veces):
    x0, x1, y0, y1 = mx(lo0), mx(lo1), my(la0), my(la1)
    a, b = (x1 - x0) * (veces - 1) / 2, (y1 - y0) * (veces - 1) / 2
    return x0 - a, y0 - b, x1 + a, y1 + b


def leer(t, caja, ancho):
    """Pedazo de una tesela que toca la caja, ya en la malla de salida."""
    alto = round(ancho * 720 / 1025)
    sal = np.full((alto, ancho), np.nan, "float32")
    with rasterio.open(URL.format(la=t[0], lo=t[1])) as d:
        g = transform_bounds(3857, 4326, *caja)
        b = d.bounds
        c = (max(g[0], b.left), max(g[1], b.bottom), min(g[2], b.right), min(g[3], b.top))
        if c[0] >= c[2] or c[1] >= c[3]:
            return sal
        w = ventana(*c, d.transform).round_offsets().round_lengths()
        paso = max(1, int((caja[2] - caja[0]) / ancho // 30))
        a = d.read(1, window=w, out_shape=(int(w.height) // paso, int(w.width) // paso), resampling=Resampling.average).astype("float32")
        tr = d.window_transform(w) * rasterio.Affine.scale(w.width / a.shape[1], w.height / a.shape[0])
        reproject(a, sal, src_transform=tr, src_crs=d.crs, dst_transform=from_bounds(*caja, ancho, alto), dst_crs=3857,
                  resampling=Resampling.bilinear, dst_nodata=np.nan)
    return sal


def main():
    for nombre, veces, ancho in (("relieve", 2, 2050), ("relieve_lejos", 4, 1025)):
        caja = marco(veces)
        with ThreadPoolExecutor(4) as ex:
            partes = list(ex.map(lambda t: leer(t, caja, ancho), TESELAS))
        a = np.nanmax(np.stack(partes), 0)
        falta = np.isnan(a)
        if falta.any():                            # costura de un píxel entre teselas
            from scipy.ndimage import distance_transform_edt
            i = distance_transform_edt(falta, return_distances=False, return_indices=True)
            a = a[tuple(i)]
        m = np.clip(np.rint(gaussian_filter(a, 0.7)), 0, 65535).astype("uint16")
        im = Image.fromarray(np.dstack([m >> 8, m & 255, np.zeros_like(m)]).astype("uint8"), "RGB")
        f = SAL / f"{nombre}.webp"
        im.save(f, lossless=True, method=6)
        v = np.asarray(Image.open(f)).astype(int)
        assert (v[..., 0] * 256 + v[..., 1] == m).all()
        print(nombre, m.shape, m.min(), m.max(), f"{falta.mean():.4%} sin dato", f.stat().st_size)


if __name__ == "__main__":
    main()
