"""Extrae las radiobases LTE de Claro, Movistar y CNT en las 11 parroquias periurbanas + 5 km (actividad 1.3).

Límites: Puntos de Interes/fuentes/limites/limites_parroquias.gpkg.

Une, por operadora, las dos tablas de los formularios que se reportan a la ARCOTEL:
  - estructuras (1 fila = sitio): coordenadas en grados, minutos y segundos (WGS84),
    cota, altura y tipo de estructura.
      Claro    → CONECEL/Formulario_RNE-1A_ESTRUCTURAS_Junio_2026.xlsx
      Movistar → OTECEL/SMA-RT-008 1 Junio 2026.xlsx
      CNT      → CNT/Estructuras SMA-RT-008 1 4G Abr-Jun2026.xlsx
  - celdas (1 fila = sector × banda): banda, portadoras, MIMO y capacidad.
      Claro    → CONECEL/SMA_RT_008_2_..._2DO_TRIMESTRE_2026_v2.xlsx (hoja LTE)
      Movistar → OTECEL/SMA-RT-008 2 Junio 2026.xlsb
      CNT      → CNT/Radio estaciones base SMA-RT-008.2 4G Abr-Jun2026.xlsx
Solo Claro reporta además azimut, ganancia, altura de antena y potencia por sector
(CONECEL/Formato_RFE-1A Radiobases_Junio_2026_v2.xlsx); se agrega como columnas
propias de Claro y queda vacío para las otras dos.

Salidas (pipeline/00_preparacion/datos/):
  radiobases_lte_periurbanas.gpkg   capa ``sitios`` (1 fila = estructura con LTE, puntos EPSG:32717)
                                    capa ``celdas`` (1 fila = sector LTE, sin geometría)
  radiobases_lte_periurbanas.csv    la capa ``sitios`` en tabla
La columna ``parroquia_zona`` dice en cuál de las 11 parroquias cae el sitio ("fuera" si está en
el margen de 5 km).

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\pipeline\\scripts\\extraer_radiobases_lte.py
"""
import re
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

METODOLOGIA = Path(__file__).resolve().parents[3]
RB = METODOLOGIA / "Ubicaciones de Radiobase"
LIMITES = METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
SALIDA = METODOLOGIA / "pipeline" / "00_preparacion" / "datos" / "radiobases_lte_periurbanas"
MARGEN_M = 5000  # parroquias + 5 km (actividad 1.3)


def leer(ruta, hoja=0):
    motor = "pyxlsb" if ruta.suffix == ".xlsb" else None
    return pd.read_excel(ruta, sheet_name=hoja, header=None, dtype=str, engine=motor)


def num(serie):
    return pd.to_numeric(serie.astype(str).str.replace(",", ".").str.strip(), errors="coerce")


def dms(grados, minutos, segundos, fraccion=None):
    """Grados, minutos y segundos → grados decimales (siempre negativos: S y W).

    En Claro y Movistar los segundos vienen partidos en entero | . | fracción, y la
    fracción perdió los ceros iniciales (error máximo de 1 s ≈ 30 m).
    """
    s = num(segundos)
    if fraccion is not None:
        f = fraccion.astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
        s = s + num(f) / 10 ** f.str.len().clip(lower=1)
    return -(num(grados) + num(minutos) / 60 + s / 3600)


# ---------------------------------------------------------------------------
# Estructuras (sitios)
# ---------------------------------------------------------------------------
def estructuras_claro():
    d = leer(RB / "CONECEL" / "Formulario_RNE-1A_ESTRUCTURAS_Junio_2026.xlsx").iloc[7:]
    d = d[d[1].astype(str).str.match(r"^S\d+$")]      # la columna A viene vacía
    return pd.DataFrame({
        "codigo": d[1], "nombre": d[2], "canton": d[4], "parroquia": d[5],
        "lat": dms(d[8], d[9], d[10], d[12]), "lon": dms(d[14], d[15], d[16], d[18]),
        "tipo_estructura": d[20], "cota_m": num(d[21]), "altura_estructura_m": num(d[22]),
    })


