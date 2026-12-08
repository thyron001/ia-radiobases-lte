"""Comparación A: lo declarado por Movistar frente a Python (ITM) en el Escenario A, a 700 MHz.

El mapa de Python usa el azimut declarado en el sector A de cada sitio y, en B y C, los del barrido, con la configuración de
ITM y la pérdida fija que salieron de él (barrido.py). Es el mapa que pasa a la Comparación B.

Las métricas son las del análisis de Claro. Los azimuts y la pérdida se eligieron mirando lo declarado, así que se informan
con validación cruzada espacial anidada: cada bloque de 1 km se evalúa con el barrido hecho sin él. Los intervalos del 95 %
salen de 2000 réplicas bootstrap por bloques. Con bloques de 500 y 1500 m se comprueba que no dependen del tamaño.

Salidas en resultados/comparacion_A/: desplazamiento.csv (métricas con cada pérdida), resumen.csv, niveles.csv, matriz.csv,
intervalos.csv, mejor_servidor.csv y puntos_A.gpkg.

Uso (después de barrido.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\comparacion_A.py
"""
import numpy as np
import pandas as pd

from comun_movistar import (BLOQUE_M, METRICAS, NIVELES, PERDIDAS, RES_A, RES_Z, SEMILLA, SITIOS, base, cl, con_azimuts,
                            elegido, guardar, indice_bloque, red_a, senal, unidades)

REPLICAS = 2000


def mapa_cv(s, V, b, sel):
    """RSRP y pérdida de cada punto con los azimuts y la pérdida que el barrido eligió sin su bloque."""
    r, d = np.full(len(V), np.nan), np.full(len(V), np.nan)
    for az, t in sel.groupby([f"{x}_{y}" for x in SITIOS for y in "BC"]):
        u = con_azimuts(unidades("A"), {x: az[2 * i:2 * i + 2] for i, x in enumerate(SITIOS)})
        x = s.unidades(u).max(axis=0)[V]
        for f in t.itertuples():
            q = b == f.bloque
            r[q], d[q] = x[q], f.perdida_db
    assert not np.isnan(d).any()
    return r, d


def main():
    RES_A.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    dec, V = cl.codigo_declarado(p), np.flatnonzero(p.el_valle.values)
    config, _, perd = elegido()
    s, u = senal(config), red_a()
    x = s.unidades(u)
    R = x.max(axis=0)
    assert cl.calibrar(dec[V], R[V])[0] == perd
    p["unidad"], p["rsrp"], p["nivel"] = u.unidad.values[x.argmax(axis=0)], R - perd, cl.nivel(R - perd)
    z = p.iloc[V]
    guardar([{"perdida_db": int(d), **cl.metricas(dec[V], R[V], d)} for d in PERDIDAS], RES_A / "desplazamiento.csv")

    n = pd.DataFrame([{"fuente": f, **(z[c].value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100)}
                      for f, c in (("declarado", "declarado"), ("python", "nivel"))])
    n["cubierto"] = 100 - n["sin"]
    guardar(n, RES_A / "niveles.csv", 4)
    guardar([{"etapa": e, "perdida_db": d, "puntos": len(V), "area_km2": len(V) * paso ** 2 / 1e6,
              **cl.metricas(dec[V], R[V], d), "rsrp_mediana_dbm": np.median(R[V] - d),
              **{f"rsrp_mediana_en_{k}_dbm": np.median((R[V] - d)[z.declarado == k]) for k in NIVELES}}
             for e, d in (("sin_calibrar", 0), ("calibrado", perd))], RES_A / "resumen.csv")
    m = cl.matriz(z.declarado.values, z.nivel.values, ("declarado", "simulado"))
    (100 * m / m.values.sum()).round(4).to_csv(RES_A / "matriz.csv", encoding="utf-8")

    # ---- validación cruzada e intervalos
    inter = []
    for lado, sel in pd.read_csv(RES_Z / "seleccion_cv.csv").groupby("bloque_m"):
        b = indice_bloque(z, lado)
        g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
        assert len(sel) == len(g)
        r, d = mapa_cv(s, V, b, sel)
        punt, rng, reps = cl.metricas(dec[V], r, d), np.random.default_rng(SEMILLA), []
        for _ in range(REPLICAS):
            i = cl.remuestreo(g, rng)
            reps.append(list(cl.metricas(dec[V][i], r[i], d[i]).values()))
        lo, hi = np.percentile(reps, [2.5, 97.5], axis=0)
        inter += [{"bloque_m": lado, "bloques": len(g), "metrica": k, "valor": punt[k], "ic_inf": lo[j], "ic_sup": hi[j]}
                  for j, k in enumerate(METRICAS)]
    inter = pd.DataFrame(inter)
    guardar(inter, RES_A / "intervalos.csv", 6)
    cv = pd.read_csv(RES_Z / "configuraciones.csv").query("elegida").iloc[0]
    assert np.allclose(inter[inter.bloque_m == BLOQUE_M].valor, [cv[f"{k}_cv"] for k in METRICAS], atol=0.001)

    serv = z.unidad.value_counts(normalize=True).mul(100)
    q = u.set_index("unidad")
    guardar([{"unidad": k, "sitio": q.sitio[k], "azimut_deg": q.azimut_deg[k],
              "azimut": "declarado" if q.declarado[k] else "barrido", "pct_el_valle": v} for k, v in serv.items()],
            RES_A / "mejor_servidor.csv", 4)
    p.to_file(RES_A / "puntos_A.gpkg", layer="puntos", driver="GPKG")
    print(f"{config}, {perd:.0f} dB\n\n", n.round(1).to_string(index=False), "\n\n", (100 * m / m.values.sum()).round(1).to_string(),
          "\n\n", inter.round(3).to_string(index=False), "\n\n",
          pd.read_csv(RES_A / "mejor_servidor.csv").round(1).to_string(index=False))


if __name__ == "__main__":
    main()
