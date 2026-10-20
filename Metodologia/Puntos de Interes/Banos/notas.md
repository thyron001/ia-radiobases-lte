# Baños — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 112 (OSM 101, AMIE 9, MSP 2).
- 3.1 Fuera del polígono parroquial (OSM): 1 de 101.
- 3.2 Sin nombre (OSM): 18 — comercio: 3, culto: 2, educación: 1, recreación/deporte: 8, residencial/barrio: 2, salud: 1, turismo: 1.
- 3.3 No son punto de aglomeración: 0.
- Registros oficiales: 11; ubicación: osm_emparejado 10, sin_ubicar 1.
  - `amie:01H02033` CENTRO DE EDUCACIÓN INICIAL PARTICULAR HOPESEED SCHOOL: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
- 4 Deduplicación: 19 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 15, dentro_de_poligono 14, nombre_similar_200m 13, mismo_osm_id 10, mismo_barrio_1500m 2.
- Barrido final (4c): 4 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 73 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 5 | 0 | 0 | 5 |
| culto | 8 | 0 | 0 | 8 |
| educación | 3 | 8 | 0 | 11 |
| recreación/deporte | 4 | 0 | 0 | 4 |
| residencial/barrio | 26 | 0 | 0 | 26 |
| salud | 5 | 0 | 2 | 7 |
| servicios públicos | 1 | 0 | 0 | 1 |
| turismo | 11 | 0 | 0 | 11 |

