"""Barrido de los azimuts que faltan (S1391) para que el mapa de Python sea lo más parecido a lo declarado por CNT.

Con S1913 fijo en sus azimuts declarados, se prueban todas las ternas de azimuts de S1391 cada 5°, con al menos 60°
entre sectores vecinos, y con cada terna todas las pérdidas fijas de 0 a 100 dB. Gana la terna con el mayor kappa de
nivel frente a lo declarado en El Valle: la misma regla con que se calibró el análisis de Claro. Se repite con las seis
configuraciones candidatas de ITM.

La terna ganadora se elige mirando lo declarado, así que su kappa es optimista. Por eso la configuración se elige y se
informa con validación cruzada espacial anidada: para evaluar cada bloque de 1 km se repite el barrido completo (terna
y pérdida) sin ese bloque.

Dos comprobaciones de si el barrido encuentra los azimuts físicos o solo unos que dan un mapa parecido:
  1. S1391: la terna del barrido frente a la que CNT declaró en 2020 para el mismo sitio y banda (no se usa al barrer).
  2. Prueba a ciegas con S1913: se esconden sus azimuts, que sí se conocen, y se buscan con el mismo barrido.

También se marcan las ternas «equivalentes» a la ganadora: aquellas en que el intervalo del 95 % de la diferencia de
kappa (2000 réplicas bootstrap por bloques de 1 km) incluye el 0. La Comparación B se repite con todas ellas
(estabilidad.py).

Salidas en resultados/barrido/: configuraciones.csv, combinaciones.csv, elegido.csv, comprobacion.csv,
combinaciones_S1913.csv, seleccion_cv.csv.

Uso (después de perdidas.py; unos minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\barrido.py
"""
import numpy as np
import pandas as pd

from comun_cnt import (BARRIDO, BLOQUE_M, CONFIG, FIJO, PASO_AZ, RES_Z, SEMILLA, barrer, base, cl, error_azimut,
                       guardar, indice_bloque, kappas, senal, trios, unidades)

REPLICAS = 2000


def preparar(s, u, sitio, filas, azimuts_otro):
    """RSRP del otro sitio (fijo) y de ``sitio`` apuntando a cada azimut, en los puntos ``filas``."""
    otro = u[u.sitio != sitio].copy()
    otro["azimut_deg"] = otro[azimuts_otro]
    f = u[u.sitio == sitio].iloc[0]
    sect = {a: s.sector(f.clave, f.potencia_dbm, f.ganancia_dbi, a)[filas] for a in range(0, 360, PASO_AZ)}
    return s.unidades(otro).max(axis=0)[filas], sect


def mapa(fijo, sect, terna):
    return np.maximum(fijo, np.max([sect[int(a)] for a in terna], axis=0))


def mapa_cv(fijo, sect, T, mejor, b):
    """RSRP y pérdida de cada punto con el barrido hecho sin su bloque."""
    r, d = np.empty(len(b)), np.empty(len(b))
    for j, (i, perd) in enumerate(mejor):
        q = b == j
        r[q], d[q] = mapa(fijo, sect, T[i])[q], perd
    return r, d


def equivalentes(conf, k):
    """True en las ternas cuyo kappa no se distingue del de la mejor (bootstrap pareado por bloques)."""
    nt, nb = conf.shape[:2]
    w = np.random.default_rng(SEMILLA).multinomial(nb, np.full(nb, 1 / nb), REPLICAS).astype(float)

    def replicas(c):
        m = (w @ c.reshape(len(c), nb, 16).transpose(1, 0, 2).reshape(nb, -1).astype(float))
        return kappas(m.reshape(REPLICAS, len(c), 4, 4).transpose(2, 3, 1, 0))   # ternas × réplicas
    ref = replicas(conf[[int(np.argmax(k))]])
    return np.concatenate([np.percentile(ref - replicas(conf[i:i + 400]), 2.5, axis=1) <= 0
                           for i in range(0, nt, 400)])


