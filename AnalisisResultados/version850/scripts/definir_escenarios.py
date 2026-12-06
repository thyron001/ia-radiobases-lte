"""Grilla común, red LTE completa de Claro y unidades de los Escenarios A y B a 850 MHz.

Fuentes oficiales de CONECEL (junio de 2026), leídas con las funciones de
Metodologia/pipeline/00_preparacion/scripts/extraer_radiobases_lte.py (sin modificarlo):
  - Formulario_RNE-1A_ESTRUCTURAS: coordenadas de cada estructura;
  - SMA_RT_008_2 (hoja LTE): celdas LTE en operación (sitio, banda, sector, Cell ID);
  - Formato_RFE-1A: azimut, ganancia, altura base-antena y potencia de cada celda.

Escenario A (Radio Mobile y Python): las celdas de 850 MHz de los tres sitios de Claro en El Valle
(S1394, S2680 y S3825), un sector = una unidad.

Escenarios B (uno por sesión): A más los sitios recomendados en El Valle por la simulación S16 de cada sesión.
Para Claro (sitios_recomendados_claro.csv: déficit 4G de Claro y a más de 1 km de toda radiobase de
Claro). Se les da la configuración típica de Claro en El Valle a 850 MHz: 3 sectores a
0/120/240°, panel de 16 dBi a 25 m, 43 dBm.

Red completa (solo Python): todas las celdas LTE de Claro (todas las bandas) de los sitios dentro de la grilla o
hasta MARGEN_KM fuera de ella; en los B, más los mismos sectores recomendados a 850 MHz.

Grilla: los 10 000 puntos de la cobertura cartesiana de Radio Mobile sobre el mapa de El Valle (centro
−2.946014, −78.968315; 500 × 500 píxeles, 15 km; tamaño del dibujo 5). Esa grilla depende solo del mapa y del
tamaño del dibujo, no de la red ni de la frecuencia, así que se toman las coordenadas de una cobertura ya
exportada sobre ese mapa (Metodologia/RadioMobile/escenario_A_actual/cobertura_A.txt; solo lat y lon).
comparacion_A.py verifica que las coberturas a 850 MHz caen en los mismos puntos.

Salidas:
    resultados/grilla.csv
    radiomobile/escenario_A/unidades_A.csv, radiomobile/escenario_B_sesion*/unidades_B.csv
    resultados/red/unidades_red_<A|S2|S3|S4>.csv, sitios.csv, celdas_sin_rfe.csv, celdas_altura_cero.csv

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\scripts\\definir_escenarios.py
"""
import sys

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from comun import (BANDA_MHZ, ESCENARIOS, F_MHZ, GRILLA, METODOLOGIA, RES_RED, SESIONES, SITIOS_A, UTM, leer_rm,
                   ruta_unidades)

sys.path.insert(0, str(METODOLOGIA / "pipeline" / "00_preparacion" / "scripts"))
sys.path.insert(0, str(METODOLOGIA / "RadioMobile" / "scripts"))
import extraer_radiobases_lte as ext  # noqa: E402
from definir_escenarios import cota  # noqa: E402  (elevación del .hgt, la misma que usa Radio Mobile)

GRILLA_RM = METODOLOGIA / "RadioMobile" / "escenario_A_actual" / "cobertura_A.txt"
PARROQUIA = "El Valle"
MARGEN_KM = 10  # red completa: sitios hasta 10 km fuera de la grilla
# Frecuencia de cada banda (centro del enlace de bajada) para la red completa.
FRECUENCIA_MHZ = {700: 780.5, 850: 881.5, 1700: 2132.5, 1900: 1960.0}
# Configuración genérica de los sitios recomendados.
REC_AZIMUTS = (0, 120, 240)
REC_GANANCIA_DBI = 16.0
REC_ALTURA_M = 25.0
REC_POTENCIA_DBM = 43.0

COL_RM = ["unidad", "sitio", "origen", "lat", "lon", "cota_m", "altura_antena_m", "azimut_deg", "ganancia_dbi",
          "potencia_dbm"]
COL_RED = ["unidad", "sitio", "origen", "banda_mhz", "f_mhz", "lat", "lon", "altura_antena_m", "azimut_deg",
           "ganancia_dbi", "potencia_dbm"]


def red_claro(g):
    """Todas las celdas LTE de Claro con datos de antena, de los sitios hasta MARGEN_KM de la grilla."""
    est = ext.estructuras_claro().dropna(subset=["lat", "lon"]).drop_duplicates("codigo")
    cel = ext.celdas(ext.RB / "CONECEL" / "SMA_RT_008_2_INFORMACION_DE_RADIOBASES_DEL_SMA_EN_OPERACION_2DO_"
                     "TRIMESTRE_2026_v2.xlsx", "SMA-RT-008.2 LTE", 6)
    rfe = ext.rfe_claro()

    caja = gpd.GeoSeries([box(g.lon.min(), g.lat.min(), g.lon.max(), g.lat.max())], crs=4326).to_crs(UTM)
    zona = caja.buffer(MARGEN_KM * 1000).iloc[0]
    pts = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est.lon, est.lat), crs=4326).to_crs(UTM)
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
    sitios["dentro_grilla"] = pts.loc[sitios.index].within(caja.iloc[0]).values
    sitios["parroquia"] = pts.loc[sitios.index, "parroquia"].values
    return u[COL_RED].sort_values(["sitio", "banda_mhz", "azimut_deg"]), sitios, int(falta.sum()), int(baja.sum())


