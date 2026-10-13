# Llacao — notas

**PDOT revisado:** PDOT Llacao 2023-2027 (`fuentes/Llacao/PDOT-Llacao_merged.pdf`, 531 pp., de gadllacao.gob.ec/azuay/pdot).
- Trae totales parroquiales (p. 169, Tabla 38: 2001, 2010, 2022) y densidad por sector censal (p. 340, Mapa 30). Las tablas "por comunidad" son de la encuesta de calidad de vida 2024 (emigración, agua, alcantarillado), no de población. **No hay población por comunidad.**
- `PDOT-segundo-debate.pdf` es un escaneo de 8 páginas del acta, sin datos.

**Método (plan B, `estimado`):** se toma la población de los sectores anonimizados del Censo 2022 (`fuentes/censo/sectores_anonimizados_2022_periurbanas.gpkg`, campo `pob_t`) y se reparte entre los polígonos de comunidad del GAD Cuenca (`fuentes/ide_cuenca/dahp_limites_comunidades_ccuenca.geojson`, recortados al límite OSM) en proporción al área de cada sector que cae en cada comunidad. Así lo hizo también el PDOT de Turi. Los sectores que no tocan ninguna comunidad van a la más cercana. La suma es el Censo 2022 exacto.

**Coordenadas:** centro poblado del GAD (`ide_cuenca/ide_jerarquia_asentamientos.geojson`) dentro del polígono; si no hay, centroide ponderado por población de los sectores.

**Precisión esperada:** en las parroquias con tabla oficial, este método tuvo un error mediano por comunidad del 5 % (Turi) al 50 % (Sayausí). Ver `consolidado/validacion_plan_b.csv` y el README.

**Comunidades:** las 17 de la capa del GAD. Los nombres truncados se completaron (Centro Parroquial). La Tabla 106 del diagnóstico cantonal 2021 dice que Llacao tiene 15 comunidades.
