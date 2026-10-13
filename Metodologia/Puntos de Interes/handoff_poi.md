# Handoff — Puntos de interés de las parroquias periurbanas de Cuenca

## Contexto

Tesis (Universidad de Cuenca): modelo Random Forest para ubicar radiobases LTE. El
dataset se amplía de El Valle a **todas las parroquias periurbanas del cantón
Cuenca**. Los puntos de interés (PoI) sirven como puntos de aglomeración de personas
y entran al modelo como variables.

Fuentes decididas: **OSM** como base, más dos registros oficiales, **AMIE**
(educación) y **MSP** (salud). Google Maps queda descartado.

Lo que ya existe para El Valle no se mueve ni se borra:
- `Metodologia/Puntos de Interes/osm_poi.py`: script original (osmnx).
- `Metodologia/Puntos de Interes/poi_el_valle.csv`: resultado limpiado a mano. De 150
  elementos crudos quedaron 86, con columnas `name,lat,lon`.
- Hay una copia en `Metodologia/Poblacion El Valle/PoI/`, que tampoco se toca.

## Parroquias (11)

El Valle, Baños, Turi, Paccha, Nulti, Llacao, Ricaurte, Sidcay, Sinincay, Sayausí y
San Joaquín.

**Ojo con los nombres ambiguos.** "Baños" puede devolver Baños de Agua Santa
(Tungurahua) y "San Joaquín" o "El Valle" pueden devolver otras parroquias. Cada
polígono debe ser una parroquia (`admin_level=8`) **del cantón Cuenca, Azuay**. Hay que
imprimir el `display_name` de cada una y comprobarlo. Si la sesión de población
(`Metodologia/Poblacion Periurbana/`) ya descargó los límites, se reutilizan.

## Paso 1 — OSM, con los mismos filtros que en El Valle

Las etiquetas son exactamente las de `osm_poi.py`; no se agrega ni se quita ninguna:

```python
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
    "landuse": ["residential"],
    "building": ["church", "chapel", "school", "hospital", "apartments"],
}
```

- Los centroides se calculan en EPSG:32717, igual que en el original.
- Se guarda el crudo **con** `element`, `osm_id` y todas las columnas de etiquetas, y la
  fecha de descarga.
- `osmnx` no está en `pipeline/requirements.txt`: hay que instalarlo en el `.venv` y
  agregarlo con su versión exacta.

## Paso 2 — Registros oficiales

- **AMIE (Ministerio de Educación)**: registro de instituciones educativas. Buscarlo en
  datosabiertos.gob.ec o educacion.gob.ec y usar el período más reciente. Hay que
  filtrar provincia Azuay, cantón Cuenca y las 11 parroquias (por nombre o código DPA),
  y quedarse solo con las instituciones **activas**. Se guardan el código AMIE, el
  nombre, el nivel y el sostenimiento.
- **MSP**: registro de establecimientos de salud (Geosalud o datos abiertos). Se filtran
  las mismas parroquias y solo los establecimientos en funcionamiento. Se guardan el
  código o unicódigo, el nombre, el tipo y el nivel de atención.
- Si un registro **no trae coordenadas**, primero se intenta emparejarlo con el elemento
  OSM equivalente (ver paso 4). Si no hay equivalente, se geocodifica (Nominatim) y se
  marca `metodo_coord=geocodificado`. Ese registro nunca se descarta.
- Si alguna descarga pide pasos manuales (captcha, formulario o registro), hay que parar
  y pedírselo al usuario.

## Paso 3 — Limpieza

Por cada parroquia, en este orden:
1. Quitar lo que cae fuera del polígono de la parroquia.
2. Quitar lo que no tiene nombre; se reporta cuántos se quitaron por categoría.
3. Quitar lo que no es un punto de aglomeración aunque haya entrado por el filtro. Por
   ejemplo, en El Valle apareció "Vía a Rayoloma" como `landuse=residential`.
4. Normalizar los nombres: espacios, mayúsculas y tildes en una columna auxiliar
   `nombre_norm`. El nombre original se conserva.

## Paso 4 — Deduplicación (obligatoria)

En El Valle hubo repetidos de varias formas:
- el mismo lugar como `node` y como `way`;
- dos `way` con el mismo nombre (Rayoloma, Barrio Emilio Sarmiento);
- nodos repetidos (San Antonio de Gapal, Guncay).

Ahora además se cruzan tres fuentes, así que **la deduplicación es un paso propio y se
verifica al final**.

**4a. Detección automática**: un par de puntos es *candidato a duplicado* si cumple
alguna de estas condiciones:
- igual `osm_id`, o igual código AMIE o MSP;
- `nombre_norm` similar (rapidfuzz `token_set_ratio ≥ 85`, sin contar prefijos genéricos
  como "unidad educativa", "escuela", "iglesia", "centro de salud", "parque", "cancha")
  **y** distancia < 200 m;
