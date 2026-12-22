"""Cobertura de los sitios recomendados en una parroquia periurbana (Paccha o Nulti), sin red actual.

A diferencia de El Valle (Operadoras/), aquí no se simula la red existente: la parroquia se toma como si no tuviera
cobertura, así que no hay comparación con lo declarado ni recalibración. Se mide la cobertura que dan, por sí solos, los
sitios que el modelo final (sesión 3) recomienda en la parroquia, antes y después de la compartición.

Pasos, para cada operadora:

1. Grilla propia: el mismo diseño que la de El Valle (100 × 100 puntos, cada 150 m, 15 km de lado), centrada en el
   centro del rectángulo que encierra la parroquia, como el mapa de El Valle. Los indicadores usan solo los puntos
   dentro del límite.
2. Sitios: los recomendados a la operadora en la parroquia y, además, los recomendados a otra operadora que pasan el
   filtro del modelo para esta (déficit propio en al menos la mitad de la celda y a más de 1 km de sus radiobases). Si
   uno de estos queda a menos de 1,5 km de un sitio ya elegido, se toma como el mismo sitio y no se agrega.
3. Simulación: la herramienta en Python con la configuración de ITM, la banda, la pérdida fija y la antena típica de la
   operadora en El Valle (Comparticion/scripts/comparticion.py, OPS). Tres sectores a 0, 120 y 240°.
4. Compartición: las reglas de El Valle. Estructuras de otra operadora, sin radiobase de esta y a más de 1 km de todas
   las suyas, a menos de 1,5 km del sitio. La estructura sustituye al sitio si el área con cobertura de la parroquia no
   disminuye; si varias cumplen, la de mayor área. Sin red actual, el área con cobertura ocupa el lugar del área que sube
   de nivel.

Las áreas cuentan 0,0225 km² por punto (150 × 150 m), el valor correcto.

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Periurbanas\\scripts\\periurbana.py" Paccha
"""
import argparse
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pyproj import Transformer  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

PERIURBANAS = Path(__file__).resolve().parents[1]
ANALISIS = PERIURBANAS.parent
RAIZ = ANALISIS.parent
sys.path += [str(ANALISIS / "scripts"), str(ANALISIS / "herramienta_itm" / "scripts"),
             str(ANALISIS / "Comparticion" / "scripts"), str(RAIZ / "Metodologia" / "pipeline" / "comun")]
import cobertura_itm as ci  # noqa: E402
import comparticion as cp  # noqa: E402
import comun as cl  # noqa: E402
from recomendacion_operadora import DIST_MIN_M, UMBRAL_DEFICIT, agregar_distancias  # noqa: E402

SESION = RAIZ / "Metodologia" / "pipeline" / "sesion_3_fuera_de_bloque" / "salidas"
DATASET = RAIZ / "Metodologia" / "Dataset" / "dataset_periurbano_100m.csv"
CATASTRO = RAIZ / "Metodologia" / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.csv"
OPERADORAS = ["claro", "cnt", "movistar"]
N_LADO, PASO_M = 100, 150.0
KM2 = PASO_M ** 2 / 1e6
SEPARACION_M = cp.SEPARACION_M
A_UTM = Transformer.from_crs(4326, 32717, always_xy=True)
A_GEO = Transformer.from_crs(32717, 4326, always_xy=True)


def limite(parroquia):
    lim = gpd.read_file(cl.PARROQUIAS)
    return lim[lim.carpeta == parroquia].to_crs(cl.UTM).union_all()


def crear_grilla(poligono):
    """100 × 100 puntos cada 150 m, centrados en el centro del rectángulo de la parroquia (en grados, como El Valle)."""
    lon0, lat0, lon1, lat1 = gpd.GeoSeries([poligono], crs=cl.UTM).to_crs(4326).total_bounds
    cx, cy = A_UTM.transform((lon0 + lon1) / 2, (lat0 + lat1) / 2)
    off = (np.arange(N_LADO) - (N_LADO - 1) / 2) * PASO_M
    xx, yy = np.meshgrid(cx + off, cy - off)
    lon, lat = A_GEO.transform(xx.ravel(), yy.ravel())
    g = pd.DataFrame({"lat": np.round(lat, 6), "lon": np.round(lon, 6), "x": xx.ravel(), "y": yy.ravel()})
    g["dentro"] = gpd.GeoSeries(gpd.points_from_xy(g.x, g.y), crs=cl.UTM).within(poligono).to_numpy()
    return g, ((lat0 + lat1) / 2, (lon0 + lon1) / 2)


def celdas_modelo():
    """Celdas del dataset con el déficit de cada operadora y la distancia a sus radiobases (el filtro del modelo)."""
    d = pd.read_csv(DATASET, encoding="utf-8-sig")
    return agregar_distancias(d).set_index("id_celda")


def pasa_filtro(celda, op):
    return bool(celda[f"pct_deficit_{op}"] >= UMBRAL_DEFICIT and celda[f"dist_radiobase_{op}_m"] > DIST_MIN_M)


