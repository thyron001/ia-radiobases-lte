"""Genera un mapa HTML autocontenido con las radiobases LTE y los límites de las 11 parroquias.

Mismo estilo que el aplicativo data_base_antennas (Prácticas ARCOTEL): tema oscuro, base
satelital de Esri, popup "glass" con una tarjeta por radiobase y panel lateral derecho con
los detalles técnicos (estructura + celdas LTE).

Las radiobases a menos de ``TOLERANCIA_M`` entre sí se agrupan en un solo marcador (torres
compartidas): las coordenadas DMS de los formularios tienen un error de hasta 1 s ≈ 30 m.

Además muestra la zona de estudio (delimitar_zona_estudio.py) con el límite parroquial real en
línea punteada, los barrios y PoI que quedan dentro de la zona y la hidrografía, y una vista 3D (Plotly) del relieve con ríos, lagunas, límites y radiobases.

Entradas:
  pipeline/00_preparacion/datos/radiobases_lte_periurbanas.gpkg   (capas ``sitios`` y ``celdas``)
  Puntos de Interes/fuentes/limites/limites_parroquias.gpkg
  Zona de Estudio/zona_estudio.gpkg                            (zona, parque Cajas)
  Poblacion Periurbana/consolidado/poblacion_barrios_periurbanas.gpkg
  Puntos de Interes/consolidado/poi_periurbanas.gpkg
  Topografia Periurbana/dem_periurbanas_utm17s_30m.tif, hidrografia_periurbanas.gpkg
Salida:
  pipeline/salidas/mapa_radiobases_periurbanas.html

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\mapa_radiobases_html.py
"""
import base64
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling

METODOLOGIA = Path(__file__).resolve().parents[3]
RADIOBASES = METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg"
LIMITES = METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
LOGO = METODOLOGIA.parents[1] / "Practicas ARCOTEL" / "data_base_antennas" / "static" / "favicon.png"
ZONA = METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg"
BARRIOS = METODOLOGIA / "Poblacion Periurbana" / "consolidado" / "poblacion_barrios_periurbanas.gpkg"
POI = METODOLOGIA / "Puntos de Interes" / "consolidado" / "poi_periurbanas.gpkg"
DEM = METODOLOGIA / "Topografia Periurbana" / "dem_periurbanas_utm17s_30m.tif"
HIDRO = METODOLOGIA / "Topografia Periurbana" / "hidrografia_periurbanas.gpkg"
PLANTILLA = Path(__file__).with_name("mapa_radiobases_plantilla.html")
SALIDA = METODOLOGIA / "pipeline" / "00_preparacion" / "salidas" / "mapa_radiobases_periurbanas.html"
TOLERANCIA_M = 30
PASO_3D = 5          # celdas de 30 m por celda de la superficie 3D (150 m)
REALCE_3D = 2.0      # exageración vertical de la vista 3D


