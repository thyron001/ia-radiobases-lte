"""Variables candidatas nuevas para la sesión 5 (se suman al dataset de 100 m, sin tocarlo).

Vías (OSM, datos/vias_osm.gpkg; solo las transitables por vehículo, sin sendas ni escaleras):
  dist_via_m            distancia a la vía vehicular más cercana
  dist_via_arterial_m   distancia a la vía troncal, primaria o secundaria más cercana (con sus enlaces)
  long_vias_500m / 1km / 2km   metros de vía vehicular a ≤ 500 m, 1 km y 2 km del centro de la celda
Terreno (DEM de 30 m):
  pct_plano_500m        % del terreno con pendiente < 10° a ≤ 500 m (sitio construible)
  pendiente_media_500m  pendiente media a ≤ 500 m
  tpi_3000m             altitud de la celda menos la media a 3 km (posición en el relieve grande)
Visibilidad:
  frac_pob_visible      población visible / población a 5 km
Salida: datos/dataset_sesion5.csv (dataset de 100 m + estas columnas).

Uso:  python agregar_variables.py
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from scipy.ndimage import uniform_filter
from scipy.spatial import cKDTree

METODOLOGIA = Path(__file__).resolve().parents[3]
BASE = Path(__file__).resolve().parents[1]
DATASET = METODOLOGIA / "Dataset" / "dataset_periurbano_100m.csv"
DEM = METODOLOGIA / "Topografia Periurbana" / "dem_periurbanas_utm17s_30m.tif"
VIAS = BASE / "datos" / "vias_osm.gpkg"
NO_VEHICULAR = {"footway", "path", "steps", "pedestrian", "cycleway", "bridleway", "ladder", "construction",
                "raceway", "corridor", "proposed"}
ARTERIAL = {"trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"}


def puntos_sobre_lineas(gdf, paso=10.0):
    pts = []
    for g in gdf.geometry:
        for linea in (g.geoms if g.geom_type == "MultiLineString" else [g]):
            n = max(int(linea.length // paso), 1)
            for d in np.linspace(0, linea.length, n + 1):
                p = linea.interpolate(d)
                pts.append((p.x, p.y))
    return np.array(pts)


def longitud_en_radio(arbol, xy, radio, paso):
    """Metros de vía a ≤ radio: número de puntos (uno cada ``paso`` m) dentro del radio × paso."""
    n = arbol.query_ball_point(xy, radio, return_length=True)
    return np.asarray(n) * paso


def main():
    df = pd.read_csv(DATASET, encoding="utf-8-sig")
    xy = df[["x", "y"]].to_numpy()
    vias = gpd.read_file(VIAS, layer="vias")
    vias["hw"] = vias.highway.astype(str).str.strip("[]'").str.split("'").str[0]
    veh = vias[~vias.hw.isin(NO_VEHICULAR)]
    art = vias[vias.hw.isin(ARTERIAL)]
    paso = 10.0
    p_veh = puntos_sobre_lineas(veh, paso)
    p_art = puntos_sobre_lineas(art, paso)
    t_veh, t_art = cKDTree(p_veh), cKDTree(p_art)
    df["dist_via_m"] = t_veh.query(xy)[0].round(0)
    df["dist_via_arterial_m"] = t_art.query(xy)[0].round(0)
    for r, nombre in [(500, "500m"), (1000, "1km"), (2000, "2km")]:
        df[f"long_vias_{nombre}"] = longitud_en_radio(t_veh, xy, r, paso).round(0)

    with rasterio.open(DEM) as src:
        z = src.read(1).astype(float)
        z[z == src.nodata] = np.nan
        tam = src.res[0]
        z = np.where(np.isnan(z), np.nanmean(z), z)
        gy, gx = np.gradient(z, tam)
        pend = np.degrees(np.arctan(np.hypot(gx, gy)))
        plano = (pend < 10).astype(float)
        v500 = int(round(1000 / tam)) | 1          # ventana ≈ 1 km de lado (radio 500 m)
        v3000 = int(round(6000 / tam)) | 1
        capas = {"pct_plano_500m": uniform_filter(plano, v500) * 100,
                 "pendiente_media_500m": uniform_filter(pend, v500),
                 "tpi_3000m": z - uniform_filter(z, v3000)}
        filas, cols = rasterio.transform.rowcol(src.transform, xy[:, 0], xy[:, 1])
        filas = np.clip(filas, 0, z.shape[0] - 1)
        cols = np.clip(cols, 0, z.shape[1] - 1)
        for k, a in capas.items():
            df[k] = a[filas, cols].round(2)
    df["frac_pob_visible"] = (df.poblacion_visible / df.poblacion_5km.clip(lower=1)).round(4)
    salida = BASE / "datos" / "dataset_sesion5.csv"
    df.to_csv(salida, index=False, encoding="utf-8-sig")
    nuevas = ["dist_via_m", "dist_via_arterial_m", "long_vias_500m", "long_vias_1km", "long_vias_2km",
              "pct_plano_500m", "pendiente_media_500m", "tpi_3000m", "frac_pob_visible"]
    print(df[nuevas].describe().round(1).T.to_string())
    print("en torres:", df.loc[df.hay_radiobase == 1, nuevas].median().round(1).to_dict())
    print("en todas :", df[nuevas].median().round(1).to_dict())


if __name__ == "__main__":
    main()
