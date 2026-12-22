"""Cobertura de los sitios del filtro por parroquia en Paccha y Nulti, sin red actual (modelo final, sesión 3).

Grilla e indicadores de Periurbanas/scripts/periurbana.py (100 × 100 puntos cada 150 m; 0,0225 km² por punto). Para cada
operadora se simulan sus sitios en la parroquia y los de otras parroquias a menos de 1,5 km del límite, cada uno en su
celda y sin traslados a estructuras existentes.

Salidas en resultados/<parroquia>/: grilla.csv, resumen.csv, sitios.csv y puntos.gpkg (una capa por operadora).

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Filtro_por_parroquia\\scripts\\periurbanas.py"
"""
import comun_filtro as cf
import geopandas as gpd
import numpy as np
import pandas as pd

cl, ci, pu = cf.cl, cf.ci, cf.pu


def main():
    itm = ci.ITM()
    for parroquia in ["Paccha", "Nulti"]:
        out = cf.RES / parroquia
        out.mkdir(parents=True, exist_ok=True)
        pol = cf.poligono(parroquia)
        g, _ = pu.crear_grilla(pol)
        g.to_csv(out / "grilla.csv", index=False, encoding="utf-8")
        la, lo, dentro = g.lat.to_numpy(), g.lon.to_numpy(), g.dentro.to_numpy()
        gpkg = out / "puntos.gpkg"
        gpkg.unlink(missing_ok=True)
        resumen, sitios = [], []
        for op in cf.OPERADORAS:
            s = cf.sitios_que_afectan(cf.recomendados("S3", op), parroquia, pol)
            rel = cf.relieve(np.r_[la, s.lat], np.r_[lo, s.lon])
            sen = cf.senales(op, s, la, lo, itm, rel, {})
            r = np.max(sen, axis=0) if sen else np.full(len(g), -999.0)
            fila = pu.indicadores(r, dentro, len(s), "filtro_por_parroquia", op)
            fila.update(propios=int((~s.vecino).sum()), vecinos=int(s.vecino.sum()))
            resumen.append(fila)
            for f, x in zip(s.itertuples(), sen):
                sitios.append(dict(operadora=op, id_celda=f.id_celda, parroquia=f.parroquia, vecino=f.vecino,
                                   dist_limite_m=f.dist_limite_m, barrio=f.barrio_cercano, lat=f.lat, lon=f.lon,
                                   prob_sitio=f.prob_sitio, altitud_m=f.altitud_media_m,
                                   pendiente_deg=f.pendiente_media_deg, poblacion_2km=f.poblacion_2km,
                                   compartido_con=f.compartido_con,
                                   cubre_solo_km2=round(int((x[dentro] >= -140).sum()) * cf.KM2_PERI, 2)))
            gpd.GeoDataFrame(g.assign(rsrp=r, nivel=cl.nivel(r)), geometry=gpd.points_from_xy(g.lon, g.lat),
                             crs=4326).to_file(gpkg, layer=op, driver="GPKG")
        pd.DataFrame(resumen).to_csv(out / "resumen.csv", index=False, encoding="utf-8")
        pd.DataFrame(sitios).to_csv(out / "sitios.csv", index=False, encoding="utf-8")
        print(parroquia, f"{dentro.sum()} puntos dentro")
        print(pd.DataFrame(resumen)[["operadora", "propios", "vecinos", "sitios", "con_cobertura_pct",
                                     "con_cobertura_km2", "medio_o_mejor_pct", "cobertura_por_sitio_km2",
                                     "rsrp_media_cubierto_dbm"]].to_string(index=False))
        print(pd.DataFrame(sitios)[["operadora", "id_celda", "parroquia", "vecino", "dist_limite_m", "barrio",
                                    "prob_sitio", "compartido_con", "cubre_solo_km2"]].to_string(index=False))


if __name__ == "__main__":
    main()
