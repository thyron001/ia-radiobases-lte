## ¿Ayuda ampliar la zona o sacar a Nulti y Paccha? (10-nov-2026)

Pregunta (experimento controlado sobre el modelo de la sesión 5): ¿mejora el modelo si (a) se amplía la zona con
parroquias rurales parecidas a El Valle, o (b) se saca a Nulti y Paccha del entrenamiento (siguen en la predicción y en
la lista de candidatas)? Mismo modelo en los cuatro escenarios: las 10 variables de `ConVias_10_b`, Random Forest de 300
árboles, hoja mínima 10, `max_features = sqrt` (`sesion_5_con_vias/salidas/config_final.json`), positivos a ≤ 250 m de una
celda con torre, pseudo-ausencias a > 500 m de toda torre, ensamble de bosques con 1 pseudo-ausencia por positivo.
No se tocó ninguna sesión anterior ni `00_preparacion` (se importan funciones de ellos; los `__pycache__` generados se borraron).

- **E1 base** (11 parroquias; reproduce la sesión 5) · **E2 ampliada** (+8 parroquias) · **E3 base sin pseudo-ausencias de
  Nulti/Paccha** · **E4 ampliada sin pseudo-ausencias de Nulti/Paccha**.
- **Comprobación de la reproducción:** `evaluar_fuera_de_bloque` de la sesión 5 con la configuración de `comparar.py`
  da AUC 0,827 ± 0,023 y captura 0,425 sobre `dataset_sesion5.csv`, idéntico a `comparacion.json` (ConVias_10_b).

### Criterio de «parroquia parecida a El Valle» (`seleccionar_parroquias.py`)
- Candidatas: las 10 parroquias rurales del cantón que no están en el modelo (límites del GAD): Tarqui, Quingeo, Cumbe,
  Victoria del Portete, Checa, Chiquintad, Octavio Cordero Palacios, Santa Ana, Molleturo y Chaucha. Cuenca urbana y el
  Parque Nacional Cajas quedan fuera. «San Cristóbal» (nombrada en el encargo) no aparece como parroquia en el GAD ni en
  el Censo 2022, ni como comunidad en los datos: no se pudo evaluar.
- Para cada parroquia (candidatas y las 10 actuales distintas de El Valle) se arma la zona poblada con el mismo recorte
  de `delimitar_zona_estudio.py` y se mide qué fracción cae en el **rango de El Valle**, que sale de El Valle como en ese
  script: altitud ≤ 3100 m (máximo de El Valle en el DEM), distancia a barrio ≤ 1678 m (máximo en El Valle) y densidad
  entre 52 y 6761 hab/km² (mínimo y máximo de sus celdas).
- **Regla sin umbral puesto a mano:** una candidata entra si su índice es al menos el de la menos parecida de las
  parroquias que el estudio ya acepta (Sayausí, 32 %). Entran 8: Santa Ana 80 %, Octavio Cordero Palacios 74 %, Tarqui
  73 %, Checa 67 %, Chiquintad 60 %, Quingeo 52 %, Cumbe 40 %, Victoria del Portete 39 %. Se rechazan Molleturo (3 %) y
  Chaucha (0 %). (`datos/criterio_parroquias.csv`, figura 02.)
- Zona añadida (`construir_dataset_ampliado.py`): (barrios + 2 km) ∩ parroquia − Cajas, sin islas, recortada al perfil de
  El Valle (altitud y distancia, como Baños, San Joaquín y Sayausí), sin fragmentos de < 10 celdas y sin las celdas de la
  zona actual: **37 977 celdas (380 km²)** que suman a las 25 069 (251 km²).
- **Radiobases LTE reales que aporta cada parroquia nueva** (celdas con torre / estructuras en la zona añadida; entre
  paréntesis, estructuras en toda la parroquia): Tarqui 3/3 (3), Santa Ana 2/2 (2), Cumbe 1/2 (4), Checa 1/1 (1),
  Octavio Cordero Palacios 1/1 (1), Quingeo 1/1 (1), Victoria del Portete 1/1 (1), Chiquintad 0/0 (0). Total: **10 celdas
  con torre** (+161 celdas positivas). Densidad de celdas con torre: 0,026/km² en lo añadido contra 0,159/km² en la zona
  actual (6 veces menos).

