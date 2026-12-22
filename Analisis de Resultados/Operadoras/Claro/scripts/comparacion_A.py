"""Comparación A: lo declarado por Claro, Radio Mobile y Python (ITM) en el Escenario A, a 850 MHz.

Tres comparaciones, con los mismos puntos, sectores y relieve:
  1. lo declarado frente a Radio Mobile;
  2. lo declarado frente a Python (la configuración elegida en elegir_configuracion.py);
  3. Radio Mobile frente a Python.

Calibración (la misma para las dos herramientas): a toda la RSRP simulada se le resta una pérdida fija de 0 a
100 dB y se elige la que da el mayor kappa de nivel frente a lo declarado en El Valle. Con los tres sitios de
Claro de la parroquia en la red, El Valle ya no tiene sitios faltantes: se calibra y se decide en toda la
parroquia (no hay zona de control). Para no decidir con los mismos puntos con que se calibra, se usa validación
cruzada espacial: El Valle se divide en bloques de 1 km × 1 km y cada bloque se evalúa con la pérdida calibrada
en los demás.

Métricas de parecido con lo declarado (METRICAS_A en comun.py): coincidencia de nivel, kappa de nivel, kappa
ponderado (pesos lineales), coincidencia de cobertura y Spearman entre la RSRP y el nivel declarado.

Regla de decisión, fijada de antemano: con 2000 réplicas bootstrap por bloques de 1 km sobre las predicciones de
la validación cruzada, se calcula el intervalo del 95 % de la diferencia Python − Radio Mobile de cada métrica.
Una herramienta produce un mapa más parecido a lo declarado si el intervalo excluye el 0 a su favor en al menos
3 de las 5 métricas y en ninguna en su contra. Si no, «sin diferencia demostrable» (o «resultado mixto» si hay
métricas significativas en los dos sentidos). Con bloques de 0,5 km y de 1,5 km se repite solo para ver si el
veredicto depende del tamaño.

Salidas en resultados/comparacion_A/:
    calibracion.csv            pérdida fija calibrada por herramienta
    desplazamiento.csv         métricas contra lo declarado para cada pérdida 0…100 dB
    resumen.csv                métricas contra lo declarado, sin calibrar y calibrado, por zona
    niveles_por_zona.csv       % de cada nivel: declarado y cada herramienta
    intervalos.csv             cada métrica con su intervalo del 95 % (validación cruzada, bootstrap por bloques)
    diferencias.csv            diferencia Python − Radio Mobile con su intervalo, por tamaño de bloque
    veredicto.csv              resultado de la regla de decisión
    acuerdo_herramientas.csv   Python frente a Radio Mobile: sesgo, dispersión, correlación, kappa
    mejor_servidor.csv         % de El Valle que sirve cada sitio, según cada herramienta
    grilla_rm.csv              puntos de la grilla que Radio Mobile no escribió en cada escenario
    matrices/                  matrices de confusión (% de puntos)
    puntos_A.gpkg              la grilla con todo, para revisar en QGIS

Uso (desde la raíz del repositorio, con las cuatro coberturas de Radio Mobile en radiomobile/):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Operadoras\\Claro\\scripts\\comparacion_A.py"
"""
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from comun_claro import (CONFIG_ITM, ESCENARIOS, HERRAMIENTAS, METRICAS_A, NIVELES, PERDIDAS, RES_A, alinear, bloques,
                         calibrar, codigo_declarado, config_elegida, grilla_base, grilla_rm, grupos, kappa, leer_rm,
                         matriz, metricas, nivel, perdida_cv, redondear, remuestreo, rsrp, ruta_itm)

ZONAS = ["el_valle", "toda"]
REPLICAS = 2000
BLOQUE_M = 1000
BLOQUES_PRUEBA = [500, 1000, 1500]
SEMILLA = 2026
# Mapas que entran en los intervalos: las dos herramientas y, como referencia, Python ajustada a Radio Mobile.
MAPAS = {"rm": "Radio Mobile", "itm": "Python (ITM), configuración elegida",
         "itm_ajustada": "Python (ITM), ajustada a Radio Mobile"}