def sitios_operadora(op, recs, celdas):
    """Sitios propios de la operadora y sitios compartidos (de otra operadora y que pasan su filtro)."""
    propios = recs[recs.operadora == op].sort_values("rango")
    otros = recs[recs.operadora != op].sort_values("prob_sitio", ascending=False)
    elegidos, revisados = [], []
    for r in propios.itertuples():
        elegidos.append(dict(origen="propio", recomendado_a=op, id_celda=int(r.id_celda), barrio=r.barrio_cercano,
                             lat=r.lat, lon=r.lon, x=r.x, y=r.y, prob_sitio=r.prob_sitio))
    for r in otros.itertuples():
        c = celdas.loc[r.id_celda]
        pasa = pasa_filtro(c, op)
        cerca = min((np.hypot(r.x - s["x"], r.y - s["y"]) for s in elegidos), default=np.inf)
        agrega = pasa and cerca >= SEPARACION_M
        revisados.append(dict(operadora=op, id_celda=int(r.id_celda), recomendado_a=r.operadora,
                              barrio=r.barrio_cercano, deficit_pct=round(float(c[f"pct_deficit_{op}"]), 1),
                              dist_radiobase_m=round(float(c[f"dist_radiobase_{op}_m"])), pasa_filtro=pasa,
                              dist_sitio_elegido_m=None if np.isinf(cerca) else round(cerca), agregado=agrega))
        if agrega:
            elegidos.append(dict(origen="compartido", recomendado_a=r.operadora, id_celda=int(r.id_celda),
                                 barrio=r.barrio_cercano, lat=r.lat, lon=r.lon, x=r.x, y=r.y,
                                 prob_sitio=r.prob_sitio))
    return elegidos, revisados


def cubre(senales, dentro):
    """Puntos de la parroquia con cobertura (RSRP desde −140 dBm) con el mejor de los sitios."""
    if not senales:
        return 0
    return int((np.max(senales, axis=0)[dentro] >= -140).sum())


