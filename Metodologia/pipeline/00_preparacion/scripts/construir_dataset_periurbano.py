"""Dataset del modelo de sitios LTE: malla de 100 m sobre la zona de estudio periurbana.

Cada fila es una celda de 100 × 100 m cuyo centro cae en la zona de estudio
(Zona de Estudio/zona_estudio.gpkg: barrios y PoI + 2 km, sin el Cajas, con Baños, San Joaquín
y Sayausí recortadas al perfil de El Valle). La etiqueta es de **presencia**: 1 si en la celda
hay una radiobase LTE real, es decir, una decisión de una operadora. No hay pesos ni umbrales
puestos a mano; las pseudo-ausencias se eligen en el entrenamiento (entrenar_modelo_sitios.py).

Grupos de columnas
  identificación   id_celda, x, y, lon, lat, parroquia, bloque_2km
  terreno          altitud media/máx./mín., desnivel interno, pendiente media/máx.,
                   TPI a 300 m y 1000 m, prominencia en 2 km, rugosidad
  visibilidad      área y población visibles desde una antena de 30 m en la celda
                   (trazado de rayos sobre el DEM de 30 m, radio 8 km, k = 4/3)
  población        población de la celda (Voronoi de los barrios recortado a la zona),
                   población a 1 y 2 km, distancia al barrio más cercano
  PoI              distancia al PoI más cercano, PoI a 500 m, 1 km y 2 km, PoI por categoría a 1 km
  contexto urbano  distancia al centro de Cuenca (Parque Calderón) y al borde del área urbana
                   (el hueco que rodean las 11 parroquias, cerrado con ±500 m), población a 5 km
  hidrografía      distancia al cauce más cercano, % de cuerpo de agua
  cobertura 4G     % de la celda por nivel y operadora, déficit combinado. **No son predictores**:
                   la señal es fuerte junto a una torre porque la torre está ahí (fuga). Sirven
                   solo para el filtro final de recomendación.
  radiobases       n_estructuras_celda, operadoras_celda, hay_radiobase (etiqueta),
                   dist_radiobase_m (solo para elegir pseudo-ausencias; tampoco es predictor)

Entradas: Zona de Estudio/, Topografia Periurbana/, Poblacion Periurbana/consolidado/,
Puntos de Interes/consolidado/, pipeline/00_preparacion/datos/ (radiobases y cobertura).

Salidas (Metodologia/Dataset/):
  dataset_periurbano_100m.csv, .gpkg (capas ``celdas_100m`` y ``voronoi_poblacion``), README.md

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\construir_dataset_periurbano.py
"""
import time
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject
from scipy.ndimage import maximum_filter, minimum_filter, uniform_filter
from scipy.spatial import cKDTree
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint, Polygon, box
from shapely.ops import unary_union

METODOLOGIA = Path(__file__).resolve().parents[3]
ZONA = METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg"
DEM = METODOLOGIA / "Topografia Periurbana" / "dem_periurbanas_utm17s_30m.tif"
HIDRO = METODOLOGIA / "Topografia Periurbana" / "hidrografia_periurbanas.gpkg"
BARRIOS = METODOLOGIA / "Poblacion Periurbana" / "consolidado" / "poblacion_barrios_periurbanas.gpkg"
POI = METODOLOGIA / "Puntos de Interes" / "consolidado" / "poi_periurbanas.gpkg"
NORMALIZADO = METODOLOGIA / "pipeline" / "00_preparacion" / "datos"
LIMITES = METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
CENTRO_CUENCA = (-79.00450, -2.89740)   # Parque Calderón (lon, lat)
SALIDA = METODOLOGIA / "Dataset" / "dataset_periurbano_100m"

warnings.filterwarnings("ignore", message="(Mean of empty slice|All-NaN slice)")
CRS = 32717
CELDA = 100
SUB = 10
OPERADORAS = ("claro", "movistar", "cnt")
NIVELES = {"alta": 3, "media": 2, "baja": 1}
BLOQUE_M = 2000          # bloques para la validación cruzada espacial
RADIO_VISIBILIDAD_M = 8000
N_RAYOS = 360
ALTURA_MOVIL_M = 1.5
K_TIERRA = 4 / 3
TOLERANCIA_SITIO_M = 30  # estructuras a menos de esto = un mismo sitio físico (error DMS ≈ 30 m)
CATEGORIAS_POI = {"educación": "educacion", "salud": "salud", "comercio": "comercio", "culto": "culto",
                  "recreación/deporte": "recreacion", "servicios públicos": "servicios"}


