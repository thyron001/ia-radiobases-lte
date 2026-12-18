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
└── sesion_4_sin_distancias/        5-nov: S16 sin dist_area_urbana_m ni dist_centro_cuenca_m (16 variables), evaluado fuera de bloque
```

El dataset de entrada (`Metodologia/Dataset/dataset_periurbano_100m.csv`) lo genera
`00_preparacion/scripts/construir_dataset_periurbano.py` y lo comparten todas las sesiones.

Las simulaciones S01-S20 **no se vuelven a correr**: desde la sesión 2 todo parte del modelo S16.

| Sesión | Contiene | HTML que explica el modelo |
|---|---|---|
| 1 | scripts de las 20 simulaciones, modelo y mapas de cada una, reporte | no tiene |
| 2 | modelo final S16, sitios recomendados, mapa final | no tiene |
| 3 | modelo fuera de bloque, prueba de torres ocultas, reporte | `salidas/explicacion_modelo_fuera_de_bloque.html` |
| 4 | mismo flujo de la sesión 3 con 16 variables: modelo, torres ocultas, reporte, mapa y sitios | `salidas/explicacion_modelo_sin_distancias.html` (se regenera con `scripts/explicacion_entrenamiento_html.py`) |

Las sesiones 3 y 4 conservan el reporte PDF ya generado; el script del reporte necesita las simulaciones de la sesión 1.

## Sitios recomendados por parroquia y operadora (sesiones 2 a 5)

El mapa de probabilidad es uno solo; la recomendación se hace por parroquia y por operadora
(`comun/recomendacion_operadora.py`):

1. Se toman las celdas de cada parroquia.
2. Para Claro, Movistar y CNT por separado, una celda pasa el filtro si tiene déficit 4G de esa operadora
   en al menos la mitad de la celda y está a más de 1 km de toda radiobase de esa misma operadora, también
   de las que están en otra parroquia.
3. Solo pasan las celdas en el 20 % más probable de la zona (percentil 80 de la probabilidad de la sesión).
4. Se eligen de mayor a menor probabilidad, separadas al menos 1,5 km de los otros sitios de la misma
   operadora en toda la zona. No hay número fijo de sitios.
5. Un sitio se comparte solo si las ubicaciones de distintas operadoras caen en la misma celda.

Cada sesión escribe en `salidas/`: `sitios_recomendados_<op>.csv` (con `rango_parroquia`,
`parroquias_cercanas` —otras parroquias a menos de 1,5 km, que la simulación de cobertura debe contar— y
`compartido_con`), `sitios_por_parroquia.csv`, `sitios_compartidos.csv` y `filtro_parametros.json`.

| Sesión | Umbral p80 | Claro | Movistar | CNT | Total | Celdas compartidas |
|---|---|---|---|---|---|---|
| 2 | 0,061 | 37 | 27 | 40 | 104 | 19 |
| 3 | 0,392 | 32 | 18 | 27 | 77 | 5 |
| 4 | 0,394 | 37 | 25 | 37 | 99 | 17 |
| 5 | 0,446 | 29 | 15 | 25 | 69 | 9 |

Los reportes PDF y los HTML explicativos de las sesiones siguen describiendo el filtro anterior de 15 sitios.

Para rehacer solo las recomendaciones y el mapa final, sin volver a entrenar (desde la carpeta `scripts/`
de la sesión; los mapas se importan de la sesión 1):

```powershell
$env:PYTHONPATH = "..\..\sesion_1_20_simulaciones\scripts"; $env:PYTHONIOENCODING = "utf-8"
..\..\.venv\Scripts\python.exe finalizar_modelo_sitios.py --solo-recomendar
```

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
