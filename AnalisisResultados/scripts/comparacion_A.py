"""Comparación A: cobertura declarada por Claro, Radio Mobile y Python (ITM) en el Escenario A.

Cada herramienta entra con su mejor versión:
  - Radio Mobile: la red de Metodologia/RadioMobile, tal como está.
  - Python (ITM): de las configuraciones candidatas de CONFIG_ITM (comun.py), la de mayor kappa de
    nivel en la zona servida.
Las dos usan los mismos puntos (la grilla de Radio Mobile), los mismos sectores y el mismo relieve, y la
misma calibración: a toda la RSRP simulada se le resta una pérdida fija de 0 a 100 dB y se elige la que
da el mayor kappa de nivel en la zona servida.

Zonas:
    zona_servida  celdas de Voronoi de S1394 y S2680 entre los sitios LTE de Claro. Es donde lo declarado
                  depende solo de los dos sitios simulados: aquí se calibra y aquí se decide.
    control       El Valle sin la zona servida. Lo declarado ahí lo producen otros sitios de Claro (sobre
                  todo S3825) que no están en el Escenario A, así que la simulación está incompleta: se
                  informa, pero no decide.
    el_valle      la parroquia completa, como referencia (incluye 568 de los 659 puntos de la zona servida)

Para no decidir con los mismos puntos con que se calibra, en la zona servida se usa validación cruzada
espacial: se divide en bloques de 1 km × 1 km y cada bloque se evalúa con la pérdida calibrada en los
demás bloques (zona «zona_servida_cv»).

Métricas de parecido con lo declarado (METRICAS_A en comun.py): coincidencia de nivel, kappa de nivel,
kappa ponderado (pesos lineales), coincidencia de cobertura y Spearman entre la RSRP y el nivel declarado.

Regla de decisión:
    Con 2000 réplicas bootstrap por bloques de 1 km sobre las predicciones de la validación cruzada, se
    calcula el intervalo del 95 % de la diferencia ITM − Radio Mobile de cada métrica. Una herramienta
    produce un mapa más parecido a lo declarado si el intervalo excluye el 0 a su favor en al menos 3 de
    las 5 métricas y en ninguna en su contra. Si no, «sin diferencia demostrable» (o «resultado mixto» si
    hay métricas significativas en los dos sentidos). Con bloques de 0,5 km y de 1,5 km se repite solo
    para ver si el veredicto depende del tamaño. En la zona de control y en El Valle se informa lo mismo
    recalibrando la pérdida en cada réplica con la zona servida remuestreada.

Salidas en resultados/comparacion_A/:
    configuraciones_itm.csv    cada configuración de ITM: pérdida calibrada y métricas por zona
    calibracion.csv            configuración y pérdida fija elegidas por herramienta
    desplazamiento.csv         métricas contra lo declarado para cada pérdida 0…100 dB
    resumen.csv                métricas contra lo declarado, sin calibrar y calibrado
    niveles_por_zona.csv       % de cada nivel: declarado y cada herramienta
    intervalos.csv             cada métrica con su intervalo del 95 % (bootstrap por bloques)
    diferencias.csv            diferencia ITM − Radio Mobile con su intervalo, por tamaño de bloque
    veredicto.csv              resultado de la regla de decisión
    acuerdo_herramientas.csv   ITM frente a Radio Mobile: sesgo, dispersión, correlación, kappa
    matrices/                  matrices de confusión (% de puntos)
    puntos_A.gpkg              la grilla con todo, para revisar en QGIS

Uso (desde la raíz del repositorio, después de simular_itm.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\scripts\\comparacion_A.py
"""
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from comun import (CONFIG_ITM, HERRAMIENTAS, METRICAS_A, NIVELES, ORDEN, PERDIDAS, RES_A, bloques, calibrar,
                   grilla_base, grupos, kappa, matriz, metricas, nivel, remuestreo, rsrp)

ZONAS = ["zona_servida", "control", "el_valle"]
REPLICAS = 2000
BLOQUE_M = 1000
BLOQUES_PRUEBA = [500, 1000, 1500]
ZONAS_IC = ["zona_servida_cv", "control", "el_valle"]
SEMILLA = 2026
# Mapas que entran en los intervalos: las dos herramientas y, como referencia, ITM ajustada a Radio Mobile.
MAPAS = {"rm": "Radio Mobile", "itm": "Python (ITM), configuración elegida",
         "itm_ajustada": "Python (ITM), ajustada a Radio Mobile"}


def redondear(d, n=3):
    return {k: (round(float(v), n) if isinstance(v, (float, np.floating)) else v) for k, v in d.items()}


