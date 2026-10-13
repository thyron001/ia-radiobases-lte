# Turi — notas

**Fuente:** PDOT parroquia Turi, actualización 2024 (`fuentes/Turi/PDOT2024F.pdf`, publicado en turi.gob.ec).
- p. 134 del PDF, **Cuadro 2.2.4** "Población de las comunidades de la parroquia Turi" (fuente INEC 2022). Trae 22 comunidades con población y área.
- p. 132, Cuadro 2.2.3: población por sector anonimizado 2022. El consultor la asignó a comunidades cruzando los sectores con los límites de comunidad.

**Año del dato:** 2022 (Censo).

**Tipo:** `ajustado`. El cuadro suma **13 906**, pero su fila "Total" dice 13 901 = Censo 2022. Se escaló por 13 901 / 13 906 = 0,99964 (es redondeo del consultor).

**Coordenadas:** centro poblado del GAD Cuenca (`jerarquia_asentamientos`) dentro del polígono de comunidad del GAD; si no hay, centroide ponderado por población de los sectores INEC 2022.
- "Turi Centro Parroquial" se ubicó en la unión de los polígonos GAD Turi Centro, Virgen de la Nube y San Isidro. Esos dos últimos no aparecen aparte en el PDOT; las áreas del PDOT (268 ha) cuadran mejor con la unión.
- "El Carmen del Guzho" no tiene polígono en la capa del GAD; se usó el nodo OSM `place=hamlet` "Carmen de Guzho", que cae dentro del límite OSM de Turi.

**Validación del plan B:** aquí el plan B coincide bien con el PDOT (error mediano 5 %), lógico porque el PDOT usó el mismo método.
