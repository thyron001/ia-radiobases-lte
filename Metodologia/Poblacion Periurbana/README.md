# Población por barrios de las parroquias periurbanas de Cuenca

Población por barrio o comunidad, con un punto (lat/lon), para las 10 parroquias periurbanas
(Baños, Turi, Paccha, Nulti, Llacao, Ricaurte, Sidcay, Sinincay, Sayausí, San Joaquín) y El Valle.
Cada parroquia queda llevada al Censo 2022 y proyectada a 2026. El encargo está en
[handoff_poblacion.md](handoff_poblacion.md).

Todo se genera con:

```
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\pipeline\scripts\extraer_poblacion_periurbana.py
```

## Estado por parroquia

| Parroquia | Fuente de la población por barrio | Año del dato | Barrios | Tipo | Factor a 2022 | P2022 | r anual | P2026 |
|---|---|---|---|---|---|---|---|---|
| Turi | PDOT 2024, Cuadro 2.2.4, p. 134 | 2022 | 22 | ajustado | 0,99964 | 13 901 | 3,74 % | 16 103 |
| Sayausí | PDOT 2023-2027 (R.O. 1124, 2026), Tabla 80, p. 241 | 2022 | 11 | oficial | 1 | 10 352 | 1,69 % | 11 072 |
| Ricaurte | PDOT (Power BI del GAD), pág. 12 "Población barrial" | 2022 | 40 | ajustado | 0,99981 | 26 919 | 2,72 % | 29 972 |
| Baños | PDOT 2020-2025, Tablas 96-97, pp. 212-213 | 2010 | 10 | ajustado | 1,2935 | 21 797 | 2,11 % | 23 698 |
| San Joaquín | PDOT 2019-2023, Tablas 21 y 36, pp. 118 y 153 | 2010 | 24 | ajustado | 1,3727 | 10 728 | 3,04 % | 12 095 |
| El Valle | PDOT 2019-2022, Tabla 4-51, pp. 191-192 | 2010 | 49 | ajustado | 1,4307 | 34 785 | 3,08 % | 39 269 |
| Llacao | Plan B (PDOT 2023-2027 sin dato por comunidad) | 2022 | 17 | estimado | 1 | 7 468 | 2,83 % | 8 349 |
| Sinincay | Plan B (PDOT 2023-2027 solo da rangos) | 2022 | 43 | estimado | 1 | 26 725 | 4,45 % | 31 811 |
| Paccha | Plan B (PDOT no encontrado) | 2022 | 24 | estimado | 1 | 8 497 | 2,29 % | 9 302 |
| Nulti | Plan B (PDOT no encontrado) | 2022 | 15 | estimado | 1 | 6 707 | 3,69 % | 7 753 |
| Sidcay | Plan B (PDOT oficial no encontrado) | 2022 | 18 | estimado | 1 | 5 039 | 1,90 % | 5 433 |
| **Total** | | | **273** | | | **172 918** | | **194 857** |

- **oficial:** la tabla del PDOT ya suma el Censo 2022.
- **ajustado:** tabla del PDOT escalada al Censo 2022 (en Turi y Ricaurte solo corrige un redondeo de 5 habitantes).
- **estimado:** plan B, explicado abajo.

Detalles, problemas y decisiones de cada parroquia: `<Parroquia>/notas.md`.

Comprobado por el script (`consolidado/verificacion.csv`):
- La suma de `poblacion_2022` de cada parroquia es **exactamente** el Censo 2022. Los enteros se redondean por restos mayores.
- Las 273 filas tienen coordenadas y **todas caen dentro de su parroquia OSM** (`admin_level=8`; en Ricaurte, `admin_level=9`). Una (Cristo del Consuelo, San Joaquín) se movió 156 m al interior y queda anotado.
- 272 de 273 caen también dentro del límite parroquial del GAD Cuenca. La excepción es Guaguazhumi (Nulti), a 61 m del borde.

## Salidas

```
<Parroquia>/poblacion_barrios.csv          tabla final por parroquia (columnas del handoff)
<Parroquia>/notas.md                       página/tabla de origen, problemas, decisiones
consolidado/poblacion_barrios_periurbanas.csv   las 11 juntas (273 filas)
consolidado/poblacion_barrios_periurbanas.gpkg  capa barrios (puntos) + comunidades_gad (polígonos), EPSG:32717
consolidado/crecimiento_parroquias.csv          P2010, P2022, r, tasa INEC, proyección cantonal INEC
consolidado/validacion_plan_b.csv               plan B contra las tablas oficiales
consolidado/verificacion.csv                    punto dentro de la parroquia (OSM y GAD)
```

Columnas de `poblacion_barrios.csv`: `parroquia, N, barrio, lat, lon, metodo_coord, area_ha,
poblacion_fuente, anio_fuente, fuente, pagina_tabla, factor_ajuste_2022, poblacion_2022,
tasa_crec_anual, poblacion_2026, tipo_dato, notas`.
- `area_ha`: el área que da el PDOT. Si el PDOT no la da, el área del polígono GAD o del mapa del PDOT.
- `poblacion_fuente`: en el plan B tiene decimales porque es el resultado del reparto.