def limpio(v):
    """Valor serializable a JSON (NaN → None, numpy → nativo)."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    if isinstance(v, np.generic):
        return v.item()
    return v


def agrupar(xy, tol):
    """Union-find: índices de grupo para puntos a menos de ``tol`` metros (enlace simple)."""
    padre = list(range(len(xy)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    d = np.sqrt(((xy[:, None] - xy[None]) ** 2).sum(-1))
    for i, j in zip(*np.where(np.triu(d < tol, k=1))):
        padre[raiz(i)] = raiz(j)
    raices = [raiz(i) for i in range(len(xy))]
    orden = {r: k for k, r in enumerate(dict.fromkeys(raices))}
    return [orden[r] for r in raices]


def geojson(gdf, tolerancia, props):
    g = gdf[props + ["geometry"]].copy()
    g["geometry"] = g.geometry.simplify(tolerancia)
    return json.loads(g.to_crs(4326).to_json(ensure_ascii=False, drop_id=True))


def puntos(gdf, props):
    g = gdf.to_crs(4326)
    return [{**{k: limpio(r[k]) for k in props}, "lat": round(r.geometry.y, 6), "lon": round(r.geometry.x, 6)}
            for _, r in g.iterrows()]


def lineas_3d(geoms, dem, x0, y0, desplazamiento=15):
    """Coordenadas (km relativos) y cota del DEM de 30 m para trazar líneas sobre el relieve."""
    xs, ys = [], []
    for g in geoms:
        if g is None or g.is_empty:
            continue
        for parte in getattr(g, "geoms", [g]):
            if parte.geom_type == "Polygon":
                anillos = [parte.exterior.coords]
            elif parte.geom_type == "LineString":
                anillos = [parte.coords]
            else:
                continue
            for coords in anillos:
                coords = list(coords)
                xs += [c[0] for c in coords] + [None]
                ys += [c[1] for c in coords] + [None]
    cotas = iter(float(v[0]) for v in dem.sample([(x, y) for x, y in zip(xs, ys) if x is not None]))
    zs = []
    for x in xs:
        if x is None:
            zs.append(None)
        else:
            z = next(cotas)
            zs.append(None if z <= -9000 else round(z + desplazamiento))
    km = lambda v, o: None if v is None else round((v - o) / 1000, 3)  # noqa: E731
    return {"x": [km(x, x0) for x in xs], "y": [km(y, y0) for y in ys], "z": zs}


def terreno_3d(parroquias, zona, rios, lagunas, sitios, poi):
    with rasterio.open(DEM) as src:
        alto, ancho = src.height // PASO_3D, src.width // PASO_3D
        z = src.read(1, out_shape=(alto, ancho), resampling=Resampling.average)
        z = np.ma.masked_less(z, -9000)
        b = src.bounds
        res_x, res_y = (b.right - b.left) / ancho, (b.top - b.bottom) / alto
        x0, y0 = b.left, b.bottom
        xs = [round((j + 0.5) * res_x / 1000, 3) for j in range(ancho)]
        ys = [round((b.top - (i + 0.5) * res_y - y0) / 1000, 3) for i in range(alto)]
        superficie = [[None if m else int(v) for v, m in zip(fv, fm)]
                      for fv, fm in zip(z.data, np.ma.getmaskarray(z))]

        def pts(gdf, offset):
            cz = [float(v[0]) for v in src.sample([(q.x, q.y) for q in gdf.geometry])]
            return ([round((q.x - x0) / 1000, 3) for q in gdf.geometry],
                    [round((q.y - y0) / 1000, 3) for q in gdf.geometry],
                    [None if v <= -9000 else round(v + offset) for v in cz])

        sit = sitios[sitios.geometry.within(parroquias.union_all().buffer(1500))]
        sx, sy, sz = pts(sit, 60)
        px, py, pz = pts(poi, 20)
        return {
            "x": xs, "y": ys, "z": superficie, "realce": REALCE_3D,
            "zmin": int(z.min()), "zmax": int(z.max()),
            "parroquias": lineas_3d(parroquias.geometry, src, x0, y0),
            "zona": lineas_3d(zona.geometry, src, x0, y0),
            "rios": lineas_3d(rios.geometry.simplify(30), src, x0, y0, 8),
            "lagunas": lineas_3d(lagunas.geometry.simplify(15), src, x0, y0, 8),
            "sitios": {"x": sx, "y": sy, "z": sz, "operadora": sit.operadora.tolist(),
                       "texto": [f"{c} · {n}" for c, n in zip(sit.codigo, sit.nombre)]},
            "poi": {"x": px, "y": py, "z": pz, "texto": [f"{n} ({c})" for n, c in zip(poi.nombre, poi.categoria)]},
        }


def main():
    sitios = gpd.read_file(RADIOBASES, layer="sitios")
    celdas = gpd.read_file(RADIOBASES, layer="celdas").drop(columns="geometry", errors="ignore")
    limites = gpd.read_file(LIMITES)

    sitios["grupo"] = agrupar(np.c_[sitios.geometry.x, sitios.geometry.y], TOLERANCIA_M)
    celdas = celdas.sort_values(["operadora", "codigo", "banda_mhz", "sector"])
    por_sitio = {k: g.drop(columns=["operadora", "codigo"]) for k, g in celdas.groupby(["operadora", "codigo"])}

    columnas = [c for c in sitios.columns if c not in ("geometry", "x", "y")]
    datos_sitios = []
    for _, s in sitios.iterrows():
        reg = {c: limpio(s[c]) for c in columnas}
        c = por_sitio.get((s.operadora, s.codigo))
        reg["celdas"] = [] if c is None else [
            {k: limpio(v) for k, v in fila.items()} for fila in c.to_dict("records")
        ]
        datos_sitios.append(reg)

    parroquias = limites[["parroquia", "dpa", "area_km2", "geometry"]].to_crs(4326)
    parroquias["geometry"] = parroquias.geometry.simplify(0.00005)

    # Zona de estudio y capas de contexto
    zona_p = gpd.read_file(ZONA, layer="zona_por_parroquia").to_crs(32717)
    zona_u = gpd.read_file(ZONA, layer="zona").to_crs(32717).union_all()
    barrios = gpd.read_file(BARRIOS, layer="barrios").to_crs(32717)
    poi = gpd.read_file(POI, layer="poi").to_crs(32717)
    barrios_in, poi_in = barrios[barrios.within(zona_u)], poi[poi.within(zona_u)]
    rios = gpd.read_file(HIDRO, layer="lineas").to_crs(32717)
    lagunas = gpd.read_file(HIDRO, layer="poligonos").to_crs(32717)
    lim_utm = limites.to_crs(32717)
    capas = {
        "zona": geojson(zona_p, 10, ["parroquia", "area_zona_km2", "pct_parroquia", "poblacion_2026_zona"]),
        "rios": geojson(rios, 15, ["nombre", "tipo"]),
        "lagunas": geojson(lagunas, 10, ["nombre"]),
        "barrios": puntos(barrios_in, ["barrio", "parroquia", "poblacion_2026"]),
        "poi": puntos(poi_in, ["nombre", "categoria", "parroquia"]),
    }
    terreno = terreno_3d(lim_utm, zona_p, rios, lagunas, sitios.to_crs(32717), poi_in)

    logo = "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode() if LOGO.exists() else ""
    html = (PLANTILLA.read_text(encoding="utf-8")
            .replace("__LOGO__", logo)
            .replace("__SITIOS__", json.dumps(datos_sitios, ensure_ascii=False))
            .replace("__PARROQUIAS__", parroquias.to_json(ensure_ascii=False))
            .replace("__TOLERANCIA__", str(TOLERANCIA_M))
            .replace("__CAPAS__", json.dumps(capas, ensure_ascii=False))
            .replace("__TERRENO__", json.dumps(terreno, separators=(",", ":"))))
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(html, encoding="utf-8")

    n_grupos = sitios.groupby("grupo").size()
    print(f"{len(sitios)} radiobases, {len(celdas)} celdas, {len(n_grupos)} ubicaciones "
          f"({(n_grupos > 1).sum()} con más de una radiobase); zona: {len(barrios_in)} barrios y {len(poi_in)} PoI; "
          f"3D {len(terreno['x'])}x{len(terreno['y'])} -> {SALIDA} ({SALIDA.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
