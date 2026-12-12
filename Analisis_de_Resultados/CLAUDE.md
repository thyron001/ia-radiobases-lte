# Guía para escribir el Capítulo 5 (Resultados)

Esta carpeta evalúa los sitios que el modelo recomienda para Claro, CNT y Movistar en la parroquia El Valle. La guía indica qué reportes, resultados y figuras usar en el Capítulo 5 de la memoria, y en qué orden.

- **Estilo y LaTeX:** los decide la skill `redaccion-memoria`. Esta guía solo decide el contenido.
- **Cifras:** aquí llevan punto decimal y el redondeo de los reportes, y están comprobadas contra los CSV. Cópialas tal cual, para que el texto, las tablas y las figuras coincidan. El kappa de Radio Mobile en Claro, por ejemplo, se escribe 0.43 por decisión del autor, aunque sin redondear sea 0.4354.
- **Redacción:** no copies frases de los reportes ni de esta guía. Su registro no es el de la memoria.
- **Esta carpeta:** mientras escribes el capítulo, no la modifiques ni ejecutes sus scripts, porque sobrescriben resultados y figuras. Copia a `Memoria/fig/` lo que uses.

## 1. Qué leer

Lee los tres reportes completos y en este orden, porque cada uno se apoya en el anterior:

1. [Claro](Operadoras/Claro/Reporte_Analisis_Claro.pdf), 19 páginas. Explica el método y compara Radio Mobile con la herramienta en Python.
2. [CNT](Operadoras/CNT/Reporte_Analisis_CNT.pdf), 10 páginas. Repite el análisis solo con Python y comprueba si el resultado depende de los azimuts.
3. [Movistar](Operadoras/Movistar/Reporte_Analisis_Movistar.pdf), 9 páginas. Busca con un barrido los azimuts que faltan y termina con las tres operadoras juntas.

No uses como resultado:

- `Periurbanas/` como parte de El Valle: es otro análisis, sin red actual ni comparación con lo declarado (véase `Periurbanas/README.md`).
- El análisis de Claro a 700 MHz que queda en el historial de git. Lo reemplaza el de 850 MHz.
- `Metodologia/pipeline/sesion_6_cobertura_itm`, la primera versión de la herramienta en Python, que tiene un error en los porcentajes de variabilidad.
- Las filas `itm_ajustada` de los CSV de Claro (una configuración descartada) y las filas `barrido` y `generico` de los de CNT (comprobaciones con otros azimuts).

## 2. Estructura del capítulo

```
5.1 Escenarios e indicadores de evaluación
5.2 Claro (850 MHz)
    5.2.1 Red simulada y sitios recomendados
    5.2.2 Cobertura declarada y cobertura simulada      (Comparación A)
    5.2.3 Mejora con los sitios recomendados            (Comparación B)
    5.2.4 Estabilidad de los resultados
    5.2.5 Extensión a la red completa
5.3 CNT (700 MHz)         las mismas cinco subsecciones
5.4 Movistar (700 MHz)    las mismas cinco subsecciones
5.5 Comparación entre operadoras
```

Es el orden de los reportes. CNT va antes que Movistar porque la sección de Movistar usa una comprobación hecha con CNT.

### Relación con la denuncia

La denuncia prevé cinco apartados para este capítulo, y `05_Resultados.tex` puede tenerlos ya como secciones. No los cambies por tu cuenta: muestra esta correspondencia al autor y acuerden la estructura antes de escribir.

| Apartado de la denuncia | Qué hay en esta carpeta |
|---|---|
| Análisis de zonas con cobertura deficiente en la parroquia El Valle | Cobertura declarada y cobertura simulada con la red actual (subsecciones 1 y 2 de cada operadora) |
| Escenarios de ubicación candidata generados por el modelo | Sitios recomendados por cada versión del modelo (subsección 1) |
| Evaluación comparativa de escenarios según cobertura proyectada, viabilidad topográfica y beneficio social | Solo la cobertura proyectada (subsecciones 3 a 5). La altitud, la pendiente y la población de cada sitio están en `Metodologia/pipeline/sesion_*/salidas/sitios_recomendados_<operadora>.csv` |
| Validación de resultados frente a simulaciones en herramientas tradicionales | Radio Mobile, usado solo con Claro (5.2.2 y 5.2.3). CNT y Movistar se simularon en Python con el mismo modelo de propagación |
| Discusión del valor diferencial del modelo propuesto | La comparación entre operadoras (5.5). No hay ningún escenario con sitios elegidos por planificación tradicional |

La denuncia también dice con qué evaluar: la proporción del área con cobertura aceptable, el nivel de señal y la inspección visual de los mapas. En la Comparación B son las filas «nivel medio o mejor» y «mejora media de la RSRP», y los mapas por escenario.

### Secuencia dentro de cada subsección

