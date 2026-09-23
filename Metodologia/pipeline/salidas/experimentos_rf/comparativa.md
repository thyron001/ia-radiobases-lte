# Comparativa de experimentos - Random Forest

Generado por `ejecutar_variantes.py`. La salida completa de cada corrida
está en el `.txt` del mismo nombre, en esta misma carpeta.

| Variante | Cambio | Entren./Prueba | Exactitud | Real NO: pred no / pred sí | Real SÍ: pred no / pred sí |
|---|---|---|---|---|---|
| rf_00_original | original | 450 / 150 | **0.833** | 75 / 6 | 19 / 50 |
| rf_01_n200 | `N=200` | 150 / 50 | **0.840** | 27 / 3 | 5 / 15 |
| rf_02_n5000 | `N=5000` | 3750 / 1250 | **0.865** | 620 / 74 | 95 / 461 |
| rf_03_semilla7 | `random_state=7` | 450 / 150 | **0.833** | 75 / 6 | 19 / 50 |
| rf_04_arboles5 | `n_estimators=5` | 450 / 150 | **0.833** | 74 / 7 | 18 / 51 |

Las dos últimas columnas son la matriz de confusión: en la penúltima, el
segundo número son las falsas alarmas; en la última, el primer número son
las celdas buenas que el modelo dejó escapar.
