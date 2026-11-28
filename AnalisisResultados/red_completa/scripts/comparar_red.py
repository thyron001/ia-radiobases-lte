"""Comparación A y B con la red LTE completa de Claro (herramienta en Python).

Comparación A: ¿la red completa se parece más a lo declarado que la red de 700 MHz?
Se comparan tres mapas del Escenario A frente a lo declarado por Claro:
    red_completa   Python, todas las celdas LTE de Claro (todas las bandas, sitios hasta 10 km fuera)
    itm_700        Python, solo S1394 y S2680 en 700 MHz (la configuración elegida en AnalisisResultados)
    rm_700         Radio Mobile, solo S1394 y S2680 en 700 MHz
Los tres con la misma regla: pérdida fija de 0 a 100 dB con el mayor kappa de nivel, calibrada en El Valle.
Con la red completa El Valle ya no tiene sitios faltantes, así que se calibra y se evalúa ahí, con
validación cruzada espacial (bloques de 1 km: cada bloque se evalúa con la pérdida calibrada en los demás)
e intervalos del 95 % por bootstrap de bloques. Regla de decisión, la misma de AnalisisResultados: un mapa
se parece más a lo declarado si el intervalo de la diferencia excluye el 0 a su favor en al menos 3 de las
5 métricas y en ninguna en su contra. También se informa la zona servida y toda la grilla.

Comparación B: cada Escenario B frente al A, con la red completa y su pérdida calibrada, en El Valle (sin el
punto que Radio Mobile no escribió en la sesión 3, para comparar con los resultados de 700 MHz). Se mide la
mejora de la cobertura LTE total de Claro.

Salidas en red_completa/resultados/comparacion_A/ y comparacion_B/.

Uso (desde la raíz del repositorio, después de simular_red.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\red_completa\\scripts\\comparar_red.py
"""
import numpy as np
import pandas as pd

from red import NOMBRE_BANDA, RES_A, RES_B, ruta_cobertura, comun

C = comun
MAPAS = {"red_completa": "Python, red completa", "itm_700": "Python, 700 MHz (2 sitios)",
         "rm_700": "Radio Mobile, 700 MHz (2 sitios)"}
ZONAS = {"el_valle": "El Valle", "zona_servida": "Zona servida", "toda": "Toda la grilla"}
REPLICAS = 2000
BLOQUES = [500, 1000, 1500]
BLOQUE_M = 1000
SEMILLA = 2026


def rsrp_red(esc, base):
    g = pd.read_csv(ruta_cobertura(esc))
    s = g.set_index([g.lat.round(5), g.lon.round(5)])
    s = s[~s.index.duplicated()]
    return s.reindex(pd.MultiIndex.from_arrays([base.lat.round(5), base.lon.round(5)]))


def mapas_A(p):
    return {"red_completa": rsrp_red("A", p).rsrp_dbm.values,
            "itm_700": C.rsrp("itm", "A", p, C.config_elegida()),
            "rm_700": C.rsrp("rm", "A", p)}


def redondear(d, n=3):
    return {k: (round(float(v), n) if isinstance(v, (float, np.floating)) else v) for k, v in d.items()}


def perdida_cv(dec, r, idx, g):
    """Pérdida de cada punto de ``idx`` calibrada sin su propio bloque."""
    perd = np.full(len(r), np.nan)
    for k, bloque in enumerate(g):
        resto = idx[np.concatenate([b for j, b in enumerate(g) if j != k])]
        perd[idx[bloque]] = C.calibrar(dec[resto], r[resto])[0]
    return perd


def bootstrap(p, dec, R, zona, lado, rng):
    idx = np.flatnonzero(p[zona].values)
    g = C.grupos(C.bloques(p.iloc[idx], lado))
    cv = {m: perdida_cv(dec, R[m], idx, g) for m in R}
    puntual = {m: C.metricas(dec[idx], R[m][idx], cv[m][idx]) for m in R}
    filas = []
    for k in range(REPLICAS):
        i = idx[C.remuestreo(g, rng)]
        for m in R:
            filas.append({"replica": k, "mapa": m, **C.metricas(dec[i], R[m][i], cv[m][i])})
    return puntual, pd.DataFrame(filas), cv


