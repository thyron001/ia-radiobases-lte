"""Extensión: las Comparaciones A y B con toda la red LTE de CNT de la zona (55 sitios, 700 MHz y AWS).

Azimuts: los del RFE-1A donde existen (con el Cell ID actual o con uno anterior del mismo sitio y banda). Quedan dos
grupos sin azimut:
  - S1391, que se vuelve a barrer, ahora con toda la red alrededor;
  - 17 sitios de AWS en la ciudad, que ningún RFE-1A trae. Antes de barrerlos se comprueba si importan: se simulan como
    si radiaran su máximo en todas las direcciones, una cota superior para cualquier azimut. Si ni así son el mejor
    servidor en El Valle, ningún azimut suyo cambia el mapa y barrerlos no tiene sentido (se dejan en 0/120/240°).

Salidas en resultados/red_completa/: sin_reporte.csv, resumen_A.csv, intervalos.csv, diferencias.csv,
mejor_servidor.csv, resumen_B.csv y cobertura.csv. Las pérdidas, en resultados/perdidas/red_completa.npz.

Uso (después de comparacion_B.py; unos 8 minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\red_completa.py
"""
import numpy as np
import pandas as pd

from barrido import mapa, mapa_cv, preparar
from comun_cnt import (BARRIDO, METRICAS, PASO_AZ, RES_C, RES_P, RES_RED, SEMILLA, SESIONES, Senal, barrer, base, cl,
                       elegido, guardar, indice_bloque, mejora, orden, senal, trios, unidades)
from perdidas import calcular

REPLICAS = 2000


