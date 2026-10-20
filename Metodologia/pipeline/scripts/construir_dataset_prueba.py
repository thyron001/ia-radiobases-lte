"""Dataset de prueba con datos reales: malla de 100 m sobre El Valle (actividades 2.3 y 2.4).

PENDIENTE (20-oct-2026): el trabajo pasó a las 11 parroquias periurbanas y se borraron los
insumos de El Valle que se listan abajo. Este script ya no corre tal como está. Hay que
adaptarlo a Topografia Periurbana/, a radiobases_lte_periurbanas.gpkg, a
cobertura4g_periurbanas.gpkg y a Poblacion Periurbana/consolidado/. La versión de El Valle
sigue en git (commit a345d6b y anteriores).

Cada fila es una celda de 100 × 100 m cuyo centro cae dentro de la parroquia. Las
columnas salen solo de los archivos que ya están en Metodologia/:

  cobertura   pipeline/datos/normalizado/cobertura4g_el_valle.gpkg  (normalizar_cobertura_4g.py)
  radiobases  pipeline/datos/normalizado/radiobases_lte_el_valle.gpkg (extraer_radiobases_lte.py)
  población   pipeline/datos/normalizado/poblacion_comunidades_pdot.csv (Tabla 4-51 del PDOT)
  topografía  Topografia El Valle/dem_el_valle_utm17s_30m.tif
  hidrografía Topografia El Valle/hidrografia_*_utm17s.shp
  límite      Topografia El Valle/limite_el_valle_osm_utm17s.shp

Las operadoras van en formato ancho: un bloque de columnas por operadora
(``*_claro``, ``*_movistar``, ``*_cnt``) más columnas que las combinan (``*_todas``).
La etiqueta queda vacía a propósito: la regla de etiquetado todavía no se fija.

Salidas (Metodologia/Dataset/):
  dataset_prueba_100m.csv    tabla para el Random Forest
  dataset_prueba_100m.gpkg   la misma tabla con la geometría de cada celda (para QGIS)

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\construir_dataset_prueba.py
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject
from scipy.ndimage import uniform_filter
from scipy.spatial import cKDTree
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint, box

METODOLOGIA = Path(__file__).resolve().parents[2]
NORMALIZADO = METODOLOGIA / "pipeline" / "datos" / "normalizado"
TOPO = METODOLOGIA / "Topografia El Valle"
SALIDA = METODOLOGIA / "Dataset" / "dataset_prueba_100m"

CELDA = 100          # lado de la celda (m): la malla más fina del diagrama
SUB = 10             # submalla de trabajo (m): cada celda = 10 × 10 subceldas
OPERADORAS = ("claro", "movistar", "cnt")
NIVELES = {"alta": 3, "media": 2, "baja": 1}   # 0 = sin cobertura (RSRP < −140 dBm)
RADIOS_M = (1000, 2000)
BLOQUE_M = 1000      # bloques para la validación cruzada espacial (actividad 2.8)
ALTURA_MOVIL_M = 1.5 # altura del receptor en la cuenca visual
K_TIERRA = 4 / 3     # radio terrestre efectivo


# ---------------------------------------------------------------------------
# Malla
# ---------------------------------------------------------------------------
def crear_malla(valle):
    x0, y0, x1, y1 = valle.bounds
    x0, y0 = np.floor(x0 / CELDA) * CELDA, np.floor(y0 / CELDA) * CELDA
    x1, y1 = np.ceil(x1 / CELDA) * CELDA, np.ceil(y1 / CELDA) * CELDA
    ncol, nfil = int((x1 - x0) / CELDA), int((y1 - y0) / CELDA)
    return x0, y1, ncol, nfil


class Submalla:
    """Raster de 10 m alineado con la malla; ``bloque`` promedia cada celda de 100 m."""

    def __init__(self, x0, y1, ncol, nfil):
        self.f = CELDA // SUB
        self.shape = (nfil * self.f, ncol * self.f)
        self.transform = from_origin(x0, y1, SUB, SUB)

    def quemar(self, geometrias, valor=1, fondo=0, dtype="uint8"):
        formas = [(g, valor) for g in geometrias if g is not None and not g.is_empty]
        if not formas:
            return np.full(self.shape, fondo, dtype=dtype)
        return rasterize(formas, out_shape=self.shape, transform=self.transform, fill=fondo, dtype=dtype)

    def bloque(self, a, func=np.mean):
        n, m = self.shape[0] // self.f, self.shape[1] // self.f
        return func(a.reshape(n, self.f, m, self.f), axis=(1, 3))


# ---------------------------------------------------------------------------
# Topografía
# ---------------------------------------------------------------------------
def leer_dem():
    with rasterio.open(TOPO / "dem_el_valle_utm17s_30m.tif") as src:
        dem = src.read(1).astype("float64")
        dem[dem == src.nodata] = np.nan
        return dem, src.transform, src.crs


def pendiente_y_tpi(dem, res, radio_tpi=300):
    dy, dx = np.gradient(dem, res)
    pendiente = np.degrees(np.arctan(np.hypot(dx, dy)))
    lado = int(2 * radio_tpi / res) + 1
    relleno = np.where(np.isnan(dem), np.nanmean(dem), dem)
    tpi = dem - uniform_filter(relleno, size=lado, mode="nearest")
    return pendiente, tpi


def a_submalla(banda, transform, crs, sub, metodo=Resampling.bilinear):
    destino = np.full(sub.shape, np.nan)
    reproject(banda, destino, src_transform=transform, src_crs=crs, dst_transform=sub.transform,
              dst_crs=crs, resampling=metodo, src_nodata=np.nan, dst_nodata=np.nan)
    return destino


def cuenca_visual(dem, transform, obs_xy, altura_obs, id_celda, n_celdas, radio=10000, n_rayos=720):
    """Celdas de la malla visibles desde cada observador (trazado de rayos sobre el DEM).

    El observador está a ``altura_obs`` sobre el terreno y el objetivo a 1.5 m; se corrige
    la curvatura terrestre con k = 4/3. Devuelve una matriz booleana observador × celda.
    """
    res = transform.a
    x0, y1 = transform.c, transform.f
    pasos = np.arange(res, radio, res)
    ang = np.linspace(0, 2 * np.pi, n_rayos, endpoint=False)
    dx, dy = np.outer(np.sin(ang), pasos), np.outer(np.cos(ang), pasos)
    curv = pasos ** 2 / (2 * K_TIERRA * 6_371_000)
    visibles = np.zeros((len(obs_xy), n_celdas), dtype=bool)
    for i, (x, y) in enumerate(obs_xy):
        col = ((x + dx - x0) / res).astype(int)
        fil = ((y1 - (y + dy)) / res).astype(int)
        dentro = (col >= 0) & (col < dem.shape[1]) & (fil >= 0) & (fil < dem.shape[0])
        z = np.full(col.shape, np.nan)
        z[dentro] = dem[fil[dentro], col[dentro]]
        z0 = dem[int((y1 - y) / res), int((x - x0) / res)] + altura_obs
        tan_terreno = (z - curv - z0) / pasos
        tan_objetivo = (z + ALTURA_MOVIL_M - curv - z0) / pasos
        horizonte = np.fmax.accumulate(np.nan_to_num(tan_terreno, nan=-np.inf), axis=1)
        previo = np.concatenate([np.full((n_rayos, 1), -np.inf), horizonte[:, :-1]], axis=1)
        ok = dentro & (tan_objetivo >= previo)
        ids = id_celda[fil[ok], col[ok]]
        visibles[i, ids[ids >= 0]] = True
    return visibles


# ---------------------------------------------------------------------------
# Población
# ---------------------------------------------------------------------------
def poblacion_por_voronoi(valle):
    """Reparte la población de cada comunidad de forma uniforme en su polígono de Voronoi."""
    com = pd.read_csv(NORMALIZADO / "poblacion_comunidades_pdot.csv", encoding="utf-8-sig")
    pts = gpd.GeoDataFrame(com, geometry=gpd.points_from_xy(com.Longitud, com.Latitud), crs=4326).to_crs(32717)
    vor = voronoi_polygons(MultiPoint(list(pts.geometry)), extend_to=valle.buffer(5000))
    celdas_v = gpd.GeoDataFrame(geometry=list(vor.geoms), crs=32717).clip(valle)
    celdas_v = gpd.sjoin(celdas_v, pts[["N", "poblacion", "geometry"]], predicate="contains").drop(columns="index_right")
    celdas_v["densidad_hab_m2"] = celdas_v.poblacion / celdas_v.area
    return pts, celdas_v


# ---------------------------------------------------------------------------
def main():
    limite = gpd.read_file(TOPO / "limite_el_valle_osm_utm17s.shp").to_crs(32717)
    valle = limite.union_all()
    x0, y1, ncol, nfil = crear_malla(valle)
    sub = Submalla(x0, y1, ncol, nfil)

    # Celdas cuyo centro cae en El Valle
    fil, col = np.mgrid[0:nfil, 0:ncol]
    cx, cy = x0 + (col + 0.5) * CELDA, y1 - (fil + 0.5) * CELDA
    centros = gpd.GeoSeries(gpd.points_from_xy(cx.ravel(), cy.ravel()), crs=32717)
    usar = centros.within(valle).to_numpy().reshape(nfil, ncol)
    df = pd.DataFrame({"fila": fil[usar], "col": col[usar], "x": cx[usar], "y": cy[usar]})
    df.insert(0, "id_celda", np.arange(len(df)))
    print(f"Malla de {CELDA} m: {len(df)} celdas con centro en El Valle")

    lonlat = gpd.GeoSeries(gpd.points_from_xy(df.x, df.y), crs=32717).to_crs(4326)
    df["lon"], df["lat"] = lonlat.x.round(6), lonlat.y.round(6)
    df["bloque_1km"] = ((df.x // BLOQUE_M).astype(int).astype(str) + "_" + (df.y // BLOQUE_M).astype(int).astype(str))
    en_malla = lambda a: a[df.fila, df.col]           # raster de 100 m → columna del dataset
    df["frac_dentro_valle"] = en_malla(sub.bloque(sub.quemar([valle]).astype(float))).round(3)

    # --- Cobertura 4G ------------------------------------------------------
    nivel_sub, deficit_sub = {}, {}
    for op in OPERADORAS:
        bandas = gpd.read_file(NORMALIZADO / "cobertura4g_el_valle.gpkg", layer=f"cobertura4g_{op}")
        nivel = np.zeros(sub.shape, dtype="uint8")
        for _, b in bandas.iterrows():
            nivel = np.maximum(nivel, sub.quemar([b.geometry], valor=NIVELES[b.nivel]))
        nivel_sub[op] = nivel
        deficit_sub[op] = nivel <= 1                  # RSRP < −120 dBm (baja o sin servicio)
        for nombre, v in (("sin", 0), ("baja", 1), ("media", 2), ("alta", 3)):
            df[f"pct_{nombre}_{op}"] = en_malla(sub.bloque((nivel == v).astype(float)) * 100).round(1)
        df[f"pct_deficit_{op}"] = df[f"pct_sin_{op}"] + df[f"pct_baja_{op}"]
        conteo = np.stack([sub.bloque((nivel == v).astype(float)) for v in range(4)])
        df[f"nivel_predominante_{op}"] = en_malla(conteo.argmax(axis=0))

    mejor = np.maximum.reduce([nivel_sub[op] for op in OPERADORAS])
    df["pct_deficit_todas"] = en_malla(sub.bloque(np.logical_and.reduce(
        [deficit_sub[op] for op in OPERADORAS]).astype(float)) * 100).round(1)
    df["pct_sin_todas"] = en_malla(sub.bloque((mejor == 0).astype(float)) * 100).round(1)
    # operadoras con RSRP ≥ −120 dBm, promediado sobre las subceldas (0 a 3)
    df["n_operadoras_servicio"] = en_malla(sub.bloque(sum((~deficit_sub[op]).astype(float)
                                                         for op in OPERADORAS))).round(2)
    conteo = np.stack([sub.bloque((mejor == v).astype(float)) for v in range(4)])
    df["nivel_predominante_mejor"] = en_malla(conteo.argmax(axis=0))

    # --- Radiobases 4G -----------------------------------------------------
    sitios = gpd.read_file(NORMALIZADO / "radiobases_lte_el_valle.gpkg", layer="sitios")
    xy = df[["x", "y"]].to_numpy()
    for op in OPERADORAS + ("todas",):
        s = sitios if op == "todas" else sitios[sitios.operadora == op]
        arbol = cKDTree(np.c_[s.geometry.x, s.geometry.y])
        dist, idx = arbol.query(xy)
        df[f"dist_rb_{op}_m"] = dist.round(0)
        for r in RADIOS_M:
            df[f"n_rb_{op}_{r // 1000}km"] = [len(v) for v in arbol.query_ball_point(xy, r)]
        if op != "todas":
            cercana = s.iloc[idx].reset_index(drop=True)
            df[f"altura_rb_{op}_m"] = cercana.altura_estructura_m.to_numpy()
            df[f"cota_rb_{op}_m"] = cercana.cota_m.to_numpy()
            df[f"n_bandas_rb_{op}"] = cercana.n_bandas.to_numpy()
            df[f"banda_min_rb_{op}_mhz"] = cercana.banda_min_mhz.to_numpy()
            df[f"n_celdas_lte_rb_{op}"] = cercana.n_celdas_lte.to_numpy()
            df[f"_z_rb_{op}"] = cercana.cota_m.to_numpy() + cercana.altura_estructura_m.to_numpy()

    # --- Topografía --------------------------------------------------------
    dem, tr, crs = leer_dem()
    pendiente, tpi = pendiente_y_tpi(dem, tr.a)
    z_sub = a_submalla(dem, tr, crs, sub)
    df["altitud_media_m"] = en_malla(sub.bloque(z_sub, np.nanmean)).round(1)
    df["altitud_max_m"] = en_malla(sub.bloque(z_sub, np.nanmax)).round(1)
    df["altitud_min_m"] = en_malla(sub.bloque(z_sub, np.nanmin)).round(1)
    df["pendiente_media_deg"] = en_malla(sub.bloque(a_submalla(pendiente, tr, crs, sub), np.nanmean)).round(2)
    df["tpi_300m"] = en_malla(sub.bloque(a_submalla(tpi, tr, crs, sub), np.nanmean)).round(2)
    for op in OPERADORAS:   # altura de la antena más cercana respecto del suelo de la celda
        df[f"desnivel_rb_{op}_m"] = (df.pop(f"_z_rb_{op}") - df.altitud_media_m).round(1)

    # Cuenca visual desde una antena en el centro de cada celda. La altura del observador
    # sale de las radiobases LTE reales: mediana de la altura de estructura.
    altura_obs = float(sitios.altura_estructura_m.median())
    id_celda = np.full((dem.shape[0], dem.shape[1]), -1)
    fil_d, col_d = np.mgrid[0:dem.shape[0], 0:dem.shape[1]]
    px, py = tr.c + (col_d + 0.5) * tr.a, tr.f - (fil_d + 0.5) * tr.a
    c_ = ((px - x0) // CELDA).astype(int)
    f_ = ((y1 - py) // CELDA).astype(int)
    mapa = np.full((nfil, ncol), -1)
    mapa[df.fila, df.col] = df.id_celda
    ok = (c_ >= 0) & (c_ < ncol) & (f_ >= 0) & (f_ < nfil)
    id_celda[ok] = mapa[f_[ok], c_[ok]]
    print(f"Cuenca visual: {len(df)} observadores a {altura_obs:.0f} m (mediana de las estructuras LTE)…")
    vis = cuenca_visual(dem, tr, xy, altura_obs, id_celda, len(df))

    # --- Población ---------------------------------------------------------
    pts, vor = poblacion_por_voronoi(valle)
    dens = rasterize(list(zip(vor.geometry, vor.densidad_hab_m2)), out_shape=sub.shape,
                     transform=sub.transform, fill=0, dtype="float64")
    df["poblacion"] = en_malla(sub.bloque(dens * SUB * SUB, np.sum)).round(2)
    df["densidad_hab_km2"] = (df.poblacion / (CELDA * CELDA / 1e6)).round(1)
    arbol_c = cKDTree(xy)
    pob = df.poblacion.to_numpy()
    for r in RADIOS_M:
        df[f"poblacion_{r // 1000}km"] = [pob[v].sum().round(1) for v in arbol_c.query_ball_point(xy, r)]
    for op in OPERADORAS + ("todas",):
        df[f"poblacion_deficit_{op}"] = (df.poblacion * df[f"pct_deficit_{op}"] / 100).round(2)
    d_com, i_com = cKDTree(np.c_[pts.geometry.x, pts.geometry.y]).query(xy)
    df["dist_comunidad_m"] = d_com.round(0)
    df["comunidad_cercana"] = pts.Nombre.to_numpy()[i_com]

    # Solo se cuenta lo visible dentro de El Valle
    area_celda_km2 = CELDA * CELDA / 1e6
    vis = vis.astype(float)
    df["area_visible_km2"] = (vis.sum(axis=1) * area_celda_km2).round(2)
    df["area_deficit_visible_km2"] = (vis @ (df.pct_deficit_todas.to_numpy() / 100) * area_celda_km2).round(2)
    df["poblacion_visible"] = (vis @ pob).round(0)
    df["poblacion_deficit_visible"] = (vis @ df.poblacion_deficit_todas.to_numpy()).round(0)

    # --- Hidrografía -------------------------------------------------------
    rios = gpd.read_file(TOPO / "hidrografia_lineas_el_valle_utm17s.shp").to_crs(32717).union_all()
    agua = gpd.read_file(TOPO / "hidrografia_poligonos_el_valle_utm17s.shp").to_crs(32717)
    puntos = gpd.GeoSeries(gpd.points_from_xy(df.x, df.y), crs=32717)
    df["dist_cauce_m"] = puntos.distance(rios).round(0)
    df["pct_cuerpo_agua"] = en_malla(sub.bloque(sub.quemar(agua.geometry).astype(float)) * 100).round(1)

    # --- Etiqueta (vacía hasta fijar la regla) -----------------------------
    df["etiqueta"] = pd.Series(pd.NA, index=df.index, dtype="Int8")

    df = df.drop(columns=["fila", "col"])
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA.with_suffix(".csv"), index=False, encoding="utf-8-sig")
    geo = gpd.GeoDataFrame(df, geometry=[box(x - CELDA / 2, y - CELDA / 2, x + CELDA / 2, y + CELDA / 2)
                                         for x, y in zip(df.x, df.y)], crs=32717)
    SALIDA.with_suffix(".gpkg").unlink(missing_ok=True)
    geo.to_file(SALIDA.with_suffix(".gpkg"), layer="celdas_100m", driver="GPKG")
    vor.to_file(SALIDA.with_suffix(".gpkg"), layer="voronoi_poblacion", driver="GPKG")
    print(f"{len(df)} filas × {df.shape[1]} columnas → {SALIDA.relative_to(METODOLOGIA)}.csv / .gpkg")


if __name__ == "__main__":
    main()
