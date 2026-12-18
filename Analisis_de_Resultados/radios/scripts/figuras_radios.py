"""Figuras de la prueba de desplazamiento (resultados de desplazamiento.py).

    fig01_huella        coincidencia de nivel de la huella del sitio según la distancia, un panel por sitio
    fig02_aporte        intersección / unión del aporte del sitio a la red de la Sesión 3 según la distancia
    fig03_direcciones   coincidencia de nivel según la dirección del movimiento a 60, 100 y 300 m
    fig04_mapas         nivel del sitio solo, en su punto y movido en la peor dirección a 60, 100, 300 y 1000 m

Uso (desde Analisis_de_Resultados):
    ..\\Metodologia\\pipeline\\.venv\\Scripts\\python.exe radios\\scripts\\figuras_radios.py
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
RADIOS = Path(__file__).resolve().parents[1]
sys.path += [str(RADIOS.parent / "scripts")]
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import figuras_comun as fc  # noqa: E402
from comun import el_valle  # noqa: E402
from figuras_comun import COLOR_NIVEL, REJILLA, TINTA, TINTA2, TINTA3, plt  # noqa: E402

RES = RADIOS / "resultados"
FIG = RADIOS / "figuras"
COLOR = "#1baf7a"      # el de la Sesión 3 en las figuras de Claro
GRIS_CELDA = "#eeede8"


def eje_distancia(ax, distancias, umbral):
    ax.set_xscale("log")
    ax.set_xticks(distancias)
    ax.set_xticklabels([str(d) if d not in (60, 71) else "" for d in distancias], rotation=90, fontsize=7.5)
    ax.minorticks_off()
    ax.axvspan(distancias[0] * 0.85, 55, color=GRIS_CELDA, zorder=0, lw=0)
    ax.axhline(umbral, color=TINTA3, lw=1, ls="--", zorder=1)
    ax.grid(axis="y", color=REJILLA, lw=0.8)
    ax.set_xlim(distancias[0] * 0.85, distancias[-1] * 1.15)
    ax.set_xlabel("Distancia (m)")


def banda(ax, r, m):
    ax.fill_between(r.distancia_m, r[f"{m}_min"], r[f"{m}_max"], color=COLOR, alpha=0.18, lw=0, zorder=2)
    ax.plot(r.distancia_m, r[f"{m}_mediana"], color=COLOR, lw=2, marker="o", ms=4, zorder=3)
    ax.plot(r.distancia_m, r[f"{m}_min"], color=COLOR, lw=0.9, ls=":", zorder=3)


def leyenda(fig, umbral_txt, y=-0.24):
    fig.legend(handles=[fc.Line2D([], [], color=COLOR, lw=2, marker="o", ms=4, label="Mediana de 12 direcciones"),
                        fc.Patch(color=COLOR, alpha=0.18, label="Mínimo a máximo"),
                        fc.Line2D([], [], color=COLOR, lw=0.9, ls=":", label="Peor dirección"),
                        fc.Line2D([], [], color=TINTA3, lw=1, ls="--", label=umbral_txt),
                        fc.Patch(color=GRIS_CELDA, label="Hasta 50 m: sigue en la celda de 100 m en las 12 direcciones")],
               loc="lower center", ncol=3, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, y))


def curvas(res, adm, desc, p, m, umbral, ylim, ylab, cols_adm, nombre, umbral_txt):
    sitios = p["sitios"]
    fig, axs = plt.subplots(1, len(sitios), figsize=(2.45 * len(sitios), 3.0), sharey=True)
    for ax, s in zip(axs, sitios):
        r = res[res.sitio == s].sort_values("distancia_m")
        eje_distancia(ax, p["distancias_m"], umbral)
        banda(ax, r, m)
        a = adm.set_index("sitio").loc[s]
        v = desc[desc.id_celda == int(s[1:])].set_index("variable").valor
        ax.set_title(s, fontsize=9.5, loc="left", color=TINTA, pad=24)
        ax.text(0, 1.02, f"desnivel {v['desnivel_celda_m']:.0f} m, TPI {v['tpi_1000m']:+.0f} m\n"
                f"admisible {a[cols_adm[0]]} m (mediana), {a[cols_adm[1]]} m (peor)",
                transform=ax.transAxes, fontsize=6.6, color=TINTA2, va="bottom")
        ax.set_ylim(*ylim)
    axs[0].set_ylabel(ylab)
    leyenda(fig, umbral_txt)
    fig.savefig(FIG / nombre)
    plt.close(fig)


def fig03(t, p, umbral):
    sitios = p["sitios"]
    estilos = {60: ("-", 2.0), 100: ("--", 1.6), 300: (":", 1.6)}
    fig, axs = plt.subplots(1, len(sitios), figsize=(2.15 * len(sitios), 2.8), sharey=True)
    for ax, s in zip(axs, sitios):
        for az in (0, 120, 240):
            ax.axvline(az, color=REJILLA, lw=4, zorder=0)
        for d, (ls, lw) in estilos.items():
            r = t[(t.sitio == s) & (t.distancia_m == d)].sort_values("direccion_deg")
            ax.plot(r.direccion_deg, r.coincidencia_nivel_pct, color=COLOR, ls=ls, lw=lw, marker="o", ms=3)
        ax.axhline(umbral, color=TINTA3, lw=1, ls="--")
        ax.set_xticks(range(0, 360, 90))
        ax.set_xlim(-10, 340)
        ax.set_ylim(0, 100)
        ax.grid(axis="y", color=REJILLA, lw=0.8)
        ax.set_xlabel("Dirección (°)")
        fc.titulo(ax, s)
    axs[0].set_ylabel("Coincidencia de nivel (%)")
    fig.legend(handles=[fc.Line2D([], [], color=COLOR, ls=ls, lw=lw, marker="o", ms=3, label=f"Movido {d} m")
                        for d, (ls, lw) in estilos.items()]
               + [fc.Line2D([], [], color=REJILLA, lw=4, label="Azimut de un sector"),
                  fc.Line2D([], [], color=TINTA3, lw=1, ls="--", label=f"Umbral {umbral:.1f} %")],
               loc="lower center", ncol=5, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.16))
    fig.savefig(FIG / "fig03_direcciones.png")
    plt.close(fig)


def fig04(t, sitio):
    z = np.load(RES / "rsrp.npz")
    lat, lon = z["lat"], z["lon"]
    n = int(round(np.sqrt(len(lat))))
    orden = np.lexsort((lon, -lat))
    paso = np.diff(np.unique(lon)).mean() / 2
    caja = (lon.min() - paso, lon.max() + paso, lat.min() - paso, lat.max() + paso)
    d = {"valle": gpd.GeoSeries([el_valle()], crs="EPSG:32717").to_crs(4326), "caja": caja}
    sombra = fc.relieve()
    casos = [(0, None)] + [(dist, t[(t.sitio == sitio) & (t.distancia_m == dist)]
                                  .sort_values("coincidencia_nivel_pct").iloc[0]) for dist in (60, 100, 300, 1000)]
    fig, axs = plt.subplots(1, len(casos), figsize=(2.3 * len(casos), 3.1))
    for ax, (dist, fila) in zip(axs, casos):
        clave = f"{sitio}_0_0" if fila is None else f"{sitio}_{dist}_{int(fila.direccion_deg)}"
        v = z[clave].astype(float)[orden].reshape(n, n)
        fc.base(ax, d, sombra, zoom=False)
        fc.capa(ax, d, fc.clase(v), cmap=fc.CMAP_NIVEL, vmin=0, vmax=3)
        if fila is None:
            fc.titulo(ax, f"{sitio} en su punto")
        else:
            fc.titulo(ax, f"{dist} m hacia {int(fila.direccion_deg)}°\ncoincidencia {fila.coincidencia_nivel_pct:.0f} %")
            ax.plot(fila.lon, fila.lat, marker="^", color="white", mec=TINTA, ms=6, zorder=8)
    fig.legend(handles=[fc.Patch(color=COLOR_NIVEL[k], label=fc.ETIQUETA_NIVEL[k]) for k in ("alta", "media", "baja")]
               + [fc.Line2D([], [], marker="^", color="white", mec=TINTA, ms=6, ls="", label="Sitio movido")],
               loc="lower center", ncol=4, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, 0.06))
    fig.savefig(FIG / "fig04_mapas.png")
    plt.close(fig)


def fig05(t_valle):
    """Los dos sitios de Paccha: huella según la distancia, frente a El Valle, y según la dirección."""
    rp = RES / "paccha"
    if not (rp / "resumen_radios.csv").exists():
        return
    p = json.loads((rp / "parametros.json").read_text(encoding="utf-8"))
    umbral = p["umbrales"]["coincidencia_nivel_pct"]
    res = pd.read_csv(rp / "resumen_radios.csv")
    t = pd.read_csv(rp / "desplazamientos.csv")
    adm = pd.read_csv(rp / "radio_admisible.csv").set_index("sitio")
    desc = pd.read_csv(rp / "descriptores.csv")
    valle = t_valle.groupby("distancia_m").coincidencia_nivel_pct.median()
    estilos = {30: ("-", 2.0), 50: ("--", 1.6), 100: (":", 1.6)}
    fig, axs = plt.subplots(1, 2 * len(p["sitios"]), figsize=(10.4, 3.1),
                            gridspec_kw={"width_ratios": [1.15, 1] * len(p["sitios"])})
    for k, s in enumerate(p["sitios"]):
        ax, ad = axs[2 * k], axs[2 * k + 1]
        r = res[res.sitio == s].sort_values("distancia_m")
        eje_distancia(ax, p["distancias_m"], umbral)
        ax.plot(valle.index, valle.values, color=TINTA3, lw=1.4, zorder=2)
        banda(ax, r, "coincidencia_nivel_pct")
        ax.set_ylim(0, 100)
        v = desc[desc.id_celda == int(s[1:])].set_index("variable").valor
        a = adm.loc[s]
        ax.set_title(f"{s} ({p['barrios'][s]})", fontsize=9.5, loc="left", color=TINTA, pad=24)
        ax.text(0, 1.02, f"desnivel {v['desnivel_celda_m']:.0f} m, pendiente {v['pendiente_media_deg']:.0f}°, "
                f"TPI {v['tpi_1000m']:+.0f} m\nadmisible {a.huella_mediana_m} m (mediana), {a.huella_peor_m} m (peor)",
                transform=ax.transAxes, fontsize=6.6, color=TINTA2, va="bottom")
        for d, (ls, lw) in estilos.items():
            x = t[(t.sitio == s) & (t.distancia_m == d)].sort_values("direccion_deg")
            ad.plot(x.direccion_deg, x.coincidencia_nivel_pct, color=COLOR, ls=ls, lw=lw, marker="o", ms=3)
        ad.axhline(umbral, color=TINTA3, lw=1, ls="--")
        ad.set_xticks(range(0, 360, 90))
        ad.set_xlim(-10, 340)
        ad.set_ylim(0, 100)
        ad.grid(axis="y", color=REJILLA, lw=0.8)
        ad.set_xlabel("Dirección (°)")
        ad.set_title("Según la dirección", fontsize=8.5, loc="left", color=TINTA2, pad=24)
    axs[0].set_ylabel("Coincidencia de nivel (%)")
    fig.legend(handles=[fc.Line2D([], [], color=COLOR, lw=2, marker="o", ms=4, label="Mediana de 12 direcciones"),
                        fc.Patch(color=COLOR, alpha=0.18, label="Mínimo a máximo"),
                        fc.Line2D([], [], color=COLOR, lw=0.9, ls=":", label="Peor dirección"),
                        fc.Line2D([], [], color=TINTA3, lw=1.4, label="Mediana de los 5 sitios de El Valle"),
                        fc.Line2D([], [], color=TINTA3, lw=1, ls="--", label=f"Umbral {umbral:.1f} %")]
               + [fc.Line2D([], [], color=COLOR, ls=ls, lw=lw, marker="o", ms=3, label=f"Movido {d} m")
                  for d, (ls, lw) in estilos.items()],
               loc="lower center", ncol=4, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.26))
    fig.savefig(FIG / "fig05_paccha.png")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    p = json.loads((RES / "parametros.json").read_text(encoding="utf-8"))
    u = p["umbrales"]
    t = pd.read_csv(RES / "desplazamientos.csv")
    res = pd.read_csv(RES / "resumen_radios.csv")
    adm = pd.read_csv(RES / "radio_admisible.csv")
    desc = pd.read_csv(RES / "descriptores.csv")
    curvas(res, adm, desc, p, "coincidencia_nivel_pct", u["coincidencia_nivel_pct"], (0, 100),
           "Coincidencia de nivel con el original (%)", ("huella_mediana_m", "huella_peor_m"), "fig01_huella.png",
           f"Umbral {u['coincidencia_nivel_pct']:.1f} % (Radio Mobile frente a Python)")
    curvas(res, adm, desc, p, "iou_aporte", u["iou_aporte"], (0, 1.02),
           "Intersección / unión del aporte\na la red en El Valle", ("aporte_mediana_m", "aporte_peor_m"),
           "fig02_aporte.png", f"Umbral {u['iou_aporte']:.3f} (Radio Mobile frente a Python)")
    fig03(t, p, u["coincidencia_nivel_pct"])
    peor = res[res.distancia_m == 100].sort_values("coincidencia_nivel_pct_min").sitio.iloc[0]
    fig04(t, peor)
    fig05(t)
    print(f"Figuras en {FIG}; mapas de {peor}")


if __name__ == "__main__":
    main()
