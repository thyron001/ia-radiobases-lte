# Pipeline de la metodología

Flujo de datos del modelo Random Forest para ubicar radiobases LTE en las 11 parroquias periurbanas
de Cuenca (hasta el 20-oct-2026 era solo El Valle).

```
pipeline/
├── datos/              insumos crudos (cobertura, DEM, población, suelo…)
│   └── normalizado/    insumos recortados a las parroquias periurbanas y reproyectados a EPSG:32717
├── scripts/            scripts de Python del pipeline, numerados por etapa
├── salidas/            tablas y modelos generados (se regeneran con los scripts)
├── figuras/            figuras para la memoria
└── qgis/               proyectos .qgz para inspección visual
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