### Datos que faltaban o se sustituyeron (el entorno no alcanza OSM)
- **OSM bloqueado** (Overpass, Nominatim y Geofabrik responden 403 del proxy). Las **vías** de las parroquias nuevas
  salen de **Overture Maps** (versión 2026-10-21.0, bucket público de S3), con las mismas clases que OSM y el mismo
  filtro de la variante `_b` (sin service, track, unclassified, living_street ni sendas). Comprobación en las celdas
  actuales (4000 al azar): correlación con las de OSM 0,986 / 0,992 / 0,989 (500 m / 1 km / 2 km), cociente de sumas
  0,96 / 0,96 / 0,99. Las celdas actuales conservan sus valores de OSM de la sesión 5.
- **PoI de las parroquias nuevas: no conseguidos.** AMIE y MSP no traen coordenadas y las geocodificaron con Nominatim
  (bloqueado); OSM tampoco. La zona nueva usa solo barrios + 2 km. Ninguna de las 10 variables usa PoI.
- **Población:** no hay tabla de barrios (PDOT) ni sectores INEC de las parroquias nuevas. Se usa P2026 de cada parroquia
  (Censo 2022 y tasa 2010-2022, tabla 5.2 del INEC) repartida entre los centros poblados del GAD (puntos de
  `ide_jerarquia_asentamientos`) en proporción a su población INEC 2001, y el mismo Voronoi de la sesión 5. Aplicado a las
  parroquias actuales, la población por celda tiene correlación 0,64 (Spearman 0,82) con la de los PDOT, y `poblacion_2km`
  y `poblacion_5km`, 0,97 y 0,99: la población a 2 y 5 km es fiable; la de la celda es aproximada.
- **Terreno:** DEM Copernicus GLO-30 por `/vsicurl` (mismo procedimiento de `extraer_topografia_periurbanas.py`) para todo
  el cantón (`descargar_dem_ampliado.py`; el TIF de 30 MB no se sube: se regenera con ese script). Las 4 variables de
  terreno recalculadas sobre las celdas actuales coinciden con las guardadas (correlación ≥ 0,998).
- **Radiobases:** se releyeron las tablas de la ARCOTEL con las funciones de `extraer_radiobases_lte.py` para todo el
  cantón + 5 km (`radiobases_cantonales.py`). En las 11 parroquias dan 58 sitios contra 57 de la sesión 5: la diferencia son
  dos torres en el borde (límites OSM contra GAD); las celdas actuales conservan sus etiquetas de la sesión 5.
- **Cobertura 4G:** no hay mapas fuera de las 11 parroquias, así que el filtro de déficit de los sitios recomendados solo
  existe en la zona actual; en las parroquias nuevas se da una lista aparte sin filtro (`sitios_nuevas_*.csv`).
- Las celdas actuales no cambian de valor en ningún escenario (la población a 2 y 5 km de las celdas nuevas sí incluye las
  celdas actuales vecinas): lo único que cambia entre escenarios es el entrenamiento.

### Validación (todas sin fuga; `modelo_s6.py`)
- **CV espacial por bloques de 2 km corregida** (`correr_cv_espacial.py`): para predecir un pliegue se quitan del
  entrenamiento sus celdas y todas las que están a ≤ 500 m (buffer = 2 × el radio de 250 m de los positivos), de modo que
  ningún positivo vecino de una torre de prueba cruce el borde del bloque. Auditoría con `auditar_fuga`: 0 positivos de
  entrenamiento a ≤ 250 m de una torre de prueba (59 ± 12 por repetición sin el buffer). Sin la corrección el AUC de E1
  es 0,877 ± 0,012 y con ella 0,847 ± 0,013 (la fuga infla 0,030 con el modelo de 10 variables; con el de 16 el 30-oct fue
  0,83 → 0,77). 20 repeticiones: cada una reparte los bloques de otra forma, usa otras pseudo-ausencias y otras semillas; el
  reparto es común a los 4 escenarios (comparación en pareja). Los bloques se asignan sobre la unión de ambas zonas, así que
  una celda de la zona actual cae en el mismo pliegue en los 4 escenarios.
