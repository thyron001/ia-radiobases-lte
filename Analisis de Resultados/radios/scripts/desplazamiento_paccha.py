"""Prueba de desplazamiento, solo de la huella, con dos sitios de Paccha que salen del terreno probado en El Valle.

Los cinco sitios de El Valle (desplazamiento.py) no llegan más allá del percentil 59 de desnivel ni de pendiente media
entre los sitios recomendados. De los sitios que el modelo final recomienda en Nulti y Paccha, dos salen de ese rango:

    13842  Reina Del Cisne  más empinado que todos los probados (desnivel 30.6 m, pendiente media 14.9°, máxima 23.5°)
    12383  Naranjos         fondo de valle más hundido que R17999 (TPI a 1 km de −51.7 m) y pendiente máxima de 19.9°

Los dos se recomendaron a Movistar, y 13842 se comparte con Claro y CNT. Aquí se simulan con el sitio genérico de
Claro (850 MHz, 16 dBi, 25 m, 43 dBm, sectores a 0, 120 y 240°, configuración sin diagrama vertical y pérdida fija de
46 dB), igual que los de El Valle, para que lo único que cambie sea el terreno y los umbrales sigan valiendo.

Solo se mide la huella: Paccha no tiene red actual simulada, así que no hay aporte a la red con qué comparar. Las
distancias, las direcciones, las métricas y el umbral (87.1 % de coincidencia de nivel) son los de desplazamiento.py.
Los puntos son la grilla de Paccha (Periurbanas/Paccha/grilla.csv), con el mismo diseño que la de El Valle.

Salidas en radios/resultados/paccha/: rsrp.npz, desplazamientos.csv, resumen_radios.csv, radio_admisible.csv,
descriptores.csv y parametros.json, con las mismas columnas que las de El Valle salvo las del aporte.

Uso (desde Analisis de Resultados; con --sin-simular recalcula las métricas desde rsrp.npz):
    ..\\Metodologia\\pipeline\\.venv\\Scripts\\python.exe radios\\scripts\\desplazamiento_paccha.py [--sin-simular]
"""
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pyproj import Transformer  # noqa: E402

import desplazamiento as dz  # noqa: E402
from desplazamiento import ci, cc  # noqa: E402

RESULTADOS = dz.RESULTADOS / "paccha"
GRILLA = dz.ANALISIS / "Periurbanas" / "Paccha" / "grilla.csv"
SESION3 = cc.METODOLOGIA / "pipeline" / "sesion_3_fuera_de_bloque" / "salidas"
CELDAS = {13842: "Reina Del Cisne", 12383: "Naranjos"}
METRICAS = ["coincidencia_nivel_pct", "iou_cobertura", "iou_medio", "cambio_area_cobertura_pct",
            "cambio_area_medio_pct", "dif_abs_media_db", "kappa_nivel", "cambio_cota_m"]


def unidades():
    """Los tres sectores del sitio genérico de Claro en la Sesión 3, puestos en cada celda de Paccha."""
    u_b = cc.unidades(dz.ESCENARIO)
    plantilla = u_b[u_b.origen.str.startswith("recomendado")]
    plantilla = plantilla[plantilla.sitio == plantilla.sitio.iloc[0]]
    rec = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in SESION3.glob("sitios_recomendados_*.csv")])
    rec = rec.drop_duplicates("id_celda").set_index("id_celda")
    filas = []
    for c in CELDAS:
        s = f"R{c}"
        filas.append(plantilla.assign(sitio=s, unidad=[f"{s} {int(a):03d}" for a in plantilla.azimut_deg],
                                      origen="recomendado (Paccha)", lat=rec.at[c, "lat"], lon=rec.at[c, "lon"]))
    return pd.concat(filas, ignore_index=True)


def simular(u, lat, lon, perdida, red):
    a_utm = Transformer.from_crs("EPSG:4326", cc.UTM, always_xy=True)
    a_geo = Transformer.from_crs(cc.UTM, "EPSG:4326", always_xy=True)
    margen = 1500 / 111000
    relieve = ci.Relieve(lat.min() - margen, lat.max() + margen, lon.min() - margen, lon.max() + margen)
    itm = ci.ITM()
    rsrp, pos = {}, []
    t0 = time.time()
    for s, us in u.groupby("sitio", sort=False):
        lat0, lon0 = float(us.lat.iloc[0]), float(us.lon.iloc[0])
        x0, y0 = a_utm.transform(lon0, lat0)
        cota0 = float(relieve.elevacion([lat0], [lon0])[0])
        casos = [(0, 0, lat0, lon0, 0.0, 0.0)]
        for dist in dz.DISTANCIAS_M:
            for rumbo in dz.DIRECCIONES_DEG:
                dx, dy = dist * np.sin(np.radians(rumbo)), dist * np.cos(np.radians(rumbo))
                lo1, la1 = a_geo.transform(x0 + dx, y0 + dy)
                casos.append((dist, rumbo, la1, lo1, dx, dy))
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
        print(f"{s}: {len(casos) - 1} posiciones ({time.time() - t0:.0f} s)", flush=True)
    np.savez_compressed(RESULTADOS / "rsrp.npz", lat=lat, lon=lon, **rsrp)
    pd.DataFrame(pos).to_csv(RESULTADOS / "posiciones.csv", index=False, encoding="utf-8")


