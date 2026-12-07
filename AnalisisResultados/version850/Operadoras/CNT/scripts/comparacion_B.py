"""Comparación B: mejora de la cobertura de CNT con los sitios recomendados por cada sesión, a 700 MHz.

Se parte del mapa y la configuración de la Comparación A (azimuts declarados por CNT, pérdida calibrada). B es ese mismo
mapa más los sitios recomendados para CNT en El Valle, con la misma pérdida; la diferencia B − A es el efecto de los
sitios nuevos. Las métricas son las del análisis de Claro.

Para ver si el resultado depende de los azimuts de S1391, todo se repite con los otros dos mapas de A (azimuts del barrido
y 0/120/240°), cada uno con su propia pérdida, y se mide si mejoran los mismos lugares.

Salidas en resultados/comparacion_B/: resumen.csv, ranking.csv, acuerdo_mejora.csv, niveles.csv, transicion_<S>.csv,
cobertura.csv y puntos_B.gpkg (una capa por sesión).

Uso: Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\comparacion_B.py
"""
import numpy as np
import pandas as pd

from comparacion_A import redes
from comun_cnt import (ALTERNATIVAS, NIVELES, PRINCIPAL, RES_A, RES_B, SESIONES, base, cl, elegido, guardar, mejora, orden,
                       senal, unidades)


def main():
    RES_B.mkdir(parents=True, exist_ok=True)
    (RES_B / "puntos_B.gpkg").unlink(missing_ok=True)
    p, paso = base()
    V, km2 = np.flatnonzero(p.el_valle.values), paso ** 2 / 1e6
    s = senal(elegido()[0])
    cal = pd.read_csv(RES_A / "calibracion.csv").set_index("mapa").perdida_db
    A = {m: s.unidades(u).max(axis=0) - cal[m] for m, u in redes().items()}
    resumen, acuerdo, niveles = [], [], []

    def anotar(esc, r):
        n = pd.Series(cl.nivel(r[V])).value_counts().reindex(NIVELES, fill_value=0)
        niveles.extend({"escenario": esc, "nivel": k, "pct": 100 * v / len(V), "km2": v * km2} for k, v in n.items())
    anotar("A", A[PRINCIPAL])
    for x in SESIONES:
        u = unidades(x)
        n = u.sitio.nunique()
        nuevo = s.unidades(u).max(axis=0)
        B = {m: np.maximum(A[m], nuevo - cal[m]) for m in A}
        for m in A:
            resumen.append({"mapa": m, "sesion": x, "sitios_nuevos": n, "sitios": " ".join(u.sitio.unique()),
                            "puntos": len(V), **mejora(A[m][V], B[m][V], km2, n)})
        anotar(x, B[PRINCIPAL])
        sube = {m: cl.codigo(B[m][V]) > cl.codigo(A[m][V]) for m in A}
        for m in ALTERNATIVAS:
            t = pd.crosstab(sube[PRINCIPAL], sube[m]).reindex(index=[False, True], columns=[False, True], fill_value=0)
            acuerdo.append({"sesion": x, "frente_a": m, "coincidencia_pct": 100 * (sube[PRINCIPAL] == sube[m]).mean(),
                            "kappa_sube": cl.kappa(t)})
        na, nb = cl.nivel(A[PRINCIPAL][V]), cl.nivel(B[PRINCIPAL][V])
        (100 * cl.matriz(na, nb, ("A", "B")) / len(V)).round(1).to_csv(RES_B / f"transicion_{x}.csv", encoding="utf-8")
        p.iloc[V][["lat", "lon", "geometry"]].assign(
            rsrp_A=A[PRINCIPAL][V], rsrp_B=B[PRINCIPAL][V], nivel_A=na, nivel_B=nb, sube=sube[PRINCIPAL]).to_file(
            RES_B / "puntos_B.gpkg", layer=x, driver="GPKG")
        p[f"rsrp_{x}"] = B[PRINCIPAL]
    p.drop(columns="geometry").assign(rsrp_A=A[PRINCIPAL])[["lat", "lon", "rsrp_A", *[f"rsrp_{x}" for x in SESIONES]]]\
        .round(5).to_csv(RES_B / "cobertura.csv", index=False, encoding="utf-8")
    r = pd.DataFrame(resumen)
    guardar(r, RES_B / "resumen.csv", 2)
    guardar(acuerdo, RES_B / "acuerdo_mejora.csv")
    guardar(niveles, RES_B / "niveles.csv", 2)
    rk = [{"mapa": m, "metrica": k, "orden": orden(g.set_index("sesion")[k].to_dict())}
          for k in ("sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio", "cubierto_B_pct", "media_o_mejor_B_pct")
          for m, g in r.groupby("mapa", sort=False)]
    guardar(rk, RES_B / "ranking.csv")
    print(r.drop(columns=["sitios", "puntos"]).set_index(["mapa", "sesion"]).T.round(2).to_string(), "\n\n",
          pd.DataFrame(rk).to_string(index=False), "\n\n", pd.DataFrame(acuerdo).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
