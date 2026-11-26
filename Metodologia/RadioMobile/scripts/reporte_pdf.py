"""Reporte en PDF de las simulaciones en Radio Mobile (El Valle, Claro LTE 700 MHz).

Primero genera las figuras (reporte_figuras.py) y luego arma el PDF con reportlab. Las cifras
de las tablas se leen de los CSV que escriben comparar_A_declarada.py y comparar_B_A.py.

Salida: Metodologia/RadioMobile/Reporte_RadioMobile_El_Valle.pdf

Uso (desde la raíz del repositorio, con un Python que tenga geopandas, matplotlib y reportlab):
    python Metodologia\\RadioMobile\\scripts\\reporte_pdf.py
"""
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
from reportlab.platypus import (CondPageBreak, PageBreak, Image, KeepTogether, ListFlowable, ListItem, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reporte_figuras  # noqa: E402
from comparar_A_declarada import RADIOMOBILE  # noqa: E402

SALIDA = RADIOMOBILE / "Reporte_RadioMobile_El_Valle.pdf"
FIG = reporte_figuras.FIG
FECHA = "14 de noviembre de 2026"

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
    if e == "h1":  # un título de sección no empieza en el último tercio de la página
        return KeepTogether([CondPageBreak(7 * cm), Paragraph(t, E[e])])
    return Paragraph(t, E[e])


def lista(items):
    return ListFlowable([ListItem(P(t), leftIndent=12, value="•") for t in items], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontName="DV", bulletFontSize=8)


def figura(nombre, pie, ancho=ANCHO):
    from PIL import Image as PILImage
    w, h = PILImage.open(FIG / nombre).size
    return KeepTogether([Image(str(FIG / nombre), width=ancho, height=ancho * h / w), P(pie, "pie")])


def tabla(filas, anchos, pie=None, alinear_der=()):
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
    c.drawString(2.1 * cm, 1.2 * cm, "Simulación de cobertura LTE en El Valle con Radio Mobile")
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.setStrokeColor(LINEA)
    c.line(2.1 * cm, 1.5 * cm, A4[0] - 2.1 * cm, 1.5 * cm)
    c.restoreState()


def k2(x):
    return f"{0.0 if abs(x) < 0.005 else x:.2f}".replace("-", "−")


def f1(x):
    return f"{x:.1f}".replace("-", "−")


# ---------------------------------------------------------------- contenido
def contenido():
    ua = pd.read_csv(RADIOMOBILE / "escenario_A_actual" / "unidades_A.csv")
    res = pd.read_csv(RADIOMOBILE / "escenario_A_actual" / "validacion" / "resumen.csv")
    niv = pd.read_csv(RADIOMOBILE / "escenario_A_actual" / "validacion" / "niveles_por_zona.csv")
    des = pd.read_csv(RADIOMOBILE / "escenario_A_actual" / "validacion" / "desplazamiento.csv")
    perdida = int(pd.read_csv(RADIOMOBILE / "escenario_A_actual" / "calibracion.csv").perdida_extra_db.iloc[0])
    cmp_ = pd.read_csv(RADIOMOBILE / "comparacion_B_vs_A.csv")
    r = {(f.etapa, f.zona): f for f in res.itertuples()}
    sv0, sv1 = r[("sin_calibrar", "zona_servida")], r[("calibrado", "zona_servida")]
    ev0, ev1 = r[("sin_calibrar", "el_valle")], r[("calibrado", "el_valle")]
    b = {f.sesion: f for f in cmp_.itertuples()}
    s2, s3, s4 = (b[k] for k in reporte_figuras.SESIONES)
    kmax_valle = des[des.zona == "el_valle"].sort_values("kappa_nivel").iloc[-1]

    h = []
    # Portada / resumen
    h += [P("Simulación de cobertura LTE en El Valle con Radio Mobile", "titulo"),
          P("Claro, banda de 700 MHz: escenario actual y escenarios con los sitios recomendados "
            "por las sesiones 2, 3 y 4", "subtitulo"),
          P(f"Reporte de proceso y resultados · {FECHA}", "subtitulo"), Spacer(1, 8)]
    h += [caja([
        "<b>Resumen</b>",
        f"Se simuló en Radio Mobile la cobertura LTE de Claro a 700 MHz en la parroquia El Valle (Cuenca). "
        f"El <b>Escenario A</b> tiene las dos torres actuales de Claro con 700 MHz (S1394 y S2680, seis "
        f"sectores). Cada <b>Escenario B</b> suma los sitios que la simulación S16 de una sesión recomienda "
        f"dentro de El Valle.",
        f"Frente a la cobertura declarada por Claro, el Escenario A reproduce bien <i>dónde</i> hay más y "
        f"menos señal (Spearman {sv0.spearman:.2f}), pero da unos 35 dB más de señal. Con una pérdida fija "
        f"de <b>{perdida} dB</b>, la coincidencia de nivel en la zona servida pasa de {f1(sv0.coincidencia_nivel_pct)} % "
        f"a <b>{f1(sv1.coincidencia_nivel_pct)} %</b> (kappa {k2(sv1.kappa_nivel)}).",
        f"Con esa calibración, la parte de El Valle con cobertura (≥ −140 dBm) pasa de "
        f"<b>{f1(s3.cubierto_A_pct)} %</b> en A a <b>{f1(s2.cubierto_B_pct)} %</b> con el sitio de la sesión 2, "
        f"<b>{f1(s3.cubierto_B_pct)} %</b> con los tres de la sesión 3 y <b>{f1(s4.cubierto_B_pct)} %</b> con los "
        f"tres de la sesión 4. La sesión 3 da la mayor mejora total ({f1(s3.sube_de_nivel_km2)} km² suben de nivel); "
        f"la sesión 2, la mayor por sitio ({f1(s2.sube_de_nivel_km2_por_sitio)} km²).",
    ])]

    # 1. Objetivo
    h += [P("1. Objetivo y escenarios", "h1"),
          P("El objetivo es estimar cuánto cambia la cobertura LTE en El Valle si se instalan los sitios "
            "recomendados por el modelo de la tesis. Se usa Radio Mobile, que calcula la pérdida de propagación "
            "con el modelo Longley-Rice sobre el relieve. Se trabaja solo con Claro, porque es la única operadora "
            "cuyo catastro trae el azimut de cada sector, y con la banda de 700 MHz, que es la de mayor alcance."),
          lista(["<b>Escenario A – actual:</b> las radiobases de Claro dentro de El Valle con LTE 700 MHz. "
                 "Se valida contra la cobertura que declara Claro.",
                 "<b>Escenario B – actual + recomendados:</b> A más los sitios recomendados dentro de El Valle por "
                 "la simulación S16 de cada sesión. Hay un B por sesión (2, 3 y 4) y cada uno se compara con A."])]

    # 2. Datos
    h += [PageBreak(), P("2. Zona de estudio y datos", "h1"),
          figura("fig1_zona.png",
                 "Figura 1. Parroquia El Valle sobre el relieve (Copernicus GLO-30). Triángulos: torres de Claro "
                 "con 700 MHz. Estrellas: sitios recomendados por sesión (24973 está en las sesiones 3 y 4). La "
                 "línea discontinua es la zona servida por S1394 y S2680 (sección 4).", ANCHO * 0.82)]
    filas = [["Sector", "Sitio", "Azimut", "Ganancia", "Altura antena", "Potencia", "Cota"]]
    for f in ua.itertuples():
        filas.append([f.unidad, f.sitio, f"{f.azimut_deg:.0f}°", f"{f.ganancia_dbi:g} dBi",
                      f"{f.altura_antena_m:g} m", f"{f.potencia_dbm:g} dBm", f"{f.cota_m:.0f} m"])
    h += [P("2.1 Escenario A: datos de Claro", "h2"),
          P("Del formulario RFE-1A de CONECEL (junio de 2026) se tomaron las celdas LTE de 700 MHz de los sitios "
            "de Claro ubicados en El Valle. S3825 (ELVALLE) está en la parroquia pero no tiene 700 MHz (solo 850, "
            "AWS y 1900 MHz), así que no entra en la red. Cada sector es una unidad de Radio Mobile."),
          tabla(filas, [2.4 * cm, 1.5 * cm, 1.6 * cm, 2.0 * cm, 2.4 * cm, 2.0 * cm, 1.8 * cm],
                "Tabla 1. Sectores del Escenario A (cota del modelo de elevación en el sitio).")]
    h += [P("2.2 Sitios recomendados (Escenarios B)", "h2"),
          P("Son los sitios que la simulación S16 de cada sesión recomienda dentro de El Valle. Como no tienen "
            "operadora ni diseño, se les dio la configuración típica de Claro en El Valle a 700 MHz: tres sectores "
            "a 0°, 120° y 240°, panel de 16 dBi a 25 m y 43 dBm por sector."),
          tabla([["Sesión", "Sitios en El Valle (celda, rango)", "Sectores en la red B"],
                 ["2 – modelo final S16", "24987 (7)", "6 + 3 = 9"],
                 ["3 – fuera de bloque", "19900 (7), 24973 (9), 22463 (14)", "6 + 9 = 15"],
                 ["4 – sin distancias", "24973 (3), 23237 (10), 16869 (11)", "6 + 9 = 15"]],
                [3.8 * cm, 7.0 * cm, 3.6 * cm], "Tabla 2. Sitios recomendados por sesión.")]
    h += [P("2.3 Parámetros de la red", "h2"),
          tabla([["Parámetro", "Valor", "Motivo"],
                 ["Frecuencia", "758–803 MHz", "Banda 28 (APT 700)"],
                 ["Clima (modo estadístico)", "Continental templado", "Sierra andina"],
                 ["Potencia del transmisor", "15,2 dBm (0,033 W) por sector",
                  "43 dBm repartidos en 600 subportadoras (10 MHz): 43 − 10·log<sub>10</sub>(600). Así la "
                  "señal calculada es RSRP"],
                 ["Antena", "sector65.ant", "Modelo 3GPP TR 36.814: 65° horizontal, 10° vertical, 25 dB delante-atrás"],
                 ["Inclinación (tilt)", "0°", "El catastro no la trae"],
                 ["Pérdida de línea", "0,5 dB", "Radio remota junto a la antena"],
                 ["Receptor", "1,5 m, 0 dBi, umbral −140 dBm", "Teléfono a la altura de una persona"],
                 ["Niveles", "−100 / −120 / −140 dBm", "Alta / media / baja, como los mapas declarados"]],
                [3.6 * cm, 4.6 * cm, 8.4 * cm], "Tabla 3. Parámetros de las redes en Radio Mobile.")]

    # 3. Proceso
    h += [P("3. Proceso", "h1"),
          P("Todo lo que se puede automatizar se hizo con scripts de Python (carpeta <i>scripts/</i>). En Radio "
            "Mobile solo se crea el mapa, se abre cada red y se dibuja la cobertura."),
          lista([
              "<b>Relieve.</b> <i>generar_dem_hgt.py</i> lee las cuatro teselas de Copernicus GLO-30 (las mismas del "
              "modelo de elevación de la tesis) y las escribe en el formato SRTM de 1\" que lee Radio Mobile (.hgt). "
              "En las torres coincide con el modelo de la tesis con 1 a 6 m de diferencia.",
              "<b>Antena.</b> <i>generar_antena_sectorial.py</i> escribe el patrón sectorial <i>sector65.ant</i>.",
              "<b>Unidades.</b> <i>definir_escenarios.py</i> arma la tabla de sectores de A y de cada B.",
              "<b>Redes.</b> <i>generar_redes_rm.py</i> escribe los archivos .net de Radio Mobile. El formato "
              "binario se descifró comparando redes guardadas por el propio programa. Cada red incluye una unidad "
              "<i>Movil</i> con el sistema del teléfono, que es la que usa la cobertura combinada.",
              "<b>Radio Mobile.</b> Mapa de 500 × 500 píxeles y 15 km de lado centrado en El Valle (30 m por píxel). "
              "Para cada red: <i>Cobertura de radio → Cartesiana combinada</i>, con todos los sectores como "
              "unidades fijas, <i>Movil</i> como unidad móvil, señal en dBm desde −140 y tamaño del dibujo 5. Se "
              "graba la grilla de datos (TXT): 100 × 100 puntos, uno cada 150 m, con la señal de cada punto.",
              "<b>Validación y calibración.</b> <i>comparar_A_declarada.py</i> compara A con la cobertura "
              "declarada y ajusta la pérdida fija (sección 4).",
              "<b>Comparación.</b> <i>comparar_B_A.py</i> compara cada B con A dentro de El Valle (sección 5).",
          ])]

    # 4. Validación
    n = {(f.zona, f.fuente): f for f in niv.itertuples()}
    d0, c0, c1 = (n[("zona_servida", k)] for k in ("declarado", "simulado_sin_calibrar", "simulado_calibrado"))
    h += [P("4. Validación del Escenario A", "h1"),
          P("Cada punto de la grilla se clasifica en alta, media, baja o sin cobertura según la simulación y según "
            "la capa declarada por Claro (junio de 2026). Se compara en dos zonas:"),
          lista([f"<b>Zona servida</b> ({f1(sv0.area_km2)} km²): el área donde S1394 o S2680 es la torre de Claro "
                 f"más cercana, entre los 108 sitios LTE de Claro. Es la comparación justa: lo declarado incluye "
                 f"todas las torres y bandas de Claro, y la simulación solo las dos torres de 700 MHz.",
                 f"<b>El Valle</b> ({f1(ev0.area_km2)} km²): la parroquia completa, que se usa como control."]),
          figura("fig2_validacion.png",
                 "Figura 2. Cobertura declarada por Claro (izquierda) y simulada en Radio Mobile para el Escenario A, "
                 f"sin calibrar (centro) y con la pérdida fija de {perdida} dB (derecha).")]
    h += [P("4.1 Resultado sin calibrar", "h2"),
          P(f"El <b>patrón espacial coincide</b>: la RSRP simulada baja de forma ordenada de un nivel declarado al "
            f"siguiente, con una mediana de {f1(sv0.rsrp_mediana_en_alta_dbm)} dBm donde Claro declara alta, "
            f"{f1(sv0.rsrp_mediana_en_media_dbm)} en media, {f1(sv0.rsrp_mediana_en_baja_dbm)} en baja y "
            f"{f1(sv0.rsrp_mediana_en_sin_dbm)} donde no declara cobertura (Spearman {sv0.spearman:.2f}). "
            f"Pero el <b>nivel absoluto no coincide</b>: en la zona servida el {f1(c0.alta)} % sale en alta, contra "
            f"el {f1(d0.alta)} % declarado, y solo el {f1(sv0.coincidencia_nivel_pct)} % de los puntos cae en el "
            f"mismo nivel (kappa {k2(sv0.kappa_nivel)}). Longley-Rice no incluye la pérdida por edificios ni "
            f"vegetación, la inclinación está en 0° y los mapas declarados suelen ser conservadores.")]
    h += [P("4.2 Calibración con una pérdida fija", "h2"),
          P(f"Se resta a toda la RSRP simulada una misma pérdida, probando de 0 a 50 dB, y se elige la que da el "
            f"mayor kappa de nivel en la zona servida: <b>{perdida} dB</b>. Con ella los cuatro niveles se "
            f"mantienen; solo cambia el punto de corte. Por ejemplo, un punto con −72 dBm simulados queda en "
            f"−105 dBm, es decir, pasa de alta a media. La misma pérdida se aplica después a A y a los tres B."),
          figura("fig3_calibracion.png",
                 f"Figura 3. Kappa de nivel según la pérdida fija restada. En la zona servida el máximo está en "
                 f"{perdida} dB. En El Valle, que no se usó para el ajuste, la curva es más plana y su máximo "
                 f"({kmax_valle.kappa_nivel:.2f}) está en {kmax_valle.perdida_extra_db:.0f} dB.", ANCHO * 0.8)]
    h += [tabla([["Zona", "Etapa", "Alta", "Media", "Baja", "Sin", "Mismo nivel", "Kappa"],
                 ["Zona servida", "Declarado", f1(d0.alta), f1(d0.media), f1(d0.baja), f1(d0.sin), "—", "—"],
                 ["", "Simulado sin calibrar", f1(c0.alta), f1(c0.media), f1(c0.baja), f1(c0.sin),
                  f1(sv0.coincidencia_nivel_pct), k2(sv0.kappa_nivel)],
                 ["", f"Simulado calibrado ({perdida} dB)", f1(c1.alta), f1(c1.media), f1(c1.baja), f1(c1.sin),
                  f1(sv1.coincidencia_nivel_pct), k2(sv1.kappa_nivel)]]
                + [[z if i == 0 else "", e, f1(x.alta), f1(x.media), f1(x.baja), f1(x.sin), m, k]
                   for z, filas_z in [("El Valle", [
                       ("Declarado", n[("el_valle", "declarado")], "—", "—"),
                       ("Simulado sin calibrar", n[("el_valle", "simulado_sin_calibrar")],
                        f1(ev0.coincidencia_nivel_pct), k2(ev0.kappa_nivel)),
                       (f"Simulado calibrado ({perdida} dB)", n[("el_valle", "simulado_calibrado")],
                        f1(ev1.coincidencia_nivel_pct), k2(ev1.kappa_nivel))])]
                   for i, (e, x, m, k) in enumerate(filas_z)],
                [2.3 * cm, 4.2 * cm, 1.3 * cm, 1.3 * cm, 1.3 * cm, 1.3 * cm, 2.2 * cm, 1.4 * cm],
                "Tabla 4. Porcentaje del área en cada nivel, porcentaje de puntos con el mismo nivel que lo "
                "declarado, y kappa de Cohen.")]
    h += [P(f"Con la calibración, la coincidencia sube a {f1(sv1.coincidencia_nivel_pct)} % en la zona servida y a "
            f"{f1(ev1.coincidencia_nivel_pct)} % en El Valle. Las clases alta y media quedan bien ubicadas. Lo que "
            f"una pérdida fija no corrige es que la simulación da media en parte de lo que Claro declara baja "
            f"(cerca de un 19 % de la zona servida): bajar más la señal mejoraría ese grupo pero empeoraría la "
            f"clase alta. Es la principal limitación de la validación.")]

    # 5. Escenarios B
    h += [P("5. Escenarios B frente al Escenario A", "h1"),
          P(f"Cada B se dibujó en Radio Mobile con la misma configuración que A. A las dos grillas se les resta la "
            f"misma pérdida de {perdida} dB y se comparan punto a punto dentro de El Valle. Al sumar sitios, la "
            f"señal en cada punto solo puede subir o quedar igual; en ningún punto B queda por debajo de A."),
          figura("fig6_niveles.png",
                 "Figura 4. Reparto del área de El Valle por nivel en cada escenario (porcentaje).", ANCHO * 0.9)]
    filas = [["Indicador (El Valle)", "A actual", "B sesión 2", "B sesión 3", "B sesión 4"],
             ["Sitios nuevos", "—", "24987", "19900, 24973, 22463", "24973, 23237, 16869"],
             ["Con cobertura (≥ −140 dBm)", f"{f1(s2.cubierto_A_pct)} %"] + [f"{f1(x.cubierto_B_pct)} %" for x in (s2, s3, s4)],
             ["Media o mejor (≥ −120 dBm)", f"{f1(s2.media_o_mejor_A_pct)} %"] + [f"{f1(x.media_o_mejor_B_pct)} %" for x in (s2, s3, s4)],
             ["Alta (≥ −100 dBm)", f"{f1(s2.alta_A_pct)} %"] + [f"{f1(x.alta_B_pct)} %" for x in (s2, s3, s4)],
             ["Área que gana cobertura", "—"] + [f"{f1(x.cubierto_gana_km2)} km²" for x in (s2, s3, s4)],
             ["Área que sube de nivel", "—"] + [f"{f1(x.sube_de_nivel_km2)} km²" for x in (s2, s3, s4)],
             ["Área que sube, por sitio nuevo", "—"] + [f"{f1(x.sube_de_nivel_km2_por_sitio)} km²" for x in (s2, s3, s4)],
             ["RSRP mediana", f"{f1(s2.rsrp_mediana_A_dbm)} dBm"] + [f"{f1(x.rsrp_mediana_B_dbm)} dBm" for x in (s2, s3, s4)]]
    h += [tabla(filas, [4.6 * cm, 2.3 * cm, 2.3 * cm, 3.7 * cm, 3.7 * cm],
                f"Tabla 5. Comparación de cada Escenario B con A en El Valle ({f1(ev0.area_km2)} km²), con la "
                f"pérdida calibrada de {perdida} dB.")]
    h += [figura("fig4_escenarios.png",
                 "Figura 5. Cobertura calibrada del Escenario A y de los tres Escenarios B. El título de cada mapa da "
                 "el porcentaje de El Valle con cobertura (≥ −140 dBm).", ANCHO * 0.92),
          figura("fig5_mejora.png",
                 "Figura 6. Dónde mejora la cobertura: puntos que suben uno, dos o tres niveles al pasar de A a cada "
                 "B. Los tonos más oscuros son las zonas que pasan de no tener cobertura a tener señal media o alta."),
          figura("fig7_rsrp.png",
                 "Figura 7. Porcentaje de El Valle con una RSRP calibrada igual o mayor que cada valor. Las líneas "
                 "verticales son los umbrales de baja (−140), media (−120) y alta (−100). Cuanto más arriba y a la "
                 "derecha está la curva, mejor la cobertura.", ANCHO * 0.82),
          figura("fig8_ganancia.png",
                 "Figura 8. Área de El Valle que sube de nivel: total (izquierda) y dividida entre el número de "
                 "sitios nuevos (derecha).", ANCHO * 0.85)]
    h += [P("5.1 Lectura de los resultados", "h2"),
          lista([
              f"<b>La sesión 3 da la mayor mejora total.</b> La parte de El Valle con cobertura pasa de "
              f"{f1(s3.cubierto_A_pct)} % a {f1(s3.cubierto_B_pct)} % y la de media o mejor, de "
              f"{f1(s3.media_o_mejor_A_pct)} % a {f1(s3.media_o_mejor_B_pct)} %. La RSRP mediana sube de "
              f"{f1(s3.rsrp_mediana_A_dbm)} a {f1(s3.rsrp_mediana_B_dbm)} dBm.",
              f"<b>La sesión 4 queda muy cerca de la 3</b> (1 a 3 puntos menos en cada indicador). Las dos comparten "
              f"el sitio 24973 en el sur; difieren en que la 3 refuerza el oeste (19900 y 22463) y la 4 el centro-sur "
              f"y el noreste (23237 y 16869).",
              f"<b>La sesión 2 es la más eficiente por sitio.</b> Con un solo sitio (24987, a unos 200 m de 24973), "
              f"{f1(s2.sube_de_nivel_km2)} km² suben de nivel, contra {f1(s3.sube_de_nivel_km2_por_sitio)} y "
              f"{f1(s4.sube_de_nivel_km2_por_sitio)} km² por sitio en las sesiones 3 y 4. El primer sitio cubre la "
              f"zona con menos señal (el sur) y los siguientes se superponen más.",
              "<b>La ganancia está en las zonas que hoy no tienen señal.</b> La mayor parte del área que mejora pasa "
              "de sin cobertura a media o baja, en el sur y el suroeste de la parroquia (Figura 6). La zona central, "
              "ya servida por S1394 y S2680, casi no cambia.",
          ])]

    # 6. Conclusiones
    h += [P("6. Conclusiones y limitaciones", "h1"),
          lista([
              "Radio Mobile reproduce el patrón espacial de la cobertura declarada de Claro, pero necesita una "
              f"pérdida fija de unos {perdida} dB para acercarse a sus niveles absolutos.",
              "Los sitios recomendados por las tres sesiones mejoran sobre todo el sur y el suroeste de El Valle, "
              "que hoy casi no reciben señal de las dos torres actuales.",
              "Con tres sitios, las sesiones 3 y 4 llevan la cobertura de El Valle a cerca del 85 %. Con uno solo, "
              "la sesión 2 llega al 78 % y es la que más rinde por sitio.",
          ]),
          P("Limitaciones", "h2"),
          lista([
              "Solo se simula Claro a 700 MHz. La cobertura declarada incluye todas sus bandas y torres; por eso la "
              "validación se hace en la zona servida.",
              "La inclinación de las antenas es desconocida y se dejó en 0°. Los sitios recomendados usan una "
              "configuración supuesta (tres sectores a 0/120/240°, 16 dBi, 25 m).",
              "La calibración es un único valor y no corrige la sobreestimación de media donde Claro declara baja. "
              "Además, el mejor valor para El Valle completo sería otro, lo que indica que la pérdida real varía "
              "en el territorio.",
              "La grilla es de 150 m (tamaño del dibujo 5). En la sesión 3 Radio Mobile no escribió el punto que "
              "cae sobre el sitio 22463; ese punto se dejó fuera de la comparación.",
          ])]

    # Anexo
    h += [P("Anexo: archivos", "h1"),
          tabla([["Archivo", "Contenido"],
                 ["escenario_A_actual/ElValle_A.net", "Red de Radio Mobile del Escenario A"],
                 ["escenario_A_actual/cobertura_A.txt", "Grilla de señal exportada por Radio Mobile"],
                 ["escenario_A_actual/calibracion.csv", f"Pérdida fija calibrada ({perdida} dB)"],
                 ["escenario_A_actual/validacion/", "Resultados de la validación (resumen, niveles, matrices)"],
                 ["RM_sesionN_*/escenario_B/", "Red, grilla y comparación de cada Escenario B"],
                 ["comparacion_B_vs_A.csv", "Resumen de las tres comparaciones"],
                 ["reporte/figuras/", "Figuras de este reporte"],
                 ["scripts/reporte_pdf.py", "Genera las figuras y este PDF"]],
                [6.6 * cm, 10.0 * cm])]
    return h


def main():
    reporte_figuras.main()
    doc = SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm,
                            topMargin=2.0 * cm, bottomMargin=2.0 * cm,
                            title="Simulación de cobertura LTE en El Valle con Radio Mobile",
                            author="Freddy López", subject="Claro LTE 700 MHz: escenarios A y B")
    doc.build(contenido(), onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"PDF: {SALIDA.relative_to(RADIOMOBILE)}")


if __name__ == "__main__":
    main()