def escenario_a(red):
    """Las celdas de 850 MHz de S1394, S2680 y S3825, en el formato de unidades de Radio Mobile."""
    c = red[red.sitio.isin(SITIOS_A) & (red.banda_mhz == BANDA_MHZ)].sort_values(["sitio", "azimut_deg"])
    assert set(c.sitio) == set(SITIOS_A), f"faltan sitios con {BANDA_MHZ} MHz: {set(SITIOS_A) - set(c.sitio)}"
    return pd.DataFrame({
        "unidad": [f"{s} {int(a):03d}" for s, a in zip(c.sitio, c.azimut_deg)], "sitio": c.sitio.values,
        "origen": "claro", "lat": c.lat.values, "lon": c.lon.values,
        "cota_m": [cota(la, lo) for la, lo in zip(c.lat, c.lon)], "altura_antena_m": c.altura_antena_m.values,
        "azimut_deg": c.azimut_deg.values, "ganancia_dbi": c.ganancia_dbi.values,
        "potencia_dbm": c.potencia_dbm.values}, columns=COL_RM)


def recomendados(sesion):
    s = pd.read_csv(METODOLOGIA / "pipeline" / sesion / "salidas" / "sitios_recomendados_claro.csv")
    s = s[s.parroquia == PARROQUIA]
    filas = []
    for r in s.itertuples():
        for az in REC_AZIMUTS:
            filas.append({"unidad": f"R{r.id_celda} {az:03d}", "sitio": f"R{r.id_celda}",
                          "origen": f"recomendado (rango {r.rango})", "lat": r.lat, "lon": r.lon,
                          "cota_m": cota(r.lat, r.lon), "altura_antena_m": REC_ALTURA_M,
                          "azimut_deg": float(az), "ganancia_dbi": REC_GANANCIA_DBI,
                          "potencia_dbm": REC_POTENCIA_DBM})
    return pd.DataFrame(filas, columns=COL_RM)


def main():
    RES_RED.mkdir(parents=True, exist_ok=True)
    g = leer_rm(GRILLA_RM)[["lat", "lon"]]
    g.to_csv(GRILLA, index=False, encoding="utf-8")
    print(f"Grilla: {len(g)} puntos → {GRILLA.name}")

    red, sitios, sin_rfe, altura_cero = red_claro(g)
    sitios.to_csv(RES_RED / "sitios.csv", encoding="utf-8")
    red.to_csv(RES_RED / "unidades_red_A.csv", index=False, encoding="utf-8")
    print(f"Red completa, A: {red.sitio.nunique()} sitios, {len(red)} celdas ({sitios.dentro_grilla.sum()} sitios "
          f"dentro de la grilla); fuera: {sin_rfe} celdas sin RFE-1A y {altura_cero} con 0 m de altura")

    a = escenario_a(red)
    ruta_unidades("A").parent.mkdir(parents=True, exist_ok=True)
    a.to_csv(ruta_unidades("A"), index=False, encoding="utf-8")
    print(f"Escenario A: {a.sitio.nunique()} sitios, {len(a)} sectores a {BANDA_MHZ} MHz")
    print(a.to_string(index=False))

    for s in SESIONES:
        rec = recomendados(ESCENARIOS[s]["sesion"])
        b = pd.concat([a, rec], ignore_index=True)
        ruta_unidades(s).parent.mkdir(parents=True, exist_ok=True)
        b.to_csv(ruta_unidades(s), index=False, encoding="utf-8")
        nuevos = pd.DataFrame({"unidad": rec.unidad, "sitio": rec.sitio, "origen": rec.origen,
                               "banda_mhz": BANDA_MHZ, "f_mhz": F_MHZ, "lat": rec.lat, "lon": rec.lon,
                               "altura_antena_m": rec.altura_antena_m, "azimut_deg": rec.azimut_deg,
                               "ganancia_dbi": rec.ganancia_dbi, "potencia_dbm": rec.potencia_dbm})
        pd.concat([red, nuevos[COL_RED]], ignore_index=True).to_csv(RES_RED / f"unidades_red_{s}.csv", index=False,
                                                                   encoding="utf-8")
        print(f"{ESCENARIOS[s]['nombre']}: A + {rec.sitio.nunique()} sitios ({', '.join(rec.sitio.unique())}), "
              f"{len(b)} sectores")


if __name__ == "__main__":
    main()
