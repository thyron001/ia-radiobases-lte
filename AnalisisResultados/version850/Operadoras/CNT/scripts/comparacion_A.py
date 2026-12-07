"""Comparación A: lo declarado por CNT frente a Python (ITM) en el Escenario A, a 700 MHz.

Tres mapas de Python, que solo difieren en los azimuts de S1391:
    barrido    los que encuentra barrido.py (el mapa que pasa a la Comparación B)
    rfe2020    los que CNT declaró en 2020 para el mismo sitio y banda, con otros Cell ID
    generico   0/120/240°, lo que se supondría sin más información

Cada uno con su propia pérdida fija, calibrada con la regla del análisis de Claro (mayor kappa de nivel en El Valle,
0 a 100 dB). Las métricas se informan con validación cruzada espacial (bloques de 1 km) e intervalos del 95 % con 2000
réplicas bootstrap por bloques. Para el mapa del barrido la validación cruzada es anidada: sin cada bloque se repiten
el barrido y la calibración, para no premiarlo por haber visto el bloque que se evalúa.

Regla de decisión (la de Claro): el barrido se parece más a lo declarado que otro mapa si el intervalo de la diferencia
excluye el 0 a su favor en al menos 3 de las 5 métricas y en ninguna en su contra.

Salidas en resultados/comparacion_A/: calibracion.csv, desplazamiento.csv, resumen.csv, niveles.csv, intervalos.csv,
diferencias.csv, veredicto.csv, mejor_servidor.csv, matriz_<mapa>.csv y puntos_A.gpkg.

Uso: Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\comparacion_A.py
"""
import numpy as np
import pandas as pd

from barrido import mapa_cv, preparar
from comun_cnt import (BARRIDO, BLOQUE_M, METRICAS, NIVELES, PERDIDAS, RES_A, SEMILLA, barrer, base, cl, con_azimuts,
                       elegido, guardar, indice_bloque, senal, trios, unidades)

REPLICAS = 2000
BLOQUES_PRUEBA = [500, 1000, 1500]
NOMBRE = {"barrido": "Barrido", "rfe2020": "Declarados en 2020", "generico": "0/120/240°"}


def redes():
    """Unidades de A de cada mapa."""
    u = unidades("A")
    _, az, _ = elegido()
    return {"barrido": con_azimuts(u, BARRIDO, az),
            "rfe2020": con_azimuts(u, BARRIDO, u[u.sitio == BARRIDO].azimut_rfe_deg),
            "generico": con_azimuts(u, BARRIDO, (0, 120, 240))}


