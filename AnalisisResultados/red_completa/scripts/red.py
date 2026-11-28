"""Rutas y parámetros comunes del análisis con la red LTE completa de Claro.

Este análisis repite la Comparación A, la Comparación B y la estabilidad de AnalisisResultados, pero con
todas las celdas LTE de Claro (todas las bandas y todos los sitios cuya señal puede llegar a la grilla), y
solo con la herramienta en Python. El análisis con la red de 700 MHz (AnalisisResultados/scripts) no cambia.

Supuestos (ver README.md):
  - Frecuencia: el centro del enlace de bajada de cada banda (700: banda 28; 850: banda 5; AWS: banda 4;
    1900: banda 2).
  - Ancho de banda: 10 MHz (600 subportadoras) en todas las bandas. El RFE-1A no lo informa; la potencia
    por subportadora (RSRP) es 43 − 10·log10(600) = 15,2 dBm, igual que en la red de 700 MHz.
  - Propagación: la configuración de Python elegida en la Comparación A con 700 MHz (como la original,
    corregida: clima 2, modo móvil, 50/50/50 % y sin diagrama vertical).
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RED_COMPLETA = AQUI.parent
ANALISIS = RED_COMPLETA.parent
sys.path.insert(0, str(ANALISIS / "scripts"))
sys.path.insert(0, str(ANALISIS / "herramienta_itm" / "scripts"))

import comun  # noqa: E402,F401
import cobertura_itm as ci  # noqa: E402

RES = RED_COMPLETA / "resultados"
RES_RED = RES / "red"
RES_SIM = RES / "simulaciones"
RES_A = RES / "comparacion_A"
RES_B = RES / "comparacion_B"
RES_E = RES / "estabilidad"
FIG = RED_COMPLETA / "reporte" / "figuras"
REPORTE = RED_COMPLETA / "Reporte_Red_Completa.pdf"

MARGEN_KM = 10  # sitios hasta 10 km fuera de la grilla
FRECUENCIA_MHZ = {700: 780.5, 850: 881.5, 1700: 2132.5, 1900: 1960.0}
NOMBRE_BANDA = {700: "700 MHz", 850: "850 MHz", 1700: "AWS (1700/2100)", 1900: "1900 MHz"}
CONFIG = "original"  # la configuración de Python elegida en la Comparación A con 700 MHz
RED_ITM = dict(ci.RED, **comun.CONFIG_ITM[CONFIG]["cambios"])


def ruta_unidades(esc):
    return RES_RED / f"unidades_{esc}.csv"


def ruta_cobertura(esc):
    return RES_SIM / f"cobertura_{esc}.csv"


def ruta_sitios(esc):
    return RES_SIM / f"sitios_{esc}.npz"
