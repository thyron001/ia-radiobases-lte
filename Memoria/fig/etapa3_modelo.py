"""Figuras de la Etapa 3 (modelo Random Forest) del Capítulo 4.

Lee la predicción fuera de bloque del modelo final (sesión 3):
    Metodologia/pipeline/sesion_3_fuera_de_bloque/salidas/prediccion_celdas.csv
y el conjunto de datos de 100 m. Genera:
    met_evaluacion_modelo.png   curva ROC y curva de captura de las 40 celdas con radiobase
    met_idoneidad.png           mapa de idoneidad (percentil) de la zona y de El Valle
    met_sitios_operadora.png    sitios recomendados por operadora en El Valle
y escribe met_sitios_operadora.csv con los sitios elegidos.

Regla de selección por operadora (Sección 4.3): celdas de El Valle con déficit de la operadora ≥ 50 %, a más de
1 km de sus radiobases, ordenadas por probabilidad, separadas al menos 1.5 km y dentro del 10 % superior de la zona.
"""
import geopandas as gpd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch
from scipy.spatial import cKDTree
from sklearn.metrics import roc_curve, roc_auc_score

from etapa2_comun import *  # noqa: F401,F403

PRED = MET / "pipeline" / "sesion_3_fuera_de_bloque" / "salidas" / "prediccion_celdas.csv"
CORTE_PCT = 90          # 10 % superior de la zona
SEPARACION = 1500
DIST_OPERADORA = 1000
DEFICIT = 50
CMAP = LinearSegmentedColormap.from_list("idon", ["#F7F4EC", "#F2C14E", "#D68910", "#A0331F", "#4A1036"])


def datos():
    df = cargar_dataset()
    pr = pd.read_csv(PRED, encoding="utf-8-sig")
    assert (df.id_celda.to_numpy() == pr.id_celda.to_numpy()).all()
    df["p"] = pr.prob_sitio.to_numpy()
    df["pct"] = df.p.rank(pct=True) * 100
    return df


