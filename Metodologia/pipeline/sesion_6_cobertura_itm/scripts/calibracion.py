"""Banco de pruebas para calibrar la simulación ITM de Claro contra los polígonos reales de ARCOTEL.

Idea: la pérdida de propagación ITM de cada sitio/frecuencia se calcula una sola vez y se guarda
(``cache_perdidas_*.npz``). Todo lo demás (bandas incluidas, diagrama horizontal y vertical, tilt,
umbrales) se recombina en numpy, así que probar una configuración cuesta milisegundos.

Datos de antena por banda y sector: ``datos/claro_sectores_rfe1a.csv`` (RFE-1A, tomado de Notion).
Solo se evalúan las celdas cuyo sitio de Claro más cercano (entre los 108 del CSV) es una de las 23
estructuras documentadas, a menos de 6 km; así no se castiga al modelo por sitios sin datos.
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import features
from rasterio.transform import from_origin
from scipy.ndimage import map_coordinates

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import cobertura_itm as ci  # noqa: E402

PIPELINE = AQUI.parents[1]
METODOLOGIA = PIPELINE.parent
DATOS = AQUI.parent / "datos"
SAL = AQUI.parent / "salidas"
CELDA = 100.0
RADIO = 8000.0
FREQ = {"700": 700.0, "850": 850.0, "1900": 1950.0, "AWS": 2100.0}   # MHz usados para cada banda
BANDA_CLAVE = {"700": "700", "850": "850", "1900": "1900", "AWS 1700/2100": "AWS",
               "AWS 1700/2100 (2.ª portadora)": "AWS"}


class Banco:
    def __init__(self, op="claro", sect_csv=None):
        self.op = op
        z = gpd.read_file(METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg", layer="zona").to_crs(32717)
        x0, y0, x1, y1 = z.total_bounds
        self.x0 = np.floor(x0 / CELDA) * CELDA - 2000
        self.y1 = np.ceil(y1 / CELDA) * CELDA + 2000
        self.w = int((np.ceil(x1 / CELDA) * CELDA + 2000 - self.x0) / CELDA)
        self.h = int((self.y1 - (np.floor(y0 / CELDA) * CELDA - 2000)) / CELDA)
        self.tr = from_origin(self.x0, self.y1, CELDA, CELDA)
        xs = self.x0 + CELDA * (np.arange(self.w) + 0.5)
        ys = self.y1 - CELDA * (np.arange(self.h) + 0.5)
        self.X, self.Y = np.meshgrid(xs, ys)
        self.zona = features.rasterize(z.geometry, out_shape=(self.h, self.w), transform=self.tr,
                                       fill=0, default_value=1).astype(bool)
        r = pd.read_csv(PIPELINE / "00_preparacion" / "datos" / "radiobases_lte_periurbanas.csv", encoding="utf-8-sig")
        self.claro = r[r.operadora == op].reset_index(drop=True)   # todos los sitios de la operadora
        sect = pd.read_csv(DATOS / (sect_csv or f"{op}_sectores_rfe1a.csv"), encoding="utf-8-sig")
        self.sect = sect[sect.azimut.notna()].copy()
        self.sect["clave"] = self.sect.banda.astype(str).map(BANDA_CLAVE)
        self.sit = self.claro[self.claro.codigo.isin(self.sect.codigo.unique())].reset_index(drop=True)
        # real
        real = gpd.read_file(PIPELINE / "00_preparacion" / "datos" / "cobertura4g_periurbanas.gpkg",
                             layer=f"cobertura4g_{op}")
        self.nivel = np.zeros((self.h, self.w), dtype=np.int8)  # 0 fuera, 1 baja, 2 media, 3 alta
        for k, n in enumerate(["baja", "media", "alta"], start=1):
            m = features.rasterize(real[real.nivel == n].geometry, out_shape=(self.h, self.w),
                                   transform=self.tr, fill=0, default_value=1).astype(bool)
            self.nivel[m] = k
        # máscara de evaluación (Voronoi respecto de los 108 sitios de Claro)
        d_todos = np.min([np.hypot(self.X - a, self.Y - b) for a, b in zip(self.claro.x, self.claro.y)], axis=0)
        d_doc = np.min([np.hypot(self.X - a, self.Y - b) for a, b in zip(self.sit.x, self.sit.y)], axis=0)
        self.mask = self.zona & (d_doc <= d_todos + 1) & (d_doc < 6000)
        self.dem = ci.cargar_dem()
        self.itm = ci.ITM()

    # ------------------------------------------------------------ pérdidas ITM
    def perdidas(self, h_rx=1.5, clima=2, mdvar=2, conf=0.5, rel=0.5, tag="base", alturas=None, dem_factor=1):
        """dict[(codigo, h_tx)] -> dict[clave_banda] -> array (h, w) de pérdida en dB.

        dem_factor > 1 simula un DEM más grueso (p. ej. 3 = 90 m, como SRTM3 de Radio Mobile): se promedia
        en bloques y el perfil se muestrea con paso 30*factor m."""
        ruta = SAL / (f"cache_perdidas_{tag}.npz" if self.op == "claro" else f"cache_perdidas_{self.op}_{tag}.npz")
        if ruta.exists():
            z = np.load(ruta, allow_pickle=True)
            return z["perdidas"].item()
        inv = ~self.dem["transform"]
        f_ = int(dem_factor)
        datos = self.dem["datos"]
        if f_ > 1:
            v = np.where(datos < -1000, np.nan, datos)
            H, W = (v.shape[0] // f_) * f_, (v.shape[1] // f_) * f_
            with np.errstate(all="ignore"):
                datos = np.nanmean(v[:H, :W].reshape(H // f_, f_, W // f_, f_), axis=(1, 3))
            datos = np.where(np.isfinite(datos), datos, -9999.0)
        paso_dem = ci.PASO_DEM * f_
        out = {}
        for _, s in self.sit.iterrows():
            sx, sy = s.x, s.y
            hts = sorted(self.sect[self.sect.codigo == s.codigo].altura_m.dropna().unique())
            for ht in hts:
                d = np.hypot(self.X - sx, self.Y - sy)
                arr = {k: np.full((self.h, self.w), np.nan, dtype="float32") for k in FREQ}
                c0, r0 = inv * (sx, sy)
                for i, j in zip(*np.nonzero((d <= RADIO) & (d > 0))):
                    dd = d[i, j]
                    n = max(int(dd // paso_dem), 2) + 1
                    t = np.linspace(0, 1, n)
                    c1, r1 = inv * (self.X[i, j], self.Y[i, j])
                    el = map_coordinates(datos, [(r0 + t * (r1 - r0)) / f_ - .5,
                                                 (c0 + t * (c1 - c0)) / f_ - .5],
                                         order=1, mode="nearest")
                    if np.any(el < -1000):
                        continue
                    paso = dd / (n - 1)
                    for k, f in FREQ.items():
                        arr[k][i, j] = self.itm.perdida_db(ht, h_rx, el, paso, f, clima=clima, mdvar=mdvar,
                                                           confianza=conf, confiab=rel)
                out[(s.codigo, ht)] = arr
                print("  pérdida", s.codigo, ht, flush=True)
        np.savez_compressed(ruta, perdidas=np.array(out, dtype=object))
        return out

    # ------------------------------------------------------------ recombinación
    def prx(self, perd, bandas=("700", "850", "1900", "AWS"), bw_h=65.0, att_max=25.0, tilt=0.0, bw_v=0.0,
            offset_db=0.0, gan_fija=None, h_rx=1.5, off_banda=None):
        """Mejor potencia recibida (dBm, sin descontar por RE) por celda.

        off_banda: ajuste en dB por banda, p. ej. {"700": 0, "850": 0, "1900": -3, "AWS": -3}."""
        off_banda = off_banda or {}
        best = np.full((self.h, self.w), -np.inf, dtype="float32")
        for _, s in self.sit.iterrows():
            dx, dy = self.X - s.x, self.Y - s.y
            rum = (np.degrees(np.arctan2(dx, dy)) + 360) % 360
            dist = np.hypot(dx, dy)
            sec = self.sect[(self.sect.codigo == s.codigo) & self.sect.clave.isin(bandas)]
            for _, q in sec.iterrows():
                L = perd[(s.codigo, q.altura_m)][q.clave]
                att = ci.diagrama_3gpp_db(rum - q.azimut, ancho=bw_h, max_db=att_max)
                if bw_v > 0:
                    ang = np.degrees(np.arctan2(q.altura_m - h_rx, np.maximum(dist, 1.0)))
                    att = att + np.minimum(12 * ((ang - tilt) / bw_v) ** 2, 20.0)
                g = q.ganancia_dbi if gan_fija is None else gan_fija
                v = q.potencia_dbm + g - att - L + offset_db + off_banda.get(q.clave, 0.0)
                v = np.nan_to_num(v, nan=-np.inf)
                np.maximum(best, v, out=best)
        return best

    def evaluar(self, prx, niveles=(3, 2, 1), pasos=np.arange(-140, 20.5, 0.5)):
        """Para cada nivel real (acumulado) devuelve (mejor IoU, umbral, recall, precisión)."""
        res = {}
        m = self.mask & np.isfinite(prx)
        for n in niveles:
            real = (self.nivel >= n) & self.mask
            mejor = (0, None, 0, 0)
            for u in pasos:
                s = (prx >= u) & self.mask
                tp = (real & s).sum(); fp = (~real & s).sum(); fn = (real & ~s).sum()
                iou = tp / max(tp + fp + fn, 1)
                if iou > mejor[0]:
                    mejor = (iou, float(u), tp / max(tp + fn, 1), tp / max(tp + fp, 1))
            res[n] = mejor
        return res


def evaluar_rapido(b, prx, celdas=None):
    """Igual que Banco.evaluar pero vectorizado: IoU máximo por nivel recorriendo todos los umbrales.

    celdas: máscara booleana opcional para evaluar solo un subconjunto (p. ej. validación cruzada)."""
    m = b.mask if celdas is None else (b.mask & celdas)
    v = np.nan_to_num(prx[m], nan=-np.inf, neginf=-1e9)
    orden = np.argsort(-v)
    vs = v[orden]
    res = {}
    for n in (3, 2, 1):
        r = ((b.nivel[m] >= n))[orden]
        tp = np.cumsum(r)
        pred = np.arange(1, len(r) + 1)
        total_r = r.sum()
        iou = tp / (pred + total_r - tp)
        i = int(np.argmax(iou))
        res[n] = (float(iou[i]), float(vs[i]), float(tp[i] / max(total_r, 1)), float(tp[i] / pred[i]))
    return res


def resumen(res):
    nom = {3: "alta", 2: "alta+media", 1: "alta+media+baja"}
    return "  ".join(f"{nom[n]}: IoU {v[0]:.2f} @{v[1]:.1f}" for n, v in res.items())


if __name__ == "__main__":
    b = Banco()
    print("estructuras:", len(b.sit), " celdas evaluadas:", int(b.mask.sum()),
          " cubiertas reales:", int(((b.nivel > 0) & b.mask).sum()))
    perd = b.perdidas()
    print("listo")
