"""Topografía e hidrografía de las 11 parroquias periurbanas de Cuenca.

Repite para las 11 parroquias lo que se hizo para El Valle en "Topografia El Valle/" (DEM,
curvas de nivel e hidrografía OSM). La zona de trabajo es la unión de las 11 parroquias + 1.5 km,
el mismo margen que el DEM de El Valle.

Fuentes:
  límites   Puntos de Interes/fuentes/limites/limites_parroquias.gpkg (relaciones OSM, EPSG:32717)
  DEM       Copernicus GLO-30 (30 m), bucket público de AWS ``copernicus-dem-30m``. Se leen solo
            las ventanas necesarias de las teselas COG, sin bajarlas enteras.
  agua      OSM vía Overpass (osmnx): ``waterway`` = river/stream/canal/ditch/drain (líneas) y
            ``natural=water`` (lagunas, polígonos). El crudo queda en fuentes/.

Salidas (Metodologia/Topografia Periurbana/):
  dem_periurbanas_utm17s_30m.tif         DEM recortado a la zona, EPSG:32717, nodata -9999
  curvas_nivel_periurbanas.gpkg          capas ``curvas_10m`` y ``curvas_25m`` (columna elev)
  hidrografia_periurbanas.gpkg           capas ``lineas`` y ``poligonos`` (osm_id, tipo, nombre,
                                         intermit, parroquia), cortadas por parroquia
  limites_parroquias.gpkg                copia de los límites usados
  resumen_parroquias.csv                 elevación y agua por parroquia
  mapa_topografico_periurbanas.png       relieve sombreado con límites y ríos
  fuentes/osm_hidrografia_crudo.gpkg     respuesta de Overpass (se reutiliza; --descargar la repite)

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\extraer_topografia_periurbanas.py
"""
import json
import math
import sys
from datetime import date
from pathlib import Path

import contourpy
import geopandas as gpd
import matplotlib
import numpy as np
import osmnx as ox
import pandas as pd
import rasterio
from rasterio.mask import mask
from rasterio.merge import merge
from rasterio.warp import Resampling, calculate_default_transform, reproject
from shapely.geometry import LineString

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

METODOLOGIA = Path(__file__).resolve().parents[2]
LIMITES = METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
SALIDA = METODOLOGIA / "Topografia Periurbana"
CRS = 32717
MARGEN_M = 1500
NODATA = -9999.0
COPERNICUS = ("/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/"
              "Copernicus_DSM_COG_10_{lat}_00_{lon}_00_DEM/Copernicus_DSM_COG_10_{lat}_00_{lon}_00_DEM.tif")
OVERPASS = ["https://overpass-api.de/api", "https://maps.mail.ru/osm/tools/overpass/api",
            "https://overpass.private.coffee/api"]
TAGS_AGUA = {"waterway": ["river", "stream", "canal", "ditch", "drain"], "natural": "water"}


# ---------------------------------------------------------------------------
# DEM
# ---------------------------------------------------------------------------
def teselas(bounds_4326):
    """Nombres de las teselas de 1°×1° de Copernicus que tocan el recuadro (lon/lat)."""
    oeste, sur, este, norte = bounds_4326
    for lat in range(math.floor(sur), math.floor(norte) + 1):
        for lon in range(math.floor(oeste), math.floor(este) + 1):
            yield COPERNICUS.format(lat=f"{'S' if lat < 0 else 'N'}{abs(lat):02d}",
                                    lon=f"{'W' if lon < 0 else 'E'}{abs(lon):03d}")


def dem(zona):
    zona_4326 = gpd.GeoSeries([zona], crs=CRS).to_crs(4326)
    b = zona_4326.total_bounds + np.array([-0.01, -0.01, 0.01, 0.01])
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES"):
        fuentes = [rasterio.open(u) for u in teselas(b)]
        mosaico, transform = merge(fuentes, bounds=tuple(b))
        crs_origen = fuentes[0].crs
        print(f"  DEM: {len(fuentes)} teselas Copernicus")
        for f in fuentes:
            f.close()

    # A UTM 17S con celdas de 30 m (bilineal, como el de El Valle).
    alto, ancho = mosaico.shape[1:]
    dst_t, dst_w, dst_h = calculate_default_transform(crs_origen, f"EPSG:{CRS}", ancho, alto,
                                                       *rasterio.transform.array_bounds(alto, ancho, transform),
                                                       resolution=30)
    utm = np.full((dst_h, dst_w), NODATA, dtype="float32")
    reproject(mosaico[0], utm, src_transform=transform, src_crs=crs_origen, dst_transform=dst_t,
              dst_crs=f"EPSG:{CRS}", resampling=Resampling.bilinear, dst_nodata=NODATA)

    perfil = {"driver": "GTiff", "dtype": "float32", "nodata": NODATA, "width": dst_w, "height": dst_h,
              "count": 1, "crs": f"EPSG:{CRS}", "transform": dst_t, "compress": "deflate", "tiled": True}
    ruta = SALIDA / "dem_periurbanas_utm17s_30m.tif"
    with rasterio.MemoryFile() as mem:
        with mem.open(**perfil) as tmp:
            tmp.write(utm, 1)
            recorte, t = mask(tmp, [zona], crop=True, nodata=NODATA)
    perfil.update(width=recorte.shape[2], height=recorte.shape[1], transform=t)
    with rasterio.open(ruta, "w", **perfil) as dst:
        dst.write(recorte)
    return ruta


