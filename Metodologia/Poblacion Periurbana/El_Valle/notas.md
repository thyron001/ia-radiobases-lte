# El Valle — notas

**Fuente:** sin cambios respecto a lo que ya existía. Este archivo solo agrega el ajuste a 2022, la tasa y la proyección.
- `Metodologia/Poblacion El Valle/PDOT-EL-Valle_completo.pdf`: actualización PDOT El Valle 2019-2022 (2020). Pp. 191-192 del PDF, **Tabla 4-51** "Densidad y peso poblacional por comunidades", fuente CNPV 2010.
- Población y área: `pipeline/datos/normalizado/poblacion_comunidades_pdot.csv` (49 comunidades, suma 24 314 = Censo 2010 original).
- Coordenadas: `Metodologia/Poblacion El Valle/poblacion_comunidades.csv`, sin tocar.

**Tipo:** `ajustado`, factor 34 785 / 24 314 = **1,4307**.

**Ojo:**
- El dataset de prueba (`construir_dataset_prueba.py`) sigue leyendo la población 2010 del CSV normalizado. Para usar 2022 o 2026 hay que apuntarlo a `El_Valle/poblacion_barrios.csv`.
- La P2010 del INEC a límites 2022 es 24 178 (no 24 314). Por eso la tasa usa 24 178.
