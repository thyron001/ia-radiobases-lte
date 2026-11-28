"""Cobertura LTE con Longley-Rice (ITM de NTIA) configurada igual que la red de Radio Mobile.

Copia modificada de Metodologia/pipeline/sesion_6_cobertura_itm/scripts/cobertura_itm.py (que queda
intacta). La original simulaba las radiobases del catastro sobre una malla propia; esta versión
reproduce, punto por punto, el cálculo de la red de Radio Mobile de Metodologia/RadioMobile, para
que las dos herramientas se puedan comparar en igualdad de condiciones.

Cambios respecto de la original:

 1. Receptores: los mismos puntos de la grilla que exporta Radio Mobile (cobertura_A.txt), no una
    malla propia.
 2. Sectores: unidades_A.csv / unidades_B.csv de Radio Mobile (mismo sitio, azimut, ganancia,
    altura y potencia), en lugar del catastro general.
 3. Relieve: las teselas .hgt de Metodologia/RadioMobile/dem (Copernicus GLO-30 en formato SRTM de
    1"), las mismas que usa Radio Mobile, con interpolación bilineal y un punto del perfil cada
    ~30 m. La original usaba el DEM en UTM 17S.
 4. Parámetros de ITM: los guardados en el .net de Radio Mobile: 780.5 MHz (centro de la banda 28,
    758–803 MHz), polarización vertical, permitividad 15, conductividad 0.005 S/m, refractividad
    301 N, clima 5 (continental templado), modo puntual (spot, mdvar 0) con 50 % de tiempo, 50 % de
    ubicaciones y 70 % de situaciones. La original usaba clima 2, modo móvil y la mediana.
 5. Potencia: por subportadora, 43 − 10·log10(600) = 15.2 dBm, con 0.5 dB de pérdida de línea y
    receptor de 1.5 m y 0 dBi. Así la señal es RSRP, igual que en Radio Mobile. La original
    restaba 10·log10(12·N_RB) al final, que es lo mismo, pero sin pérdida de línea.
 6. Diagrama de antena: horizontal y vertical de 3GPP TR 36.814 (65°/25 dB y 10°/20 dB), el mismo
    de antenas/sector65.ant, sin tilt. La original solo aplicaba el horizontal. El ángulo de
    elevación se calcula con la curvatura de la Tierra efectiva que corresponde a 301 N.
 7. Corrección: la DLL de NTIA recibe los porcentajes en 0–100. La original pasaba 0.5 (0.5 % de
    confiabilidad y de confianza), lo que daba menos pérdida que la mediana: unos 7 dB cerca de las torres y
    unos 49 dB en la mediana del Escenario A.
 8. Configurable: ``RED`` admite el modo CR de la original (``"modo": "CR"``) y quitar el diagrama
    vertical (``"diagrama_vertical": False``), para comparar configuraciones.
 9. Un sitio fuera del relieve disponible se informa con un error claro en lugar de fallar al
    desempaquetar el resultado.

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\herramienta_itm\\scripts\\cobertura_itm.py ^
        --unidades Metodologia\\RadioMobile\\escenario_A_actual\\unidades_A.csv ^
        --grilla Metodologia\\RadioMobile\\escenario_A_actual\\cobertura_A.txt ^
        --salida cobertura_A_itm.csv
"""
import argparse
import ctypes
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import map_coordinates

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
RADIOMOBILE = RAIZ / "Metodologia" / "RadioMobile"
DEM_HGT = RADIOMOBILE / "dem"

R_TIERRA = 6371000.0
PASO_PERFIL = 30.0  # m, la resolución del relieve

