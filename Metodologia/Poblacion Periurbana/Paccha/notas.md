# Paccha — notas

**PDOT:** no se encontró. paccha.gob.ec/azuay no publica el PDOT (solo rendición de cuentas y documentos hasta 2018), y la búsqueda web (GAD, SNI, Registro Oficial, repositorios) no dio resultado. Pendiente: pedirlo al GAD parroquial.

**Método (plan B, `estimado`):** se toma la población de los sectores anonimizados del Censo 2022 (`fuentes/censo/sectores_anonimizados_2022_periurbanas.gpkg`, campo `pob_t`) y se reparte entre los polígonos de comunidad del GAD Cuenca (`fuentes/ide_cuenca/dahp_limites_comunidades_ccuenca.geojson`, recortados al límite OSM) en proporción al área de cada sector que cae en cada comunidad. Así lo hizo también el PDOT de Turi. Los sectores que no tocan ninguna comunidad van a la más cercana. La suma es el Censo 2022 exacto.

**Coordenadas:** centro poblado del GAD (`ide_cuenca/ide_jerarquia_asentamientos.geojson`) dentro del polígono; si no hay, centroide ponderado por población de los sectores.

**Precisión esperada:** en las parroquias con tabla oficial, este método tuvo un error mediano por comunidad del 5 % (Turi) al 50 % (Sayausí). Ver `consolidado/validacion_plan_b.csv` y el README.

**Comunidades:** las 24 de la capa del GAD. Nombres truncados completados: San Miguel de Baguanchi, Playa del Rosario y Centro Parroquial.

**Contraste:** la capa `jerarquia_asentamientos` del GAD trae población por comunidad en Paccha, pero son cifras redondas (120, 160, 200, 320…), de año y método desconocidos, y suman 5 229, menos que el Censo 2010 (6 476). No se usaron como dato.