class Submalla:
    """Raster de 10 m alineado con la malla; ``bloque`` agrega cada celda de 100 m."""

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


def a_submalla(banda, transform, sub, metodo=Resampling.bilinear):
    destino = np.full(sub.shape, np.nan)
    reproject(banda, destino, src_transform=transform, src_crs=CRS, dst_transform=sub.transform,
              dst_crs=CRS, resampling=metodo, src_nodata=np.nan, dst_nodata=np.nan)
    return destino


def cuenca_visual(dem, transform, obs_xy, altura_obs, id_celda, n_celdas):
    """Matriz dispersa (lista de índices) de celdas visibles desde cada observador."""
    res = transform.a
    x0, y1 = transform.c, transform.f
    pasos = np.arange(res, RADIO_VISIBILIDAD_M, res)
    ang = np.linspace(0, 2 * np.pi, N_RAYOS, endpoint=False)
    dx, dy = np.outer(np.sin(ang), pasos), np.outer(np.cos(ang), pasos)
    curv = pasos ** 2 / (2 * K_TIERRA * 6_371_000)
    visibles = []
    t0 = time.time()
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
        previo = np.concatenate([np.full((N_RAYOS, 1), -np.inf), horizonte[:, :-1]], axis=1)
        ok = dentro & (tan_objetivo >= previo)
        ids = id_celda[fil[ok], col[ok]]
        visibles.append(np.unique(ids[ids >= 0]))
        if i % 5000 == 0 and i:
            print(f"  cuenca visual {i}/{len(obs_xy)} ({time.time() - t0:.0f} s)")
    return visibles


def poblacion_voronoi(barrios, zona_p):
    """Voronoi de los barrios de cada parroquia, recortado a la zona de esa parroquia."""
    partes = []
    for _, z in zona_p.iterrows():
        z = z.copy()
        z["geometry"] = unary_union([g for g in getattr(z.geometry, "geoms", [z.geometry])
                                     if g.geom_type in ("Polygon", "MultiPolygon")])
        b = barrios[(barrios.parroquia == z.parroquia) & barrios.within(z.geometry)]
        if b.empty:
            continue
        if len(b) == 1:
            celdas = gpd.GeoDataFrame(geometry=[z.geometry], crs=CRS)
        else:
            vor = voronoi_polygons(MultiPoint(list(b.geometry)), extend_to=z.geometry.buffer(5000))
            celdas = gpd.GeoDataFrame(geometry=list(vor.geoms), crs=CRS).clip(z.geometry)
        celdas = gpd.sjoin(celdas, b[["barrio", "poblacion_2026", "geometry"]], predicate="contains")
        partes.append(celdas.drop(columns="index_right").assign(parroquia=z.parroquia))
    vor = pd.concat(partes, ignore_index=True)
    vor["densidad_hab_m2"] = vor.poblacion_2026 / vor.area
    return gpd.GeoDataFrame(vor, geometry="geometry", crs=CRS)