def estructuras_movistar():
    d = leer(RB / "OTECEL" / "SMA-RT-008 1 Junio 2026.xlsx").iloc[5:]
    d = d[d[0].astype(str).str.strip().str.match(r"^S\d+$")]
    return pd.DataFrame({
        "codigo": d[0].str.strip(), "nombre": d[2], "canton": d[4], "parroquia": d[5],
        "lat": dms(d[8], d[9], d[10], d[12]), "lon": dms(d[14], d[15], d[16], d[18]),
        "tipo_estructura": d[20], "cota_m": num(d[21]), "altura_estructura_m": num(d[22]),
    })


def estructuras_cnt():
    d = leer(RB / "CNT" / "Estructuras SMA-RT-008 1 4G Abr-Jun2026.xlsx").iloc[8:]
    d = d[d[0].astype(str).str.strip().str.match(r"^S\d+$")]
    return pd.DataFrame({
        "codigo": d[0].str.strip(), "nombre": d[1], "canton": d[3], "parroquia": d[4],
        "lat": dms(d[7], d[8], d[9]), "lon": dms(d[11], d[12], d[13]),
        "tipo_estructura": d[15], "cota_m": num(d[16]), "altura_estructura_m": num(d[17]),
    })


# ---------------------------------------------------------------------------
# Celdas LTE (sectores)
# ---------------------------------------------------------------------------
def banda_mhz(texto):
    """Normaliza la banda a la frecuencia nominal en MHz (700, 850, 1700, 1900, 2600…).

    Cada operadora la escribe a su modo: '1900', 'AWS-18312', '1700/2100', 'B28'...
    AWS (1700/2100) se guarda como 1700, la frecuencia de subida que da nombre a la banda.
    """
    t = str(texto).upper()
    if "AWS" in t or "1700" in t or "2100" in t:
        return 1700
    for f in (700, 850, 1900, 2600, 3500):
        if str(f) in t:
            return f
    if re.search(r"\bB?28\b", t):
        return 700
    return np.nan


def celdas(ruta, hoja, fila0):
    d = leer(ruta, hoja).iloc[fila0:]
    d = d[d[3].astype(str).str.upper().str.contains("LTE")]
    return pd.DataFrame({
        "codigo": d[9].astype(str).str.strip(), "radiobase": d[1], "banda_texto": d[2],
        "banda_mhz": d[2].map(banda_mhz), "sector": d[4], "cell_id": d[5],
        "portadoras": num(d[6]), "tipo_radiobase": d[7], "capacidad_kbps": num(d[11]),
        "mimo": d[12],
    })


def rfe_claro():
    """Parámetros radioeléctricos por sector de Claro (RFE-1A)."""
    d = leer(RB / "CONECEL" / "Formato_RFE-1A Radiobases_Junio_2026_v2.xlsx").iloc[8:]
    d = d[d[3].astype(str).str.upper().str.contains("LTE")]
    return pd.DataFrame({
        "codigo": d[7].astype(str).str.strip(), "cell_id": d[5], "azimut_deg": num(d[11]),
        "ganancia_dbi": num(d[12]), "altura_antena_m": num(d[13]), "potencia_dbm": num(d[15]),
        "pire_w": num(d[31]),
    })