def comparacion_A(p, dec, km2):
    RES_A.mkdir(parents=True, exist_ok=True)
    R = mapas_A(p)
    assert not any(np.isnan(v).any() for v in R.values())
    valle = p.el_valle.values
    cal = {m: C.calibrar(dec[valle], R[m][valle])[0] for m in R}

    # Métricas con la pérdida calibrada en El Valle (sin validación cruzada), por zona, y niveles.
    resumen, niveles = [], []
    for z in ZONAS:
        sel = p[z].values
        pct = pd.Series(dec[sel]).map({0: "sin", 1: "baja", 2: "media", 3: "alta"}).value_counts(normalize=True)
        niveles.append({"zona": z, "fuente": "declarado", **(100 * pct).reindex(C.NIVELES, fill_value=0).round(1)})
        for m in R:
            resumen.append(redondear({"mapa": m, "zona": z, "perdida_db": cal[m], "puntos": int(sel.sum()),
                                      **C.metricas(dec[sel], R[m][sel], cal[m])}))
            n = pd.Series(C.nivel(R[m][sel] - cal[m])).value_counts(normalize=True)
            niveles.append({"zona": z, "fuente": m, **(100 * n).reindex(C.NIVELES, fill_value=0).round(1)})
            mat = C.confusion(dec[sel], C.codigo(R[m][sel] - cal[m]))
            pd.DataFrame(100 * mat / mat.sum(), index=["sin", "baja", "media", "alta"],
                         columns=["sin", "baja", "media", "alta"]).round(1).to_csv(
                RES_A / f"matriz_{m}_{z}.csv", encoding="utf-8")
    pd.DataFrame(resumen).to_csv(RES_A / "resumen.csv", index=False, encoding="utf-8")
    pd.DataFrame(niveles).to_csv(RES_A / "niveles.csv", index=False, encoding="utf-8")
    pd.DataFrame([{"mapa": m, "nombre": MAPAS[m], "perdida_db": cal[m],
                   "criterio": "máximo kappa de nivel en El Valle (0–100 dB)"} for m in R]).to_csv(
        RES_A / "calibracion.csv", index=False, encoding="utf-8")
    desp = [redondear({"mapa": m, "zona": "el_valle", "perdida_db": int(d), **C.metricas(dec[valle], R[m][valle], d)})
            for m in R for d in C.PERDIDAS]
    pd.DataFrame(desp).to_csv(RES_A / "desplazamiento.csv", index=False, encoding="utf-8")

    # Validación cruzada e intervalos.
    inter, difs = [], []
    for zona in ("el_valle", "zona_servida"):
        for lado in BLOQUES:
            puntual, b, cv = bootstrap(p, dec, R, zona, lado, np.random.default_rng(SEMILLA))
            if lado == BLOQUE_M:
                for m in R:
                    p[f"perdida_cv_{m}_{zona}"] = cv[m]
                    g = b[b.mapa == m]
                    for k in C.METRICAS_A:
                        lo, hi = np.percentile(g[k], [2.5, 97.5])
                        inter.append(redondear({"zona": zona, "mapa": m, "metrica": k, "valor": puntual[m][k],
                                                "ic_inf": lo, "ic_sup": hi}))
            ancho = b.pivot_table(index="replica", columns="mapa", values=list(C.METRICAS_A))
            for otro in ("itm_700", "rm_700"):
                for k in C.METRICAS_A:
                    d = ancho[(k, "red_completa")] - ancho[(k, otro)]
                    lo, hi = np.percentile(d, [2.5, 97.5])
                    res = "favorece_red_completa" if lo > 0 else ("favorece_700" if hi < 0 else "incluye_0")
                    difs.append(redondear({"zona": zona, "bloque_m": lado, "comparacion": f"red_completa − {otro}",
                                           "metrica": k, "diferencia": puntual["red_completa"][k] - puntual[otro][k],
                                           "ic_inf": lo, "ic_sup": hi, "resultado": res}))
            print(f"  {zona}, bloques de {lado} m: listo", flush=True)
    inter, difs = pd.DataFrame(inter), pd.DataFrame(difs)
    inter.to_csv(RES_A / "intervalos.csv", index=False, encoding="utf-8")
    difs.to_csv(RES_A / "diferencias.csv", index=False, encoding="utf-8")
    ver = []
    for (zona, lado, comp), g in difs.groupby(["zona", "bloque_m", "comparacion"]):
        a, c = (g.resultado == "favorece_red_completa").sum(), (g.resultado == "favorece_700").sum()
        if a >= 3 and c == 0:
            v = "la red completa se parece más a lo declarado"
        elif c >= 3 and a == 0:
            v = "la red de 700 MHz se parece más a lo declarado"
        elif a and c:
            v = "resultado mixto"
        else:
            v = "sin diferencia demostrable"
        ver.append({"zona": zona, "bloque_m": lado, "comparacion": comp, "a_favor_red_completa": a,
                    "a_favor_700": c, "veredicto": v, "principal": zona == "el_valle" and lado == BLOQUE_M})
    ver = pd.DataFrame(ver)
    ver.to_csv(RES_A / "veredicto.csv", index=False, encoding="utf-8")

    # Qué banda da el mejor servidor y qué sitio.
    rc = rsrp_red("A", p)
    banda = []
    for z in ("el_valle", "toda"):
        sel = p[z].values
        v = rc.banda_mhz.values[sel]
        for b in sorted(NOMBRE_BANDA):
            banda.append({"zona": z, "banda_mhz": b, "banda": NOMBRE_BANDA[b], "pct": round(100 * (v == b).mean(), 1)})
    pd.DataFrame(banda).to_csv(RES_A / "banda_mejor_servidor.csv", index=False, encoding="utf-8")
    sitio = rc.mejor_sitio.values[valle]
    pd.Series(sitio).value_counts(normalize=True).mul(100).round(1).rename("pct_el_valle").to_csv(
        RES_A / "sitio_mejor_servidor.csv", encoding="utf-8")

    for m in R:
        p[f"rsrp_{m}"] = R[m]
        p[f"nivel_{m}_cal"] = C.nivel(R[m] - cal[m])
    p["banda_mejor_red_completa"] = rc.banda_mhz.values
    p["sitio_mejor_red_completa"] = rc.mejor_sitio.values
    p.to_file(RES_A / "puntos_A.gpkg", layer="puntos", driver="GPKG")
    print(pd.DataFrame(resumen).to_string(index=False), "\n")
    print(inter.to_string(index=False), "\n")
    print(difs[difs.bloque_m == BLOQUE_M].to_string(index=False), "\n")
    print(ver.to_string(index=False), "\n")
    return cal