def comprobar(prueba, sitio, real, T, k, eq, d):
    """Terna del barrido frente a la real, y frente a lo que daría elegir una terna al azar."""
    e = np.array([error_azimut(t, real) for t in T])
    i, r = int(np.argmax(k)), int(np.flatnonzero((T == sorted(real)).all(axis=1))[0])
    return {"prueba": prueba, "sitio": sitio, "real": "/".join(f"{x:.0f}" for x in sorted(real)),
            "barrido": "/".join(map(str, T[i])), "error_medio_deg": e[i], "error_azar_deg": e.mean(),
            "pct_ternas_al_azar_mejores": 100 * (e < e[i]).mean(), "kappa_barrido": k[i], "kappa_real": k[r],
            "puesto_real": int((k > k[r]).sum()) + 1, "ternas": len(T), "kappa_min": k.min(),
            "kappa_mediana": np.median(k), "equivalentes": int(eq.sum()), "real_es_equivalente": bool(eq[r]),
            "perdida_barrido_db": d[i], "perdida_real_db": d[r]}, e


def main():
    p, _ = base()
    V = np.flatnonzero(p.el_valle.values)
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    T, u = trios(), unidades("A")
    print(f"El Valle: {len(V)} puntos en {b.max() + 1} bloques de {BLOQUE_M} m; {len(T)} ternas × 101 pérdidas\n")

    conf, guardado = [], {}
    for c in CONFIG:
        fijo, sect = preparar(senal(c), u, BARRIDO, V, "azimut_deg")
        k, d, m, mejor = barrer(fijo, sect, T, dec, b)
        i = int(np.argmax(k))
        rcv, dcv = mapa_cv(fijo, sect, T, mejor, b)
        cv, aj = cl.metricas(dec, rcv, dcv), cl.metricas(dec, mapa(fijo, sect, T[i]), d[i])
        assert np.isclose(aj["kappa_nivel"], k[i])          # el barrido rápido coincide con la métrica de Claro
        conf.append({"configuracion": c, "nombre": CONFIG[c]["nombre"], "az1": T[i][0], "az2": T[i][1],
                     "az3": T[i][2], "perdida_db": d[i], **{f"{x}_cv": v for x, v in cv.items()},
                     **{f"{x}_ajuste": v for x, v in aj.items()}})
        guardado[c] = (k, d, m, mejor)
        print(f"{c:13s} {'/'.join(map(str, T[i])):12s} pérdida {d[i]} dB, kappa {k[i]:.3f} (validación cruzada "
              f"{cv['kappa_nivel']:.3f})", flush=True)
    conf = pd.DataFrame(conf)
    c = conf.loc[conf.kappa_nivel_cv.idxmax(), "configuracion"]
    conf["elegida"] = conf.configuracion == c
    guardar(conf, RES_Z / "configuraciones.csv")
    guardar(conf[conf.elegida], RES_Z / "elegido.csv")

    k, d, m, mejor = guardado[c]
    eq = equivalentes(m, k)
    real = u[u.sitio == BARRIDO].azimut_rfe_deg.values
    f1, e = comprobar("azimuts declarados en 2020 (otros Cell ID)", BARRIDO, real, T, k, eq, d)
    guardar({"az1": T[:, 0], "az2": T[:, 1], "az3": T[:, 2], "perdida_db": d, "kappa": k, "equivalente": eq,
             "error_frente_2020_deg": e}, RES_Z / "combinaciones.csv", 5)
    sel = pd.Series(["/".join(map(str, T[i])) for i, _ in mejor]).value_counts()
    sel.rename_axis("terna").rename("bloques").to_csv(RES_Z / "seleccion_cv.csv", encoding="utf-8")

    # Prueba a ciegas: S1391 con los azimuts de 2020 y S1913 como si no se conociera.
    fijo, sect = preparar(senal(c), u, FIJO, V, "azimut_rfe_deg")
    k, d, m, _ = barrer(fijo, sect, T, dec, b)
    eq = equivalentes(m, k)
    f2, e = comprobar("a ciegas (azimuts actuales escondidos)", FIJO, u[u.sitio == FIJO].azimut_deg.values, T, k, eq, d)
    guardar({"az1": T[:, 0], "az2": T[:, 1], "az3": T[:, 2], "perdida_db": d, "kappa": k, "equivalente": eq,
             "error_frente_real_deg": e}, RES_Z / "combinaciones_S1913.csv", 5)
    guardar([f1, f2], RES_Z / "comprobacion.csv")
    print(f"\nElegida: {c}\n{sel.head(6).to_string()}\n\n{pd.DataFrame([f1, f2]).T.to_string()}")


if __name__ == "__main__":
    main()
