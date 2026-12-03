"""Reporte en PDF del análisis con la red LTE completa de Claro.

Genera las figuras (figuras_red.py) y arma el PDF con el mismo estilo del reporte de la Comparación A y B
(reutiliza sus estilos y funciones de AnalisisResultados/scripts/reporte_pdf.py). Las cifras se leen de los
CSV de red_completa/resultados/.

Uso (desde la raíz del repositorio, con el Python del sistema, que tiene reportlab):
    python AnalisisResultados\\red_completa\\scripts\\reporte_red.py
"""
import json

import geopandas as gpd
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Spacer

from red import (ANALISIS, FIG, MARGEN_KM, NOMBRE_BANDA, REPORTE, RES_A, RES_B, RES_E, RES_RED, RES_SIM,
                 comun as C)
import figuras_red
import reporte_pdf as rp

rp.FIG = FIG
P, lista, figura, tabla, caja, num, k2 = rp.P, rp.lista, rp.figura, rp.tabla, rp.caja, rp.num, rp.k2
ANCHO = rp.ANCHO
NOMBRE_MAPA = figuras_red.NOMBRE_MAPA
NOMBRE_ESC = rp.NOMBRE_ESC
METRICAS = {"coincidencia_nivel_pct": "Coincidencia de nivel (%)", "kappa_nivel": "Kappa de nivel",
            "kappa_ponderado": "Kappa ponderado", "coincidencia_cobertura_pct": "Coincidencia de cobertura (%)",
            "spearman": "Spearman"}
SENTIDO = {"favorece_red_completa": "a favor de la red completa", "favorece_700": "a favor de 700 MHz",
           "incluye_0": "cruza el 0"}


def pie_pagina(c, doc):
    c.saveState()
    c.setFont("DV", 7.5)
    c.setFillColor(rp.TINTA2)
    c.drawString(2.1 * cm, 1.2 * cm, "Red LTE completa de Claro: Comparación A y B con Python (ITM), El Valle")
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.setStrokeColor(rp.LINEA)
    c.line(2.1 * cm, 1.5 * cm, A4[0] - 2.1 * cm, 1.5 * cm)
    c.restoreState()