def main():
    RES_C.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    V, km2 = np.flatnonzero(p.el_valle.values), paso ** 2 / 1e6
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
    config, az, _ = elegido()
    u = pd.read_csv(RES_RED / "unidades_red.csv")
    if not (RES_P / "red_completa.npz").exists():
        calcular(u, config, RES_P / "red_completa.npz")
    s, s2, T = Senal(RES_P / "red_completa.npz"), senal(config), trios()

    con, sin = u[~u.supuesta & (u.sitio != BARRIDO)], u[u.supuesta].copy()
    r_con = s.unidades(con).max(axis=0)
    f = u[u.sitio == BARRIDO].iloc[0]
    sect = {a: s.sector(f.clave, f.potencia_dbm, f.ganancia_dbi, a) for a in range(0, 360, PASO_AZ)}

    # ---- ¿importan los sitios AWS sin azimut? Cota superior: máxima radiación en todas las direcciones
    cota = np.array([s.omni(x.clave, x.potencia_dbm, x.ganancia_dbi) for x in sin.itertuples()])
    resto = mapa(r_con, sect, az)
    gana = cota[:, V] > resto[V]
    sin["pct_valle_mejor_servidor_cota"] = 100 * gana.mean(axis=1)
    sin["ventaja_maxima_db"] = (cota[:, V] - resto[V]).max(axis=1)
    sin = sin.drop_duplicates("sitio")[["sitio", "nombre", "banda_mhz", "pct_valle_mejor_servidor_cota",
                                        "ventaja_maxima_db"]]
    guardar(sin.sort_values("pct_valle_mejor_servidor_cota", ascending=False), RES_C / "sin_reporte.csv", 2)
    d0 = cl.calibrar(dec, resto[V])[0]
    cambia = cl.codigo(np.maximum(resto, cota.max(axis=0))[V] - d0) != cl.codigo(resto[V] - d0)
    print(f"AWS sin azimut, cota superior: mejor servidor en el {100 * gana.any(axis=0).mean():.2f} % de El Valle; "
          f"cambia el nivel en el {100 * cambia.mean():.2f} %\n{sin.round(2).to_string(index=False)}\n", flush=True)
    sup = u[u.supuesta].copy()
    sup["azimut_deg"] = np.tile([0, 120, 240], len(sup) // 3)
    fijo = np.maximum(r_con, s.unidades(sup).max(axis=0))

    # ---- Comparación A: barrido de S1391 con toda la red, frente a los dos sitios de El Valle
    sv = {a: x[V] for a, x in sect.items()}
    k, d, _, mejor = barrer(fijo[V], sv, T, dec, b)
    i = int(np.argmax(k))
    A = mapa(fijo, sect, T[i])
    f2, q2 = preparar(s2, unidades("A"), BARRIDO, V, "azimut_deg")
    r20 = T.tolist().index(sorted(u[u.sitio == BARRIDO].azimut_deg.astype(int)))
    cv = {"red_completa": mapa_cv(fijo[V], sv, T, mejor, b),
          "dos_sitios": mapa_cv(f2, q2, T, barrer(f2, q2, T, dec, b)[3], b)}
    rng, reps = np.random.default_rng(SEMILLA), {m: [] for m in cv}
    for _ in range(REPLICAS):
        j = cl.remuestreo(g, rng)
        for m, (r, x) in cv.items():
            reps[m].append(list(cl.metricas(dec[j], r[j], x[j]).values()))
    reps = {m: np.array(x) for m, x in reps.items()}
    punt = {m: cl.metricas(dec, *x) for m, x in cv.items()}
    ic = lambda x: np.percentile(x, [2.5, 97.5], axis=0)  # noqa: E731
    guardar([{"mapa": m, "metrica": x, "valor": punt[m][x], "ic_inf": ic(reps[m])[0][n], "ic_sup": ic(reps[m])[1][n]}
             for m in cv for n, x in enumerate(METRICAS)], RES_C / "intervalos.csv", 4)
    lo, hi = ic(reps["red_completa"] - reps["dos_sitios"])
    dif = pd.DataFrame([{"metrica": x, "diferencia": punt["red_completa"][x] - punt["dos_sitios"][x], "ic_inf": lo[n],
                         "ic_sup": hi[n], "resultado": "favorece_red_completa" if lo[n] > 0 else
                         "favorece_dos_sitios" if hi[n] < 0 else "incluye_0"} for n, x in enumerate(METRICAS)])
    guardar(dif, RES_C / "diferencias.csv", 4)
    res = pd.DataFrame([{"sitios": u.sitio.nunique(), "celdas": len(u), "azimuts_S1391": "/".join(map(str, T[i])),
                         "perdida_db": d[i], "kappa_ajuste": k[i], "kappa_con_azimuts_2020": k[r20],
                         **{f"{x}_cv": y for x, y in punt["red_completa"].items()},
                         "pct_valle_cota_aws": 100 * gana.any(axis=0).mean(), "pct_valle_cambia_nivel_aws":
                         100 * cambia.mean()}])
    guardar(res, RES_C / "resumen_A.csv", 4)
    print(res.T.to_string(), "\n\n", dif.round(3).to_string(index=False), "\n")

    otros = pd.concat([con, sup])
    nombres = np.append(otros.sitio.values, BARRIDO)
    m = np.vstack([s.unidades(otros)[:, V], np.max([sv[a] for a in T[i]], axis=0)])
    serv = pd.Series(nombres[m.argmax(axis=0)]).value_counts(normalize=True).mul(100)
    guardar([{"sitio": x, "nombre": u[u.sitio == x].nombre.iloc[0], "parroquia": u[u.sitio == x].parroquia.iloc[0], "pct_el_valle": y}
             for x, y in serv.items()], RES_C / "mejor_servidor.csv", 2)
    print(serv.head(8).round(1).to_string(), "\n")

    # ---- Comparación B
    filas, cob = [], {"lat": p.lat, "lon": p.lon, "rsrp_A": A - d[i]}
    for x in SESIONES:
        n = unidades(x)
        B = np.maximum(A, s2.unidades(n).max(axis=0))
        cob[f"rsrp_{x}"] = B - d[i]
        filas.append({"sesion": x, "sitios_nuevos": n.sitio.nunique(),
                      **mejora(A[V] - d[i], B[V] - d[i], km2, n.sitio.nunique())})
    t = pd.DataFrame(filas)
    for c in ("sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio", "cubierto_B_pct", "media_o_mejor_B_pct"):
        t[f"orden_{c}"] = orden(t.set_index("sesion")[c].to_dict())
    guardar(t, RES_C / "resumen_B.csv", 2)
    guardar(cob, RES_C / "cobertura.csv", 5)
    print(t.set_index("sesion").T.to_string())


if __name__ == "__main__":
    main()