# ---------------------------------------------------------------------------
# Curvas de nivel
# ---------------------------------------------------------------------------
def curvas(ruta_dem, zona, intervalo):
    with rasterio.open(ruta_dem) as src:
        z = src.read(1, masked=True).filled(np.nan)
        t = src.transform
    niveles = np.arange(math.ceil(np.nanmin(z) / intervalo) * intervalo, np.nanmax(z) + 1, intervalo)
    gen = contourpy.contour_generator(z=z, line_type=contourpy.LineType.Separate)
    filas = []
    for nivel in niveles:
        for linea in gen.lines(nivel):
            if len(linea) < 2:
                continue
            col, fila = linea[:, 0] + 0.5, linea[:, 1] + 0.5    # índices de celda → centro de celda
            x, y = t * (col, fila)
            filas.append({"elev": float(nivel), "geometry": LineString(np.column_stack([x, y]))})
    g = gpd.GeoDataFrame(filas, geometry="geometry", crs=CRS)
    return gpd.clip(g, zona)


# ---------------------------------------------------------------------------
# Hidrografía (OSM)
# ---------------------------------------------------------------------------
def agua_crudo(zona, descargar):
    ruta = SALIDA / "fuentes" / "osm_hidrografia_crudo.gpkg"
    if ruta.exists() and not descargar:
        return gpd.read_file(ruta)
    ox.settings.use_cache = False
    ox.settings.requests_timeout = 300
    # Polígono simplificado (~100 m): basta para la consulta y evita el error 413 de los espejos.
    consulta = gpd.GeoSeries([zona.buffer(200).simplify(100)], crs=CRS).to_crs(4326).iloc[0]
    gdf = None
    for url in OVERPASS:
        ox.settings.overpass_url = url
        try:
            gdf = ox.features_from_polygon(consulta, TAGS_AGUA).reset_index()
            break
        except Exception as e:  # noqa: BLE001 (errores de red y de osmnx)
            print(f"    {url}: {type(e).__name__}: {e}"[:200] + ", se prueba otro servidor")
    if gdf is None:
        sys.exit("Ningún servidor Overpass respondió")
    gdf["overpass_url"] = ox.settings.overpass_url
    gdf["fecha_descarga"] = date.today().isoformat()
    gdf["element"] = gdf["element"].astype(str)
    for c in gdf.columns:
        if c != "geometry" and gdf[c].map(lambda v: isinstance(v, (list, dict))).any():
            gdf[c] = gdf[c].map(lambda v: json.dumps(v) if isinstance(v, (list, dict)) else v)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(ruta, driver="GPKG")
    return gpd.read_file(ruta)


def hidrografia(crudo, zona, parroquias):
    """Mismo esquema que la de El Valle: osm_id, tipo, nombre, intermit (+ parroquia)."""
    crudo = crudo.to_crs(CRS)
    col = lambda c: crudo[c] if c in crudo.columns else pd.Series(None, index=crudo.index)  # noqa: E731
    g = gpd.GeoDataFrame({
        "osm_id": crudo["id"], "tipo": col("waterway").fillna(col("water")).fillna(col("natural")),
        "nombre": col("name"), "intermit": col("intermittent"), "geometry": crudo.geometry,
    }, crs=CRS)
    lineas = g[g.geom_type.isin(["LineString", "MultiLineString"]) & col("waterway").notna()]
    poligonos = g[g.geom_type.isin(["Polygon", "MultiPolygon"]) & (col("natural") == "water")]

    zona_par = gpd.GeoDataFrame({"parroquia": ["fuera (margen 1.5 km)"]},
                                geometry=[zona.difference(parroquias.union_all())], crs=CRS)
    cortes = pd.concat([parroquias[["parroquia", "geometry"]], zona_par], ignore_index=True)
    salida = {}
    for nombre, capa in (("lineas", lineas), ("poligonos", poligonos)):
        capa = gpd.overlay(gpd.clip(capa, zona), cortes, how="intersection", keep_geom_type=True)
        salida[nombre] = capa
    return salida


