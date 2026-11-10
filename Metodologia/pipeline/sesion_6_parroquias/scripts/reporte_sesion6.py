"""Reporte PDF corto de la sesión 6: salidas/reporte_sesion6.pdf (resumen, tabla comparativa, figuras, conclusión).

Lee los CSV de salidas/ (comparar_escenarios.py y figuras.py ya corridos) y la conclusión de salidas/conclusion.md
(redactada a mano con las cifras finales). Uso: python reporte_sesion6.py
"""
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

import modelo_s6 as M  # noqa: E402

S, FIG = M.SALIDAS, M.SALIDAS / "figuras"
plt.rcParams.update({"font.size": 9})


def texto(fig, y, parrafos, ancho=108, x=0.07):
    for p in parrafos:
        titulo = p.startswith("##")
        t = p.lstrip("# ").rstrip()
        for ln in (textwrap.wrap(t, 78 if titulo else ancho, subsequent_indent="   " if p.startswith("- ") else "") or [""]):
            fig.text(x, y, ln, fontsize=11.5 if titulo else 9.2, fontweight="bold" if titulo else "normal", va="top")
            y -= 0.024 if titulo else 0.0185
        y -= 0.008
    return y


def pagina(pdf, titulo, parrafos):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.07, 0.95, titulo, fontsize=14.5, fontweight="bold")
    texto(fig, 0.915, parrafos)
    pdf.savefig(fig)
    plt.close(fig)


def pagina_figuras(pdf, titulo, archivos, pies):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.07, 0.95, titulo, fontsize=13, fontweight="bold")
    n = len(archivos)
    alto = 0.86 / n
    for i, (a, pie) in enumerate(zip(archivos, pies)):
        ax = fig.add_axes([0.05, 0.93 - (i + 1) * alto + 0.035, 0.9, alto - 0.075])
        ax.imshow(mpimg.imread(FIG / a))
        ax.axis("off")
        fig.text(0.07, 0.93 - (i + 1) * alto + 0.028, "\n".join(textwrap.wrap(pie, 120)), fontsize=8, va="top", style="italic")
    pdf.savefig(fig)
    plt.close(fig)


def tabla_pagina(pdf, titulo, df, notas, anchos=None, fs=7.6):
    fig = plt.figure(figsize=(11.69, 8.27))
    fig.text(0.04, 0.94, titulo, fontsize=13.5, fontweight="bold")
    ax = fig.add_axes([0.02, 0.2, 0.96, 0.7])
    ax.axis("off")
    t = ax.table(cellText=df.values, colLabels=df.columns, loc="upper center", cellLoc="center", colWidths=anchos)
    t.auto_set_font_size(False)
    t.set_fontsize(fs)
    t.scale(1, min(2.3, 25 / (len(df) + 1)))
    for (r, c), cel in t.get_celld().items():
        if r == 0:
            cel.set_facecolor("#dde6f0")
            cel.set_text_props(fontweight="bold")
        elif c == 0:
            cel.set_text_props(fontweight="bold", ha="left")
    y = 0.15
    for ln in notas:
        for l2 in textwrap.wrap(ln, 190):
            fig.text(0.04, y, l2, fontsize=8, va="top")
            y -= 0.022
    pdf.savefig(fig)
    plt.close(fig)


