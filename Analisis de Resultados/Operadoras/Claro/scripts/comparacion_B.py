"""Comparación B: mejora de cobertura a 850 MHz con los sitios recomendados, según Radio Mobile y según Python (ITM).

Regla: cada herramienta compara su Escenario B con su propio Escenario A, con su propia pérdida
calibrada en la Comparación A (la misma en A y en B). Así el error de cada modelo afecta por igual a
A y a B, y la diferencia B − A es el efecto de los sitios nuevos. Lo declarado no entra aquí: no
existe para sitios que aún no se construyen.

Después se comparan las mejoras de las dos herramientas: cuánto mejora cada sesión, en qué orden
quedan las sesiones y si mejoran los mismos lugares.

Todo se mide dentro de la parroquia El Valle. Los puntos que Radio Mobile no escribió en algún B se
dejan fuera para las dos herramientas.

Salidas en resultados/comparacion_B/:
    resumen.csv              métricas de B frente a A, por herramienta y sesión
    herramientas.csv         las mismas métricas lado a lado (Radio Mobile, ITM y diferencia)
    acuerdo_mejora.csv       acuerdo punto a punto entre las mejoras de las dos herramientas
    ranking.csv              orden de las sesiones según cada herramienta
    niveles.csv              % y km² de cada nivel, por herramienta y escenario
    transiciones/            matrices A → B (% de El Valle) por herramienta y sesión
    puntos_B.gpkg            una capa por sesión con RSRP y niveles de A y B de las dos herramientas

Uso (desde la raíz del repositorio, después de comparacion_A.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Operadoras\\Claro\\scripts\\comparacion_B.py"
"""
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from comun_claro import (ESCENARIOS, HERRAMIENTAS, NIVELES, ORDEN, RES_B, SESIONES, calibracion, grilla_base, kappa,
                         matriz, nivel, rsrp, unidades)

METRICAS = ["cubierto_A_pct", "cubierto_B_pct", "cubierto_gana_km2", "alta_A_pct", "alta_B_pct",
            "media_o_mejor_A_pct", "media_o_mejor_B_pct", "sube_de_nivel_pct", "sube_de_nivel_km2",
            "sube_de_nivel_km2_por_sitio", "baja_de_nivel_pct", "rsrp_mediana_A_dbm", "rsrp_mediana_B_dbm",
            "mejora_mediana_db", "mejora_media_db"]


