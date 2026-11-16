"""Cobertura por radiobase con Longley-Rice (ITM) a partir del DEM: reemplazo por código de Radio Mobile.

Para cada radiobase se evalúa una malla de receptores alrededor del sitio. Por cada celda se extrae el
perfil de terreno del DEM (Copernicus 30 m) entre la antena y el receptor y se llama al ITM oficial de
NTIA (C++ compilado a ``lib/itm.dll``, modo punto a punto). Con la pérdida se calcula la potencia
recibida y un RSRP aproximado, y se guarda un GeoTIFF por sitio.

Modelo (supuestos, todos editables por argumentos):
  - ITM punto a punto, clima 2 (continental subtropical), N0 = 301, tierra media (eps 15, sigma 0.005),
    polarización vertical, confiabilidad 50 % / confianza 50 % (mediana).
  - Altura del receptor 1.5 m. Sin clutter (ni edificios ni vegetación): solo terreno.
  - Diagrama horizontal 3GPP de 65 grados (atenuación máxima 25 dB). Sin diagrama vertical ni tilt.
  - RSRP = potencia_max_dbm + ganancia - atenuación_diagrama - pérdida_ITM - 10*log10(12*N_RB).
    (potencia_max_dbm es la potencia total del sector; N_RB = 50 equivale a 10 MHz.)

Uso (desde Metodologia/pipeline):
    .venv\\Scripts\\python.exe sesion_6_cobertura_itm\\scripts\\cobertura_itm.py --codigo S6
    .venv\\Scripts\\python.exe sesion_6_cobertura_itm\\scripts\\cobertura_itm.py --operadora claro --parroquia "El Valle"
"""
import argparse
import ctypes
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin
from scipy.ndimage import map_coordinates

AQUI = Path(__file__).resolve().parent
PIPELINE = AQUI.parents[1]
METODOLOGIA = PIPELINE.parent
DEM = METODOLOGIA / "Topografia Periurbana" / "dem_periurbanas_utm17s_30m.tif"
RADIOBASES = PIPELINE / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.csv"
SALIDAS = AQUI.parent / "salidas"

NODATA = -9999.0
PASO_DEM = 30.0


# ---------------------------------------------------------------- ITM (ctypes)
class ITM:
    """Envoltura mínima de ITM_P2P_CR (confianza/confiabilidad) de la librería NTIA."""

    def __init__(self, dll=AQUI / "lib" / "itm.dll"):
        self.lib = ctypes.CDLL(str(dll))
        f = self.lib.ITM_P2P_CR
        D, I = ctypes.c_double, ctypes.c_int
        f.argtypes = [D, D, ctypes.POINTER(D), I, D, D, I, D, D, I, D, D,
                      ctypes.POINTER(D), ctypes.POINTER(ctypes.c_long)]
        f.restype = I
        self._f = f

    def perdida_db(self, h_tx, h_rx, elev, paso_m, f_mhz, clima=2, n0=301.0, pol=1,
                   eps=15.0, sigma=0.005, mdvar=2, confianza=0.5, confiab=0.5):
        """Pérdida básica de transmisión (dB) para un perfil ``elev`` (m) equiespaciado ``paso_m``."""
        n = len(elev)
        pfl = np.empty(n + 2)
        pfl[0] = n - 1
        pfl[1] = paso_m
        pfl[2:] = elev
        a = ctypes.c_double()
        w = ctypes.c_long()
        rc = self._f(h_tx, h_rx, pfl.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), clima, n0,
                     f_mhz, pol, eps, sigma, mdvar, confianza, confiab,
                     ctypes.byref(a), ctypes.byref(w))
        # 0 = éxito, 1 = éxito con advertencias (p. ej. distancia o altura al borde del rango); >1 = error
        return (a.value if rc in (0, 1) else np.nan)


# ---------------------------------------------------------------- utilidades
def diagrama_3gpp_db(delta_deg, ancho=65.0, max_db=25.0):
    """Atenuación (dB, valor positivo) del diagrama horizontal 3GPP."""
    d = (delta_deg + 180.0) % 360.0 - 180.0
    return np.minimum(12.0 * (d / ancho) ** 2, max_db)


def azimuts(texto):
    if isinstance(texto, str) and texto.strip():
        return [float(a) for a in texto.split("/")]
    return []


