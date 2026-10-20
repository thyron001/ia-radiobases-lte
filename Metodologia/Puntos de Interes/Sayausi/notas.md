# Sayausí — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 129 (OSM 123, AMIE 3, MSP 3).
- 3.1 Fuera del polígono parroquial (OSM): 4 de 123.
- 3.2 Sin nombre (OSM): 27 — comercio: 3, culto: 2, recreación/deporte: 2, salud: 1, servicios públicos: 1, turismo: 18.
- 3.3 No son punto de aglomeración: 11.
  - `osm:node/4673962090` Baracca (tourism=information): tourism=information que no es oficina (letrero o panel)
  - `osm:node/6307257086` Paso 1 hacia el mirador (tourism=viewpoint): marca de un sendero, no un lugar
  - `osm:node/6307257185` Paso 5 hacia el mirador (tourism=viewpoint): marca de un sendero, no un lugar
  - `osm:node/6307257186` Paso 4 hacia el mirador (tourism=viewpoint): marca de un sendero, no un lugar
  - `osm:node/6307257187` Paso 3 hacia el mirador (tourism=viewpoint): marca de un sendero, no un lugar
  - `osm:node/6307257188` Paso 2 hacia el mirador (tourism=viewpoint): marca de un sendero, no un lugar
  - `osm:node/9797241529` Ruta 4 (tourism=information): tourism=information que no es oficina (letrero o panel)
  - `osm:node/9831317217` Información para el Cajas (tourism=information): tourism=information que no es oficina (letrero o panel)
  - `osm:node/10788562805` Propiedad privada (tourism=information): tourism=information que no es oficina (letrero o panel)
  - `osm:node/13436376243` Ruta 2 (tourism=information): tourism=information que no es oficina (letrero o panel)
  - `osm:node/13912650701` MADERAS SAN PEDRO (tourism=alpine_hut): depósito o venta de madera (etiquetado como refugio turístico)
- Categoría corregida por el nombre: 1.
  - `osm:node/10902530766` Templo Chino (place=neighbourhood): residencial/barrio → culto
- Registros oficiales: 6; ubicación: osm_emparejado 5, sin_ubicar 1.
  - `amie:01H02020` ESCUELA DE EDUCACIÓN BÁSICA PARTICULAR SAN PEDRO DE SAYAUSÍ: sin_ubicar — sin equivalente OSM, sin resultado en Nominatim y sin comunidad en el nombre (no entra al resultado; pendiente en el README)
- 4 Deduplicación: 11 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 10, nombre_similar_200m 8, mismo_osm_id 5, dentro_de_poligono 3.
- Barrido final (4c): 8 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 75 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 24 | 0 | 0 | 24 |
| culto | 6 | 0 | 0 | 6 |
| educación | 5 | 2 | 0 | 7 |
| recreación/deporte | 7 | 0 | 0 | 7 |
| residencial/barrio | 17 | 0 | 0 | 17 |
| salud | 0 | 0 | 2 | 2 |
| servicios públicos | 1 | 0 | 0 | 1 |
| turismo | 11 | 0 | 0 | 11 |