- **Una parroquia fuera** (`correr_parroquia_fuera.py`, 10 repeticiones): se predice cada parroquia con modelos que no vieron
  ninguna de sus celdas ni las que están a ≤ 500 m. En E2/E4 también se dejan fuera las 8 parroquias nuevas.
- **Torres ocultas** (`correr_torres_ocultas.py`, 3 tandas × 5 grupos = 86 casos de 30 torres): se esconde una quinta parte de
  las torres de la zona actual, se predice fuera de bloque (buffer 500 m) y se mira el percentil que alcanzan.
- **Incertidumbre:** además de la media ± desviación entre repeticiones, `bootstrap_torres.py` remuestrea las 40 torres de la
  zona actual (5000 veces) sobre la probabilidad media de cada escenario. La desviación entre repeticiones solo mide el
  azar del reparto/RF; el IC de las torres es la medida que manda.
- **Métricas:** AUC y captura del 10 % superior sobre las mismas celdas en los 4 escenarios (40 celdas con torre contra las
  celdas a > 500 m de toda torre de la zona actual); también sobre las parroquias nuevas y sobre la zona ampliada. Sitios
  recomendados (`sitios_recomendados.py`): regla de la sesión 5 (déficit ≥ 50 %, > 1 km de una torre, 15 sitios a 1,5 km) con
  la probabilidad media de la CV.
- **Sobre «10 pseudo-ausencias por positivo»:** el modelo de la sesión 5 usa **1** por positivo en cada bosque (`ratio_negativos = 1`,
  como las sesiones 3-5; las 10 por positivo eran de la S16 de la sesión 1). Los escenarios corren con 1 (para reproducir la
  sesión 5) y se repitió la CV con 10 como sensibilidad (8 repeticiones).

### Resultados (media ± desviación entre repeticiones; `salidas/comparacion_escenarios.csv`)
| | E1 base | E2 ampliada | E3 base sin N/P | E4 ampliada sin N/P |
|---|---|---|---|---|
| CV espacial: AUC zona actual (20 rep.) | 0,847 ± 0,013 | 0,851 ± 0,016 | 0,844 ± 0,017 | 0,848 ± 0,018 |
| CV espacial: captura 10 % zona actual | 0,435 ± 0,048 | 0,444 ± 0,065 | 0,414 ± 0,052 | 0,426 ± 0,044 |
| Parroquia fuera: AUC zona actual (10 rep.) | 0,860 ± 0,002 | 0,865 ± 0,004 | 0,866 ± 0,003 | 0,868 ± 0,003 |
| Parroquia fuera: captura 10 % | 0,483 ± 0,026 | 0,490 ± 0,032 | 0,485 ± 0,032 | 0,485 ± 0,024 |
| Torres ocultas: en el 10 % / 20 % superior (86 casos) | 50 % / 74 % | 51 % / 77 % | 48 % / 73 % | 49 % / 76 % |
| CV: AUC en las parroquias añadidas (10 torres) | 0,815 ± 0,051 | 0,729 ± 0,052 | 0,817 ± 0,057 | 0,749 ± 0,054 |
| Con 10 pseudo-aus./positivo: AUC zona actual (8 rep.) | 0,853 ± 0,010 | 0,861 ± 0,008 | 0,846 ± 0,011 | 0,861 ± 0,010 |
| Sitios (de 15) a < 1 km de los de E1 | 15 | 12 | 14 | 10 |

