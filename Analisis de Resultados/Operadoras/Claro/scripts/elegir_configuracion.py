"""Elección de la configuración de la herramienta en Python (ITM) a 850 MHz.

Cada configuración candidata de CONFIG_ITM (comun.py) se calibra con la regla de todo el análisis (la pérdida fija
de 0 a 100 dB con el mayor kappa de nivel frente a lo declarado, en El Valle) y se mide su parecido con lo
declarado con validación cruzada espacial (bloques de 1 km: cada bloque se evalúa con la pérdida calibrada en los
demás). Se elige la de mayor kappa de nivel con validación cruzada. Así Python entra a la Comparación A con su
mejor versión, igual que Radio Mobile, que entra tal como es.

No necesita las coberturas de Radio Mobile, así que puede correr antes que la Comparación A (la red completa usa
la configuración elegida).

Salida: resultados/comparacion_A/configuraciones_itm.csv (una fila por configuración; columna «elegida»).

Uso (desde la raíz del repositorio, después de simular_itm.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Operadoras\\Claro\\scripts\\elegir_configuracion.py"
"""
import numpy as np
import pandas as pd

from comun_claro import (CONFIG_ITM, RES_A, bloques, calibrar, codigo_declarado, grilla_base, grupos, metricas,
                         perdida_cv, redondear, rsrp)

BLOQUE_M = 1000


def main():
    RES_A.mkdir(parents=True, exist_ok=True)
    p, _ = grilla_base()
    dec = codigo_declarado(p)
    valle = np.flatnonzero(p.el_valle.values)
    g = grupos(bloques(p.iloc[valle], BLOQUE_M))
    filas = []
    for c, info in CONFIG_ITM.items():
        r = rsrp("itm", "A", p, c)
        assert not np.isnan(r).any(), c
        d, _ = calibrar(dec[valle], r[valle])
        cv = perdida_cv(dec, r, valle, g)
        fila = {"configuracion": c, "nombre": info["nombre"], "candidata": info["candidata"], "perdida_db": d,
                **{f"{k}_cv": v for k, v in metricas(dec[valle], r[valle], cv[valle]).items()},
                **{f"{k}_el_valle": v for k, v in metricas(dec[valle], r[valle], d).items()},
                **{f"{k}_toda": v for k, v in metricas(dec, r, d).items()},
                "rsrp_mediana_el_valle_dbm": float(np.median(r[valle]))}
        filas.append(redondear(fila))
        print(f"{c:15s} pérdida {d:3d} dB, kappa (validación cruzada) {fila['kappa_nivel_cv']:.3f}", flush=True)
    t = pd.DataFrame(filas)
    cand = t[t.candidata]
    elegida = cand.loc[cand.kappa_nivel_cv.idxmax(), "configuracion"]
    t["elegida"] = t.configuracion == elegida
    t.to_csv(RES_A / "configuraciones_itm.csv", index=False, encoding="utf-8")
    print(f"\nElegida: {elegida} ({CONFIG_ITM[elegida]['nombre']})")


if __name__ == "__main__":
    main()
