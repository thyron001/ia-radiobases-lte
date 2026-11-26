"""Comparación A: cobertura declarada por Claro, Radio Mobile y Python (ITM) en el Escenario A.

Las dos herramientas se tratan igual:
  - mismos puntos (la grilla de Radio Mobile), mismos sectores y mismo relieve;
  - misma calibración: a toda la RSRP simulada se le resta una pérdida fija de 0 a 60 dB y se elige
    la que da el mayor kappa de nivel en la zona servida (el procedimiento de
    Metodologia/RadioMobile/scripts/comparar_A_declarada.py, aplicado ahora a las dos);
  - mismas métricas, en las mismas dos zonas:
        zona_servida  celdas de Voronoi de S1394 y S2680 entre todos los sitios LTE de Claro (ajuste)
        el_valle      la parroquia El Valle (control)

Además se comparan las dos herramientas entre sí, punto a punto (acuerdo_herramientas.csv).

Salidas en resultados/comparacion_A/:
    calibracion.csv            pérdida fija elegida por herramienta
    desplazamiento.csv         coincidencia y kappa contra lo declarado para cada pérdida 0…60 dB
    resumen.csv                métricas contra lo declarado, sin calibrar y calibrado
    niveles_por_zona.csv       % de cada nivel: declarado y cada herramienta
    acuerdo_herramientas.csv   ITM frente a Radio Mobile: sesgo, dispersión, correlación, kappa
    matrices/                  matrices de confusión (% de puntos)
    puntos_A.gpkg              la grilla con todo, para revisar en QGIS

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\scripts\\comparacion_A.py
"""
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from comun import HERRAMIENTAS, NIVELES, ORDEN, RES_A, grilla_base, kappa, matriz, nivel, rsrp

ZONAS = ["zona_servida", "el_valle"]
PERDIDAS = range(0, 61)


def contra_declarado(z, col, delta):
    s = nivel(z[col].values - delta)
    dec = z.declarado.values
    m = matriz(dec, s, ("declarado", "simulado"))
    return {"coincidencia_nivel_pct": round(100 * (s == dec).mean(), 1),
            "coincidencia_cobertura_pct": round(100 * ((s != "sin") == (dec != "sin")).mean(), 1),
            "kappa_nivel": round(kappa(m), 3)}, m, s