def indicadores(rsrp, dentro, n_sitios, etapa, op):
    r = rsrp[dentro]
    c = cl.codigo(r)
    fila = dict(operadora=op, etapa=etapa, sitios=n_sitios, puntos=int(dentro.sum()),
                area_parroquia_km2=round(dentro.sum() * KM2, 2),
                con_cobertura_pct=100 * (c > 0).mean(), con_cobertura_km2=(c > 0).sum() * KM2,
                medio_o_mejor_pct=100 * (c >= 2).mean(), medio_o_mejor_km2=(c >= 2).sum() * KM2)
    for k, n in zip([3, 2, 1, 0], cl.NIVELES):
        fila[f"{n}_pct"] = 100 * (c == k).mean()
    fila["cobertura_por_sitio_km2"] = fila["con_cobertura_km2"] / n_sitios if n_sitios else np.nan
    fila["rsrp_media_cubierto_dbm"] = float(np.mean(r[c > 0])) if (c > 0).any() else np.nan
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in fila.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parroquia", choices=["Paccha", "Nulti"])
    parroquia = ap.parse_args().parroquia
    carpeta = PERIURBANAS / parroquia
    poligono = limite(parroquia)
    g, centro = crear_grilla(poligono)
    carpeta.mkdir(parents=True, exist_ok=True)
    g.to_csv(carpeta / "grilla.csv", index=False, encoding="utf-8")
    la, lo, dentro = g.lat.to_numpy(), g.lon.to_numpy(), g.dentro.to_numpy()
    print(f"{parroquia}: centro {centro[0]:.6f}, {centro[1]:.6f}; {dentro.sum()} puntos dentro "
          f"({dentro.sum() * KM2:.2f} km²; polígono {poligono.area / 1e6:.2f} km²)")

    celdas = celdas_modelo()
    recs = pd.concat([pd.read_csv(SESION / f"sitios_recomendados_{op}.csv", encoding="utf-8-sig") for op in OPERADORAS])
    recs = recs[recs.parroquia == parroquia].copy()
    recs["x"], recs["y"] = A_UTM.transform(recs.lon.to_numpy(), recs.lat.to_numpy())
    rb = pd.read_csv(CATASTRO)
    est = cp.estructuras(rb)
    itm = ci.ITM()
    resumen = []
    for op in OPERADORAS:
        t0 = time.time()
        o = cp.OPS[op]
        res = carpeta / o["carpeta"] / "resultados"
        res.mkdir(parents=True, exist_ok=True)
        sitios, revisados = sitios_operadora(op, recs, celdas)
        pd.DataFrame(revisados, columns=["operadora", "id_celda", "recomendado_a", "barrio", "deficit_pct",
                                         "dist_radiobase_m", "pasa_filtro", "dist_sitio_elegido_m", "agregado"]).to_csv(
            res / "sitios_de_otras.csv", index=False, encoding="utf-8")
        if not sitios:
            print(f"  {op}: sin sitios en la parroquia")
            for etapa in ("recomendados", "con_comparticion"):
                resumen.append(indicadores(np.full(len(g), -999.0), dentro, 0, etapa, op))
            continue
        red = dict(ci.RED, f_mhz=o["f_mhz"], **cl.CONFIG_ITM[o["config"]]["cambios"])
        propias = rb[rb.operadora == op]
        cand = est[~est.operadoras.str.contains(op)].copy()
        cand["dist_propia_m"] = cKDTree(propias[["x", "y"]].to_numpy()).query(cand[["x", "y"]].to_numpy())[0]
        cand = cand[cand.dist_propia_m > cp.DIST_MIN_M]
        rel = ci.Relieve(min(la.min(), cand.lat.min()) - 0.01, max(la.max(), cand.lat.max()) + 0.01,
                         min(lo.min(), cand.lon.min()) - 0.01, max(lo.max(), cand.lon.max()) + 0.01)
        cache = {}
        for s in sitios:
            s["senal"] = cp.senal(red, o, s["lat"], s["lon"], la, lo, cache, itm, rel)
            s["cubre_solo_km2"] = round(cubre([s["senal"]], dentro) * KM2, 2)
        inicial = [dict(s) for s in sitios]
        filas, sustituciones, usadas = [], [], set()
        for k, s0 in enumerate(list(sitios)):
            d = np.hypot(cand.x - s0["x"], cand.y - s0["y"])
            cerca = cand[(d < SEPARACION_M).to_numpy()].assign(dist_m=d[d < SEPARACION_M])
            base = cubre([s["senal"] for s in sitios], dentro)
            mejor = None
            for c in cerca.itertuples():
                if c.Index in usadas:
                    continue
                sc = cp.senal(red, o, c.lat, c.lon, la, lo, cache, itm, rel)
                v = cubre([s["senal"] for j, s in enumerate(sitios) if j != k] + [sc], dentro)
                acepta = v >= base
                filas.append(dict(operadora=op, sitio=s0["id_celda"], origen=s0["origen"], barrio=s0["barrio"],
                                  estructura=c.codigos, duenas=c.operadoras, dist_m=round(c.dist_m),
                                  dist_propia_m=round(c.dist_propia_m), cobertura_con_sitio_km2=round(base * KM2, 2),
                                  cobertura_con_estructura_km2=round(v * KM2, 2), sustituye=acepta))
                if acepta and (mejor is None or v > mejor[1]):
                    mejor = (c, v, sc)
            if mejor:
                c, v, sc = mejor
                usadas.add(c.Index)
                sustituciones.append(dict(operadora=op, sitio=s0["id_celda"], origen=s0["origen"], barrio=s0["barrio"],
                                          estructura=c.codigos, duenas=c.operadoras, lat=c.lat, lon=c.lon,
                                          dist_m=round(float(np.hypot(c.x - s0["x"], c.y - s0["y"]))),
                                          cobertura_antes_km2=round(base * KM2, 2),
                                          cobertura_despues_km2=round(v * KM2, 2)))
                sitios[k] = dict(s0, tipo="estructura", estructura=c.codigos, duenas=c.operadoras, lat=c.lat,
                                 lon=c.lon, x=c.x, y=c.y, senal=sc, cubre_solo_km2=round(cubre([sc], dentro) * KM2, 2))
        cols_c = ["operadora", "sitio", "origen", "barrio", "estructura", "duenas", "dist_m", "dist_propia_m",
                  "cobertura_con_sitio_km2", "cobertura_con_estructura_km2", "sustituye"]
        pd.DataFrame(filas, columns=cols_c).to_csv(res / "candidatas.csv", index=False, encoding="utf-8")
        pd.DataFrame(sustituciones).to_csv(res / "sustituciones.csv", index=False, encoding="utf-8")
        quitar = {"senal", "x", "y"}
        pd.DataFrame([{k: v for k, v in s.items() if k not in quitar} for s in inicial]).to_csv(
            res / "sitios_recomendados.csv", index=False, encoding="utf-8")
        pd.DataFrame([{"tipo": s.get("tipo", "nuevo"), **{k: v for k, v in s.items() if k not in quitar | {"tipo"}}}
                      for s in sitios]).to_csv(res / "sitios_final.csv", index=False, encoding="utf-8")
        r0 = np.max([s["senal"] for s in inicial], axis=0)
        r1 = np.max([s["senal"] for s in sitios], axis=0)
        resumen.append(indicadores(r0, dentro, len(inicial), "recomendados", op))
        resumen.append(indicadores(r1, dentro, len(sitios), "con_comparticion", op))
        gpd.GeoDataFrame(g.assign(rsrp_recomendados=r0, rsrp_final=r1, nivel_recomendados=cl.nivel(r0),
                                  nivel_final=cl.nivel(r1)),
                         geometry=gpd.points_from_xy(g.lon, g.lat), crs=4326).to_file(
            res / "puntos.gpkg", layer="puntos", driver="GPKG")
        print(f"  {op}: {len(inicial)} sitios ({sum(s['origen'] == 'compartido' for s in inicial)} compartidos), "
              f"{len(sustituciones)} a estructura existente; {time.time() - t0:.0f} s")
    pd.DataFrame(resumen).to_csv(carpeta / "resumen.csv", index=False, encoding="utf-8")
    print(pd.DataFrame(resumen).drop(columns=["puntos", "area_parroquia_km2"]).to_string(index=False))


if __name__ == "__main__":
    main()