def contenido():
    sitios = pd.read_csv(RES_RED / "sitios.csv")
    ua = pd.read_csv(RES_RED / "unidades_A.csv")
    sin_rfe = pd.read_csv(RES_RED / "celdas_sin_rfe.csv")
    par = json.loads((RES_SIM / "parametros.json").read_text(encoding="utf-8"))
    cal = pd.read_csv(RES_A / "calibracion.csv").set_index("mapa").perdida_db
    res = pd.read_csv(RES_A / "resumen.csv")
    inter = pd.read_csv(RES_A / "intervalos.csv")
    difs = pd.read_csv(RES_A / "diferencias.csv")
    ver = pd.read_csv(RES_A / "veredicto.csv")
    banda = pd.read_csv(RES_A / "banda_mejor_servidor.csv")
    sit_mejor = pd.read_csv(RES_A / "sitio_mejor_servidor.csv", index_col=0).pct_el_valle
    rb = pd.read_csv(RES_B / "resumen.csv").set_index("sesion")
    f7 = pd.read_csv(RES_B / "frente_a_700.csv")
    mapas = pd.read_csv(RES_E / "mapas.csv")
    tramos = pd.read_csv(RES_E / "tramos.csv")
    orp = pd.read_csv(RES_E / "orden_por_perdida.csv")

    r = {(f.mapa, f.zona): f for f in res.itertuples()}
    iv = {(f.zona, f.mapa, f.metrica): f for f in inter.itertuples()}
    princ = ver[ver.principal].set_index("comparacion")
    v_itm, v_rm = princ.loc["red_completa − itm_700"], princ.loc["red_completa − rm_700"]
    d1 = difs[(difs.zona == "el_valle") & (difs.bloque_m == 1000)].set_index(["comparacion", "metrica"])
    k = {m: iv["el_valle", m, "kappa_nivel"].valor for m in NOMBRE_MAPA}
    cob = {m: iv["el_valle", m, "coincidencia_cobertura_pct"].valor for m in NOMBRE_MAPA}
    bv = banda[banda.zona == "el_valle"].set_index("banda_mhz").pct
    orden_rc = rb.orden_sube.iloc[0]
    sin_err = mapas[mapas.error_db == 0].set_index("mapa")
    rc = mapas[mapas.mapa.str.startswith("red_completa")]
    t_bajo, t_alto = tramos.iloc[0], tramos.iloc[-1]
    n_dentro = int(sitios.dentro_grilla.sum())
    por_banda = ua.banda_mhz.value_counts()
    fs = {s: f7[(f7.metrica == "sube_de_nivel_km2") & (f7.sesion == s)].iloc[0] for s in C.SESIONES}
    deg = mapas[mapas.error_db > 0]
    pct_s2 = 100 * deg.s2_ultima.mean()
    pct_s3s4 = 100 * (deg.sube_S3_km2 > deg.sube_S4_km2).mean()
    orp["g"] = (orp.orden != orp.orden.shift()).cumsum()
    tramos_o = orp.groupby("g").agg(orden=("orden", "first"), desde=("perdida_db", "min"), hasta=("perdida_db", "max"))
    en_cal = tramos_o[(tramos_o.desde <= cal["red_completa"]) & (tramos_o.hasta >= cal["red_completa"])].iloc[0]
    pts = gpd.read_file(RES_A / "puntos_A.gpkg")
    pv = pts[pts.el_valle]
    med = {m: pv.groupby("declarado")[f"rsrp_{m}"].median() for m in ("red_completa", "itm_700")}
    rango = {m: med[m]["alta"] - med[m]["sin"] for m in med}
    s340 = sit_mejor.get("S340", 0)

    h = [P("Red LTE completa de Claro: Comparación A y B con Python (ITM)", "titulo"),
         P("Cobertura LTE total de Claro en El Valle, con todas las bandas y todos los sitios cuya señal llega a "
           "la zona, frente a la red de 700 MHz con dos sitios", "subtitulo"),
         P(f"Reporte de proceso y resultados · {rp.FECHA}", "subtitulo"), Spacer(1, 8)]
    h += [caja([
        "<b>Resumen</b>",
        f"El análisis anterior simulaba solo las dos torres de Claro con 700 MHz en El Valle, mientras que lo "
        f"declarado incluye todas las torres y bandas. Aquí se simula con Python la red LTE completa de Claro: "
        f"{len(sitios)} sitios ({n_dentro} dentro de la grilla y el resto hasta {MARGEN_KM} km fuera) y "
        f"{len(ua)} celdas en 700, 850, 1900 MHz y AWS, con los datos oficiales del RFE-1A de junio de 2026.",
        f"<b>Comparación A.</b> En El Valle, con validación cruzada, la red completa tiene kappa "
        f"{k2(k['red_completa'])} frente a {k2(k['itm_700'])} de Python con 700 MHz y {k2(k['rm_700'])} de Radio "
        f"Mobile, y coincidencia de cobertura de {num(cob['red_completa'])} % frente a {num(cob['itm_700'])} % y "
        f"{num(cob['rm_700'])} %. Con la regla de decisión: frente a Python 700 MHz, <b>{v_itm.veredicto}</b>; "
        f"frente a Radio Mobile, <b>{v_rm.veredicto}</b>. La red completa no se parece más a lo declarado: "
        f"sitios altos y lejanos, como S340 en Turi, llenan de señal zonas que Claro declara débiles, y una sola "
        f"pérdida fija ya no separa bien los niveles.",
        f"<b>Comparación B.</b> Con la red completa, el área de El Valle que sube de nivel es "
        f"{num(rb.loc['S2', 'sube_de_nivel_km2'])}, {num(rb.loc['S3', 'sube_de_nivel_km2'])} y "
        f"{num(rb.loc['S4', 'sube_de_nivel_km2'])} km² en las sesiones 2, 3 y 4 (con 700 MHz: "
        f"{num(fs['S2'].itm_700)}, {num(fs['S3'].itm_700)} y {num(fs['S4'].itm_700)} km²). El orden es "
        f"{orden_rc}.",
        f"<b>Estabilidad.</b> Con {len(deg)} mapas degradados de la red completa, la sesión 2 queda última en el "
        f"{num(pct_s2, 0)} %, pero la sesión 3 supera a la 4 solo en el {num(pct_s3s4, 0)} %: con la red completa "
        f"la diferencia entre las sesiones 3 y 4 es pequeña y no se puede dar por segura.",
        "<b>Por qué no con Radio Mobile.</b> Con la red completa harían falta cientos de corridas manuales y un "
        "mapa de otro tamaño (sección 3). Python ya reprodujo a Radio Mobile en la red de 700 MHz, así que se "
        "usa solo Python.",
    ])]

    # 1. planteamiento
    h += [P("1. Por qué la red completa", "h1"),
          P("La cobertura declarada por Claro es la de todas sus torres y bandas LTE. El Escenario A del análisis "
            "anterior tenía solo S1394 y S2680 en 700 MHz. Por eso la comparación con lo declarado se limitaba a "
            "la zona servida por esas dos torres, y fuera de ella (por ejemplo, cerca de S3825, que no tiene 700 "
            "MHz) la simulación estaba incompleta."),
          P("Con la red completa la simulación incluye las mismas torres y bandas que lo declarado, así que se "
            "puede comparar en todo El Valle. Esto cambia también la pregunta de la Comparación B: ya no es cuánto "
            "mejora la cobertura de 700 MHz, sino cuánto mejora la <b>cobertura LTE total de Claro</b>. Un sitio "
            "recomendado solo suma donde supera a todo lo que ya existe, en cualquier banda."),
          lista(["<b>Comparación A:</b> ¿la red completa se parece más a lo declarado que la red de 700 MHz?",
                 "<b>Comparación B:</b> ¿cuánto mejora la cobertura LTE total con los sitios de cada sesión, y en "
                 "qué orden quedan?",
                 "<b>Estabilidad:</b> ¿el orden y la mejora se mantienen con mapas de distinta calidad?"])]

    # 2. red
    filas = [["Banda", "Frecuencia de cálculo", "Celdas en A"]]
    for b in sorted(NOMBRE_BANDA):
        filas.append([NOMBRE_BANDA[b], f"{num(par['frecuencia_mhz_por_banda'][str(b)])} MHz", f"{por_banda.get(b, 0)}"])
    filas.append(["Total", "", f"{len(ua)}"])
    h += [P("2. La red", "h1"),
          P(f"Se leyeron los formularios oficiales de CONECEL de junio de 2026: estructuras (RNE-1A), celdas LTE en "
            f"operación (SMA-RT-008.2) y parámetros de cada celda (RFE-1A: azimut, ganancia, altura base-antena y "
            f"potencia). Se tomaron los sitios dentro de la grilla común o hasta {MARGEN_KM} km fuera, porque su "
            f"señal puede llegar a El Valle. {len(sin_rfe)} celdas en operación no tienen datos en el RFE-1A y "
            f"quedan fuera. Los datos de S1394, S2680 y S3825 coinciden con la página oficial de Notion."),
          figura("fig01_red.png",
                 f"Figura 1. Sitios LTE de Claro del Escenario A ({len(sitios)}). Triángulos: S1394 y S2680, los dos "
                 "sitios de la red de 700 MHz. Puntos llenos: otros sitios con 700 MHz; vacíos: sitios sin 700 MHz. "
                 "Línea punteada: la grilla común.", ANCHO * 0.8),
          tabla(filas, [5 * cm, 4.5 * cm, 3 * cm], "Tabla 1. Celdas del Escenario A por banda."),
          P("2.1 Supuestos", "h2"),
          lista(["<b>Frecuencia:</b> el centro del enlace de bajada de cada banda (tabla 1).",
                 "<b>Ancho de banda:</b> 10 MHz (600 subportadoras) en todas las bandas. El RFE-1A no lo informa. "
                 "Con 43 dBm por celda, la potencia por subportadora es 15,2 dBm. Si una banda tuviera 20 MHz, su "
                 "RSRP sería 3 dB menor.",
                 "<b>Propagación:</b> la configuración de Python elegida con la red de 700 MHz (clima 2, modo "
                 "móvil, 50 % de tiempo, ubicaciones y situaciones), el mismo relieve y los mismos puntos.",
                 "<b>Antena:</b> diagrama horizontal 3GPP de 65° en todas las celdas, sin diagrama vertical, con "
                 "la ganancia de cada una (la AAU de S1394 en AWS y 1900 tiene 21,2 dBi).",
                 "<b>S3825:</b> se usa la altura base-antena declarada (46,5 m), aunque es mayor que la estructura "
                 "(36 m); la página oficial advierte que puede ser un error de digitación.",
                 "<b>Escenarios B:</b> la red completa más los sectores de los sitios recomendados, con la misma "
                 "configuración que en Radio Mobile (700 MHz, 3 sectores, 16 dBi, 25 m, 43 dBm).",
                 "<b>Calibración:</b> la misma regla (pérdida fija de 0 a 100 dB con el mayor kappa de nivel), "
                 "ahora en El Valle, donde con la red completa ya no faltan sitios."])]

    # 3. justificación Radio Mobile
    n_bandas = {b: int(por_banda.get(b, 0)) for b in sorted(NOMBRE_BANDA)}
    archivos = sum(-(-n // 50) for n in n_bandas.values())
    h += [P("3. Por qué no se hizo con Radio Mobile", "h1"),
          P("En el análisis de 700 MHz cada escenario se calculó a mano en Radio Mobile: abrir la red, configurar "
            "la cobertura combinada, elegir las unidades y exportar la grilla. Con la red completa ese trabajo deja "
            "de ser práctico, por cuatro razones:"),
          lista([f"<b>Una red de Radio Mobile tiene un solo rango de frecuencias.</b> Las cuatro bandas necesitan "
                 f"cuatro redes por escenario, y la cobertura de cada una se calcula por separado. El mejor servidor "
                 f"entre bandas habría que combinarlo después fuera de Radio Mobile.",
                 f"<b>El archivo de red tiene espacio para 50 unidades.</b> El .net que guarda la versión usada "
                 f"(plantilla de <i>Metodologia/RadioMobile</i>) reserva 50 unidades y 25 redes, y cada sector es "
                 f"una unidad. Por banda hay {n_bandas[700]}, {n_bandas[850]}, {n_bandas[1900]} y {n_bandas[1700]} "
                 f"celdas (700, 850, 1900 y AWS). Repartidas en archivos de 50 unidades serían unos {archivos} "
                 f"archivos por escenario y unas {4 * archivos} coberturas manuales para A y los tres B.",
                 f"<b>El mapa de Radio Mobile no alcanza.</b> El mapa usado mide 15 km y cubre solo la grilla. "
                 f"{len(sitios) - n_dentro} de los {len(sitios)} sitios están fuera, hasta {MARGEN_KM} km, así que "
                 f"habría que extraer un mapa de unos 35 km de lado, que Radio Mobile calcula más lento.",
                 f"<b>La estabilidad necesita cientos de mapas.</b> La sección 6 usa {len(rc) - 1} mapas degradados de "
                 f"la red completa, además del original. A mano serían imposibles."]),
          P("A cambio, el análisis de 700 MHz mostró que Python reproduce a Radio Mobile con la misma red: "
            "correlación de 0,97 punto a punto, el mismo orden de las sesiones y las mismas zonas que mejoran "
            "(kappa de 0,77 a 0,78). Por eso se puede usar Python como sustituto validado para la red completa. "
            "Radio Mobile queda como referencia en la red de 700 MHz, donde sí se pudo correr.")]

    # 4. comparación A
    filas = [["Métrica (El Valle)", NOMBRE_MAPA["red_completa"], NOMBRE_MAPA["itm_700"], NOMBRE_MAPA["rm_700"]]]
    for met, et in METRICAS.items():
        dd = 1 if met.endswith("pct") else 2
        filas.append([et] + [f"{num(iv['el_valle', m, met].valor, dd)} [{num(iv['el_valle', m, met].ic_inf, dd)}; "
                             f"{num(iv['el_valle', m, met].ic_sup, dd)}]" for m in NOMBRE_MAPA])
    filas_d = [["Métrica", "Red completa − Python 700", "Resultado", "Red completa − RM 700", "Resultado"]]
    for met, et in METRICAS.items():
        dd = 1 if met.endswith("pct") else 2
        fila = [et]
        for comp in ("red_completa − itm_700", "red_completa − rm_700"):
            f = d1.loc[(comp, met)]
            fila += [f"{num(f.diferencia, dd)} [{num(f.ic_inf, dd)}; {num(f.ic_sup, dd)}]", SENTIDO[f.resultado]]
        filas_d.append(fila)
    filas_v = [["Zona", "Bloque", "Frente a Python 700 MHz", "Frente a Radio Mobile 700 MHz"]]
    for (z, lado), g in ver.groupby(["zona", "bloque_m"]):
        g = g.set_index("comparacion")
        filas_v.append([{"el_valle": "El Valle", "zona_servida": "Zona servida"}[z], f"{lado / 1000:g} km".replace(".", ","),
                        g.loc["red_completa − itm_700", "veredicto"], g.loc["red_completa − rm_700", "veredicto"]])
    h += [P("4. Comparación A: ¿se parece más a lo declarado?", "h1"),
          P(f"Se comparan tres mapas del Escenario A frente a lo declarado, todos calibrados con la misma regla en "
            f"El Valle: la red completa ({cal['red_completa']:.0f} dB), Python con 700 MHz "
            f"({cal['itm_700']:.0f} dB) y Radio Mobile con 700 MHz ({cal['rm_700']:.0f} dB). Las métricas se miden "
            f"con validación cruzada espacial (bloques de 1 km) e intervalos del 95 % por bootstrap de bloques, y se "
            f"aplica la misma regla de decisión del análisis anterior."),
          figura("fig02_validacion.png",
                 "Figura 2. Lo declarado por Claro y los tres mapas calibrados del Escenario A."),
          tabla(filas, [4.2 * cm, 4.2 * cm, 4.2 * cm, 4.0 * cm],
                "Tabla 2. Métricas en El Valle con validación cruzada e intervalo del 95 % entre corchetes."),
          figura("fig04_intervalos.png",
                 "Figura 3. Arriba: cada métrica con su intervalo del 95 % en El Valle. Abajo: diferencia de la red "
                 "completa con cada mapa de 700 MHz; si la barra cruza el 0, la diferencia no es demostrable."),
          tabla(filas_d, [3.6 * cm, 3.6 * cm, 2.9 * cm, 3.6 * cm, 2.9 * cm],
                "Tabla 3. Diferencias de la red completa con los mapas de 700 MHz (El Valle, bloques de 1 km)."),
          tabla(filas_v, [2.6 * cm, 1.6 * cm, 6.2 * cm, 6.2 * cm],
                "Tabla 4. Veredicto por zona y tamaño de bloque. El principal es El Valle con bloques de 1 km."),
          figura("fig03_banda.png",
                 "Figura 4. Banda del mejor servidor en cada punto con la red completa (sin calibrar).", ANCHO * 0.6),
          P("4.1 Lectura", "h2"),
          lista([f"<b>Veredicto.</b> Frente a Python con 700 MHz: {v_itm.veredicto} ({v_itm.a_favor_red_completa} "
                 f"{'métrica' if v_itm.a_favor_red_completa == 1 else 'métricas'} a favor, {v_itm.a_favor_700} en contra). Frente a Radio Mobile con 700 MHz: "
                 f"{v_rm.veredicto} ({v_rm.a_favor_red_completa} a favor, {v_rm.a_favor_700} en contra).",
                 f"<b>Quién da el mejor servidor.</b> En El Valle, la banda de 700 MHz da el mejor servidor en el "
                 f"{num(bv.get(700, 0))} % de los puntos, 850 MHz en el {num(bv.get(850, 0))} %, 1900 MHz en el "
                 f"{num(bv.get(1900, 0))} % y AWS en el {num(bv.get(1700, 0))} %. Por sitio: "
                 + ", ".join(f"{s} {num(v)} %" for s, v in sit_mejor.head(4).items()) + ".",
                 f"<b>Por qué no se parece más.</b> Sin calibrar, la diferencia de señal entre los puntos que Claro "
                 f"declara en alta y los que declara sin cobertura es de {num(rango['red_completa'], 0)} dB con la "
                 f"red completa y de {num(rango['itm_700'], 0)} dB con la red de 700 MHz (medianas en El Valle). "
                 f"Con más sitios casi todo El Valle recibe algo de señal: S340, en el cerro de Turi (2847 m) y "
                 f"apuntando a 110°, es el mejor servidor en el {num(s340)} % de El Valle. Una pérdida fija baja "
                 f"todos los puntos por igual, así que no puede separar los niveles cuando la señal está tan "
                 f"comprimida. Longley-Rice sin edificios ni vegetación sobreestima el alcance de los sitios altos y "
                 f"lejanos; con dos sitios ese error no se veía porque esos sitios no estaban.",
                 "<b>Qué sí mejora.</b> La correlación de Spearman en El Valle sube (la señal ordena mejor los "
                 "lugares) y la coincidencia de cobertura también, aunque sin diferencia demostrable. Lo que empeora "
                 "es acertar el nivel exacto, sobre todo en la zona servida.",
                 "<b>Qué haría falta.</b> Una calibración que dependa de la distancia o del entorno (por ejemplo, una "
                 "pérdida que crezca con la distancia al sitio) en lugar de una pérdida fija. Queda como trabajo "
                 "futuro, porque cambia la regla de calibración usada en todo el análisis."])]

    # 5. comparación B
    filas = [["Indicador (El Valle)", "A actual", "B sesión 2", "B sesión 3", "B sesión 4"]]
    for et, a_col, b_col, u in [("Con cobertura (≥ −140 dBm)", "cubierto_A_pct", "cubierto_B_pct", " %"),
                                ("Media o mejor (≥ −120 dBm)", "media_o_mejor_A_pct", "media_o_mejor_B_pct", " %"),
                                ("Alta (≥ −100 dBm)", "alta_A_pct", "alta_B_pct", " %"),
                                ("Área que gana cobertura", None, "cubierto_gana_km2", " km²"),
                                ("Área que sube de nivel", None, "sube_de_nivel_km2", " km²"),
                                ("Área que sube, por sitio nuevo", None, "sube_de_nivel_km2_por_sitio", " km²"),
                                ("Mejora media de la RSRP", None, "mejora_media_db", " dB")]:
        filas.append([et, num(rb.loc["S2", a_col]) + u if a_col else "—"] +
                     [num(rb.loc[s, b_col]) + u for s in C.SESIONES])
    filas_7 = [["Indicador", "Sesión", "Red completa", "Python 700 MHz", "Radio Mobile 700 MHz"]]
    for met, et in (("sube_de_nivel_km2", "Área que sube (km²)"), ("cubierto_B_pct", "Cobertura en B (%)"),
                    ("mejora_media_db", "Mejora media (dB)")):
        for k_, s in enumerate(C.SESIONES):
            f = f7[(f7.metrica == met) & (f7.sesion == s)].iloc[0]
            filas_7.append([et if k_ == 0 else "", NOMBRE_ESC[s], num(f.red_completa), num(f.itm_700), num(f.rm_700)])
    h += [P("5. Comparación B: mejora de la cobertura LTE total", "h1"),
          P(f"Cada Escenario B se compara con el A de la red completa, con la misma pérdida calibrada "
            f"({cal['red_completa']:.0f} dB), en El Valle. Se dejó fuera el punto que Radio Mobile no escribió en "
            f"la sesión 3, para usar los mismos puntos que en el análisis de 700 MHz."),
          figura("fig05_escenarios.png",
                 "Figura 5. Cobertura LTE total calibrada de A y de cada B con la red completa."),
          tabla(filas, [5.2 * cm, 2.6 * cm, 2.8 * cm, 2.8 * cm, 2.8 * cm],
                f"Tabla 5. Cada Escenario B frente a A con la red completa (El Valle). Orden por área que sube: "
                f"{orden_rc}."),
          figura("fig06_frente_700.png",
                 "Figura 6. Área que sube de nivel y cobertura en B según la red completa y según la red de 700 MHz "
                 "con cada herramienta."),
          tabla(filas_7, [4.0 * cm, 2.6 * cm, 3.2 * cm, 3.2 * cm, 3.6 * cm],
                "Tabla 6. Comparación B con la red completa y con la red de 700 MHz.")]

    # 6. estabilidad
    filas = [["Tramo de kappa", "Mapas", "Orden " + orden_rc.replace("S", ""), "S2 última", "Sube S2 (km²)",
              "Sube S3 (km²)", "Sube S4 (km²)"]]
    for f in tramos.itertuples():
        et = rp.reporte_figuras.etiqueta_tramo(f.tramo_kappa)
        et = "> 0,4" if et.startswith("0,4–1") else et
        filas.append([et, f"{f.mapas}", f"{num(f.pct_orden_referencia, 0)} %", f"{num(f.pct_s2_ultima, 0)} %",
                      f"{num(f.sube_S2_media_km2)} ± {num(f.sube_S2_desv_km2)}",
                      f"{num(f.sube_S3_media_km2)} ± {num(f.sube_S3_desv_km2)}",
                      f"{num(f.sube_S4_media_km2)} ± {num(f.sube_S4_desv_km2)}"])
    h += [P("6. Estabilidad", "h1"),
          P(f"Como en el análisis de 700 MHz, se armaron {len(rc) - 1} mapas degradados a propósito de la red "
            f"completa: a la pérdida de cada sitio se le suma un error que varía suavemente en el espacio "
            f"(correlación de 1 km, desviación de 2 a 16 dB, 30 repeticiones por nivel), el mismo en A y en B. Con "
            f"cada mapa se repite la calibración en El Valle, las métricas con validación cruzada y la Comparación B."),
          figura("fig07_estabilidad.png",
                 "Figura 7. Área que sube de nivel en cada sesión frente al kappa del mapa A en El Valle. Rombos: "
                 "red completa; círculo y cuadro con borde: Python y Radio Mobile con 700 MHz; puntos: mapas "
                 "degradados; líneas: media por tramo."),
          tabla(filas, [2.4 * cm, 1.4 * cm, 2.4 * cm, 1.7 * cm, 2.9 * cm, 2.9 * cm, 2.9 * cm],
                "Tabla 7. Comparación B por tramo de kappa de la red completa: media ± desviación del área que sube "
                f"y porcentaje de mapas con cada orden. Los {len(rc)} mapas son los {len(rc) - 1} degradados y el "
                "de la red completa sin error."),
          figura("fig08_orden_perdida.png",
                 f"Figura 8. Área que sube de nivel en cada sesión según la pérdida fija restada, con la red "
                 f"completa. La pérdida calibrada ({cal['red_completa']:.0f} dB) cae en el tramo de "
                 f"{en_cal.desde:.0f} a {en_cal.hasta:.0f} dB con el orden {en_cal.orden}; las sesiones 3 y 4 se "
                 f"alternan a lo largo del rango y la 2 queda última hasta {orp[orp.orden.str.endswith('S2')].perdida_db.max():.0f} dB.",
                 ANCHO * 0.75),
          P("6.1 Lectura", "h2"),
          lista([f"<b>La sesión 2 queda última en el {num(pct_s2, 0)} % de los mapas degradados.</b> Igual que con "
                 "700 MHz: tiene un sitio contra tres.",
                 f"<b>Entre las sesiones 3 y 4 no hay un ganador seguro.</b> La 3 supera a la 4 en el mapa de la "
                 f"red completa ({num(rb.loc['S3', 'sube_de_nivel_km2'])} frente a "
                 f"{num(rb.loc['S4', 'sube_de_nivel_km2'])} km²), pero solo en el {num(pct_s3s4, 0)} % de los "
                 f"mapas degradados, y con la pérdida fija se alternan en varios tramos. Con 700 MHz la 3 ganaba "
                 "con claridad; con la cobertura LTE total, la ventaja se reduce porque las dos sesiones comparten "
                 "el sitio 24973 y el resto de la red ya cubre parte de lo que aportan.",
                 "<b>La dispersión baja con el kappa en las sesiones 2 y 4,</b> pero el rango de kappa de la red "
                 "completa es corto (hasta 0,4) y no permite hablar de convergencia como con 700 MHz."])]

    # 7. conclusiones
    h += [P("7. Conclusiones y limitaciones", "h1"),
          lista([f"Con la red completa la comparación con lo declarado deja de limitarse a la zona servida, pero el "
                 f"mapa no se parece más a lo declarado: en El Valle, frente a la red de 700 MHz, {v_itm.veredicto} "
                 f"(Python) y {v_rm.veredicto} (Radio Mobile); en la zona servida empeora. La causa es la pérdida "
                 f"fija, que no corrige el alcance excesivo de los sitios altos y lejanos.",
                 f"La mejora de la cobertura LTE total con los sitios recomendados es más o menos la mitad de la de "
                 f"700 MHz ({num(rb.loc['S3', 'sube_de_nivel_km2'])} frente a {num(fs['S3'].itm_700)} km² en la "
                 f"sesión 3), porque el resto de la red ya cubre parte de El Valle.",
                 f"La sesión 2 sigue última en el {num(pct_s2, 0)} % de los mapas. Entre la 3 y la 4 la diferencia "
                 f"es pequeña y depende del mapa: la 3 gana en el {num(pct_s3s4, 0)} % de los mapas degradados.",
                 "Radio Mobile no se usó con la red completa por el número de corridas manuales, el límite de "
                 "unidades por archivo y el tamaño del mapa. Python ya había sido validado frente a Radio Mobile con "
                 "la red de 700 MHz."]),
          P("Limitaciones", "h2"),
          lista(["El ancho de banda de cada banda es un supuesto (10 MHz en todas).",
                 "Todas las antenas usan el mismo diagrama horizontal de 65° y no se conoce su inclinación.",
                 "La altura base-antena de S3825 (46,5 m) puede tener un error de digitación.",
                 f"Se dejaron fuera {len(sin_rfe)} celdas sin datos en el RFE-1A y los sitios a más de {MARGEN_KM} km "
                 f"de la grilla.",
                 "Lo declarado es un modelo de Claro, no una medición.",
                 "Los sitios recomendados se simulan solo en 700 MHz, como en Radio Mobile."])]
    return h


def main():
    figuras_red.main()
    doc = SimpleDocTemplate(str(REPORTE), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm,
                            topMargin=2.0 * cm, bottomMargin=2.0 * cm,
                            title="Red LTE completa de Claro: Comparación A y B con Python (ITM)",
                            author="Freddy López", subject="Claro LTE, El Valle")
    doc.build(contenido(), onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"PDF: {REPORTE.relative_to(ANALISIS)}")


if __name__ == "__main__":
    main()
