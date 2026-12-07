"""¿Depende la Comparación B de los azimuts del barrido, del modelo o de la calidad del mapa de A?

Se repite la Comparación B con:
    ternas      las 16 872 ternas de azimuts de S1391, cada una con su pérdida calibrada. Interesan sobre todo las
                «equivalentes» a la ganadora (barrido.py): lo declarado no permite descartarlas
    modelos     las seis configuraciones de ITM, cada una con su propio barrido
    error       el mapa elegido degradado a propósito, como en el análisis de Claro: un error por sitio que varía
                suavemente en el espacio (1 km) con desviación de 2 a 16 dB, 30 repeticiones por nivel; un sitio lleva
                el mismo error en A y en B
    error_az    igual, pero en cada repetición los azimuts de S1391 se sortean entre las ternas equivalentes
    pérdida     el mapa elegido con cada pérdida fija de 0 a 100 dB

Salidas en resultados/estabilidad/: ternas.csv, mapas.csv, resumen.csv y orden_por_perdida.csv.

Uso: Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\estabilidad_cnt.py
"""
import numpy as np
import pandas as pd

from barrido import mapa, preparar
from comun_cnt import (BARRIDO, CONFIG, FIJO, PASO_AZ, PERDIDAS, RES_B, RES_E, RES_Z, SEMILLA, SESIONES, base, cl,
                       elegido, guardar, indice_bloque, orden, senal, unidades)
from estabilidad import ERRORES_DB, REPETICIONES, campo, posicion  # los mismos errores del análisis de Claro


def sube(a, nuevos, d, km2):
    ca = cl.codigo(a - d)
    return {s: (cl.codigo(np.maximum(a, r) - d) > ca).sum() * km2 for s, r in nuevos.items()}


def fila(v):
    return {**{f"sube_{s}_km2": x for s, x in v.items()}, "orden": orden(v)}


def main():
    RES_E.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    V, km2 = np.flatnonzero(p.el_valle.values), paso ** 2 / 1e6
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
    u, rec = unidades("A"), {s: unidades(s) for s in SESIONES}
    config, az, perd = elegido()
    s = senal(config)
    fijo, sect = preparar(s, u, BARRIDO, V, "azimut_deg")
    nuevos = {x: s.unidades(r).max(axis=0)[V] for x, r in rec.items()}
    ref = pd.read_csv(RES_B / "ranking.csv").query("mapa == 'barrido' and metrica == 'sube_de_nivel_km2'").orden.iloc[0]

    # ---- todas las ternas
    t = pd.read_csv(RES_Z / "combinaciones.csv")
    t = pd.concat([t, pd.DataFrame([fila(sube(mapa(fijo, sect, (f.az1, f.az2, f.az3)), nuevos, f.perdida_db, km2))
                                    for f in t.itertuples()])], axis=1)
    guardar(t, RES_E / "ternas.csv", 4)
    print("ternas: listo", flush=True)

    # ---- configuraciones de ITM, cada una con su barrido
    mapas = []
    for c in pd.read_csv(RES_Z / "configuraciones.csv").itertuples():
        sc = senal(c.configuracion)
        f, q = preparar(sc, u, BARRIDO, V, "azimut_deg")
        v = sube(mapa(f, q, (c.az1, c.az2, c.az3)), {x: sc.unidades(r).max(axis=0)[V] for x, r in rec.items()},
                 c.perdida_db, km2)
        mapas.append({"origen": "modelos", "mapa": c.configuracion, "error_db": 0, "perdida_db": c.perdida_db,
                      "kappa_cv": c.kappa_nivel_cv, **fila(v)})

    # ---- mapas degradados
    rng = np.random.default_rng(SEMILLA)
    filas, cols = posicion(p, paso)
    forma = (filas.max() + 1, cols.max() + 1)
    eq = t[t.equivalente][["az1", "az2", "az3"]].values
    f1 = u[u.sitio == BARRIDO].iloc[0]
    for origen in ("error", "error_az"):
        for sigma in ERRORES_DB:
            for k in range(REPETICIONES):
                e = {x: campo(forma, filas, cols, sigma, rng, paso)[V]
                     for x in [FIJO, BARRIDO, *sorted({y for r in rec.values() for y in r.sitio})]}
                terna = az if origen == "error" else eq[rng.integers(len(eq))]
                a = np.maximum(fijo - e[FIJO],
                               np.max([sect[int(x) // PASO_AZ * PASO_AZ] for x in terna], axis=0) - e[f1.sitio])
                n = {x: (s.unidades(r)[:, V] - np.array([e[y] for y in r.sitio])).max(axis=0) for x, r in rec.items()}
                d = cl.calibrar(dec, a)[0]
                kcv = cl.kappa(cl.confusion(dec, cl.codigo(a - cl.perdida_cv(dec, a, np.arange(len(V)), g))))
                mapas.append({"origen": origen, "mapa": f"{origen}_{sigma}_{k}", "error_db": sigma, "perdida_db": d,
                              "kappa_cv": kcv, **fila(sube(a, n, d, km2))})
            print(f"{origen}, {sigma} dB: listo", flush=True)
    mapas = pd.DataFrame(mapas)
    guardar(mapas, RES_E / "mapas.csv", 4)

    # ---- pérdida fija
    a = mapa(fijo, sect, az)
    op = pd.DataFrame([{"perdida_db": int(d), **fila(sube(a, nuevos, d, km2))} for d in PERDIDAS])
    guardar(op, RES_E / "orden_por_perdida.csv", 4)

    # ---- resumen
    grupos = {"todas las ternas": t, "ternas equivalentes": t[t.equivalente],
              "configuraciones de ITM": mapas[mapas.origen == "modelos"],
              "error por sitio (2–16 dB)": mapas[mapas.origen == "error"],
              "error por sitio y azimut sorteado": mapas[mapas.origen == "error_az"],
              "pérdida fija 0–100 dB": op, f"pérdida calibrada ± 10 dB ({perd:.0f})": op[abs(op.perdida_db - perd) <= 10]}
    res = []
    for n, q in grupos.items():
        res.append({"grupo": n, "mapas": len(q), "pct_orden_referencia": 100 * (q.orden == ref).mean(),
                    "pct_misma_primera": 100 * q.orden.str.startswith(ref[:2]).mean(),
                    "pct_misma_ultima": 100 * q.orden.str.endswith(ref[-2:]).mean(),
                    **{f"sube_{x}_{e}": v for x in SESIONES for e, v in zip(
                        ("p2_5", "mediana", "p97_5"), np.percentile(q[f"sube_{x}_km2"], [2.5, 50, 97.5]))},
                    "otro_orden_mas_frecuente": q[q.orden != ref].orden.mode().get(0, "")})
    res = pd.DataFrame(res)
    res["orden_referencia"] = ref
    guardar(res, RES_E / "resumen.csv", 2)
    print(res.round(2).T.to_string())
    print(mapas[mapas.origen != "modelos"].groupby(["origen", "error_db"]).agg(
        kappa=("kappa_cv", "mean"), orden=("orden", lambda x: (x == ref).mean())).round(3).to_string())
    print(op.groupby("orden", sort=False).perdida_db.agg(["count", "min", "max"]).to_string())


if __name__ == "__main__":
    main()