# Parámetros de la red de Radio Mobile (leídos de escenario_A_actual/ElValle_A.net).
RED = {
    "f_mhz": (758.0 + 803.0) / 2,
    "pol": 1,              # vertical
    "eps": 15.0,
    "sigma": 0.005,
    "n0": 301.0,
    "clima": 5,            # continental templado
    "mdvar": 0,            # modo puntual (spot)
    "tiempo": 50.0,
    "ubicaciones": 50.0,
    "situaciones": 70.0,
    "modo": "TLS",         # TLS: tiempo/ubicaciones/situaciones; CR: confianza/confiabilidad (la original)
    "confianza": 50.0,     # solo modo CR
    "confiabilidad": 50.0,  # solo modo CR
    "diagrama_vertical": True,
}
SUBPORTADORAS = 600        # 10 MHz
PERDIDA_LINEA_DB = 0.5
H_RX = 1.5
G_RX_DBI = 0.0
# Diagrama 3GPP TR 36.814 (el mismo de antenas/sector65.ant).
PHI_3DB, A_M = 65.0, 25.0
THETA_3DB, SLA_V = 10.0, 20.0


# ---------------------------------------------------------------- ITM (ctypes)
class ITM:
    """Envoltura de ITM_P2P_TLS (tiempo / ubicaciones / situaciones) y de ITM_P2P_CR (confianza /
    confiabilidad, el modo de la original) de la librería de NTIA."""

    def __init__(self, dll=AQUI / "lib" / "itm.dll"):
        self.lib = ctypes.CDLL(str(dll))
        D, I, P, L = ctypes.c_double, ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_long)
        self._f = self.lib.ITM_P2P_TLS
        self._f.argtypes = [D, D, P, I, D, D, I, D, D, I, D, D, D, P, L]
        self._f.restype = I
        self._cr = self.lib.ITM_P2P_CR
        self._cr.argtypes = [D, D, P, I, D, D, I, D, D, I, D, D, P, L]
        self._cr.restype = I

    def perdida_db(self, h_tx, h_rx, elev, paso_m, red=RED):
        """Pérdida básica de transmisión (dB) para un perfil ``elev`` (m) equiespaciado ``paso_m``.

        Los porcentajes van en 0–100, como los pide la librería de NTIA."""
        n = len(elev)
        pfl = np.empty(n + 2)
        pfl[0] = n - 1
        pfl[1] = paso_m
        pfl[2:] = elev
        a = ctypes.c_double()
        w = ctypes.c_long()
        comun = (h_tx, h_rx, pfl.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), red["clima"],
                 red["n0"], red["f_mhz"], red["pol"], red["eps"], red["sigma"], red["mdvar"])
        if red.get("modo", "TLS") == "CR":
            rc = self._cr(*comun, red["confianza"], red["confiabilidad"], ctypes.byref(a), ctypes.byref(w))
        else:
            rc = self._f(*comun, red["tiempo"], red["ubicaciones"], red["situaciones"],
                         ctypes.byref(a), ctypes.byref(w))
        # 0 = éxito, 1 = éxito con advertencias (distancia o altura al borde del rango); >1 = error
        return a.value if rc in (0, 1) else np.nan


# ---------------------------------------------------------------- relieve (.hgt)
class Relieve:
    """Mosaico de teselas SRTM de 1" (3601×3601, int16 big-endian) recortado a una caja."""

    def __init__(self, lat_min, lat_max, lon_min, lon_max, margen=0.02, carpeta=DEM_HGT):
        norte = math.ceil(lat_max + margen)
        sur = math.floor(lat_min - margen)
        oeste = math.floor(lon_min - margen)
        este = math.ceil(lon_max + margen)
        mosaico = np.zeros(((norte - sur) * 3600 + 1, (este - oeste) * 3600 + 1), dtype=np.float32)
        for a in range(sur, norte):
            for o in range(oeste, este):
                nombre = f"{'S' if a < 0 else 'N'}{abs(a):02d}{'W' if o < 0 else 'E'}{abs(o):03d}.hgt"
                ruta = carpeta / nombre
                if not ruta.exists():
                    raise FileNotFoundError(f"Falta la tesela {ruta}; el área pedida sale del relieve disponible")
                t = np.fromfile(ruta, dtype=">i2").reshape(3601, 3601)
                f0, c0 = (norte - (a + 1)) * 3600, (o - oeste) * 3600
                mosaico[f0:f0 + 3601, c0:c0 + 3601] = t
        f0 = int((norte - (lat_max + margen)) * 3600)
        f1 = int(math.ceil((norte - (lat_min - margen)) * 3600))
        c0 = int((lon_min - margen - oeste) * 3600)
        c1 = int(math.ceil((lon_max + margen - oeste) * 3600))
        self.z = mosaico[f0:f1 + 1, c0:c1 + 1].astype(np.float64)
        self.lat0 = norte - f0 / 3600.0   # latitud de la primera fila
        self.lon0 = oeste + c0 / 3600.0   # longitud de la primera columna
        self.caja = (lat_min - margen, lat_max + margen, lon_min - margen, lon_max + margen)

    def elevacion(self, lat, lon):
        filas = (self.lat0 - np.asarray(lat)) * 3600.0
        cols = (np.asarray(lon) - self.lon0) * 3600.0
        return map_coordinates(self.z, [filas, cols], order=1, mode="nearest")

    def contiene(self, lat, lon):
        a0, a1, o0, o1 = self.caja
        return a0 <= lat <= a1 and o0 <= lon <= o1