Es la misma con las tres operadoras. «T» es la tabla del PDF de esa operadora, y las figuras están en `Operadoras/<operadora>/reporte/figuras/`.

| Subsección | Secuencia | Claro | CNT | Movistar |
|---|---|---|---|---|
| 1. Red y sitios | Tabla de sectores, mapa, tabla de sitios recomendados | T2, `fig02_zona`, T3 | T3, `fig01_zona`, T4 | T2 y T4, `fig01_zona`, T3 |
| 2. Comparación A | Configuración y pérdida (en el texto), mapas, tabla de métricas, matriz de confusión | T5, `fig06_validacion`, T7, matriz de `fig07_matrices` | T5, `fig03_mapas_A`, T6, T7 | T4, `fig03_mapas_A`, T5, T6 |
| 3. Comparación B | Tabla de indicadores, mapas por escenario, mapas de dónde sube el nivel, barras | T9, `fig09_escenarios`, `fig12_acuerdo_mejora`, `fig11_ganancia` | T8, `fig04_escenarios`, `fig05_ganancia` | T7, `fig04_escenarios`, `fig05_ganancia` |
| 4. Estabilidad | Otros azimuts (CNT y Movistar), tabla, gráficas | T11, `fig14_orden_perdida`, `fig15_estabilidad` | T9 a T11, `fig08_estabilidad` | T9 y T10, `fig06_estabilidad` |
| 5. Red completa | Un párrafo y una tabla | T12 y T13 | T12 | T11 |

Las otras dos secciones llevan solo tablas:

- **5.1:** las versiones del modelo y las condiciones de cada operadora, las dos en la sección 3 de esta guía.
- **5.5:** las métricas de la Comparación A y, de la Comparación B, los sitios nuevos, el área que sube de nivel y los órdenes (T12 de Movistar).

Reglas de orden, iguales en el texto, las tablas y las figuras:

- **Operadoras:** Claro, CNT y Movistar. En Claro, primero Radio Mobile y después Python.
- **Versiones del modelo:** siempre 2, 3, 4 y 5, en columnas. El orden por resultado se dice en el texto, no reordenando la tabla.
- **Métricas y niveles:** las cinco métricas como en la tabla de la sección 4, y los niveles de alta a sin cobertura.
- **Paneles:** declarada, simulada y diferencia; o red actual y sesiones 2, 3, 4 y 5.
- **Filas:** las mismas en las tres operadoras, aunque los PDF no las tengan iguales. Las tablas de la sección 4 ya están unificadas.

## 3. Contenido común (sección 5.1)

El método corresponde a la Etapa 4 del Capítulo 4. Si allí ya está descrito, en 5.1 basta un resumen con la referencia cruzada. Si no, descríbelo en 5.1 y avisa al autor. Comprueba también que los dos capítulos digan lo mismo: aquí la referencia es la red actual, no una red diseñada con planificación tradicional, y CNT y Movistar se simularon en Python, no en Radio Mobile.

### Escenarios y comparaciones

- **Escenario A:** la red actual de la operadora en la parroquia.
- **Escenarios B:** la red actual más los sitios que una versión del modelo recomienda para esa operadora dentro de la parroquia. Son cuatro, uno por versión.
- **Comparación A:** la cobertura que declara la operadora frente a la simulada en el Escenario A.
- **Comparación B:** cada Escenario B frente al Escenario A, con la misma herramienta y la misma calibración. Así, la diferencia se debe solo a los sitios nuevos.

### Versiones del modelo

Las figuras las llaman «sesión 2» a «sesión 5». Preséntalas en una tabla que las relacione con los nombres del Capítulo 4, y conserva esos números.

| Sesión | Carpeta en `Metodologia/pipeline` | Qué la distingue |
|---|---|---|
| 2 | `sesion_2_modelo_final_S16` | 21 variables y 10 pseudoausencias por positivo |
| 3 | `sesion_3_fuera_de_bloque` | Las mismas 21 variables, una pseudoausencia por positivo, y cada celda la califican modelos que no vieron su bloque de 2 km |
| 4 | `sesion_4_sin_distancias` | Como la 3, pero las variables se seleccionaron de nuevo sin las distancias al área urbana y al centro de Cuenca. Quedaron 16 |
| 5 | `sesion_5_con_vias` | Como la 3, con 10 variables, tres de ellas de longitud de vías, y al menos 10 celdas por hoja en lugar de 5 |

Cada versión elige 15 sitios por operadora en las 11 parroquias, separados al menos 1.5 km. Las celdas candidatas tienen déficit de esa operadora (RSRP menor que −120 dBm) en al menos la mitad de su área y están a más de 1 km de sus radiobases. Solo se simulan los sitios que están en El Valle, y por eso su número cambia de una sesión a otra.

### Cómo se simula y se mide

