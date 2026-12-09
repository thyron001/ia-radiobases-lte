"""Estilos y piezas de los reportes en PDF de las tres operadoras (reportlab).

Los módulos reporte_<operadora>.py arman sus documentos con estas piezas.
"""
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, ListFlowable, ListItem, Paragraph,  # noqa: F401
                                SimpleDocTemplate, Spacer, Table, TableStyle)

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


def num(x, d=1):
    v = 0.0 if abs(x) < 0.5 * 10 ** -d else x
    return f"{v:.{d}f}".replace("-", "−").replace(".", ",")


def k2(x):
    return num(x, 2)


NOMBRE_METRICA = {"coincidencia_nivel_pct": "Coincidencia de nivel (%)", "kappa_nivel": "Kappa de nivel",
                  "kappa_ponderado": "Kappa ponderado", "coincidencia_cobertura_pct": "Coincidencia de cobertura (%)",
                  "spearman": "Spearman"}


def fmt_metrica(k, v):
    return num(v, 1) if k.endswith("_pct") else k2(v)
