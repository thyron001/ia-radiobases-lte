# Paccha — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 149 (OSM 142, AMIE 5, MSP 2).
- 3.1 Fuera del polígono parroquial (OSM): 8 de 142.
- 3.2 Sin nombre (OSM): 21 — comercio: 2, culto: 1, recreación/deporte: 15, residencial/barrio: 2, salud: 1.
- 3.3 No son punto de aglomeración: 0.
- Registros oficiales: 7; ubicación: osm_emparejado 6, sin_ubicar 1.
  - `amie:01H00717` UNIDAD EDUCATIVA JOSE OCHOA SERRANO: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
- 4 Deduplicación: 25 elementos fusionados en otros.
  - Reglas que intervinieron: nombre_similar_200m 15, misma_categoria_50m 13, dentro_de_poligono 10, mismo_barrio_1500m 8, mismo_osm_id 6, revisión a mano 1.
- Barrido final (4c): 6 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 95 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 11 | 0 | 0 | 11 |
| culto | 10 | 0 | 0 | 10 |
| educación | 1 | 4 | 0 | 5 |
| recreación/deporte | 21 | 0 | 0 | 21 |
| residencial/barrio | 39 | 0 | 0 | 39 |
| salud | 3 | 0 | 2 | 5 |
| servicios públicos | 1 | 0 | 0 | 1 |
| turismo | 3 | 0 | 0 | 3 |

