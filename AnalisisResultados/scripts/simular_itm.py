"""Simula con la herramienta ITM el Escenario A y los tres Escenarios B, en la grilla de Radio Mobile.

Para cada escenario lee los sectores de Radio Mobile (unidades_A.csv o unidades_B.csv) y calcula la
RSRP del mejor sector en cada punto de la grilla de A (cobertura_A.txt). La pérdida de cada sitio se
calcula una sola vez y se reutiliza en todos los escenarios donde aparece.

Salidas en resultados/simulaciones/:
    cobertura_<A|S2|S3|S4>_itm.csv   lat, lon, rsrp_dbm (sin calibrar), mejor_unidad
    parametros_itm.json              parámetros con los que se corrió ITM

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\scripts\\simular_itm.py
"""
import json
import sys
import time

import numpy as np
import pandas as pd

from comun import ANALISIS, ESCENARIOS, SIMULACIONES, grilla_rm, leer_rm, ruta_itm, unidades

sys.path.insert(0, str(ANALISIS / "herramienta_itm" / "scripts"))
import cobertura_itm as ci  # noqa: E402


def main():
    SIMULACIONES.mkdir(parents=True, exist_ok=True)
    g = leer_rm(grilla_rm("A"))
    lat, lon = g.lat.values, g.lon.values
    todas = pd.concat([unidades(e) for e in ESCENARIOS])
    relieve = ci.Relieve(min(lat.min(), todas.lat.min()), max(lat.max(), todas.lat.max()),
                         min(lon.min(), todas.lon.min()), max(lon.max(), todas.lon.max()))
    itm = ci.ITM()
    cache = {}
    for esc, info in ESCENARIOS.items():
        t0 = time.time()
        u = unidades(esc)
        r, mejor = ci.rsrp_unidades(u, lat, lon, itm, relieve, cache)
        pd.DataFrame({"lat": lat, "lon": lon, "rsrp_dbm": np.round(r, 2),
                      "mejor_unidad": u.unidad.values[mejor]}).to_csv(ruta_itm(esc), index=False, encoding="utf-8")
        print(f"{info['nombre']:12s} {u.sitio.nunique()} sitios, {len(u):2d} sectores, {len(g)} puntos, "
              f"RSRP mediana {np.nanmedian(r):7.1f} dBm  ({time.time() - t0:.1f} s)")

    parametros = {"red": ci.RED, "subportadoras": ci.SUBPORTADORAS, "perdida_linea_db": ci.PERDIDA_LINEA_DB,
                  "altura_receptor_m": ci.H_RX, "ganancia_receptor_dbi": ci.G_RX_DBI,
                  "diagrama": {"phi_3db": ci.PHI_3DB, "a_m": ci.A_M, "theta_3db": ci.THETA_3DB, "sla_v": ci.SLA_V},
                  "paso_perfil_m": ci.PASO_PERFIL, "radio_tierra_efectiva_m": round(ci.radio_efectivo(), 0),
                  "relieve": str(ci.DEM_HGT.relative_to(ci.RAIZ))}
    (SIMULACIONES / "parametros_itm.json").write_text(json.dumps(parametros, indent=1, ensure_ascii=False),
                                                     encoding="utf-8")


if __name__ == "__main__":
    main()
