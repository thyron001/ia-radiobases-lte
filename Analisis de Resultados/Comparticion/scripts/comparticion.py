"""Compartición de infraestructura: ¿puede un sitio recomendado instalarse en una estructura de otra operadora?

El filtro del modelo (Metodologia/pipeline/comun/recomendacion_operadora.py) exige déficit en la celda del sitio y
descarta, en la práctica, las estructuras de otras operadoras: están en lomas con cobertura (0 % de déficit en su celda)
aunque desde ellas se cubran zonas con déficit. Este guion añade un segundo paso, sin pesos ni umbrales nuevos, sobre
los sitios del modelo final (sesión 3) en la parroquia El Valle:

1. Estructuras candidatas para la operadora op: ubicaciones del catastro con una radiobase de otra operadora y ninguna
   de op, a más de 1 km de toda radiobase de op (la misma distancia mínima del filtro).
2. Cada sitio recomendado se compara con las estructuras candidatas a menos de 1,5 km (la separación mínima entre sitios
   recomendados, es decir, la escala a la que dos puntos se consideran el mismo sitio).
3. La estructura sustituye al sitio si, simulada con la misma herramienta, configuración, pérdida calibrada y antena
   que el sitio recomendado, la red ampliada mejora al menos la misma área (área que sube de nivel en la parroquia).
   Si varias cumplen, se elige la de mayor área. Cada estructura se usa una sola vez por operadora.

No modifica los resultados de Operadoras/: lee la red actual calibrada de comparacion_B/puntos_B.gpkg (capa S3) y
escribe en Comparticion/resultados/.

Uso: Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Comparticion\\scripts\\comparticion.py"
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

AQUI = Path(__file__).resolve().parents[1]
ANALISIS = AQUI.parent
RAIZ = ANALISIS.parent
sys.path += [str(ANALISIS / "scripts"), str(ANALISIS / "herramienta_itm" / "scripts")]
import cobertura_itm as ci  # noqa: E402
import comun as cl  # noqa: E402

RES = AQUI / "resultados"
SESION = RAIZ / "Metodologia" / "pipeline" / "sesion_3_fuera_de_bloque" / "salidas"
CATASTRO = RAIZ / "Metodologia" / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.csv"
DIST_MIN_M, SEPARACION_M, MISMA_ESTRUCTURA_M = 1000, 1500, 50

# Lo que el análisis de cada operadora eligió (resultados/comparacion_A y CLAUDE.md de Analisis de Resultados).
OPS = {
    "claro": dict(carpeta="Claro", config="sin_vertical", perdida=46.0, f_mhz=881.5, ganancia=16.0, altura=25.0,
                  potencia=43.0, col_a="rsrp_A_itm", col_b="rsrp_B_itm"),
    "cnt": dict(carpeta="CNT", config="sin_vertical", perdida=44.0, f_mhz=780.5, ganancia=15.2, altura=30.0,
                potencia=45.3, col_a="rsrp_A", col_b="rsrp_B"),
    "movistar": dict(carpeta="Movistar", config="mdvar2", perdida=30.0, f_mhz=780.5, ganancia=15.3, altura=24.0,
                     potencia=44.8, col_a="rsrp_A", col_b="rsrp_B"),
}
KM2 = 0.0222  # el mismo valor por punto de los reportes (véase CLAUDE.md, «Áreas»)


def estructuras(rb):
    """Agrupa radiobases a menos de 50 m (misma estructura) y anota qué operadoras hay en cada una."""
    xy = rb[["x", "y"]].to_numpy()
    grupo = -np.ones(len(rb), int)
    for i in range(len(rb)):
        if grupo[i] < 0:
            cerca = cKDTree(xy).query_ball_point(xy[i], MISMA_ESTRUCTURA_M)
            grupo[cerca] = i
    rb = rb.assign(estructura=grupo)
    e = rb.groupby("estructura").agg(x=("x", "mean"), y=("y", "mean"), lat=("lat", "mean"), lon=("lon", "mean"),
                                     codigos=("codigo", lambda s: "/".join(s)),
                                     operadoras=("operadora", lambda s: "/".join(sorted(set(s)))),
                                     parroquia=("parroquia_zona", "first"),
                                     altura_estructura_m=("altura_estructura_m", "max"))
    return e.reset_index(drop=True)


def senal(red, o, lat, lon, la, lo, cache, itm, relieve):
    """RSRP calibrada del mejor de tres sectores (0, 120, 240°) de un sitio con la antena típica de la operadora."""
    clave = (round(lat, 6), round(lon, 6))
    if clave not in cache:
        cache[clave] = ci.perdidas_sitio(itm, relieve, lat, lon, o["altura"], la, lo, red)
    s = cache[clave]
    base = (o["potencia"] - 10 * np.log10(ci.SUBPORTADORAS) - ci.PERDIDA_LINEA_DB + o["ganancia"] + ci.G_RX_DBI
            - s["perdida_db"] - (ci.atenuacion_v(s["elevacion_deg"]) if red["diagrama_vertical"] else 0.0))
    r = np.max([base - ci.atenuacion_h(s["rumbo_deg"] - a) for a in (0, 120, 240)], axis=0)
    return np.where(np.isnan(r), -999.0, r) - o["perdida"]


def sube(a, b):
    return int((cl.codigo(b) > cl.codigo(a)).sum())


def main():
    RES.mkdir(parents=True, exist_ok=True)
    rb = pd.read_csv(CATASTRO)
    est = estructuras(rb)
    itm = ci.ITM()
    filas, sustituciones, puntos = [], [], {}
    for op, o in OPS.items():
        p = gpd.read_file(ANALISIS / "Operadoras" / o["carpeta"] / "resultados" / "comparacion_B" / "puntos_B.gpkg",
                          layer="S3")
        la, lo = p.lat.to_numpy(), p.lon.to_numpy()
        A, B_ref = p[o["col_a"]].to_numpy(), p[o["col_b"]].to_numpy()
        red = dict(ci.RED, f_mhz=o["f_mhz"], **cl.CONFIG_ITM[o["config"]]["cambios"])
        rec = pd.read_csv(SESION / f"sitios_recomendados_{op}.csv", encoding="utf-8-sig")
        rec = rec[rec.parroquia == "El Valle"].reset_index(drop=True)
        propias = rb[rb.operadora == op]
        cand = est[~est.operadoras.str.contains(op)].copy()
        cand["dist_propia_m"] = cKDTree(propias[["x", "y"]].to_numpy()).query(cand[["x", "y"]].to_numpy())[0]
        cand = cand[cand.dist_propia_m > DIST_MIN_M]
        rx, ry = rec.x if "x" in rec else None, None
        from pyproj import Transformer
        t = Transformer.from_crs(4326, 32717, always_xy=True)
        rx, ry = t.transform(rec.lon.to_numpy(), rec.lat.to_numpy())
        rel = ci.Relieve(min(la.min(), rec.lat.min(), cand.lat.min()) - 0.01, max(la.max(), rec.lat.max(), cand.lat.max()) + 0.01,
                         min(lo.min(), rec.lon.min(), cand.lon.min()) - 0.01, max(lo.max(), rec.lon.max(), cand.lon.max()) + 0.01)
        cache = {}
        S = [senal(red, o, r.lat, r.lon, la, lo, cache, itm, rel) for r in rec.itertuples()]
        B = np.maximum(A, np.max(S, axis=0))
        err = np.nanmax(np.abs(B - B_ref))
        print(f"{op}: {len(rec)} sitios; reproducción de la red ampliada del análisis, error máximo {err:.3f} dB")
        assert err < 0.05, "la simulación no reproduce la del análisis"
        sitios = [dict(tipo="nuevo", id=str(r.id_celda), barrio=r.barrio_cercano, lat=r.lat, lon=r.lon, x=x, y=y,
                       senal=s) for r, x, y, s in zip(rec.itertuples(), rx, ry, S)]
        usadas = set()
        for k, s0 in enumerate(list(sitios)):
            d = np.hypot(cand.x - s0["x"], cand.y - s0["y"])
            cerca = cand[(d < SEPARACION_M).to_numpy()].assign(dist_m=d[d < SEPARACION_M])
            base_sube = sube(A, np.maximum(A, np.max([s["senal"] for s in sitios], axis=0)))
            mejor = None
            for c in cerca.itertuples():
                if c.Index in usadas:
                    continue
                sc = senal(red, o, c.lat, c.lon, la, lo, cache, itm, rel)
                otros = [s["senal"] for j, s in enumerate(sitios) if j != k]
                v = sube(A, np.maximum(A, np.max(otros + [sc], axis=0)))
                acepta = v >= base_sube
                filas.append(dict(operadora=op, sitio=s0["id"], barrio=s0["barrio"], estructura=c.codigos,
                                  duenas=c.operadoras, dist_m=round(c.dist_m), dist_propia_m=round(c.dist_propia_m),
                                  sube_con_sitio_km2=round(base_sube * KM2, 2), sube_con_estructura_km2=round(v * KM2, 2),
                                  sustituye=acepta))
                if acepta and (mejor is None or v > mejor[1]):
                    mejor = (c, v, sc)
            if mejor:
                c, v, sc = mejor
                usadas.add(c.Index)
                sustituciones.append(dict(operadora=op, sitio=s0["id"], barrio=s0["barrio"], estructura=c.codigos,
                                          duenas=c.operadoras, lat=c.lat, lon=c.lon, dist_m=round(float(np.hypot(c.x - s0["x"], c.y - s0["y"]))),
                                          sube_antes_km2=round(base_sube * KM2, 2), sube_despues_km2=round(v * KM2, 2)))
                sitios[k] = dict(tipo="estructura", id=c.codigos, barrio=s0["barrio"], lat=c.lat, lon=c.lon, x=c.x,
                                 y=c.y, senal=sc)
        Bf = np.maximum(A, np.max([s["senal"] for s in sitios], axis=0))
        ca, cb = cl.codigo(A), cl.codigo(Bf)
        puntos[op] = p[["lat", "lon", "geometry"]].assign(rsrp_A=A, rsrp_B=Bf, nivel_A=cl.nivel(A), nivel_B=cl.nivel(Bf),
                                                         sube=cb > ca)
        puntos[op].to_file(RES / "puntos_final.gpkg", layer=op, driver="GPKG")
        pd.DataFrame([{k: v for k, v in s.items() if k != "senal"} for s in sitios]).to_csv(
            RES / f"sitios_final_{op}.csv", index=False, encoding="utf-8")
        n = len(sitios)
        print(pd.Series({"sitios": n, "cubierto_A": 100 * (ca > 0).mean(), "cubierto_B": 100 * (cb > 0).mean(),
                         "gana_km2": ((cb > 0) & (ca == 0)).sum() * KM2, "media_A": 100 * (ca >= 2).mean(),
                         "media_B": 100 * (cb >= 2).mean(), "sube_km2": (cb > ca).sum() * KM2,
                         "sube_pct": 100 * (cb > ca).mean(), "por_sitio": (cb > ca).sum() * KM2 / n,
                         "mejora_db": np.mean(Bf - A)}).round(2).to_string(), "\n")
    pd.DataFrame(filas).to_csv(RES / "candidatas.csv", index=False, encoding="utf-8")
    pd.DataFrame(sustituciones).to_csv(RES / "sustituciones.csv", index=False, encoding="utf-8")
    print(pd.DataFrame(filas).to_string(index=False))
    print(pd.DataFrame(sustituciones).to_string(index=False))


if __name__ == "__main__":
    main()
