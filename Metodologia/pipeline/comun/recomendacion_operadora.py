"""Recomendación de sitios nuevos por parroquia y por operadora (común a las sesiones 2, 3, 4 y 5).

El modelo de sitios es uno solo para las tres operadoras: aprende dónde suele haber una radiobase LTE,
de cualquiera de ellas, y la cobertura no es una de sus variables. La recomendación sigue estos pasos:

1. Cada celda ya tiene su probabilidad y su parroquia; se trabaja con las celdas de cada parroquia.
2. Filtro por operadora, en cada parroquia:
   * déficit 4G de esa operadora (RSRP < −120 dBm, ``pct_deficit_<op>``) en al menos la mitad de la celda;
   * a más de 1 km de toda radiobase de esa misma operadora, también de las que están en otra parroquia
     o fuera de la zona (las de las otras operadoras no cuentan).
3. Umbral de probabilidad: solo pasan las celdas en el 20 % más probable de la zona (percentil 80 de la
   probabilidad de la sesión). Es la franja donde el modelo acierta claramente más que el azar (curva P/E).
4. Separación: se eligen de mayor a menor probabilidad, separadas al menos 1,5 km de los otros sitios de
   la misma operadora en toda la zona, no solo en la parroquia (dos sitios a cada lado de un límite no
   pueden quedar juntos). No hay número fijo de sitios: cada parroquia recibe los que pasan.
5. Compartición: un sitio se comparte solo si las ubicaciones recomendadas de distintas operadoras caen
   en la misma celda.

Los sitios cercanos al límite de otra parroquia la cubren también: ``parroquias_cercanas`` lista las
parroquias a menos de 1,5 km, para que la simulación de cobertura los cuente en todas.

Archivos de cada sesión (carpeta salidas): ``sitios_recomendados_<op>.csv``, ``sitios_por_parroquia.csv``,
``sitios_compartidos.csv`` y ``filtro_parametros.json``.
"""
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

OPERADORAS = ["claro", "movistar", "cnt"]
SITIOS_GPKG = Path(__file__).resolve().parents[1] / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.gpkg"
UMBRAL_DEFICIT = 50
DIST_MIN_M = 1000
PERCENTIL_UMBRAL = 80
SEPARACION_M = 1500
RADIO_FRONTERA_M = 1500
COLOR_REC = {"claro": "#ff8a80", "movistar": "#82b1ff", "cnt": "#ffd54a"}


def agregar_distancias(df):
    """Añade dist_radiobase_<op>_m: distancia a la radiobase más cercana de cada operadora.

    Usa todas las radiobases de la capa (también las de otras parroquias y las de fuera de la zona).
    """
    s = gpd.read_file(SITIOS_GPKG, layer="sitios").to_crs(32717)
    xy = df[["x", "y"]].to_numpy()
    for op in OPERADORAS:
        so = s[s.operadora == op]
        df[f"dist_radiobase_{op}_m"] = cKDTree(np.c_[so.geometry.x, so.geometry.y]).query(xy)[0].round(0)
    return df


def umbral_probabilidad(prob, percentil=PERCENTIL_UMBRAL):
    """Probabilidad del percentil dado entre todas las celdas de la zona."""
    return float(np.quantile(prob, percentil / 100))


def candidatas(df, op):
    """Máscara de celdas que pasan el filtro de la operadora op (déficit y distancia)."""
    return ((df[f"pct_deficit_{op}"] >= UMBRAL_DEFICIT) & (df[f"dist_radiobase_{op}_m"] > DIST_MIN_M)).to_numpy()


def parroquias_cercanas(df, rec, radio_m=RADIO_FRONTERA_M):
    """Para cada sitio, las otras parroquias con alguna celda a menos de radio_m (separadas por «; »)."""
    arbol = cKDTree(df[["x", "y"]].to_numpy())
    parr = df.parroquia.to_numpy()
    return ["; ".join(sorted(set(parr[arbol.query_ball_point((r.x, r.y), radio_m)]) - {r.parroquia}))
            for r in rec.itertuples()]


