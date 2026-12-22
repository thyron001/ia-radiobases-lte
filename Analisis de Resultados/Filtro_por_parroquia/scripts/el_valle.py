"""Comparación B en la parroquia El Valle con los sitios del filtro por parroquia (sesiones 2 a 5, tres operadoras).

Red actual: la RSRP calibrada de cada operadora en los 1908 puntos de El Valle (Operadoras/, igual que antes).
Red ampliada: la red actual más los sitios recomendados a la operadora en El Valle y los de otras parroquias a menos de
1,5 km del límite. Cada sitio se simula en su celda (sin traslados), con la antena típica de la operadora, tres sectores
a 0, 120 y 240°, la herramienta en Python y la pérdida fija de la operadora. Áreas con 0,0222 km² por punto, como en
los reportes de El Valle.

Salidas en resultados/el_valle/: indicadores.csv, sitios.csv y puntos.gpkg (una capa por sesión y operadora).

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Filtro_por_parroquia\\scripts\\el_valle.py"
"""
import time

import comun_filtro as cf
import geopandas as gpd
import numpy as np
import pandas as pd

cl, ci = cf.cl, cf.ci


def main():
    out = cf.RES / "el_valle"
    out.mkdir(parents=True, exist_ok=True)
    pol = cf.poligono("El Valle")
    itm = ci.ITM()
    filas, sitios_todos = [], []
    gpkg = out / "puntos.gpkg"
    gpkg.unlink(missing_ok=True)
    for op in cf.OPERADORAS:
        p = cf.puntos_el_valle(op)
        la, lo, a = p.lat.to_numpy(), p.lon.to_numpy(), p.rsrp_A.to_numpy()
        cache = {}
        for ses in cf.SESIONES:
            t0 = time.time()
            s = cf.sitios_que_afectan(cf.recomendados(ses, op), "El Valle", pol)
            rel = cf.relieve(np.r_[la, s.lat], np.r_[lo, s.lon])
            sen = cf.senales(op, s, la, lo, itm, rel, cache)
            b = np.maximum(a, np.max(sen, axis=0)) if sen else a
            ind = cf.indicadores_b(a, b, len(s), cf.KM2_VALLE)
            filas.append(dict(sesion=ses, operadora=op, propios=int((~s.vecino).sum()), vecinos=int(s.vecino.sum()),
                              **ind))
            for r, x in zip(s.itertuples(), sen):
                otros = [v for v in sen if v is not x]
                sin = np.maximum(a, np.max(otros, axis=0)) if otros else a
                sitios_todos.append(dict(sesion=ses, operadora=op, id_celda=r.id_celda, parroquia=r.parroquia,
                                         vecino=r.vecino, dist_limite_m=r.dist_limite_m, barrio=r.barrio_cercano,
                                         lat=r.lat, lon=r.lon, x=r.x, y=r.y, prob_sitio=r.prob_sitio,
                                         altitud_m=r.altitud_media_m, pendiente_deg=r.pendiente_media_deg,
                                         poblacion_2km=r.poblacion_2km, compartido_con=r.compartido_con,
                                         aporte_km2=(cl.codigo(b) > cl.codigo(sin)).sum() * cf.KM2_VALLE))
            ca, cb = cl.codigo(a), cl.codigo(b)
            gpd.GeoDataFrame(p.assign(rsrp_B=b, nivel_A=cl.nivel(a), nivel_B=cl.nivel(b), sube=cb > ca),
                             geometry="geometry").to_file(gpkg, layer=f"{ses}_{op}", driver="GPKG")
            print(f"{op} {ses}: {len(s)} sitios ({int(s.vecino.sum())} vecinos), sube {ind['sube_km2']:.1f} km² "
                  f"({time.time() - t0:.0f} s)", flush=True)
    ind = pd.DataFrame(filas)
    ind.round(3).to_csv(out / "indicadores.csv", index=False, encoding="utf-8")
    pd.DataFrame(sitios_todos).round(3).to_csv(out / "sitios.csv", index=False, encoding="utf-8")
    print(ind.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
