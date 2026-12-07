"""Reporte en PDF del análisis de CNT a 700 MHz en El Valle. Primero genera las figuras; las cifras salen de resultados/.

Salida: AnalisisResultados/version850/Operadoras/CNT/Reporte_Analisis_CNT.pdf

Uso (con un Python que tenga geopandas, matplotlib y reportlab):
    python AnalisisResultados\\version850\\Operadoras\\CNT\\scripts\\reporte_cnt.py
"""
import pandas as pd
from PIL import Image as PILImage

import figuras_cnt
from comun_cnt import (BARRIDO, CNT, FIJO, METRICAS, REC_ALTURA_M, REC_GANANCIA_DBI, REC_POTENCIA_DBM, RES_A, RES_B, RES_C,
                       RES_E, RES_RED, RES_Z, SESIONES, cl, unidades)
from reporte_pdf import (A4, ANCHO, E, LINEA, NOMBRE_METRICA, TINTA2, CondPageBreak, Image, KeepTogether, P,  # noqa: E402
                         Paragraph, SimpleDocTemplate, Spacer, caja, cm, fmt_metrica, k2, lista, num, tabla)

SALIDA = CNT / "Reporte_Analisis_CNT.pdf"
TITULO = "Cobertura LTE de CNT a 700 MHz en El Valle"
FECHA = "7 de diciembre de 2026"
MAPA = {"barrido": "Barrido", "rfe2020": "Declarados en 2020", "generico": "0/120/240°"}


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
    c.drawString(2.1 * cm, 1.2 * cm, f"{TITULO}: barrido de azimuts y sitios recomendados")
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.setStrokeColor(LINEA)
    c.line(2.1 * cm, 1.5 * cm, A4[0] - 2.1 * cm, 1.5 * cm)
    c.restoreState()


def miles(n):
    return f"{n:,}".replace(",", " ")


def o(x):
    return x.replace("S", "")


