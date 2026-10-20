# Nulti — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 185 (OSM 176, AMIE 8, MSP 1).
- 3.1 Fuera del polígono parroquial (OSM): 3 de 176.
- 3.2 Sin nombre (OSM): 75 — comercio: 2, educación: 2, recreación/deporte: 21, residencial/barrio: 50.
- 3.3 No son punto de aglomeración: 0.
- Registros oficiales: 9; ubicación: osm_emparejado 8, sin_ubicar 1.
  - `amie:01H02035` CENTRO DE EDUCACIÓN INICIAL PARTICULAR LE GOS: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - Emparejamiento ambiguo `amie:01H00700` UNIDAD EDUCATIVA NULTI: similitud 100 con 'Unidad Educativa Nulti'; AMBIGUO, otros candidatos: osm:way/642304199 'Escuela Nulti'
- 4 Deduplicación: 19 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 16, nombre_similar_200m 13, dentro_de_poligono 8, mismo_osm_id 8.
- Barrido final (4c): 6 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 87 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 2 | 0 | 0 | 2 |
| culto | 17 | 0 | 0 | 17 |
| educación | 1 | 7 | 0 | 8 |
| recreación/deporte | 25 | 0 | 0 | 25 |
| residencial/barrio | 27 | 0 | 0 | 27 |
| salud | 3 | 0 | 1 | 4 |
| servicios públicos | 2 | 0 | 0 | 2 |
| turismo | 2 | 0 | 0 | 2 |

