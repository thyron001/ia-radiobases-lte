# Topografía e hidrografía de las parroquias periurbanas de Cuenca

Es lo mismo que `Topografia El Valle/`, pero para las 11 parroquias: El Valle, Baños, Turi,
Paccha, Nulti, Llacao, Ricaurte, Sidcay, Sinincay, Sayausí y San Joaquín. La zona de trabajo
es la unión de las 11 parroquias más 1.5 km, el mismo margen que el DEM de El Valle. El hueco
del centro del mapa es la ciudad de Cuenca (las parroquias urbanas), que queda fuera.

Todo se genera con:

```
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\pipeline\scripts\extraer_topografia_periurbanas.py
```

La respuesta de Overpass queda guardada en `fuentes/` y se reutiliza. `--descargar` la vuelve a pedir.

## Archivos

| Archivo | Contenido |
|---|---|
| `dem_periurbanas_utm17s_30m.tif` | DEM Copernicus GLO-30 (4 teselas S03/S04 × W079/W080 del bucket público de AWS), llevado a EPSG:32717 con celdas de 30 m (bilineal), recortado a la zona. nodata −9999 |
| `curvas_nivel_periurbanas.gpkg` | capas `curvas_10m` (8373 líneas) y `curvas_25m` (3355), columna `elev` |
| `hidrografia_periurbanas.gpkg` | capa `lineas`: `waterway` river/stream/canal/ditch/drain (854 tramos). Capa `poligonos`: `natural=water` (896 lagunas). Columnas `osm_id, tipo, nombre, intermit` (las de El Valle) más `parroquia`. Cada elemento está cortado por parroquia; lo que cae en el margen va como "fuera (margen 1.5 km)" |
| `limites_parroquias.gpkg` | copia de `Puntos de Interes/fuentes/limites/limites_parroquias.gpkg` (relaciones OSM) |
| `resumen_parroquias.csv` | elevación y agua por parroquia (tabla de abajo) |
| `mapa_topografico_periurbanas.png` | relieve sombreado con límites, cauces y lagunas |
| `fuentes/osm_hidrografia_crudo.gpkg` | respuesta cruda de Overpass (20-oct-2026, espejo maps.mail.ru, porque overpass-api.de respondió 502) |

## Resumen por parroquia

| Parroquia | km² | Elev. mín. | Media | Máx. | Cauces km | Ríos km | Lagunas |
|---|---|---|---|---|---|---|---|
| El Valle | 43.0 | 2483 | 2695 | 3102 | 9.0 | 1.6 | 2 |
| Baños | 326.7 | 2573 | 3566 | 4197 | 126.1 | 16.6 | 47 |
| Turi | 25.8 | 2539 | 2715 | 3056 | 8.6 | 4.5 | 3 |
| Paccha | 25.5 | 2434 | 2645 | 3070 | 13.6 | 2.3 | 1 |
| Nulti | 27.3 | 2312 | 2531 | 2810 | 19.6 | 7.7 | 5 |
| Llacao | 15.9 | 2316 | 2524 | 2813 | 5.6 | 5.3 | 2 |
| Ricaurte | 13.7 | 2405 | 2552 | 2769 | 5.3 | 0.9 | 0 |
| Sidcay | 16.4 | 2487 | 2686 | 2895 | 20.1 | 2.4 | 0 |
| Sinincay | 24.1 | 2567 | 2808 | 3373 | 48.1 | 3.3 | 0 |
| Sayausí | 364.7 | 2681 | 3784 | 4536 | 265.9 | 41.0 | 495 |
| San Joaquín | 186.6 | 2592 | 3625 | 4327 | 99.5 | 40.2 | 147 |

Control: los valores de El Valle coinciden con la antigua `Topografia El Valle/` (borrada el 20-oct-2026,
sigue en git hasta el commit a345d6b). La elevación va de 2482 a
3103 m con media de 2695 m, y hay 2 lagunas (Cochapamba y Totoras).

## Notas

- Baños, Sayausí y San Joaquín (878 km², el 82 % del área) llegan hasta el páramo del Cajas
  y pasan de 4000 m. Casi no tienen población ni cobertura 4G (a lo sumo el 7.3 % de su área tiene
  señal, según `pipeline/datos/normalizado/cobertura4g_periurbanas_por_parroquia.csv`). Para la
  malla del modelo puede convenir limitarlas a la parte poblada.
- La hidrografía de OSM depende de lo que esté mapeado: los cauces pequeños del Cajas están
  incompletos.
- El DEM no incluye la ciudad. Si para la propagación hace falta el terreno entre las radiobases
  urbanas y las parroquias, hay que ampliar la zona (por ejemplo, al cantón).