def validacion_cruzada(dec, r, serv, g):
    """Pérdida de cada punto de la zona servida calibrada sin su propio bloque (NaN fuera de la zona)."""
    perd = np.full(len(r), np.nan)
    for k, bloque in enumerate(g):
        resto = serv[np.concatenate([b for j, b in enumerate(g) if j != k])]
        perd[serv[bloque]] = calibrar(dec[resto], r[resto])[0]
    return perd


def intervalos(p, dec, R, lado_m, rng):
    """Valores y réplicas bootstrap de las métricas de cada mapa, por zona."""
    serv = np.flatnonzero(p.zona_servida.values)
    g_serv = grupos(bloques(p.iloc[serv], lado_m))
    cv = {m: validacion_cruzada(dec, R[m], serv, g_serv) for m in R}
    zonas = {z: np.flatnonzero(p[z].values) for z in ("control", "el_valle")}
    g_zona = {z: grupos(bloques(p.iloc[i], lado_m)) for z, i in zonas.items()}
    cal = {m: calibrar(dec[serv], R[m][serv])[0] for m in R}
    puntual = {("zona_servida_cv", m): metricas(dec[serv], R[m][serv], cv[m][serv]) for m in R}
    puntual.update({(z, m): metricas(dec[i], R[m][i], cal[m]) for z, i in zonas.items() for m in R})
    filas = []
    for k in range(REPLICAS):
        i = serv[remuestreo(g_serv, rng)]
        for m in R:
            filas.append({"replica": k, "zona": "zona_servida_cv", "mapa": m, **metricas(dec[i], R[m][i], cv[m][i])})
        i_serv = serv[remuestreo(g_serv, rng)]
        perd = {m: calibrar(dec[i_serv], R[m][i_serv])[0] for m in R}
        for z, idx in zonas.items():
            i = idx[remuestreo(g_zona[z], rng)]
            for m in R:
                filas.append({"replica": k, "zona": z, "mapa": m, **metricas(dec[i], R[m][i], perd[m])})
    return puntual, pd.DataFrame(filas), cv


def codigo_declarado(p):
    """Nivel declarado como entero (sin 0 … alta 3)."""
    return p.declarado.map({"sin": 0, "baja": 1, "media": 2, "alta": 3}).values.astype(int)


def contra_declarado(z, col, delta):
    s = nivel(z[col].values - delta)
    m = matriz(z.declarado.values, s, ("declarado", "simulado"))
    return m, s


