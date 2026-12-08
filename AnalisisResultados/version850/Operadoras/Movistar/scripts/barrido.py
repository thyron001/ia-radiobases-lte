"""Barrido de los azimuts que Movistar no declara, para que el mapa de Python sea lo más parecido a lo declarado.

Cada uno de los tres sitios tiene declarado el azimut del sector A y faltan los de B y C. Con los A fijos, se prueban todas
las combinaciones de los seis azimuts cada 10°, con al menos 60° entre sectores vecinos: 190 parejas por sitio y 6 859 000
combinaciones de los tres. Con cada una se prueban todas las pérdidas fijas de 0 a 100 dB. Gana la combinación con el mayor
kappa de nivel frente a lo declarado en El Valle, la misma regla con que se calibraron Claro y CNT; si varias empatan, la de
sectores más repartidos. Se repite con las seis configuraciones candidatas de ITM.

La combinación ganadora se elige mirando lo declarado, así que su kappa es optimista. Por eso la configuración se elige y se
informa con validación cruzada espacial anidada: para evaluar cada bloque de 1 km se repite el barrido completo (azimuts y
pérdida) sin ese bloque. Con la configuración elegida se hace también con bloques de 500 y 1500 m, para comparacion_A.py.

El barrido da unos azimuts con los que el mapa se parece a lo declarado, no necesariamente los de las antenas. Para saber
cuánto depende el resultado de ellos se toman 20 000 combinaciones al azar, cada una con su pérdida calibrada, y se marcan
las «equivalentes» a la ganadora: aquellas en que el intervalo del 95 % de la diferencia de kappa (2000 réplicas bootstrap
por bloques de 1 km) incluye el 0. Con ellas se repite la Comparación B en estabilidad_movistar.py.

Cómo se prueban tantas combinaciones:
  - Un punto queda por debajo de un umbral solo si ninguno de los tres sitios lo supera. El número de esos puntos, para todas
    las parejas de un sitio contra todas las de otro, es un producto de matrices (_bajo).
  - Quitar un bloque de n puntos solo puede subir el kappa hasta cierto límite (_techo). Las combinaciones que ni así alcanzan
    a la ganadora no pueden ganar sin ese bloque, y no hace falta evaluarlas (_sin_bloque).

Salidas en resultados/barrido/: configuraciones.csv, perfil.csv (mejor kappa posible con un sector en cada azimut),
seleccion_cv.csv (azimuts y pérdida elegidos sin cada bloque) y muestra.csv.

Uso (después de perdidas.py; unos 15 minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\barrido.py
"""
import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"            # el reparto se hace por procesos, un núcleo cada uno
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from comun_movistar import (BLOQUE_M, CONFIG, PERDIDAS, RES_Z, SEMILLA, SITIOS, base, cl, guardar, indice_bloque,  # noqa: E402
                            kappas, pares, senal, unidades)

PROCESOS = max(1, (os.cpu_count() or 2) - 2)
BLOQUES_PRUEBA = [500, 1000, 1500]
MUESTRA, REPLICAS = 20_000, 2000
UMBRALES = 141                      # dBm enteros de −140 a 0: los tres niveles con 0 a 100 dB de pérdida
TROZO = 200                         # combinaciones que se evalúan juntas (que quepan en la memoria caché)
_W = {}


# ---------------------------------------------------------------- señal de cada sitio con cada pareja de azimuts
def senales(s, u, filas):
    """Por sitio: parejas (B, C) y RSRP (parejas × puntos) con el sector A fijo."""
    P, R = [], []
    for x in SITIOS:
        q = u[u.sitio == x]
        f = q[q.declarado].iloc[0]
        p = pares(int(f.azimut_deg))
        sec = {a: s.sector(f.clave, f.potencia_dbm, f.ganancia_dbi, a)[filas] for a in {int(f.azimut_deg), *p.ravel()}}
        P.append(p)
        R.append(np.array([np.maximum(sec[int(f.azimut_deg)], np.maximum(sec[b], sec[c])) for b, c in p]))
    return P, R


