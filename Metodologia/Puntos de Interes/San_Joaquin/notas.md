# San Joaquín — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 123 (OSM 113, AMIE 8, MSP 2).
- 3.1 Fuera del polígono parroquial (OSM): 6 de 113.
- 3.2 Sin nombre (OSM): 19 — comercio: 1, culto: 2, recreación/deporte: 6, residencial/barrio: 7, turismo: 3.
- 3.3 No son punto de aglomeración: 1.
  - `osm:node/13692356401` El Alto (tourism=information): tourism=information que no es oficina (letrero o panel)
- Registros oficiales: 10; ubicación: osm_emparejado 6, sin_ubicar 3, geocodificado 1.
  - `amie:01H00785` ESCUELA DE EDUCACIÓN BÁSICA JOSE GORELIK: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H01807` UNIDAD EDUCATIVA PASOS: geocodificado — Nominatim 'Pasos, San Joaquín' → Pasos Educación Activa Integral, Avenida Enrique Arízaga Toral, La Florida, Sant (node/1887599699)
  - `amie:01H02057` CENTRO DE EDUCACION INICIAL LEGOSLAND: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
  - `amie:01H02074` UNIDAD EDUCATIVA WALDORF: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
- 4 Deduplicación: 20 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 19, nombre_similar_200m 9, mismo_osm_id 7, dentro_de_poligono 5.
- Barrido final (4c): 12 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 74 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 30 | 0 | 0 | 30 |
| culto | 3 | 0 | 0 | 3 |
| educación | 1 | 5 | 0 | 6 |
| recreación/deporte | 1 | 0 | 0 | 1 |
| residencial/barrio | 24 | 0 | 0 | 24 |
| salud | 2 | 0 | 1 | 3 |
| servicios públicos | 2 | 0 | 0 | 2 |
| transporte | 1 | 0 | 0 | 1 |
| turismo | 4 | 0 | 0 | 4 |

