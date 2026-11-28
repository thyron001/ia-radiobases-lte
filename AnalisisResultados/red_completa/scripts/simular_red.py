"""Simula con la herramienta ITM la red LTE completa de Claro (A y los tres B) en la grilla común.

Cada celda usa la frecuencia de su banda. La pérdida de propagación se calcula una vez por sitio, altura de
antena y frecuencia, y se reutiliza en todas las celdas y escenarios que la comparten. En cada punto la RSRP
es la del mejor servidor entre todas las celdas, de cualquier banda.

Salidas en red_completa/resultados/simulaciones/:
    cobertura_<A|S2|S3|S4>.csv   lat, lon, rsrp_dbm (sin calibrar), mejor_unidad, mejor_sitio, banda_mhz
    sitios_<A|S2|S3|S4>.npz      RSRP del mejor servidor de cada sitio (sitios × puntos), para estabilidad
    parametros.json              parámetros de ITM y supuestos

Uso (desde la raíz del repositorio, después de definir_red.py; tarda unos minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\red_completa\\scripts\\simular_red.py
"""
import json
import math
import time

import numpy as np
import pandas as pd

from red import FRECUENCIA_MHZ, RED_ITM, RES_SIM, ci, comun, ruta_cobertura, ruta_sitios, ruta_unidades


def rsrp_celdas(u, lats, lons, itm, relieve, cache):
    """RSRP (dBm) de cada celda en cada punto (celdas × puntos)."""
    p_re = u.potencia_dbm.values - 10 * math.log10(ci.SUBPORTADORAS)
    r = np.full((len(u), len(lats)), -np.inf, dtype=np.float32)
    for k, c in enumerate(u.itertuples()):
        clave = (round(c.lat, 6), round(c.lon, 6), float(c.altura_antena_m), float(c.f_mhz))
        if clave not in cache:
            t0 = time.time()
            cache[clave] = ci.perdidas_sitio(itm, relieve, c.lat, c.lon, float(c.altura_antena_m), lats, lons,
                                             dict(RED_ITM, f_mhz=float(c.f_mhz)))
            print(f"   {c.sitio:6s} {c.f_mhz:7.1f} MHz, {c.altura_antena_m:5.1f} m  ({time.time() - t0:.1f} s; "
                  f"{len(cache)} perfiles)", flush=True)
        s = cache[clave]
        v = (p_re[k] - ci.PERDIDA_LINEA_DB + c.ganancia_dbi + ci.G_RX_DBI
             - ci.atenuacion_h(s["rumbo_deg"] - c.azimut_deg)
             - (ci.atenuacion_v(s["elevacion_deg"]) if RED_ITM["diagrama_vertical"] else 0.0)
             - s["perdida_db"])
        r[k] = np.where(np.isnan(v), -np.inf, v)
    return r


def main():
    RES_SIM.mkdir(parents=True, exist_ok=True)
    g = comun.leer_rm(comun.grilla_rm("A"))
    lat, lon = g.lat.values, g.lon.values
    todas = pd.concat([pd.read_csv(ruta_unidades(e)) for e in comun.ESCENARIOS])
    relieve = ci.Relieve(min(lat.min(), todas.lat.min()), max(lat.max(), todas.lat.max()),
                         min(lon.min(), todas.lon.min()), max(lon.max(), todas.lon.max()))
    itm = ci.ITM()
    cache = {}
    for esc in comun.ESCENARIOS:
        t0 = time.time()
        u = pd.read_csv(ruta_unidades(esc))
        print(f"== {esc}: {u.sitio.nunique()} sitios, {len(u)} celdas", flush=True)
        r = rsrp_celdas(u, lat, lon, itm, relieve, cache)
        mejor = np.argmax(r, axis=0)
        valor = r[mejor, np.arange(len(lat))].astype(float)
        valor[~np.isfinite(valor)] = np.nan
        pd.DataFrame({"lat": lat, "lon": lon, "rsrp_dbm": np.round(valor, 2), "mejor_unidad": u.unidad.values[mejor],
                      "mejor_sitio": u.sitio.values[mejor], "banda_mhz": u.banda_mhz.values[mejor]}).to_csv(
            ruta_cobertura(esc), index=False, encoding="utf-8")
        sitios = u.sitio.unique()
        por_sitio = np.vstack([r[(u.sitio == s).values].max(axis=0) for s in sitios])
        np.savez_compressed(ruta_sitios(esc), rsrp=por_sitio, sitio=sitios)
        print(f"   RSRP mediana {np.nanmedian(valor):.1f} dBm ({time.time() - t0:.0f} s)", flush=True)

    (RES_SIM / "parametros.json").write_text(json.dumps({
        "configuracion": "original", "red": RED_ITM, "frecuencia_mhz_por_banda": FRECUENCIA_MHZ,
        "subportadoras": ci.SUBPORTADORAS, "ancho_banda_supuesto_mhz": 10, "perdida_linea_db": ci.PERDIDA_LINEA_DB,
        "altura_receptor_m": ci.H_RX, "ganancia_receptor_dbi": ci.G_RX_DBI,
        "diagrama": {"phi_3db": ci.PHI_3DB, "a_m": ci.A_M, "vertical": RED_ITM["diagrama_vertical"]},
        "paso_perfil_m": ci.PASO_PERFIL}, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
