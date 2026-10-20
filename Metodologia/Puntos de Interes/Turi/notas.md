# Turi — notas de la limpieza de PoI

Generado por `pipeline/scripts/deduplicar_poi.py` el 2026-10-13.

## Conteos por paso

- Crudo: 105 (OSM 97, AMIE 6, MSP 2).
- 3.1 Fuera del polígono parroquial (OSM): 6 de 97.
- 3.2 Sin nombre (OSM): 16 — culto: 2, educación: 2, recreación/deporte: 6, salud: 1, turismo: 5.
- 3.3 No son punto de aglomeración: 1.
  - `osm:node/1778234312` Galería Ayo (tourism=artwork): tourism=artwork (obra en el espacio público)
- Registros oficiales: 8; ubicación: osm_emparejado 8.
  - Emparejamiento ambiguo `msp:2542` DISPENSARIO SSC PUNTA CORRAL: similitud 100 con 'Dispensario SSC Punta Corral'; AMBIGUO, otros candidatos: osm:way/634433487 'Punto de Salud Punta Corral'
- 4 Deduplicación: 16 elementos fusionados en otros.
  - Reglas que intervinieron: misma_categoria_50m 15, dentro_de_poligono 8, mismo_osm_id 8, nombre_similar_200m 8.
- Barrido final (4c): 7 pares todavía candidatos, todos resueltos como lugares distintos (ver `duplicados.csv`, acción 'no fusionado').
- **Limpio: 66 puntos.**

## Por categoría y fuente

| categoría | osm | amie | msp | total |
|---|---|---|---|---|
| comercio | 13 | 0 | 0 | 13 |
| culto | 9 | 0 | 0 | 9 |
| educación | 2 | 6 | 0 | 8 |
| recreación/deporte | 1 | 0 | 0 | 1 |
| residencial/barrio | 22 | 0 | 0 | 22 |
| salud | 2 | 0 | 2 | 4 |
| servicios públicos | 4 | 0 | 0 | 4 |
| turismo | 5 | 0 | 0 | 5 |

