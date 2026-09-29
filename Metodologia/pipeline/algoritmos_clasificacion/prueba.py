# -*- coding: utf-8 -*-
"""
Requisitos:  pip install scikit-learn pandas numpy
Ejecución:   python ejemplo_random_forest_v2.py
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.inspection import permutation_importance

rng = np.random.default_rng(42)

# ---------------------------------------------------------------------------
# PASO 1. Generar la malla sintética de celdas candidatas
# ---------------------------------------------------------------------------
N = 600

datos = pd.DataFrame({
    # --- Capas que SÍ tienen relación real con la conveniencia del sitio ---
    "senal_actual_dbm": rng.uniform(-125, -70, N).round(1),
    "dist_radiobase_km": rng.uniform(0.2, 8.0, N).round(2),
    "pendiente_grados": rng.uniform(0, 45, N).round(1),
    "poblacion_servida": rng.integers(0, 2000, N),
    "dist_via_km": rng.uniform(0.0, 3.0, N).round(2),

    "altitud_m": rng.uniform(2500, 3200, N).round(0),
    "azimut_grados": rng.uniform(0, 360, N).round(1),

    "control_ruido": rng.normal(0, 1, N).round(3),
})

print("=" * 70)
print("PASO 1: Malla sintética generada (incluye 2 capas señuelo + 1 control)")
print("=" * 70)
print(datos.head().to_string(index=False))

tipos_criterio = {
    "senal_actual_dbm": "costo",
    "dist_radiobase_km": "beneficio",
    "pendiente_grados": "costo",
    "poblacion_servida": "beneficio",
    "dist_via_km": "costo",
}
criterios_reales = list(tipos_criterio.keys())


def normalizar_critic(serie, tipo):
    """Lleva la capa al rango [0, 1] respetando su dirección de conveniencia."""
    minimo, maximo = serie.min(), serie.max()
    if tipo == "beneficio":
        return (serie - minimo) / (maximo - minimo)
    else:  # "costo"
        return (maximo - serie) / (maximo - minimo)


def pesos_critic(df, tipos):
    """Calcula los pesos objetivos de cada capa con el método CRITIC."""
    norm = pd.DataFrame({c: normalizar_critic(df[c], tipos[c]) for c in tipos})
    sigma = norm.std()                       # cuánto discrimina cada capa
    corr = norm.corr()                       # cuánta info comparten entre sí
    conflicto = pd.Series(
        {c: sigma[c] * (1 - corr[c]).sum() for c in tipos}
    )
    pesos = conflicto / conflicto.sum()      # normalizar para que sumen 1
    return pesos.sort_values(ascending=False), norm


pesos, capas_normalizadas = pesos_critic(datos, tipos_criterio)

print("\n" + "=" * 70)
print("PASO 2: Pesos objetivos calculados con el método CRITIC")
print("=" * 70)
for capa, w in pesos.items():
    barra = "█" * int(w * 100)
    print(f"{capa:>20s}  {w:.3f}  {barra}")
print("\n(Compara esto con los pesos 2.0 / 1.5 / 1.0 / 0.5 / 0.5 que se")
print(" usaban antes 'a mano' -- ahora salen de la variabilidad real de")
print(" los datos, no de un criterio arbitrario.)")


puntaje_objetivo = capas_normalizadas.mul(pesos, axis=1).sum(axis=1)

puntaje_objetivo = puntaje_objetivo + rng.normal(0, 0.10, N)
datos["puntaje_objetivo"] = puntaje_objetivo.round(4)

corte = datos["puntaje_objetivo"].quantile(0.60)
datos["adecuada"] = (datos["puntaje_objetivo"] >= corte).astype(int)

print(f"\nCeldas etiquetadas como adecuadas: {datos['adecuada'].sum()} "
      f"({100 * datos['adecuada'].mean():.1f} %)")

# ---------------------------------------------------------------------------
# PASO 3. Separar variables de entrada (X) y etiqueta (y), y dividir
#         en entrenamiento (75 %) y prueba (25 %)
# ---------------------------------------------------------------------------
X = datos.drop(columns=["adecuada", "puntaje_objetivo"])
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
modelo = RandomForestClassifier(
    n_estimators=200,
    max_depth=None,
    random_state=42,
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
# PASO 6. Importancia de variables -- comparando el método sesgado (Gini)
#         contra el recomendado (permutación), y usando "control_ruido"
#         como canario para detectar capas que no aportan nada real
# ---------------------------------------------------------------------------
imp_gini = pd.Series(modelo.feature_importances_, index=X.columns)

resultado_perm = permutation_importance(
    modelo, X_pru, y_pru, n_repeats=30, random_state=42, n_jobs=-1
)
imp_perm = pd.Series(resultado_perm.importances_mean, index=X.columns)
imp_perm_std = pd.Series(resultado_perm.importances_std, index=X.columns)

tabla_importancia = pd.DataFrame({
    "gini": imp_gini,
    "permutacion": imp_perm,
    "permutacion_std": imp_perm_std,
}).sort_values("permutacion", ascending=False)

print("=" * 70)
print("PASO 6: Importancia de cada variable (Gini vs. permutación)")
print("=" * 70)
print(tabla_importancia.to_string(float_format=lambda v: f"{v:.4f}"))

umbral_control = tabla_importancia.loc["control_ruido", "permutacion"]
print(f"\nImportancia del control de ruido puro: {umbral_control:.4f}")
print("Cualquier variable con importancia por permutación cercana o menor")
print("a la del control NO está aportando información real -- es candidata")
print("a eliminarse del modelo, sin importar qué tan 'lógica' parezca:\n")
for capa, fila in tabla_importancia.iterrows():
    if capa == "control_ruido":
        continue
    estado = "[ SIN sustento -> revisar/eliminar ]" if fila["permutacion"] <= umbral_control else "[ aporta información ]"
    print(f"  {capa:>20s}  perm={fila['permutacion']:.4f}  {estado}")

# ---------------------------------------------------------------------------
# PASO 7. Usar el modelo para RECOMENDAR: rankear celdas nuevas
# ---------------------------------------------------------------------------
probabilidad = modelo.predict_proba(X_pru)[:, 1]

ranking = X_pru.copy()
ranking["puntuacion"] = probabilidad.round(3)
ranking = ranking.sort_values("puntuacion", ascending=False)

print("\n" + "=" * 70)
print("PASO 7: Top 10 de celdas recomendadas (mayor puntuación)")
print("=" * 70)
print(ranking.head(10).to_string())

print("\nListo. Flujo corregido: datos -> pesos objetivos (CRITIC) ->")
print("etiqueta -> entrenamiento -> evaluación -> importancia por")
print("permutación (validada contra un control de ruido) -> ranking.")