- **Modelo:** Longley-Rice (ITM) en las dos herramientas, con los mismos sectores, relieve (Copernicus GLO-30) y puntos. La herramienta en Python llama a la librería de NTIA.
- **Señal:** RSRP por subportadora a 1.5 m de altura. En cada punto cuenta el sector que llega con más señal.
- **Niveles:** alta (desde −100 dBm), media (−120 a −100), baja (−140 a −120) y sin cobertura (menos de −140), como en los mapas declarados.
- **Puntos:** 10 000, cada 150 m. En la parroquia hay 1908. Los reportes dicen 149 m por el mismo error que tienen las áreas, explicado más abajo.
- **Calibración:** a toda la RSRP simulada se le resta una pérdida fija, la que da el mayor kappa frente a lo declarado entre 0 y 100 dB. Hace falta porque ITM no incluye edificios ni vegetación y el catastro no trae la inclinación de las antenas.
- **Configuración de ITM:** se prueban seis y se elige, para cada operadora, la de mayor kappa en validación cruzada.
- **Validación cruzada:** cada bloque de 1 km se evalúa con la calibración hecha sin él y, en Movistar, también con el barrido de azimuts hecho sin él. Los intervalos del 95 % se obtienen con 2000 réplicas *bootstrap* por bloques.
- **Estabilidad:** la Comparación B se repite con otras configuraciones, otras pérdidas, otros azimuts y 210 mapas degradados, que tienen un error aleatorio por sitio de 2 a 16 dB.

**Áreas.** Los km² se obtuvieron contando 0.0222 km² por punto, con lo que la parroquia suma 42.3 km². Su polígono mide 43.0 km², que es el valor del Capítulo 4. El área por punto se calculó un 1.6 % menor que la real (0.0225 km²), así que todas las áreas están por debajo en esa proporción. Los porcentajes, los kappa y los órdenes no cambian. Explica en 5.1 cómo se calcularon las áreas y no escribas que la parroquia mide 42.3 km². Los porcentajes declarados por nivel también difieren de los del Capítulo 4, en menos de un punto, porque allí se miden con polígonos.

### Indicadores

Comparación A, frente a lo declarado:

- **Coincidencia de nivel:** porcentaje de la parroquia con el mismo nivel en los dos mapas.
- **Kappa de nivel:** esa coincidencia, descontada la que se daría por azar (kappa de Cohen).
- **Kappa ponderado:** igual, con pesos lineales, de modo que confundir niveles vecinos cuenta menos.
- **Coincidencia de cobertura:** porcentaje donde los dos mapas coinciden en si hay cobertura o no.
- **Spearman:** correlación entre la RSRP simulada y el nivel declarado.

Comparación B:

- **Con cobertura:** RSRP desde −140 dBm. **Nivel medio o mejor:** RSRP desde −120 dBm, es decir, sin déficit.
- **Área que sube de nivel:** donde el nivel en B es mejor que en A. Es el indicador con que los reportes ordenan las sesiones, en total y por sitio nuevo.
- **Mejora media de la RSRP:** promedio de la diferencia entre B y A en la parroquia.

### Condiciones de cada operadora

| | Claro | CNT | Movistar |
|---|---|---|---|
| Herramienta | Radio Mobile y Python | Python | Python |
| Banda (frecuencia simulada) | 850 MHz (881.5) | 700 MHz (780.5) | 700 MHz (780.5) |
| Sitios (sectores) en la parroquia | 3 (9) | 2 (6) | 3 (9) |
| Azimuts | Declarados | Declarados; los de S1391, con los Cell ID anteriores | 3 declarados y 6 del barrido |
| Cobertura declarada | Junio de 2026 | Enero de 2025 | Primer semestre de 2026 |
| Formulario RFE-1A | Junio de 2026 | Febrero de 2020 (S1391) y diciembre de 2020 (S1913) | Febrero de 2026 |
| Configuración de ITM | Como Radio Mobile, sin diagrama vertical | La misma que en Claro | Como Radio Mobile, en modo móvil |
| Pérdida fija | 46 dB en las dos herramientas | 44 dB | 30 dB |
| Sitios recomendados (0, 120 y 240°) | 16 dBi, 25 m, 43 dBm | 15.2 dBi, 30 m, 45.3 dBm | 15.3 dBi, 24 m, 44.8 dBm |

El catastro de radiobases (SMA-RT-008) es de junio de 2026 en las tres.

## 4. Resultados

### Red simulada