def revisar_grilla(p):
    """Cuántos puntos de la grilla común escribió Radio Mobile en cada escenario y si caen en el mismo lugar."""
    filas = []
    for e in ESCENARIOS:
        g = leer_rm(grilla_rm(e))
        v = alinear(g, p)
        filas.append({"escenario": e, "puntos_rm": len(g), "en_grilla": int((~np.isnan(v)).sum()),
                      "faltan": int(np.isnan(v).sum()), "faltan_en_el_valle": int(np.isnan(v[p.el_valle.values]).sum())})
    t = pd.DataFrame(filas)
    t.to_csv(RES_A / "grilla_rm.csv", index=False, encoding="utf-8")
    print(t.to_string(index=False), "\n")
    assert (t.en_grilla > 0.99 * len(p)).all(), "la cobertura de Radio Mobile no cae en la grilla común"
    return t


def intervalos(p, dec, R, lado_m, rng):
    """Validación cruzada en El Valle y réplicas bootstrap de las métricas de cada mapa."""
    valle = np.flatnonzero(p.el_valle.values)
    g = grupos(bloques(p.iloc[valle], lado_m))
    cv = {m: perdida_cv(dec, R[m], valle, g) for m in R}
    puntual = {m: metricas(dec[valle], R[m][valle], cv[m][valle]) for m in R}
    filas = []
    for k in range(REPLICAS):
        i = valle[remuestreo(g, rng)]
        for m in R:
            filas.append({"replica": k, "mapa": m, **metricas(dec[i], R[m][i], cv[m][i])})
    return puntual, pd.DataFrame(filas), cv