def main():
    (RES_A / "matrices").mkdir(parents=True, exist_ok=True)
    p, paso = grilla_base()
    for h in HERRAMIENTAS:
        p[f"rsrp_{h}"] = rsrp(h, "A", p)
    assert not p[[f"rsrp_{h}" for h in HERRAMIENTAS]].isna().any().any()
    print(f"Grilla: {len(p)} puntos cada {paso:.0f} m; zona servida {p.zona_servida.sum()}, "
          f"El Valle {p.el_valle.sum()}\n")

    # ---- calibración: misma regla para las dos herramientas
    desp = pd.DataFrame([{"herramienta": h, "zona": zona, "perdida_extra_db": d,
                          **contra_declarado(p[p[zona]], f"rsrp_{h}", d)[0]}
                         for h in HERRAMIENTAS for zona in ZONAS for d in PERDIDAS])
    desp.to_csv(RES_A / "desplazamiento.csv", index=False, encoding="utf-8")
    cal = {}
    for h in HERRAMIENTAS:
        s = desp[(desp.herramienta == h) & (desp.zona == "zona_servida")]
        fila = s.loc[s.kappa_nivel.idxmax()]
        cal[h] = int(fila.perdida_extra_db)
    pd.DataFrame([{"herramienta": h, "nombre": HERRAMIENTAS[h], "perdida_extra_db": cal[h],
                   "criterio": "máximo kappa de nivel en la zona servida (0–60 dB)",
                   "uso": "RSRP calibrada = RSRP simulada − perdida_extra_db (A y todos los B)"}
                  for h in HERRAMIENTAS]).to_csv(RES_A / "calibracion.csv", index=False, encoding="utf-8")
    for h in HERRAMIENTAS:
        p[f"rsrp_{h}_cal"] = p[f"rsrp_{h}"] - cal[h]
        p[f"nivel_{h}"] = nivel(p[f"rsrp_{h}"])
        p[f"nivel_{h}_cal"] = nivel(p[f"rsrp_{h}_cal"])

    # ---- cada herramienta frente a lo declarado
    resumen, niveles = [], []
    for zona in ZONAS:
        z = p[p[zona]]
        pct = z.declarado.value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100
        niveles.append({"zona": zona, "fuente": "declarado", **pct.round(1).to_dict()})
        for h in HERRAMIENTAS:
            for etapa, d in (("sin_calibrar", 0), ("calibrado", cal[h])):
                r, m, s = contra_declarado(z, f"rsrp_{h}", d)
                pct = pd.Series(s).value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100
                niveles.append({"zona": zona, "fuente": f"{h}_{etapa}", **pct.round(1).to_dict()})
                v = z[f"rsrp_{h}"] - d
                resumen.append({"herramienta": h, "etapa": etapa, "perdida_extra_db": d, "zona": zona,
                                "puntos": len(z), "area_km2": round(len(z) * paso ** 2 / 1e6, 1), **r,
                                "spearman": round(spearmanr(v, z.declarado.map(ORDEN)).statistic, 3),
                                "rsrp_mediana_dbm": round(v.median(), 1),
                                **{f"rsrp_mediana_en_{n}_dbm": round(v[z.declarado == n].median(), 1)
                                   for n in NIVELES}})
                (100 * m / m.values.sum()).round(1).to_csv(RES_A / "matrices" / f"declarado_vs_{h}_{zona}_{etapa}.csv",
                                                           encoding="utf-8")
    niveles = pd.DataFrame(niveles)
    niveles["cubierto"] = (100 - niveles["sin"]).round(1)
    niveles.to_csv(RES_A / "niveles_por_zona.csv", index=False, encoding="utf-8")
    resumen = pd.DataFrame(resumen)
    resumen.to_csv(RES_A / "resumen.csv", index=False, encoding="utf-8")

    # ---- las dos herramientas entre sí
    acuerdo = []
    for zona in ["toda_la_grilla"] + ZONAS:
        z = p if zona == "toda_la_grilla" else p[p[zona]]
        dif = z.rsrp_itm - z.rsrp_rm
        dif_cal = z.rsrp_itm_cal - z.rsrp_rm_cal
        fila = {"zona": zona, "puntos": len(z),
                "sesgo_medio_db": round(dif.mean(), 2), "sesgo_mediano_db": round(dif.median(), 2),
                "desviacion_db": round(dif.std(), 2), "rmse_db": round(np.sqrt((dif ** 2).mean()), 2),
                "mae_db": round(dif.abs().mean(), 2),
                "pct_dentro_3db": round(100 * (dif.abs() <= 3).mean(), 1),
                "pct_dentro_6db": round(100 * (dif.abs() <= 6).mean(), 1),
                "pct_dentro_10db": round(100 * (dif.abs() <= 10).mean(), 1),
                "pearson": round(pearsonr(z.rsrp_rm, z.rsrp_itm).statistic, 3),
                "spearman": round(spearmanr(z.rsrp_rm, z.rsrp_itm).statistic, 3),
                "sesgo_mediano_calibrado_db": round(dif_cal.median(), 2)}
        for etapa, sufijo in (("sin_calibrar", ""), ("calibrado", "_cal")):
            m = matriz(z[f"nivel_rm{sufijo}"], z[f"nivel_itm{sufijo}"], ("radio_mobile", "itm"))
            fila[f"coincidencia_nivel_{etapa}_pct"] = round(100 * np.trace(m.values) / m.values.sum(), 1)
            fila[f"kappa_nivel_{etapa}"] = round(kappa(m), 3)
            if zona != "toda_la_grilla":
                (100 * m / m.values.sum()).round(1).to_csv(RES_A / "matrices" / f"rm_vs_itm_{zona}_{etapa}.csv",
                                                           encoding="utf-8")
        acuerdo.append(fila)
    acuerdo = pd.DataFrame(acuerdo)
    acuerdo.to_csv(RES_A / "acuerdo_herramientas.csv", index=False, encoding="utf-8")
    p.to_file(RES_A / "puntos_A.gpkg", layer="puntos", driver="GPKG")

    print("Pérdida fija calibrada:", ", ".join(f"{HERRAMIENTAS[h]} {cal[h]} dB" for h in HERRAMIENTAS), "\n")
    print(resumen.set_index(["herramienta", "etapa", "zona"]).T.to_string(), "\n")
    print(niveles.to_string(index=False), "\n")
    print(acuerdo.set_index("zona").T.to_string())


if __name__ == "__main__":
    main()
