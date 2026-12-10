"""Reporte en PDF de la prueba de desplazamiento de los sitios recomendados.

Reúne la pregunta, el método, los resultados, la relación con el terreno y lo que se puede generalizar. Primero
genera las figuras (figuras_radios.py) y luego arma el PDF con los estilos comunes a los reportes de las operadoras
(Analisis_de_Resultados/scripts/reporte_comun.py), pero con punto decimal, como la memoria. Todas las cifras se leen
de radios/resultados/ (desplazamiento.py), salvo las correlaciones entre variables, que se calculan aquí con el
dataset de 100 m.

Salida: Analisis_de_Resultados/radios/Reporte_Desplazamiento.pdf

Uso (desde Analisis_de_Resultados, con un Python que tenga reportlab; el del pipeline no lo tiene):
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
        f"{num(100 - tope, 0)} % más empinado de los sitios recomendados. Para un sitio más empinado (por ejemplo, en Nulti o Paccha), "
        "hay que repetir la prueba."])]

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
          lista(["<b>Huella del sitio.</b> El sitio solo, con sus tres sectores, en toda la grilla (10 000 puntos "
                 "cada 150 m). Se mide la <i>coincidencia de nivel</i> (alta, media, baja o sin cobertura) en los "
                 "puntos que tienen cobertura en el original o en el movido. Fuera de esa zona los dos mapas dan "
                 "«sin cobertura», y contarla inflaría la coincidencia.",
                 "<b>Aporte a la red.</b> En la red de la Sesión 3 (red actual más los cinco sitios), dentro de El "
                 "Valle, los puntos donde el nivel es mejor con el sitio que sin él. Se mide la <i>intersección "
                 "sobre la unión</i> del aporte original y del movido (1 si es el mismo, 0 si no comparten nada). "
                 "Comparar el mapa entero de la red diluiría el cambio en lo que cubren los otros sitios."]),
          P(f"<b>Por qué no el kappa.</b> La huella de un sitio es casi toda de nivel bajo: en {sens}, {baja_n} de sus "
            f"{huella_n} puntos con cobertura. Con un nivel tan dominante, el acuerdo esperado por azar es alto y "
            f"el kappa sale bajo aunque los mapas coincidan: movido solo 30 m, {sens} coincide en el "
            f"{num(r30.coincidencia_nivel_pct_mediana, 1)} % de los puntos, pero su kappa es "
            f"{num(r30.kappa_nivel_mediana, 2)}. Es la paradoja del kappa. Por eso se usa la coincidencia, y el "
            "kappa queda en los CSV solo como referencia."),
          P("2.5 Umbral", "h2"),
          P("Un desplazamiento «no altera» la cobertura si cambia el mapa menos de lo que lo cambia pasar de Radio "
            "Mobile a Python. Las dos herramientas simulan el mismo modelo (ITM) con la misma red de Claro, así que "
            "su diferencia es una medida del error que ya se acepta en el análisis."),
          tabla([["Medida", "Umbral", "Origen"],
                 ["Coincidencia de nivel de la huella", f"{num(um_c, 1)} %",
                  "Radio Mobile frente a Python, El Valle, calibrado (comparacion_A/acuerdo_herramientas.csv)"],
                 ["Intersección sobre la unión del aporte", num(um_a, 3),
                  "Zona que sube de nivel en la Sesión 3, Radio Mobile frente a Python (comparacion_B/acuerdo_mejora.csv)"]],
                [5.2 * cm, 1.8 * cm, ANCHO - 7 * cm],
                "Tabla 2. Umbrales. El radio admisible es la mayor distancia que cumple el umbral junto con todas las "
                "menores, con la mediana de las 12 direcciones (dirección típica) y con la peor.")]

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
                f"Tabla 3. Mediana de las {len(t)} posiciones por distancia. El aporte compartido es la intersección "
                "sobre la unión del aporte a la red; la diferencia de RSRP se mide en la zona con cobertura."),
          P("3.2 Aporte a la red", "h2"),
          P("El aporte resiste más que la huella, probablemente porque la huella incluye puntos de nivel bajo lejos "
            "del sitio, que cambian con poco, mientras que el aporte se concentra donde el sitio mejora a la red, "
            "más cerca de él. "
            f"Con la mediana, el aporte cruza el umbral entre 150 y 200 m ({num(med.iou_aporte[150], 2)} y "
            f"{num(med.iou_aporte[200], 2)}). A 1 km comparte {num(med.iou_aporte[1000], 2)}, y en la peor "
            f"dirección {num(rng.a_min[1000], 2)}."),
          figura("fig02_aporte.png",
                 "Figura 2. Intersección sobre la unión del aporte del sitio a la red de la Sesión 3 en El Valle, "
                 "movido frente a original."),
          P("3.3 Radio admisible", "h2")]
    filas = [["Sitio", "Huella, típica", "Huella, peor", "Aporte, típica", "Aporte, peor"]]
    for s in sitios:
        a = adm.loc[s]
        filas.append([s, a.huella_mediana_m, a.huella_peor_m, a.aporte_mediana_m, a.aporte_peor_m])
    c += [tabla(filas, [2.4 * cm] + [3.0 * cm] * 4,
                "Tabla 4. Radio admisible (m): mayor distancia que cumple el umbral junto con todas las menores. "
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
                [5.0 * cm, ANCHO - 5.0 * cm], "Tabla 5. La práctica habitual frente a los resultados."),
          P("La condición que la regla no dice es la dirección. Un desplazamiento de 60 m suele ser seguro si no "
            "baja la antena por una ladera ni la pone detrás de un obstáculo respecto de la zona que se quiere cubrir. "
            "Si lo hace, conviene volver a simular aunque la distancia sea corta.")]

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
            f"del modelo: su correlación con ellas no pasa de {num(pend.relieve.max(), 2)} (Tabla 6, en las "
            f"{n_celdas} celdas). La más alta es con la población a 1 km ({num(pend.todas.min(), 2)} a "
            f"{num(pend.todas.max(), 2)}), que no describe el relieve: solo indica que las zonas empinadas están "
            "menos pobladas. La prominencia, en cambio, sí la recoge en buena parte la altitud."),
          tabla(filas_rho, [4.4 * cm, 5.6 * cm, ANCHO - 10.0 * cm],
                f"Tabla 6. Mayor correlación de Spearman, en valor absoluto, de cada variable descartada con las de "
                f"relieve que conserva el modelo final (altitudes, TPI, bajo la cumbre y área visible) y con "
                f"cualquiera de sus {n_pred} variables."),
          tabla(filas, [4.6 * cm, 1.8 * cm] + [(ANCHO - 6.4 * cm) / n_sitios] * n_sitios,
                f"Tabla 7. Percentil de cada sitio entre las {p['sitios_recomendados_referencia']} celdas distintas "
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
          lista(["Un sitio nuevo (de otra operadora, sesión o parroquia) dentro de ese rango puede usar los radios de "
                 "la Tabla 4 sin volver a simular.",
                 "Uno más empinado, por ejemplo en Nulti o Paccha, necesita esta misma prueba: el script "
                 "desplazamiento.py sirve con otra lista de sitios."])]

    # ------------------------------------------------------------------ 6. limitaciones y archivos
    c += [P("6. Limitaciones", "h1"),
          lista(["Son cinco sitios de una operadora y una banda (Claro, 850 MHz), con la configuración genérica.",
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
                 ["scripts/figuras_radios.py", "Figuras 1 a 4."],
                 ["scripts/reporte_radios.py", "Este reporte."],
                 ["resultados/desplazamientos.csv", "Una fila por posición: punto, cota, si sigue en la celda y "
                  "métricas."],
                 ["resultados/resumen_radios.csv", "Por sitio y distancia: mediana, mínimo y máximo de cada métrica."],
                 ["resultados/radio_admisible.csv", "Tabla 4."],
                 ["resultados/descriptores.csv", "Variables de terreno y percentiles (Tabla 7)."],
                 ["resultados/rsrp.npz", "RSRP calibrada del sitio solo en cada posición."],
                 ["resultados/parametros.json", "Configuración, umbrales y sitios."]],
                [5.4 * cm, ANCHO - 5.4 * cm], "Tabla 8. Archivos de Analisis_de_Resultados/radios.")]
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
