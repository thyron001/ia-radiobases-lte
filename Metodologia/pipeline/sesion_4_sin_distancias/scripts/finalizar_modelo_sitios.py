"""Modelo final de sitios LTE, recomendaciones y mapas HTML de las simulaciones.

1. Entrena el ensamble final con todas las celdas etiquetadas (configuración elegida en el
   reporte) y lo guarda en salidas/modelo_final.joblib: es el que se aplica a zonas nuevas.
2. Predice la probabilidad de sitio para las 25 069 celdas (prob_sitio) fuera de bloque: cada celda
   la califican modelos que no vieron su bloque de 2 km ni las etiquetas a 500 m de él. Así un buen
   sitio sin torre no pierde nota por su propia pseudo-ausencia ni por las de sus vecinas, y las
   torres tampoco brillan por haber sido memorizadas (prueba_torres_ocultas.py).
3. Recomienda sitios nuevos por parroquia y por operadora (Claro, Movistar, CNT), con el mismo mapa
   de probabilidad: en cada parroquia, celdas con déficit 4G de esa operadora (RSRP < −120 dBm, nivel de
   la norma) en la mayor parte de la celda, a más de 1 km de toda radiobase de esa operadora y en el
   20 % más probable de la zona (percentil 80), separadas al menos 1,5 km de los otros sitios de la
   operadora en toda la zona. Si dos operadoras caen en la misma celda, comparten el sitio.
   Ver comun/recomendacion_operadora.py.
4. Genera los mapas HTML (mismo estilo que mapa_radiobases_periurbanas.html).

Uso:  python finalizar_modelo_sitios.py
      python finalizar_modelo_sitios.py --solo-recomendar   (rehace solo las recomendaciones y el mapa
      final con la probabilidad ya guardada en salidas/prediccion_celdas.csv, sin volver a entrenar)
"""
import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import joblib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier

from mapas_modelo_sitios import capa, guardar_mapa
from modelo_sitios_comun import METODOLOGIA, SALIDAS, SEMILLA, cargar, etiquetar, prob_fuera_de_bloque
sys.path.append(str(Path(__file__).resolve().parents[2] / "comun"))
import recomendacion_operadora as ro  # noqa: E402

CONFIG = json.loads((SALIDAS / "config_final.json").read_text(encoding="utf-8"))
MAPAS = SALIDAS / "mapas"
NORMALIZADO = METODOLOGIA / "pipeline" / "00_preparacion" / "datos"
COLOR_OP = {"claro": "#d73a49", "movistar": "#1f6feb", "cnt": "#f39c12"}


def rango_pct(p):
    """Percentil (0–100) de cada celda en la zona: el orden es lo que importa para recomendar."""
    return np.argsort(np.argsort(p)) / (len(p) - 1) * 100


def entrenar_final(df):
    idx, y = etiquetar(df, **CONFIG["etiqueta_sin_ratio"])
    X = df[CONFIG["predictores"]].to_numpy(float)
    pos, neg = idx[y == 1], idx[y == 0]
    modelos = []
    for r in range(CONFIG["repeticiones_final"]):
        rr = np.random.default_rng(SEMILLA + r)
        neg_r = rr.choice(neg, size=min(len(neg), CONFIG["ratio_negativos"] * len(pos)), replace=False)
        ii = np.concatenate([pos, neg_r])
        yy = np.concatenate([np.ones(len(pos), int), np.zeros(len(neg_r), int)])
        modelos.append(RandomForestClassifier(random_state=SEMILLA + r, n_jobs=-1, **CONFIG["rf_final"]).fit(X[ii], yy))
    joblib.dump({"modelos": modelos, "predictores": CONFIG["predictores"], "config": CONFIG,
                 "fecha": time.strftime("%Y-%m-%d %H:%M"), "n_pos": int(len(pos)), "n_neg_total": int(len(neg))},
                SALIDAS / "modelo_final.joblib", compress=3)
    pred = CONFIG["prediccion"]
    return prob_fuera_de_bloque(df, CONFIG["predictores"], CONFIG["etiqueta_sin_ratio"], CONFIG["rf_final"],
                                CONFIG["ratio_negativos"], pred["bosques"], pred["particiones"], pred["buffer_m"])


