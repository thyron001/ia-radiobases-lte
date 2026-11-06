"""Modelo final de sitios LTE, recomendaciones y mapas HTML de las simulaciones.

1. Entrena el ensamble final con todas las celdas etiquetadas (configuración elegida en el
   reporte) y lo guarda en salidas/modelo_final.joblib: es el que se aplica a zonas nuevas.
2. Predice la probabilidad de sitio para las 25 069 celdas (prob_sitio) fuera de bloque: cada celda
   la califican modelos que no vieron su bloque de 2 km ni las etiquetas a 500 m de él. Así un buen
   sitio sin torre no pierde nota por su propia pseudo-ausencia ni por las de sus vecinas, y las
   torres tampoco brillan por haber sido memorizadas (prueba_torres_ocultas.py).
3. Recomienda sitios nuevos: celdas con déficit 4G de las tres operadoras (RSRP < −120 dBm, nivel
   de la norma) en la mayor parte de la celda, a más de 1 km de toda radiobase existente,
   ordenadas por probabilidad y separadas al menos 1,5 km entre sí (supresión de no máximos).
4. Genera los mapas HTML (mismo estilo que mapa_radiobases_periurbanas.html).

Uso:  python finalizar_modelo_sitios.py
"""
import json
import time

import geopandas as gpd
import joblib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier

from mapas_modelo_sitios import capa, guardar_mapa
from modelo_sitios_comun import METODOLOGIA, SALIDAS, SEMILLA, cargar, etiquetar, prob_fuera_de_bloque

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


def recomendar(df, prob, n=15, separacion_m=1500):
    cand = df[(df.pct_deficit_todas >= 50) & (df.dist_radiobase_m > 1000)].copy()
    cand["prob_sitio"] = prob[cand.index]
    cand = cand.sort_values("prob_sitio", ascending=False)
    elegidos = []
    for i, r in cand.iterrows():
        if all(np.hypot(r.x - df.x[j], r.y - df.y[j]) >= separacion_m for j in elegidos):
            elegidos.append(i)
        if len(elegidos) == n:
            break
    rec = df.loc[elegidos].copy()
    rec["prob_sitio"] = prob[elegidos]
    rec["percentil_zona"] = [float((prob <= p).mean() * 100) for p in rec.prob_sitio]
    rec.insert(0, "rango", range(1, len(rec) + 1))
    return rec, len(cand)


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

    prob = entrenar_final(df)
    df["prob_sitio"] = prob.round(5)
    rec, n_cand = recomendar(df, prob)
    cols = ["rango", "id_celda", "parroquia", "lat", "lon", "prob_sitio", "percentil_zona", "pct_deficit_todas",
            "dist_radiobase_m", "altitud_media_m", "pendiente_media_deg", "tpi_300m", "poblacion_2km",
            "poblacion_visible", "barrio_cercano", "dist_barrio_m"]
    rec[cols].to_csv(SALIDAS / "sitios_recomendados.csv", index=False, encoding="utf-8-sig")
    df[["id_celda", "x", "y", "lon", "lat", "parroquia", "prob_sitio", "pct_deficit_todas", "hay_radiobase"]].to_csv(
        SALIDAS / "prediccion_celdas.csv", index=False, encoding="utf-8-sig")
    (SALIDAS / "resumen_final.json").write_text(json.dumps({"n_candidatas": int(n_cand), "n_recomendados": len(rec)}),
                                                encoding="utf-8")
    print(f"modelo final guardado; {n_cand} celdas candidatas (déficit ≥ 50 % y > 1 km de una torre)")
    print(rec[cols].to_string(index=False))

    # --- Mapas de simulaciones ---------------------------------------------
    for nombre, titulo, texto in CONFIG["mapas"]:
        mapa_simulacion(df, nombre, titulo, texto, sitios)
        print("mapa", nombre)

    # --- Mapa final --------------------------------------------------------
    corte = np.quantile(prob, 0.9)
    pts = []
    for _, s in sitios.iterrows():
        pts.append({"lat": s.lat, "lon": s.lon, "grupo": f"Radiobase {s.operadora.capitalize()}",
                    "color": COLOR_OP[s.operadora], "r": 5,
                    "texto": f"<b>{s.operadora.capitalize()} {s.codigo}</b><br>{s.nombre}"})
    for _, r in rec.iterrows():
        pts.append({"lat": r.lat, "lon": r.lon, "grupo": "Sitio recomendado", "color": "#ffd54a", "r": 9,
                    "texto": f"<b>Sitio recomendado #{r.rango}</b><br>{r.parroquia} · cerca de {r.barrio_cercano}<br>"
                             f"Probabilidad {r.prob_sitio:.3f} (percentil {r.percentil_zona:.0f})<br>"
                             f"Déficit 4G {r.pct_deficit_todas:.0f} % · a {r.dist_radiobase_m:.0f} m de la torre más cercana<br>"
                             f"Altitud {r.altitud_media_m:.0f} m · pendiente {r.pendiente_media_deg:.1f}° · "
                             f"población a 2 km {r.poblacion_2km:.0f}"})
    filas = "".join(f"<div class='kv'><span class='k'>#{r.rango} {r.parroquia} ({r.barrio_cercano})</span>"
                    f"<b>{r.prob_sitio:.2f}</b></div>" for _, r in rec.iterrows())
    panel = ("<h3>Modelo final</h3><p>Probabilidad de que una celda se parezca a los lugares donde Claro, "
             "Movistar y CNT ya instalaron radiobases LTE, según su terreno, visibilidad, población, PoI y "
             "contexto urbano (sin distancias a la ciudad). Cada celda la califican modelos que no vieron su zona, ni si tiene torre: por eso "
             "las torres reales ya no brillan por memoria. Las capas de cobertura no entran al modelo: solo "
             "se usan para filtrar.</p>"
             f"<h3>Sitios recomendados ({len(rec)})</h3><p>Celdas con déficit 4G de las tres operadoras "
             "(RSRP &lt; −120 dBm) en al menos la mitad de la celda, a más de 1 km de toda radiobase, "
             "ordenadas por probabilidad y separadas 1,5 km.</p>" + filas)
    capas = [capa(df, "Percentil de probabilidad (modelo final)", rango_pct(prob), "magma", 0, 100, "{:.0f}"),
             capa(df, "Percentil solo donde hay déficit 4G", rango_pct(prob), "magma", 0, 100, "{:.0f}",
                  mascara=df.pct_deficit_todas.to_numpy() >= 50),
             capa(df, "Probabilidad de sitio (modelo final)", prob, "magma", 0, float(np.quantile(prob, 0.995))),
             capa(df, "Déficit 4G de las tres operadoras (%)", df.pct_deficit_todas, "Blues", 0, 100, "{:.0f}"),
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
