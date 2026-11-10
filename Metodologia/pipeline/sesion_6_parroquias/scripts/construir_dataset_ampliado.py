"""Dataset de la sesión 6: celdas de 100 m de la zona actual (sesión 5, sin tocar) + las de las parroquias parecidas.

Solo se calculan para las celdas nuevas las 10 variables del modelo de la sesión 5, la etiqueta y lo necesario para
validar, con el mismo código/fórmulas de las sesiones anteriores:
  terreno   tpi_1000m, prominencia_2km_m, bajo_cumbre_2km_m (construir_dataset_periurbano.py: DEM 30 m, subceldas de
            10 m promediadas a 100 m) y pendiente_media_500m (agregar_variables.py)
  población poblacion (Voronoi de los centros poblados, recortado a la zona de la parroquia, densidad × 100 m × 100 m),
            poblacion_2km, poblacion_5km (suma de la población de las celdas a ese radio, sobre la malla unida)
  vías      long_vias_500m_b / 1km_b / 2km_b: metros de vía vehicular sin service, track, unclassified ni
            living_street (variante _b de la sesión 5), con Overture Maps en lugar de OSM (Overpass bloqueado)
  etiqueta  hay_radiobase (torre LTE en la celda), dist_radiobase_m (a la torre más cercana del cantón)
Las celdas de la zona actual conservan los valores de datos/dataset_sesion5.csv. Antes de usarlos, el mismo código se
aplica a las celdas actuales y se compara con los valores guardados (datos/validacion_variables.json).

Zona de las parroquias nuevas = (barrios + 2 km) ∩ parroquia − Cajas, sin islas, recortada al perfil de El Valle
(altitud ≤ máx. de El Valle, distancia a barrio ≤ máx. de El Valle), como Baños, San Joaquín y Sayausí; sin los
fragmentos de menos de 10 celdas y sin las celdas que ya están en la zona actual.

Uso:  python construir_dataset_ampliado.py
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from scipy.ndimage import (label, map_coordinates, maximum_filter, minimum_filter, uniform_filter)
from scipy.spatial import cKDTree
from shapely.geometry import box
from shapely.ops import unary_union

import seleccionar_parroquias as sp

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "sesion_5_con_vias" / "scripts"))
from agregar_variables import longitud_en_radio, puntos_sobre_lineas  # noqa: E402

DATOS = Path(__file__).resolve().parents[1] / "datos"
DS5 = RAIZ / "sesion_5_con_vias" / "datos" / "dataset_sesion5.csv"
CRS = 32717
PRED = ["tpi_1000m", "prominencia_2km_m", "bajo_cumbre_2km_m", "poblacion", "poblacion_2km", "poblacion_5km",
        "pendiente_media_500m", "long_vias_500m_b", "long_vias_1km_b", "long_vias_2km_b"]
EXCLUIR_VIAS = {"footway", "path", "steps", "pedestrian", "cycleway", "bridleway", "unknown", "service", "track",
                "unclassified", "living_street"}


# ---------------------------------------------------------------- terreno
def terreno(xy):
    """Variables de terreno de celdas de 100 m centradas en ``xy`` (DEM 30 m ampliado)."""
    with rasterio.open(sp.DEM) as src:
        dem = src.read(1).astype("float64")
        dem[dem <= -9000] = np.nan
        tr, res = src.transform, src.res[0]
    relleno = np.where(np.isnan(dem), np.nanmean(dem), dem)
    dy, dx = np.gradient(dem, res)
    pend = np.degrees(np.arctan(np.hypot(dx, dy)))
    capas = {"altitud_media_m": dem,
             "tpi_1000m": dem - uniform_filter(relleno, size=int(2 * 1000 / res) + 1, mode="nearest")}
    lado2 = int(2 * 2000 / res) + 1
    capas["prominencia_2km_m"] = dem - minimum_filter(np.where(np.isnan(dem), np.inf, dem), size=lado2)
    capas["bajo_cumbre_2km_m"] = maximum_filter(np.where(np.isnan(dem), -np.inf, dem), size=lado2) - dem
    # 10 × 10 subpuntos por celda (centros de subceldas de 10 m), interpolación bilineal y media (= bilineal a 10 m + bloque)
    off = (np.arange(10) - 4.5) * 10.0
    sx = (xy[:, 0][:, None, None] + off[None, :, None] + 0 * off[None, None, :]).reshape(len(xy), -1)
    sy = (xy[:, 1][:, None, None] + 0 * off[None, :, None] + off[None, None, :]).reshape(len(xy), -1)
    col = (sx - tr.c) / res - 0.5
    fil = (tr.f - sy) / res - 0.5
    out = pd.DataFrame(index=range(len(xy)))
    for k, a in capas.items():
        a2 = np.where(np.isfinite(a), a, np.nan)
        v = map_coordinates(a2, [fil.ravel(), col.ravel()], order=1, mode="nearest", cval=np.nan).reshape(fil.shape)
        out[k] = np.nanmean(v, axis=1)
    # pendiente media a ≤ 500 m (agregar_variables.py): z con huecos rellenos, ventana de 33 píxeles, píxel del centro
    z = relleno
    gy, gx = np.gradient(z, res)
    p2 = np.degrees(np.arctan(np.hypot(gx, gy)))
    f_, c_ = rasterio.transform.rowcol(tr, xy[:, 0], xy[:, 1])
    f_ = np.clip(f_, 0, z.shape[0] - 1)
    c_ = np.clip(c_, 0, z.shape[1] - 1)
    out["pendiente_media_500m"] = uniform_filter(p2, int(round(1000 / res)) | 1)[f_, c_]
    return out


# ---------------------------------------------------------------- vías
def vias_b(xy):
    v = gpd.read_file(DATOS / "vias_overture.gpkg", layer="vias")
    sel = v[~v["class"].isin(EXCLUIR_VIAS)]
    arbol = cKDTree(puntos_sobre_lineas(sel, 10.0))
    return pd.DataFrame({f"long_vias_{n}_b": longitud_en_radio(arbol, xy, r, 10.0).round(0)
                         for r, n in [(500, "500m"), (1000, "1km"), (2000, "2km")]})


def poblacion_celdas(xy, parroquia, barrios, zonas_por_parroquia):
    """Población de cada celda: densidad del polígono de Voronoi (de los barrios de su parroquia, recortado a la zona de
    la parroquia) por el área de la celda. Mismo método de construir_dataset_periurbano.poblacion_voronoi."""
    zp = gpd.GeoDataFrame({"parroquia": list(zonas_por_parroquia)}, geometry=list(zonas_por_parroquia.values()), crs=CRS)
    vor = sp.cd.poblacion_voronoi(barrios, zp)
    pts = gpd.GeoDataFrame({"i": np.arange(len(xy)), "par_pts": parroquia}, geometry=gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=CRS)
    j = gpd.sjoin(pts, vor[["parroquia", "densidad_hab_m2", "geometry"]], predicate="within", how="left")
    j = j[(j.par_pts == j.parroquia)].drop_duplicates("i")
    dens = pd.Series(j.densidad_hab_m2.to_numpy(), index=j.i.to_numpy()).reindex(range(len(xy))).fillna(0).to_numpy()
    return dens * 100 * 100


def suma_en_radio(xy_obj, xy_pob, pob, r):
    arbol = cKDTree(xy_pob)
    return np.array([pob[v].sum() for v in arbol.query_ball_point(xy_obj, r)])


def componentes_grandes(x, y, minimo=10):
    """Quita fragmentos aislados de menos de ``minimo`` celdas (equivale al límite de 0,1 km² de delimitar_zona_estudio)."""
    ix, iy = ((x - x.min()) // 100).astype(int), ((y - y.min()) // 100).astype(int)
    m = np.zeros((ix.max() + 3, iy.max() + 3), int)
    m[ix + 1, iy + 1] = 1
    lab, n = label(m)
    tam = np.bincount(lab.ravel())
    return tam[lab[ix + 1, iy + 1]] >= minimo


def main():
    old = pd.read_csv(DS5, encoding="utf-8-sig", low_memory=False)
    gad = sp.parroquias_gad()
    cj = sp.cajas()
    b_act = gpd.read_file(sp.dz.BARRIOS, layer="barrios").to_crs(CRS)
    b_new, pob = sp.barrios_nuevos(gad)
    crit = pd.read_csv(DATOS / "criterio_parroquias.csv", index_col=0, encoding="utf-8-sig")
    aceptadas = list(crit.index[crit.parecida == 1])
    z_max, d_max = float(crit.z_max_valle_m.iloc[0]), float(crit.d_max_valle_m.iloc[0])
    print("parroquias aceptadas:", aceptadas, f"| perfil: ≤ {z_max:.0f} m, ≤ {d_max:.0f} m del barrio")

    # ---- celdas nuevas
    lim_osm = gpd.read_file(sp.dz.LIMITES).to_crs(CRS)
    osm_union = lim_osm.union_all()
    b_all = gpd.GeoDataFrame(pd.concat([b_act[["parroquia", "barrio", "poblacion_2026", "geometry"]],
                                        b_new[["parroquia", "barrio", "poblacion_2026", "geometry"]]],
                                       ignore_index=True), geometry="geometry", crs=CRS)
    filas = []
    for p in aceptadas:
        poly = gad[gad.parroquia == p].geometry.iloc[0]
        bp = b_all[b_all.parroquia == p]
        c = sp.celdas_de(sp.zona_parroquia(poly, bp, cj), p)
        with rasterio.open(sp.DEM) as src:
            zz = src.read(1).astype(float)
            zz[zz <= -9000] = np.nan
            f, cc = rasterio.transform.rowcol(src.transform, c.x.to_numpy(), c.y.to_numpy())
            c["altitud_dem"] = zz[np.clip(f, 0, zz.shape[0] - 1), np.clip(cc, 0, zz.shape[1] - 1)]
        c["dist_barrio_m"] = cKDTree(np.c_[bp.geometry.x, bp.geometry.y]).query(c[["x", "y"]].to_numpy())[0]
        c = c[(c.altitud_dem <= z_max) & (c.dist_barrio_m <= d_max)]
        ok = componentes_grandes(c.x.to_numpy(), c.y.to_numpy())
        print(f"  {p:<26} zona antes del perfil → después: {len(c)} celdas ({ok.sum()} sin fragmentos)")
        filas.append(c[ok])
    nuevas = pd.concat(filas, ignore_index=True)
    clave_old = set(zip(old.x.round(0), old.y.round(0)))
    en_old = np.array([(x, y) in clave_old for x, y in zip(nuevas.x.round(0), nuevas.y.round(0))])
    en_osm = gpd.GeoSeries(gpd.points_from_xy(nuevas.x, nuevas.y), crs=CRS).within(osm_union).to_numpy()
    print(f"  se quitan {int((en_old | en_osm).sum())} celdas que ya están en la zona actual o en parroquias actuales")
    nuevas = nuevas[~(en_old | en_osm)].reset_index(drop=True)
    xy = nuevas[["x", "y"]].to_numpy()
    zonas_nuevas = {}
    for p, g in nuevas.groupby("parroquia"):
        zonas_nuevas[p] = unary_union([box(x - 50, y - 50, x + 50, y + 50) for x, y in zip(g.x, g.y)])

    # ---- variables
    t = terreno(xy)
    nuevas["altitud_media_m"] = t.altitud_media_m.round(1)
    for k in ["tpi_1000m", "prominencia_2km_m", "bajo_cumbre_2km_m"]:
        nuevas[k] = t[k].round(2 if k == "tpi_1000m" else 1)
    nuevas["pendiente_media_500m"] = t.pendiente_media_500m.round(2)
    v = vias_b(xy)
    for k in v:
        nuevas[k] = v[k]
    b_n = b_all[b_all.parroquia.isin(aceptadas)]
    nuevas["poblacion"] = poblacion_celdas(xy, nuevas.parroquia.to_numpy(), b_n, zonas_nuevas).round(2)
    nuevas["densidad_hab_km2"] = (nuevas.poblacion / 0.01).round(1)
    # ventanas de población: toda la malla (actual + nueva)
    xy_all = np.vstack([old[["x", "y"]].to_numpy(), xy])
    pob_all = np.concatenate([old.poblacion.to_numpy(), nuevas.poblacion.to_numpy()])
    nuevas["poblacion_2km"] = suma_en_radio(xy, xy_all, pob_all, 2000).round(1)
    nuevas["poblacion_5km"] = suma_en_radio(xy, xy_all, pob_all, 5000).round(1)
    nuevas["dist_barrio_m"] = nuevas.dist_barrio_m.round(0)
    # radiobases
    tor = gpd.read_file(DATOS / "radiobases_lte_canton.gpkg", layer="sitios")
    nuevas["dist_radiobase_m"] = cKDTree(np.c_[tor.x, tor.y]).query(xy)[0].round(0)
    celda_t = pd.Series(list(zip((tor.x // 100).astype(int), (tor.y // 100).astype(int))))
    cuenta = celda_t.value_counts()
    llave = list(zip((nuevas.x // 100).astype(int), (nuevas.y // 100).astype(int)))
    nuevas["n_estructuras_celda"] = [int(cuenta.get(k, 0)) for k in llave]
    nuevas["hay_radiobase"] = (nuevas.n_estructuras_celda > 0).astype(int)
    lonlat = gpd.GeoSeries(gpd.points_from_xy(nuevas.x, nuevas.y), crs=CRS).to_crs(4326)
    nuevas["lon"], nuevas["lat"] = lonlat.x.round(6), lonlat.y.round(6)
    nuevas["bloque_2km"] = (nuevas.x // 2000).astype(int).astype(str) + "_" + (nuevas.y // 2000).astype(int).astype(str)
    nuevas["origen"] = "nueva"
    nuevas["pct_deficit_todas"] = np.nan          # no hay mapas de cobertura 4G de las parroquias nuevas
    nuevas["id_celda"] = np.arange(len(old), len(old) + len(nuevas))
    old["origen"] = "actual"

    # ---- validación del código sobre las celdas actuales (valores guardados vs recalculados)
    rng = np.random.default_rng(0)
    m = rng.choice(len(old), 4000, replace=False)
    xo = old.iloc[m][["x", "y"]].to_numpy()
    tv = terreno(xo)
    val = {}
    for k in ["altitud_media_m", "tpi_1000m", "prominencia_2km_m", "bajo_cumbre_2km_m", "pendiente_media_500m"]:
        a, b = old.iloc[m][k].to_numpy(), tv[k].to_numpy()
        val[k] = {"correlacion": float(np.corrcoef(a, b)[0, 1]), "error_abs_medio": float(np.mean(np.abs(a - b))),
                  "media_guardada": float(a.mean()), "media_recalculada": float(b.mean())}
    vv = vias_b(xo)
    for k in vv:
        a, b = old.iloc[m][k].to_numpy(), vv[k].to_numpy()
        val[k + "_overture_vs_osm"] = {"correlacion": float(np.corrcoef(a, b)[0, 1]),
                                       "cociente_de_sumas": float(b.sum() / a.sum())}
    # población con el método de las parroquias nuevas (pesos INEC 2001 de los centros poblados), aplicado a las actuales
    a_ = gpd.read_file(sp.GAD / "ide_jerarquia_asentamientos.geojson").to_crs(CRS).explode(index_parts=False)
    a_ = gpd.sjoin(a_, gpd.GeoDataFrame(lim_osm[["parroquia", "geometry"]]), predicate="within")
    a_ = a_.rename(columns={"dpa_desloc": "barrio", "poblacion": "pob_2001", "parroquia_right": "parroquia"})
    crec = pd.read_csv(RAIZ.parent / "Poblacion Periurbana" / "consolidado" / "crecimiento_parroquias.csv", index_col=0)
    a_["poblacion_2026"] = a_.pob_2001 / a_.groupby("parroquia").pob_2001.transform("sum") * a_.parroquia.map(crec.P2026_proyectada)
    zonas_old = {p: unary_union([box(x - 50, y - 50, x + 50, y + 50) for x, y in zip(g.x, g.y)]) for p, g in old.groupby("parroquia")}
    ab = gpd.GeoDataFrame(a_[["parroquia", "barrio", "poblacion_2026", "geometry"]], geometry="geometry", crs=CRS)
    ab = ab[ab.parroquia.isin(zonas_old)]
    po = poblacion_celdas(old[["x", "y"]].to_numpy(), old.parroquia.to_numpy(), ab, zonas_old)
    val["poblacion_metodo_nuevas_vs_pdot"] = {"correlacion": float(np.corrcoef(po, old.poblacion)[0, 1]),
                                              "spearman": float(pd.Series(po).corr(old.poblacion, method="spearman")),
                                              "cociente_de_sumas": float(po.sum() / old.poblacion.sum())}
    for r, k in [(2000, "poblacion_2km"), (5000, "poblacion_5km")]:
        s = suma_en_radio(xo, old[["x", "y"]].to_numpy(), po, r)
        val[k + "_metodo_nuevas_vs_pdot"] = {"correlacion": float(np.corrcoef(s, old.iloc[m][k])[0, 1])}
    (DATOS / "validacion_variables.json").write_text(json.dumps(val, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, d in val.items():
        print(f"  validación {k}: " + ", ".join(f"{a}={b:.3f}" for a, b in d.items()))

    # ---- salida
    cols = ["id_celda", "x", "y", "lon", "lat", "parroquia", "bloque_2km", "origen", "altitud_media_m", *PRED,
            "densidad_hab_km2", "dist_barrio_m", "hay_radiobase", "n_estructuras_celda", "dist_radiobase_m", "pct_deficit_todas"]
    out = pd.concat([old[cols], nuevas[cols]], ignore_index=True)
    out.to_csv(DATOS / "dataset_sesion6.csv", index=False, encoding="utf-8-sig")
    res = nuevas.groupby("parroquia").agg(celdas=("x", "size"), area_km2=("x", lambda s: len(s) / 100),
                                          celdas_con_torre=("hay_radiobase", "sum"),
                                          torres=("n_estructuras_celda", "sum"))
    res["torres_en_parroquia_gad"] = tor[tor.parroquia_gad.isin(res.index)].groupby("parroquia_gad").size()
    res.to_csv(DATOS / "aporte_parroquias_nuevas.csv", encoding="utf-8-sig")
    print(res.to_string())
    print(f"dataset_sesion6.csv: {len(out)} celdas ({len(old)} actuales + {len(nuevas)} nuevas); celdas con torre: "
          f"{int(old.hay_radiobase.sum())} + {int(nuevas.hay_radiobase.sum())}")


if __name__ == "__main__":
    main()
