"""Comparación B: mejora de la cobertura de Movistar con los sitios recomendados por cada sesión, a 700 MHz.

Se parte del mapa y la configuración de la Comparación A (azimuts declarados y del barrido, pérdida calibrada). B es ese mismo
mapa más los sitios recomendados para Movistar en El Valle, con la misma pérdida; la diferencia B − A es el efecto de los
sitios nuevos. Las métricas son las del análisis de Claro.

Las sesiones comparten sitios: los de la 3 están también en la 4, y el de la 5, en la 2. Por eso la 4 no puede mejorar menos
que la 3, ni la 2 menos que la 5. Para ver de dónde sale la mejora, sitios.csv tiene lo que aporta cada sitio por sí solo y lo
que agrega a los demás de su sesión (de la mayor, si está en dos).

Salidas en resultados/comparacion_B/: resumen.csv, ranking.csv, sitios.csv, niveles.csv, transicion_<S>.csv, cobertura.csv y
puntos_B.gpkg (una capa por sesión).

Uso (después de comparacion_A.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\comparacion_B.py
"""
import numpy as np
import pandas as pd

from comun_movistar import NIVELES, RES_B, SESIONES, base, cl, elegido, guardar, mejora, orden, red_a, senal, unidades


def main():
    RES_B.mkdir(parents=True, exist_ok=True)
    (RES_B / "puntos_B.gpkg").unlink(missing_ok=True)
    p, paso = base()
    V, km2 = np.flatnonzero(p.el_valle.values), paso ** 2 / 1e6
    config, _, perd = elegido()
    s = senal(config)
    A = s.unidades(red_a()).max(axis=0) - perd
    na, niveles, resumen = cl.nivel(A[V]), [], []
    cob = {"lat": p.lat, "lon": p.lon, "rsrp_A": A}

    def anotar(esc, n):
        n = pd.Series(n).value_counts().reindex(NIVELES, fill_value=0)
        niveles.extend({"escenario": esc, "nivel": k, "pct": 100 * v / len(V), "km2": v * km2} for k, v in n.items())
    anotar("A", na)
    for x in SESIONES:
        u = unidades(x)
        n = u.sitio.nunique()
        B = np.maximum(A, s.unidades(u).max(axis=0) - perd)
        nb = cl.nivel(B[V])
        anotar(x, nb)
        resumen.append({"sesion": x, "sitios_nuevos": n, "sitios": " ".join(u.sitio.unique()), "puntos": len(V),
                        **mejora(A[V], B[V], km2, n)})
        (100 * cl.matriz(na, nb, ("A", "B")) / len(V)).round(4).to_csv(RES_B / f"transicion_{x}.csv", encoding="utf-8")
        p.iloc[V][["lat", "lon", "geometry"]].assign(
            rsrp_A=A[V], rsrp_B=B[V], nivel_A=na, nivel_B=nb, sube=cl.codigo(B[V]) > cl.codigo(A[V])).to_file(
            RES_B / "puntos_B.gpkg", layer=x, driver="GPKG")
        cob[f"rsrp_{x}"] = B
    guardar(cob, RES_B / "cobertura.csv", 5)
    r = pd.DataFrame(resumen)
    guardar(r, RES_B / "resumen.csv", 4)
    guardar(niveles, RES_B / "niveles.csv", 4)
    rk = [{"metrica": k, "orden": orden(r.set_index("sesion")[k].to_dict())}
          for k in ("sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio", "cubierto_B_pct", "media_o_mejor_B_pct")]
    guardar(rk, RES_B / "ranking.csv")

    # ---- cada sitio recomendado por separado
    t = pd.concat([unidades(x).assign(sesion=x) for x in SESIONES])
    n = r.set_index("sesion").sitios_nuevos

    def con(u):
        return mejora(A[V], np.maximum(A, s.unidades(u).max(axis=0) - perd)[V], km2, 1)
    filas = []
    for c, u in t.groupby("sitio"):
        x, q = max(u.sesion, key=lambda y: n[y]), con(u.drop_duplicates("unidad"))
        resto = t[(t.sesion == x) & (t.sitio != c)]
        filas.append({"sitio": c, "barrio": u.barrio.iloc[0], "lat": u.lat.iloc[0], "lon": u.lon.iloc[0],
                      "sesiones": " ".join(u.sesion.unique()),
                      **{k: q[k] for k in ("sube_de_nivel_km2", "cubierto_gana_km2", "mejora_media_db")}, "sesion_mayor": x,
                      "agrega_a_la_sesion_km2": con(t[t.sesion == x])["sube_de_nivel_km2"] - con(resto)["sube_de_nivel_km2"]})
    filas = pd.DataFrame(filas).sort_values("sube_de_nivel_km2", ascending=False)
    guardar(filas, RES_B / "sitios.csv", 6)
    print(r.drop(columns=["sitios", "puntos"]).set_index("sesion").T.round(2).to_string(), "\n\n",
          pd.DataFrame(rk).to_string(index=False), "\n\n", filas.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
