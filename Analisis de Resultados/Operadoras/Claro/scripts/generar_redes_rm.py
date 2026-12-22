"""Archivos de red de Radio Mobile (.net) a 850 MHz para el Escenario A y los cuatro Escenarios B.

Usa el escritor de Metodologia/RadioMobile/scripts/generar_redes_rm.py (formato .net descifrado, plantilla
guardada por Radio Mobile y verificación de lo escrito), sin modificarlo; aquí solo cambian:
  - la frecuencia de la red: 869–894 MHz (banda 5, enlace de bajada; centro 881,5 MHz);
  - las unidades: las de radiomobile/escenario_*/unidades_*.csv (definir_escenarios.py);
  - el nombre de la red.
Lo demás es igual: clima continental templado, potencia por subportadora (43 − 10·log10 600 = 15,2 dBm) para que
la señal calculada sea RSRP, 0,5 dB de pérdida de línea, receptor de 1,5 m y 0 dBi, umbral −140 dBm, antena
sector65.ant y el mapa Metodologia/RadioMobile/mapa/ElValle.map.

Salidas: radiomobile/<escenario>/ElValle_<A|B_sesion*>_850.net

Uso (desde la raíz del repositorio, después de definir_escenarios.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Operadoras\\Claro\\scripts\\generar_redes_rm.py"
"""
import struct
import sys

import pandas as pd

from comun_claro import ESCENARIOS, F_MAX_MHZ, F_MIN_MHZ, METODOLOGIA, carpeta_rm, unidades

sys.path.insert(0, str(METODOLOGIA / "RadioMobile" / "scripts"))
import generar_redes_rm as grm  # noqa: E402

grm.F_MIN, grm.F_MAX = F_MIN_MHZ, F_MAX_MHZ

ARCHIVOS = {"A": ("ElValle_A_850.net", "Claro 850 - A actual"),
            "S2": ("ElValle_B_sesion2_850.net", "Claro 850 - B sesion 2"),
            "S3": ("ElValle_B_sesion3_850.net", "Claro 850 - B sesion 3"),
            "S4": ("ElValle_B_sesion4_850.net", "Claro 850 - B sesion 4"),
            "S5": ("ElValle_B_sesion5_850.net", "Claro 850 - B sesion 5")}


def main():
    plantilla = grm.PLANTILLA.read_bytes()
    for esc in ESCENARIOS:
        archivo, nombre_red = ARCHIVOS[esc]
        u = unidades(esc)
        nuevo, sis = grm.generar(plantilla, u, nombre_red)
        ruta = carpeta_rm(esc) / archivo
        ruta.write_bytes(nuevo)
        check, s = grm.leer(nuevo)
        assert len(check) == len(u) + 1 and check.unidad.iloc[-1] == grm.MOVIL["unidad"]
        assert check.sistema.iloc[-1] == grm.RECEPTOR["nombre"]
        assert (check.unidad.values[:-1] == u.unidad.values).all()
        assert (abs(check.azimut.values[:-1] - u.azimut_deg.values) < 0.05).all()
        f = struct.unpack_from("<2f", nuevo, grm.OFF_REDES)
        assert f == (F_MIN_MHZ, F_MAX_MHZ), f
        print(f"{ruta.relative_to(carpeta_rm(esc).parent)}: {len(u)} unidades, {len(sis)} sistemas, "
              f"{f[0]:g}–{f[1]:g} MHz, mapa {s['rutas'][0]}")
        if esc == "A":
            print(check.to_string(index=False))


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    main()
