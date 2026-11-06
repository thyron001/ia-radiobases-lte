"""Reporte PDF de la sesión 5 (modelo con vías): salidas/reporte_sesion5.pdf.

Lee las salidas de los demás scripts (seleccion_*.json, comparacion.json, ajuste_rf.json,
prueba_torres_ocultas.json, modelo_final.joblib, sitios_recomendados.csv, prediccion_celdas.csv).
Uso:  python reporte_sesion5.py
"""
import json
import textwrap

import geopandas as gpd
import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from modelo_sitios_comun import GRUPO, METODOLOGIA, SALIDAS, SESION4, cargar  # noqa: E402

BASE = SALIDAS.parent
S4 = METODOLOGIA / "pipeline" / "sesion_4_sin_distancias" / "salidas"
AZUL, ROJO, VERDE, GRIS, NARANJA = "#1f6feb", "#d73a49", "#2ea043", "#8b949e", "#f39c12"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25})
NOMBRES = {"S4_16": "Sesión 4 (16 variables)", "SinVias_12": "Sin vías, 12 var.", "SinVias_19": "Sin vías, 19 var.",
           "ConVias_10": "Con vías (todas), 10 var.", "ConVias_10_b": "Con vías sin servicio, 10 var. (elegido)",
           "ConVias_10_c": "Solo vías jerárquicas, 10 var.", "ConVias_12": "Con vías (todas), 12 var.",
           "ConVias_12_b": "Con vías sin servicio, 12 var.", "ConVias_12_c": "Solo vías jerárquicas, 12 var.",
           "ConVias_23": "Con vías (todas), 23 var.", "ConVias_23_b": "Con vías sin servicio, 23 var.",
           "ConVias_23_c": "Solo vías jerárquicas, 23 var."}


def cargar_json(nombre):
    return json.loads((SALIDAS / nombre).read_text(encoding="utf-8"))


def pagina_texto(pdf, titulo, parrafos, ancho=105):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.94, titulo, fontsize=15, fontweight="bold")
    y = 0.90
    for p in parrafos:
        negrita = p.startswith("##")
        txt = p.lstrip("# ")
        lineas = textwrap.wrap(txt, ancho if not negrita else 80) or [""]
        for ln in lineas:
            fig.text(0.08, y, ln, fontsize=11 if negrita else 9.5, fontweight="bold" if negrita else "normal",
                     va="top")
            y -= 0.022 if not negrita else 0.026
        y -= 0.010
    pdf.savefig(fig)
    plt.close(fig)


def gini_modelo(ruta):
    d = joblib.load(ruta)
    return dict(zip(d["predictores"], np.mean([m.feature_importances_ for m in d["modelos"]], axis=0)))


