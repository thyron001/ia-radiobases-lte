# Los 10 artículos citados en los antecedentes de la denuncia

Corresponden a la sección **2. Antecedentes** de `Documentos/Denuncia/Denuncia.pdf` y son
exactamente las diez entradas que hoy aparecen en `referencias.bib` y en
`sections/03_Estado_del_Arte.tex`. La numeración es la de la denuncia.

**Fecha de la revisión:** 4 de septiembre de 2026.
Cada cifra de este documento procede del texto completo del artículo o de su resumen oficial.
Lo que no pude verificar está marcado con ⚠, y lo que contradice al capítulo actual, con ❗.

Dos PDF ya quedaron guardados en `Estado del arte/Antecedentes denuncia/` (los números 2 y 4);
del resto se indica el enlace de descarga.

---

### 1. Comparative Analysis of Machine Learning Algorithms for 5G Coverage Prediction: Identification of Dominant Feature Parameters and Prediction Accuracy
Yuliana, H.; Iskandar; Hendrawan. *IEEE Access*, vol. 12, pp. 18939–18956, 2024.
Clave: `yuliana2024`
[DOI](https://doi.org/10.1109/ACCESS.2024.3361403) ·
[PDF](https://ieeexplore.ieee.org/ielx7/6287639/6514899/10418223.pdf)

- **Metodología:** *drive test* sobre red 5G en Batununggal (Bandung, Indonesia), banda de
  2300 MHz, variable objetivo SS-RSRP, validación cruzada de 10 particiones, y comparación de
  Random Forest con otros algoritmos de aprendizaje automático y profundo.
- **Resultados:** Random Forest con RMSE de 1.14 dB, MAE de 0.12 y R² de 0.97; en clasificación,
  98.4 % de exactitud, precisión, exhaustividad y medida F1. El mejor modelo profundo (CNN)
  queda en R² de 0.78. La variable dominante es la distancia 2D entre transmisor y receptor.
- **Limitaciones:** una sola zona urbana y una sola banda; los valores de RMSE y MAE del CNN son
  idénticos (0.289), lo que apunta a un error de reporte.
- **Estado:** es el único de los diez que usa Random Forest como método central y el único con
  las métricas que exige tu marco teórico. **Se queda en el capítulo.**

### 2. Application of Machine Learning in Urban Base Station Placement for 5G Communications and Beyond
Rafie, I. F. M.; Lim, S. Y.; Chung, M. J. H. *Progress In Electromagnetics Research Letters*,
vol. 124, pp. 1–7, 2024. Clave: `rafie2024`
[DOI](https://doi.org/10.2528/PIERL24091001) ·
[PDF](https://www.jpier.org/0journal/work_pdf/24091001.pdf) ·
guardado en `Estado del arte/Antecedentes denuncia/`

- **Metodología:** modelo de pérdida de trayectoria basado en aprendizaje automático sobre pares
  de imágenes del escenario, entrenado a 28 y 60 GHz con datos de la ciudad de Múnich. Sobre una
  rejilla de receptores de 3 m de resolución, el modelo de emplazamiento combina *greedy
  addition* con programación lineal entera binaria: en cada iteración predice la mejor posición
  para la siguiente estación base y actualiza las celdas ya cubiertas. La máxima pérdida
  admisible se fija en 187 dB para los enlaces a receptores y 130 dB entre estaciones base.
- **Resultados:** RMSE de 5.96 dB en línea de vista y de 18.09 dB sin línea de vista. En un
  escenario de 0.42 km² a 60 GHz bastan **8 estaciones base** para superar el 80 % de cobertura
  objetivo. La cobertura bruta sobre el mapa completo es del **74.08 %**, y sube al **85.4 %**
  solo después de descartar 203 de los 1524 nodos receptores por ser físicamente inalcanzables.
  El cálculo de pérdida de trayectoria tarda **4 ms** por par transmisor-receptor, frente a los
  76 minutos estimados de un trazado de rayos equivalente (90 s teóricos para la optimización
  completa).
- **Limitaciones:** el escenario es de apenas 0.42 km² y en bandas milimétricas, muy lejos del
  caso de El Valle; el RMSE sin línea de vista (18.09 dB) es alto y los propios autores lo
  califican de «poco deseable»; la conclusión escribe «4 m/s» donde debe decir 4 ms.
- ❗ **Correcciones al capítulo actual:** el texto de `03_Estado_del_Arte.tex` dice que emplea
  «un modelo híbrido alimentado por un modelo de pérdida de trayectoria y por datos provenientes
  de un GIS». **No usa GIS**: trabaja con imágenes del escenario y una rejilla propia. Y el
  85.4 % no es la cobertura del escenario, sino la cobertura tras excluir las zonas
  inalcanzables; conviene citar ambas cifras o solo el 74.08 %.

### 3. Base-Station Location Optimization for LTE Systems with Genetic Algorithms
Valavanis, I. K.; Athanasiadou, G. E.; Zarbouti, D.; Tsoulos, G. V. *20th European Wireless
Conference (EW 2014)*, Barcelona, 2014. Clave: `valavanis_lte_ga`
[Registro](https://www.semanticscholar.org/paper/dd91f5ce291c19b6c367ca78ea61a2a0295e2de6) —
sin versión de acceso abierto

- **Metodología:** algoritmo genético que selecciona y ubica estaciones base minimizando el
  coste de la red mientras cumple restricciones de cobertura y de capacidad. En LTE ambas están
  acopladas a través de la interferencia, y el problema se complica con usuarios distribuidos de
  forma no uniforme, escenarios de celdas mixtas y nodos repetidores.
- **Resultados:** los autores presentan «resultados de ejemplo» para escenarios de caso de
  estudio que aportan criterios de planificación para sistemas LTE. ⚠ **No hay ninguna cifra en
  el resumen** y no existe versión accesible del texto completo.
- **Limitaciones:** publicado en 2014, fuera del límite de cinco años; sin datos cuantitativos
  recuperables.
- **Estado:** ❌ **se elimina del capítulo**, según lo acordado.

### 4. Optimizing Advertising Billboard Coverage in Urban Networks: A Population-Weighted Greedy Algorithm with Spatial Efficiency Enhancements
Fu, J.; Qin, K. *ISPRS International Journal of Geo-Information*, vol. 14, n.º 8, art. 300, 2025.
Clave: `fu2025`
[DOI](https://doi.org/10.3390/ijgi14080300) ·
[PDF](https://www.mdpi.com/2220-9964/14/8/300/pdf) ·
guardado en `Estado del arte/Antecedentes denuncia/`

- **Metodología:** dos métodos complementarios para ubicar vallas publicitarias sobre la red
  viaria de Wuhan (China), dentro del tercer anillo: un algoritmo *greedy* mejorado con
  modelado geométrico, ponderación por población, una serie geométrica que captura los
  rendimientos decrecientes del solapamiento, e indexación espacial y cálculo paralelo; y un
  método de aprendizaje por refuerzo con optimización de política proximal (PPO) que trata la
  selección de emplazamientos como una decisión secuencial con recompensas por cobertura y
  penalizaciones por redundancia. El caso procesa 3971 puntos candidatos y 25 251 vías, con
  población en malla ráster de 100 m del año 2023.
- **Resultados:** el *greedy* mejorado incrementa la efectividad de cobertura un **18.6 %**
  frente a la línea base, y el método basado en PPO añade otro **4.3 %** con mejor equidad
  espacial, siempre bajo restricción de presupuesto.
- **Limitaciones:** el dominio son vallas publicitarias, no radiobases: no hay propagación,
  potencia ni interferencia; la métrica de «cobertura» es geométrica sobre la red viaria.
- **Estado:** es la referencia que justifica el modelado de rendimientos decrecientes por
  solapamiento. Se puede conservar, pero dejando claro que la analogía es metodológica.

### 5. Accurate Base Station Placement in 4G LTE Networks Using Multiobjective Genetic Algorithm Optimization
Isabona, J.; Imoize, A. L.; Ojo, S.; Venkatareddy, P.; Hinga, S. K.; Sánchez-Chero, M.;
Méndez Ancca, S. *Wireless Communications and Mobile Computing*, vol. 2023, art. 7476736, 9 pp.
Clave: `isabona2023`
[DOI](https://doi.org/10.1155/2023/7476736) ·
[PDF](https://downloads.hindawi.com/journals/wcmc/2023/7476736.pdf) (abierto, pero el servidor
bloquea la descarga automática; ábrelo desde el navegador)

- **Metodología:** algoritmo genético multiobjetivo que integra cobertura, capacidad y consumo
  de potencia para ubicar eNodeB en una red 4G LTE en operación, resuelto con la caja de
  herramientas de optimización de MATLAB. Analizan el efecto del tamaño de la población del
  algoritmo sobre el coste de emplazamiento y sobre el porcentaje de cobertura de cada celda.
- **Resultados:** obtienen la técnica de selección que minimiza el coste total de red sin
  sacrificar los umbrales de cobertura y capacidad. ⚠ **El resumen no da ninguna cifra** y no
  logré abrir el texto completo (Hindawi y Wiley bloquean el acceso automatizado); las cifras
  concretas quedan sin verificar.
- **Limitaciones:** todo el trabajo es de simulación en MATLAB; no hay validación con medidas de
  campo.
- **Estado:** es una de tus referencias más citadas en la introducción. Merece la pena abrir el
  PDF a mano y sacar las cifras de las tablas antes de redactar el párrafo.

### 6. GIS for 5G Network Deployment: Optimizing Coverage and Capacity with Spatial Analysis
Vasdev, K. *Journal of Artificial Intelligence & Cloud Computing*, vol. 1, n.º 3, pp. 1–3, 2022.
Clave: `vasdev2022`
[DOI](https://doi.org/10.47363/JAICC/2022\(1\)E242)

- **Metodología:** artículo de revisión de tres páginas sobre los fundamentos teóricos y las
  aplicaciones prácticas de los sistemas de información geográfica en el despliegue de 5G, con
  discusión de casos sobre densificación urbana, variabilidad del terreno y asignación de
  recursos, y sobre la integración de los GIS con modelos de propagación, macrodatos y
  aprendizaje automático.
- **Resultados:** las conclusiones son cualitativas: subraya la necesidad del análisis espacial
  en la selección de emplazamientos, la predicción de cobertura y la optimización de capacidad.
- ❗ **Aviso serio:** el capítulo actual le atribuye «una mejora del 25 % en cobertura junto con
  una reducción en los costos operativos». **Esa cifra no aparece en el resumen del artículo y
  no pude verificarla**: el sitio de la editorial ya no sirve el texto (el dominio
  `onlinescientificresearch.com` devuelve hoy una página de juegos en línea). Es un artículo de
  tres páginas, sin citas registradas, en una revista de calidad dudosa.
- **Estado:** recomiendo **retirar la cifra del 25 %** y, si el tutor lo acepta, sustituir toda
  la referencia por una fuente sólida sobre GIS aplicado a planificación.

### 7. Intelligent GSM Cell Coverage Analysis System Based on GIS
Lan, L.; Gou, X.; Xie, Y.; Wu, M. *Journal of Computers*, vol. 6, n.º 5, pp. 897–904, 2011.
Clave: `lan2011`
[DOI](https://doi.org/10.4304/jcp.6.5.897-904)

- **Metodología:** método de análisis multifactorial de la cobertura celular y sistema de
  soporte construido sobre una plataforma GIS. Sustituye el *drive test* y la predicción de
  intensidad de campo por el procesamiento masivo de los informes de medida del terminal
  recogidos en el centro de operación y mantenimiento, combinados con los datos básicos de cada
  celda (relaciones de vecindad, azimut, ubicación y distancia entre celdas). Del análisis de
  las medidas obtienen la distribución de nivel de señal, la distribución de puntos de muestreo
  y la categoría de interferencias, y calculan el nivel del emplazamiento por triangulación. El
  resultado se representa sobre el mapa del GIS.
- **Resultados:** el método identifica las celdas con cobertura cruzada o con cobertura
  deficiente, y se valida «con un gran número de conjuntos de datos reales de una red GSM en
  servicio», mostrando ventajas de inteligencia, exactitud, oportunidad y visualización frente
  al método tradicional.
- ❗ **Aviso:** el capítulo actual afirma que «demostró una precisión superior al 80 % en la
  detección automatizada de anomalías». ⚠ **Esa cifra no está en el resumen oficial** y no
  conseguí localizar el texto completo (el archivo correspondiente no aparece en el repositorio
  de la revista). Conviene no citarla.
- **Limitaciones:** es de 2011 y sobre GSM; no emplea aprendizaje automático.
- **Estado:** ❌ **se elimina del capítulo**, según lo acordado.

### 8. A Hybrid Approach to Optimize Node Placements in Hierarchical Heterogeneous Networks
Pandey, S.; Dong, S.; Agrawal, P.; Sivalingam, K. M. *Proc. IEEE Wireless Communications and
Networking Conference (WCNC)*, pp. 3918–3923, 2007. Clave: `pandey2007`
[DOI](https://doi.org/10.1109/WCNC.2007.716)

- **Metodología:** ubicación de nodos en una red de sensores inalámbricos jerárquica de dos
  niveles, con nodos ligeros que sensan el entorno y nodos sofisticados que agregan y reenvían
  datos. Formulan el problema como una optimización para colocar el mínimo número de nodos
  sofisticados garantizando la conectividad, y lo resuelven con tres algoritmos —programación
  lineal entera binaria, *greedy* y genético— más un enfoque híbrido que los combina.
- **Resultados:** el algoritmo genético es el que mejor se comporta con despliegues aleatorios
  de nodos ligeros, pero el híbrido alcanza resultados comparables empleando solo el **11.46 %**
  del tiempo de ejecución del genético original; los autores lo respaldan con pruebas
  estadísticas.
- **Limitaciones:** el dominio son redes de sensores, no redes celulares; es de 2007.
- **Estado:** ❌ **se elimina del capítulo**, según lo acordado. La cifra del 11.46 % que usa hoy
  el capítulo sí es correcta.

### 9. 5G Network Coverage Hole Prediction and Detection Using Machine Learning
Obiefuna, T. C.; Omijeh, B. O. *European Journal of Engineering and Technology Research*,
vol. 9, n.º 1, pp. 1–9, 2024. Clave: `obiefuna2024`
[DOI](https://doi.org/10.24018/ejeng.2024.9.1.3102) ·
[Texto completo](https://ej-eng.org/index.php/ejeng/article/view/3102)

- **Metodología:** localizan agujeros de cobertura y zonas de señal débil a partir de indicadores
  clave de desempeño y parámetros de calidad de servicio (identificador de clase QCI) de una red
  5G en operación, usando informes de medida ya recogidos por el sistema de monitorización en
  lugar de *drive tests*. Aplican cuatro clasificadores —red neuronal artificial, **Random
  Forest**, *naive Bayes* y regresión logística— con partición aleatoria del 70 % para
  entrenamiento y 30 % para prueba, sobre las herramientas Orange Canvas y Microsoft Excel. El
  objetivo es determinar qué casos de uso o rebanadas de red (URLLC, eMBB, mMTC) se ven
  afectados por la degradación de señal.
- **Resultados:** concluyen que la rebanada dependiente de URLLC presenta mejor cobertura que
  las otras dos en el conjunto analizado, y que el enfoque abarata y acelera la detección frente
  al *drive test*. ❗ **El artículo no reporta ni una sola métrica de clasificación**: revisé el
  texto completo y no hay exactitud, matriz de confusión, precisión, exhaustividad, F1 ni área
  bajo la curva; los resultados se presentan únicamente como diagramas de dispersión de Orange.
  Los únicos porcentajes del artículo son la partición 70/30 y el 99.999 % de fiabilidad
  objetivo de URLLC.
- **Limitaciones:** sin métricas cuantitativas no hay forma de comparar los cuatro
  clasificadores; el estudio no distingue el aporte de Random Forest frente al resto.
- **Estado:** ⚠ es justo el tipo de referencia que el tutor rechaza («evitar frases o
  comentarios generales»). Si se conserva, hay que decir explícitamente que no publica métricas;
  lo razonable es sustituirla por el trabajo de García y Koo o el de Ahmad Fauzi de la otra lista.

### 10. A population spatialization method based on the integration of feature selection and an improved random forest model
Zhao, Z. H.; Guo, H.; Jiang, X.; Zhang, Y.-J. A.; Lu, C.; Zhang, C. Y.; He, Z. *PLOS ONE*,
vol. 20, n.º 4, art. e0321263, 2025. Clave: `zhao2025`
[DOI](https://doi.org/10.1371/journal.pone.0321263) ·
[PDF](https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0321263&type=printable)

- **Metodología:** comparan cuatro estrategias de selección de características sobre un Random
  Forest mejorado que desagrega población censal a una malla, con MAPE, RMSE y R², y contraste
  final contra la base global WorldPop.
- **Resultados:** la variante con selección por disminución media de la exactitud logra el menor
  MAPE (0.174) y el mayor R² (0.913); frente a WorldPop, el error relativo medio baja de 57.24 a
  25.00 y el RMSE de 23 174.98 a 15 776.50.
- **Limitaciones:** muy sensible a la selección de variables; validación agregada por unidad
  administrativa.
- ⚠ **Corregir la entrada bibliográfica:** los autores en `referencias.bib` no coinciden con los
  del artículo publicado.
- **Estado:** junto con el número 1, es de los dos que se sostienen. **Se queda.**

---

## Resumen de la revisión

| # | Clave | Año | ¿Usa Random Forest? | ¿Cifras verificadas? | Recomendación |
|---|---|---|---|---|---|
| 1 | `yuliana2024` | 2024 | Sí, como método central | Sí, completas | Conservar |
| 2 | `rafie2024` | 2024 | No (modelo de imágenes) | Sí, completas | Conservar, corrigiendo el 85.4 % y lo del GIS |
| 3 | `valavanis_lte_ga` | 2014 | No (algoritmo genético) | No hay ninguna | Eliminar (fuera de plazo) |
| 4 | `fu2025` | 2025 | No (*greedy* y PPO) | Sí (18.6 % y 4.3 %) | Conservar como analogía metodológica |
| 5 | `isabona2023` | 2023 | No (algoritmo genético) | ⚠ Sin acceso al texto | Abrir el PDF a mano y extraer cifras |
| 6 | `vasdev2022` | 2022 | No (revisión sobre GIS) | ⚠ El 25 % no se verifica | Retirar la cifra; valorar sustituir la fuente |
| 7 | `lan2011` | 2011 | No (análisis multifactor) | ⚠ El 80 % no se verifica | Eliminar (fuera de plazo) |
| 8 | `pandey2007` | 2007 | No (BILP, *greedy*, GA) | Sí (11.46 %) | Eliminar (fuera de plazo) |
| 9 | `obiefuna2024` | 2024 | Sí, entre cuatro clasificadores | ❗ El artículo no publica métricas | Sustituir |
| 10 | `zhao2025` | 2025 | Sí, como método central | Sí, completas | Conservar |

**Lectura de conjunto:** de los diez antecedentes de la denuncia, solo dos (`yuliana2024` y
`zhao2025`) usan Random Forest como método central y publican métricas completas; tres quedan
fuera del plazo de cinco años; tres tienen cifras que hoy aparecen en el capítulo pero que no
son verificables (`vasdev2022`, `lan2011`) o directamente no existen en el artículo
(`obiefuna2024`). Es justamente el vacío que cubre la lista de
[papers_estado_del_arte.md](papers_estado_del_arte.md).
