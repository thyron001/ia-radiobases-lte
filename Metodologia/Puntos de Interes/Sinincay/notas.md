# Sinincay — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 109 (OSM 93, AMIE 14, MSP 2).
- 3.1 Fuera del polígono parroquial (OSM): 8 de 93.
- 3.2 Sin nombre (OSM): 5 — recreación/deporte: 2, residencial/barrio: 1, salud: 1, servicios públicos: 1.
- 3.3 No son punto de aglomeración: 4.
  - `osm:node/4313637592` Obras de Arte Belén (tourism=artwork): tourism=artwork (obra en el espacio público)
  - `osm:node/14020392501` ANGEL Paute (Madera) (tourism=alpine_hut): depósito o venta de madera (etiquetado como refugio turístico)
  - `osm:node/14020525701` Deposito de Madera (Don Japón ) (tourism=wilderness_hut): depósito o venta de madera (etiquetado como refugio turístico)
  - `osm:node/14062566901` MADERAS EL CHORRO (tourism=wilderness_hut): depósito o venta de madera (etiquetado como refugio turístico)
- Registros oficiales: 16; ubicación: sin_ubicar 7, osm_emparejado 7, comunidad 2.
  - `amie:01H00231` UNIDAD EDUCATIVA  AUSUBEL HIGH SCHOOL: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00326` ESCUELA DE EDUCACIÓN BÁSICA REINALDO CHICO GARCÍA: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00329` ESCUELA DE EDUCACIÓN BÁSICA IGNACIO MALO TAMARÍZ: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00850` UNIDAD EDUCATIVA JOAQUIN FERNANDEZ DE CORDOVA: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00851` ESCUELA DE EDUCACION BASICA ALEJANDRO PADILLA VASQUEZ: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00852` CENTRO DE EDUCACION INICIAL LA MERCED: comunidad — punto de la comunidad 'La Merced' (Poblacion Periurbana)
  - `amie:01H01660` UNIDAD EDUCATIVA JOSÉ MARÍA VÉLAZ SJ IRFEYAL EXTENSIÓN 58 A SIGCHO: comunidad — punto de la comunidad 'Sigcho' (Poblacion Periurbana)
  - `amie:01H02034` CENTRO DE EDUCACIÓN INICIAL PARTICULAR LUZ Y ESPERANZA: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02043` CENTRO DE EDUCACIÓN INICIAL MUNDO DE APRENDIZAJE Y SUEÑOS: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00322` ESCUELA DE EDUCACIÓN BÁSICA ÁNGELA RODRÍGUEZ: EXCLUIDO, su coordenada cae fuera de las 11 parroquias, a 35 m de la más cercana (osm_emparejado: similitud 100 con 'Angela Rodriguez')
- 4 Deduplicación: 13 elementos fusionados en otros.
  - Reglas que intervinieron: nombre_similar_200m 13, misma_categoria_50m 12, dentro_de_poligono 6, mismo_osm_id 6.
- Barrido final (4c): 6 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 71 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 5 | 0 | 0 | 5 |
| culto | 25 | 0 | 0 | 25 |
| educación | 0 | 6 | 0 | 6 |
| recreación/deporte | 9 | 0 | 0 | 9 |
| residencial/barrio | 13 | 0 | 0 | 13 |
| salud | 0 | 0 | 2 | 2 |
| servicios públicos | 9 | 0 | 0 | 9 |
| turismo | 2 | 0 | 0 | 2 |