def main():
    (RES_A / "matrices").mkdir(parents=True, exist_ok=True)
    p, paso = grilla_base()
    dec = codigo_declarado(p)
    print(f"Grilla: {len(p)} puntos cada {paso:.0f} m; zona servida {p.zona_servida.sum()}, "
          f"control {p.control.sum()}, El Valle {p.el_valle.sum()}\n")

    # ---- configuraciones de ITM: calibrar cada una con la misma regla y elegir la de mayor kappa
    conf = []
    for c, info in CONFIG_ITM.items():
        r = rsrp("itm", "A", p, c)
        assert not np.isnan(r).any(), c
        serv = p.zona_servida.values
        d, _ = calibrar(dec[serv], r[serv])
        fila = {"configuracion": c, "nombre": info["nombre"], "candidata": info["candidata"], "perdida_db": d}
        for z in ZONAS:
            sel = p[z].values
            fila.update({f"{k}_{z}": v for k, v in metricas(dec[sel], r[sel], d).items()})
        conf.append(redondear(fila))
    conf = pd.DataFrame(conf)
    candidatas = conf[conf.candidata]
    elegida = candidatas.loc[candidatas.kappa_nivel_zona_servida.idxmax(), "configuracion"]
    conf["elegida"] = conf.configuracion == elegida
    conf.to_csv(RES_A / "configuraciones_itm.csv", index=False, encoding="utf-8")

    p["rsrp_rm"] = rsrp("rm", "A", p)
    p["rsrp_itm"] = rsrp("itm", "A", p, elegida)
    p["rsrp_itm_ajustada"] = rsrp("itm", "A", p, "ajustada")
    assert not p[["rsrp_rm", "rsrp_itm"]].isna().any().any()

    # ---- calibración: misma regla para las dos herramientas
    desp = []
    for m in MAPAS:
        for z in ZONAS:
            sel = p[z].values
            for d in PERDIDAS:
                desp.append(redondear({"herramienta": m, "zona": z, "perdida_extra_db": int(d),
                                       **metricas(dec[sel], p[f"rsrp_{m}"].values[sel], d)}))
    desp = pd.DataFrame(desp)
    desp.to_csv(RES_A / "desplazamiento.csv", index=False, encoding="utf-8")
    serv = p.zona_servida.values
    cal = {m: calibrar(dec[serv], p[f"rsrp_{m}"].values[serv])[0] for m in MAPAS}
    pd.DataFrame([
        {"herramienta": "rm", "nombre": HERRAMIENTAS["rm"], "configuracion": "red de Metodologia/RadioMobile",
         "perdida_extra_db": cal["rm"]},
        {"herramienta": "itm", "nombre": HERRAMIENTAS["itm"], "configuracion": elegida,
         "perdida_extra_db": cal["itm"]},
    ]).assign(criterio="máximo kappa de nivel en la zona servida (0–100 dB)",
              uso="RSRP calibrada = RSRP simulada − perdida_extra_db (A y todos los B)").to_csv(
        RES_A / "calibracion.csv", index=False, encoding="utf-8")
    for m in MAPAS:
        p[f"rsrp_{m}_cal"] = p[f"rsrp_{m}"] - cal[m]
        p[f"nivel_{m}"] = nivel(p[f"rsrp_{m}"])
        p[f"nivel_{m}_cal"] = nivel(p[f"rsrp_{m}_cal"])

    # ---- cada herramienta frente a lo declarado
    resumen, niveles = [], []
    for z in ZONAS:
        zz = p[p[z]]
        sel = p[z].values
        pct = zz.declarado.value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100
        niveles.append({"zona": z, "fuente": "declarado", **pct.round(1).to_dict()})
        for m in MAPAS:
            for etapa, d in (("sin_calibrar", 0), ("calibrado", cal[m])):
                mat, s = contra_declarado(zz, f"rsrp_{m}", d)
                pct = pd.Series(s).value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100
                niveles.append({"zona": z, "fuente": f"{m}_{etapa}", **pct.round(1).to_dict()})
                v = zz[f"rsrp_{m}"] - d
                resumen.append(redondear({
                    "herramienta": m, "etapa": etapa, "perdida_extra_db": d, "zona": z, "puntos": len(zz),
                    "area_km2": round(len(zz) * paso ** 2 / 1e6, 1),
                    **metricas(dec[sel], p[f"rsrp_{m}"].values[sel], d),
                    "rsrp_mediana_dbm": v.median(),
                    **{f"rsrp_mediana_en_{n}_dbm": v[zz.declarado == n].median() for n in NIVELES}}))
                (100 * mat / mat.values.sum()).round(1).to_csv(
                    RES_A / "matrices" / f"declarado_vs_{m}_{z}_{etapa}.csv", encoding="utf-8")
    niveles = pd.DataFrame(niveles)
    niveles["cubierto"] = (100 - niveles["sin"]).round(1)
    niveles.to_csv(RES_A / "niveles_por_zona.csv", index=False, encoding="utf-8")
    resumen = pd.DataFrame(resumen)
    resumen.to_csv(RES_A / "resumen.csv", index=False, encoding="utf-8")

    # ---- intervalos del 95 % y regla de decisión
    R = {m: p[f"rsrp_{m}"].values for m in MAPAS}
    inter, difs = [], []
    for lado in BLOQUES_PRUEBA:
        print(f"Validación cruzada y bootstrap con bloques de {lado} m …", flush=True)
        puntual, b, cv = intervalos(p, dec, R, lado, np.random.default_rng(SEMILLA))
        if lado == BLOQUE_M:
            for m in MAPAS:
                p[f"perdida_cv_{m}"] = cv[m]
            for (z, m), g in b.groupby(["zona", "mapa"]):
                for k in METRICAS_A:
                    lo, hi = np.percentile(g[k], [2.5, 97.5])
                    inter.append(redondear({"zona": z, "mapa": m, "metrica": k, "valor": puntual[z, m][k],
                                            "ic_inf": lo, "ic_sup": hi}))
        ancho = b.pivot_table(index=["replica", "zona"], columns="mapa", values=list(METRICAS_A))
        for z in ZONAS_IC:
            a = ancho.xs(z, level="zona")
            for otro in ("itm", "itm_ajustada"):
                for k in METRICAS_A:
                    d = a[(k, otro)] - a[(k, "rm")]
                    lo, hi = np.percentile(d, [2.5, 97.5])
                    signo = "favorece_itm" if lo > 0 else ("favorece_rm" if hi < 0 else "incluye_0")
                    difs.append(redondear({"bloque_m": lado, "zona": z, "comparacion": f"{otro} − rm",
                                           "metrica": k, "diferencia": puntual[z, otro][k] - puntual[z, "rm"][k],
                                           "ic_inf": lo, "ic_sup": hi, "resultado": signo}))
    pd.DataFrame(inter).to_csv(RES_A / "intervalos.csv", index=False, encoding="utf-8")
    difs = pd.DataFrame(difs)
    difs.to_csv(RES_A / "diferencias.csv", index=False, encoding="utf-8")

    veredicto = []
    for (lado, z, comp), g in difs.groupby(["bloque_m", "zona", "comparacion"]):
        a_favor, en_contra = (g.resultado == "favorece_itm").sum(), (g.resultado == "favorece_rm").sum()
        nombre = "Python (ITM)" if comp.startswith("itm −") else "Python (ITM) ajustada"
        if a_favor >= 3 and en_contra == 0:
            v = f"{nombre} se parece más a lo declarado"
        elif en_contra >= 3 and a_favor == 0:
            v = "Radio Mobile se parece más a lo declarado"
        elif a_favor and en_contra:
            v = "resultado mixto"
        else:
            v = "sin diferencia demostrable"
        veredicto.append({"bloque_m": lado, "zona": z, "comparacion": comp, "metricas_a_favor_itm": a_favor,
                          "metricas_a_favor_rm": en_contra, "veredicto": v,
                          "principal": lado == BLOQUE_M and z == "zona_servida_cv"})
    veredicto = pd.DataFrame(veredicto)
    veredicto.to_csv(RES_A / "veredicto.csv", index=False, encoding="utf-8")

    # ---- las dos herramientas entre sí
    acuerdo = []
    for z in ["toda_la_grilla"] + ZONAS:
        zz = p if z == "toda_la_grilla" else p[p[z]]
        dif = zz.rsrp_itm - zz.rsrp_rm
        dif_cal = zz.rsrp_itm_cal - zz.rsrp_rm_cal
        fila = {"zona": z, "puntos": len(zz),
                "sesgo_medio_db": round(dif.mean(), 2), "sesgo_mediano_db": round(dif.median(), 2),
                "desviacion_db": round(dif.std(), 2), "rmse_db": round(np.sqrt((dif ** 2).mean()), 2),
                "mae_db": round(dif.abs().mean(), 2),
                "pct_dentro_3db": round(100 * (dif.abs() <= 3).mean(), 1),
                "pct_dentro_6db": round(100 * (dif.abs() <= 6).mean(), 1),
                "pct_dentro_10db": round(100 * (dif.abs() <= 10).mean(), 1),
                "pearson": round(pearsonr(zz.rsrp_rm, zz.rsrp_itm).statistic, 3),
                "spearman": round(spearmanr(zz.rsrp_rm, zz.rsrp_itm).statistic, 3),
                "sesgo_mediano_calibrado_db": round(dif_cal.median(), 2)}
        for etapa, sufijo in (("sin_calibrar", ""), ("calibrado", "_cal")):
            m = matriz(zz[f"nivel_rm{sufijo}"], zz[f"nivel_itm{sufijo}"], ("radio_mobile", "itm"))
            fila[f"coincidencia_nivel_{etapa}_pct"] = round(100 * np.trace(m.values) / m.values.sum(), 1)
            fila[f"kappa_nivel_{etapa}"] = round(kappa(m), 3)
            if z != "toda_la_grilla":
                (100 * m / m.values.sum()).round(1).to_csv(RES_A / "matrices" / f"rm_vs_itm_{z}_{etapa}.csv",
                                                           encoding="utf-8")
        acuerdo.append(fila)
    acuerdo = pd.DataFrame(acuerdo)
    acuerdo.to_csv(RES_A / "acuerdo_herramientas.csv", index=False, encoding="utf-8")
    p.to_file(RES_A / "puntos_A.gpkg", layer="puntos", driver="GPKG")

    print(f"\nConfiguración elegida de ITM: {elegida} ({CONFIG_ITM[elegida]['nombre']})")
    print(conf[["configuracion", "candidata", "perdida_db", "kappa_nivel_zona_servida", "kappa_nivel_control",
                "kappa_ponderado_control", "spearman_control"]].to_string(index=False), "\n")
    print("Pérdida fija calibrada:", ", ".join(f"{MAPAS[m]} {cal[m]} dB" for m in MAPAS), "\n")
    print(pd.DataFrame(inter).query("zona == 'zona_servida_cv'").to_string(index=False), "\n")
    print(difs.query("zona == 'zona_servida_cv'").to_string(index=False), "\n")
    print(veredicto.to_string(index=False))


if __name__ == "__main__":
    main()
