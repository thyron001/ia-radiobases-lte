"""Lee los 86 formularios RFE-1A mensuales de CNT (2019–2026) y guarda las celdas de los sitios de la zona de estudio.

CNT no entrega un RFE-1A con toda su red, como Claro: cada mes reporta solo las celdas que agrega, modifica o retira.
Para saber qué azimut tiene declarado una celda hay que recorrer todos los formularios.

Salida: datos/rfe1a_cnt.csv (una fila por celda reportada y formulario, con el archivo, la hoja y la fila de origen).

Uso (desde la raíz del repositorio; tarda unos 8 minutos):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\extraer_rfe.py
"""
import re

import geopandas as gpd
import openpyxl
import pandas as pd

from comun_cnt import CATASTRO, DATOS, RFE, cl

CARPETA = cl.METODOLOGIA / "Ubicaciones de Radiobase" / "CNT" / "Actualizacion de estaciones base RFR_1A"
MES = {m: i + 1 for i, m in enumerate("ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split())}
COL = {"nombre": 1, "banda": 2, "tecnologia": 3, "sector": 4, "cell_id": 5, "codigo": 7, "antena": 10,
       "azimut_deg": 11, "ganancia_dbi": 12, "altura_antena_m": 13, "equipo": 14, "potencia_dbm": 15}


def mes(ruta):
    """«2020-02» a partir del nombre del archivo."""
    m = re.search(r"4G ([A-Z]+) ?(\d+)$", ruta.stem)
    return f"{int(m[2]) if int(m[2]) > 2000 else 2000 + int(m[2])}-{MES[m[1][:3]]:02d}"


def leer(ruta):
    fecha, filas = mes(ruta), []
    for hoja in openpyxl.load_workbook(ruta, read_only=True, data_only=True):
        hoja.reset_dimensions()
        cabecera, vacias = "", 0
        for i, f in enumerate(hoja.iter_rows(values_only=True, max_col=20), 1):
            f = list(f) + [None] * (20 - len(f))
            if i <= 8:
                cabecera += f" {f[COL['azimut_deg']] or ''}"
            if all(v is None for v in f):
                vacias += 1
                if vacias > 300:   # las hojas arrastran miles de filas vacías con formato
                    break
                continue
            vacias = 0
            if re.match(r"^\s*S\d+\s*$", str(f[COL["codigo"]])):
                assert "AZIM" in cabecera.upper(), (ruta.name, hoja.title, cabecera)
                filas.append({"fecha": fecha, "archivo": ruta.name, "hoja": " ".join(hoja.title.split()), "fila": i,
                              **{k: f[c] for k, c in COL.items()}})
    return filas


def main():
    DATOS.mkdir(parents=True, exist_ok=True)
    zona = gpd.read_file(CATASTRO, layer="sitios")
    zona = set(zona[zona.operadora == "cnt"].codigo)
    archivos = sorted(CARPETA.glob("*.xlsx"))
    filas = []
    for k, a in enumerate(archivos, 1):
        filas += leer(a)
        print(f"{k}/{len(archivos)} {a.name}: {len(filas)} filas", flush=True)
    t = pd.DataFrame(filas)
    t["codigo"] = t.codigo.astype(str).str.strip()
    t["cell_id"] = t.cell_id.astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    for c in ("azimut_deg", "ganancia_dbi", "altura_antena_m", "potencia_dbm"):
        t[c] = pd.to_numeric(t[c].astype(str).str.replace(",", "."), errors="coerce")
    total = len(t)
    t = t[t.codigo.isin(zona)].sort_values(["fecha", "archivo", "hoja", "fila"])
    t.to_csv(RFE, index=False, encoding="utf-8")
    print(f"{total} celdas reportadas en {len(archivos)} formularios; {len(t)} de {t.codigo.nunique()} sitios de la "
          f"zona (de {len(zona)}) → {RFE.name}")


if __name__ == "__main__":
    main()
