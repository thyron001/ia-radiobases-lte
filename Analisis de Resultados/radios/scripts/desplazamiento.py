"""Prueba de desplazamiento: cuánto se puede mover un sitio recomendado sin que cambie su cobertura simulada.

Se toman los cinco sitios que la Sesión 3 recomienda para Claro en El Valle y se mueve cada uno en 12 direcciones
(cada 30°, que incluyen los azimuts de sus sectores: 0, 120 y 240°) y a 10 distancias (30 a 1000 m). En cada punto
nuevo se vuelve a simular el sitio con la herramienta ITM, con la configuración del análisis de Claro (la elegida,
sin diagrama vertical) y su pérdida fija calibrada (46 dB). La antena queda siempre a 25 m sobre el suelo; la cota
del suelo se toma del relieve en el punto nuevo. Lo único que cambia es la posición.

Por qué empieza en 30 m y por qué están 50 y 71 m:
    30 m       resolución del relieve (Copernicus GLO-30). Por debajo, el modelo apenas ve la diferencia.
    50 y 71 m  distancia del centro de la celda de 100 m del modelo de sitios a su borde y a su esquina. La
               recomendación es la celda entera, no su centro.

Cada sitio movido se compara con el sitio en su punto original de dos formas:

1. Huella del sitio, simulado solo (sus tres sectores), en toda la grilla. La zona de comparación son los puntos con
   cobertura (desde −140 dBm, ya calibrada) en el original o en el movido; fuera de ella los dos dan «sin».
       coincidencia_nivel_pct   puntos de la zona con el mismo nivel (alta, media, baja, sin)       ← criterio
       iou_cobertura, iou_medio intersección / unión de las áreas desde −140 y desde −120 dBm
       cambio_area_cobertura_pct, cambio_area_medio_pct   cambio relativo de esas áreas
       dif_abs_media_db         promedio de |RSRP movido − RSRP original| en la zona
       kappa_nivel              solo como referencia: la huella es casi toda de nivel bajo y el kappa sale bajo
                                aunque la coincidencia sea alta (paradoja del kappa), así que no se usa de criterio
2. Aporte del sitio a la red de la Sesión 3 (red actual + los cinco sitios), en El Valle. El aporte son los puntos
   donde el nivel con el sitio es mejor que sin él; así no se diluye en lo que cubren los otros sitios.
       iou_aporte               intersección / unión del aporte original y el movido                ← criterio
       cambio_aporte_pct        cambio relativo del área del aporte
       cambio_sube_pct          cambio relativo del área de la parroquia que sube de nivel frente a la red actual
                                (el indicador de la Comparación B)

Umbrales: mover el sitio «no altera» su cobertura si la cambia menos que pasar de Radio Mobile a Python, que simulan
el mismo modelo (ITM) con la misma red en Claro:
    coincidencia de nivel   87.1 %  (Operadoras/Claro/resultados/comparacion_A/acuerdo_herramientas.csv, El Valle,
                                     calibrado)
    aporte                  0.705   (comparacion_B/acuerdo_mejora.csv, intersección / unión de la zona que sube en
                                     la Sesión 3)
El radio admisible es la mayor distancia que cumple el umbral junto con todas las menores, con la mediana de las 12
direcciones y con la peor.

Descriptores del terreno de cada sitio: 12 columnas del dataset de 100 m (Metodologia/Dataset), 7 de las 21 variables
del modelo final y 5 descartadas, con su percentil entre todos los sitios recomendados por las sesiones 2 a 5 para
las tres operadoras en las 11 parroquias. Sirven para saber a qué terrenos se puede extender el resultado.

Salidas en radios/resultados/:
    desplazamientos.csv   una fila por sitio, distancia y dirección: punto, cota, si sigue en la celda y métricas
    resumen_radios.csv    por sitio y distancia: mediana, mínimo y máximo de las métricas en las 12 direcciones
    radio_admisible.csv   por sitio: radio admisible con cada criterio
    descriptores.csv      las 12 columnas de terreno de cada sitio y su percentil
    comprobacion.csv      diferencia con la simulación de la Sesión 3 en el punto original (debe ser 0)
    rsrp.npz              RSRP calibrada del sitio solo en cada posición (para las figuras y para --sin-simular)
    parametros.json       configuración y umbrales

Uso (desde Analisis de Resultados; con --sin-simular recalcula las métricas desde rsrp.npz):
    ..\\Metodologia\\pipeline\\.venv\\Scripts\\python.exe radios\\scripts\\desplazamiento.py [--sin-simular]
"""
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pyproj import Transformer  # noqa: E402