| Operadora | Sitio | Azimuts | Altura (m) | Ganancia (dBi) | Potencia (dBm) |
|---|---|---|---|---|---|
| Claro | S1394 Valle Azuay | 50, 130 y 230° | 18 | 16 (16.4 en 130°) | 43 |
| Claro | S2680 El Aguacate | 50, 130 y 230° | 25 | 16 | 43 |
| Claro | S3825 El Valle | 60, 160 y 240° | 46.5 | 16 | 43 |
| CNT | S1391 Valle | 10, 95 y 240° | 30 | 15.2 | 45.3 |
| CNT | S1913 El Aguacate | 30, 130 y 230° | 29.5 | 15.2 | 45.3 |
| Movistar | S2021 El Valle | 120° declarado; 60 y 290° del barrido | 24 | 13.5 | 44.8 |
| Movistar | S3017 Baguanchi | 60° declarado; 260 y 340° del barrido | 22 | 15.3 | 44.8 |
| Movistar | S3430 El Aguacate | 330° declarado; 70 y 270° del barrido | 33 | 15.3 | 44.8 |

### Sitios recomendados en la parroquia

Cada número es la celda del modelo, el mismo que llevan las figuras. Le sigue el barrio más cercano.

| | Claro | CNT | Movistar |
|---|---|---|---|
| Sesión 2 | 14661 Guncay; 19536 San Miguel; 15282 El Cisne (Mal Paso) | 21227 Paraíso Alto; 15288 El Cisne (Mal Paso) | 21228 Cochapamba; 20264 San Miguel; 24987 Pucacruz |
| Sesión 3 | 19530 San Isidro; 16476 Primero de Enero – Castilla Cruz; 14157 Reina Del Cisne; 22149 Victoria Alta; 17999 Corazón de Jesús | 16012 Castilla Cruz; 20084 San Isidro; 22308 Victoria Alta | 20417 San Miguel; 24973 Pucacruz |
| Sesión 4 | 16476 Primero de Enero – Castilla Cruz; 19530 San Isidro; 24973 Pucacruz; 19184 Santa Catalina | 16012 Castilla Cruz; 24973 Pucacruz; 21074 Cochapamba | 24973 Pucacruz; 21228 Cochapamba; 20417 San Miguel; 23237 Paredones |
| Sesión 5 | 16839 Chilcapamba; 19535 San Miguel; 16330 Guncay | 16330 Guncay; 15512 El Cisne (Mal Paso) | 20264 San Miguel |

### Comparación A

Las cinco métricas llevan validación cruzada e intervalo del 95 %. Las tres últimas filas no: describen el mapa calibrado con todos los puntos.

| | Claro, Radio Mobile | Claro, Python | CNT | Movistar |
|---|---|---|---|---|
| Coincidencia de nivel (%) | 61.3 [55.2; 67.2] | 58.8 [52.2; 65.0] | 66.7 [60.0; 72.9] | 58.9 [53.4; 64.2] |
| Kappa de nivel | 0.43 [0.35; 0.51] | 0.40 [0.31; 0.48] | 0.53 [0.44; 0.61] | 0.38 [0.31; 0.45] |
| Kappa ponderado | 0.53 [0.44; 0.61] | 0.51 [0.41; 0.58] | 0.64 [0.57; 0.70] | 0.51 [0.42; 0.57] |
| Coincidencia de cobertura (%) | 79.6 [74.4; 84.8] | 78.1 [72.7; 83.3] | 86.0 [82.2; 89.3] | 80.0 [73.8; 85.3] |
| Spearman | 0.69 [0.58; 0.77] | 0.67 [0.56; 0.75] | 0.86 [0.81; 0.89] | 0.66 [0.56; 0.73] |
| Con cobertura, simulada / declarada (%) | 64.5 / 72.3 | 61.4 / 72.3 | 64.9 / 76.4 | 68.6 / 67.5 |
| Nivel simulado más bajo que el declarado (%) | 28.4 | 31.8 | 29.1 | 20.8 |
| Nivel simulado más alto que el declarado (%) | 10.3 | 9.5 | 4.2 | 19.5 |

Las matrices de confusión de CNT (T7) y Movistar (T6) están en sus PDF. La de Claro está en `fig07_matrices` y en sus CSV: preséntala también como tabla, para que las tres sean iguales.

### Comparación B

Los valores van en el orden sesión 2 / 3 / 4 / 5.

