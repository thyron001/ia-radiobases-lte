"""Unifica los mapas de cobertura 4G de Claro, Movistar y CNT en bandas disjuntas.

Cada operadora entrega sus polígonos de forma distinta:
  - Claro (CONECEL): 3 polígonos disjuntos; el umbral está en la columna ``Float``.
  - Movistar (OTECEL): 3 polígonos anidados; el umbral está en ``THRESHOLD``.
  - CNT: 4 polígonos anidados (aunque ``NIV_SE`` los rotula como rangos exclusivos),
    uno de ellos "Sin cobertura 4G"; el umbral solo aparece como texto en ``LEYENDA``
    y hay geometrías inválidas.

Todas pasan al mismo esquema (operadora, fecha_corte, nivel, umbral_dbm, geometry)
y al mismo algoritmo de bandas disjuntas del paso 1.5 del roadmap.

Salida: pipeline/00_preparacion/datos/cobertura4g_periurbanas.gpkg, una capa por operadora
(cobertura4g_claro, cobertura4g_movistar, cobertura4g_cnt), recortada a las 11 parroquias
periurbanas + 1.5 km, y cobertura4g_periurbanas_por_parroquia.csv con el % de cada parroquia
en cada banda.

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\normalizar_cobertura_4g.py
"""
from itertools import combinations
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import force_2d
from shapely.ops import unary_union
from shapely.validation import make_valid

METODOLOGIA = Path(__file__).resolve().parents[3]
COBERTURA = METODOLOGIA / "Cobertura"
LIMITES = METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
SALIDA = METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "cobertura4g_periurbanas.gpkg"
MARGEN_M = 1500  # zona de trabajo: parroquias + 1.5 km (paso 1.4 del roadmap)

NIVEL = {-100: "alta", -120: "media", -140: "baja"}
LEYENDA_CNT = {  # CNT solo da el nivel como texto
    "Nivel de señal alto": -100,
    "Nivel de señal medio": -120,
    "Nivel de señal bajo": -140,
}

FUENTES = {
    "claro": {
        "ruta": COBERTURA / "CONECEL" / "LTE JULIO 2026" / "AZUAY LTE" / "AZUAY SHAPE"
        / "AZUAY LTE JUNIO 2026_region.shp",
        "fecha_corte": "2026-06",
    },
    "movistar": {
        "ruta": COBERTURA / "OTECEL" / "3. LTE" / "1. Azuay" / "1. Azuay Cobertura LTE Semestre I 2026.shp",
        "fecha_corte": "2026-S1",
    },
    "cnt": {
        "ruta": COBERTURA / "CNT" / "4G" / "PROVINCIAS" / "1. AZUAY" / "SHP" / "01.shp",
        "fecha_corte": "2025-01",
    },
}


def leer_umbrales(operadora, capa):
    """Devuelve la capa con una columna numérica ``umbral_dbm`` común a las tres operadoras."""
    if operadora == "claro":
        capa["umbral_dbm"] = capa["Float"].astype(int)
    elif operadora == "movistar":
        capa["umbral_dbm"] = capa["THRESHOLD"].astype(int)
    else:
        capa = capa[capa["LEYENDA"] != "Sin cobertura 4G"].copy()   # no es un nivel de señal
        capa["umbral_dbm"] = capa["LEYENDA"].map(LEYENDA_CNT)
        if capa["umbral_dbm"].isna().any():
            raise ValueError(f"Leyenda de CNT no reconocida: {capa['LEYENDA'].unique()}")
    return capa[["umbral_dbm", "geometry"]]


def a_bandas(capa):
    """Polígonos anidados o disjuntos → bandas disjuntas (alta, media, baja)."""
    capa = capa.to_crs(32717).sort_values("umbral_dbm", ascending=False)  # del más fuerte al más débil
    filas, mas_fuertes = [], None
    for _, fila in capa.iterrows():
        poligono = force_2d(make_valid(fila.geometry))     # repara y quita la Z que trae Claro
        banda = poligono if mas_fuertes is None else poligono.difference(mas_fuertes)
        mas_fuertes = poligono if mas_fuertes is None else unary_union([mas_fuertes, poligono])
        umbral = int(fila["umbral_dbm"])
        filas.append({"nivel": NIVEL[umbral], "umbral_dbm": umbral, "geometry": banda})
    return gpd.GeoDataFrame(filas, geometry="geometry", crs=32717)


def solo_poligonos(capa):
    """make_valid y el recorte pueden dejar líneas o puntos sueltos: se descartan."""
    capa = capa.explode(index_parts=False)
    capa = capa[capa.geom_type.isin(["Polygon", "MultiPolygon"])]
    return capa.dissolve(by=["nivel", "umbral_dbm"], as_index=False).sort_values("umbral_dbm", ascending=False)


def comprobar(nombre, bandas, huella):
    """Controles 3 y 4 del rombo de la Etapa 1: bandas disjuntas y completas."""
    for a, b in combinations(bandas.geometry, 2):
        assert a.intersection(b).area < 1, f"{nombre}: dos bandas se solapan"
    diferencia = abs(bandas.union_all().area - huella.area)
    assert diferencia < 1e-6 * huella.area + 1, f"{nombre}: las bandas no cubren la huella"


def main():
    SALIDA.unlink(missing_ok=True)
    limite = gpd.read_file(LIMITES).to_crs(32717)
    parroquias = limite.union_all()
    zona = limite.buffer(MARGEN_M).union_all()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)

    porcentajes = []
    print(f"{'operadora':<9} {'nivel':<6} {'Azuay km²':>10} {'% zona':>11}")
    for operadora, fuente in FUENTES.items():
        original = gpd.read_file(fuente["ruta"])
        capa = leer_umbrales(operadora, original)
        bandas = solo_poligonos(a_bandas(capa))
        huella = unary_union([make_valid(g) for g in capa.to_crs(32717).geometry])
        comprobar(operadora, bandas, huella)

        for _, b in bandas.iterrows():
            print(f"{operadora:<9} {b['nivel']:<6} {b.geometry.area / 1e6:>10.1f} "
                  f"{100 * b.geometry.intersection(parroquias).area / parroquias.area:>10.1f}%")
        print(f"{operadora:<9} {'huella':<6} {huella.area / 1e6:>10.1f} "
              f"{100 * huella.intersection(parroquias).area / parroquias.area:>10.1f}%")

        # % de cada parroquia cubierto por banda y por la huella.
        for _, p in limite.iterrows():
            fila = {"operadora": operadora, "parroquia": p.parroquia}
            for _, b in bandas.iterrows():
                fila[f"pct_{b['nivel']}"] = round(100 * b.geometry.intersection(p.geometry).area / p.geometry.area, 1)
            fila["pct_huella"] = round(100 * huella.intersection(p.geometry).area / p.geometry.area, 1)
            porcentajes.append(fila)

        recorte = solo_poligonos(gpd.clip(bandas, zona))
        recorte.insert(0, "operadora", operadora)
        recorte.insert(1, "fecha_corte", fuente["fecha_corte"])
        recorte.to_file(SALIDA, layer=f"cobertura4g_{operadora}", driver="GPKG")

    porcentajes = pd.DataFrame(porcentajes)
    porcentajes.to_csv(SALIDA.with_name(SALIDA.stem + "_por_parroquia.csv"), index=False, encoding="utf-8-sig")
    print(porcentajes.to_string(index=False))
    print(f"\nGuardado en {SALIDA.relative_to(METODOLOGIA)} y {SALIDA.stem}_por_parroquia.csv")


if __name__ == "__main__":
    main()
