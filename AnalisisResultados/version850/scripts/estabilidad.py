"""Curva de estabilidad: ¿cambian el orden de las sesiones y la mejora a medida que el mapa del Escenario A se
parece más a lo declarado?

Se arma un conjunto de mapas de calidad distinta y, con cada uno, se repite todo el análisis:
  - Radio Mobile, tal como está;
  - las siete configuraciones de la herramienta en Python (CONFIG_ITM en comun.py);
  - mapas degradados a propósito a partir de dos de ellas (la elegida y la ajustada a Radio Mobile): a la
    pérdida de cada sitio se le suma un error aleatorio que varía suavemente en el espacio (campo gaussiano
    con longitud de correlación de 1 km) con desviación de 2 a 16 dB, 30 repeticiones por nivel. Un sitio
    que está en A y en B lleva el mismo error en los dos, y cada sitio nuevo lleva el suyo: se imita un
    modelo peor, sin inventar mejoras que no existen.

Con cada mapa: se calibra la pérdida fija en El Valle (regla de la Comparación A), se miden las cinco métricas
de parecido con lo declarado (validación cruzada espacial en El Valle, bloques de 1 km) y se calcula la
Comparación B en El Valle (cada B frente a su propio A).

El orden de referencia de las sesiones es el que dan Radio Mobile y Python en la Comparación B (área que sube
de nivel).

También se calcula el orden de las sesiones para cada pérdida fija de 0 a 100 dB con las dos herramientas, para
ver que el orden no depende de la calibración.

Salidas en resultados/estabilidad/:
    mapas.csv              cada mapa: origen, error agregado, pérdida, métricas frente a lo declarado,
                           resultados de B por sesión y orden de las sesiones
    tramos.csv             resultados de B agrupados por tramo de kappa: media, dispersión y % de mapas
                           con el orden de referencia
    orden_por_perdida.csv  área que sube por sesión y orden, para cada herramienta y pérdida 0–100 dB

Uso (desde la raíz del repositorio, después de comparacion_B.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\scripts\\estabilidad.py
"""
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter

from comun import (CONFIG_ITM, ESCENARIOS, PERDIDAS, RES_B, RES_E, SESIONES, bloques, calibrar, codigo,
                   codigo_declarado, config_elegida, grilla_base, grupos, metricas, perdida_cv, rsrp,
                   ruta_matriz_itm)

ERRORES_DB = [2, 4, 6, 8, 10, 12, 16]
REPETICIONES = 30
CORRELACION_M = 1000
BLOQUE_M = 1000
SEMILLA = 2026
TRAMOS = [-1, 0.1, 0.2, 0.3, 0.4, 1]


def orden_referencia():
    rk = pd.read_csv(RES_B / "ranking.csv")
    o = rk[rk.metrica == "sube_de_nivel_km2"].set_index("herramienta").orden
    if o["rm"] != o["itm"]:
        print(f"Aviso: Radio Mobile ({o['rm']}) y Python ({o['itm']}) no dan el mismo orden; se usa el de Python")
    return o["itm"]


def posicion(p, paso):
    """Fila y columna de cada punto en la grilla regular (para los campos de error)."""
    x, y = p.geometry.x.values, p.geometry.y.values
    return np.rint((y - y.min()) / paso).astype(int), np.rint((x - x.min()) / paso).astype(int)


class Sectores:
    """RSRP de cada sector de una configuración de ITM, para rearmar el mapa con error por sitio."""

    def __init__(self, config, filas):
        self.datos = {}
        for e in ESCENARIOS:
            z = np.load(ruta_matriz_itm(e, config), allow_pickle=True)
            sitios = [f"{la:.5f},{lo:.5f}" for la, lo in zip(z["lat"], z["lon"])]
            self.datos[e] = (z["rsrp"][:, filas].astype(float), sitios)

    def sitios(self):
        return sorted({s for _, ss in self.datos.values() for s in ss})

    def mapa(self, e, error=None):
        m, sitios = self.datos[e]
        if error is not None:
            m = m - np.array([error[s] for s in sitios])
        v = m.max(axis=0)
        return np.where(np.isfinite(v), v, np.nan)


def campo(forma, filas, cols, sigma_db, rng, paso):
    """Error espacialmente correlacionado (dB) en los puntos de la grilla."""
    s = CORRELACION_M / (2 * paso)
    c = gaussian_filter(rng.standard_normal(forma), s, mode="reflect")
    return sigma_db * (c / c.std())[filas, cols]


def evaluar(dec, km2, valle, g, ok, R):
    """Calibración, parecido con lo declarado y Comparación B para un juego de mapas A, S2, S3, S4, S5."""
    d, _ = calibrar(dec[valle], R["A"][valle])
    cv = perdida_cv(dec, R["A"], valle, g)
    fila = {"perdida_db": d, **{f"{k}_cv": v for k, v in metricas(dec[valle], R["A"][valle], cv[valle]).items()},
            **{f"{k}_el_valle": v for k, v in metricas(dec[valle], R["A"][valle], d).items()}}
    a = codigo(R["A"][ok] - d)
    for s in SESIONES:
        b = codigo(R[s][ok] - d)
        fila[f"sube_{s}_km2"] = (b > a).sum() * km2
        fila[f"cubierto_B_{s}_pct"] = 100 * (b > 0).mean()
        fila[f"media_o_mejor_B_{s}_pct"] = 100 * (b >= 2).mean()
        fila[f"mejora_media_{s}_db"] = float(np.mean(R[s][ok] - R["A"][ok]))
    fila["orden"] = " > ".join(sorted(SESIONES, key=lambda s: -fila[f"sube_{s}_km2"]))
    return fila


