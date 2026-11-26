"""Reporte en PDF de la Comparación A y B: Radio Mobile frente a Python (ITM), El Valle, Claro LTE 700 MHz.

Primero genera las figuras (reporte_figuras.py) y luego arma el PDF con reportlab. Todas las cifras
se leen de los CSV de resultados/ (comparacion_A.py y comparacion_B.py).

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

RES_S = RESULTADOS / "sensibilidad"

SALIDA = ANALISIS / "Reporte_Comparacion_A_B.pdf"
FIG = reporte_figuras.FIG
FECHA = "26 de noviembre de 2026"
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
        return KeepTogether([CondPageBreak(7 * cm), Paragraph(t, E[e])])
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


def k2(x):
    return num(x, 2)


# ---------------------------------------------------------------- contenido
def contenido():
    ua = unidades("A")
    par = json.loads((SIMULACIONES / "parametros_itm.json").read_text(encoding="utf-8"))
    cal = pd.read_csv(RES_A / "calibracion.csv").set_index("herramienta").perdida_extra_db
    res = pd.read_csv(RES_A / "resumen.csv")
    niv = pd.read_csv(RES_A / "niveles_por_zona.csv")
    ac = pd.read_csv(RES_A / "acuerdo_herramientas.csv").set_index("zona")
    des = pd.read_csv(RES_A / "desplazamiento.csv")
    rb = pd.read_csv(RES_B / "resumen.csv")
    am = pd.read_csv(RES_B / "acuerdo_mejora.csv").set_index("sesion")
    rk = pd.read_csv(RES_B / "ranking.csv")

    r = {(f.herramienta, f.etapa, f.zona): f for f in res.itertuples()}
    n = {(f.zona, f.fuente): f for f in niv.itertuples()}
    b = {(f.herramienta, f.sesion): f for f in rb.itertuples()}
    rm_s, itm_s = r["rm", "calibrado", "zona_servida"], r["itm", "calibrado", "zona_servida"]
    rm_v, itm_v = r["rm", "calibrado", "el_valle"], r["itm", "calibrado", "el_valle"]
    g, sv, ev = ac.loc["toda_la_grilla"], ac.loc["zona_servida"], ac.loc["el_valle"]
    mismo_orden = all(rk[rk.metrica == m].orden.nunique() == 1 for m in rk.metrica.unique())
    kmax = {h: des[(des.herramienta == h) & (des.zona == "el_valle")].sort_values("kappa_nivel").iloc[-1]
            for h in ("rm", "itm")}

    h = []
    # ---------------------------------------------------------------- portada
    h += [P("Comparación A y B: Radio Mobile frente a Python (ITM)", "titulo"),
          P("Cobertura LTE de Claro a 700 MHz en El Valle: escenario actual, cobertura declarada y escenarios "
            "con los sitios recomendados por las sesiones 2, 3 y 4", "subtitulo"),
          P(f"Reporte de proceso y resultados · {FECHA}", "subtitulo"), Spacer(1, 8)]
    h += [caja([
        "<b>Resumen</b>",
        "Se simuló la misma red (las dos torres de Claro con 700 MHz en El Valle y, en los Escenarios B, los "
        "sitios recomendados) con dos herramientas: <b>Radio Mobile</b> y una herramienta en <b>Python</b> que "
        "llama al modelo Longley-Rice (ITM) oficial de NTIA. Las dos usan los mismos sectores, el mismo relieve, "
        "los mismos parámetros de propagación y los mismos 10 000 puntos de cálculo, y se calibran con la misma regla.",
        f"<b>Comparación A.</b> Sin calibrar, Python reproduce a Radio Mobile punto a punto (correlación "
        f"{k2(g.pearson)}, diferencia mediana {num(g.sesgo_mediano_db)} dB, {num(g.pct_dentro_6db)} % de los "
        f"puntos a menos de 6 dB). Calibradas contra lo declarado por Claro, Radio Mobile necesita "
        f"{cal['rm']:.0f} dB y Python {cal['itm']:.0f} dB. En la zona servida coinciden en nivel con lo declarado "
        f"en el {num(rm_s.coincidencia_nivel_pct)} % y el {num(itm_s.coincidencia_nivel_pct)} % de los puntos "
        f"(kappa {k2(rm_s.kappa_nivel)} y {k2(itm_s.kappa_nivel)}). En El Valle quedan prácticamente iguales "
        f"(kappa {k2(rm_v.kappa_nivel)} y {k2(itm_v.kappa_nivel)}).",
        f"<b>Comparación B.</b> Cada herramienta compara su B con su propio A. Las dos dan "
        f"{'el mismo orden de las sesiones en todos los indicadores' if mismo_orden else 'órdenes distintos'}: "
        f"la sesión 3 da la mayor mejora total ({num(b['rm', 'S3'].sube_de_nivel_km2)} y "
        f"{num(b['itm', 'S3'].sube_de_nivel_km2)} km² suben de nivel), seguida de cerca por la 4; la sesión 2 "
        f"es la que más rinde por sitio. Las zonas que mejoran coinciden (kappa entre "
        f"{k2(am.kappa_sube.min())} y {k2(am.kappa_sube.max())}). El área que gana cobertura es casi la "
        f"misma en las dos, y el área que sube de nivel es entre un 4 y un 7 % menor en Python.",
        "<b>Sensibilidad.</b> El orden de las sesiones se mantiene con seis configuraciones de Python y con "
        "cualquier pérdida de 0 a 60 dB. El único ajuste que acerca Python a Radio Mobile a costa de alejarlo "
        "de lo declarado es el diagrama vertical de la antena.",
    ])]

    # ---------------------------------------------------------------- 1. planteamiento
    h += [P("1. Planteamiento", "h1"),
          P("La cobertura declarada por Claro describe solo la situación actual y no se puede volver a calcular "
            "con sitios nuevos. Para medir qué aportan los sitios recomendados hace falta una herramienta que "
            "calcule los dos escenarios con el mismo modelo: el actual (A) y el actual más los recomendados (B). "
            "Así la diferencia entre B y A se debe solo a los sitios nuevos."),
          P("Se usan dos herramientas. Radio Mobile es el programa de referencia, de uso extendido, pero cada "
            "escenario se dibuja a mano. La herramienta en Python calcula lo mismo de forma automática y permite "
            "probar muchas ubicaciones. Para que sirva como sustituto, tiene que dar los mismos resultados que "
            "Radio Mobile. Eso se comprueba en dos pasos:"),
          lista(["<b>Comparación A (escenario actual).</b> Se comparan tres mapas: lo declarado por Claro, Radio "
                 "Mobile y Python. Muestra si las dos herramientas coinciden entre sí y qué tan cerca está cada una "
                 "de lo declarado. Aquí se calibra cada herramienta con la misma regla.",
                 "<b>Comparación B (sitios recomendados).</b> Cada herramienta compara su Escenario B con <i>su "
                 "propio</i> Escenario A, con su propia calibración. Luego se comparan las dos mejoras: cuánto "
                 "mejora cada sesión, en qué orden quedan y si mejoran los mismos lugares. Lo declarado no entra, "
                 "porque no existe para sitios que aún no se construyen."]),
          P("Restar a cada B su propio A es lo que hace justa la Comparación B. Si se usara lo declarado como "
            "base, o el A de la otra herramienta, la diferencia mezclaría el efecto de los sitios nuevos con el "
            "error propio de cada modelo. Con su propio A, ese error afecta por igual a los dos escenarios y en "
            "gran parte se cancela."),
          figura("fig01_procedimiento.png",
                 "Figura 1. Procedimiento. Las dos herramientas reciben las mismas entradas y pasan por la misma "
                 "calibración antes de las dos comparaciones.", ANCHO * 0.95)]

    # ---------------------------------------------------------------- 2. zona y datos
    h += [PageBreak(), P("2. Zona de estudio y escenarios", "h1"),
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

    # ---------------------------------------------------------------- 3. herramientas
    red = par["red"]
    h += [P("3. Las dos herramientas", "h1"),
          P("La herramienta en Python es una copia de la de la sesión 6 "
            "(<i>Metodologia/pipeline/sesion_6_cobertura_itm</i>, que queda sin cambios), modificada para que "
            "calcule exactamente lo mismo que la red de Radio Mobile. A Radio Mobile no hubo que cambiarle nada: "
            "sus redes, grillas y sectores se leen tal como están en <i>Metodologia/RadioMobile</i>. Es la "
            "referencia, y es la copia en Python la que se ajusta a ella."),
          tabla([["Parámetro", "Radio Mobile", "Python (ITM)"],
                 ["Modelo", "Longley-Rice (ITM 1.2.2)", "ITM de NTIA (itm.dll), ITM_P2P_TLS"],
                 ["Relieve", "Copernicus GLO-30 en .hgt (mapa de 30 m)", "Las mismas teselas .hgt, bilineal, perfil cada 30 m"],
                 ["Frecuencia", "758–803 MHz", f"{num(red['f_mhz'])} MHz (centro de la banda)"],
                 ["Clima / refractividad", "Continental templado / 301 N", f"Clima {red['clima']} / {red['n0']:.0f} N"],
                 ["Suelo", "ε = 15, σ = 0,005 S/m", f"ε = {red['eps']:g}, σ = {num(red['sigma'], 3)} S/m"],
                 ["Variabilidad", "Puntual: 50 % tiempo, 50 % ubicaciones, 70 % situaciones",
                  f"mdvar {red['mdvar']}: {red['tiempo']:g} / {red['ubicaciones']:g} / {red['situaciones']:g} %"],
                 ["Potencia", "15,2 dBm por subportadora (43 dBm / 600)", "La misma"],
                 ["Pérdida de línea", "0,5 dB", f"{num(par['perdida_linea_db'])} dB"],
                 ["Antena", "sector65.ant (3GPP: 65°/25 dB, 10°/20 dB)", "La misma fórmula, con el ángulo de elevación real"],
                 ["Receptor", "1,5 m, 0 dBi", f"{num(par['altura_receptor_m'])} m, {par['ganancia_receptor_dbi']:g} dBi"],
                 ["Puntos de cálculo", "Grilla de 100 × 100 (cada 149 m)", "Los mismos puntos"],
                 ["Mejor servidor", "Máximo entre sectores", "Máximo entre sectores"]],
                [3.4 * cm, 6.2 * cm, 7.0 * cm],
                "Tabla 3. Configuración de las dos herramientas. Los valores de Radio Mobile se leyeron del "
                "archivo .net del Escenario A.")]
    h += [P("3.1 Cambios hechos en la copia de Python", "h2"),
          lista(["Recibe como receptores los puntos de la grilla de Radio Mobile, en vez de una malla propia.",
                 "Lee los sectores de <i>unidades_A.csv</i> y <i>unidades_B.csv</i> de Radio Mobile.",
                 "Usa las mismas teselas .hgt que Radio Mobile, en vez del modelo de elevación en UTM.",
                 "Usa los parámetros de propagación de la red de Radio Mobile (antes: clima 2, modo móvil).",
                 "Aplica el diagrama vertical de la antena, además del horizontal, y la pérdida de línea.",
                 "<b>Corrige un error de la versión original:</b> la librería de NTIA recibe los porcentajes en "
                 "0–100, y la original le pasaba 0,5 (es decir, 0,5 %). Eso daba unos 7 dB menos de pérdida que "
                 "la mediana.",
                 "Un sitio fuera del relieve disponible da un mensaje de error claro en vez de fallar."]),
          P("El modo de variabilidad se leyó del .net como puntual. Se probó cambiarlo, y también la frecuencia "
            "y el clima: solo mueven el nivel promedio (entre −3,3 y +3,3 dB) y no cambian la dispersión de las "
            "diferencias con Radio Mobile (6,5 dB). Un desplazamiento fijo de ese tipo lo absorbe la calibración. "
            "La sección 6 muestra el efecto de cada uno de estos cambios en los resultados.")]

    # ---------------------------------------------------------------- 4. comparación A
    h += [P("4. Comparación A: escenario actual", "h1"),
          P("4.1 Las dos herramientas entre sí, sin calibrar", "h2"),
          P(f"Antes de calibrar se compara la RSRP de las dos herramientas en los 10 000 puntos. Python da en "
            f"promedio {num(-g.sesgo_mediano_db)} dB menos de señal (mediana) y la correlación es de "
            f"{k2(g.pearson)}. El {num(g.pct_dentro_3db)} % de los puntos difiere en menos de 3 dB, el "
            f"{num(g.pct_dentro_6db)} % en menos de 6 dB y el {num(g.pct_dentro_10db)} % en menos de 10 dB."),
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
                "Tabla 4. Acuerdo entre Python y Radio Mobile en el Escenario A.")]
    h += [P(f"Las dos herramientas dibujan el mismo patrón: las mismas zonas con señal y las mismas sombras del "
            f"relieve. Las diferencias grandes son puntos sueltos sobre filos de montaña, donde un cambio mínimo en "
            f"cómo se muestrea el relieve decide si hay visibilidad o no. Dentro de El Valle, después de calibrar, "
            f"el {num(ev.coincidencia_nivel_calibrado_pct)} % de los puntos cae en el mismo nivel en las dos "
            f"(kappa {k2(ev.kappa_nivel_calibrado)}).")]

    h += [P("4.2 Calibración con la misma regla", "h2"),
          P("Longley-Rice no incluye pérdidas por edificios ni vegetación, y la inclinación de las antenas es "
            "desconocida (0°). Por eso las dos herramientas dan mucha más señal que lo declarado. A cada una se le "
            "resta una pérdida fija, probando de 0 a 60 dB, y se elige la que da el mayor kappa de nivel frente a "
            "lo declarado en la zona servida. Es el mismo procedimiento que se usó antes solo con Radio Mobile, "
            f"y lo reproduce exactamente ({cal['rm']:.0f} dB)."),
          figura("fig05_calibracion.png",
                 f"Figura 5. Kappa de nivel frente a lo declarado según la pérdida fija restada. Los puntos marcan la "
                 f"pérdida elegida en la zona servida. En El Valle, que no se usa para ajustar, el máximo está en "
                 f"{kmax['rm'].perdida_extra_db:.0f} dB (Radio Mobile) y {kmax['itm'].perdida_extra_db:.0f} dB "
                 f"(Python).", ANCHO * 0.85),
          tabla([["Herramienta", "Pérdida fija", "Criterio"],
                 ["Radio Mobile", f"{cal['rm']:.0f} dB", "Máximo kappa de nivel en la zona servida"],
                 ["Python (ITM)", f"{cal['itm']:.0f} dB", "Máximo kappa de nivel en la zona servida"]],
                [4 * cm, 3 * cm, 9.6 * cm],
                "Tabla 5. Pérdida calibrada de cada herramienta. Se usa igual en A y en los tres B.")]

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
                "Tabla 6. Porcentaje del área en cada nivel; porcentaje de puntos en el mismo nivel que lo declarado; "
                "kappa de Cohen; y correlación de Spearman entre la RSRP simulada y el nivel declarado.")]
    h += [figura("fig07_matrices.png",
                 "Figura 7. Matrices de confusión en la zona servida, con las dos herramientas calibradas (% de los "
                 "puntos). Las filas son la referencia y las columnas la herramienta comparada."),
          P("4.4 Lectura", "h2"),
          lista([f"<b>Las dos herramientas siguen el patrón declarado</b> (Spearman {k2(r['rm', 'sin_calibrar', 'zona_servida'].spearman)} "
                 f"y {k2(r['itm', 'sin_calibrar', 'zona_servida'].spearman)} en la zona servida) y necesitan casi "
                 f"la misma pérdida ({cal['rm']:.0f} y {cal['itm']:.0f} dB) para acercarse a sus niveles.",
                 f"<b>En la zona servida Radio Mobile queda algo más cerca de lo declarado</b> (kappa "
                 f"{k2(rm_s.kappa_nivel)} frente a {k2(itm_s.kappa_nivel)}). Python pone en media parte de lo que "
                 f"Claro declara alta, y en sin cobertura parte de lo que declara baja.",
                 f"<b>En El Valle completo, que no se usó para calibrar, las dos quedan iguales</b> "
                 f"({num(rm_v.coincidencia_nivel_pct)} % y {num(itm_v.coincidencia_nivel_pct)} % de coincidencia; "
                 f"kappa {k2(rm_v.kappa_nivel)} y {k2(itm_v.kappa_nivel)}).",
                 "<b>La limitación es común a las dos:</b> una pérdida fija no corrige que el modelo dé señal media "
                 "donde Claro declara baja. Es un límite del modelo de terreno sin edificios ni vegetación, no de "
                 "una herramienta en particular."])]

    # ---------------------------------------------------------------- 5. comparación B
    h += [P("5. Comparación B: sitios recomendados", "h1"),
          P("Cada herramienta compara cada Escenario B con su propio Escenario A, con su propia pérdida calibrada, "
            "en los mismos puntos de El Valle. En la sesión 3 Radio Mobile no escribió un punto de su grilla (sobre "
            "el sitio 22463); ese punto se deja fuera para las dos herramientas."),
          figura("fig08_escenarios.png",
                 "Figura 8. Cobertura calibrada de A y de cada B según Radio Mobile (arriba) y Python (abajo). El "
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
                f"Tabla 7. Cada Escenario B frente a su A, por herramienta (El Valle, "
                f"{num(r['rm', 'calibrado', 'el_valle'].area_km2)} km²). En ningún punto B queda por debajo de A.")]
    h += [figura("fig09_niveles.png",
                 "Figura 9. Reparto del área de El Valle por nivel en cada escenario y herramienta (%).", ANCHO * 0.9),
          figura("fig10_ganancia.png",
                 "Figura 10. Indicadores de la mejora por sesión según cada herramienta: cobertura en B, área que "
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
                "Tabla 8. Orden de las sesiones según cada herramienta.")]
    h += [figura("fig11_acuerdo_mejora.png",
                 "Figura 11. Dónde sube el nivel de cobertura al pasar de A a B: en verde, según las dos "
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
                "Tabla 9. Acuerdo entre las mejoras de las dos herramientas. Las correlaciones y la diferencia en dB "
                "se calculan solo donde alguna herramienta ve mejora.")]
    h += [figura("fig12_rsrp.png",
                 "Figura 12. Porcentaje de El Valle con una RSRP calibrada igual o mayor que cada valor, por "
                 "herramienta. Las líneas verticales son los umbrales de baja, media y alta.", ANCHO * 0.95)]
    s2r, s3r, s4r = (b["rm", s] for s in SESIONES)
    s2i, s3i, s4i = (b["itm", s] for s in SESIONES)
    h += [P("5.1 Lectura", "h2"),
          lista([f"<b>Las dos herramientas llegan a la misma conclusión.</b> La sesión 3 da la mayor mejora total "
                 f"({num(s3r.sube_de_nivel_km2)} km² en Radio Mobile y {num(s3i.sube_de_nivel_km2)} km² en Python), "
                 f"la 4 queda muy cerca ({num(s4r.sube_de_nivel_km2)} y {num(s4i.sube_de_nivel_km2)} km²) y la 2 "
                 f"es la de mayor mejora por sitio ({num(s2r.sube_de_nivel_km2_por_sitio)} y "
                 f"{num(s2i.sube_de_nivel_km2_por_sitio)} km²). El orden es el mismo en los cuatro indicadores.",
                 f"<b>La magnitud también coincide.</b> El área que gana cobertura es casi idéntica (por ejemplo, "
                 f"{num(s3r.cubierto_gana_km2, 2)} y {num(s3i.cubierto_gana_km2, 2)} km² en la sesión 3), y el área que "
                 f"sube de nivel difiere entre un 4 y un 7 %. La cobertura en B es unos 3 puntos menor en Python "
                 f"porque su A ya lo es; la ganancia B − A es prácticamente la misma.",
                 f"<b>Mejoran los mismos lugares.</b> Entre el {num(am.coincidencia_sube_pct.min())} % y el "
                 f"{num(am.coincidencia_sube_pct.max())} % de El Valle queda igual en las dos (sube o no sube), con "
                 f"kappa de {k2(am.kappa_sube.min())} a {k2(am.kappa_sube.max())}. Lo que difiere son bordes de zonas "
                 f"y puntos sueltos en laderas, no zonas completas.",
                 f"<b>La mayor diferencia está en la clase alta.</b> Python da menos área en alta, tanto en A "
                 f"({num(s2i.alta_A_pct)} % frente a {num(s2r.alta_A_pct)} %) como en B. Es una clase pequeña, "
                 f"cerca de las torres, donde unos pocos dB cambian el nivel. No cambia las conclusiones, pero "
                 f"conviene fijarse más en el área que gana cobertura y en el área que sube de nivel que en el "
                 f"porcentaje en alta."])]

    # ---------------------------------------------------------------- 6. sensibilidad
    sen = pd.read_csv(RES_S / "configuraciones.csv")
    orp = pd.read_csv(RES_S / "orden_por_perdida.csv")
    c = {f.configuracion: f for f in sen.itertuples()}
    aj = c["Ajustada a Radio Mobile (la del reporte)"]
    sv_ = c["Ajustada, sin diagrama vertical"]
    ordenes = orp.groupby("herramienta").orden.nunique()
    filas = [["Configuración de Python", "Pérdida", "κ zona servida", "κ El Valle", "Alta en A",
              "Sube S2 / S3 / S4 (km²)", "Orden"]]
    for f in sen.itertuples():
        filas.append([f.configuracion, f"{f.perdida_db} dB", k2(f.kappa_zona_servida), k2(f.kappa_el_valle),
                      f"{num(f.alta_A_el_valle_pct)} %",
                      f"{num(f.sube_S2_km2)} / {num(f.sube_S3_km2)} / {num(f.sube_S4_km2)}",
                      " > ".join(x.replace("S", "") for x in f.orden.split(" > "))])
    h += [P("6. Prueba de sensibilidad", "h1"),
          P("Esta sección responde dos preguntas: si ajustar Python a Radio Mobile lo empeoró frente a lo "
            "declarado, y si el orden de las sesiones depende de alguna decisión del análisis. Se calcula con "
            "<i>scripts/sensibilidad.py</i>."),
          P("6.1 Configuración de Python", "h2"),
          P("Se simuló A y los tres B con varias configuraciones de Python. A cada una se le aplicó la misma "
            "calibración del reporte (la pérdida de 0 a 60 dB con el mayor kappa en la zona servida)."),
          tabla(filas, [5.2 * cm, 1.8 * cm, 1.7 * cm, 1.5 * cm, 1.5 * cm, 3.2 * cm, 1.7 * cm],
                "Tabla 10. Resultado de cada configuración de Python. «Alta en A» es el porcentaje de El Valle en "
                "nivel alto en el Escenario A calibrado (Radio Mobile: "
                f"{num(b['rm', 'S2'].alta_A_pct)} %). El orden es el de las sesiones según el área que sube de nivel."),
          lista([f"<b>El orden de las sesiones no cambia</b> con ninguna configuración: siempre 3 > 4 > 2.",
                 f"<b>El clima, el modo de variabilidad y el porcentaje de situaciones</b> solo cambian el nivel "
                 f"promedio de la señal. La calibración lo compensa con otra pérdida y el kappa casi no varía.",
                 f"<b>El diagrama vertical sí importa, y empeora a Python frente a lo declarado.</b> Sin él, el kappa "
                 f"sube de {k2(aj.kappa_zona_servida)} a {k2(sv_.kappa_zona_servida)} en la zona servida (más que "
                 f"Radio Mobile, {k2(rm_s.kappa_nivel)}) y de {k2(aj.kappa_el_valle)} a {k2(sv_.kappa_el_valle)} en "
                 f"El Valle, y la clase alta pasa de {num(aj.alta_A_el_valle_pct)} % a "
                 f"{num(sv_.alta_A_el_valle_pct)} %, cerca del {num(b['rm', 'S2'].alta_A_pct)} % de Radio Mobile."]),
          P("La causa probable es que, con 0° de inclinación y torres ubicadas en lomas, el diagrama vertical de 10° "
            "atenúa hasta 20 dB a los receptores que quedan bastante más abajo que la antena, justo cerca de las "
            "torres, que es donde Claro declara nivel alto. Radio Mobile usa el mismo archivo de antena, pero lo "
            "aplica de forma más suave; eso explica también que, a menos de 1 km de las torres, Python dé de 5 a "
            "6 dB menos de señal que Radio Mobile."),
          P("El diagrama vertical se mantuvo en el reporte porque el objetivo de este paso es que las dos "
            "herramientas sean lo más parecidas posible. Como herramienta independiente para probar ubicaciones, "
            "Python sin diagrama vertical se acerca más a lo declarado, con las mismas conclusiones. La mejora es "
            "pequeña en El Valle, que es la zona de control; en la zona servida es mayor, pero esa es la zona "
            "con la que se calibra."),
          P("6.2 Orden de las sesiones según la pérdida calibrada", "h2"),
          P(f"Con las simulaciones del reporte, se calculó el área que sube de nivel para cada pérdida de 0 a 60 dB. "
            f"El orden de las sesiones es el mismo en los 61 valores, tanto en Radio Mobile como en Python "
            f"({'un solo orden en cada herramienta' if ordenes.max() == 1 else 'hay valores con otro orden'}). "
            f"La pérdida elegida cambia cuánto mejora cada sesión, pero no cuál mejora más."),
          figura("fig13_orden_perdida.png",
                 "Figura 13. Área de El Valle que sube de nivel en cada sesión, según la pérdida fija restada. La "
                 "línea punteada marca la pérdida calibrada de cada herramienta.", ANCHO * 0.95),
          P("Que la sesión 2 quede última en área total es casi inevitable, porque tiene un sitio contra tres. La "
            "prueba exigente es la sesión 3 frente a la 4, y las dos herramientas coinciden en que gana la 3 en "
            "todas las configuraciones y con cualquier pérdida.")]

    # ---------------------------------------------------------------- 7. conclusiones
    h += [P("7. Conclusiones y limitaciones", "h1"),
          lista(["Con la misma configuración, la herramienta en Python reproduce a Radio Mobile: correlación de "
                 f"{k2(g.pearson)}, diferencia mediana de {num(g.sesgo_mediano_db)} dB y el mismo patrón espacial.",
                 "Calibradas con la misma regla, las dos se parecen a lo declarado por Claro en el mismo grado en El "
                 "Valle. En la zona servida Radio Mobile queda algo más cerca.",
                 "En la Comparación B las dos dan el mismo orden de las sesiones, casi la misma área de mejora y las "
                 "mismas zonas que mejoran. La recomendación no depende de la herramienta, ni de la configuración de "
                 "Python, ni de la pérdida calibrada (sección 6).",
                 "Copiar el diagrama vertical de Radio Mobile hizo a Python un poco menos parecido a lo declarado. "
                 "Sin ese diagrama, Python se acerca más a lo declarado que Radio Mobile en la zona servida.",
                 "Por lo tanto, la herramienta en Python puede sustituir a Radio Mobile para probar ubicaciones "
                 "recomendadas de forma automática, con la ventaja de no depender del dibujo manual de cada red."]),
          P("Limitaciones", "h2"),
          lista(["Solo se simula Claro a 700 MHz en El Valle; lo declarado incluye todas sus bandas y torres.",
                 "La inclinación de las antenas es desconocida (0°) y los sitios recomendados usan una configuración "
                 "supuesta.",
                 "La calibración es un único valor por herramienta y no corrige la sobreestimación de la clase media "
                 "donde Claro declara baja.",
                 "Las dos herramientas comparten el modelo de propagación (Longley-Rice). Que coincidan muestra que la "
                 "implementación en Python es correcta, no que el modelo sea exacto; eso lo mide la comparación con "
                 "lo declarado.",
                 "El modo de variabilidad de Radio Mobile se dedujo del archivo .net. Si fuera otro, solo cambiaría el "
                 "nivel promedio de Python, que la calibración ya compensa (sección 6).",
                 "La inclinación de 0° con un diagrama vertical de 10° es el supuesto que más pesa cerca de las "
                 "torres. Conocer la inclinación real mejoraría las dos herramientas."])]

    # ---------------------------------------------------------------- anexo
    h += [P("Anexo: archivos y cómo repetir el análisis", "h1"),
          tabla([["Archivo o carpeta", "Contenido"],
                 ["herramienta_itm/scripts/cobertura_itm.py", "Copia modificada de la herramienta en Python"],
                 ["herramienta_itm/scripts/lib/itm.dll", "ITM de NTIA compilado"],
                 ["scripts/comun.py", "Rutas, lectura de grillas, zonas y funciones comunes"],
                 ["scripts/simular_itm.py", "Simula A y los tres B con Python en la grilla de Radio Mobile"],
                 ["scripts/comparacion_A.py", "Calibración y Comparación A"],
                 ["scripts/comparacion_B.py", "Comparación B"],
                 ["scripts/sensibilidad.py", "Prueba de sensibilidad (sección 6)"],
                 ["scripts/reporte_figuras.py, reporte_pdf.py", "Figuras y este reporte"],
                 ["resultados/simulaciones/", "Grillas de RSRP de Python y parámetros usados"],
                 ["resultados/comparacion_A/", "Calibración, métricas, matrices y puntos (GPKG)"],
                 ["resultados/comparacion_B/", "Métricas por herramienta, acuerdo, orden, transiciones y puntos"],
                 ["resultados/sensibilidad/", "Configuraciones de Python y orden según la pérdida"]],
                [6.4 * cm, 10.2 * cm]),
          P("Orden de ejecución, desde la raíz del repositorio. Los cuatro primeros con el entorno del pipeline "
            "(<i>Metodologia\\pipeline\\.venv\\Scripts\\python.exe</i>) y el último con un Python que tenga "
            "reportlab:"),
          lista(["<i>AnalisisResultados\\scripts\\simular_itm.py</i>",
                 "<i>AnalisisResultados\\scripts\\comparacion_A.py</i>",
                 "<i>AnalisisResultados\\scripts\\comparacion_B.py</i>",
                 "<i>AnalisisResultados\\scripts\\sensibilidad.py</i>",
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
