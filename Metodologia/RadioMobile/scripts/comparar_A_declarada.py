"""Validación del Escenario A: cobertura simulada en Radio Mobile frente a la declarada por Claro.

Simulada: escenario_A_actual/cobertura_A.txt, la grilla que exporta Radio Mobile en la
cobertura cartesiana combinada ("Grabar datos raster en un archivo (TXT)"). Cada punto trae
Rx(dB), la señal sobre el umbral del receptor (−140 dBm), así que RSRP = −140 + Rx.

Declarada: capa cobertura4g_claro de pipeline/00_preparacion/datos/cobertura4g_periurbanas.gpkg,
con tres anillos que no se superponen: alta (≥ −100 dBm), media (−120 a −100) y baja (−140 a −120).
Fuera de ellos no hay cobertura declarada.

Cada punto de la grilla se clasifica en los cuatro niveles (alta, media, baja, sin) según la
simulación y según lo declarado. Se compara en dos zonas:

    el_valle         la parroquia El Valle (Topografia Periurbana/limites_parroquias.gpkg)
    zona_servida     las celdas de Voronoi de S1394 y S2680 entre todos los sitios LTE de Claro,
                     es decir, el área donde esas torres son las más cercanas. Es la comparación
                     justa: lo declarado incluye todas las torres y bandas de Claro, la simulación
                     solo las dos torres de 700 MHz de El Valle.

Salidas en escenario_A_actual/validacion/:
    niveles_por_zona.csv     porcentaje de cada nivel: declarado, simulado sin calibrar y calibrado
    matriz_<zona>_<etapa>.csv  matriz de confusión (filas declarado, columnas simulado), en %
    resumen.csv              coincidencia exacta, coincidencia de cobertura (≥ −140), kappa,
                             correlación de Spearman entre la RSRP simulada y el nivel declarado,
                             y la RSRP mediana simulada dentro de cada nivel declarado
    desplazamiento.csv       coincidencia y kappa si a toda la RSRP simulada se le restan 0…50 dB

Calibración: Radio Mobile (Longley-Rice) no incluye pérdidas por edificios ni vegetación, así
que se busca una pérdida fija que se resta a toda la RSRP simulada. Se elige la que da el mayor
kappa de nivel en la zona servida y se guarda en escenario_A_actual/calibracion.csv, para
aplicar la misma a los Escenarios B. La parroquia El Valle queda como control.
    puntos_A.gpkg            la grilla con RSRP y los dos niveles, para revisar en QGIS

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\RadioMobile\\scripts\\comparar_A_declarada.py
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint, box

RADIOMOBILE = Path(__file__).resolve().parents[1]
METODOLOGIA = RADIOMOBILE.parent
DATOS = METODOLOGIA / "pipeline" / "00_preparacion" / "datos"
COBERTURA = RADIOMOBILE / "escenario_A_actual" / "cobertura_A.txt"
SALIDA = RADIOMOBILE / "escenario_A_actual" / "validacion"
UTM = "EPSG:32717"
UMBRAL_RX_DBM = -140.0
SITIOS_A = ["S1394", "S2680"]
NIVELES = ["alta", "media", "baja", "sin"]
ORDEN = {n: k for k, n in enumerate(reversed(NIVELES))}  # sin 0 … alta 3
CALIBRACION = RADIOMOBILE / "escenario_A_actual" / "calibracion.csv"


def leer_cobertura(ruta):
    """Grilla de Radio Mobile como GeoDataFrame con la RSRP en dBm."""
    lineas = ruta.read_text(encoding="latin-1").splitlines()
    ini = next(i for i, l in enumerate(lineas) if l.startswith("Latitud"))
    filas = [l.split("\t") for l in lineas[ini + 1:] if l.strip()]
    d = pd.DataFrame({"lat": [float(f[0]) for f in filas], "lon": [float(f[1]) for f in filas],
                      "rsrp_dbm": [UMBRAL_RX_DBM + float(f[2]) for f in filas]})
    return gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.lon, d.lat), crs="EPSG:4326").to_crs(UTM)


def nivel_simulado(rsrp):
    return np.select([rsrp >= -100, rsrp >= -120, rsrp >= -140], NIVELES[:3], "sin")


def zona_servida(extension):
    rb = pd.read_csv(DATOS / "radiobases_lte_periurbanas.csv")
    claro = rb[rb.operadora == "claro"].drop_duplicates(["x", "y"])
    celdas = gpd.GeoDataFrame(geometry=list(voronoi_polygons(MultiPoint(list(zip(claro.x, claro.y)))).geoms), crs=UTM)
    sitios = gpd.GeoDataFrame(claro[["codigo"]], geometry=gpd.points_from_xy(claro.x, claro.y), crs=UTM)
    celdas = celdas.sjoin(sitios, predicate="contains")
    return celdas[celdas.codigo.isin(SITIOS_A)].union_all().intersection(extension)


def kappa(m):
    """Kappa de Cohen a partir de una matriz de conteos."""
    n = m.values.sum()
    po = np.trace(m.values) / n
    pe = (m.sum(axis=1).values * m.sum(axis=0).values).sum() / n ** 2
    return (po - pe) / (1 - pe)


def metricas(z, delta):
    """Niveles simulados (%), coincidencias y kappa, y matriz de conteos, con una pérdida extra."""
    s = nivel_simulado(z.rsrp_dbm.values - delta)
    m = pd.crosstab(pd.Categorical(z.declarado, NIVELES), pd.Categorical(s, NIVELES),
                    rownames=["declarado"], colnames=["simulado"], dropna=False)
    pct = pd.Series(s).value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100
    dec = z.declarado.values
    r = {"coincidencia_nivel_pct": round(100 * (s == dec).mean(), 1),
         "coincidencia_cobertura_pct": round(100 * ((s != "sin") == (dec != "sin")).mean(), 1),
         "kappa_nivel": round(kappa(m), 3)}
    return pct, r, m


def main():
    SALIDA.mkdir(exist_ok=True)
    p = leer_cobertura(COBERTURA)
    p["simulado"] = nivel_simulado(p.rsrp_dbm.values)
    declarada = gpd.read_file(DATOS / "cobertura4g_periurbanas.gpkg", layer="cobertura4g_claro").to_crs(UTM)
    p = p.sjoin(declarada[["nivel", "geometry"]], how="left", predicate="within").drop(columns="index_right")
    p["declarado"] = p.nivel.fillna("sin")
    p = p.drop(columns="nivel")
    p = p[~p.index.duplicated()]

    paso = np.sqrt(box(*p.total_bounds).area / len(p))
    extension = box(*p.total_bounds).buffer(paso / 2, join_style="mitre")
    valle = gpd.read_file(METODOLOGIA / "Topografia Periurbana" / "limites_parroquias.gpkg").to_crs(UTM)
    zonas = {"el_valle": valle[valle.parroquia == "El Valle"].union_all(),
             "zona_servida": zona_servida(extension)}
    for nombre, geom in zonas.items():
        p[nombre] = p.within(geom)

    # Pérdida fija: se prueba de 0 a 50 dB y se elige la que da el mayor kappa en la zona servida.
    desplazamiento = pd.DataFrame([{"zona": nombre, "perdida_extra_db": delta,
                                    **metricas(p[p[nombre]], delta)[1]}
                                   for nombre in zonas for delta in range(0, 51)])
    servida = desplazamiento[desplazamiento.zona == "zona_servida"]
    perdida = int(servida.loc[servida.kappa_nivel.idxmax(), "perdida_extra_db"])
    pd.DataFrame([{"perdida_extra_db": perdida, "criterio": "máximo kappa de nivel en la zona servida",
                   "uso": "RSRP calibrada = RSRP de Radio Mobile − perdida_extra_db (A y todos los B)"}]
                 ).to_csv(CALIBRACION, index=False, encoding="utf-8")
    p["rsrp_cal_dbm"] = p.rsrp_dbm - perdida
    p["simulado_cal"] = nivel_simulado(p.rsrp_cal_dbm.values)

    niveles, resumen = [], []
    for etapa, delta in (("sin_calibrar", 0), ("calibrado", perdida)):
        for nombre in zonas:
            z = p[p[nombre]]
            pct_dec = z.declarado.value_counts(normalize=True).reindex(NIVELES, fill_value=0) * 100
            pct_sim, r, m = metricas(z, delta)
            niveles.append({"zona": nombre, "fuente": "declarado", **pct_dec.round(1).to_dict()})
            niveles.append({"zona": nombre, "fuente": f"simulado_{etapa}", **pct_sim.round(1).to_dict()})
            resumen.append({"etapa": etapa, "perdida_extra_db": delta, "zona": nombre, "puntos": len(z),
                            "area_km2": round(len(z) * paso ** 2 / 1e6, 1), **r,
                            "spearman": round(spearmanr(z.rsrp_dbm, z.declarado.map(ORDEN)).statistic, 3),
                            "rsrp_mediana_dbm": round(z.rsrp_dbm.median() - delta, 1),
                            **{f"rsrp_mediana_en_{n}_dbm": round(z.rsrp_dbm[z.declarado == n].median() - delta, 1)
                               for n in NIVELES}})
            (100 * m / m.values.sum()).round(1).to_csv(SALIDA / f"matriz_{nombre}_{etapa}.csv", encoding="utf-8")
    niveles = pd.DataFrame(niveles).drop_duplicates()
    niveles["cubierto"] = (100 - niveles["sin"]).round(1)
    resumen = pd.DataFrame(resumen)
    niveles.to_csv(SALIDA / "niveles_por_zona.csv", index=False, encoding="utf-8")
    resumen.to_csv(SALIDA / "resumen.csv", index=False, encoding="utf-8")
    desplazamiento.to_csv(SALIDA / "desplazamiento.csv", index=False, encoding="utf-8")
    p.to_file(SALIDA / "puntos_A.gpkg", layer="puntos", driver="GPKG")

    print(f"Grilla: {len(p)} puntos cada {paso:.0f} m")
    print(f"Pérdida fija calibrada: {perdida} dB → {CALIBRACION.relative_to(RADIOMOBILE)}\n")
    print(niveles.to_string(index=False), "\n")
    print(resumen.set_index(["etapa", "zona"]).T.to_string(), "\n")
    print(desplazamiento[desplazamiento.perdida_extra_db % 5 == 0]
          .pivot(index="perdida_extra_db", columns="zona").to_string())
    for nombre in zonas:
        print(f"\nMatriz {nombre}, calibrado (% de puntos; filas declarado, columnas simulado)")
        print(pd.read_csv(SALIDA / f"matriz_{nombre}_calibrado.csv", index_col=0).to_string())

if __name__ == "__main__":
    main()
