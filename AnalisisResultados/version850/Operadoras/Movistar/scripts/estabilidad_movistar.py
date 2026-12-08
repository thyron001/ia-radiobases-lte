"""¿Depende la Comparación B de los azimuts que no se conocen, del modelo o de la calidad del mapa de A?

Se repite la Comparación B con:
    combinaciones   las 20 000 combinaciones al azar de los azimuts de B y C (barrido.py), cada una con su pérdida calibrada.
                    Interesan sobre todo las «equivalentes»: lo declarado no permite descartarlas
    modelos         las seis configuraciones de ITM, cada una con los azimuts y la pérdida de su propio barrido
    error           el mapa del análisis degradado a propósito, como con Claro: un error por sitio que varía suavemente en el
                    espacio (1 km) con desviación de 2 a 16 dB, 30 repeticiones por nivel; un sitio lleva el mismo error en
                    A y en B
    error_az        igual, pero en cada repetición los azimuts se sortean entre las combinaciones equivalentes
    pérdida         el mapa del análisis con cada pérdida fija de 0 a 100 dB

Salidas en resultados/estabilidad/: combinaciones.csv, mapas.csv, resumen.csv y orden_por_perdida.csv.

Uso (después de comparacion_B.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\estabilidad_movistar.py
"""
import numpy as np
import pandas as pd

from barrido import mapa, senales
from comun_movistar import (PERDIDAS, RES_B, RES_E, RES_Z, SEMILLA, SESIONES, SITIOS, base, cl, con_azimuts, elegido, guardar,
                            indice_bloque, orden, senal, unidades)
from estabilidad import ERRORES_DB, REPETICIONES, campo, posicion  # los mismos errores del análisis de Claro


def sube(a, nuevos, d, km2):
    ca = cl.codigo(a - d)
    return {s: (cl.codigo(np.maximum(a, r) - d) > ca).sum() * km2 for s, r in nuevos.items()}


