"""Reporte PDF de la S21 (PU learning en dos pasos) frente a S16.

Lee S21/resultados/ (lo que deja s21_pu.py) y reutiliza la maquetación de
Metodologia/pipeline/scripts/reporte_modelo_sitios.py. No escribe nada en el repositorio.

Uso:  python reporte_s21.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_SCRIPTS = Path(__file__).resolve().parents[3] / "Metodologia" / "pipeline" / "scripts"
sys.path.insert(0, str(REPO_SCRIPTS))
from matplotlib.colors import ListedColormap  # noqa: E402
from reporte_modelo_sitios import (AMBAR, AZUL, BORDE, GRIS, NARANJA, ROJO, TINTA, VERDE, VIOLETA, Geo,  # noqa: E402
                                   Reporte, es, matriz, pct, percentil, plt, roc, tabla, tarjeta, texto, titulo2)
from modelo_sitios_comun import SALIDAS, cargar  # noqa: E402

AQUI = Path(__file__).resolve().parent
RES = AQUI / "resultados"
PDF = AQUI / "reporte_S21.pdf"
ELEGIDA = "S21_pu_p50"


def sim(nombre):
    r = json.loads((RES / f"{nombre}.json").read_text(encoding="utf-8"))
    r["prob"] = np.load(RES / f"{nombre}_prob.npy")
    return r


def fraccion_quitada(s):
    pl = s["pliegues"]
    return float(np.mean([d.get("quitadas", 0) / d["fondo_disponible"] for d in pl]))


def main():
    df = cargar()
    geo = Geo(df)
    nombres = ["S16_repro", "S16_pool"] + [f"S21_pu_p{p:02d}" for p in (1, 5, 10, 25, 50, 75)]
    sims = {n: sim(n) for n in nombres}
    s16_repo = json.loads((SALIDAS / "simulaciones" / "S16_seleccion_radio250.json").read_text(encoding="utf-8"))
    par = {n: sim(f"{n}_parroquia") for n in ("S16_pool", ELEGIDA)}
    estab = pd.read_csv(RES / "estabilidad.csv", encoding="utf-8-sig")
    est = estab.groupby("sim")[["auc", "captura_top10", "captura_top20", "boyce"]].agg(["mean", "std"])
    fin = json.loads((RES / "final_resumen.json").read_text(encoding="utf-8"))
    celdas = pd.read_csv(RES / "celdas_final.csv", encoding="utf-8-sig")
    rec16 = pd.read_csv(RES / "sitios_S16_final.csv", encoding="utf-8-sig")
    rec21 = pd.read_csv(RES / "sitios_S21_final.csv", encoding="utf-8-sig")
    e, b = sims[ELEGIDA], sims["S16_pool"]
    pl0 = e["pliegues"][0]
    V = valores(sims, b, e, est, par, fin, celdas, rec16, rec21)
    rep = Reporte(PDF)

    # ------------------------------------------------------------------ portada
    fig = rep.pagina("S21 · Negativos confiables (PU learning)", "Prueba en Sandbox")
    fig.text(0.05, 0.9, "¿Mejora el modelo si se quitan del «0» las celdas parecidas a una torre?",
             fontsize=12.5, weight="bold")
    fig.text(0.05, 0.874, "Prueba aislada sobre la configuración S16 · no modifica el repositorio", fontsize=10,
             color=GRIS)
    y = texto(fig, 0.05, 0.845, f"""
En S16 la etiqueta 0 se pone a celdas que están a más de 500 m de toda radiobase. Pero que una celda no tenga torre no quiere decir que no sirva para una torre: puede ser un buen sitio donde ninguna operadora construyó todavía. Si esas celdas entran al entrenamiento como 0, el modelo recibe ejemplos contradictorios: celdas casi iguales a las que tienen torre, marcadas como «no».

La S21 prueba una corrección conocida como aprendizaje con positivos y no etiquetados (PU learning) en dos pasos. Primero se mide cuánto se parece cada celda del fondo a las celdas con torre. Las que se parecen tanto como una torre típica se quitan de la lista de negativos. Después se entrena el mismo modelo de S16 solo con los negativos que quedan (negativos confiables).

Se probaron seis umbrales para decidir qué tanto parecido basta para quitar una celda (percentiles 1, 5, 10, 25, 50 y 75 de la puntuación de las torres). La versión principal es la del percentil 50 (la mediana de las torres): una celda del fondo se quita si puntúa igual o más que la mitad de las torres reales.
""", ancho=100, size=9)
    y -= 0.008
    for i, (v, t, c) in enumerate([
            (f"{es(b['auc'], 3)} → {es(e['auc'], 3)}", "AUC: S16 (pool) → S21", VIOLETA),
            (f"{pct(b['captura_top10'])} → {pct(e['captura_top10'])}", "torres en el 10 % superior", VERDE),
            (pct(fraccion_quitada(e)), "del fondo quitado", NARANJA),
            (f"{fin['sitios_S21_a_1km_de_un_S16']} de 15", "sitios a ≤ 1 km de S16", AMBAR)]):
        tarjeta(fig, 0.05 + i * 0.228, y - 0.085, 0.21, 0.075, v, t, c)
    y -= 0.115
    y = titulo2(fig, 0.05, y, "Resultado en pocas palabras")
    y = texto(fig, 0.05, y, RESUMEN.format(**V), ancho=100, size=9)
    y = titulo2(fig, 0.05, y - 0.008, "Contenido")
    texto(fig, 0.05, y, """
1. El problema: qué significa realmente el 0
2. Los pasos de la S21 dentro de cada pliegue espacial
3. Por qué el umbral importa: puntuación de torres y fondo
4. Resultados de las simulaciones
5. S21 (percentil 50) en detalle
6. Robustez: otras particiones y una parroquia fuera
7. Qué celdas quitó el filtro
8. Sitios recomendados: S16 frente a S21
9. Cómo leer el resultado
10. Qué hacer para resolver el problema
11. Archivos""", ancho=100, size=9)
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 1. problema
    fig = rep.pagina("1. El problema", "Qué significa realmente el 0")
    y = 0.93
    y = titulo2(fig, 0.05, y, "Cómo está armada la etiqueta en S16")
    y = texto(fig, 0.05, y, f"""