def recomendar(df, prob, op, umbral, separacion_m=SEPARACION_M):
    """Sitios de la operadora: filtro en cada parroquia, umbral y separación en toda la zona.

    ``prob`` está alineada con ``df``. Devuelve (DataFrame, {"filtro": n, "umbral": n}).
    """
    cand = df[candidatas(df, op)].copy()
    cand["prob_sitio"] = prob[cand.index]
    n_filtro = len(cand)
    cand = cand[cand.prob_sitio >= umbral].sort_values("prob_sitio", ascending=False, kind="stable")
    elegidos, xy = [], []
    for i, r in cand.iterrows():
        if all(np.hypot(r.x - a, r.y - b) >= separacion_m for a, b in xy):
            elegidos.append(i)
            xy.append((r.x, r.y))
    rec = df.loc[elegidos].copy()
    rec["prob_sitio"] = prob[elegidos]
    rec["percentil_zona"] = [float((prob <= p).mean() * 100) for p in rec.prob_sitio]
    rec["pct_deficit"] = rec[f"pct_deficit_{op}"]
    rec["dist_radiobase_operadora_m"] = rec[f"dist_radiobase_{op}_m"]
    rec["rango_parroquia"] = rec.groupby("parroquia").cumcount() + 1
    rec["parroquias_cercanas"] = parroquias_cercanas(df, rec)
    rec.insert(0, "rango", range(1, len(rec) + 1))
    rec.insert(0, "operadora", op)
    return rec, {"filtro": n_filtro, "umbral": len(cand)}


def compartidos(recs):
    """Celdas recomendadas a más de una operadora: ahí el sitio se comparte."""
    todos = pd.concat([r[["operadora", "id_celda", "parroquia", "lat", "lon", "prob_sitio"]] for r in recs.values()])
    g = todos.groupby("id_celda")
    comp = g.agg(parroquia=("parroquia", "first"), lat=("lat", "first"), lon=("lon", "first"),
                 prob_sitio=("prob_sitio", "first"), n_operadoras=("operadora", "size"),
                 operadoras=("operadora", lambda s: "; ".join(o for o in OPERADORAS if o in set(s))))
    return comp[comp.n_operadoras > 1].reset_index().sort_values(["n_operadoras", "prob_sitio"], ascending=False)