# ---------------------------------------------------------------- geometría
def distancia_rumbo(lat0, lon0, lat, lon):
    """Distancia (m, gran círculo) y rumbo inicial (grados desde el norte) de un punto a muchos."""
    p0, l0 = np.radians(lat0), np.radians(lon0)
    p, l = np.radians(lat), np.radians(lon)
    dp, dl = p - p0, l - l0
    h = np.sin(dp / 2) ** 2 + np.cos(p0) * np.cos(p) * np.sin(dl / 2) ** 2
    d = 2 * R_TIERRA * np.arcsin(np.sqrt(h))
    y = np.sin(dl) * np.cos(p)
    x = np.cos(p0) * np.sin(p) - np.sin(p0) * np.cos(p) * np.cos(dl)
    return d, (np.degrees(np.arctan2(y, x)) + 360.0) % 360.0


def radio_efectivo(n0=RED["n0"]):
    """Radio de la Tierra efectiva que usa ITM para una refractividad n0."""
    gme = 157e-9 * (1 - 0.04665 * math.exp(n0 / 179.3))
    return 1.0 / gme


def atenuacion_h(delta_deg):
    d = (np.asarray(delta_deg) + 180.0) % 360.0 - 180.0
    return np.minimum(12.0 * (d / PHI_3DB) ** 2, A_M)


def atenuacion_v(theta_deg):
    return np.minimum(12.0 * (np.asarray(theta_deg) / THETA_3DB) ** 2, SLA_V)


