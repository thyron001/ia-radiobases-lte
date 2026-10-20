# Puntos de interés de las parroquias periurbanas de Cuenca

Puntos de aglomeración de personas (PoI) para las 11 parroquias periurbanas del cantón Cuenca:
El Valle, Baños, Turi, Paccha, Nulti, Llacao, Ricaurte, Sidcay, Sinincay, Sayausí y San Joaquín.
Se juntan tres fuentes (OSM, AMIE y MSP), se limpian y se deduplican. El encargo está en
[handoff_poi.md](handoff_poi.md).

`osm_poi.py` y `poi_el_valle.csv` (la limpieza a mano de El Valle) están en `fuentes/manual_el_valle/`
sin cambios, con la caché de Overpass del script original. Antes estaban en la raíz de esta carpeta
y en `Poblacion El Valle/PoI/`.

Todo se genera con dos scripts. El primero descarga y el segundo limpia; las descargas quedan
guardadas en `fuentes/`, así que el segundo se puede correr sin red:

```
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\pipeline\scripts\extraer_poi_periurbanas.py
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\pipeline\scripts\deduplicar_poi.py
```

`extraer_poi_periurbanas.py --descargar` vuelve a bajar todo. `osmnx==2.1.1` y
`rapidfuzz==3.14.6` (más sus dependencias) se agregaron a `pipeline/requirements.txt`.

## Estado por parroquia

| Parroquia | Crudo (OSM + AMIE + MSP) | 3.1 fuera | 3.2 sin nombre | 3.3 no aglomeración | Fusionados (4) | **Limpio** | Oficiales sin ubicar |
|---|---|---|---|---|---|---|---|
| El Valle | 168 (150 + 16 + 2) | 9 | 15 | 3 | 32 | **104** | 4 |
| Baños | 112 (101 + 9 + 2) | 1 | 18 | 0 | 19 | **73** | 1 |
| Turi | 105 (97 + 6 + 2) | 6 | 16 | 1 | 16 | **66** | 0 |
| Paccha | 149 (142 + 5 + 2) | 8 | 21 | 0 | 25 | **95** | 1 |
| Nulti | 185 (176 + 8 + 1) | 3 | 75 | 0 | 19 | **87** | 1 |
| Llacao | 66 (57 + 7 + 2) | 1 | 5 | 0 | 11 | **48** | 1 |
| Ricaurte | 106 (87 + 18 + 1) | 0 | 7 | 2 | 21 | **65** | 10 (+1 excluida) |
| Sidcay | 48 (43 + 4 + 1) | 3 | 5 | 0 | 5 | **34** | 1 |
| Sinincay | 109 (93 + 14 + 2) | 8 | 5 | 4 | 13 | **71** | 7 (+1 excluida) |
| Sayausí | 129 (123 + 3 + 3) | 4 | 27 | 11 | 11 | **75** | 1 |
| San Joaquín | 123 (113 + 8 + 2) | 6 | 19 | 1 | 20 | **74** | 3 |
| **Total** | **1 300 (1 182 + 98 + 20)** | | | | | **792** | **30 (+2)** |

- Las columnas 3.1 a 3.3 cuentan solo elementos OSM. "Fusionados" cuenta los elementos (de cualquier fuente) que quedaron dentro de otro punto.
- El detalle de cada paso está en `<Parroquia>/notas.md`: qué se quitó, por qué y qué se fusionó.
- Conteos por parroquia × categoría × fuente, crudo frente a limpio: `consolidado/resumen_conteos.csv`.

**Resultado (792 puntos):** 274 residencial/barrio, 119 comercio, 112 culto, 85 educación,
82 recreación/deporte, 51 turismo, 37 salud, 31 servicios públicos, 1 transporte. Por fuente:
708 OSM, 66 AMIE y 18 MSP.

### Verificación (la imprime `deduplicar_poi.py`)