def main():
    RES_E.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    V, km2 = np.flatnonzero(p.el_valle.values), paso ** 2 / 1e6
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
    u, rec = unidades("A"), {x: unidades(x) for x in SESIONES}
    n = {x: r.sitio.nunique() for x, r in rec.items()}
    config, az, perd = elegido()
    s = senal(config)
    P, R = senales(s, u, V)
    fila_de = [{tuple(x): i for i, x in enumerate(q)} for q in P]           # pareja (B, C) → fila de R
    sect = {x: s.unidades(r)[:, V] for x, r in rec.items()}
    nuevos = {x: r.max(axis=0) for x, r in sect.items()}
    rk = pd.read_csv(RES_B / "ranking.csv").set_index("metrica").orden
    ref, ref_sitio = rk["sube_de_nivel_km2"], rk["sube_de_nivel_km2_por_sitio"]

    def fila(v):
        return {**{f"sube_{x}_km2": y for x, y in v.items()}, "orden": orden(v),
                "orden_por_sitio": orden({x: y / n[x] for x, y in v.items()})}

    # ---- combinaciones de azimuts
    t = pd.read_csv(RES_Z / "muestra.csv")
    ijk = np.column_stack([[fila_de[m][x] for x in zip(t[f"{q}_B"], t[f"{q}_C"])] for m, q in enumerate(SITIOS)])
    t = pd.concat([t, pd.DataFrame([fila(sube(mapa(R, x), nuevos, d, km2)) for x, d in zip(ijk, t.perdida_db)])], axis=1)
    guardar(t, RES_E / "combinaciones.csv", 4)
    print("combinaciones: listo", flush=True)

    # ---- configuraciones de ITM
    mapas = []
    for c in pd.read_csv(RES_Z / "configuraciones.csv").to_dict("records"):
        sc = senal(c["configuracion"])
        a = sc.unidades(con_azimuts(u, {q: (c[f"{q}_B"], c[f"{q}_C"]) for q in SITIOS})).max(axis=0)[V]
        mapas.append({"origen": "modelos", "mapa": c["configuracion"], "error_db": 0, "perdida_db": c["perdida_db"],
                      "kappa_cv": c["kappa_nivel_cv"],
                      **fila(sube(a, {x: sc.unidades(r).max(axis=0)[V] for x, r in rec.items()}, c["perdida_db"], km2))})

    # ---- mapas degradados
    rng = np.random.default_rng(SEMILLA)
    filas, cols = posicion(p, paso)
    forma = (filas.max() + 1, cols.max() + 1)
    eq, propia = ijk[t.equivalente], [fila_de[m][az[q]] for m, q in enumerate(SITIOS)]
    for origen in ("error", "error_az"):
        for sigma in ERRORES_DB:
            for k in range(REPETICIONES):
                e = {x: campo(forma, filas, cols, sigma, rng, paso)[V]
                     for x in [*SITIOS, *sorted({y for r in rec.values() for y in r.sitio})]}
                x = propia if origen == "error" else eq[rng.integers(len(eq))]
                a = np.max([R[m][x[m]] - e[q] for m, q in enumerate(SITIOS)], axis=0)
                d = cl.calibrar(dec, a)[0]
                kcv = cl.kappa(cl.confusion(dec, cl.codigo(a - cl.perdida_cv(dec, a, np.arange(len(V)), g))))
                v = sube(a, {y: (sect[y] - np.array([e[q] for q in r.sitio])).max(axis=0) for y, r in rec.items()}, d, km2)
                mapas.append({"origen": origen, "mapa": f"{origen}_{sigma}_{k}", "error_db": sigma, "perdida_db": d,
                              "kappa_cv": kcv, **fila(v)})
            print(f"{origen}, {sigma} dB: listo", flush=True)
    mapas = pd.DataFrame(mapas)
    guardar(mapas, RES_E / "mapas.csv", 4)

    # ---- pérdida fija
    op = pd.DataFrame([{"perdida_db": int(d), **fila(sube(mapa(R, propia), nuevos, d, km2))} for d in PERDIDAS])
    guardar(op, RES_E / "orden_por_perdida.csv", 4)

    # ---- resumen
    grupos = {"combinaciones al azar": t, "combinaciones equivalentes": t[t.equivalente],
              "configuraciones de ITM": mapas[mapas.origen == "modelos"],
              "error por sitio (2–16 dB)": mapas[mapas.origen == "error"],
              "error por sitio y azimuts sorteados": mapas[mapas.origen == "error_az"],
              "pérdida fija 0–100 dB": op, f"pérdida calibrada ± 10 dB ({perd:.0f})": op[abs(op.perdida_db - perd) <= 10]}
    res = []
    for x, q in grupos.items():
        res.append({"grupo": x, "mapas": len(q), "pct_orden_referencia": 100 * (q.orden == ref).mean(),
                    "pct_misma_primera": 100 * q.orden.str.startswith(ref[:2]).mean(),
                    "pct_misma_ultima": 100 * q.orden.str.endswith(ref[-2:]).mean(),
                    "pct_orden_por_sitio": 100 * (q.orden_por_sitio == ref_sitio).mean(),
                    "pct_misma_primera_por_sitio": 100 * q.orden_por_sitio.str.startswith(ref_sitio[:2]).mean(),
                    "pct_misma_ultima_por_sitio": 100 * q.orden_por_sitio.str.endswith(ref_sitio[-2:]).mean(),
                    **{f"sube_{y}_{w}": v for y in SESIONES for w, v in zip(
                        ("p2_5", "mediana", "p97_5"), np.percentile(q[f"sube_{y}_km2"], [2.5, 50, 97.5]))},
                    "otro_orden_mas_frecuente": q[q.orden != ref].orden.mode().get(0, "")})
    res = pd.DataFrame(res)
    res["orden_referencia"], res["orden_referencia_por_sitio"] = ref, ref_sitio
    guardar(res, RES_E / "resumen.csv", 4)
    print(res.round(2).T.to_string())
    print(mapas[mapas.origen != "modelos"].groupby(["origen", "error_db"]).agg(
        kappa=("kappa_cv", "mean"), orden=("orden", lambda x: (x == ref).mean()),
        primera=("orden", lambda x: x.str.startswith(ref[:2]).mean())).round(3).to_string())
    print(mapas[mapas.origen == "modelos"].drop(columns=["origen", "error_db"]).round(2).to_string(index=False))
    print(op.groupby("orden", sort=False).perdida_db.agg(["count", "min", "max"]).to_string())


if __name__ == "__main__":
    main()