| | Claro, Radio Mobile | Claro, Python | CNT | Movistar |
|---|---|---|---|---|
| Sitios nuevos | 3 / 5 / 4 / 3 | 3 / 5 / 4 / 3 | 2 / 3 / 3 / 2 | 3 / 2 / 4 / 1 |
| Con cobertura en A (%) | 64.5 | 61.4 | 64.9 | 68.6 |
| Con cobertura en B (%) | 73.9 / 79.5 / 79.8 / 70.7 | 71.8 / 77.6 / 77.6 / 68.3 | 76.4 / 77.4 / 82.2 / 66.5 | 87.8 / 84.0 / 89.7 / 73.0 |
| Área que gana cobertura (km²) | 4.0 / 6.4 / 6.5 / 2.6 | 4.4 / 6.8 / 6.8 / 2.9 | 4.8 / 5.3 / 7.3 / 0.7 | 8.1 / 6.5 / 8.9 / 1.9 |
| Nivel medio o mejor en A (%) | 25.5 | 23.8 | 37.3 | 57.9 |
| Nivel medio o mejor en B (%) | 36.0 / 47.5 / 40.8 / 35.6 | 33.5 / 45.6 / 38.9 / 35.2 | 53.0 / 56.0 / 58.4 / 39.6 | 76.4 / 74.1 / 80.0 / 62.2 |
| Área que sube de nivel (km²) | 6.9 / 12.8 / 10.4 / 5.4 | 7.0 / 13.1 / 10.5 / 5.9 | 9.9 / 10.3 / 13.5 / 1.3 | 14.7 / 10.9 / 15.3 / 5.9 |
| Área que sube de nivel (% de la parroquia) | 16.3 / 30.4 / 24.6 / 12.7 | 16.6 / 31.1 / 24.7 / 14.0 | 23.3 / 24.3 / 32.0 / 3.1 | 34.7 / 25.7 / 36.1 / 13.8 |
| Área que sube, por sitio nuevo (km²) | 2.3 / 2.6 / 2.6 / 1.8 | 2.3 / 2.6 / 2.6 / 2.0 | 4.9 / 3.4 / 4.5 / 0.7 | 4.9 / 5.4 / 3.8 / 5.9 |
| Mejora media de la RSRP (dB) | 5.0 / 9.4 / 9.8 / 4.5 | 5.6 / 9.9 / 10.5 / 4.9 | 8.0 / 9.5 / 12.5 / 1.6 | 14.3 / 11.4 / 16.0 / 5.4 |
| Orden por área que sube | 3 > 4 > 2 > 5 | 3 > 4 > 2 > 5 | 4 > 3 > 2 > 5 | 4 > 2 > 3 > 5 |
| Orden por nivel medio o mejor | 3 > 4 > 2 > 5 | 3 > 4 > 5 > 2 | 4 > 3 > 2 > 5 | 4 > 2 > 3 > 5 |
| Orden por sitio nuevo | 4 > 3 > 2 > 5 | 3 > 4 > 2 > 5 | 2 > 4 > 3 > 5 | 5 > 3 > 2 > 4 |

En Claro, las sesiones 3 y 4 casi empatan por sitio nuevo (2.57 y 2.60 km² con Radio Mobile; 2.63 y 2.62 con Python). Con Python empatan también en cobertura, aunque la T10 del PDF ponga la 3 delante.

### Estabilidad

Porcentaje de mapas que conservan el orden por área de su operadora.

| | Claro, Python | CNT | Movistar |
|---|---|---|---|
| Seis configuraciones de ITM | 100 | 100 | 100 |
| Pérdida calibrada ± 10 dB (21 valores) | 100 | 100 | 100 |
| Pérdida fija de 0 a 100 dB (101 valores) | 43.6 | 57.4 | 66.3 |
| Otros azimuts | No aplica | 99.4 de 16 872 combinaciones | 100 de 20 000 combinaciones |
| 210 mapas degradados | 82.4 | 71.4 | 79.5 |
| 210 mapas degradados: misma sesión primera | 88.1 (la 3) | 89.5 (la 4) | 81.4 (la 4) |
| 210 mapas degradados: sesión 5 última | 92.9 | 100 | 99.5 |

La columna de Claro usa las mismas definiciones que las otras dos y se calculó de sus CSV (en `mapas.csv`, `origen` = `Python sin_vertical con error`; en `orden_por_perdida.csv`, `herramienta` = `itm`). El PDF de Claro da 85, 91 y 93 % porque cuenta 428 mapas, con dos configuraciones. Usa esos tres valores solo si los comentas junto con `fig15_estabilidad`, que muestra los 428.

### Red completa

Se agregan los demás sitios LTE de la operadora en la zona y sus otras bandas, solo con Python.

| | Claro | CNT | Movistar |
|---|---|---|---|
| Sitios | 106 | 55 | 123 |
| Pérdida fija (dB) | 47 | 44 | 30 |
| Kappa de nivel | 0.34 [0.27; 0.41] | 0.55 [0.46; 0.63] | 0.30 [0.22; 0.37] |
| Coincidencia de cobertura (%) | 80.5 [74.1; 86.6] | 89.3 [86.0; 92.1] | 78.2 [69.7; 85.7] |
| Con cobertura en A (%) | 82.3 | 74.7 | 86.3 |
| Con cobertura en B (%) | 82.8 / 84.3 / 86.6 / 82.7 | 81.2 / 81.8 / 86.7 / 75.0 | 93.4 / 90.8 / 94.0 / 86.5 |
| Área que sube de nivel (km²) | 3.2 / 7.9 / 6.4 / 3.7 | 8.5 / 9.0 / 12.5 / 1.1 | 8.5 / 4.7 / 9.0 / 3.1 |
| Orden por área que sube | 3 > 4 > 5 > 2 | 4 > 3 > 2 > 5 | 4 > 2 > 3 > 5 |

