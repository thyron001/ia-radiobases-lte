"""Extensión: las Comparaciones A y B con toda la red LTE de CNT de la zona (55 sitios, 700 MHz y AWS).

Azimuts: los del RFE-1A donde existen (con el Cell ID actual o con el anterior). Ningún RFE-1A trae los de 17 sitios de AWS
en la ciudad. Antes de buscarlos se comprueba si importan: se simulan como si radiaran su máximo en todas las direcciones,
una cota superior para cualquier azimut. Si ni así cambian el nivel en El Valle, ningún azimut suyo cambia el resultado y
se dejan en 0/120/240°.

Salidas en resultados/red_completa/: sin_reporte.csv, resumen_A.csv, intervalos.csv, diferencias.csv,
mejor_servidor.csv, resumen_B.csv y cobertura.csv. Las pérdidas, en resultados/perdidas/red_completa.npz.

Uso (después de configuracion.py; unos 5 minutos la primera vez):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\red_completa.py
"""
import numpy as np
import pandas as pd

from comun_cnt import (METRICAS, RES_C, RES_P, RES_RED, SEMILLA, SESIONES, Senal, base, cl, elegido, guardar, indice_bloque,
                       mejora, orden, senal, unidades)
from perdidas import calcular

REPLICAS = 2000


def main():
    RES_C.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    V, km2 = np.flatnonzero(p.el_valle.values), paso ** 2 / 1e6
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
    config, _ = elegido()
    u = pd.read_csv(RES_RED / "unidades_red.csv")
    if not (RES_P / "red_completa.npz").exists():
        calcular(u, config, RES_P / "red_completa.npz")
    s, s2 = Senal(RES_P / "red_completa.npz"), senal(config)
    assert s.vertical == s2.vertical and all(np.array_equal(s.perdida[s.i[c]], s2.perdida[s2.i[c]], equal_nan=True) for c in
                                             set(s.i) & set(s2.i)), "red_completa.npz es de otra configuración: bórrelo y repita"

    # ---- ¿importan los sitios AWS sin azimut? Cota superior: máxima radiación en todas las direcciones
    con, sin = u[~u.supuesta], u[u.supuesta].copy()
    resto = s.unidades(con).max(axis=0)
    cota = np.array([s.omni(x.clave, x.potencia_dbm, x.ganancia_dbi) for x in sin.itertuples()])
    gana = cota[:, V] > resto[V]
    d0 = cl.calibrar(dec, resto[V])[0]
    cambia = cl.codigo(np.maximum(resto, cota.max(axis=0))[V] - d0) != cl.codigo(resto[V] - d0)
    t = sin.assign(pct_valle_mejor_servidor_cota=100 * gana.mean(axis=1),
                   ventaja_maxima_db=(cota[:, V] - resto[V]).max(axis=1)).drop_duplicates("sitio")
    guardar(t[["sitio", "nombre", "banda_mhz", "pct_valle_mejor_servidor_cota", "ventaja_maxima_db"]]
            .sort_values("pct_valle_mejor_servidor_cota", ascending=False), RES_C / "sin_reporte.csv", 2)

    # ---- Comparación A: toda la red frente a los dos sitios de El Valle
    sin["azimut_deg"] = np.tile([0, 120, 240], len(sin) // 3)
    red = pd.concat([con, sin])
    m = s.unidades(red)
    A = m.max(axis=0)
    d, k = cl.calibrar(dec, A[V])
    cv = {n: (r, cl.perdida_cv(dec, r, np.arange(len(V)), g)) for n, r in
          (("red_completa", A[V]), ("dos_sitios", s2.unidades(unidades("A")).max(axis=0)[V]))}
    rng, reps = np.random.default_rng(SEMILLA), {n: [] for n in cv}
    for _ in range(REPLICAS):
        j = cl.remuestreo(g, rng)
        for n, (r, x) in cv.items():
            reps[n].append(list(cl.metricas(dec[j], r[j], x[j]).values()))
    reps = {n: np.array(x) for n, x in reps.items()}
    punt = {n: cl.metricas(dec, *x) for n, x in cv.items()}
    inter = []
    for n in cv:
        lo, hi = np.percentile(reps[n], [2.5, 97.5], axis=0)
        inter += [{"mapa": n, "metrica": x, "valor": punt[n][x], "ic_inf": lo[i], "ic_sup": hi[i]}
                  for i, x in enumerate(METRICAS)]
    guardar(inter, RES_C / "intervalos.csv", 4)
    lo, hi = np.percentile(reps["red_completa"] - reps["dos_sitios"], [2.5, 97.5], axis=0)
    dif = pd.DataFrame([{"metrica": x, "diferencia": punt["red_completa"][x] - punt["dos_sitios"][x], "ic_inf": lo[i],
                         "ic_sup": hi[i], "resultado": "favorece_red_completa" if lo[i] > 0 else
                         "favorece_dos_sitios" if hi[i] < 0 else "incluye_0"} for i, x in enumerate(METRICAS)])
    guardar(dif, RES_C / "diferencias.csv", 4)
    res = pd.DataFrame([{"sitios": u.sitio.nunique(), "celdas": len(u), "perdida_db": d, "kappa_ajuste": k,
                         **{f"{x}_cv": y for x, y in punt["red_completa"].items()},
                         "pct_valle_cota_aws": 100 * gana.any(axis=0).mean(),
                         "pct_valle_cambia_nivel_aws": 100 * cambia.mean()}])
    guardar(res, RES_C / "resumen_A.csv", 4)
    serv = pd.Series(red.sitio.values[m[:, V].argmax(axis=0)]).value_counts(normalize=True).mul(100)
    q = u.drop_duplicates("sitio").set_index("sitio")
    guardar([{"sitio": x, "nombre": q.nombre[x], "parroquia": q.parroquia[x], "pct_el_valle": y} for x, y in serv.items()],
            RES_C / "mejor_servidor.csv", 2)
    print(res.T.to_string(), "\n\n", dif.round(3).to_string(index=False), "\n\n", serv.head(6).round(1).to_string(), "\n")

    # ---- Comparación B
    filas, cob = [], {"lat": p.lat, "lon": p.lon, "rsrp_A": A - d}
    for x in SESIONES:
        n = unidades(x)
        B = np.maximum(A, s2.unidades(n).max(axis=0))
        cob[f"rsrp_{x}"] = B - d
        filas.append({"sesion": x, "sitios_nuevos": n.sitio.nunique(),
                      **mejora(A[V] - d, B[V] - d, km2, n.sitio.nunique())})
    t = pd.DataFrame(filas)
    for c in ("sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio", "cubierto_B_pct", "media_o_mejor_B_pct"):
        t[f"orden_{c}"] = orden(t.set_index("sesion")[c].to_dict())
    guardar(t, RES_C / "resumen_B.csv", 2)
    guardar(cob, RES_C / "cobertura.csv", 5)
    print(t.set_index("sesion").T.to_string())


if __name__ == "__main__":
    main()
