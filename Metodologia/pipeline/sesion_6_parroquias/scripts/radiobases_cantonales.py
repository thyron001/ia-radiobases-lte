"""Radiobases LTE (Claro, Movistar, CNT) de todo el cantón Cuenca + 5 km, con la parroquia GAD de cada sitio.

Reutiliza las funciones de lectura de 00_preparacion/scripts/extraer_radiobases_lte.py (sin modificarlo): mismas
tablas de estructuras y celdas LTE de la ARCOTEL, mismo criterio «sitio = estructura con al menos una celda LTE».
Solo cambia la zona de corte: las 22 parroquias rurales y la ciudad (límites del GAD) + 5 km, para incluir las
torres de las parroquias candidatas. Comprueba que las 11 parroquias actuales dan las mismas torres que la sesión 5.

Salida: datos/radiobases_lte_canton.gpkg (capa ``sitios``) y .csv.
Uso:  python radiobases_cantonales.py
"""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "00_preparacion" / "scripts"))
import extraer_radiobases_lte as er  # noqa: E402

METODOLOGIA = er.METODOLOGIA
LIMITES_GAD = METODOLOGIA / "Poblacion Periurbana" / "fuentes" / "ide_cuenca" / "dgpt_limites_limite_parroquias_rurales.geojson"
SALIDA = Path(__file__).resolve().parents[1] / "datos" / "radiobases_lte_canton"


def main():
    gad = gpd.read_file(LIMITES_GAD).to_crs(32717)
    gad["parroquia_gad"] = gad.dpa_despar.str.title().replace({"Valle": "El Valle", "Sayausi": "Sayausí", "Banos": "Baños",
                                                                "San Joaquin": "San Joaquín", "Victoria Del Portete": "Victoria del Portete"})
    zona = gad.union_all().buffer(er.MARGEN_M)
    fuentes = {
        "claro": (er.estructuras_claro(), er.celdas(
            er.RB / "CONECEL" / "SMA_RT_008_2_INFORMACION_DE_RADIOBASES_DEL_SMA_EN_OPERACION_2DO_TRIMESTRE_2026_v2.xlsx",
            "SMA-RT-008.2 LTE", 6)),
        "movistar": (er.estructuras_movistar(), er.celdas(er.RB / "OTECEL" / "SMA-RT-008 2 Junio 2026.xlsb", 0, 6)),
        "cnt": (er.estructuras_cnt(), er.celdas(er.RB / "CNT" / "Radio estaciones base SMA-RT-008.2 4G Abr-Jun2026.xlsx", 0, 6)),
    }
    out = []
    for op, (est, cel) in fuentes.items():
        est = est.dropna(subset=["lat", "lon"]).drop_duplicates("codigo")
        pts = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est.lon, est.lat), crs=4326).to_crs(32717)
        pts = pts[pts.within(zona)]
        pts = pts[pts.codigo.isin(cel.codigo)]            # solo sitios con LTE
        pts.insert(0, "operadora", op)
        out.append(pts[["operadora", "codigo", "nombre", "parroquia", "lat", "lon", "altura_estructura_m", "geometry"]])
        print(f"{op:<9} sitios LTE en el cantón + 5 km: {len(pts)}")
    s = pd.concat(out, ignore_index=True)
    s = gpd.GeoDataFrame(s, geometry="geometry", crs=32717)
    j = gpd.sjoin(s, gad[["parroquia_gad", "geometry"]], predicate="within", how="left")
    s["parroquia_gad"] = j.parroquia_gad.reindex(s.index).fillna("fuera")
    s["x"], s["y"] = s.geometry.x.round(1), s.geometry.y.round(1)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.with_suffix(".gpkg").unlink(missing_ok=True)
    s.to_file(SALIDA.with_suffix(".gpkg"), layer="sitios", driver="GPKG")
    s.drop(columns="geometry").to_csv(SALIDA.with_suffix(".csv"), index=False, encoding="utf-8-sig")
    print(s.groupby("parroquia_gad").size().to_string())
    # control: mismas torres que la sesión 5 en las 11 parroquias
    viejo = gpd.read_file(RAIZ / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg", layer="sitios")
    viejo = viejo[viejo.parroquia_zona != "fuera"]
    nuevo = s[s.parroquia_gad.isin(viejo.parroquia_zona.unique())]
    print("control: sitios en las 11 parroquias sesión 5 =", len(viejo), "| aquí =", len(nuevo),
          "| códigos que faltan:", sorted(set(viejo.operadora + viejo.codigo) - set(nuevo.operadora + nuevo.codigo)))


if __name__ == "__main__":
    main()
