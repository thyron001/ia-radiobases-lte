"""Reporte único en PDF del análisis de cobertura LTE de Claro a 850 MHz en El Valle.

Un solo documento con todo el procedimiento: los escenarios, las dos herramientas (Radio Mobile y Python con ITM),
la Comparación A (lo declarado por Claro, Radio Mobile y Python), la Comparación B (sitios recomendados), la
estabilidad y la extensión a la red LTE completa de Claro.

Primero genera las figuras (figuras.py) y luego arma el PDF con reportlab. Todas las cifras se leen de los CSV de
resultados/.

Salida: AnalisisResultados/version850/Reporte_Analisis_850MHz.pdf

Uso (desde la raíz del repositorio, con un Python que tenga geopandas, matplotlib y reportlab):
    python AnalisisResultados\\version850\\scripts\\reporte_pdf.py
"""
import json
import sys
from pathlib import Path

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, ListFlowable, ListItem, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figuras  # noqa: E402
from comun import (CONFIG_ITM, ESCENARIOS, RES_A, RES_B, RES_C, RES_E, RES_RED, SESIONES, SIMULACIONES, V850,  # noqa: E402
                   unidades)

SALIDA = V850 / "Reporte_Analisis_850MHz.pdf"
FIG = figuras.FIG
FECHA = "2 de diciembre de 2026"
NOMBRE_ESC = {k: v["nombre"] for k, v in ESCENARIOS.items()}

# ---------------------------------------------------------------- estilos
TTF = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", TTF / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", TTF / "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", TTF / "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

TINTA, TINTA2, LINEA, FONDO = colors.HexColor("#0b0b0b"), colors.HexColor("#52514e"), \
    colors.HexColor("#d6d5d0"), colors.HexColor("#f3f2ee")
AZUL = colors.HexColor("#104281")
E = {
    "titulo": ParagraphStyle("titulo", fontName="DVB", fontSize=19, leading=24, textColor=TINTA, spaceAfter=6),
    "subtitulo": ParagraphStyle("subtitulo", fontName="DV", fontSize=11, leading=15, textColor=TINTA2, spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=13, leading=17, textColor=AZUL, spaceBefore=14, spaceAfter=6,
                         keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=10.5, leading=14, textColor=TINTA, spaceBefore=9, spaceAfter=4,
                         keepWithNext=1),
    "p": ParagraphStyle("p", fontName="DV", fontSize=9.2, leading=13.4, textColor=TINTA, alignment=TA_JUSTIFY,
                        spaceAfter=5),
    "pie": ParagraphStyle("pie", fontName="DVI", fontSize=8, leading=10.5, textColor=TINTA2, spaceBefore=3,
                          spaceAfter=9),
    "celda": ParagraphStyle("celda", fontName="DV", fontSize=8, leading=10, textColor=TINTA),
    "celdab": ParagraphStyle("celdab", fontName="DVB", fontSize=8, leading=10, textColor=TINTA),
    "caja": ParagraphStyle("caja", fontName="DV", fontSize=9.2, leading=13.4, textColor=TINTA),
}
ANCHO = A4[0] - 4.2 * cm


def P(t, e="p"):
    if e == "h1":
        k = KeepTogether([CondPageBreak(7 * cm), Paragraph(t, E[e])])
        k.keepWithNext = 1
        return k
    p = Paragraph(t, E[e])
    if e == "h2":
        p.keepWithNext = 1
    return p


def lista(items):
    return ListFlowable([ListItem(P(t), leftIndent=12, value="•") for t in items], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontName="DV", bulletFontSize=8)


def figura(nombre, pie, ancho=ANCHO):
    from PIL import Image as PILImage
    w, h = PILImage.open(FIG / nombre).size
    return KeepTogether([Image(str(FIG / nombre), width=ancho, height=ancho * h / w), P(pie, "pie")])


def tabla(filas, anchos, pie=None):
    datos = [[Paragraph(str(c), E["celdab" if i == 0 else "celda"]) for c in f] for i, f in enumerate(filas)]
    t = Table(datos, colWidths=anchos, repeatRows=1, hAlign="LEFT")
    estilo = [("LINEBELOW", (0, 0), (-1, 0), 0.8, TINTA), ("LINEBELOW", (0, -1), (-1, -1), 0.6, LINEA),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3),
              ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 4),
              ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    estilo += [("LINEBELOW", (0, i), (-1, i), 0.3, LINEA) for i in range(1, len(filas) - 1)]
    t.setStyle(TableStyle(estilo))
    return KeepTogether([t, P(pie, "pie")] if pie else [t, Spacer(1, 8)])


def caja(textos):
    t = Table([[[P(x, "caja") for x in textos]]], colWidths=[ANCHO])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FONDO), ("LINEBEFORE", (0, 0), (0, -1), 2.5, AZUL),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


def pie_pagina(c, doc):
    c.saveState()
    c.setFont("DV", 7.5)
    c.setFillColor(TINTA2)
    c.drawString(2.1 * cm, 1.2 * cm, "Cobertura LTE de Claro a 850 MHz en El Valle: Radio Mobile y Python (ITM)")
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.setStrokeColor(LINEA)
    c.line(2.1 * cm, 1.5 * cm, A4[0] - 2.1 * cm, 1.5 * cm)
    c.restoreState()


def num(x, d=1):
    v = 0.0 if abs(x) < 0.5 * 10 ** -d else x
    return f"{v:.{d}f}".replace("-", "−").replace(".", ",")


def num_ic(x, d=1):
    """Como num, pero con más decimales si el extremo de un intervalo redondea a 0 sin serlo."""
    while x != 0 and abs(x) < 0.5 * 10 ** -d and d < 4:
        d += 1
    return num(x, d)


def k2(x):
    return num(x, 2)


def pct_dif(a, b):
    return 100 * (b - a) / a


NOMBRE_METRICA = {"coincidencia_nivel_pct": "Coincidencia de nivel (%)", "kappa_nivel": "Kappa de nivel",
                  "kappa_ponderado": "Kappa ponderado", "coincidencia_cobertura_pct": "Coincidencia de cobertura (%)",
                  "spearman": "Spearman"}
RESULTADO = {"favorece_itm": "favorece a Python", "favorece_rm": "favorece a Radio Mobile", "incluye_0": "incluye el 0",
             "favorece_red_completa": "favorece a la red completa", "favorece_850": "favorece a los 3 sitios"}


def fmt_metrica(k, v):
    return num(v, 1) if k.endswith("_pct") else k2(v)


def minus(v):
    """Pone en minúscula la primera letra, salvo que empiece con un nombre propio."""
    return v if v.startswith(("Radio", "Python")) else v[0].lower() + v[1:]


def frase_orden(o):
    for s in SESIONES:
        o = o.replace(s, s[1:])
    return o