# ---------------------------------------------------------------- cálculo por sitio
def perdidas_sitio(itm, relieve, lat0, lon0, h_tx, lats, lons, red=RED):
    """Pérdida ITM (dB) y ángulo de elevación (°) desde un sitio hasta cada receptor."""
    if not relieve.contiene(lat0, lon0):
        raise ValueError(f"El sitio ({lat0:.5f}, {lon0:.5f}) está fuera del relieve cargado")
    d, rumbo = distancia_rumbo(lat0, lon0, lats, lons)
    perdida = np.full(len(lats), np.nan)
    elev_ang = np.zeros(len(lats))
    re = radio_efectivo(red["n0"])
    z0 = float(relieve.elevacion([lat0], [lon0])[0])
    for i in range(len(lats)):
        if d[i] < 1.0:
            continue
        n = max(int(d[i] // PASO_PERFIL), 2) + 1
        t = np.linspace(0.0, 1.0, n)
        elev = relieve.elevacion(lat0 + t * (lats[i] - lat0), lon0 + t * (lons[i] - lon0))
        z_tx = elev[0] + h_tx
        z_rx = elev[-1] + H_RX
        elev_ang[i] = np.degrees(math.atan2(z_rx - z_tx, d[i]) - d[i] / (2 * re))
        perdida[i] = itm.perdida_db(h_tx, H_RX, elev, d[i] / (n - 1), red)
    # Receptor en la misma posición que la antena: espacio libre a 1 m.
    cerca = d < 1.0
    if cerca.any():
        perdida[cerca] = 32.45 + 20 * math.log10(red["f_mhz"]) + 20 * math.log10(1e-3)
        elev_ang[cerca] = -90.0
    return {"perdida_db": perdida, "elevacion_deg": elev_ang, "rumbo_deg": rumbo, "distancia_m": d,
            "cota_sitio_m": z0}


def rsrp_unidades(unidades, lats, lons, itm=None, relieve=None, cache=None, red=RED, matriz=False):
    """RSRP (dBm) del mejor sector en cada receptor e índice de ese sector en ``unidades``.

    La pérdida de propagación no depende del sector, así que se calcula una vez por sitio y
    altura de antena (``cache`` permite reutilizarla entre escenarios, con la misma ``red``).
    Con ``matriz=True`` devuelve además la RSRP de cada sector (sectores × receptores)."""
    itm = itm or ITM()
    if relieve is None:
        relieve = Relieve(min(lats.min(), unidades.lat.min()), max(lats.max(), unidades.lat.max()),
                          min(lons.min(), unidades.lon.min()), max(lons.max(), unidades.lon.max()))
    cache = {} if cache is None else cache
    p_re = unidades.potencia_dbm.values - 10 * math.log10(SUBPORTADORAS)
    rsrp = np.full((len(unidades), len(lats)), -np.inf)
    for k, u in enumerate(unidades.itertuples()):
        clave = (round(u.lat, 6), round(u.lon, 6), float(u.altura_antena_m))
        if clave not in cache:
            cache[clave] = perdidas_sitio(itm, relieve, u.lat, u.lon, float(u.altura_antena_m), lats, lons, red)
        s = cache[clave]
        rsrp[k] = (p_re[k] - PERDIDA_LINEA_DB + u.ganancia_dbi + G_RX_DBI
                   - atenuacion_h(s["rumbo_deg"] - u.azimut_deg)
                   - (atenuacion_v(s["elevacion_deg"]) if red.get("diagrama_vertical", True) else 0.0)
                   - s["perdida_db"])
    rsrp = np.where(np.isnan(rsrp), -np.inf, rsrp)
    mejor = np.argmax(rsrp, axis=0)
    valor = rsrp[mejor, np.arange(len(lats))]
    valor = np.where(np.isfinite(valor), valor, np.nan)
    return (valor, mejor, rsrp) if matriz else (valor, mejor)


def leer_grilla_rm(ruta):
    """Puntos (lat, lon) y RSRP de la grilla que exporta Radio Mobile (cobertura cartesiana)."""
    lineas = Path(ruta).read_text(encoding="latin-1").splitlines()
    umbral = float(lineas[0].split("\t")[2].replace("dBm", ""))
    ini = next(i for i, l in enumerate(lineas) if l.startswith("Latitud"))
    filas = [l.split("\t") for l in lineas[ini + 1:] if l.strip()]
    return pd.DataFrame({"lat": [float(f[0]) for f in filas], "lon": [float(f[1]) for f in filas],
                         "rsrp_dbm": [umbral + float(f[2]) for f in filas]})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--unidades", required=True, help="CSV de sectores (formato unidades_A.csv de Radio Mobile)")
    ap.add_argument("--grilla", required=True, help="grilla exportada por Radio Mobile (.txt) con los receptores")
    ap.add_argument("--salida", required=True, help="CSV de salida: lat, lon, rsrp_dbm, mejor_unidad")
    a = ap.parse_args()

    u = pd.read_csv(a.unidades)
    g = leer_grilla_rm(a.grilla)
    rsrp, mejor = rsrp_unidades(u, g.lat.values, g.lon.values)
    out = pd.DataFrame({"lat": g.lat, "lon": g.lon, "rsrp_dbm": np.round(rsrp, 2),
                        "mejor_unidad": u.unidad.values[mejor]})
    out.to_csv(a.salida, index=False, encoding="utf-8")
    print(f"{len(u)} sectores, {len(g)} receptores -> {a.salida}; RSRP mediana {np.nanmedian(rsrp):.1f} dBm")


if __name__ == "__main__":
    main()
