"""Red LTE de Movistar, azimuts declarados y unidades de los Escenarios A y B a 700 MHz.

Banda: los tres sitios LTE de Movistar en El Valle tienen 700 y 1900 MHz. Se usa 700 MHz porque es la única con la antena
del sector A declarada en los tres sitios y la de mayor alcance.

Escenario A: S2021, S3017 y S3430, con tres sectores a 700 MHz cada uno. El azimut del sector A es el que Movistar declaró
en el RFE-1A (mismo Cell ID). Ningún formulario trae los de B y C: quedan vacíos y los busca barrido.py. La ganancia, la
altura y la potencia de B y C se suponen iguales a las de A, que es el único sector declarado.

Escenarios B: A más los sitios recomendados para Movistar en El Valle por cada sesión (sitios_recomendados_movistar.csv),
con la configuración típica de Movistar a 700 MHz en la parroquia.

Red completa (solo para red_completa.py): los sectores exteriores de 700 y 1900 MHz de todos los sitios de la zona (las 11
parroquias y 5 km alrededor). Las dos portadoras de 1900 MHz son el mismo sector físico y se cuentan una vez. Si un sector
no tiene antena declarada se toma, en este orden, la del mismo sector en la otra banda o la de otro sector del sitio; el
azimut que falta se marca como supuesto y se reparte por igual alrededor del que sí se conoce.

S148 CUENCA_TURI, a 110 m de El Valle, necesita una corrección. Sus coordenadas caen en la ladera del cerro, a 2792 m en el
relieve, pero el catastro le da una cota de 2832 m, la de la cima, a unos 120 m. Con las coordenadas tal cual, el cerro le
tapa El Valle. Se usa la cota del catastro: la diferencia se suma a la altura de la antena.

Salidas en resultados/red/: azimuts_declarados.csv, unidades_A.csv, unidades_S2…S5.csv (solo los sectores nuevos) y
unidades_red.csv.

Uso: Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\definir_escenarios.py
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from comun_movistar import (BANDA_MHZ, CATASTRO, ESCENARIOS, FRECUENCIA_MHZ, PASO_AZ, REC_ALTURA_M, REC_AZIMUTS,
                            REC_GANANCIA_DBI, REC_POTENCIA_DBM, RES_RED, RFE, SESIONES, SITIOS, ci, cl)

ANTENA = ["antena", "azimut_deg", "ganancia_dbi", "altura_antena_m", "potencia_dbm"]
TURI = "S148"
ALTURA_MIN_M = 15.0        # mediana de la antena declarada en las estructuras de hasta 12 m (mástiles sobre azoteas)


def clave(sitio, altura, f):
    return f"{sitio}|{altura:g}|{f:g}"


def red():
    """Una fila por celda LTE de Movistar en la zona, con su antena si algún RFE-1A trae su Cell ID."""
    s = gpd.read_file(CATASTRO, layer="sitios")
    c = gpd.read_file(CATASTRO, layer="celdas")
    s = s[s.operadora == "movistar"].set_index("codigo")
    c = c[c.operadora == "movistar"].copy()
    c["cell_id"] = c.cell_id.astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    r = pd.read_csv(RFE, dtype={"cell_id": str})
    r = r[r.azimut_deg.notna() & ~r.hoja.str.startswith("DECREMENTO")].sort_values(["fecha", "fila"], kind="stable")
    r["azimut_deg"] %= 360
    r = r.drop_duplicates("cell_id", keep="last").set_index("cell_id")
    d = c[["codigo", "banda_mhz", "sector", "cell_id"]].rename(columns={"codigo": "sitio"})
    d.insert(1, "nombre", d.sitio.map(s.nombre))
    d.insert(2, "parroquia", d.sitio.map(s.parroquia_zona))
    for x in ("fecha", "archivo", "hoja", "fila", *ANTENA):
        d[f"{x}_rfe" if x not in ANTENA else x] = d.cell_id.map(r[x])
    for x in ("lat", "lon", "altura_estructura_m", "cota_m", "tipo_estructura"):
        d[x] = d.sitio.map(s[x])
    return d.sort_values(["sitio", "banda_mhz", "sector"])


def unidades(d, f_mhz):
    d = d.copy()
    d["f_mhz"] = f_mhz
    d["clave"] = [clave(s, h, f) for s, h, f in zip(d.sitio, d.altura_antena_m, d.f_mhz)]
    return d


def recomendados(sesion):
    s = pd.read_csv(cl.METODOLOGIA / "pipeline" / sesion / "salidas" / "sitios_recomendados_movistar.csv")
    s = s[s.parroquia == "El Valle"]
    return pd.DataFrame([{"unidad": f"R{r.id_celda} {az:03d}", "sitio": f"R{r.id_celda}", "origen": "recomendado",
                          "rango": r.rango, "barrio": r.barrio_cercano, "lat": r.lat, "lon": r.lon,
                          "altura_antena_m": REC_ALTURA_M, "azimut_deg": float(az), "ganancia_dbi": REC_GANANCIA_DBI,
                          "potencia_dbm": REC_POTENCIA_DBM} for r in s.itertuples() for az in REC_AZIMUTS])


def red_completa(d):
    """Sectores exteriores de 700 y 1900 MHz, con la antena declarada o la más cercana a ella."""
    d = d[~d.tipo_estructura.str.contains("indoor", case=False) & d.sector.str[-1].isin(list("ABCD"))].copy()
    d["letra"] = d.sector.str[-1]
    gan = d[d.antena.notna()].groupby(["antena", "banda_mhz"]).ganancia_dbi.median()
    tipica = d.groupby("banda_mhz")[["ganancia_dbi", "potencia_dbm"]].agg(lambda x: x.mode()[0])
    filas = []
    for (s, b), q in d.groupby(["sitio", "banda_mhz"]):
        letras = sorted(q.letra.unique())
        dec = d[(d.sitio == s) & d.azimut_deg.notna()]                       # todo lo declarado en el sitio
        prop, otra = dec[dec.banda_mhz == b], dec[dec.banda_mhz != b]
        ref = prop if len(prop) else otra
        az = {**otra.groupby("letra").azimut_deg.first(), **prop.groupby("letra").azimut_deg.first()}
        giro = 360 / len(letras)
        conocida = next((x for x in letras if x in az), None)
        cero = az[conocida] - giro * letras.index(conocida) if conocida else 0.0
        f = q.iloc[0]
        g = ref.ganancia_dbi.iloc[0] if len(prop) else gan.get((ref.antena.iloc[0], b), np.nan) if len(ref) else np.nan
        for k, x in enumerate(letras):
            filas.append({"unidad": f"{s} {b} {x}", "sitio": s, "nombre": f.nombre, "parroquia": f.parroquia, "banda_mhz": b,
                          "sector": x, "azimut": "declarado" if x in set(prop.letra) else "otra_banda" if x in az else
                          "supuesto", "azimut_deg": az.get(x, (cero + giro * k) % 360),
                          "ganancia_dbi": tipica.ganancia_dbi[b] if np.isnan(g) else g,
                          "potencia_dbm": prop.potencia_dbm.iloc[0] if len(prop) else tipica.potencia_dbm[b],
                          "altura_antena_m": ref.altura_antena_m.iloc[0] if len(ref) else
                          max(f.altura_estructura_m, ALTURA_MIN_M), "cota_m": f.cota_m, "lat": f.lat, "lon": f.lon})
    n = pd.DataFrame(filas)
    t = n[n.sitio == TURI].iloc[0]
    suelo = float(ci.Relieve(t.lat, t.lat, t.lon, t.lon).elevacion([t.lat], [t.lon])[0])
    n.loc[n.sitio == TURI, "altura_antena_m"] += round(t.cota_m - suelo, 1)
    print(f"{TURI}: relieve {suelo:.0f} m, catastro {t.cota_m:.0f} m → antena a {t.altura_antena_m + t.cota_m - suelo:.1f} m "
          "sobre el relieve")
    return unidades(n, n.banda_mhz.map(FRECUENCIA_MHZ))


def main():
    RES_RED.mkdir(parents=True, exist_ok=True)
    d = red()
    d.to_csv(RES_RED / "azimuts_declarados.csv", index=False, encoding="utf-8")
    v = d[d.parroquia == "El Valle"]
    assert sorted(v.sitio.unique()) == SITIOS
    print(v.groupby(["sitio", "banda_mhz"]).agg(celdas=("cell_id", "size"), con_azimut=("azimut_deg", "count")).to_string())
    print(v[v.azimut_deg.notna()][["sitio", "nombre", "banda_mhz", "sector", "cell_id", "fecha_rfe", "fila_rfe", *ANTENA]]
          .to_string(index=False), "\n")

    a = v[v.banda_mhz == BANDA_MHZ].copy()
    assert (a.azimut_deg.notna() == a.sector.str.endswith("A")).all() and (a.azimut_deg.dropna() % PASO_AZ == 0).all()
    a["declarado"] = a.azimut_deg.notna()
    ant = ["ganancia_dbi", "altura_antena_m", "potencia_dbm"]
    a[ant] = a.groupby("sitio")[ant].transform("first")
    s = a.drop_duplicates("sitio")
    assert (s.ganancia_dbi.mode()[0], s.altura_antena_m.median(), s.potencia_dbm.mode()[0]) == \
        (REC_GANANCIA_DBI, REC_ALTURA_M, REC_POTENCIA_DBM)
    a = unidades(a.assign(origen="movistar", unidad=a.sitio + " " + a.sector), FRECUENCIA_MHZ[BANDA_MHZ])
    a[["unidad", "sitio", "sector", "origen", "cell_id", "declarado", "fecha_rfe", "lat", "lon", "altura_antena_m",
       "azimut_deg", "ganancia_dbi", "potencia_dbm", "f_mhz", "clave"]].to_csv(RES_RED / "unidades_A.csv", index=False,
                                                                              encoding="utf-8")
    nuevos = {}
    for x in SESIONES:
        r = unidades(recomendados(ESCENARIOS[x]["sesion"]), FRECUENCIA_MHZ[BANDA_MHZ])
        r.to_csv(RES_RED / f"unidades_{x}.csv", index=False, encoding="utf-8")
        nuevos[x] = set(r.sitio)
        print(f"{x}: {len(nuevos[x])} sitios nuevos: {', '.join(r.sitio.unique())}")
    print("Sesiones contenidas en otra:", [f"{x} en {y}" for x in SESIONES for y in SESIONES
                                           if x != y and nuevos[x] <= nuevos[y]], "\n")

    n = red_completa(d)
    n.to_csv(RES_RED / "unidades_red.csv", index=False, encoding="utf-8")
    print(f"Red completa: {n.sitio.nunique()} sitios y {len(n)} sectores\n",
          n.groupby(["banda_mhz", "azimut"]).agg(sitios=("sitio", "nunique"), sectores=("sitio", "size")).to_string())


if __name__ == "__main__":
    main()
