# Dataset del modelo de sitios LTE (periurbano, 100 m)

`dataset_periurbano_100m.csv` (y `.gpkg`, capa `celdas_100m` con el polígono de cada celda y
capa `voronoi_poblacion`) son 25 069 celdas de 100 × 100 m cuyo centro cae en la zona de estudio
(`Zona de Estudio/zona_estudio.gpkg`). Tiene 63 columnas. Se genera con:

```
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\pipeline\scripts\construir_dataset_periurbano.py
```

El proceso tarda unos 2 minutos. La etiqueta es de **presencia**: `hay_radiobase` = 1 si en la celda
hay al menos una de las 53 estructuras LTE de la zona (40 celdas). Las pseudo-ausencias y el
modelo están en `pipeline/salidas/modelo_sitios/`, y el reporte completo en
`reporte_modelo_sitios.pdf`.

Este dataset reemplaza a `dataset_prueba_100m` (El Valle), que se borró el 20 de octubre de 2026 y sigue en git (commit a345d6b).

## Diccionario

| Columna | Qué es |
|---|---|
| `id_celda`, `x`, `y`, `lon`, `lat` | identificador y centro de la celda (x, y en EPSG:32717) |
| `parroquia`, `bloque_2km` | parroquia; bloque de 2 × 2 km para la validación cruzada espacial |
| `altitud_media_m`, `altitud_max_m`, `altitud_min_m`, `desnivel_celda_m` | DEM Copernicus 30 m remuestreado a 10 m y agregado por celda |
| `pendiente_media_deg`, `pendiente_max_deg` | pendiente del DEM de 30 m |
| `tpi_300m`, `tpi_1000m` | índice de posición topográfica: altitud menos la media en ±300 m o ±1000 m (> 0 = loma) |
| `prominencia_2km_m`, `bajo_cumbre_2km_m` | altitud sobre el punto más bajo y bajo el más alto en ±2 km |
| `rugosidad_330m_m` | desviación estándar de la altitud en ±165 m |
| `area_visible_km2`, `poblacion_visible` | área y población de la zona visibles desde una antena de 27 m en la celda (mediana de las estructuras; rayos sobre el DEM, 8 km, k = 4/3, móvil a 1,5 m) |
| `poblacion`, `densidad_hab_km2` | población 2026 de la celda (Voronoi de los barrios, recortado a la zona de cada parroquia) |
| `poblacion_1km`, `poblacion_2km`, `poblacion_5km` | población a 1, 2 y 5 km |
| `dist_barrio_m`, `barrio_cercano` | distancia al barrio más cercano y su nombre |
| `dist_poi_m`, `n_poi_500m`, `n_poi_1000m`, `n_poi_2000m` | PoI (consolidado de las 11 parroquias) |
| `n_poi_<categoría>_1km` | PoI de educación, salud, comercio, culto, recreación y servicios a 1 km |
| `dist_area_urbana_m`, `dist_centro_cuenca_m` | distancia al área urbana de Cuenca (el hueco que rodean las 11 parroquias, cerrado con ±500 m; 64,6 km²) y al Parque Calderón |
| `dist_cauce_m`, `pct_cuerpo_agua` | hidrografía OSM |
| `pct_<nivel>_<operadora>`, `pct_deficit_<operadora>`, `pct_deficit_todas`, `n_operadoras_servicio` | cobertura 4G (alta ≥ −100, media ≥ −120, baja ≥ −140 dBm). **No son predictores**: junto a una torre la señal es alta porque la torre está ahí. Solo se usan para filtrar los sitios recomendados |
| `hay_radiobase`, `n_estructuras_celda`, `operadoras_celda`, `codigos_celda` | etiqueta y detalle de las estructuras de la celda |
| `dist_radiobase_m` | distancia a la radiobase más cercana, también fuera de la zona. Solo sirve para elegir las pseudo-ausencias; no es predictor |

## Notas

- La población del dataset suma 189 779 habitantes, el 97,8 % de la de la zona. La diferencia sale de las
  astillas del Voronoi que se pierden al rasterizar.
- Dos de las 55 estructuras de la zona quedan en celdas cuyo centro cae fuera de la zona; por eso
  hay 53 estructuras en el dataset.
- No hay vías (decisión del alcance) ni conductividad SUPERTEL.
