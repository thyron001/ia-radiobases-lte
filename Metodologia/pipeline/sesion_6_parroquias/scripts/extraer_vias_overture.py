"""Vías de Overture Maps (derivadas de OSM) para las parroquias candidatas de la sesión 6.

Por qué: Overpass/Nominatim/Geofabrik (las fuentes OSM de la sesión 5) están bloqueados en el entorno donde se
corrió esta sesión, pero el bucket público de Overture Maps (S3, sin credenciales) sí responde. Overture
publica las vías con las mismas clases que OSM (``class``: motorway, primary, residential, service, track…).
Se descarga el recuadro de las parroquias del cantón Cuenca, solo ``subtype = road``, y se guarda en
datos/vias_overture.gpkg (EPSG:32717). La versión usada queda en la columna ``release``.

Uso:  python extraer_vias_overture.py
"""
import os
import urllib.parse
from pathlib import Path

import pyarrow.dataset as ds
import pyarrow.fs as fs
import pyarrow.parquet as pq

RELEASE = "2026-10-21.0"
BASE = f"overturemaps-us-west-2/release/{RELEASE}/theme=transportation/type=segment/"
BBOX = (-79.32, -3.30, -78.62, -2.62)      # lon_min, lat_min, lon_max, lat_max (cantón Cuenca + margen)
SALIDA = Path(__file__).resolve().parents[1] / "datos" / "vias_overture.gpkg"


def s3():
    p = urllib.parse.urlparse(os.environ["HTTPS_PROXY"])
    return fs.S3FileSystem(anonymous=True, region="us-west-2", tls_ca_file_path="/root/.ccr/ca-bundle.crt",
                           proxy_options={"scheme": p.scheme, "host": p.hostname, "port": p.port})


def main():
    fsys = s3()
    archivos = [i.path for i in fsys.get_file_info(fs.FileSelector(BASE)) if i.path.endswith(".parquet")]
    x0, y0, x1, y1 = BBOX
    filtro = ((ds.field("bbox", "xmin") <= x1) & (ds.field("bbox", "xmax") >= x0) &
              (ds.field("bbox", "ymin") <= y1) & (ds.field("bbox", "ymax") >= y0) & (ds.field("subtype") == "road"))
    tablas = []
    for a in archivos:
        pf = pq.ParquetFile(a, filesystem=fsys)
        # solo se leen los grupos de filas cuyo recuadro toca la zona
        grupos = []
        for g in range(pf.metadata.num_row_groups):
            rg = pf.metadata.row_group(g)
            est = {rg.column(c).path_in_schema: rg.column(c).statistics for c in range(rg.num_columns)}
            sx0, sx1 = est.get("bbox.xmin"), est.get("bbox.xmax")
            sy0, sy1 = est.get("bbox.ymin"), est.get("bbox.ymax")
            if any(s is None for s in (sx0, sx1, sy0, sy1)) or not all(s.has_min_max for s in (sx0, sx1, sy0, sy1)):
                grupos.append(g)
            elif sx0.min <= x1 and sx1.max >= x0 and sy0.min <= y1 and sy1.max >= y0:
                grupos.append(g)
        if not grupos:
            continue
        t = pf.read_row_groups(grupos, columns=["id", "class", "subclass", "subtype", "road_surface", "geometry", "bbox"])
        t = ds.dataset(t).to_table(filter=filtro, columns=["id", "class", "subclass", "geometry"])
        if t.num_rows:
            print(os.path.basename(a)[:12], "grupos", len(grupos), "filas", t.num_rows, flush=True)
            tablas.append(t.to_pandas())
    # geopandas se importa al final: cargado antes que pyarrow-S3 provoca un fallo de segmentación
    import geopandas as gpd
    import pandas as pd
    import shapely
    d = pd.concat(tablas, ignore_index=True)
    gdf = gpd.GeoDataFrame(d[["id", "class", "subclass"]], geometry=shapely.from_wkb(d.geometry.to_numpy()), crs=4326)
    gdf = gdf[gdf.geom_type.isin(["LineString", "MultiLineString"])].to_crs(32717)
    gdf["release"] = RELEASE
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.unlink(missing_ok=True)
    gdf.to_file(SALIDA, layer="vias", driver="GPKG")
    print(len(gdf), "tramos;", round(gdf.length.sum() / 1000), "km")
    print(gdf["class"].value_counts().to_string())


if __name__ == "__main__":
    main()
