"""Mapas HTML (Leaflet) del modelo de sitios, con el estilo de mapa_radiobases_periurbanas.html.

Cada mapa tiene: base satelital Esri, zona de estudio, límite parroquial punteado, una o más
capas raster (probabilidad, variables) como imagen georreferenciada en Web Mercator, las
radiobases reales marcadas según el modelo las encontró o no, y un panel con la explicación.
"""
import base64
import io
import json
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
from matplotlib import cm, colors
from PIL import Image
from rasterio.transform import from_origin
from rasterio.warp import Resampling, calculate_default_transform, reproject

matplotlib.use("Agg")

METODOLOGIA = Path(__file__).resolve().parents[3]
ZONA = METODOLOGIA / "Zona de Estudio" / "zona_estudio.gpkg"
LIMITES = METODOLOGIA / "Puntos de Interes" / "fuentes" / "limites" / "limites_parroquias.gpkg"
LOGO = METODOLOGIA.parents[1] / "Practicas ARCOTEL" / "data_base_antennas" / "static" / "favicon.png"
CELDA = 100

PLANTILLA = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>__TITULO__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<link rel="icon" type="image/png" href="__LOGO__"/>
<style>
 body{background:#1f1f1f;color:#fff;font-family:Inter,system-ui,Arial;padding:20px;margin:0}
 .page-title{display:flex;align-items:center;gap:16px;margin:0 0 6px 0;font-size:24px}
 .page-title .logo{height:30px}
 .sub{color:#9a9a9a;font-size:13.5px;margin:0 0 14px 0}
 .wrap{display:grid;grid-template-columns:1fr 360px;gap:14px;height:calc(100vh - 120px);min-height:480px}
 #map{border-radius:12px;overflow:hidden;height:100%}
 .panel{background:#1c1c1c;border:1px solid #333;border-radius:12px;padding:14px 16px;overflow-y:auto;font-size:13.5px;line-height:1.55}
 .panel h3{margin:4px 0 8px;font-size:14px;color:#ffd54a;text-transform:uppercase;letter-spacing:.04em}
 .panel .kv{display:grid;grid-template-columns:1fr auto;gap:6px;padding:4px 0;border-bottom:1px dashed #2a2a2a}
 .panel .kv .k{color:#9a9a9a}.panel p{margin:6px 0 10px}
 .legend{position:absolute;left:12px;bottom:22px;z-index:500;background:rgba(28,28,28,.9);border:1px solid #333;border-radius:10px;padding:10px 12px;font-size:12.5px;line-height:1.7}
 .legend .sw{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:8px;vertical-align:-1px;border:1.5px solid #fff}
 .legend .bar{width:180px;height:10px;border-radius:4px;margin:4px 0 2px}
 .legend .poly{display:inline-block;width:14px;height:10px;margin-right:8px;border:2px dashed #ffd54a}
 .legend .zona{display:inline-block;width:14px;height:10px;margin-right:8px;border:2px solid #f2a541}
 .parr-label{background:rgba(28,28,28,.82);color:#fff;border:1px solid #444;border-radius:999px;padding:2px 8px;font-size:11.5px;font-weight:600;box-shadow:none}
 .parr-label::before{display:none}
 .leaflet-control-layers{background:rgba(28,28,28,.92)!important;color:#fff;border:1px solid #333!important;border-radius:10px!important;font-size:12.5px}
 .leaflet-popup-content-wrapper{background:rgba(255,255,255,.85);border-radius:14px;color:#0b1324}
 @media (max-width:1000px){.wrap{grid-template-columns:1fr;height:auto}#map{height:70vh}}
</style></head><body>
<h1 class="page-title"><img class="logo" src="__LOGO__"/>__TITULO__</h1>
<div class="sub">__SUBTITULO__</div>
<div class="wrap"><div style="position:relative"><div id="map"></div><div class="legend" id="legend"></div></div>
<div class="panel">__PANEL__</div></div>
<script>
const ZONA=__ZONA__, PARR=__PARR__, RASTERS=__RASTERS__, PUNTOS=__PUNTOS__;
const map=L.map('map',{zoomSnap:0.25});
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{attribution:'Esri',maxZoom:19}).addTo(map);
map.createPane('ras').style.zIndex=350; map.createPane('lin').style.zIndex=420; map.createPane('pts').style.zIndex=620;
const zona=L.geoJSON(ZONA,{pane:'lin',interactive:false,style:{color:'#f2a541',weight:2,fill:false}}).addTo(map);
L.geoJSON(PARR,{pane:'lin',interactive:false,style:{color:'#ffd54a',weight:1.6,dashArray:'6 6',fill:false},
  onEachFeature:(f,l)=>l.bindTooltip(f.properties.parroquia,{permanent:true,direction:'center',className:'parr-label'})}).addTo(map);
const capas={}; let primera=null;
RASTERS.forEach((r,i)=>{const lyr=L.imageOverlay(r.png,r.bounds,{pane:'ras',opacity:r.opacidad??0.78}); capas[r.nombre]=lyr; if(i===0){lyr.addTo(map);primera=r;}});
const grupos={};
PUNTOS.forEach(p=>{(grupos[p.grupo]??=L.layerGroup().addTo(map)).addLayer(L.circleMarker([p.lat,p.lon],{pane:'pts',radius:p.r??6,weight:1.5,color:'#fff',fillColor:p.color,fillOpacity:.95}).bindPopup(p.texto))});
L.control.layers(capas,grupos,{collapsed:false,position:'topright'}).addTo(map);
function leyenda(r){const g=PUNTOS.reduce((a,p)=>(a[p.grupo]=p.color,a),{});
 document.getElementById('legend').innerHTML=`<b>${r.nombre}</b><div class="bar" style="background:${r.gradiente}"></div>`+
 `<div style="display:flex;justify-content:space-between;color:#bbb"><span>${r.min}</span><span>${r.max}</span></div>`+
 Object.entries(g).map(([k,c])=>`<div><span class="sw" style="background:${c}"></span>${k}</div>`).join('')+
 `<div><span class="zona"></span>Zona de estudio</div><div><span class="poly"></span>Límite parroquial</div>`;}
leyenda(primera); map.on('baselayerchange',e=>leyenda(RASTERS.find(r=>r.nombre===e.name)));
const ajustar=()=>{map.invalidateSize();map.fitBounds(zona.getBounds(),{padding:[10,10]});};
let movio=false; ['mousedown','wheel','touchstart'].forEach(ev=>document.getElementById('map').addEventListener(ev,()=>movio=true,{passive:true}));
new ResizeObserver(()=>{if(!movio)ajustar();}).observe(document.getElementById('map')); ajustar();
</script></body></html>"""


def _gradiente(cmap):
    paso = [colors.to_hex(cmap(v)) for v in np.linspace(0, 1, 8)]
    return "linear-gradient(90deg," + ",".join(paso) + ")"


def raster_png(df, valores, cmap="magma", vmin=None, vmax=None, mascara=None):
    """Valores por celda → PNG RGBA en Web Mercator y sus límites lat/lon para L.imageOverlay."""
    x0, y1 = df.x.min() - CELDA / 2, df.y.max() + CELDA / 2
    ncol = int(round((df.x.max() + CELDA / 2 - x0) / CELDA))
    nfil = int(round((y1 - (df.y.min() - CELDA / 2)) / CELDA))
    a = np.full((nfil, ncol), np.nan, dtype="float32")
    fil = ((y1 - df.y.to_numpy()) // CELDA).astype(int)
    col = ((df.x.to_numpy() - x0) // CELDA).astype(int)
    v = np.asarray(valores, dtype="float32")
    if mascara is not None:
        v = np.where(mascara, v, np.nan)
    a[fil, col] = v
    src_t = from_origin(x0, y1, CELDA, CELDA)
    dst_t, w, h = calculate_default_transform(32717, 3857, ncol, nfil, x0, y1 - nfil * CELDA, x0 + ncol * CELDA, y1)
    dst = np.full((h, w), np.nan, dtype="float32")
    reproject(a, dst, src_transform=src_t, src_crs=32717, dst_transform=dst_t, dst_crs=3857,
              resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    vmin = float(np.nanmin(dst)) if vmin is None else vmin
    vmax = float(np.nanmax(dst)) if vmax is None else vmax
    mapa_c = matplotlib.colormaps[cmap] if isinstance(cmap, str) else cmap
    rgba = (mapa_c(np.clip((dst - vmin) / max(vmax - vmin, 1e-12), 0, 1)) * 255).astype("uint8")
    rgba[np.isnan(dst), 3] = 0
    buf = io.BytesIO()
    Image.fromarray(rgba).save(buf, format="PNG", optimize=True)
    oeste, norte = dst_t * (0, 0)
    este, sur = dst_t * (w, h)
    esquinas = gpd.GeoSeries(gpd.points_from_xy([oeste, este], [sur, norte]), crs=3857).to_crs(4326)
    bounds = [[esquinas.y[0], esquinas.x[0]], [esquinas.y[1], esquinas.x[1]]]
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), bounds, mapa_c, vmin, vmax


def capa(df, nombre, valores, cmap="magma", vmin=None, vmax=None, fmt="{:.2f}", mascara=None, opacidad=0.78):
    png, bounds, mapa_c, lo, hi = raster_png(df, valores, cmap, vmin, vmax, mascara)
    return {"nombre": nombre, "png": png, "bounds": bounds, "gradiente": _gradiente(mapa_c),
            "min": fmt.format(lo), "max": fmt.format(hi), "opacidad": opacidad}


def guardar_mapa(ruta, titulo, subtitulo, panel_html, rasters, puntos):
    zona = gpd.read_file(ZONA, layer="zona").to_crs(4326)
    zona["geometry"] = zona.geometry.simplify(0.00008)
    parr = gpd.read_file(LIMITES).to_crs(4326)[["parroquia", "geometry"]]
    parr["geometry"] = parr.geometry.simplify(0.00008)
    logo = ("data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode()) if LOGO.exists() else ""
    html = (PLANTILLA.replace("__TITULO__", titulo).replace("__SUBTITULO__", subtitulo)
            .replace("__PANEL__", panel_html).replace("__LOGO__", logo)
            .replace("__ZONA__", zona.to_json(drop_id=True))
            .replace("__PARR__", parr.to_json(ensure_ascii=False, drop_id=True))
            .replace("__RASTERS__", json.dumps(rasters))
            .replace("__PUNTOS__", json.dumps(puntos, ensure_ascii=False)))
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_text(html, encoding="utf-8")
