"""Reporte en PDF del análisis de Movistar a 700 MHz en El Valle. Primero genera las figuras; las cifras salen de resultados/.

Las frases que afirman un resultado sin mostrar su cifra llevan un assert: si los datos cambian y dejan de ser ciertas, el
reporte no se genera.

Salida: Analisis de Resultados/Operadoras/Movistar/Reporte_Analisis_Movistar.pdf

Uso (con un Python que tenga geopandas, matplotlib y reportlab):
    python "Analisis de Resultados\\Operadoras\\Movistar\\scripts\\reporte_movistar.py"
"""
import math
import re

import numpy as np
import pandas as pd
from PIL import Image as PILImage

import figuras_movistar
from comun_movistar import (BLOQUE_M, METRICAS, MOVISTAR, REC_ALTURA_M, REC_GANANCIA_DBI, REC_POTENCIA_DBM, RES_A, RES_B, RES_C,
                            RES_E, RES_RED, RES_Z, RFE, SESIONES, SITIOS, TRES_SECTORES, base, cl, con_azimuts, pares, red_a,
                            senal, unidades)
import reporte_comun as rp  # noqa: E402  (piezas comunes de los reportes)
from reporte_comun import (A4, ANCHO, E, LINEA, NOMBRE_METRICA, TINTA2, CondPageBreak, Image, KeepTogether,  # noqa: E402
                           Paragraph, SimpleDocTemplate, Spacer, cm, fmt_metrica, k2, num, tabla)

SALIDA = MOVISTAR / "Reporte_Analisis_Movistar.pdf"
# Resultados de las otras dos operadoras, solo para comparar.
CLARO, CNT = MOVISTAR.parent / "Claro" / "resultados", MOVISTAR.parent / "CNT" / "resultados"
TITULO = "Cobertura LTE de Movistar a 700 MHz en El Valle"
FECHA = "8 de diciembre de 2026"
NIVEL = {"alta": "Alta", "media": "Media", "baja": "Baja", "sin": "Sin cobertura"}
LUGAR = {"S2021": "El Valle", "S3017": "Baguanchi", "S3430": "El Aguacate"}
TURI = "S148"


def fijo(t):
    """Espacio duro entre cada cifra y su unidad, para que no queden en líneas distintas."""
    return re.sub(r"(?<=\d) (?=(?:%|km²|km|dBm|dBi|dB|MHz|m)(?!\w))", "\u00a0", t)


def P(t, e="p"):
    return rp.P(fijo(t), e)


def lista(items):
    return rp.lista([fijo(t) for t in items])


def caja(textos):
    return rp.caja([fijo(t) for t in textos])


def figura(nombre, pie, ancho=ANCHO):
    r = figuras_movistar.FIG / nombre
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
    """«6 859 000» con espacios duros; con cuatro cifras no se separa («5562»)."""
    return f"{int(n):,}".replace(",", " " if n >= 10_000 else "")


def o(x):
    """«4 > 3 > 2 > 5» con espacios duros, para que no se parta entre líneas."""
    return x.replace("S", "").replace(" ", " ")


def ic(t, k, *clave):
    """«0,53 [0,44; 0,61]» de una tabla con valor, ic_inf e ic_sup."""
    f = t.loc[(*clave, k)] if clave else t.loc[k]
    return f"{fmt_metrica(k, f.valor)} [{fmt_metrica(k, f.ic_inf)}; {fmt_metrica(k, f.ic_sup)}]"


def pct(x, d=1):
    """Porcentaje; 0 y 100 exactos van sin decimales."""
    return f"{num(x, 0 if x in (0, 100) else d)} %"


def tramo(op, ref, perdida):
    """Pérdidas seguidas, alrededor de la calibrada, que dan el orden de referencia."""
    ok = set(op[op.orden == ref].perdida_db)
    a = b = int(perdida)
    while a - 1 in ok:
        a -= 1
    while b + 1 in ok:
        b += 1
    return a, b


def km(a, b):
    """Distancia en km entre dos filas con lat y lon."""
    return math.hypot((a.lat - b.lat) * 110.57, (a.lon - b.lon) * 111.32 * math.cos(math.radians(a.lat)))


def rumbo(a, b):
    """Rumbo en grados de ``a`` hacia ``b``."""
    return math.degrees(math.atan2((b.lon - a.lon) * math.cos(math.radians(a.lat)), b.lat - a.lat)) % 360


