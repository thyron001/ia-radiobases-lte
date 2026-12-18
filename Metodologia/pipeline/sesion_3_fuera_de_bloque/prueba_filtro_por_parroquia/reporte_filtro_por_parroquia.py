"""Prueba (17-dic-2026): filtro de sitios recomendados por parroquia, con umbral y sitios compartidos.

No cambia el pipeline: lee la probabilidad ya guardada de la sesión 3 (prediccion_celdas.csv), aplica el
mismo filtro de cobertura por operadora de comun/recomendacion_operadora.py y cambia solo el corte final:

* antes: los 15 sitios más probables de toda la zona periurbana, por operadora;
* ahora: en cada parroquia y para cada operadora, las celdas candidatas con probabilidad >= percentil 80 de
  la zona, separadas 1,5 km, hasta un máximo de 10; después, los sitios de distintas operadoras a menos de
  1 km se fusionan en un sitio compartido.

Salidas en esta carpeta: reporte_filtro_por_parroquia.pdf y sitios_recomendados_por_parroquia.csv.
Uso (desde Metodologia/pipeline):  .venv/Scripts/python.exe sesion_3_fuera_de_bloque/prueba_filtro_por_parroquia/reporte_filtro_por_parroquia.py
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PIPE = AQUI.parents[1]
sys.path.insert(0, str(PIPE / "comun"))
sys.path.insert(0, str(PIPE / "sesion_3_fuera_de_bloque" / "scripts"))

import geopandas as gpd  # noqa: E402
import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import recomendacion_operadora as ro  # noqa: E402
from modelo_sitios_comun import METODOLOGIA, SALIDAS, cargar  # noqa: E402
from reporte_modelo_sitios import (A4, AMBAR, AZUL, BORDE, FONDO, GRIS, ROJO, TINTA, VIOLETA,  # noqa: E402
                                   Reporte, es, texto, titulo2)

PCTL = 80
N_MAX = 10
SEPARACION_M = 1500
R_FUSION_M = 1000
PUCACRUZ = 24973  # celda del sitio #11 de Movistar en la lista anterior
OPS = ro.OPERADORAS
NOMBRE = {"claro": "Claro", "movistar": "Movistar", "cnt": "CNT"}
COLOR = {"claro": ROJO, "movistar": AZUL, "cnt": AMBAR}

# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
df = cargar()
pred = pd.read_csv(SALIDAS / "prediccion_celdas.csv")
assert (pred.id_celda.to_numpy() == df.id_celda.to_numpy()).all()
prob = pred.prob_sitio.to_numpy()
df["prob"] = prob
orden = np.argsort(np.argsort(prob))
df["percentil"] = orden / (len(prob) - 1) * 100
ro.agregar_distancias(df)
for op in OPS:
    df[f"c_{op}"] = ro.candidatas(df, op)
df["c_alguna"] = df[[f"c_{o}" for o in OPS]].any(axis=1)
XY = df[["x", "y"]].to_numpy()
id2i = {c: i for i, c in enumerate(df.id_celda)}
anteriores = {op: pd.read_csv(SALIDAS / f"sitios_recomendados_{op}.csv", encoding="utf-8-sig") for op in OPS}
zona = gpd.read_file(METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg", layer="zona_por_parroquia").to_crs(32717)


def dist(i, j):
    return float(np.hypot(*(XY[i] - XY[j])))


def nms(indices, n_max, sep=SEPARACION_M):
    """Supresión de no máximos: indices ya ordenados por probabilidad descendente."""
    el = []
    for i in indices:
        if all(dist(i, j) >= sep for j in el):
            el.append(i)
        if len(el) == n_max:
            break
    return el


def seleccion_operadora(op, umbral, n_max):
    out = []
    for _, g in df[df[f"c_{op}"] & (df.prob >= umbral)].groupby("parroquia"):
        out += nms(g.sort_values("prob", ascending=False, kind="stable").index, n_max)
    return out


def fusion(sel, r=R_FUSION_M):
    """Agrupa sitios de distintas operadoras a < r m del sitio ancla (el más probable del grupo)."""
    pts = sorted({(i, op) for op, l in sel.items() for i in l}, key=lambda t: (-prob[t[0]], OPS.index(t[1])))
    grupos = []
    for i, op in pts:
        for g in grupos:
            if op not in g["celdas"] and dist(i, g["ancla"]) < r and df.parroquia[i] == df.parroquia[g["ancla"]]:
                g["celdas"][op] = i
                break
        else:
            grupos.append({"ancla": i, "celdas": {op: i}})
    return grupos


def variante_union(umbral, n_max):
    """Variante A (descartada): un solo NMS sobre la unión de candidatas de las tres operadoras."""
    out = []
    for _, g in df[df.c_alguna & (df.prob >= umbral)].groupby("parroquia"):
        out += nms(g.sort_values("prob", ascending=False, kind="stable").index, n_max)
    return df.loc[out]


def cerca_de(grupos, i, r=1000):
    return [g for g in grupos if dist(g["ancla"], i) < r]


# ---------------------------------------------------------------------------
# Barrido
# ---------------------------------------------------------------------------
UMBRALES = [("p70", np.quantile(prob, .70)), ("p80", np.quantile(prob, .80)),
            ("p85", np.quantile(prob, .85)), ("p90", np.quantile(prob, .90)), ("fijo 0,50", 0.5)]
filas_b, filas_a = [], []
for nom, u in UMBRALES:
    for n in (5, 10):
        sel = {op: seleccion_operadora(op, u, n) for op in OPS}
        gr = fusion(sel)
        pc = cerca_de(gr, id2i[PUCACRUZ])
        filas_b.append([f"{nom} ({es(u, 3)})", n, *[len(sel[o]) for o in OPS], len(gr),
                        sum(len(g["celdas"]) == 3 for g in gr),
                        11 - len({df.parroquia[g["ancla"]] for g in gr}),
                        " + ".join(NOMBRE[o] for o in OPS if pc and o in pc[0]["celdas"]) or "—"])
        s = variante_union(u, n)
        filas_a.append([f"{nom} ({es(u, 3)})", n, *[int(s[f"c_{o}"].sum()) for o in OPS], len(s)])

UMBRAL = np.quantile(prob, PCTL / 100)
SEL = {op: seleccion_operadora(op, UMBRAL, N_MAX) for op in OPS}
GRUPOS = sorted(fusion(SEL), key=lambda g: -prob[g["ancla"]])

# Tabla final de sitios
filas = []
for k, g in enumerate(GRUPOS, 1):
    a = g["ancla"]
    fila = {"sitio": k, "parroquia": df.parroquia[a], "barrio_cercano": df.barrio_cercano[a],
            "id_celda": int(df.id_celda[a]), "lat": round(df.lat[a], 6), "lon": round(df.lon[a], 6),
            "prob_sitio": prob[a], "percentil_zona": round(df.percentil[a], 1),
            "operadoras": " + ".join(NOMBRE[o] for o in OPS if o in g["celdas"]), "n_operadoras": len(g["celdas"])}
    for op in OPS:
        c = g["celdas"].get(op)
        fila[f"{op}_id_celda"] = int(df.id_celda[c]) if c is not None else None
        fila[f"{op}_prob"] = prob[c] if c is not None else None
        fila[f"{op}_dist_ancla_m"] = round(dist(a, c)) if c is not None else None
        fila[f"{op}_pct_deficit"] = df[f"pct_deficit_{op}"][c] if c is not None else None
        fila[f"{op}_dist_torre_m"] = df[f"dist_radiobase_{op}_m"][c] if c is not None else None
    filas.append(fila)
TABLA = pd.DataFrame(filas)
TABLA.to_csv(AQUI / "sitios_recomendados_por_parroquia.csv", index=False, encoding="utf-8-sig")

# Comparación con la lista anterior (15 por operadora en toda la zona)
comp = {}
for op in OPS:
    ant = [id2i[c] for c in anteriores[op].id_celda]
    nue = SEL[op]
    se_mantienen = sum(any(dist(i, j) < R_FUSION_M for j in nue) for i in ant)
    comp[op] = (len(ant), len(nue), se_mantienen)

# ---------------------------------------------------------------------------
# Dibujo
# ---------------------------------------------------------------------------
PDF = AQUI / "reporte_filtro_por_parroquia.pdf"
rep = Reporte(PDF)


def tabla(fig, rect, cab, filas, anchos=None, size=7.6, resaltar=None):
    ax = fig.add_axes(rect)
    ax.axis("off")
    t = ax.table(cellText=filas, colLabels=cab, loc="upper center", cellLoc="center", colWidths=anchos)
    t.auto_set_font_size(False)
    t.set_fontsize(size)
    t.scale(1, 1.32)
    for (r, c), cel in t.get_celld().items():
        cel.set_edgecolor(BORDE)
        if r == 0:
            cel.set_facecolor(TINTA)
            cel.get_text().set_color("white")
            cel.get_text().set_weight("bold")
        elif resaltar and resaltar(r - 1):
            cel.set_facecolor("#ECE9FB")
        elif r % 2 == 0:
            cel.set_facecolor(FONDO)
    return ax


def fondo_mapa(ax, extent=None, alpha=1.0):
    sc = ax.scatter(df.x, df.y, c=prob, s=0.6 if extent is None else 12, marker="s", cmap="Greys", vmin=0, vmax=1,
                    linewidths=0, alpha=0.55 * alpha, rasterized=True)
    zona.boundary.plot(ax=ax, color=GRIS, linewidth=0.6)
    if extent is None:
        for _, z in zona.iterrows():
            p = z.geometry.representative_point()
            ax.text(p.x, p.y, z.parroquia, fontsize=6.5, color=GRIS, ha="center", style="italic")
    ax.set_aspect("equal")
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    if extent:
        ax.set_xlim(extent[0], extent[1]), ax.set_ylim(extent[2], extent[3])
    return sc


def marcador(ax, i, ops, size=70, etiqueta=None, alpha=1.0):
    """Torre compartida: círculos concéntricos con un anillo por operadora."""
    for k, op in enumerate(reversed([o for o in OPS if o in ops])):
        ax.scatter(XY[i, 0], XY[i, 1], s=size * (1 + 0.9 * k), color=COLOR[op], edgecolor="white", linewidth=0.8,
                   zorder=5 - k * 0.1, alpha=alpha)
    if etiqueta is not None:
        ax.text(XY[i, 0], XY[i, 1], str(etiqueta), fontsize=5.6, color="white", ha="center", va="center",
                weight="bold", zorder=6, clip_on=True)


# --- Página 1: resumen ------------------------------------------------------
fig = rep.pagina("Sitios recomendados por parroquia", "Prueba · sesión 3")
y = 0.92
y = titulo2(fig, 0.06, y, "El problema")
y = texto(fig, 0.06, y, (
    "La lista de la sesión 3 toma, para cada operadora, los 15 sitios más probables de toda la zona periurbana "
    "(comun/recomendacion_operadora.py, N_SITIOS = 15). Las parroquias con probabilidades altas (Ricaurte, "
    "Sinincay) acaparan la lista, y una zona sin cobertura de ninguna operadora puede salir solo para la que tuvo "
    "menos competencia en el resto de la zona.\n"
    f"Caso que lo destapó: el sitio #11 de Movistar, en El Valle (Pucacruz, celda {PUCACRUZ}), no aparece para "
    "Claro ni CNT aunque ahí tampoco tienen cobertura."), ancho=100)
y -= 0.01
y = titulo2(fig, 0.06, y, "Diagnóstico")
c = id2i[PUCACRUZ]
y = texto(fig, 0.06, y, (
    f"La celda de Pucacruz (probabilidad {es(prob[c], 3)}, percentil {es(df.percentil[c], 0)} de la zona) pasa el "
    "filtro de cobertura de las tres operadoras. Queda fuera para Claro y CNT solo por el corte del top-15 "
    "global: el filtro estaba bien, el corte no."), ancho=100)
filas_d = []
for op in OPS:
    filas_d.append([NOMBRE[op], f"{df[f'pct_deficit_{op}'][c]:.0f} %", f"{df[f'dist_radiobase_{op}_m'][c]:.0f} m",
                    "sí" if df[f"c_{op}"][c] else "no", f"{int(df[f'c_{op}'].sum()):,}".replace(",", " "),
                    es(anteriores[op].prob_sitio.min(), 3),
                    "sí (#11)" if PUCACRUZ in anteriores[op].id_celda.values else "no"])
tabla(fig, [0.06, y - 0.12, 0.88, 0.11],
      ["Operadora", "Déficit 4G", "Torre propia", "¿Pasa el filtro?", "Candidatas (zona)",
       "Prob. del #15", "¿En la lista?"], filas_d, size=7.4)
y -= 0.15
y = titulo2(fig, 0.06, y, "Método probado")
y = texto(fig, 0.06, y, (
    "1. Probabilidad del modelo final (sesión 3), sin cambios.\n"
    "2. Filtro de cobertura por operadora, sin cambios: déficit 4G de esa operadora en al menos el 50 % de la "
    "celda y a más de 1 km de toda radiobase de esa operadora.\n"
    f"3. Nuevo: un conjunto de celdas por parroquia y por operadora. En cada uno, las celdas con probabilidad ≥ "
    f"percentil {PCTL} de la zona ({es(UMBRAL, 3)}), ordenadas y separadas {es(SEPARACION_M / 1000, 1)} km, hasta "
    f"un máximo de {N_MAX}. El tope es solo un máximo: una parroquia con pocas celdas sobre el umbral recibe pocas.\n"
    f"4. Nuevo: los sitios de distintas operadoras a menos de {es(R_FUSION_M / 1000, 0)} km, en la misma parroquia, "
    "se fusionan en un sitio compartido (infraestructura compartida). Se ubica en la celda más probable del grupo."),
    ancho=100)
y -= 0.01
y = titulo2(fig, 0.06, y, "Resultado")
n3 = sum(len(g["celdas"]) == 3 for g in GRUPOS)
n2 = sum(len(g["celdas"]) == 2 for g in GRUPOS)
pc = cerca_de(GRUPOS, c)
y = texto(fig, 0.06, y, (
    f"• {len(GRUPOS)} sitios únicos: {n3} compartidos por las tres operadoras, {n2} por dos y "
    f"{len(GRUPOS) - n2 - n3} de una sola.\n"
    f"• Por operadora: Claro {len(SEL['claro'])}, Movistar {len(SEL['movistar'])}, CNT {len(SEL['cnt'])} "
    "(antes 15 cada una).\n"
    f"• Pucacruz es ahora el sitio compartido #{GRUPOS.index(pc[0]) + 1}, para "
    f"{' + '.join(NOMBRE[o] for o in OPS if o in pc[0]['celdas'])}.\n"
    f"• Las 11 parroquias tienen al menos un sitio. Movistar no tiene ninguno en San Joaquín ni en Sayausí "
    "porque ahí casi no tiene déficit.\n"
    "• De los 15 sitios anteriores de cada operadora siguen (a < 1 km de un sitio nuevo de la misma operadora): "
    + ", ".join(f"{NOMBRE[o]} {comp[o][2]}/15" for o in OPS) + "."), ancho=100)
rep.cerrar(fig)

# --- Página 2: Pucacruz -----------------------------------------------------
fig = rep.pagina("El caso Pucacruz (El Valle)", "Antes y después")
ext = (XY[c, 0] - 4000, XY[c, 0] + 4000, XY[c, 1] - 4000, XY[c, 1] + 4000)
for k, (tit, antes) in enumerate([("Antes: 15 por operadora en toda la zona", True),
                                  ("Ahora: por parroquia, p80, máx. 10, fusión 1 km", False)]):
    ax = fig.add_axes([0.05 + k * 0.47, 0.50, 0.43, 0.40])
    fondo_mapa(ax, ext)
    ax.set_title(tit, fontsize=8.5, color=TINTA)
    if antes:
        for op in OPS:
            for _, r in anteriores[op].iterrows():
                i = id2i[r.id_celda]
                off = {"claro": (-90, 0), "movistar": (0, 0), "cnt": (90, 0)}[op]
                ax.scatter(XY[i, 0] + off[0], XY[i, 1], s=110, color=COLOR[op], edgecolor="white", zorder=5)
    else:
        for k2, g in enumerate(GRUPOS, 1):
            marcador(ax, g["ancla"], g["celdas"], size=120, etiqueta=k2)
    torres = gpd.read_file(ro.SITIOS_GPKG, layer="sitios").to_crs(32717)
    for op in OPS:
        t = torres[torres.operadora == op]
        ax.scatter(t.geometry.x, t.geometry.y, marker="^", s=26, color=COLOR[op], edgecolor=TINTA, linewidth=0.5,
                   zorder=4)
    ax.scatter(*XY[c], s=1600, facecolor="none", edgecolor=VIOLETA, linewidth=1.2, linestyle="--", zorder=3)
    ax.set_xlim(ext[0], ext[1]), ax.set_ylim(ext[2], ext[3])
leg = [Line2D([], [], marker="o", ls="", color=COLOR[o], markeredgecolor="white", markersize=8, label=NOMBRE[o])
       for o in OPS]
leg += [Line2D([], [], marker="^", ls="", color=GRIS, markeredgecolor=TINTA, markersize=7,
               label="Radiobase existente (color de su operadora)"),
        Line2D([], [], marker="o", ls="", markerfacecolor="none", markeredgecolor=VIOLETA, markersize=12,
               label="Pucacruz")]
fig.legend(handles=leg, loc="center", bbox_to_anchor=(0.5, 0.475), ncol=5, frameon=False, fontsize=7.4)
y = 0.43
y = titulo2(fig, 0.06, y, "Lectura")
y = texto(fig, 0.06, y, (
    "Antes, en la ventana de 8 × 8 km alrededor de Pucacruz solo aparecía el punto azul (Movistar #11). Claro y "
    "CNT tenían el mismo déficit y la torre propia aún más lejos (3,7 y 5,2 km), pero su lista ya estaba llena con "
    "15 sitios más probables de otras parroquias.\n"
    "Ahora El Valle tiene su propio conjunto de celdas: el corte se hace dentro de la parroquia y Pucacruz entra "
    "para las tres operadoras como un único sitio compartido (anillos concéntricos: uno por operadora).\n"
    "Fondo gris: probabilidad del modelo (más oscuro = más probable). Las fronteras son las de la zona de estudio "
    "de cada parroquia."), ancho=100)
rep.cerrar(fig)

# --- Página 3: barrido -------------------------------------------------------
fig = rep.pagina("Barrido de umbrales y topes", "Elección de parámetros")
y = 0.92
y = titulo2(fig, 0.06, y, "Variante A (descartada): un solo sitio sobre la unión de las tres operadoras")
y = texto(fig, 0.06, y, (
    "Se eligen los sitios una sola vez por parroquia sobre las celdas candidatas de cualquier operadora. Movistar "
    "casi desaparece: la celda más probable de cada zona suele ser candidata para Claro o CNT pero no para "
    "Movistar (tiene más cobertura), y la separación de 1,5 km borra las candidatas de Movistar cercanas."),
    ancho=100)
tabla(fig, [0.06, y - 0.245, 0.88, 0.235], ["Umbral", "N máx", "Claro", "Movistar", "CNT", "Sitios"], filas_a,
      size=7.4)
y -= 0.275
y = titulo2(fig, 0.06, y, f"Variante B (elegida): por operadora y parroquia, fusión a < {R_FUSION_M} m")
tabla(fig, [0.06, y - 0.25, 0.88, 0.24],
      ["Umbral", "N máx", "Claro", "Movistar", "CNT", "Sitios únicos", "Comp. por 3", "Parr. con 0",
       "Pucacruz"], filas_b, size=7.2, anchos=[0.15, 0.07, 0.07, 0.09, 0.07, 0.11, 0.1, 0.13, 0.21],
      resaltar=lambda r: filas_b[r][0].startswith("p80") and filas_b[r][1] == N_MAX)
y -= 0.28
y = titulo2(fig, 0.06, y, "Por qué p80 y N máx 10")
y = texto(fig, 0.06, y, (
    "• Con N máx 10, Pucacruz sale para las tres operadoras en p70, p80 y p85. Con N máx 5 Claro lo pierde: El "
    "Valle ya tiene 5 sitios de Claro más probables.\n"
    "• El umbral es el que manda; el tope casi nunca se alcanza (El Valle llega a 7 con Claro en p80).\n"
    "• p80 deja al menos un sitio en cada parroquia; p85 deja a Llacao sin ninguno y p90 a cuatro parroquias. "
    "Un umbral fijo de 0,50 deja a Movistar con 7 sitios y pierde Pucacruz.\n"
    "• p80 equivale al 20 % más probable de la zona, en la misma lógica que la «zona apta» (10 % superior) de "
    "los mapas de la sesión 3."), ancho=100)
rep.cerrar(fig)

# --- Página 4: mapa general --------------------------------------------------
fig = rep.pagina("Mapa de sitios recomendados", f"p{PCTL} · máx. {N_MAX} por parroquia · fusión 1 km")
ax = fig.add_axes([0.03, 0.12, 0.94, 0.8])
fondo_mapa(ax)
for k, g in enumerate(GRUPOS, 1):
    marcador(ax, g["ancla"], g["celdas"], size=75, etiqueta=k)
b = zona.total_bounds
ax.set_xlim(b[0] - 500, b[2] + 500), ax.set_ylim(b[1] - 500, b[3] + 500)
leg = [Line2D([], [], marker="o", ls="", color=COLOR[o], markeredgecolor="white", markersize=8,
              label=f"{NOMBRE[o]} ({len(SEL[o])})") for o in OPS]
fig.legend(handles=leg, loc="center", bbox_to_anchor=(0.5, 0.095), ncol=3, frameon=False, fontsize=8)
fig.text(0.5, 0.065, "Un sitio con dos o tres anillos es compartido; el número es el del listado (orden por "
         "probabilidad).", ha="center", fontsize=7.5, color=GRIS)
rep.cerrar(fig)

# --- Página 5: por parroquia -------------------------------------------------
fig = rep.pagina("Resultado por parroquia", "Conteos")
filas_p = []
for par in sorted(df.parroquia.unique()):
    gs = [g for g in GRUPOS if df.parroquia[g["ancla"]] == par]
    sobre = int(((df.parroquia == par) & (df.prob >= UMBRAL)).sum())
    filas_p.append([par, f"{sobre:,}".replace(",", " ")]
                   + [sum(df.parroquia[i] == par for i in SEL[o]) for o in OPS]
                   + [sum((anteriores[o].parroquia == par).sum() for o in OPS) // 1, len(gs),
                      sum(len(g["celdas"]) == 3 for g in gs)])
filas_p.append(["Total", f"{int((df.prob >= UMBRAL).sum()):,}".replace(",", " ")]
               + [len(SEL[o]) for o in OPS] + [45, len(GRUPOS), n3])
y = 0.92
y = titulo2(fig, 0.06, y, "Sitios por parroquia y operadora")
tabla(fig, [0.06, y - 0.30, 0.88, 0.29],
      ["Parroquia", "Celdas ≥ p80", "Claro", "Movistar", "CNT", "Antes (3 listas)", "Sitios únicos",
       "Comp. por 3"], filas_p, size=7.6, resaltar=lambda r: r == len(filas_p) - 1)
y -= 0.33
y = titulo2(fig, 0.06, y, "Comparación con la lista anterior")
filas_c = [[NOMBRE[o], comp[o][0], comp[o][1], comp[o][2], comp[o][0] - comp[o][2]] for o in OPS]
tabla(fig, [0.06, y - 0.09, 0.88, 0.08],
      ["Operadora", "Antes", "Ahora", "Siguen (< 1 km)", "Salen"], filas_c, size=7.6)
y -= 0.12
y = texto(fig, 0.06, y, (
    ("La lista nueva contiene a la anterior por completo" if all(comp[o][2] == comp[o][0] for o in OPS) else
     "La lista nueva contiene a la anterior casi por completo")
    + ": los 15 sitios de antes de cada operadora tienen probabilidad ≥ 0,405, por encima del umbral p80. Lo que "
    "se añade son los sitios de las parroquias que antes no alcanzaban el top-15 global. Al cortar por parroquia, "
    "dos sitios a ambos lados de una frontera ya no se excluyen entre sí por la separación de 1,5 km.\n"
    "Llacao, Sayausí y Sidcay quedan con pocos sitios: tienen pocas celdas sobre el umbral, no por el tope."),
    ancho=100)
rep.cerrar(fig)

# --- Páginas 6+: listado ------------------------------------------------------
cab = ["#", "Parroquia", "Barrio cercano", "Lat", "Lon", "Prob.", "Pctl", "Operadoras",
       "Déficit C/M/CNT", "Torre propia C/M/CNT (m)"]


def fmt(v, f):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f(v)


filas_l = []
for _, r in TABLA.iterrows():
    filas_l.append([r.sitio, r.parroquia, str(r.barrio_cercano)[:22], es(r.lat, 4), es(r.lon, 4),
                    es(r.prob_sitio, 3), es(r.percentil_zona, 0), r.operadoras.replace("Movistar", "Mov."),
                    " / ".join(fmt(r[f"{o}_pct_deficit"], lambda v: f"{v:.0f}") for o in OPS),
                    " / ".join(fmt(r[f"{o}_dist_torre_m"], lambda v: f"{v:.0f}") for o in OPS)])
POR_PAG = 34
for p in range(0, len(filas_l), POR_PAG):
    fig = rep.pagina("Listado de sitios recomendados", f"{p + 1}–{min(p + POR_PAG, len(filas_l))} de {len(filas_l)}")
    tabla(fig, [0.03, 0.06, 0.94, 0.87], cab, filas_l[p:p + POR_PAG], size=6.6,
          anchos=[0.035, 0.09, 0.15, 0.07, 0.075, 0.055, 0.045, 0.15, 0.12, 0.17],
          resaltar=lambda r, p=p: TABLA.n_operadoras[p + r] == 3)
    if p + POR_PAG >= len(filas_l):
        fig.text(0.04, 0.045, "Resaltados: sitios compartidos por las tres operadoras. Déficit y torre propia se "
                 "miden en la celda de cada operadora (a < 1 km de la del sitio); «—» = el sitio no es para esa "
                 "operadora. Lista completa con coordenadas de cada celda en sitios_recomendados_por_parroquia.csv.",
                 fontsize=6.8, color=GRIS, wrap=True)
    rep.cerrar(fig)

rep.fin()
print(f"{PDF}\n{len(GRUPOS)} sitios únicos; por operadora:", {o: len(SEL[o]) for o in OPS}, "comp:", comp)