- Barrido final (4c): 59 pares siguen cumpliendo alguna regla de 4a, **0 sin resolver**. Los 59 están anotados como lugares distintos en `consolidado/barrido_final.csv` y en cada `duplicados.csv` (acción "no fusionado"). Casi todos son una iglesia y la comunidad del mismo nombre (p. ej. "Iglesia de Bibín" / "Bibín"), o la escuela y el subcentro que llevan el nombre de la parroquia.
- `osm_id` repetidos en el consolidado: 0. Códigos AMIE/MSP repetidos: 0.
- Puntos fuera de su parroquia: 0. Ningún punto está en dos parroquias: la deduplicación se corre por parroquia y después otra vez sobre el consolidado.
- Registros oficiales: 118 (98 AMIE + 20 MSP). 86 están en el resultado, como punto propio o fusionados en otro. 32 no están y tienen la razón escrita en `consolidado/oficiales_no_incluidos.csv`. Sin explicar: 0.

## Fuentes (`fuentes/`)

| Fuente | Archivo | Fecha | Origen |
|---|---|---|---|
| Límites parroquiales | `limites/limites_parroquias.gpkg` (EPSG:32717) | descarga de la sesión de población, 13-oct-2026 | Se reutilizan los de `Poblacion Periurbana/fuentes/osm/` (relaciones OSM `admin_level=8`; Ricaurte es `admin_level=9`, relación 3842916). Se comprobó el `display_name` de Nominatim de las 11: todas dicen "…, Cuenca, Azuay, Ecuador", y el script se detiene si alguna no lo dice. |
| OSM | `osm/<Parroquia>_osm.gpkg` (geometría original) y `.csv` (centroide en EPSG:32717, `element`, `osm_id`, todas las etiquetas, `fecha_descarga`) | 13-oct-2026 | Overpass con `osmnx.features_from_polygon`. El Valle, Baños, Turi, Paccha, Nulti y Llacao vienen de overpass-api.de. Como ese servidor dejó de responder, el resto se bajó del espejo maps.mail.ru (columna `overpass_url`). Sidcay, Sinincay, Sayausí y San Joaquín se consultaron con el polígono ampliado 50 m y simplificado (columna `poligono_consulta`), porque el exacto excedía el tamaño de consulta del espejo (error 413). Lo que cae fuera de la parroquia se quita igual en 3.1. |
| AMIE | `amie/2MINEDEC_RegistrosAdministrativos_2025-2026-Inicio.csv` (original), diccionario y metadato; `amie/amie_filtrado.csv` | período 2025-2026 Inicio, corte 2026-04-08 | Registro administrativo del MINEDEC, [educacion.gob.ec/base-de-datos](https://educacion.gob.ec/base-de-datos/), el período más reciente publicado. Filtro: Azuay, Cuenca y el `Cod_Parroquia` de las 11 parroquias. Quedan **98 instituciones, todas activas**: el registro de Inicio solo trae las que reportaron en el período y las 98 tienen estudiantes. Se guardan el código AMIE, el nombre, el nivel, el sostenimiento, la jornada, los estudiantes y los docentes. **No trae coordenadas.** |
| MSP | `msp/geosalud_canton_cuenca.json` (respuesta original) y `msp/msp_filtrado.csv` | consultado el 13-oct-2026 | [GeoSalud](https://geosalud.msp.gob.ec/geovisualizador/), "Oferta Actual" (establecimientos en funcionamiento), búsqueda avanzada por parroquia del cantón Cuenca con todos los filtros en "TODOS". Quedan **20 establecimientos** en las 11 parroquias: 11 MSP (centros de salud A/B y 2 laboratorios) y 9 IESS (dispensarios del Seguro Campesino y un laboratorio). Se guardan el unicódigo, el nombre, la tipología, el nivel de atención y la institución. **No trae coordenadas**: según el propio visor, la georreferencia se pide por correo a geosalud@msp.gob.ec, así que no se sacó del mapa. |
| Nominatim | `geocodificacion_nominatim.json` | 13-oct-2026 | Respuestas guardadas para que el resultado sea reproducible. |
| Comunidades | `Poblacion Periurbana/consolidado/poblacion_barrios_periurbanas.csv` | | Punto de cada comunidad, para el último recurso de ubicación (abajo). |

Ninguna descarga pidió pasos manuales: ni captcha, ni formulario, ni registro.

Fuentes que se revisaron y no sirvieron:
- ACESS (permisos de funcionamiento): solo llegan a nivel de cantón, sin parroquia.
- IDE del GAD Cuenca (`equipamientos`, `equipamientos_puntos`, `plan_equipamientos`): no tiene equipamientos con nombre en estas parroquias.
- El registro histórico del MINEDEC (146 MB): para un solo período basta el archivo anual.

## Filtros OSM

Son exactamente los de `osm_poi.py`, sin agregar ni quitar ninguno: `amenity` (hospital, clinic,
doctors, school, kindergarten, college, university, place_of_worship, marketplace,
community_centre, townhall, police, fire_station, bus_station, bank, restaurant),
`healthcare=*`, `leisure` (pitch, stadium, park, sports_centre), `shop` (mall, supermarket),
`tourism=*`, `place` (neighbourhood, suburb, hamlet, quarter), `landuse=residential` y
`building` (church, chapel, school, hospital, apartments). El centroide se calcula en EPSG:32717,
igual que en el original.

`categoria` sale de la primera etiqueta que hizo entrar al elemento, en este orden: amenity,
healthcare, shop, leisure, tourism, building, place, landuse. Las equivalencias son:

| Categoría | Etiquetas |
|---|---|
| educación | school, kindergarten, college, university, building=school |
| salud | hospital, clinic, doctors, healthcare=*, building=hospital |
| culto | place_of_worship, building=church/chapel |
| comercio | marketplace, restaurant, bank, shop=mall/supermarket |
| recreación/deporte | leisure=* |
| servicios públicos | community_centre, townhall, police, fire_station |
| transporte | bus_station |
| turismo | tourism=* |
| residencial/barrio | place=*, landuse=residential, building=apartments |

`subcategoria` guarda la etiqueta (p. ej. `amenity=school`), o `AMIE <nivel>` / `MSP <tipología>`
en los registros oficiales.

## Reglas

### 3. Limpieza (por parroquia, en orden)

1. **Fuera del polígono:** se quita lo que tiene el centroide fuera de la parroquia. OSM devuelve todo lo que toca el polígono, así que un elemento del borde puede venir en dos parroquias; queda solo en la que contiene su centroide.
2. **Sin nombre:** se quita y se cuenta por categoría en `notas.md`. La mayoría son canchas (`leisure=pitch`): en Nulti hay 75 sin nombre.
3. **No es punto de aglomeración:**
   - nombres de vía: empiezan con Vía, Calle, Avenida, Autopista, Subida, Bajada, Camino, Carretera o Panamericana (p. ej. "Vía a Rayoloma", "Subida a Ictocruz");
   - infraestructura: subestación, antena, tanque de agua, reservorio, planta de tratamiento (p. ej. "Sub-Estación Celec");
   - `tourism=information` que no es oficina: paneles y letreros. Se quedan "Oficina de información turística" e "infocentro";
   - `tourism=artwork`;
   - depósitos de madera etiquetados como refugio (`tourism=wilderness_hut/alpine_hut`, 6 en Ricaurte, Sinincay y Sayausí);
   - "Paso N hacia el mirador": 5 marcas de sendero en el Cajas.

   Se dejan las farmacias, los consultorios, los hoteles, los miradores y los campings, porque son lugares a los que la gente va.
4. **Normalización:** `nombre_norm` va en minúsculas, sin tildes, sin signos y con espacios simples. El `nombre` original se conserva.

**Categoría por el nombre:** cuando la etiqueta es "débil" (place, landuse, tourism, building o
community_centre) y el nombre empieza con Iglesia/Capilla, Escuela/Colegio/Unidad Educativa,
Centro de Salud/Subcentro/Dispensario, Cancha/Complejo Deportivo o Casa Comunal, la categoría se
toma del nombre. Por ejemplo, "Iglesia Cristiana Monte Calvario" estaba como `tourism=hostel`.
Cada cambio queda anotado en `notas.md`. Una "Escuela de fútbol" con `leisure=pitch` no cambia de
categoría.

### Ubicación de los registros AMIE y MSP (no traen coordenadas)

En este orden:
1. **Elemento OSM equivalente:**
   - misma categoría y nombre parecido (`token_set_ratio ≥ 85` sin los prefijos genéricos);
   - se busca en todo el OSM con nombre de las 11 parroquias, incluidos los elementos que caen fuera del polígono;
   - en el MSP además debe coincidir el tipo: un centro de salud no se empareja con un hospital ni con un dispensario, ni nada con una farmacia. Un laboratorio del MSP o del IESS sí se empareja con el centro o dispensario donde funciona;
   - se toma la coordenada OSM y queda `metodo_coord=osm_emparejado`;
   - dos casos se emparejaron a mano porque la regla no los capta: "Miguel Cherres M" (Nulti) y "Seguro Campesino" (Llacao). Están en `EMPAREJAMIENTOS_MANUALES`, con el motivo.
2. **Nominatim:** se busca el nombre completo y luego el nombre sin prefijos + la parroquia, dentro del recuadro de las 11 parroquias, y solo se aceptan escuelas o establecimientos de salud. Queda `metodo_coord=geocodificado`. Hubo dos resultados:
   - "Pasos": era un elemento OSM y terminó fusionado con él;
   - "Vicente León Picón": cae fuera (ver abajo).
3. **Comunidad del nombre:** si el nombre del registro contiene el de una comunidad de la parroquia (`Poblacion Periurbana`), se usa el punto de esa comunidad. Queda `metodo_coord=comunidad`. Son 4 casos, todos aproximados (ver pendientes).
4. **Sin ubicar:** si nada de lo anterior funciona, el registro **no se descarta**. Va a `consolidado/oficiales_no_incluidos.csv` con la razón; no entra al resultado porque no tiene coordenada.

Después de ubicarlo, el registro pasa por 3.1:
- si el punto cae en otra de las 11 parroquias, se asigna a esa y se anota;
- si cae fuera de todas, se excluye con la distancia anotada.

Toda la tabla de ubicación está en `consolidado/ubicacion_registros_oficiales.csv`.

### 4a. Candidatos a duplicado

Un par es candidato si cumple alguna de estas condiciones:

| Regla | Condición |
|---|---|
| `mismo_osm_id` | mismo elemento OSM, o un oficial emparejado con ese elemento |
| `mismo_codigo` | mismo código AMIE o unicódigo MSP |
| `nombre_similar_200m` | `token_set_ratio ≥ 85` entre los nombres sin genéricos, y distancia < 200 m |
| `dentro_de_poligono` | uno cae dentro del polígono OSM del otro (escuela, parque, iglesia, hospital, …) |
| `misma_categoria_50m` | misma categoría y distancia < 50 m, aunque los nombres difieran |
| `mismo_barrio_1500m` | dos comunidades (residencial/barrio) con el mismo nombre a menos de 1,5 km |

Prefijos genéricos que no cuentan al comparar: unidad educativa, escuela (de educación básica),
colegio, centro de educación inicial, CECIB, CDI, fiscal, particular, fiscomisional, centro /
subcentro / puesto de salud, dispensario, SSC, seguro campesino, IESS, hospital, iglesia,
capilla, parque, cancha, complejo deportivo, barrio, urbanización, ciudadela, condominio,
comunidad, casa comunal, mercado, UPC, cooperativa, agencia, y otros (lista completa en
`GENERICOS`). Si lo que queda está vacío ("Parque", "Iglesia", "Futbol"), la regla de nombre no
aplica. Por eso los nombres genéricos iguales y lejanos **no** son duplicados: en Paccha quedan 7
canchas "Futbol" distintas.

Refinamientos sobre lo que pide el handoff, cada uno con su razón:
- **Nombres de una sola palabra:** se exige el nombre completo y no `token_set_ratio`. Si no, "Paccha" empataría con "José Ochoa Serrano Paccha" por estar contenido.
- **`dentro_de_poligono`:**
  - el contenedor no puede ser un `landuse=residential` ni un `place`: una urbanización contiene escuelas, canchas e iglesias que no son "ella";
  - un barrio que cae dentro de una instalación tampoco se fusiona.
- **`mismo_barrio_1500m`:** no está en el handoff, pero el handoff da como duplicados de El Valle los nodos repetidos de Guncay, que están a 750 m, y ninguna de sus reglas los capta.
  - Se compara con `token_sort_ratio ≥ 90` (mismas palabras), después de quitar el nombre de la parroquia: "Naranjos (Paccha)" = "Los Naranjos", "Baguanchi del Valle" = "Baguanchi El Valle".
  - "San Martín de Ricaute" ≠ "San Martín" y "Buenos Aires" ≠ "Praderas de Buenos Aires".

### 4b. Resolución

- **Qué se fusiona:**
  - todos los pares de las reglas `mismo_osm_id`, `mismo_codigo`, `misma_categoria_50m`, `mismo_barrio_1500m` y `dentro_de_poligono`;
  - con `nombre_similar_200m`, solo si son de la misma categoría. "Iglesia de Punta Corral" y la comunidad "Punta Corral" son lugares distintos;
  - nunca se fusionan una escuela (AMIE) y un establecimiento de salud (MSP), ni un registro oficial que cae dentro de una instalación de otro tipo.
- **Qué queda de cada grupo:**
  - si hay registro oficial, queda ese, con su código. Entre varios, queda el que tiene más estudiantes, y un laboratorio cede ante su centro;
  - entre elementos OSM queda el polígono más grande y, si no hay polígonos, el que tiene más etiquetas. El centroide es el del polígono;
  - si el oficial estaba geocodificado o ubicado por comunidad, toma la coordenada y el `osm_id` del elemento OSM del grupo.
- Se repite hasta que no quede nada por fusionar, porque una fusión puede mover el punto.
- Cada elemento fusionado queda en `<Parroquia>/duplicados.csv`: id fusionado, id que queda, `id_poi`, reglas y distancia. Los ids absorbidos también van en la columna `fusionado_con` de `poi_limpio.csv`.

### 4c. Revisión a mano (hecha)

Se leyó la lista completa de cada parroquia ordenada por `nombre_norm`, y se revisaron los 59
pares del barrido y todas las fusiones por barrio. Lo que se decidió está en el script, cada
caso con su motivo:
- **Fusiones a mano** (`FUSIONES_MANUALES`):
  - "Viola" = "Viola (Pacccha)", con la errata del original;
  - las dos "Estación 7 / N7 Bomberos" de Ricaurte, a 60 m;
  - "San Antonio de Gapal" (comunidad y centro comunal, El Valle): el handoff lo da como repetido en la limpieza manual.
- **Ajustes de reglas que salieron de la revisión:**
  - la categoría por nombre solo con etiquetas débiles (la "Escuela de fútbol");
  - el tipo de establecimiento en el emparejamiento MSP (Ricaurte se iba al hospital y no al subcentro);
  - `token_sort_ratio` en la regla de barrio;
  - las exclusiones de madera y del sendero.

## Columnas de `poi_limpio.csv`

`parroquia, id_poi, nombre, nombre_norm, categoria, subcategoria, lat, lon, fuente, osm_element,
osm_id, codigo_oficial, metodo_coord, fusionado_con, fecha_fuente, notas`

- Son las del handoff más `nombre_norm`, la columna auxiliar del paso 3.4.
- `id_poi = <Parroquia>-NNN` y se numera por categoría y nombre. Ojo: cambia si se vuelve a correr con otros datos.
- `metodo_coord` puede ser `osm_centroide` (708), `osm_emparejado` (80) o `comunidad` (4).
- `notas` dice con qué elemento OSM se emparejó el registro oficial y de dónde salió la coordenada.

## Salidas

```
<Parroquia>/poi_crudo.csv              las 3 fuentes juntas, antes de limpiar (oficiales sin lat/lon)
<Parroquia>/poi_limpio.csv             resultado de la parroquia
<Parroquia>/duplicados.csv             fusiones y pares revisados que no se fusionaron
<Parroquia>/notas.md                   conteos por paso y decisiones
consolidado/poi_periurbanas.csv        las 11 juntas (792 puntos)
consolidado/poi_periurbanas.gpkg       capa poi (puntos) y capa parroquias, EPSG:32717, para QGIS
consolidado/resumen_conteos.csv        parroquia × categoría × fuente, crudo vs limpio
consolidado/ubicacion_registros_oficiales.csv   cómo se ubicó cada registro AMIE/MSP
consolidado/oficiales_no_incluidos.csv          los 32 que no entran, con la razón
consolidado/barrido_final.csv          los 59 pares del barrido 4c y cómo se resolvieron
consolidado/comparacion_el_valle.csv   paso 5
```

## Control de calidad: El Valle automático frente a la limpieza a mano

`poi_el_valle.csv` solo tiene `name, lat, lon`. Sus filas se enlazaron con el crudo OSM por la
coordenada, porque el script original exportaba el mismo centroide, y desde ahí se siguió a
dónde fue a parar cada elemento. El detalle está en `consolidado/comparacion_el_valle.csv`.

**Lista manual (86) → resultado automático:**

| Qué pasó | n | Por qué |
|---|---|---|
| Está en el resultado automático | 66 | 50 como punto propio y 16 fusionados (sobre todo escuelas OSM que quedaron dentro de su registro AMIE) |
| No existe en el crudo OSM | 7 | Agregados o reubicados a mano: Complejo Deportivo Full Sport, Iglesia de Gullanzhapa, Cancha Barrio Lancón, Complejo Deportivo Allianz Arena, Urbanización San Miguel, Unidad Elías Galarza, Iglesia Barrio Unido |
| Quitado: sin nombre en OSM | 6 | Se les puso nombre a mano: Mirador AnkaTiyana, Condominio Jardines del Valle, Complejo Deportivo Los Cipreses y tres "Parque" |
| Quitado: fuera del polígono de El Valle | 5 | Rayoloma, Santa Teresita de Monay, Niño de Praga, Ciudadela Chaguarchimbana, Vía a Rayoloma. Rayoloma termina en Paccha (`Paccha-075`), donde sí cae |
| Quitado: no es punto de aglomeración | 2 | Sub-Estación Celec (Baguanchi), Subida a Ictocruz. La lista manual las había dejado |

Además, 7 de los 66 tienen otro nombre en la lista manual, porque se les puso uno a partir de
lo que hay en el lugar (13 renombrados en total, contando los 6 que en OSM no tienen nombre). Por ejemplo, el nodo OSM "Paseo Desarrollo" es "XARENYS SPORT" y
"Urbanización Santa Sofía" es "Casa Comunal Santa Sofía". El flujo automático conserva el
nombre OSM.

**En el resultado automático y no en la lista manual (38 OSM + 2 oficiales):**
- 27 comunidades (`place=hamlet/neighbourhood` y un `landuse`), entre ellas Ayasana, Maluay, Quillopungo, Tutapa, Tibullo, Guncay y Castilla Cruz. La limpieza manual quitó muchas comunidades sin criterio escrito; el flujo automático las deja porque son el mismo tipo de punto que las que la lista manual sí conservó (La Playa, La Victoria, Yanaturo…).
- 2 UPC.
- Una cooperativa (CREA), un supermercado y un restaurante.
- El centro de diálisis y el infocentro.
- El centro comunal de San Antonio de Gapal.
- El CDI "Los Pitufos" y una "Iglesia" sin más nombre.
- "Full Sport": es el "Complejo Deportivo Full sport" que la lista manual reubicó.
- Los 2 oficiales son la escuela Nicolás Sojos Jaramillo (AMIE) y el dispensario SSC Gualalcay (MSP).

**Duplicados quitados a mano y lo que hizo el flujo automático:** en el crudo de El Valle hay
8 nombres repetidos, y el flujo automático detectó los 8:

| Nombre | Elementos | Automático | Manual |
|---|---|---|---|
| Barrio Emilio Sarmiento | 2 way | fusionados (`nombre_similar_200m`, 28 m) | quitó los dos |
| Rayoloma | node + 2 way | fusionados (en Paccha, donde cae) | dejó el `landuse` |
| Guncay | 2 node | fusionados (`mismo_barrio_1500m`, 750 m) | quitó los dos |
| San Antonio de Gapal | node `hamlet` + node `community_centre` | fusionados (a mano, ver 4c) | quitó los dos |
| Castilla Cruz | node + way | fusionados (`mismo_barrio_1500m`, 1 km) | quitó los dos |
| Despacho del Valle | node + way (+ "El Despacho") | fusionados | quitó todos |
| San Juan Loma | node + way | fusionados (`misma_categoria_50m`) | dejó el node |
| Hospital Básico Municipal de El Valle | node + way | fusionados (`dentro_de_poligono`) | dejó el node |

Los node/way del mismo lugar con nombres distintos también se fusionaron: "Full Sport" /
"Complejo Deportivo Full sport", "Laguna del Sol" / "Urbanización Laguna del Sol", "Corazón de
Jesús" / "Corazón de Jesús del Valle", "Hostería Baguanchi" / "Centro de Convenciones Baguanchi"
y "La Consolación" (node) / "Escuela La Consolación" (way) / AMIE.

**Conclusión:**
- La deduplicación automática capta todos los duplicados que se quitaron a mano.
- Las diferencias que quedan no son de duplicados, sino de criterio y de datos:
  - qué comunidades se consideran punto de aglomeración;
  - nombres y puntos que se agregaron a mano con conocimiento del lugar;
  - el límite parroquial OSM.

## Pendientes para el usuario

Nada de esto se fusionó ni se ubicó a ciegas.

1. **30 registros AMIE sin coordenada** (`consolidado/oficiales_no_incluidos.csv`). No están en OSM y Nominatim no los encuentra:
   - Ricaurte 10, Sinincay 7, El Valle 4, San Joaquín 3, y uno en Baños, Paccha, Nulti, Llacao, Sidcay y Sayausí;
   - 12 son centros de educación inicial particulares, pequeños;
   - entre los grandes están: Colegio de Bachillerato Ricaurte (813 estudiantes), Ausubel High School (734), UE Joaquín Fernández de Córdova (393), Unitec Discovery (263), UE Saint Joseph, Federico Malo, Manuel María Palacios, Isaac A. Chico (699);
   - **hay que ubicarlos a mano** (por ejemplo con el visor del MINEDEC o en campo) y agregar la coordenada.
2. **Dos escuelas excluidas por caer justo fuera del límite OSM:**
   - "Vicente León Picón" (AMIE Ricaurte) está a 7 m de Ricaurte;
   - "Ángela Rodríguez" (AMIE Sinincay) está a 35 m.

   Es ruido del límite. Decidir si se meten en su parroquia del AMIE, moviendo el punto al borde como se hizo en la sesión de población.
3. **4 registros ubicados por el punto de su comunidad** (aproximados, `metodo_coord=comunidad`):
   - UE San Francisco de Sales (Ricaurte, 377 estudiantes);
   - CEI La Merced (Sinincay);
   - UE José María Vélaz IRFEYAL extensión Sigcho (Sinincay);
   - Dispensario SSC Gualalcay (El Valle).
4. **Emparejamientos dudosos:**
   - AMIE "José Gorelik" (San Joaquín) quedó sin ubicar. En OSM existe una "Escuela de Educación Básica Gloria Gorelik" en Soldados, pero el nombre de pila es otro.
   - En Nulti hay una "Escuela Nulti" (OSM, edificio) a 285 m de la "Unidad Educativa Nulti" (AMIE); pueden ser dos sedes o un edificio antiguo. Quedaron separadas.
   - En Turi están el "Dispensario SSC Punta Corral" (MSP, emparejado) y un "Punto de Salud Punta Corral" (OSM) a 800 m. Quedaron separados.
5. **Los 7 puntos agregados a mano en El Valle** (tabla de arriba) no están en ninguna fuente. Si se quieren en el dataset, hay que agregarlos como fuente propia ("manual").
6. **GeoSalud solo devuelve la red pública** (MSP e IESS): no hay consultorios ni clínicas privadas registrados en estas parroquias. Los privados que hay salen de OSM.
7. **Comunidades:** el flujo automático deja 274 puntos residencial/barrio, que es la categoría más numerosa. Si para el modelo se quieren solo lugares concretos (escuelas, iglesias, canchas…), basta con filtrar `categoria != "residencial/barrio"`: la población por comunidad ya entra por otra variable.