## 5. Qué destacar

### Claro

- **Banda:** se simuló 850 MHz porque está en los tres sitios. S3825 no tiene 700 MHz y es el que más área sirve (44.2 %, frente a 41.0 % de S1394 y 14.8 % de S2680).
- **Calibración:** sin ella, las dos herramientas sobrestiman la señal y el kappa es 0.01 y 0.03.
- **Radio Mobile frente a Python:** Radio Mobile se acerca más a lo declarado en 4 de las 5 métricas. La diferencia es pequeña y deja de ser demostrable con bloques de 1.5 km. Entre sí dan casi el mismo mapa (correlación 0.94 y kappa 0.80), y mejoran los mismos lugares (kappa de 0.69 a 0.80). Este acuerdo respalda usar solo Python con CNT y Movistar.
- **Mejora:** por área gana la sesión 3, con cinco sitios, seguida de la 4, con cuatro. El orden por área es el mismo con las dos herramientas.
- **Estabilidad:** cuando el orden cambia, casi siempre se intercambian la 3 y la 4, o la 2 y la 5.
- **Red completa:** no acerca el mapa a lo declarado. La mejora es menor (7.9 km² frente a 13.1 en la sesión 3) porque otras bandas y sitios ya cubren una parte, y las sesiones 2 y 5 cambian de lugar.

### CNT

- **Azimuts:** los dos sitios los tienen declarados. Los de S1391 son de febrero de 2020, con los Cell ID anteriores. Hay tres indicios de que siguen vigentes (sección 2.2 del PDF), pero solo CNT puede confirmarlo.
- **Comparación A:** es la operadora con mayor concordancia. Donde los mapas difieren, la simulación casi siempre da un nivel más bajo, y apenas da nivel alto (1.2 % frente a 11.8 % declarado).
- **Mejora:** la sesión 4 gana por área, por cobertura (de 64.9 a 82.2 %) y por nivel medio o mejor. La 3 y la 2 están muy cerca, y la 3 usa un sitio más. Por sitio nuevo gana la 2. La 5 es la última con todos los criterios.
- **Otros azimuts:** en las 16 872 combinaciones probadas para S1391, la sesión 4 es siempre la primera y la 5 la última. El barrido sirve para comprobar esto, no para averiguar los azimuts: se equivocó en 35° y 58° por sector, y unos azimuts al azar, en 37° y 38°.
- **Red completa:** el kappa no cambia de forma demostrable, la coincidencia de cobertura mejora 3.3 puntos [0.2; 6.6] y el orden es el mismo.

### Movistar

- **Azimuts:** solo declara el sector A de cada sitio. Para los otros seis se probaron 6 859 000 combinaciones y se usó la que más acerca el mapa a lo declarado. Son un ajuste, no los azimuts reales.
- **Comparación A:** la concordancia es similar a la de Claro con Python. Las diferencias van en los dos sentidos. La cifra válida es 58.9 %, de validación cruzada; el 60 % que se lee en `fig03_mapas_A` es la del ajuste.
- **Mejora:** la sesión 4 gana por área (la cobertura pasa de 68.6 a 89.7 %) y la 2 está muy cerca con un sitio menos. Las cuatro sesiones recomiendan casi los mismos lugares (Cochapamba, San Miguel, Pucacruz y Paredones), así que el orden por área sigue al número de sitios. Por sitio nuevo, el orden se invierte.
- **Otros azimuts:** el orden por área es el mismo en las 20 000 combinaciones, pero los km² sí dependen de ellos. Con las 364 que lo declarado no permite descartar, el rango del 95 % es de 11.2 a 15.8 en la sesión 2, 8.0 a 11.8 en la 3, 12.0 a 16.5 en la 4 y 3.3 a 6.6 en la 5. El orden por sitio nuevo no es firme: la primera es la 3 en el 80 % de las 20 000 y la 5 en el 20 %.
- **Red completa:** la concordancia baja y la mejora es menor, con el mismo orden. Si se agrega solo S148 Turi, el sitio de fuera que más señal aporta, el kappa es 0.40 y las áreas son 12.1 / 7.5 / 12.7 / 3.8 km².

### Las tres juntas (sección 5.5)

- Los sitios recomendados amplían la cobertura simulada en las tres operadoras y con las cuatro sesiones.
- La sesión 5 es la última por área en las tres. La 4 está siempre entre las dos primeras: gana en CNT y Movistar, y es segunda en Claro, donde gana la 3. La excepción es la red completa de Claro, donde la última es la 2.
- El orden por área nunca contradice al número de sitios: la sesión que agrega más sitios va siempre por delante de la que agrega menos. Por eso hay que dar siempre los dos criterios, área total y área por sitio, y decir cuántos sitios agrega cada sesión.
- Por sitio nuevo no hay una sesión que gane en las tres.