def mapa(R, ijk):
    return np.maximum(np.maximum(R[0][ijk[0]], R[1][ijk[1]]), R[2][ijk[2]])


# ---------------------------------------------------------------- barrido exhaustivo (en procesos paralelos)
def _iniciar(Q, dec, bloques):
    """Guarda en cada proceso la RSRP entera de los tres sitios, con los puntos por nivel declarado y por bloque."""
    o = np.argsort(dec, kind="stable")
    n = np.bincount(dec, minlength=4).astype(float)                 # puntos declarados en cada nivel (sin, baja, media, alta)
    _W.update(Q=[q[:, o] for q in Q], tramos=[slice(*np.searchsorted(dec[o], (c, c + 1))) for c in range(4)], n=n, bloques=[])
    for b in bloques:
        o, nb = np.argsort(b, kind="stable"), b.max() + 1
        en_bloque = np.bincount(b * 4 + dec, minlength=4 * nb).reshape(nb, 4).astype(float)
        _W["bloques"].append({"Q": [q[:, o] for q in Q], "dec": dec[o].astype(np.int8), "resto": n - en_bloque,
                              "inicio": np.searchsorted(b[o], np.arange(nb)), "mayor": en_bloque.sum(axis=1).max()})
        assert _W["bloques"][-1]["mayor"] < 128                     # los puntos de un bloque se cuentan con enteros de 8 bits


def _bajo(i):
    """Puntos por debajo de cada umbral con la pareja ``i`` del primer sitio y cada (j, k) de los otros dos.

    Con n_c = puntos declarados en el nivel c por debajo del umbral, devuelve n0 − n1, n1 − n2, n2 − n3 y n0 + … + n3:
    lo que hace falta para el kappa con cualquier pérdida."""
    Q = _W["Q"]
    r = np.maximum(Q[0][i], Q[1])
    s = np.empty((4, UMBRALES, len(Q[1]) * len(Q[2])), np.float32)
    for t in range(UMBRALES):
        n = [((r[:, z] < t - 140).astype(np.float32) @ (Q[2][:, z] < t - 140).astype(np.float32).T).ravel()
             for z in _W["tramos"]]
        s[0, t], s[1, t], s[2, t], s[3, t] = n[0] - n[1], n[1] - n[2], n[2] - n[3], n[0] + n[1] + n[2] + n[3]
    return s


def _cuentas(s, d):
    """Aciertos y aciertos esperados por azar (por el total de puntos) de todas las (j, k) con la pérdida ``d``."""
    n, (baja, media, alta) = _W["n"], s[3, [d, d + 20, d + 40]].astype(float)
    return ((s[0, d] + s[1, d + 20] + s[2, d + 40]).astype(float) + n[3],
            baja * (n[0] - n[1]) + media * (n[1] - n[2]) + alta * (n[2] - n[3]) + n.sum() * n[3])


def _techo(s, d, n):
    """El kappa más alto que puede alcanzar cada (j, k) al quitar un bloque de hasta ``n`` puntos.

    Kappa = 1 − N·F / (N² − azar), con F = fallos. Al quitar n puntos los fallos bajan como mucho en n, y N² − azar (parejas
    de puntos declarado y simulado con distinto nivel) baja como poco en n·(2N − m) − n², con m = puntos del nivel declarado
    más frecuente más los del simulado más frecuente."""
    (acierto, azar), N, t = _cuentas(s, d), _W["n"].sum(), s[3]
    m = _W["n"].max() + np.maximum.reduce([t[d], t[d + 20] - t[d], t[d + 40] - t[d + 20], N - t[d + 40]])
    return 1 - (N - n) * (N - acierto - n) / (N * N - azar - n * (2 * N - m) + n * n)


