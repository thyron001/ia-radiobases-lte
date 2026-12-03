"""Reporte en PDF de la Comparación A y B: Radio Mobile frente a Python (ITM), El Valle, Claro LTE 700 MHz.

Primero genera las figuras (reporte_figuras.py) y luego arma el PDF con reportlab. Todas las cifras
se leen de los CSV de resultados/ (comparacion_A.py, comparacion_B.py y estabilidad.py).

Salida: AnalisisResultados/Reporte_Comparacion_A_B.pdf

Uso (desde la raíz del repositorio, con un Python que tenga geopandas, matplotlib y reportlab):
    python AnalisisResultados\\scripts\\reporte_pdf.py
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
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reporte_figuras  # noqa: E402
from comun import ANALISIS, ESCENARIOS, RES_A, RES_B, RESULTADOS, SESIONES, SIMULACIONES, unidades  # noqa: E402

RES_E = RESULTADOS / "estabilidad"

SALIDA = ANALISIS / "Reporte_Comparacion_A_B.pdf"
FIG = reporte_figuras.FIG
FECHA = "28 de noviembre de 2026"
NOMBRE_ESC = {k: v["nombre"] for k, v in ESCENARIOS.items()}

# ---------------------------------------------------------------- estilos (los del reporte de Radio Mobile)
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
        k.keepWithNext = 1  # el título nunca queda solo al pie de la página
        return k
    if e == "h2":
        p = Paragraph(t, E[e])
        p.keepWithNext = 1
        return p
    return Paragraph(t, E[e])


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
    c.drawString(2.1 * cm, 1.2 * cm, "Comparación A y B: Radio Mobile frente a Python (ITM), El Valle")
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.setStrokeColor(LINEA)
    c.line(2.1 * cm, 1.5 * cm, A4[0] - 2.1 * cm, 1.5 * cm)
    c.restoreState()


def num(x, d=1):
    v = 0.0 if abs(x) < 0.5 * 10 ** -d else x
    return f"{v:.{d}f}".replace("-", "−").replace(".", ",")


def num_ic(x, d=1):
    """Como num, pero con más decimales si el extremo de un intervalo redondea a 0 sin serlo, para que se vea de
    qué lado del 0 cae."""
    while x != 0 and abs(x) < 0.5 * 10 ** -d and d < 4:
        d += 1
    return num(x, d)


def k2(x):
    return num(x, 2)




def pct_dif(a, b):
    """Diferencia relativa (b − a) / a en %."""
    return 100 * (b - a) / a


# ---------------------------------------------------------------- contenido
def contenido():
    ua = unidades("A")
    cal_t = pd.read_csv(RES_A / "calibracion.csv").set_index("herramienta")
    cal = cal_t.perdida_extra_db
    elegida = cal_t.loc["itm", "configuracion"]
    par = json.loads((SIMULACIONES / f"itm_{elegida}" / "parametros.json").read_text(encoding="utf-8"))
    conf = pd.read_csv(RES_A / "configuraciones_itm.csv").set_index("configuracion")
    res = pd.read_csv(RES_A / "resumen.csv")
    niv = pd.read_csv(RES_A / "niveles_por_zona.csv")
    ac = pd.read_csv(RES_A / "acuerdo_herramientas.csv").set_index("zona")
    des = pd.read_csv(RES_A / "desplazamiento.csv")
    inter = pd.read_csv(RES_A / "intervalos.csv")
    difs = pd.read_csv(RES_A / "diferencias.csv")
    ver = pd.read_csv(RES_A / "veredicto.csv")
    rb = pd.read_csv(RES_B / "resumen.csv")
    am = pd.read_csv(RES_B / "acuerdo_mejora.csv").set_index("sesion")
    rk = pd.read_csv(RES_B / "ranking.csv")
    mapas = pd.read_csv(RES_E / "mapas.csv")
    tramos = pd.read_csv(RES_E / "tramos.csv")
    orp = pd.read_csv(RES_E / "orden_por_perdida.csv")

    r = {(f.herramienta, f.etapa, f.zona): f for f in res.itertuples()}
    n = {(f.zona, f.fuente): f for f in niv.itertuples()}
    b = {(f.herramienta, f.sesion): f for f in rb.itertuples()}
    cv = {(f.mapa, f.metrica): f for f in inter[inter.zona == "zona_servida_cv"].itertuples()}
    rm_s, itm_s = r["rm", "calibrado", "zona_servida"], r["itm", "calibrado", "zona_servida"]
    g, sv, ct, ev = (ac.loc[z] for z in ("toda_la_grilla", "zona_servida", "control", "el_valle"))
    mismo_orden = all(rk[rk.metrica == m].orden.nunique() == 1 for m in rk.metrica.unique())
    kmax = {h: des[(des.herramienta == h) & (des.zona == "control")].sort_values("kappa_nivel").iloc[-1]
            for h in ("rm", "itm")}
    principal = ver[ver.principal].set_index("comparacion")
    v_itm = principal.loc["itm − rm"]
    d1 = difs[(difs.zona == "zona_servida_cv") & (difs.bloque_m == 1000)].set_index(["comparacion", "metrica"])
    sin_error = mapas[mapas.error_db == 0].set_index("mapa")
    t_bajo, t_alto = tramos.iloc[0], tramos.iloc[-1]
    rango = {h: orp[(orp.herramienta == h) & (orp.orden != "S3 > S4 > S2")].perdida_db.min() for h in ("rm", "itm")}
    dif_sube = [pct_dif(b["rm", s].sube_de_nivel_km2, b["itm", s].sube_de_nivel_km2) for s in SESIONES]
    nombre_conf = {c: f.nombre for c, f in conf.iterrows()}

    h = []
    # ---------------------------------------------------------------- portada
    h += [P("Comparación A y B: Radio Mobile frente a Python (ITM)", "titulo"),
          P("Cobertura LTE de Claro a 700 MHz en El Valle: escenario actual, cobertura declarada y escenarios "
            "con los sitios recomendados por las sesiones 2, 3 y 4", "subtitulo"),
          P(f"Reporte de proceso y resultados · {FECHA}", "subtitulo"), Spacer(1, 8)]
    h += [caja([
        "<b>Resumen</b>",
        "Se simuló la misma red (las dos torres de Claro con 700 MHz en El Valle y, en los Escenarios B, los "
        "sitios recomendados) con <b>Radio Mobile</b> y con una herramienta en <b>Python</b> que llama al modelo "
        "Longley-Rice (ITM) oficial de NTIA. Las dos usan los mismos sectores, el mismo relieve y los mismos 10 000 "
        "puntos, y se calibran con la misma regla. Cada una entra con su mejor versión: de seis configuraciones de "
        f"Python se eligió la que más se parece a lo declarado ({nombre_conf[elegida].lower()}).",
        f"<b>Comparación A.</b> Cada herramienta se compara por separado con lo declarado por Claro, con cinco "
        f"métricas medidas con validación cruzada espacial e intervalos del 95 %. Python acierta algo más el "
        f"nivel (kappa {k2(cv['itm', 'kappa_nivel'].valor)} frente a {k2(cv['rm', 'kappa_nivel'].valor)} de "
        f"Radio Mobile) y Radio Mobile acierta más dónde hay cobertura "
        f"({num(cv['rm', 'coincidencia_cobertura_pct'].valor)} % frente a "
        f"{num(cv['itm', 'coincidencia_cobertura_pct'].valor)} % de Python). Con la regla fijada de antemano el "
        f"veredicto es <b>{v_itm.veredicto}</b>: ninguna de las dos se parece a lo declarado de forma claramente "
        f"mejor. Entre sí, las dos dan casi el mismo mapa (correlación {k2(g.pearson)}), porque simulan la misma "
        f"red con el mismo modelo, Longley-Rice.",
        f"<b>Comparación B.</b> Cada herramienta compara su B con su propio A. Las dos dan "
        f"{'el mismo orden de las sesiones en todos los indicadores' if mismo_orden else 'órdenes distintos'}: "
        f"la sesión 3 da la mayor mejora ({num(b['rm', 'S3'].sube_de_nivel_km2)} y "
        f"{num(b['itm', 'S3'].sube_de_nivel_km2)} km² suben de nivel), seguida de cerca por la 4; la 2 es la que "
        f"más rinde por sitio. El área que sube difiere entre las dos menos de un "
        f"{max(abs(x) for x in dif_sube):.0f} %, y mejoran los mismos lugares (kappa {k2(am.kappa_sube.min())} a "
        f"{k2(am.kappa_sube.max())}).",
        f"<b>Estabilidad.</b> Con {len(mapas)} mapas de A de distinta calidad (kappa de "
        f"{k2(mapas.kappa_nivel_cv.min())} a {k2(mapas.kappa_nivel_cv.max())}), la sesión 2 queda última en "
        f"todos. A medida que el mapa se parece más a lo declarado, el orden S3 > S4 > S2 pasa del "
        f"{t_bajo.pct_orden_referencia:.0f} % al {t_alto.pct_orden_referencia:.0f} % de los mapas y la dispersión "
        f"del área que sube se reduce a una cuarta parte: los resultados se estabilizan.",
    ])]

    # ---------------------------------------------------------------- 1. planteamiento
    h += [P("1. Planteamiento", "h1"),
          P("La cobertura declarada por Claro describe solo la situación actual y no se puede volver a calcular "
            "con sitios nuevos. Para medir qué aportan los sitios recomendados hace falta una herramienta que "
            "calcule los dos escenarios con el mismo modelo: el actual (A) y el actual más los recomendados (B). "
            "Así la diferencia entre B y A se debe solo a los sitios nuevos."),
          P("Se usan dos herramientas: Radio Mobile, de uso extendido pero manual, y una herramienta en Python que "
            "calcula lo mismo de forma automática. Ninguna reproduce exactamente lo declarado, así que la pregunta "
            "no es solo si coinciden entre sí, sino si la conclusión sobre las sesiones depende de qué tan bueno "
            "sea el mapa de partida. Se responde en tres pasos:"),
          lista(["<b>Comparación A (escenario actual).</b> Cada herramienta, con su mejor versión, frente a lo "
                 "declarado por Claro. Se calibra cada una con la misma regla y se decide, con intervalos de "
                 "confianza, si alguna se parece más a lo declarado.",
                 "<b>Comparación B (sitios recomendados).</b> Cada herramienta compara su Escenario B con <i>su "
                 "propio</i> Escenario A, con su propia calibración. Luego se comparan las dos mejoras: cuánto "
                 "mejora cada sesión, en qué orden quedan y si mejoran los mismos lugares.",
                 "<b>Estabilidad.</b> Se repite la Comparación B con cientos de mapas de A de calidad distinta, "
                 "para ver si el orden se mantiene y si los resultados convergen a medida que el mapa se parece "
                 "más a lo declarado."]),
          P("Restar a cada B su propio A es lo que hace justa la Comparación B. Si se usara lo declarado como "
            "base, o el A de la otra herramienta, la diferencia mezclaría el efecto de los sitios nuevos con el "
            "error propio de cada modelo. Con su propio A, ese error afecta por igual a los dos escenarios y en "
            "gran parte se cancela."),
          figura("fig01_procedimiento.png",
                 "Figura 1. Procedimiento. Las dos herramientas reciben las mismas entradas y pasan por la misma "
                 "calibración antes de las comparaciones.", ANCHO * 0.95)]

    # ---------------------------------------------------------------- 2. zona y datos
    h += [P("2. Zona de estudio y escenarios", "h1"),
          figura("fig02_zona.png",
                 "Figura 2. El Valle sobre el relieve. Triángulos: torres de Claro con 700 MHz. Estrellas: sitios "
                 "recomendados por sesión (24973 está en las sesiones 3 y 4). Línea discontinua: zona servida por "
                 "S1394 y S2680. Línea punteada: extensión de la grilla común de cálculo.", ANCHO * 0.8)]
    filas = [["Sector", "Sitio", "Azimut", "Ganancia", "Altura antena", "Potencia"]]
    for f in ua.itertuples():
        filas.append([f.unidad, f.sitio, f"{f.azimut_deg:.0f}°", f"{num(f.ganancia_dbi)} dBi",
                      f"{f.altura_antena_m:g} m", f"{f.potencia_dbm:g} dBm"])
    h += [P("2.1 Escenario A", "h2"),
          P("Las celdas LTE de 700 MHz de las torres de Claro ubicadas en El Valle, tomadas del formulario RFE-1A "
            "de CONECEL (junio de 2026). S3825 (ELVALLE) no tiene 700 MHz y queda fuera."),
          tabla(filas, [2.6 * cm, 1.7 * cm, 1.7 * cm, 2.2 * cm, 2.6 * cm, 2.2 * cm],
                "Tabla 1. Sectores del Escenario A (los mismos en las dos herramientas).")]
    h += [P("2.2 Escenarios B", "h2"),
          P("A más los sitios recomendados dentro de El Valle por la simulación S16 de cada sesión. Como no tienen "
            "operadora, se les dio la configuración típica de Claro en El Valle a 700 MHz: tres sectores a 0°, "
            "120° y 240°, panel de 16 dBi a 25 m y 43 dBm por sector."),
          tabla([["Sesión", "Sitios en El Valle (celda, rango)", "Sectores en B"],
                 ["2 – modelo final S16", "24987 (7)", "6 + 3 = 9"],
                 ["3 – fuera de bloque", "19900 (7), 24973 (9), 22463 (14)", "6 + 9 = 15"],
                 ["4 – sin distancias", "24973 (3), 23237 (10), 16869 (11)", "6 + 9 = 15"]],
                [3.8 * cm, 7.0 * cm, 3.6 * cm], "Tabla 2. Sitios recomendados por sesión.")]
    h += [P("2.3 Zonas de comparación", "h2"),
          lista([f"<b>Zona servida</b> ({sv.puntos:.0f} puntos, {num(rm_s.area_km2)} km²): las celdas de Voronoi de "
                 "S1394 y S2680 entre todos los sitios LTE de Claro. Es donde lo declarado depende solo de las dos "
                 "torres simuladas. Aquí se calibra y aquí se decide cuál herramienta se parece más a lo declarado.",
                 f"<b>Control</b> ({ct.puntos:.0f} puntos): El Valle fuera de la zona servida. Lo declarado ahí lo "
                 "producen sobre todo S3825 y otros sitios de Claro que no están en el Escenario A, así que la "
                 "simulación está incompleta. Se informa, pero no decide.",
                 f"<b>El Valle</b> ({ev.puntos:.0f} puntos, {num(r['rm', 'calibrado', 'el_valle'].area_km2)} km²): la "
                 "parroquia completa. Contiene 568 de los 659 puntos de la zona servida. En ella se mide la "
                 "Comparación B."])]

    # ---------------------------------------------------------------- 3. herramientas
    red = par["red"]
    h += [P("3. Las dos herramientas", "h1"),
          P("La herramienta en Python es una copia de la de la sesión 6 "
            "(<i>Metodologia/pipeline/sesion_6_cobertura_itm</i>, que queda sin cambios), modificada para que "
            "calcule con las mismas entradas que la red de Radio Mobile. A Radio Mobile no hubo que cambiarle nada: "
            "sus redes, grillas y sectores se leen tal como están en <i>Metodologia/RadioMobile</i>."),
          tabla([["Parámetro", "Radio Mobile", "Python (ITM), configuración elegida"],
                 ["Modelo", "Longley-Rice (ITM 1.2.2)", "ITM de NTIA (itm.dll), ITM_P2P_TLS"],
                 ["Relieve", "Copernicus GLO-30 en .hgt (mapa de 30 m)", "Las mismas teselas .hgt, bilineal, perfil cada 30 m"],
                 ["Frecuencia", "758–803 MHz", f"{num(red['f_mhz'])} MHz (centro de la banda)"],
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
                [3.4 * cm, 6.0 * cm, 7.2 * cm],
                "Tabla 3. Configuración de las dos herramientas. Los valores de Radio Mobile se leyeron del "
                "archivo .net del Escenario A.")]
    h += [P("3.1 Cambios hechos en la copia de Python", "h2"),
          lista(["Recibe como receptores los puntos de la grilla de Radio Mobile, en vez de una malla propia.",
                 "Lee los sectores de <i>unidades_A.csv</i> y <i>unidades_B.csv</i> de Radio Mobile.",
                 "Usa las mismas teselas .hgt que Radio Mobile, en vez del modelo de elevación en UTM.",
                 "Usa la potencia por subportadora y la pérdida de línea de Radio Mobile, así que da RSRP.",
                 "Los parámetros de propagación y el diagrama vertical son configurables, para probar varias "
                 "configuraciones (sección 3.2).",
                 "<b>Corrige un error de la versión original:</b> la librería de NTIA recibe los porcentajes en "
                 "0–100, y la original le pasaba 0,5 (0,5 % de confianza y de confiabilidad). Con eso la señal "
                 "salía unos 7 dB más alta cerca de las torres y unos 49 dB más alta en la mediana del Escenario A.",
                 "Un sitio fuera del relieve disponible da un mensaje de error claro en vez de fallar."])]
    filas = [["Configuración de Python", "Pérdida", "κ zona servida", "κ validación cruzada", "κ control"]]
    for c, f in conf.iterrows():
        kcv = sin_error.loc[f"itm_{c}", "kappa_nivel_cv"]
        marca = " (elegida)" if f.elegida else ("" if f.candidata else " (no candidata)")
        filas.append([f.nombre + marca, f"{f.perdida_db:.0f} dB", k2(f.kappa_nivel_zona_servida), k2(kcv),
                      k2(f.kappa_nivel_control)])
    filas.append(["Radio Mobile, como referencia", f"{cal['rm']:.0f} dB", k2(rm_s.kappa_nivel),
                  k2(sin_error.loc["rm", "kappa_nivel_cv"]), k2(r["rm", "calibrado", "control"].kappa_nivel)])
    h += [P("3.2 Elección de la configuración de Python", "h2"),
          P("Para que cada herramienta entre con su mejor versión, se simularon A y los tres B con seis "
            "configuraciones de Python. A cada una se le aplicó la misma calibración (sección 4.2) y se eligió la de "
            "mayor kappa de nivel en la zona servida. También se simuló la versión original, con su error, solo "
            "como referencia: un fallo del código no es una opción de modelo."),
          tabla(filas, [7.6 * cm, 1.8 * cm, 2.2 * cm, 2.8 * cm, 2.0 * cm],
                "Tabla 4. Configuraciones de Python. κ es el kappa de nivel frente a lo declarado con la pérdida "
                "calibrada: en la zona servida (donde se elige), con validación cruzada (sección 4.4) y en la zona "
                "de control."),
          P(f"La diferencia entre configuraciones la hace casi solo el diagrama vertical. Con 0° de inclinación y "
            f"torres en lomas, el diagrama de 10° atenúa hasta 20 dB a los receptores que quedan bastante más abajo "
            f"que la antena, justo cerca de las torres, donde Claro declara nivel alto. Clima, modo de variabilidad "
            f"y porcentaje de situaciones solo mueven el nivel promedio, que la calibración compensa. En la zona de "
            f"control todas las configuraciones quedan entre {k2(conf.kappa_nivel_control.min())} y "
            f"{k2(conf.kappa_nivel_control.max())}.")]

    # ---------------------------------------------------------------- 4. comparación A
    h += [P("4. Comparación A: escenario actual", "h1"),
          P("4.1 Las dos herramientas entre sí, sin calibrar", "h2"),
          P(f"Antes de calibrar se compara la RSRP de las dos herramientas en los 10 000 puntos. Python da "
            f"{num(abs(g.sesgo_mediano_db))} dB {'más' if g.sesgo_mediano_db > 0 else 'menos'} de señal (mediana) y "
            f"la correlación es de {k2(g.pearson)}. El {num(g.pct_dentro_3db)} % de los puntos difiere en menos de "
            f"3 dB, el {num(g.pct_dentro_6db)} % en menos de 6 dB y el {num(g.pct_dentro_10db)} % en menos de 10 dB."),
          figura("fig03_rsrp_sin_calibrar.png",
                 "Figura 3. RSRP sin calibrar de Radio Mobile (izquierda) y de Python (centro), y la diferencia "
                 "entre ambas (derecha). Azul: Python da menos señal; rojo: da más."),
          figura("fig04_dispersion.png",
                 "Figura 4. Izquierda: RSRP de cada punto según las dos herramientas (la línea discontinua es la "
                 "igualdad). Derecha: distribución de la diferencia en El Valle y en la zona servida (valores "
                 "fuera de ±30 dB acumulados en los extremos).", ANCHO * 0.95)]
    filas = [["Indicador", "Toda la grilla", "Zona servida", "El Valle"]]
    for etiqueta, col, d in [("Puntos", "puntos", 0), ("Diferencia mediana ITM − RM (dB)", "sesgo_mediano_db", 1),
                             ("Desviación de la diferencia (dB)", "desviacion_db", 1),
                             ("Error medio absoluto (dB)", "mae_db", 1),
                             ("Puntos a menos de 6 dB (%)", "pct_dentro_6db", 1),
                             ("Correlación de Pearson", "pearson", 2), ("Correlación de Spearman", "spearman", 2),
                             ("Mismo nivel, sin calibrar (%)", "coincidencia_nivel_sin_calibrar_pct", 1),
                             ("Kappa de nivel, sin calibrar", "kappa_nivel_sin_calibrar", 2),
                             ("Mismo nivel, calibradas (%)", "coincidencia_nivel_calibrado_pct", 1),
                             ("Kappa de nivel, calibradas", "kappa_nivel_calibrado", 2)]:
        filas.append([etiqueta] + [f"{int(x)}" if d == 0 else num(x, d)
                                   for x in (g[col], sv[col], ev[col])])
    h += [tabla(filas, [7.0 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm],
                "Tabla 5. Acuerdo entre Python y Radio Mobile en el Escenario A.")]
    h += [P(f"Las dos herramientas dibujan el mismo patrón: las mismas zonas con señal y las mismas sombras del "
            f"relieve. Las diferencias grandes son puntos sueltos sobre filos de montaña. A menos de 2 km de las "
            f"torres Python da unos 2 dB más que en el resto, porque la configuración elegida no aplica el diagrama "
            f"vertical. Dentro de El Valle, después de "
            f"calibrar, el {num(ev.coincidencia_nivel_calibrado_pct)} % de los puntos cae en el mismo nivel en las "
            f"dos (kappa {k2(ev.kappa_nivel_calibrado)}).")]

    h += [P("4.2 Calibración con la misma regla", "h2"),
          P("Longley-Rice no incluye pérdidas por edificios ni vegetación, y la inclinación de las antenas es "
            "desconocida (0°). Por eso las dos herramientas dan mucha más señal que lo declarado. A cada una se le "
            "resta una pérdida fija, probando de 0 a 100 dB, y se elige la que da el mayor kappa de nivel frente a "
            "lo declarado en la zona servida. Es el mismo procedimiento que se usó antes solo con Radio Mobile, "
            f"y lo reproduce exactamente ({cal['rm']:.0f} dB)."),
          figura("fig05_calibracion.png",
                 f"Figura 5. Kappa de nivel frente a lo declarado según la pérdida fija restada. Los puntos marcan la "
                 f"pérdida elegida en la zona servida. En la zona de control el máximo está más lejos "
                 f"({kmax['rm'].perdida_extra_db:.0f} dB en Radio Mobile y {kmax['itm'].perdida_extra_db:.0f} dB en "
                 f"Python), porque ahí lo declarado viene de sitios que no se simulan.", ANCHO * 0.85),
          tabla([["Herramienta", "Configuración", "Pérdida fija", "Criterio"],
                 ["Radio Mobile", "Red de Metodologia/RadioMobile", f"{cal['rm']:.0f} dB",
                  "Máximo kappa de nivel en la zona servida"],
                 ["Python (ITM)", nombre_conf[elegida].split(" (")[0], f"{cal['itm']:.0f} dB",
                  "Máximo kappa de nivel en la zona servida"]],
                [2.8 * cm, 5.2 * cm, 2.2 * cm, 6.4 * cm],
                "Tabla 6. Pérdida calibrada de cada herramienta. Se usa igual en A y en los tres B.")]

    h += [P("4.3 Cada herramienta frente a lo declarado", "h2"),
          figura("fig06_validacion.png",
                 "Figura 6. Cobertura declarada por Claro (izquierda) y cobertura calibrada de Radio Mobile y de "
                 "Python en el Escenario A.")]
    filas = [["Zona", "Fuente", "Alta", "Media", "Baja", "Sin", "Mismo nivel", "Kappa", "Spearman"]]
    for zona, nombre in (("zona_servida", "Zona servida"), ("el_valle", "El Valle")):
        d = n[(zona, "declarado")]
        filas.append([nombre, "Declarado", num(d.alta), num(d.media), num(d.baja), num(d.sin), "—", "—", "—"])
        for hh, et in (("rm", "Radio Mobile"), ("itm", "Python (ITM)")):
            for etapa, txt in (("sin_calibrar", "sin calibrar"), ("calibrado", f"− {cal[hh]:.0f} dB")):
                x, rr = n[(zona, f"{hh}_{etapa}")], r[hh, etapa, zona]
                filas.append(["", f"{et}, {txt}", num(x.alta), num(x.media), num(x.baja), num(x.sin),
                              num(rr.coincidencia_nivel_pct), k2(rr.kappa_nivel), k2(rr.spearman)])
    h += [tabla(filas, [2.1 * cm, 3.9 * cm, 1.2 * cm, 1.3 * cm, 1.2 * cm, 1.2 * cm, 1.9 * cm, 1.4 * cm, 2.0 * cm],
                "Tabla 7. Porcentaje del área en cada nivel; porcentaje de puntos en el mismo nivel que lo declarado; "
                "kappa de Cohen; y correlación de Spearman entre la RSRP simulada y el nivel declarado.")]
    h += [figura("fig07_matrices.png",
                 "Figura 7. Matrices de confusión en la zona servida, con las dos herramientas calibradas (% de los "
                 "puntos). Las filas son la referencia y las columnas la herramienta comparada.")]

    # 4.4 ¿cuál se parece más?
    nombres_m = {"coincidencia_nivel_pct": "Coincidencia de nivel (%)", "kappa_nivel": "Kappa de nivel",
                 "kappa_ponderado": "Kappa ponderado", "coincidencia_cobertura_pct": "Coincidencia de cobertura (%)",
                 "spearman": "Spearman"}
    sentido = {"favorece_itm": "a favor de Python", "favorece_rm": "a favor de Radio Mobile", "incluye_0": "cruza el 0"}

    def iv(m, met):
        f = cv[m, met]
        dd = 1 if met.endswith("pct") else 2
        return f"{num(f.valor, dd)} [{num(f.ic_inf, dd)}; {num(f.ic_sup, dd)}]"

    filas = [["Métrica", "Radio Mobile", "Python (ITM)", "Diferencia ITM − RM", "Resultado"]]
    for met, et in nombres_m.items():
        f = d1.loc[("itm − rm", met)]
        dd = 1 if met.endswith("pct") else 2
        filas.append([et, iv("rm", met), iv("itm", met),
                      f"{num(f.diferencia, dd)} [{num_ic(f.ic_inf, dd)}; {num_ic(f.ic_sup, dd)}]",
                      sentido[f.resultado]])
    filas_v = [["Bloque", "Python elegida − RM", "Python ajustada − RM"]]
    for lado in sorted(ver.bloque_m.unique()):
        v = ver[(ver.bloque_m == lado) & (ver.zona == "zona_servida_cv")].set_index("comparacion")
        filas_v.append([f"{lado / 1000:g} km".replace(".", ","),
                        f"{v.loc['itm − rm', 'veredicto']} ({v.loc['itm − rm', 'metricas_a_favor_itm']} a favor, "
                        f"{v.loc['itm − rm', 'metricas_a_favor_rm']} en contra)",
                        f"{v.loc['itm_ajustada − rm', 'veredicto']} ({v.loc['itm_ajustada − rm', 'metricas_a_favor_itm']}"
                        f" a favor, {v.loc['itm_ajustada − rm', 'metricas_a_favor_rm']} en contra)"])
    h += [P("4.4 ¿Cuál se parece más a lo declarado?", "h2"),
          P("Una sola cifra no basta para decir que un mapa se parece más que otro. Se usan cinco métricas, cada "
            "una con su intervalo de confianza:"),
          lista(["<b>Coincidencia de nivel</b>: porcentaje de puntos en el mismo nivel que lo declarado.",
                 "<b>Kappa de nivel</b>: la misma coincidencia, descontando la que se daría por azar.",
                 "<b>Kappa ponderado</b>: como kappa, pero confundir niveles vecinos cuenta menos que confundir "
                 "alta con sin cobertura (pesos lineales).",
                 "<b>Coincidencia de cobertura</b>: si acierta dónde hay señal y dónde no, sin mirar el nivel.",
                 "<b>Spearman</b>: si la señal simulada sube donde el nivel declarado sube. No depende de la "
                 "calibración."]),
          P("Para no evaluar con los mismos puntos con que se calibra, la zona servida se divide en bloques de "
            "1 km × 1 km y cada bloque se evalúa con la pérdida calibrada en los demás (validación cruzada "
            "espacial). Los intervalos del 95 % salen de 2000 remuestreos por bloques, porque puntos vecinos no "
            "son independientes. Las dos herramientas se remuestrean juntas, así que la diferencia entre ellas "
            "tiene su propio intervalo."),
          caja(["<b>Regla de decisión, fijada antes de calcular los intervalos.</b> Una herramienta se parece más "
                "a lo declarado si el intervalo de la diferencia excluye el 0 a su favor en al menos 3 de las 5 "
                "métricas y en ninguna en su contra. Si no, «sin diferencia demostrable», o «resultado mixto» si "
                "hay métricas significativas en los dos sentidos."]),
          Spacer(1, 6),
          tabla(filas, [3.9 * cm, 3.3 * cm, 3.3 * cm, 3.4 * cm, 2.7 * cm],
                "Tabla 8. Métricas frente a lo declarado con validación cruzada en la zona servida, con su intervalo "
                "del 95 % entre corchetes (bloques de 1 km)."),
          figura("fig14_intervalos.png",
                 "Figura 8. Arriba: cada métrica con su intervalo del 95 %. Abajo: diferencia con Radio Mobile; si "
                 "la barra cruza el 0, la diferencia no es demostrable. En gris, Python con la configuración "
                 "ajustada a Radio Mobile, como referencia."),
          tabla(filas_v, [2.0 * cm, 7.3 * cm, 7.3 * cm],
                "Tabla 9. Veredicto según el tamaño de los bloques. El principal es el de 1 km."),
          P("4.5 Lectura", "h2"),
          lista([f"<b>Ninguna herramienta se parece a lo declarado de forma demostrablemente mejor.</b> Python "
                 f"acierta algo más el nivel (kappa {k2(cv['itm', 'kappa_nivel'].valor)} frente a "
                 f"{k2(cv['rm', 'kappa_nivel'].valor)}) y Radio Mobile acierta más dónde hay cobertura y el orden de "
                 f"la señal (Spearman {k2(cv['rm', 'spearman'].valor)} frente a {k2(cv['itm', 'spearman'].valor)}). "
                 "Con los intervalos, el resultado depende de la métrica y del tamaño de bloque.",
                 f"<b>Al validar, Radio Mobile pierde más.</b> Con la pérdida ajustada en todos los puntos el kappa "
                 f"es {num(itm_s.kappa_nivel, 3)} en Python y {num(rm_s.kappa_nivel, 3)} en Radio Mobile; con "
                 f"validación cruzada, {num(cv['itm', 'kappa_nivel'].valor, 3)} y "
                 f"{num(cv['rm', 'kappa_nivel'].valor, 3)}. La calibración de Radio Mobile depende más de qué puntos "
                 f"se usen. Aun así, la diferencia entre las dos no es demostrable con bloques de 1 km.",
                 "<b>Las dos comparten la misma limitación:</b> una pérdida fija no corrige que el modelo dé señal "
                 "media donde Claro declara baja. Es un límite del modelo de terreno sin edificios ni vegetación, "
                 "no de una herramienta en particular.",
                 "<b>Las dos son mapas de calidad parecida y moderada</b> (kappa entre 0,35 y 0,40). Por eso importa "
                 "la sección 6: si la conclusión cambiara con la calidad del mapa, no se podría confiar en ninguna."])]

    # ---------------------------------------------------------------- 5. comparación B
    h += [P("5. Comparación B: sitios recomendados", "h1"),
          P("Cada herramienta compara cada Escenario B con su propio Escenario A, con su propia pérdida calibrada, "
            "en los mismos puntos de El Valle. En la sesión 3 Radio Mobile no escribió un punto de su grilla (sobre "
            "el sitio 22463); ese punto se deja fuera para las dos herramientas."),
          figura("fig08_escenarios.png",
                 "Figura 9. Cobertura calibrada de A y de cada B según Radio Mobile (arriba) y Python (abajo). El "
                 "título da el porcentaje de El Valle con cobertura (≥ −140 dBm).")]
    filas = [["Indicador (El Valle)", "Herram.", "A actual", "B sesión 2", "B sesión 3", "B sesión 4"]]
    for etiqueta, a_col, b_col, u in [("Con cobertura (≥ −140 dBm)", "cubierto_A_pct", "cubierto_B_pct", " %"),
                                      ("Media o mejor (≥ −120 dBm)", "media_o_mejor_A_pct", "media_o_mejor_B_pct", " %"),
                                      ("Alta (≥ −100 dBm)", "alta_A_pct", "alta_B_pct", " %"),
                                      ("Área que gana cobertura", None, "cubierto_gana_km2", " km²"),
                                      ("Área que sube de nivel", None, "sube_de_nivel_km2", " km²"),
                                      ("Área que sube, por sitio nuevo", None, "sube_de_nivel_km2_por_sitio", " km²"),
                                      ("RSRP mediana (dBm)", "rsrp_mediana_A_dbm", "rsrp_mediana_B_dbm", "")]:
        for k, (hh, et) in enumerate((("rm", "RM"), ("itm", "ITM"))):
            a = num(getattr(b[hh, "S2"], a_col)) + u if a_col else "—"
            filas.append([etiqueta if k == 0 else "", et, a] +
                         [num(getattr(b[hh, s], b_col)) + u for s in SESIONES])
    h += [tabla(filas, [4.6 * cm, 1.9 * cm, 2.3 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm],
                f"Tabla 10. Cada Escenario B frente a su A, por herramienta (El Valle, "
                f"{num(r['rm', 'calibrado', 'el_valle'].area_km2)} km²). En ningún punto B queda por debajo de A.")]
    h += [figura("fig09_niveles.png",
                 "Figura 10. Reparto del área de El Valle por nivel en cada escenario y herramienta (%).", ANCHO * 0.9),
          figura("fig10_ganancia.png",
                 "Figura 11. Indicadores de la mejora por sesión según cada herramienta: cobertura en B, área que "
                 "sube de nivel y área que sube por sitio nuevo. En A la cobertura es "
                 f"{num(b['rm', 'S2'].cubierto_A_pct)} % (Radio Mobile) y {num(b['itm', 'S2'].cubierto_A_pct)} % "
                 "(Python).")]
    filas = [["Indicador", "Herramienta", "1.º", "2.º", "3.º"]]
    nombres = {"sube_de_nivel_km2": "Área que sube de nivel", "sube_de_nivel_km2_por_sitio": "Sube por sitio nuevo",
               "cubierto_B_pct": "Cobertura en B", "media_o_mejor_B_pct": "Media o mejor en B"}
    for m in nombres:
        for k, hh in enumerate(("rm", "itm")):
            o = rk[(rk.metrica == m) & (rk.herramienta == hh)].orden.iloc[0].split(" > ")
            filas.append([nombres[m] if k == 0 else "", "Radio Mobile" if hh == "rm" else "Python (ITM)"] +
                         [NOMBRE_ESC[s] for s in o])
    h += [tabla(filas, [4.4 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm],
                "Tabla 11. Orden de las sesiones según cada herramienta.")]
    h += [figura("fig11_acuerdo_mejora.png",
                 "Figura 12. Dónde sube el nivel de cobertura al pasar de A a B: en verde, según las dos "
                 "herramientas; en azul, solo según Radio Mobile; en naranja, solo según Python. El título da el "
                 "kappa entre las dos.")]
    filas = [["Indicador (El Valle)", "B sesión 2", "B sesión 3", "B sesión 4"]]
    for etiqueta, col, d, u in [("Sube en las dos (km²)", "suben_en_ambas_km2", 1, ""),
                                ("Sube solo en Radio Mobile (km²)", "solo_rm_km2", 1, ""),
                                ("Sube solo en Python (km²)", "solo_itm_km2", 1, ""),
                                ("Puntos donde coinciden (sube / no sube)", "coincidencia_sube_pct", 1, " %"),
                                ("Kappa de «sube de nivel»", "kappa_sube", 2, ""),
                                ("Intersección / unión de lo que sube", "iou_sube", 2, ""),
                                ("Correlación de la mejora en dB (Pearson)", "pearson_mejora_db", 2, ""),
                                ("Diferencia mediana de la mejora, ITM − RM (dB)", "dif_mediana_mejora_db", 1, "")]:
        filas.append([etiqueta] + [num(am.loc[s, col], d) + u for s in SESIONES])
    h += [tabla(filas, [7.6 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm],
                "Tabla 12. Acuerdo entre las mejoras de las dos herramientas. Las correlaciones y la diferencia en dB "
                "se calculan solo donde alguna herramienta ve mejora.")]
    h += [figura("fig12_rsrp.png",
                 "Figura 13. Porcentaje de El Valle con una RSRP calibrada igual o mayor que cada valor, por "
                 "herramienta. Las líneas verticales son los umbrales de baja, media y alta.", ANCHO * 0.95)]
    s2r, s3r, s4r = (b["rm", s] for s in SESIONES)
    s2i, s3i, s4i = (b["itm", s] for s in SESIONES)
    dif_cub_b = [b["rm", s].cubierto_B_pct - b["itm", s].cubierto_B_pct for s in SESIONES]
    h += [P("5.1 Lectura", "h2"),
          lista([f"<b>Las dos herramientas llegan a la misma conclusión.</b> La sesión 3 da la mayor mejora total "
                 f"({num(s3r.sube_de_nivel_km2)} km² en Radio Mobile y {num(s3i.sube_de_nivel_km2)} km² en Python), "
                 f"la 4 queda muy cerca ({num(s4r.sube_de_nivel_km2)} y {num(s4i.sube_de_nivel_km2)} km²) y la 2 "
                 f"es la de mayor mejora por sitio ({num(s2r.sube_de_nivel_km2_por_sitio)} y "
                 f"{num(s2i.sube_de_nivel_km2_por_sitio)} km²). El orden es el mismo en los cuatro indicadores.",
                 f"<b>La magnitud también coincide.</b> El área que sube de nivel difiere entre "
                 f"{num(min(dif_sube))} % y {num(max(dif_sube))} % entre las dos (Python respecto de Radio Mobile). "
                 f"La cobertura en B es entre {num(min(dif_cub_b))} y {num(max(dif_cub_b))} puntos menor en Python "
                 f"porque su A ya lo es; la ganancia B − A es prácticamente la misma.",
                 f"<b>Mejoran los mismos lugares.</b> Entre el {num(am.coincidencia_sube_pct.min())} % y el "
                 f"{num(am.coincidencia_sube_pct.max())} % de El Valle queda igual en las dos (sube o no sube), con "
                 f"kappa de {k2(am.kappa_sube.min())} a {k2(am.kappa_sube.max())}. Lo que difiere son bordes de zonas "
                 f"y puntos sueltos en laderas, no zonas completas.",
                 f"<b>La mayor diferencia está en la clase alta.</b> Python da menos área en alta, tanto en A "
                 f"({num(s2i.alta_A_pct)} % frente a {num(s2r.alta_A_pct)} %) como en B. Es una clase pequeña, "
                 f"cerca de las torres, donde unos pocos dB cambian el nivel. No cambia las conclusiones."])]

    # ---------------------------------------------------------------- 6. estabilidad
    filas = [["Tramo de kappa", "Mapas", "Orden 3 > 4 > 2", "S2 última", "Sube S2 (km²)", "Sube S3 (km²)",
              "Sube S4 (km²)"]]
    for f in tramos.itertuples():
        filas.append([reporte_figuras.etiqueta_tramo(f.tramo_kappa), f"{f.mapas}", f"{num(f.pct_orden_referencia, 0)} %",
                      f"{num(f.pct_s2_ultima, 0)} %",
                      f"{num(f.sube_S2_media_km2)} ± {num(f.sube_S2_desv_km2)}",
                      f"{num(f.sube_S3_media_km2)} ± {num(f.sube_S3_desv_km2)}",
                      f"{num(f.sube_S4_media_km2)} ± {num(f.sube_S4_desv_km2)}"])
    rmx = sin_error.loc["rm"]
    h += [P("6. Estabilidad: ¿depende la conclusión de la calidad del mapa?", "h1"),
          P("Las dos herramientas dan mapas de calidad parecida y moderada. Si existiera una herramienta que "
            "reprodujera mejor lo declarado, ¿cambiaría la recomendación? No se puede fabricar un mapa mejor, pero "
            "sí mapas peores. La idea es medir cómo cambian los resultados de la Comparación B a lo largo de todo "
            "el rango de calidad: si el orden se mantiene y la dispersión baja a medida que el mapa mejora, la "
            "conclusión no es un accidente de la herramienta elegida."),
          P("6.1 Mapas", "h2"),
          lista([f"Radio Mobile, las seis configuraciones de Python de la sección 3.2 y la versión original, "
                 f"sin cambios.",
                 f"{(mapas.error_db > 0).sum()} mapas degradados a propósito a partir de dos configuraciones de "
                 f"Python (la elegida y la ajustada a Radio Mobile). A la pérdida de cada sitio se le suma un error "
                 f"aleatorio que varía suavemente en el espacio (longitud de correlación de 1 km), con desviación de "
                 f"2 a 16 dB y 30 repeticiones por nivel. Un sitio que está en A y en B lleva el mismo error en los "
                 f"dos; cada sitio nuevo lleva el suyo. Así se imita un modelo peor sin inventar mejoras.",
                 "Con cada mapa se repite todo: calibración en la zona servida, las cinco métricas con validación "
                 "cruzada y la Comparación B en El Valle.",
                 "Para comparar las tres sesiones con los mismos puntos, el punto que Radio Mobile no escribió en la "
                 "sesión 3 se deja fuera en las tres, no solo en la 3 como en la sección 5. Por eso aquí las "
                 "sesiones 2 y 4 tienen un punto menos (0,02 km²) que en la tabla 10."]),
          P("6.2 Resultados", "h2"),
          figura("fig15_estabilidad.png",
                 "Figura 14. Izquierda: área de El Valle que sube de nivel en cada sesión frente al kappa del mapa A "
                 "(puntos: mapas degradados; rombos: configuraciones de Python; cuadros: Radio Mobile; líneas: media "
                 "por tramo). Derecha: dispersión del área que sube y porcentaje de mapas con el orden S3 > S4 > S2, "
                 "por tramo de kappa."),
          tabla(filas, [2.4 * cm, 1.4 * cm, 2.4 * cm, 1.7 * cm, 2.9 * cm, 2.9 * cm, 2.9 * cm],
                "Tabla 13. Resultados de la Comparación B por tramo de kappa (validación cruzada): media ± "
                "desviación del área que sube de nivel y porcentaje de mapas con cada orden."),
          figura("fig16_estabilidad_metricas.png",
                 "Figura 15. El mismo resultado con cada una de las cinco métricas en el eje horizontal. Los "
                 "cuadros con borde son Radio Mobile.")]
    h += [P("6.3 Orden de las sesiones según la pérdida calibrada", "h2"),
          P(f"Con los mapas de las dos herramientas, se calculó el área que sube de nivel para cada pérdida fija de "
            f"0 a 100 dB. El orden S3 > S4 > S2 se mantiene de 0 a {rango['rm'] - 1} dB en Radio Mobile y de 0 a "
            f"{rango['itm'] - 1} dB en Python, muy lejos de las pérdidas calibradas ({cal['rm']:.0f} y "
            f"{cal['itm']:.0f} dB). Solo cambia cuando casi todo El Valle queda sin cobertura y las áreas que suben "
            f"son mínimas."),
          figura("fig13_orden_perdida.png",
                 "Figura 16. Área de El Valle que sube de nivel en cada sesión, según la pérdida fija restada. La "
                 "línea punteada marca la pérdida calibrada de cada herramienta.", ANCHO * 0.95)]
    h += [P("6.4 Lectura", "h2"),
          lista([f"<b>La sesión 2 queda última en todos los mapas</b> ({len(mapas)} de {len(mapas)}). Era lo "
                 "esperable: tiene un sitio contra tres.",
                 f"<b>S3 frente a S4 es la prueba exigente, y se aclara a medida que el mapa mejora.</b> El orden "
                 f"S3 > S4 > S2 aparece en el {num(t_bajo.pct_orden_referencia, 0)} % de los mapas con kappa "
                 f"{reporte_figuras.etiqueta_tramo(t_bajo.tramo_kappa)} y en el {num(t_alto.pct_orden_referencia, 0)} % "
                 f"de los mapas con kappa {reporte_figuras.etiqueta_tramo(t_alto.tramo_kappa)}.",
                 f"<b>Los resultados convergen.</b> La desviación del área que sube en la sesión 3 baja de "
                 f"{num(t_bajo.sube_S3_desv_km2)} a {num(t_alto.sube_S3_desv_km2)} km², y la media se acerca a "
                 f"{num(t_alto.sube_S3_media_km2)} km² (sesión 3), {num(t_alto.sube_S4_media_km2)} km² (sesión 4) y "
                 f"{num(t_alto.sube_S2_media_km2)} km² (sesión 2). Radio Mobile cae en esa misma zona "
                 f"({num(rmx.sube_S3_km2)}, {num(rmx.sube_S4_km2)} y {num(rmx.sube_S2_km2)} km², con los "
                 f"puntos de la sección 6.1).",
                 "<b>Lo mismo pasa con las cinco métricas</b> (figura 15), salvo con la coincidencia de cobertura, "
                 "que casi no distingue mapas buenos de malos porque gran parte de El Valle queda cubierta en todos.",
                 "<b>Alcance:</b> los mapas convergen hacia lo que daría un mapa parecido a lo declarado, que es el "
                 "modelo de Claro y no una medición de campo. Es la mejor referencia disponible, pero no garantiza "
                 "que la cobertura real sea esa."])]

    # ---------------------------------------------------------------- 7. conclusiones
    h += [P("7. Conclusiones y limitaciones", "h1"),
          lista([f"Con la misma red, la herramienta en Python sigue a Radio Mobile punto a punto (correlación "
                 f"{k2(g.pearson)}) y dibuja el mismo patrón espacial.",
                 "Cada herramienta entró con su mejor versión. Con cinco métricas, validación cruzada e intervalos "
                 f"de confianza, el veredicto es «{v_itm.veredicto}»: Python acierta algo más el nivel y Radio "
                 "Mobile acierta más dónde hay cobertura. Ninguna se parece a lo declarado de forma claramente mejor.",
                 "En la Comparación B las dos dan el mismo orden de las sesiones, casi la misma área de mejora y las "
                 "mismas zonas que mejoran.",
                 f"La conclusión no depende de la calidad del mapa: en {len(mapas)} mapas la sesión 2 queda última "
                 "siempre, y a medida que el mapa se parece más a lo declarado el orden S3 > S4 > S2 se vuelve "
                 "unánime y el área de mejora converge. Una herramienta mejor no cambiaría la recomendación.",
                 "Por lo tanto, la herramienta en Python puede sustituir a Radio Mobile para probar ubicaciones "
                 "recomendadas de forma automática, con la ventaja de no depender del dibujo manual de cada red."]),
          P("Limitaciones", "h2"),
          lista(["Solo se simula Claro a 700 MHz en El Valle; lo declarado incluye todas sus bandas y torres. Por "
                 "eso la comparación con lo declarado se limita a la zona servida.",
                 "La inclinación de las antenas es desconocida (0°) y los sitios recomendados usan una configuración "
                 "supuesta. Con 0° de inclinación, el diagrama vertical es el supuesto que más pesa cerca de las "
                 "torres; conocer la inclinación real mejoraría las dos herramientas.",
                 "La calibración es un único valor por herramienta y no corrige la sobreestimación de la clase media "
                 "donde Claro declara baja.",
                 "Las dos herramientas comparten el modelo de propagación (Longley-Rice). Que coincidan muestra que la "
                 "implementación en Python es correcta, no que el modelo sea exacto; eso lo mide la comparación con "
                 "lo declarado.",
                 "Lo declarado es un modelo de Claro, no una medición. «Parecerse más a lo declarado» no es lo mismo "
                 "que parecerse más a la realidad.",
                 "Los mapas degradados salen de Python; Radio Mobile solo aporta un mapa, porque su resultado no se "
                 "puede separar por sitio."])]

    # ---------------------------------------------------------------- anexo
    h += [P("Anexo: archivos y cómo repetir el análisis", "h1"),
          tabla([["Archivo o carpeta", "Contenido"],
                 ["herramienta_itm/scripts/cobertura_itm.py", "Copia modificada de la herramienta en Python"],
                 ["herramienta_itm/scripts/lib/itm.dll", "ITM de NTIA compilado"],
                 ["scripts/comun.py", "Rutas, zonas, configuraciones de Python y métricas"],
                 ["scripts/simular_itm.py", "Simula A y los tres B con cada configuración de Python"],
                 ["scripts/comparacion_A.py", "Elección de configuración, calibración, intervalos y Comparación A"],
                 ["scripts/comparacion_B.py", "Comparación B"],
                 ["scripts/estabilidad.py", "Mapas degradados, curva de estabilidad y orden según la pérdida"],
                 ["scripts/reporte_figuras.py, reporte_pdf.py", "Figuras y este reporte"],
                 ["resultados/simulaciones/itm_*/", "RSRP de Python por configuración y escenario, y parámetros"],
                 ["resultados/comparacion_A/", "Configuraciones, calibración, métricas, intervalos, veredicto, "
                                               "matrices y puntos (GPKG)"],
                 ["resultados/comparacion_B/", "Métricas por herramienta, acuerdo, orden, transiciones y puntos"],
                 ["resultados/estabilidad/", "Cada mapa con sus métricas y resultados de B, tramos y orden según "
                                             "la pérdida"]],
                [6.4 * cm, 10.2 * cm]),
          P("Orden de ejecución, desde la raíz del repositorio. Los cuatro primeros con el entorno del pipeline "
            "(<i>Metodologia\\pipeline\\.venv\\Scripts\\python.exe</i>) y el último con un Python que tenga "
            "reportlab:"),
          lista(["<i>AnalisisResultados\\scripts\\simular_itm.py</i>",
                 "<i>AnalisisResultados\\scripts\\comparacion_A.py</i>",
                 "<i>AnalisisResultados\\scripts\\comparacion_B.py</i>",
                 "<i>AnalisisResultados\\scripts\\estabilidad.py</i>",
                 "<i>AnalisisResultados\\scripts\\reporte_pdf.py</i> (genera también las figuras)"])]
    return h


def main():
    reporte_figuras.main()
    doc = SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm,
                            topMargin=2.0 * cm, bottomMargin=2.0 * cm,
                            title="Comparación A y B: Radio Mobile frente a Python (ITM)",
                            author="Freddy López", subject="Claro LTE 700 MHz, El Valle")
    doc.build(contenido(), onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"PDF: {SALIDA.relative_to(ANALISIS)}")


if __name__ == "__main__":
    main()