• Valor 1 (positivo): las 40 celdas de 100 m que tienen una radiobase LTE y todas las celdas cuyo centro está a 250 m o menos de ellas. Son {e['n_pos']} celdas.
• Valor 0 (pseudo-ausencia): celdas a más de 500 m de toda radiobase (también de las torres que están fuera de la zona). En la zona son {miles(e['n_neg'])} celdas.
• Sin valor: las celdas que están entre 250 y 500 m de una torre no se usan para entrenar. No se sabe si son buenas o malas, así que no se le dice nada al modelo sobre ellas.
• En cada bosque entran todos los positivos y 10 celdas de 0 por cada positivo, sorteadas al azar. El ensamble promedia 10 bosques (20 en el modelo final).
""")
    y = titulo2(fig, 0.05, y - 0.006, "Dónde está el problema")
    y = texto(fig, 0.05, y, """
El 1 sí es un dato: hay una torre ahí. El 0, en cambio, es una suposición. Una celda a más de 500 m de una torre puede ser:
• un mal sitio (páramo, pendiente fuerte, sin población), que es lo que el modelo supone; o
• un buen sitio donde ninguna operadora ha construido todavía, por presupuesto, permisos, o porque una torre cercana ya cubre la zona.

El segundo grupo son justamente las celdas que la tesis quiere encontrar. Cuando una de ellas entra al entrenamiento como 0, el modelo recibe dos mensajes opuestos: «estas variables = torre» (por las celdas con 1) y «estas mismas variables = no torre» (por esa celda con 0). El efecto es que la probabilidad de las zonas parecidas a las de las torres baja, y que el modelo dedica parte de sus cortes a separar celdas que en realidad son iguales.

En estadística esto se llama ruido de etiqueta en una sola dirección: algunos 0 deberían ser 1, pero ningún 1 debería ser 0. El nombre técnico del problema es aprendizaje con positivos y no etiquetados (PU learning): se tienen positivos seguros y un conjunto grande de celdas sin etiqueta real.
""")
    y = titulo2(fig, 0.05, y - 0.006, "Por qué no basta con entrenar solo con los 1")
    y = texto(fig, 0.05, y, """
Un Random Forest aprende a separar dos clases: cada corte de un árbol busca el valor de una variable que deja los 1 de un lado y los 0 del otro. Si solo hay 1, no hay nada que separar y el modelo diría «1» para todas las celdas. Para decidir si una celda «se parece» a las celdas con torre hace falta saber también cómo es una celda común de la zona. Eso es lo que aportan los 0: no dicen «aquí no se puede», dicen «así es el resto del territorio». La S21 conserva esa idea, pero intenta que los 0 sean celdas que de verdad no se parecen a las de las torres.
""")
    y = titulo2(fig, 0.05, y - 0.006, "Un hallazgo al reproducir S16")
    texto(fig, 0.05, y, f"""
En las simulaciones del repositorio (S06 a S20) los 0 se sortean una sola vez para toda la zona ({miles(sims['S16_repro']['n_neg'])} celdas = 10 por positivo) y después cada bosque toma 10 por positivo de ese mismo grupo. Como el grupo ya tiene ese tamaño, los 10 bosques ven casi los mismos 0. Para que la comparación con la S21 sea justa se corrió también «S16_pool»: igual a S16, pero cada bosque sortea sus 0 de todo el fondo ({miles(e['n_neg'])} celdas). El resultado casi no cambia (AUC {es(sims['S16_repro']['auc'], 3)} frente a {es(b['auc'], 3)}; misma captura del 10 %), así que la conclusión de S16 se mantiene. En el modelo final del repositorio los 0 sí se sortean de todo el fondo. La S21 se compara siempre con S16_pool, para que lo único distinto sea el filtro.
""")
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 2. pasos
    fig = rep.pagina("2. Los pasos de la S21", "Dentro de cada pliegue espacial")
    ax = fig.add_axes([0.05, 0.665, 0.9, 0.265])
    diagrama(ax)
    y = 0.65
    y = titulo2(fig, 0.05, y, "Paso 0 · El pliegue espacial (igual que en S16)")
    y = texto(fig, 0.05, y, """
La zona está dividida en bloques de 2 × 2 km, repartidos en 5 grupos. En cada vuelta un grupo queda como prueba y los otros cuatro como entrenamiento. Todo lo que sigue (pasos 1 a 4) usa solo los bloques de entrenamiento. Los bloques de prueba no participan en nada: ni en la puntuación, ni en el umbral, ni en el filtro. Si participaran, el modelo «sabría» algo de las celdas que después se usan para medirlo y el resultado saldría inflado.
""", size=8.4)
    y = titulo2(fig, 0.05, y - 0.004, "Paso 1 · Puntuar todas las celdas sin que el modelo las haya visto")
    y = texto(fig, 0.05, y, f"""
Los bloques de entrenamiento se reparten otra vez en 3 grupos internos. Se entrena el ensamble de S16 con dos grupos y se calcula la probabilidad de las celdas del tercero. Se rota hasta que los tres grupos han sido puntuados. Al final cada celda de entrenamiento, con torre o sin ella, tiene una puntuación calculada por un modelo que no vio su bloque de 2 km.
Esto es necesario porque, si una celda se puntúa con un modelo que la usó como 0, el modelo ya la memorizó como 0 y su puntuación sale baja aunque se parezca mucho a una torre. El filtro no encontraría nada.
""", size=8.4)
    y = titulo2(fig, 0.05, y - 0.004, "Paso 2 · Fijar el umbral con las torres (las «espías»)")
    y = texto(fig, 0.05, y, f"""
Las celdas con torre se puntuaron en el paso 1 igual que el fondo: con un modelo que no las vio. Por eso su puntuación muestra qué valor saca un sitio de torre real cuando el modelo no lo conoce. Se ordenan esas puntuaciones y se toma el percentil elegido como umbral. Con el percentil 50 el umbral es la mediana: la mitad de las torres puntúa por encima y la otra mitad por debajo.
En la literatura este recurso se llama «espías» (Liu et al., 2002): positivos de los que se conoce la respuesta y que se usan para calibrar el umbral, en lugar de ponerlo a mano. Aquí cada torre hace de espía cuando le toca a su grupo interno.
""", size=8.4)
    y = titulo2(fig, 0.05, y - 0.004, "Paso 3 · Quitar del 0 las celdas que superan el umbral")
    y = texto(fig, 0.05, y, f"""
