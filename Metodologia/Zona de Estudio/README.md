# Zona de estudio

Es la parte habitada de las 11 parroquias periurbanas, y es lo que cubrirá la malla de 100 m
del modelo. Baños, Sayausí y San Joaquín llegan al páramo del Cajas: son el 82 % del área y casi
no tienen población ni radiobases. Si entraran completas, la mayoría de celdas serían páramo
vacío, fáciles de clasificar, y le enseñarían al modelo algo obvio.

Criterio, igual para las 11 parroquias:

```
zona = (barrios y PoI + 2 km) ∩ parroquias − Parque Nacional Cajas − islas sin barrios
```

- **Barrios**: `Poblacion Periurbana/consolidado/poblacion_barrios_periurbanas.gpkg` (273 puntos).
- **PoI**: `Puntos de Interes/consolidado/poi_periurbanas.gpkg` (792 puntos).
- **Parque Nacional Cajas**: relación OSM 225636 (`boundary=national_park`), obtenida con
  Nominatim el 26-oct-2026. La respuesta está en `fuentes/`. En las parroquias ocupa 224 km²:
  137.5 en Sayausí, 86.7 en San Joaquín y 0.03 en Baños.
- **Islas sin barrios**: zonas sueltas que solo existen por PoI aislados en el páramo. Se descartaron
  cuatro, que están en la capa `islas_descartadas`:
  - Guagrahuma y Miguir (15.6 km²): restaurantes de la vía a Molleturo y una escuela, sin población en el censo;
  - Refugio Unsidas (12.0 km²);
  - el caserío Baute (11.7 km²);
  - un fragmento de 0.01 km².

  Se conservan dos islas con población: Soldados (San Joaquín, con Galgal de Baños) y el corredor
  de la vía al Cajas (Sayausí), que tiene un barrio y las dos radiobases de Dos Chorreras.

Se genera con:

```
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\pipeline\scripts\delimitar_zona_estudio.py
```

## Resultado

| Parroquia | Parroquia km² | Zona km² | % | Población 2026 en la zona | Radiobases en la zona |
|---|---|---|---|---|---|
| El Valle | 43.0 | 43.0 | 100 | 39 269 | 8 |
| Baños | 326.7 | 75.0 | 23 | 23 698 | 7 |
| Turi | 25.8 | 25.8 | 100 | 16 103 | 7 |
| Paccha | 25.5 | 25.5 | 100 | 9 302 | 0 |
| Nulti | 27.3 | 27.3 | 100 | 7 753 | 0 |
| Llacao | 15.9 | 15.9 | 100 | 8 349 | 5 |
| Ricaurte | 13.7 | 13.7 | 100 | 29 972 | 11 |
| Sidcay | 16.4 | 16.4 | 100 | 5 433 | 3 |
| Sinincay | 24.1 | 24.1 | 100 | 31 811 | 6 |
| Sayausí | 364.7 | 63.7 | 17 | 11 072 | 3 |
| San Joaquín | 186.6 | 47.4 | 25 | 12 095 | 7 |
| **Total** | **1069.5** | **377.6** | **35** | **194 857 (100 %)** | **57 de 57** |

- La zona conserva **toda la población** (los 273 barrios) y **las 57 radiobases** de las parroquias.
- Quedan fuera 18 de los 792 PoI: los del Parque Nacional Cajas y los de las islas descartadas.
- Las 8 parroquias pequeñas quedan completas: están pobladas casi enteras.
- Con malla de 100 m la zona tiene unas 37 800 celdas, frente a unas 107 000 con las parroquias
  completas.

## Recorte al perfil de El Valle (27-oct-2026)

Baños, San Joaquín y Sayausí se recortan además a los terrenos que **se parecen a El Valle**.
Solo quedan los que están dentro del rango que tiene El Valle entera:

- altitud ≤ **3102 m** (la máxima de El Valle, DEM Copernicus 30 m);
- distancia al barrio más cercano ≤ **1.7 km** (la máxima dentro de El Valle).

Los dos umbrales los calcula el script con los datos. Se eliminan los fragmentos y huecos de
menos de 0.1 km². Lo que se recorta queda en la capa `fuera_perfil_el_valle`.

| Parroquia | Antes (km²) | Con perfil (km²) | Barrios | Población 2026 | Radiobases |
|---|---|---|---|---|---|
| Baños | 75.0 | **29.7** | 10/10 | 23 698 / 23 698 | 7/7 |
| San Joaquín | 47.4 | **15.7** | 22/24 | 11 440 / 12 095 | 7/7 |
| Sayausí | 63.7 | **13.7** | 10/11 | 10 900 / 11 072 | 1/3 |
| **Zona total** | 377.6 | **250.7** | 270/273 | 194 030 (99.6 %) | 55/57 |

- Salen el páramo de Baños (hacia Nero), los dos barrios más altos (uno de San Joaquín y uno de
  Sayausí) y el corredor de Dos Chorreras. Con este último salen sus dos radiobases (Claro S3388
  y Movistar S975, a ~3530 m), que no se parecen a un sitio de El Valle.
- Las radiobases que quedan fuera de la zona se siguen usando para calcular variables, como la
  distancia a la radiobase más cercana. Solo dejan de generar celdas del dataset.
- **Sustag** (San Joaquín, 257 hab.) se quitó a mano el 27-oct-2026. Era una isla de 3.9 km² en el valle del
  río, separada del resto de la zona (una parte cae en Baños). Está en `EXCLUSIONES_MANUALES` del script
  y en la capa `islas_descartadas`.
- Con malla de 100 m quedan unas 25 100 celdas.

## Archivos

| Archivo | Contenido |
|---|---|
| `zona_estudio.gpkg` | capas `zona_por_parroquia` (con las columnas del resumen), `zona` (la unión), `parque_nacional_cajas` e `islas_descartadas`; EPSG:32717 |
| `resumen_zona.csv` | la tabla de arriba, con barrios y PoI dentro y fuera |
| `mapa_zona_estudio.png` | mapa de la zona, el parque, los barrios y las radiobases |
| `fuentes/nominatim_parque_nacional_cajas.json` | respuesta de Nominatim con el polígono del parque |

## Cómo se usa

El recorte se aplica **solo a la malla**, es decir, a las celdas que entran al modelo. Las variables
se calculan con todos los datos. Por ejemplo, la distancia a la radiobase más cercana considera
también las torres de la ciudad y las de fuera de la zona.

En la memoria, el criterio se justifica así: la zona de estudio es el área habitada (a 2 km o
menos de un barrio o punto de interés), que es donde tendría sentido una radiobase. El Parque
Nacional Cajas se excluye porque es un área protegida del SNAP.
