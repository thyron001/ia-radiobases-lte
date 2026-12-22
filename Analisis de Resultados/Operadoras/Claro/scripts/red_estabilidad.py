"""Curva de estabilidad con la red LTE completa de Claro.

Igual que estabilidad_claro.py, pero con la red completa: a la pérdida de cada sitio se le suma un error aleatorio que
varía suavemente en el espacio (longitud de correlación de 1 km, desviación de 2 a 16 dB, 30 repeticiones por
nivel). Un sitio lleva el mismo error en A y en B; cada sitio recomendado lleva el suyo. Con cada mapa se calibra
la pérdida en El Valle, se miden las cinco métricas con validación cruzada (bloques de 1 km) y se calcula la
Comparación B en El Valle.

También se calcula el orden de las sesiones para cada pérdida fija de 0 a 100 dB.

Salidas en resultados/red_completa/estabilidad/: mapas.csv, tramos.csv, orden_por_perdida.csv

Uso (desde la raíz del repositorio, después de red_comparar.py y estabilidad_claro.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Operadoras\\Claro\\scripts\\red_estabilidad.py"
"""
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter

import comun_claro as C
from estabilidad_claro import evaluar, orden_referencia
from red_comparar import SIM, base, red

SALIDA = C.RES_C / "estabilidad"
ERRORES_DB = [2, 4, 6, 8, 10, 12, 16]
REPETICIONES = 30
CORRELACION_M = 1000
BLOQUE_M = 1000
SEMILLA = 2026
TRAMOS = [-1, 0.1, 0.2, 0.3, 0.4, 1]


class Sitios:
    def __init__(self, p):
        g = C.grilla()
        orden = pd.Series(np.arange(len(g)), index=pd.MultiIndex.from_arrays([g.lat.round(5), g.lon.round(5)]))
        orden = orden[~orden.index.duplicated()].reindex(
            pd.MultiIndex.from_arrays([p.lat.round(5), p.lon.round(5)])).values
        self.datos = {}
        for e in C.ESCENARIOS:
            z = np.load(SIM / f"sitios_{e}.npz", allow_pickle=True)
            self.datos[e] = (z["rsrp"][:, orden].astype(float), list(z["sitio"]))

    def nombres(self):
        return sorted({s for _, ss in self.datos.values() for s in ss})

    def mapa(self, e, error=None):
        m, sitios = self.datos[e]
        if error is not None:
            m = m - np.array([error[s] for s in sitios])
        v = m.max(axis=0)
        return np.where(np.isfinite(v), v, np.nan)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    p, paso = base()
    km2 = paso ** 2 / 1e6
    dec = C.codigo_declarado(p)
    valle = np.flatnonzero(p.el_valle.values)
    g = C.grupos(C.bloques(p.iloc[valle], BLOQUE_M))
    ok = p.el_valle.values
    x, y = p.geometry.x.values, p.geometry.y.values
    filas, cols = np.rint((y - y.min()) / paso).astype(int), np.rint((x - x.min()) / paso).astype(int)
    forma = (filas.max() + 1, cols.max() + 1)
    ref = orden_referencia()

    s = Sitios(p)
    R0 = {e: s.mapa(e) for e in C.ESCENARIOS}
    assert np.allclose(np.nan_to_num(R0["A"], nan=-999), np.nan_to_num(red("A", p), nan=-999), atol=0.01)
    mapas = [{"mapa": "red_completa", "origen": "Red completa", "error_db": 0, "repeticion": 0,
              **evaluar(dec, km2, valle, g, ok, R0)}]
    for nombre, h in (("itm", "itm"), ("rm", "rm")):
        R = {e: C.rsrp(h, e, p) for e in C.ESCENARIOS}
        mapas.append({"mapa": nombre, "origen": "850 MHz, 3 sitios", "error_db": 0, "repeticion": 0,
                      **evaluar(dec, km2, valle, g, ok, R)})
    rng = np.random.default_rng(SEMILLA)
    sc = CORRELACION_M / (2 * paso)
    for sigma in ERRORES_DB:
        for k in range(REPETICIONES):
            error = {}
            for n in s.nombres():
                c = gaussian_filter(rng.standard_normal(forma), sc, mode="reflect")
                error[n] = sigma * (c / c.std())[filas, cols]
            R = {e: s.mapa(e, error) for e in C.ESCENARIOS}
            mapas.append({"mapa": f"red_completa_error{sigma}_{k}", "origen": "Red completa con error",
                          "error_db": sigma, "repeticion": k, **evaluar(dec, km2, valle, g, ok, R)})
        print(f"error {sigma} dB: listo", flush=True)
    mapas = pd.DataFrame(mapas)
    mapas["orden_referencia"] = mapas.orden == ref
    mapas["primera_igual"] = mapas.orden.str.startswith(ref.split(" > ")[0])
    mapas["ultima_igual"] = mapas.orden.str.endswith(ref.split(" > ")[-1])
    mapas.round(4).to_csv(SALIDA / "mapas.csv", index=False, encoding="utf-8")

    m = mapas[mapas.mapa.str.startswith("red_completa")].copy()
    m["tramo"] = pd.cut(m.kappa_nivel_cv, TRAMOS)
    tramos = []
    for t, gr in m.groupby("tramo", observed=True):
        f = {"tramo_kappa": str(t), "mapas": len(gr), "kappa_medio": gr.kappa_nivel_cv.mean(),
             "pct_orden_referencia": 100 * gr.orden_referencia.mean(),
             "pct_primera_igual": 100 * gr.primera_igual.mean(), "pct_ultima_igual": 100 * gr.ultima_igual.mean()}
        for se in C.SESIONES:
            v = gr[f"sube_{se}_km2"]
            f.update({f"sube_{se}_media_km2": v.mean(), f"sube_{se}_desv_km2": v.std(ddof=0)})
        tramos.append(f)
    tramos = pd.DataFrame(tramos).round(3)
    tramos["orden_referencia"] = ref
    tramos.to_csv(SALIDA / "tramos.csv", index=False, encoding="utf-8")

    orden = []
    for d in C.PERDIDAS:
        a = C.codigo(R0["A"][ok] - d)
        v = {se: round((C.codigo(R0[se][ok] - d) > a).sum() * km2, 2) for se in C.SESIONES}
        orden.append({"perdida_db": int(d), **{f"sube_{se}_km2": v[se] for se in C.SESIONES},
                      "orden": " > ".join(sorted(C.SESIONES, key=lambda se: -v[se]))})
    orden = pd.DataFrame(orden)
    orden.to_csv(SALIDA / "orden_por_perdida.csv", index=False, encoding="utf-8")

    print(mapas[mapas.error_db == 0][["mapa", "perdida_db", "kappa_nivel_cv", "sube_S2_km2", "sube_S3_km2",
                                      "sube_S4_km2", "orden"]].round(3).to_string(index=False), "\n")
    print(tramos.to_string(index=False), "\n")
    print(orden.groupby("orden").perdida_db.agg(["count", "min", "max"]).to_string())


if __name__ == "__main__":
    main()
