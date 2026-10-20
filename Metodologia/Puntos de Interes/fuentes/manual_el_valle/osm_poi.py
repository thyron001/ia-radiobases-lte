import osmnx as ox
import pandas as pd

# 1) Polígono de la parroquia (verifica que sea El Valle de Cuenca, no otro "El Valle")
area = ox.geocode_to_gdf("El Valle, Cuenca, Azuay, Ecuador")
print(area[["display_name", "type"]])
poligono = area.geometry.iloc[0]

# 2) Etiquetas OSM que representan puntos de aglomeración
tags = {
    "amenity": ["hospital", "clinic", "doctors", "school", "kindergarten",
                "college", "university", "place_of_worship", "marketplace",
                "community_centre", "townhall", "police", "fire_station",
                "bus_station", "bank", "restaurant"],
    "healthcare": True,
    "leisure": ["pitch", "stadium", "park", "sports_centre"],
    "shop": ["mall", "supermarket"],
    "tourism": True,
    "place": ["neighbourhood", "suburb", "hamlet", "quarter"],
    "landuse": ["residential"],          # urbanizaciones
    "building": ["church", "chapel", "school", "hospital", "apartments"],
}
gdf = ox.features_from_polygon(poligono, tags)

# 3) Centroides (se calculan en UTM 17S para evitar distorsión)
gdf_utm = gdf.to_crs(32717)
centros = gdf_utm.geometry.centroid.to_crs(4326)
gdf["lat"] = centros.y
gdf["lon"] = centros.x

# 4) Exportar lo útil
cols = [c for c in ["name", "amenity", "healthcare", "leisure", "shop",
                    "place", "landuse", "building", "lat", "lon"] if c in gdf.columns]
gdf[cols].reset_index().to_csv("poi_el_valle.csv", index=False, encoding="utf-8-sig")
print(len(gdf), "elementos exportados")