Toda celda del fondo con puntuación igual o mayor que el umbral se parece a las torres al menos tanto como la mitad de las torres reales. Esas celdas salen de la lista de negativos. No pasan a ser 1: no hay una torre ahí, y marcarlas como 1 sería inventar datos. Quedan sin etiqueta, igual que las celdas entre 250 y 500 m.
""", size=8.4)
    y = titulo2(fig, 0.05, y - 0.004, "Paso 4 · Reentrenar y predecir el pliegue de prueba")
    y = texto(fig, 0.05, y, f"""
Se entrena el mismo ensamble de S16 (10 bosques de 300 árboles, hoja mínima de 5, 10 negativos por positivo), pero los negativos se sortean solo entre los confiables. Con ese ensamble se calcula la probabilidad de todas las celdas del grupo de prueba. Al repetir los pasos 1 a 4 para los 5 grupos, cada celda de la zona tiene una probabilidad calculada fuera de muestra, que es la que se evalúa.
""", size=8.4)
    texto(fig, 0.05, y - 0.004, f"""
Ejemplo real (primer pliegue, percentil 50): {pl0['positivos']} positivos y {miles(pl0['fondo_disponible'])} celdas de fondo en entrenamiento; umbral {es(pl0['umbral'], 3)}; se quitaron {miles(pl0['quitadas'])} celdas ({pct(pl0['quitadas'] / pl0['fondo_disponible'], 1)}) y quedaron {miles(pl0['confiables'])} negativos confiables.""",
          size=8.4, weight="bold")
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 3. umbral
    fig = rep.pagina("3. Por qué el umbral importa", "Puntuación de torres y fondo")
    pos_s = celdas.loc[celdas.rol == "positivo", "puntuacion_fondo"].to_numpy()
    neg_s = celdas.loc[celdas.rol.isin(["negativo confiable", "quitada (se parece a torre)"]), "puntuacion_fondo"].to_numpy()
    ax = fig.add_axes([0.1, 0.56, 0.84, 0.33])
    bins = np.logspace(-4, 0, 45)
    ax.hist(np.clip(neg_s, 1e-4, 1), bins=bins, color=GRIS, alpha=0.55, weights=np.full(len(neg_s), 100 / len(neg_s)),
            label="fondo (> 500 m)")
    ax.hist(np.clip(pos_s, 1e-4, 1), bins=bins, color=VIOLETA, histtype="step", lw=1.8,
            weights=np.full(len(pos_s), 100 / len(pos_s)), label="celdas con torre (≤ 250 m)")
    ax.set_xscale("log")
    for i, (p, c) in enumerate(((5, ROJO), (25, NARANJA), (50, VERDE), (75, AZUL))):
        u = np.percentile(pos_s, p)
        ax.axvline(u, color=c, lw=1.3, ls="--")
        ax.text(u, ax.get_ylim()[1] * (0.97 - 0.13 * (i % 2)), f" p{p}\n quita {pct((neg_s >= u).mean())}", color=c, fontsize=7,
                va="top")
    ax.set_xlabel("puntuación fuera de muestra (escala logarítmica)")
    ax.set_ylabel("% de las celdas de cada grupo")
    ax.legend(frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(0, 0.75))
    for s_ in ax.spines.values():
        s_.set_color(BORDE)
    fig.text(0.05, 0.915, "Puntuación del paso 1 en el modelo final (todas las celdas, 5 grupos internos)",
             fontsize=8.5, weight="bold")
    y = 0.5
    y = titulo2(fig, 0.05, y, "Cómo leer la figura")
    y = texto(fig, 0.05, y, f"""
Las barras grises son el fondo y la línea violeta las celdas con torre; cada grupo suma 100 %. Las líneas son los umbrales de cuatro percentiles, con el porcentaje del fondo que quitaría cada uno. Las torres puntúan en general más alto que el fondo (por eso el modelo sirve), pero las dos distribuciones se cruzan mucho.
""")
    y = titulo2(fig, 0.05, y - 0.006, "Lo que muestra")
    texto(fig, 0.05, y, f"""
