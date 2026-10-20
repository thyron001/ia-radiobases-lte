# El Valle — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 168 (OSM 150, AMIE 16, MSP 2).
- 3.1 Fuera del polígono parroquial (OSM): 9 de 150.
- 3.2 Sin nombre (OSM): 15 — culto: 1, recreación/deporte: 11, residencial/barrio: 1, salud: 1, turismo: 1.
- 3.3 No son punto de aglomeración: 3.
  - `osm:way/1078687162` Sub-Estación Celec (Baguanchi) (place=neighbourhood): infraestructura sin concurrencia de personas
  - `osm:way/1089352433` Autopista Gapal - El Valle (place=neighbourhood): nombre de una vía, no de un lugar (p. ej. 'Vía a Rayoloma')
  - `osm:way/1089352673` Subida a Ictocruz (place=neighbourhood): nombre de una vía, no de un lugar (p. ej. 'Vía a Rayoloma')
- Categoría corregida por el nombre: 2.
  - `osm:node/5732208621` Iglesia San José de la Playa (amenity=community_centre): servicios públicos → culto
  - `osm:node/6363122385` Iglesia Cristiana Monte Calvario (tourism=hostel): turismo → culto
- Registros oficiales: 18; ubicación: osm_emparejado 13, sin_ubicar 4, comunidad 1.
  - `amie:01B00036` CECIB DE EDUCACIÓN BÁSICA  JUAN PEÑAFIEL: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02025` CENTRO DE EDUCACIÓN INICIAL LOS DELFINES: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02070` CENTRO DE EDUCACIÓN INICIAL EL VALLE: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02071` CENTRO DE EDUCACIÓN INICIAL CINCO SENTIDOS: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `msp:2327` DISPENSARIO SSC GUALALCAY: comunidad — punto de la comunidad 'Gualalcay' (Poblacion Periurbana)
- 4 Deduplicación: 32 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 24, nombre_similar_200m 24, dentro_de_poligono 19, mismo_osm_id 13, mismo_barrio_1500m 10, revisión a mano 1.
- Barrido final (4c): 1 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 104 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 6 | 0 | 0 | 6 |
| culto | 13 | 0 | 0 | 13 |
| educación | 4 | 12 | 0 | 16 |
| recreación/deporte | 7 | 0 | 0 | 7 |
| residencial/barrio | 53 | 0 | 0 | 53 |
| salud | 2 | 0 | 2 | 4 |
| servicios públicos | 4 | 0 | 0 | 4 |
| turismo | 1 | 0 | 0 | 1 |

