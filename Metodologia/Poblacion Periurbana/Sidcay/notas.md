# Sidcay — notas

**PDOT:** no se encontró una copia oficial. Solo hay "PDOT PARROQUIA RURAL SIDCAY 2020 FINAL PLANIFICA ECUADOR" en Scribd (https://www.scribd.com/document/655577961), que no es descargable sin cuenta y no es fuente oficial. El GAD no tiene sitio web activo. Pendiente: pedir el PDOT al GAD o descargar la copia de Scribd para revisar si trae población por comunidad (sería de 2010).

**Método (plan B, `estimado`):** se toma la población de los sectores anonimizados del Censo 2022 (`fuentes/censo/sectores_anonimizados_2022_periurbanas.gpkg`, campo `pob_t`) y se reparte entre los polígonos de comunidad del GAD Cuenca (`fuentes/ide_cuenca/dahp_limites_comunidades_ccuenca.geojson`, recortados al límite OSM) en proporción al área de cada sector que cae en cada comunidad. Así lo hizo también el PDOT de Turi. Los sectores que no tocan ninguna comunidad van a la más cercana. La suma es el Censo 2022 exacto.

**Coordenadas:** centro poblado del GAD (`ide_cuenca/ide_jerarquia_asentamientos.geojson`) dentro del polígono; si no hay, centroide ponderado por población de los sectores.

**Precisión esperada:** en las parroquias con tabla oficial, este método tuvo un error mediano por comunidad del 5 % (Turi) al 50 % (Sayausí). Ver `consolidado/validacion_plan_b.csv` y el README.

**Comunidades:** las 18 de la capa del GAD. Nombres truncados completados: Centro Parroquial, El Balcón del Guabo, Altos de Machángara, Jesús del Gran Poder. La Tabla 106 del diagnóstico cantonal 2021 da 19 comunidades.
