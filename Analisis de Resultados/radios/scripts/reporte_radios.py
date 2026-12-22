"""Reporte en PDF de la prueba de desplazamiento de los sitios recomendados.

Reúne la pregunta, el método, los resultados, la relación con el terreno y lo que se puede generalizar. Primero
genera las figuras (figuras_radios.py) y luego arma el PDF con los estilos comunes a los reportes de las operadoras
(Analisis de Resultados/scripts/reporte_comun.py), pero con punto decimal, como la memoria. Todas las cifras se leen
de radios/resultados/ (desplazamiento.py), salvo las correlaciones entre variables, que se calculan aquí con el
dataset de 100 m.

Salida: Analisis de Resultados/radios/Reporte_Desplazamiento.pdf

Uso (desde Analisis de Resultados, con un Python que tenga reportlab; el del pipeline no lo tiene):
    python radios\\scripts\\reporte_radios.py
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
RADIOS = Path(__file__).resolve().parents[1]
sys.path += [str(RADIOS / "scripts"), str(RADIOS.parent / "scripts")]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import figuras_radios  # noqa: E402
from comun import METODOLOGIA  # noqa: E402
from reporte_comun import (A4, ANCHO, LINEA, TINTA2, Image, KeepTogether, P, SimpleDocTemplate, Spacer,  # noqa: E402
                           caja, cm, lista, tabla)

RES = RADIOS / "resultados"
FIG = figuras_radios.FIG
SALIDA = RADIOS / "Reporte_Desplazamiento.pdf"
FECHA = "10 de diciembre de 2026"
AREA_PUNTO = 0.0225  # km² por punto de la grilla (150 m × 150 m)
SESION3 = METODOLOGIA / "pipeline" / "sesion_3_fuera_de_bloque" / "salidas"
DATASET = METODOLOGIA / "Dataset" / "dataset_periurbano_100m.csv"
NOMBRE_VAR = {"altitud_media_m": "Altitud media (m)", "altitud_min_m": "Altitud mínima (m)",
              "altitud_max_m": "Altitud máxima (m)", "tpi_300m": "TPI a 300 m (m)", "tpi_1000m": "TPI a 1 km (m)",
              "bajo_cumbre_2km_m": "Bajo la cumbre en 2 km (m)", "area_visible_km2": "Área visible (km²)",
              "desnivel_celda_m": "Desnivel en la celda (m)", "pendiente_media_deg": "Pendiente media (°)",
              "pendiente_max_deg": "Pendiente máxima (°)", "rugosidad_330m_m": "Rugosidad a 330 m (m)",
              "prominencia_2km_m": "Prominencia en 2 km (m)"}


def num(x, d=1):
    """Punto decimal y signo menos tipográfico, como en la memoria."""
    v = 0.0 if abs(x) < 0.5 * 10 ** -d else x
    return f"{v:.{d}f}".replace("-", "−")


def figura(nombre, pie, ancho=ANCHO):
    from PIL import Image as PILImage
    w, h = PILImage.open(FIG / nombre).size
    return KeepTogether([Image(str(FIG / nombre), width=ancho, height=ancho * h / w), P(pie, "pie")])


def pie_pagina(c, doc):
    c.saveState()
    c.setFont("DV", 7.5)
    c.setFillColor(TINTA2)
    c.drawString(2.1 * cm, 1.2 * cm, "Prueba de desplazamiento de los sitios recomendados (Claro, Sesión 3, El Valle)")
    c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"{doc.page}")
    c.setStrokeColor(LINEA)
    c.line(2.1 * cm, 1.5 * cm, A4[0] - 2.1 * cm, 1.5 * cm)
    c.restoreState()


def correlaciones():
    """Mayor |Spearman| de cada variable de terreno descartada con las de relieve del modelo final y con las 21."""
    pred = json.loads((SESION3 / "config_final.json").read_text(encoding="utf-8"))["predictores"]
    relieve = [v for v in NOMBRE_VAR if v in pred]
    descartadas = [v for v in NOMBRE_VAR if v not in pred]
    d = pd.read_csv(DATASET, encoding="utf-8-sig", usecols=pred + descartadas)
    rho = d.corr(method="spearman").loc[descartadas, pred].abs()
    return pd.DataFrame({"relieve": rho[relieve].max(axis=1), "con_relieve": rho[relieve].idxmax(axis=1),
                         "todas": rho.max(axis=1), "con_todas": rho.idxmax(axis=1)}), len(d), len(pred)


def contenido():
    p = json.loads((RES / "parametros.json").read_text(encoding="utf-8"))
    u = p["umbrales"]
    t = pd.read_csv(RES / "desplazamientos.csv")
    r = pd.read_csv(RES / "resumen_radios.csv")
    adm = pd.read_csv(RES / "radio_admisible.csv").set_index("sitio")
    desc = pd.read_csv(RES / "descriptores.csv")
    comp = pd.read_csv(RES / "comprobacion.csv")
    rec = pd.read_csv(SESION3 / "sitios_recomendados_claro.csv", encoding="utf-8-sig").set_index("id_celda")
    z = np.load(RES / "rsrp.npz")
    sitios, dist = p["sitios"], p["distancias_m"]
    n_sitios, n_dir = len(sitios), len(p["direcciones_deg"])
    um_c, um_a = u["coincidencia_nivel_pct"], u["iou_aporte"]
    val = desc.pivot(index="id_celda", columns="variable", values="valor")
    pct = desc.pivot(index="id_celda", columns="variable", values="percentil_recomendados")
    med = t.groupby("distancia_m")[["coincidencia_nivel_pct", "iou_aporte", "dif_abs_media_db",
                                    "cambio_sube_pct"]].median()
    rng = t.groupby("distancia_m").agg(c_min=("coincidencia_nivel_pct", "min"), c_max=("coincidencia_nivel_pct", "max"),
                                       a_min=("iou_aporte", "min"), s_min=("cambio_sube_pct", "min"),
                                       s_max=("cambio_sube_pct", "max"))
    lejos = t[t.distancia_m >= 150]
    ok_lejos = int((lejos.coincidencia_nivel_pct >= um_c).sum())
    rho, n_celdas, n_pred = correlaciones()

    # Paradoja del kappa: el sitio con menor kappa a 30 m, su coincidencia y el reparto de niveles de su huella.
    r30 = r[r.distancia_m == 30].sort_values("kappa_nivel_mediana").iloc[0]
    sens = r30.sitio
    o = z[f"{sens}_0_0"].astype(float)
    cls = np.select([o >= -100, o >= -120, o >= -140], [3, 2, 1], 0)
    huella_n, baja_n = int((cls > 0).sum()), int((cls == 1).sum())

    # Huella típica (dirección mediana) y peor, en el conjunto de los cinco sitios.
    tip = sorted(adm.huella_mediana_m)
    peor = sorted(adm.huella_peor_m)
    ap_t, ap_p = sorted(adm.aporte_mediana_m), sorted(adm.aporte_peor_m)
    plano = f"R{val.desnivel_celda_m.idxmin()}"
    mapa = r[r.distancia_m == 100].sort_values("coincidencia_nivel_pct_min").sitio.iloc[0]  # el de la Figura 4
    r300 = t[(t.sitio == mapa) & (t.distancia_m == 300)].set_index("direccion_deg")
    nulos = r300[r300.iou_aporte < 0.005].index.astype(int).tolist()
    baja_cota = r300.loc[nulos, "cambio_cota_m"]
    tope = max(pct.desnivel_celda_m.max(), pct.pendiente_media_deg.max())

    # Acuerdo entre Radio Mobile y Python, del que salen los umbrales.
    claro = RADIOS.parent / "Operadoras" / "Claro" / "resultados"
    ah = pd.read_csv(claro / "comparacion_A" / "acuerdo_herramientas.csv").set_index("zona").loc["el_valle"]
    am = pd.read_csv(claro / "comparacion_B" / "acuerdo_mejora.csv").set_index("sesion").loc[p["escenario"]]

    # Ejemplo del aporte: el primer sitio movido 30 m hacia el norte. Los puntos compartidos salen de la IoU.
    ea = t[(t.sitio == sitios[0]) & (t.distancia_m == 30) & (t.direccion_deg == 0)].iloc[0]
    ea_o, ea_m = round(ea.aporte_original_km2 / AREA_PUNTO), round(ea.aporte_movido_km2 / AREA_PUNTO)
    ea_i = round(ea.iou_aporte * (ea_o + ea_m) / (1 + ea.iou_aporte))
    ea_u = ea_o + ea_m - ea_i

    # Ejemplo de la dirección típica: a 100 m, el primer sitio cuya huella falla en la dirección típica y cuyo
    # aporte pasa incluso en la peor.
    r100 = r[r.distancia_m == 100].set_index("sitio")
    ed = r100[(r100.coincidencia_nivel_pct_mediana < um_c) & (r100.iou_aporte_min >= um_a)].index[0]
    ed_t = t[(t.sitio == ed) & (t.distancia_m == 100)].set_index("direccion_deg")
    ed_peor = int(ed_t.coincidencia_nivel_pct.idxmin())
    # Los dos sitios de Paccha que salen del rango probado (desplazamiento_paccha.py), solo la huella.
    rp = RES / "paccha"
    pp = json.loads((rp / "parametros.json").read_text(encoding="utf-8"))
    tp = pd.read_csv(rp / "desplazamientos.csv")
    rpa = pd.read_csv(rp / "resumen_radios.csv")
    adp = pd.read_csv(rp / "radio_admisible.csv").set_index("sitio")
    dp = pd.read_csv(rp / "descriptores.csv")
    valp = dp.pivot(index="id_celda", columns="variable", values="valor")
    pctp = dp.pivot(index="id_celda", columns="variable", values="percentil_recomendados")
    sp = pp["sitios"]
    empinado = f"R{valp.pendiente_media_deg.idxmax()}"
    hundido = f"R{valp.tpi_1000m.idxmin()}"
    ce, ch = int(empinado[1:]), int(hundido[1:])
    te = tp[(tp.sitio == empinado) & (tp.distancia_m == 50)].set_index("direccion_deg")
    cae = te[te.coincidencia_nivel_pct < um_c]
    medp = lambda s_, d: rpa[(rpa.sitio == s_) & (rpa.distancia_m == d)].iloc[0]
    c = []

    # ------------------------------------------------------------------ portada y resumen
    c += [P("Prueba de desplazamiento de los sitios recomendados", "titulo"),
          P("Cuánto se puede mover un sitio sin que cambie su cobertura simulada. Claro a 850 MHz, "
            "sitios de la Sesión 3 en El Valle, herramienta en Python (ITM)", "subtitulo"),
          P(FECHA, "subtitulo"), Spacer(1, 8)]
    c += [caja([
        "<b>Pregunta.</b> Si no se puede construir en el punto exacto que recomienda el modelo (permisos, predios), "
        "¿cuánto se puede mover el sitio sin tener que volver a simular? La práctica habitual dice unos 60 m, y "
        "100 m como máximo.",
        f"<b>Respuesta.</b> Se confirma, con una condición. En la dirección típica, la huella de {sum(v >= 60 for v in tip)} "
        f"de los {n_sitios} sitios se mantiene hasta {min(v for v in tip if v >= 60)} a {max(tip)} m, y su aporte a "
        f"la red hasta {min(ap_t)} a {max(ap_t)} m. En la peor dirección, el aporte aguanta {min(ap_p)} a "
        f"{max(ap_p)} m, pero la huella solo {min(peor)} a {max(peor)} m: según hacia dónde se mueva el sitio, el "
        "mapa cambia enseguida.",
        f"<b>Desde 150 m hay que volver a simular</b> (solo {ok_lejos} de las {len(lejos)} posiciones cumple el "
        f"umbral), y hacia 1 km la cobertura ya no se parece: coincide en el nivel en un "
        f"{num(med.coincidencia_nivel_pct[1000], 0)} % de su zona y comparte "
        f"{num(med.iou_aporte[1000], 2)} de su aporte.",
        "<b>Generalización.</b> Los cinco sitios abarcan lomas, laderas y un fondo de valle, pero ninguno está en el "
        f"{num(100 - tope, 0)} % más empinado de los sitios recomendados.",
        f"<b>Paccha.</b> Se probó la huella de los dos sitios de Paccha que salen de ese rango, y los dos aguantan "
        f"menos: {empinado}, en una ladera más empinada, {adp.at[empinado, 'huella_mediana_m']} m en la dirección "
        f"típica, pero ni 30 m hacia abajo de la ladera; {hundido}, en un fondo de valle más hundido, solo "
        f"{adp.at[hundido, 'huella_mediana_m']} m. En esos terrenos, 60 m ya es demasiado para la huella."])]

    # ------------------------------------------------------------------ 1. pregunta y alcance
    c += [P("1. Pregunta y alcance", "h1"),
          P("Cada sitio recomendado es el centro de una celda de 100 × 100 m del modelo de sitios. Si en ese punto "
            "no se puede construir, la estación se instala cerca, y la cobertura simulada en la Comparación B deja "
            "de corresponder exactamente a lo que se construye. La prueba mide cuánto cambia esa cobertura según la "
            "distancia y la dirección del movimiento, y busca la distancia a partir de la cual ya no se parece."),
          P("<b>¿Por qué cinco sitios y no uno?</b> Lo que cambia al mover un sitio depende del terreno alrededor "
            "(si está en una loma, una ladera o un fondo, qué tan empinado es, qué cerros lo rodean), no de la "
            "operadora: los sitios recomendados de las tres usan una configuración genérica parecida, y al moverlos "
            "lo único que cambia es la posición. Un solo sitio daría un único caso, que podría ser el más favorable "
            "o el menos favorable. Los cinco que la Sesión 3 recomienda para Claro en El Valle están en terrenos "
            "distintos, y simularlos es barato (medio segundo por posición)."),
          P("<b>¿Por qué no un sitio «promedio»?</b> En lugar de elegir uno típico, cada sitio se describe con "
            "variables de terreno que existen para todas las celdas de la zona periurbana (sección 5). Así se puede "
            "decir a qué terrenos se extiende el resultado, también en Nulti y Paccha, sin volver a simular.")]

    # ------------------------------------------------------------------ 2. método
    filas = [["Sitio", "Barrio más cercano", "Cota (m)", "Desnivel (m)", "TPI a 1 km (m)", "Área visible (km²)"]]
    for s in sitios:
        i = int(s[1:])
        filas.append([s, rec.at[i, "barrio_cercano"], num(t[t.sitio == s].cota_original_m.iloc[0], 0),
                      num(val.at[i, "desnivel_celda_m"], 1), num(val.at[i, "tpi_1000m"], 1),
                      num(val.at[i, "area_visible_km2"], 1)])
    c += [P("2. Método", "h1"), P("2.1 Sitios", "h2"),
          P(f"Los {n_sitios} sitios recomendados por la Sesión 3 para Claro en El Valle, con la configuración genérica "
            f"del Escenario B: tres sectores a 0, 120 y 240°, 16 dBi, 43 dBm y la antena a "
            f"{num(p['altura_antena_m'], 0)} m sobre el suelo."),
          tabla(filas, [1.6 * cm, 5.4 * cm, 1.7 * cm, 2.1 * cm, 2.4 * cm, 2.6 * cm],
                "Tabla 1. Sitios probados. La cota es la del relieve en el punto recomendado; el desnivel (máximo menos "
                "mínimo dentro de la celda de 100 m), el TPI (cota menos la media a 1 km: positivo es loma, negativo "
                "es hondonada) y el área visible son del dataset de 100 m."),
          P("2.2 Movimientos", "h2"),
          P(f"Cada sitio se mueve en {n_dir} direcciones, cada 30°, y a {len(dist)} distancias: "
            f"{', '.join(str(d) for d in dist[:-1])} y {dist[-1]} m. En total, {len(t)} posiciones."),
          lista(["<b>Cada 30° y no cada 45°:</b> los múltiplos de 30° incluyen los azimuts de los sectores (0, 120 y "
                 "240°), así que se prueba mover el sitio a lo largo del haz de cada sector y entre sectores. Además, "
                 "los puntos vecinos quedan más juntos: a 100 m, a 52 m entre sí en lugar de 77 m.",
                 "<b>Desde 30 m:</b> es la resolución del relieve (Copernicus GLO-30). Por debajo, el modelo apenas "
                 "ve diferencias en el terreno, y una cobertura igual no probaría nada.",
                 "<b>50 y 71 m:</b> son la distancia del centro de la celda de 100 m a su borde y a su esquina. "
                 "Hasta 50 m el sitio sigue dentro de la celda en las 12 direcciones; desde 60 m, en ninguna, porque "
                 "la esquina está a 45° y esa dirección no se probó.",
                 "<b>Hasta 1000 m:</b> para llegar a la distancia en que la cobertura ya no se parece."]),
          P("2.3 Simulación", "h2"),
          P(f"Se usa la herramienta en Python con ITM, con la configuración elegida para Claro (como Radio Mobile, "
            f"sin diagrama vertical), a {num(p['red']['f_mhz'], 1)} MHz, y la pérdida fija calibrada de "
            f"{num(p['perdida_fija_db'], 0)} dB. En cada posición nueva, la cota del suelo se toma del relieve y la "
            "antena queda a la misma altura sobre él; todo lo demás queda igual. En el punto original, la simulación "
            "reproduce la de la Sesión 3 (diferencia máxima "
            f"{'menor que 0.0001' if comp.dif_max_db.max() < 1e-4 else num(comp.dif_max_db.max(), 4)} dB)."),
          P("2.4 Qué se compara", "h2"),
          P("Cada posición movida se compara con la original de dos maneras."),
          lista([f"<b>Huella del sitio.</b> Es lo que cubre el sitio solo, con sus tres sectores, como si no "
                 f"existiera ninguna otra antena. Se simula en toda la grilla (10 000 puntos cada 150 m) y se mide la "
                 f"<i>coincidencia de nivel</i>: el porcentaje de puntos que quedan en el mismo nivel (alta, media, "
                 f"baja o sin cobertura) antes y después de mover el sitio. Solo se cuentan los puntos con cobertura "
                 f"en al menos uno de los dos mapas. Lejos del sitio, los dos dan «sin cobertura», y contar esos "
                 f"puntos inflaría la coincidencia.",
                 f"<b>Aporte a la red.</b> Es lo que el sitio mejora dentro de la red real. Se simula la red de la "
                 f"Sesión 3 (la red actual más los {n_sitios} sitios) con el sitio y sin él. El aporte son los puntos "
                 f"de El Valle donde el nivel es mejor con el sitio; por ejemplo, donde pasa de baja a media. Es lo "
                 f"que interesa al recomendar un sitio, porque buena parte de su huella ya la cubren otros."]),
          P(f"Para comparar el aporte original con el movido se usa la <i>intersección sobre la unión</i>: los "
            f"puntos que el sitio mejora en las dos posiciones, divididos para los que mejora en al menos una. "
            f"Vale 1 si mejora exactamente los mismos lugares y 0 si no comparte ninguno. Por ejemplo, {sitios[0]} "
            f"mejora {ea_o} puntos en su lugar ({num(ea.aporte_original_km2, 2)} km²). Movido 30 m hacia el norte, "
            f"mejora {ea_m}: {ea_i} son los mismos, {ea_o - ea_i} se pierden y {ea_m - ea_i} son nuevos. La "
            f"intersección sobre la unión es {ea_i}/{ea_u} = {num(ea.iou_aporte, 2)}. En las tablas aparece como "
            f"«aporte compartido». Comparar el mapa completo de la red, en cambio, diluiría el cambio entre lo que "
            f"cubren los otros sitios."),
          P(f"<b>Por qué no el kappa.</b> La huella de un sitio es casi toda de nivel bajo: en {sens}, {baja_n} de sus "
            f"{huella_n} puntos con cobertura. Con un nivel tan dominante, el acuerdo esperado por azar es alto y "
            f"el kappa sale bajo aunque los mapas coincidan: movido solo 30 m, {sens} coincide en el "
            f"{num(r30.coincidencia_nivel_pct_mediana, 1)} % de los puntos, pero su kappa es "
            f"{num(r30.kappa_nivel_mediana, 2)}. Es la paradoja del kappa. Por eso se usa la coincidencia, y el "
            "kappa queda en los CSV solo como referencia."),
          P("2.5 Umbral", "h2"),
          P("Al mover un sitio, el mapa nunca sale idéntico; hace falta decidir cuánto cambio es poco. No hay una "
            "cifra de referencia para esto, así que se toma una del propio análisis. En el reporte de Claro, la "
            "misma red de El Valle se simuló con Radio Mobile y con la herramienta en Python. Las dos aplican "
            "ITM con los mismos sectores, relieve y puntos, pero no dan mapas idénticos, y esa diferencia ya se "
            "acepta: con ella se justificó usar solo Python con CNT y Movistar."),
          P("La regla es entonces la siguiente. Si mover el sitio cambia el mapa menos que cambiar de herramienta, "
            "el movimiento no altera la cobertura más allá de un error que el análisis ya acepta. Si lo cambia más, "
            "conviene volver a simular el sitio en su nueva posición."),
          lista([f"<b>Huella.</b> Radio Mobile y Python dan el mismo nivel en el {num(um_c, 1)} % de los "
                 f"{int(ah.puntos)} puntos de El Valle, con la pérdida calibrada. Un sitio movido pasa si su "
                 f"coincidencia de nivel es de al menos {num(um_c, 1)} %.",
                 f"<b>Aporte.</b> En la Sesión 3, las dos herramientas marcan que el nivel sube en "
                 f"{num(am.suben_en_ambas_km2, 2)} km²; solo Radio Mobile, en {num(am.solo_rm_km2, 2)} km², y solo "
                 f"Python, en {num(am.solo_itm_km2, 2)} km². Su intersección sobre la unión es "
                 f"{num(am.suben_en_ambas_km2, 2)}/{num(am.suben_en_ambas_km2 + am.solo_rm_km2 + am.solo_itm_km2, 2)}"
                 f" = {num(um_a, 3)}. Un sitio movido pasa si su aporte compartido es de al menos {num(um_a, 3)}."]),
          tabla([["Medida", "Umbral", "Origen"],
                 ["Coincidencia de nivel de la huella", f"{num(um_c, 1)} %",
                  "Radio Mobile frente a Python, El Valle, calibrado (comparacion_A/acuerdo_herramientas.csv)"],
                 ["Intersección sobre la unión del aporte", num(um_a, 3),
                  "Zona que sube de nivel en la Sesión 3, Radio Mobile frente a Python (comparacion_B/acuerdo_mejora.csv)"]],
                [5.2 * cm, 1.8 * cm, ANCHO - 7 * cm],
                "Tabla 2. Umbrales: el cambio que se acepta al pasar de Radio Mobile a Python."),
          P("<b>Dirección típica y peor dirección.</b> Cada distancia se prueba en 12 direcciones, y cada una da un "
            "resultado distinto, sobre todo según si el sitio sube o baja de cota. Las 12 se resumen con dos "
            "valores. La <i>dirección típica</i> es la mediana de las 12: lo que pasa normalmente si el sitio se "
            "mueve hacia un lado cualquiera. La <i>peor dirección</i> es el mínimo: lo que pasa si se mueve hacia "
            f"el lado más desfavorable. La Tabla 3 lo muestra con {ed} movido 100 m."),
          tabla([["Dirección (°)"] + [str(int(d)) for d in ed_t.index],
                 ["Coincidencia (%)"] + [num(v, 1) for v in ed_t.coincidencia_nivel_pct],
                 ["Aporte compartido"] + [num(v, 2) for v in ed_t.iou_aporte],
                 ["Cambio de cota (m)"] + [num(v, 0) for v in ed_t.cambio_cota_m]],
                [3.2 * cm] + [(ANCHO - 3.2 * cm) / len(ed_t)] * len(ed_t),
                f"Tabla 3. {ed} movido 100 m en cada dirección."),
          P(f"Con la dirección típica, la coincidencia de {ed} es {num(r100.at[ed, 'coincidencia_nivel_pct_mediana'], 1)} %, "
            f"menor que el umbral: a 100 m su huella ya cambia más de lo aceptado incluso en el caso normal. La "
            f"peor dirección, {ed_peor}°, da {num(ed_t.coincidencia_nivel_pct.min(), 1)} %; hacia ella el sitio baja "
            f"{num(-ed_t.at[ed_peor, 'cambio_cota_m'], 0)} m de cota. Su aporte compartido, en cambio, pasa el umbral "
            f"en las dos: {num(r100.at[ed, 'iou_aporte_mediana'], 2)} en la dirección típica y "
            f"{num(r100.at[ed, 'iou_aporte_min'], 2)} en la peor."),
          P("El <i>radio admisible</i> de un sitio es la mayor distancia que cumple el umbral, siempre que todas las "
            "distancias menores también lo cumplan. Se calcula con la dirección típica y con la peor, para la "
            "huella y para el aporte, así que cada sitio tiene cuatro radios.")]

    # ------------------------------------------------------------------ 3. resultados
    filas = [["Distancia (m)"] + [str(d) for d in dist],
             ["Coincidencia de nivel (%)"] + [num(med.coincidencia_nivel_pct[d], 1) for d in dist],
             ["Aporte compartido"] + [num(med.iou_aporte[d], 2) for d in dist],
             ["Diferencia media de RSRP (dB)"] + [num(med.dif_abs_media_db[d], 1) for d in dist]]
    ancho_d = (ANCHO - 4.2 * cm) / len(dist)
    c += [P("3. Resultados", "h1"), P("3.1 Huella del sitio", "h2"),
          P("La coincidencia baja de forma continua con la distancia, sin un salto que marque un límite natural. "
            f"Con la mediana de los {n_sitios} sitios, cruza el umbral entre 71 y 100 m "
            f"({num(med.coincidencia_nivel_pct[71], 1)} y {num(med.coincidencia_nivel_pct[100], 1)} %). La diferencia "
            f"media de RSRP pasa de {num(med.dif_abs_media_db[30], 1)} dB a 30 m a "
            f"{num(med.dif_abs_media_db[100], 1)} dB a 100 m: poco frente a los 20 dB de cada nivel, pero suficiente "
            "para cambiar de nivel los puntos cercanos a un límite."),
          figura("fig01_huella.png",
                 "Figura 1. Coincidencia de nivel entre la huella movida y la original, según la distancia (escala "
                 "logarítmica). La franja verde va de la peor a la mejor de las 12 direcciones; la gris marca las "
                 "distancias en que el sitio sigue dentro de su celda."),
          tabla(filas, [4.2 * cm] + [ancho_d] * len(dist),
                f"Tabla 4. Mediana, en cada distancia, de las {n_sitios * n_dir} posiciones ({n_sitios} sitios por {n_dir} direcciones). El aporte compartido es la intersección "
                "sobre la unión del aporte a la red; la diferencia de RSRP se mide en la zona con cobertura."),
          P("3.2 Aporte a la red", "h2"),
          P(f"El aporte aguanta más el desplazamiento que la huella. Con la mediana de las {n_sitios * n_dir} "
            f"posiciones de cada distancia ({n_sitios} sitios por {n_dir} direcciones), el aporte compartido sigue sobre el umbral hasta 150 m ({num(med.iou_aporte[150], 2)}) y lo cruza "
            f"antes de 200 m ({num(med.iou_aporte[200], 2)}). La huella, en cambio, lo cruza entre 71 y 100 m. "
            "En la práctica, aunque cambie el mapa del sitio solo, las zonas de la parroquia que el sitio mejora "
            "dentro de la red siguen siendo casi las mismas."),
          P("La explicación más probable es dónde está cada uno. La huella incluye muchos puntos de nivel bajo, "
            "lejos del sitio, cerca del límite de cobertura: ahí la señal es débil y un movimiento pequeño basta "
            "para que un punto cambie de nivel. El aporte se concentra más cerca del sitio, donde la señal es "
            "fuerte y cambia menos con el movimiento."),
          P(f"Con la distancia, el sitio termina mejorando otros lugares. A 1 km, el aporte compartido es "
            f"{num(med.iou_aporte[1000], 2)} en la mediana, y {num(rng.a_min[1000], 2)} en la peor posición."),
          figura("fig02_aporte.png",
                 "Figura 2. Intersección sobre la unión del aporte del sitio a la red de la Sesión 3 en El Valle, "
                 "movido frente a original."),
          P("3.3 Radio admisible", "h2")]
    filas = [["Sitio", "Huella, típica", "Huella, peor", "Aporte, típica", "Aporte, peor"]]
    for s in sitios:
        a = adm.loc[s]
        filas.append([s, a.huella_mediana_m, a.huella_peor_m, a.aporte_mediana_m, a.aporte_peor_m])
    c += [tabla(filas, [2.4 * cm] + [3.0 * cm] * 4,
                "Tabla 5. Radio admisible (m): mayor distancia que cumple el umbral junto con todas las menores. "
                "«Típica» es la mediana de las 12 direcciones; «peor», la dirección con menos coincidencia."),
          P(f"En la dirección típica, cuatro sitios mantienen su huella hasta 60 o 71 m. La excepción es {plano}, "
            f"que solo aguanta {adm.at[plano, 'huella_mediana_m']} m (sección 5). En la peor dirección, la huella "
            f"falla entre {min(peor)} y {max(peor)} m en todos, mientras que el aporte se mantiene hasta "
            f"{min(ap_p)} a {max(ap_p)} m."),
          P("3.4 La dirección del movimiento", "h2"),
          P("A una misma distancia, el resultado depende mucho de hacia dónde se mueve el sitio. A 300 m, la "
            f"coincidencia va de {num(rng.c_min[300], 0)} a {num(rng.c_max[300], 0)} % según el sitio y la "
            "dirección. No hay una dirección mala para todos los sitios: cada uno tiene la suya, según hacia dónde "
            "baja o se cierra el terreno a su alrededor."),
          figura("fig03_direcciones.png",
                 "Figura 3. Coincidencia de nivel según la dirección del movimiento, a 60, 100 y 300 m. Las franjas "
                 "grises marcan los azimuts de los sectores."),
          P("3.5 Cómo se ve en el mapa", "h2"),
          P(f"La Figura 4 muestra {mapa}, el sitio con menos coincidencia a 100 m en su peor dirección, movido en "
            "la peor dirección de cada distancia. A 60 y 100 m la huella conserva su forma y pierde partes. A 300 m "
            f"hacia {' y '.join(f'{d}°' for d in nulos)}, el sitio baja de la loma "
            f"({num(-baja_cota.max(), 0)} a {num(-baja_cota.min(), 0)} m menos de cota) y su aporte a la parroquia "
            "desaparece."),
          figura("fig04_mapas.png",
                 "Figura 4. Nivel de cobertura del sitio solo, calibrado, en su punto y movido en la peor dirección "
                 "a 60, 100, 300 y 1000 m. El contorno es El Valle."),
          P("3.6 Efecto en la Comparación B", "h2"),
          P("El indicador con que se ordenan las sesiones, el área de la parroquia que sube de nivel, casi no "
            f"cambia: hasta 100 m varía entre {num(rng.s_min[100], 1)} y {num(rng.s_max[100], 1)} %, con mediana "
            f"{num(med.cambio_sube_pct[100], 1)} %. Al mover un sitio cambia sobre todo <i>dónde</i> cubre, no "
            "<i>cuánto</i>. Los km² de la Comparación B se sostienen aunque los sitios no se construyan en el punto "
            "exacto; el mapa de cada sitio, no. Esta prueba mueve un sitio a la vez: no se comprobó qué pasa con el "
            "orden de las sesiones si se mueven todos.")]

    # ------------------------------------------------------------------ 4. regla de 60 y 100 m
    c += [P("4. La regla de los 60 y 100 m", "h1"),
          tabla([["Afirmación", "Resultado"],
                 ["Lo normal es mover hasta 60 m",
                  f"Se cumple en la dirección típica: {sum(v >= 60 for v in tip)} de {n_sitios} sitios mantienen la "
                  f"huella hasta 60 o 71 m."],
                 ["En el peor caso, hasta 100 m",
                  f"Se cumple para el aporte a la red (60 a 100 m en la peor dirección), no para la huella completa, "
                  f"que en la peor dirección solo aguanta {min(peor)} a {max(peor)} m."],
                 ["Más allá de 100 m hay que volver a simular",
                  f"Se confirma: desde 150 m, solo {ok_lejos} de {len(lejos)} posiciones cumple el umbral de la "
                  "huella."],
                 ["Hay un radio donde ya no se parece en nada",
                  f"Hacia 1 km: coincidencia de {num(med.coincidencia_nivel_pct[1000], 0)} % y aporte compartido de "
                  f"{num(med.iou_aporte[1000], 2)}. En la peor dirección puede pasar ya a 300 m."]],
                [5.0 * cm, ANCHO - 5.0 * cm], "Tabla 6. La práctica habitual frente a los resultados."),
          P("La condición que la regla no dice es la dirección. Un desplazamiento de 60 m suele ser seguro si no "
            "baja la antena por una ladera ni la pone detrás de un obstáculo respecto de la zona que se quiere cubrir. "
            "Si lo hace, conviene volver a simular aunque la distancia sea corta. En terreno más empinado o más "
            "hundido que el de El Valle, la regla no vale ni para la huella típica (sección 5.4).")]

    # ------------------------------------------------------------------ 5. terreno y generalización
    filas = [["Variable", "En el modelo"] + sitios]
    for v in NOMBRE_VAR:
        en = bool(desc[desc.variable == v].en_modelo_final.iloc[0])
        filas.append([NOMBRE_VAR[v], "Sí" if en else "No"] + [num(pct.at[int(s[1:]), v], 0) for s in sitios])
    filas_rho = [["Variable descartada", "Con las de relieve del modelo", "Con cualquiera de las 21"]]
    for v, f in rho.iterrows():
        filas_rho.append([NOMBRE_VAR[v], f"{num(f.relieve, 2)} ({NOMBRE_VAR[f.con_relieve].split(' (')[0].lower()})",
                          f"{num(f.todas, 2)} ({f.con_todas})"])
    pend = rho.drop(index="prominencia_2km_m")
    c += [P("5. Terreno y generalización", "h1"),
          P("5.1 Variables de terreno", "h2"),
          P("Cada sitio se describe con 12 columnas del dataset de 100 m: 7 de las 21 variables del modelo final y 5 "
            "que el modelo descartó. Las descartadas se incluyen porque esta prueba responde a otra pregunta: el "
            "modelo eligió variables para predecir dónde ponen torres las operadoras, y aquí importa qué afecta a "
            "la propagación. Además, la pendiente, el desnivel y la rugosidad no las recoge ninguna variable de relieve "
            f"del modelo: su correlación con ellas no pasa de {num(pend.relieve.max(), 2)} (Tabla 7, en las "
            f"{n_celdas} celdas). La más alta es con la población a 1 km ({num(pend.todas.min(), 2)} a "
            f"{num(pend.todas.max(), 2)}), que no describe el relieve: solo indica que las zonas empinadas están "
            "menos pobladas. La prominencia, en cambio, sí la recoge en buena parte la altitud."),
          tabla(filas_rho, [4.4 * cm, 5.6 * cm, ANCHO - 10.0 * cm],
                f"Tabla 7. Mayor correlación de Spearman, en valor absoluto, de cada variable descartada con las de "
                f"relieve que conserva el modelo final (altitudes, TPI, bajo la cumbre y área visible) y con "
                f"cualquiera de sus {n_pred} variables."),
          tabla(filas, [4.6 * cm, 1.8 * cm] + [(ANCHO - 6.4 * cm) / n_sitios] * n_sitios,
                f"Tabla 8. Percentil de cada sitio entre las {p['sitios_recomendados_referencia']} celdas distintas "
                "que recomiendan las sesiones 2 a 5 para las tres operadoras en las 11 parroquias "
                "(radios/resultados/descriptores.csv, que trae también los valores)."),
          P("5.2 Qué terreno es más sensible", "h2"),
          P(f"Un terreno plano no es más seguro. {plano} tiene el menor desnivel en la celda "
            f"({num(val.at[int(plano[1:]), 'desnivel_celda_m'], 1)} m), pero es el más sensible en la huella: está "
            f"en un fondo de valle (TPI a 1 km de {num(val.at[int(plano[1:]), 'tpi_1000m'], 0)} m, percentil "
            f"{num(pct.at[int(plano[1:]), 'tpi_1000m'], 0)}) con poca área visible "
            f"({num(val.at[int(plano[1:]), 'area_visible_km2'], 1)} km²). Lo más probable es que su cobertura dependa "
            "de cómo asoma sobre las lomas de alrededor, y que cualquier movimiento cambie esos horizontes. Lo que "
            "cuenta es la posición relativa del sitio, no la pendiente sola. Con cinco sitios no se puede ajustar una relación entre las "
            "variables y el radio admisible; solo describir el rango probado."),
          P("5.3 A qué otros sitios se extiende", "h2"),
          P("Los cinco sitios cubren bien la posición relativa: el TPI a 1 km va del percentil "
            f"{num(pct.tpi_1000m.min(), 0)} al {num(pct.tpi_1000m.max(), 0)}, y el área visible del "
            f"{num(pct.area_visible_km2.min(), 0)} al {num(pct.area_visible_km2.max(), 0)}. Pero ninguno supera el "
            f"percentil {num(tope, 0)} en desnivel ni en pendiente media: el {num(100 - tope, 0)} % más empinado de "
            "los sitios recomendados no está representado."),
          P("Un sitio nuevo (de otra operadora, sesión o parroquia) dentro de ese rango puede usar los radios de la "
            "Tabla 5 sin volver a simular. Para uno fuera de él, hay que repetir la prueba, como se hizo con Paccha.")]

    filas_p = [["", empinado, hundido]]
    for v in ["desnivel_celda_m", "pendiente_media_deg", "pendiente_max_deg", "tpi_1000m", "area_visible_km2"]:
        rango = f"{num(val[v].min(), 1)} a {num(val[v].max(), 1)}"
        filas_p.append([f"{NOMBRE_VAR[v]}; en El Valle, {rango}"]
                       + [f"{num(valp.at[i, v], 1)} (p{num(pctp.at[i, v], 0)})" for i in (ce, ch)])
    filas_p += [["Huella admisible, dirección típica (m)"] + [str(adp.at[s_, "huella_mediana_m"]) for s_ in (empinado, hundido)],
                ["Huella admisible, peor dirección (m)"] + [str(adp.at[s_, "huella_peor_m"]) for s_ in (empinado, hundido)]]
    c += [P("5.4 Dos sitios de Paccha fuera del rango", "h2"),
          P("De los sitios que el modelo final recomienda en Nulti y Paccha (cinco celdas distintas), tres quedan "
            "dentro del rango probado. Los otros dos están en Paccha y se recomendaron a Movistar; "
            f"{empinado}, en {pp['barrios'][empinado]}, se comparte además con Claro y CNT. Se simularon con el sitio "
            "genérico de Claro, igual que los de El Valle, para que lo único que cambie sea el terreno y el umbral "
            f"siga valiendo. Solo se midió la huella, porque Paccha no tiene una red actual simulada con la que medir "
            f"el aporte. En su punto original, {empinado} cubre lo mismo dentro de Paccha que en el análisis de "
            "Periurbanas."),
          tabla(filas_p, [7.6 * cm, (ANCHO - 7.6 * cm) / 2, (ANCHO - 7.6 * cm) / 2],
                "Tabla 9. Terreno y radio admisible de la huella de los dos sitios de Paccha. Entre paréntesis, el "
                "percentil entre los sitios recomendados; la primera columna da el rango de los cinco sitios de "
                "El Valle (radios/resultados/paccha/)."),
          lista([f"<b>{empinado} ({pp['barrios'][empinado]})</b> es más empinado que todos los probados y está alto "
                 f"sobre su entorno (TPI de {num(valp.at[ce, 'tpi_1000m'], 0)} m). Hacia arriba o a lo largo de la "
                 f"ladera aguanta como los de El Valle: a 50 m coincide en {num(medp(empinado, 50).coincidencia_nivel_pct_mediana, 1)} % "
                 f"en la dirección típica. Pero hacia {', '.join(f'{int(d)}' for d in cae.index)}°, ladera abajo "
                 f"({num(-cae.cambio_cota_m.max(), 0)} a {num(-cae.cambio_cota_m.min(), 0)} m menos de cota), cae "
                 f"hasta {num(cae.coincidencia_nivel_pct.min(), 1)} % a solo 50 m. En la peor dirección no cumple ni "
                 f"a 30 m ({num(medp(empinado, 30).coincidencia_nivel_pct_min, 1)} %).",
                 f"<b>{hundido} ({pp['barrios'][hundido]})</b> está en un fondo de valle más hundido que {plano}, el "
                 f"sitio más sensible de El Valle (TPI de {num(valp.at[ch, 'tpi_1000m'], 0)} m), y se comporta "
                 f"igual: solo aguanta 30 m, y a 50 m baja a {num(medp(hundido, 50).coincidencia_nivel_pct_mediana, 1)} % "
                 "en la dirección típica. Aquí no hay una dirección mala: el cambio es parecido hacia todos lados, "
                 "porque la cobertura depende de cómo el sitio asoma sobre las lomas que lo rodean."]),
          figura("fig05_paccha.png",
                 "Figura 5. Coincidencia de nivel de la huella de los dos sitios de Paccha según la distancia, "
                 "frente a la mediana de El Valle (línea gris), y según la dirección a 30, 50 y 100 m."),
          P("Los dos casos confirman lo que sugería El Valle: lo que más acorta el radio es la posición relativa "
            "(un fondo de valle) y, en una ladera empinada, mover el sitio cuesta abajo. En esos terrenos, 60 m ya "
            "cambia la huella más de lo aceptado, y conviene volver a simular aunque el movimiento sea corto, o "
            "mover el sitio solo ladera arriba o a lo largo de ella.")]

    # ------------------------------------------------------------------ 6. limitaciones y archivos
    c += [P("6. Limitaciones", "h1"),
          lista(["Son cinco sitios de una operadora y una banda (Claro, 850 MHz), con la configuración genérica, "
                 "más dos de Paccha en los que solo se midió la huella.",
                 "ITM no incluye edificios ni vegetación. En la realidad, un obstáculo cercano puede cambiar la "
                 "cobertura con desplazamientos menores que los probados.",
                 "La grilla tiene un punto cada 150 m, así que no ve cambios más finos.",
                 "Los umbrales vienen del acuerdo entre herramientas en toda la parroquia, no en la huella de un "
                 "sitio. Indican qué cambio es del orden del error del modelo; no son una norma.",
                 "No se probó la diagonal de 45°, la única dirección en que 71 m sigue dentro de la celda.",
                 "La antena se mantiene a la misma altura sobre el suelo. Si al mover el sitio se elige una torre "
                 "más alta, el resultado mejora."]),
          P("7. Archivos", "h1"),
          tabla([["Archivo", "Contenido"],
                 ["scripts/desplazamiento.py", "Simula las posiciones y calcula las métricas (unos 9 minutos; con "
                  "--sin-simular, solo las métricas)."],
                 ["scripts/desplazamiento_paccha.py", "Lo mismo, solo la huella, con los dos sitios de Paccha "
                  "(unos 8 minutos)."],
                 ["scripts/figuras_radios.py", "Figuras 1 a 5."],
                 ["scripts/reporte_radios.py", "Este reporte."],
                 ["resultados/desplazamientos.csv", "Una fila por posición: punto, cota, si sigue en la celda y "
                  "métricas."],
                 ["resultados/resumen_radios.csv", "Por sitio y distancia: mediana, mínimo y máximo de cada métrica."],
                 ["resultados/radio_admisible.csv", "Tabla 5."],
                 ["resultados/descriptores.csv", "Variables de terreno y percentiles (Tabla 8)."],
                 ["resultados/rsrp.npz", "RSRP calibrada del sitio solo en cada posición."],
                 ["resultados/parametros.json", "Configuración, umbrales y sitios."],
                 ["resultados/paccha/", "Los mismos archivos para los dos sitios de Paccha, sin las métricas del "
                  "aporte (Tabla 9)."]],
                [5.4 * cm, ANCHO - 5.4 * cm], "Tabla 10. Archivos de Analisis de Resultados/radios.")]
    return c


def main():
    figuras_radios.main()
    doc = SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm, topMargin=2 * cm,
                            bottomMargin=2.2 * cm, title="Prueba de desplazamiento de los sitios recomendados",
                            author="Análisis de resultados")
    doc.build(contenido(), onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"PDF: {SALIDA}")


if __name__ == "__main__":
    main()