# ---------------------------------------------------------------- contenido
def contenido():
    ua = unidades("A")
    conf = pd.read_csv(RES_A / "configuraciones_itm.csv").set_index("configuracion")
    elegida = conf.index[conf.elegida][0]
    par = json.loads((SIMULACIONES / f"itm_{elegida}" / "parametros.json").read_text(encoding="utf-8"))
    cal = pd.read_csv(RES_A / "calibracion.csv").set_index("herramienta").perdida_extra_db
    res = pd.read_csv(RES_A / "resumen.csv")
    niv = pd.read_csv(RES_A / "niveles_por_zona.csv")
    ac = pd.read_csv(RES_A / "acuerdo_herramientas.csv").set_index("zona")
    inter = pd.read_csv(RES_A / "intervalos.csv")
    difs = pd.read_csv(RES_A / "diferencias.csv")
    ver = pd.read_csv(RES_A / "veredicto.csv")
    servidor = pd.read_csv(RES_A / "mejor_servidor.csv", index_col=0).pct_el_valle
    grilla_rm = pd.read_csv(RES_A / "grilla_rm.csv")
    rb = pd.read_csv(RES_B / "resumen.csv")
    am = pd.read_csv(RES_B / "acuerdo_mejora.csv").set_index("sesion")
    rk = pd.read_csv(RES_B / "ranking.csv")
    mapas = pd.read_csv(RES_E / "mapas.csv")
    tramos = pd.read_csv(RES_E / "tramos.csv")
    orp = pd.read_csv(RES_E / "orden_por_perdida.csv")
    import geopandas as gpd
    puntos = gpd.read_file(RES_A / "puntos_A.gpkg", ignore_geometry=True)

    r = {(f.herramienta, f.etapa, f.zona): f for f in res.itertuples()}
    n = {(f.zona, f.fuente): f for f in niv.itertuples()}
    b = {(f.herramienta, f.sesion): f for f in rb.itertuples()}
    cv = {(f.mapa, f.metrica): f for f in inter.itertuples()}
    ev, td = ac.loc["el_valle"], ac.loc["toda"]
    principal = ver[ver.principal].iloc[0]
    v_otros = ver[(ver.comparacion == "itm − rm")].set_index("bloque_m").veredicto
    d1 = difs[difs.bloque_m == 1000].set_index(["comparacion", "metrica"])
    sin_error = mapas[mapas.error_db == 0].set_index("mapa")
    ref = tramos.orden_referencia.iloc[0]
    ultima = ref.split(" > ")[-1]
    # Tramos extremos con al menos 10 mapas (los de menos mapas no dan un porcentaje confiable).
    t_bajo, t_alto = tramos[tramos.mapas >= 10].iloc[0], tramos[tramos.mapas >= 10].iloc[-1]
    orden_rm = rk[(rk.metrica == "sube_de_nivel_km2") & (rk.herramienta == "rm")].orden.iloc[0]
    orden_itm = rk[(rk.metrica == "sube_de_nivel_km2") & (rk.herramienta == "itm")].orden.iloc[0]
    mismo_orden = all(rk[rk.metrica == m].orden.nunique() == 1 for m in rk.metrica.unique())
    dif_sube = [pct_dif(b["rm", s].sube_de_nivel_km2, b["itm", s].sube_de_nivel_km2) for s in SESIONES]
    primera = ref.split(" > ")[0]
    ref_s = ref.split(" > ")
    cambio_arriba = (mapas.orden == " > ".join([ref_s[1], ref_s[0]] + ref_s[2:])).mean()
    cambio_abajo = (mapas.orden == " > ".join(ref_s[:2] + [ref_s[3], ref_s[2]])).mean()
    por_sitio = rk[rk.metrica == "sube_de_nivel_km2_por_sitio"].set_index("herramienta").orden
    sitios_ses = {}
    for s in SESIONES:
        for x in unidades(s).query("origen != 'claro'").sitio.unique():
            sitios_ses.setdefault(x.lstrip("R"), []).append(s[1:])
    compartidos = "; ".join(f"{x} está en las sesiones {' y '.join(v)}" for x, v in sitios_ses.items() if len(v) > 1)
    compartidos = f" ({compartidos})" if compartidos else ""
    valle_pts = int(puntos.el_valle.sum())
    tres_pts = int((puntos.el_valle & puntos.tres_sitios).sum())
    nombre_conf = {c: f.nombre for c, f in conf.iterrows()}

    # red completa
    RA, RBc, REc = RES_C / "comparacion_A", RES_C / "comparacion_B", RES_C / "estabilidad"
    sitios_red = pd.read_csv(RES_RED / "sitios.csv")
    ua_red = pd.read_csv(RES_RED / "unidades_red_A.csv")
    sin_rfe = len(pd.read_csv(RES_RED / "celdas_sin_rfe.csv"))
    altura0 = len(pd.read_csv(RES_RED / "celdas_altura_cero.csv"))
    cal_red = pd.read_csv(RA / "calibracion.csv").set_index("mapa").perdida_db
    res_red = pd.read_csv(RA / "resumen.csv")
    rr = {(f.mapa, f.zona): f for f in res_red.itertuples()}
    inter_red = {(f.mapa, f.metrica): f for f in pd.read_csv(RA / "intervalos.csv").itertuples()}
    difs_red = pd.read_csv(RA / "diferencias.csv")
    ver_red = pd.read_csv(RA / "veredicto.csv")
    ver_red_p = ver_red[ver_red.principal].set_index("comparacion").veredicto
    banda = pd.read_csv(RA / "banda_mejor_servidor.csv").query("zona == 'el_valle'").set_index("banda_mhz").pct
    sitio_red = pd.read_csv(RA / "sitio_mejor_servidor.csv", index_col=0).pct_el_valle
    tres_red = sitio_red.reindex(["S1394", "S2680", "S3825"]).fillna(0).sum()
    rbr = pd.read_csv(RBc / "resumen.csv").set_index("sesion")
    mapas_red = pd.read_csv(REc / "mapas.csv")
    tramos_red = pd.read_csv(REc / "tramos.csv")
    orp_red = pd.read_csv(REc / "orden_por_perdida.csv")
    deg_red = mapas_red[mapas_red.mapa.str.startswith("red_completa_error")]
    o_red = rbr.orden_sube.iloc[0]
    cambian_red = [s for s, x in zip(ref.split(" > "), o_red.split(" > ")) if s != x]

    def veredicto_texto(v):
        return {"Radio Mobile se parece más a lo declarado": "Radio Mobile se parece más a lo declarado",
                "Python (ITM) se parece más a lo declarado": "Python se parece más a lo declarado"}.get(v, v)

    h = []
    # ---------------------------------------------------------------- portada y resumen
    h += [P("Cobertura LTE de Claro a 850 MHz en El Valle", "titulo"),
          P("Radio Mobile y Python (ITM) frente a lo declarado por Claro, mejora con los sitios recomendados por "
            "las sesiones 2, 3, 4 y 5, estabilidad de los resultados y extensión a la red LTE completa", "subtitulo"),
          P(f"Reporte de proceso y resultados · {FECHA}", "subtitulo"), Spacer(1, 8)]
    v_red_itm, v_red_rm = ver_red_p.get("red_completa − itm", ""), ver_red_p.get("red_completa − rm", "")
    h += [caja([
        "<b>Resumen</b>",
        "Se simuló la red LTE de Claro en El Valle a <b>850 MHz</b>, la banda que tienen los tres sitios de la "
        "parroquia (S1394, S2680 y S3825), con dos herramientas: <b>Radio Mobile</b> y una herramienta en "
        "<b>Python</b> que llama al modelo Longley-Rice (ITM) de NTIA. Las dos usan los mismos sectores, el mismo "
        f"relieve y los mismos 10 000 puntos, y se calibran con la misma regla en El Valle. De seis configuraciones "
        f"de Python se eligió la que más se parece a lo declarado ({nombre_conf[elegida].lower()}).",
        f"<b>Comparación A.</b> Calibradas, las dos reproducen lo declarado con un acuerdo moderado: kappa de "
        f"{k2(cv['rm', 'kappa_nivel'].valor)} con Radio Mobile y {k2(cv['itm', 'kappa_nivel'].valor)} con Python, "
        f"y {num(cv['rm', 'coincidencia_cobertura_pct'].valor)} % y {num(cv['itm', 'coincidencia_cobertura_pct'].valor)} % "
        f"de coincidencia en dónde hay cobertura (validación cruzada). Con la regla fijada de antemano el veredicto "
        f"es <b>{minus(veredicto_texto(principal.veredicto))}</b> "
        f"({principal.metricas_a_favor_rm if 'Radio' in principal.veredicto else principal.metricas_a_favor_itm} de "
        f"5 métricas). Entre sí, las dos dan casi el mismo mapa (correlación {k2(ev.pearson)} en El Valle).",
        f"<b>Comparación B.</b> Cada herramienta compara su B con su propio A. "
        + (f"Las dos dan el mismo orden de las sesiones en todos los indicadores: {frase_orden(orden_rm)} por "
           f"área que sube de nivel. " if mismo_orden else
           f"Por área que sube de nivel, Radio Mobile da {frase_orden(orden_rm)} y Python {frase_orden(orden_itm)}. ")
        + f"La sesión {primera[1]} da la mayor mejora ({num(b['rm', primera].sube_de_nivel_km2)} y "
          f"{num(b['itm', primera].sube_de_nivel_km2)} km² suben de nivel). El área que sube difiere entre las dos "
          f"herramientas hasta un {max(abs(x) for x in dif_sube):.0f} %, y mejoran los mismos lugares (kappa "
          f"{k2(am.kappa_sube.min())} a {k2(am.kappa_sube.max())}).",
        f"<b>Estabilidad.</b> Con {len(mapas)} mapas de A de distinta calidad, la sesión {ultima[1]} queda última en "
        f"el {100 * mapas.ultima_igual.mean():.0f} % de los mapas y el orden completo {frase_orden(ref)} aparece en "
        f"el {100 * mapas.orden_referencia.mean():.0f} %: del {t_bajo.pct_orden_referencia:.0f} % con kappa "
        f"{figuras.etiqueta_tramo(t_bajo.tramo_kappa)} al {t_alto.pct_orden_referencia:.0f} % con kappa "
        f"{figuras.etiqueta_tramo(t_alto.tramo_kappa)}.",
        f"<b>Red completa.</b> Con las {len(ua_red)} celdas LTE de Claro de {ua_red.sitio.nunique()} sitios (todas "
        f"las bandas), el mapa frente a lo declarado da kappa {k2(inter_red['red_completa', 'kappa_nivel'].valor)} "
        f"(frente a {k2(inter_red['itm', 'kappa_nivel'].valor)} y {k2(inter_red['rm', 'kappa_nivel'].valor)} de los "
        f"tres sitios a 850 MHz): <b>{v_red_itm}</b> frente a Python y <b>{v_red_rm}</b> frente a Radio Mobile. La "
        f"mejora de la cobertura LTE total con los sitios recomendados da el orden {frase_orden(rbr.orden_sube.iloc[0])}.",
    ])]

    # ---------------------------------------------------------------- 1. planteamiento
    h += [P("1. Planteamiento", "h1"),
          P("La cobertura declarada por Claro describe solo la situación actual y no se puede volver a calcular con "
            "sitios nuevos. Para medir qué aportan los sitios recomendados hace falta una herramienta que calcule "
            "los dos escenarios con el mismo modelo: el actual (A) y el actual más los recomendados (B). Así la "
            "diferencia entre B y A se debe solo a los sitios nuevos."),
          P("Se usan dos herramientas: Radio Mobile, de uso extendido pero manual, y una herramienta en Python que "
            "calcula lo mismo de forma automática. Ninguna reproduce exactamente lo declarado, así que la pregunta "
            "no es solo si coinciden entre sí, sino también si la conclusión sobre las sesiones depende de qué tan "
            "bueno sea el mapa de partida. El análisis tiene cuatro partes:"),
          lista(["<b>Comparación A (escenario actual).</b> Lo declarado por Claro frente a Radio Mobile, lo declarado "
                 "frente a Python, y las dos herramientas entre sí. Cada una entra con su mejor versión y se calibra "
                 "con la misma regla; se decide con intervalos de confianza si alguna se parece más a lo declarado.",
                 "<b>Comparación B (sitios recomendados).</b> Cada herramienta compara su Escenario B con <i>su "
                 "propio</i> Escenario A, con su propia calibración. Luego se comparan las dos mejoras: cuánto mejora "
                 "cada sesión, en qué orden quedan y si mejoran los mismos lugares.",
                 "<b>Estabilidad.</b> Se repite la Comparación B con cientos de mapas de A de calidad distinta, para "
                 "ver si el orden se mantiene a medida que el mapa se parece más a lo declarado.",
                 "<b>Extensión a la red completa.</b> Se repiten las tres partes con todas las celdas LTE de Claro "
                 "(todas las bandas y los sitios vecinos), solo con Python, para ver si una red más completa se "
                 "parece más a lo declarado y si cambia la mejora."]),
          P("Restar a cada B su propio A es lo que hace justa la Comparación B. Si se usara lo declarado como base, o "
            "el A de la otra herramienta, la diferencia mezclaría el efecto de los sitios nuevos con el error propio "
            "de cada modelo. Con su propio A, ese error afecta por igual a los dos escenarios y en gran parte se "
            "cancela."),
          figura("fig01_procedimiento.png",
                 "Figura 1. Procedimiento. Las dos herramientas reciben las mismas entradas y pasan por la misma "
                 "calibración antes de las comparaciones; la extensión repite el análisis con la red completa.",
                 ANCHO * 0.97)]

    # ---------------------------------------------------------------- 2. banda, zona y escenarios
    h += [P("2. Banda, zona de estudio y escenarios", "h1"),
          P("2.1 Por qué 850 MHz", "h2"),
          P("En El Valle hay tres sitios LTE de Claro. Según el formulario RFE-1A de CONECEL (junio de 2026), solo "
            "dos bandas están en los tres: 850 MHz (banda 5) y AWS (banda 4). La de 700 MHz falta en S3825. Se "
            "eligió 850 MHz porque es la banda que más sirve a la parroquia: en la red completa de Claro es la del "
            f"mejor servidor en el {num(banda.get(850, 0), 0)} % de El Valle, frente al {num(banda.get(1700, 0), 0)} % "
            "de AWS (sección 7). Además, al tener los tres sitios, la red simulada cubre toda la parroquia y lo "
            "declarado se puede comparar en El Valle completo, sin una zona de control."),
          tabla([["Sitio", "Nombre", "700 MHz", "850 MHz", "AWS", "1900 MHz"],
                 *[[s, nm, *["sí" if str(bb) in str(sitios_red.set_index("sitio").loc[s, "bandas"]).split("/")
                            else "—" for bb in (700, 850, 1700, 1900)]]
                   for s, nm in (("S1394", "VALLEAZUAY"), ("S2680", "ELAGUACATE"), ("S3825", "ELVALLE"))]],
                [2.0 * cm, 3.2 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm],
                "Tabla 1. Bandas LTE de los tres sitios de Claro en El Valle (SMA-RT-008.2 y RFE-1A de CONECEL).")]
    h += [figura("fig02_zona.png",
                 "Figura 2. El Valle sobre el relieve. Triángulos: sitios de Claro con 850 MHz. Estrellas: sitios "
                 f"recomendados por sesión{compartidos}. Línea discontinua: la parte de la "
                 "grilla más cercana a uno de los tres sitios que a cualquier otro sitio de Claro. Línea punteada: "
                 "extensión de la grilla común de cálculo.", ANCHO * 0.8)]
    filas = [["Sector", "Sitio", "Azimut", "Ganancia", "Altura antena", "Potencia"]]
    for f in ua.itertuples():
        filas.append([f.unidad, f.sitio, f"{f.azimut_deg:.0f}°", f"{num(f.ganancia_dbi)} dBi",
                      f"{num(f.altura_antena_m)} m", f"{f.potencia_dbm:g} dBm"])
    h += [P("2.2 Escenario A", "h2"),
          P("Las nueve celdas LTE de 850 MHz de los tres sitios, una por sector, con el azimut, la ganancia, la altura "
            "base-antena y la potencia del RFE-1A."),
          tabla(filas, [2.6 * cm, 1.7 * cm, 1.7 * cm, 2.2 * cm, 2.6 * cm, 2.2 * cm],
                "Tabla 2. Sectores del Escenario A (los mismos en las dos herramientas).")]
    filas = [["Sesión", "Sitios en El Valle (celda, rango)", "Sectores en B"]]
    nombres_ses = {"S2": "2 – modelo final S16", "S3": "3 – fuera de bloque", "S4": "4 – sin distancias", "S5": "5 – con vías"}
    for s in SESIONES:
        u = unidades(s)
        nuevos = u[u.origen != "claro"].drop_duplicates("sitio")
        txt = ", ".join(f"{x.sitio.lstrip('R')} ({x.origen.split('rango ')[-1].rstrip(')')})" for x in nuevos.itertuples())
        filas.append([nombres_ses[s], txt, f"{len(ua)} + {len(u) - len(ua)} = {len(u)}"])
    h += [P("2.3 Escenarios B", "h2"),
          P("A más los sitios recomendados para Claro dentro de El Valle por el modelo de cada sesión. El modelo "
            "da un solo mapa de probabilidad, pero la recomendación se filtra por operadora: una celda es candidata "
            "para Claro si tiene déficit 4G de Claro (RSRP &lt; −120 dBm) en al menos la mitad de la celda y está a más "
            "de 1 km de toda radiobase de Claro; después se eligen 15 sitios en toda la zona, ordenados por "
            "probabilidad y separados 1,5 km. Así, los sitios nuevos mejoran la cobertura de Claro y no se descartan "
            "zonas donde solo otra operadora da buena señal. Se les dio la configuración típica de Claro en El Valle "
            "a 850 MHz: tres sectores a 0°, 120° y 240°, panel de 16 dBi a 25 m y 43 dBm por sector."),
          tabla(filas, [3.8 * cm, 7.0 * cm, 3.6 * cm], "Tabla 3. Sitios recomendados por sesión.")]
    dec_valle = n["el_valle", "declarado"]
    h += [P("2.4 Zona de análisis y cobertura declarada", "h2"),
          P(f"Todo se mide en la parroquia El Valle ({valle_pts} puntos de la grilla, "
            f"{num(r['rm', 'calibrado', 'el_valle'].area_km2)} km²): ahí se calibra, se decide la Comparación A y se "
            f"mide la mejora de la Comparación B. El {100 * tres_pts / valle_pts:.0f} % de la parroquia está más cerca "
            "de uno de los tres sitios que de cualquier otro sitio de Claro (figura 2); el resto, en los bordes, "
            "puede recibir en lo declarado la señal de sitios vecinos que no están en el Escenario A. La extensión a "
            "la red completa (sección 7) mide cuánto pesa eso. Toda la grilla (15 km × 15 km) se informa solo como "
            "referencia."),
          P(f"La cobertura declarada (capa <i>cobertura4g_claro</i>) clasifica cada lugar en alta (≥ −100 dBm), media "
            f"(−120 a −100), baja (−140 a −120) o sin cobertura. En El Valle declara {num(dec_valle.alta)} % alta, "
            f"{num(dec_valle.media)} % media, {num(dec_valle.baja)} % baja y {num(dec_valle.sin)} % sin cobertura. "
            "Los mapas simulados se clasifican con los mismos umbrales.")]

    # ---------------------------------------------------------------- 3. herramientas
    red = par["red"]
    h += [P("3. Las dos herramientas", "h1"),
          P("La herramienta en Python es una copia de la de la sesión 6 "
            "(<i>Metodologia/pipeline/sesion_6_cobertura_itm</i>, que queda sin cambios), modificada para que calcule "
            "con las mismas entradas que la red de Radio Mobile. Las redes de Radio Mobile (.net) se escribieron con "
            "un script a partir de la misma tabla de sectores, y Radio Mobile calculó la cobertura cartesiana "
            "combinada de cada escenario."),
          tabla([["Parámetro", "Radio Mobile", "Python, configuración elegida"],
                 ["Modelo", "Longley-Rice (ITM 1.2.2)", "ITM de NTIA (itm.dll), ITM_P2P_TLS"],
                 ["Relieve", "Copernicus GLO-30 en .hgt (mapa de 30 m)", "Las mismas teselas .hgt, bilineal, perfil cada 30 m"],
                 ["Frecuencia", "869–894 MHz (banda 5)", f"{num(red['f_mhz'])} MHz (centro de la banda)"],
                 ["Clima / refractividad", "Continental templado / 301 N", f"Clima {red['clima']} / {red['n0']:.0f} N"],
                 ["Suelo", "ε = 15, σ = 0,005 S/m", f"ε = {red['eps']:g}, σ = {num(red['sigma'], 3)} S/m"],
                 ["Variabilidad", "Puntual: 50 % tiempo, 50 % ubicaciones, 70 % situaciones",
                  f"mdvar {red['mdvar']}: {red['tiempo']:g} / {red['ubicaciones']:g} / {red['situaciones']:g} %"],
                 ["Potencia", "15,2 dBm por subportadora (43 dBm / 600)", "La misma"],
                 ["Pérdida de línea", "0,5 dB", f"{num(par['perdida_linea_db'])} dB"],
                 ["Antena", "sector65.ant (3GPP: 65°/25 dB, 10°/20 dB)",
                  "Horizontal 3GPP 65°/25 dB" + (" y vertical 10°/20 dB" if red["diagrama_vertical"] else
                                                  "; sin diagrama vertical")],
                 ["Receptor", "1,5 m, 0 dBi", f"{num(par['altura_receptor_m'])} m, {par['ganancia_receptor_dbi']:g} dBi"],
                 ["Puntos de cálculo", "Grilla de 100 × 100 (cada 149 m)", "Los mismos puntos"],
                 ["Mejor servidor", "Máximo entre sectores", "Máximo entre sectores"]],
                [3.4 * cm, 6.0 * cm, 7.2 * cm], "Tabla 4. Configuración de las dos herramientas.")]
    h += [P("3.1 Cambios hechos en la copia de Python", "h2"),
          lista(["Recibe como receptores los puntos de la grilla de Radio Mobile, en vez de una malla propia.",
                 "Lee los sectores de la misma tabla de unidades con que se escriben las redes de Radio Mobile.",
                 "Usa las mismas teselas .hgt que Radio Mobile, en vez del modelo de elevación en UTM.",
                 "Usa la potencia por subportadora y la pérdida de línea de Radio Mobile, así que da RSRP.",
                 "Los parámetros de propagación y el diagrama vertical son configurables, para probar varias "
                 "configuraciones (sección 3.2).",
                 "<b>Corrige un error de la versión original:</b> la librería de NTIA recibe los porcentajes en 0–100 "
                 "y la original le pasaba 0,5 (0,5 % de confianza y de confiabilidad), lo que daba menos pérdida que "
                 "la mediana.",
                 "Un sitio fuera del relieve disponible da un mensaje de error claro en vez de fallar."])]
    filas = [["Configuración de Python", "Pérdida", "κ El Valle", "κ validación cruzada"]]
    for c, f in conf.iterrows():
        marca = " (elegida)" if f.elegida else ("" if f.candidata else " (no candidata)")
        filas.append([f.nombre + marca, f"{f.perdida_db:.0f} dB", k2(f.kappa_nivel_el_valle), k2(f.kappa_nivel_cv)])
    filas.append(["Radio Mobile, como referencia", f"{cal['rm']:.0f} dB", k2(r["rm", "calibrado", "el_valle"].kappa_nivel),
                  k2(cv["rm", "kappa_nivel"].valor)])
    h += [P("3.2 Elección de la configuración de Python", "h2"),
          P("Para que cada herramienta entre con su mejor versión, se simularon A y los tres B con seis "
            "configuraciones de Python. A cada una se le aplicó la misma calibración (sección 4.1) y se eligió la de "
            "mayor kappa de nivel con validación cruzada en El Valle. También se simuló la versión original, con su "
            "error, solo como referencia: es un fallo del código y no una opción de modelo."),
          tabla(filas, [8.4 * cm, 2.0 * cm, 2.6 * cm, 3.4 * cm],
                f"Tabla 5. Configuraciones de Python. La elegida es «{nombre_conf[elegida].lower()}». Radio Mobile "
                "entra tal como es."),
          P("Las configuraciones quedan cerca entre sí: el kappa con validación cruzada va de "
            f"{k2(conf[conf.candidata].kappa_nivel_cv.min())} a {k2(conf[conf.candidata].kappa_nivel_cv.max())}. Lo "
            "que cambia entre ellas se compensa casi por completo con la pérdida calibrada, que absorbe el nivel "
            "medio de la señal.")]
    h += [P("3.3 Las dos herramientas antes de calibrar", "h2"),
          figura("fig03_rsrp_sin_calibrar.png",
                 "Figura 3. RSRP sin calibrar en toda la grilla y diferencia entre las herramientas.", ANCHO),
          P(f"Sin calibrar, las dos dan casi el mismo mapa. En El Valle la diferencia mediana Python − Radio Mobile es "
            f"{num(ev.sesgo_mediano_db)} dB, la correlación es {k2(ev.pearson)} y el "
            f"{num(ev.pct_dentro_6db, 0)} % de los puntos difiere menos de 6 dB. Las dos usan el mismo modelo, así que "
            "las diferencias vienen de detalles de implementación: el perfil del terreno, el diagrama vertical y la "
            "forma de tratar las obstrucciones cercanas."),
          figura("fig04_dispersion.png",
                 "Figura 4. Izquierda: RSRP de Python frente a Radio Mobile en cada punto de la grilla. Derecha: "
                 "distribución de la diferencia.", ANCHO * 0.95)]

    # ---------------------------------------------------------------- 4. Comparación A
    rmc, itc = r["rm", "calibrado", "el_valle"], r["itm", "calibrado", "el_valle"]
    rms, its = r["rm", "sin_calibrar", "el_valle"], r["itm", "sin_calibrar", "el_valle"]
    h += [P("4. Comparación A: lo declarado, Radio Mobile y Python", "h1"),
          P("4.1 Calibración", "h2"),
          P(f"Sin calibrar, las dos herramientas son mucho más optimistas que lo declarado: en El Valle dan "
            f"{num(n['el_valle', 'rm_sin_calibrar'].alta)} % (Radio Mobile) y {num(n['el_valle', 'itm_sin_calibrar'].alta)} % "
            f"(Python) en nivel alto, frente a {num(dec_valle.alta)} % declarado, y el kappa es "
            f"{k2(rms.kappa_nivel)} y {k2(its.kappa_nivel)}. Longley-Rice no incluye pérdidas por edificios ni "
            "vegetación, y las antenas no tienen inclinación (el catastro no la trae)."),
          P("La calibración es la misma para las dos: a toda la RSRP simulada se le resta una pérdida fija, de 0 a 100 "
            "dB, y se elige la que da el mayor kappa de nivel frente a lo declarado en El Valle. La pérdida se aplica "
            f"igual a A y a todos los B. Resulta <b>{cal['rm']:g} dB para Radio Mobile</b> y <b>{cal['itm']:g} dB para "
            "Python</b>."),
          figura("fig05_calibracion.png",
                 "Figura 5. Kappa de nivel frente a lo declarado según la pérdida restada. El punto marca la pérdida "
                 "elegida en El Valle.", ANCHO * 0.8)]
    filas = [["Métrica", "Radio Mobile", "Python"]]
    for k, nm in NOMBRE_METRICA.items():
        filas.append([nm, f"{fmt_metrica(k, getattr(rms, k))} → {fmt_metrica(k, getattr(rmc, k))}",
                      f"{fmt_metrica(k, getattr(its, k))} → {fmt_metrica(k, getattr(itc, k))}"])
    for nv in ("alta", "media", "baja", "sin"):
        filas.append([f"% en nivel {nv} (declarado {num(getattr(dec_valle, nv))} %)",
                      num(getattr(n["el_valle", "rm_calibrado"], nv)), num(getattr(n["el_valle", "itm_calibrado"], nv))])
    h += [P("4.2 Lo declarado frente a cada herramienta", "h2"),
          tabla(filas, [7.6 * cm, 4.4 * cm, 4.4 * cm],
                "Tabla 6. Cada herramienta frente a lo declarado en El Valle: sin calibrar → calibrado, y "
                "distribución de niveles ya calibrada."),
          figura("fig06_validacion.png",
                 "Figura 6. Nivel declarado y nivel simulado por cada herramienta, calibrado, en El Valle.", ANCHO),
          P(f"Ya calibradas, las dos reproducen el patrón general de lo declarado: la señal simulada baja de forma "
            f"ordenada de alta a sin cobertura declarada (Spearman {k2(rmc.spearman)} y {k2(itc.spearman)}), y "
            f"coinciden en el nivel en el {num(rmc.coincidencia_nivel_pct, 0)} % y el "
            f"{num(itc.coincidencia_nivel_pct, 0)} % de El Valle. Los desacuerdos se concentran entre niveles vecinos "
            "(figura 7): una pérdida fija no puede corregir a la vez los lugares que el modelo sobrestima y los que "
            "subestima."),
          figura("fig07_matrices.png",
                 "Figura 7. Matrices de confusión en El Valle, calibradas (% de puntos). Filas: la referencia; "
                 "columnas: la herramienta.", ANCHO)]
    filas = [["Métrica", "Radio Mobile", "Python", "Diferencia (IC 95 %)", "Resultado"]]
    for k, nm in NOMBRE_METRICA.items():
        f = d1.loc[("itm − rm", k)]
        filas.append([nm, f"{fmt_metrica(k, cv['rm', k].valor)} [{fmt_metrica(k, cv['rm', k].ic_inf)}; "
                          f"{fmt_metrica(k, cv['rm', k].ic_sup)}]",
                      f"{fmt_metrica(k, cv['itm', k].valor)} [{fmt_metrica(k, cv['itm', k].ic_inf)}; "
                      f"{fmt_metrica(k, cv['itm', k].ic_sup)}]",
                      f"{num_ic(f.diferencia, 1 if k.endswith('_pct') else 3)} [{num_ic(f.ic_inf, 1 if k.endswith('_pct') else 3)}; "
                      f"{num_ic(f.ic_sup, 1 if k.endswith('_pct') else 3)}]", RESULTADO[f.resultado]])
    h += [P("4.3 ¿Cuál se parece más a lo declarado?", "h2"),
          P("Para no decidir con los mismos puntos con que se calibra, se usa validación cruzada espacial: El Valle "
            "se divide en bloques de 1 km × 1 km y cada bloque se evalúa con la pérdida calibrada en los demás. Los "
            "intervalos del 95 % salen de 2000 réplicas bootstrap por bloques. La regla se fijó antes de ver los "
            "resultados: una herramienta se parece más a lo declarado si el intervalo de la diferencia excluye el 0 "
            "a su favor en al menos 3 de las 5 métricas y en ninguna en su contra."),
          tabla(filas, [3.8 * cm, 3.0 * cm, 3.0 * cm, 3.9 * cm, 3.1 * cm],
                "Tabla 7. Métricas con validación cruzada en El Valle (intervalo del 95 %) y diferencia Python − "
                "Radio Mobile."),
          figura("fig08_intervalos.png",
                 "Figura 8. Arriba: cada métrica con su intervalo del 95 %. Abajo: diferencia con Radio Mobile. Se "
                 "incluye, como referencia, Python ajustada a Radio Mobile.", ANCHO),
          caja([f"<b>Veredicto (bloques de 1 km): {veredicto_texto(principal.veredicto)}.</b> "
                f"{principal.metricas_a_favor_rm} métricas favorecen a Radio Mobile, {principal.metricas_a_favor_itm} a "
                f"Python y el resto no muestra diferencia. Con bloques de 0,5 km: {minus(veredicto_texto(v_otros[500]))}; "
                f"con bloques de 1,5 km: {minus(veredicto_texto(v_otros[1500]))}. La diferencia es pequeña "
                f"(kappa {k2(cv['rm', 'kappa_nivel'].valor)} frente a {k2(cv['itm', 'kappa_nivel'].valor)}): las dos "
                "herramientas quedan en el mismo rango de acuerdo moderado con lo declarado."])]
    h += [P("4.4 Radio Mobile frente a Python", "h2"),
          tabla([["Indicador", "El Valle", "Toda la grilla"],
                 ["Diferencia mediana sin calibrar (Python − RM)", f"{num(ev.sesgo_mediano_db)} dB", f"{num(td.sesgo_mediano_db)} dB"],
                 ["Error absoluto medio", f"{num(ev.mae_db)} dB", f"{num(td.mae_db)} dB"],
                 ["Puntos a menos de 6 dB", f"{num(ev.pct_dentro_6db)} %", f"{num(td.pct_dentro_6db)} %"],
                 ["Correlación de Pearson / Spearman", f"{k2(ev.pearson)} / {k2(ev.spearman)}",
                  f"{k2(td.pearson)} / {k2(td.spearman)}"],
                 ["Mismo nivel, calibradas", f"{num(ev.coincidencia_nivel_calibrado_pct)} %",
                  f"{num(td.coincidencia_nivel_calibrado_pct)} %"],
                 ["Kappa de nivel, calibradas", k2(ev.kappa_nivel_calibrado), k2(td.kappa_nivel_calibrado)]],
                [8.0 * cm, 4.2 * cm, 4.2 * cm], "Tabla 8. Acuerdo entre las dos herramientas en el Escenario A."),
          P(f"Las dos herramientas se parecen mucho más entre sí (kappa {k2(ev.kappa_nivel_calibrado)}) que cualquiera "
            f"de ellas a lo declarado (kappa cerca de {k2(cv['rm', 'kappa_nivel'].valor)}). Según Python, el sitio que "
            f"sirve cada punto de El Valle es S3825 en el {num(servidor.get('S3825', 0), 0)} %, S1394 en el "
            f"{num(servidor.get('S1394', 0), 0)} % y S2680 en el {num(servidor.get('S2680', 0), 0)} %: S3825, que no "
            "tiene 700 MHz, es el que más área sirve, por eso hacía falta una banda que lo incluyera.")]

    # ---------------------------------------------------------------- 5. Comparación B
    h += [P("5. Comparación B: mejora con los sitios recomendados", "h1"),
          P("Cada herramienta compara su Escenario B con su propio Escenario A, con su propia pérdida calibrada. Lo "
            "declarado no entra aquí, porque no existe para sitios que aún no se construyen. Todo se mide en El Valle."),
          figura("fig09_escenarios.png",
                 "Figura 9. Nivel calibrado en A y en cada B, con las dos herramientas. Estrellas: sitios "
                 "recomendados de cada sesión.", ANCHO),
          figura("fig10_niveles.png", "Figura 10. Distribución de niveles en El Valle por escenario y herramienta.",
                 ANCHO * 0.82)]
    filas = [["Indicador"] + [f"{NOMBRE_ESC[s].replace('B ', '')} RM / Python" for s in SESIONES]]
    for k, nm, d in (("sitios_nuevos", "Sitios nuevos", 0), ("cubierto_B_pct", "Con cobertura en B (%)", 1),
                     ("media_o_mejor_B_pct", "Media o mejor en B (%)", 1), ("alta_B_pct", "Alta en B (%)", 1),
                     ("sube_de_nivel_km2", "Área que sube de nivel (km²)", 1),
                     ("sube_de_nivel_km2_por_sitio", "Por sitio nuevo (km²)", 1),
                     ("mejora_media_db", "Mejora media de la RSRP (dB)", 1)):
        filas.append([nm] + [f"{num(getattr(b['rm', s], k), d)} / {num(getattr(b['itm', s], k), d)}" for s in SESIONES])
    filas.insert(1, ["Con cobertura en A (%)"] + [f"{num(b['rm', s].cubierto_A_pct)} / {num(b['itm', s].cubierto_A_pct)}"
                                                 for s in SESIONES])
    h += [tabla(filas, [5.4 * cm] + [(ANCHO - 5.4 * cm) / len(SESIONES)] * len(SESIONES),
                "Tabla 9. Escenarios B frente a A en El Valle, con Radio Mobile y con Python."),
          figura("fig11_ganancia.png", "Figura 11. Mejora de cada sesión según cada herramienta.", ANCHO)]
    filas = [["Indicador", "Radio Mobile", "Python"]]
    for m, nm in (("sube_de_nivel_km2", "Área que sube de nivel"), ("sube_de_nivel_km2_por_sitio", "Área que sube por sitio"),
                  ("cubierto_B_pct", "Con cobertura en B"), ("media_o_mejor_B_pct", "Media o mejor en B")):
        t = rk[rk.metrica == m].set_index("herramienta").orden
        filas.append([nm, frase_orden(t["rm"]), frase_orden(t["itm"])])
    h += [P("5.1 Orden de las sesiones y lugares que mejoran", "h2"),
          tabla(filas, [6.4 * cm, 5.0 * cm, 5.0 * cm], "Tabla 10. Orden de las sesiones (de mayor a menor) según "
                "cada indicador."),
          P(("Las dos herramientas dan el mismo orden en todos los indicadores. " if mismo_orden else
             "El orden coincide en algunos indicadores y no en otros (tabla 10). ")
            + f"Por área total que sube de nivel, la sesión {primera[1]} da la mayor mejora y la sesión {ultima[1]} la "
            f"menor; por sitio nuevo, Radio Mobile da {frase_orden(por_sitio['rm'])} y Python "
            f"{frase_orden(por_sitio['itm'])}. Además de cuánto, las dos coinciden en dónde mejora: kappa de "
            f"{k2(am.kappa_sube.min())} a {k2(am.kappa_sube.max())} entre los mapas de «sube de nivel» de las dos "
            "herramientas (figura 12)."),
          figura("fig12_acuerdo_mejora.png",
                 "Figura 12. Dónde sube de nivel la cobertura según cada herramienta. Verde: en las dos.", ANCHO),
          figura("fig13_rsrp.png", "Figura 13. Porcentaje de El Valle con RSRP calibrada mayor o igual a cada valor.",
                 ANCHO * 0.9)]

    # ---------------------------------------------------------------- 6. estabilidad
    rango = {hh: orp[(orp.herramienta == hh) & (orp.orden == ref)].perdida_db for hh in ("rm", "itm")}
    h += [P("6. Estabilidad de los resultados", "h1"),
          P("La Comparación B depende del mapa de A: si el mapa fuera peor o mejor, ¿cambiaría el orden de las "
            "sesiones? Se repite el análisis con mapas de calidad distinta:"),
          lista(["Radio Mobile y las siete configuraciones de Python, tal como son.",
                 "Mapas degradados a propósito a partir de dos configuraciones de Python (la elegida y la ajustada a "
                 "Radio Mobile): a la pérdida de cada sitio se le suma un error aleatorio que varía suavemente en el "
                 "espacio (longitud de correlación de 1 km), con desviación de 2 a 16 dB y 30 repeticiones por nivel. "
                 "Un sitio lleva el mismo error en A y en B, así que se imita un modelo peor sin inventar mejoras."]),
          P("Con cada mapa se calibra la pérdida en El Valle, se mide su parecido con lo declarado (validación "
            "cruzada) y se calcula la Comparación B."),
          figura("fig14_orden_perdida.png",
                 "Figura 14. Área que sube de nivel según la pérdida fija restada, con cada herramienta.", ANCHO * 0.9),
          P(f"Primero, la calibración: con Radio Mobile el orden {frase_orden(ref)} se mantiene en "
            f"{len(rango['rm'])} de las 101 pérdidas probadas y con Python en {len(rango['itm'])}. Alrededor de la "
            "pérdida calibrada el orden no cambia."),
          figura("fig15_estabilidad.png",
                 "Figura 15. Área que sube de nivel por sesión frente al parecido del mapa A con lo declarado, y su "
                 "dispersión y orden por tramo de kappa.", ANCHO)]
    filas = [["Tramo de kappa", "Mapas", f"Orden {frase_orden(ref)}", f"Sesión {ultima[1]} última"]
             + [f"Sube {s[1]} (km²)" for s in SESIONES]]
    for t in tramos.itertuples():
        filas.append([figuras.etiqueta_tramo(t.tramo_kappa), t.mapas, f"{t.pct_orden_referencia:.0f} %",
                      f"{t.pct_ultima_igual:.0f} %"]
                     + [f"{num(getattr(t, f'sube_{s}_media_km2'))} ± {num(getattr(t, f'sube_{s}_desv_km2'))}"
                        for s in SESIONES])
    h += [tabla(filas, [2.4 * cm, 1.4 * cm, 2.4 * cm, 2.4 * cm] + [(ANCHO - 8.6 * cm) / len(SESIONES)] * len(SESIONES),
                "Tabla 11. Resultados de B por tramo de kappa del mapa A (media ± desviación del área que sube)."),
          P(f"En los {len(mapas)} mapas, la sesión {ultima[1]} queda última en el {100 * mapas.ultima_igual.mean():.0f} % "
            f"y la sesión {primera[1]} primera en el {100 * mapas.primera_igual.mean():.0f} %. El orden completo "
            f"{frase_orden(ref)} aparece en el {100 * mapas.orden_referencia.mean():.0f} % de los mapas: en el "
            f"{t_bajo.pct_orden_referencia:.0f} % de los que tienen kappa {figuras.etiqueta_tramo(t_bajo.tramo_kappa)} "
            f"y en el {t_alto.pct_orden_referencia:.0f} % de los que tienen kappa "
            f"{figuras.etiqueta_tramo(t_alto.tramo_kappa)} (los tramos con menos de 10 mapas no se comparan). Cuando "
            f"el orden cambia, casi siempre es porque se intercambian las dos primeras (sesiones {ref_s[0][1]} y "
            f"{ref_s[1][1]}, {100 * cambio_arriba:.0f} % de los mapas) o las dos últimas (sesiones {ref_s[2][1]} y "
            f"{ref_s[3][1]}, {100 * cambio_abajo:.0f} %): cada par está más cerca entre sí que del otro. El resultado "
            "se mantiene con cualquiera de las cinco métricas de parecido (figura 16)."),
          figura("fig16_estabilidad_metricas.png",
                 "Figura 16. El mismo resultado con cada métrica de parecido en el eje horizontal.", ANCHO)]

    # ---------------------------------------------------------------- 7. red completa
    rc_v, it_v, rm_v = rr["red_completa", "el_valle"], rr["itm", "el_valle"], rr["rm", "el_valle"]
    salto = {m: getattr(rr[m, "el_valle"], "rsrp_mediana_en_alta_dbm") - getattr(rr[m, "el_valle"],
                                                                                  "rsrp_mediana_en_sin_dbm")
             for m in ("red_completa", "itm", "rm")}
    h += [P("7. Extensión: la red LTE completa de Claro", "h1"),
          P("Lo declarado por Claro incluye todas sus bandas y todos sus sitios, mientras que las comparaciones "
            "anteriores simulan solo los tres sitios de El Valle a 850 MHz. Para saber cuánto pesa esa diferencia, se "
            "repitió el análisis con la red completa, solo con Python: Radio Mobile no es práctico aquí, porque una "
            "red suya tiene un solo rango de frecuencias, reserva 50 unidades y su mapa de 15 km no alcanza a los "
            "sitios vecinos."),
          lista([f"<b>Red:</b> las {len(ua_red)} celdas LTE de Claro de {ua_red.sitio.nunique()} sitios "
                 f"({int(sitios_red.dentro_grilla.sum())} dentro de la grilla y el resto hasta 10 km fuera), de los "
                 f"formularios de CONECEL. Se dejaron fuera {sin_rfe} celdas sin datos en el RFE-1A y {altura0} con 0 m "
                 "de altura (probablemente interiores).",
                 "<b>Frecuencia:</b> el centro del enlace de bajada de cada banda (700 → 780,5 MHz; 850 → 881,5 MHz; "
                 "AWS → 2132,5 MHz; 1900 → 1960 MHz), con 10 MHz de ancho de banda en todas, porque el RFE-1A no lo "
                 "informa. En cada punto manda el mejor servidor, de cualquier banda.",
                 f"<b>Modelo:</b> la configuración de Python elegida en la sección 3.2. <b>Escenarios B:</b> la red "
                 "completa más los mismos sectores recomendados a 850 MHz.",
                 "<b>Calibración y decisión:</b> las mismas que en la Comparación A, en El Valle."]),
          figura("fig17_red.png", "Figura 17. Sitios LTE de Claro de la red completa.", ANCHO * 0.62),
          figura("fig19_banda.png", "Figura 18. Banda del mejor servidor con la red completa.", ANCHO * 0.6),
          P(f"Con la red completa, el mejor servidor en El Valle es de 850 MHz en el {num(banda.get(850, 0), 0)} % de la "
            f"parroquia, de 700 MHz en el {num(banda.get(700, 0), 0)} %, de 1900 MHz en el {num(banda.get(1900, 0), 0)} % "
            f"y de AWS en el {num(banda.get(1700, 0), 0)} %. Los tres sitios de El Valle dan el mejor servidor en el "
            f"{num(tres_red, 0)} % de la parroquia.")]
    filas = [["Métrica (validación cruzada)", "Red completa", "3 sitios, Python", "3 sitios, Radio Mobile"]]
    for k, nm in NOMBRE_METRICA.items():
        filas.append([nm] + [f"{fmt_metrica(k, inter_red[m, k].valor)} [{fmt_metrica(k, inter_red[m, k].ic_inf)}; "
                             f"{fmt_metrica(k, inter_red[m, k].ic_sup)}]" for m in ("red_completa", "itm", "rm")])
    filas.append(["Pérdida calibrada"] + [f"{cal_red[m]:g} dB" for m in ("red_completa", "itm", "rm")])
    filas.append(["Señal mediana en alta − en sin declarado"] + [f"{num(salto[m])} dB" for m in ("red_completa", "itm", "rm")])
    h += [P("7.1 Comparación A con la red completa", "h2"),
          figura("fig18_red_validacion.png",
                 "Figura 19. Nivel declarado y nivel calibrado con la red completa y con los tres sitios a 850 MHz.",
                 ANCHO),
          tabla(filas, [5.0 * cm, 3.8 * cm, 3.8 * cm, 3.8 * cm],
                "Tabla 12. Parecido con lo declarado en El Valle (validación cruzada, intervalo del 95 %)."),
          figura("fig20_red_intervalos.png",
                 "Figura 20. Métricas de la red completa y de los tres sitios, y diferencia de la red completa con "
                 "cada uno.", ANCHO),
          caja([f"<b>Veredicto (bloques de 1 km):</b> red completa frente a Python con 3 sitios: <b>{v_red_itm}</b>; "
                f"red completa frente a Radio Mobile con 3 sitios: <b>{v_red_rm}</b>.",
                f"La diferencia mediana de señal entre lo que Claro declara en alta y lo que declara sin cobertura es "
                f"{num(salto['red_completa'])} dB con la red completa, frente a {num(salto['itm'])} dB y "
                f"{num(salto['rm'])} dB con los tres sitios: cuanto mayor es esa diferencia, mejor separa la "
                "simulación los niveles con una pérdida fija."])]
    filas = [["Indicador"] + [NOMBRE_ESC[s].replace("B ", "") for s in SESIONES]]
    for k, nm in (("cubierto_A_pct", "Con cobertura en A (%)"), ("cubierto_B_pct", "Con cobertura en B (%)"),
                  ("sube_de_nivel_km2", "Área que sube de nivel (km²)"),
                  ("sube_de_nivel_km2_por_sitio", "Por sitio nuevo (km²)"), ("mejora_media_db", "Mejora media (dB)")):
        filas.append([nm] + [num(rbr.loc[s, k]) for s in SESIONES])
    fr = {s: b["itm", s].sube_de_nivel_km2 for s in SESIONES}
    h += [P("7.2 Comparación B con la red completa", "h2"),
          figura("fig21_red_escenarios.png", "Figura 21. Nivel calibrado con la red completa en A y en cada B.", ANCHO),
          tabla(filas, [6.4 * cm] + [(ANCHO - 6.4 * cm) / len(SESIONES)] * len(SESIONES),
                "Tabla 13. Mejora de la cobertura LTE total de Claro en El Valle con los sitios recomendados."),
          figura("fig22_red_frente_850.png",
                 "Figura 22. Mejora con la red completa frente a la mejora con los tres sitios a 850 MHz.", ANCHO),
          P(f"Con la red completa el orden es {frase_orden(o_red)}"
            + ("." if o_red == ref else
               f", distinto del de los tres sitios a 850 MHz ({frase_orden(ref)}): cambian de lugar las sesiones "
               f"{' y '.join(s[1] for s in cambian_red)}, cuya mejora es parecida "
               f"({' y '.join(num(rbr.loc[s, 'sube_de_nivel_km2']) + ' km²' for s in cambian_red)}).")
            + " La mejora es menor que con los "
            f"tres sitios (por ejemplo, {num(rbr.loc[primera, 'sube_de_nivel_km2'])} km² frente a "
            f"{num(fr[primera])} km² en la sesión {primera[1]} con Python), porque parte de El Valle ya recibe señal de "
            "otras bandas y sitios vecinos: los sitios nuevos mejoran menos lugares que antes estaban sin cobertura."),
          P("7.3 Estabilidad con la red completa", "h2"),
          figura("fig23_red_estabilidad.png",
                 "Figura 23. Estabilidad con la red completa: mapas degradados, red completa y los tres sitios.", ANCHO),
          P(f"En los {len(deg_red)} mapas degradados de la red completa, el orden {frase_orden(ref)} aparece en el "
            f"{100 * deg_red.orden_referencia.mean():.0f} % y la sesión {ultima[1]} queda última en el "
            f"{100 * deg_red.ultima_igual.mean():.0f} %. Con la pérdida fija, el orden "
            f"{frase_orden(rbr.orden_sube.iloc[0])} se mantiene en "
            f"{(orp_red.orden == rbr.orden_sube.iloc[0]).sum()} de las 101 pérdidas.")]

    # ---------------------------------------------------------------- 8. conclusiones
    h += [P("8. Conclusiones", "h1"),
          lista([f"<b>Las dos herramientas reproducen lo declarado en el mismo rango.</b> Calibradas, Radio Mobile y "
                 f"Python alcanzan un kappa de {k2(cv['rm', 'kappa_nivel'].valor)} y {k2(cv['itm', 'kappa_nivel'].valor)} "
                 f"y aciertan dónde hay cobertura en cerca del {num(cv['rm', 'coincidencia_cobertura_pct'].valor, 0)} % "
                 f"de El Valle. Con la regla fijada de antemano, {minus(veredicto_texto(principal.veredicto))}, pero "
                 "la diferencia es pequeña frente a lo que las dos se alejan de lo declarado.",
                 f"<b>Entre sí dan casi el mismo mapa</b> (correlación {k2(ev.pearson)}, kappa calibrado "
                 f"{k2(ev.kappa_nivel_calibrado)}): las dos usan Longley-Rice con las mismas entradas.",
                 "<b>La conclusión sobre las sesiones no depende de la herramienta.</b> "
                 + (f"Las dos dan el orden {frase_orden(orden_rm)} por área que sube de nivel"
                    if orden_rm == orden_itm else
                    f"Radio Mobile da {frase_orden(orden_rm)} y Python {frase_orden(orden_itm)}")
                 + f", y mejoran los mismos lugares (kappa {k2(am.kappa_sube.min())} a {k2(am.kappa_sube.max())}).",
                 f"<b>El orden es estable.</b> La sesión {ultima[1]} queda última en el "
                 f"{100 * mapas.ultima_igual.mean():.0f} % de {len(mapas)} mapas de A de calidad distinta, y el orden "
                 f"completo se vuelve más frecuente a medida que el mapa se parece más a lo declarado.",
                 f"<b>Simular toda la red de Claro no acerca el mapa a lo declarado.</b> Con todas las bandas y sitios "
                 f"el kappa es {k2(inter_red['red_completa', 'kappa_nivel'].valor)}, frente a "
                 f"{k2(inter_red['itm', 'kappa_nivel'].valor)} y {k2(inter_red['rm', 'kappa_nivel'].valor)} de los tres "
                 f"sitios a 850 MHz (frente a Python: {v_red_itm}; frente a Radio Mobile: {v_red_rm}). Los tres sitios "
                 "a 850 MHz son una base suficiente para el análisis.",
                 f"<b>Con la red completa, la mejora de los sitios recomendados es menor</b>, porque parte de El Valle "
                 "ya la cubren otras bandas y sitios"
                 + (f", pero el orden de las sesiones es el mismo: {frase_orden(o_red)}." if o_red == ref else
                    f". El orden es {frase_orden(o_red)}: solo cambian de lugar las sesiones "
                    f"{' y '.join(s[1] for s in cambian_red)}, que dan una mejora parecida.")])]
    h += [P("9. Supuestos y limitaciones", "h1"),
          lista(["Las antenas no tienen inclinación (tilt), porque el catastro no la trae.",
                 "Los sitios recomendados tienen una configuración genérica (3 sectores, 16 dBi, 25 m, 43 dBm, 850 MHz).",
                 "La calibración es una pérdida fija para toda la parroquia: no corrige los errores que dependen de "
                 "la distancia o del entorno (edificios, vegetación).",
                 "Lo declarado son niveles por zonas, no mediciones; las métricas miden parecido con ese mapa, no "
                 "exactitud de la señal.",
                 "Con los tres sitios a 850 MHz, los bordes de El Valle pueden recibir en lo declarado la señal de "
                 "sitios vecinos u otras bandas; la sección 7 lo evalúa con la red completa.",
                 "En la red completa, todas las bandas usan 10 MHz de ancho de banda."])]
    h += [P("Anexo: cómo se reproduce", "h1"),
          P("Desde la raíz del repositorio, con el entorno del pipeline (<i>Metodologia\\pipeline\\.venv</i>), en "
            "este orden: <i>definir_escenarios.py</i>, <i>generar_redes_rm.py</i>, las cinco coberturas en Radio "
            "Mobile (<i>radiomobile/README.md</i>), <i>simular_itm.py</i>, <i>elegir_configuracion.py</i>, "
            "<i>comparacion_A.py</i>, <i>comparacion_B.py</i>, <i>estabilidad.py</i>, <i>red_simular.py</i>, "
            "<i>red_comparar.py</i>, <i>red_estabilidad.py</i>; y con el Python del sistema, <i>reporte_pdf.py</i>. "
            "Todos los scripts están en <i>AnalisisResultados/version850/scripts</i> y los resultados en "
            "<i>resultados/</i>."),
          P("Radio Mobile escribió "
            + ", ".join(f"{x.en_grilla:,} puntos en {NOMBRE_ESC[x.escenario]}".replace(",", " ")
                        for x in grilla_rm.itertuples())
            + " de los 10 000 de la grilla común. "
            + ("Los puntos omitidos dentro de El Valle se dejan fuera de la Comparación B, de la estabilidad y de "
               "la red completa, con las dos herramientas, para que todo se compare en los mismos puntos."
               if grilla_rm.faltan_en_el_valle.sum() else
               "Los puntos omitidos están fuera de El Valle, así que no afectan a ninguna comparación."))]
    return h


def main():
    figuras.main()
    doc = SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm, topMargin=2 * cm,
                            bottomMargin=2.2 * cm, title="Cobertura LTE de Claro a 850 MHz en El Valle",
                            author="Análisis de resultados")
    doc.build(contenido(), onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"PDF: {SALIDA}")


if __name__ == "__main__":
    main()
