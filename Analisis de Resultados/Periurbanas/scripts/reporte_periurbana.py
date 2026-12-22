"""Figuras y reporte en PDF de una parroquia periurbana, a partir de lo que escribe periurbana.py.

Uso (desde la raíz del repositorio, después de periurbana.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\Periurbanas\\scripts\\reporte_periurbana.py" Paccha
"""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LightSource  # noqa: E402
from pyproj import Transformer  # noqa: E402

PERIURBANAS = Path(__file__).resolve().parents[1]
ANALISIS = PERIURBANAS.parent
sys.path += [str(ANALISIS / "scripts"), str(ANALISIS / "herramienta_itm" / "scripts"),
             str(ANALISIS / "Comparticion" / "scripts"), str(PERIURBANAS / "scripts")]
import cobertura_itm as ci  # noqa: E402
import comparticion as cp  # noqa: E402
import figuras_comun as fc  # noqa: E402
from figuras_comun import Line2D, Patch, plt  # noqa: E402
import periurbana as pu  # noqa: E402
from reporte_comun import (A4, ANCHO, Image, KeepTogether, P, SimpleDocTemplate, Spacer, caja, cm, lista,  # noqa: E402
                           num, tabla)

NOMBRE = {"claro": "Claro", "cnt": "CNT", "movistar": "Movistar"}
BANDA = {"claro": "850 MHz", "cnt": "700 MHz", "movistar": "700 MHz"}
CONFIG = {"sin_vertical": "como Radio Mobile, sin diagrama vertical", "mdvar2": "como Radio Mobile, en modo móvil"}
A_UTM = Transformer.from_crs(4326, 32717, always_xy=True)


def sombra(caja_utm, paso=30.0):
    x0, y0, x1, y1 = caja_utm
    xs, ys = np.arange(x0, x1, paso), np.arange(y1, y0, -paso)
    xx, yy = np.meshgrid(xs, ys)
    lon, lat = Transformer.from_crs(32717, 4326, always_xy=True).transform(xx, yy)
    rel = ci.Relieve(lat.min(), lat.max(), lon.min(), lon.max())
    z = rel.elevacion(lat.ravel(), lon.ravel()).reshape(xx.shape)
    return LightSource(azdeg=315, altdeg=40).hillshade(z, vert_exag=2, dx=paso, dy=paso), (x0, x1, y0, y1)


def mapa(ax, d, op, etapa, titulo):
    ax.imshow(d["sombra"], extent=d["ext"], cmap="gray", vmin=0, vmax=1.15, alpha=0.55, zorder=0)
    g = d["puntos"][op]
    r = g[f"rsrp_{etapa}"].to_numpy().copy()
    r[~g.dentro.to_numpy()] = np.nan
    z = fc.clase(r).reshape(pu.N_LADO, pu.N_LADO)
    z[np.isnan(z)] = 3
    h = pu.PASO_M / 2
    ax.imshow(z, extent=(g.x.min() - h, g.x.max() + h, g.y.min() - h, g.y.max() + h), cmap=fc.CMAP_NIVEL,
              vmin=-0.5, vmax=3.5, interpolation="nearest", alpha=0.85, zorder=2)
    gpd.GeoSeries([d["poligono"]]).boundary.plot(ax=ax, color=fc.TINTA, linewidth=1.1, zorder=5)
    rec = d["recomendados"][op]
    fin = d["final"][op]
    for s in rec.itertuples():
        x, y = A_UTM.transform(s.lon, s.lat)
        ax.scatter(x, y, s=46, marker="o", facecolor="white" if s.origen == "compartido" else fc.TINTA,
                   edgecolor=fc.TINTA, linewidth=1.2, zorder=7)
        ax.annotate(f"{s.id_celda}", (x, y), xytext=(5, 5), textcoords="offset points", fontsize=7, zorder=8)
    if etapa == "final":
        for s in fin[fin.tipo == "estructura"].itertuples():
            x0, y0 = A_UTM.transform(s.lon, s.lat)
            o = rec[rec.id_celda == s.id_celda].iloc[0]
            x1, y1 = A_UTM.transform(o.lon, o.lat)
            ax.annotate("", (x0, y0), (x1, y1), arrowprops=dict(arrowstyle="->", color="#c2185b", lw=1.2), zorder=7)
            ax.scatter(x0, y0, s=70, marker="^", facecolor="#c2185b", edgecolor="white", linewidth=0.8, zorder=8)
            ax.annotate(s.estructura, (x0, y0), xytext=(5, -10), textcoords="offset points", fontsize=7,
                        color="#c2185b", zorder=8)
    x0, y0, x1, y1 = d["poligono"].bounds
    ax.set_xlim(x0 - 700, x1 + 700)
    ax.set_ylim(y0 - 700, y1 + 700)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#d6d5d0")
    fc.titulo(ax, titulo)


