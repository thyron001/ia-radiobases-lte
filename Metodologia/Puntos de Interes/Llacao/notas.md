# Llacao — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 66 (OSM 57, AMIE 7, MSP 2).
- 3.1 Fuera del polígono parroquial (OSM): 1 de 57.
- 3.2 Sin nombre (OSM): 5 — culto: 1, educación: 1, recreación/deporte: 2, residencial/barrio: 1.
- 3.3 No son punto de aglomeración: 0.
- Registros oficiales: 9; ubicación: osm_emparejado 8, sin_ubicar 1.
  - `amie:01H00612` ESCUELA DE EDUCACIÓN BÁSICA ALFREDO HUMBERTO MORA: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
- 4 Deduplicación: 11 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 10, nombre_similar_200m 10, mismo_osm_id 8, dentro_de_poligono 7.
- Barrido final (4c): 1 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 48 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 5 | 0 | 0 | 5 |
| culto | 4 | 0 | 0 | 4 |
| educación | 0 | 6 | 0 | 6 |
| recreación/deporte | 1 | 0 | 0 | 1 |
| residencial/barrio | 24 | 0 | 0 | 24 |
| salud | 0 | 0 | 2 | 2 |
| servicios públicos | 1 | 0 | 0 | 1 |
| turismo | 5 | 0 | 0 | 5 |

