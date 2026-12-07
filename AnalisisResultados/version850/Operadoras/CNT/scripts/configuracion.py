"""Configuración de ITM y pérdida fija del mapa de CNT, con los azimuts declarados en los dos sitios.

La misma regla del análisis de Claro: para cada una de las seis configuraciones candidatas se busca la pérdida fija (0 a
100 dB) con el mayor kappa de nivel frente a lo declarado en El Valle, y se elige la configuración con el mayor kappa en
validación cruzada espacial (cada bloque de 1 km se evalúa con la pérdida calibrada sin él).

Salida: resultados/configuracion/configuraciones.csv.

Uso (después de perdidas.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\configuracion.py
"""
import numpy as np
import pandas as pd

from comun_cnt import CONFIG, RES_F, base, cl, guardar, indice_bloque, senal, unidades


def main():
    p, _ = base()
    V = np.flatnonzero(p.el_valle.values)
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
    u, filas = unidades("A"), []
    for c in CONFIG:
        r = senal(c).unidades(u).max(axis=0)[V]
        d = cl.calibrar(dec, r)[0]
        filas.append({"configuracion": c, "nombre": CONFIG[c]["nombre"], "perdida_db": d,
                      **{f"{k}_cv": v for k, v in cl.metricas(dec, r, cl.perdida_cv(dec, r, np.arange(len(V)), g)).items()},
                      **{f"{k}_ajuste": v for k, v in cl.metricas(dec, r, d).items()}})
    t = pd.DataFrame(filas)
    t["elegida"] = t.kappa_nivel_cv == t.kappa_nivel_cv.max()
    assert t.elegida.sum() == 1
    guardar(t, RES_F / "configuraciones.csv")
    print(t.round(3).T.to_string())


if __name__ == "__main__":
    main()