- uno de los puntos cae dentro del polígono OSM del otro. Por ejemplo, una cancha o un
  edificio dentro del área de una escuela: se fusiona en el elemento mayor;
- misma categoría y distancia < 50 m, aunque los nombres difieran.

Los nombres genéricos iguales pero lejanos **no** son duplicados. En El Valle hay dos
"Parque" distintos, y no deben fusionarse solo por el nombre.

**4b. Resolución**: de cada grupo de duplicados queda un solo punto.
- Si una de las versiones es oficial (AMIE o MSP), queda esa, con su código, y se le
  agregan el `osm_id` y la coordenada OSM si la oficial falta o es peor.
- Entre elementos OSM queda el más completo: con nombre y con más etiquetas. Si uno es
  polígono, su centroide.
- Cada fusión se anota en `<Parroquia>/duplicados.csv`: ids fusionados, id que queda,
  regla que la detectó y distancia.

**4c. Barrido final (Claude lo hace sí o sí)**: con el archivo limpio ya generado, se
recorre **la lista completa** de cada parroquia y del consolidado:
- volver a correr la detección 4a sobre el resultado: debe dar **0 candidatos sin resolver**;
- revisar a ojo la lista ordenada por `nombre_norm` para encontrar variantes que la regla
  no capta (abreviaturas, "Esc." / "Escuela", nombres con y sin el del barrio);
- comprobar que ningún punto aparece en dos parroquias (puntos en el límite) y que no
  hay `osm_id` ni códigos repetidos en el consolidado.

Lo que no se pueda decidir con seguridad se lista en `README.md` como pendiente para el
usuario; no se fusiona a ciegas.

## Paso 5 — Control de calidad con El Valle

El Valle se procesa con el flujo nuevo, igual que las demás parroquias. Después se
compara `El_Valle/poi_limpio.csv` con el `poi_el_valle.csv` limpiado a mano:
- qué quedó en uno y no en el otro;
- si los duplicados que se quitaron a mano también los detectó el flujo automático.

Las diferencias y sus razones se reportan en el README. Esa comparación es la
validación de la limpieza automática.

## Carpetas

Los nombres de carpeta van sin tildes ni espacios. No se mueven los archivos que ya existen.

```
Metodologia/Puntos de Interes/
├── osm_poi.py, poi_el_valle.csv   (existentes, no se tocan)
├── handoff_poi.md                  este archivo
├── README.md                       fuentes con fecha, filtros, reglas, tabla de estado, pendientes
├── fuentes/
│   ├── limites/                    polígonos de las 11 parroquias (gpkg, EPSG:32717)
│   ├── osm/                        crudo OSM por parroquia + fecha de descarga
│   ├── amie/                       archivo original descargado + filtrado
│   └── msp/                        archivo original descargado + filtrado
├── <Parroquia>/                    El_Valle, Banos, Turi, Paccha, Nulti, Llacao,
│   │                               Ricaurte, Sidcay, Sinincay, Sayausi, San_Joaquin
│   ├── poi_crudo.csv               las 3 fuentes juntas, antes de limpiar
│   ├── poi_limpio.csv              resultado final de la parroquia
│   ├── duplicados.csv              registro de fusiones
│   └── notas.md                    conteos por paso y decisiones
└── consolidado/
    ├── poi_periurbanas.csv
    ├── poi_periurbanas.gpkg        EPSG:32717, para QGIS
    └── resumen_conteos.csv         parroquia × categoría × fuente, crudo vs limpio
```

Los scripts van en `Metodologia/pipeline/scripts/` (por ejemplo
`extraer_poi_periurbanas.py` y `deduplicar_poi.py`) y siguen el estilo de los
existentes:
- docstring con las fuentes y las salidas,
- rutas con `Path(__file__)`,
- CSV en `utf-8-sig`,
- entorno en `Metodologia/pipeline/.venv`.

## Columnas de `poi_limpio.csv`

`parroquia, id_poi, nombre, categoria, subcategoria, lat, lon, fuente (osm|amie|msp),
osm_element, osm_id, codigo_oficial, metodo_coord, fusionado_con, fecha_fuente, notas`

`categoria` agrupa las etiquetas en: educación, salud, culto, comercio,
recreación/deporte, servicios públicos, transporte, turismo, residencial/barrio.

## Está hecho cuando

- Las 11 parroquias tienen `poi_crudo.csv`, `poi_limpio.csv`, `duplicados.csv` y `notas.md`.
- El barrido final (4c) da 0 candidatos a duplicado sin resolver, y no hay ids ni
  códigos repetidos en el consolidado.
- Todos los puntos caen dentro de su parroquia.
- Todas las escuelas activas del AMIE y todos los establecimientos activos del MSP de
  las 11 parroquias están en el resultado, o tienen escrita la razón de su exclusión.
- El README tiene la comparación con la limpieza manual de El Valle, la tabla de
  conteos crudo → limpio por parroquia y la lista de pendientes.
