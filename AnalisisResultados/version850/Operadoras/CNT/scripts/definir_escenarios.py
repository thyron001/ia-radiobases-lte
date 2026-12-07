"""Red LTE de CNT, azimuts declarados y unidades de los Escenarios A y B a 700 MHz.

Azimuts: cada sitio y banda del catastro (junio de 2026) se busca en todos los RFE-1A de CNT (extraer_rfe.py):
    actual            el RFE-1A trae el azimut de las celdas actuales (mismo Cell ID)
    cellid_anterior   el RFE-1A trae el azimut del mismo sitio y la misma banda, pero con otros Cell ID
    sin_reporte       ningún RFE-1A trae el sitio en esa banda

Un Cell ID anterior no indica que las antenas hayan cambiado: CNT renumeró las celdas de 700 MHz, que antes terminaban en
1, 2 y 3 como las de AWS y ahora terminan en 7, 8 y 9. El script comprueba que todas cambiaron en +6.

Escenario A: los dos sitios LTE de CNT en El Valle, S1913 y S1391, con sus celdas de 700 MHz (su única banda) y los
azimuts que CNT declaró: los de S1913 en diciembre de 2020 y los de S1391 en febrero de 2020, con los Cell ID anteriores.

Escenarios B: A más los sitios recomendados para CNT en El Valle por cada sesión (sitios_recomendados_cnt.csv), con la
configuración típica de CNT en la parroquia.

Salidas en resultados/red/: azimuts_declarados.csv, unidades_A.csv, unidades_S2…S5.csv (solo los sectores nuevos) y
unidades_red.csv (todas las celdas LTE de CNT de la zona).

Uso: Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\definir_escenarios.py
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from comun_cnt import (BANDA_MHZ, BARRIDO, CATASTRO, ESCENARIOS, FIJO, FRECUENCIA_MHZ, PASO_AZ, REC_ALTURA_M,
                       REC_AZIMUTS, REC_GANANCIA_DBI, REC_POTENCIA_DBM, RES_RED, RFE, SEP_MIN, SESIONES, cl)

ANTENA = ["azimut_deg", "ganancia_dbi", "altura_antena_m", "potencia_dbm"]


def banda(t):
    return 1700 if any(x in str(t) for x in ("1700", "2100", "AWS")) else 700 if "700" in str(t) else np.nan


def clave(sitio, altura, f):
    return f"{sitio}|{altura:g}|{f:g}"


def red():
    """Una fila por celda LTE de CNT, con su antena si algún RFE-1A la trae."""
    s = gpd.read_file(CATASTRO, layer="sitios")
    c = gpd.read_file(CATASTRO, layer="celdas")
    s = s[s.operadora == "cnt"].set_index("codigo")
    c = c[c.operadora == "cnt"].copy()
    c["cell_id"] = c.cell_id.astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    r = pd.read_csv(RFE, dtype={"cell_id": str})
    r["banda_mhz"] = r.banda.map(banda)
    r = r[r.azimut_deg.notna() & ~r.hoja.str.startswith("DECREMENTO")].sort_values("fecha", kind="stable")
    filas = []
    for (cod, b), q in c.sort_values("cell_id").groupby(["codigo", "banda_mhz"]):
        u = r[(r.codigo == cod) & (r.banda_mhz == b)]
        a = u[u.cell_id.isin(q.cell_id)].drop_duplicates("cell_id", keep="last").sort_values("cell_id")
        if len(a) == len(q):
            tipo = "actual"
        elif len(u):
            assert a.empty, f"{cod} {b}: solo una parte de las celdas actuales tiene azimut"
            a = u[u.fecha == u.fecha.max()].drop_duplicates("cell_id", keep="last").sort_values("cell_id")
            assert len(a) == len(q), f"{cod} {b}: el RFE-1A anterior tiene otro número de sectores"
            tipo = "cellid_anterior"
        else:
            tipo = "sin_reporte"
        for k, x in enumerate(q.itertuples()):
            z = a.iloc[k] if len(a) else {}
            filas.append({"sitio": cod, "nombre": s.nombre[cod], "parroquia": s.parroquia_zona[cod],
                          "banda_mhz": int(b), "sector": x.sector, "cell_id": x.cell_id, "azimut": tipo,
                          "cell_id_rfe": z.get("cell_id"), "fecha_rfe": z.get("fecha"),
                          "archivo_rfe": z.get("archivo"), **{v: z.get(v, np.nan) for v in ANTENA},
                          "lat": s.lat[cod], "lon": s.lon[cod], "altura_estructura_m": s.altura_estructura_m[cod]})
    return pd.DataFrame(filas)


def unidades(d, f_mhz):
    d = d.copy()
    d["f_mhz"] = f_mhz
    d["clave"] = [clave(s, h, f) for s, h, f in zip(d.sitio, d.altura_antena_m, d.f_mhz)]
    return d


def recomendados(sesion):
    s = pd.read_csv(cl.METODOLOGIA / "pipeline" / sesion / "salidas" / "sitios_recomendados_cnt.csv")
    s = s[s.parroquia == "El Valle"]
    return pd.DataFrame([{"unidad": f"R{r.id_celda} {az:03d}", "sitio": f"R{r.id_celda}", "origen": "recomendado",
                          "rango": r.rango, "barrio": r.barrio_cercano, "lat": r.lat, "lon": r.lon,
                          "altura_antena_m": REC_ALTURA_M, "azimut_deg": float(az), "ganancia_dbi": REC_GANANCIA_DBI,
                          "potencia_dbm": REC_POTENCIA_DBM} for r in s.itertuples() for az in REC_AZIMUTS])


def main():
    RES_RED.mkdir(parents=True, exist_ok=True)
    d = red()
    d.to_csv(RES_RED / "azimuts_declarados.csv", index=False, encoding="utf-8")
    print(d.groupby(["banda_mhz", "azimut"]).agg(sitios=("sitio", "nunique"), celdas=("sitio", "size")).to_string())
    v = d[d.parroquia == "El Valle"]
    print(v[["sitio", "nombre", "banda_mhz", "sector", "cell_id", "azimut", "cell_id_rfe", "fecha_rfe", *ANTENA]]
          .to_string(index=False), "\n")

    # El paso y la separación mínima del barrido salen de lo que CNT reporta en la zona.
    con = d[d.azimut_deg.notna()]
    sep = [min(np.diff([*sorted(x.azimut_deg), min(x.azimut_deg) + 360])) for _, x in
           con.groupby(["sitio", "banda_mhz"]) if len(x) == 3]
    assert (con.azimut_deg % PASO_AZ == 0).all() and min(sep) == SEP_MIN
    print(f"Azimuts múltiplos de {PASO_AZ}° en las {len(con)} celdas con azimut; separación mínima entre sectores "
          f"{min(sep):.0f}° (mediana {np.median(sep):.0f}°) en {len(sep)} sitios de tres sectores")

    # Los Cell ID anteriores son una renumeración: +6 en todas las celdas.
    ant = d[d.azimut == "cellid_anterior"]
    assert (ant.cell_id.astype(int) - ant.cell_id_rfe.astype(int) == 6).all()
    print(f"Cell ID anterior: {len(ant)} celdas de {ant.sitio.nunique()} sitios, todas con +6")
    print(pd.crosstab(d.banda_mhz, d.cell_id.astype(int) % 10).to_string())

    assert set(v.sitio) == {FIJO, BARRIDO} and set(v.banda_mhz) == {BANDA_MHZ} and v.azimut_deg.notna().all()
    a = v.assign(origen="cnt", unidad=v.sitio + " " + v.sector)
    cols = ["unidad", "sitio", "origen", "cell_id", "cell_id_rfe", "fecha_rfe", "lat", "lon", "altura_antena_m",
            "azimut_deg", "ganancia_dbi", "potencia_dbm", "f_mhz", "clave"]
    a = unidades(a, FRECUENCIA_MHZ[BANDA_MHZ])[cols]
    a.to_csv(RES_RED / "unidades_A.csv", index=False, encoding="utf-8")
    for s in SESIONES:
        r = unidades(recomendados(ESCENARIOS[s]["sesion"]), FRECUENCIA_MHZ[BANDA_MHZ])
        r.to_csv(RES_RED / f"unidades_{s}.csv", index=False, encoding="utf-8")
        print(f"{s}: {r.sitio.nunique()} sitios nuevos: {', '.join(r.sitio.unique())}")

    # Red completa. Donde no hay RFE-1A se supone la antena típica de CNT en la banda y la altura de la estructura.
    tip = con.groupby("banda_mhz")[["ganancia_dbi", "potencia_dbm"]].agg(lambda x: x.mode()[0])
    n = d.copy()
    n["supuesta"] = n.azimut_deg.isna()
    for x in ("ganancia_dbi", "potencia_dbm"):
        n[x] = n[x].fillna(n.banda_mhz.map(tip[x]))
    n["altura_antena_m"] = n.altura_antena_m.fillna(n.altura_estructura_m)
    n["unidad"] = n.sitio + " " + n.banda_mhz.astype(str) + " " + n.sector
    n = unidades(n, n.banda_mhz.map(FRECUENCIA_MHZ))
    n.to_csv(RES_RED / "unidades_red.csv", index=False, encoding="utf-8")
    print(f"Red completa: {n.sitio.nunique()} sitios, {len(n)} celdas; {n.supuesta.sum()} sin azimut en ningún RFE-1A")


if __name__ == "__main__":
    main()
