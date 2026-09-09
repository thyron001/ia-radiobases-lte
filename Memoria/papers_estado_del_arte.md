# Artículos candidatos para el Capítulo 3 (Estado del Arte)

**Tema:** *Random Forest* aplicado a la predicción de cobertura móvil y a la selección de
ubicaciones sobre datos geoespaciales.
**Criterios aplicados:** publicados entre 2021 y 2026, uso explícito de Random Forest (solo o
comparado), y al menos una métrica cuantitativa verificable.
**Fecha de la búsqueda:** 26 de agosto de 2026.

Todas las cifras de este documento fueron leídas en el texto completo del artículo o en su
resumen oficial (OpenAlex / editor). Lo que no pude verificar está marcado con ⚠.

Los enlaces «PDF» abren el archivo directamente; los enlaces «DOI» abren la página del editor.

---

## Grupo A — Random Forest para predicción de cobertura y nivel de señal

### 1. Comparative Analysis of Machine Learning Algorithms for 5G Coverage Prediction
Yuliana, H.; Iskandar; Hendrawan. *IEEE Access*, vol. 12, pp. 18939–18956, 2024.
[DOI](https://doi.org/10.1109/ACCESS.2024.3361403) ·
[PDF](https://ieeexplore.ieee.org/ielx7/6287639/6514899/10418223.pdf)
**Ya está en `referencias.bib` como `yuliana2024`.**

- **Metodología:** campaña de *drive test* sobre red 5G en el área de Batununggal (Bandung,
  Indonesia), banda de 2300 MHz, variable objetivo SS-RSRP. Comparan Random Forest con otros
  algoritmos de aprendizaje automático y profundo (CNN, LSTM), con validación cruzada de 10
  particiones y análisis de importancia de características.
- **Resultados:** Random Forest obtiene RMSE de 1.14 dB, MAE de 0.12 y R² de 0.97, y en la
  variante de clasificación alcanza 98.4 % de exactitud, precisión, exhaustividad y medida F1.
  El mejor modelo profundo (CNN) queda en RMSE 0.289, MAE 0.289 y R² 0.78. La variable
  dominante en todos los algoritmos es la distancia 2D Tx–Rx; añadir las distancias horizontal
  y vertical mejora la predicción.
- **Limitaciones:** una sola zona urbana y una sola banda; no evalúan la generalización a otra
  ciudad; los valores de RMSE y MAE del CNN son idénticos (0.289), lo que apunta a un error de
  reporte y obliga a citar esa cifra con cautela.
- **Para la tesis:** es la referencia que ya usas para justificar la elección de RF; ahora
  puedes sustituir la frase general por las cifras exactas y por la métrica de importancia.

### 2. Hyperparameter Optimization of Random Forest Algorithm to Enhance Performance Metric Evaluation of 5G Coverage Prediction
Yuliana, H.; Iskandar; Hendrawan; Basuki, S.; Hidayat, M. R.; Charisma, A.; Vidyaningtyas, H.
*Buletin Pos dan Telekomunikasi*, vol. 22, n.º 1, pp. 75–90, 2024.
[DOI](https://doi.org/10.17933/bpostel.v22i1.390) ·
[PDF](https://bpostel.komdigi.go.id/index.php/bpostel/article/view/390/512)

- **Metodología:** mismo conjunto de *drive test* 5G de Bandung. Optimizan los hiperparámetros
  del Random Forest mediante *Grid Search* sobre `n_estimators`, `max_depth`,
  `min_samples_split`, `min_samples_leaf` y `max_features`, con validación cruzada de k
  particiones, y contrastan contra el RF por defecto mediante pruebas t pareadas e intervalos
  de confianza.
- **Resultados:** el RMSE baja de 1.14 a 0.66, el MAE de 0.12 a 0.05 y el R² sube de 0.979 a
  0.9931. La configuración óptima resulta `n_estimators = 50`, `max_depth = None`,
  `min_samples_split = 2`, `min_samples_leaf = 1`, `max_features = 'auto'`.
- **Limitaciones:** los autores reconocen que el conjunto es urbano y específico, lo que
  compromete la generalización, y que *Grid Search* es computacionalmente costoso. Además, el
  MSE que reportan para el modelo por defecto (26.23) es incoherente con su propio RMSE
  (1.14² ≈ 1.30), por lo que conviene citar solo RMSE, MAE y R².
- **Para la tesis:** justifica dedicar un apartado de la metodología al ajuste de
  hiperparámetros y da una referencia concreta del rango de mejora esperable.

### 3. Mobile Network Coverage Prediction Based on Supervised Machine Learning Algorithms
Ahmad Fauzi, M. F.; Nordin, R.; Abdullah, N. F.; Alobaidy, H. A. H. *IEEE Access*, vol. 10,
pp. 55782–55793, 2022.
[DOI](https://doi.org/10.1109/ACCESS.2022.3176619) ·
[PDF](https://ieeexplore.ieee.org/ielx7/6287639/9668973/09779262.pdf)

- **Metodología:** *drive test* sobre red 4G LTE en Putrajaya (Malasia), bandas de 1800 y
  2600 MHz, en entorno mixto (edificios altos, viviendas, lagos, parques y espacios abiertos).
  Cinco variables de entrada: distancia 3D eNB–UE, relación de alturas, *tilt*, frecuencia y
  estado LOS/NLOS, generadas con la herramienta CloudRF (terreno y *clutter* de 10 m de
  resolución y edificios 3D de OpenStreetMap). Evalúan más de 20 algoritmos agrupados en seis
  familias: regresión lineal, ANN, SVM, árboles de regresión, ensambles de árboles y GPR.
- **Resultados:** el modelo más exacto es GPR, pero el Random Forest optimizado logra RMSE de
  5.74 dB y R² de 0.74 entrenando 85 veces más rápido que GPR y prediciendo unas 72 000
  observaciones por segundo frente a las 5 100 de GPR. El resto: árbol de regresión 6.46 dB y
  R² 0.67; SVM 6.62 dB y 0.66; ANN 6.82 dB y 0.64 (12.6 veces más lento de entrenar que RF);
  regresión lineal 8.65 dB y 0.41. Aplicando el modelo para reajustar altura e inclinación de
  una celda mejoraron 39 de los 45 puntos con RSRP pobre (86.7 %).
- **Limitaciones:** las mediciones son de LTE aunque el propósito declarado apunta a 5G; una
  sola ciudad; el método depende por completo de campañas de *drive test*.
- **Para la tesis:** es la referencia más fuerte para justificar por qué se elige RF y no el
  modelo más exacto: el compromiso entre exactitud y coste computacional. El experimento final
  también ilustra qué se hace con la predicción una vez obtenida.

### 4. Machine Learning-Based Online Coverage Estimator (MLOE): Advancing Mobile Network Planning and Optimization
Ahmad Fauzi, M. F.; Nordin, R.; Abdullah, N. F.; Alobaidy, H. A. H.; Behjati, M.
*IEEE Access*, vol. 11, pp. 3096–3109, 2023.
[DOI](https://doi.org/10.1109/ACCESS.2023.3234566) ·
[PDF](https://ieeexplore.ieee.org/ielx7/6287639/10005208/10007850.pdf)

- **Metodología:** amplía el trabajo anterior a un modelo Random Forest con siete variables,
  con análisis de importancia mediante gráficos de dependencia parcial y desviación estándar,
  ajuste de hiperparámetros, y despliegue como herramienta web sobre MATLAB Web App Server.
  Prueban el modelo dentro y fuera del área de entrenamiento.
- **Resultados:** con todas las variables el RF alcanza RMSE de 3.23 dB y R² de 0.90, y tras
  el ajuste de hiperparámetros llega a 2.65 dB y R² de 0.93. La variable más influyente es el
  desfase de azimut (5.56 dBm de desviación estándar), seguida de la categoría de entorno
  (5.03 dB) y de la distancia (4.34 dBm); la banda de frecuencia aporta 1.33 dBm. El error se
  mantiene por debajo de 7 dB dentro del área de estudio y por debajo de 10 dB fuera de ella.
- **Limitaciones:** el error crece al salir del área de entrenamiento; el modelo se entrenó
  únicamente con datos 4G LTE de una región.
- **Para la tesis:** es el modelo a imitar para el objetivo específico 4 (plataforma web), y
  el análisis de importancia de variables es exactamente el que necesitas para justificar las
  capas de entrada del modelo.

### 5. Extremely Randomized Trees Regressor Scheme for Mobile Network Coverage Prediction and REM Construction
García, C. E.; Koo, I. *IEEE Access*, vol. 11, pp. 65170–65180, 2023.
[DOI](https://doi.org/10.1109/ACCESS.2023.3287103) ·
[PDF](https://ieeexplore.ieee.org/ielx7/6287639/10005208/10154064.pdf)

- **Metodología:** mediciones reales de Victoria Island e Ikoyi (Lagos, Nigeria) para predecir
  RSRP y RSSI. Validación cruzada de k particiones con cuatro métricas (error relativo, RMSE,
  MAE y R²). Comparan el árbol extremadamente aleatorizado (ERTR) contra Random Forest,
  *bagging*, SVR, KNN, GPR, red neuronal profunda, árbol de decisión y *kriging* ordinario, y
  construyen un mapa de entorno radioeléctrico (REM) sobre Google Earth con una malla de
  100 × 100 puntos y umbrales de calidad (RSRP superior a −80 dBm excelente, de −80 a −90 dBm
  bueno, de −90 a −100 dBm regular e inferior a −100 dBm pobre).
- **Resultados (RSRP):** ERTR 2.23 dB de RMSE, 1.58 dB de MAE y R² 0.94; **Random Forest 2.36,
  1.67 y 0.93**; *bagging* 2.36, 1.67 y 0.93; KNN 2.33, 1.66 y 0.93; *kriging* 2.36, 1.66 y
  0.93; árbol de decisión 2.95, 2.00 y 0.89; red profunda 6.17, 4.85 y 0.52; GPR 6.64, 5.26 y
  0.44; SVR 7.62, 6.03 y 0.25. Sobre RSSI: ERTR 2.75, 2.02 y 0.92; RF 2.78, 2.10 y 0.92;
  *kriging* 2.90, 2.11 y 0.92; SVR 8.72, 6.90 y 0.24. El *kriging* crece de forma cúbica con el
  número de muestras, O(M³), frente al crecimiento lineal de los ensambles de árboles.
- **Limitaciones:** los propios autores observan que Random Forest y *bagging* producen mapas
  2D con transiciones bruscas de color, lo que dificulta identificar los puntos críticos donde
  la señal decae; la ventaja de ERTR sobre RF es de apenas 0.13 dB.
- **Para la tesis:** aporta las cifras para argumentar que los ensambles de árboles superan al
  *kriging* y a las redes profundas, y una advertencia útil sobre la suavidad del mapa que
  generará tu plataforma.

---

## Grupo B — Random Forest frente a los modelos empíricos de propagación

### 6. Joint Random Forest and Particle Swarm Optimization for Predictive Pathloss Modeling of Wireless Signals from Cellular Networks
Omasheye, O. R.; Azi, S.; Isabona, J.; Imoize, A. L.; Li, C.-T.; Lee, C.-C. *Future Internet*,
vol. 14, n.º 12, art. 373, 2022.
[DOI](https://doi.org/10.3390/fi14120373) ·
[PDF](https://mdpi-res.com/d_attachment/futureinternet/futureinternet-14-00373/article_deploy/futureinternet-14-00373.pdf)

- **Metodología:** un Random Forest de 100 árboles selecciona el subconjunto de variables más
  informativas de los datos medidos, y esas variables alimentan un optimizador por enjambre de
  partículas que ajusta el modelo de pérdida de trayectoria. Las mediciones proceden de cuatro
  ciudades de Nigeria (Asaba, Onitsha, Awka y Agbor) sobre una red 4G LTE en operación, con un
  eNodeB por ciudad. Se compara contra el enjambre de partículas estándar, contra el híbrido
  RBF-PS y contra los modelos empíricos COST 231 Hata e ITU-R M.2412-0, con RMSE, MAE y
  coeficiente de correlación.
- **Resultados:** el híbrido RF-PS alcanza RMSE de 3.51–4.33, 2.55–2.98, 3.23–3.54 y
  3.11–5.22 dB en las cuatro ubicaciones, frente a los 3.96–6.08, 2.69–4.33, 4.60–6.38 y
  4.16–6.16 dB del enjambre estándar y del RBF-PS. Los modelos empíricos sobreestiman la
  pérdida de forma severa: COST 231 Hata da RMSE de 78.27, 83.75, 78.27 y 82.77 dB, e
  ITU-R M.2412-0 de 27.29, 34.39, 64.28 y 32.76 dB, porque el terreno y la topografía reales
  difieren de aquellos donde se calibraron.
- **Limitaciones:** un solo eNodeB por ciudad; reportan coeficiente de correlación en lugar de
  R²; la sección de conclusiones repite por error las cifras del RF-PS como si fueran las de
  los métodos de referencia (las cifras correctas están en la sección de resultados).
- **Para la tesis:** es el dato más contundente para el planteamiento del problema: un modelo
  empírico calibrado en otro territorio puede errar en decenas de decibelios sobre una red
  real, mientras que el enfoque basado en datos se queda en unos pocos.

### 7. Performance evaluation of machine learning methods for path loss prediction in rural environment at 3.7 GHz
Moraitis, N.; Tsipi, L.; Vouyioukas, D.; Gkioni, A.; Louvros, S. *Wireless Networks*, vol. 27,
n.º 6, pp. 4169–4188, 2021.
[DOI](https://doi.org/10.1007/s11276-021-02682-3)

- **Metodología:** campaña de medición en **entorno rural** a 3.7 GHz y comparación de varios
  métodos de aprendizaje automático, entre ellos Random Forest, frente a modelos empíricos de
  propagación.
- **Resultados:** todos los métodos de aprendizaje automático superan a los empíricos, con
  RMSE entre 4.0 y 6.5 dB; el mejor resultado reportado corresponde a KNN, con RMSE de 4.2 dB,
  MAE de 3.2 dB y R² de 0.92.
- ⚠ **No verificado:** el artículo es de pago y no logré abrir el texto completo, por lo que
  **el valor concreto de Random Forest no está confirmado**. Si lo necesitas con la cifra
  exacta, habría que descargarlo por la biblioteca de la Universidad.
- **Limitaciones:** la banda de 3.7 GHz no es la de LTE del caso de estudio; es el artículo más
  antiguo de la lista (justo en el límite de los cinco años).
- **Para la tesis:** es la única referencia de la lista en entorno rural, que es el caso de
  El Valle, y sostiene el argumento de que también allí los modelos empíricos se quedan cortos.

### 8. A Robust Machine Learning Approach for Path Loss Prediction in 5G Networks with Nested Cross Validation
Yazıcı, I.; Gures, E. *WINCOM 2023* (10th Int. Conf. on Wireless Networks and Mobile
Communications), 2023.
[DOI](https://doi.org/10.1109/WINCOM59760.2023.10322963) ·
[PDF](https://arxiv.org/abs/2310.01030)

- **Metodología:** conjunto de datos público de Pekín con las variables longitud, latitud,
  elevación, altitud, altura del *clutter* y distancia. Comparan SVR, CatBoost, XGBoost, red
  neuronal artificial y Random Forest, empleando validación cruzada anidada para que el ajuste
  de hiperparámetros no contamine la estimación del error.
- **Resultados:** XGBoost es el mejor modelo, con un MAE un 0.4 % y un MSE un 1 % mejores que
  CatBoost. ⚠ Los valores absolutos por modelo, incluido el de Random Forest, no aparecen en el
  resumen; están en el texto completo del artículo de congreso.
- **Limitaciones:** Random Forest no resulta ganador; el conjunto de datos corresponde a una
  sola ciudad; es un artículo corto de congreso.
- **Para la tesis:** sirve como referencia metodológica de la validación cruzada anidada y como
  contrapeso honesto en la discusión: RF no siempre supera a los métodos de *boosting*.

---

## Grupo C — Random Forest sobre datos geoespaciales para seleccionar ubicaciones

### 9. Forecasting New Mobile Site Location Suitability Using Machine Learning
Rabbani, Z.; Hosseini, S. E.; Chattha, S. P.; Alandjani, G.; Abosaq, N.; Abdul Majid, M.
*2025 8th International Conference on Data Science and Machine Learning Applications (CDMA)*,
pp. 79–84, 2025.
[DOI](https://doi.org/10.1109/CDMA61895.2025.00019)

> **Es el artículo más cercano al tema exacto de la tesis.**

- **Metodología:** predicen la idoneidad de nuevos emplazamientos de radiobases con Random
  Forest, a partir de datos de Radio Spectrum Management New Zealand y de Stats New Zealand.
  Las variables consideradas son la información de los operadores existentes y la densidad
  poblacional. El proceso incluye limpieza de datos, ingeniería de características y
  entrenamiento del modelo, con validación apoyada en Power BI.
- **Resultados:** el modelo Random Forest alcanza una exactitud del 84.62 %, y el análisis
  señala la ubicación geográfica y la densidad poblacional como los factores determinantes de
  la idoneidad.
- **Limitaciones:** el modelo usa muy pocas variables, sin topografía ni nivel de señal medido;
  la exactitud es modesta frente a otros trabajos de la lista; la validación se apoya en una
  herramienta de visualización en lugar de un protocolo estadístico completo; es un artículo de
  congreso de seis páginas y de acceso de pago.
- **Para la tesis:** es el antecedente directo del objetivo específico 2 y, sobre todo, define
  el hueco que tu propuesta llena: incorporar topografía, cobertura medida por banda e
  infraestructura de beneficio social.

### 10. Site selection and prediction of urban emergency shelter based on VGAE-RF model
Wang, Y.; Han, Y.; Luo, A.; Xu, S.; Chen, J.; Liu, W. *Scientific Reports*, vol. 14, art.
14368, 2024.
[DOI](https://doi.org/10.1038/s41598-024-64031-6) ·
[PDF](https://www.nature.com/articles/s41598-024-64031-6.pdf)

- **Metodología:** dividen Pekín en una malla de celdas hexagonales y construyen un grafo
  topológico urbano a partir de la red viaria. Un autocodificador variacional de grafos extrae
  las características latentes del acoplamiento espacial entre unidades geográficas, que se
  fusionan con las características explícitas y alimentan a un Random Forest que clasifica la
  probabilidad de que cada celda sea apta como refugio. Usan el 70 % de los datos para
  entrenamiento y el 30 % restante junto con los datos *out-of-bag* para validación, con
  validación cruzada de 10 particiones y comparación contra SVM, KNN y perceptrón multicapa.
  La evaluación se apoya en la matriz de confusión, la curva ROC y un índice de desequilibrio.
- **Resultados:** el modelo VGAE-RF alcanza una precisión de 0.9112, una medida F1 de 0.9018,
  una exhaustividad de 0.8904 y un área bajo la curva ROC de 0.979, con un índice de
  desequilibrio de 0.4403; el peso óptimo de fusión de características resulta α = 0.85.
- **Limitaciones:** el fuerte desequilibrio de clases obliga a recurrir al área bajo la curva
  ROC; la calidad depende de datos abiertos heterogéneos; el autocodificador añade complejidad
  y reduce la interpretabilidad frente a un Random Forest puro.
- **Para la tesis:** es la plantilla exacta de la evaluación que exige tu marco teórico (matriz
  de confusión, precisión, exhaustividad y medida F1) aplicada a un problema de idoneidad de
  ubicación sobre una malla.

### 11. Selection and prediction of metro station sites based on spatial data and random forest: a study of Lanzhou, China
Niu, Q.; Wang, G.; Liu, B.; Zhang, R.; Jiaojiao, L.; Wang, H.; Liu, M. *Scientific Reports*,
vol. 13, art. 22542, 2023.
[DOI](https://doi.org/10.1038/s41598-023-49877-6) ·
[PDF](https://www.nature.com/articles/s41598-023-49877-6.pdf)

- **Metodología:** dividen el área de estudio en una malla regular de 100 m × 100 m, con
  347 × 305 celdas que producen 105 832 muestras. Construyen la matriz de características a
  partir de puntos de interés (centros comerciales, servicios de restauración y otros) y de
  análisis espacial. Reservan el 70 % de los datos para entrenamiento y el 30 % restante junto
  con los datos *out-of-bag* para validación, aplican validación cruzada de 10 particiones y
  miden la contribución de cada variable mediante la reducción media del índice de Gini.
- **Resultados:** exactitud media del 89.62 % en la validación cruzada, 91.285 % sobre los
  datos *out-of-bag*, y área bajo la curva ROC de 0.9823.
- **Limitaciones:** no incorporan variables topográficas; las etiquetas positivas son las
  estaciones ya construidas, de modo que el modelo hereda el sesgo de las decisiones históricas
  de planificación; el estudio se limita a una sola ciudad.
- **Para la tesis:** es la analogía metodológica más directa de tu propuesta —malla regular,
  tabla de características, Random Forest, importancia por Gini y evaluación por exactitud y
  área bajo la curva ROC— y encaja de forma natural en la sección sobre aprendizaje automático
  con datos geoespaciales.

### 12. Site Selection of Elderly Care Facilities Based on Multi-Source Spatial Big Data and Integrated Learning
Zhang, Y.; Zhu, J.; Li, F.; Wang, Y. *ISPRS International Journal of Geo-Information*, vol. 13,
n.º 12, art. 451, 2024.
[DOI](https://doi.org/10.3390/ijgi13120451) ·
[PDF](https://www.mdpi.com/2220-9964/13/12/451/pdf)

- **Metodología:** combinan condiciones topográficas, distribución de la población, situación
  económica y otros datos espaciales masivos sobre una malla de 500 m en la ciudad de Hefei
  (China). Construyen modelos de ensamble Random Forest y árboles de decisión con gradiente
  potenciado, los contrastan contra cuatro modelos individuales, analizan la importancia de las
  variables y aplican un segundo filtrado según el grado de envejecimiento de cada zona.
- **Resultados:** los índices de evaluación conjunta de ambos modelos de ensamble superan el
  80 %, por encima de los cuatro modelos individuales. El ajuste de las predicciones con las
  instalaciones ya existentes es del 87.9 % con Random Forest frente al 78.4 % con el modelo de
  gradiente potenciado. Las dos variables más determinantes resultan la distancia mínima a los
  centros sanitarios y el tamaño de la población.
- **Limitaciones:** la resolución de 500 m es gruesa para decisiones de emplazamiento; la
  validación se hace por coincidencia con las instalaciones existentes en lugar de con las
  métricas completas de clasificación.
- **Para la tesis:** precedente de «malla regular más variables demográficas y topográficas más
  Random Forest» con un criterio de beneficio social, que es justamente lo que plantea tu
  objetivo específico 2.

### 13. A population spatialization method based on the integration of feature selection and an improved random forest model
Zhao, Z. H.; Guo, H.; Jiang, X.; Zhang, Y.-J. A.; Lu, C.; Zhang, C. Y.; He, Z. *PLOS ONE*, vol.
20, n.º 4, art. e0321263, 2025.
[DOI](https://doi.org/10.1371/journal.pone.0321263) ·
[PDF](https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0321263&type=printable)
**Ya está en `referencias.bib` como `zhao2025`.**

- **Metodología:** comparan cuatro estrategias de selección de características (todas las
  variables, coeficiente de información máxima, eliminación recursiva con validación cruzada y
  disminución media de la exactitud) sobre un Random Forest mejorado que desagrega la población
  censal a una malla. Evalúan con MAPE, RMSE y R², y contrastan el resultado final contra la
  base de datos global WorldPop a nivel de calle y municipio.
- **Resultados:** la variante con selección por disminución media de la exactitud obtiene el
  menor MAPE (0.174) y el mayor R² (0.913). Frente a WorldPop, el error relativo medio baja de
  57.24 a 25.00 y el RMSE de 23 174.98 a 15 776.50.
- **Limitaciones:** la exactitud es muy sensible a la estrategia de selección de variables; la
  validación es agregada por unidad administrativa y no celda a celda.
- **Para la tesis:** respalda de dónde obtener y cómo validar la capa de población, y demuestra
  que la selección de características cambia el resultado de forma medible.
- ⚠ **Corregir la entrada bibliográfica:** los nombres de los autores en `referencias.bib` no
  coinciden con los del artículo publicado (allí figuran Zhen Hong Zhao, Hongmei Guo, Xueli
  Jiang, Ying-Jun Angela Zhang, Changjiang Lu, Can Yang Zhang y Zonghang He).

---

## Tabla comparativa

| # | Trabajo (año) | Ámbito | Metodología | Métricas y resultados | Limitación principal |
|---|---|---|---|---|---|
| 1 | Yuliana et al. (2024a) | Cobertura 5G, 2300 MHz, Bandung | RF frente a ML y aprendizaje profundo; validación cruzada de 10 particiones | RMSE 1.14 dB; MAE 0.12; R² 0.97; exactitud, precisión, exhaustividad y F1 del 98.4 % | Una sola zona urbana y una sola banda |
| 2 | Yuliana et al. (2024b) | Cobertura 5G, Bandung | Ajuste de hiperparámetros de RF por *Grid Search* | RMSE 1.14 → 0.66; MAE 0.12 → 0.05; R² 0.979 → 0.9931 | Conjunto urbano específico; coste de *Grid Search* |
| 3 | Ahmad Fauzi et al. (2022) | RSRP 4G LTE, 1800 y 2600 MHz, Putrajaya | Más de 20 algoritmos en seis familias; 5 variables de CloudRF | RF: RMSE 5.74 dB y R² 0.74, 85× más rápido que GPR; ANN 6.82 dB; lineal 8.65 dB | GPR es más exacto; depende de *drive test* |
| 4 | Ahmad Fauzi et al. (2023) | Planificación 4G LTE, herramienta en línea | RF con 7 variables, dependencia parcial y despliegue web | RMSE 3.23 → 2.65 dB; R² 0.90 → 0.93; error < 7 dB dentro y < 10 dB fuera del área | Se degrada fuera del área de entrenamiento |
| 5 | García y Koo (2023) | RSRP y RSSI, Lagos; construcción de REM | ERTR frente a RF, *bagging*, SVR, KNN, GPR, red profunda y *kriging* | RF: 2.36 dB, MAE 1.67 y R² 0.93, frente a ERTR 2.23/1.58/0.94 y *kriging* 2.36/1.66/0.93 | RF genera mapas con transiciones bruscas |
| 6 | Omasheye et al. (2022) | Pérdida de trayectoria, 4G LTE, Nigeria | RF (100 árboles) para selección de variables más enjambre de partículas | RF-PS 2.55–5.22 dB de RMSE, frente a 78.27–83.75 dB de COST 231 Hata | Un solo eNodeB por ciudad |
| 7 | Moraitis et al. (2021) | Pérdida de trayectoria, rural, 3.7 GHz | Comparación de métodos de ML frente a modelos empíricos | ML entre 4.0 y 6.5 dB de RMSE; KNN 4.2 dB, MAE 3.2 dB y R² 0.92 | ⚠ Cifra concreta de RF no verificada; de pago |
| 8 | Yazıcı y Gures (2023) | Pérdida de trayectoria 5G, Pekín | SVR, CatBoost, XGBoost, ANN y RF con validación cruzada anidada | XGBoost mejor: MAE un 0.4 % y MSE un 1 % por encima de CatBoost | RF no gana; valores absolutos no publicados en el resumen |
| 9 | Rabbani et al. (2025) | **Idoneidad de nuevas radiobases**, Nueva Zelanda | RF sobre datos regulatorios y censales; validación con Power BI | Exactitud del 84.62 % | Muy pocas variables; sin topografía ni señal medida |
| 10 | Wang et al. (2024) | Idoneidad de refugios urbanos, Pekín | Autocodificador variacional de grafos más RF; malla hexagonal; 10 particiones | Precisión 0.9112; F1 0.9018; exhaustividad 0.8904; ROC 0.979 | Desequilibrio de clases; menor interpretabilidad |
| 11 | Niu et al. (2023) | Emplazamiento de estaciones de metro, Lanzhou | Malla de 100 m, 105 832 muestras, RF, Gini, OOB y 10 particiones | Exactitud 89.62 %; OOB 91.285 %; ROC 0.9823 | Sin topografía; sesgo de las decisiones históricas |
| 12 | Zhang et al. (2024) | Emplazamiento de residencias de mayores, Hefei | Malla de 500 m; RF y gradiente potenciado frente a 4 modelos simples | Ajuste del 87.9 % con RF frente al 78.4 % del gradiente potenciado | Resolución gruesa; validación por coincidencia |
| 13 | Zhao et al. (2025) | Espacialización de población | RF mejorado con cuatro estrategias de selección de variables | MAPE 0.174 y R² 0.913; error relativo 57.24 → 25.00 frente a WorldPop | Validación agregada, no celda a celda |

---

## Notas de selección

**Ya presentes en `referencias.bib`:** los números 1 (`yuliana2024`) y 13 (`zhao2025`). Los
otros once son nuevos.

**Descartados y por qué:**

- *Improving Path Loss Prediction Using Environmental Feature Extraction from Satellite Images*
  (Sani et al., Applied Sciences 2022, [DOI](https://doi.org/10.3390/app12157685)): buen
  trabajo y de acceso abierto, pero el modelo ganador es XGBoost y RF queda solo como base de
  comparación. Sirve de suplente si necesitas un artículo sobre extracción de variables a
  partir de imágenes satelitales.
- *On the interpretability of machine learning regression for path-loss prediction of
  millimeter-wave links* (Nuñez et al., Expert Systems with Applications 2022,
  [DOI](https://doi.org/10.1016/j.eswa.2022.119324)): tema muy pertinente (importancia de
  variables en RF), pero es de pago y no aparece ninguna cifra en las bases abiertas.
  Recuperable a través de la biblioteca de la Universidad.
- *5G mmWave Network Planning Using Machine Learning for Path Loss Estimation* (Hervis Santana
  et al., IEEE OJ-COMS 2024, [DOI](https://doi.org/10.1109/OJCOMS.2024.3405742)): combinan
  aprendizaje automático con un algoritmo genético para ubicar puntos de acceso con un MAE
  medio de 2.8 dB, pero el escenario es de interiores y no pude confirmar que el modelo sea
  Random Forest.
- *Geological hazard risk assessment and rural settlement site selection using GIS and random
  forest* (Shu et al., Ecological Indicators 2024) y *Explainability in wind farm planning*
  (Bilgili et al., Energy Conversion and Management 2024): ambos son emplazamiento con RF sobre
  datos geoespaciales, pero no tienen ninguna cifra accesible en fuentes abiertas.
- *Predicting Locations of Cell Towers for Network Capacity Expansion*
  ([arXiv:2507.19925](https://arxiv.org/abs/2507.19925), 2025): tema prácticamente idéntico al
  de la tesis, pero emplea redes neuronales profundas con agrupamiento en lugar de Random
  Forest, y los propios autores admiten que no llegaron a simular a escala completa.
- `pandey2007`, `lan2011` y `valavanis_lte_ga` (2014): quedan fuera del límite de cinco años y,
  según lo acordado, se eliminan del capítulo.

**Qué hacer con el resto de citas actuales del capítulo:** `isabona2023`, `rafie2024`,
`fu2025`, `obiefuna2024` y `vasdev2022` están dentro del plazo pero no usan Random Forest.
Encajan en una sección breve de otros enfoques de inteligencia artificial y de sistemas de
información geográfica, antes del bloque central dedicado a Random Forest.

---

## Ampliación (5 de septiembre de 2026): dos artículos más del Grupo B

Ambos son de acceso abierto y aportan justo lo que le faltaba a la lista: **entorno rural con
vegetación** y **variables de terreno**, que son las de tu caso de estudio.

### 14. Explaining Seasonal 5G Path Loss in a Vineyard: From Empirical Models to Interpretable Machine Learning
Schneider, D.; Jehangiri, A. I.; Müller, D.; Frey, H.; Wimmer, M. A. *Future Internet*, vol. 18,
n.º 5, art. 237, 2026.
[DOI](https://doi.org/10.3390/fi18050237) ·
[PDF](https://www.mdpi.com/1999-5903/18/5/237/pdf) ·
descargado como `14 ...` en `Estado del arte/`

- **Metodología:** conjunto de datos propio de pérdida de trayectoria 5G a **3.75 GHz**,
  recogido con una plataforma de medición nómada en un viñedo a lo largo de **tres campañas
  estacionales** (abril a junio de 2025). Comparan modelos de «caja de cristal» (ensombrecimiento
  log-normal y modelos aditivos generalizados) con modelos de «caja negra» (**Random Forest**,
  XGBoost y perceptrón multicapa) y con máquinas de *boosting* explicable. Incorporan el índice
  de vegetación de diferencia normalizada (NDVI) como variable, y evalúan la transferencia entre
  campañas. El artículo incluye además una **revisión sistemática de la literatura sobre
  predicción de pérdida de trayectoria en entornos rurales**, con una tabla que recorre desde
  800 MHz hasta 75 GHz.
- **Resultados:** los modelos basados en árboles —Random Forest y XGBoost— logran la mayor
  exactitud, con R² de hasta **0.924** sobre campañas individuales y **0.891** sobre los datos
  combinados; corrigiendo el patrón de antena suben a **0.945** y **0.907**. Las máquinas de
  *boosting* explicable quedan casi a la par (R² hasta 0.919 y 0.876) con la ventaja de ser
  interpretables. La campaña de junio, con el follaje más denso, da los R² más altos. La
  vegetación medida por NDVI resulta un factor importante al combinar campañas, aunque dentro de
  una sola campaña domina la distancia.
- **Limitaciones:** la transferencia del NDVI entre campañas es sensible a la resolución del
  satélite, que confunde el dosel de la vid con la cubierta vegetal del entrecalle; el escenario
  es un viñedo, más homogéneo que el mosaico agrícola y disperso de El Valle; es un despliegue
  temporal, no una red comercial.
- **Para la tesis:** es la mejor referencia rural de toda la lista y, además, su revisión
  sistemática te sirve de mapa para justificar por qué ningún modelo empírico es universalmente
  válido en entornos rurales.

### 15. Received Signal Strength Indicator Prediction for Mesh Networks in a Real Urban Environment Using Machine Learning
Jeske, M.; Sansò, B.; Aloise, D.; Nascimento, M. C. V. *IEEE Access*, vol. 12,
pp. 165861–165877, 2024.
[DOI](https://doi.org/10.1109/ACCESS.2024.3492706) ·
[Copia en repositorio](https://publications.polymtl.ca/59869/1/2024_Jeske_Received_Signal_Strength_Indicator_Prediction.pdf)
⚠ No pude descargarlo desde aquí (el repositorio de Polytechnique Montréal no respondió y el
enlace de IEEE requiere navegador); ábrelo tú y guárdalo como `15 ...`.

- **Metodología:** predicción del indicador de intensidad de señal recibida en redes malladas de
  la Región Metropolitana de São Paulo (Brasil), sobre datos de dos redes reales propiedad de una
  empresa eléctrica. Entrenan un **Random Forest** y una regresión de vectores de soporte, y
  analizan qué variables pesan más.
- **Resultados:** las variables más influyentes son la **distancia entre transmisor y receptor,
  el detalle de las obstrucciones en la primera zona de Fresnel y las medidas de variabilidad del
  terreno**. El análisis comparativo indica una mejora de **hasta el 66 %** en el error de
  predicción del indicador de señal con Random Forest frente a los modelos clásicos y empíricos.
- **Limitaciones:** son redes malladas, no celulares, y el entorno es densamente urbano; solo
  comparan contra dos alternativas.
- **Para la tesis:** confirma con cifras que la **variabilidad del terreno y la obstrucción de la
  zona de Fresnel** —dos variables que tú puedes derivar del modelo digital de elevación de
  El Valle— son de las más informativas para un modelo de señal basado en Random Forest.

### Filas para la tabla comparativa

| # | Trabajo (año) | Ámbito | Metodología | Métricas y resultados | Limitación principal |
|---|---|---|---|---|---|
| 14 | Schneider et al. (2026) | Pérdida de trayectoria 5G, **rural con vegetación**, 3.75 GHz | RF, XGBoost y MLP frente a modelos de caja de cristal; NDVI; tres campañas estacionales | R² hasta 0.924 (campaña individual) y 0.891 (combinada); 0.945 y 0.907 con corrección de antena | Escenario de viñedo; NDVI sensible a la resolución del satélite |
| 15 | Jeske et al. (2024) | Indicador de señal en redes malladas, São Paulo | Random Forest frente a regresión de vectores de soporte y modelos empíricos | Mejora de hasta el 66 % en el error frente a los modelos clásicos | Redes malladas y entorno densamente urbano |
