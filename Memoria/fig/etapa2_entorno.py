"""Figuras de población, entorno (PoI, barrios, hidrografía), contexto urbano y cobertura 4G de una celda. Sección 4.3.

Todas usan la celda 19179 (centro parroquial de El Valle), salvo la de cobertura (celda 16004, con
déficit distinto en cada operadora). Cada cálculo se compara con el CSV.
Salidas: met_poblacion.png, met_entorno_celda.png, met_contexto_urbano.png, met_cobertura_celda.png
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch, Rectangle
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.spatial import cKDTree
from shapely.geometry import Point, box
from shapely.ops import nearest_points

from etapa2_comun import *  # noqa: F401,F403

ID_CELDA = 19179
ID_COB = 16004


def circulo(ax, cx, cy, r, texto=None, ang=45, lw=0.8):
    ax.add_patch(Circle((cx, cy), r, fc="none", ec="black", ls=(0, (4, 3)), lw=lw, zorder=6))
    if texto:
        a = np.radians(ang)
        ax.text(cx + r * np.cos(a), cy + r * np.sin(a), texto, fontsize=8.4, ha="left", va="bottom", zorder=9,
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.8))


# ---------------------------------------------------------------- población
def poblacion(df, cel):
    cx, cy = cel.x, cel.y
    vor = gpd.read_file(DATASET_GPKG, layer="voronoi_poblacion").to_crs(CRS)
    barrios = gpd.read_file(BARRIOS, layer="barrios").to_crs(CRS)
    zona = gpd.read_file(ZONA, layer="zona").to_crs(CRS)
    vor["dens_km2"] = vor.densidad_hab_m2 * 1e6
    mitad = 5300
    ventana = box(cx - mitad, cy - mitad, cx + mitad, cy + mitad)

    fig = nueva_fig(3.3)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.45, 1])
    ax = fig.add_subplot(gs[0])
    v = vor[vor.intersects(ventana)]
    norm = Normalize(0, 1500)
    v.plot(ax=ax, column="dens_km2", cmap="YlOrBr", norm=norm, edgecolor="white", linewidth=0.6, zorder=1)
    zona.boundary.plot(ax=ax, color="black", linewidth=0.5, zorder=3)
    b = barrios[barrios.intersects(ventana)]
    ax.scatter(b.geometry.x, b.geometry.y, s=7, color="black", zorder=5)
    for r, t, a in ((1000, "1 km", 70), (2000, "2 km", 55), (5000, "5 km", 40)):
        circulo(ax, cx, cy, r, texto=t, ang=a)
    ax.plot(cx, cy, "s", ms=6.5, color=CNT, mec="white", mew=0.9, zorder=8)
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "a", "polígonos de Voronoi")
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap="YlOrBr"), ax=ax, orientation="horizontal",
                      fraction=0.05, pad=0.02, aspect=30)
    cb.set_label("densidad del polígono (hab/km²)")
    cb.outline.set_linewidth(0.4)
    leg = ax.legend(handles=[Line2D([], [], marker="o", color="w", markerfacecolor="black", markersize=4, label="punto de barrio"),
                             Line2D([], [], marker="s", color="w", markerfacecolor=CNT, markersize=6, label="celda de ejemplo")],
                    loc="upper left", fontsize=8.4)
    leg.set_zorder(20)
    c_pol = vor[vor.contains(Point(cx, cy))].iloc[0]
    print("polígono:", c_pol.barrio, "| población celda csv", cel.poblacion, "densidad", cel.densidad_hab_km2)

    ax = fig.add_subplot(gs[1])
    pob = df.poblacion.to_numpy()
    arbol = cKDTree(df[["x", "y"]].to_numpy())
    vals = [pob[arbol.query_ball_point([cx, cy], r)].sum() for r in (1000, 2000, 5000)]
    print("población a 1/2/5 km:", [round(x, 1) for x in vals], "csv", cel.poblacion_1km, cel.poblacion_2km, cel.poblacion_5km)
    ax.barh([2, 1, 0], vals, color=[MORADO, NARANJA, CIAN], edgecolor="white", height=0.62)
    for yv, v_ in zip([2, 1, 0], vals):
        ax.text(v_ + max(vals) * 0.02, yv, f"{v_:,.0f}".replace(",", " "), va="center", fontsize=9.6, fontweight="bold")
    ax.set_yticks([2, 1, 0])
    ax.set_yticklabels(["1 km", "2 km", "5 km"], fontsize=9.6)
    ax.set_xlim(0, max(vals) * 1.3)
    ax.set_xlabel("habitantes dentro del radio")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)
    titulo(ax, "b", "población por radio")
    ax.text(0.98, 0.5, f"población de la\ncelda sola\n{cel.poblacion:.1f} hab", transform=ax.transAxes, ha="right", va="center",
            fontsize=9.0, color=GRIS_OSC, linespacing=1.3)
    guardar(fig, "met_poblacion.png")


# ---------------------------------------------------------------- entorno
CAT = {"educación": ("Educación", NARANJA, "o"), "salud": ("Salud", MORADO, "P"), "comercio": ("Comercio", CIAN, "s"),
       "culto": ("Culto", "#5D6D7E", "^"), "recreación/deporte": ("Recreación", "#8A9A2B", "D"),
       "servicios públicos": ("Servicios", "#7B5B3A", "p")}


def entorno(df, cel):
    cx, cy = cel.x, cel.y
    poi = gpd.read_file(POI, layer="poi").to_crs(CRS)
    barrios = gpd.read_file(BARRIOS, layer="barrios").to_crs(CRS)
    lineas = gpd.read_file(HIDRO, layer="lineas").to_crs(CRS)
    agua = gpd.read_file(HIDRO, layer="poligonos").to_crs(CRS)

    fig = nueva_fig(4.25)
    gs = fig.add_gridspec(1, 2)
    mitad = 2250
    ventana = box(cx - mitad, cy - mitad, cx + mitad, cy + mitad)
    pt = Point(cx, cy)

    # (a) PoI y barrio más cercano
    ax = fig.add_subplot(gs[0])
    ax.add_patch(Rectangle((cx - mitad, cy - mitad), 2 * mitad, 2 * mitad, fc=GRIS_FONDO, ec="none", zorder=0))
    p = poi[poi.intersects(ventana)]
    resto = p[~p.categoria.isin(CAT)]
    ax.scatter(resto.geometry.x, resto.geometry.y, s=7, color=GRIS_CLARO, zorder=3)
    for cat, (nom, col, mk) in CAT.items():
        q = p[p.categoria == cat]
        ax.scatter(q.geometry.x, q.geometry.y, s=22, marker=mk, color=col, edgecolor="white", linewidth=0.4, zorder=4)
    for r, t, a in ((500, "500 m", 70), (1000, "1 km", 55), (2000, "2 km", 40)):
        circulo(ax, cx, cy, r, texto=t, ang=a)
    d_poi = poi.distance(pt)
    j = d_poi.idxmin()
    ax.plot([cx, poi.geometry.x[j]], [cy, poi.geometry.y[j]], color=CLARO, lw=1.2, zorder=5)
    b_dist = barrios.distance(pt)
    k = b_dist.idxmin()
    ax.plot([cx, barrios.geometry.x[k]], [cy, barrios.geometry.y[k]], color="black", lw=1.2, zorder=5)
    ax.scatter(barrios.geometry.x[k], barrios.geometry.y[k], s=40, marker="*", color="black", zorder=6)
    ax.plot(cx, cy, "s", ms=6.5, color=CNT, mec="white", mew=0.9, zorder=8)
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "a", "puntos de interés y barrio")
    n = [int((d_poi <= r).sum()) for r in (500, 1000, 2000)]
    print("PoI:", n, "csv", cel.n_poi_500m, cel.n_poi_1000m, cel.n_poi_2000m, "| dist PoI", round(d_poi.min()), cel.dist_poi_m,
          "| dist barrio", round(b_dist.min()), cel.dist_barrio_m)
    man = [Line2D([], [], marker=mk, color="w", markerfacecolor=col, markersize=5.5, label=nom) for _, (nom, col, mk) in CAT.items()]
    man += [Line2D([], [], color=CLARO, lw=1.2, label=f"punto más cercano ({cel.dist_poi_m:.0f} m)"),
            Line2D([], [], color="black", lw=1.2, label=f"barrio más cercano ({cel.dist_barrio_m:.0f} m)")]
    ax.legend(handles=man, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=8.4, columnspacing=1.0,
              handletextpad=0.4, labelspacing=0.3)
    ax.text(0.98, 0.02, f"{n[0]} puntos a 500 m\n{n[1]} puntos a 1 km\n{n[2]} puntos a 2 km", transform=ax.transAxes,
            fontsize=9.0, ha="right", va="bottom", linespacing=1.3, bbox=dict(fc="white", ec=GRIS_CLARO, lw=0.5, pad=2.5), zorder=9)

    # (b) hidrografía
    ax = fig.add_subplot(gs[1])
    ax.add_patch(Rectangle((cx - mitad, cy - mitad), 2 * mitad, 2 * mitad, fc=GRIS_FONDO, ec="none", zorder=0))
    agua[agua.intersects(ventana)].plot(ax=ax, color="#BFD7EA", zorder=1, edgecolor="none")
    lineas[lineas.intersects(ventana)].plot(ax=ax, color=CNT, linewidth=1.1, zorder=4)
    union_r = lineas.union_all()
    pc, _ = nearest_points(union_r, pt)
    ax.plot([cx, pc.x], [cy, pc.y], color="black", lw=1.2, zorder=6)
    ax.plot(cx, cy, "s", ms=6.5, color=CNT, mec="white", mew=0.9, zorder=8)
    ax.set_xlim(cx - mitad, cx + mitad)
    ax.set_ylim(cy - mitad, cy + mitad)
    ax.set_aspect("equal")
    limpiar(ax)
    titulo(ax, "b", "hidrografía")
    print("cauce", round(pt.distance(union_r)), cel.dist_cauce_m)
    man = [Line2D([], [], color=CNT, lw=1.1, label="cauce"),
           Patch(facecolor="#BFD7EA", label="cuerpo de agua"),
           Line2D([], [], color="black", lw=1.2, label=f"cauce más cercano ({cel.dist_cauce_m:.0f} m)")]
    ax.legend(handles=man, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=1, fontsize=8.4, columnspacing=1.0,
              handletextpad=0.4, labelspacing=0.3)
    barra_escala(ax, 1000, "1 km", x=0.04, y=0.04)
    guardar(fig, "met_entorno_celda.png")



# ---------------------------------------------------------------- contexto urbano
CENTRO_CUENCA = (-79.00450, -2.89740)   # Parque Calderón (lon, lat), igual que construir_dataset_periurbano.py


def contexto_urbano(df, cel):
    """Área urbana = hueco que rodean las 11 parroquias (cierre morfológico de ±500 m)."""
    from shapely.geometry import Polygon
    parr = gpd.read_file(LIMITES).to_crs(CRS)
    zona = gpd.read_file(ZONA, layer="zona").to_crs(CRS)
    centro = gpd.GeoSeries(gpd.points_from_xy([CENTRO_CUENCA[0]], [CENTRO_CUENCA[1]]), crs=4326).to_crs(CRS).iloc[0]
    cerrada = parr.union_all().buffer(500).buffer(-500)
    urbana = next(Polygon(r) for g in getattr(cerrada, "geoms", [cerrada]) for r in g.interiors
                  if Polygon(r).contains(centro))
    pt = Point(cel.x, cel.y)
    pb, _ = nearest_points(urbana.boundary, pt)
    print("área urbana km2", round(urbana.area / 1e6, 1), "| dist borde", round(pt.distance(urbana)), cel.dist_area_urbana_m,
          "| dist centro", round(pt.distance(centro)), cel.dist_centro_cuenca_m)

    fig = nueva_fig(3.6)
    ax = fig.add_subplot()
    zona.plot(ax=ax, color=GRIS_FONDO, edgecolor="none", zorder=1)
    parr.boundary.plot(ax=ax, color=GRIS_CLARO, linewidth=0.5, zorder=2)
    gpd.GeoSeries([urbana], crs=CRS).plot(ax=ax, color="#F5CBA7", edgecolor=NARANJA, linewidth=1.0, zorder=3)
    con = df[df.hay_radiobase == 1]
    ax.scatter(con.x, con.y, s=14, marker="*", color="black", zorder=6)
    ax.plot([cel.x, pb.x], [cel.y, pb.y], color=NARANJA, lw=1.5, zorder=7)
    ax.plot([cel.x, centro.x], [cel.y, centro.y], color=MORADO, lw=1.5, ls=(0, (4, 2)), zorder=7)
    ax.plot(centro.x, centro.y, "D", ms=6, color=MORADO, mec="white", mew=0.8, zorder=8)
    ax.plot(cel.x, cel.y, "s", ms=6.5, color=CNT, mec="white", mew=0.9, zorder=8)
    xa, ya, xb, yb = zona.total_bounds
    ax.set_xlim(xa - 500, xb + 500)
    ax.set_ylim(ya - 500, yb + 500)
    ax.set_aspect("equal")
    limpiar(ax)
    barra_escala(ax, 5000, "5 km", x=0.04, y=0.04)
    man = [Patch(facecolor=GRIS_FONDO, label="zona de estudio"),
           Patch(facecolor="#F5CBA7", edgecolor=NARANJA, label="área urbana de Cuenca"),
           Line2D([], [], marker="D", color="w", markerfacecolor=MORADO, markersize=6, label="Parque Calderón"),
           Line2D([], [], marker="s", color="w", markerfacecolor=CNT, markersize=6, label="celda de ejemplo"),
           Line2D([], [], marker="*", color="w", markerfacecolor="black", markersize=8, label="celda con radiobase"),
           Line2D([], [], color=NARANJA, lw=1.5, label=f"al borde urbano ({cel.dist_area_urbana_m:,.0f} m)".replace(",", " ")),
           Line2D([], [], color=MORADO, lw=1.5, ls=(0, (4, 2)), label=f"al centro ({cel.dist_centro_cuenca_m:,.0f} m)".replace(",", " "))]
    fig.legend(handles=man, loc="outside right center", fontsize=8.4)
    guardar(fig, "met_contexto_urbano.png")

# ---------------------------------------------------------------- cobertura de la celda
def cobertura_celda(df):
    cel = df.loc[df.id_celda == ID_COB].iloc[0]
    x0, y1 = cel.x - 50, cel.y + 50
    tr = from_origin(x0, y1, 10, 10)
    ventana = box(x0, y1 - 100, x0 + 100, y1)
    niveles = {}
    fig = nueva_fig(2.65)
    axs = fig.subplots(1, 4)
    colores = ListedColormap(["#F0F0F0", NIVEL_COLOR[1], NIVEL_COLOR[2], NIVEL_COLOR[3]])
    for ax, op in zip(axs[:3], ("claro", "movistar", "cnt")):
        bandas = gpd.read_file(NORMALIZADO / "cobertura4g_periurbanas.gpkg", layer=f"cobertura4g_{op}").to_crs(CRS)
        bandas = bandas[bandas.intersects(ventana)]
        niv = np.zeros((10, 10), dtype="uint8")
        for _, b in bandas.iterrows():
            v = {"alta": 3, "media": 2, "baja": 1}[b.nivel]
            niv = np.maximum(niv, rasterize([(b.geometry, v)], out_shape=(10, 10), transform=tr, fill=0, dtype="uint8"))
        niveles[op] = niv
        ax.imshow(niv, extent=[x0, x0 + 100, y1 - 100, y1], cmap=colores, vmin=0, vmax=3, interpolation="nearest")
        for k in range(11):
            ax.axvline(x0 + 10 * k, color="white", lw=0.5)
            ax.axhline(y1 - 10 * k, color="white", lw=0.5)
        ax.set_xlim(x0, x0 + 100)
        ax.set_ylim(y1 - 100, y1)
        ax.set_aspect("equal")
        limpiar(ax)
        defi = 100 * ((niv <= 1).mean())
        ax.set_title(NOMBRE_OP[op], fontsize=10.8, fontweight="bold", color=OPER[op], pad=9)
        ax.set_xlabel(f"déficit {defi:.0f} %", fontsize=9.6, fontweight="bold")
        print(op, "déficit", defi, "csv", cel[f"pct_deficit_{op}"])
    sirve = sum((niveles[op] >= 2).astype(int) for op in niveles)
    ax = axs[3]
    ax.imshow(sirve, extent=[x0, x0 + 100, y1 - 100, y1], cmap=ListedColormap(["#E8836B", "#F2C14E", "#B7D7A8", "#2E8B57"]),
              vmin=0, vmax=3, interpolation="nearest")
    for k in range(11):
        ax.axvline(x0 + 10 * k, color="white", lw=0.5)
        ax.axhline(y1 - 10 * k, color="white", lw=0.5)
    ax.set_xlim(x0, x0 + 100)
    ax.set_ylim(y1 - 100, y1)
    ax.set_aspect("equal")
    limpiar(ax)
    ax.set_title("Operadoras con servicio", fontsize=10.2, pad=9)
    todas, nop = 100 * (sirve == 0).mean(), sirve.mean()
    ax.set_xlabel(f"déficit de todas {todas:.0f} %\nmedia {nop:.2f} operadoras", fontsize=9.6, fontweight="bold", linespacing=1.3)
    print("deficit todas", todas, "csv", cel.pct_deficit_todas, "| n_op", round(nop, 2), "csv", cel.n_operadoras_servicio)
    man = [Patch(facecolor=NIVEL_COLOR[3], label="RSRP alta"), Patch(facecolor="#E8836B", label="0 operadoras con servicio"),
           Patch(facecolor=NIVEL_COLOR[2], label="RSRP media"), Patch(facecolor="#F2C14E", label="1 operadora"),
           Patch(facecolor=NIVEL_COLOR[1], label="RSRP baja"), Patch(facecolor="#B7D7A8", label="2 operadoras"),
           Patch(facecolor="#F0F0F0", ec=GRIS_CLARO, label="sin cobertura"), Patch(facecolor="#2E8B57", label="3 operadoras")]
    fig.legend(handles=man, loc="outside lower center", ncol=4, columnspacing=1.2, fontsize=8.4)
    guardar(fig, "met_cobertura_celda.png")


def main():
    df = cargar_dataset()
    cel = df.loc[df.id_celda == ID_CELDA].iloc[0]
    poblacion(df, cel)
    entorno(df, cel)
    contexto_urbano(df, cel)
    cobertura_celda(df)


if __name__ == "__main__":
    main()
