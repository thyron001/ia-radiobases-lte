"""Variantes de las variables de vías para descartar que midan «el camino de servicio que llega a la torre».

Una torre suele tener un acceso mapeado en OSM como ``service`` o ``track``; si el modelo aprendiera eso,
la mejora sería una trampa (el camino existe porque la torre existe). Se calculan las mismas variables con:
  _b  sin service, track, unclassified ni living_street (quedan residential y las jerárquicas)
  _c  solo vías jerárquicas: trunk, primary, secondary y tertiary (y sus enlaces)
Agrega las columnas a datos/dataset_sesion5.csv (reescribe el archivo, sin duplicar).
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from agregar_variables import BASE, NO_VEHICULAR, longitud_en_radio, puntos_sobre_lineas

VARIANTES = {"b": lambda hw: ~hw.isin(NO_VEHICULAR | {"service", "track", "unclassified", "living_street"}),
             "c": lambda hw: hw.isin({"trunk", "trunk_link", "primary", "primary_link", "secondary",
                                      "secondary_link", "tertiary", "tertiary_link"})}


def main():
    ruta = BASE / "datos" / "dataset_sesion5.csv"
    df = pd.read_csv(ruta, encoding="utf-8-sig", low_memory=False)
    df = df[[c for c in df.columns if not c.endswith(("_b", "_c"))]]
    xy = df[["x", "y"]].to_numpy()
    vias = gpd.read_file(BASE / "datos" / "vias_osm.gpkg", layer="vias")
    vias["hw"] = vias.highway.astype(str).str.strip("[]'").str.split("'").str[0]
    for suf, filtro in VARIANTES.items():
        sel = vias[filtro(vias.hw)]
        t = cKDTree(puntos_sobre_lineas(sel, 10.0))
        df[f"dist_via_m_{suf}"] = t.query(xy)[0].round(0)
        for r, n in [(500, "500m"), (1000, "1km"), (2000, "2km")]:
            df[f"long_vias_{n}_{suf}"] = longitud_en_radio(t, xy, r, 10.0).round(0)
        print(suf, len(sel), "tramos", round(sel.length.sum() / 1000), "km")
    df.to_csv(ruta, index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
