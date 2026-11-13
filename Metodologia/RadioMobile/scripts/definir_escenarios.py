"""Unidades (sectores) de Radio Mobile para el Escenario A y los tres Escenarios B.

Escenario A (común): las radiobases de Claro dentro de El Valle con celdas LTE de 700 MHz,
un sector = una unidad, con el azimut, la ganancia, la altura y la potencia del formulario
RFE-1A de CONECEL (junio 2026). S3825 (ELVALLE) no tiene 700 MHz y queda fuera de esta red.

Escenario B (uno por sesión): A + los sitios recomendados en El Valle por la simulación S16 de
cada sesión. Como no tienen operadora, se les da la configuración típica de Claro en El Valle
a 700 MHz: 3 sectores a 0/120/240°, panel de 16 dBi a 25 m, 43 dBm.

La cota de cada unidad se toma de las teselas .hgt (dem/), las mismas que usa Radio Mobile.

Salidas:
    RadioMobile/escenario_A_actual/unidades_A.csv
    RadioMobile/RM_sesion*/escenario_B/unidades_B.csv

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\RadioMobile\\scripts\\definir_escenarios.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RADIOMOBILE = Path(__file__).resolve().parents[1]
METODOLOGIA = RADIOMOBILE.parent
RFE = METODOLOGIA / "Ubicaciones de Radiobase" / "CONECEL" / "Formato_RFE-1A Radiobases_Junio_2026_v2.xlsx"
RADIOBASES = METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.csv"
SESIONES = {
    "RM_sesion2_modelo_final_S16": "sesion_2_modelo_final_S16",
    "RM_sesion3_fuera_de_bloque": "sesion_3_fuera_de_bloque",
    "RM_sesion4_sin_distancias": "sesion_4_sin_distancias",
}
PARROQUIA = "El Valle"
BANDA = 700
# Configuración genérica de los sitios recomendados.
REC_AZIMUTS = (0, 120, 240)
REC_GANANCIA_DBI = 16.0
REC_ALTURA_M = 25.0
REC_POTENCIA_DBM = 43.0

COLUMNAS = ["unidad", "sitio", "origen", "lat", "lon", "cota_m", "altura_antena_m",
            "azimut_deg", "ganancia_dbi", "potencia_dbm"]


def cota(lat, lon):
    """Elevación del nodo .hgt más cercano."""
    a, o = int(np.floor(lat)), int(np.floor(lon))
    nombre = f"{'S' if a < 0 else 'N'}{abs(a):02d}{'W' if o < 0 else 'E'}{abs(o):03d}.hgt"
    z = np.memmap(RADIOMOBILE / "dem" / nombre, dtype=">i2", mode="r", shape=(3601, 3601))
    return float(z[round((a + 1 - lat) * 3600), round((lon - o) * 3600)])


def escenario_a():
    rb = pd.read_csv(RADIOBASES)
    claro = rb[(rb.operadora == "claro") & (rb.parroquia_zona == PARROQUIA)].set_index("codigo")

    rfe = pd.read_excel(RFE, header=None, skiprows=9)
    rfe = rfe[[1, 2, 3, 4, 7, 11, 12, 13, 15]]
    rfe.columns = ["nombre", "banda", "tecnologia", "sector", "codigo", "azimut_deg",
                   "ganancia_dbi", "altura_antena_m", "potencia_dbm"]
    rfe = rfe[(rfe.tecnologia == "LTE") & (rfe.banda.astype(str) == str(BANDA)) & rfe.codigo.isin(claro.index)]

    filas = []
    for r in rfe.sort_values(["codigo", "azimut_deg"]).itertuples():
        sitio = claro.loc[r.codigo]
        filas.append({"unidad": f"{r.codigo} {int(r.azimut_deg):03d}", "sitio": r.codigo,
                      "origen": "claro", "lat": sitio.lat, "lon": sitio.lon,
                      "cota_m": cota(sitio.lat, sitio.lon), "altura_antena_m": float(r.altura_antena_m),
                      "azimut_deg": float(r.azimut_deg), "ganancia_dbi": float(r.ganancia_dbi),
                      "potencia_dbm": float(r.potencia_dbm)})
    sin_banda = sorted(set(claro.index) - set(rfe.codigo))
    if sin_banda:
        print(f"  sin LTE {BANDA} MHz (fuera del escenario): {', '.join(sin_banda)}")
    return pd.DataFrame(filas, columns=COLUMNAS)


def recomendados(sesion):
    s = pd.read_csv(METODOLOGIA / "pipeline" / sesion / "salidas" / "sitios_recomendados.csv")
    s = s[s.parroquia == PARROQUIA]
    filas = []
    for r in s.itertuples():
        for az in REC_AZIMUTS:
            filas.append({"unidad": f"R{r.id_celda} {az:03d}", "sitio": f"R{r.id_celda}",
                          "origen": f"recomendado (rango {r.rango})", "lat": r.lat, "lon": r.lon,
                          "cota_m": cota(r.lat, r.lon), "altura_antena_m": REC_ALTURA_M,
                          "azimut_deg": float(az), "ganancia_dbi": REC_GANANCIA_DBI,
                          "potencia_dbm": REC_POTENCIA_DBM})
    return pd.DataFrame(filas, columns=COLUMNAS)


def main():
    a = escenario_a()
    ruta = RADIOMOBILE / "escenario_A_actual" / "unidades_A.csv"
    ruta.parent.mkdir(exist_ok=True)
    a.to_csv(ruta, index=False, encoding="utf-8")
    print(f"Escenario A: {a.sitio.nunique()} sitios, {len(a)} sectores → {ruta.relative_to(RADIOMOBILE)}")
    for carpeta, sesion in SESIONES.items():
        b = pd.concat([a, recomendados(sesion)], ignore_index=True)
        ruta = RADIOMOBILE / carpeta / "escenario_B" / "unidades_B.csv"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        b.to_csv(ruta, index=False, encoding="utf-8")
        nuevos = b[b.origen != "claro"].sitio.unique()
        print(f"{carpeta}: A + {len(nuevos)} sitios ({', '.join(nuevos)}), {len(b)} sectores")


if __name__ == "__main__":
    main()
