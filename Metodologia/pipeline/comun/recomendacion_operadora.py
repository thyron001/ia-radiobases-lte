"""Recomendación de sitios nuevos por operadora (común a las sesiones 2, 3, 4 y 5).

El modelo de sitios es uno solo para las tres operadoras: aprende dónde suele haber una radiobase LTE,
de cualquiera de ellas, y la cobertura no es una de sus variables. Lo que cambia por operadora es el
filtro que se aplica a su mapa de probabilidad:

* déficit 4G de esa operadora (RSRP < −120 dBm, ``pct_deficit_<op>``) en al menos la mitad de la celda;
* a más de 1 km de toda radiobase de esa misma operadora (las de las otras no cuentan: una zona que
  cubre Claro sigue siendo candidata para CNT, y una torre ajena cercana incluso facilita compartir
  infraestructura).

Después, igual que antes, se ordena por probabilidad y se eligen 15 sitios separados al menos 1,5 km
(supresión de no máximos). Cada operadora tiene su lista: ``sitios_recomendados_<op>.csv``.
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
from scipy.spatial import cKDTree

OPERADORAS = ["claro", "movistar", "cnt"]
SITIOS_GPKG = Path(__file__).resolve().parents[1] / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg"
UMBRAL_DEFICIT = 50
DIST_MIN_M = 1000
N_SITIOS = 15
SEPARACION_M = 1500
COLOR_REC = {"claro": "#ff8a80", "movistar": "#82b1ff", "cnt": "#ffd54a"}


def agregar_distancias(df):
    """Añade dist_radiobase_<op>_m: distancia a la radiobase más cercana de cada operadora.

    Usa todas las radiobases de la capa (también las de fuera de la zona), igual que dist_radiobase_m.
    """
    s = gpd.read_file(SITIOS_GPKG, layer="sitios").to_crs(32717)
    xy = df[["x", "y"]].to_numpy()
    for op in OPERADORAS:
        so = s[s.operadora == op]
        df[f"dist_radiobase_{op}_m"] = cKDTree(np.c_[so.geometry.x, so.geometry.y]).query(xy)[0].round(0)
    return df


def candidatas(df, op):
    """Máscara de celdas candidatas para la operadora op."""
    return ((df[f"pct_deficit_{op}"] >= UMBRAL_DEFICIT) & (df[f"dist_radiobase_{op}_m"] > DIST_MIN_M)).to_numpy()


def recomendar(df, prob, op, n=N_SITIOS, separacion_m=SEPARACION_M):
    cand = df[candidatas(df, op)].copy()
    cand["prob_sitio"] = prob[cand.index]
    cand = cand.sort_values("prob_sitio", ascending=False, kind="stable")
    elegidos = []
    for i, r in cand.iterrows():
        if all(np.hypot(r.x - df.x[j], r.y - df.y[j]) >= separacion_m for j in elegidos):
            elegidos.append(i)
        if len(elegidos) == n:
            break
    rec = df.loc[elegidos].copy()
    rec["prob_sitio"] = prob[elegidos]
    rec["percentil_zona"] = [float((prob <= p).mean() * 100) for p in rec.prob_sitio]
    rec["pct_deficit"] = rec[f"pct_deficit_{op}"]
    rec["dist_radiobase_operadora_m"] = rec[f"dist_radiobase_{op}_m"]
    rec.insert(0, "rango", range(1, len(rec) + 1))
    rec.insert(0, "operadora", op)
    return rec, len(cand)


def recomendar_todas(df, prob, salidas, cols_extra):
    """Escribe sitios_recomendados_<op>.csv para las tres operadoras.

    Devuelve ({op: DataFrame}, {op: n_candidatas}). ``cols_extra`` son las columnas descriptivas de la
    sesión (altitud, población…), que van después de las del filtro.
    """
    cols = ["operadora", "rango", "id_celda", "parroquia", "lat", "lon", "prob_sitio", "percentil_zona",
            "pct_deficit", "dist_radiobase_operadora_m", "pct_deficit_todas", "dist_radiobase_m"] + cols_extra
    recs, n_cand = {}, {}
    for op in OPERADORAS:
        recs[op], n_cand[op] = recomendar(df, prob, op)
        recs[op][cols].to_csv(Path(salidas) / f"sitios_recomendados_{op}.csv", index=False, encoding="utf-8-sig")
        print(f"\n{op}: {n_cand[op]} celdas candidatas (déficit {op} >= {UMBRAL_DEFICIT} % y > {DIST_MIN_M} m "
              f"de una torre de {op}); El Valle: {(recs[op].parroquia == 'El Valle').sum()}")
        print(recs[op][cols[:10]].to_string(index=False))
    return recs, n_cand


def puntos_recomendados(recs, extra_texto=lambda r: ""):
    """Puntos del mapa final: un grupo por operadora."""
    pts = []
    for op, rec in recs.items():
        for _, r in rec.iterrows():
            pts.append({"lat": r.lat, "lon": r.lon, "grupo": f"Sitio recomendado {op.capitalize()}",
                        "color": COLOR_REC[op], "r": 9,
                        "texto": f"<b>{op.capitalize()} · sitio recomendado #{r.rango}</b><br>{r.parroquia} · "
                                 f"cerca de {r.barrio_cercano}<br>"
                                 f"Probabilidad {r.prob_sitio:.3f} (percentil {r.percentil_zona:.0f})<br>"
                                 f"Déficit 4G de {op.capitalize()} {r.pct_deficit:.0f} % · a "
                                 f"{r.dist_radiobase_operadora_m:.0f} m de la torre de {op.capitalize()} más cercana<br>"
                                 f"Altitud {r.altitud_media_m:.0f} m · pendiente {r.pendiente_media_deg:.1f}° · "
                                 f"población a 2 km {r.poblacion_2km:.0f}" + extra_texto(r)})
    return pts


def panel_recomendados(recs):
    texto = ("<h3>Sitios recomendados por operadora</h3><p>El mapa de probabilidad es el mismo para las tres; "
             "cambia el filtro. Para cada operadora: celdas con déficit 4G de esa operadora (RSRP &lt; −120 dBm) "
             "en al menos la mitad de la celda, a más de 1 km de toda radiobase de esa operadora, ordenadas por "
             "probabilidad y separadas 1,5 km.</p>")
    for op, rec in recs.items():
        texto += f"<h3>{op.capitalize()} ({len(rec)})</h3>" + "".join(
            f"<div class='kv'><span class='k'>#{r.rango} {r.parroquia} ({r.barrio_cercano})</span>"
            f"<b>{r.prob_sitio:.2f}</b></div>" for _, r in rec.iterrows())
    return texto
