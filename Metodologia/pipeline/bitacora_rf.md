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