• Las torres no son homogéneas. La mitad puntúa por encima de {es(np.percentile(pos_s, 50), 3)}, pero el 5 % más bajo puntúa {es(np.percentile(pos_s, 5), 3)} o menos, por debajo de la mayor parte del fondo. Son torres en lugares que no se parecen a los de las demás, por ejemplo en zonas altas o rurales.
• Por eso un umbral bajo es peligroso. Con el percentil 5 se quitaría el {pct((neg_s >= np.percentile(pos_s, 5)).mean())} del fondo: se le dice al modelo que casi todo el territorio «podría ser torre», y solo le quedan como 0 las celdas más extremas (páramo, cumbres). Así el modelo aprende la diferencia fácil (ciudad frente a páramo) y pierde la difícil (qué celda periurbana es mejor que otra).
• Un umbral alto es prudente. Con el percentil 50 solo se quita el fondo que se parece tanto como una torre típica (alrededor del {pct((neg_s >= np.percentile(pos_s, 50)).mean())}). Con el 75 casi no se quita nada y el modelo vuelve a ser S16.
• No hay un umbral «correcto» que salga solo de los datos. Por eso se probaron seis y se compara la tendencia.
""")
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 4. resultados
    fig = rep.pagina("4. Resultados de las simulaciones", "Validación espacial, 5 pliegues")
    filas = [["S16 (repositorio)", "—", es(s16_repo["auc"], 3), pct(s16_repo["captura_top5"]),
              pct(s16_repo["captura_top10"]), pct(s16_repo["captura_top20"]), es(s16_repo["boyce"]),
              f"{s16_repo['matriz'][1][1]} / {s16_repo['matriz'][1][0]}"]]
    for n in nombres:
        s = sims[n]
        filas.append([ETIQ[n], pct(fraccion_quitada(s), 1) if s["pu_percentil"] else "—", es(s["auc"], 3),
                      pct(s["captura_top5"]), pct(s["captura_top10"]), pct(s["captura_top20"]), es(s["boyce"]),
                      f"{s['matriz'][1][1]} / {s['matriz'][1][0]}"])
    tabla(fig, [0.05, 0.62, 0.9, 0.3], filas, ["Simulación", "Quitado", "AUC", "Torres 5 %", "Torres 10 %",
                                                "Torres 20 %", "Boyce", "Torres VP / FN"],
          anchos=[0.25, 0.11, 0.08, 0.1, 0.1, 0.1, 0.08, 0.13], resaltar=[2, 7])
    ax = fig.add_axes([0.1, 0.45, 0.37, 0.21])
    ax2 = fig.add_axes([0.58, 0.45, 0.37, 0.21])
    ps = [1, 5, 10, 25, 50, 75]
    xs = [fraccion_quitada(sims[f"S21_pu_p{p:02d}"]) * 100 for p in ps]
    for a, m, t in ((ax, "auc", "AUC"), (ax2, "captura_top10", "Torres en el 10 % superior")):
        vals = [sims[f"S21_pu_p{p:02d}"][m] * (100 if m != "auc" else 1) for p in ps]
        a.plot(xs, vals, "o-", color=VIOLETA, lw=1.5)
        for x_, v_, p in zip(xs, vals, ps):
            a.annotate(f"p{p}", (x_, v_), textcoords="offset points", xytext=(3, 4), fontsize=6.5)
        ref = b[m] * (100 if m != "auc" else 1)
        a.axhline(ref, color=VERDE, ls="--", lw=1.2)
        a.text(max(xs), ref, "S16_pool", color=VERDE, fontsize=7, ha="right", va="bottom")
        a.set_xlabel("% del fondo quitado por el filtro", fontsize=7.5)
        a.set_title(t, fontsize=8, weight="bold")
        for s_ in a.spines.values():
            s_.set_color(BORDE)
    y = 0.4
    y = titulo2(fig, 0.05, y, "Qué pasó")
    texto(fig, 0.05, y, RESULTADOS.format(**V))
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 5. S21 p50 detalle
    fig = rep.pagina("5. S21 con umbral en el percentil 50", "Simulación principal")
    for i, (v, t, c) in enumerate([(es(e["auc"], 3), "AUC torres vs. fondo", VIOLETA),
                                   (pct(e["captura_top10"]), "torres en el 10 % sup.", VERDE),
                                   (pct(e["captura_top20"]), "torres en el 20 % sup.", AZUL),
                                   (es(e["boyce"]), "índice de Boyce", NARANJA)]):
        tarjeta(fig, 0.05 + i * 0.228, 0.85, 0.21, 0.065, v, t, c)
    ax1 = fig.add_axes([0.1, 0.58, 0.3, 0.22])
    matriz(ax1, e["matriz"], "Matriz de confusión (10 % sup. = «apta»)")
    ax2 = fig.add_axes([0.57, 0.585, 0.37, 0.215])
    roc(ax2, [b, e], [GRIS, VIOLETA])
    ax2.get_legend().get_texts()[0].set_text(f"S16_pool · AUC {es(b['auc'], 3)}")
    ax2.get_legend().get_texts()[1].set_text(f"S21 p50 · AUC {es(e['auc'], 3)}")
    ax3 = fig.add_axes([0.03, 0.2, 0.46, 0.32])
    geo.dibujar(ax3, percentil(b["prob"]), "magma", 0, 100, prob_torres=geo.torres_en_top10(b["prob"]),
                titulo="S16_pool")
    ax4 = fig.add_axes([0.51, 0.2, 0.46, 0.32])
    geo.dibujar(ax4, percentil(e["prob"]), "magma", 0, 100, prob_torres=geo.torres_en_top10(e["prob"]),
                titulo="S21 · percentil 50")
    fig.text(0.5, 0.535, "Percentil de probabilidad fuera de muestra (claro = más probable) · verde = torre en el "
                         "10 % superior, rojo = no encontrada", ha="center", fontsize=7.5, weight="bold")
    texto(fig, 0.05, 0.18, DETALLE.format(**V), size=8.4)
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 6. robustez
    fig = rep.pagina("6. Robustez", "Otras particiones y una parroquia fuera")
    y = texto(fig, 0.05, 0.93, """