RADIOS = Path(__file__).resolve().parents[1]
ANALISIS = RADIOS.parent
sys.path += [str(ANALISIS / "Operadoras" / "Claro" / "scripts")]
import comun_claro as cc  # noqa: E402
import cobertura_itm as ci  # noqa: E402  (comun_claro agrega su carpeta)

RESULTADOS = RADIOS / "resultados"
ESCENARIO = "S3"
CONFIG = "sin_vertical"
DISTANCIAS_M = [30, 50, 60, 71, 100, 150, 200, 300, 500, 1000]
DIRECCIONES_DEG = list(range(0, 360, 30))
MEDIO_CELDA_M = 50.0         # la celda del modelo de sitios mide 100 × 100 m
AREA_PUNTO_KM2 = 0.15 ** 2   # grilla cada 150 m
COBERTURA_DBM, MEDIO_DBM = -140.0, -120.0

DATASET = cc.METODOLOGIA / "Dataset" / "dataset_periurbano_100m.csv"
DESCRIPTORES = {
    # del modelo final (21 variables)
    "altitud_media_m": True, "altitud_min_m": True, "altitud_max_m": True, "tpi_300m": True, "tpi_1000m": True,
    "bajo_cumbre_2km_m": True, "area_visible_km2": True,
    # descartadas por el modelo, incluidas por su efecto en la propagación
    "desnivel_celda_m": False, "pendiente_media_deg": False, "pendiente_max_deg": False, "rugosidad_330m_m": False,
    "prominencia_2km_m": False,
}
METRICAS = ["coincidencia_nivel_pct", "iou_cobertura", "iou_medio", "cambio_area_cobertura_pct",
            "cambio_area_medio_pct", "dif_abs_media_db", "kappa_nivel", "iou_aporte", "cambio_aporte_pct",
            "cambio_sube_pct", "cambio_cota_m"]


def umbrales():
    """Acuerdo entre Radio Mobile y Python en Claro: el cambio que se acepta al mover un sitio."""
    h = pd.read_csv(cc.RES_A / "acuerdo_herramientas.csv").set_index("zona")
    m = pd.read_csv(cc.RES_B / "acuerdo_mejora.csv").set_index("sesion")
    return {"coincidencia_nivel_pct": float(h.at["el_valle", "coincidencia_nivel_calibrado_pct"]),
            "iou_aporte": float(m.at[ESCENARIO, "iou_sube"])}


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else np.nan


def cambio_pct(nuevo, base):
    return float(100 * (nuevo - base) / base) if base else np.nan


def huella(orig, mov):
    """Métricas del sitio solo: ``orig`` y ``mov`` son RSRP calibradas del mejor sector."""
    co, cm = cc.codigo(orig), cc.codigo(mov)
    a_o, a_m = orig >= COBERTURA_DBM, mov >= COBERTURA_DBM
    m_o, m_m = orig >= MEDIO_DBM, mov >= MEDIO_DBM
    zona = a_o | a_m
    return {"coincidencia_nivel_pct": float(100 * (co[zona] == cm[zona]).mean()),
            "iou_cobertura": iou(a_o, a_m), "iou_medio": iou(m_o, m_m),
            "cambio_area_cobertura_pct": cambio_pct(a_m.sum(), a_o.sum()),
            "cambio_area_medio_pct": cambio_pct(m_m.sum(), m_o.sum()),
            "dif_abs_media_db": float(np.abs(mov[zona] - orig[zona]).mean()),
            "kappa_nivel": cc.kappa(cc.confusion(co[zona], cm[zona]))}


def aporte(red_a, resto_b, orig, mov, valle):
    """Métricas en la red de la Sesión 3, en El Valle. ``resto_b``: mejor RSRP del resto de sectores de B."""
    ca, cr = cc.codigo(red_a[valle]), cc.codigo(resto_b[valle])
    b_o, b_m = cc.codigo(np.fmax(resto_b, orig)[valle]), cc.codigo(np.fmax(resto_b, mov)[valle])
    ap_o, ap_m = b_o > cr, b_m > cr
    return {"iou_aporte": iou(ap_o, ap_m), "cambio_aporte_pct": cambio_pct(ap_m.sum(), ap_o.sum()),
            "cambio_sube_pct": cambio_pct((b_m > ca).sum(), (b_o > ca).sum()),
            "aporte_original_km2": float(ap_o.sum() * AREA_PUNTO_KM2),
            "aporte_movido_km2": float(ap_m.sum() * AREA_PUNTO_KM2)}


