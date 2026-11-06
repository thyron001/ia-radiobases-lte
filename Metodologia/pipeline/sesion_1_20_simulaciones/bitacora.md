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
