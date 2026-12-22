"""Reporte en PDF del análisis de CNT a 700 MHz en El Valle. Primero genera las figuras; las cifras salen de resultados/.

Las frases que afirman un resultado sin mostrar su cifra llevan un assert: si los datos cambian y dejan de ser ciertas, el
reporte no se genera.

Salida: Analisis de Resultados/Operadoras/CNT/Reporte_Analisis_CNT.pdf

Uso (con un Python que tenga geopandas, matplotlib, openpyxl y reportlab):
    python "Analisis de Resultados\\Operadoras\\CNT\\scripts\\reporte_cnt.py"
"""
import pandas as pd
from PIL import Image as PILImage

import extraer_rfe
import figuras_cnt
from comun_cnt import (ALTERNATIVAS, BARRIDO, CNT, FIJO, METRICAS, PRINCIPAL, REC_ALTURA_M, REC_GANANCIA_DBI, REC_POTENCIA_DBM,
                       RES_A, RES_B, RES_C, RES_E, RES_F, RES_RED, RES_Z, RFE, SESIONES, unidades)
from reporte_comun import (A4, ANCHO, E, LINEA, NOMBRE_METRICA, TINTA2, CondPageBreak, Image, KeepTogether, P,  # noqa: E402
                           Paragraph, SimpleDocTemplate, Spacer, caja, cm, fmt_metrica, k2, lista, num, tabla)

SALIDA = CNT / "Reporte_Analisis_CNT.pdf"
CLARO = CNT.parent / "Claro" / "resultados"                     # resultados de Claro, solo para comparar
TITULO = "Cobertura LTE de CNT a 700 MHz en El Valle"
FECHA = "7 de diciembre de 2026"
MES = {"2020-02": "febrero de 2020", "2020-12": "diciembre de 2020", "2023-05": "mayo de 2023", "2026-06": "junio de 2026"}
NIVEL = {"alta": "Alta", "media": "Media", "baja": "Baja", "sin": "Sin cobertura"}


def figura(nombre, pie, ancho=ANCHO):
    r = figuras_cnt.FIG / nombre
    w, h = PILImage.open(r).size
    return KeepTogether([Image(str(r), width=ancho, height=ancho * h / w), P(pie, "pie")])


def h1(texto):
    k = KeepTogether([CondPageBreak(4 * cm), Paragraph(texto, E["h1"])])
    k.keepWithNext = 1
    return k


def pie_pagina(c, doc):
    c.saveState()
    c.setFont("DV", 7.5)
    c.setFillColor(TINTA2)
    c.drawString(2.1 * cm, 1.2 * cm, f"{TITULO}: lo declarado, Python y los sitios recomendados")
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.setStrokeColor(LINEA)
    c.line(2.1 * cm, 1.5 * cm, A4[0] - 2.1 * cm, 1.5 * cm)
    c.restoreState()


def miles(n):
    """«16 872» con espacio duro; con cuatro cifras no se separa («5562»)."""
    return f"{int(n):,}".replace(",", " " if n >= 10_000 else "")


def o(x):
    """«4 > 3 > 2 > 5» con espacios duros, para que no se parta entre líneas."""
    return x.replace("S", "").replace(" ", " ")


def ic(t, k, *clave):
    """«0,53 [0,44; 0,61]» de una tabla con valor, ic_inf e ic_sup."""
    f = t.loc[(*clave, k)]
    return f"{fmt_metrica(k, f.valor)} [{fmt_metrica(k, f.ic_inf)}; {fmt_metrica(k, f.ic_sup)}]"


def tramo(op, ref, perdida):
    """Pérdidas seguidas, alrededor de la calibrada, que dan el orden de referencia."""
    ok = set(op[op.orden == ref].perdida_db)
    a = b = int(perdida)
    while a - 1 in ok:
        a -= 1
    while b + 1 in ok:
        b += 1
    return a, b


