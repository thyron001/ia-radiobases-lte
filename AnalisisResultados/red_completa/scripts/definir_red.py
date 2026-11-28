"""Red LTE completa de Claro para el Escenario A y los tres Escenarios B.

Lee los formularios oficiales de CONECEL (junio de 2026), los mismos que usa el pipeline
(Metodologia/pipeline/00_preparacion/scripts/extraer_radiobases_lte.py, del que se reutilizan las
funciones de lectura sin modificarlo):
  - Formulario_RNE-1A_ESTRUCTURAS: coordenadas de cada estructura;
  - SMA_RT_008_2 (hoja LTE): celdas LTE en operación (sitio, banda, sector, Cell ID);
  - Formato_RFE-1A: azimut, ganancia, altura base-antena y potencia de cada celda.

Escenario A: todas las celdas LTE de Claro de los sitios que están dentro de la grilla común o hasta
MARGEN_KM fuera de ella. Una celda = una unidad. Las celdas sin datos en el RFE-1A se dejan fuera y se
informan.

Escenarios B: A más los sectores de los sitios recomendados de cada sesión, con la misma configuración
que en Radio Mobile (700 MHz, 3 sectores, 16 dBi, 25 m, 43 dBm; Metodologia/RadioMobile/RM_sesion*/
escenario_B/unidades_B.csv).

Salidas en red_completa/resultados/red/:
    unidades_<A|S2|S3|S4>.csv   unidad, sitio, origen, banda, f_mhz, lat, lon, altura, azimut, ganancia, potencia
    sitios.csv                  un sitio por fila con sus bandas y número de celdas
    celdas_sin_rfe.csv          celdas en operación sin datos de antena en el RFE-1A

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\red_completa\\scripts\\definir_red.py
"""
import sys

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from red import FRECUENCIA_MHZ, MARGEN_KM, RES_RED, comun, ruta_unidades

sys.path.insert(0, str(comun.METODOLOGIA / "pipeline" / "00_preparacion" / "scripts"))
import extraer_radiobases_lte as ext  # noqa: E402

COLUMNAS = ["unidad", "sitio", "origen", "banda_mhz", "f_mhz", "lat", "lon", "altura_antena_m", "azimut_deg",
            "ganancia_dbi", "potencia_dbm"]


def red_claro():
    est = ext.estructuras_claro().dropna(subset=["lat", "lon"]).drop_duplicates("codigo")
    cel = ext.celdas(ext.RB / "CONECEL" / "SMA_RT_008_2_INFORMACION_DE_RADIOBASES_DEL_SMA_EN_OPERACION_2DO_"
                     "TRIMESTRE_2026_v2.xlsx", "SMA-RT-008.2 LTE", 6)
    rfe = ext.rfe_claro()

    g = comun.leer_rm(comun.grilla_rm("A"))
    grilla = gpd.GeoSeries([box(g.lon.min(), g.lat.min(), g.lon.max(), g.lat.max())], crs=4326).to_crs(comun.UTM)
    zona = grilla.buffer(MARGEN_KM * 1000).iloc[0]
    pts = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est.lon, est.lat), crs=4326).to_crs(comun.UTM)
    pts = pts[pts.within(zona)].set_index("codigo")

    cel = cel[cel.codigo.isin(pts.index)].merge(rfe.drop_duplicates(["codigo", "cell_id"]),
                                                on=["codigo", "cell_id"], how="left")
    falta = cel[["azimut_deg", "ganancia_dbi", "altura_antena_m", "potencia_dbm"]].isna().any(axis=1)
    cel[falta].to_csv(RES_RED / "celdas_sin_rfe.csv", index=False, encoding="utf-8")
    # Altura base-antena por debajo de 0,5 m (el mínimo de ITM): en el RFE-1A son celdas con 0 m, azimut 0°
    # y 7 dBi, probablemente interiores. ITM no las puede calcular, así que se dejan fuera y se informan.
    baja = ~falta & (cel.altura_antena_m < 0.5)
    cel[baja].to_csv(RES_RED / "celdas_altura_cero.csv", index=False, encoding="utf-8")
    cel = cel[~falta & ~baja & cel.banda_mhz.isin(FRECUENCIA_MHZ.keys())]

    u = pd.DataFrame({
        "unidad": cel.codigo + " " + cel.cell_id.astype(str), "sitio": cel.codigo, "origen": "claro",
        "banda_mhz": cel.banda_mhz.astype(int), "f_mhz": cel.banda_mhz.map(FRECUENCIA_MHZ),
        "lat": cel.codigo.map(pts.lat), "lon": cel.codigo.map(pts.lon),
        "altura_antena_m": cel.altura_antena_m, "azimut_deg": cel.azimut_deg, "ganancia_dbi": cel.ganancia_dbi,
        "potencia_dbm": cel.potencia_dbm,
    })
    sitios = u.groupby("sitio").agg(nombre=("sitio", lambda s: pts.loc[s.iloc[0], "nombre"]),
                                    lat=("lat", "first"), lon=("lon", "first"), celdas=("unidad", "size"),
                                    bandas=("banda_mhz", lambda b: "/".join(map(str, sorted(b.unique())))),
                                    altura_max_m=("altura_antena_m", "max"))
    sitios["dentro_grilla"] = pts.loc[sitios.index].within(grilla.iloc[0]).values
    sitios["parroquia"] = pts.loc[sitios.index, "parroquia"].values
    return u[COLUMNAS].sort_values(["sitio", "banda_mhz", "azimut_deg"]), sitios, int(falta.sum())


def main():
    RES_RED.mkdir(parents=True, exist_ok=True)
    a, sitios, sin_rfe = red_claro()
    a.to_csv(ruta_unidades("A"), index=False, encoding="utf-8")
    sitios.to_csv(RES_RED / "sitios.csv", encoding="utf-8")
    print(f"Escenario A: {a.sitio.nunique()} sitios, {len(a)} celdas "
          f"({sitios.dentro_grilla.sum()} sitios dentro de la grilla); {sin_rfe} celdas sin RFE-1A fuera")
    print(a.banda_mhz.value_counts().sort_index().to_string())
    for s in comun.SESIONES:
        r = comun.unidades(s)
        r = r[r.origen != "claro"]
        nuevos = pd.DataFrame({"unidad": r.unidad, "sitio": r.sitio, "origen": r.origen, "banda_mhz": 700,
                               "f_mhz": FRECUENCIA_MHZ[700], "lat": r.lat, "lon": r.lon,
                               "altura_antena_m": r.altura_antena_m, "azimut_deg": r.azimut_deg,
                               "ganancia_dbi": r.ganancia_dbi, "potencia_dbm": r.potencia_dbm})
        b = pd.concat([a, nuevos[COLUMNAS]], ignore_index=True)
        b.to_csv(ruta_unidades(s), index=False, encoding="utf-8")
        print(f"Escenario B {s}: + {nuevos.sitio.nunique()} sitios recomendados ({len(nuevos)} sectores)")


if __name__ == "__main__":
    main()