def puntos_torres(df, prob, sitios):
    """Radiobases reales: verde si su celda está en el 10 % superior de la zona, rojo si no."""
    corte = np.quantile(prob, 0.9)
    celda = cKDTree(df[["x", "y"]].to_numpy()).query(np.c_[sitios.geometry.x, sitios.geometry.y])[1]
    pts = []
    for (_, s), c in zip(sitios.iterrows(), celda):
        p = prob[c]
        dentro = p >= corte
        pct = (prob <= p).mean() * 100
        pts.append({"lat": s.lat, "lon": s.lon, "grupo": "Torre encontrada (10 % superior)" if dentro
                    else "Torre no encontrada", "color": "#2ecc71" if dentro else "#ff4d4f", "r": 6,
                    "texto": f"<b>{s.operadora.capitalize()} {s.codigo}</b><br>{s.nombre}<br>{s.parroquia_zona}<br>"
                             f"Probabilidad {p:.3f} · percentil {pct:.0f} de la zona"})
    return pts


def mapa_simulacion(df, nombre, titulo, explicacion, sitios, extra=None):
    res = json.loads((SALIDAS / "simulaciones" / f"{nombre}.json").read_text(encoding="utf-8"))
    prob = np.load(SALIDAS / "simulaciones" / f"{nombre}_prob.npy")
    mc = res["matriz"]
    panel = (f"<h3>Qué muestra</h3><p>{explicacion}</p><h3>Resultado</h3>"
             f"<div class='kv'><span class='k'>AUC (torres vs. fondo)</span><b>{res['auc']:.3f}</b></div>"
             f"<div class='kv'><span class='k'>Torres en el 10 % superior</span><b>{res['captura_top10'] * 100:.0f} %</b></div>"
             f"<div class='kv'><span class='k'>Torres en el 20 % superior</span><b>{res['captura_top20'] * 100:.0f} %</b></div>"
             f"<div class='kv'><span class='k'>Índice de Boyce</span><b>{res['boyce']:.2f}</b></div>"
             f"<div class='kv'><span class='k'>Matriz (10 % superior = «apta»)</span><b>VP {mc[1][1]} · FN {mc[1][0]} · "
             f"FP {mc[0][1]} · VN {mc[0][0]}</b></div>"
             "<h3>Cómo leerlo</h3><p>El color es el percentil de la probabilidad fuera de muestra (100 = la celda más "
             "probable de la zona): cada celda la predijo un modelo "
             "que no vio su bloque de 2 km. Los puntos verdes son torres reales que cayeron en el 10 % de celdas "
             "con más probabilidad; los rojos, torres que el modelo no encontró. Un modelo útil pinta claro "
             "alrededor de los puntos verdes y deja oscuro el resto.</p>")
    capas = [capa(df, "Percentil de probabilidad (fuera de muestra)", rango_pct(prob), "magma", 0, 100, "{:.0f}"),
             capa(df, "Probabilidad fuera de muestra", prob, "magma", 0, float(np.quantile(prob, 0.995)), "{:.2f}"),
             capa(df, "10 % superior (zona «apta»)", (prob >= np.quantile(prob, 0.9)).astype(float), "cividis", 0, 1,
                  "{:.0f}", mascara=prob >= np.quantile(prob, 0.9), opacidad=0.6)]
    if extra:
        capas += extra
    guardar_mapa(MAPAS / f"{nombre}.html", titulo, res["descripcion"], panel, capas, puntos_torres(df, prob, sitios))


