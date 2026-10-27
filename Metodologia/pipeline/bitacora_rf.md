# Bitácora Random Forest

Registro de las sesiones de aprendizaje del algoritmo, previas a aplicarlo con los
datos reales de El Valle. Los datos de estas sesiones son **sintéticos**: sirven para
entender el flujo, no son resultados de la tesis.

---

## Sesión 1 — 23/09/2026

**Objetivo:** ver el algoritmo correr de punta a punta y entender qué hace cada línea.
**Material:** `Metodologia/Random Forest/ejemplo_random_forest.py` y su `README`.

### Las cuatro líneas clave

**`train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)`**
Reparte las celdas en dos grupos: 75 % para entrenar y 25 % para evaluar. Devuelve
cuatro pedazos: `X_ent` e `y_ent` (el modelo ve los datos y la respuesta) y `X_pru` e
`y_pru` (la respuesta se esconde hasta el momento de evaluar). Sin esta separación la
evaluación no tendría sentido, porque el modelo estaría respondiendo sobre celdas que
ya memorizó. `stratify=y` mantiene en ambos grupos la misma proporción de celdas
adecuadas que en el total.

**`RandomForestClassifier(n_estimators=200, max_depth=None, random_state=42)`**
Define el modelo, pero todavía no lo entrena. Solo fija la configuración del bosque:
cuántos árboles tendrá, hasta dónde pueden crecer y con qué semilla se sortea el azar
interno. Después de esta línea el modelo no sabe nada de las celdas.

**`modelo.fit(X_ent, y_ent)`**
Aquí ocurre el aprendizaje. Construye los 200 árboles; a cada uno le toca una muestra
distinta de las celdas de entrenamiento y, en cada bifurcación, solo puede mirar un
subconjunto aleatorio de las variables. Cada árbol termina siendo una cadena de
preguntas sobre los umbrales de las variables. Es la única línea que ve las respuestas.

**`modelo.predict(X_pru)`**
Aplica el bosque a las celdas reservadas, sin darle sus respuestas. Cada celda pasa por
los 200 árboles y gana la clase más votada. Comparar esa salida con `y_pru` produce la
matriz de confusión y la exactitud.

Variante útil para la tesis: `modelo.predict_proba(X_pru)[:, 1]` devuelve la fracción de
árboles que votó «adecuada». Esa probabilidad es una puntuación continua que permite
**ordenar** las celdas candidatas, que es lo que realmente necesita el modelo de
ubicación de radiobases: no un sí/no, sino una prioridad.

### Experimentos

Generados con `scripts/generar_variantes.py` y ejecutados con
`scripts/ejecutar_variantes.py`. Salidas completas en `salidas/experimentos_rf/`.

| Variante | Cambio | Entren./prueba | Exactitud | Precisión | Recall | Matriz (VN / FP / FN / VP) |
|---|---|---|---|---|---|---|
| rf_00_original | — | 450 / 150 | 0,833 | 0,89 | 0,72 | 75 / 6 / 19 / 50 |
| rf_01_n200 | `N = 200` | 150 / 50 | 0,840 | 0,83 | 0,75 | 27 / 3 / 5 / 15 |
| rf_02_n5000 | `N = 5000` | 3750 / 1250 | 0,865 | 0,86 | 0,83 | 620 / 74 / 95 / 461 |
| rf_03_semilla7 | `random_state = 7` | 450 / 150 | 0,833 | 0,89 | 0,72 | 75 / 6 / 19 / 50 |
| rf_04_arboles5 | `n_estimators = 5` | 450 / 150 | 0,833 | 0,88 | 0,74 | 74 / 7 / 18 / 51 |

Precisión y recall corresponden a la clase «adecuada».

### Qué se observó

**Cantidad de datos (`N`).** Con `N = 200` la exactitud sube a 0,840, pero el conjunto
de prueba se reduce a 50 celdas: cada acierto vale dos puntos porcentuales y la cifra es
poco fiable. Con `N = 5000` la exactitud llega a 0,865 sobre 1250 celdas de prueba, y
ahí sí la mejora es creíble. Más datos mejoran dos cosas distintas: lo que el modelo
aprende y la precisión con que se mide su desempeño. El recall es lo que más se
beneficia (0,72 → 0,83).

**Semilla del modelo (`random_state`).** Cambiar 42 por 7 no alteró ningún número:
matriz idéntica. Con 200 árboles el bosque ya es estable y el sorteo interno deja de
influir. La semilla no mejora ni empeora el modelo, solo fija qué sorteo ocurre.

