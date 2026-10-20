# Sidcay — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 48 (OSM 43, AMIE 4, MSP 1).
- 3.1 Fuera del polígono parroquial (OSM): 3 de 43.
- 3.2 Sin nombre (OSM): 5 — recreación/deporte: 1, residencial/barrio: 4.
- 3.3 No son punto de aglomeración: 0.
- Registros oficiales: 5; ubicación: osm_emparejado 4, sin_ubicar 1.
  - `amie:01H00831` ESCUELA DE EDUCACIÓN BÁSICA LUIS SERRANO AREVALO: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
- 4 Deduplicación: 5 elementos fusionados en otros.
  - Reglas que intervinieron: nombre_similar_200m 5, misma_categoria_50m 4, mismo_osm_id 4, dentro_de_poligono 3, mismo_barrio_1500m 1.
- Barrido final (4c): 5 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 34 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 1 | 0 | 0 | 1 |
| culto | 7 | 0 | 0 | 7 |
| educación | 0 | 3 | 0 | 3 |
| recreación/deporte | 2 | 0 | 0 | 2 |
| residencial/barrio | 16 | 0 | 0 | 16 |
| salud | 0 | 0 | 1 | 1 |
| servicios públicos | 1 | 0 | 0 | 1 |
| turismo | 3 | 0 | 0 | 3 |