Con 40 torres una sola partición de bloques puede favorecer a un modelo por suerte. Se repitió la validación con 5 particiones distintas de los bloques (semillas 1 a 5) para S16_pool y para la S21 con percentil 50. Además se corrió la prueba más dura del reporte original (S20): cada parroquia la predice un modelo que no vio ninguna celda de ella, y en la S21 el filtro también se calcula sin esa parroquia.
""")
    filas = []
    for n, et in (("S16_pool", "S16_pool"), (ELEGIDA, "S21 · p50")):
        filas.append([et + " · 5 particiones", f"{es(est.loc[n, ('auc', 'mean')], 3)} ± {es(est.loc[n, ('auc', 'std')], 3)}",
                      f"{pct(est.loc[n, ('captura_top10', 'mean')])} ± {pct(est.loc[n, ('captura_top10', 'std')])}",
                      f"{pct(est.loc[n, ('captura_top20', 'mean')])} ± {pct(est.loc[n, ('captura_top20', 'std')])}",
                      f"{es(est.loc[n, ('boyce', 'mean')])} ± {es(est.loc[n, ('boyce', 'std')])}"])
    for n, et in (("S16_pool", "S16_pool"), (ELEGIDA, "S21 · p50")):
        s = par[n]
        filas.append([et + " · parroquia fuera", es(s["auc"], 3), pct(s["captura_top10"]), pct(s["captura_top20"]),
                      es(s["boyce"])])
    tabla(fig, [0.05, y - 0.17, 0.9, 0.15], filas, ["Validación", "AUC", "Torres 10 %", "Torres 20 %", "Boyce"],
          anchos=[0.32, 0.17, 0.17, 0.17, 0.17])
    axs = [fig.add_axes([0.08 + i * 0.235, y - 0.43, 0.18, 0.2]) for i in range(4)]
    for a, (m, t) in zip(axs, (("auc", "AUC"), ("captura_top10", "Torres 10 %"), ("captura_top20", "Torres 20 %"),
                               ("boyce", "Boyce"))):
        datos = [estab.loc[estab.sim == n, m] for n in ("S16_pool", ELEGIDA)]
        a.boxplot(datos, widths=0.5, medianprops=dict(color=VIOLETA))
        for i_, d_ in enumerate(datos):
            a.scatter(np.full(len(d_), i_ + 1), d_, s=10, color=GRIS, zorder=3)
        a.set_xticks([1, 2], ["S16", "S21"], fontsize=7)
        a.set_title(t, fontsize=8, weight="bold")
        for s_ in a.spines.values():
            s_.set_color(BORDE)
    texto(fig, 0.05, y - 0.47, ROBUSTEZ.format(**V))
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 7. celdas quitadas
    fig = rep.pagina("7. Qué celdas quitó el filtro", "Modelo final, percentil 50")
    codigo = celdas.rol.map({"positivo": 0, "negativo confiable": 1, "quitada (se parece a torre)": 2,
                             "fuera del entrenamiento": 3}).to_numpy(float)
    cmap = ListedColormap([VIOLETA, "#d9d6cc", NARANJA, "#f3f2ee"])
    ax = fig.add_axes([0.05, 0.5, 0.9, 0.42])
    geo.dibujar(ax, codigo, cmap, -0.5, 3.5, torres=False)
    for c, t in ((VIOLETA, "positivo (≤ 250 m de torre)"), (NARANJA, "quitada del 0 (se parece a torre)"),
                 ("#d9d6cc", "negativo confiable"), ("#f3f2ee", "no se usa (250–500 m)")):
        ax.scatter([], [], marker="s", s=40, color=c, label=t, edgecolor=BORDE, lw=0.4)
    ax.legend(loc="lower left", fontsize=7, frameon=True)
    q = celdas[celdas.rol == "quitada (se parece a torre)"]
    ok = celdas[celdas.rol == "negativo confiable"]
    po = celdas[celdas.rol == "positivo"]
    filas = []
    for et, g in (("Positivos", po), ("Quitadas del 0", q), ("Negativos confiables", ok)):
        filas.append([et, miles(len(g)), f"{g.dist_area_urbana_m.median():.0f} m", f"{g.dist_radiobase_m.median():.0f} m",
                      f"{g.pct_deficit_todas.mean():.0f} %"])
    tabla(fig, [0.05, 0.36, 0.9, 0.1], filas, ["Grupo", "Celdas", "Dist. área urbana*",
                                              "Dist. a una torre*", "Déficit 4G (3 op.)"],
          anchos=[0.24, 0.12, 0.22, 0.22, 0.2])
    fig.text(0.05, 0.335, "* medianas · déficit 4G = promedio del % de la celda sin cobertura de las tres operadoras",
             fontsize=7, color=GRIS)
    texto(fig, 0.05, 0.3, QUITADAS.format(**V))
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 8. sitios
    fig = rep.pagina("8. Sitios recomendados", "S16 frente a S21 (modelo final)")
    ax = fig.add_axes([0.05, 0.56, 0.9, 0.37])
    p21 = celdas.prob_S21.to_numpy()
    geo.dibujar(ax, percentil(p21), "Greys", 0, 140, torres=True)
    ax.scatter(rec16.x, rec16.y, s=55, facecolor="none", edgecolor=AZUL, lw=1.6, zorder=6, label="sitios S16")
    ax.scatter(rec21.x, rec21.y, s=40, marker="^", color=NARANJA, edgecolor="white", lw=0.5, zorder=7,
               label="sitios S21 (p50)")
    for _, r in rec21.iterrows():
        ax.annotate(str(r.rango), (r.x, r.y), xytext=(3, 3), textcoords="offset points", fontsize=6, color=NARANJA)
    ax.scatter([], [], s=9, c="#33cc66", label="radiobase existente")
    ax.legend(loc="lower left", fontsize=7)
    filas = []
    for i in range(15):
        a_, b_ = rec16.iloc[i], rec21.iloc[i]
        filas.append([i + 1, f"{a_.parroquia} · {a_.barrio_cercano}"[:30], f"{a_.percentil_zona:.0f}",
                      f"{b_.parroquia} · {b_.barrio_cercano}"[:30], f"{b_.percentil_zona:.0f}"])
    tabla(fig, [0.05, 0.19, 0.9, 0.34], filas, ["#", "S16: parroquia · barrio", "Perc. zona", "S21: parroquia · barrio",
                                               "Perc. zona"], anchos=[0.05, 0.36, 0.09, 0.36, 0.09], size=7)
    texto(fig, 0.05, 0.19, SITIOS.format(**V), size=8.2)
    rep.cerrar(fig)

    # ------------------------------------------------------------------ 9-10. lectura y solución
    for titulo, sub, cuerpo in LECTURA:
        fig = rep.pagina(titulo, sub)
        y = 0.93
        for t, s in cuerpo:
            if t:
                y = titulo2(fig, 0.05, y - 0.004, t)
            y = texto(fig, 0.05, y, s.format(**V), size=8.5)
        rep.cerrar(fig)

    # ------------------------------------------------------------------ 11. archivos
    fig = rep.pagina("11. Archivos", "Sandbox Freddy / S21")
    texto(fig, 0.05, 0.93, """
Todo está en Sandboxes/Sandbox Freddy/S21. El repositorio no se modificó: los scripts solo leen el dataset y las funciones de Metodologia/pipeline/scripts.

• s21_pu.py: simulaciones. «simulaciones» corre S16_repro, S16_pool y la S21 con los percentiles 1, 5, 10 y 25; «extra» corre los percentiles 50 y 75; «robustez 50» corre las 5 particiones y la validación por parroquia; «final 50» entrena el modelo final y elige los 15 sitios.
• reporte_s21.py: genera este PDF.
• resultados/S*.json: métricas de cada simulación (mismo formato que las del repositorio, más el detalle del filtro por pliegue: umbral, celdas quitadas y negativos confiables).
• resultados/S*_prob.npy: probabilidad fuera de muestra de las 25 069 celdas.
• resultados/S21_*_quitada.npy: fracción de pliegues en que cada celda fue quitada del 0.
• resultados/estabilidad.csv: las 5 particiones de S16_pool y S21 p50.
• resultados/celdas_final.csv: probabilidad de S16 y S21 en el modelo final, puntuación del paso 1 y papel de cada celda (positivo, negativo confiable, quitada, no usada).
• resultados/sitios_S16_final.csv y sitios_S21_final.csv: los 15 sitios recomendados de cada modelo.
• resultados/final_resumen.json: umbral, celdas quitadas, sitios en común y control de reproducción (correlación con la predicción del repositorio).
• log_*.txt: salida de consola de cada corrida.

Para volver a correr todo (desde la carpeta S21, con el entorno del pipeline):
  ..\\..\\..\\Metodologia\\pipeline\\.venv\\Scripts\\python.exe s21_pu.py simulaciones
  (luego: extra, robustez 50, final 50) y python reporte_s21.py