**Número de árboles (`n_estimators`).** Con 5 árboles la exactitud es la misma (0,833),
pero la matriz cambia (74/7/18/51 en lugar de 75/6/19/50). La exactitud global oculta
ese movimiento. Además, con 5 árboles `predict_proba` solo puede tomar seis valores
distintos, lo que impide construir un ranking fino de celdas. Para el uso que tendrá en
la tesis, el número de árboles importa más por la puntuación que por la exactitud.

**Importancia de variables.** El orden se mantiene en las cinco corridas:
`senal_actual_dbm` (≈0,44) domina, seguida de `pendiente_grados` y
`poblacion_servida` (≈0,17 y ≈0,16); `altitud_m` queda al final. Coincide con los pesos
de la regla que generó la etiqueta (2,0 señal, 1,5 población, 1,0 pendiente), y la
altitud no interviene en esa regla. Que el modelo recupere esa jerarquía sin conocerla
es la señal de que el flujo funciona.

### Por qué el resultado no cambia entre dos ejecuciones

Porque las tres fuentes de azar están fijadas con una semilla: `rng` genera siempre los
mismos datos sintéticos, `train_test_split` separa siempre las mismas celdas y el bosque
hace siempre el mismo sorteo interno. El algoritmo sí usa azar, pero se le entregan
siempre los mismos dados. Fijar las semillas es un requisito de reproducibilidad: el
tribunal debe poder ejecutar el código y obtener las mismas cifras.

### Conclusiones para la tesis

1. La exactitud sola no basta para evaluar el modelo, y menos comparando corridas con
   conjuntos de prueba de distinto tamaño.
2. En todas las variantes el modelo omite más celdas adecuadas (falsos negativos) de las
   que recomienda por error (falsos positivos). En el problema real, omitir una celda
   adecuada deja una zona sin cobertura, mientras que una falsa alarma solo implica
   evaluar un sitio de más. Conviene vigilar el **recall** de la clase «adecuada» y
   considerar el ajuste del umbral de decisión en lugar del 0,5 por defecto.
3. La salida útil para el objetivo de la tesis no es la clasificación binaria, sino el
   **ranking por `predict_proba`**.
4. La importancia por reducción de impureza favorece a las variables continuas con
   muchos valores distintos; antes de descartar cualquier variable habrá que contrastarla
   con importancia por permutación.

### Pendiente para la sesión 2

- Revisar el efecto de `max_depth` (control del sobreajuste), que no se tocó aquí.
- Probar el ajuste del umbral de decisión sobre `predict_proba` y ver su efecto en el
  recall.
- Contrastar la importancia por impureza con la importancia por permutación.

**Archivos de esta sesión:** `scripts/generar_variantes.py`,
`scripts/ejecutar_variantes.py`, `scripts/reporte_experimentos.py`,
`salidas/experimentos_rf/` (cinco `.txt`, `comparativa.md` y
`reporte_experimentos.pdf`).

---

## Sesión 2 — 02/10/2026

**Objetivo:** entender por qué la exactitud engaña cuando las clases están
desbalanceadas, como ocurrirá en el caso real.
**Material:** `scripts/sesion2_metricas.py`; reporte completo en
`salidas/sesion2_metricas/reporte_sesion2_metricas.pdf`.

### Qué se hizo

Sobre la misma malla sintética del ejemplo (600 celdas, semilla 42) se movió el corte
del puntaje oculto para que exactamente el 10, 30, 50 y 70 % de las celdas quede como
«adecuada» (en el ejemplo original el corte fijo de 3,0 deja el 46 %). Las variables,
el reparto 75/25 estratificado y el bosque (200 árboles) no cambian. Cada escenario se
contrasta con un **modelo trivial** que no mira las variables y responde siempre la
clase mayoritaria (`DummyClassifier(strategy="most_frequent")`).

### Resultados

| Adecuadas | Prueba (adec. / total) | VN / FP / FN / VP | Exactitud | Exactitud trivial | Precisión | Recall | F1 |
|---|---|---|---|---|---|---|---|
| 10 % | 15 / 150 | 131 / 4 / 5 / 10 | 0,940 | 0,900 | 0,714 | 0,667 | 0,690 |
| 30 % | 45 / 150 | 98 / 7 / 12 / 33 | 0,873 | 0,700 | 0,825 | 0,733 | 0,776 |
| 50 % | 75 / 150 | 62 / 13 / 11 / 64 | 0,840 | 0,500 | 0,831 | 0,853 | 0,842 |
| 70 % | 105 / 150 | 30 / 15 / 7 / 98 | 0,853 | 0,700 | 0,867 | 0,933 | 0,899 |