def cobertura_sitio(itm, dem, sitio, radio_m=8000.0, celda_m=100.0, f_mhz=None, h_rx=1.5,
                    n_rb=50, azim_def=(0.0, 120.0, 240.0)):
    """Devuelve (raster RSRP en dBm, transform) centrado en el sitio, o None si cae fuera del DEM."""
    x0, y0 = float(sitio["x"]), float(sitio["y"])
    f_mhz = float(f_mhz or sitio["banda_min_mhz"])
    h_tx = float(sitio["altura_antena_m"]) if pd.notna(sitio["altura_antena_m"]) else 30.0
    p_dbm = float(sitio["potencia_max_dbm"]) if pd.notna(sitio["potencia_max_dbm"]) else 43.0
    g_dbi = float(sitio["ganancia_max_dbi"]) if pd.notna(sitio["ganancia_max_dbi"]) else 17.0
    azs = azimuts(sitio["azimuts_deg"]) or list(azim_def)
    tx_dem = dem["transform"]

    n = int(radio_m // celda_m)
    xs = x0 + celda_m * np.arange(-n, n + 1)
    ys = y0 + celda_m * np.arange(-n, n + 1)[::-1]
    X, Y = np.meshgrid(xs, ys)
    dist = np.hypot(X - x0, Y - y0)
    rumbo = (np.degrees(np.arctan2(X - x0, Y - y0)) + 360.0) % 360.0

    # atenuación del mejor sector en cada celda
    att = np.min([diagrama_3gpp_db(rumbo - a) for a in azs], axis=0)

    perdida = np.full(X.shape, np.nan)
    inv = ~tx_dem
    c0, r0 = inv * (x0, y0)
    for i, j in zip(*np.nonzero((dist <= radio_m) & (dist > 0))):
        d = dist[i, j]
        npts = max(int(d // PASO_DEM), 2) + 1
        t = np.linspace(0.0, 1.0, npts)
        c1, r1 = inv * (X[i, j], Y[i, j])
        cols = c0 + t * (c1 - c0) - 0.5
        rows = r0 + t * (r1 - r0) - 0.5
        elev = map_coordinates(dem["datos"], [rows, cols], order=1, mode="nearest")
        if np.any(elev < -1000):
            continue
        paso = d / (npts - 1)
        perdida[i, j] = itm.perdida_db(h_tx, h_rx, elev, paso, f_mhz)
    # celdas muy cercanas: espacio libre
    cerca = dist <= PASO_DEM
    fspl = 32.45 + 20 * np.log10(f_mhz) + 20 * np.log10(np.maximum(dist, 1.0) / 1000.0)
    perdida = np.where(cerca, fspl, perdida)

    rsrp = p_dbm + g_dbi - att - perdida - 10.0 * np.log10(12.0 * n_rb)
    rsrp[dist > radio_m] = np.nan
    transform = from_origin(xs[0] - celda_m / 2, ys[0] + celda_m / 2, celda_m, celda_m)
    return rsrp.astype("float32"), transform


def cargar_dem():
    with rasterio.open(DEM) as s:
        datos = s.read(1).astype("float64")
        datos[datos == s.nodata] = -9999.0
        return {"datos": datos, "transform": s.transform, "crs": s.crs}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--codigo", help="código del sitio (p. ej. S6); se puede repetir separado por comas")
    ap.add_argument("--operadora", help="claro / movistar / cnt")
    ap.add_argument("--parroquia", help="parroquia_zona (p. ej. 'El Valle')")
    ap.add_argument("--radio", type=float, default=8000.0, help="radio de cálculo en m (8000)")
    ap.add_argument("--celda", type=float, default=100.0, help="tamaño de celda en m (100)")
    ap.add_argument("--freq", type=float, help="frecuencia MHz; por defecto la banda más baja del sitio")
    ap.add_argument("--umbral", type=float, default=-100.0, help="umbral de RSRP para el área cubierta (dBm)")
    ap.add_argument("--salida", default=str(SALIDAS))
    a = ap.parse_args()

    r = pd.read_csv(RADIOBASES, encoding="utf-8-sig")
    if a.codigo:
        r = r[r["codigo"].isin(a.codigo.split(","))]
    if a.operadora:
        r = r[r["operadora"] == a.operadora]
    if a.parroquia:
        r = r[r["parroquia_zona"] == a.parroquia]
    if r.empty:
        sys.exit("Ningún sitio coincide con el filtro.")

    out = Path(a.salida)
    out.mkdir(parents=True, exist_ok=True)
    itm = ITM()
    dem = cargar_dem()
    filas = []
    for _, s in r.iterrows():
        res = cobertura_sitio(itm, dem, s, a.radio, a.celda, a.freq)
        rsrp, tr = res
        nombre = f"rsrp_{s['operadora']}_{s['codigo']}.tif"
        with rasterio.open(out / nombre, "w", driver="GTiff", height=rsrp.shape[0], width=rsrp.shape[1],
                           count=1, dtype="float32", crs=dem["crs"], transform=tr, nodata=np.nan,
                           compress="deflate") as dst:
            dst.write(rsrp, 1)
        area = float(np.nansum(rsrp >= a.umbral)) * (a.celda / 1000.0) ** 2
        filas.append({"operadora": s["operadora"], "codigo": s["codigo"], "nombre": s["nombre"],
                      "area_km2_sobre_umbral": round(area, 2), "rsrp_max_dbm": round(float(np.nanmax(rsrp)), 1),
                      "archivo": nombre})
        print(f"{s['operadora']:9s} {s['codigo']:6s} {s['nombre'][:22]:22s} "
              f"{area:7.2f} km2 >= {a.umbral:.0f} dBm  (max {np.nanmax(rsrp):.1f} dBm)")
    pd.DataFrame(filas).to_csv(out / "resumen_cobertura_itm.csv", index=False)


if __name__ == "__main__":
    main()
