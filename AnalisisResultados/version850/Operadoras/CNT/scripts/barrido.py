"""Comprobación: ¿cambiaría el mapa con otros azimuts en S1391? Barrido de todas las ternas posibles.

El análisis usa los azimuts que CNT declaró en 2020. Como esa declaración lleva los Cell ID anteriores, aquí se buscan sin
usarla: con S1913 fijo, se prueban todas las ternas de azimuts de S1391 cada 5°, con al menos 60° entre sectores vecinos,
y con cada una todas las pérdidas fijas de 0 a 100 dB. Gana la terna con el mayor kappa de nivel en El Valle. Se usa la
configuración de ITM elegida en configuracion.py.

Dos comprobaciones de si el barrido encuentra los azimuts físicos o solo unos que dan un mapa parecido:
  1. S1391: la terna del barrido frente a la que CNT declaró en 2020.
  2. Prueba a ciegas con S1913: se esconden sus azimuts, declarados con los Cell ID actuales, y se buscan igual.

También se marcan las ternas «equivalentes» a la ganadora: aquellas en que el intervalo del 95 % de la diferencia de
kappa (2000 réplicas bootstrap por bloques de 1 km) incluye el 0. Son las que lo declarado no permite descartar, y la
Comparación B se repite con todas ellas (estabilidad_cnt.py).

Salidas en resultados/barrido/: combinaciones.csv, combinaciones_S1913.csv, comprobacion.csv y seleccion_cv.csv.

Uso (después de configuracion.py; unos minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\barrido.py
"""
import numpy as np
import pandas as pd

from comun_cnt import (BARRIDO, BLOQUE_M, FIJO, PASO_AZ, RES_Z, SEMILLA, barrer, base, cl, elegido, error_azimut, guardar,
                       indice_bloque, kappas, senal, trios, unidades)

REPLICAS = 2000


def preparar(s, u, sitio, filas):
    """RSRP del otro sitio (fijo) y de ``sitio`` apuntando a cada azimut, en los puntos ``filas``."""
    f = u[u.sitio == sitio].iloc[0]
    sect = {a: s.sector(f.clave, f.potencia_dbm, f.ganancia_dbi, a)[filas] for a in range(0, 360, PASO_AZ)}
    return s.unidades(u[u.sitio != sitio]).max(axis=0)[filas], sect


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


def barrer_sitio(prueba, sitio, s, u, V, dec, b, T, archivo):
    """Barre los azimuts de ``sitio`` con el otro en los declarados, y los compara con los que declaró."""
    fijo, sect = preparar(s, u, sitio, V)
    k, d, m, mejor = barrer(fijo, sect, T, dec, b)
    i = int(np.argmax(k))
    assert np.isclose(cl.metricas(dec, mapa(fijo, sect, T[i]), d[i])["kappa_nivel"], k[i])  # igual que la métrica de Claro
    eq = equivalentes(m, k)
    f, e = comprobar(prueba, sitio, u[u.sitio == sitio].azimut_deg.values, T, k, eq, d)
    guardar({"az1": T[:, 0], "az2": T[:, 1], "az3": T[:, 2], "perdida_db": d, "kappa": k, "equivalente": eq,
             "error_frente_declarado_deg": e}, RES_Z / archivo, 5)
    return f, mejor


def main():
    p, _ = base()
    V = np.flatnonzero(p.el_valle.values)
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    T, u, s = trios(), unidades("A"), senal(elegido()[0])
    print(f"El Valle: {len(V)} puntos en {b.max() + 1} bloques de {BLOQUE_M} m; {len(T)} ternas × 101 pérdidas\n")
    f1, mejor = barrer_sitio("declarados en 2020 (Cell ID anteriores)", BARRIDO, s, u, V, dec, b, T, "combinaciones.csv")
    f2, _ = barrer_sitio("a ciegas (Cell ID actuales)", FIJO, s, u, V, dec, b, T, "combinaciones_S1913.csv")
    guardar([f1, f2], RES_Z / "comprobacion.csv")
    sel = pd.Series(["/".join(map(str, T[i])) for i, _ in mejor]).value_counts()
    sel.rename_axis("terna").rename("bloques").to_csv(RES_Z / "seleccion_cv.csv", encoding="utf-8")
    print(f"{sel.head(6).to_string()}\n\n{pd.DataFrame([f1, f2]).T.to_string()}")


if __name__ == "__main__":
    main()
