"""DEM Copernicus GLO-30 (30 m, UTM 17S) de todas las parroquias rurales del cantón Cuenca (+ 3 km).

Mismo procedimiento de 00_preparacion/scripts/extraer_topografia_periurbanas.py (teselas COG del bucket público
``copernicus-dem-30m`` por /vsicurl, mosaico y reproyección bilineal a 30 m), pero con el recuadro de las 21
parroquias rurales de los límites del GAD Cuenca. Salida: datos/dem_canton_utm17s_30m.tif (nodata -9999).

Uso:  python descargar_dem_ampliado.py
"""
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import Resampling, calculate_default_transform, reproject

METODOLOGIA = Path(__file__).resolve().parents[3]
LIMITES_GAD = METODOLOGIA / "Poblacion Periurbana" / "fuentes" / "ide_cuenca" / "dgpt_limites_limite_parroquias_rurales.geojson"
SALIDA = Path(__file__).resolve().parents[1] / "datos" / "dem_canton_utm17s_30m.tif"
COPERNICUS = ("/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/"
              "Copernicus_DSM_COG_10_{lat}_00_{lon}_00_DEM/Copernicus_DSM_COG_10_{lat}_00_{lon}_00_DEM.tif")
CRS, NODATA, MARGEN_M = 32717, -9999.0, 3000


def teselas(b):
    oeste, sur, este, norte = b
    for lat in range(math.floor(sur), math.floor(norte) + 1):
        for lon in range(math.floor(oeste), math.floor(este) + 1):
            yield COPERNICUS.format(lat=f"{'S' if lat < 0 else 'N'}{abs(lat):02d}",
                                    lon=f"{'W' if lon < 0 else 'E'}{abs(lon):03d}")


def main():
    g = gpd.read_file(LIMITES_GAD).to_crs(CRS)
    g = g[g.dpa_despar != "CUENCA"]          # sin la ciudad
    zona = g.union_all().buffer(MARGEN_M)
    b = gpd.GeoSeries([zona], crs=CRS).to_crs(4326).total_bounds + np.array([-0.01, -0.01, 0.01, 0.01])
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES"):
        fuentes = [rasterio.open(u) for u in teselas(b)]
        mosaico, transform = merge(fuentes, bounds=tuple(b))
        crs_origen = fuentes[0].crs
        print("teselas:", len(fuentes), "mosaico", mosaico.shape)
        for f in fuentes:
            f.close()
    alto, ancho = mosaico.shape[1:]
    dst_t, dst_w, dst_h = calculate_default_transform(crs_origen, f"EPSG:{CRS}", ancho, alto,
                                                       *rasterio.transform.array_bounds(alto, ancho, transform),
                                                       resolution=30)
    utm = np.full((dst_h, dst_w), NODATA, dtype="float32")
    reproject(mosaico[0], utm, src_transform=transform, src_crs=crs_origen, dst_transform=dst_t,
              dst_crs=f"EPSG:{CRS}", resampling=Resampling.bilinear, dst_nodata=NODATA)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(SALIDA, "w", driver="GTiff", dtype="float32", nodata=NODATA, width=dst_w, height=dst_h,
                       count=1, crs=f"EPSG:{CRS}", transform=dst_t, compress="deflate", tiled=True) as dst:
        dst.write(utm, 1)
    print(SALIDA, utm.shape, float(utm[utm != NODATA].min()), float(utm.max()))


if __name__ == "__main__":
    main()