def descriptores(ids):
    """Columnas de terreno de cada celda y su percentil entre los sitios recomendados (sesiones 2 a 5)."""
    d = pd.read_csv(DATASET, encoding="utf-8-sig").set_index("id_celda")
    rutas = sorted((cc.METODOLOGIA / "pipeline").glob("sesion_[2-5]_*/salidas/sitios_recomendados_*.csv"))
    rec = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in rutas])
    ref = d.loc[rec.id_celda.unique(), list(DESCRIPTORES)]
    filas = []
    for i in ids:
        for col, en_modelo in DESCRIPTORES.items():
            v = float(d.at[i, col])
            filas.append({"id_celda": i, "variable": col, "en_modelo_final": en_modelo, "valor": v,
                          "percentil_recomendados": round(float(100 * (ref[col] <= v).mean()), 1),
                          "min_recomendados": float(ref[col].min()), "mediana_recomendados": float(ref[col].median()),
                          "max_recomendados": float(ref[col].max())})
    return pd.DataFrame(filas), len(ref)


def simular(sitios, nuevos, lat, lon, perdida, red):
    """RSRP calibrada del mejor sector de cada sitio, en su punto y en cada posición nueva."""
    a_utm = Transformer.from_crs("EPSG:4326", cc.UTM, always_xy=True)
    a_geo = Transformer.from_crs(cc.UTM, "EPSG:4326", always_xy=True)
    margen = 1500 / 111000
    relieve = ci.Relieve(min(lat.min(), nuevos.lat.min()) - margen, max(lat.max(), nuevos.lat.max()) + margen,
                         min(lon.min(), nuevos.lon.min()) - margen, max(lon.max(), nuevos.lon.max()) + margen)
    itm = ci.ITM()
    zb = np.load(cc.ruta_matriz_itm(ESCENARIO, CONFIG), allow_pickle=True)
    rsrp, pos, comprob = {}, [], []
    t0 = time.time()
    for s in sitios:
        u = nuevos[nuevos.sitio == s]
        lat0, lon0 = float(u.lat.iloc[0]), float(u.lon.iloc[0])
        x0, y0 = a_utm.transform(lon0, lat0)
        cota0 = float(relieve.elevacion([lat0], [lon0])[0])
        casos = [(0, 0, lat0, lon0, 0.0, 0.0)]
        for dist in DISTANCIAS_M:
            for rumbo in DIRECCIONES_DEG:
                dx, dy = dist * np.sin(np.radians(rumbo)), dist * np.cos(np.radians(rumbo))
                lon1, lat1 = a_geo.transform(x0 + dx, y0 + dy)
                casos.append((dist, rumbo, lat1, lon1, dx, dy))
        for dist, rumbo, la, lo, dx, dy in casos:
            _, _, m = ci.rsrp_unidades(u.assign(lat=la, lon=lo), lat, lon, itm, relieve, {}, red, matriz=True)
            rsrp[f"{s}_{dist}_{rumbo}"] = (m.max(axis=0) - perdida).astype(np.float32)
            if dist == 0:
                ref = zb["rsrp"][zb["sitio"] == s].astype(float)
                comprob.append({"sitio": s, "dif_max_db": float(np.nanmax(np.abs(m - ref)))})
                continue
            cota1 = float(relieve.elevacion([la], [lo])[0])
            pos.append({"sitio": s, "id_celda": int(s[1:]), "distancia_m": dist, "direccion_deg": rumbo,
                        "lat": round(la, 6), "lon": round(lo, 6),
                        "dentro_celda": bool(abs(dx) <= MEDIO_CELDA_M + 1e-6 and abs(dy) <= MEDIO_CELDA_M + 1e-6),
                        "cota_original_m": round(cota0, 1), "cota_m": round(cota1, 1),
                        "cambio_cota_m": round(cota1 - cota0, 1)})
        print(f"{s}: {len(casos) - 1} posiciones ({time.time() - t0:.0f} s)", flush=True)
    np.savez_compressed(RESULTADOS / "rsrp.npz", lat=lat, lon=lon, **rsrp)
    pd.DataFrame(pos).to_csv(RESULTADOS / "posiciones.csv", index=False, encoding="utf-8")
    pd.DataFrame(comprob).to_csv(RESULTADOS / "comprobacion.csv", index=False, encoding="utf-8")


