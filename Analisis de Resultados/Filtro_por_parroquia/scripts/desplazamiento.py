"""Prueba de desplazamiento con los sitios del filtro por parroquia (radios/scripts/desplazamiento.py, mismo diseño).

El Valle: los siete sitios que la sesión 3 recomienda ahora para Claro en la parroquia (cinco son los de antes, más
Pucacruz y Guncay). 12 direcciones y 10 distancias, la herramienta en Python con la configuración y la pérdida fija de
Claro, la antena a 25 m sobre el suelo. Huella del sitio solo (coincidencia de nivel, umbral de 87.1 %) y aporte a la
red ampliada de la sesión 3 en El Valle (red actual + los ocho sitios que la afectan, incluido el de Turi).

Paccha: solo la huella, con los sitios recomendados en Paccha que salen del terreno de los siete de El Valle:
13842 Reina del Cisne (más empinado), 12383 Naranjos (fondo de valle más hundido) y 12252 Higospamba (el más empinado).

Salidas en resultados/desplazamiento/ y resultados/desplazamiento_paccha/, con las columnas de radios/resultados/.

Uso (desde la raíz del repositorio; tarda unos minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Filtro_por_parroquia\\scripts\\desplazamiento.py"
"""
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI.parent / "radios" / "scripts"))
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pyproj import Transformer  # noqa: E402

import desplazamiento as dz  # noqa: E402
import desplazamiento_paccha as dzp  # noqa: E402
from desplazamiento import cc, ci  # noqa: E402

RES = AQUI / "resultados" / "desplazamiento"
SITIOS_VALLE = AQUI / "resultados" / "el_valle" / "sitios.csv"
PACCHA = {13842: "Reina Del Cisne", 12383: "Naranjos", 12252: "Higospamba"}


def plantilla():
    u = cc.unidades(dz.ESCENARIO)
    u = u[u.origen.str.startswith("recomendado")]
    return u[u.sitio == u.sitio.iloc[0]]


def unidades_sitio(id_celda, lat, lon):
    s = f"R{id_celda}"
    p = plantilla()
    return p.assign(sitio=s, unidad=[f"{s} {int(a):03d}" for a in p.azimut_deg], origen="recomendado", lat=lat, lon=lon)


def simular_sitio(args):
    us, lat, lon, perdida, red, mover = args
    a_utm = Transformer.from_crs("EPSG:4326", cc.UTM, always_xy=True)
    a_geo = Transformer.from_crs(cc.UTM, "EPSG:4326", always_xy=True)
    margen = 1500 / 111000
    relieve = ci.Relieve(lat.min() - margen, lat.max() + margen, lon.min() - margen, lon.max() + margen)
    itm = ci.ITM()
    s = us.sitio.iloc[0]
    lat0, lon0 = float(us.lat.iloc[0]), float(us.lon.iloc[0])
    x0, y0 = a_utm.transform(lon0, lat0)
    cota0 = float(relieve.elevacion([lat0], [lon0])[0])
    casos = [(0, 0, lat0, lon0, 0.0, 0.0)]
    if mover:
        for dist in dz.DISTANCIAS_M:
            for rumbo in dz.DIRECCIONES_DEG:
                dx, dy = dist * np.sin(np.radians(rumbo)), dist * np.cos(np.radians(rumbo))
                lo1, la1 = a_geo.transform(x0 + dx, y0 + dy)
                casos.append((dist, rumbo, la1, lo1, dx, dy))
    rsrp, pos = {}, []
    for dist, rumbo, la, lo, dx, dy in casos:
        _, _, m = ci.rsrp_unidades(us.assign(lat=la, lon=lo), lat, lon, itm, relieve, {}, red, matriz=True)
        rsrp[f"{s}_{dist}_{rumbo}"] = (m.max(axis=0) - perdida).astype(np.float32)
        if dist == 0:
            continue
        cota1 = float(relieve.elevacion([la], [lo])[0])
        pos.append({"sitio": s, "id_celda": int(s[1:]), "distancia_m": dist, "direccion_deg": rumbo,
                    "lat": round(la, 6), "lon": round(lo, 6),
                    "dentro_celda": bool(abs(dx) <= dz.MEDIO_CELDA_M + 1e-6 and abs(dy) <= dz.MEDIO_CELDA_M + 1e-6),
                    "cota_original_m": round(cota0, 1), "cota_m": round(cota1, 1),
                    "cambio_cota_m": round(cota1 - cota0, 1)})
    return rsrp, pos


