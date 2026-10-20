# Ricaurte — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 106 (OSM 87, AMIE 18, MSP 1).
- 3.1 Fuera del polígono parroquial (OSM): 0 de 87.
- 3.2 Sin nombre (OSM): 7 — comercio: 1, educación: 1, recreación/deporte: 2, residencial/barrio: 1, turismo: 2.
- 3.3 No son punto de aglomeración: 2.
  - `osm:node/14066497301` DEPOSITO DE MADERA (tourism=wilderness_hut): depósito o venta de madera (etiquetado como refugio turístico)
  - `osm:node/14066514702` DEPOSITO DE MADERA (tourism=wilderness_hut): depósito o venta de madera (etiquetado como refugio turístico)
- Registros oficiales: 19; ubicación: sin_ubicar 10, osm_emparejado 7, comunidad 1, geocodificado 1.
  - `amie:01H00001` UNIDAD EDUCATIVA UNITEC DISCOVERY NICOLAS COPÉRNICO: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00754` ESCUELA DE EDUCACIÓN BÁSICA ISAAC  A CHICO: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00762` COLEGIO DE BACHILLERATO RICAURTE: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00764` ESCUELA DE EDUCACIÓN BÁSICA  HNO ENRIQUE VAZQUEZ PACHECO: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00769` UNIDAD EDUCATIVA SAN FRANCISCO DE SALES: comunidad — punto de la comunidad 'San Francisco' (Poblacion Periurbana)
  - `amie:01H00770` ESCUELA DE EDUCACIÓN BÁSICA MANUEL MARIA PALACIOS BRAVO: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00777` ESCUELA DE EDUCACIÓN BÁSICA VICENTE LEON PICON: geocodificado — Nominatim 'Vicente Leon Picon, Ricaurte' → Escuela Vicente León Picón, Vía a San Miguel, Corazon de Jesus, Ricaurte, Los An (node/5102283321)
  - `amie:01H00779` ESCUELA DE EDUCACIÓN BÁSICA FEDERICO MALO: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02015` UNIDAD EDUCATIVA SAINT JOSEPH: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02016` CENTRO DE EDUCACIÓN INICIAL SEABYS: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02023` CENTRO DE EDUCACIÓN INICIAL PARTICULAR SAN CARLOS: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02038` CENTRO DE EDUCACIÓN INICIAL PARTICULAR PEQUEÑOS PASOS: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H00777` ESCUELA DE EDUCACIÓN BÁSICA VICENTE LEON PICON: EXCLUIDO, su coordenada cae fuera de las 11 parroquias, a 7 m de la más cercana (geocodificado: Nominatim 'Vicente Leon Picon, Ricaurte' → Escuela Vicente León Picón, Vía a San Miguel, Corazon de Jesus, Ricaurte, Los An (node/5102283321))
- 4 Deduplicación: 21 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 19, nombre_similar_200m 12, mismo_osm_id 7, dentro_de_poligono 5, revisión a mano 1.
- Barrido final (4c): 3 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 65 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 17 | 0 | 0 | 17 |
| culto | 10 | 0 | 0 | 10 |
| educación | 2 | 7 | 0 | 9 |
| recreación/deporte | 4 | 0 | 0 | 4 |
| residencial/barrio | 13 | 0 | 0 | 13 |
| salud | 2 | 0 | 1 | 3 |
| servicios públicos | 5 | 0 | 0 | 5 |
| turismo | 4 | 0 | 0 | 4 |

