"""Extensión a la red LTE completa de Claro: Comparación A y B con todas las bandas (herramienta en Python).

Comparación A: ¿la red completa se parece más a lo declarado que la red de 850 MHz de los tres sitios?
Tres mapas del Escenario A frente a lo declarado por Claro, con la misma regla de todo el análisis (pérdida fija
de 0 a 100 dB con el mayor kappa de nivel en El Valle, validación cruzada espacial con bloques de 1 km,
bootstrap por bloques y la regla de 3 de 5 métricas):
    red_completa   Python, todas las celdas LTE de Claro (todas las bandas, sitios hasta 10 km fuera)
    itm            Python, los tres sitios a 850 MHz (la configuración elegida)
    rm             Radio Mobile, los tres sitios a 850 MHz

Comparación B: cada Escenario B frente al A con la red completa y su pérdida calibrada, en El Valle: cuánto mejora
la cobertura LTE total de Claro con los sitios recomendados (a 850 MHz).

Salidas en resultados/red_completa/: comparacion_A/ y comparacion_B/.

Uso (desde la raíz del repositorio, después de red_simular.py y comparacion_B.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Operadoras\\Claro\\scripts\\red_comparar.py"
"""
import numpy as np
import pandas as pd

import comun_claro as C

SIM = C.RES_C / "simulaciones"
RA, RB = C.RES_C / "comparacion_A", C.RES_C / "comparacion_B"
MAPAS = {"red_completa": "Python, red completa", "itm": "Python, 850 MHz (3 sitios)",
         "rm": "Radio Mobile, 850 MHz (3 sitios)"}
ZONAS = ["el_valle", "toda"]
NOMBRE_BANDA = {700: "700 MHz", 850: "850 MHz", 1700: "AWS (1700/2100)", 1900: "1900 MHz"}
REPLICAS = 2000
BLOQUES = [500, 1000, 1500]
BLOQUE_M = 1000
SEMILLA = 2026


def red(esc, base, columna="rsrp_dbm"):
    return C.alinear(pd.read_csv(SIM / f"cobertura_{esc}.csv"), base, columna)


def base():
    """La grilla sin los puntos que Radio Mobile no escribió en algún escenario (los mismos de B)."""
    p, paso = C.grilla_base()
    rm = {e: C.rsrp("rm", e, p) for e in C.ESCENARIOS}
    completo = ~np.any([np.isnan(v) for v in rm.values()], axis=0)
    return p[completo].copy(), paso


