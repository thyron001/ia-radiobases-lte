# Nulti — notas

**PDOT:** no se encontró. El GAD no tiene sitio web activo (se probaron nulti.gob.ec, gadnulti.gob.ec y otras variantes), y la búsqueda web no encontró el PDOT. Pendiente: pedirlo al GAD parroquial.

**Método (plan B, `estimado`):** se toma la población de los sectores anonimizados del Censo 2022 (`fuentes/censo/sectores_anonimizados_2022_periurbanas.gpkg`, campo `pob_t`) y se reparte entre los polígonos de comunidad del GAD Cuenca (`fuentes/ide_cuenca/dahp_limites_comunidades_ccuenca.geojson`, recortados al límite OSM) en proporción al área de cada sector que cae en cada comunidad. Así lo hizo también el PDOT de Turi. Los sectores que no tocan ninguna comunidad van a la más cercana. La suma es el Censo 2022 exacto.

**Coordenadas:** centro poblado del GAD (`ide_cuenca/ide_jerarquia_asentamientos.geojson`) dentro del polígono; si no hay, centroide ponderado por población de los sectores.

**Precisión esperada:** en las parroquias con tabla oficial, este método tuvo un error mediano por comunidad del 5 % (Turi) al 50 % (Sayausí). Ver `consolidado/validacion_plan_b.csv` y el README.

**Comunidades:** las 15 de la capa del GAD.

**Ojo:**
- Guaguazhumi queda con 27 habitantes (área de 58 ha casi sin población según los sectores).
- En la capa de límites del GAD, Nulti no tiene código DPA (`dpa_parroq` vacío). Un punto queda fuera del límite GAD pero dentro del de OSM, que es el que pide el handoff.