def main():
    (RES_B / "transiciones").mkdir(parents=True, exist_ok=True)
    p, paso = grilla_base()
    km2 = paso ** 2 / 1e6
    cal = calibracion()
    print("Pérdida calibrada en A:", ", ".join(f"{HERRAMIENTAS[h]} {cal[h]:g} dB" for h in HERRAMIENTAS), "\n")

    r = {(h, e): rsrp(h, e, p) - cal[h] for h in HERRAMIENTAS for e in ESCENARIOS}
    valle = p.el_valle.values

    resumen, acuerdo, niveles = [], [], []
    for h in HERRAMIENTAS:
        n = pd.Series(nivel(r[h, "A"][valle])).value_counts().reindex(NIVELES, fill_value=0)
        niveles += [{"herramienta": h, "escenario": "A", "nivel": k, "pct": round(100 * v / valle.sum(), 1),
                     "km2": round(v * km2, 2)} for k, v in n.items()]

    for s in SESIONES:
        # Mismos puntos para las dos herramientas: El Valle sin los que Radio Mobile no escribió.
        ok = valle & ~np.isnan(r["rm", s]) & ~np.isnan(r["itm", s]) & ~np.isnan(r["rm", "A"])
        faltan = (valle & ~ok).sum()
        if faltan:
            print(f"{ESCENARIOS[s]['nombre']}: {faltan} punto(s) de El Valle sin dato en Radio Mobile; "
                  "se dejan fuera para las dos herramientas")
        u = unidades(s)
        nuevos = u[u.origen != "claro"].sitio.unique()
        capa = p.loc[ok, ["lat", "lon", "geometry"]].copy()
        sube, mejora = {}, {}
        for h in HERRAMIENTAS:
            a, b = r[h, "A"][ok], r[h, s][ok]
            na, nb = nivel(a), nivel(b)
            oa, ob = pd.Series(na).map(ORDEN).values, pd.Series(nb).map(ORDEN).values
            sube[h], mejora[h] = ob > oa, b - a
            cub_a, cub_b = na != "sin", nb != "sin"
            fila = {"herramienta": h, "sesion": s, "sitios_nuevos": len(nuevos), "sitios": " ".join(nuevos),
                    "puntos": int(ok.sum()),
                    "cubierto_A_pct": 100 * cub_a.mean(), "cubierto_B_pct": 100 * cub_b.mean(),
                    "cubierto_gana_km2": (cub_b & ~cub_a).sum() * km2,
                    "alta_A_pct": 100 * (na == "alta").mean(), "alta_B_pct": 100 * (nb == "alta").mean(),
                    "media_o_mejor_A_pct": 100 * np.isin(na, ["alta", "media"]).mean(),
                    "media_o_mejor_B_pct": 100 * np.isin(nb, ["alta", "media"]).mean(),
                    "sube_de_nivel_pct": 100 * sube[h].mean(), "sube_de_nivel_km2": sube[h].sum() * km2,
                    "sube_de_nivel_km2_por_sitio": sube[h].sum() * km2 / len(nuevos),
                    "baja_de_nivel_pct": 100 * (ob < oa).mean(),
                    "rsrp_mediana_A_dbm": np.median(a), "rsrp_mediana_B_dbm": np.median(b),
                    "mejora_mediana_db": np.median(b - a), "mejora_media_db": np.mean(b - a)}
            resumen.append({k: (round(v, 2) if isinstance(v, float) else v) for k, v in fila.items()})
            m = matriz(na, nb, ("A", "B"))
            (100 * m / len(na)).round(1).to_csv(RES_B / "transiciones" / f"{h}_{s}.csv", encoding="utf-8")
            n = pd.Series(nb).value_counts().reindex(NIVELES, fill_value=0)
            niveles += [{"herramienta": h, "escenario": s, "nivel": k, "pct": round(100 * v / len(nb), 1),
                         "km2": round(v * km2, 2)} for k, v in n.items()]
            capa[f"rsrp_A_{h}"], capa[f"rsrp_B_{h}"] = a, b
            capa[f"nivel_A_{h}"], capa[f"nivel_B_{h}"] = na, nb
            capa[f"sube_{h}"] = sube[h]

        # Acuerdo entre las dos mejoras, punto a punto.
        ambas, solo_rm = sube["rm"] & sube["itm"], sube["rm"] & ~sube["itm"]
        solo_itm, ninguna = ~sube["rm"] & sube["itm"], ~sube["rm"] & ~sube["itm"]
        m = pd.crosstab(sube["rm"], sube["itm"]).reindex(index=[False, True], columns=[False, True], fill_value=0)
        dif = mejora["itm"] - mejora["rm"]
        cambia = (mejora["rm"] > 0.05) | (mejora["itm"] > 0.05)  # donde alguna herramienta ve mejora
        acuerdo.append({
            "sesion": s, "puntos": int(ok.sum()),
            "suben_en_ambas_km2": round(ambas.sum() * km2, 2), "solo_rm_km2": round(solo_rm.sum() * km2, 2),
            "solo_itm_km2": round(solo_itm.sum() * km2, 2), "ninguna_km2": round(ninguna.sum() * km2, 2),
            "coincidencia_sube_pct": round(100 * (ambas | ninguna).mean(), 1),
            "kappa_sube": round(kappa(m), 3),
            "iou_sube": round(ambas.sum() / max((sube["rm"] | sube["itm"]).sum(), 1), 3),
            "pearson_mejora_db": round(pearsonr(mejora["rm"][cambia], mejora["itm"][cambia]).statistic, 3),
            "spearman_mejora_db": round(spearmanr(mejora["rm"][cambia], mejora["itm"][cambia]).statistic, 3),
            "dif_mediana_mejora_db": round(np.median(dif[cambia]), 2),
            "puntos_con_mejora": int(cambia.sum())})
        capa["acuerdo_sube"] = np.select([ambas, solo_rm, solo_itm], ["ambas", "solo_rm", "solo_itm"], "ninguna")
        capa.to_file(RES_B / "puntos_B.gpkg", layer=s, driver="GPKG")

    resumen = pd.DataFrame(resumen)
    resumen.to_csv(RES_B / "resumen.csv", index=False, encoding="utf-8")
    pd.DataFrame(niveles).to_csv(RES_B / "niveles.csv", index=False, encoding="utf-8")
    acuerdo = pd.DataFrame(acuerdo)
    acuerdo.to_csv(RES_B / "acuerdo_mejora.csv", index=False, encoding="utf-8")

    lado = []
    for s in SESIONES:
        for met in METRICAS:
            v = {h: resumen[(resumen.herramienta == h) & (resumen.sesion == s)][met].iloc[0] for h in HERRAMIENTAS}
            lado.append({"sesion": s, "metrica": met, **v, "diferencia_itm_menos_rm": round(v["itm"] - v["rm"], 2)})
    pd.DataFrame(lado).to_csv(RES_B / "herramientas.csv", index=False, encoding="utf-8")

    ranking = []
    for met in ["sube_de_nivel_km2", "sube_de_nivel_km2_por_sitio", "cubierto_B_pct", "media_o_mejor_B_pct"]:
        for h in HERRAMIENTAS:
            t = resumen[resumen.herramienta == h].set_index("sesion")[met]
            orden = t.rank(ascending=False, method="min").astype(int)
            ranking.append({"metrica": met, "herramienta": h, **{f"puesto_{s}": orden[s] for s in SESIONES},
                            "orden": " > ".join(t.sort_values(ascending=False).index)})
    ranking = pd.DataFrame(ranking)
    ranking.to_csv(RES_B / "ranking.csv", index=False, encoding="utf-8")

    print(resumen.set_index(["herramienta", "sesion"]).T.to_string(), "\n")
    print(acuerdo.set_index("sesion").T.to_string(), "\n")
    print(ranking.to_string(index=False))


if __name__ == "__main__":
    main()
