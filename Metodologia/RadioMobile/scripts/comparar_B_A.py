"""Comparación de cada Escenario B (A + sitios recomendados) con el Escenario A.

Lee la grilla que exporta Radio Mobile en la cobertura cartesiana combinada de A
(escenario_A_actual/cobertura_A.txt) y de cada B (RM_sesion*/escenario_B/cobertura_B*.txt, p. ej. cobertura_B_sesion2.txt).
Ambas tienen que venir del mismo mapa y del mismo "Tamaño del dibujo", para que los puntos
coincidan uno a uno.

A las dos se les resta la misma pérdida fija calibrada en el Escenario A
(escenario_A_actual/calibracion.csv) y se clasifican en alta (≥ −100 dBm), media (−120 a −100),
baja (−140 a −120) y sin cobertura (< −140), como los mapas declarados. Se compara dentro de la
parroquia El Valle.

Salidas:
    RM_sesion*/escenario_B/comparacion/niveles.csv     % y km² de cada nivel en A y en B
    RM_sesion*/escenario_B/comparacion/transicion.csv  matriz A → B (% de El Valle)
    RM_sesion*/escenario_B/comparacion/puntos_B.gpkg   la grilla con RSRP y niveles de A y B
    comparacion_B_vs_A.csv                             resumen de las tres sesiones

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\RadioMobile\\scripts\\comparar_B_A.py
"""
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import box

from comparar_A_declarada import (CALIBRACION, COBERTURA, METODOLOGIA, NIVELES, RADIOMOBILE, UTM,
                                  leer_cobertura, nivel_simulado)

SESIONES = ["RM_sesion2_modelo_final_S16", "RM_sesion3_fuera_de_bloque", "RM_sesion4_sin_distancias"]
RESUMEN = RADIOMOBILE / "comparacion_B_vs_A.csv"
ORDEN = {n: k for k, n in enumerate(reversed(NIVELES))}  # sin 0 … alta 3


def main():
    perdida = float(pd.read_csv(CALIBRACION).perdida_extra_db.iloc[0])
    valle = gpd.read_file(METODOLOGIA / "Topografia Periurbana" / "limites_parroquias.gpkg").to_crs(UTM)
    valle = valle[valle.parroquia == "El Valle"].union_all()

    a = leer_cobertura(COBERTURA)
    paso = np.sqrt(box(*a.total_bounds).area / len(a))
    km2 = paso ** 2 / 1e6
    dentro = a.within(valle).values
    print(f"Pérdida calibrada: {perdida:g} dB; grilla cada {paso:.0f} m; El Valle: {dentro.sum()} puntos\n")

    resumen = []
    for carpeta in SESIONES:
        rutas = sorted((RADIOMOBILE / carpeta / "escenario_B").glob("cobertura_B*.txt"))
        if len(rutas) != 1:
            print(f"{carpeta}: se esperaba un cobertura_B*.txt en escenario_B y hay {len(rutas)}")
            continue
        ruta = rutas[0]
        # Se empareja por coordenadas: Radio Mobile a veces omite algún punto de la grilla.
        b = leer_cobertura(ruta).set_index(["lat", "lon"]).rsrp_dbm
        rsrp_b = b.reindex(pd.MultiIndex.from_arrays([a.lat, a.lon])).values
        faltan = np.isnan(rsrp_b)
        assert faltan.mean() < 0.001 and len(b) <= len(a), \
            f"{carpeta}: la grilla de B no coincide con la de A (mismo mapa y mismo tamaño del dibujo)"
        if faltan.any():
            print(f"{carpeta}: Radio Mobile no escribió {faltan.sum()} punto(s) de la grilla "
                  f"({faltan[dentro].sum()} en El Valle); se dejan fuera")

        p = gpd.GeoDataFrame({"rsrp_a_dbm": a.rsrp_dbm.values - perdida, "rsrp_b_dbm": rsrp_b - perdida},
                             geometry=a.geometry.values, crs=UTM)[dentro & ~faltan]
        p["nivel_a"] = nivel_simulado(p.rsrp_a_dbm.values)
        p["nivel_b"] = nivel_simulado(p.rsrp_b_dbm.values)
        p["mejora_db"] = p.rsrp_b_dbm - p.rsrp_a_dbm
        sube = p.nivel_b.map(ORDEN) > p.nivel_a.map(ORDEN)

        salida = ruta.parent / "comparacion"
        salida.mkdir(exist_ok=True)
        filas = []
        for esc, col in (("A", "nivel_a"), ("B", "nivel_b")):
            n = p[col].value_counts().reindex(NIVELES, fill_value=0)
            filas += [{"escenario": esc, "nivel": k, "pct": round(100 * v / len(p), 1),
                       "km2": round(v * km2, 2)} for k, v in n.items()]
        pd.DataFrame(filas).to_csv(salida / "niveles.csv", index=False, encoding="utf-8")
        m = pd.crosstab(pd.Categorical(p.nivel_a, NIVELES), pd.Categorical(p.nivel_b, NIVELES),
                        rownames=["A"], colnames=["B"], dropna=False)
        (100 * m / len(p)).round(1).to_csv(salida / "transicion.csv", encoding="utf-8")
        p.to_file(salida / "puntos_B.gpkg", layer="puntos", driver="GPKG")

        u = pd.read_csv(ruta.parent / "unidades_B.csv")
        nuevos = u[u.origen != "claro"].sitio.unique()
        cub_a, cub_b = p.nivel_a != "sin", p.nivel_b != "sin"
        alta_a, alta_b = p.nivel_a == "alta", p.nivel_b == "alta"
        fila = {"sesion": carpeta, "sitios_nuevos": len(nuevos), "sitios": " ".join(nuevos),
                "cubierto_A_pct": round(100 * cub_a.mean(), 1), "cubierto_B_pct": round(100 * cub_b.mean(), 1),
                "cubierto_gana_km2": round((cub_b & ~cub_a).sum() * km2, 2),
                "alta_A_pct": round(100 * alta_a.mean(), 1), "alta_B_pct": round(100 * alta_b.mean(), 1),
                "media_o_mejor_A_pct": round(100 * p.nivel_a.isin(["alta", "media"]).mean(), 1),
                "media_o_mejor_B_pct": round(100 * p.nivel_b.isin(["alta", "media"]).mean(), 1),
                "sube_de_nivel_pct": round(100 * sube.mean(), 1),
                "sube_de_nivel_km2": round(sube.sum() * km2, 2),
                "rsrp_mediana_A_dbm": round(p.rsrp_a_dbm.median(), 1),
                "rsrp_mediana_B_dbm": round(p.rsrp_b_dbm.median(), 1),
                "mejora_mediana_db": round(p.mejora_db.median(), 1)}
        fila["sube_de_nivel_km2_por_sitio"] = round(fila["sube_de_nivel_km2"] / len(nuevos), 2)
        resumen.append(fila)
        print(f"{carpeta}: A → B (% de El Valle; filas A, columnas B)")
        print(pd.read_csv(salida / "transicion.csv", index_col=0).to_string(), "\n")

    if resumen:
        resumen = pd.DataFrame(resumen)
        resumen.to_csv(RESUMEN, index=False, encoding="utf-8")
        print(resumen.set_index("sesion").T.to_string())


if __name__ == "__main__":
    main()