def _global(i):
    """Con la pareja ``i`` del primer sitio: mejor kappa, cuántas (j, k) lo alcanzan y el mejor con cada pareja de los otros."""
    s, N, forma = _bajo(i), _W["n"].sum(), (len(_W["Q"][1]), len(_W["Q"][2]))
    mejor, por_jk = (-np.inf, 0, 0), np.full(forma, -np.inf)
    for d in PERDIDAS:
        acierto, azar = _cuentas(s, d)
        k = (N * acierto - azar) / (N * N - azar)
        m = int(k.argmax())
        if k[m] > mejor[0]:
            mejor = (float(k[m]), int(d), m)
        np.maximum(por_jk, k.reshape(forma), out=por_jk)
    return mejor, int((por_jk == mejor[0]).sum()), por_jk.max(axis=1), por_jk.max(axis=0)


def _sin_bloque(x):
    """Con la pareja ``i`` del primer sitio y cada división en bloques: mejor kappa, pérdida y (j, k) sin cada bloque.

    Solo se evalúan las combinaciones cuyo techo llega al piso de la división: un kappa que la ganadora global alcanza sin
    cualquiera de sus bloques."""
    i, pisos = x
    s, sal = _bajo(i), []
    for w, piso in zip(_W["bloques"], pisos):
        Q, resto, nb, n3 = w["Q"], w["resto"], len(w["inicio"]), len(w["Q"][2])
        N, r1 = resto.sum(axis=1), np.maximum(Q[0][i], Q[1])
        mejor, quien, evaluadas = np.full(nb, -np.inf), np.zeros((nb, 2), int), 0
        for d in PERDIDAS:
            c = np.flatnonzero(_techo(s, d, w["mayor"]) >= piso)
            evaluadas += len(c)
            for a in range(0, len(c), TROZO):
                m = c[a:a + TROZO]
                r = np.maximum(r1[m // n3], Q[2][m % n3])
                sim = [(r >= d - u).view(np.int8) for u in (140, 120, 100)]                     # baja, media y alta o mejor
                v = [(sim[0] + sim[1] + sim[2] == w["dec"]).view(np.int8), *sim]
                v = [np.add.reduceat(x, w["inicio"], axis=1, dtype=np.int8) for x in v]         # suma en cada bloque
                acierto, *sim = (x.sum(axis=1, keepdims=True, dtype=float) - x for x in v)      # suma sin cada bloque
                azar = N * resto[:, 0] + sum(x * (resto[:, q + 1] - resto[:, q]) for q, x in enumerate(sim))
                k = (N * acierto - azar) / (N * N - azar)
                q = k.argmax(axis=0)
                k = k[q, np.arange(nb)]
                g = k > mejor
                mejor[g], quien[g, 0], quien[g, 1] = k[g], d, m[q][g]
        sal.append((mejor, quien, evaluadas))
    return sal


def barrer(R, dec, bloques=()):
    """Barrido exhaustivo de las parejas de los tres sitios con cada pérdida de 0 a 100 dB.

    R         RSRP de cada sitio con cada pareja (parejas × puntos)
    dec       nivel declarado de cada punto (0…3)
    bloques   divisiones en bloques (índice 0…B−1 de cada punto); con cada una se repite el barrido sin cada bloque

    Devuelve el mejor (kappa, pérdida, (i, j, k)), cuántas combinaciones lo alcanzan, el mejor kappa con cada pareja de cada
    sitio y, por división, la lista de (pérdida, (i, j, k)) elegida sin cada bloque."""
    Q = [np.clip(np.floor(r), -141, 0).astype(np.int16) for r in R]
    n1, n3, sin = len(Q[0]), len(Q[2]), []
    with ProcessPoolExecutor(PROCESOS, initializer=_iniciar, initargs=(Q, dec, bloques)) as ex:
        g = list(ex.map(_global, range(n1)))
        i = int(np.argmax([x[0][0] for x in g]))
        k, d, m = g[i][0]
        mejor = (i, *divmod(m, n3))
        c = cl.codigo(mapa(R, mejor) - d)
        pisos = [min(cl.kappa(cl.confusion(dec[b != j], c[b != j])) for j in range(b.max() + 1)) - 1e-9 for b in bloques]
        s = list(ex.map(_sin_bloque, [(a, pisos) for a in range(n1)])) if bloques else []
    for x in zip(*s):                                                           # una división: lo mejor de cada pareja i
        a = np.argmax([y[0] for y in x], axis=0)
        sin.append([(int(x[y][1][j, 0]), (int(y), *divmod(int(x[y][1][j, 1]), n3))) for j, y in enumerate(a)])
        print(f"  {len(a)} bloques: {sum(y[2] for y in x)} combinaciones y pérdidas evaluadas sin cada uno", flush=True)
    return (k, d, mejor), sum(x[1] for x in g if x[0][0] == k), [np.array([x[0][0] for x in g]), np.max(
        [x[2] for x in g], axis=0), np.max([x[3] for x in g], axis=0)], sin


def mapa_cv(R, sin, bloque):
    """RSRP y pérdida de cada punto con el barrido hecho sin su bloque."""
    r, d = np.empty(len(bloque)), np.empty(len(bloque))
    for b, (perd, ijk) in enumerate(sin):
        q = bloque == b
        r[q], d[q] = mapa(R, ijk)[q], perd
    return r, d


# ---------------------------------------------------------------- combinaciones al azar y equivalentes
def calibrar_por_bloque(r, dec, bloque):
    """Pérdida con el mayor kappa, ese kappa y la matriz simulado × declarado de cada bloque con esa pérdida."""
    nb = bloque.max() + 1
    q = np.clip(np.floor(r), -141, 0).astype(int) + 141
    h = np.bincount((bloque * 4 + dec) * 142 + q, minlength=nb * 4 * 142).reshape(nb, 4, 142)
    ac = h[..., ::-1].cumsum(axis=-1)[..., ::-1]                                # puntos con RSRP ≥ cada entero
    alta, media, baja = (ac[..., c + PERDIDAS] for c in (41, 21, 1))
    m = np.stack([ac[..., :1] - baja, baja - media, media - alta, alta])        # simulado × bloque × declarado × pérdida
    k = kappas(m.sum(axis=1))
    d = int(np.argmax(k))
    return int(PERDIDAS[d]), k[d], m[..., d].transpose(1, 0, 2)


def equivalentes(conf, ref):
    """True en las combinaciones cuyo kappa no se distingue del de ``ref`` (bootstrap pareado por bloques)."""
    nb = len(ref)
    w = np.random.default_rng(SEMILLA).multinomial(nb, np.full(nb, 1 / nb), REPLICAS).astype(float)

    def replicas(c):
        m = w @ c.reshape(len(c), nb, 16).transpose(1, 0, 2).reshape(nb, -1).astype(float)
        return kappas(m.reshape(REPLICAS, len(c), 4, 4).transpose(2, 3, 1, 0))  # combinaciones × réplicas
    r = replicas(ref[None])
    return np.concatenate([np.percentile(r - replicas(conf[i:i + 400]), 2.5, axis=1) <= 0
                           for i in range(0, len(conf), 400)])


def main():
    p, _ = base()
    V = np.flatnonzero(p.el_valle.values)
    dec, b = cl.codigo_declarado(p)[V], {x: indice_bloque(p.iloc[V], x) for x in BLOQUES_PRUEBA}
    u, conf, guardado = unidades("A"), [], {}
    for c in CONFIG:
        t0 = time.time()
        P, R = senales(senal(c), u, V)
        (k, d, ijk), empates, pareja, (sin,) = barrer(R, dec, [b[BLOQUE_M]])
        r = mapa(R, ijk)
        cv, aj = cl.metricas(dec, *mapa_cv(R, sin, b[BLOQUE_M])), cl.metricas(dec, r, d)
        assert np.isclose(aj["kappa_nivel"], k, atol=1e-5) and cl.calibrar(dec, r)[0] == d   # igual que la métrica de Claro
        az = {f"{s}_{x}": P[n][ijk[n]][m] for n, s in enumerate(SITIOS) for m, x in enumerate("BC")}
        conf.append({"configuracion": c, "nombre": CONFIG[c]["nombre"], **az, "perdida_db": d, "empatadas": empates,
                     **{f"{x}_cv": v for x, v in cv.items()}, **{f"{x}_ajuste": v for x, v in aj.items()}})
        guardado[c] = (P, R, ijk, pareja, {BLOQUE_M: sin})
        print(f"{c:13s} {' '.join(f'{s}: {P[n][ijk[n]][0]}/{P[n][ijk[n]][1]}°' for n, s in enumerate(SITIOS))}; pérdida {d} dB, "
              f"kappa {k:.3f} (validación cruzada {cv['kappa_nivel']:.3f}); {time.time() - t0:.0f} s", flush=True)
    conf = pd.DataFrame(conf)
    c = conf.loc[conf.kappa_nivel_cv.idxmax(), "configuracion"]
    conf["elegida"] = conf.configuracion == c
    guardar(conf, RES_Z / "configuraciones.csv")
    P, R, ijk, pareja, sin = guardado[c]
    n = [len(x) for x in P]
    print(f"\nElegida: {c}. {len(V)} puntos; {n[0]} × {n[1]} × {n[2]} = {n[0] * n[1] * n[2]} combinaciones × {len(PERDIDAS)} "
          "pérdidas", flush=True)

    # Mejor kappa posible cuando uno de los dos sectores buscados apunta a cada azimut.
    guardar([{"sitio": s, "azimut_deg": a, "kappa_maximo": pareja[m][(P[m] == a).any(axis=1)].max()}
             for m, s in enumerate(SITIOS) for a in sorted(set(P[m].ravel()))], RES_Z / "perfil.csv", 5)

    # Lo elegido sin cada bloque, con los tres tamaños.
    otros = [x for x in BLOQUES_PRUEBA if x != BLOQUE_M]
    sin.update(zip(otros, barrer(R, dec, [b[x] for x in otros])[3]))
    guardar([{"bloque_m": x, "bloque": j, **{f"{s}_{y}": P[m][q[m]][z] for m, s in enumerate(SITIOS) for z, y in enumerate("BC")},
              "perdida_db": d} for x in BLOQUES_PRUEBA for j, (d, q) in enumerate(sin[x])], RES_Z / "seleccion_cv.csv")

    # Combinaciones al azar, cada una con su pérdida, y cuáles equivalen a la ganadora.
    rng = np.random.default_rng(SEMILLA)
    X = np.unravel_index(rng.choice(n[0] * n[1] * n[2], MUESTRA, replace=False), n)
    z = [calibrar_por_bloque(mapa(R, x), dec, b[BLOQUE_M]) for x in zip(*X)]
    eq = equivalentes(np.array([x[2] for x in z], np.int16), calibrar_por_bloque(mapa(R, ijk), dec, b[BLOQUE_M])[2])
    t = pd.DataFrame({f"{s}_{x}": P[m][X[m], q] for m, s in enumerate(SITIOS) for q, x in enumerate("BC")})
    t["perdida_db"], t["kappa"], t["equivalente"] = [x[0] for x in z], [x[1] for x in z], eq
    guardar(t, RES_Z / "muestra.csv", 5)
    print(f"Muestra de {MUESTRA}: kappa {t.kappa.min():.3f} a {t.kappa.max():.3f}, mediana {t.kappa.median():.3f}; "
          f"equivalentes a la ganadora {100 * eq.mean():.1f} %")


if __name__ == "__main__":
    main()
