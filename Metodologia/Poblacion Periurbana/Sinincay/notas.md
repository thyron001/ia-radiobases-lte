# Sinincay — notas

**PDOT revisado:** PDOT Sinincay actualización 2023-2027 (`fuentes/Sinincay/PDOT-FINAL-IMPRESION.pdf`, de sinincay.gob.ec).
- pp. 148-150 (sección 2.2.2.2 y Mapa 37): **solo rangos** de población por asentamiento (409-572, 318-409, etc.), sacados de los sectores anonimizados 2022. No hay cifras por comunidad, así que no sirve como dato oficial. Sí se usa para confirmar los nombres.

**Método (plan B, `estimado`):** se toma la población de los sectores anonimizados del Censo 2022 (`fuentes/censo/sectores_anonimizados_2022_periurbanas.gpkg`, campo `pob_t`) y se reparte entre los polígonos de comunidad del GAD Cuenca (`fuentes/ide_cuenca/dahp_limites_comunidades_ccuenca.geojson`, recortados al límite OSM) en proporción al área de cada sector que cae en cada comunidad. Así lo hizo también el PDOT de Turi. Los sectores que no tocan ninguna comunidad van a la más cercana. La suma es el Censo 2022 exacto.

**Coordenadas:** centro poblado del GAD (`ide_cuenca/ide_jerarquia_asentamientos.geojson`) dentro del polígono; si no hay, centroide ponderado por población de los sectores.

**Precisión esperada:** en las parroquias con tabla oficial, este método tuvo un error mediano por comunidad del 5 % (Turi) al 50 % (Sayausí). Ver `consolidado/validacion_plan_b.csv` y el README.

**Particularidad:** la capa del GAD tiene un polígono de código 00 ("AREA COMUNAL/URB", 2 337 ha, la mitad de la parroquia) con unos 7 400 habitantes. Para no concentrarlos en un solo punto, ese polígono se dividió en celdas de Voronoi alrededor de los 5 centros poblados del GAD que caen dentro: Racar, San José de Balzay, Santa Cecilia, La Dolorosa y San Mateo de la Cerámica. Por eso hay 43 filas en vez de 39.

**Ojo:** Racar se queda con una celda de 1 846 ha (la zona alta). Su punto está en el centro poblado.