## Fuentes (`fuentes/`, sin modificar)

| Carpeta | Documento | Origen |
|---|---|---|
| `censo/01_2022_CPV_Estructura_poblacional.xlsx` | Tabla 5.2: P2010 (recalculada a límites 2022), P2022 y tasa por parroquia | censoecuador.gob.ec/resultados-censo |
| `censo/sectores_anonimizados_2022_periurbanas.gpkg` | Recorte a las 11 parroquias de `sectores_anonimizados.gpkg` (INEC, CapaSectores.zip, 423 MB): `pob_t` y `v_pres` por sector. Sus sumas por parroquia igualan el Censo 2022. | ecuadorencifras.gob.ec/documentos/web-inec/capa/CapaSectores.zip |
| `censo/Cantonal.zip`, `Boletin_tecnico_proy_rev2025_vfinal.pdf` | Proyecciones INEC rev. 2024 (base Censo 2022), solo a nivel cantonal | ecuadorencifras.gob.ec/proyecciones-poblacionales |
| `censo/Serie-Historica-1950-2022.xlsx`, `DICCIONARIO_BDD_SECTOR.xlsx` | Referencia (serie cantonal; diccionario) | censoecuador.gob.ec |
| `Turi/PDOT2024F.pdf` | PDOT Turi 2024 | turi.gob.ec |
| `Sayausi/3-PUBLICACION-...-2023-2027.pdf` | PDOT Sayausí 2023-2027, R.O. Ed. Esp. 1124 | gadsayausi.gob.ec/pdot |
| `Ricaurte/powerbi_poblacion_barrial_ricaurte.csv` | Transcripción del Power BI del PDOT (población, área y centroide de 40 barrios) | ricaurte.gob.ec → PDOT vigente |
| `Banos/PDOT_BANOS_2020_2025_Alineacion.pdf`, `PDOT_2024.pdf`, `RESUMEN_EJECUTIVO_PDOT_BANOS_v103.pdf` | PDOT Baños 2020 y 2024 | parroquiabanos.gob.ec/pdot (Google Drive) |
| `San_Joaquin/PDOT-SAN-JOAQUIN.pdf` | PDOT San Joaquín 2019-2023 | gadsanjoaquin.gob.ec/pdyot |
| `Llacao/PDOT-Llacao_merged.pdf`, `PDOT-segundo-debate.pdf` | PDOT Llacao 2023-2027 | gadllacao.gob.ec/azuay/pdot |
| `Sinincay/PDOT-FINAL-IMPRESION.pdf` | PDOT Sinincay 2023-2027 | sinincay.gob.ec |
| `ide_cuenca/dahp_limites_comunidades_ccuenca.geojson` | Polígonos de las comunidades rurales del cantón (SIL-Local, GAD Cuenca) | WFS ide.cuenca.gob.ec/geoserver |
| `ide_cuenca/dgpt_limites_limite_parroquias_rurales.geojson`, `..._cabeceras_urbano_parroquiales.geojson`, `dahp_limites_parroquias_ccuenca.geojson` | Límites parroquiales del GAD | idem |
| `ide_cuenca/ide_jerarquia_asentamientos.geojson` | Puntos de centros poblados (localidades DPA 2001) con nombre de comunidad | idem |
| `osm/` | Límites parroquiales OSM (`admin_level=8`, y Ricaurte `admin_level=9` por Nominatim) y nodos `place=*`. Descargados el 13-oct-2026. | Overpass (maps.mail.ru) / Nominatim |
| `cuenca_cantonal/` | Diagnósticos del PDOT cantonal 2021 y 2023-2027. La Tabla 106 (p. 552 del de 2021) da el número de comunidades por parroquia. | cuenca.gob.ec |

`fuentes/` pesa unos 294 MB, casi todo en los PDF de los PDOT.

## Método

1. **Población base:** la tabla de población por comunidad del PDOT vigente más reciente. Se anota el año del dato, que no siempre es el de publicación: Baños, San Joaquín y El Valle publican cifras del Censo 2010.
2. **Ajuste al Censo 2022:** `pob_2022 = pob_fuente × P2022 / suma_fuente`. P2022 es la de la tabla 5.2 del INEC. El factor queda en `factor_ajuste_2022`. Escalar una tabla de 2010 supone que todas las comunidades crecieron igual, cosa que no pasa en parroquias periurbanas (crece más el borde con la ciudad).
3. **Tasa de crecimiento:** `r = (P2022 / P2010)^(1/12) − 1` por parroquia.
   - P2010 es la del INEC **recalculada a los límites de 2022** (tabla 5.2), así que los cambios de límites entre censos ya están corregidos. Por ejemplo, Baños tiene 16 851 en el censo 2010 original y 16 962 a límites 2022.
   - La tabla 5.2 trae también la tasa INEC (exponencial, `ln(P2022/P2010)/12`); queda en `tasa_inec_tabla52_pct` como referencia.