def radio_admisible(r, col, umbral):
    """Mayor distancia que cumple el umbral, junto con todas las menores (0 si ni la primera lo cumple)."""
    d = r.sort_values("distancia_m")
    ok = (d[col] >= umbral).values
    n = len(ok) if ok.all() else int(np.argmin(ok))
    return int(d.distancia_m.iloc[n - 1]) if n else 0


def main():
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    g = cc.grilla()
    lat, lon = g.lat.values, g.lon.values
    pts = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs="EPSG:4326").to_crs(cc.UTM)
    valle = pts.within(cc.el_valle()).values
    perdida = cc.calibracion()["itm"]
    red = dict(ci.RED, **cc.CONFIG_ITM[CONFIG]["cambios"])
    u_b = cc.unidades(ESCENARIO)
    nuevos = u_b[u_b.origen.str.startswith("recomendado")]
    sitios = list(dict.fromkeys(nuevos.sitio))

    if "--sin-simular" not in sys.argv:
        simular(sitios, nuevos, lat, lon, perdida, red)
    z = np.load(RESULTADOS / "rsrp.npz")
    pos = pd.read_csv(RESULTADOS / "posiciones.csv")

    za = np.load(cc.ruta_matriz_itm("A", CONFIG), allow_pickle=True)
    zb = np.load(cc.ruta_matriz_itm(ESCENARIO, CONFIG), allow_pickle=True)
    red_a = za["rsrp"].max(axis=0).astype(float) - perdida
    rsrp_b, sitio_b = zb["rsrp"].astype(float) - perdida, zb["sitio"]

    filas = []
    for p in pos.itertuples(index=False):
        orig = z[f"{p.sitio}_0_0"].astype(float)
        mov = z[f"{p.sitio}_{p.distancia_m}_{p.direccion_deg}"].astype(float)
        resto_b = rsrp_b[sitio_b != p.sitio].max(axis=0)
        filas.append({**p._asdict(), **huella(orig, mov), **aporte(red_a, resto_b, orig, mov, valle)})
    t = pd.DataFrame(filas)
    t.round(4).to_csv(RESULTADOS / "desplazamientos.csv", index=False, encoding="utf-8")

    u = umbrales()
    claves = ["sitio", "distancia_m"]
    r = t.groupby(claves)[METRICAS].agg(["median", "min", "max"])
    r.columns = [f"{m}_{ {'median': 'mediana'}.get(e, e)}" for m, e in r.columns]
    r["direcciones_dentro_celda"] = t.groupby(claves).dentro_celda.sum()
    for m, v in u.items():
        r[f"direcciones_{m}_ok"] = t.assign(ok=t[m] >= v).groupby(claves).ok.sum()
    r = r.round(4).reset_index()
    r.to_csv(RESULTADOS / "resumen_radios.csv", index=False, encoding="utf-8")

    adm = pd.DataFrame([{"sitio": s,
                         "huella_mediana_m": radio_admisible(d, "coincidencia_nivel_pct_mediana",
                                                             u["coincidencia_nivel_pct"]),
                         "huella_peor_m": radio_admisible(d, "coincidencia_nivel_pct_min", u["coincidencia_nivel_pct"]),
                         "aporte_mediana_m": radio_admisible(d, "iou_aporte_mediana", u["iou_aporte"]),
                         "aporte_peor_m": radio_admisible(d, "iou_aporte_min", u["iou_aporte"])}
                        for s, d in r.groupby("sitio", sort=False)])
    adm.to_csv(RESULTADOS / "radio_admisible.csv", index=False, encoding="utf-8")

    desc, n_ref = descriptores([int(s[1:]) for s in sitios])
    desc.to_csv(RESULTADOS / "descriptores.csv", index=False, encoding="utf-8")

    (RESULTADOS / "parametros.json").write_text(json.dumps({
        "escenario": ESCENARIO, "configuracion_itm": CONFIG, "perdida_fija_db": perdida, "red": red,
        "distancias_m": DISTANCIAS_M, "direcciones_deg": DIRECCIONES_DEG, "umbrales": u,
        "area_punto_km2": AREA_PUNTO_KM2, "sitios": sitios, "altura_antena_m": float(nuevos.altura_antena_m.iloc[0]),
        "sitios_recomendados_referencia": n_ref}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(pd.read_csv(RESULTADOS / "comprobacion.csv").to_string(index=False))
    print(adm.to_string(index=False))


if __name__ == "__main__":
    main()
