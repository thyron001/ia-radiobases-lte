"""Vías de OpenStreetMap para la zona de estudio (sesión 5).

Descarga todas las vías (etiqueta ``highway``) dentro de la zona de estudio + 1 km con
osmnx.features_from_polygon y guarda el crudo en datos/vias_osm.gpkg (EPSG:32717), con la fecha de
descarga y el servidor Overpass usado. Solo se conservan líneas.

Uso:  python extraer_vias_osm.py
"""
import time
from pathlib import Path

import geopandas as gpd
import osmnx as ox

METODOLOGIA = Path(__file__).resolve().parents[3]
ZONA = METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg"
SALIDA = Path(__file__).resolve().parents[1] / "datos" / "vias_osm.gpkg"
OVERPASS = ["https://overpass-api.de/api", "https://maps.mail.ru/osm/tools/overpass/api",
            "https://overpass.private.coffee/api"]


def main():
    zona = gpd.read_file(ZONA, layer="zona").to_crs(32717).union_all().buffer(1000)
    pol = gpd.GeoSeries([zona], crs=32717).to_crs(4326).iloc[0]
    ox.settings.use_cache = False
    ox.settings.requests_timeout = 180
    gdf = None
    for url in OVERPASS:
        ox.settings.overpass_url = url
        try:
            gdf = ox.features_from_polygon(pol, {"highway": True}).reset_index()
            gdf["overpass_url"] = url
            break
        except Exception as e:  # noqa: BLE001
            print("falló", url, type(e).__name__, str(e)[:120])
            time.sleep(5)
    if gdf is None:
        raise SystemExit("ningún servidor Overpass respondió")
    gdf = gdf[gdf.geom_type.isin(["LineString", "MultiLineString"])].copy()
    gdf["fecha_descarga"] = time.strftime("%Y-%m-%d")
    cols = [c for c in ["element", "id", "highway", "name", "ref", "surface", "lanes", "maxspeed", "access",
                        "overpass_url", "fecha_descarga", "geometry"] if c in gdf.columns]
    gdf = gdf[cols].to_crs(32717)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(SALIDA, layer="vias", driver="GPKG")
    print(len(gdf), "tramos;", round(gdf.length.sum() / 1000), "km")
    print(gdf.highway.astype(str).value_counts().to_string())


if __name__ == "__main__":
    main()