def main():
    RES_A.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    dec, V = cl.codigo_declarado(p), np.flatnonzero(p.el_valle.values)
    config, az, perd = elegido()
    s = senal(config)
    R, cal, unid = {}, {}, redes()
    for m, u in unid.items():
        x = s.unidades(u)
        R[m] = x.max(axis=0)
        cal[m] = cl.calibrar(dec[V], R[m][V])[0]
        if m == "barrido":
            p["unidad"] = u.unidad.values[x.argmax(axis=0)]
        p[f"rsrp_{m}"], p[f"nivel_{m}"] = R[m] - cal[m], cl.nivel(R[m] - cal[m])
    assert cal["barrido"] == perd
    guardar([{"mapa": m, "azimuts_S1391": "/".join(f"{a:.0f}" for a in sorted(u[u.sitio == BARRIDO].azimut_deg)),
              "configuracion": config, "perdida_db": cal[m]} for m, u in unid.items()], RES_A / "calibracion.csv")
    guardar([{"mapa": m, "perdida_db": int(d), **cl.metricas(dec[V], R[m][V], d)} for m in R for d in PERDIDAS],
            RES_A / "desplazamiento.csv")

    z = p.iloc[V]
    pct = lambda x: (pd.Series(x).value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100).to_dict()  # noqa: E731
    niveles = [{"fuente": "declarado", **pct(z.declarado.values)}]
    resumen = []
    for m in R:
        niveles.append({"fuente": m, **pct(z[f"nivel_{m}"].values)})
        for etapa, d in (("sin_calibrar", 0), ("calibrado", cal[m])):
            resumen.append({"mapa": m, "etapa": etapa, "perdida_db": d, "puntos": len(V),
                            "area_km2": len(V) * paso ** 2 / 1e6, **cl.metricas(dec[V], R[m][V], d),
                            "rsrp_mediana_dbm": np.median(R[m][V] - d),
                            **{f"rsrp_mediana_en_{n}_dbm": np.median((R[m][V] - d)[z.declarado == n])
                               for n in NIVELES}})
        mat = cl.matriz(z.declarado.values, z[f"nivel_{m}"].values, ("declarado", "simulado"))
        (100 * mat / mat.values.sum()).round(1).to_csv(RES_A / f"matriz_{m}.csv", encoding="utf-8")
    niveles = pd.DataFrame(niveles)
    niveles["cubierto"] = 100 - niveles["sin"]
    guardar(niveles, RES_A / "niveles.csv", 1)
    guardar(resumen, RES_A / "resumen.csv")

    # ---- validación cruzada e intervalos
    T = trios()
    fijo, sect = preparar(s, unidades("A"), BARRIDO, V, "azimut_deg")
    inter, difs, ver = [], [], []
    for lado in BLOQUES_PRUEBA:
        b = indice_bloque(z, lado)
        g = [np.flatnonzero(b == j) for j in range(b.max() + 1)]
        cv = {m: (R[m][V], cl.perdida_cv(dec[V], R[m][V], np.arange(len(V)), g)) for m in ("rfe2020", "generico")}
        cv["barrido"] = mapa_cv(fijo, sect, T, barrer(fijo, sect, T, dec[V], b)[3], b)
        punt = {m: cl.metricas(dec[V], *cv[m]) for m in R}
        rng, reps = np.random.default_rng(SEMILLA), {m: [] for m in R}
        for _ in range(REPLICAS):
            i = cl.remuestreo(g, rng)
            for m in R:
                reps[m].append(list(cl.metricas(dec[V][i], cv[m][0][i], cv[m][1][i]).values()))
        reps = {m: np.array(v) for m, v in reps.items()}
        for m in R:
            lo, hi = np.percentile(reps[m], [2.5, 97.5], axis=0)
            inter += [{"bloque_m": lado, "bloques": len(g), "mapa": m, "metrica": k, "valor": punt[m][k],
                       "ic_inf": lo[j], "ic_sup": hi[j]} for j, k in enumerate(METRICAS)]
        for otro in ("rfe2020", "generico"):
            lo, hi = np.percentile(reps["barrido"] - reps[otro], [2.5, 97.5], axis=0)
            res = np.where(lo > 0, "favorece_barrido", np.where(hi < 0, f"favorece_{otro}", "incluye_0"))
            difs += [{"bloque_m": lado, "comparacion": f"barrido − {otro}", "metrica": k,
                      "diferencia": punt["barrido"][k] - punt[otro][k], "ic_inf": lo[j], "ic_sup": hi[j],
                      "resultado": res[j]} for j, k in enumerate(METRICAS)]
            si, no = int((lo > 0).sum()), int((hi < 0).sum())
            ver.append({"bloque_m": lado, "comparacion": f"barrido − {otro}", "a_favor": si, "en_contra": no,
                        "veredicto": f"el barrido se parece más a lo declarado que {NOMBRE[otro]}" if si >= 3 and not no
                        else f"{NOMBRE[otro]} se parece más a lo declarado que el barrido" if no >= 3 and not si
                        else "resultado mixto" if si and no else "sin diferencia demostrable",
                        "principal": lado == BLOQUE_M})
        print(f"Bloques de {lado} m: listo", flush=True)
    for t, n in ((inter, "intervalos"), (difs, "diferencias"), (ver, "veredicto")):
        guardar(t, RES_A / f"{n}.csv", 4)

    serv = z.unidad.value_counts(normalize=True).mul(100)
    az_u = unid["barrido"].set_index("unidad").azimut_deg
    guardar([{"unidad": k, "sitio": k.split()[0], "azimut_deg": az_u[k], "pct_el_valle": v} for k, v in serv.items()],
            RES_A / "mejor_servidor.csv", 1)
    p.to_file(RES_A / "puntos_A.gpkg", layer="puntos", driver="GPKG")

    inter = pd.DataFrame(inter)
    print(pd.read_csv(RES_A / "calibracion.csv").to_string(index=False), "\n\n", niveles.round(1).to_string(index=False),
          "\n\n", inter[inter.bloque_m == BLOQUE_M].round(3).to_string(index=False), "\n\n",
          pd.DataFrame(difs)[lambda x: x.bloque_m == BLOQUE_M].round(3).to_string(index=False), "\n\n",
          pd.DataFrame(ver).to_string(index=False), "\n\n", pd.read_csv(RES_A / "mejor_servidor.csv").to_string(index=False))


if __name__ == "__main__":
    main()
