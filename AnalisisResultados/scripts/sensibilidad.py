"""Prueba de sensibilidad de la herramienta en Python y del orden de las sesiones.

Responde dos preguntas:
  1. ¿Ajustar Python a la configuración de Radio Mobile lo acerca o lo aleja de lo declarado por Claro?
     Se simula A y los tres B con varias configuraciones de Python y a cada una se le aplica la misma
     calibración (pérdida fija 0–60 dB con el mayor kappa en la zona servida).
  2. ¿El orden de las sesiones depende de la pérdida calibrada? Con las simulaciones del reporte, se
     calcula el orden (área de El Valle que sube de nivel) para cada pérdida de 0 a 60 dB.

Salidas en resultados/sensibilidad/:
    configuraciones.csv    pérdida, kappa frente a lo declarado, área que sube por sesión y orden
    orden_por_perdida.csv  área que sube por sesión y orden, para cada herramienta y pérdida 0–60 dB

Uso (desde la raíz del repositorio, después de comparacion_A.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\scripts\\sensibilidad.py
"""
import sys

import numpy as np
import pandas as pd

from comun import (ANALISIS, ESCENARIOS, HERRAMIENTAS, ORDEN, RESULTADOS, SESIONES, grilla_base, grilla_rm, kappa,
                   leer_rm, matriz, nivel, rsrp, unidades)

sys.path.insert(0, str(ANALISIS / "herramienta_itm" / "scripts"))
import cobertura_itm as ci  # noqa: E402

SALIDA = RESULTADOS / "sensibilidad"
PERDIDAS = range(0, 61)
# nombre: (cambios a la red de ITM, usar diagrama vertical)
CONFIG = {
    "Ajustada a Radio Mobile (la del reporte)": ({}, True),
    "Ajustada, sin diagrama vertical": ({}, False),
    "Ajustada, clima 2": ({"clima": 2}, True),
    "Ajustada, modo móvil (mdvar 2)": ({"mdvar": 2}, True),
    "Ajustada, 50 % de situaciones": ({"situaciones": 50.0}, True),
    "Como la original: clima 2, modo móvil, mediana, sin vertical":
        ({"clima": 2, "mdvar": 2, "situaciones": 50.0}, False),
}


def sube_km2(a, b, km2):
    return (pd.Series(nivel(b)).map(ORDEN).values > pd.Series(nivel(a)).map(ORDEN).values).sum() * km2


def evaluar(p, r, km2):
    """Calibración con la regla del reporte y área que sube de nivel por sesión."""
    serv, valle, dec = p.zona_servida.values, p.el_valle.values, p.declarado.values
    ks = [kappa(matriz(dec[serv], nivel(r["A"][serv] - d))) for d in PERDIDAS]
    d = PERDIDAS[int(np.argmax(ks))]
    fila = {"perdida_db": d, "kappa_zona_servida": round(max(ks), 3),
            "kappa_el_valle": round(kappa(matriz(dec[valle], nivel(r["A"][valle] - d))), 3),
            "alta_A_el_valle_pct": round(100 * (nivel(r["A"][valle] - d) == "alta").mean(), 1)}
    for s in SESIONES:
        ok = valle & ~np.isnan(r[s])
        fila[f"sube_{s}_km2"] = round(sube_km2(r["A"][ok] - d, r[s][ok] - d, km2), 2)
    fila["orden"] = " > ".join(sorted(SESIONES, key=lambda s: -fila[f"sube_{s}_km2"]))
    return fila


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    p, paso = grilla_base()
    km2 = paso ** 2 / 1e6
    g = leer_rm(grilla_rm("A"))
    assert np.allclose(g.lat.values, p.lat.values) and np.allclose(g.lon.values, p.lon.values)
    lat, lon = g.lat.values, g.lon.values
    todas = pd.concat([unidades(e) for e in ESCENARIOS])
    relieve = ci.Relieve(min(lat.min(), todas.lat.min()), max(lat.max(), todas.lat.max()),
                         min(lon.min(), todas.lon.min()), max(lon.max(), todas.lon.max()))
    itm = ci.ITM()
    vertical = ci.atenuacion_v

    filas = []
    for nombre, (cambios, con_vertical) in CONFIG.items():
        ci.atenuacion_v = vertical if con_vertical else (lambda t: np.zeros_like(np.asarray(t, dtype=float)))
        red = dict(ci.RED, **cambios)
        cache = {}
        r = {e: ci.rsrp_unidades(unidades(e), lat, lon, itm, relieve, cache, red)[0] for e in ESCENARIOS}
        filas.append({"configuracion": nombre, "clima": red["clima"], "mdvar": red["mdvar"],
                      "situaciones_pct": red["situaciones"], "diagrama_vertical": con_vertical,
                      **evaluar(p, r, km2)})
        print(f"{nombre}: listo")
    ci.atenuacion_v = vertical
    conf = pd.DataFrame(filas)
    conf.to_csv(SALIDA / "configuraciones.csv", index=False, encoding="utf-8")

    # Orden de las sesiones para cada pérdida, con las simulaciones del reporte.
    orden = []
    for h in HERRAMIENTAS:
        R = {e: rsrp(h, e, p) for e in ESCENARIOS}
        ok = p.el_valle.values & ~np.isnan(R["S3"]) & ~np.isnan(R["S2"]) & ~np.isnan(R["S4"])
        for d in PERDIDAS:
            v = {s: round(sube_km2(R["A"][ok] - d, R[s][ok] - d, km2), 2) for s in SESIONES}
            orden.append({"herramienta": h, "perdida_db": d, **{f"sube_{s}_km2": v[s] for s in SESIONES},
                          "orden": " > ".join(sorted(SESIONES, key=lambda s: -v[s]))})
    orden = pd.DataFrame(orden)
    orden.to_csv(SALIDA / "orden_por_perdida.csv", index=False, encoding="utf-8")

    print()
    print(conf.drop(columns=["clima", "mdvar", "situaciones_pct", "diagrama_vertical"]).to_string(index=False))
    print()
    print(orden.groupby(["herramienta", "orden"]).perdida_db.agg(["count", "min", "max"]).to_string())


if __name__ == "__main__":
    main()