Precisión, recall y F1 corresponden a la clase «adecuada».

### Matriz y cálculo a mano (escenario del 10 %)

|  | Pred: no adecuada | Pred: adecuada |
|---|---|---|
| **Real: no adecuada** | VN = 131 | FP = 4 |
| **Real: adecuada** | FN = 5 | VP = 10 |

- Exactitud = (VP + VN) / total = (10 + 131) / 150 = 141 / 150 = **0,940**
- Precisión = VP / (VP + FP) = 10 / (10 + 4) = 10 / 14 = **0,714**
- Recall = VP / (VP + FN) = 10 / (10 + 5) = 10 / 15 = **0,667**
- F1 = 2 · P · R / (P + R) = 2 · 0,714 · 0,667 / (0,714 + 0,667) = **0,690**

`classification_report` da 0,71 / 0,67 / 0,69 para la clase «adecuada» y 0,94 de
exactitud: coincide. El cálculo de los otros tres escenarios está en el PDF y también
coincide.

### Qué se observó

**La exactitud más alta está donde el modelo menos aporta.** Con el 10 % de adecuadas
la exactitud es 0,940, la mayor de los cuatro escenarios, pero el recall (0,667) y el
F1 (0,690) son los más bajos. Con clases equilibradas la exactitud baja a 0,840 y el
modelo es mejor (F1 0,842).

**El piso del modelo trivial.** Con el 10 %, responder siempre «no adecuada» ya da
0,900 de exactitud sin detectar ninguna celda. El bosque solo añade 4 puntos sobre ese
piso; con el 50 % añade 34. La exactitud hay que leerla como distancia al modelo
trivial, no como valor absoluto.

**Por qué la exactitud puede ser del 90 % con un modelo inservible.** Porque cuenta
aciertos sin distinguir de qué clase son: si solo el 10 % de las celdas es adecuada,
los verdaderos negativos son mayoría y tapan el fracaso en la clase que importa.

**El falso negativo** es la casilla inferior izquierda de la matriz: fila «real:
adecuada», columna «predicho: no adecuada».

**El F1 tampoco es inmune.** Con el 70 % de adecuadas, decir «adecuada» a todo da
F1 0,824. El F1 de una clase se infla cuando esa clase es mayoría; por eso se mira la
clase minoritaria y se compara siempre con el modelo trivial.

**Pocos positivos, medición inestable.** En el escenario del 10 % el conjunto de
prueba solo tiene 15 celdas adecuadas: cada una vale 6,7 puntos de recall.

### ¿Qué error duele más en esta tesis? (borrador, revisar)

El falso negativo. El modelo no decide dónde se construye: entrega una lista ordenada
de celdas candidatas que después revisa una persona con visita de campo y estudio de
propagación. Un falso positivo se filtra en esa revisión y cuesta evaluar un sitio de
más. Un falso negativo no llega a ninguna revisión: la celda adecuada desaparece de la
lista y la zona con déficit de cobertura queda sin atender. Por eso la métrica a
vigilar es el recall de la clase «adecuada», acompañado del F1 para que la precisión
no se desplome y la lista no se llene de sitios malos.

### Conclusiones para la tesis

1. El caso real se parecerá al escenario del 10 %. Ahí la exactitud no sirve como
   métrica principal.
2. Se reportará siempre la matriz de confusión completa y, para la clase «adecuada»,
   precisión, recall y F1, junto a la exactitud del modelo trivial como referencia.
3. Con el 10 % el bosque omitió 5 de 15 celdas adecuadas con el umbral por defecto
   (0,5). Queda por probar el ajuste del umbral sobre `predict_proba` y el efecto de
   `class_weight`.
4. Con pocas celdas adecuadas en prueba, una sola medición no basta: hará falta
   validación cruzada (sesión 6).

**Archivos de esta sesión:** `scripts/sesion2_metricas.py`,
`salidas/sesion2_metricas/` (`reporte_sesion2_metricas.pdf`, `metricas_sesion2.csv` y
`salida_sesion2.txt`).

---

## Sesión 3 — 13/10/2026

**Objetivo:** ver qué hace cada perilla del bosque y distinguir la que controla el
sobreajuste de la que solo cuesta tiempo.
**Material:** `scripts/sesion3_hiperparametros.py`; figura en
`figuras/rf_hiperparámetros_demo.png`.

### Qué se hizo

Sobre el ejemplo original (600 celdas, corte fijo en 3,0, 46 % de adecuadas) se movió
una perilla cada vez y el resto quedó como en el ejemplo (200 árboles,
`max_depth=None`, `min_samples_leaf=1`, semilla 42). Para cada valor se midió el F1 de
la clase «adecuada» de tres formas:

- **prueba:** el reparto 75/25 del ejemplo, que es lo que pide la sesión;
- **entrenamiento:** sobre las mismas celdas con que aprendió. La brecha entre este y
  el de prueba mide el sobreajuste;
- **validación cruzada (VC) de 5 pliegues:** media y desviación sobre las 600 celdas.
  Se añadió porque una sola partición de 150 celdas resultó demasiado ruidosa para
  comparar valores.

### Resultados

| Perilla | Valor | F1 prueba | F1 entren. | Brecha | F1 VC (media ± desv.) | Tiempo* |
|---|---|---|---|---|---|---|
| `n_estimators` | 5 | 0,803 | 0,974 | 0,170 | 0,800 ± 0,045 | 0,01 s |
| | 25 | 0,832 | 0,998 | 0,166 | 0,846 ± 0,024 | 0,02 s |
| | 100 | 0,828 | 1,000 | 0,172 | 0,847 ± 0,012 | 0,10 s |
| | 500 | 0,800 | 1,000 | 0,200 | 0,857 ± 0,017 | 0,47 s |
| `max_depth` | 2 | 0,685 | 0,836 | 0,151 | 0,791 ± 0,039 | 0,17 s |
| | 5 | 0,803 | 0,950 | 0,146 | 0,871 ± 0,034 | 0,18 s |
| | 10 | 0,812 | 1,000 | 0,188 | 0,857 ± 0,023 | 0,17 s |
| | None | 0,800 | 1,000 | 0,200 | 0,855 ± 0,018 | 0,17 s |
| `min_samples_leaf` | 1 | 0,800 | 1,000 | 0,200 | 0,855 ± 0,018 | 0,18 s |
| | 5 | 0,803 | 0,952 | 0,149 | 0,862 ± 0,025 | 0,17 s |
| | 20 | 0,784 | 0,919 | 0,135 | 0,854 ± 0,034 | 0,15 s |

\* Mínimo de tres entrenamientos; depende de la máquina. Los F1 son reproducibles.

Rango del F1 de prueba al mover cada perilla: `max_depth` 0,127; `n_estimators` 0,032;
`min_samples_leaf` 0,019. En VC: 0,079; 0,056; 0,007.

### Qué se observó

**`n_estimators`: más árboles, más estable y más lento, no más ajustado.** De 5 a 25
árboles el F1 en VC sube de 0,800 a 0,846 y su desviación baja de 0,045 a 0,024: con
pocos árboles la votación es inestable. A partir de 25–100 el F1 ya no se mueve
(0,846 → 0,857) y lo único que crece, casi en proporción, es el tiempo: 500 árboles
tardan unas cinco veces lo que 100. La brecha entrenamiento–prueba no se cierra al
añadir árboles (0,17 → 0,20): esta perilla no controla el sobreajuste. La caída a
0,800 en prueba con 500 árboles es ruido del reparto; la VC da 0,857.

**`max_depth`: la que más movió el resultado.** Con profundidad 2 el bosque se queda
corto (*subajuste*): ni siquiera acierta bien las celdas que ya vio (F1 entrenamiento
0,836) y en prueba cae a 0,685. Con 5 obtiene el mejor F1 en VC (0,871) y una brecha
menor (0,146 frente a 0,200). Con 10 y con None el resultado es casi igual, porque los
árboles sin tope llegan solos a unos 11 niveles: el límite de 10 apenas los corta.

**`min_samples_leaf`: casi nada en F1, pero sí en sobreajuste.** El F1 en VC apenas
varía (0,854–0,862), pero el F1 de entrenamiento baja de 1,000 a 0,919 y la brecha de
0,200 a 0,135; la profundidad media de los árboles pasa de 11,3 a 4,7 niveles. Al
exigir varias celdas por hoja, el árbol ya no puede crear una hoja para cada celda
rara del entrenamiento: deja de memorizar.

**Una sola medición engaña.** Las diferencias de F1 en prueba entre valores
razonables (0,80–0,83) caben dentro de la banda de ±1 desviación de la VC. Solo la
caída de `max_depth=2` y la inestabilidad de 5 árboles destacan sobre ese ruido. Para
elegir perillas con los datos reales se usará validación cruzada, no un solo reparto.

**F1 de entrenamiento = 1,000 no es alarma en un bosque.** Cada árbol memoriza su
muestra, pero el promedio de muchos árboles distintos compensa; por eso el F1 de
prueba se mantiene en ≈0,80 aunque el de entrenamiento sea perfecto. Lo que se vigila
es el desempeño fuera de la muestra, no la brecha sola.