Referencias
• Liu, B., Lee, W. S., Yu, P. S. y Li, X. (2002). Partially supervised classification of text documents. ICML.
• Elkan, C. y Noto, K. (2008). Learning classifiers from only positive and unlabeled data. KDD.
• Mordelet, F. y Vert, J.-P. (2014). A bagging SVM to learn from positive and unlabeled examples. Pattern Recognition Letters.
• Bekker, J. y Davis, J. (2020). Learning from positive and unlabeled data: a survey. Machine Learning.
• Hirzel, A. H. et al. (2006). Evaluating the ability of habitat suitability models to predict species presences (índice de Boyce). Ecological Modelling.
""")
    rep.cerrar(fig)
    rep.fin()
    print("PDF:", PDF)


def miles(n):
    return f"{n:,.0f}".replace(",", " ")


def diagrama(ax):
    from matplotlib.patches import FancyBboxPatch
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    def caja(x, y, w, h, s, c, tc="white"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.2", fc=c, ec="none"))
        ax.text(x + w / 2, y + h / 2, s, ha="center", va="center", color=tc, fontsize=7.4, weight="bold")

    def flecha(x1, y1, x2, y2):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=GRIS, lw=1.3))
    caja(0, 7.2, 2.2, 2.4, "Paso 0\nZona en bloques de 2 km\n4 grupos entrenan\n1 grupo prueba", TINTA)
    caja(2.75, 7.2, 2.2, 2.4, "Paso 1\nPuntuar torres y fondo\ncon 3 grupos internos\n(sin ver su bloque)", VIOLETA)
    caja(5.5, 7.2, 2.0, 2.4, "Paso 2\nUmbral = percentil p\nde la puntuación\nde las torres", AZUL)
    caja(8.05, 7.2, 1.95, 2.4, "Paso 3\nFondo ≥ umbral\nsale del 0\n(queda sin etiqueta)", NARANJA)
    caja(5.5, 3.4, 4.5, 2.4, "Paso 4\nEnsamble de S16 con todos los positivos\ny 10 negativos confiables por positivo\n→ probabilidad del grupo de prueba", VERDE)
    caja(0, 3.4, 4.95, 2.4, "Se repite para los 5 grupos de prueba:\ncada celda de la zona recibe una probabilidad\nde un modelo que no vio su bloque", "#bdbab0", TINTA)
    flecha(2.22, 8.4, 2.73, 8.4)
    flecha(4.97, 8.4, 5.48, 8.4)
    flecha(7.52, 8.4, 8.03, 8.4)
    flecha(9.0, 7.15, 9.0, 5.85)
    flecha(5.45, 4.6, 4.98, 4.6)
    ax.text(0, 1.9, "Lo único distinto de S16 son los pasos 1 a 3. Los bloques de prueba nunca participan en ellos.",
            fontsize=7.6, color=GRIS, style="italic")


ETIQ = {"S16_repro": "S16 reproducida", "S16_pool": "S16_pool (referencia)",
        **{f"S21_pu_p{p:02d}": f"S21 · percentil {p}" for p in (1, 5, 10, 25, 50, 75)}}

RESUMEN = """
Según las métricas, quitar del 0 las celdas parecidas a una torre no mejoró el modelo. Con el percentil 50 el AUC pasa de {auc16} a {auc21} y las torres en el 10 % superior, de {c16} a {c21}. Mientras más fondo se quita, peor sale. Parte de esa caída es esperable por cómo se mide (sección 9), pero no hay ninguna señal de mejora. En el modelo final el orden de las celdas casi no cambia (correlación de rangos {rho}) y {comunes} de los 15 sitios recomendados son los mismos ({cerca} quedan a 1 km o menos de uno de S16). Conclusión: el ruido del 0 existe, pero S16 ya lo tolera. La S21 sirve como prueba de sensibilidad para la memoria, no como reemplazo de S16."""

RESULTADOS = """
• S16 reproducida da exactamente las mismas cifras que el repositorio, y S16_pool (los 0 sorteados de todo el fondo) casi lo mismo: el código de la prueba es comparable con el original.
• Ningún umbral mejora a S16_pool en AUC ni en torres del 10 % superior. La tendencia es clara: mientras más fondo se quita, más baja el AUC (de {auc16} sin filtro a {auc75} con p75, {auc50} con p50 y {auc01} con p1).
• Los umbrales bajos (p1 a p10) quitan entre el 58 y el 85 % del fondo y bajan el AUC a ≈ 0,80. Le quitan al modelo justo los ejemplos difíciles, que son los que le enseñan a distinguir una celda periurbana buena de otra regular.
• El índice de Boyce casi no se mueve (S16_pool {b16}; S21 p5 {b05}): las clases de probabilidad alta siguen teniendo más torres de lo esperado por azar. El orden general se conserva aunque el AUC baje.
• La captura del 10 % salta de un umbral a otro (p25 sale peor que p10) porque cada torre vale 2,5 puntos: con 40 torres, una o dos que crucen el límite mueven mucho la cifra. Por eso se lee junto con el AUC, que usa todas las celdas.
• Con p75 el filtro quita muy poco (≈ 2 %) y el resultado es igual a S16_pool. Con p50 la pérdida es pequeña ({auc50} frente a {auc16}; {c50} frente a {c16} de torres en el 10 %, es decir 3 torres de 40)."""

DETALLE = """
La S21 encuentra {vp21} torres en el 10 % superior, frente a {vp16} de S16_pool. Los dos mapas son casi iguales: la probabilidad se concentra en la franja periurbana que rodea a Cuenca. La diferencia está en el borde de esa franja: al no tener ya como 0 las celdas parecidas a las de las torres, la S21 reparte la probabilidad alta en más celdas de la franja, y algunas torres que estaban justo en el límite del 10 % quedan fuera. Es el efecto que se explica en la sección 9: la S21 sube celdas sin torre, y esas celdas ocupan puestos del 10 % superior."""

ROBUSTEZ = """
{veredicto_rob} Promedio de 5 particiones: AUC {a16} (S16_pool) frente a {a21} (S21); torres en el 10 % superior {ec16} frente a {ec21}. Dejando fuera una parroquia entera: AUC {pa16} frente a {pa21}; torres en el 10 % superior {pc16} frente a {pc21}.
En las 5 particiones la S21 queda por debajo en las dos métricas, sin excepción, y la diferencia en torres del 10 % (≈ 4 torres de 40) es mayor que en la partición principal. Dejando fuera una parroquia, los dos modelos empatan en AUC y en el 10 % superior, y la S21 queda algo por debajo en el 20 %. La diferencia con S16 no es suerte de la partición: el filtro no ayuda a encontrar torres en lugares que el modelo no conoce."""

QUITADAS = """
En el modelo final el filtro (percentil 50) quitó {nq} celdas, el {fq} del fondo. No están repartidas al azar: la distancia mediana al área urbana es {dq} m, casi igual a la de los positivos ({dpo} m) y muy lejos de la de los negativos confiables ({dok} m). Las parroquias donde más fondo se quitó son {parr}. Es decir, el filtro hace lo que debe: saca del 0 la franja periurbana sin torre, que tiene el mismo terreno, población y distancia a la ciudad que los alrededores de las torres.
Dato importante para la tesis: de las {cand} celdas candidatas a sitio nuevo (déficit 4G de las tres operadoras y a más de 1 km de toda torre), el filtro solo quitó {cand_q}. El ruido del 0 está sobre todo cerca de la ciudad, donde ya hay cobertura. En las zonas con déficit, que son las que importan para recomendar, casi no hay celdas «contradictorias»."""

SITIOS = """
{comunes} de los 15 sitios son la misma celda en los dos modelos y {cerca} de los 15 sitios de S21 están a 1 km o menos de uno de S16. Los demás cambian de celda dentro de las mismas parroquias. Los sitios que aparecen en los dos modelos son los más robustos: no dependen de cómo se trate el 0. El percentil mediano de los sitios en la zona es {p16} (S16) y {p21med} (S21): ninguno llega al 10 % superior, porque las celdas con déficit están lejos de la franja donde el modelo concentra la probabilidad (ver sección 10)."""

LECTURA = [
    ("9. Cómo leer el resultado", "Guía de interpretación", [
        ("Por qué las métricas pueden castigar a la S21 aunque funcione", """
