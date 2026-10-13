# Ricaurte — notas

**Fuente:** informe Power BI "Mapeo de Ricaurte – Plan de Desarrollo y Ordenamiento Territorial" (TEC Azuay). Es lo que el GAD enlaza como "PDOT vigente" en https://ricaurte.gob.ec/#/transparencia/pdot-vigente (botón "Revisa aquí el PDOT"). No hay PDF del PDOT.
- Pág. 12/21 "Población barrial", visual "Población total por barrio" → "Mostrar como tabla": 40 barrios, suma 26 924.
- Pág. 2/21 "Mapeo de Ricaurte": mapa de barrios con un GeoJSON incrustado (NOMBRE, POBLACIÓN, AREA y polígono). La población del mapa es idéntica a la de la tabla.
- Transcripción en `fuentes/Ricaurte/powerbi_poblacion_barrial_ricaurte.csv`.

**Año del dato:** 2022 (el total 26 924 corresponde al Censo 2022: 26 919, diferencia de 5).

**Tipo:** `ajustado`, factor 26 919 / 26 924 = 0,99981.

**Coordenadas:** centroide de cada polígono del mapa del PDOT, calculado sobre la geometría completa. Se comprobó que cae dentro de su propio polígono en los 40 casos. Es la opción preferida del handoff (mapa del propio PDOT).

**Ojo:**
- En OSM, Ricaurte es `admin_level=9` (relación 3842916), no 8. La verificación usa ese límite.
- El dominio gadricaurte.gob.ec es de **Ricaurte de Chone (Manabí)**, no de Cuenca. Se descartó.
- Para extraer de nuevo los polígonos completos: en la pág. 2 del informe, los `path` del mapa tienen el Feature en `__data__` (D3).
