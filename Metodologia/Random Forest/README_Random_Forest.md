# Random Forest: explicación paso a paso

*Material de estudio — Metodología de la tesis (modelo predictivo para ubicación de radiobases LTE)*

---

## 1. ¿Qué es Random Forest?

Random Forest (bosque aleatorio) es un algoritmo de aprendizaje automático supervisado. "Supervisado" significa que aprende a partir de ejemplos que ya tienen respuesta conocida: le mostramos datos de entrada junto con el resultado correcto, y el algoritmo aprende la relación entre ambos para luego predecir el resultado en casos nuevos.

Su idea central es sencilla: en lugar de construir **un solo** modelo de decisión, construye **muchos árboles de decisión** (decenas o cientos) y combina sus respuestas. De ahí el nombre: un *bosque* formado por árboles.

Sirve para dos tipos de problema:

- **Clasificación**: predecir una categoría. Ejemplo de la tesis: ¿esta celda candidata es *adecuada* o *no adecuada* para una radiobase?
- **Regresión**: predecir un valor numérico. Ejemplo: ¿qué puntuación (0–100) merece esta celda?

---

## 2. La pieza básica: el árbol de decisión

Antes de entender el bosque hay que entender el árbol. Un árbol de decisión es una secuencia de preguntas del tipo "sí/no" sobre las variables de entrada, que va dividiendo los datos hasta llegar a una conclusión. Por ejemplo:

```
¿La pendiente del terreno es < 15°?
├── Sí → ¿La población servida es > 500 hab.?
│         ├── Sí → celda ADECUADA
│         └── No → ¿Nivel de señal actual < -105 dBm?
│                   ├── Sí → celda ADECUADA
│                   └── No → celda NO adecuada
└── No → celda NO adecuada
```

El árbol aprende esas preguntas automáticamente a partir de los datos: en cada paso elige la pregunta que mejor separa los ejemplos "adecuados" de los "no adecuados".

**El problema de un árbol solo:** memoriza demasiado los datos con los que se entrenó (fenómeno llamado *sobreajuste* u *overfitting*). Se vuelve muy bueno con los datos ya vistos, pero se equivoca con datos nuevos — que es justo lo que nos interesa.

---

## 3. Cómo el "bosque" arregla el problema del árbol

Random Forest entrena muchos árboles y los obliga a ser **diferentes entre sí** mediante dos fuentes de aleatoriedad:

1. **Bootstrap (muestreo con reemplazo):** cada árbol se entrena con una muestra aleatoria de los datos, no con todos. Algunos ejemplos se repiten y otros quedan fuera. Así cada árbol "ve" una versión ligeramente distinta del problema.

2. **Selección aleatoria de variables:** en cada pregunta del árbol, no se le permite mirar todas las variables, sino solo un subconjunto aleatorio (por ejemplo, en un nodo puede elegir entre pendiente y población, pero no señal). Esto evita que todos los árboles hagan las mismas preguntas y se parezcan demasiado.

Para predecir, cada árbol da su respuesta y el bosque las combina:

- En **clasificación**: gana la respuesta mayoritaria (votación). Si 87 de 100 árboles dicen "adecuada", la predicción es "adecuada" — y ese 87 % funciona además como *probabilidad* o *puntuación de confianza*.
- En **regresión**: se promedian los valores predichos por todos los árboles.

La intuición: un árbol individual se equivoca de formas distintas que los demás, pero al promediar muchos "expertos imperfectos e independientes", los errores individuales se cancelan y la respuesta colectiva es mucho más estable y confiable. Es el mismo principio por el que el promedio de muchas mediciones es más preciso que una sola medición.

---

## 4. Paso a paso: cómo funciona el algoritmo

**Entrenamiento:**

1. Se parte de una tabla de datos: cada fila es un ejemplo (en la tesis, una celda de la malla) y cada columna una variable de entrada (señal actual, altitud, pendiente, población, distancia a radiobases existentes…), más una columna con la respuesta conocida (etiqueta).
2. Se decide el número de árboles, por ejemplo 100.
3. Para cada árbol: se toma una muestra bootstrap de las filas, y se hace crecer un árbol de decisión donde cada nodo elige la mejor pregunta entre un subconjunto aleatorio de columnas.
4. Los 100 árboles entrenados constituyen el modelo.

**Predicción:**

5. Llega una celda nueva (una fila sin etiqueta).
6. Se le pregunta a cada uno de los 100 árboles.
7. Se combinan las 100 respuestas por votación (clasificación) o promedio (regresión).

**Evaluación:**

8. Antes de entrenar, se reserva una parte de los datos (típicamente 20–30 %) que el modelo nunca ve durante el entrenamiento (*conjunto de prueba*).
9. Se mide qué tan bien predice el modelo sobre ese conjunto reservado. Eso estima su desempeño real con datos nuevos.

---

## 5. Ventaja clave: la importancia de variables

Random Forest reporta, sin costo adicional, **qué variables aportaron más a las decisiones** del bosque (feature importance): cuánto mejoró la separación de los datos cada variable, sumado sobre todos los nodos de todos los árboles.

Para la tesis esto es especialmente valioso: permite responder con evidencia cuál de los criterios (cobertura, topografía, beneficio social) pesa más al determinar si una celda es adecuada, y justificar el diseño del modelo ante los revisores. Es una de las razones por las que Random Forest se considera más *interpretable* que otros modelos de caja negra.

---

## 6. Por qué es una elección razonable para la tesis

- **Funciona bien con pocas decenas o cientos de ejemplos**, sin necesitar los volúmenes masivos de datos que exigen las redes neuronales.
- **Tolera variables en escalas distintas** (dBm, metros, habitantes) sin normalización previa obligatoria.
- **Es resistente al sobreajuste** gracias al promedio de muchos árboles.
- **Captura relaciones no lineales** (p. ej., "la altitud ayuda hasta cierto punto y luego perjudica") que un modelo lineal no puede expresar.
- **Entrega probabilidades**, útiles como puntuación continua para rankear celdas candidatas, no solo un sí/no.
- **Reporta importancia de variables**, lo que da interpretabilidad al análisis.

Limitaciones honestas a tener presentes: predice mal fuera del rango de datos con que se entrenó (no extrapola), y aunque cada árbol es legible, el bosque completo ya no se puede dibujar como un diagrama simple.

---

## 7. Conexión con el ejemplo práctico

El script `ejemplo_random_forest.py` de esta carpeta reproduce en miniatura el flujo de la tesis:

1. Genera una malla sintética de celdas candidatas con variables de cobertura, topografía y población (imitando los datos que vendrán de ARCOTEL y de los rásteres topográficos).
2. Etiqueta cada celda como adecuada / no adecuada según reglas de referencia.
3. Divide en entrenamiento y prueba, entrena un Random Forest y evalúa su desempeño.
4. Muestra la importancia de cada variable.
5. Usa la probabilidad del bosque como puntuación para rankear las 10 celdas más adecuadas.

Ejecutarlo requiere Python con `scikit-learn`, `pandas` y `numpy`:

```
pip install scikit-learn pandas numpy
python ejemplo_random_forest.py
```