Las métricas se calculan siempre sobre el mismo conjunto de evaluación: las 40 celdas con torre (1) frente a todo el fondo a más de 500 m (0). Ese conjunto incluye, como 0, las celdas que la S21 dejó de considerar 0 a propósito.
• Torres en el 10 % superior. El 10 % superior tiene un tamaño fijo: 2 507 celdas. Si la S21 sube en el ranking a una celda periurbana sin torre (que es justo lo que se busca), esa celda ocupa uno de los 2 507 puestos y empuja hacia afuera a la celda que estaba en el límite, que a veces es una torre. Un modelo mejor para recomendar sitios nuevos puede perder torres en esta métrica.
• AUC. Cuenta cuántas veces una torre queda por encima de una celda del fondo. Si una celda del fondo que en realidad es buen sitio queda por encima de una torre, el AUC lo cuenta como error, aunque no lo sea. Por eso, en un problema de positivos y no etiquetados, el AUC medido es un límite inferior del verdadero (Bekker y Davis, 2020).
• Índice de Boyce. Compara cuántas torres hay en cada clase de probabilidad con cuántas habría por azar según el área de esa clase. Es la métrica que menos castiga marcar como probables celdas sin torre, y por eso es la más justa para comparar S16 con S21.
"""),
        ("Qué se puede concluir y qué no", """
• Si la S21 hubiera subido el AUC o la captura, sería una prueba fuerte de mejora, porque lo habría logrado con una medición que la perjudica. No pasó.
• Una caída pequeña (p50: {dauc} de AUC, 3 torres de 40 en el 10 %) no prueba que la S21 sea peor, porque cabe dentro del sesgo descrito arriba. Una caída grande (p1 a p10: hasta {dauc01} de AUC y un tercio menos de torres) sí indica que el filtro quitó información útil.
• Como las métricas no deciden solas, la comparación se completa con cuatro revisiones que no dependen de la etiqueta del fondo:
"""),
        ("Las cuatro revisiones y cómo leerlas", """
1. ¿Dónde están las celdas quitadas? Si el filtro funciona, deben parecerse a los alrededores de las torres; si cayeran al azar, el filtro solo estaría agregando ruido. Resultado: distancia mediana al área urbana {dq} m, frente a {dpo} m de los positivos y {dok} m de los confiables. El filtro es coherente.
2. ¿Cambia el orden general de la zona? Se compara el orden de las 25 069 celdas en los dos modelos finales. Resultado: correlación de rangos {rho}. El orden casi no cambia: el ruido del 0 apenas mueve el modelo.
3. ¿Cambian los sitios recomendados? Si cambiaran casi todos, el resultado de la tesis dependería de una decisión de etiquetado. Resultado: {comunes} iguales y {cerca} de 15 a menos de 1 km. La mayoría se mantiene.
4. ¿Es estable en otras particiones y en parroquias que no vio? Resultado: la S21 queda por debajo en las 5 particiones y empata con S16 cuando se deja fuera una parroquia. No hay una ganancia escondida.
"""),
        ("Lectura final", """
El problema que se planteó es real: hay celdas con 0 que se parecen a las celdas con torre ({fq} del fondo con el criterio de la mediana). Pero corregirlo no mejora la capacidad de encontrar torres y casi no cambia el orden de la zona ni los sitios recomendados. La explicación más probable es que el ensamble de S16 ya amortigua ese ruido: cada bosque ve solo 10 celdas de fondo por positivo, sorteadas de más de 22 000, así que una celda «contradictoria» casi nunca pesa en un bosque, y el promedio de los bosques la diluye. Además, esas celdas están cerca de la ciudad, no en las zonas con déficit donde se recomiendan sitios.
"""),
    ]),
    ("10. Qué hacer para resolver el problema", "Recomendaciones", [
        ("1. Mantener S16 como modelo de la tesis", """
La S21 no la mejora en ninguna prueba y agrega una decisión más (el percentil del umbral) que habría que justificar ante el tribunal. S16 es más simple y rinde igual o mejor.
"""),
        ("2. Resolver la contradicción en la forma de explicar el 0", """
La contradicción desaparece si el 0 no se presenta como «celda no apta», sino como lo que es: una muestra del fondo del territorio. En la memoria conviene escribir:
• la etiqueta es de presencia y pseudo-ausencia (presencia-fondo): el 1 es un sitio elegido por una operadora y el 0 es una celda del resto de la zona, no un sitio descartado;
• la salida del modelo es un índice relativo de parecido con los sitios ya elegidos, útil para ordenar celdas, no la probabilidad real de que una celda sea apta. Por eso se usa el ranking (percentil) y no un umbral de 0,5.
"""),
        ("3. Incluir la S21 como análisis de sensibilidad", """