def main():
    limite = gpd.read_file(LIMITES).to_crs(32717)
    zona = limite.buffer(MARGEN_M).union_all()

    fuentes = {
        "claro": (estructuras_claro(), celdas(
            RB / "CONECEL" / "SMA_RT_008_2_INFORMACION_DE_RADIOBASES_DEL_SMA_EN_OPERACION_2DO_TRIMESTRE_2026_v2.xlsx",
            "SMA-RT-008.2 LTE", 6)),
        "movistar": (estructuras_movistar(), celdas(RB / "OTECEL" / "SMA-RT-008 2 Junio 2026.xlsb", 0, 6)),
        "cnt": (estructuras_cnt(), celdas(RB / "CNT" / "Radio estaciones base SMA-RT-008.2 4G Abr-Jun2026.xlsx", 0, 6)),
    }
    rfe = rfe_claro()

    todos_sitios, todas_celdas = [], []
    for operadora, (est, cel) in fuentes.items():
        est = est.dropna(subset=["lat", "lon"]).drop_duplicates("codigo")
        pts = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est.lon, est.lat), crs=4326).to_crs(32717)
        pts = pts[pts.within(zona)]
        cel = cel[cel.codigo.isin(pts.codigo)].copy()
        if operadora == "claro":
            cel = cel.merge(rfe.drop_duplicates(["codigo", "cell_id"]), on=["codigo", "cell_id"], how="left")
        cel.insert(0, "operadora", operadora)

        sin_banda = cel.loc[cel.banda_mhz.isna(), "banda_texto"].unique()
        if len(sin_banda):
            print(f"  aviso {operadora}: bandas no reconocidas {sin_banda}")

        g = cel.groupby("codigo")
        resumen = pd.DataFrame({
            "n_celdas_lte": g.size(),
            "n_sectores": g.sector.nunique(),
            "bandas_mhz": g.banda_mhz.apply(lambda b: "/".join(str(int(x)) for x in sorted(b.dropna().unique()))),
            "n_bandas": g.banda_mhz.nunique(),
            "banda_min_mhz": g.banda_mhz.min(),
            "portadoras_total": g.portadoras.sum(min_count=1),
            "capacidad_kbps_total": g.capacidad_kbps.sum(min_count=1),
            "mimo": g.mimo.agg(lambda m: "/".join(sorted(m.dropna().astype(str).unique()))),
        })
        if operadora == "claro":
            resumen["altura_antena_m"] = g.altura_antena_m.median()
            resumen["pire_max_w"] = g.pire_w.max()
            resumen["potencia_max_dbm"] = g.potencia_dbm.max()
            resumen["ganancia_max_dbi"] = g.ganancia_dbi.max()
            resumen["azimuts_deg"] = g.azimut_deg.agg(
                lambda a: "/".join(str(int(x)) for x in sorted(a.dropna().unique())))
        sitios = pts.merge(resumen, left_on="codigo", right_index=True, how="inner")  # solo sitios con LTE
        sitios.insert(0, "operadora", operadora)
        union = gpd.sjoin(sitios[["geometry"]], limite[["parroquia", "geometry"]], predicate="within")
        sitios["parroquia_zona"] = union.parroquia.reindex(sitios.index).fillna("fuera")
        dentro = (sitios.parroquia_zona != "fuera").sum()
        print(f"{operadora:<9} estructuras en la zona: {len(pts):>4}  con LTE: {len(sitios):>4}  "
              f"dentro de las parroquias: {dentro:>3}  celdas LTE: {len(cel)}")
        todos_sitios.append(sitios)
        todas_celdas.append(cel)

    sitios = pd.concat(todos_sitios, ignore_index=True)
    sitios["x"], sitios["y"] = sitios.geometry.x.round(1), sitios.geometry.y.round(1)
    sitios = gpd.GeoDataFrame(sitios, geometry="geometry", crs=32717)
    celdas_lte = pd.concat(todas_celdas, ignore_index=True)

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    gpkg = SALIDA.with_suffix(".gpkg")
    gpkg.unlink(missing_ok=True)
    sitios.to_file(gpkg, layer="sitios", driver="GPKG")
    gpd.GeoDataFrame(celdas_lte).to_file(gpkg, layer="celdas", driver="GPKG")
    sitios.drop(columns="geometry").to_csv(SALIDA.with_suffix(".csv"), index=False, encoding="utf-8-sig")
    print(f"\nGuardado en {gpkg.relative_to(METODOLOGIA)} y .csv")


if __name__ == "__main__":
    main()
