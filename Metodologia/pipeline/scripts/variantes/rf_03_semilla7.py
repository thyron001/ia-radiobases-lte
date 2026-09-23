# VARIANTE: rf_03_semilla7
# Cambios respecto del original: {'random_state': 7}
# Generado por generar_variantes.py - no editar a mano.
# -*- coding: utf-8 -*-
"""
Ejemplo didáctico de Random Forest aplicado al problema de la tesis:
puntuar celdas candidatas de una malla y recomendar ubicaciones
adecuadas para nuevas radiobases LTE.

Los datos son SINTÉTICOS (generados aleatoriamente) pero imitan las
variables reales del proyecto: nivel de señal actual, topografía y
población. Sirve solo para entender el flujo del algoritmo.

Requisitos:  pip install scikit-learn pandas numpy
Ejecución:   python ejemplo_random_forest.py
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# --- guardado automático de la salida (añadido por generar_variantes.py) ---
import sys as _sys
from pathlib import Path as _Path

# La consola de Windows usa cp1252 y no sabe escribir las barras "█" del
# PASO 6; sin esto, el script muere con UnicodeEncodeError.
try:
    _sys.__stdout__.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

_salida = _Path(__file__).resolve().parents[2] / "salidas" / "experimentos_rf"
_salida.mkdir(parents=True, exist_ok=True)
_archivo = open(_salida / (_Path(__file__).stem + ".txt"), "w", encoding="utf-8")


class _Tee:
    """Escribe a la consola y al archivo al mismo tiempo."""

    def write(self, texto):
        _sys.__stdout__.write(texto)
        _archivo.write(texto)
        _archivo.flush()

    def flush(self):
        _sys.__stdout__.flush()
        _archivo.flush()


_sys.stdout = _Tee()
# --- fin del bloque de guardado ---

# Semilla fija para que el ejemplo sea reproducible (siempre da lo mismo)
rng = np.random.default_rng(42)

# ---------------------------------------------------------------------------
# PASO 1. Generar la malla sintética de celdas candidatas
# ---------------------------------------------------------------------------
# Cada fila = una celda de la malla. Cada columna = una variable de entrada.
N = 600  # número de celdas candidatas

datos = pd.DataFrame({
    # --- Criterio de cobertura ---
    # Nivel de señal actual medido en la celda (dBm). Más negativo = peor señal.
    "senal_actual_dbm": rng.uniform(-125, -70, N).round(1),
    # Distancia a la radiobase existente más cercana (km)
    "dist_radiobase_km": rng.uniform(0.2, 8.0, N).round(2),

    # --- Criterio de topografía ---
    # Altitud de la celda (msnm), rango típico de la parroquia El Valle
    "altitud_m": rng.uniform(2500, 3200, N).round(0),
    # Pendiente media del terreno (grados). Pendientes altas dificultan la obra.
    "pendiente_grados": rng.uniform(0, 45, N).round(1),

    # --- Criterio de beneficio social ---
    # Población dentro del área de servicio estimada de la celda (habitantes)
    "poblacion_servida": rng.integers(0, 2000, N),
    # Distancia a la vía de acceso más cercana (km). Afecta viabilidad.
    "dist_via_km": rng.uniform(0.0, 3.0, N).round(2),
})

# ---------------------------------------------------------------------------
# PASO 2. Etiquetar las celdas (respuesta conocida para el aprendizaje)
# ---------------------------------------------------------------------------
# En la tesis, la etiqueta saldrá de criterios definidos con datos reales.
# Aquí usamos una regla de referencia: una celda es ADECUADA (1) si tiene
# mala señal actual (hay déficit que cubrir), terreno viable y población
# que se beneficie. Se agrega un poco de ruido para que sea realista.
puntaje_oculto = (
      2.0 * (datos["senal_actual_dbm"] < -105)          # hay déficit de cobertura
    + 1.5 * (datos["poblacion_servida"] > 600)          # beneficio social alto
    + 1.0 * (datos["pendiente_grados"] < 20)            # terreno construible
    + 0.5 * (datos["dist_via_km"] < 1.5)                # acceso razonable
    + 0.5 * (datos["dist_radiobase_km"] > 2.0)          # no redundante
    + rng.normal(0, 0.6, N)                             # ruido (mundo real)
)
datos["adecuada"] = (puntaje_oculto >= 3.0).astype(int)

print("=" * 70)
print("PASO 1-2: Malla sintética generada")
print("=" * 70)
print(f"Celdas candidatas: {N}")
print(f"Celdas etiquetadas como adecuadas: {datos['adecuada'].sum()} "
      f"({100 * datos['adecuada'].mean():.1f} %)")
print("\nPrimeras 5 filas:")
print(datos.head().to_string(index=False))

# ---------------------------------------------------------------------------
# PASO 3. Separar variables de entrada (X) y etiqueta (y),
#         y dividir en entrenamiento (75 %) y prueba (25 %)
# ---------------------------------------------------------------------------
# El conjunto de prueba NUNCA se usa para entrenar: simula "datos nuevos"
# y permite evaluar el desempeño real del modelo.
X = datos.drop(columns="adecuada")
y = datos["adecuada"]

X_ent, X_pru, y_ent, y_pru = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)
print("\n" + "=" * 70)
print("PASO 3: División de datos")
print("=" * 70)
print(f"Entrenamiento: {len(X_ent)} celdas | Prueba: {len(X_pru)} celdas")

# ---------------------------------------------------------------------------
# PASO 4. Entrenar el Random Forest
# ---------------------------------------------------------------------------
# n_estimators = número de árboles del bosque.
# Cada árbol se entrena con una muestra bootstrap y subconjuntos
# aleatorios de variables; la predicción final es la votación de todos.
modelo = RandomForestClassifier(
    n_estimators=200,   # 200 árboles
    max_depth=None,     # los árboles crecen hasta separar bien los datos
    random_state=7,
)
modelo.fit(X_ent, y_ent)
print("\n" + "=" * 70)
print("PASO 4: Modelo entrenado")
print("=" * 70)
print(f"Bosque con {modelo.n_estimators} árboles de decisión.")

# ---------------------------------------------------------------------------
# PASO 5. Evaluar con el conjunto de prueba
# ---------------------------------------------------------------------------
y_pred = modelo.predict(X_pru)

print("\n" + "=" * 70)
print("PASO 5: Evaluación sobre celdas que el modelo nunca vio")
print("=" * 70)
print(f"Exactitud (accuracy): {accuracy_score(y_pru, y_pred):.3f}")
print("\nMatriz de confusión (filas = real, columnas = predicho):")
print(pd.DataFrame(
    confusion_matrix(y_pru, y_pred),
    index=["Real: no adecuada", "Real: adecuada"],
    columns=["Pred: no adecuada", "Pred: adecuada"],
).to_string())
print("\nReporte por clase:")
print(classification_report(y_pru, y_pred,
                            target_names=["No adecuada", "Adecuada"]))

# ---------------------------------------------------------------------------
# PASO 6. Importancia de variables: ¿qué pesó más en la decisión?
# ---------------------------------------------------------------------------
importancias = pd.Series(modelo.feature_importances_, index=X.columns)
importancias = importancias.sort_values(ascending=False)

print("=" * 70)
print("PASO 6: Importancia de cada variable")
print("=" * 70)
for variable, imp in importancias.items():
    barra = "█" * int(imp * 100)
    print(f"{variable:>20s}  {imp:.3f}  {barra}")

# ---------------------------------------------------------------------------
# PASO 7. Usar el modelo para RECOMENDAR: rankear celdas nuevas
# ---------------------------------------------------------------------------
# predict_proba devuelve la fracción de árboles que votó "adecuada".
# Esa probabilidad sirve como PUNTUACIÓN continua (0 a 1) para ordenar
# las celdas candidatas de mejor a peor — el corazón del recomendador.
probabilidad = modelo.predict_proba(X_pru)[:, 1]

ranking = X_pru.copy()
ranking["puntuacion"] = probabilidad.round(3)
ranking = ranking.sort_values("puntuacion", ascending=False)

print("=" * 70)
print("PASO 7: Top 10 de celdas recomendadas (mayor puntuación)")
print("=" * 70)
print(ranking.head(10).to_string())

print("\nListo. Este es, en miniatura, el flujo del modelo de la tesis:")
print("datos por celda -> entrenamiento -> evaluación -> puntuación -> ranking.")