4. **Proyección:** `pob_2026 = pob_2022 × (1 + r)^4`.
5. **Plan B** (Llacao, Sinincay, Paccha, Nulti, Sidcay): la población de los sectores anonimizados 2022 se reparte entre los polígonos de comunidad del GAD Cuenca según la proporción de área de cada sector en cada comunidad. Así lo hizo el consultor del PDOT de Turi. Las filas quedan marcadas `estimado`.
6. **Coordenadas**, en este orden:
   1. mapa del propio PDOT (Ricaurte: centroide del polígono de cada barrio en el Power BI);
   2. centro poblado del GAD Cuenca dentro del polígono de la comunidad;
   3. centroide del polígono ponderado por la población de los sectores 2022;
   4. nodo OSM, si el barrio no tiene polígono (un caso: El Carmen del Guzho, Turi).

   El Valle conserva sus puntos. Los polígonos del GAD son los mismos con los que están dibujados los mapas de los PDOT: las áreas coinciden con las de las tablas de Turi, Sayausí y Baños. Por eso se prefirieron a buscar cada nombre en OSM o Nominatim, que tienen muy pocas comunidades rurales.

### Proyecciones oficiales posteriores a 2022

El INEC publicó *Estimaciones y Proyecciones de Población, revisión 2024* (3.ª ed., dic. 2025) con base en el Censo 2022, pero **solo hasta nivel cantonal**. No hay proyección por parroquia.
- Cantón Cuenca: 612 574 (2022) → 628 740 (2026), es decir **0,65 % anual**. Son cifras al 30 de junio y corregidas por omisión censal.
- La tasa intercensal de estas parroquias va de 1,7 % a 4,5 % anual.

**Se usa la tasa intercensal por parroquia**, como pide el handoff. Las dos cifras quedan en `crecimiento_parroquias.csv`.

**Advertencia:** si el crecimiento 2022-2026 se frena como proyecta el INEC para el cantón, la proyección 2026 de este trabajo estaría sobreestimada. La diferencia sería de entre 4 % (Sayausí) y 16 % (Sinincay) según la parroquia. Para el Random Forest esto casi no importa si se usa la población como variable relativa (densidad, rango), porque el factor de crecimiento es el mismo para todos los barrios de una parroquia.

### Precisión del plan B

En las parroquias con tabla oficial se comparó el plan B con la tabla del PDOT (`validacion_plan_b.csv`, ambas sumando el mismo total):

| Parroquia | Año de la tabla | Error mediano por comunidad | Correlación |
|---|---|---|---|
| Turi | 2022 | 5 % | 0,79 |
| San Joaquín | 2010 | 23 % | 0,82 |
| Baños | 2010 | 26 % | 0,63 |
| Sayausí | 2022 | 50 % | 0,93 |

Se puede esperar un error de entre 5 y 50 % por comunidad, porque la población no se reparte de forma uniforme dentro de cada sector. Los totales parroquiales son exactos. Se probó ponderar con edificios de OSM en lugar de área, pero empeoró: OSM tiene mapeado entre el 1 % y el 84 % de las viviendas, según la parroquia.

## Pendientes y dudas

1. **PDOT de Paccha, Nulti y Sidcay:** no están publicados en línea. Hay que pedirlos a los GAD parroquiales. Si traen población por comunidad, cambian de `estimado` a `oficial`/`ajustado`. De Sidcay hay una copia 2020 en Scribd (no oficial) que podría revisarse.
2. **Baños, San Joaquín y El Valle** tienen dato de 2010 escalado. Si sus GAD publican (o entregan) la tabla 2022 por comunidad, conviene reemplazarla. Baños tiene PDOT 2024, pero sin ese dato.
3. **Tasa de crecimiento:** decidir si se mantiene la intercensal o se corrige con la desaceleración de la proyección cantonal INEC (ver la advertencia de arriba).
4. **Comunidades muy grandes con un solo punto:** Nero (Baños, 20 000 ha), Marianza y Bellavista (Sayausí), Soldados y Sustag (San Joaquín), Racar (Sinincay). El Voronoi les asignará mucho territorio vacío (páramo, Parque Nacional Cajas). Es preferible que el pipeline limite la población a zonas habitables o use las propias celdas.
5. **Ricaurte:** el informe Power BI es la única versión del PDOT que publica el GAD. No se encontró un documento PDF con número de tabla.
6. **Baños:** los nombres de comunidad del PDOT 2020 y de la capa del GAD no coinciden (Minas ↔ "Guadalupano"). Se emparejaron por área (detalle en `Banos/notas.md`).
7. **Integración con el pipeline:** `construir_dataset_prueba.py` leía `poblacion_comunidades_pdot.csv` (El Valle, 2010), que ahora está en `fuentes/El_Valle/`, y hay que adaptarlo a las 11 parroquias. Falta decidir qué columna usar (`poblacion_2022` o `poblacion_2026`) y apuntarlo a `consolidado/poblacion_barrios_periurbanas.csv`.
