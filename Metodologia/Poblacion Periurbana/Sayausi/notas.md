# Sayausí — notas

**Fuente:** PDOT Sayausí 2023-2027, publicado en el Registro Oficial, Edición Especial Nº 1124 (3 de marzo de 2026) (`fuentes/Sayausi/3-PUBLICACION-REGISTRO-OFICIAL-ALINEACION-PDOT-2023-2027.pdf`, de gadsayausi.gob.ec).
- p. 241, **Tabla 80** "Número de habitantes por barrios" (INEC-CPV 2022, por sexo): 11 barrios.
- p. 245, **Tabla 83** "Densidad poblacional por comunidades": áreas (ha). Suma 27 974 ha, igual a la Tabla 106 del diagnóstico cantonal de Cuenca.

**Año del dato:** 2022. **Tipo:** `oficial`. La suma da 10 352, igual al Censo 2022, y el factor es 1.

**Problema técnico:** el PDF tiene fuentes sin mapeo Unicode, así que `pdftotext` no extrae texto. Las tablas se leyeron renderizando las páginas como imagen.

**Coordenadas:** centro poblado del GAD Cuenca dentro del polígono de comunidad (los 11 barrios coinciden con los 11 polígonos del GAD). "San Miguel de Putushí" corresponde al polígono "SAN MIGUEL".

**Ojo:** Marianza (17 880 ha) y Bellavista (6 092 ha) son enormes y casi todo es Parque Nacional Cajas. Su punto está en el centro poblado, pero el Voronoi les dará mucho territorio vacío.