def main():
    c = pd.read_csv(S / "comparacion_escenarios.csv").set_index("escenario")
    par = pd.read_csv(S / "comparacion_pareada.csv")
    ctl = pd.read_csv(S / "control_fuga.csv", index_col=0)
    crit = pd.read_csv(M.DATOS / "criterio_parroquias.csv", index_col=0, encoding="utf-8-sig")
    aporte = pd.read_csv(M.DATOS / "aporte_parroquias_nuevas.csv", index_col=0)
    concl = (S / "conclusion.md").read_text(encoding="utf-8").split("\n")
    resumen = (S / "resumen.md").read_text(encoding="utf-8").split("\n")
    esc = list(M.ESCENARIOS)
    with PdfPages(S / "reporte_sesion6.pdf") as pdf:
        pagina(pdf, "Sesión 6 · ¿Ayuda ampliar la zona o sacar a Nulti y Paccha?", [p for p in resumen])
        # tabla comparativa
        filas = [
            ("Celdas positivas / pseudo-ausencias disponibles", *[f"{c.loc[e, 'entrenamiento_positivos']} / {c.loc[e, 'entrenamiento_pseudoausencias_disponibles']:,}".replace(",", " ") for e in esc]),
            ("CV espacial: AUC zona actual", *[c.loc[e, "cv_auc_zona_actual"] for e in esc]),
            ("CV espacial: captura 10 % zona actual", *[c.loc[e, "cv_captura10_zona_actual"] for e in esc]),
            ("CV espacial: AUC zona actual sin Nulti/Paccha", *[c.loc[e, "cv_auc_zona_actual_sin_NP"] for e in esc]),
            ("CV espacial: AUC en parroquias añadidas", *[c.loc[e, "cv_auc_parroquias_nuevas"] for e in esc]),
            ("CV espacial: AUC zona ampliada (todas)", *[c.loc[e, "cv_auc_zona_ampliada"] for e in esc]),
            ("Parroquia fuera: AUC zona actual", *[c.loc[e, "pf_auc_zona_actual"] for e in esc]),
            ("Parroquia fuera: captura 10 % zona actual", *[c.loc[e, "pf_captura10_zona_actual"] for e in esc]),
            ("Torres ocultas: en el 10 % superior", *[f"{c.loc[e, 'ocultas_top10_pct']:.0f} % ({int(c.loc[e, 'ocultas_torres_casos'])} casos)" for e in esc]),
            ("Torres ocultas: en el 20 % superior", *[f"{c.loc[e, 'ocultas_top20_pct']:.0f} %" for e in esc]),
            ("Torres ocultas: percentil mediano", *[f"{c.loc[e, 'ocultas_percentil_mediano']:.1f}" for e in esc]),
            ("Sitios: celdas candidatas (déficit ≥ 50 %, > 1 km)", *[f"{int(c.loc[e, 'sitios_celdas_candidatas']):,}".replace(",", " ") for e in esc]),
            ("Sitios: de los 15, a < 1 km de uno de E1", *[f"{int(c.loc[e, 'sitios_coinciden_con_E1_1km'])} de 15" for e in esc]),
            ("Con 10 pseudo-aus./positivo: AUC zona actual", *[c.loc[e, "ratio10_auc_zona_actual"] for e in esc]),
        ]
        df = pd.DataFrame(filas, columns=["Métrica (media ± desviación entre repeticiones)", "E1 base", "E2 ampliada", "E3 base sin Nulti/Paccha", "E4 ampliada sin Nulti/Paccha"])
        notas = [f"CV espacial: {int(c.loc['E1_base', 'cv_repeticiones'])} repeticiones (otro reparto de bloques, otras pseudo-ausencias y semillas; mismos repartos en los 4 escenarios). Parroquia fuera: 10 repeticiones.",
                 "AUC y captura de la zona actual se calculan sobre las mismas celdas en los 4 escenarios (40 celdas con torre frente a todas las celdas a > 500 m de una torre); lo único que cambia es el entrenamiento.",
                 "Hiperparámetros y 10 variables de la sesión 5 (sin reajustar). Validación sin fuga: se quitan del entrenamiento el bloque de prueba y todo lo que está a ≤ 500 m."]
        tabla_pagina(pdf, "Tabla comparativa de los 4 escenarios", df, notas, anchos=[0.30, 0.17, 0.17, 0.18, 0.18])
        # diferencias contra E1: pareadas por repetición + bootstrap sobre las torres
        bt = pd.read_csv(S / "bootstrap_torres.csv")
        bt = bt[bt.escenario != "E1_base"]
        clave = {("CV espacial", "auc"): ("CV espacial", "auc_base"), ("CV espacial", "captura10"): ("CV espacial", "captura10_base"),
                 ("Parroquia fuera", "auc"): ("parroquia fuera", "auc_base"), ("Parroquia fuera", "captura10"): ("parroquia fuera", "captura10_base")}
        filas_d = []
        for r in bt.itertuples():
            v, m = clave[(r.fuente, r.metrica)]
            q = par[(par.escenario == r.escenario) & (par.validacion == v) & (par.metrica == m)].iloc[0]
            filas_d.append((r.escenario.replace("_", " "), r.fuente, "AUC" if r.metrica == "auc" else "captura 10 %",
                            f"{q.diferencia_media:+.3f} ± {q.diferencia_sd:.3f}", f"{int(q.repeticiones_mejores)} de {int(q.repeticiones)}",
                            f"{r.dif_vs_E1:+.3f} [{r.dif_ic95_inf:+.3f}, {r.dif_ic95_sup:+.3f}]", f"{100 * r.P_dif_mayor_0:.0f} %"))
        pp = pd.DataFrame(filas_d, columns=["Escenario vs E1", "Validación", "Métrica", "Dif. entre repeticiones\n(media ± sd)",
                                            "Repeticiones\nque mejoran", "Bootstrap de torres:\ndiferencia [IC 95 %]", "P(diferencia > 0)"])
        pp = pp.sort_values(["Validación", "Métrica", "Escenario vs E1"], ascending=[False, True, True])
        tabla_pagina(pdf, "Diferencias contra el escenario base (en pareja)", pp,
                     ["La desviación entre repeticiones solo recoge el azar del reparto de bloques, de las pseudo-ausencias y del RF. Como la evaluación descansa en 40 torres, el IC 95 % de la última columna remuestrea las torres (5000 veces) sobre la probabilidad media de las repeticiones y es la medida de incertidumbre que manda. Un IC que incluye el 0 significa que no hay evidencia de mejora ni de empeoramiento."],
                     fs=7.6, anchos=[0.14, 0.11, 0.09, 0.18, 0.12, 0.24, 0.1])
        # parroquias
        k = crit[["tipo", "area_zona_km2", "area_en_rango_km2", "barrios", "s_parecido", "parecida"]].copy()
        k = k[k.tipo == "candidata"].join(aporte[["area_km2", "celdas_con_torre", "torres"]], how="left")
        k["parecida"] = k.parecida.map({1.0: "sí", 0.0: "no"})
        k = k.sort_values("s_parecido", ascending=False)
        k2 = pd.DataFrame({"Parroquia": k.index, "Zona poblada (km²)": k.area_zona_km2.round(0).astype(int),
                           "Parecido a El Valle": (k.s_parecido * 100).round(0).astype(int).astype(str) + " %",
                           "¿Entra?": k.parecida.to_numpy(), "Área añadida (km²)": k.area_km2.round(0).fillna(0).astype(int),
                           "Celdas con torre": k.celdas_con_torre.fillna(0).astype(int), "Torres": k.torres.fillna(0).astype(int)})
        tabla_pagina(pdf, "Parroquias candidatas: parecido a El Valle y torres que aportan", k2,
                     ["Parecido = % de la zona poblada (barrios + 2 km, sin Cajas ni islas) dentro del rango de El Valle (altitud ≤ 3100 m, distancia a barrio ≤ 1678 m, densidad entre 52 y 6761 hab/km²). Entra si supera al de la menos parecida de las 10 parroquias ya incluidas (Sayausí, 32 %).",
                      "Área añadida = zona de la parroquia tras el mismo recorte de las sesiones anteriores (perfil de El Valle) y sin solaparse con la zona actual. Las torres son estructuras LTE reales (Claro, Movistar, CNT; ARCOTEL jun-2026) dentro de esa zona.",
                      "«San Cristóbal» (nombrada en el encargo) no existe como parroquia rural de Cuenca en los límites del GAD ni en el Censo 2022, ni como comunidad o centro poblado en los datos del GAD: no se pudo evaluar. Molleturo y Chaucha (Cajas) se evaluaron y se rechazan: casi todo su territorio poblado está a > 3100 m o es muy ralo."],
                     fs=8.5)
        pagina_figuras(pdf, "Zona de estudio y criterio de parecido", ["01_mapa_zona_ampliada.png", "02_criterio_parecido.png"],
                       ["Zona actual (251 km², 40 celdas con torre) y parroquias añadidas (≈380 km², 10 celdas con torre).",
                        "Índice de parecido a El Valle de cada parroquia y regla de aceptación."])
        pagina_figuras(pdf, "Resultados de la validación", ["03_metricas_escenarios.png", "04_diferencias_pareadas.png"],
                       ["Cada punto es una repetición; negro = media ± desviación.", "Diferencias pareadas contra E1 (media e IC 95 %)."])
        pagina_figuras(pdf, "Parroquia fuera, torres ocultas y control de fuga", ["06_parroquia_fuera.png", "07_torres_ocultas.png", "05_control_fuga.png"],
                       ["AUC dentro de cada parroquia dejándola fuera del entrenamiento.", "Torres escondidas: percentil que alcanzan al predecirlas sin haberlas visto.",
                        "La validación por bloques sin corregir infla el AUC; con el buffer de 500 m ya no hay positivos vecinos en el entrenamiento."])
        pagina_figuras(pdf, "Sitios recomendados", ["08_sitios_recomendados.png"],
                       ["Probabilidad media fuera de bloque, torres reales y los 15 sitios de cada escenario."])
        pagina(pdf, "Conclusión", concl)
    print("reporte_sesion6.pdf")


if __name__ == "__main__":
    main()
