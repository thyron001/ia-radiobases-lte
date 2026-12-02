"""Simula con la herramienta ITM el Escenario A y los tres Escenarios B a 850 MHz, en la grilla común, con cada
configuración de CONFIG_ITM (comun.py).

Para cada escenario lee los sectores (radiomobile/escenario_*/unidades_*.csv, los mismos de Radio Mobile) y
calcula la RSRP del mejor sector en cada punto de la grilla. La pérdida de cada sitio se calcula una sola vez
por configuración y se reutiliza en todos los escenarios donde aparece.

Salidas en resultados/simulaciones/itm_<configuración>/:
    cobertura_<A|S2|S3|S4>.csv   lat, lon, rsrp_dbm (sin calibrar), mejor_unidad
    sectores_<A|S2|S3|S4>.npz    RSRP de cada sector (para los mapas degradados de estabilidad.py)
    parametros.json              parámetros con los que se corrió ITM

Uso (desde la raíz del repositorio, después de definir_escenarios.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\scripts\\simular_itm.py [config ...]
"""
import json
import sys
import time

import numpy as np
import pandas as pd

from comun import CONFIG_ITM, ESCENARIOS, V850, grilla, ruta_itm, ruta_matriz_itm, unidades

sys.path.insert(0, str(V850 / "herramienta_itm" / "scripts"))
import cobertura_itm as ci  # noqa: E402


def main():
    configs = sys.argv[1:] or list(CONFIG_ITM)
    g = grilla()
    lat, lon = g.lat.values, g.lon.values
    todas = pd.concat([unidades(e) for e in ESCENARIOS])
    relieve = ci.Relieve(min(lat.min(), todas.lat.min()), max(lat.max(), todas.lat.max()),
                         min(lon.min(), todas.lon.min()), max(lon.max(), todas.lon.max()))
    itm = ci.ITM()
    for c in configs:
        red = dict(ci.RED, **CONFIG_ITM[c]["cambios"])
        ruta_itm("A", c).parent.mkdir(parents=True, exist_ok=True)
        cache = {}
        print(f"== {c}: {CONFIG_ITM[c]['nombre']}", flush=True)
        for esc, info in ESCENARIOS.items():
            t0 = time.time()
            u = unidades(esc)
            r, mejor, m = ci.rsrp_unidades(u, lat, lon, itm, relieve, cache, red, matriz=True)
            pd.DataFrame({"lat": lat, "lon": lon, "rsrp_dbm": np.round(r, 2),
                          "mejor_unidad": u.unidad.values[mejor]}).to_csv(ruta_itm(esc, c), index=False,
                                                                          encoding="utf-8")
            np.savez_compressed(ruta_matriz_itm(esc, c), rsrp=m.astype(np.float32), unidad=u.unidad.values,
                                sitio=u.sitio.values, lat=u.lat.values, lon=u.lon.values)
            print(f"   {info['nombre']:12s} {u.sitio.nunique()} sitios, {len(u):2d} sectores, {len(g)} puntos, "
                  f"RSRP mediana {np.nanmedian(r):7.1f} dBm  ({time.time() - t0:.1f} s)", flush=True)
        parametros = {"configuracion": c, "nombre": CONFIG_ITM[c]["nombre"], "red": red,
                      "subportadoras": ci.SUBPORTADORAS, "perdida_linea_db": ci.PERDIDA_LINEA_DB,
                      "altura_receptor_m": ci.H_RX, "ganancia_receptor_dbi": ci.G_RX_DBI,
                      "diagrama": {"phi_3db": ci.PHI_3DB, "a_m": ci.A_M, "theta_3db": ci.THETA_3DB,
                                   "sla_v": ci.SLA_V, "vertical": red["diagrama_vertical"]},
                      "paso_perfil_m": ci.PASO_PERFIL, "radio_tierra_efectiva_m": round(ci.radio_efectivo(red["n0"])),
                      "relieve": str(ci.DEM_HGT.relative_to(ci.RAIZ))}
        (ruta_itm("A", c).parent / "parametros.json").write_text(json.dumps(parametros, indent=1, ensure_ascii=False),
                                                               encoding="utf-8")


if __name__ == "__main__":
    main()