def main():
    RES_E.mkdir(parents=True, exist_ok=True)
    p, paso = grilla_base()
    km2 = paso ** 2 / 1e6
    rm = {e: rsrp("rm", e, p) for e in ESCENARIOS}
    # Mismos puntos en todos los mapas: sin los que Radio Mobile no escribió en algún escenario.
    completo = ~np.any([np.isnan(rm[e]) for e in ESCENARIOS], axis=0)
    p, rm = p[completo].copy(), {e: v[completo] for e, v in rm.items()}
    filas_np = np.flatnonzero(completo)
    dec = codigo_declarado(p)
    valle = np.flatnonzero(p.el_valle.values)
    g = grupos(bloques(p.iloc[valle], BLOQUE_M))
    ok = p.el_valle.values
    filas, cols = posicion(p, paso)
    forma = (filas.max() + 1, cols.max() + 1)
    elegida = config_elegida()
    ref = orden_referencia()

    mapas = [{"mapa": "rm", "origen": "Radio Mobile", "error_db": 0, "repeticion": 0,
              **evaluar(dec, km2, valle, g, ok, rm)}]
    sect = {}
    for c, info in CONFIG_ITM.items():
        sect[c] = Sectores(c, filas_np)
        R = {e: sect[c].mapa(e) for e in ESCENARIOS}
        assert np.allclose(np.nan_to_num(R["A"], nan=-999), np.nan_to_num(rsrp("itm", "A", p, c), nan=-999),
                           atol=0.01), c
        mapas.append({"mapa": f"itm_{c}", "origen": f"Python: {info['nombre']}", "error_db": 0, "repeticion": 0,
                      **evaluar(dec, km2, valle, g, ok, R)})
        print(f"{c}: listo", flush=True)

    rng = np.random.default_rng(SEMILLA)
    for c in dict.fromkeys([elegida, "ajustada"]):
        for sigma in ERRORES_DB:
            for k in range(REPETICIONES):
                error = {s: campo(forma, filas, cols, sigma, rng, paso) for s in sect[c].sitios()}
                R = {e: sect[c].mapa(e, error) for e in ESCENARIOS}
                mapas.append({"mapa": f"itm_{c}_error{sigma}_{k}", "origen": f"Python {c} con error",
                              "error_db": sigma, "repeticion": k, **evaluar(dec, km2, valle, g, ok, R)})
            print(f"{c}, error {sigma} dB: listo", flush=True)
    mapas = pd.DataFrame(mapas)
    mapas["orden_referencia"] = mapas.orden == ref
    ultima = ref.split(" > ")[-1]
    primera = ref.split(" > ")[0]
    mapas["ultima_igual"] = mapas.orden.str.endswith(ultima)
    mapas["primera_igual"] = mapas.orden.str.startswith(primera)
    mapas.round(4).to_csv(RES_E / "mapas.csv", index=False, encoding="utf-8")

    # Resultados de B por tramo de kappa (validación cruzada).
    mapas["tramo"] = pd.cut(mapas.kappa_nivel_cv, TRAMOS)
    tramos = []
    for t, gr in mapas.groupby("tramo", observed=True):
        fila = {"tramo_kappa": str(t), "mapas": len(gr), "kappa_medio": gr.kappa_nivel_cv.mean(),
                "pct_orden_referencia": 100 * gr.orden_referencia.mean(),
                "pct_primera_igual": 100 * gr.primera_igual.mean(), "pct_ultima_igual": 100 * gr.ultima_igual.mean()}
        for s in SESIONES:
            v = gr[f"sube_{s}_km2"]
            fila.update({f"sube_{s}_media_km2": v.mean(), f"sube_{s}_desv_km2": v.std(ddof=0),
                         f"sube_{s}_min_km2": v.min(), f"sube_{s}_max_km2": v.max()})
        tramos.append(fila)
    tramos = pd.DataFrame(tramos).round(3)
    tramos["orden_referencia"] = ref
    tramos.to_csv(RES_E / "tramos.csv", index=False, encoding="utf-8")

    # Orden de las sesiones para cada pérdida fija, con las dos herramientas.
    orden = []
    itm = {e: rsrp("itm", e, p) for e in ESCENARIOS}
    for h, R in (("rm", rm), ("itm", itm)):
        for d in PERDIDAS:
            a = codigo(R["A"][ok] - d)
            v = {s: round((codigo(R[s][ok] - d) > a).sum() * km2, 2) for s in SESIONES}
            orden.append({"herramienta": h, "perdida_db": int(d), **{f"sube_{s}_km2": v[s] for s in SESIONES},
                          "orden": " > ".join(sorted(SESIONES, key=lambda s: -v[s]))})
    orden = pd.DataFrame(orden)
    orden.to_csv(RES_E / "orden_por_perdida.csv", index=False, encoding="utf-8")

    print()
    cols_ver = ["mapa", "perdida_db", "kappa_nivel_cv", "kappa_ponderado_cv", "spearman_cv",
                "sube_S2_km2", "sube_S3_km2", "sube_S4_km2", "orden"]
    print(mapas[mapas.error_db == 0][cols_ver].round(3).to_string(index=False), "\n")
    print(tramos.to_string(index=False), "\n")
    print(mapas.groupby(["origen", "error_db"]).agg(kappa=("kappa_nivel_cv", "mean"),
                                                   orden_ok=("orden_referencia", "mean")).round(3).to_string(), "\n")
    print(orden.groupby(["herramienta", "orden"]).perdida_db.agg(["count", "min", "max"]).to_string())
    print(f"\nOrden de referencia: {ref} | Python elegida: {elegida}")


if __name__ == "__main__":
    main()
