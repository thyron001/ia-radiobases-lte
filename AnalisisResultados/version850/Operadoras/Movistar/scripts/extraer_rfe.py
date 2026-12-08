"""Lee los 80 formularios RFE-1A mensuales de Movistar (2020–2026) y guarda las filas de los sitios de la zona de estudio.

Movistar reporta cada mes solo lo que agrega, modifica o retira, y casi siempre un solo sector por sitio y banda (el A).
Para saber qué azimuts tiene declarados hay que recorrer todos los formularios.

Dos correcciones, que se anotan en la columna ``nota``:
  - Marzo de 2024: todas las filas traen azimut 0. No es una orientación y se deja vacío.
  - Abril de 2024: en varios sitios las columnas de azimut y altura están cruzadas (el mismo «azimut» en todos los sectores
    y una «altura» distinta en cada uno). Se intercambian.

Salidas en datos/:
    rfe1a_movistar.csv   una fila por celda reportada y formulario, con el archivo, la hoja y la fila de origen
    tres_sectores.csv    los sitios de todo el país con el azimut de los tres sectores de una banda, y la menor separación
                         entre ellos (de ahí sale la separación mínima del barrido)

Uso (desde la raíz del repositorio; tarda menos de un minuto):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\Movistar\\scripts\\extraer_rfe.py
"""
import re
import unicodedata

import geopandas as gpd
import openpyxl
import pandas as pd

from comun_movistar import CATASTRO, DATOS, RFE, TRES_SECTORES, cl

CARPETA = cl.METODOLOGIA / "Ubicaciones de Radiobase" / "OTECEL" / "Actualizacion de estaciones base RFR_1A"
MES = {m: i + 1 for i, m in enumerate("ENERO FEBRERO MARZO ABRIL MAYO JUNIO JULIO AGOSTO SEPTIEMBRE OCTUBRE NOVIEMBRE "
                                      "DICIEMBRE".split())}
COL = {"nombre": 1, "banda": 2, "tecnologia": 3, "sector": 4, "cell_id": 5, "codigo": 7, "antena": 10,
       "azimut_deg": 11, "ganancia_dbi": 12, "altura_antena_m": 13, "equipo": 14, "potencia_dbm": 15}


def mayusculas(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t)) if unicodedata.category(c) != "Mn").upper()


def mes(ruta):
    """«2026-02» a partir del nombre del archivo."""
    return f"{re.match(r'20\d\d', ruta.name)[0]}-{next(n for m, n in MES.items() if m in mayusculas(ruta.stem)):02d}"


def leer(ruta):
    fecha, filas = mes(ruta), []
    for hoja in openpyxl.load_workbook(ruta, data_only=True):
        cabecera = ""
        for i, f in enumerate(hoja.iter_rows(values_only=True, max_col=20), 1):
            f = list(f) + [None] * (20 - len(f))
            if i <= 8:
                cabecera += f" {f[COL['azimut_deg']] or ''}"
            if re.match(r"^\s*S\d+\s*$", str(f[COL["codigo"]])):
                assert "AZIM" in mayusculas(cabecera), (ruta.name, hoja.title, cabecera)
                filas.append({"fecha": fecha, "archivo": ruta.name, "hoja": " ".join(hoja.title.split()), "fila": i,
                              **{k: f[c] for k, c in COL.items()}})
    return filas


def corregir(t):
    t["nota"] = ""
    q = (t.fecha == "2024-03") & t.azimut_deg.notna()
    assert (t.azimut_deg[q] == 0).all()
    t.loc[q, "nota"], t.loc[q, "azimut_deg"] = "azimut 0 en todo el formulario", float("nan")
    q = (t.fecha == "2024-04") & t.azimut_deg.notna() & ~t.hoja.str.startswith("DECREMENTO")
    for _, g in t[q].groupby("codigo"):
        if g.azimut_deg.nunique() == 1 and (g.altura_antena_m.nunique() > 1 or g.altura_antena_m.max() > 100):
            t.loc[g.index, ["azimut_deg", "altura_antena_m"]] = g[["altura_antena_m", "azimut_deg"]].values
            t.loc[g.index, "nota"] = "azimut y altura cruzados en el formulario"
    return t


def tres_sectores(t):
    """Sitios con azimut en los sectores A, B y C de una misma tecnología y banda (el último declarado de cada uno)."""
    t = t.assign(letra=t.sector.astype(str).str.strip().str[-1], azimut_deg=t.azimut_deg % 360)
    t = t[t.letra.isin(list("ABC"))].sort_values("fecha", kind="stable")
    q = t.groupby(["codigo", "tecnologia", "banda", "letra"]).azimut_deg.last().unstack().dropna()
    q["separacion_min_deg"] = [min(b - a for a, b in zip(x, x[1:] + [x[0] + 360])) for x in map(sorted, q[list("ABC")].values.tolist())]
    return q.reset_index().drop_duplicates(["codigo", "A", "B", "C"]).sort_values(["separacion_min_deg", "codigo"])


def main():
    DATOS.mkdir(parents=True, exist_ok=True)
    zona = gpd.read_file(CATASTRO, layer="sitios")
    zona = set(zona[zona.operadora == "movistar"].codigo)
    archivos = sorted(CARPETA.glob("*.xlsx"), key=mes)
    meses = [mes(a) for a in archivos]
    assert meses == [str(x) for x in pd.period_range(meses[0], meses[-1], freq="M")], "falta algún mes"
    filas = []
    for k, a in enumerate(archivos, 1):
        filas += leer(a)
        print(f"{k}/{len(archivos)} {a.name}: {len(filas)} filas", flush=True)
    t = pd.DataFrame(filas)
    t["codigo"] = t.codigo.astype(str).str.strip()
    t["cell_id"] = t.cell_id.astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    for c in ("azimut_deg", "ganancia_dbi", "altura_antena_m", "potencia_dbm"):
        t[c] = pd.to_numeric(t[c].astype(str).str.replace(",", "."), errors="coerce")
    t = corregir(t)
    con = t[t.azimut_deg.notna() & ~t.hoja.str.startswith("DECREMENTO") & t.sector.notna()]
    n = con.groupby(["codigo", "banda", "tecnologia"]).sector.nunique()
    print(f"\n{len(t)} filas en {len(archivos)} formularios ({meses[0]} a {meses[-1]}); con azimut, desde "
          f"{con.fecha.min()}. Sectores declarados por sitio y banda: {n.value_counts().to_dict()}")
    x = tres_sectores(con)
    x.to_csv(TRES_SECTORES, index=False, encoding="utf-8")
    m = x.groupby("codigo").separacion_min_deg.min()
    print(f"Sitios del país con los tres sectores declarados: {len(m)}; separados 60° o más: {(m >= 60).sum()}")
    t = t[t.codigo.isin(zona)].sort_values(["fecha", "archivo", "hoja", "fila"])
    t.to_csv(RFE, index=False, encoding="utf-8")
    print(f"{len(t)} filas de {t.codigo.nunique()} sitios de la zona (de {len(zona)}) → {RFE.name}")


if __name__ == "__main__":
    main()