### Conclusión práctica

- **La perilla que más movió el resultado fue `max_depth`**, sobre todo por el lado
  bajo: un árbol demasiado corto no alcanza a aprender la regla.
- **La que casi no movió el F1 fue `min_samples_leaf`**, aunque sí recortó el
  sobreajuste. `n_estimators`, pasado el umbral de 25–100 árboles, tampoco cambia el F1.
- **Controlan el sobreajuste `max_depth` y `min_samples_leaf`**: las dos limitan
  cuánto puede crecer cada árbol, y con eso cuánto memoriza.
- **`n_estimators` solo hace el cálculo más lento** una vez que hay árboles
  suficientes. No causa sobreajuste: más árboles nunca empeoran el modelo, solo
  cuestan tiempo. Su valor se elige como el mínimo a partir del cual el resultado deja
  de cambiar (aquí, ≈100), y conviene que sea alto también por `predict_proba`: más
  árboles dan una puntuación más fina para el ranking (sesión 1).

### Para la tesis

1. Punto de partida razonable: 100–200 árboles, `max_depth` entre 5 y None y
   `min_samples_leaf` entre 1 y 5; el valor final se elegirá con validación cruzada
   sobre los datos reales.
2. El caso real tendrá ≈10 % de adecuadas (sesión 2). Con tan pocos positivos, un
   bosque de árboles muy cortos o con hojas muy grandes puede no llegar a aislar la
   clase minoritaria; este barrido hay que repetirlo con ese desbalance y con el
   recall a la vista.
3. Estos números salen de una regla sintética de solo cinco umbrales, que un árbol de
   profundidad 5 ya puede representar. Con datos reales la profundidad útil puede ser
   otra.

**Archivos de esta sesión:** `scripts/sesion3_hiperparametros.py`,
`figuras/rf_hiperparámetros_demo.png`, `salidas/sesion3_hiperparametros/`
(`metricas_sesion3.csv` y `salida_sesion3.txt`).

---

## Modelo de sitios LTE con datos reales (27/28-oct-2026)

Tyrone pidió armar el dataset sobre la zona de estudio nueva y dejar entrenado el modelo, con
un reporte en PDF. El tutor rechazó la etiqueta por fórmula (pesos 2,0 / 1,5 / 1,0 / 0,5 y
umbrales puestos a mano), y también se descartó CRITIC. La etiqueta pasó a ser de **presencia
/ pseudo-ausencia**: 1 = celda con una radiobase LTE real; 0 = celda lejos de toda radiobase.

- **Dataset:** `Dataset/dataset_periurbano_100m.csv`, con 25 069 celdas y 63 columnas (ver
  `Dataset/README.md`).
- **20 simulaciones en 4 tandas**, con validación cruzada espacial por bloques de 2 km y un
  conjunto de evaluación fijo.
  - Tanda 1: validar al azar engaña. Limpiar las pseudo-ausencias (500 m) y ampliar los positivos a su entorno ayuda.
  - Tanda 2: el ensamble de pseudo-ausencias da AUC ≈ 0,81; las demás perillas no mueven el techo.
  - Tanda 3: el contexto urbano da AUC 0,85; la permutación contra un control de ruido deja 21 variables; usar la cobertura como variable es una fuga (AUC 0,985 falso).
  - Tanda 4: RF le gana a Extra Trees y a gradient boosting; más árboles no ayudan; dejando parroquias fuera, el AUC es 0,80.
- **Modelo final** (configuración S16): ensamble de 20 bosques de 300 árboles, hoja de 5,
  positivos a 250 m, pseudo-ausencias a más de 500 m (10 por positivo), 21 variables. Resultado:
  - AUC espacial 0,83 ± 0,02 (5 particiones);
  - 44,5 % de las torres en el 10 % superior de la zona y 67 % en el 20 % superior.
- **15 sitios recomendados:** celdas con déficit 4G de las tres operadoras, a más de 1 km de
  toda torre, ordenadas por probabilidad y separadas 1,5 km.

**Archivos:**
- scripts: `scripts/construir_dataset_periurbano.py`, `modelo_sitios_comun.py`,
  `entrenar_modelo_sitios.py` (tanda1–tanda4), `finalizar_modelo_sitios.py`,
  `mapas_modelo_sitios.py` y `reporte_modelo_sitios.py`;
- salidas en `salidas/modelo_sitios/`: el reporte PDF, `modelo_final.joblib`, los mapas HTML
  y los CSV.