def contenido():
    # ---- datos
    ua, az = red_a(), pd.read_csv(RES_RED / "azimuts_declarados.csv")
    rfe, tres = pd.read_csv(RFE), pd.read_csv(TRES_SECTORES).groupby("codigo").separacion_min_deg.min()
    conf = pd.read_csv(RES_Z / "configuraciones.csv")
    el = conf[conf.elegida].iloc[0]
    sel = pd.read_csv(RES_Z / "seleccion_cv.csv").query("bloque_m == @BLOQUE_M")
    perfil = pd.read_csv(RES_Z / "perfil.csv").set_index(["sitio", "azimut_deg"]).kappa_maximo
    inter = pd.read_csv(RES_A / "intervalos.csv").query("bloque_m == @BLOQUE_M").set_index("metrica")
    niv = pd.read_csv(RES_A / "niveles.csv").set_index("fuente")
    mat = pd.read_csv(RES_A / "matriz.csv", index_col=0)
    sv = pd.read_csv(RES_A / "mejor_servidor.csv")
    serv = sv.groupby("sitio").pct_el_valle.sum().sort_values(ascending=False)
    B = pd.read_csv(RES_B / "resumen.csv").set_index("sesion")
    rk = pd.read_csv(RES_B / "ranking.csv").set_index("metrica").orden
    si = pd.read_csv(RES_B / "sitios.csv").set_index("sitio")
    es = pd.read_csv(RES_E / "resumen.csv")
    eg = es.set_index("grupo")
    azar, eq, modelos, er, era = (eg.loc[x] for x in ("combinaciones al azar", "combinaciones equivalentes", "configuraciones de ITM",
                                                      "error por sitio (2–16 dB)", "error por sitio y azimuts sorteados"))
    op, comb = pd.read_csv(RES_E / "orden_por_perdida.csv"), pd.read_csv(RES_E / "combinaciones.csv")
    red = pd.read_csv(RES_C / "redes.csv").set_index("red")
    rd = pd.read_csv(RES_C / "diferencias.csv").set_index(["red", "metrica"])
    rc = pd.read_csv(RES_C / "resumen_B.csv").set_index(["red", "sesion"])
    sc = pd.read_csv(RES_C / "sitios.csv").set_index("sitio")
    ur = pd.read_csv(RES_RED / "unidades_red.csv")
    turi, fuera = ur[ur.sitio == TURI].iloc[0], ur[~ur.sitio.isin(SITIOS)]
    cai = pd.read_csv(CLARO / "comparacion_A" / "intervalos.csv").set_index(["mapa", "metrica"])
    cb = pd.read_csv(CLARO / "comparacion_B" / "resumen.csv").query("herramienta == 'itm'").set_index("sesion")
    ck = pd.read_csv(CLARO / "comparacion_B" / "ranking.csv").query("herramienta == 'itm'").set_index("metrica").orden
    nai = pd.read_csv(CNT / "comparacion_A" / "intervalos.csv").query("bloque_m == @BLOQUE_M").set_index(["mapa", "metrica"])
    nb = pd.read_csv(CNT / "comparacion_B" / "resumen.csv").query("mapa == 'rfe2020'").set_index("sesion")
    nk = pd.read_csv(CNT / "comparacion_B" / "ranking.csv").query("mapa == 'rfe2020'").set_index("metrica").orden
    nz = pd.read_csv(CNT / "barrido" / "comprobacion.csv")

    ref, por_sitio = rk["sube_de_nivel_km2"], rk["sube_de_nivel_km2_por_sitio"]
    s1, s2, s3, s4 = ref.split(" > ")
    sube = B.sube_de_nivel_km2
    cab = [f"Sesión {s[1]}" for s in SESIONES]
    decl = ua[ua.declarado].set_index("sitio")
    bar = {s: "/".join(f"{a:.0f}" for a in sorted(x.azimut_deg)) for s, x in ua[~ua.declarado].groupby("sitio")}
    n_comb = len(pares(0)) ** len(SITIOS)
    cols = [f"{s}_{x}" for s in SITIOS for x in "BC"]
    estable = (sel[cols] == el[cols].astype(int)).all(axis=1).sum()
    menor = sum(mat.iloc[i, j] for i in range(4) for j in range(4) if j > i)
    mayor = sum(mat.iloc[i, j] for i in range(4) for j in range(4) if j < i)
    p0, p1 = tramo(op, ref, el.perdida_db)
    nuevos = {s: unidades(s).drop_duplicates("sitio") for s in SESIONES}
    lugares = {s: set(x.barrio) for s, x in nuevos.items()}
    extra = si[si.sesiones == s1].iloc[0]                                       # el sitio que solo está en la primera sesión
    primera = 100 * comb.orden_por_sitio.str[:2].value_counts(normalize=True)
    suelo = turi.cota_m - (turi.altura_antena_m - az[(az.sitio == TURI) & az.altura_antena_m.notna()].altura_antena_m.iloc[0])

    # ---- afirmaciones del texto que no llevan cifra
    v7, z7 = az[(az.parroquia == "El Valle") & (az.banda_mhz == 700)], az[az.banda_mhz == 700]
    assert len(v7) == 9 and (v7.azimut_deg.notna() == v7.sector.str.endswith("A")).all() and set(decl.fecha_rfe) == {"2026-02"}
    assert (z7.groupby("sitio").azimut_deg.count() == 1).all() and rfe.fecha.agg(["min", "max"]).tolist() == ["2020-01", "2026-08"]
    assert set(nuevos["S3"].sitio) <= set(nuevos["S4"].sitio) and set(nuevos["S5"].sitio) <= set(nuevos["S2"].sitio)
    assert [len(lugares[s]) for s in SESIONES] == B.sitios_nuevos[SESIONES].tolist() == [3, 2, 4, 1] and len(set.union(*lugares.values())) == 4
    plano = perfil["S3017"][perfil["S3017"] == perfil["S3017"].max()]
    assert set(plano.index) == {260, 320, 330, 340, 350, 0} and el.empatadas == 5 and (el.S3017_B, el.S3017_C) == (260, 340)
    q, V = senal(el.configuracion), base()[0].el_valle.values                   # con S3017-C de 320 a 0°, el mapa es el mismo
    z = [cl.codigo(q.unidades(con_azimuts(ua, {"S3017": (260, c)})).max(axis=0)[V] - el.perdida_db) for c in (320, 330, 340, 350, 0)]
    assert all((x == z[0]).all() for x in z)
    for x in SITIOS:                                                            # en cada sitio, un azimut del barrido hacia Turi
        assert min(abs((a - rumbo(decl.loc[x], turi) + 180) % 360 - 180) for a in ua[(ua.sitio == x) & ~ua.declarado].azimut_deg) < 30
    assert el.configuracion == "mdvar2" and all(                               # en Claro y CNT ganó la misma
        pd.read_csv(x).query("elegida").configuracion.tolist() == ["sin_vertical"]
        for x in (CLARO / "comparacion_A" / "configuraciones_itm.csv", CNT / "configuracion" / "configuraciones.csv"))
    assert mat.where(~np.eye(4, dtype=bool)).stack().idxmax() == ("sin", "media")
    assert rk["cubierto_B_pct"] == rk["media_o_mejor_B_pct"] == ref and B.sitios_nuevos[ref.split(" > ")].tolist() == [4, 3, 2, 1]
    assert por_sitio == " > ".join([s4, s3, s2, s1]) and (si.sesiones == s1).sum() == 1
    assert azar.pct_orden_referencia == eq.pct_orden_referencia == modelos.pct_orden_referencia == 100
    assert comb.orden_por_sitio[~comb.orden_por_sitio.str.endswith(f"> {s1}")].str.endswith(f"> {s1} = {s4}").tolist() == [True]
    assert set(primera.index) == {"S3", "S5"} and all(sube[x] > eq[f"sube_{x}_mediana"] for x in SESIONES)
    assert er.otro_orden_mas_frecuente == era.otro_orden_mas_frecuente == f"{s2} > {s1} > {s3} > {s4}"
    assert sc.drop(SITIOS).llega_pct.idxmax() == TURI and (rc.orden_sube_de_nivel_km2 == ref).all()
    assert all((rc.loc[x].sube_de_nivel_km2 < sube[rc.loc[x].index]).all() for x in red.index if x != "tres_sitios")
    assert rd.resultado["con_turi"].drop("spearman").eq("incluye_0").all() and rd.resultado["con_turi", "spearman"] == "favorece_red_mayor"
    assert rd.resultado["red_completa", "kappa_nivel"] == "favorece_tres_sitios"
    assert ck["sube_de_nivel_km2"].startswith("S3 > S4") and nk["sube_de_nivel_km2"].startswith("S4") and s1 == "S4"
    assert s4 == "S5" and ck["sube_de_nivel_km2"].endswith("S5") and nk["sube_de_nivel_km2"].endswith("S5")

    h = [P(TITULO.replace(" en El", "<br/>en El"), "titulo"),
         P("Lo declarado por Movistar frente a Python (ITM) y mejora con los sitios recomendados por las sesiones 2, 3, 4 y 5",
           "subtitulo"),
         P(f"Reporte de proceso y resultados · {FECHA}", "subtitulo"), Spacer(1, 8),
         caja([
             "<b>Resumen</b>",
             "Se repitió con Movistar el análisis hecho para Claro y CNT, solo con la herramienta en Python (ITM). Movistar tiene "
             "tres sitios LTE en El Valle, los tres con 700 MHz, y de cada uno declara el azimut de un solo sector. Los otros seis "
             f"azimuts se buscaron con un barrido de {miles(n_comb)} combinaciones, y se usó la que más acerca el mapa a lo "
             "declarado.",
             f"<b>Comparación A.</b> El mapa de Python coincide con lo declarado en el nivel del "
             f"{num(inter.valor['coincidencia_nivel_pct'])} % de El Valle (kappa {k2(inter.valor['kappa_nivel'])}) y en si hay o no "
             f"cobertura en el {num(inter.valor['coincidencia_cobertura_pct'])} %. El kappa es parecido al de Claro "
             f"({k2(cai.valor['itm', 'kappa_nivel'])}) y menor que el de CNT ({k2(nai.valor['rfe2020', 'kappa_nivel'])}).",
             f"<b>Comparación B.</b> Por área que sube de nivel el orden es <b>{o(ref)}</b>: "
             + ", ".join(f"{num(sube[x])} km² la sesión {x[1]}" for x in ref.split(" > "))
             + f". Con los sitios de la sesión {s1[1]} la cobertura pasa del {num(B.cubierto_A_pct[s1])} % al "
             f"{num(B.cubierto_B_pct[s1])} % de la parroquia. Es también el orden por número de sitios, porque las cuatro sesiones "
             "recomiendan casi los mismos lugares.",
             "<b>Los azimuts del barrido</b> son un ajuste, no los de las antenas. El orden de las sesiones no depende de ellos: es "
             f"el mismo con las {miles(azar.mapas)} combinaciones de azimuts con que se repitió la comparación. Tampoco cambia al "
             "agregar los sitios de Movistar de fuera de El Valle, aunque la mejora es menor."])]

    # ---------------------------------------------------------------- 1
    h += [h1("1. Planteamiento"),
          P("El objetivo es el mismo que con Claro y CNT: medir cuánto mejora la cobertura de El Valle con los sitios que recomienda "
            "cada sesión. Primero se simula la red actual de Movistar y se compara con la cobertura que la operadora declara "
            "(Comparación A). Con ese mapa y esa configuración se agregan los sitios recomendados para Movistar y se mide la mejora "
            "(Comparación B)."),
          tabla([["", "Claro", "CNT", "Movistar"],
                 ["Herramientas", "Radio Mobile y Python (ITM)", "Python (ITM)", "Python (ITM)"],
                 ["Banda", "850 MHz (881,5 MHz)", "700 MHz (780,5 MHz)", "700 MHz (780,5 MHz)"],
                 ["Sitios en El Valle", "3 (9 sectores)", "2 (6 sectores)", "3 (9 sectores)"],
                 ["Azimuts", "Declarados", "Declarados", "3 declarados y 6 del barrido"],
                 ["Mapa declarado", "Junio de 2026", "Enero de 2025", "Primer semestre de 2026"],
                 ["Sitios recomendados", "16 dBi, 25 m, 43 dBm", "15,2 dBi, 30 m, 45,3 dBm",
                  f"{num(REC_GANANCIA_DBI)} dBi, {num(REC_ALTURA_M, 0)} m, {num(REC_POTENCIA_DBM)} dBm"]],
                [3.4 * cm, 4.5 * cm, 4.3 * cm, ANCHO - 12.2 * cm],
                "Tabla 1. Qué cambia entre las tres operadoras. La grilla (10 000 puntos cada 149 m; 1908 en El Valle), el relieve, "
                "las métricas y los bloques son los mismos. Los sitios recomendados llevan la configuración típica de cada operadora "
                "en la parroquia, con azimuts 0/120/240°.")]

    # ---------------------------------------------------------------- 2
    h += [h1("2. Red de Movistar"), P("2.1 Banda y azimuts declarados", "h2"),
          P("Los tres sitios tienen LTE a 700 y a 1900 MHz. Se usó 700 MHz porque es la única banda con una antena declarada en los "
            "tres y la de mayor alcance."),
          P("Movistar entrega cada mes un formulario RFE-1A con solo las celdas que agrega, modifica o retira. Se leyeron los 80 que "
            "hay de enero de 2020 a agosto de 2026. De las nueve celdas de 700 MHz de El Valle, solo las tres del sector A tienen "
            "azimut; las de B y C no aparecen en ninguno. Pasa lo mismo en toda la zona de estudio: en sus "
            f"{z7.sitio.nunique()} sitios con 700 MHz, Movistar declara un solo sector."),
          tabla([["Sitio", "Cell ID", "Azimut", "Ganancia", "Altura", "Potencia", "Formulario"],
                 *[[f"{x} {LUGAR[x]}", f.cell_id, f"{f.azimut_deg:.0f}°", f"{num(f.ganancia_dbi)} dBi", f"{num(f.altura_antena_m, 0)} m",
                    f"{num(f.potencia_dbm)} dBm", "Febrero de 2026"] for x, f in decl.iterrows()]],
                [4.1 * cm, 2.3 * cm, 1.8 * cm, 2.1 * cm, 1.7 * cm, 2.1 * cm, ANCHO - 14.1 * cm],
                "Tabla 2. Lo que Movistar declara a 700 MHz en El Valle: el sector A de cada sitio. En B y C se supusieron la misma "
                "ganancia, altura y potencia."),
          P("2.2 Sitios recomendados", "h2"),
          P("Cada sesión recomienda sitios para Movistar en toda la zona de estudio. En los Escenarios B entran los que caen en El "
            "Valle, como con Claro y CNT."),
          figura("fig01_zona.png", "Figura 1. Izquierda: lo declarado por Movistar y sus tres sitios, con el único azimut declarado de "
                 "cada uno. Derecha: los sitios recomendados para Movistar en El Valle. Dos estrellas, una sobre la otra, marcan un mismo "
                 "sitio que recomiendan dos sesiones.", ANCHO * 0.92),
          tabla([["Escenario", "Sitios nuevos", "Celdas recomendadas (barrio más cercano)"],
                 *[[f"B sesión {x[1]}", len(nuevos[x]), "; ".join(f"{f.sitio[1:]} ({f.barrio})" for f in nuevos[x].itertuples())]
                   for x in SESIONES]], [2.8 * cm, 2.7 * cm, ANCHO - 5.5 * cm],
                "Tabla 3. Sitios de sitios_recomendados_movistar.csv de cada sesión que caen en El Valle."),
          P("Las sesiones recomiendan casi los mismos lugares. Los dos sitios de la 3 están también en la 4, y el de la 5 está en la 2. "
            f"Además, los dos de San Miguel están a {num(km(si.loc['R20264'], si.loc['R20417']))} km uno del otro, y los dos de Pucacruz, a "
            f"{num(km(si.loc['R24973'], si.loc['R24987']))} km. En la práctica son cuatro lugares: la sesión 4 los usa todos; la 2, tres; "
            "la 3, dos, y la 5, uno.")]

    # ---------------------------------------------------------------- 3
    sinv = conf.set_index("configuracion").loc["sin_vertical"]
    h += [h1("3. Barrido de los azimuts que faltan"),
          P("Con el sector A de cada sitio fijo en su azimut declarado, se probaron todas las combinaciones de los otros seis cada 10°, "
            f"con al menos 60° entre sectores vecinos: {len(pares(0))} parejas por sitio y {miles(n_comb)} combinaciones. Esa separación "
            f"es la habitual de Movistar: la cumplen {(tres >= 60).sum()} de los {len(tres)} sitios del país donde declara los tres "
            "azimuts. Con cada combinación se probaron las pérdidas fijas de 0 a 100 dB, y gana la que da el mayor kappa de nivel frente "
            "a lo declarado en El Valle, la regla con que se calibraron Claro y CNT. Todo se repitió con las seis configuraciones de ITM."),
          P("Como los azimuts se eligen mirando lo declarado, ese kappa es optimista. Por eso la configuración se elige con validación "
            "cruzada: cada bloque de 1 km se evalúa con el barrido completo hecho sin él."),
          tabla([["Configuración de ITM", *[f"{x}<br/>B y C" for x in SITIOS], "Pérdida", "Kappa del ajuste", "Kappa, validación cruzada"],
                 *[[("<b>%s</b>" if f["elegida"] else "%s") % f["nombre"].split(" (")[0],
                    *["/".join(map(str, sorted((f[f"{x}_B"], f[f"{x}_C"])))) + "°" for x in SITIOS], f"{f['perdida_db']} dB",
                    num(f["kappa_nivel_ajuste"], 3), num(f["kappa_nivel_cv"], 3)] for f in conf.to_dict("records")]],
                [5 * cm, 1.95 * cm, 1.95 * cm, 1.95 * cm, 1.65 * cm, 1.8 * cm, ANCHO - 14.3 * cm],
                "Tabla 4. Azimuts que da el barrido con cada configuración. En negrita, la elegida."),
          P(f"Ganan <b>{bar['S2021']}° en S2021, {bar['S3017']}° en S3017 y {bar['S3430']}° en S3430</b>, con {el.perdida_db:.0f} dB de "
            f"pérdida. La elección es estable: sale en {estable} de los {len(sel)} barridos de la validación cruzada. En S3017 el sector C "
            "puede apuntar a cualquier lado entre 320° y 0° sin que cambie el nivel de ningún punto de El Valle; se dejó en 340°, que "
            "reparte mejor los sectores."),
          P("La configuración elegida es la ajustada en modo móvil. En Claro y CNT ganó la que no usa el diagrama vertical. Aquí esa se "
            f"ajusta mejor (kappa {num(sinv.kappa_nivel_ajuste, 3)}), pero en los bloques que no vio baja a {num(sinv.kappa_nivel_cv, 3)}."),
          figura("fig02_barrido.png", "Figura 2. Mejor kappa que se puede lograr con el sector B o C apuntando a cada azimut. Donde la curva "
                 "es plana, lo declarado casi no informa sobre ese azimut."),
          P("Estos azimuts acercan el mapa a lo declarado, pero <b>no se deben presentar como los de las antenas</b>. Con CNT, que sí tiene "
            f"azimuts declarados con qué comparar, un barrido como este se equivocó en {num(nz.error_medio_deg[0], 0)}° y "
            f"{num(nz.error_medio_deg[1], 0)}° por sector, y unos azimuts al azar se equivocan en {num(nz.error_azar_deg[0], 0)}° y "
            f"{num(nz.error_azar_deg[1], 0)}°. Además, en los tres sitios uno de los azimuts del barrido queda a menos de 30° de la dirección "
            f"de {TURI} Turi, un sitio de fuera que no está en esta simulación. Es posible que así compense la señal que falta (sección 7).")]

    # ---------------------------------------------------------------- 4
    h += [h1("4. Comparación A: Python frente a lo declarado"),
          figura("fig03_mapas_A.png", "Figura 3. Cobertura declarada, mapa de Python y diferencia de nivel entre los dos. La coincidencia "
                 "del mapa es algo mayor que la de la tabla 5 porque ahí cada bloque se evalúa con el barrido hecho sin él."),
          tabla([["Métrica", "Movistar, 700 MHz", "Claro, 850 MHz", "CNT, 700 MHz"],
                 *[[NOMBRE_METRICA[m], ic(inter, m), ic(cai, m, "itm"), ic(nai, m, "rfe2020")] for m in METRICAS]],
                [5.2 * cm, 4 * cm, 3.8 * cm, ANCHO - 13 * cm],
                "Tabla 5. Parecido de los mapas de Python con lo declarado en El Valle, con intervalos del 95 % (validación cruzada, "
                "bloques de 1 km)."),
          P("El acuerdo es parecido al de Claro y menor que el de CNT. Los dos mapas cubren casi lo mismo: Python, el "
            f"{num(niv.cubierto['python'])} % de la parroquia, y lo declarado, el {num(niv.cubierto['declarado'])} %. Las diferencias van "
            f"en los dos sentidos: Python da un nivel más bajo en el {num(menor)} % de El Valle y uno más alto en el {num(mayor)} %. El caso "
            f"más frecuente son zonas sin cobertura declarada donde Python da nivel medio ({num(mat.loc['sin', 'media'])} %)."),
          tabla([["Declarado \\ Python", *NIVEL.values(), "Total declarado"],
                 *[[NIVEL[f], *[("<b>%s</b>" if f == c else "%s") % num(mat.loc[f, c]) for c in NIVEL], num(niv.loc["declarado", f])]
                   for f in NIVEL],
                 ["Total Python", *[num(niv.loc["python", c]) for c in NIVEL], "100,0"]],
                [3.8 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 3 * cm, ANCHO - 13.4 * cm],
                "Tabla 6. Nivel declarado y nivel de Python (% de El Valle). En negrita, donde coinciden."),
          P(f"Según el mapa, {serv.index[0]} es el mejor servidor en el {num(serv.iloc[0], 0)} % de El Valle, {serv.index[1]} en el "
            f"{num(serv.iloc[1], 0)} % y {serv.index[2]} en el {num(serv.iloc[2], 0)} %. El sector A de S2021, cuyo azimut sí está "
            f"declarado, sirve él solo el {num(sv.set_index('unidad').pct_el_valle['S2021 7A'], 0)} %.")]

    # ---------------------------------------------------------------- 5
    def fila(t, k):
        return [t, *[num(B[k][x]) for x in SESIONES]]

    h += [h1("5. Comparación B: sitios recomendados"),
          P("Cada Escenario B es el mapa de A más los sitios recomendados por una sesión, con la misma configuración y la misma "
            "pérdida. La diferencia entre B y A se debe solo a los sitios nuevos."),
          tabla([["", *cab], ["Sitios nuevos", *[int(B.sitios_nuevos[x]) for x in SESIONES]],
                 fila("Con cobertura en A (%)", "cubierto_A_pct"), fila("Con cobertura en B (%)", "cubierto_B_pct"),
                 fila("Área que gana cobertura (km²)", "cubierto_gana_km2"),
                 fila("Nivel medio o mejor en A (%)", "media_o_mejor_A_pct"),
                 fila("Nivel medio o mejor en B (%)", "media_o_mejor_B_pct"),
                 ["<b>Área que sube de nivel (km²)</b>", *[f"<b>{num(sube[x])}</b>" for x in SESIONES]],
                 fila("Área que sube, por sitio (km²)", "sube_de_nivel_km2_por_sitio"),
                 fila("Mejora media de la RSRP (dB)", "mejora_media_db")],
                [7 * cm] + [(ANCHO - 7 * cm) / 4] * 4, "Tabla 7. Comparación B en El Valle (42,3 km²)."),
          P(f"El orden por área que sube de nivel es <b>{o(ref)}</b>, y es el mismo por cobertura total y por área con nivel medio o "
            f"mejor. Coincide con el número de sitios de cada sesión. Las sesiones {s1[1]} y {s2[1]} quedan muy cerca ({num(sube[s1])} y "
            f"{num(sube[s2])} km²), aunque la {s1[1]} usa un sitio más: el de {extra.barrio}, que agrega solo "
            f"{num(extra.agrega_a_la_sesion_km2)} km² a lo que ya mejoran los otros tres."),
          P(f"Por sitio nuevo el orden se invierte, {o(por_sitio)}, porque parte de lo que cubre cada sitio adicional ya lo cubren los "
            "demás. Este segundo orden es menos firme (sección 6)."),
          figura("fig04_escenarios.png", "Figura 4. Arriba, la cobertura de A y de cada B, con la parte de El Valle que queda cubierta. "
                 "Abajo, dónde sube de nivel.", ANCHO * 0.92),
          figura("fig05_ganancia.png", "Figura 5. Mejora por sesión. La línea negra es el rango que tendría con otros azimuts que lo "
                 "declarado no permite descartar (sección 6)."),
          tabla([["Sitio", "Barrio más cercano", "Sesiones", "Área que sube él solo (km²)", "Lo que agrega a los demás (km²)"],
                 *[[x[1:], f.barrio, f.sesiones.replace("S", "").replace(" ", " y "), num(f.sube_de_nivel_km2),
                    f"{num(f.agrega_a_la_sesion_km2)} (sesión {f.sesion_mayor[1]})"] for x, f in si.iterrows()]],
                [2 * cm, 3.8 * cm, 2.3 * cm, 4.2 * cm, ANCHO - 12.3 * cm],
                "Tabla 8. Aporte de cada sitio recomendado. La última columna es el área que dejaría de subir si se quitara el sitio de "
                "su sesión (de la que tiene más sitios, si está en dos).")]

    # ---------------------------------------------------------------- 6
    h += [h1("6. ¿Cambia el resultado con otros azimuts?"),
          P(f"Como los azimuts de B y C no se conocen, la Comparación B se repitió con {miles(azar.mapas)} combinaciones tomadas al azar "
            f"de las {miles(n_comb)}, cada una con su propia pérdida. <b>El orden {o(ref)} sale en todas.</b> Entre ellas hay {eq.mapas} "
            "cuyo kappa no se distingue del de la ganadora (el intervalo del 95 % de la diferencia incluye el 0). Son las que lo "
            "declarado no permite descartar, y dan el margen de los km²:"),
          tabla([["Área que sube de nivel (km²)", *cab], ["<b>Azimuts del barrido</b>", *[f"<b>{num(sube[x])}</b>" for x in SESIONES]],
                 ["Combinaciones equivalentes: mediana", *[num(eq[f"sube_{x}_mediana"]) for x in SESIONES]],
                 ["Combinaciones equivalentes: rango del 95 %",
                  *[f"{num(eq[f'sube_{x}_p2_5'])} a {num(eq[f'sube_{x}_p97_5'])}" for x in SESIONES]]],
                [7 * cm] + [(ANCHO - 7 * cm) / 4] * 4,
                "Tabla 9. Los km² del análisis están en la parte alta de lo que es posible con otros azimuts."),
          P(f"El orden por sitio nuevo sí depende de los azimuts. La sesión {por_sitio[-1]} queda última en todas las combinaciones (en una, "
            f"empatada con la {s4[1]}), pero la primera es la 3 en el {num(primera['S3'], 0)} % y la 5 en el {num(primera['S5'], 0)} %."),
          P("También se cambió lo demás que no se conoce con certeza: la configuración de ITM, la pérdida y la calidad del mapa. Los mapas "
            "degradados siguen el procedimiento de Claro: un error por sitio que varía suavemente en el espacio, de 2 a 16 dB, con 30 "
            "repeticiones por nivel."),
          tabla([["Qué cambia", "Mapas", f"Orden {o(ref)}", f"Sesión {s1[1]} primera", f"Sesión {s4[1]} última"],
                 *[[("Azimuts: " + f.grupo if f.grupo.startswith("combinaciones") else f.grupo[0].upper() + f.grupo[1:]), miles(f.mapas),
                    *[pct(x) for x in (f.pct_orden_referencia, f.pct_misma_primera, f.pct_misma_ultima)]] for f in es.itertuples()]],
                [6.9 * cm, 1.7 * cm, 3.2 * cm, 2.5 * cm, ANCHO - 14.3 * cm],
                "Tabla 10. Porcentaje de mapas que conservan cada resultado."),
          P(f"El orden es el mismo con las seis configuraciones de ITM, cada una con su propio barrido, y con pérdidas de {p0} a {p1} dB, "
            f"alrededor de los {el.perdida_db:.0f} calibrados. Lo que más lo altera es un error grande del modelo: con mapas degradados se "
            f"conserva en el {num(er.pct_orden_referencia, 0)} % de los casos ({num(era.pct_orden_referencia, 0)} % si además se sortean los "
            f"azimuts). El cambio más frecuente es que las sesiones {s1[1]} y {s2[1]} se intercambien, porque están muy cerca."),
          figura("fig06_estabilidad.png", "Figura 6. Izquierda: área que sube según la pérdida fija. Derecha: resultado con mapas "
                 "degradados.", ANCHO * 0.95)]

    # ---------------------------------------------------------------- 7
    sup = fuera[fuera.azimut == "supuesto"]
    nombre_red = {"tres_sitios": "<b>Los tres sitios de El Valle (análisis)</b>", "con_turi": f"Los tres y {TURI} Turi",
                  "red_completa": "Red completa", "solo_declarados": "Red completa, sin los azimuts supuestos",
                  "cota_superior": "Red completa, con ellos al máximo"}
    h += [h1("7. Sitios de fuera de El Valle"),
          P("La comparación principal usa solo los sitios de dentro de la parroquia, como con Claro y CNT, pero la señal de otros también "
            f"entra. El que más llega es {TURI} Turi, a {num(sc.distancia_m[TURI], 0)} m del límite y con LTE solo a 1900 MHz: por sí solo "
            f"alcanza el {num(sc.llega_pct[TURI], 0)} % de la parroquia. Para simularlo hubo que corregir su altura. Sus coordenadas caen en la "
            f"ladera del cerro ({num(suelo, 0)} m en el relieve), pero el catastro le da la cota de la cima ({num(turi.cota_m, 0)} m). Con las "
            "coordenadas tal cual, el propio cerro le taparía El Valle. Se usó la cota del catastro."),
          P(f"Las dos comparaciones se repitieron con Turi y con toda la red de la zona ({red.sitios['red_completa']} sitios a 700 y "
            "1900 MHz). No se repitió el barrido: los tres sitios conservan sus azimuts y solo se vuelve a calibrar la pérdida. De los "
            f"{len(fuera)} sectores de fuera, {len(sup)} no tienen azimut declarado y llevan uno supuesto. Para saber si eso importa se "
            "probaron los dos extremos: quitarlos, y dejarlos radiar su máximo en todas las direcciones."),
          tabla([["Red", "Sitios", "Pérdida", "A: kappa", "A: coincidencia de cobertura", "B: área que sube (km²), sesiones 2 / 3 / 4 / 5"],
                 *[[nombre_red[x], f"{f.sitios:.0f}", f"{f.perdida_db:.0f} dB", k2(f.kappa_nivel_cv),
                    f"{num(f.coincidencia_cobertura_pct_cv)} %", " / ".join(num(rc.sube_de_nivel_km2[x, y]) for y in SESIONES)]
                   for x, f in red.iterrows()]],
                [5.2 * cm, 1.4 * cm, 1.6 * cm, 1.6 * cm, 2.7 * cm, ANCHO - 12.5 * cm],
                f"Tabla 11. Las dos comparaciones con cada red. El orden por área que sube es {o(ref)} en todas."),
          P(f"Con Turi el mapa se parece a lo declarado tanto como sin él: el kappa es {k2(red.kappa_nivel_cv['con_turi'])} y la única "
            f"métrica que mejora con claridad es Spearman (de {k2(red.spearman_cv['tres_sitios'])} a {k2(red.spearman_cv['con_turi'])}). Con "
            f"la red completa se parece menos, porque Python cubre el {num(red.cubierto_pct['red_completa'], 0)} % de la parroquia y Movistar "
            f"declara el {num(niv.cubierto['declarado'], 0)} %. En todos los casos la mejora es menor que en el análisis, porque los "
            "vecinos ya cubren una parte. <b>El orden de las sesiones no cambia en ninguno.</b>"),
          figura("fig07_red_completa.png", "Figura 7. Comparación B con la red completa de Movistar.")]

    # ---------------------------------------------------------------- 8 y 9
    def barra(t, d=1):
        return " / ".join(num(t[x], d) for x in SESIONES)

    h += [CondPageBreak(9 * cm), h1("8. Las tres operadoras"),
          tabla([["Solo Python (ITM)", "Claro, 850 MHz", "CNT, 700 MHz", "Movistar, 700 MHz"],
                 ["Con cobertura en A", *[f"{num(t.cubierto_A_pct[s1])} %" for t in (cb, nb, B)]],
                 ["Sitios nuevos,<br/>sesiones 2 / 3 / 4 / 5", *[barra(t.sitios_nuevos, 0) for t in (cb, nb, B)]],
                 ["Área que sube (km²),<br/>sesiones 2 / 3 / 4 / 5", *[barra(t.sube_de_nivel_km2) for t in (cb, nb, B)]],
                 ["Orden por área que sube", *[o(t["sube_de_nivel_km2"]) for t in (ck, nk, rk)]],
                 ["Orden por sitio nuevo", *[o(t["sube_de_nivel_km2_por_sitio"]) for t in (ck, nk, rk)]]],
                [5 * cm, 3.9 * cm, 3.9 * cm, ANCHO - 12.8 * cm], "Tabla 12. La Comparación B de las tres operadoras."),
          P("En las tres la sesión 5 queda última por área que sube, y la 4 está entre las dos primeras: gana en CNT y en Movistar, y es "
            "segunda en Claro. Cada operadora tiene otra red, otros sitios recomendados y otra cantidad de sitios por sesión, así que los "
            "km² no se deben comparar directamente entre operadoras."),
          h1("9. Conclusiones y límites"),
          lista([f"Para Movistar la sesión {s1[1]} da la mayor mejora y la {s4[1]}, la menor. La {s1[1]} y la {s2[1]} quedan muy cerca, y la "
                 f"{s2[1]} lo logra con un sitio menos.",
                 "Las sesiones recomiendan casi los mismos cuatro lugares. Con Movistar, compararlas es sobre todo comparar cuántos de esos "
                 "lugares usa cada una.",
                 "Seis de los nueve azimuts son un ajuste; los reales solo los puede dar Movistar. El orden de las sesiones no depende de "
                 f"ellos, pero los km² sí: los de la sesión {s1[1]} irían de {num(eq[f'sube_{s1}_p2_5'])} a {num(eq[f'sube_{s1}_p97_5'])}.",
                 f"La comparación principal no incluye {TURI} Turi, y el barrido puede haber orientado sectores hacia allí para compensarlo. "
                 f"Con Turi el orden es el mismo, pero la mejora baja: de {num(sube[s1])} a "
                 f"{num(rc.sube_de_nivel_km2['con_turi', s1])} km² en la sesión {s1[1]}.",
                 "La ganancia, la altura y la potencia de los sectores B y C se suponen iguales a las del A.",
                 "Solo se usa la herramienta en Python, sin Radio Mobile. Su acuerdo con Radio Mobile se comprobó con Claro a 850 MHz, no con "
                 "Movistar a 700 MHz.",
                 "Los azimuts, la altura y la potencia de los sitios recomendados son supuestos, iguales en las cuatro sesiones. Solo se "
                 "simulan los recomendados dentro de El Valle, como con Claro y CNT.",
                 "No hay mediciones de campo: lo declarado es también el resultado de un modelo, el de Movistar."])]
    return h


def main():
    figuras_movistar.main()
    SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm, topMargin=2 * cm,
                      bottomMargin=2.2 * cm, title=TITULO, author="Análisis de resultados").build(
        contenido(), onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"PDF: {SALIDA}")


if __name__ == "__main__":
    main()