- **Diferencia en pareja contra E1 (CV espacial, AUC):** E2 +0,004 ± 0,012 (13 de 20 repeticiones mejoran; bootstrap de torres
  [−0,015, +0,032]); E3 −0,003 ± 0,006 (7 de 20; [−0,005, +0,006]); E4 +0,002 ± 0,012 ([−0,017, +0,031]). Una parroquia fuera: E2
  +0,006, E3 +0,006 ([−0,001, +0,014], 96 % de probabilidad de ser > 0, el caso más cercano a significativo), E4 +0,009.
- **Conclusión honesta:** ni ampliar ni sacar a Nulti y Paccha mejora el modelo de forma demostrable. Las diferencias de AUC
  están entre −0,007 y +0,009, varias veces por debajo de la incertidumbre de 40 torres (IC del AUC ±0,05; de las diferencias,
  ±0,02 a ±0,04) y cambian de signo según la validación (E3: −0,003 en CV, +0,006 con una parroquia fuera, −0,007 con 10
  pseudo-ausencias). Ampliar suma 161 positivos pero 37 385 pseudo-ausencias, y el modelo entrenado solo con la zona actual ya
  predice las torres de las parroquias añadidas (AUC 0,815, 10 torres) mejor que el entrenado con ellas (0,729). Sacar a Nulti y
  Paccha casi no cambia su puntaje: el 1,7 % de sus celdas está en el 10 % superior con ellas y el 2,3 % sin ellas. Cambian, eso
  sí, 3-5 de los 15 sitios recomendados al ampliar. **Decisión: mantener E1.**
- **Cautelas:** la evaluación descansa en 40 celdas con torre; las 10 variables se eligieron en la sesión 5 con las 11 parroquias
  (favorece a E1/E3); las variables de las parroquias nuevas son más aproximadas (población, vías de Overture); la ampliación
  añade casi solo ausencias (una torre cada 38 km² contra una cada 6 km²); las parroquias añadidas tienen 0-3 torres: su AUC por
  parroquia (figura 06) no es interpretable parroquia a parroquia.

**Archivos:**
- scripts (`scripts/`, en este orden): `extraer_vias_overture.py`, `descargar_dem_ampliado.py`, `radiobases_cantonales.py`,
  `seleccionar_parroquias.py`, `construir_dataset_ampliado.py`, `modelo_s6.py` (motor), `correr_cv_espacial.py` (`--control`
  para la fuga; `--ratio 10`), `correr_parroquia_fuera.py` (con `--solo_prob` guarda las probabilidades para el bootstrap),
  `correr_torres_ocultas.py`, `sitios_recomendados.py`, `bootstrap_torres.py`, `comparar_escenarios.py`, `figuras.py`,
  `reporte_sesion6.py`. Tiempos con 4 núcleos: CV 20 repeticiones ≈ 27 min, parroquia fuera ≈ 30 min, torres ocultas ≈ 20 min.
- `datos/`: `dataset_sesion6.csv` (63 046 celdas: las 25 069 actuales y 37 977 nuevas; 10 variables y etiquetas),
  `criterio_parroquias.csv`, `aporte_parroquias_nuevas.csv`, `validacion_variables.json`, `barrios_nuevos.gpkg`,
  `radiobases_lte_canton.gpkg/.csv`, `vias_overture.gpkg`.
- `salidas/`: `comparacion_escenarios.csv` (los 4 escenarios), `comparacion_pareada.csv`, `bootstrap_torres.csv`, `control_fuga.csv`,
  `cv_espacial_repeticiones_ratio1.csv` y `_ratio10.csv`, `parroquia_fuera_*.csv`, `torres_ocultas.csv`, `sitios_*.csv`,
  `prob_*.npy`, `figuras/*.png` (8), `resumen.md` y `conclusion.md` (texto del reporte) y **`reporte_sesion6.pdf`**.
- Entorno: Python 3.13 con scikit-learn 1.9.1, scipy 1.17.1, geopandas 1.2.0, rasterio, pyarrow, duckdb (las versiones fijadas de
  `requirements.txt` son las de Python 3.11 de la sesión 5; con ellas y estas la reproducción de la sesión 5 fue idéntica).
