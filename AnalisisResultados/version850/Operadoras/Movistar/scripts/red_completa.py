"""Extensión: las Comparaciones A y B con los sitios LTE de Movistar de fuera de El Valle.

Redes, además de los tres sitios del análisis:
    con_turi        los tres sitios y S148 CUENCA_TURI, a 110 m del límite, el de fuera que a más parte de El Valle llega
    red_completa    los 123 sitios LTE exteriores de la zona, con 700 y 1900 MHz

No se repite el barrido: los tres sitios de El Valle conservan sus azimuts, en las dos bandas, y solo se vuelve a calibrar la
pérdida. En los sitios de fuera se usa el azimut declarado y, donde falta, uno supuesto (definir_escenarios.py). Para saber si
esos supuestos importan se prueban los dos extremos:
    solo_declarados     sin los sectores de fuera con azimut supuesto
    cota_superior       con ellos radiando su máximo en todas las direcciones, más de lo que puede dar cualquier azimut

Las métricas de A llevan la misma validación cruzada en todas las redes: cada bloque de 1 km se evalúa con los azimuts y la
pérdida elegidos sin él.

Salidas en resultados/red_completa/: redes.csv (pérdida y métricas de A), intervalos.csv, diferencias.csv, sitios.csv (a qué
parte de El Valle llega cada sitio por sí solo, y en cuál es el mejor servidor de la red completa), resumen_B.csv y
cobertura.csv (red completa).

Uso (después de comparacion_B.py; un minuto):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\red_completa.py
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from comun_movistar import (BLOQUE_M, METRICAS, RES_A, RES_C, RES_RED, RES_Z, SEMILLA, SESIONES, SITIOS, Senal, base, cl, elegido,
                            guardar, indice_bloque, mejora, orden, senal, unidades)
from perdidas import calcular

REPLICAS = 2000
TURI = "S148"


def girar(u, az):
    """Copia de las unidades con los azimuts de B y C de los sitios de El Valle; ``az`` es {sitio: (B, C)}."""
    u = u.copy()
    for s, bc in az.items():
        for x, a in zip("BC", bc):
            u.loc[(u.sitio == s) & (u.sector == x), "azimut_deg"] = float(a)
    return u


def main():
    RES_C.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    V, km2 = np.flatnonzero(p.el_valle.values), paso ** 2 / 1e6
    dec, b = cl.codigo_declarado(p)[V], indice_bloque(p.iloc[V])
    g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
    config, az, _ = elegido()
    u = pd.read_csv(RES_RED / "unidades_red.csv")
    s, s2 = Senal(calcular(u, config)), senal(config)           # toda la red, y los sitios recomendados

    # ---- señal de cada parte de la red
    valle, fuera = u[u.sitio.isin(SITIOS)], u[~u.sitio.isin(SITIOS)]
    seguro, sup = fuera[fuera.azimut != "supuesto"], fuera[fuera.azimut == "supuesto"]
    v700 = valle[valle.banda_mhz == 700]
    cota = np.max([s.omni(f.clave, f.potencia_dbm, f.ganancia_dbi) for f in sup.itertuples()], axis=0)
    r_seguro, r_fuera = s.unidades(seguro).max(axis=0), s.unidades(fuera).max(axis=0)
    # Cada red: sus sectores de El Valle, la señal que llega de fuera y cuántos sitios de fuera tiene.
    redes = {"tres_sitios": (v700, np.full(len(p), -999.0), 0),
             "con_turi": (v700, s.unidades(fuera[fuera.sitio == TURI]).max(axis=0), 1),
             "red_completa": (valle, r_fuera, fuera.sitio.nunique()),
             "solo_declarados": (valle, r_seguro, seguro.sitio.nunique()),
             "cota_superior": (valle, np.maximum(r_seguro, cota), fuera.sitio.nunique())}

    # ---- Comparación A
    sel = pd.read_csv(RES_Z / "seleccion_cv.csv").query("bloque_m == @BLOQUE_M")
    grupos = list(sel.groupby([f"{x}_{y}" for x in SITIOS for y in "BC"]).bloque.apply(list).items())
    A, cal, cv, filas = {}, {}, {}, []
    for n, (q, ext, sitios) in redes.items():
        A[n] = np.maximum(s.unidades(girar(q, az)).max(axis=0), ext)
        cal[n], k = cl.calibrar(dec, A[n][V])
        r, d = np.empty(len(V)), np.empty(len(V))
        for x, bloques in grupos:
            t = np.maximum(s.unidades(girar(q, {y: x[2 * i:2 * i + 2] for i, y in enumerate(SITIOS)})).max(axis=0), ext)[V]
            for j in bloques:
                resto = b != j
                r[g[j]], d[g[j]] = t[g[j]], cl.calibrar(dec[resto], t[resto])[0]
        cv[n] = (r, d)
        filas.append({"red": n, "sitios": q.sitio.nunique() + sitios, "perdida_db": cal[n], "kappa_ajuste": k,
                      **{f"{x}_cv": y for x, y in cl.metricas(dec, r, d).items()},
                      "cubierto_pct": 100 * (cl.codigo(A[n][V] - cal[n]) > 0).mean()})
        print(f"{n}: listo", flush=True)
    guardar(filas, RES_C / "redes.csv", 6)
    ia = pd.read_csv(RES_A / "intervalos.csv").query("bloque_m == @BLOQUE_M").set_index("metrica").valor
    assert np.allclose([filas[0][f"{x}_cv"] for x in METRICAS], ia[METRICAS], atol=0.001)   # la misma de comparacion_A.py

    rng, reps = np.random.default_rng(SEMILLA), {n: [] for n in redes}
    for _ in range(REPLICAS):
        j = cl.remuestreo(g, rng)
        for n, (r, d) in cv.items():
            reps[n].append(list(cl.metricas(dec[j], r[j], d[j]).values()))
    reps, inter, difs = {n: np.array(x) for n, x in reps.items()}, [], []
    for n, f in zip(redes, filas):
        lo, hi = np.percentile(reps[n], [2.5, 97.5], axis=0)
        inter += [{"red": n, "metrica": x, "valor": f[f"{x}_cv"], "ic_inf": lo[i], "ic_sup": hi[i]}
                  for i, x in enumerate(METRICAS)]
        if n != "tres_sitios":
            lo, hi = np.percentile(reps[n] - reps["tres_sitios"], [2.5, 97.5], axis=0)
            difs += [{"red": n, "metrica": x, "diferencia": f[f"{x}_cv"] - filas[0][f"{x}_cv"], "ic_inf": lo[i], "ic_sup": hi[i],
                      "resultado": "favorece_red_mayor" if lo[i] > 0 else "favorece_tres_sitios" if hi[i] < 0 else "incluye_0"}
                     for i, x in enumerate(METRICAS)]
    guardar(inter, RES_C / "intervalos.csv", 6)
    guardar(difs, RES_C / "diferencias.csv", 6)

    # ---- cada sitio de la red
    q, w = girar(u, az), u.drop_duplicates("sitio")
    r = s.unidades(q)[:, V]
    serv = pd.Series(q.sitio.values[r.argmax(axis=0)]).value_counts(normalize=True).mul(100)
    xy = gpd.GeoSeries(gpd.points_from_xy(w.lon, w.lat), crs=4326).to_crs(cl.UTM)
    sit = w[["sitio", "nombre", "parroquia"]].assign(
        distancia_m=xy.distance(cl.el_valle()).values,
        llega_pct=[100 * (r[q.sitio.values == x].max(axis=0) - cal["red_completa"] >= -140).mean() for x in w.sitio],
        mejor_servidor_pct=w.sitio.map(serv).fillna(0)).sort_values(["mejor_servidor_pct", "llega_pct"], ascending=False)
    guardar(sit, RES_C / "sitios.csv", 4)

    # ---- Comparación B
    nuevos = {x: unidades(x) for x in SESIONES}
    rn = {x: s2.unidades(q).max(axis=0) for x, q in nuevos.items()}
    t = pd.DataFrame([{"red": n, "sesion": x, "sitios_nuevos": nuevos[x].sitio.nunique(),
                       **mejora((A[n] - cal[n])[V], (np.maximum(A[n], rn[x]) - cal[n])[V], km2, nuevos[x].sitio.nunique())}
                      for n in redes for x in SESIONES])
    for c in ("sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio", "cubierto_B_pct", "media_o_mejor_B_pct"):
        t[f"orden_{c}"] = t.red.map({n: orden(x.set_index("sesion")[c].to_dict()) for n, x in t.groupby("red")})
    guardar(t, RES_C / "resumen_B.csv", 4)
    n = "red_completa"
    guardar({"lat": p.lat, "lon": p.lon, "rsrp_A": A[n] - cal[n], **{f"rsrp_{x}": np.maximum(A[n], rn[x]) - cal[n] for x in SESIONES}},
            RES_C / "cobertura.csv", 5)
    print(pd.DataFrame(filas).round(3).T.to_string(), "\n\n", pd.DataFrame(difs).round(3).to_string(index=False), "\n\n",
          sit.head(8).round(1).to_string(index=False), "\n\n", t.pivot(index="red", columns="sesion", values="sube_de_nivel_km2")
          .reindex(redes).round(1).to_string(), "\n\n",
          t.drop_duplicates("red")[["red", *[c for c in t if c.startswith("orden_")]]].to_string(index=False))


if __name__ == "__main__":
    main()