def comparacion_B(p, cal, km2):
    RES_B.mkdir(parents=True, exist_ok=True)
    rm = {e: C.rsrp("rm", e, p) for e in C.ESCENARIOS}
    ok = p.el_valle.values & ~np.any([np.isnan(rm[e]) for e in C.ESCENARIOS], axis=0)
    d = cal["red_completa"]
    R = {e: rsrp_red(e, p).rsrp_dbm.values for e in C.ESCENARIOS}
    filas, trans = [], []
    a = R["A"][ok] - d
    na = C.codigo(a)
    for s in C.SESIONES:
        b = R[s][ok] - d
        nb = C.codigo(b)
        u = C.unidades(s)
        nuevos = u[u.origen != "claro"].sitio.unique()
        sube = nb > na
        filas.append(redondear({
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
                     columns=["sin", "baja", "media", "alta"]).round(1).to_csv(RES_B / f"transicion_{s}.csv",
                                                                               encoding="utf-8")
        p[f"sube_{s}"] = False
        p.loc[ok, f"sube_{s}"] = sube
    res = pd.DataFrame(filas)
    res["orden_sube"] = " > ".join(res.sort_values("sube_de_nivel_km2", ascending=False).sesion)
    res.to_csv(RES_B / "resumen.csv", index=False, encoding="utf-8")

    # Lado a lado con la red de 700 MHz (AnalisisResultados/resultados/comparacion_B/resumen.csv).
    previo = pd.read_csv(C.RES_B / "resumen.csv")
    lado = []
    for met in ["cubierto_A_pct", "cubierto_B_pct", "sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio",
                "media_o_mejor_B_pct", "mejora_media_db"]:
        for s in C.SESIONES:
            f = {"metrica": met, "sesion": s, "red_completa": res.set_index("sesion").loc[s, met]}
            for h, nombre in (("itm", "itm_700"), ("rm", "rm_700")):
                f[nombre] = previo[(previo.herramienta == h) & (previo.sesion == s)][met].iloc[0]
            lado.append(f)
    pd.DataFrame(lado).to_csv(RES_B / "frente_a_700.csv", index=False, encoding="utf-8")
    capa = p.loc[ok, ["lat", "lon", "geometry"] + [f"sube_{s}" for s in C.SESIONES]]
    capa.to_file(RES_B / "puntos_B.gpkg", layer="sube", driver="GPKG")
    print(res.set_index("sesion").T.to_string(), "\n")
    print(pd.DataFrame(lado).to_string(index=False))


def main():
    p, paso = C.grilla_base()
    p["toda"] = True
    dec = p.declarado.map({"sin": 0, "baja": 1, "media": 2, "alta": 3}).values.astype(int)
    km2 = paso ** 2 / 1e6
    cal = comparacion_A(p, dec, km2)
    comparacion_B(p, cal, km2)


if __name__ == "__main__":
    main()