# ---------------------------------------------------------------------------
def mapa(ruta_dem, parroquias, lineas, poligonos, ruta_png):
    with rasterio.open(ruta_dem) as src:
        z = src.read(1, masked=True)
        b = src.bounds
    dy, dx = np.gradient(z.filled(np.nan), 30)
    pendiente = np.pi / 2 - np.arctan(np.hypot(dx, dy))
    aspecto = np.arctan2(-dx, dy)
    az, alt = np.radians(315), np.radians(45)
    sombra = np.sin(alt) * np.sin(pendiente) + np.cos(alt) * np.cos(pendiente) * np.cos(az - aspecto)
    ext = (b.left, b.right, b.bottom, b.top)
    fig, ax = plt.subplots(figsize=(12, 10), dpi=150)
    ax.imshow(sombra, cmap="gray", extent=ext)
    im = ax.imshow(z, cmap="terrain", alpha=0.55, extent=ext)
    fig.colorbar(im, ax=ax, shrink=0.6, label="Elevación (m s.n.m.)")
    poligonos.plot(ax=ax, color="#3a7bd5", linewidth=0)
    lineas.plot(ax=ax, color="#3a7bd5", linewidth=0.4)
    parroquias.boundary.plot(ax=ax, color="black", linewidth=0.8)
    for _, p in parroquias.iterrows():
        c = p.geometry.representative_point()
        ax.annotate(p.parroquia, (c.x, c.y), ha="center", fontsize=8, weight="bold")
    ax.set_title("Topografía e hidrografía — parroquias periurbanas de Cuenca (Copernicus GLO-30, OSM)")
    ax.set_xlabel("Este (m, UTM 17S)")
    ax.set_ylabel("Norte (m, UTM 17S)")
    fig.tight_layout()
    fig.savefig(ruta_png)
    plt.close(fig)


def resumen(ruta_dem, parroquias, lineas, poligonos):
    filas = []
    with rasterio.open(ruta_dem) as src:
        for _, p in parroquias.iterrows():
            z, _ = mask(src, [p.geometry], crop=True, nodata=NODATA)
            z = z[z != NODATA]
            l = lineas[lineas.parroquia == p.parroquia]
            w = poligonos[poligonos.parroquia == p.parroquia]
            filas.append({
                "parroquia": p.parroquia, "area_km2": round(p.geometry.area / 1e6, 2),
                "elev_min_m": round(float(z.min())), "elev_media_m": round(float(z.mean())),
                "elev_max_m": round(float(z.max())),
                "cauces_km": round(l.length.sum() / 1e3, 1),
                "rios_km": round(l[l.tipo == "river"].length.sum() / 1e3, 1),
                "cuerpos_agua_n": len(w), "cuerpos_agua_km2": round(w.area.sum() / 1e6, 3),
            })
    return pd.DataFrame(filas)


def main():
    descargar = "--descargar" in sys.argv
    SALIDA.mkdir(exist_ok=True)
    parroquias = gpd.read_file(LIMITES).to_crs(CRS)
    zona = parroquias.union_all().buffer(MARGEN_M)
    parroquias.to_file(SALIDA / "limites_parroquias.gpkg", driver="GPKG")

    print("DEM…")
    ruta_dem = dem(zona)
    print("Curvas de nivel…")
    ruta_curvas = SALIDA / "curvas_nivel_periurbanas.gpkg"
    ruta_curvas.unlink(missing_ok=True)
    for intervalo in (10, 25):
        c = curvas(ruta_dem, zona, intervalo)
        c.to_file(ruta_curvas, layer=f"curvas_{intervalo}m", driver="GPKG")
        print(f"  {intervalo} m: {len(c)} líneas")

    print("Hidrografía OSM…")
    h = hidrografia(agua_crudo(zona, descargar), zona, parroquias)
    ruta_h = SALIDA / "hidrografia_periurbanas.gpkg"
    ruta_h.unlink(missing_ok=True)
    for nombre, capa in h.items():
        capa.to_file(ruta_h, layer=nombre, driver="GPKG")
        print(f"  {nombre}: {len(capa)}")

    r = resumen(ruta_dem, parroquias, h["lineas"], h["poligonos"])
    r.to_csv(SALIDA / "resumen_parroquias.csv", index=False, encoding="utf-8-sig")
    print(r.to_string(index=False))
    mapa(ruta_dem, parroquias, h["lineas"], h["poligonos"], SALIDA / "mapa_topografico_periurbanas.png")
    print(f"\nGuardado en {SALIDA.relative_to(METODOLOGIA)}/")


if __name__ == "__main__":
    main()