Es un argumento a favor de la tesis: muestra que el resultado no depende de cómo se trate el 0. Texto sugerido: «Para medir el efecto de las pseudo-ausencias contaminadas se repitió el entrenamiento retirando del fondo las celdas cuya puntuación fuera de muestra superaba la mediana de las celdas con radiobase (PU learning en dos pasos). El orden de las celdas se mantuvo (ρ = {rho}), {comunes} de los 15 sitios recomendados coincidieron y las métricas no mejoraron, por lo que se conserva la configuración S16.»
"""),
        ("4. Medir con métricas de presencia", """
Reportar como principales la captura de torres en el 10 % y 20 % superior y el índice de Boyce. El AUC se reporta aclarando que, con pseudo-ausencias, es un límite inferior. Ya es lo que hace el reporte de S16; la S21 confirma por qué es la decisión correcta.
"""),
        ("5. Dar prioridad a los sitios que no dependen del modelo", """
Los {comunes} sitios que aparecen en S16 y en S21 (y los que quedan a menos de 1 km entre los dos) son los más defendibles: aparecen con o sin corrección del 0. Se pueden presentar como prioridad 1, y los que solo aparecen en uno de los dos modelos como prioridad 2.
"""),
        ("6. Lo que de verdad reduce el ruido: mejores datos, no más modelo", """
El ruido del 0 viene de no saber por qué una celda no tiene torre. Ningún ajuste del algoritmo lo resuelve del todo; lo que lo reduce es información nueva:
• Validación en el tiempo: si ARCOTEL o las operadoras tienen radiobases LTE instaladas después de la fecha del dataset, ver en qué percentil caen. Es la mejor prueba posible, porque mide si el modelo anticipa torres reales nuevas.
• Revisión de expertos: pedir a ingenieros de una operadora (por ejemplo CNT) que revisen las celdas del 10 % superior sin torre. Las que descarten por razones técnicas serían ausencias verdaderas.
• Visita de campo a los sitios de prioridad 1.
"""),
        ("7. Lo que no conviene hacer", """
• Usar umbrales bajos (p1 a p10): quitan más de la mitad del fondo y dañan el modelo.
• Convertir en 1 las celdas quitadas: sería inventar torres.
• Usar la cobertura 4G como variable para decidir qué es un 0 verdadero: es la misma fuga de información que S15.
"""),
        ("Una observación aparte", """
Los sitios recomendados quedan entre los percentiles {pmin} y {pmax} de la zona, no en el 10 % superior. No es por el ruido del 0: las celdas con déficit de cobertura están lejos de la franja donde las operadoras ya construyeron. Conviene decirlo en la memoria: el modelo ordena «parecido a donde se construye»; el filtro de déficit agrega «donde falta cobertura»; y el sitio recomendado es el mejor compromiso entre las dos cosas, no una celda que el modelo marque como casi segura.
"""),
    ]),
]


def valores(sims, b, e, est, par, fin, celdas, rec16, rec21):
    q = celdas[celdas.rol == "quitada (se parece a torre)"]
    ok = celdas[celdas.rol == "negativo confiable"]
    po = celdas[celdas.rol == "positivo"]
    porp = (q.parroquia.value_counts() / pd.concat([q, ok]).parroquia.value_counts()).dropna()
    cand = celdas[(celdas.pct_deficit_todas >= 50) & (celdas.dist_radiobase_m > 1000)]
    m = lambda n, k: est.loc[n, (k, "mean")]  # noqa: E731
    gana = m(ELEGIDA, "auc") > m("S16_pool", "auc") or m(ELEGIDA, "captura_top10") > m("S16_pool", "captura_top10")
    return {
        "auc16": es(b["auc"], 3), "auc21": es(e["auc"], 3), "auc50": es(e["auc"], 3),
        "auc75": es(sims["S21_pu_p75"]["auc"], 3), "auc01": es(sims["S21_pu_p01"]["auc"], 3),
        "c16": pct(b["captura_top10"]), "c21": pct(e["captura_top10"]), "c50": pct(e["captura_top10"]),
        "b16": es(b["boyce"]), "b05": es(sims["S21_pu_p05"]["boyce"]),
        "vp16": b["matriz"][1][1], "vp21": e["matriz"][1][1],
        "dauc": es(b["auc"] - e["auc"], 3), "dauc01": es(b["auc"] - sims["S21_pu_p01"]["auc"], 3),
        "a16": es(m("S16_pool", "auc"), 3), "a21": es(m(ELEGIDA, "auc"), 3),
        "ec16": pct(m("S16_pool", "captura_top10")), "ec21": pct(m(ELEGIDA, "captura_top10")),
        "pa16": es(par["S16_pool"]["auc"], 3), "pa21": es(par[ELEGIDA]["auc"], 3),
        "pc16": pct(par["S16_pool"]["captura_top10"]), "pc21": pct(par[ELEGIDA]["captura_top10"]),
        "veredicto_rob": ("Con otras particiones la S21 llega a superar a S16 en alguna métrica." if gana else
                          "Con otras particiones el resultado se repite."),
        "comunes": fin["sitios_comunes"], "cerca": fin["sitios_S21_a_1km_de_un_S16"],
        "rho": es(celdas.prob_S16.corr(celdas.prob_S21, method="spearman"), 2),
        "nq": miles(len(q)), "fq": pct(len(q) / (len(q) + len(ok))),
        "dq": f"{q.dist_area_urbana_m.median():.0f}", "dok": f"{ok.dist_area_urbana_m.median():.0f}",
        "dpo": f"{po.dist_area_urbana_m.median():.0f}",
        "parr": ", ".join(f"{p_} ({pct(v_)} de su fondo)" for p_, v_ in porp.sort_values(ascending=False).head(3).items()),
        "cand": miles(len(cand)), "cand_q": int((cand.rol == "quitada (se parece a torre)").sum()),
        "p16": f"{rec16.percentil_zona.median():.0f}", "p21med": f"{rec21.percentil_zona.median():.0f}",
        "pmin": f"{min(rec16.percentil_zona.min(), rec21.percentil_zona.min()):.0f}",
        "pmax": f"{max(rec16.percentil_zona.max(), rec21.percentil_zona.max()):.0f}",
    }


if __name__ == "__main__":
    main()