def comparacion_A(p, dec):
    RA.mkdir(parents=True, exist_ok=True)
    R = {"red_completa": red("A", p), "itm": C.rsrp("itm", "A", p), "rm": C.rsrp("rm", "A", p)}
    assert not any(np.isnan(v).any() for v in R.values())
    valle = np.flatnonzero(p.el_valle.values)
    cal = {m: C.calibrar(dec[valle], R[m][valle])[0] for m in R}

    resumen, niveles = [], []
    for z in ZONAS:
        sel = p[z].values
        pct = pd.Series(dec[sel]).map({0: "sin", 1: "baja", 2: "media", 3: "alta"}).value_counts(normalize=True)
        niveles.append({"zona": z, "fuente": "declarado", **(100 * pct).reindex(C.NIVELES, fill_value=0).round(1)})
        for m in R:
            resumen.append(C.redondear({"mapa": m, "zona": z, "perdida_db": cal[m], "puntos": int(sel.sum()),
                                        **C.metricas(dec[sel], R[m][sel], cal[m]),
                                        **{f"rsrp_mediana_en_{n}_dbm": float(np.median(R[m][sel][dec[sel] == k]
                                                                                        - cal[m]))
                                           for k, n in enumerate(["sin", "baja", "media", "alta"])}}))
            n = pd.Series(C.nivel(R[m][sel] - cal[m])).value_counts(normalize=True)
            niveles.append({"zona": z, "fuente": m, **(100 * n).reindex(C.NIVELES, fill_value=0).round(1)})
            mat = C.confusion(dec[sel], C.codigo(R[m][sel] - cal[m]))
            pd.DataFrame(100 * mat / mat.sum(), index=["sin", "baja", "media", "alta"],
                         columns=["sin", "baja", "media", "alta"]).round(1).to_csv(RA / f"matriz_{m}_{z}.csv",
                                                                                   encoding="utf-8")
    pd.DataFrame(resumen).to_csv(RA / "resumen.csv", index=False, encoding="utf-8")
    pd.DataFrame(niveles).to_csv(RA / "niveles.csv", index=False, encoding="utf-8")
    pd.DataFrame([{"mapa": m, "nombre": MAPAS[m], "perdida_db": cal[m],
                   "criterio": "máximo kappa de nivel en El Valle (0–100 dB)"} for m in R]).to_csv(
        RA / "calibracion.csv", index=False, encoding="utf-8")
    pd.DataFrame([C.redondear({"mapa": m, "perdida_db": int(d), **C.metricas(dec[valle], R[m][valle], d)})
                  for m in R for d in C.PERDIDAS]).to_csv(RA / "desplazamiento.csv", index=False, encoding="utf-8")

    inter, difs = [], []
    for lado in BLOQUES:
        g = C.grupos(C.bloques(p.iloc[valle], lado))
        cv = {m: C.perdida_cv(dec, R[m], valle, g) for m in R}
        puntual = {m: C.metricas(dec[valle], R[m][valle], cv[m][valle]) for m in R}
        rng = np.random.default_rng(SEMILLA)
        filas = []
        for k in range(REPLICAS):
            i = valle[C.remuestreo(g, rng)]
            for m in R:
                filas.append({"replica": k, "mapa": m, **C.metricas(dec[i], R[m][i], cv[m][i])})
        b = pd.DataFrame(filas)
        if lado == BLOQUE_M:
            for m in R:
                gm = b[b.mapa == m]
                for k in C.METRICAS_A:
                    lo, hi = np.percentile(gm[k], [2.5, 97.5])
                    inter.append(C.redondear({"mapa": m, "metrica": k, "valor": puntual[m][k], "ic_inf": lo,
                                              "ic_sup": hi}))
        ancho = b.pivot_table(index="replica", columns="mapa", values=list(C.METRICAS_A))
        for otro in ("itm", "rm"):
            for k in C.METRICAS_A:
                d = ancho[(k, "red_completa")] - ancho[(k, otro)]
                lo, hi = np.percentile(d, [2.5, 97.5])
                res = "favorece_red_completa" if lo > 0 else ("favorece_850" if hi < 0 else "incluye_0")
                difs.append(C.redondear({"bloque_m": lado, "comparacion": f"red_completa − {otro}", "metrica": k,
                                         "diferencia": puntual["red_completa"][k] - puntual[otro][k],
                                         "ic_inf": lo, "ic_sup": hi, "resultado": res}))
        print(f"  bloques de {lado} m: listo", flush=True)
    inter, difs = pd.DataFrame(inter), pd.DataFrame(difs)
    inter.to_csv(RA / "intervalos.csv", index=False, encoding="utf-8")
    difs.to_csv(RA / "diferencias.csv", index=False, encoding="utf-8")
    ver = []
    for (lado, comp), g in difs.groupby(["bloque_m", "comparacion"]):
        a, c = (g.resultado == "favorece_red_completa").sum(), (g.resultado == "favorece_850").sum()
        if a >= 3 and c == 0:
            v = "la red completa se parece más a lo declarado"
        elif c >= 3 and a == 0:
            v = "los tres sitios a 850 MHz se parecen más a lo declarado"
        elif a and c:
            v = "resultado mixto"
        else:
            v = "sin diferencia demostrable"
        ver.append({"bloque_m": lado, "comparacion": comp, "a_favor_red_completa": a, "a_favor_850": c,
                    "veredicto": v, "principal": lado == BLOQUE_M})
    ver = pd.DataFrame(ver)
    ver.to_csv(RA / "veredicto.csv", index=False, encoding="utf-8")

    # Qué banda y qué sitio dan el mejor servidor.
    banda = []
    for z in ZONAS:
        v = red("A", p, "banda_mhz")[p[z].values]
        for bm in sorted(NOMBRE_BANDA):
            banda.append({"zona": z, "banda_mhz": bm, "banda": NOMBRE_BANDA[bm], "pct": round(100 * (v == bm).mean(), 1)})
    pd.DataFrame(banda).to_csv(RA / "banda_mejor_servidor.csv", index=False, encoding="utf-8")
    sitio = red("A", p, "mejor_sitio")[valle]
    pd.Series(sitio).value_counts(normalize=True).mul(100).round(1).rename("pct_el_valle").to_csv(
        RA / "sitio_mejor_servidor.csv", encoding="utf-8")

    print(pd.DataFrame(resumen).to_string(index=False), "\n")
    print(inter.to_string(index=False), "\n")
    print(difs[difs.bloque_m == BLOQUE_M].to_string(index=False), "\n")
    print(ver.to_string(index=False), "\n")
    print(pd.DataFrame(banda).to_string(index=False), "\n")
    return cal


