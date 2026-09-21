# Cobertura Móvil del Azuay 🛰️

App web interactiva que muestra la cobertura de **Claro (CONECEL)** y **Movistar (OTECEL)**
en **2G / 3G / 4G** sobre la provincia del **Azuay**, a partir de los shapefiles oficiales de
cobertura (Semestre I 2025).

Pensada para desplegarse en **Dokploy** (Docker + Gunicorn).

## Qué hace

- **Mapa interactivo** con capas por operador y tecnología (encender/apagar, opacidad).
- **Geolocalización + "¿Qué operador me conviene aquí?"**: clic o GPS y la app dice qué
  operador/tecnología tiene mejor señal en ese punto.
- **Mejor red disponible / zonas sin cobertura**: combina ambos operadores.
- **Comparador swipe**: Claro vs Movistar lado a lado.
- **Ranking por parroquia**: % de cobertura por parroquia (tabla + choropleth).
- **/archivos**: explicación didáctica de los datos + explorador de filas y columnas.
- **/roadmap**: diagrama metodológico del trabajo de titulación, con una explicación por bloque.
- **/cronograma**: el mismo roadmap con fechas. Plan día a día del 21 de septiembre al 6 de
  noviembre de 2026: actividades por día con horas, entregable y criterio de "hecho", ventana de
  fechas por bloque del diagrama, hitos, riesgos con plan B y lista de tareas sacrificables.

## Arquitectura (por qué es rápida)

La geometría pesada se pre-procesa **una sola vez** a **teselas vectoriales PMTiles** (un único
archivo estático). El navegador solo descarga las teselas visibles → carga instantánea. El backend
Flask es liviano: sirve páginas, el PMTiles (con *range requests*) y una pequeña API. **No hace falta
ninguna base de datos** (ni Elasticsearch ni PostGIS).

```
cobertura-azuay/
├── app.py                # Backend Flask (liviano)
├── preprocess.py         # Pre-proceso: shapefiles -> GeoJSON + ranking + meta  (dev)
├── make_tiles.py         # GeoJSON -> PMTiles (Python puro, sin tippecanoe)     (dev)
├── requirements.txt      # Dependencias de runtime (flask, gunicorn, shapely)
├── requirements-dev.txt  # Dependencias de pre-proceso (geopandas, ...)
├── Dockerfile
├── data/
│   ├── raw/              # Shapefiles crudos (no versionados; reproducibles)
│   └── processed/        # Artefactos que usa la app (PMTiles, GeoJSON, JSON)
├── static/
│   ├── css/, js/
│   └── data/cronograma.json   # Plan del cronograma (generado, versionado)
├── tools/
│   ├── construir_diagrama.py  # TikZ -> SVG del roadmap
│   ├── cronograma_datos.py    # FUENTE del cronograma: se edita aquí
│   └── gen_cronograma.py      # Valida y genera static/data/cronograma.json
└── templates/ (index, archivos, roadmap, cronograma, base)
```

## Desplegar en Dokploy (recomendado)

El `Dockerfile` es **autocontenido**: construye TODO durante el build (compila tippecanoe,
normaliza los shapefiles, descarga las parroquias y genera las teselas). No hace falta
ningún paso manual previo.

1. Sube este directorio a un repositorio Git. **Incluye `data/raw/`** (los shapefiles); el
   build los necesita. Lo demás (`data/processed/`, GADM) se regenera en el build.
2. En Dokploy crea una aplicación de tipo **Dockerfile** apuntando al repo.
3. Puerto interno: **5000**. Dokploy gestiona el dominio y el HTTPS.
4. El build requiere acceso a internet (descarga tippecanoe y los límites GADM). Tarda unos
   minutos la primera vez.

## Regenerar los datos en local (opcional, para desarrollo)

Solo requiere Python con `requirements-dev.txt` (las teselas se generan en Python puro, sin
tippecanoe ni Docker).

```bash
pip install -r requirements-dev.txt
python preprocess.py    # normaliza + descarga parroquias (GADM) + genera GeoJSON/JSON
python make_tiles.py    # genera las teselas vectoriales (cobertura.pmtiles)
```

Esto deja en `data/processed/`: `cobertura.pmtiles`, `cobertura.geojson`,
`parroquias_azuay.geojson`, `mejor_tecnologia.geojson`, `ranking_parroquias.json`, `meta.json`.

## Ejecutar la app en local

```bash
pip install -r requirements.txt
python app.py          # http://localhost:5000   (o: gunicorn app:app)
```
(Necesita `data/processed/` generado — ver arriba.)

> Los límites parroquiales provienen de **GADM v4.1** (nivel 3, Ecuador). Los datos de cobertura
> son de Claro y Movistar; **CNT no está incluido**.

## Editar el cronograma

El plan día a día vive en `tools/cronograma_datos.py` (semanas, días, actividades, riesgos,
hitos). Tras editarlo:

```bash
python tools/gen_cronograma.py
```

El generador valida antes de escribir: que no falte ningún día laborable entre el inicio y el
fin, que las actividades de cada día sumen las horas del presupuesto diario, y que todos los
bloques citados existan de verdad en `templates/roadmap/_etapa*.html`. Si algo falla, no
escribe nada y dice qué corregir.