def el_valle():
    RES.mkdir(parents=True, exist_ok=True)
    g = cc.grilla()
    lat, lon = g.lat.values, g.lon.values
    pts = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs="EPSG:4326").to_crs(cc.UTM)
    valle = pts.within(cc.el_valle()).values
    perdida = cc.calibracion()["itm"]
    red = dict(ci.RED, **cc.CONFIG_ITM[dz.CONFIG]["cambios"])
    s = pd.read_csv(SITIOS_VALLE)
    s = s[(s.sesion == "S3") & (s.operadora == "claro")]
    trabajos = [(unidades_sitio(r.id_celda, r.lat, r.lon), lat, lon, perdida, red, not r.vecino) for r in s.itertuples()]
    t0 = time.time()
    rsrp, pos = {}, []
    with Pool(len(trabajos)) as pool:
        for r, p in pool.imap_unordered(simular_sitio, trabajos):
            rsrp.update(r)
            pos += p
            print(f"listo un sitio ({time.time() - t0:.0f} s)", flush=True)
    np.savez_compressed(RES / "rsrp.npz", lat=lat, lon=lon, **rsrp)
    pos = pd.DataFrame(pos)
    pos.to_csv(RES / "posiciones.csv", index=False, encoding="utf-8")

    za = np.load(cc.ruta_matriz_itm("A", dz.CONFIG), allow_pickle=True)
    red_a = za["rsrp"].max(axis=0).astype(float) - perdida
    todos = [f"R{i}" for i in s.id_celda]
    filas = []
    for p in pos.itertuples(index=False):
        orig = rsrp[f"{p.sitio}_0_0"].astype(float)
        mov = rsrp[f"{p.sitio}_{p.distancia_m}_{p.direccion_deg}"].astype(float)
        resto_b = np.max([red_a] + [rsrp[f"{o}_0_0"] for o in todos if o != p.sitio], axis=0)
        filas.append({**p._asdict(), **dz.huella(orig, mov), **dz.aporte(red_a, resto_b, orig, mov, valle)})
    t = pd.DataFrame(filas)
    t.round(4).to_csv(RES / "desplazamientos.csv", index=False, encoding="utf-8")
    u = dz.umbrales()
    claves = ["sitio", "distancia_m"]
    r = t.groupby(claves)[dz.METRICAS].agg(["median", "min", "max"])
    r.columns = [f"{m}_{ {'median': 'mediana'}.get(e, e)}" for m, e in r.columns]
    r["direcciones_dentro_celda"] = t.groupby(claves).dentro_celda.sum()
    for m, v in u.items():
        r[f"direcciones_{m}_ok"] = t.assign(ok=t[m] >= v).groupby(claves).ok.sum()
    r = r.round(4).reset_index()
    r.to_csv(RES / "resumen_radios.csv", index=False, encoding="utf-8")
    adm = pd.DataFrame([{"sitio": k,
                         "huella_mediana_m": dz.radio_admisible(d, "coincidencia_nivel_pct_mediana",
                                                                u["coincidencia_nivel_pct"]),
                         "huella_peor_m": dz.radio_admisible(d, "coincidencia_nivel_pct_min",
                                                             u["coincidencia_nivel_pct"]),
                         "aporte_mediana_m": dz.radio_admisible(d, "iou_aporte_mediana", u["iou_aporte"]),
                         "aporte_peor_m": dz.radio_admisible(d, "iou_aporte_min", u["iou_aporte"])}
                        for k, d in r.groupby("sitio", sort=False)])
    adm.to_csv(RES / "radio_admisible.csv", index=False, encoding="utf-8")
    desc, n_ref = dz.descriptores(sorted(pos.id_celda.unique()))
    desc.to_csv(RES / "descriptores.csv", index=False, encoding="utf-8")
    (RES / "parametros.json").write_text(json.dumps({
        "configuracion_itm": dz.CONFIG, "perdida_fija_db": perdida, "distancias_m": dz.DISTANCIAS_M,
        "direcciones_deg": dz.DIRECCIONES_DEG, "umbrales": u, "sitios_movidos": sorted(pos.sitio.unique()),
        "sitios_red_ampliada": todos, "sitios_recomendados_referencia": n_ref}, indent=1, ensure_ascii=False),
        encoding="utf-8")
    print(adm.to_string(index=False))


def paccha():
    dzp.CELDAS = PACCHA
    dzp.RESULTADOS = AQUI / "resultados" / "desplazamiento_paccha"
    dzp.GRILLA = AQUI / "resultados" / "Paccha" / "grilla.csv"
    dzp.main()


if __name__ == "__main__":
    el_valle()
    paccha()