def comparacion_B(p, cal, km2):
    RB.mkdir(parents=True, exist_ok=True)
    ok = p.el_valle.values
    d = cal["red_completa"]
    R = {e: red(e, p) for e in C.ESCENARIOS}
    filas = []
    a = R["A"][ok] - d
    na = C.codigo(a)
    for s in C.SESIONES:
        b = R[s][ok] - d
        nb = C.codigo(b)
        u = C.unidades(s)
        nuevos = u[u.origen != "claro"].sitio.unique()
        sube = nb > na
        filas.append(C.redondear({
            "sesion": s, "sitios_nuevos": len(nuevos), "puntos": int(ok.sum()),
            "cubierto_A_pct": 100 * (na > 0).mean(), "cubierto_B_pct": 100 * (nb > 0).mean(),
            "cubierto_gana_km2": ((nb > 0) & (na == 0)).sum() * km2,
            "alta_A_pct": 100 * (na == 3).mean(), "alta_B_pct": 100 * (nb == 3).mean(),
            "media_o_mejor_A_pct": 100 * (na >= 2).mean(), "media_o_mejor_B_pct": 100 * (nb >= 2).mean(),
            "sube_de_nivel_pct": 100 * sube.mean(), "sube_de_nivel_km2": sube.sum() * km2,
            "sube_de_nivel_km2_por_sitio": sube.sum() * km2 / len(nuevos),
            "baja_de_nivel_pct": 100 * (nb < na).mean(),
            "rsrp_mediana_A_dbm": np.median(a), "rsrp_mediana_B_dbm": np.median(b),
            "mejora_media_db": np.mean(b - a)}, 2))
        m = C.confusion(na, nb)
        pd.DataFrame(100 * m / m.sum(), index=["sin", "baja", "media", "alta"],
                     columns=["sin", "baja", "media", "alta"]).round(1).to_csv(RB / f"transicion_{s}.csv",
                                                                               encoding="utf-8")
        p[f"sube_{s}"] = False
        p.loc[ok, f"sube_{s}"] = sube
    res = pd.DataFrame(filas)
    res["orden_sube"] = " > ".join(res.sort_values("sube_de_nivel_km2", ascending=False).sesion)
    res.to_csv(RB / "resumen.csv", index=False, encoding="utf-8")

    # Lado a lado con los tres sitios a 850 MHz (resultados/comparacion_B/resumen.csv).
    previo = pd.read_csv(C.RES_B / "resumen.csv")
    lado = []
    for met in ["cubierto_A_pct", "cubierto_B_pct", "sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio",
                "media_o_mejor_B_pct", "mejora_media_db"]:
        for s in C.SESIONES:
            f = {"metrica": met, "sesion": s, "red_completa": res.set_index("sesion").loc[s, met]}
            for h in ("itm", "rm"):
                f[h] = previo[(previo.herramienta == h) & (previo.sesion == s)][met].iloc[0]
            lado.append(f)
    pd.DataFrame(lado).to_csv(RB / "frente_a_850.csv", index=False, encoding="utf-8")
    p.loc[ok, ["lat", "lon", "geometry"] + [f"sube_{s}" for s in C.SESIONES]].to_file(
        RB / "puntos_B.gpkg", layer="sube", driver="GPKG")
    print(res.set_index("sesion").T.to_string(), "\n")
    print(pd.DataFrame(lado).to_string(index=False))


def main():
    p, paso = base()
    dec = C.codigo_declarado(p)
    cal = comparacion_A(p, dec)
    comparacion_B(p, cal, paso ** 2 / 1e6)


if __name__ == "__main__":
    main()