def main():
    df = cargar()
    sel_c, sel_s = cargar_json("seleccion_con_vias.json"), cargar_json("seleccion_sin_vias.json")
    comp, ajuste = cargar_json("comparacion.json"), cargar_json("ajuste_rf.json")
    ocultas = cargar_json("prueba_torres_ocultas.json")
    cfg = cargar_json("config_final.json")
    rec = pd.read_csv(SALIDAS / "sitios_recomendados.csv")
    pred = pd.read_csv(SALIDAS / "prediccion_celdas.csv")
    rec4 = pd.read_csv(S4 / "sitios_recomendados.csv")
    g_nuevo = gini_modelo(SALIDAS / "modelo_final.joblib")
    g_s4 = gini_modelo(S4 / "modelo_final.joblib")
    elegido, base = comp["ConVias_10_b"], comp["S4_16"]
    dif = np.array(elegido["aucs"]) - np.array(base["aucs"])
    dif_sv = np.array(elegido["aucs"]) - np.array(comp["SinVias_19"]["aucs"])
    n_torres = int((df.hay_radiobase == 1).sum())

    with PdfPages(SALIDAS / "reporte_sesion5.pdf") as pdf:
        # 1. Resumen
        pagina_texto(pdf, "Sesión 5 · Modelo de sitios LTE con vías", [
            "## Qué se hizo",
            "Se partió del modelo de la sesión 4 (Random Forest de presencia / pseudo-ausencia, 16 variables, sin "
            "distancias a la ciudad). No se volvieron a correr las simulaciones S1–S20. Se agregaron las vías de "
            "OpenStreetMap y otras variables de terreno, y se quitaron variables hasta que cada una de las que "
            "quedan tuviera una ganancia de Gini alta, comprobando en cada paso que el modelo no empeorara con una "
            "validación sin fuga.",
            "## Resultado principal",
            f"Las vías aportan. Con semillas nuevas, el conjunto elegido (10 variables) tiene AUC "
            f"{elegido['auc']:.3f} ± {elegido['auc_std']:.3f} frente a {base['auc']:.3f} ± {base['auc_std']:.3f} del "
            f"modelo de la sesión 4 (diferencia media {dif.mean():+.3f}, positiva en {int((dif > 0).sum())} de "
            f"{len(dif)} repartos). La captura de torres en el 10 % superior pasa de {base['captura10'] * 100:.0f} % "
            f"a {elegido['captura10'] * 100:.0f} %. Sin vías, ningún conjunto supera al de la sesión 4: el avance "
            "viene de las vías, no de quitar o agregar variables de terreno.",
            f"En la prueba de torres ocultas (30 torres) la mejora es más modesta: el 10 % superior encuentra "
            f"{ocultas['ConVias_10_b']['top10'] * 100:.0f} % de las torres frente a {ocultas['S4_16']['top10'] * 100:.0f} % "
            f"y el 20 % superior {ocultas['ConVias_10_b']['top20'] * 100:.0f} % frente a "
            f"{ocultas['S4_16']['top20'] * 100:.0f} %, pero en el 5 % superior es peor "
            f"({ocultas['ConVias_10_b']['top5'] * 100:.0f} % frente a {ocultas['S4_16']['top5'] * 100:.0f} %). Con 30 "
            "torres, una diferencia de 5 a 8 puntos son 2 o 3 torres: es un indicio, no una prueba.",
            "La variable que más pesa no es la distancia a la vía sino la longitud de vías cercanas (a 500 m, 1 km "
            "y 2 km): mide cuánta red vial hay alrededor. La distancia a la vía más cercana se descartó por Gini; "
            "la distancia a la vía arterial aguantó hasta las últimas etapas.",
            "## Comprobación de que no es una trampa",
            "Una torre suele tener un camino de acceso en OSM, y ese camino existe porque la torre existe. Para "
            "descartar que el modelo solo aprendiera eso se repitió todo con vías sin caminos de servicio, pistas "
            "ni vías sin clasificar (variante b) y con solo vías jerárquicas (variante c). La mejora se mantiene "
            f"(AUC {comp['ConVias_10_b']['auc']:.3f} y {comp['ConVias_10_c']['auc']:.3f}). Aun así, OSM no es "
            "neutral: parte de la red vial puede haberse mapeado mejor donde hay infraestructura. Es una limitación.",
            "## Qué sigue",
            "La decisión de qué rama es la definitiva sigue en manos del tutor y de Tyrone. Solo parte de "
            "los 15 sitios recomendados coincide con los de la sesión 4 (página 9); conviene validarlos con Radio Mobile.",
        ])

        # 2. Datos nuevos
        fig, ax = plt.subplots(1, 2, figsize=(8.27, 11.69 / 2.2), gridspec_kw={"width_ratios": [1, 1]})
        vias = gpd.read_file(BASE / "datos" / "vias_osm.gpkg", layer="vias")
        zona = gpd.read_file(METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg", layer="zona").to_crs(32717)
        zona.boundary.plot(ax=ax[0], color="k", lw=0.8)
        vias[vias.highway.isin(["residential", "service", "unclassified", "living_street"])].plot(
            ax=ax[0], color="#b0b8c0", lw=0.25)
        vias[vias.highway.isin(["tertiary", "secondary", "primary", "trunk"])].plot(ax=ax[0], color=NARANJA, lw=0.9)
        t = df[df.hay_radiobase == 1]
        ax[0].scatter(t.x, t.y, s=14, color=ROJO, zorder=5, label="Radiobases LTE")
        ax[0].set_aspect("equal"); ax[0].set_axis_off(); ax[0].legend(loc="lower left", fontsize=8)
        ax[0].set_title("Vías OSM y radiobases (naranja: jerárquicas)")
        nuevas = ["long_vias_500m", "dist_via_arterial_m", "pct_plano_500m", "pendiente_media_500m"]
        tit = ["Vías a 500 m (m)", "Dist. vía arterial (m)", "% plano a 500 m", "Pendiente 500 m (°)"]
        ax[1].axis("off")
        filas = [[tt, f"{df[c].median():,.0f}", f"{t[c].median():,.0f}"] for tt, c in zip(tit, nuevas)]
        tb = ax[1].table(cellText=filas, colLabels=["Variable", "Zona", "Torres"], loc="center",
                         cellLoc="center", colWidths=[0.5, 0.25, 0.25])
        tb.auto_set_font_size(False); tb.set_fontsize(8); tb.scale(1, 2.0)
        ax[1].set_title("Medianas: zona vs. torres")
        fig.suptitle("Vías de OpenStreetMap y variables nuevas", fontweight="bold", fontsize=13)
        fig.text(0.06, 0.04, textwrap.fill(
            "Variables nuevas (9): distancia a la vía vehicular y a la arterial, metros de vía a 500 m, 1 km y 2 km, "
            "% de terreno con pendiente < 10° a 500 m, pendiente media a 500 m, TPI a 3 km y fracción de población "
            "visible. Se probaron además las variantes b y c de vías. Las 3 467 km de vías incluyen sendas; para el "
            "modelo solo cuentan las transitables por vehículo.", 120), fontsize=8)
        pdf.savefig(fig); plt.close(fig)

        # 3. Metodo
        pagina_texto(pdf, "Método de selección", [
            "## Evaluación sin fuga",
            "Todas las cifras de este reporte salen de la misma validación: la zona se divide en bloques de 2 km, "
            "cada pliegue se tapa junto con las etiquetas a 500 m de él, y lo predice un ensamble entrenado con el "
            "resto. Así los vecinos de una torre de prueba no están en el entrenamiento (la fuga que se detectó el "
            "30-oct en la validación de las simulaciones). Se evalúa AUC de las 40 celdas con torre contra todo el "
            "fondo a más de 500 m, y la captura del 10 % superior.",
            "## Eliminación hacia atrás por Gini",
            "Se parte de 40 candidatas (31 de la sesión 4 sin las distancias a la ciudad, 5 de vías y 4 de terreno "
            "nuevas). En cada paso se entrena el ensamble, se mide la ganancia de Gini (feature_importances_ del "
            "bosque) de cada variable y sale la de menor valor. Se registran AUC, captura y Gini mínimo hasta "
            "llegar a 4 variables. La misma corrida sin las 5 variables de vías sirve para saber si las vías aportan.",
            "## Semillas distintas para elegir y para comparar",
            "La selección usa la semilla 42, la comparación final la 2026 y el ajuste del bosque la 7. Así el "
            "conjunto elegido no se mide con los mismos repartos que lo eligieron. Aun así, las 40 torres son las "
            "mismas en todo el proceso: la prueba de torres ocultas (página 8) es la comprobación más independiente.",
            "## Cómo leer el Gini",
            "El Gini suma 1 entre todas las variables, así que un conjunto pequeño tiene Gini más alto por pura "
            "aritmética: por eso no se eligió el tamaño solo por Gini sino por el Gini junto con el AUC y la captura. "
            "Además el Gini de un bosque favorece a las variables continuas y se reparte entre variables "
            "correlacionadas (la población a 1, 2 y 5 km). El control es una columna de ruido puro: obtuvo un Gini de "
            f"{sel_c[0]['gini_ruido']:.4f} con las 40 candidatas.",
        ])

        # 4. Trayectoria
        fig, ax = plt.subplots(3, 1, figsize=(8.27, 11.69), sharex=True)
        for sel, color, nom in [(sel_c, AZUL, "Con vías"), (sel_s, GRIS, "Sin vías")]:
            n = [p["n"] for p in sel]
            ax[0].plot(n, [p["auc"] for p in sel], "-o", ms=3, color=color, label=nom)
            ax[0].fill_between(n, [p["auc"] - p["auc_std"] for p in sel], [p["auc"] + p["auc_std"] for p in sel],
                               color=color, alpha=0.12)
            ax[1].plot(n, [p["captura10"] * 100 for p in sel], "-o", ms=3, color=color, label=nom)
            ax[2].plot(n, [p["gini_min"] for p in sel], "-o", ms=3, color=color, label=nom)
        ax[0].axhline(0.775, color=ROJO, ls="--", lw=1, label="Sesión 4 (16 var., misma semilla)")
        ax[0].set_ylabel("AUC (sin fuga)"); ax[1].set_ylabel("Torres en el 10 % superior (%)")
        ax[2].set_ylabel("Gini de la variable más débil"); ax[2].set_xlabel("Número de variables")
        ax[0].legend(); ax[0].invert_xaxis()
        ax[0].set_title("Eliminación hacia atrás: qué pasa al quitar variables")
        fig.tight_layout(); pdf.savefig(fig); plt.close(fig)

        # 5. Gini final
        fig, ax = plt.subplots(1, 2, figsize=(8.27, 6), gridspec_kw={"width_ratios": [1, 1]})
        o = sorted(g_nuevo, key=g_nuevo.get)
        ax[0].barh(o, [g_nuevo[v] for v in o], color=[ROJO if v.startswith(("long_vias", "dist_via")) else AZUL for v in o])
        ax[0].set_title("Sesión 5: Gini del modelo final\n(rojo = vías)")
        o4 = sorted(g_s4, key=g_s4.get)
        ax[1].barh(o4, [g_s4[v] for v in o4], color=GRIS)
        ax[1].set_title("Sesión 4: Gini del modelo final")
        ax[0].set_xlim(0, 0.25); ax[1].set_xlim(0, 0.25)
        fig.tight_layout()
        fig.text(0.06, 0.01, f"Gini mínimo: {min(g_nuevo.values()):.3f} (sesión 5) frente a {min(g_s4.values()):.3f} "
                 f"(sesión 4). Las tres variables de longitud de vías suman {sum(g_nuevo[v] for v in g_nuevo if v.startswith('long_vias')):.2f} "
                 "del Gini.", fontsize=8.5)
        pdf.savefig(fig); plt.close(fig)

        # 6. Comparación
        fig = plt.figure(figsize=(8.27, 11.69))
        ax = fig.add_axes([0.32, 0.55, 0.62, 0.37])
        nombres = list(comp)
        y = np.arange(len(nombres))[::-1]
        ax.errorbar([comp[n]["auc"] for n in nombres], y, xerr=[comp[n]["auc_std"] for n in nombres], fmt="o",
                    color=AZUL, ecolor=GRIS, capsize=3)
        ax.set_yticks(y); ax.set_yticklabels([NOMBRES.get(n, n) for n in nombres], fontsize=8)
        ax.axvline(base["auc"], color=ROJO, ls="--", lw=1)
        ax.set_xlabel("AUC sin fuga (media ± desv. de 8 repartos, semilla 2026)")
        ax.set_title("Conjuntos comparados con semillas nuevas")
        filas = [[NOMBRES.get(n, n), len(comp[n]["variables"]), f"{comp[n]['auc']:.3f}", f"{comp[n]['captura10'] * 100:.0f} %"]
                 for n in nombres]
        ax2 = fig.add_axes([0.06, 0.08, 0.88, 0.40]); ax2.axis("off")
        tb = ax2.table(cellText=filas, colLabels=["Conjunto", "Var.", "AUC", "Torres en 10 %"], loc="upper center",
                       cellLoc="left", colWidths=[0.6, 0.08, 0.14, 0.18])
        tb.auto_set_font_size(False); tb.set_fontsize(8); tb.scale(1, 1.5)
        fig.text(0.06, 0.04, textwrap.fill(
            f"Elegido vs. sesión 4: {dif.mean():+.3f} de AUC (error estándar {dif.std(ddof=1) / np.sqrt(len(dif)):.3f}, "
            f"los repartos comparten las mismas 40 torres). Elegido vs. mejor conjunto sin vías: {dif_sv.mean():+.3f}.",
            125), fontsize=8.5)
        pdf.savefig(fig); plt.close(fig)

        # 7. Ajuste RF
        fig, ax = plt.subplots(figsize=(8.27, 5))
        ad = pd.DataFrame(ajuste)
        pv = ad.pivot(index="max_features", columns="min_samples_leaf", values="auc")
        im = ax.imshow(pv.values, cmap="Blues", aspect="auto")
        ax.set_xticks(range(pv.shape[1])); ax.set_xticklabels(pv.columns)
        ax.set_yticks(range(pv.shape[0])); ax.set_yticklabels([f"max_features={i}" for i in pv.index])
        ax.set_xlabel("min_samples_leaf"); ax.grid(False)
        for i in range(pv.shape[0]):
            for j in range(pv.shape[1]):
                ax.text(j, i, f"{pv.values[i, j]:.3f}", ha="center", va="center", fontsize=9)
        ax.set_title("Ajuste del Random Forest (AUC sin fuga, semilla 7)")
        fig.text(0.06, 0.01, f"Elegido: max_features={cfg['rf_final']['max_features']}, hoja mínima "
                 f"{cfg['rf_final']['min_samples_leaf']}. Usar todas las variables en cada división (1.0) empeora: "
                 "las vías dominan y los árboles se vuelven casi iguales.", fontsize=8.5)
        fig.tight_layout(rect=(0, 0.04, 1, 1)); pdf.savefig(fig); plt.close(fig)

        # 8. Torres ocultas
        fig, ax = plt.subplots(figsize=(8.27, 5.5))
        nom = list(ocultas)
        anch = 0.25
        for i, (k, lab, c) in enumerate([("top5", "5 % superior", ROJO), ("top10", "10 % superior", AZUL),
                                         ("top20", "20 % superior", GRIS)]):
            ax.bar(np.arange(len(nom)) + (i - 1) * anch, [ocultas[n][k] * 100 for n in nom], anch, label=lab, color=c)
        ax.set_xticks(range(len(nom))); ax.set_xticklabels([NOMBRES.get(n, n) for n in nom], fontsize=8, wrap=True)
        ax.set_ylabel("% de torres ocultas encontradas"); ax.legend()
        ax.set_title(f"Torres ocultas ({ocultas[nom[0]]['torres']} torres, {ocultas[nom[0]]['casos']} casos): "
                     "predicción fuera de bloque, buffer 500 m, 1 pseudo-ausencia por positivo")
        ax.title.set_fontsize(9)
        fig.text(0.06, 0.01, "Mediana de percentil: " + " · ".join(
            f"{NOMBRES.get(n, n)} {ocultas[n]['percentil_mediano']:.0f}" for n in nom), fontsize=8)
        fig.tight_layout(rect=(0, 0.04, 1, 1)); pdf.savefig(fig); plt.close(fig)

        # 9. Sitios
        fig, ax = plt.subplots(1, 2, figsize=(8.27, 11.69 / 2), gridspec_kw={"width_ratios": [1.4, 1]})
        sc = ax[0].scatter(df.x, df.y, c=pred.prob_sitio.rank(pct=True) * 100, s=1.2, cmap="magma", vmin=0, vmax=100)
        ax[0].scatter(t.x, t.y, s=10, color="#2ecc71", edgecolor="k", lw=0.3, label="Radiobases")
        gr = gpd.GeoSeries(gpd.points_from_xy(rec.lon, rec.lat), crs=4326).to_crs(32717)
        ax[0].scatter(gr.x, gr.y, s=60, marker="*", color="#ffd54a", edgecolor="k", lw=0.5, zorder=6,
                      label="Sitios recomendados")
        ax[0].set_aspect("equal"); ax[0].set_axis_off(); ax[0].legend(loc="lower left", fontsize=7)
        ax[0].set_title("Percentil de probabilidad (sesión 5)")
        ax[1].axis("off")
        rf = rec[["rango", "parroquia", "prob_sitio", "percentil_zona"]].copy()
        rf["prob_sitio"] = rf.prob_sitio.round(2); rf["percentil_zona"] = rf.percentil_zona.round(0).astype(int)
        tb = ax[1].table(cellText=rf.values, colLabels=["#", "Parroquia", "Prob.", "Perc."], loc="center",
                         cellLoc="center")
        tb.auto_set_font_size(False); tb.set_fontsize(7.5); tb.scale(1, 1.4)
        fig.suptitle("Sitios recomendados con el modelo de la sesión 5", fontweight="bold")
        # coincidencia con sesión 4
        g4 = gpd.GeoSeries(gpd.points_from_xy(rec4.lon, rec4.lat), crs=4326).to_crs(32717)
        d = np.array([[np.hypot(a.x - b.x, a.y - b.y) for b in g4] for a in gr])
        cerca = int((d.min(axis=1) < 1500).sum())
        fig.text(0.06, 0.02, textwrap.fill(
            f"{cerca} de los 15 sitios quedan a menos de 1,5 km de alguno de los 15 de la sesión 4. "
            "Candidatas: celdas con déficit 4G de las tres operadoras ≥ 50 %, a más de 1 km de toda radiobase, "
            "separadas 1,5 km.", 110), fontsize=8)
        pdf.savefig(fig); plt.close(fig)

        # 10. Conclusiones
        pagina_texto(pdf, "Conclusiones y límites", [
            "## Conclusiones",
            f"1. Las vías mejoran el modelo de forma clara y estable: AUC sin fuga {elegido['auc']:.2f} frente a "
            f"{base['auc']:.2f}, y el efecto sobrevive cuando se quitan caminos de servicio y cuando solo se usan vías "
            "jerárquicas.",
            "2. Lo que informa es la densidad de red vial alrededor (500 m, 1 km, 2 km) y no tanto la distancia a la "
            "vía más cercana: las torres se instalan donde hay tejido urbano denso y accesible.",
            "3. Quitar variables ayudó a concentrar el Gini (10 variables, la más débil con "
            f"{min(g_nuevo.values()):.3f}) sin perder desempeño. Agregar variables de terreno sin vías no mejoró "
            "nada: las pistas sin vías no superan a la sesión 4.",
            f"4. En la prueba de torres ocultas el modelo con vías mejora el 10 % y el 20 % superior, pero no el 5 % superior; sus 15 sitios recomendados no son los de la sesión 4.",
            "5. Ajustar el bosque (hoja mínima 10, sqrt) dio una mejora pequeña adicional.",
            "## Límites",
            f"- Siguen siendo {n_torres} celdas con torre. Las diferencias de 1–2 puntos de AUC entre conjuntos "
            "parecidos están dentro del ruido; la diferencia de AUC con y sin vías (0,05 a 0,10 según el conjunto) es varias veces la desviación entre repartos. En la prueba de torres ocultas, en cambio, la ventaja es de solo 2 o 3 torres.",
            "- El conjunto se eligió con las mismas torres con las que se evalúa; las semillas distintas reducen pero "
            "no eliminan ese sesgo. Una zona nueva con torres no vistas sería la prueba definitiva.",
            "- OSM puede estar mejor mapeado donde hay más actividad. Una torre y su camino pueden aparecer "
            "juntos en el mapa sin que el camino haya sido la razón de la torre, o a la inversa.",
            "- El Gini del bosque es sesgado hacia variables continuas y se reparte entre correlacionadas: se usó "
            "como guía y se verificó con AUC y captura, no como criterio único.",
            "- La decisión sobre las vías (que antes se habían dejado fuera por decisión de Tyrone) queda abierta: "
            "este reporte muestra que aportan, pero conviene confirmarlo con el tutor.",
        ])
    print("reporte guardado")


if __name__ == "__main__":
    main()
