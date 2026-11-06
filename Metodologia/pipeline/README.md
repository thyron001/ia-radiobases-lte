# Pipeline de la metodología

Flujo de datos y modelo Random Forest para ubicar radiobases LTE en las 11 parroquias periurbanas
de Cuenca. La carpeta está organizada **por sesiones de trabajo**; cada sesión tiene sus `scripts/` y
sus `salidas/`, y las rutas de los scripts ya apuntan a su propia carpeta.

```
pipeline/
├── 00_preparacion/                 pasos previos comunes (no son una sesión del modelo)
│   ├── scripts/                    PoI, población, topografía, radiobases, cobertura 4G, zona de estudio, dataset
│   ├── datos/                      radiobases y cobertura 4G normalizadas (EPSG:32717)
│   └── salidas/                    mapa de radiobases
├── sesion_1_20_simulaciones/       27-oct: las 20 simulaciones (S01-S20), selección de S16, informe en PDF
├── sesion_2_modelo_final_S16/      solo el modelo final (S16 de la sesión 1)
├── sesion_3_fuera_de_bloque/       30-oct: S16 evaluado fuera de bloque (2 km + 500 m), 1 pseudo-ausencia por positivo
└── sesion_4_sin_distancias/        5-nov: S16 sin dist_area_urbana_m ni dist_centro_cuenca_m (16 variables)
```

El dataset de entrada (`Metodologia/Dataset/dataset_periurbano_100m.csv`) lo genera
`00_preparacion/scripts/construir_dataset_periurbano.py` y lo comparten todas las sesiones.

Las simulaciones S01-S20 **no se vuelven a correr**: desde la sesión 2 todo parte del modelo S16.

| Sesión | Contiene | Reproducible con |
|---|---|---|
| 1 | scripts de las 20 simulaciones, modelo y mapas de cada una, reporte | todos sus scripts |
| 2 | modelo final, sitios recomendados, S16 | `modelo_sitios_comun.py`, `finalizar_modelo_sitios.py` (necesitan las simulaciones de la sesión 1 para los mapas) |
| 3 | modelo final fuera de bloque, prueba de torres ocultas, reporte y applet | los scripts de la carpeta; el reporte lee simulaciones de la sesión 1 |
| 4 | S13-S20 rehechas sin distancias, selección (16 variables), estabilidad, torres ocultas, reporte y applet | `reentrenar_sin_distancias.py` ejecuta el flujo completo |

## Entorno de Python

Python 3.11. El entorno virtual está en `pipeline/.venv` (ignorado por git).

Recrearlo desde cero (desde `Metodologia/pipeline`):

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Comprobación (debe imprimir las versiones sin errores de importación):

```powershell
python -c "import geopandas, rasterio, sklearn; print(geopandas.__version__, rasterio.__version__, sklearn.__version__)"
```

`requirements.txt` fija las versiones exactas (`pip freeze`) para que los resultados
sean reproducibles.