def contenido():
    # ---- datos
    az = pd.read_csv(RES_RED / "azimuts_declarados.csv")
    rfe = pd.read_csv(RFE)
    formularios = {extraer_rfe.mes(a) for a in extraer_rfe.CARPETA.glob("*.xlsx")}
    ua = unidades("A")
    decl = {s: "/".join(f"{a:.0f}" for a in sorted(x.azimut_deg)) for s, x in ua.groupby("sitio")}
    conf = pd.read_csv(RES_F / "configuraciones.csv")
    el = conf[conf.elegida].iloc[0]
    ch = pd.read_csv(RES_Z / "comprobacion.csv").set_index("sitio")
    b1, c1 = ch.loc[BARRIDO], ch.loc[FIJO]
    lob = pd.read_csv(RES_Z / "lobulos.csv").set_index("sitio")
    lr = pd.read_csv(RES_Z / "lobulos_resumen.csv").set_index("vecino_a_mas_de_m")
    l1, l2 = lob.loc[BARRIDO], lob.loc[FIJO]
    inter = pd.read_csv(RES_A / "intervalos.csv").query("bloque_m == 1000").set_index(["mapa", "metrica"])
    difs = pd.read_csv(RES_A / "diferencias.csv").query("bloque_m == 1000")
    ver = pd.read_csv(RES_A / "veredicto.csv")
    niv = pd.read_csv(RES_A / "niveles.csv").set_index("fuente")
    mat = pd.read_csv(RES_A / f"matriz_{PRINCIPAL}.csv", index_col=0)
    serv = pd.read_csv(RES_A / "mejor_servidor.csv").groupby("sitio").pct_el_valle.sum()
    rb = pd.read_csv(RES_B / "resumen.csv").set_index(["mapa", "sesion"])
    rk = pd.read_csv(RES_B / "ranking.csv").set_index(["metrica", "mapa"]).orden
    ac = pd.read_csv(RES_B / "acuerdo_mejora.csv")
    es = pd.read_csv(RES_E / "resumen.csv")
    eg = es.set_index("grupo")
    eq, todas, er, era = (eg.loc[x] for x in ("ternas equivalentes", "todas las ternas", "error por sitio (2–16 dB)",
                                             "error por sitio y azimut sorteado"))
    op = pd.read_csv(RES_E / "orden_por_perdida.csv")
    ra = pd.read_csv(RES_C / "resumen_A.csv").iloc[0]
    rd = pd.read_csv(RES_C / "diferencias.csv").set_index("metrica")
    rc = pd.read_csv(RES_C / "resumen_B.csv").set_index("sesion")
    sr = pd.read_csv(RES_C / "sin_reporte.csv")
    cai = pd.read_csv(CLARO / "comparacion_A" / "intervalos.csv").set_index(["mapa", "metrica"])
    cb = pd.read_csv(CLARO / "comparacion_B" / "resumen.csv").set_index(["herramienta", "sesion"])
    ck = pd.read_csv(CLARO / "comparacion_B" / "ranking.csv").set_index(["metrica", "herramienta"]).orden
    cc = pd.read_csv(CLARO / "comparacion_A" / "configuraciones_itm.csv").query("elegida").iloc[0]
    cp = pd.read_csv(CLARO / "comparacion_A" / "calibracion.csv").set_index("herramienta").perdida_extra_db

    ref = es.orden_referencia[0]
    s1, s2, s3, s4 = ref.split(" > ")
    B = rb.loc[PRINCIPAL]
    sube = B.sube_de_nivel_km2
    por_sitio = rk["sube_de_nivel_km2_por_sitio", PRINCIPAL]
    cab = [f"Sesión {s[1]}" for s in SESIONES]
    ternas = miles(b1.ternas)
    juegos = {PRINCIPAL: f"Declarados ({decl[BARRIDO]}°)", "barrido": f"Barrido ({b1.barrido}°)", "generico": "Genéricos (0/120/240°)"}
    ult = az.assign(u=az.cell_id % 10).groupby(["banda_mhz", "sitio"]).u.apply(set)
    en_789, en_123 = (ult[700].apply(lambda x: x <= {7, 8, 9}), ult[1700].apply(lambda x: x <= {1, 2, 3}))
    ant = az[az.azimut == "cellid_anterior"]
    # formularios posteriores al de S1391, los meses que faltan entre ellos y los giros de antena que CNT declaró en la zona
    desde = rfe[rfe.codigo == BARRIDO].fecha.max()
    despues = {f for f in formularios if f > desde}
    faltan = {str(m) for m in pd.period_range(desde, max(formularios), freq="M")[1:]} - despues
    giros = rfe[rfe.hoja.str.startswith("MODIFICACION")].merge(rfe[rfe.hoja.str.startswith("INCREMENTO")], on=["codigo", "cell_id"])
    giros["giro"] = ((giros.azimut_deg_x - giros.azimut_deg_y + 180) % 360 - 180).abs()
    giros = giros[giros.giro > 0]
    menor = sum(mat.iloc[i, j] for i in range(4) for j in range(4) if j > i)
    mayor = sum(mat.iloc[i, j] for i in range(4) for j in range(4) if j < i)
    p0, p1 = tramo(op, ref, el.perdida_db)

    # ---- afirmaciones del texto que no llevan cifra
    assert (ant.cell_id - ant.cell_id_rfe == 6).all()
    assert set(rfe[rfe.codigo == BARRIDO].fecha) == {"2020-02"} and len(formularios) == 86 and faltan == {"2026-06"}
    assert set(giros.fecha_x) == {"2023-05"} and giros.codigo.nunique() == 2
    assert (ver.veredicto == "sin diferencia demostrable").all()
    assert set(difs[difs.resultado != "incluye_0"].metrica) == {"spearman"}
    assert set(difs[difs.resultado != "incluye_0"].resultado) == {f"favorece_{PRINCIPAL}"}
    assert all(rk[k, m] == rk[k, PRINCIPAL] for k in rk.index.levels[0] for m in ALTERNATIVAS)
    assert rk["cubierto_B_pct", PRINCIPAL] == rk["media_o_mejor_B_pct", PRINCIPAL] == ref
    assert todas.pct_misma_primera == todas.pct_misma_ultima == 100
    assert eg.pct_orden_referencia["configuraciones de ITM"] == 100
    assert er.pct_misma_ultima == era.pct_misma_ultima == 100
    assert er.otro_orden_mas_frecuente == f"{s1} > {s3} > {s2} > {s4}"
    assert op.orden[op.perdida_db == p1 + 1].iloc[0].startswith(s2) and op[op.perdida_db <= p1].orden.str.startswith(s1).all()
    assert ra.pct_valle_cambia_nivel_aws == 0 and (rd.resultado != "incluye_0").sum() == 1
    assert rc.orden_sube_de_nivel_km2.iloc[0] == ref and rc.orden_sube_de_nivel_km2_por_sitio.iloc[0] == por_sitio

    h = [P(TITULO.replace(" en El", "<br/>en El"), "titulo"),
         P("Lo declarado por CNT frente a Python (ITM) y mejora con los sitios recomendados por las sesiones 2, 3, 4 y 5",
           "subtitulo"),
         P(f"Reporte de proceso y resultados · {FECHA}", "subtitulo"), Spacer(1, 8),
         caja([
             "<b>Resumen</b>",
             f"Se repitió con CNT el análisis hecho para Claro, solo con la herramienta en Python (ITM). CNT tiene dos "
             f"sitios LTE en El Valle, {FIJO} y {BARRIDO}, los dos a 700 MHz. El análisis usa los azimuts que CNT declaró "
             f"en ambos: {decl[FIJO]}° y {decl[BARRIDO]}°.",
             f"<b>Comparación A.</b> El mapa de Python coincide con lo declarado en el nivel del "
             f"{num(inter.valor[PRINCIPAL, 'coincidencia_nivel_pct'])} % de El Valle (kappa "
             f"{k2(inter.valor[PRINCIPAL, 'kappa_nivel'])}) y en si hay o no cobertura en el "
             f"{num(inter.valor[PRINCIPAL, 'coincidencia_cobertura_pct'])} %. Con la misma herramienta, en Claro fueron "
             f"{num(cai.valor['itm', 'coincidencia_nivel_pct'])} % (kappa {k2(cai.valor['itm', 'kappa_nivel'])}) y "
             f"{num(cai.valor['itm', 'coincidencia_cobertura_pct'])} %.",
             f"<b>Comparación B.</b> Por área que sube de nivel el orden es <b>{o(ref)}</b>: "
             + ", ".join(f"{num(sube[s])} km² la sesión {s[1]}" for s in ref.split(" > "))
             + f". Con los sitios de la sesión {s1[1]} la cobertura pasa del {num(B.cubierto_A_pct[s1])} % al "
             f"{num(B.cubierto_B_pct[s1])} % de la parroquia.",
             f"<b>Los azimuts de {BARRIDO}</b> se declararon en {MES['2020-02']}, con los Cell ID anteriores. Hay indicios de "
             f"que siguen vigentes, y además el resultado no depende de ellos: el orden es el mismo en el "
             f"{num(todas.pct_orden_referencia)} % de las {ternas} combinaciones de azimuts que se probaron."])]

    # ---------------------------------------------------------------- 1
    h += [h1("1. Planteamiento"),
          P("El objetivo es el mismo que con Claro: medir cuánto mejora la cobertura de El Valle con los sitios que recomienda "
            "cada sesión. Primero se simula la red actual de CNT y se compara con la cobertura que la operadora declara "
            "(Comparación A). Con ese mapa y esa configuración se agregan los sitios recomendados para CNT y se mide la mejora "
            "(Comparación B)."),
          tabla([["", "Claro", "CNT"],
                 ["Herramientas", "Radio Mobile y Python (ITM)", "Python (ITM)"],
                 ["Banda", "850 MHz (881,5 MHz)", "700 MHz (780,5 MHz), la única que tiene CNT en El Valle"],
                 ["Sitios en El Valle", "3 (9 sectores)", "2 (6 sectores)"],
                 ["Azimuts", "Declarados", f"Declarados; los de {BARRIDO}, con los Cell ID anteriores"],
                 ["Mapa declarado", "Junio de 2026", "Enero de 2025"],
                 ["Sitios recomendados", "16 dBi, 25 m, 43 dBm, 0/120/240°",
                  f"{num(REC_GANANCIA_DBI)} dBi, {num(REC_ALTURA_M, 0)} m, {num(REC_POTENCIA_DBM)} dBm, 0/120/240°"]],
                [3.4 * cm, 6 * cm, ANCHO - 9.4 * cm],
                "Tabla 1. Qué cambia respecto del análisis de Claro. La grilla (10 000 puntos cada 149 m; 1908 en El Valle), "
                "el relieve, el diagrama de antena, la calibración, las métricas y los bloques son los mismos. En los dos "
                "casos los sitios recomendados llevan la configuración típica de la operadora en la parroquia.")]

    # ---------------------------------------------------------------- 2
    g = az.groupby(["banda_mhz", "azimut"]).agg(s=("sitio", "nunique"), c=("sitio", "size"))

    def gg(b, t):
        return f"{g.s[b, t]} sitios, {g.c[b, t]} celdas" if (b, t) in g.index else "—"

    n = {s: unidades(s).drop_duplicates("sitio") for s in SESIONES}
    h += [h1("2. Red de CNT"), P("2.1 Azimuts declarados y escenarios", "h2"),
          P("Claro entrega un formulario RFE-1A con toda su red. CNT entrega cada mes solo las celdas que agrega, modifica "
            "o retira, así que se leyeron sus 86 formularios (enero de 2019 a agosto de 2026) y se buscó en ellos cada "
            "celda LTE del catastro de junio de 2026 en la zona de estudio."),
          tabla([["Azimut en los RFE-1A", "700 MHz", "AWS (1700/2100)"],
                 ["Con el Cell ID actual", gg(700, "actual"), gg(1700, "actual")],
                 ["Con el Cell ID anterior", gg(700, "cellid_anterior"), gg(1700, "cellid_anterior")],
                 ["En ningún formulario", gg(700, "sin_reporte"), gg(1700, "sin_reporte")]],
                [6.4 * cm, 4.8 * cm, ANCHO - 11.2 * cm], "Tabla 2. Azimuts de las celdas LTE de CNT en la zona."),
          P(f"Los dos sitios de El Valle tienen azimut declarado. {FIJO} lo declaró en {MES['2020-12']} con sus Cell ID actuales, "
            f"y {BARRIDO}, en {MES['2020-02']} con los anteriores."),
          tabla([["Sector", "Cell ID", "Cell ID en el RFE-1A", "Azimut", "Ganancia", "Altura", "Potencia"],
                 *[[f.unidad, f.cell_id, f.cell_id_rfe, f"{f.azimut_deg:.0f}°", f"{num(f.ganancia_dbi)} dBi",
                    f"{num(f.altura_antena_m)} m", f"{num(f.potencia_dbm)} dBm"] for f in ua.itertuples()]],
                [2.3 * cm, 2.1 * cm, 3.9 * cm, 2 * cm, 2.2 * cm, 2 * cm, ANCHO - 14.5 * cm],
                "Tabla 3. Escenario A: las seis celdas LTE de CNT en El Valle."),
          figura("fig01_zona.png", "Figura 1. Izquierda: lo declarado por CNT y sus dos sitios, con los azimuts declarados. "
                 "Derecha: los sitios recomendados para CNT en El Valle que forman los Escenarios B.", ANCHO * 0.92),
          tabla([["Escenario", "Sitios nuevos", "Celdas recomendadas (barrio más cercano)"],
                 *[[f"B sesión {s[1]}", len(n[s]), "; ".join(f"{f.sitio[1:]} ({f.barrio})" for f in n[s].itertuples())]
                   for s in SESIONES]], [2.8 * cm, 2.7 * cm, ANCHO - 5.5 * cm],
                "Tabla 4. Sitios de sitios_recomendados_cnt.csv de cada sesión que caen en El Valle. Las sesiones 2 y 5 "
                "agregan dos sitios y las sesiones 3 y 4, tres."),
          CondPageBreak(5 * cm), P(f"2.2 ¿Siguen vigentes los azimuts de {BARRIDO}?", "h2"),
          P("Tres indicios apuntan a que sí:"),
          lista([f"<b>El cambio de Cell ID es una renumeración.</b> En los {ant.sitio.nunique()} sitios de la zona declarados con "
                 f"el Cell ID anterior, las {len(ant)} celdas cambiaron igual: +6. Hoy CNT termina en 7, 8 y 9 los Cell ID de "
                 f"700 MHz ({en_789.sum()} de {len(en_789)} sitios) y en 1, 2 y 3 los de AWS ({en_123.sum()} de {len(en_123)}).",
                 f"<b>Ningún formulario posterior informa un cambio.</b> CNT declara ahí los cambios de azimut, incluso los pequeños: "
                 f"en {MES['2023-05']} informó giros de {num(giros.giro.min(), 0)} a {num(giros.giro.max(), 0)}° en dos sitios de la zona "
                 f"({' y '.join(sorted(set(giros.codigo)))}). {BARRIDO} no aparece en ninguno de los {len(despues)} formularios "
                 f"posteriores a {MES['2020-02']}; solo falta el de {MES['2026-06']}.",
                 f"<b>La cobertura declarada tiene esa forma.</b> Cerca de un sitio, la zona de nivel alto se estira hacia donde "
                 f"apuntan sus sectores. Alrededor de {BARRIDO} tiene tres lóbulos, y la terna de azimuts que mejor los explica es "
                 f"{l1.lobulos}°, a {num(l1.error_medio_deg, 0)}° en promedio de la declarada. Solo el "
                 f"{num(l1.pct_ternas_al_azar_iguales_o_mejores, 2)} % de las {ternas} ternas posibles cada 5° se acerca tanto."]),
          P("Son indicios, no una confirmación. Los formularios no recogen todos los cambios: la renumeración no figura en ninguno. "
            f"El método de los lóbulos también es limitado: falla en {FIJO} ({num(l2.error_medio_deg, 0)}° de error), y en los "
            f"{lr.sitios[0]} sitios donde se probó el error mediano es de {num(lr.error_mediano_deg[0], 0)}°, cerca del azar "
            f"({num(lr.error_azar_mediano_deg[0], 0)}°). Baja a {num(lr.error_mediano_deg[2000], 0)}° en los {lr.sitios[2000]} que, "
            f"como {BARRIDO}, tienen su vecino a más de 2 km. Por eso la sección 6 comprueba qué pasaría con otros azimuts."),
          figura("fig02_lobulos.png", "Figura 2. Alcance de la zona «alta» declarada en cada rumbo (hasta 1,5 km) y azimuts "
                 "declarados en los RFE-1A.", ANCHO * 0.58)]

    # ---------------------------------------------------------------- 3
    h += [h1("3. Configuración y calibración"),
          P("Se siguió la regla de Claro. Con cada una de las seis configuraciones de ITM se busca la pérdida fija, de 0 a "
            "100 dB, que da el mayor kappa de nivel frente a lo declarado en El Valle. Se elige la configuración con el mayor "
            "kappa en validación cruzada: cada bloque de 1 km se evalúa con la pérdida calibrada sin él."),
          tabla([["Configuración de ITM", "Pérdida", "Kappa del ajuste", "Kappa, validación cruzada"],
                 *[[("<b>%s</b>" if f.elegida else "%s") % f.nombre, f"{f.perdida_db} dB", k2(f.kappa_nivel_ajuste),
                    k2(f.kappa_nivel_cv)] for f in conf.itertuples()]],
                [8 * cm, 2.2 * cm, 2.8 * cm, ANCHO - 13 * cm],
                f"Tabla 5. Resultado con cada configuración. En negrita la elegida, la misma que en Claro, donde la pérdida fue de "
                f"{cp['itm']:.0f} dB.")]
    assert cc.configuracion == el.configuracion

    # ---------------------------------------------------------------- 4
    h += [h1("4. Comparación A: Python frente a lo declarado"),
          figura("fig03_mapas_A.png", "Figura 3. Cobertura declarada, mapa de Python con los azimuts declarados y diferencia de "
                 "nivel entre los dos."),
          tabla([["Métrica", "CNT, 700 MHz", "Claro, 850 MHz"],
                 *[[NOMBRE_METRICA[m], ic(inter, m, PRINCIPAL), ic(cai, m, "itm")] for m in METRICAS]],
                [6.4 * cm, 4.8 * cm, ANCHO - 11.2 * cm],
                "Tabla 6. Parecido de los mapas de Python con lo declarado en El Valle, con intervalos del 95 % (validación "
                "cruzada, bloques de 1 km)."),
          P(f"El acuerdo es moderado. Donde los mapas difieren, Python casi siempre da un nivel más bajo: en el {num(menor)} % de "
            f"El Valle, frente al {num(mayor)} % donde da uno más alto. Los dos casos más frecuentes son zonas con nivel bajo "
            f"declarado que Python deja sin cobertura ({num(mat.loc['baja', 'sin'])} %) y zonas con nivel alto declarado que "
            f"Python da como medio ({num(mat.loc['alta', 'media'])} %), alrededor de los dos sitios."),
          tabla([["Declarado \\ Python", *NIVEL.values(), "Total declarado"],
                 *[[NIVEL[f], *[("<b>%s</b>" if f == c else "%s") % num(mat.loc[f, c]) for c in NIVEL], num(niv.loc["declarado", f])]
                   for f in NIVEL],
                 ["Total Python", *[num(niv.loc[PRINCIPAL, c]) for c in NIVEL], "100,0"]],
                [3.8 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 3 * cm, ANCHO - 13.4 * cm],
                "Tabla 7. Nivel declarado y nivel de Python (% de El Valle). En negrita, donde coinciden."),
          P(f"En conjunto, Python cubre el {num(niv.cubierto[PRINCIPAL])} % de la parroquia y CNT declara el "
            f"{num(niv.cubierto['declarado'])} %. Según el mapa, {BARRIDO} es el mejor servidor en el {num(serv[BARRIDO], 0)} % y "
            f"{FIJO} en el {num(serv[FIJO], 0)} %.")]
    assert sorted((mat.loc[f, c] for i, f in enumerate(NIVEL) for c in list(NIVEL)[:i] + list(NIVEL)[i + 1:]),
                  reverse=True)[:2] == [mat.loc["baja", "sin"], mat.loc["alta", "media"]]

    # ---------------------------------------------------------------- 5
    def fila(t, k):
        return [t, *[num(B[k][s]) for s in SESIONES]]

    h += [h1("5. Comparación B: sitios recomendados"),
          P("Cada Escenario B es el mapa de A más los sitios recomendados por una sesión, con la misma configuración y la misma "
            "pérdida. La diferencia entre B y A se debe solo a los sitios nuevos."),
          tabla([["", *cab], ["Sitios nuevos", *[int(B.sitios_nuevos[s]) for s in SESIONES]],
                 fila("Con cobertura en A (%)", "cubierto_A_pct"), fila("Con cobertura en B (%)", "cubierto_B_pct"),
                 fila("Área que gana cobertura (km²)", "cubierto_gana_km2"),
                 fila("Nivel medio o mejor en A (%)", "media_o_mejor_A_pct"),
                 fila("Nivel medio o mejor en B (%)", "media_o_mejor_B_pct"),
                 ["<b>Área que sube de nivel (km²)</b>", *[f"<b>{num(sube[s])}</b>" for s in SESIONES]],
                 fila("Área que sube, por sitio (km²)", "sube_de_nivel_km2_por_sitio"),
                 fila("Mejora media de la RSRP (dB)", "mejora_media_db")],
                [7 * cm] + [(ANCHO - 7 * cm) / 4] * 4, "Tabla 8. Comparación B en El Valle (42,3 km²)."),
          P(f"El orden por área que sube de nivel es <b>{o(ref)}</b>, y es el mismo por cobertura total y por área con nivel medio "
            f"o mejor. Las sesiones {s2[1]} y {s3[1]} quedan muy cerca ({num(sube[s2])} y {num(sube[s3])} km²), y la {s2[1]} usa "
            f"un sitio más. Por sitio nuevo el orden es {o(por_sitio)}. La sesión {s4[1]} es la que menos aporta con todos los "
            "criterios."),
          figura("fig04_escenarios.png", "Figura 4. Arriba, la cobertura de A y de cada B. Abajo, dónde sube de nivel."),
          figura("fig05_ganancia.png", f"Figura 5. Mejora por sesión. La línea negra es el rango que tendría con los otros azimuts "
                 f"de {BARRIDO} que lo declarado no permite descartar (sección 6).")]
    assert B.sitios_nuevos[s2] == B.sitios_nuevos[s3] + 1 and por_sitio.endswith(s4)

    # ---------------------------------------------------------------- 6
    h += [h1(f"6. ¿Cambia el resultado con otros azimuts en {BARRIDO}?"),
          P(f"Para no depender solo de la declaración de 2020, se buscaron los azimuts de {BARRIDO} sin usarla. Con {FIJO} fijo se "
            f"probaron todas las ternas cada 5° con al menos 60° entre sectores vecinos: {ternas}. El paso y la separación salen "
            "de lo que CNT declara en la zona. Con cada terna se probaron las pérdidas de 0 a 100 dB, y gana la que da el mayor "
            f"kappa. Como control, se hizo lo mismo con {FIJO}, cuyos azimuts se declararon con los Cell ID actuales."),
          tabla([["", BARRIDO, f"{FIJO} (control)"],
                 ["Azimuts declarados", f"{b1.real}°", f"{c1.real}°"], ["Azimuts del barrido", f"{b1.barrido}°", f"{c1.barrido}°"],
                 ["Diferencia media por sector", f"{num(b1.error_medio_deg, 0)}°", f"{num(c1.error_medio_deg, 0)}°"],
                 ["Diferencia media de una terna al azar", f"{num(b1.error_azar_deg, 0)}°", f"{num(c1.error_azar_deg, 0)}°"],
                 ["Kappa con los del barrido / con los declarados", f"{num(b1.kappa_barrido, 3)} / {num(b1.kappa_real, 3)}",
                  f"{num(c1.kappa_barrido, 3)} / {num(c1.kappa_real, 3)}"],
                 ["Ternas equivalentes a la mejor", f"{miles(b1.equivalentes)} ({num(100 * b1.equivalentes / b1.ternas, 0)} %)",
                  f"{miles(c1.equivalentes)} ({num(100 * c1.equivalentes / c1.ternas, 0)} %)"]],
                [7.4 * cm, 4.7 * cm, ANCHO - 12.1 * cm],
                "Tabla 9. Resultado del barrido. Una terna es equivalente a la mejor si el intervalo del 95 % de su diferencia de "
                "kappa incluye el 0 (bootstrap por bloques de 1 km). La declarada lo es en los dos sitios."),
          P(f"El barrido no sirve para averiguar los azimuts: en el sitio de control se equivoca en {num(c1.error_medio_deg, 0)}° por "
            "sector, más que una terna al azar. La figura 6 muestra por qué: muchas ternas dan casi el mismo kappa. Sí sirve para "
            "saber si el resultado depende de ellos."),
          figura("fig06_barrido.png", "Figura 6. Mejor kappa que se puede lograr con un sector apuntando a cada azimut. Una curva "
                 "plana significa que lo declarado casi no informa sobre ese azimut.", ANCHO * 0.84),
          tabla([[f"Azimuts de {BARRIDO}", *juegos.values()],
                 *[[f"A: {NOMBRE_METRICA[m][0].lower()}{NOMBRE_METRICA[m][1:]}" if m != "spearman" else "A: Spearman",
                    *[fmt_metrica(m, inter.valor[x, m]) for x in juegos]] for m in METRICAS],
                 *[[f"B: área que sube, sesión {s[1]} (km²)", *[num(rb.sube_de_nivel_km2[x, s]) for x in juegos]] for s in SESIONES],
                 ["B: orden por área que sube", *[o(rk["sube_de_nivel_km2", x]) for x in juegos]],
                 ["B: orden por sitio nuevo", *[o(rk["sube_de_nivel_km2_por_sitio", x]) for x in juegos]]],
                [5.9 * cm] + [(ANCHO - 5.9 * cm) / 3] * 3,
                "Tabla 10. Las dos comparaciones con tres juegos de azimuts. Las métricas de A son de validación cruzada; en el "
                "barrido, cada bloque se evalúa con la terna y la pérdida elegidas sin él."),
          P("En la Comparación A no hay una diferencia demostrable entre los tres mapas. El único indicador que los distingue "
            "(Spearman) favorece a los azimuts declarados. En la Comparación B el orden es el mismo con los tres en todos los "
            f"indicadores, y mejoran los mismos lugares: el kappa entre los mapas de «sube de nivel» va de {k2(ac.kappa_sube.min())} "
            f"a {k2(ac.kappa_sube.max())}."),
          P(f"La Comparación B se repitió además con cada una de las {ternas} ternas. El orden {o(ref)} se mantiene en el "
            f"{num(todas.pct_orden_referencia)} %, y en el {num(eq.pct_orden_referencia)} % de las {miles(b1.equivalentes)} "
            f"equivalentes. En todas, la sesión {s1[1]} queda primera y la {s4[1]} última. <b>La conclusión sobre las sesiones no "
            f"depende de los azimuts de {BARRIDO}.</b>"),
          figura("fig07_intervalos.png", "Figura 7. Comparación A con los tres juegos de azimuts, con intervalos del 95 %.")]
    assert c1.error_medio_deg > c1.error_azar_deg and b1.real_es_equivalente and c1.real_es_equivalente

    # ---------------------------------------------------------------- 7
    h += [h1("7. Estabilidad"),
          P("También se cambió lo demás que no se conoce con certeza: la configuración de ITM, la pérdida y la calidad del mapa. "
            "Los mapas degradados siguen el procedimiento de Claro: un error por sitio que varía suavemente en el espacio, de 2 a "
            "16 dB, con 30 repeticiones por nivel."),
          tabla([["Qué cambia", "Mapas", f"Orden {o(ref)}", f"Sesión {s1[1]} primera", f"Sesión {s4[1]} última"],
                 *[[(f"Azimuts de {BARRIDO}: " if f.grupo.endswith("ternas") or f.grupo.startswith("ternas") else "")
                    + (f.grupo if "ternas" in f.grupo else f.grupo[0].upper() + f.grupo[1:]), miles(f.mapas),
                    *[f"{num(x, 0 if x in (0, 100) else 1)} %" for x in (
                        f.pct_orden_referencia, f.pct_misma_primera, f.pct_misma_ultima)]] for f in es.itertuples()]],
                [6.9 * cm, 1.7 * cm, 3.2 * cm, 2.5 * cm, ANCHO - 14.3 * cm],
                "Tabla 11. Porcentaje de mapas que conservan cada resultado."),
          P(f"El orden es el mismo con las seis configuraciones de ITM y con pérdidas de {p0} a {p1} dB, alrededor de los "
            f"{el.perdida_db:.0f} calibrados. Con pérdidas menores la sesión {s1[1]} sigue primera, aunque la {s2[1]} y la {s3[1]} se "
            f"intercambian en algunos valores; desde {p1 + 1} dB la {s2[1]} puede pasar al primer lugar."),
          P(f"Lo que más lo altera es un error grande del modelo. Con mapas degradados el orden completo se conserva en el "
            f"{num(er.pct_orden_referencia, 0)} % de los casos ({num(era.pct_orden_referencia, 0)} % si además se sortean los "
            f"azimuts). El cambio más frecuente es que las sesiones {s2[1]} y {s3[1]} se intercambien, porque están muy cerca. La "
            f"sesión {s1[1]} queda primera en el {num(er.pct_misma_primera, 0)} % y la {s4[1]} última en todos."),
          figura("fig08_estabilidad.png", "Figura 8. Izquierda: área que sube según la pérdida fija. Derecha: resultado con mapas "
                 "degradados.", ANCHO * 0.95)]

    # ---------------------------------------------------------------- 8
    h += [h1("8. Extensión a la red completa de CNT"),
          P(f"Se agregaron los demás sitios LTE de CNT de la zona: {int(ra.sitios)} sitios y {int(ra.celdas)} celdas, a 700 MHz y "
            f"AWS. Hay {sr.sitio.nunique()} sitios con celdas AWS que ningún RFE-1A trae. Antes de buscar sus azimuts se comprobó "
            "si importan, simulándolos como si radiaran su máximo en todas las direcciones, que es más de lo que puede dar "
            f"cualquier azimut. Aun así serían el mejor servidor solo en el {num(ra.pct_valle_cota_aws, 2)} % de El Valle y no "
            "cambiarían el nivel de ningún punto, así que se dejaron en 0/120/240°."),
          P(f"Con toda la red, el kappa es {k2(ra.kappa_nivel_cv)}, sin diferencia demostrable con los dos sitios de El Valle. La "
            f"coincidencia de cobertura sí mejora, a {num(ra.coincidencia_cobertura_pct_cv)} % "
            f"(+{num(rd.diferencia['coincidencia_cobertura_pct'])} puntos, intervalo de "
            f"{num(rd.ic_inf['coincidencia_cobertura_pct'])} a {num(rd.ic_sup['coincidencia_cobertura_pct'])})."),
          tabla([["Red completa", *cab], ["Con cobertura en A (%)", *[num(rc.cubierto_A_pct[s]) for s in SESIONES]],
                 ["Con cobertura en B (%)", *[num(rc.cubierto_B_pct[s]) for s in SESIONES]],
                 ["Área que sube de nivel (km²)", *[num(rc.sube_de_nivel_km2[s]) for s in SESIONES]],
                 ["Área que sube, por sitio (km²)", *[num(rc.sube_de_nivel_km2_por_sitio[s]) for s in SESIONES]]],
                [7 * cm] + [(ANCHO - 7 * cm) / 4] * 4,
                f"Tabla 12. La mejora es algo menor porque los vecinos ya cubren una parte. Los órdenes no cambian: {o(ref)} por "
                f"área que sube y {o(por_sitio)} por sitio nuevo."),
          figura("fig09_red_completa.png", "Figura 9. Comparación B con la red completa de CNT.")]
    assert (rc.sube_de_nivel_km2 < sube[rc.index]).all() and rd.resultado["coincidencia_cobertura_pct"] == "favorece_red_completa"

    # ---------------------------------------------------------------- 9 y 10
    oc = ck["sube_de_nivel_km2", "itm"]
    assert {*oc.split(" > ")[:2]} == {*ref.split(" > ")[:2]} and oc.endswith(s4)
    h += [h1("9. CNT frente a Claro"),
          tabla([["Solo Python (ITM)", "Claro, 850 MHz", "CNT, 700 MHz"],
                 ["Con cobertura en A", f"{num(cb.cubierto_A_pct['itm', s1])} %", f"{num(B.cubierto_A_pct[s1])} %"],
                 ["Sitios nuevos, sesiones 2 / 3 / 4 / 5", " / ".join(str(int(cb.sitios_nuevos["itm", s])) for s in SESIONES),
                  " / ".join(str(int(B.sitios_nuevos[s])) for s in SESIONES)],
                 ["Área que sube, sesiones 2 / 3 / 4 / 5 (km²)", " / ".join(num(cb.sube_de_nivel_km2["itm", s]) for s in SESIONES),
                  " / ".join(num(sube[s]) for s in SESIONES)],
                 ["Orden por área que sube", o(oc), o(ref)],
                 ["Orden por sitio nuevo", o(ck["sube_de_nivel_km2_por_sitio", "itm"]), o(por_sitio)]],
                [7 * cm, 4.9 * cm, ANCHO - 11.9 * cm], "Tabla 13. La Comparación B de las dos operadoras."),
          P(f"En las dos operadoras las sesiones {min(s1, s2)[1]} y {max(s1, s2)[1]} ocupan los dos primeros lugares y la {s4[1]} el "
            "último. Cambia cuál de las dos gana. Cada operadora tiene otra red, otros sitios recomendados y otra cantidad de "
            "sitios por sesión, así que los km² no se deben comparar directamente entre operadoras."),
          h1("10. Conclusiones y límites"),
          lista([f"Para CNT la sesión {s1[1]} da la mayor mejora y la {s4[1]} la menor. Las sesiones {s2[1]} y {s3[1]} quedan muy "
                 f"cerca, y por sitio nuevo la {por_sitio[1]} es la que más rinde.",
                 f"El análisis usa los azimuts que CNT declaró. Los de {BARRIDO} vienen de un formulario de {MES['2020-02']} con los "
                 "Cell ID anteriores: hay indicios de que siguen vigentes, pero solo CNT puede confirmarlo. El orden de las sesiones "
                 "no depende de ellos.",
                 f"La terna del barrido ({b1.barrido}°) es un ajuste y no se debe presentar como los azimuts de las antenas.",
                 "El mapa declarado de CNT es de enero de 2025 y el catastro, de junio de 2026. Los formularios de los dos sitios "
                 "de El Valle son de 2020, anteriores al mapa.",
                 "Solo se usa la herramienta en Python, sin Radio Mobile. Su acuerdo con Radio Mobile se comprobó con Claro a 850 MHz, "
                 "no con CNT a 700 MHz.",
                 "Los azimuts, la altura y la potencia de los sitios recomendados son supuestos, iguales en las cuatro sesiones. "
                 "Solo se simulan los recomendados dentro de El Valle, como con Claro.",
                 "No hay mediciones de campo: lo declarado es también el resultado de un modelo, el de CNT."])]
    return h


def main():
    figuras_cnt.main()
    SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm, topMargin=2 * cm,
                      bottomMargin=2.2 * cm, title=TITULO, author="Análisis de resultados").build(
        contenido(), onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"PDF: {SALIDA}")


if __name__ == "__main__":
    main()
