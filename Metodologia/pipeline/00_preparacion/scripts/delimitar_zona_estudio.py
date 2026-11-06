"""Zona de estudio del modelo: la parte habitada de las 11 parroquias periurbanas de Cuenca.

Baños, Sayausí y San Joaquín llegan hasta el páramo del Cajas: son el 82 % del área y casi no
tienen población, vías ni radiobases. Para que la malla del modelo no quede dominada por celdas
vacías, la zona de estudio se limita a lo poblado con un criterio único para las 11 parroquias:

    zona = (barrios y PoI + 2 km) ∩ parroquias − Parque Nacional Cajas,
           sin las islas que no contienen ningún barrio con población

Las islas sin barrio salen de PoI sueltos en el páramo (un refugio, un caserío OSM, restaurantes
de la vía a Molleturo) y quedan anotadas en ``islas_descartadas``.

En Baños, San Joaquín y Sayausí (las que llegan al páramo) se agrega el **perfil de El Valle**:
solo quedan los terrenos que están dentro del rango que tiene El Valle entera,

    altitud ≤ altitud máxima de El Valle      (DEM Copernicus 30 m)
    distancia al barrio más cercano ≤ la distancia máxima que se da dentro de El Valle

Los dos umbrales se calculan con los datos (no van fijos) y se imprimen. Los fragmentos y huecos
de menos de ``MINIMO_KM2`` que deja el recorte por píxel se eliminan. Esto saca también el
corredor de Dos Chorreras (vía al Cajas, ~3530 m).

  - barrios: Poblacion Periurbana/consolidado/poblacion_barrios_periurbanas.gpkg (capa barrios)
  - PoI:     Puntos de Interes/consolidado/poi_periurbanas.gpkg (capa poi)
  - límites: Puntos de Interes/fuentes/limites/limites_parroquias.gpkg
  - DEM:     Topografia Periurbana/dem_periurbanas_utm17s_30m.tif
  - Cajas:   relación OSM 225636 (boundary=national_park), por Nominatim; la respuesta queda en
             fuentes/nominatim_parque_nacional_cajas.json y se reutiliza (--descargar la repite)

El recorte se aplica solo a la malla. Las variables (distancia a radiobases, cobertura, etc.)
se siguen calculando con todos los datos, también los de fuera de la zona.

Salidas (Metodologia/Zona de Estudio/):
  zona_estudio.gpkg        capas ``zona_por_parroquia`` (1 fila por parroquia), ``zona``
                           (la unión), ``parque_nacional_cajas`` e ``islas_descartadas``; EPSG:32717
  resumen_zona.csv         área, población, barrios, PoI y radiobases dentro, por parroquia
  mapa_zona_estudio.png

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\delimitar_zona_estudio.py
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.features import geometry_mask, shapes
from scipy.ndimage import distance_transform_edt
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

METODOLOGIA = Path(__file__).resolve().parents[3]
SALIDA = METODOLOGIA / "Zona de Estudio"
LIMITES = METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
BARRIOS = METODOLOGIA / "Poblacion Periurbana" / "consolidado" / "poblacion_barrios_periurbanas.gpkg"
POI = METODOLOGIA / "Puntos de Interes" / "consolidado" / "poi_periurbanas.gpkg"
RADIOBASES = METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg"
DEM = METODOLOGIA / "Topografia Periurbana" / "dem_periurbanas_utm17s_30m.tif"
CAJAS_JSON = SALIDA / "fuentes" / "nominatim_parque_nacional_cajas.json"
CAJAS_OSM = ("relation", 225636)
CRS = 32717
DISTANCIA_M = 2000
PARROQUIAS_PERFIL = ["Baños", "San Joaquín", "Sayausí"]   # las que se recortan al perfil de El Valle
REFERENCIA = "El Valle"
MINIMO_KM2 = 0.1     # fragmentos y huecos más chicos que 10 celdas de 100 m se eliminan
# Islas que se quitan a mano (decisión de Tyrone): barrio que contiene la isla → motivo.
EXCLUSIONES_MANUALES = {
    "Sustag": "isla aislada en el valle del río, al oeste de San Joaquín (257 hab.); no se parece a El Valle "
              "(decisión del 27-oct-2026)",
}


def limpiar(geom, minimo_m2):
    """Quita fragmentos y rellena huecos de menos de ``minimo_m2``."""
    partes = []
    for pol in getattr(geom, "geoms", [geom]):
        if pol.area < minimo_m2:
            continue
        huecos = [h for h in pol.interiors if Polygon(h).area >= minimo_m2]
        partes.append(Polygon(pol.exterior, huecos))
    return unary_union(partes)


def perfil_el_valle(parroquias, barrios):
    """Terreno con altitud y distancia a barrios dentro del rango de El Valle (polígono, EPSG:32717)."""
    with rasterio.open(DEM) as src:
        z = src.read(1).astype(float)
        t, forma, res = src.transform, src.shape, src.res[0]
    z[z < -9000] = np.nan
    semillas = np.zeros(forma, bool)
    for q in barrios.geometry:
        f, c = rasterio.transform.rowcol(t, q.x, q.y)
        if 0 <= f < forma[0] and 0 <= c < forma[1]:
            semillas[f, c] = True
    distancia = distance_transform_edt(~semillas) * res
    ref = ~geometry_mask([parroquias.loc[parroquias.parroquia == REFERENCIA].geometry.iloc[0]], forma, t)
    z_max = float(np.nanmax(z[ref]))
    d_max = float(distancia[ref].max())
    print(f"perfil de {REFERENCIA}: altitud ≤ {z_max:.0f} m y distancia a barrio ≤ {d_max:.0f} m")
    dentro = ((z <= z_max) & (distancia <= d_max)).astype(np.uint8)
    poligonos = [shape(g) for g, v in shapes(dentro, mask=dentro.astype(bool), transform=t) if v == 1]
    return limpiar(unary_union(poligonos), MINIMO_KM2 * 1e6), z_max, d_max


def parque_cajas(descargar):
    if descargar or not CAJAS_JSON.exists():
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params={"q": "Parque Nacional Cajas", "format": "jsonv2", "polygon_geojson": 1,
                                 "limit": 5, "countrycodes": "ec"},
                         headers={"User-Agent": "tesis-ucuenca-zona/1.0 (Universidad de Cuenca)"}, timeout=60)
        r.raise_for_status()
        CAJAS_JSON.parent.mkdir(parents=True, exist_ok=True)
        CAJAS_JSON.write_text(json.dumps(r.json(), ensure_ascii=False), encoding="utf-8")
    resultados = json.loads(CAJAS_JSON.read_text(encoding="utf-8"))
    e = next((x for x in resultados if (x["osm_type"], x["osm_id"]) == CAJAS_OSM), None)
    if e is None or e.get("type") != "national_park":
        sys.exit("Nominatim no devolvió la relación 225636 del Parque Nacional Cajas")
    return gpd.GeoDataFrame({"nombre": ["Parque Nacional Cajas"], "osm_relacion": [CAJAS_OSM[1]]},
                            geometry=[shape(e["geojson"])], crs=4326).to_crs(CRS)


def main():
    descargar = "--descargar" in sys.argv
    SALIDA.mkdir(exist_ok=True)
    parroquias = gpd.read_file(LIMITES).to_crs(CRS)
    barrios = gpd.read_file(BARRIOS, layer="barrios").to_crs(CRS)
    poi = gpd.read_file(POI, layer="poi").to_crs(CRS)
    sitios = gpd.read_file(RADIOBASES, layer="sitios").to_crs(CRS)
    cajas = parque_cajas(descargar)
    col_pob = "poblacion_2026"

    poblado = pd.concat([barrios.geometry, poi.geometry]).buffer(DISTANCIA_M).union_all()
    sin_cajas = poblado.difference(cajas.union_all()).intersection(parroquias.union_all())

    # Baños, San Joaquín y Sayausí: solo el terreno que se parece a El Valle.
    perfil, z_max, d_max = perfil_el_valle(parroquias, barrios)
    altas = parroquias[parroquias.parroquia.isin(PARROQUIAS_PERFIL)].union_all()
    recortado = limpiar(sin_cajas.intersection(altas).intersection(perfil), MINIMO_KM2 * 1e6)
    fuera_perfil = sin_cajas.intersection(altas).difference(recortado)
    sin_cajas = unary_union([sin_cajas.difference(altas), recortado])

    # Islas: se conservan solo las que tienen al menos un barrio con población.
    partes = gpd.GeoDataFrame(geometry=[sin_cajas], crs=CRS).explode(index_parts=False).reset_index(drop=True)
    partes["barrios"] = [int(barrios.within(g).sum()) for g in partes.geometry]
    partes["poi"] = [", ".join(poi[poi.within(g)].nombre.astype(str)) for g in partes.geometry]
    partes["area_km2"] = (partes.area / 1e6).round(2)
    partes["motivo"] = np.where(partes.barrios == 0, "sin barrios con población", "")
    for barrio, motivo in EXCLUSIONES_MANUALES.items():
        punto = barrios.loc[barrios.barrio == barrio]
        if punto.empty:
            sys.exit(f"exclusión manual: no existe el barrio {barrio}")
        partes.loc[partes.intersects(punto.geometry.iloc[0]), "motivo"] = f"exclusión manual ({barrio}): {motivo}"
    islas = partes[partes.motivo != ""].copy()
    sin_cajas = partes[partes.motivo == ""].union_all()
    for _, i in islas.iterrows():
        print(f"isla descartada: {i.area_km2} km², {i.motivo}; PoI: {i.poi or '—'}")

    filas = []
    for _, p in parroquias.iterrows():
        g = sin_cajas.intersection(p.geometry)
        b = barrios[barrios.within(p.geometry)]
        b_in = b[b.within(g)]
        s = sitios[sitios.within(p.geometry)]
        filas.append({
            "parroquia": p.parroquia, "area_parroquia_km2": round(p.geometry.area / 1e6, 2),
            "area_zona_km2": round(g.area / 1e6, 2), "pct_parroquia": round(100 * g.area / p.geometry.area, 1),
            "area_cajas_km2": round(p.geometry.intersection(cajas.union_all()).area / 1e6, 2),
            "poblacion_2026": int(b[col_pob].sum()), "poblacion_2026_zona": int(b_in[col_pob].sum()),
            "barrios": len(b), "barrios_zona": len(b_in),
            "poi": int(poi.within(p.geometry).sum()), "poi_zona": int(poi.within(g).sum()),
            "radiobases": len(s), "radiobases_zona": int(s.within(g).sum()),
            "geometry": g,
        })
    zona = gpd.GeoDataFrame(filas, geometry="geometry", crs=CRS)
    resumen = zona.drop(columns="geometry")
    total = resumen.drop(columns=["parroquia", "pct_parroquia"]).sum(numeric_only=True)
    total["parroquia"], total["pct_parroquia"] = "Total", round(100 * total.area_zona_km2 / total.area_parroquia_km2, 1)
    resumen = pd.concat([resumen, total.to_frame().T], ignore_index=True)

    gpkg = SALIDA / "zona_estudio.gpkg"
    gpkg.unlink(missing_ok=True)
    zona.to_file(gpkg, layer="zona_por_parroquia", driver="GPKG")
    gpd.GeoDataFrame({"criterio": [f"barrios y PoI + {DISTANCIA_M / 1000:g} km, sin el Parque Nacional Cajas "
                                  f"ni islas sin barrios; {', '.join(PARROQUIAS_PERFIL)} recortadas al perfil de "
                                  f"{REFERENCIA} (altitud ≤ {z_max:.0f} m, distancia a barrio ≤ {d_max:.0f} m)"]},
                     geometry=[zona.union_all()], crs=CRS).to_file(gpkg, layer="zona", driver="GPKG")
    cajas.to_file(gpkg, layer="parque_nacional_cajas", driver="GPKG")
    islas.to_file(gpkg, layer="islas_descartadas", driver="GPKG")
    gpd.GeoDataFrame({"criterio": [f"fuera del perfil de {REFERENCIA}: altitud > {z_max:.0f} m o "
                                   f"distancia a barrio > {d_max:.0f} m"]},
                     geometry=[fuera_perfil], crs=CRS).to_file(gpkg, layer="fuera_perfil_el_valle", driver="GPKG")
    resumen.to_csv(SALIDA / "resumen_zona.csv", index=False, encoding="utf-8-sig")
    print(resumen.to_string(index=False))

    fig, ax = plt.subplots(figsize=(12, 9), dpi=150)
    parroquias.plot(ax=ax, color="#eeeeee", edgecolor="black", linewidth=0.7)
    cajas.clip(parroquias.total_bounds).plot(ax=ax, color="#9bc49b", alpha=0.6, hatch="//", edgecolor="#4c7a4c")
    gpd.GeoSeries([fuera_perfil], crs=CRS).plot(ax=ax, color="#c9a27a", alpha=0.45, linewidth=0)
    zona.plot(ax=ax, color="#f2a541", alpha=0.75, linewidth=0)
    barrios.plot(ax=ax, color="#333333", markersize=4)
    sitios[sitios.parroquia_zona != "fuera"].plot(ax=ax, color="#c0392b", marker="^", markersize=22)
    for _, p in parroquias.iterrows():
        c = p.geometry.representative_point()
        ax.annotate(p.parroquia, (c.x, c.y), ha="center", fontsize=8, weight="bold")
    ax.legend(handles=[
        plt.Rectangle((0, 0), 1, 1, color="#f2a541", alpha=0.75, label="Zona de estudio"),
        plt.Rectangle((0, 0), 1, 1, color="#c9a27a", alpha=0.45, label=f"Fuera del perfil de {REFERENCIA}"),
        plt.Rectangle((0, 0), 1, 1, color="#9bc49b", alpha=0.6, label="Parque Nacional Cajas"),
        plt.Line2D([], [], color="#333333", marker="o", linestyle="", markersize=3, label="Barrios"),
        plt.Line2D([], [], color="#c0392b", marker="^", linestyle="", markersize=6, label="Radiobases LTE"),
    ], loc="lower right")
    ax.set_xlim(parroquias.total_bounds[[0, 2]])
    ax.set_ylim(parroquias.total_bounds[[1, 3]])
    ax.set_title(f"Zona de estudio: barrios y PoI + {DISTANCIA_M / 1000:g} km, sin el Cajas; Baños, San Joaquín y "
                 f"Sayausí al perfil de {REFERENCIA}\n(≤ {z_max:.0f} m, ≤ {d_max / 1000:.1f} km de un barrio) · "
                 f"{total.area_zona_km2:.0f} de {total.area_parroquia_km2:.0f} km²", fontsize=11)
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(SALIDA / "mapa_zona_estudio.png")
    print(f"\nGuardado en {SALIDA.relative_to(METODOLOGIA)}/")


if __name__ == "__main__":
    main()
