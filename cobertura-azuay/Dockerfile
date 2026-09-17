# ==========================================================================================
#  Cobertura Móvil del Azuay — Dockerfile multi-stage (autocontenido para Dokploy)
# ==========================================================================================
#  Etapa 1 (builder): compila tippecanoe, instala las librerías geoespaciales y ejecuta TODO
#    el preprocesamiento: normaliza los shapefiles a bandas, descarga los límites parroquiales
#    (GADM), calcula el ranking y genera las teselas vectoriales (PMTiles).
#  Etapa 2 (runtime): imagen liviana que SOLO sirve la app (Flask + Gunicorn) con los
#    artefactos ya generados. No lleva geopandas ni tippecanoe.
#
#  Para desplegar en Dokploy: apuntar al repositorio (que incluye data/raw/ con los shapefiles)
#  y construir con este Dockerfile. No hace falta ningún paso manual previo.
#  Requisito del build: acceso a internet (descarga tippecanoe y los límites GADM).
# ==========================================================================================

# ------------------------------------------------------------------------------------------
# Etapa 1 — Builder: preprocesamiento + generación de teselas (todo en Python)
# ------------------------------------------------------------------------------------------
FROM python:3.11-slim AS builder

# ca-certificates para la descarga HTTPS de los límites GADM.
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Librerías de preprocesamiento (geopandas, shapely, tiler de PMTiles, etc.).
# Todas instalan por wheels (GEOS/GDAL/PROJ incluidos); no hace falta compilar nada.
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

# Código de preprocesamiento + shapefiles crudos.
COPY preprocess.py make_tiles.py ./
COPY data/raw ./data/raw

# Ejecutar el pipeline completo: genera data/processed/* (GeoJSON, JSON y PMTiles).
RUN python preprocess.py && python make_tiles.py

# ------------------------------------------------------------------------------------------
# Etapa 2 — Runtime: app liviana
# ------------------------------------------------------------------------------------------
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código de la app + artefactos generados en la etapa builder.
COPY app.py .
COPY templates ./templates
COPY static ./static
COPY --from=builder /build/data/processed ./data/processed

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "120", "app:app"]
