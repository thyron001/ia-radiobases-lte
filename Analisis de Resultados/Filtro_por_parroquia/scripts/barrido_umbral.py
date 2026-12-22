"""Barrido del umbral de probabilidad del filtro por parroquia (modelo final, sesión 3).

Repite la recomendación de Metodologia/pipeline/comun/recomendacion_operadora.py con los percentiles 70, 80, 85 y 90 de
la probabilidad (sin número fijo de sitios y con la separación de 1,5 km en toda la zona) y cuenta los sitios por
operadora y las parroquias sin ningún sitio. Además, registra cuántas de las 40 celdas con radiobase de la zona caen en
el 10 y el 20 % superior de la probabilidad (la captura de la Etapa 3).

Salida: resultados/barrido_umbral.csv y resultados/captura.csv.
"""
import comun_filtro as cf
import numpy as np
import pandas as pd

import recomendacion_operadora as ro

PERCENTILES = [70, 80, 85, 90]


def main():
    d = pd.read_csv(cf.RAIZ / "Metodologia" / "Dataset" / "dataset_periurbano_100m.csv", encoding="utf-8-sig")
    p = pd.read_csv(cf.PIPE / cf.SESIONES["S3"] / "salidas" / "prediccion_celdas.csv", encoding="utf-8-sig")
    d = d.merge(p[["id_celda", "prob_sitio"]], on="id_celda", how="left")
    ro.agregar_distancias(d)
    prob = d.prob_sitio.to_numpy()
    parroquias = sorted(d.parroquia.unique())
    filas = []
    for pc in PERCENTILES:
        u = ro.umbral_probabilidad(prob, pc)
        fila = dict(percentil=pc, umbral=round(u, 3))
        con_sitio = set()
        for op in ro.OPERADORAS:
            rec, _ = ro.recomendar(d, prob, op, u)
            fila[op] = len(rec)
            fila[f"sin_sitio_{op}"] = "; ".join(sorted(set(parroquias) - set(rec.parroquia)))
            con_sitio |= set(rec.parroquia)
        fila["total"] = sum(fila[op] for op in ro.OPERADORAS)
        fila["parroquias_sin_sitio"] = "; ".join(sorted(set(parroquias) - con_sitio))
        fila["n_parroquias_sin_sitio"] = len(set(parroquias) - con_sitio)
        filas.append(fila)
    t = pd.DataFrame(filas)
    t.to_csv(cf.RES / "barrido_umbral.csv", index=False, encoding="utf-8")
    print(t.to_string(index=False))
    torre = d.hay_radiobase.to_numpy() == 1
    cap = [dict(superior_pct=k, celdas_con_radiobase=int((prob[torre] >= np.quantile(prob, 1 - k / 100)).sum()),
                total=int(torre.sum())) for k in (10, 20)]
    pd.DataFrame(cap).to_csv(cf.RES / "captura.csv", index=False, encoding="utf-8")
    print(cap)


if __name__ == "__main__":
    main()