def recomendar_todas(df, prob, salidas, cols_extra):
    """Escribe los archivos de la recomendación en ``salidas``.

    Devuelve ({op: DataFrame}, {op: {"filtro": n, "umbral": n}}). ``cols_extra`` son las columnas
    descriptivas de la sesión (altitud, población…), que van después de las del filtro.
    """
    salidas = Path(salidas)
    umbral = umbral_probabilidad(prob)
    cols = ["operadora", "rango", "rango_parroquia", "id_celda", "parroquia", "parroquias_cercanas", "lat", "lon",
            "prob_sitio", "percentil_zona", "pct_deficit", "dist_radiobase_operadora_m", "pct_deficit_todas",
            "dist_radiobase_m", "compartido_con"] + cols_extra
    recs, n_cand = {}, {}
    for op in OPERADORAS:
        recs[op], n_cand[op] = recomendar(df, prob, op, umbral)

    comp = compartidos(recs)
    socios = dict(zip(comp.id_celda, comp.operadoras))
    for op, rec in recs.items():
        rec["compartido_con"] = ["; ".join(o for o in socios.get(c, "").split("; ") if o and o != op)
                                 for c in rec.id_celda]
        rec[cols].to_csv(salidas / f"sitios_recomendados_{op}.csv", index=False, encoding="utf-8-sig")
        print(f"\n{op}: {n_cand[op]['filtro']} celdas pasan el filtro (déficit >= {UMBRAL_DEFICIT} % y "
              f"> {DIST_MIN_M} m de una torre de {op}), {n_cand[op]['umbral']} superan el umbral; "
              f"{len(rec)} sitios")
        print(rec[cols[:10]].to_string(index=False))

    parroquias = sorted(df.parroquia.unique())
    tabla = pd.DataFrame({op: rec.parroquia.value_counts() for op, rec in recs.items()}, index=parroquias)
    tabla = tabla.fillna(0).astype(int).rename_axis("parroquia")
    tabla["total"] = tabla.sum(axis=1)
    tabla.loc["Total"] = tabla.sum()
    tabla.to_csv(salidas / "sitios_por_parroquia.csv", encoding="utf-8-sig")
    comp.to_csv(salidas / "sitios_compartidos.csv", index=False, encoding="utf-8-sig")
    (salidas / "filtro_parametros.json").write_text(json.dumps({
        "percentil_umbral": PERCENTIL_UMBRAL, "umbral_probabilidad": round(umbral, 5),
        "umbral_deficit_pct": UMBRAL_DEFICIT, "dist_min_torre_propia_m": DIST_MIN_M,
        "separacion_m": SEPARACION_M, "separacion_en": "toda la zona",
        "radio_parroquias_cercanas_m": RADIO_FRONTERA_M, "comparticion": "misma celda",
        "n_candidatas": n_cand, "n_recomendados": {op: len(r) for op, r in recs.items()},
        "n_sitios_fisicos": int(pd.concat([r.id_celda for r in recs.values()]).nunique()),
        "n_compartidos": int(len(comp))}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nUmbral p{PERCENTIL_UMBRAL}: {umbral:.3f}. Sitios por parroquia:\n{tabla.to_string()}")
    print(f"Celdas compartidas: {len(comp)}")
    return recs, n_cand


def puntos_recomendados(recs, extra_texto=lambda r: ""):
    """Puntos del mapa final: un grupo por operadora."""
    pts = []
    for op, rec in recs.items():
        for _, r in rec.iterrows():
            comp = f"<br>Sitio compartido con {r.compartido_con.title()}" if r.compartido_con else ""
            cerca = f"<br>Cubre también: {r.parroquias_cercanas}" if r.parroquias_cercanas else ""
            pts.append({"lat": r.lat, "lon": r.lon, "grupo": f"Sitio recomendado {op.capitalize()}",
                        "color": COLOR_REC[op], "r": 9,
                        "texto": f"<b>{op.capitalize()} · {r.parroquia} #{r.rango_parroquia}</b><br>"
                                 f"cerca de {r.barrio_cercano}{comp}{cerca}<br>"
                                 f"Probabilidad {r.prob_sitio:.3f} (percentil {r.percentil_zona:.0f})<br>"
                                 f"Déficit 4G de {op.capitalize()} {r.pct_deficit:.0f} % · a "
                                 f"{r.dist_radiobase_operadora_m:.0f} m de la torre de {op.capitalize()} más cercana<br>"
                                 f"Altitud {r.altitud_media_m:.0f} m · pendiente {r.pendiente_media_deg:.1f}° · "
                                 f"población a 2 km {r.poblacion_2km:.0f}" + extra_texto(r)})
    return pts


def panel_recomendados(recs):
    texto = ("<h3>Sitios recomendados por parroquia y operadora</h3><p>El mapa de probabilidad es el mismo "
             "para las tres; cambia el filtro. En cada parroquia y para cada operadora: celdas con déficit 4G "
             "de esa operadora (RSRP &lt; −120 dBm) en al menos la mitad de la celda, a más de 1 km de toda "
             "radiobase de esa operadora y en el 20 % más probable de la zona (percentil 80), separadas 1,5 km "
             "de los otros sitios de la operadora. Si dos operadoras caen en la misma celda, comparten el "
             "sitio.</p>")
    for op, rec in recs.items():
        texto += f"<h3>{op.capitalize()} ({len(rec)})</h3>" + "".join(
            f"<div class='kv'><span class='k'>{r.parroquia} #{r.rango_parroquia} ({r.barrio_cercano})"
            f"{' ⇄' if r.compartido_con else ''}</span><b>{r.prob_sitio:.2f}</b></div>"
            for _, r in rec.sort_values(["parroquia", "rango_parroquia"]).iterrows())
    return texto
