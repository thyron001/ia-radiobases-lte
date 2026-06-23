"""
==========================================================================================
 Cobertura Azuay — Generación de teselas vectoriales (PMTiles) en Python puro
==========================================================================================
 Convierte data/processed/cobertura.geojson en data/processed/cobertura.pmtiles SIN
 dependencias externas (sin tippecanoe ni Docker): usa mapbox-vector-tile + pmtiles.

 Para cada nivel de zoom recorta cada banda de cobertura a cada tesela, la codifica como
 Mapbox Vector Tile y la empaqueta en un único archivo .pmtiles. La app lo sirve con
 "range requests": MapLibre solo descarga las teselas visibles -> carga rápida.

 Ejecutar:  python make_tiles.py   (requiere data/processed/cobertura.geojson)
==========================================================================================
"""
from __future__ import annotations
import os
import gzip
import sys
import warnings

import geopandas as gpd
import mercantile
from mapbox_vector_tile import encode as mvt_encode
from mapbox_vector_tile.encoder import on_invalid_geometry_make_valid
from shapely.geometry import box
from shapely.geometry.base import BaseGeometry
from pmtiles.writer import Writer
from pmtiles.tile import TileType, Compression, zxy_to_tileid

warnings.filterwarnings("ignore")

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, "data", "processed")
GEOJSON = os.path.join(OUT, "cobertura.geojson")
PMTILES = os.path.join(OUT, "cobertura.pmtiles")

LAYER = "cobertura"
MINZOOM = 6
# MapLibre hace "overzoom": más allá de MAXZOOM reescala las teselas de este nivel, así que
# el usuario puede seguir acercándose. Para datos de cobertura (manchas aproximadas) z11 da
# nitidez de barrio y mantiene la generación rápida.
MAXZOOM = 11
EXTENT = 4096

# Propiedades que viajan en cada feature de las teselas (las usa el frontend).
PROPS = ["layer_id", "op", "op_label", "tech", "tech_label", "metric",
         "nivel", "nivel_label", "rank", "dbm", "color"]
CAMPOS = {  # tipos declarados en los metadatos (ayuda a MapLibre)
    "layer_id": "String", "op": "String", "op_label": "String", "tech": "String",
    "tech_label": "String", "metric": "String", "nivel": "String",
    "nivel_label": "String", "rank": "Number", "dbm": "Number", "color": "String",
}


def _solo_poligonos(geom: BaseGeometry):
    """Tras recortar, conserva solo la parte poligonal (descarta líneas/puntos de borde)."""
    if geom.is_empty:
        return None
    gt = geom.geom_type
    if gt in ("Polygon", "MultiPolygon"):
        return geom
    if gt == "GeometryCollection":
        polis = [g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")]
        if not polis:
            return None
        from shapely.ops import unary_union
        return unary_union(polis)
    return None


def main():
    if not os.path.exists(GEOJSON):
        sys.exit("No existe cobertura.geojson — ejecuta primero  python preprocess.py")

    print("== Generando PMTiles (Python puro) ==")
    g = gpd.read_file(GEOJSON)                     # EPSG:4326
    minlon, minlat, maxlon, maxlat = g.total_bounds
    feats = [(geom, {k: row[k] for k in PROPS if k in row})
             for geom, (_, row) in zip(g.to_crs(3857).geometry, g.iterrows())]

    CIRCUNF = 40075016.686   # circunferencia ecuatorial (m) en Web Mercator

    teselas = {}   # tileid -> bytes (gzip)
    for z in range(MINZOOM, MAXZOOM + 1):
        # Simplificar cada banda a la resolución de la tesela (~1 px) en este zoom: acelera
        # mucho y evita codificar detalle sub-pixel (igual que hace tippecanoe por zoom).
        tol = (CIRCUNF / (2 ** z)) / EXTENT
        feats_z = []
        for geom, props in feats:
            gs = geom.simplify(tol, preserve_topology=True)
            if gs.is_empty:
                continue
            if not gs.is_valid:
                gs = gs.buffer(0)
            feats_z.append((gs, props))

        n = 0
        for t in mercantile.tiles(minlon, minlat, maxlon, maxlat, z):
            b = mercantile.xy_bounds(t)            # left,bottom,right,top en 3857
            margen = (b.right - b.left) / EXTENT * 8   # pequeño buffer para continuidad de bordes
            recorte = box(b.left - margen, b.bottom - margen, b.right + margen, b.top + margen)
            features = []
            for geom, props in feats_z:
                if not geom.intersects(recorte):
                    continue
                poli = _solo_poligonos(geom.intersection(recorte))
                if poli is None or poli.is_empty:
                    continue
                features.append({"geometry": poli, "properties": props})
            if not features:
                continue
            data = mvt_encode(
                [{"name": LAYER, "features": features}],
                default_options={
                    "quantize_bounds": (b.left, b.bottom, b.right, b.top),
                    "extents": EXTENT,
                    "on_invalid_geometry": on_invalid_geometry_make_valid,
                },
            )
            teselas[zxy_to_tileid(z, t.x, t.y)] = gzip.compress(data)
            n += 1
        print(f"   zoom {z:2}: {n} teselas  (tol {tol:.1f} m)", flush=True)

    # Escribir el archivo PMTiles (teselas en orden de tileid para que quede 'clustered').
    clon, clat = (minlon + maxlon) / 2, (minlat + maxlat) / 2
    with open(PMTILES, "wb") as f:
        w = Writer(f)
        for tid in sorted(teselas):
            w.write_tile(tid, teselas[tid])
        header = {
            "version": 3,
            "tile_type": TileType.MVT,
            "tile_compression": Compression.GZIP,
            "min_zoom": MINZOOM, "max_zoom": MAXZOOM,
            "min_lon_e7": int(minlon * 1e7), "min_lat_e7": int(minlat * 1e7),
            "max_lon_e7": int(maxlon * 1e7), "max_lat_e7": int(maxlat * 1e7),
            "center_zoom": 11, "center_lon_e7": int(clon * 1e7), "center_lat_e7": int(clat * 1e7),
        }
        metadata = {
            "name": "Cobertura Azuay",
            "vector_layers": [{"id": LAYER, "minzoom": MINZOOM, "maxzoom": MAXZOOM, "fields": CAMPOS}],
        }
        w.finalize(header, metadata)

    print(f"\n== Listo: cobertura.pmtiles  ({os.path.getsize(PMTILES)/1024:.1f} KB, {len(teselas)} teselas) ==")


if __name__ == "__main__":
    main()