def main():
    df = cargar()
    sitios = gpd.read_file(NORMALIZADO / "radiobases_lte_periurbanas.gpkg", layer="sitios")
    zona = gpd.read_file(METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg", layer="zona").to_crs(32717).union_all()
    sitios = sitios[sitios.to_crs(32717).within(zona)]

    solo = "--solo-recomendar" in sys.argv
    if solo:  # el modelo no cambia: se reutiliza la probabilidad ya guardada
        pred = pd.read_csv(SALIDAS / "prediccion_celdas.csv")
        assert (pred.id_celda.to_numpy() == df.id_celda.to_numpy()).all()
        prob = pred.prob_sitio.to_numpy()
    else:
        prob = entrenar_final(df)
    df["prob_sitio"] = prob.round(5)
    if not solo:
        df[["id_celda", "x", "y", "lon", "lat", "parroquia", "prob_sitio", "pct_deficit_todas", "hay_radiobase"]].to_csv(
            SALIDAS / "prediccion_celdas.csv", index=False, encoding="utf-8-sig")
        print("modelo final guardado")
    ro.agregar_distancias(df)
    descriptivas = ["altitud_media_m", "pendiente_media_deg", "tpi_300m", "poblacion_2km",
                    "poblacion_visible", "barrio_cercano", "dist_barrio_m"]
    recs, n_cand = ro.recomendar_todas(df, prob, SALIDAS, descriptivas)
    (SALIDAS / "sitios_recomendados.csv").unlink(missing_ok=True)  # la lista conjunta ya no existe
    (SALIDAS / "resumen_final.json").write_text(json.dumps(
        {"filtro": "por parroquia y operadora (p80, 1,5 km en toda la zona, compartición en la misma celda)", "n_candidatas": n_cand,
         "n_recomendados": {op: len(r) for op, r in recs.items()}}), encoding="utf-8")

    # --- Mapas de simulaciones ---------------------------------------------
    for nombre, titulo, texto in ([] if solo else CONFIG["mapas"]):
        mapa_simulacion(df, nombre, titulo, texto, sitios)
        print("mapa", nombre)

    # --- Mapa final --------------------------------------------------------
    corte = np.quantile(prob, 0.9)
    pts = []
    for _, s in sitios.iterrows():
        pts.append({"lat": s.lat, "lon": s.lon, "grupo": f"Radiobase {s.operadora.capitalize()}",
                    "color": COLOR_OP[s.operadora], "r": 5,
                    "texto": f"<b>{s.operadora.capitalize()} {s.codigo}</b><br>{s.nombre}"})
    pts += ro.puntos_recomendados(recs)
    panel = ("<h3>Modelo final</h3><p>Probabilidad de que una celda se parezca a los lugares donde Claro, "
             "Movistar y CNT ya instalaron radiobases LTE, según su terreno, visibilidad, población, PoI y "
             "contexto urbano (sin distancias a la ciudad). Cada celda la califican modelos que no vieron su zona, ni si tiene torre: por eso "
             "las torres reales ya no brillan por memoria. Las capas de cobertura no entran al modelo: solo "
             "se usan para filtrar.</p>"
             + ro.panel_recomendados(recs))
    capas = [capa(df, "Percentil de probabilidad (modelo final)", rango_pct(prob), "magma", 0, 100, "{:.0f}"),
             capa(df, "Probabilidad de sitio (modelo final)", prob, "magma", 0, float(np.quantile(prob, 0.995))),
             *[capa(df, f"Percentil donde {op.capitalize()} es candidata", rango_pct(prob), "magma", 0, 100,
                    "{:.0f}", mascara=ro.candidatas(df, op)) for op in ro.OPERADORAS],
             *[capa(df, f"Déficit 4G de {op.capitalize()} (%)", df[f"pct_deficit_{op}"], "Blues", 0, 100,
                    "{:.0f}") for op in ro.OPERADORAS],
             capa(df, "Altitud (m)", df.altitud_media_m, "terrain", None, None, "{:.0f}"),
             capa(df, "Pendiente media (°)", df.pendiente_media_deg, "viridis", 0, 35, "{:.0f}"),
             capa(df, "Población a 2 km", df.poblacion_2km, "inferno", 0, float(df.poblacion_2km.quantile(0.99)), "{:.0f}"),
             capa(df, "Población visible", df.poblacion_visible, "inferno", 0,
                  float(df.poblacion_visible.quantile(0.99)), "{:.0f}")]
    guardar_mapa(MAPAS / "modelo_final.html", "Modelo final y sitios recomendados",
                 "Random Forest (ensamble de presencia / pseudo-ausencia) · zona de estudio periurbana de Cuenca",
                 panel, capas, pts)
    print("mapa final")


if __name__ == "__main__":
    main()