## 6. Figuras

Copia cada figura como `Memoria/fig/res_<operadora>_<contenido>.png`, porque CNT y Movistar repiten nombres de archivo. Todas caben a `\textwidth`, salvo lo que indica la tabla.

| Figura | Paneles, para el caption | Qué corregir |
|---|---|---|
| Claro `fig02_zona` | Un solo mapa, con los sitios actuales y los recomendados | La leyenda tapa el norte de la parroquia. El contorno discontinuo (zona más cercana a los tres sitios que a otro de Claro) no se usa en el capítulo: quítalo, o explícalo en el caption |
| Claro `fig06_validacion` | (a) Declarada. (b) Radio Mobile. (c) Python | |
| Claro `fig09_escenarios` | Radio Mobile: (a) red actual, (b) a (e) sesiones 2 a 5. Python: (f) a (j), igual | Textos muy pequeños |
| Claro `fig12_acuerdo_mejora` | (a) a (d) Sesiones 2 a 5: dónde sube el nivel con las dos herramientas o solo con una | Coma decimal, textos muy pequeños |
| Claro `fig11_ganancia` | (a) Con cobertura. (b) Área que sube de nivel. (c) Área por sitio nuevo | Coma decimal |
| Claro `fig14_orden_perdida` | Área que sube según la pérdida fija: (a) Radio Mobile, (b) Python | |
| Claro `fig15_estabilidad` | (a) Área que sube según el kappa del mapa. (b) Dispersión por tramo de kappa. (c) Mapas que conservan el orden | Mezcla punto y coma |
| CNT y Movistar `fig01_zona` | (a) Cobertura declarada, sitios y azimuts. (b) Sitios recomendados | |
| CNT y Movistar `fig03_mapas_A` | (a) Declarada. (b) Simulada. (c) Diferencia de nivel | |
| CNT y Movistar `fig04_escenarios` | (a) Red actual. (b) a (e) Sesiones 2 a 5. (f) a (i) Dónde sube el nivel | Coma decimal; en CNT, textos pequeños |
| CNT y Movistar `fig05_ganancia` | Como `fig11_ganancia`. La línea negra es el rango del 95 % con los otros azimuts que lo declarado no permite descartar | Coma decimal |
| CNT `fig08_estabilidad` y Movistar `fig06_estabilidad` | (a) Área que sube según la pérdida fija. (b) Mapas degradados que conservan el resultado | |

- **Letras y títulos:** ninguna figura lleva (a), (b), (c), y las de varios paneles traen dentro el título de cada uno. Si usas el PNG, superpón las letras con TikZ. Si rehaces la figura, pon las letras y pasa los títulos al caption.
- **Gráficas con coma decimal:** rehaz las que no son mapas con un guion propio, fuera de esta carpeta, a partir de los CSV de la sección 8. La línea negra de `fig05_ganancia` está en `estabilidad/resumen.csv`, en el grupo `ternas equivalentes` de CNT y `combinaciones equivalentes` de Movistar (columnas `p2_5` y `p97_5`).
- **Mapas:** para rehacerlos igual hace falta el relieve de `Metodologia/RadioMobile/dem`, que no está en git. Sin él, usa los PNG o dibújalos sin sombreado con `comparacion_A/puntos_A.gpkg`, `comparacion_B/puntos_B.gpkg` y el límite de `Metodologia/Topografia Periurbana/limites_parroquias.gpkg`.
- **Textos pequeños:** si no puedes rehacer la figura, gírala 90° en una página propia.
- **Colores:** identifican la sesión, la herramienta o el nivel, no la operadora. Consérvalos. Los colores de operadora de la skill son para una figura nueva que compare las tres. Si haces una, que sea de las métricas de la Comparación A con sus intervalos, no de los km².

Figuras opcionales, con el lugar que les corresponde:

| Figura | Qué muestra | Dónde |
|---|---|---|
| Claro `fig05_calibracion` | Kappa según la pérdida fija | 5.2.2, antes de los mapas |
| Claro `fig04_dispersion` | RSRP de Python frente a la de Radio Mobile en cada punto, sin calibrar | 5.2.2, después de las métricas |
| Claro `fig13_rsrp` | Porcentaje de la parroquia que alcanza cada RSRP, en A y en cada B | 5.2.3, al final |
| Claro `fig22_red_frente_850` | Mejora con la red completa y con los tres sitios | 5.2.5 |
| CNT `fig02_lobulos` | Alcance del nivel alto declarado en cada dirección | 5.3.1 |
| CNT `fig06_barrido` | Mejor kappa posible con cada azimut | 5.3.4 |
| CNT `fig09_red_completa` y Movistar `fig07_red_completa` | Mapas de la red completa | 5.3.5 y 5.4.5 |