def leyenda(fig, con_estructura):
    h = [Patch(facecolor=fc.COLOR_NIVEL[n], label=fc.ETIQUETA_NIVEL[n]) for n in ("alta", "media", "baja")]
    h += [Line2D([], [], marker="o", ls="", color=fc.TINTA, label="Sitio recomendado a la operadora"),
          Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=fc.TINTA,
                 label="Sitio recomendado a otra operadora")]
    if con_estructura:
        h.append(Line2D([], [], marker="^", ls="", color="#c2185b", label="Estructura existente que lo sustituye"))
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.02))


def figuras(d, carpeta):
    figs = carpeta / "reporte" / "figuras"
    figs.mkdir(parents=True, exist_ok=True)
    ops = [op for op in pu.OPERADORAS if len(d["recomendados"][op])]
    cambia = [op for op in ops if (d["final"][op].tipo == "estructura").any()]
    salida = {}
    fig, axs = plt.subplots(1, len(ops), figsize=(4.2 * len(ops), 4.4))
    axs = np.atleast_1d(axs)
    for ax, op in zip(axs, ops):
        mapa(ax, d, op, "recomendados", f"{NOMBRE[op]} ({BANDA[op]})")
    leyenda(fig, False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(figs / "fig01_recomendados.png")
    plt.close(fig)
    salida["recomendados"] = figs / "fig01_recomendados.png"
    if cambia:
        fig, axs = plt.subplots(len(cambia), 2, figsize=(8.4, 3.3 * len(cambia) + 0.6), squeeze=False)
        for fila, op in zip(axs, cambia):
            mapa(fila[0], d, op, "recomendados", f"{NOMBRE[op]}: sitios recomendados")
            mapa(fila[1], d, op, "final", f"{NOMBRE[op]}: con compartición")
        leyenda(fig, True)
        fig.tight_layout(rect=(0, 0.09, 1, 1))
        fig.savefig(figs / "fig02_comparticion.png")
        plt.close(fig)
        salida["comparticion"] = figs / "fig02_comparticion.png"
    return salida


def imagen(ruta, pie, ancho=ANCHO):
    from PIL import Image as PIL
    w, h = PIL.open(ruta).size
    return KeepTogether([Image(str(ruta), width=ancho, height=ancho * h / w), P(pie, "pie")])


def contenido(parroquia, d, figs):
    res = d["resumen"]
    n_pts, area = int(res.puntos.iloc[0]), float(res.area_parroquia_km2.iloc[0])
    ops = [op for op in pu.OPERADORAS if len(d["recomendados"][op])]
    sin = [op for op in pu.OPERADORAS if op not in ops]
    hay_estr = any((d["final"][op].tipo == "estructura").any() for op in ops)
    fin = res[res.etapa == "con_comparticion"].set_index("operadora")
    ini = res[res.etapa == "recomendados"].set_index("operadora")

    hall = []
    for op in ops:
        a, b = ini.loc[op], fin.loc[op]
        t = (f"<b>{NOMBRE[op]}:</b> {int(a.sitios)} sitio{'s' if a.sitios != 1 else ''} cubre{'n' if a.sitios != 1 else ''} "
             f"el {num(a.con_cobertura_pct)} % de la parroquia ({num(a.con_cobertura_km2, 2)} km²) y el "
             f"{num(a.medio_o_mejor_pct)} % queda con nivel medio o mejor.")
        if abs(b.con_cobertura_km2 - a.con_cobertura_km2) > 1e-9:
            t += (f" Con la compartición, la cobertura pasa a {num(b.con_cobertura_pct)} % "
                  f"({num(b.con_cobertura_km2, 2)} km²).")
        hall.append(t)
    for op in sin:
        hall.append(f"<b>{NOMBRE[op]}:</b> el modelo final no le recomienda sitios en {parroquia}, y ningún sitio de "
                    "las otras operadoras pasa su filtro.")

    h = [P(f"Sitios recomendados en {parroquia}", "titulo"),
         P("Cobertura simulada de los sitios del modelo final (sesión 3), sin red actual, y compartición de "
           "infraestructura", "subtitulo"), Spacer(1, 6), caja(hall)]

    h += [P("1. Planteamiento", "h1"),
          P(f"Se evalúa la cobertura que darían, por sí solos, los sitios que el modelo final recomienda en la parroquia "
            f"{parroquia}. A diferencia de El Valle, no se simula la red actual: la parroquia se toma como si no tuviera "
            "cobertura. Por eso no hay comparación con la cobertura declarada ni recalibración, y los indicadores miden la "
            "cobertura propia de los sitios, no la mejora sobre la red existente."),
          lista([
              f"<b>Puntos:</b> una grilla propia con el diseño de la de El Valle (100 × 100 puntos cada 150 m), centrada en "
              f"el centro del rectángulo que encierra la parroquia. Dentro del límite quedan {n_pts} puntos, que suman "
              f"{num(area, 2)} km² a 0,0225 km² por punto.",
              "<b>Simulación:</b> la herramienta en Python (ITM de NTIA) con el relieve Copernicus GLO-30. Cada operadora "
              "usa la banda, la configuración de ITM, la pérdida fija y la antena típica de El Valle. Tres sectores a 0, "
              "120 y 240°; en cada punto cuenta el sector con más señal.",
              "<b>Sitios:</b> los recomendados a la operadora en la parroquia y los recomendados a otra operadora que pasan "
              "el filtro del modelo para ella (déficit propio en al menos la mitad de la celda y más de 1 km a sus "
              "radiobases). Un sitio a menos de 1,5 km de otro ya elegido se toma como el mismo.",
              "<b>Compartición:</b> estructuras de otra operadora, sin radiobase de la operadora y a más de 1 km de todas "
              "las suyas, a menos de 1,5 km del sitio. La estructura lo sustituye si el área con cobertura de la parroquia "
              "no disminuye.",
          ])]
    filas = [["Operadora", "Banda (MHz simulados)", "Configuración de ITM", "Pérdida fija", "Antena"]]
    for op in pu.OPERADORAS:
        o = cp.OPS[op]
        filas.append([NOMBRE[op], f"{BANDA[op]} ({num(o['f_mhz'])})", CONFIG[o["config"]], f"{num(o['perdida'], 0)} dB",
                      f"{num(o['ganancia'])} dBi, {num(o['altura'], 0)} m, {num(o['potencia'])} dBm"])
    h.append(tabla(filas, [2.0 * cm, 3.0 * cm, 4.6 * cm, 2.0 * cm, ANCHO - 11.6 * cm],
                   "Tabla 1. Condiciones de simulación, las de cada operadora en El Valle."))

    h.append(P("2. Sitios", "h1"))
    filas = [["Operadora", "Celda", "Barrio", "Recomendado a", "Probabilidad", "Cobertura sola (km²)"]]
    for op in ops:
        for s in d["recomendados"][op].itertuples():
            filas.append([NOMBRE[op], s.id_celda, s.barrio, NOMBRE[s.recomendado_a], num(s.prob_sitio, 3),
                          num(s.cubre_solo_km2, 2)])
    h.append(tabla(filas, [2.2 * cm, 1.6 * cm, 3.4 * cm, 2.6 * cm, 2.4 * cm, ANCHO - 12.2 * cm],
                   "Tabla 2. Sitios simulados por operadora. «Cobertura sola» es el área de la parroquia que cubre el "
                   "sitio por sí mismo."))
    filas = [["Operadora", "Celda", "Recomendado a", "Déficit propio (%)", "A sus radiobases (m)", "Pasa el filtro",
              "Al sitio ya elegido (m)", "Se agrega"]]
    for op in pu.OPERADORAS:
        for s in d["otras"][op].itertuples():
            filas.append([NOMBRE[op], s.id_celda, NOMBRE[s.recomendado_a], num(s.deficit_pct, 0),
                          f"{s.dist_radiobase_m:.0f}", "Sí" if s.pasa_filtro else "No",
                          "—" if pd.isna(s.dist_sitio_elegido_m) else f"{s.dist_sitio_elegido_m:.0f}",
                          "Sí" if s.agregado else "No"])
    h.append(tabla(filas, [2.0 * cm, 1.4 * cm, 2.2 * cm, 2.0 * cm, 2.2 * cm, 1.6 * cm, 2.2 * cm, ANCHO - 13.6 * cm],
                   "Tabla 3. Sitios recomendados a otra operadora: si pasan el filtro del modelo para cada una y si se "
                   "agregan."))
    h.append(imagen(figs["recomendados"], f"Figura 1. Cobertura simulada de los sitios recomendados en {parroquia}, "
                                          "antes de la compartición. Solo se muestra dentro del límite de la parroquia."))

    h.append(P("3. Compartición", "h1"))
    filas = [["Operadora", "Sitio", "Estructura", "Dueñas", "Distancia (m)", "Cobertura con el sitio (km²)",
              "Con la estructura (km²)", "Sustituye"]]
    for op in pu.OPERADORAS:
        for c in d["candidatas"][op].itertuples():
            filas.append([NOMBRE[op], c.sitio, c.estructura, c.duenas.replace("cnt", "CNT").replace("claro", "Claro")
                          .replace("movistar", "Movistar").replace("/", " y "), f"{c.dist_m:.0f}",
                          num(c.cobertura_con_sitio_km2, 2), num(c.cobertura_con_estructura_km2, 2),
                          "Sí" if c.sustituye else "No"])
    if len(filas) > 1:
        h.append(tabla(filas, [1.9 * cm, 1.3 * cm, 2.2 * cm, 2.4 * cm, 1.8 * cm, 2.4 * cm, 2.3 * cm,
                               ANCHO - 14.3 * cm],
                       "Tabla 4. Estructuras existentes a menos de 1,5 km de cada sitio. Si varias sustituyen al mismo "
                       "sitio, se elige la de mayor cobertura."))
    else:
        h.append(P("Ningún sitio tiene una estructura candidata a menos de 1,5 km."))
    if hay_estr:
        h.append(imagen(figs["comparticion"], "Figura 2. Cobertura con los sitios recomendados y con la compartición. "
                                              "La flecha va del sitio recomendado a la estructura que lo sustituye."))
    else:
        h.append(P("Ninguna estructura mantiene la cobertura de su sitio, así que los sitios recomendados no cambian."))

    h.append(P("4. Indicadores", "h1"))
    filas = [["", *[NOMBRE[op] for op in pu.OPERADORAS]]]

    def fila(nombre, col, d_=1, etapa=fin):
        return [nombre, *[("—" if etapa.loc[op].sitios == 0 and col not in ("sitios",) else
                           (f"{int(etapa.loc[op][col])}" if col == "sitios" else num(etapa.loc[op][col], d_)))
                          for op in pu.OPERADORAS]]
    filas += [fila("Sitios", "sitios"), fila("Con cobertura, sitios recomendados (%)", "con_cobertura_pct", etapa=ini),
              fila("Con cobertura, con compartición (%)", "con_cobertura_pct"),
              fila("Con cobertura (km²)", "con_cobertura_km2", 2), fila("Nivel medio o mejor (%)", "medio_o_mejor_pct"),
              fila("Nivel alto (%)", "alta_pct"), fila("Nivel medio (%)", "media_pct"),
              fila("Nivel bajo (%)", "baja_pct"), fila("Sin cobertura (%)", "sin_pct"),
              fila("Cobertura por sitio (km²)", "cobertura_por_sitio_km2", 2),
              fila("RSRP media donde hay cobertura (dBm)", "rsrp_media_cubierto_dbm")]
    h.append(tabla(filas, [6.4 * cm, *[(ANCHO - 6.4 * cm) / 3] * 3],
                   "Tabla 5. Indicadores en la parroquia, con la compartición salvo donde se indica. Las áreas cuentan "
                   "0,0225 km² por punto."))

    h += [P("5. Supuestos y límites", "h1"), lista([
        "La red actual no se simula. El modelo eligió los sitios con el déficit de la cobertura declarada, que incluye las "
        "radiobases vecinas, así que la cobertura de la Tabla 5 es la propia de los sitios y no la mejora real.",
        "No hay comparación con lo declarado: la configuración de ITM y la pérdida fija son las calibradas en El Valle "
        "para cada operadora, y se suponen válidas aquí.",
        "Los sitios recomendados y las estructuras usan la antena típica de la operadora en El Valle, sin inclinación, y "
        "sectores a 0, 120 y 240°.",
        "No hay mediciones de campo: lo simulado es el resultado de un modelo.",
    ])]
    return h


def pie_pagina(c, doc):
    c.saveState()
    c.setFont("DV", 7.5)
    c.setFillGray(0.4)
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.restoreState()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parroquia", choices=["Paccha", "Nulti"])
    parroquia = ap.parse_args().parroquia
    carpeta = PERIURBANAS / parroquia
    poligono = pu.limite(parroquia)
    d = {"poligono": poligono, "resumen": pd.read_csv(carpeta / "resumen.csv"),
         "puntos": {}, "recomendados": {}, "final": {}, "candidatas": {}, "otras": {}}
    g = pd.read_csv(carpeta / "grilla.csv")
    x0, y0, x1, y1 = poligono.bounds
    d["sombra"], d["ext"] = sombra((x0 - 1000, y0 - 1000, x1 + 1000, y1 + 1000))
    for op in pu.OPERADORAS:
        res = carpeta / cp.OPS[op]["carpeta"] / "resultados"
        vacio = pd.DataFrame()
        d["otras"][op] = pd.read_csv(res / "sitios_de_otras.csv")
        if (res / "sitios_recomendados.csv").exists():
            d["recomendados"][op] = pd.read_csv(res / "sitios_recomendados.csv")
            d["final"][op] = pd.read_csv(res / "sitios_final.csv")
            d["candidatas"][op] = pd.read_csv(res / "candidatas.csv")
            p = gpd.read_file(res / "puntos.gpkg")
            d["puntos"][op] = g.assign(rsrp_recomendados=p.rsrp_recomendados.to_numpy(),
                                       rsrp_final=p.rsrp_final.to_numpy())
        else:
            d["recomendados"][op] = d["final"][op] = d["candidatas"][op] = vacio
    figs = figuras(d, carpeta)
    salida = carpeta / f"Reporte_{parroquia}.pdf"
    SimpleDocTemplate(str(salida), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm, topMargin=2 * cm,
                      bottomMargin=2.2 * cm, title=f"Sitios recomendados en {parroquia}",
                      author="Análisis de resultados").build(contenido(parroquia, d, figs), onFirstPage=pie_pagina,
                                                            onLaterPages=pie_pagina)
    print(f"Reporte: {salida}")


if __name__ == "__main__":
    main()