def main():
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    g = pd.read_csv(GRILLA)
    lat, lon = g.lat.to_numpy(), g.lon.to_numpy()
    borde = np.zeros(len(g), bool)
    lado = int(round(np.sqrt(len(g))))
    borde.reshape(lado, lado)[[0, -1], :] = True
    borde.reshape(lado, lado)[:, [0, -1]] = True
    perdida = cc.calibracion()["itm"]
    red = dict(ci.RED, **cc.CONFIG_ITM[dz.CONFIG]["cambios"])
    u = unidades()
    sitios = list(dict.fromkeys(u.sitio))

    if "--sin-simular" not in sys.argv:
        simular(u, lat, lon, perdida, red)
    z = np.load(RESULTADOS / "rsrp.npz")
    pos = pd.read_csv(RESULTADOS / "posiciones.csv")

    filas = []
    for p in pos.itertuples(index=False):
        orig = z[f"{p.sitio}_0_0"].astype(float)
        mov = z[f"{p.sitio}_{p.distancia_m}_{p.direccion_deg}"].astype(float)
        filas.append({**p._asdict(), **dz.huella(orig, mov)})
    t = pd.DataFrame(filas)
    t.round(4).to_csv(RESULTADOS / "desplazamientos.csv", index=False, encoding="utf-8")

    umbral = dz.umbrales()["coincidencia_nivel_pct"]
    claves = ["sitio", "distancia_m"]
    r = t.groupby(claves)[METRICAS].agg(["median", "min", "max"])
    r.columns = [f"{m}_{ {'median': 'mediana'}.get(e, e)}" for m, e in r.columns]
    r["direcciones_dentro_celda"] = t.groupby(claves).dentro_celda.sum()
    r["direcciones_coincidencia_nivel_pct_ok"] = t.assign(ok=t.coincidencia_nivel_pct >= umbral).groupby(claves).ok.sum()
    r = r.round(4).reset_index()
    r.to_csv(RESULTADOS / "resumen_radios.csv", index=False, encoding="utf-8")

    adm = pd.DataFrame([{"sitio": s,
                         "huella_mediana_m": dz.radio_admisible(d, "coincidencia_nivel_pct_mediana", umbral),
                         "huella_peor_m": dz.radio_admisible(d, "coincidencia_nivel_pct_min", umbral)}
                        for s, d in r.groupby("sitio", sort=False)])
    adm.to_csv(RESULTADOS / "radio_admisible.csv", index=False, encoding="utf-8")

    desc, n_ref = dz.descriptores([int(s[1:]) for s in sitios])
    desc.to_csv(RESULTADOS / "descriptores.csv", index=False, encoding="utf-8")

    # Puntos con cobertura en el borde de la grilla, en el punto original: si hay muchos, la huella queda recortada.
    en_borde = {s: int((z[f"{s}_0_0"][borde] >= dz.COBERTURA_DBM).sum()) for s in sitios}
    (RESULTADOS / "parametros.json").write_text(json.dumps({
        "parroquia": "Paccha", "barrios": {f"R{c}": b for c, b in CELDAS.items()},
        "sitio_generico": "Claro, Sesión 3", "configuracion_itm": dz.CONFIG, "perdida_fija_db": perdida, "red": red,
        "distancias_m": dz.DISTANCIAS_M, "direcciones_deg": dz.DIRECCIONES_DEG,
        "umbrales": {"coincidencia_nivel_pct": umbral}, "sitios": sitios,
        "puntos_con_cobertura_en_borde": en_borde, "sitios_recomendados_referencia": n_ref},
        indent=1, ensure_ascii=False), encoding="utf-8")
    print("Puntos con cobertura en el borde de la grilla:", en_borde)
    print(adm.to_string(index=False))


if __name__ == "__main__":
    main()