Llevan coma decimal todas menos `fig04_dispersion` y `fig13_rsrp`. Si 5.1 necesita un diagrama del procedimiento, redibuja en TikZ Claro `fig01_procedimiento` para las tres operadoras. Las demás figuras de los reportes son de apoyo y el capítulo no las necesita.

No uses Claro `fig16_estabilidad_metricas` ni `fig17_red`, porque la leyenda se monta sobre los datos, ni Movistar `fig02_barrido` tal como está, porque su leyenda remite a una sección del reporte. En Claro, `fig18_red_validacion` es la Figura 19 del PDF y `fig19_banda`, la 18: guíate por el nombre del archivo.

## 7. Qué no afirmar

- Que la cobertura declarada o la simulada sean mediciones. No hay datos de campo, y lo declarado también es el resultado de un modelo.
- Que una operadora mejora más que otra por sus km². Cambian la red, la banda, los sitios y su número.
- Que una sesión es mejor sin decir con qué criterio y con cuántos sitios.
- Que los azimuts del barrido son los de las antenas de Movistar.
- Que Python y Radio Mobile coinciden en CNT o Movistar. Solo se comprobó con Claro a 850 MHz.
- Que el modelo supera a la planificación tradicional. Se compara con la red actual y entre sus propias versiones.
- Que el acuerdo es «moderado» sin citar una escala, como hacen los reportes de Claro y CNT. En la de Landis y Koch (1977), de 0.41 a 0.60 es moderado y de 0.21 a 0.40 es aceptable, el caso de Movistar y de Claro con Python. Si el autor no tiene esa fuente, da el kappa con su intervalo y sin adjetivo.

Los demás supuestos están al final de cada PDF: antenas sin inclinación, configuración genérica de los sitios recomendados y una sola pérdida para toda la parroquia.

## 8. Fuentes

### De qué archivo sale cada dato

Las rutas parten de `Operadoras/<operadora>/resultados/`, salvo las de `radiomobile/`, que parten de `Operadoras/Claro/`.

| Dato | Claro | CNT | Movistar |
|---|---|---|---|
| Sectores actuales | `radiomobile/escenario_A/unidades_A.csv` | `red/unidades_A.csv` | `red/unidades_A.csv`; los azimuts del barrido, en `comparacion_A/mejor_servidor.csv` |
| Métricas de A | `comparacion_A/intervalos.csv`, `mapa` = `rm` o `itm` | `comparacion_A/intervalos.csv`, `mapa` = `rfe2020` y `bloque_m` = 1000 | `comparacion_A/intervalos.csv`, `bloque_m` = 1000 |
| Porcentaje por nivel | `comparacion_A/niveles_por_zona.csv`, `zona` = `el_valle` | `comparacion_A/niveles.csv` | `comparacion_A/niveles.csv` |
| Matriz de confusión | `comparacion_A/matrices/declarado_vs_rm_el_valle_calibrado.csv` y `declarado_vs_itm_el_valle_calibrado.csv` | `comparacion_A/matriz_rfe2020.csv` | `comparacion_A/matriz.csv` |
| Indicadores de B | `comparacion_B/resumen.csv`, `herramienta` = `rm` o `itm` | `comparacion_B/resumen.csv`, `mapa` = `rfe2020` | `comparacion_B/resumen.csv` |
| Estabilidad | `estabilidad/mapas.csv`, `tramos.csv` y `orden_por_perdida.csv` | `estabilidad/resumen.csv` | `estabilidad/resumen.csv` |
| Red completa, A | `red_completa/comparacion_A/intervalos.csv` | `red_completa/intervalos.csv` | `red_completa/intervalos.csv`, `red` = `red_completa` |
| Red completa, B | `red_completa/comparacion_B/resumen.csv` | `red_completa/resumen_B.csv` | `red_completa/resumen_B.csv`, `red` = `red_completa` |

Los sitios recomendados, con sus coordenadas, barrio, altitud, pendiente y población, están en `Metodologia/pipeline/sesion_*/salidas/sitios_recomendados_<operadora>.csv`. Usa solo las filas con `parroquia` = `El Valle`.

### Qué hay que citar

La cobertura declarada, el catastro SMA-RT-008 y los formularios RFE-1A (entregados por las operadoras a ARCOTEL), el relieve Copernicus GLO-30, Radio Mobile, el modelo ITM y la librería de NTIA, el diagrama de antena de 3GPP, el kappa de Cohen y el *bootstrap* por bloques. Busca primero la clave en `Memoria/referencias.bib`. Si una fuente no está, pídesela al autor en lugar de crear la entrada de memoria.