def main():
    t_ini = time.time()
    zona_p = gpd.read_file(ZONA, layer="zona_por_parroquia").to_crs(CRS)
    zona = zona_p.union_all()
    x0, y0, x1, y1 = zona.bounds
    x0, y0 = np.floor(x0 / CELDA) * CELDA, np.floor(y0 / CELDA) * CELDA
    x1, y1 = np.ceil(x1 / CELDA) * CELDA, np.ceil(y1 / CELDA) * CELDA
    ncol, nfil = int((x1 - x0) / CELDA), int((y1 - y0) / CELDA)
    sub = Submalla(x0, y1, ncol, nfil)

    fil, col = np.mgrid[0:nfil, 0:ncol]
    cx, cy = x0 + (col + 0.5) * CELDA, y1 - (fil + 0.5) * CELDA
    centros = gpd.GeoDataFrame(geometry=gpd.points_from_xy(cx.ravel(), cy.ravel()), crs=CRS)
    union = gpd.sjoin(centros, zona_p[["parroquia", "geometry"]], predicate="within", how="left")
    union = union[~union.index.duplicated()]
    usar = union.parroquia.notna().to_numpy().reshape(nfil, ncol)
    df = pd.DataFrame({"fila": fil[usar], "col": col[usar], "x": cx[usar], "y": cy[usar],
                       "parroquia": union.parroquia.to_numpy().reshape(nfil, ncol)[usar]})
    df.insert(0, "id_celda", np.arange(len(df)))
    print(f"Malla de {CELDA} m: {len(df)} celdas con centro en la zona de estudio")
    lonlat = gpd.GeoSeries(gpd.points_from_xy(df.x, df.y), crs=CRS).to_crs(4326)
    df["lon"], df["lat"] = lonlat.x.round(6), lonlat.y.round(6)
    df["bloque_2km"] = ((df.x // BLOQUE_M).astype(int).astype(str) + "_" + (df.y // BLOQUE_M).astype(int).astype(str))
    en_malla = lambda a: a[df.fila, df.col]  # noqa: E731
    xy = df[["x", "y"]].to_numpy()

    # --- Terreno -----------------------------------------------------------
    with rasterio.open(DEM) as src:
        dem = src.read(1).astype("float64")
        dem[dem < -9000] = np.nan
        tr = src.transform
    res = tr.a
    dy_, dx_ = np.gradient(dem, res)
    pendiente = np.degrees(np.arctan(np.hypot(dx_, dy_)))
    relleno = np.where(np.isnan(dem), np.nanmean(dem), dem)
    tpi = {r: dem - uniform_filter(relleno, size=int(2 * r / res) + 1, mode="nearest") for r in (300, 1000)}
    lado2 = int(2 * 2000 / res) + 1
    prominencia = dem - minimum_filter(np.where(np.isnan(dem), np.inf, dem), size=lado2)
    dominio = maximum_filter(np.where(np.isnan(dem), -np.inf, dem), size=lado2) - dem
    z_sub = a_submalla(dem, tr, sub)
    df["altitud_media_m"] = en_malla(sub.bloque(z_sub, np.nanmean)).round(1)
    df["altitud_max_m"] = en_malla(sub.bloque(z_sub, np.nanmax)).round(1)
    df["altitud_min_m"] = en_malla(sub.bloque(z_sub, np.nanmin)).round(1)
    df["desnivel_celda_m"] = (df.altitud_max_m - df.altitud_min_m).round(1)
    p_sub = a_submalla(pendiente, tr, sub)
    df["pendiente_media_deg"] = en_malla(sub.bloque(p_sub, np.nanmean)).round(2)
    df["pendiente_max_deg"] = en_malla(sub.bloque(p_sub, np.nanmax)).round(2)
    for r, t in tpi.items():
        df[f"tpi_{r}m"] = en_malla(sub.bloque(a_submalla(t, tr, sub), np.nanmean)).round(2)
    df["prominencia_2km_m"] = en_malla(sub.bloque(a_submalla(prominencia, tr, sub), np.nanmean)).round(1)
    df["bajo_cumbre_2km_m"] = en_malla(sub.bloque(a_submalla(dominio, tr, sub), np.nanmean)).round(1)
    rug = np.sqrt(np.maximum(uniform_filter(relleno ** 2, 11) - uniform_filter(relleno, 11) ** 2, 0))
    df["rugosidad_330m_m"] = en_malla(sub.bloque(a_submalla(rug, tr, sub), np.nanmean)).round(2)

    # --- Radiobases (etiqueta y distancia; no son predictores) -------------
    sitios = gpd.read_file(NORMALIZADO / "radiobases_lte_periurbanas.gpkg", layer="sitios").to_crs(CRS)
    arbol_s = cKDTree(np.c_[sitios.geometry.x, sitios.geometry.y])
    df["dist_radiobase_m"] = arbol_s.query(xy)[0].round(0)
    en_zona = sitios[sitios.within(zona)].copy()
    en_zona["fila"] = ((y1 - en_zona.geometry.y) // CELDA).astype(int)
    en_zona["col"] = ((en_zona.geometry.x - x0) // CELDA).astype(int)
    clave = df.set_index(["fila", "col"]).id_celda
    en_zona["id_celda"] = [clave.get((f, c), -1) for f, c in zip(en_zona.fila, en_zona.col)]
    en_zona = en_zona[en_zona.id_celda >= 0]
    g = en_zona.groupby("id_celda")
    df["n_estructuras_celda"] = df.id_celda.map(g.size()).fillna(0).astype(int)
    df["operadoras_celda"] = df.id_celda.map(g.operadora.agg(lambda s: "/".join(sorted(set(s))))).fillna("")
    df["codigos_celda"] = df.id_celda.map(g.codigo.agg(lambda s: "/".join(s))).fillna("")
    df["hay_radiobase"] = (df.n_estructuras_celda > 0).astype(int)
    print(f"Radiobases en la zona: {len(en_zona)} estructuras en {df.hay_radiobase.sum()} celdas")

    # --- Visibilidad --------------------------------------------------------
    altura_obs = float(sitios.altura_estructura_m.median())
    id_dem = np.full(dem.shape, -1)
    fil_d, col_d = np.mgrid[0:dem.shape[0], 0:dem.shape[1]]
    px, py = tr.c + (col_d + 0.5) * res, tr.f - (fil_d + 0.5) * res
    c_, f_ = ((px - x0) // CELDA).astype(int), ((y1 - py) // CELDA).astype(int)
    mapa = np.full((nfil, ncol), -1)
    mapa[df.fila, df.col] = df.id_celda
    ok = (c_ >= 0) & (c_ < ncol) & (f_ >= 0) & (f_ < nfil)
    id_dem[ok] = mapa[f_[ok], c_[ok]]
    print(f"Cuenca visual: {len(df)} observadores a {altura_obs:.0f} m, radio {RADIO_VISIBILIDAD_M / 1000:g} km…")
    vis = cuenca_visual(dem, tr, xy, altura_obs, id_dem, len(df))

    # --- Población ---------------------------------------------------------
    barrios = gpd.read_file(BARRIOS, layer="barrios").to_crs(CRS)
    vor = poblacion_voronoi(barrios, zona_p)
    dens = rasterize(list(zip(vor.geometry, vor.densidad_hab_m2)), out_shape=sub.shape,
                     transform=sub.transform, fill=0, dtype="float64")
    df["poblacion"] = en_malla(sub.bloque(dens * SUB * SUB, np.sum)).round(2)
    df["densidad_hab_km2"] = (df.poblacion / (CELDA * CELDA / 1e6)).round(1)
    arbol_c = cKDTree(xy)
    pob = df.poblacion.to_numpy()
    for r in (1000, 2000, 5000):
        df[f"poblacion_{r // 1000}km"] = [round(pob[v].sum(), 1) for v in arbol_c.query_ball_point(xy, r)]
    b_in = barrios[barrios.within(zona)]
    d_b, i_b = cKDTree(np.c_[b_in.geometry.x, b_in.geometry.y]).query(xy)
    df["dist_barrio_m"] = d_b.round(0)
    df["barrio_cercano"] = b_in.barrio.to_numpy()[i_b]

    area_celda = CELDA * CELDA / 1e6
    df["area_visible_km2"] = [round(len(v) * area_celda, 2) for v in vis]
    df["poblacion_visible"] = [round(pob[v].sum()) for v in vis]

    # --- PoI ---------------------------------------------------------------
    poi = gpd.read_file(POI, layer="poi").to_crs(CRS)
    poi = poi[poi.within(zona.buffer(2000))]
    arbol_p = cKDTree(np.c_[poi.geometry.x, poi.geometry.y])
    df["dist_poi_m"] = arbol_p.query(xy)[0].round(0)
    for r in (500, 1000, 2000):
        df[f"n_poi_{r}m"] = [len(v) for v in arbol_p.query_ball_point(xy, r)]
    for cat, nombre in CATEGORIAS_POI.items():
        p = poi[poi.categoria == cat]
        a = cKDTree(np.c_[p.geometry.x, p.geometry.y])
        df[f"n_poi_{nombre}_1km"] = [len(v) for v in a.query_ball_point(xy, 1000)]

    # --- Contexto urbano ----------------------------------------------------
    # La ciudad es el hueco que rodean las 11 parroquias. Los límites OSM dejan una abertura, así
    # que se cierra la unión con ±500 m (cierre morfológico) y se toma el hueco que contiene el
    # Parque Calderón (≈ 65 km², cercano a los ~70 km² del área urbana de Cuenca).
    parr = gpd.read_file(LIMITES).to_crs(CRS).union_all()
    centro = gpd.GeoSeries(gpd.points_from_xy([CENTRO_CUENCA[0]], [CENTRO_CUENCA[1]]), crs=4326).to_crs(CRS).iloc[0]
    cerrada = parr.buffer(500).buffer(-500)
    urbana = next(Polygon(r) for g in getattr(cerrada, "geoms", [cerrada]) for r in g.interiors
                  if Polygon(r).contains(centro))
    puntos_c = gpd.GeoSeries(gpd.points_from_xy(df.x, df.y), crs=CRS)
    df["dist_area_urbana_m"] = puntos_c.distance(urbana).round(0)
    df["dist_centro_cuenca_m"] = puntos_c.distance(centro).round(0)
    print(f"Área urbana de Cuenca (hueco entre parroquias): {urbana.area / 1e6:.1f} km²")

    # --- Hidrografía -------------------------------------------------------
    rios = gpd.read_file(HIDRO, layer="lineas").to_crs(CRS).union_all()
    agua = gpd.read_file(HIDRO, layer="poligonos").to_crs(CRS)
    puntos = gpd.GeoSeries(gpd.points_from_xy(df.x, df.y), crs=CRS)
    df["dist_cauce_m"] = puntos.distance(rios).round(0)
    df["pct_cuerpo_agua"] = en_malla(sub.bloque(sub.quemar(agua.geometry).astype(float)) * 100).round(1)

    # --- Cobertura 4G (para el filtro final, no para predecir) ------------
    nivel_sub, deficit_sub = {}, {}
    for op in OPERADORAS:
        bandas = gpd.read_file(NORMALIZADO / "cobertura4g_periurbanas.gpkg", layer=f"cobertura4g_{op}").to_crs(CRS)
        bandas = bandas.clip(box(x0, y0 - 1, x1, y1))
        nivel = np.zeros(sub.shape, dtype="uint8")
        for _, b in bandas.iterrows():
            nivel = np.maximum(nivel, sub.quemar([b.geometry], valor=NIVELES[b.nivel]))
        nivel_sub[op], deficit_sub[op] = nivel, nivel <= 1
        for nombre, v in (("sin", 0), ("baja", 1), ("media", 2), ("alta", 3)):
            df[f"pct_{nombre}_{op}"] = en_malla(sub.bloque((nivel == v).astype(float)) * 100).round(1)
        df[f"pct_deficit_{op}"] = df[f"pct_sin_{op}"] + df[f"pct_baja_{op}"]
    df["pct_deficit_todas"] = en_malla(sub.bloque(np.logical_and.reduce(
        [deficit_sub[op] for op in OPERADORAS]).astype(float)) * 100).round(1)
    df["n_operadoras_servicio"] = en_malla(sub.bloque(sum((~deficit_sub[op]).astype(float)
                                                         for op in OPERADORAS))).round(2)

    df = df.drop(columns=["fila", "col"])
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA.with_suffix(".csv"), index=False, encoding="utf-8-sig")
    geo = gpd.GeoDataFrame(df, geometry=[box(x - CELDA / 2, y - CELDA / 2, x + CELDA / 2, y + CELDA / 2)
                                         for x, y in zip(df.x, df.y)], crs=CRS)
    SALIDA.with_suffix(".gpkg").unlink(missing_ok=True)
    geo.to_file(SALIDA.with_suffix(".gpkg"), layer="celdas_100m", driver="GPKG")
    vor.to_file(SALIDA.with_suffix(".gpkg"), layer="voronoi_poblacion", driver="GPKG")
    print(f"{len(df)} filas × {df.shape[1]} columnas → {SALIDA.relative_to(METODOLOGIA)}.csv / .gpkg "
          f"({(time.time() - t_ini) / 60:.1f} min)")


if __name__ == "__main__":
    main()
