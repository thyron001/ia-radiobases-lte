"""Criterio objetivo de «parroquia parecida a El Valle» para ampliar la zona de estudio (sesión 6).

Datos de entrada: límites del GAD Cuenca (22 parroquias), DEM Copernicus 30 m (descargar_dem_ampliado.py), puntos de
centros poblados del GAD con su población (INEC 2001) y la población de la parroquia (INEC 2010 y 2022), barrios de las
11 parroquias actuales (Poblacion Periurbana/consolidado) y el Parque Nacional Cajas.

Para cada parroquia (las 10 actuales distintas de El Valle y las 10 candidatas) se arma la zona poblada con el mismo
recorte de delimitar_zona_estudio.py: (barrios + 2 km) ∩ parroquia − Cajas, sin islas sin barrio (los PoI de las
parroquias nuevas no se pudieron geocodificar: Nominatim está bloqueado; ver bitácora). Sobre las celdas de 100 m de
esa zona se mide, con los mismos datos para todas:
    altitud media, distancia al barrio más cercano y densidad de población (Voronoi de los barrios).
Rango de El Valle (sale de El Valle, como en delimitar_zona_estudio): altitud ≤ máx. de El Valle, distancia a barrio ≤
máx. de El Valle y densidad entre el mínimo y el máximo de las celdas de El Valle.
Índice de parecido  s = fracción de celdas de la parroquia que caen dentro del rango de El Valle en las tres variables.
Regla (sin umbral puesto a mano): una candidata es «parecida» si su s es al menos el de la menos parecida de las
parroquias que el estudio ya acepta (las 10 actuales distintas de El Valle).

Salidas (datos/): criterio_parroquias.csv, barrios_nuevos.gpkg (capa barrios de las candidatas, con población 2026).
Uso:  python seleccionar_parroquias.py
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import openpyxl
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "00_preparacion" / "scripts"))
import construir_dataset_periurbano as cd  # noqa: E402  (solo se usa poblacion_voronoi)
import delimitar_zona_estudio as dz  # noqa: E402  (solo se usa limpiar y las rutas)

METODOLOGIA = dz.METODOLOGIA
DATOS = Path(__file__).resolve().parents[1] / "datos"
GAD = METODOLOGIA / "Poblacion Periurbana" / "fuentes" / "ide_cuenca"
CENSO = METODOLOGIA / "Poblacion Periurbana" / "fuentes" / "censo" / "01_2022_CPV_Estructura_poblacional.xlsx"
DEM = DATOS / "dem_canton_utm17s_30m.tif"
CRS = 32717
ACTUALES = ["Baños", "El Valle", "Llacao", "Nulti", "Paccha", "Ricaurte", "San Joaquín", "Sayausí", "Sidcay",
            "Sinincay", "Turi"]
CANDIDATAS = ["Tarqui", "Quingeo", "Cumbe", "Victoria del Portete", "Checa", "Chiquintad",
              "Octavio Cordero Palacios", "Santa Ana", "Molleturo", "Chaucha"]
NOMBRE_GAD = {"VALLE": "El Valle", "BAÑOS": "Baños", "SAN JOAQUIN": "San Joaquín", "SAYAUSI": "Sayausí",
              "VICTORIA DEL PORTETE": "Victoria del Portete", "OCTAVIO CORDERO PALACIOS": "Octavio Cordero Palacios"}


def parroquias_gad():
    g = gpd.read_file(GAD / "dgpt_limites_limite_parroquias_rurales.geojson").to_crs(CRS)
    g["parroquia"] = [NOMBRE_GAD.get(n, n.title()) for n in g.dpa_despar]
    return g[g.parroquia != "Cuenca"][["parroquia", "geometry"]]


def poblacion_2026(nombres):
    """P2022 y P2026 de cada parroquia (INEC, tabla 5.2): r = (P2022/P2010)^(1/12) − 1, P2026 = P2022 (1+r)^4."""
    ws = openpyxl.load_workbook(CENSO, read_only=True)["5.2"]
    out = {}
    for f in ws.iter_rows(values_only=True):
        if f and f[2] == "Cuenca" and isinstance(f[4], (int, float)):
            n = {"Victoria Del Portete": "Victoria del Portete"}.get(f[3], f[3])
            if n in nombres:
                p10, p22 = float(f[4]), float(f[5])
                r = (p22 / p10) ** (1 / 12) - 1
                out[n] = {"P2010": p10, "P2022": p22, "r": r, "P2026": round(p22 * (1 + r) ** 4)}
    return out


def barrios_nuevos(gad):
    """Centros poblados del GAD (INEC 2001) de las candidatas; población 2026 = P2026 de la parroquia repartida en
    proporción a la población 2001 de cada centro."""
    a = gpd.read_file(GAD / "ide_jerarquia_asentamientos.geojson").to_crs(CRS)
    a = a.explode(index_parts=False)
    a = gpd.sjoin(a, gad, predicate="within", how="inner")
    a = a[a.parroquia.isin(CANDIDATAS)].copy()
    a = a.rename(columns={"dpa_desloc": "barrio", "poblacion": "pob_2001"})[["parroquia", "barrio", "pob_2001", "geometry"]]
    pob = poblacion_2026(CANDIDATAS)
    suma = a.groupby("parroquia").pob_2001.transform("sum")
    a["poblacion_2026"] = a.pob_2001 / suma * a.parroquia.map(lambda p: pob[p]["P2026"])
    return a.reset_index(drop=True), pob


def cajas():
    e = next(x for x in json.loads(dz.CAJAS_JSON.read_text(encoding="utf-8")) if (x["osm_type"], x["osm_id"]) == dz.CAJAS_OSM)
    return gpd.GeoDataFrame(geometry=[shape(e["geojson"])], crs=4326).to_crs(CRS).union_all()


def zona_parroquia(poly, barrios_p, cajas_g):
    """(barrios + 2 km) ∩ parroquia − Cajas, sin islas que no contengan ningún barrio."""
    z = barrios_p.geometry.buffer(dz.DISTANCIA_M).union_all().intersection(poly).difference(cajas_g)
    partes = gpd.GeoSeries([z], crs=CRS).explode(index_parts=False)
    partes = partes[[barrios_p.within(p).any() for p in partes]]
    return partes.union_all()


def celdas_de(zona, parroquia):
    x0, y0, x1, y1 = zona.bounds
    xs = np.arange(np.floor(x0 / 100) * 100 + 50, x1, 100)
    ys = np.arange(np.floor(y0 / 100) * 100 + 50, y1, 100)
    gx, gy = np.meshgrid(xs, ys)
    pts = gpd.GeoSeries(gpd.points_from_xy(gx.ravel(), gy.ravel()), crs=CRS)
    dentro = pts.within(zona).to_numpy()
    return pd.DataFrame({"x": gx.ravel()[dentro], "y": gy.ravel()[dentro], "parroquia": parroquia})


def main():
    gad = parroquias_gad()
    cj = cajas()
    b_act = gpd.read_file(dz.BARRIOS, layer="barrios").to_crs(CRS)
    b_new, pob = barrios_nuevos(gad)
    b_act2 = b_act[["parroquia", "barrio", "poblacion_2026", "geometry"]]
    b_all = pd.concat([b_act2, b_new[["parroquia", "barrio", "poblacion_2026", "geometry"]]], ignore_index=True)
    b_all = gpd.GeoDataFrame(b_all, geometry="geometry", crs=CRS)
    # polígonos: OSM para las 11 actuales (como la sesión 5), GAD para las candidatas
    lim_osm = gpd.read_file(dz.LIMITES).to_crs(CRS)
    polys = {r.parroquia: r.geometry for r in lim_osm.itertuples()}
    polys.update({r.parroquia: r.geometry for r in gad.itertuples() if r.parroquia in CANDIDATAS})

    # --- zonas y celdas de cada parroquia ---
    zonas = {p: zona_parroquia(polys[p], b_all[b_all.parroquia == p], cj) for p in ACTUALES + CANDIDATAS}
    zp = gpd.GeoDataFrame({"parroquia": list(zonas)}, geometry=list(zonas.values()), crs=CRS)
    vor = cd.poblacion_voronoi(b_all, zp)
    celdas = pd.concat([celdas_de(zonas[p], p) for p in zonas], ignore_index=True)
    # población: densidad del polígono de Voronoi de su parroquia
    pts = gpd.GeoDataFrame(celdas, geometry=gpd.points_from_xy(celdas.x, celdas.y), crs=CRS)
    j = gpd.sjoin(pts, vor[["parroquia", "densidad_hab_m2", "geometry"]], predicate="within", how="left",
                  lsuffix="", rsuffix="v")
    j = j[j.parroquia_ == j.parroquia_v].drop_duplicates(subset=["x", "y", "parroquia_"]) if "parroquia_" in j else j
    celdas = j[["x", "y", "parroquia_" if "parroquia_" in j else "parroquia", "densidad_hab_m2"]]
    celdas.columns = ["x", "y", "parroquia", "densidad_hab_m2"]
    celdas["densidad_hab_km2"] = celdas.densidad_hab_m2.fillna(0) * 1e6
    # altitud (DEM 30 m) y distancia al barrio más cercano de su parroquia
    with rasterio.open(DEM) as src:
        z = src.read(1).astype(float)
        z[z <= -9000] = np.nan
        t, forma, res = src.transform, src.shape, src.res[0]
        f, c = rasterio.transform.rowcol(t, celdas.x.to_numpy(), celdas.y.to_numpy())
        celdas["altitud_m"] = z[np.clip(f, 0, forma[0] - 1), np.clip(c, 0, forma[1] - 1)]
    celdas["dist_barrio_m"] = np.nan
    for p, g in celdas.groupby("parroquia"):
        bp = b_all[b_all.parroquia == p]
        celdas.loc[g.index, "dist_barrio_m"] = cKDTree(np.c_[bp.geometry.x, bp.geometry.y]).query(g[["x", "y"]].to_numpy())[0]
    # --- rango de El Valle, como en delimitar_zona_estudio.perfil_el_valle ---
    with rasterio.open(DEM) as src:
        semillas = np.zeros(forma, bool)
        for q in b_act.geometry:
            ff, cc = rasterio.transform.rowcol(t, q.x, q.y)
            if 0 <= ff < forma[0] and 0 <= cc < forma[1]:
                semillas[ff, cc] = True
        dist = distance_transform_edt(~semillas) * res
        ref = ~geometry_mask([polys["El Valle"]], forma, t)
        z_max, d_max = float(np.nanmax(z[ref])), float(dist[ref].max())
    ev = celdas[celdas.parroquia == "El Valle"]
    dens_min, dens_max = float(ev.densidad_hab_km2.min()), float(ev.densidad_hab_km2.max())
    print(f"rango de El Valle: altitud ≤ {z_max:.0f} m, distancia a barrio ≤ {d_max:.0f} m, "
          f"densidad {dens_min:.0f}–{dens_max:.0f} hab/km²")
    celdas["en_rango"] = ((celdas.altitud_m <= z_max) & (celdas.dist_barrio_m <= d_max) &
                          (celdas.densidad_hab_km2 >= dens_min) & (celdas.densidad_hab_km2 <= dens_max))
    celdas["en_rango_altitud"] = celdas.altitud_m <= z_max
    celdas["en_rango_dist"] = celdas.dist_barrio_m <= d_max
    celdas["en_rango_dens"] = (celdas.densidad_hab_km2 >= dens_min) & (celdas.densidad_hab_km2 <= dens_max)
    tabla = celdas.groupby("parroquia").agg(
        celdas=("x", "size"), area_zona_km2=("x", lambda s: len(s) / 100),
        altitud_mediana_m=("altitud_m", "median"), altitud_p90_m=("altitud_m", lambda s: s.quantile(0.9)),
        dist_barrio_mediana_m=("dist_barrio_m", "median"), densidad_mediana_hab_km2=("densidad_hab_km2", "median"),
        frac_altitud=("en_rango_altitud", "mean"), frac_dist_barrio=("en_rango_dist", "mean"),
        frac_densidad=("en_rango_dens", "mean"), s_parecido=("en_rango", "mean"))
    tabla["celdas_en_rango"] = celdas.groupby("parroquia").en_rango.sum()
    tabla["area_en_rango_km2"] = tabla.celdas_en_rango / 100
    tabla["barrios"] = b_all.groupby("parroquia").size()
    tabla["tipo"] = ["actual" if p in ACTUALES else "candidata" for p in tabla.index]
    s_ref = tabla.loc[[p for p in ACTUALES if p != "El Valle"], "s_parecido"]
    s_min = float(s_ref.min())
    tabla["parecida"] = np.where(tabla.tipo == "candidata", tabla.s_parecido >= s_min, np.nan)
    tabla["s_minimo_actuales"] = s_min
    tabla["z_max_valle_m"], tabla["d_max_valle_m"] = z_max, d_max
    tabla["dens_min_valle"], tabla["dens_max_valle"] = dens_min, dens_max
    for p, d in pob.items():
        tabla.loc[p, ["P2022", "P2026"]] = [d["P2022"], d["P2026"]]
    DATOS.mkdir(exist_ok=True)
    tabla.round(3).to_csv(DATOS / "criterio_parroquias.csv", encoding="utf-8-sig")
    (DATOS / "barrios_nuevos.gpkg").unlink(missing_ok=True)
    b_new.to_file(DATOS / "barrios_nuevos.gpkg", layer="barrios", driver="GPKG")
    pd.set_option("display.width", 250)
    print(tabla.round(2).sort_values("s_parecido", ascending=False).drop(
        columns=["z_max_valle_m", "d_max_valle_m", "dens_min_valle", "dens_max_valle"]).to_string())
    print(f"s mínimo entre las parroquias actuales (sin El Valle): {s_min:.3f} → candidatas aceptadas:",
          list(tabla.index[tabla.parecida == 1]))


if __name__ == "__main__":
    main()