def contenido():
    az = pd.read_csv(RES_RED / "azimuts_declarados.csv")
    ua = unidades("A")
    el = pd.read_csv(RES_Z / "elegido.csv").iloc[0]
    conf = pd.read_csv(RES_Z / "configuraciones.csv")
    ch = pd.read_csv(RES_Z / "comprobacion.csv").set_index("sitio")
    b1, c1 = ch.loc[BARRIDO], ch.loc[FIJO]
    sel = pd.read_csv(RES_Z / "seleccion_cv.csv")
    lob = pd.read_csv(RES_Z / "lobulos.csv").set_index("sitio")
    lr = pd.read_csv(RES_Z / "lobulos_resumen.csv").set_index("vecino_a_mas_de_m")
    l1, l2 = lob.loc[BARRIDO], lob.loc[FIJO]
    inter = pd.read_csv(RES_A / "intervalos.csv").query("bloque_m == 1000").set_index(["mapa", "metrica"])
    difs = pd.read_csv(RES_A / "diferencias.csv").query("bloque_m == 1000").set_index(["comparacion", "metrica"])
    ver = pd.read_csv(RES_A / "veredicto.csv").set_index(["comparacion", "bloque_m"])
    niv = pd.read_csv(RES_A / "niveles.csv").set_index("fuente")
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
    ca = pd.read_csv(cl.RES_A / "intervalos.csv").set_index(["mapa", "metrica"]).valor
    cb = pd.read_csv(cl.RES_B / "resumen.csv").set_index(["herramienta", "sesion"])
    ck = pd.read_csv(cl.RES_B / "ranking.csv").set_index(["metrica", "herramienta"]).orden
    ref = es.orden_referencia[0]
    B = rb.loc["barrido"]
    p1, pu = ref[:2], ref[-2:]
    cab = [f"Sesión {s[1]}" for s in SESIONES]
    rango_perd = op[op.orden == ref].perdida_db
    terna, ternas = b1.barrido, miles(int(b1.ternas))

    h = [P(TITULO, "titulo"),
         P("Barrido de los azimuts que faltan, Python (ITM) frente a lo declarado por CNT y mejora con los sitios "
           "recomendados por las sesiones 2, 3, 4 y 5", "subtitulo"),
         P(f"Reporte de proceso y resultados · {FECHA}", "subtitulo"), Spacer(1, 8),
         caja([
             "<b>Resumen</b>",
             f"Se repitió con CNT el análisis hecho para Claro, solo con la herramienta en Python (ITM). CNT tiene dos "
             f"sitios LTE en El Valle, los dos a 700 MHz: {FIJO}, con azimut declarado, y {BARRIDO}, cuyas celdas "
             f"actuales no lo tienen. Sus azimuts se buscaron con un barrido de {ternas} ternas.",
             f"<b>Comparación A.</b> El barrido elige <b>{terna}°</b> y da un mapa con kappa "
             f"{k2(inter.valor['barrido', 'kappa_nivel'])} frente a lo declarado y "
             f"{num(inter.valor['barrido', 'coincidencia_cobertura_pct'])} % de coincidencia en dónde hay cobertura "
             f"(validación cruzada). Con la misma herramienta, en Claro fueron {k2(ca['itm', 'kappa_nivel'])} y "
             f"{num(ca['itm', 'coincidencia_cobertura_pct'])} %.",
             f"<b>El barrido no recupera los azimuts físicos.</b> CNT sí declaró los de {BARRIDO} en febrero de 2020 "
             f"({b1.real}°), con otros Cell ID. El barrido se aleja de ellos {num(b1.error_medio_deg, 0)}° en promedio, "
             f"casi lo mismo que una terna al azar ({num(b1.error_azar_deg, 0)}°), y con validación cruzada no da un mapa "
             f"mejor que ellos. La forma de la cobertura declarada alrededor del sitio respalda los de 2020.",
             f"<b>Comparación B.</b> Por área que sube de nivel el orden es <b>{o(ref)}</b>: "
             + ", ".join(f"{num(B.sube_de_nivel_km2[s])} km² la sesión {s[1]}" for s in ref.split(" > "))
             + f". El orden es el mismo con los azimuts del barrido, con los de 2020 y con 0/120/240°, y en el "
             f"{num(eq.pct_orden_referencia, 0)} % de las ternas que lo declarado no permite descartar. <b>La conclusión "
             "sobre las sesiones no depende de los azimuts que faltaban.</b>"])]

    # ---------------------------------------------------------------- 1
    h += [h1("1. Planteamiento"),
          P("El objetivo es el mismo que con Claro: medir cuánto mejora la cobertura de El Valle con los sitios que "
            "recomienda cada sesión. Como CNT no tiene declarados todos sus azimuts, la Comparación A cumple aquí dos "
            "funciones: busca los azimuts que faltan y mide cuánto se parece el mapa resultante a lo declarado. Con ese "
            "mapa y esa configuración se hace la Comparación B."),
          tabla([["", "Claro", "CNT"],
                 ["Herramientas", "Radio Mobile y Python (ITM)", "Python (ITM)"],
                 ["Banda", "850 MHz (881,5 MHz)", "700 MHz (780,5 MHz), la única que tiene CNT en El Valle"],
                 ["Sitios en El Valle", "3 (9 sectores)", "2 (6 sectores)"],
                 ["Azimuts", "Declarados", f"{FIJO} declarados; {BARRIDO} por barrido"],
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

    h += [h1("2. Red de CNT y azimuts que faltan"),
          P("Claro entrega un formulario RFE-1A con toda su red. CNT entrega cada mes solo las celdas que agrega, modifica "
            "o retira, así que se leyeron sus 86 formularios (enero de 2019 a agosto de 2026) y se buscó en ellos cada "
            "celda LTE del catastro de junio de 2026 en la zona de estudio."),
          tabla([["Azimut en los RFE-1A", "700 MHz", "AWS (1700/2100)"],
                 ["Con el Cell ID actual", gg(700, "actual"), gg(1700, "actual")],
                 ["Mismo sitio y banda, con otro Cell ID", gg(700, "cellid_anterior"), gg(1700, "cellid_anterior")],
                 ["En ningún formulario", gg(700, "sin_reporte"), gg(1700, "sin_reporte")]],
                [6.4 * cm, 4.8 * cm, ANCHO - 11.2 * cm], "Tabla 2. Azimuts de las celdas LTE de CNT en la zona."),
          P(f"En El Valle, {FIJO} tiene azimut para sus celdas actuales. {BARRIDO} no: sus celdas son hoy la 221727, 221728 "
            f"y 221729, y el único formulario que trae el sitio (febrero de 2020) informa la 221721, 221722 y 221723, en la "
            f"misma banda. No se sabe si al cambiar los Cell ID también se movieron las antenas. Por eso los azimuts de "
            f"{BARRIDO} se tratan como faltantes y se barren, y los de 2020 se reservan para comprobar el barrido. La "
            "ganancia, la altura y la potencia sí se toman de ese formulario."),
          tabla([["Sector", "Cell ID", "Azimut", "Azimut en 2020", "Ganancia", "Altura", "Potencia"],
                 *[[f.unidad, f.cell_id, "barrido" if pd.isna(f.azimut_deg) else f"{f.azimut_deg:.0f}°",
                    f"{f.azimut_rfe_deg:.0f}°", f"{num(f.ganancia_dbi)} dBi", f"{num(f.altura_antena_m)} m",
                    f"{num(f.potencia_dbm)} dBm"] for f in ua.itertuples()]],
                [2.3 * cm, 2.1 * cm, 2.1 * cm, 3 * cm, 2.3 * cm, 2.2 * cm, ANCHO - 14 * cm],
                "Tabla 3. Escenario A: las seis celdas LTE de CNT en El Valle."),
          figura("fig01_zona.png", "Figura 1. Izquierda: lo declarado por CNT y sus dos sitios. Derecha: los sitios "
                 "recomendados para CNT en El Valle que forman los Escenarios B.", ANCHO * 0.92)]
    n = {s: unidades(s).drop_duplicates("sitio") for s in SESIONES}
    h += [tabla([["Escenario", "Sitios nuevos", "Celdas recomendadas (barrio más cercano)"],
                 *[[f"B sesión {s[1]}", len(n[s]), "; ".join(f"{f.sitio[1:]} ({f.barrio})" for f in n[s].itertuples())]
                   for s in SESIONES]], [2.8 * cm, 2.7 * cm, ANCHO - 5.5 * cm],
                "Tabla 4. Sitios de sitios_recomendados_cnt.csv de cada sesión que caen en El Valle. Las sesiones 2 y 5 "
                "agregan dos sitios y las sesiones 3 y 4, tres.")]

    # ---------------------------------------------------------------- 3
    h += [h1("3. Barrido de azimuts"), P("3.1 Procedimiento", "h2"),
          P(f"Con {FIJO} fijo en sus azimuts, se prueban todas las ternas de azimuts de {BARRIDO} cada 5° con al menos 60° "
            f"entre sectores vecinos: {ternas} ternas. El paso y la separación salen de la propia CNT: todos los "
            "azimuts que reporta en la zona son múltiplos de 5° y la menor separación entre sectores de un sitio de tres "
            "sectores es de 60°. Con cada terna se prueban las pérdidas fijas de 0 a 100 dB, y gana la combinación con el "
            "mayor kappa de nivel frente a lo declarado en El Valle, la regla con que se calibró Claro. Todo se repite con "
            "las seis configuraciones de ITM."),
          P("Como la terna se elige mirando lo declarado, su kappa es optimista. Para corregirlo se usa validación cruzada "
            "anidada: cada bloque de 1 km se evalúa con el barrido y la calibración hechos sin él."),
          tabla([["Configuración de ITM", "Terna", "Pérdida", "Kappa del ajuste", "Kappa, validación cruzada"],
                 *[[("<b>%s</b>" if f.elegida else "%s") % f.nombre, f"{f.az1}/{f.az2}/{f.az3}°", f"{f.perdida_db} dB",
                    k2(f.kappa_nivel_ajuste), k2(f.kappa_nivel_cv)] for f in conf.itertuples()]],
                [6.6 * cm, 2.8 * cm, 1.9 * cm, 2.5 * cm, ANCHO - 13.8 * cm],
                "Tabla 5. Resultado del barrido con cada configuración. En negrita la elegida, la misma que en Claro."),
          P(f"Gana la terna <b>{terna}°</b> con {el.perdida_db:.0f} dB. Es una elección estable: sale en {sel.bloques[0]} de "
            f"los {sel.bloques.sum()} barridos de la validación cruzada. Que sea estable no significa que sea la real, y eso "
            "es lo que se comprueba a continuación."),
          P("3.2 ¿Encuentra el barrido los azimuts reales?", "h2"),
          P(f"Se hicieron dos comprobaciones. La primera compara la terna de {BARRIDO} con la que CNT declaró en 2020. La "
            f"segunda es una prueba a ciegas: se esconden los azimuts de {FIJO}, que sí se conocen, y se buscan con el mismo "
            "barrido."),
          tabla([["", f"{BARRIDO} (frente a 2020)", f"{FIJO} (a ciegas)"],
                 ["Azimuts declarados", f"{b1.real}°", f"{c1.real}°"], ["Azimuts del barrido", f"{b1.barrido}°", f"{c1.barrido}°"],
                 ["Error medio por sector", f"{num(b1.error_medio_deg, 0)}°", f"{num(c1.error_medio_deg, 0)}°"],
                 ["Error medio de una terna al azar", f"{num(b1.error_azar_deg, 0)}°", f"{num(c1.error_azar_deg, 0)}°"],
                 ["Kappa con los del barrido / con los declarados", f"{num(b1.kappa_barrido, 3)} / {num(b1.kappa_real, 3)}",
                  f"{num(c1.kappa_barrido, 3)} / {num(c1.kappa_real, 3)}"],
                 ["Ternas equivalentes a la ganadora", f"{miles(int(b1.equivalentes))} ({num(100 * b1.equivalentes / b1.ternas, 0)} %)",
                  f"{miles(int(c1.equivalentes))} ({num(100 * c1.equivalentes / c1.ternas, 0)} %)"],
                 ["¿Los declarados están entre las equivalentes?", "sí" if b1.real_es_equivalente else "no",
                  "sí" if c1.real_es_equivalente else "no"]],
                [7 * cm, 4.9 * cm, ANCHO - 11.9 * cm],
                "Tabla 6. Comprobación del barrido. Una terna es equivalente si el intervalo del 95 % de su diferencia de kappa "
                "con la ganadora incluye el 0 (bootstrap por bloques de 1 km)."),
          P("En las dos pruebas el barrido no acierta más que el azar. La razón está en la figura 2: muchas ternas dan casi "
            f"el mismo kappa, es decir, el mapa de niveles cambia poco con el azimut. En {FIJO} la curva es prácticamente "
            "plana. El barrido encuentra entonces unos azimuts <i>efectivos</i>, que acercan el mapa a lo declarado, pero no "
            "se deben presentar como los azimuts de las antenas."),
          figura("fig02_barrido.png", "Figura 2. Mejor kappa que se puede lograr con un sector apuntando a cada azimut. "
                 "Una curva plana significa que lo declarado casi no informa sobre ese azimut."),
          P("3.3 Lo que dice la forma de la cobertura declarada", "h2"),
          P(f"Hay una tercera fuente. Cerca de un sitio, la zona de nivel alto se estira hacia donde apuntan sus sectores. "
            f"Alrededor de {BARRIDO} esa zona tiene tres lóbulos, y la terna que mejor los explica es {l1.lobulos}°, a "
            f"{num(l1.error_medio_deg, 0)}° de la que CNT declaró en 2020; solo el "
            f"{num(l1.pct_ternas_al_azar_iguales_o_mejores, 2)} % de las ternas se acerca tanto. La correlación de los lóbulos "
            f"con los azimuts de 2020 es {k2(l1.correlacion_rfe)}, y con los del barrido, {k2(l1.correlacion_barrido)}."),
          P(f"El método tiene límites: en {FIJO} falla ({num(l2.error_medio_deg, 0)}° de error), y en los "
            f"{lr.sitios[0]} sitios donde se pudo probar el error mediano es de {num(lr.error_mediano_deg[0], 0)}°, cerca del "
            f"azar ({num(lr.error_azar_mediano_deg[0], 0)}°). Mejora cuando el sitio está aislado: "
            f"{num(lr.error_mediano_deg[2000], 0)}° en los {lr.sitios[2000]} que tienen su vecino a más de 2 km. "
            "Por sí solo no bastaría, pero aquí coincide con un formulario oficial que no se usó para calcularlo. Lo más "
            f"probable es que los azimuts de 2020 sigan vigentes en {BARRIDO}."),
          figura("fig03_lobulos.png", "Figura 3. Alcance de la zona «alta» declarada en cada rumbo (hasta 1,5 km), con los "
                 "azimuts de los RFE-1A y los del barrido.", ANCHO * 0.8)]

    # ---------------------------------------------------------------- 4
    d20 = difs.loc["barrido − rfe2020"]

    def dec(m):
        return 1 if m.endswith("_pct") else 3

    h += [h1("4. Comparación A: Python frente a lo declarado"),
          P(f"Se comparan con lo declarado tres mapas que solo difieren en los azimuts de {BARRIDO}: los del barrido, los "
            "declarados en 2020 y unos genéricos de 0/120/240°. Los tres se calibran por separado y los tres necesitan "
            f"{el.perdida_db:.0f} dB de pérdida adicional."),
          figura("fig04_mapas_A.png", "Figura 4. Cobertura declarada y los tres mapas de Python, con el porcentaje de El Valle "
                 "con cobertura."),
          tabla([["Métrica", *MAPA.values(), "Barrido − 2020"],
                 *[[NOMBRE_METRICA[m], *[f"{fmt_metrica(m, inter.valor[x, m])} [{fmt_metrica(m, inter.ic_inf[x, m])}; "
                                        f"{fmt_metrica(m, inter.ic_sup[x, m])}]" for x in MAPA],
                    f"{num(d20.diferencia[m], dec(m))} [{num(d20.ic_inf[m], dec(m))}; {num(d20.ic_sup[m], dec(m))}]"]
                   for m in METRICAS]],
                [3.6 * cm, 3.3 * cm, 3.3 * cm, 3.1 * cm, ANCHO - 13.3 * cm],
                "Tabla 7. Parecido con lo declarado en El Valle, con intervalos del 95 % (validación cruzada, bloques de 1 km)."),
          figura("fig05_intervalos.png", "Figura 5. Las mismas métricas con sus intervalos del 95 %."),
          P(f"El acuerdo es moderado. La ventaja del barrido desaparece al evaluarlo en bloques que no "
            f"vio: frente a los azimuts de 2020 el resultado es <b>{ver.veredicto['barrido − rfe2020', 1000]}</b>, y el único "
            f"indicador con diferencia (Spearman) favorece a los de 2020. Frente a 0/120/240° también es "
            f"{ver.veredicto['barrido − generico', 1000]}; con bloques de 0,5 km favorece al barrido, así que ese veredicto "
            "depende del tamaño del bloque."),
          P(f"Los tres mapas comparten dos defectos que ningún azimut corrige: casi no tienen nivel alto "
            f"({num(niv.alta['barrido'])} % de El Valle frente al {num(niv.alta['declarado'])} % declarado) y cubren menos "
            f"({num(niv.cubierto['barrido'])} % frente al {num(niv.cubierto['declarado'])} %). Según el mapa del barrido, "
            f"{BARRIDO} sirve el {num(serv[BARRIDO], 0)} % de la parroquia y {FIJO} el {num(serv[FIJO], 0)} %.")]

    # ---------------------------------------------------------------- 5
    def fila(t, k):
        return [t, *[num(B[k][s]) for s in SESIONES]]

    h += [h1("5. Comparación B: sitios recomendados"),
          P("Cada Escenario B es el mapa de A con los azimuts del barrido más los sitios recomendados por una sesión, con la "
            "misma pérdida calibrada. La diferencia entre B y A se debe solo a los sitios nuevos."),
          tabla([["", *cab], ["Sitios nuevos", *[int(B.sitios_nuevos[s]) for s in SESIONES]],
                 fila("Con cobertura en A (%)", "cubierto_A_pct"), fila("Con cobertura en B (%)", "cubierto_B_pct"),
                 fila("Área que gana cobertura (km²)", "cubierto_gana_km2"),
                 fila("Nivel medio o mejor en A (%)", "media_o_mejor_A_pct"),
                 fila("Nivel medio o mejor en B (%)", "media_o_mejor_B_pct"),
                 ["<b>Área que sube de nivel (km²)</b>", *[f"<b>{num(B.sube_de_nivel_km2[s])}</b>" for s in SESIONES]],
                 fila("Área que sube, por sitio (km²)", "sube_de_nivel_km2_por_sitio"),
                 fila("Mejora media de la RSRP (dB)", "mejora_media_db"),
                 ["Área que sube con los azimuts de 2020 (km²)", *[num(rb.sube_de_nivel_km2["rfe2020", s]) for s in SESIONES]],
                 ["Área que sube con 0/120/240° (km²)", *[num(rb.sube_de_nivel_km2["generico", s]) for s in SESIONES]]],
                [7 * cm] + [(ANCHO - 7 * cm) / 4] * 4, "Tabla 8. Comparación B en El Valle (42,3 km²)."),
          figura("fig06_escenarios.png", "Figura 6. Arriba, la cobertura de A y de cada B. Abajo, dónde sube de nivel."),
          figura("fig07_ganancia.png", "Figura 7. Mejora por sesión. La línea negra es el rango del 95 % con todas las ternas "
                 "de azimuts que lo declarado no permite descartar."),
          P(f"El orden por área que sube de nivel es <b>{o(ref)}</b>, y es el mismo por cobertura total y por área con nivel "
            f"medio o mejor. Como las sesiones 3 y 4 agregan un sitio más que la 2, conviene mirar también la mejora por "
            f"sitio, donde el orden es {o(rk['sube_de_nivel_km2_por_sitio', 'barrido'])}. La sesión {pu[1]} casi no aporta con "
            "ningún criterio."),
          P(f"Con los otros dos juegos de azimuts el orden no cambia en ningún indicador, y mejoran los mismos lugares: el kappa "
            f"entre los mapas de «sube de nivel» va de {k2(ac.kappa_sube.min())} a {k2(ac.kappa_sube.max())}. Los km² sí cambian "
            "algo: en las sesiones 2, 3 y 4 los del barrido son los más bajos de los tres.")]

    # ---------------------------------------------------------------- 6
    h += [h1("6. Estabilidad"),
          P("Se repitió la Comparación B cambiando lo que no se conoce con certeza: los azimuts, la configuración de ITM, la "
            "pérdida y la calidad del mapa. Los mapas degradados siguen el procedimiento de Claro: un error por sitio que varía "
            "suavemente en el espacio, de 2 a 16 dB, con 30 repeticiones por nivel."),
          tabla([["Qué cambia", "Mapas", f"Orden {o(ref)}", f"Sesión {p1[1]} primera", f"Sesión {pu[1]} última"],
                 *[[f.grupo[0].upper() + f.grupo[1:], miles(f.mapas), *[f"{num(x, 0 if x in (0, 100) else 1)} %" for x in (
                     f.pct_orden_referencia, f.pct_misma_primera, f.pct_misma_ultima)]] for f in es.itertuples()]],
                [6.6 * cm, 2 * cm, 2.9 * cm, 2.7 * cm, ANCHO - 14.2 * cm], "Tabla 9. Porcentaje de mapas que conservan cada resultado."),
          P(f"Los azimuts casi no influyen: el orden se mantiene en el {num(todas.pct_orden_referencia)} % de todas las ternas "
            f"posibles. Tampoco depende de la pérdida entre {rango_perd.min()} y {rango_perd.max()} dB. Lo que sí lo altera es un "
            f"error grande del modelo: con mapas degradados se conserva en el {num(er.pct_orden_referencia, 0)} % de los casos "
            f"({num(era.pct_orden_referencia, 0)} % si además se sortean los azimuts), y el cambio más frecuente es que las "
            f"sesiones 2 y 3 se intercambien. Que la sesión {pu[1]} quede última se cumple en todos los mapas degradados."),
          figura("fig08_estabilidad.png", "Figura 8. Izquierda: área que sube según la pérdida fija. Derecha: resultado con mapas "
                 "degradados.", ANCHO * 0.95)]

    # ---------------------------------------------------------------- 7
    h += [h1("7. Extensión a la red completa de CNT"),
          P(f"Se agregaron los demás sitios LTE de CNT de la zona: {int(ra.sitios)} sitios y {int(ra.celdas)} celdas, a 700 MHz y "
            f"AWS. Hay {sr.sitio.nunique()} sitios con celdas AWS que ningún RFE-1A trae. Antes de barrerlos se comprobó si "
            "importan, simulándolos como si radiaran su máximo en todas las direcciones, que es más de lo que puede dar "
            f"cualquier azimut. Aun así serían el mejor servidor solo en el {num(ra.pct_valle_cota_aws, 2)} % de El Valle y no "
            "cambiarían el nivel de ningún punto. <b>Barrer esos azimuts no cambiaría el resultado</b>, así que se dejaron en "
            "0/120/240°."),
          P(f"El barrido de {BARRIDO} con toda la red alrededor vuelve a dar {ra.azimuts_S1391}°. El kappa con validación cruzada "
            f"es {k2(ra.kappa_nivel_cv)}, sin diferencia demostrable con los dos sitios de El Valle, pero la coincidencia de "
            f"cobertura sube a {num(ra.coincidencia_cobertura_pct_cv)} % "
            f"(+{num(rd.diferencia['coincidencia_cobertura_pct'])} puntos, intervalo de "
            f"{num(rd.ic_inf['coincidencia_cobertura_pct'])} a {num(rd.ic_sup['coincidencia_cobertura_pct'])})."),
          tabla([["Red completa", *cab], ["Con cobertura en A (%)", *[num(rc.cubierto_A_pct[s]) for s in SESIONES]],
                 ["Con cobertura en B (%)", *[num(rc.cubierto_B_pct[s]) for s in SESIONES]],
                 ["Área que sube de nivel (km²)", *[num(rc.sube_de_nivel_km2[s]) for s in SESIONES]],
                 ["Área que sube, por sitio (km²)", *[num(rc.sube_de_nivel_km2_por_sitio[s]) for s in SESIONES]]],
                [7 * cm] + [(ANCHO - 7 * cm) / 4] * 4,
                f"Tabla 10. La mejora es algo menor porque los vecinos ya cubren una parte. El orden por área que sube es "
                f"{o(rc.orden_sube_de_nivel_km2.iloc[0])}; por sitio, {o(rc.orden_sube_de_nivel_km2_por_sitio.iloc[0])}."),
          figura("fig09_red_completa.png", "Figura 9. Comparación B con la red completa de CNT.")]

    # ---------------------------------------------------------------- 8
    h += [h1("8. CNT frente a Claro"),
          tabla([["Solo Python (ITM)", "Claro, 850 MHz", "CNT, 700 MHz"],
                 ["Kappa frente a lo declarado", k2(ca["itm", "kappa_nivel"]), k2(inter.valor["barrido", "kappa_nivel"])],
                 ["Coincidencia de cobertura", f"{num(ca['itm', 'coincidencia_cobertura_pct'])} %",
                  f"{num(inter.valor['barrido', 'coincidencia_cobertura_pct'])} %"],
                 ["Sitios nuevos, sesiones 2 / 3 / 4 / 5", " / ".join(str(int(cb.sitios_nuevos["itm", s])) for s in SESIONES),
                  " / ".join(str(int(B.sitios_nuevos[s])) for s in SESIONES)],
                 ["Área que sube, sesiones 2 / 3 / 4 / 5 (km²)", " / ".join(num(cb.sube_de_nivel_km2["itm", s]) for s in SESIONES),
                  " / ".join(num(B.sube_de_nivel_km2[s]) for s in SESIONES)],
                 ["Orden por área que sube", o(ck["sube_de_nivel_km2", "itm"]), o(ref)],
                 ["Orden por sitio nuevo", o(ck["sube_de_nivel_km2_por_sitio", "itm"]),
                  o(rk["sube_de_nivel_km2_por_sitio", "barrido"])]],
                [7 * cm, 4.9 * cm, ANCHO - 11.9 * cm], "Tabla 11. Los dos análisis lado a lado."),
          P("En las dos operadoras las sesiones 3 y 4 ocupan los dos primeros lugares y la 5 el último. Cambia cuál de las dos "
            "gana. Cada operadora tiene otra red, otros sitios recomendados y otra cantidad de sitios por sesión, así que los "
            "km² no se deben comparar directamente entre operadoras."),
          h1("9. Conclusiones y límites"),
          lista([f"Para CNT la sesión {p1[1]} da la mayor mejora y la {pu[1]} la menor. El resultado no depende de los azimuts de "
                 f"{BARRIDO}.",
                 f"El barrido cumple su objetivo de acercar el mapa a lo declarado, pero no identifica los azimuts físicos. La "
                 f"terna {terna}° es un ajuste, no un dato de la red.",
                 f"Los azimuts de 2020 ({b1.real}°) son una opción mejor sustentada: vienen de un formulario oficial, coinciden con "
                 "la forma de la cobertura declarada y dan un mapa igual de bueno sin ajustar los azimuts. Las tablas 7 y 8 "
                 "incluyen los resultados con ellos.",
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