def main():
    (RES_A / "matrices").mkdir(parents=True, exist_ok=True)
    p, paso = grilla_base()
    dec = codigo_declarado(p)
    print(f"Grilla: {len(p)} puntos cada {paso:.0f} m; El Valle {p.el_valle.sum()} puntos, de ellos "
          f"{(p.el_valle & p.tres_sitios).sum()} más cerca de los tres sitios que de otro sitio de Claro\n")
    revisar_grilla(p)
    elegida = config_elegida()
    p["rsrp_rm"] = rsrp("rm", "A", p)
    p["rsrp_itm"] = rsrp("itm", "A", p, elegida)
    p["rsrp_itm_ajustada"] = rsrp("itm", "A", p, "ajustada")
    # Puntos que Radio Mobile no escribió en A (por debajo de su rango): se dejan fuera para todos los mapas.
    falta = p.rsrp_rm.isna().values
    if falta.any():
        print(f"{falta.sum()} puntos sin dato de Radio Mobile en A: se dejan fuera\n")
        p = p[~falta].copy()
        dec = dec[~falta]

    # ---- calibración: misma regla para las dos herramientas, en El Valle
    valle = p.el_valle.values
    cal = {m: calibrar(dec[valle], p[f"rsrp_{m}"].values[valle])[0] for m in MAPAS}
    pd.DataFrame([{"herramienta": m, "nombre": MAPAS[m],
                   "configuracion": "red de radiomobile/" if m == "rm" else
                   (elegida if m == "itm" else "ajustada"), "perdida_extra_db": cal[m]} for m in MAPAS]).assign(
        criterio="máximo kappa de nivel en El Valle (0–100 dB)",
        uso="RSRP calibrada = RSRP simulada − perdida_extra_db (A y todos los B)").to_csv(
        RES_A / "calibracion.csv", index=False, encoding="utf-8")
    desp = []
    for m in MAPAS:
        for z in ZONAS:
            sel = p[z].values
            for d in PERDIDAS:
                desp.append(redondear({"herramienta": m, "zona": z, "perdida_extra_db": int(d),
                                       **metricas(dec[sel], p[f"rsrp_{m}"].values[sel], d)}))
    pd.DataFrame(desp).to_csv(RES_A / "desplazamiento.csv", index=False, encoding="utf-8")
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
                s = nivel(zz[f"rsrp_{m}"].values - d)
                mat = matriz(zz.declarado.values, s, ("declarado", "simulado"))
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
    pd.DataFrame(resumen).to_csv(RES_A / "resumen.csv", index=False, encoding="utf-8")

    # ---- intervalos del 95 % y regla de decisión
    R = {m: p[f"rsrp_{m}"].values for m in MAPAS}
    inter, difs = [], []
    for lado in BLOQUES_PRUEBA:
        print(f"Validación cruzada y bootstrap con bloques de {lado} m …", flush=True)
        puntual, b, cv = intervalos(p, dec, R, lado, np.random.default_rng(SEMILLA))
        if lado == BLOQUE_M:
            for m in MAPAS:
                p[f"perdida_cv_{m}"] = cv[m]
            for m, g in b.groupby("mapa"):
                for k in METRICAS_A:
                    lo, hi = np.percentile(g[k], [2.5, 97.5])
                    inter.append(redondear({"mapa": m, "metrica": k, "valor": puntual[m][k], "ic_inf": lo,
                                            "ic_sup": hi}))
        ancho = b.pivot_table(index="replica", columns="mapa", values=list(METRICAS_A))
        for otro in ("itm", "itm_ajustada"):
            for k in METRICAS_A:
                d = ancho[(k, otro)] - ancho[(k, "rm")]
                lo, hi = np.percentile(d, [2.5, 97.5])
                signo = "favorece_itm" if lo > 0 else ("favorece_rm" if hi < 0 else "incluye_0")
                difs.append(redondear({"bloque_m": lado, "comparacion": f"{otro} − rm", "metrica": k,
                                       "diferencia": puntual[otro][k] - puntual["rm"][k], "ic_inf": lo,
                                       "ic_sup": hi, "resultado": signo}))
    pd.DataFrame(inter).to_csv(RES_A / "intervalos.csv", index=False, encoding="utf-8")
    difs = pd.DataFrame(difs)
    difs.to_csv(RES_A / "diferencias.csv", index=False, encoding="utf-8")

    veredicto = []
    for (lado, comp), g in difs.groupby(["bloque_m", "comparacion"]):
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
        veredicto.append({"bloque_m": lado, "comparacion": comp, "metricas_a_favor_itm": a_favor,
                          "metricas_a_favor_rm": en_contra, "veredicto": v,
                          "principal": lado == BLOQUE_M and comp == "itm − rm"})
    veredicto = pd.DataFrame(veredicto)
    veredicto.to_csv(RES_A / "veredicto.csv", index=False, encoding="utf-8")

    # ---- las dos herramientas entre sí
    acuerdo = []
    for z in ZONAS:
        zz = p[p[z]]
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
            (100 * m / m.values.sum()).round(1).to_csv(RES_A / "matrices" / f"rm_vs_itm_{z}_{etapa}.csv",
                                                       encoding="utf-8")
        acuerdo.append(fila)
    pd.DataFrame(acuerdo).to_csv(RES_A / "acuerdo_herramientas.csv", index=False, encoding="utf-8")

    # ---- qué sitio sirve cada punto de El Valle, según Python (el sitio del mejor sector)
    itm = pd.read_csv(ruta_itm("A", elegida))
    p["sitio_itm"] = alinear(itm.assign(sitio=itm.mejor_unidad.str.split().str[0]), p, "sitio")
    serv = p[p.el_valle].sitio_itm.value_counts(normalize=True).mul(100).round(1)
    serv.rename("pct_el_valle").to_csv(RES_A / "mejor_servidor.csv", encoding="utf-8")
    p.to_file(RES_A / "puntos_A.gpkg", layer="puntos", driver="GPKG")

    print(f"\nConfiguración de Python: {elegida} ({CONFIG_ITM[elegida]['nombre']})")
    print("Pérdida fija calibrada:", ", ".join(f"{MAPAS[m]} {cal[m]} dB" for m in MAPAS), "\n")
    print(pd.DataFrame(inter).to_string(index=False), "\n")
    print(difs[difs.bloque_m == BLOQUE_M].to_string(index=False), "\n")
    print(veredicto.to_string(index=False), "\n")
    print(pd.DataFrame(acuerdo).T.to_string(), "\n")
    print("Sitio que sirve El Valle (Python):", serv.to_dict(), "| herramientas:", HERRAMIENTAS)


if __name__ == "__main__":
    main()