def raster(df, col, mascara=None):
    x0, y0 = df.x.min() - 50, df.y.min() - 50
    nc, nf = int((df.x.max() - x0) // 100) + 1, int((df.y.max() - y0) // 100) + 1
    m = np.full((nf, nc), np.nan)
    c = ((df.x - x0) // 100).astype(int)
    f = ((df.y - y0) // 100).astype(int)
    v = df[col].to_numpy(float).copy()
    if mascara is not None:
        v[~mascara] = np.nan
    m[f, c] = v
    return m, [x0, x0 + nc * 100, y0, y0 + nf * 100]


def fig_evaluacion(df):
    torre = df.hay_radiobase.to_numpy() == 1
    fondo = df.dist_radiobase_m.to_numpy() > 500
    sel = torre | fondo
    auc = roc_auc_score(torre[sel], df.p[sel])
    fpr, tpr, _ = roc_curve(torre[sel], df.p[sel])
    print(f"AUC {auc:.3f}")

    fig = nueva_fig(2.9)
    a, b = fig.subplots(1, 2)
    a.plot([0, 1], [0, 1], color=GRIS, ls="--", lw=0.8, label="azar (AUC = 0.5)")
    a.plot(fpr, tpr, color=MORADO, lw=1.6, label=f"modelo (AUC = {auc:.3f})")
    a.set_xlabel("tasa de falsos positivos")
    a.set_ylabel("tasa de verdaderos positivos")
    a.set_xlim(0, 1), a.set_ylim(0, 1.01)
    a.legend(loc="lower right")
    titulo(a, "a", "Curva ROC")

    orden = np.sort(df.pct.to_numpy()[torre])[::-1]
    zona = np.linspace(0, 100, 201)
    capt = [(orden >= 100 - z).mean() * 100 for z in zona]
    b.plot([0, 100], [0, 100], color=GRIS, ls="--", lw=0.8, label="azar")
    b.step(zona, capt, where="post", color=MORADO, lw=1.6, label="modelo")
    for z in (10, 20):
        c = (orden >= 100 - z).mean() * 100
        b.plot([z, z], [0, c], color=GRIS_OSC, lw=0.6, ls=":")
        b.plot(z, c, "o", color=MORADO, ms=4)
        b.annotate(f"{c:.1f} %", (z, c), xytext=(5, -2), textcoords="offset points", fontsize=8.4, va="top")
    b.set_xlabel("porcentaje de la zona marcado")
    b.set_ylabel("radiobases capturadas (%)")
    b.set_xlim(0, 100), b.set_ylim(0, 101)
    b.legend(loc="lower right")
    titulo(b, "b", "Curva de captura")
    for ax in (a, b):
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    guardar(fig, "met_evaluacion_modelo.png")


def fig_idoneidad(df, lim, sitios):
    valle = lim[lim.parroquia == "El Valle"].geometry.iloc[0]
    zona = gpd.read_file(ZONA, layer="zona").to_crs(CRS)
    torre = df[df.hay_radiobase == 1]
    m, ext = raster(df, "pct")
    fig = plt.figure(figsize=(ANCHO, 4.3))
    a = fig.add_axes([0.0, 0.25, 0.56, 0.68])
    b = fig.add_axes([0.59, 0.25, 0.41, 0.68])
    for ax in (a, b):
        im = ax.imshow(m, origin="lower", extent=ext, cmap=CMAP, vmin=0, vmax=100, interpolation="nearest", zorder=1)
        lim.boundary.plot(ax=ax, color=GRIS_CLARO, lw=0.4, zorder=2)
        gpd.GeoSeries([valle], crs=CRS).boundary.plot(ax=ax, color="black", lw=1.0, zorder=3)
        ax.set_aspect("equal")
    dentro = torre.pct >= CORTE_PCT
    for ax, s in ((a, 14), (b, 30)):
        ax.scatter(torre.x[dentro], torre.y[dentro], s=s, marker="o", color="white", edgecolor="black", lw=0.9, zorder=5)
        ax.scatter(torre.x[~dentro], torre.y[~dentro], s=s, marker="X", color="black", edgecolor="white", lw=0.5,
                   zorder=5)
    x0, y0, x1, y1 = zona.total_bounds
    a.set_xlim(x0 - 300, x1 + 300), a.set_ylim(y0 - 300, y1 + 300)
    vx0, vy0, vx1, vy1 = valle.bounds
    b.set_xlim(vx0 - 300, vx1 + 300), b.set_ylim(vy0 - 300, vy1 + 300)
    a.add_patch(Rectangle((vx0 - 300, vy0 - 300), vx1 - vx0 + 600, vy1 - vy0 + 600, fill=False, ec="black", lw=0.7,
                          ls="--", zorder=6))
    for ax in (a, b):
        limpiar(ax)
        ax.set_anchor("N")
    titulo(a, "a", "Zona de estudio")
    titulo(b, "b", "Parroquia El Valle")
    barra_escala(a, 5000, "5 km", y=0.03)
    barra_escala(b, 2000, "2 km", y=0.03)
    cax = fig.add_axes([0.3, 0.2, 0.4, 0.024])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_label("percentil de la probabilidad en la zona")
    man = [Line2D([], [], marker="o", color="w", markerfacecolor="white", markeredgecolor="black", ms=5.5,
                  label="radiobase en el 10 % superior"),
           Line2D([], [], marker="X", color="w", markerfacecolor="black", ms=6, label="radiobase fuera del 10 % superior"),
           Line2D([], [], color="black", lw=1.0, label="límite de El Valle")]
    fig.legend(handles=man, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.0))
    guardar(fig, "met_idoneidad.png")


def seleccionar(df, sitios):
    xy = df[["x", "y"]].to_numpy()
    ev = (df.parroquia == "El Valle").to_numpy()
    filas = []
    for op in ("claro", "movistar", "cnt"):
        so = sitios[sitios.operadora == op]
        d = cKDTree(np.c_[so.geometry.x, so.geometry.y]).query(xy)[0]
        cand = ev & (df[f"pct_deficit_{op}"].to_numpy() >= DEFICIT) & (d > DIST_OPERADORA)
        idx = np.flatnonzero(cand)
        idx = idx[np.argsort(-df.p.to_numpy()[idx])]
        elegidos = []
        for i in idx:
            if all(np.hypot(*(xy[i] - xy[j])) >= SEPARACION for j in elegidos):
                elegidos.append(i)
        print(op, "candidatas", cand.sum(), "separadas", len(elegidos))
        for k, i in enumerate([j for j in elegidos if df.pct[j] >= CORTE_PCT], 1):
            filas.append({"operadora": op, "orden": k, "id_celda": int(df.id_celda[i]), "x": df.x[i], "y": df.y[i],
                          "lat": df.lat[i], "lon": df.lon[i], "prob": round(df.p[i], 3), "percentil": round(df.pct[i], 1),
                          "deficit_op": df[f"pct_deficit_{op}"][i], "dist_radiobase_op_m": round(d[i]),
                          "barrio": df.barrio_cercano[i], "dist_barrio_m": df.dist_barrio_m[i],
                          "altitud_m": df.altitud_media_m[i], "candidatas": int(cand.sum())})
    rec = pd.DataFrame(filas)
    rec.to_csv(FIG / "met_sitios_operadora.csv", index=False, encoding="utf-8-sig")
    print(rec[["operadora", "orden", "id_celda", "prob", "percentil", "deficit_op", "dist_radiobase_op_m", "barrio"]])
    return rec


def fig_sitios(df, lim, sitios, rec):
    valle = lim[lim.parroquia == "El Valle"].geometry.iloc[0]
    vx0, vy0, vx1, vy1 = valle.bounds
    ev = (df.parroquia == "El Valle").to_numpy()
    fig = nueva_fig(3.6)
    axs = fig.subplots(1, 3)
    for ax, op in zip(axs, ("claro", "movistar", "cnt")):
        m, ext = raster(df, "pct", mascara=ev & (df[f"pct_deficit_{op}"].to_numpy() >= DEFICIT))
        g, _ = raster(df, "pct", mascara=ev)
        ax.imshow(np.where(np.isnan(g), np.nan, 1), origin="lower", extent=ext, cmap="Greys", vmin=0, vmax=8,
                  interpolation="nearest", zorder=0)
        im = ax.imshow(m, origin="lower", extent=ext, cmap=CMAP, vmin=0, vmax=100, interpolation="nearest", zorder=1)
        gpd.GeoSeries([valle], crs=CRS).boundary.plot(ax=ax, color="black", lw=1.0, zorder=3)
        so = sitios[sitios.operadora == op]
        for x, y in zip(so.geometry.x, so.geometry.y):
            ax.add_patch(Circle((x, y), DIST_OPERADORA, fill=False, ec=OPER[op], lw=0.8, ls="--", zorder=4))
        ax.scatter(so.geometry.x, so.geometry.y, s=22, marker="^", color=OPER[op], edgecolor="black", lw=0.5, zorder=5)
        r = rec[rec.operadora == op]
        ax.scatter(r.x, r.y, s=120, marker="*", color="white", edgecolor=OPER[op], lw=1.3, zorder=7)
        for _, s in r.iterrows():
            ax.annotate(str(s.orden), (s.x, s.y), xytext=(5, 4), textcoords="offset points", fontsize=8.4,
                        fontweight="bold", color=OPER[op], zorder=8)
        ax.set_xlim(vx0 - 300, vx1 + 300), ax.set_ylim(vy0 - 300, vy1 + 300)
        ax.set_aspect("equal")
        limpiar(ax)
        ax.set_title(NOMBRE_OP[op], fontsize=11.4, fontweight="bold", color=OPER[op], pad=9)
    barra_escala(axs[0], 2000, "2 km", y=0.02)
    cb = fig.colorbar(im, ax=list(axs), location="bottom", shrink=0.4, aspect=30, pad=0.02)
    cb.set_label("percentil de la probabilidad (solo celdas con déficit ≥ 50 % de la operadora)")
    man = [Patch(facecolor="#E6E6E6", edgecolor=GRIS_CLARO, label="déficit < 50 %"),
           Line2D([], [], marker="^", color="w", markerfacecolor=GRIS_OSC, markeredgecolor="black", ms=6,
                  label="radiobase de la operadora"),
           Line2D([], [], color=GRIS_OSC, lw=0.8, ls="--", label="radio de 1 km"),
           Line2D([], [], marker="*", color="w", markerfacecolor="white", markeredgecolor=GRIS_OSC, ms=10,
                  label="sitio recomendado")]
    fig.legend(handles=man, loc="outside lower center", ncol=4)
    guardar(fig, "met_sitios_operadora.png")


def main():
    df = datos()
    lim = gpd.read_file(LIMITES).to_crs(CRS)
    sitios = gpd.read_file(NORMALIZADO / "radiobases_lte_periurbanas.gpkg", layer="sitios").to_crs(CRS)
    fig_evaluacion(df)
    fig_idoneidad(df, lim, sitios)
    rec = seleccionar(df, sitios)
    fig_sitios(df, lim, sitios, rec)


if __name__ == "__main__":
    main()
