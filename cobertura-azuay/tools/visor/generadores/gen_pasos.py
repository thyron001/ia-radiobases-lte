"""Artboard del rediseño: modo claro/oscuro, vistas Mapa 2D y Mapa 3D."""
import json, math, os, sys
from paleta import NIVELES
from monoposte import css as css_antenas
R = os.path.dirname(os.path.abspath(__file__))
OUTP = os.path.join(R, "canvas", "project"); os.makedirs(OUTP, exist_ok=True)
B = json.load(open(os.path.join(R, "blobs.json")))
marks = json.load(open(os.path.join(R, "marks.json")))
sat = json.load(open(os.path.join(R, "sat_meta.json"), encoding="utf-8"))
data = json.load(open(os.path.join(R, "..", "estilo", "data.json"), encoding="utf-8"))

OPK = {"claro": "claro", "movistar": "tigo", "cnt": "cnt"}
OPN = {"claro": "Claro", "tigo": "Tigo", "cnt": "CNT"}

# ---------- posiciones ----------
lo0, la0, lo1, la1 = sat["bounds"]
my = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
def satxy(lat, lon):
    return round((lon - lo0) / (lo1 - lo0) * 100, 4), round((my(la1) - my(lat)) / (my(la1) - my(la0)) * 100, 4)
M = []
ri = ei = 0
for a, b in zip(marks["iso"], marks["d2"]):
    sx, sy = satxy(a["lat"], a["lon"])
    rc = a["t"] == "rc"
    M.append([a["x"], a["y"], b["x"], b["y"], sx, sy, 1 if rc else 0, OPK[a["op"]], a["rk"] or 0, ri if rc else ei])
    if rc: ri += 1
    else: ei += 1
M.sort(key=lambda m: m[5])   # de norte a sur: la antena de adelante tapa a la de atrás

# ---------- fichas ----------
def miles(n):
    n = int(round(n))
    return str(n) if n < 10000 else f"{n:,}".replace(",", " ")
def dec(x, n=1): return f"{x:.{n}f}".replace(".", ",")
SMALL = {"de", "del", "la", "las", "los", "y", "el", "en", "a"}
def nice(s):
    w = s.replace("_", " ").split()
    out = []
    for i, t in enumerate(w):
        if t.isupper() and len(t) > 1:
            t = t.lower()
            t = t if (i and t in SMALL) else t[:1].upper() + t[1:]
        out.append(t)
    r = " ".join(out)
    return r[:1].upper() + r[1:]
CAT = {"residencial/barrio": ("Barrio", "casa"), "culto": ("Culto", "culto"), "recreación/deporte": ("Deporte y recreación", "deporte"),
       "educación": ("Educación", "educacion"), "turismo": ("Turismo", "turismo"), "comercio": ("Comercio", "comercio"),
       "servicios públicos": ("Servicio público", "servicio"), "salud": ("Salud", "salud"), "transporte": ("Transporte", "transporte")}
IC = {
 "casa": "M4 11 12 4l8 7M6 9.5V20h12V9.5M10 20v-5h4v5",
 "culto": "M12 2v5M10 4h4M6 21v-9l6-5 6 5v9M4 21h16M10 21v-4a2 2 0 0 1 4 0v4",
 "deporte": "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0ZM12 7.5l4 3-1.5 4.5h-5L8 10.5ZM12 3v4.5M16 10.5l4.5-1.5M14.5 15l2.5 4M9.5 15 7 19M8 10.5 3.5 9",
 "educacion": "M2 9.5 12 5l10 4.5L12 14ZM6 11.5V16c3.5 2.5 8.5 2.5 12 0v-4.5M22 9.5V15",
 "turismo": "M4 8h3l2-3h6l2 3h3v11H4ZM8.5 13.5a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0-7 0Z",
 "comercio": "M5 8h14l-1 12H6ZM9 8V6.5a3 3 0 0 1 6 0V8",
 "servicio": "M3 9l9-5 9 5M5 10.5v7M9.5 10.5v7M14.5 10.5v7M19 10.5v7M3 20h18",
 "salud": "M9.5 4h5v5.5H20v5h-5.5V20h-5v-5.5H4v-5h5.5Z",
 "transporte": "M6 4h12a2 2 0 0 1 2 2v10H4V6a2 2 0 0 1 2-2ZM4 11h16M7.5 19.5v-3.5M16.5 19.5v-3.5M7.5 13.5h.01M16.5 13.5h.01",
}
from pyproj import Transformer
_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32717", always_xy=True)
def ubic(lat, lon):
    """Coordenadas geográficas (WGS84) y UTM 17 S de un punto, y su enlace a Google Maps."""
    e, n = _UTM.transform(lon, lat)
    g = lambda v: f"{abs(v):.5f}".replace(".", ",")
    return dict(geo=f"{g(lat)}° {'S' if lat < 0 else 'N'} · {g(lon)}° {'O' if lon < 0 else 'E'}",
                utm=f"{miles(e)} E · {miles(n)} N", gmaps=f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}")
REC = []
NREC = {k: sum(1 for r in data["rec"] if OPK[r["op"]] == k) for k in ("claro", "tigo", "cnt")}
for r in data["rec"]:
    op = OPK[r["op"]]
    top = 100 - r["pct"]
    topTxt = "Entre el 1 % más alto de la zona" if top <= 1 else f"Entre el {math.ceil(top)} % más alto de la zona"
    REC.append(dict(
        op=op, opName=OPN[op], rk=r["rk"], kind=f"sitio recomendado n.º {r['rk']}" + (f" · compartido con {' y '.join(OPN[OPK[c.strip()]] for c in r['comp'].split(';'))}" if r.get("comp") else ""), title=r["par"], sub=f"Barrio {r['bar']}", isRec=True, isEx=False,
        pctTxt=dec(r["p"] * 100) + " %", barW=f"{r['p']*100:.1f}%", topTxt=topTxt,
        kv=[{"k": "Personas a 2 km", "v": miles(r["pob"])}, {"k": "Personas que lo ven", "v": miles(r["vis"])},
            {"k": "Altitud", "v": f"{miles(r['alt'])} m"}, {"k": "Pendiente", "v": dec(r["pen"]) + "°"},
            {"k": "Radiobase más cercana", "v": f"{miles(r['dop'])} m"}, {"k": "Zona sin 4G", "v": f"{round(r['def_'])} %"}],
        **ubic(r["lat"], r["lon"]),
        poi=[{"n": nice(p[0]), "c": CAT[p[1]][0], "d": f"{miles(p[2])} m", "ic": IC[CAT[p[1]][1]]} for p in r["poi"]],
    ))

# radiobases actuales (mismo orden que en marks.json)
import csv
RBF = "C:/Users/tymin/OneDrive/Universidad de Cuenca/Tesis/Metodologia/pipeline/00_preparacion/datos/radiobases_lte_periurbanas.csv"
rows = {(r["operadora"], r["codigo"]): r for r in csv.DictReader(open(RBF, encoding="utf-8-sig"))}
ESTR = {"O (MONOPOLO)": "Monopolo", "O (Monopolo)": "Monopolo", "Monopolo": "Monopolo", "Torre Autosoportada": "Torre autosoportada",
        "Torreta": "Torreta", "O (Torreta)": "Torreta", "Mastiles": "Mástil", "Torre": "Torre"}
def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def rose(az):
    out = []
    for a in az:
        p = []
        for t in (a - 22, a + 22):
            r_ = math.radians(t); p.append((60 + 50 * math.sin(r_), 60 - 50 * math.cos(r_)))
        out.append(f"M60 60L{p[0][0]:.1f} {p[0][1]:.1f}A50 50 0 0 1 {p[1][0]:.1f} {p[1][1]:.1f}Z")
    return "".join(out)
EXD = []
for e in [e for e in data["ex"] if e["par"] != "fuera"]:
    r = rows[(e["op"], e["cod"])]; op = OPK[e["op"]]
    kv = []
    add = lambda k, v, wide=False: kv.append({"k": k, "v": v, "span": "grid-column: span 2" if wide else ""})
    if r["tipo_estructura"] in ESTR: add("Estructura", ESTR[r["tipo_estructura"]])
    if num(r["altura_estructura_m"]): add("Altura de la estructura", f"{dec(num(r['altura_estructura_m']), 1).replace(',0', '')} m")
    if num(r["altura_antena_m"]): add("Altura de antena", f"{dec(num(r['altura_antena_m']), 1).replace(',0', '')} m")
    if num(r["cota_m"]): add("Altitud", f"{miles(num(r['cota_m']))} m")
    if num(r["n_celdas_lte"]): add("Celdas LTE", str(int(num(r["n_celdas_lte"]))))
    if num(r["n_sectores"]): add("Sectores", str(int(num(r["n_sectores"]))))
    if r["bandas_mhz"]: add("Bandas", r["bandas_mhz"].replace("/", " · ") + " MHz", True)
    az = [int(float(x)) for x in r["azimuts_deg"].split("/")] if r["azimuts_deg"] else []
    if az: add("Azimuts", ", ".join(f"{a}°" for a in az), True)
    if r["mimo"] and r["mimo"] != "MMO": add("MIMO", r["mimo"].replace("/", " · "), True)
    if num(r["pire_max_w"]): add("PIRE máxima", f"{miles(num(r['pire_max_w']))} W")
    if num(r["ganancia_max_dbi"]): add("Ganancia máxima", dec(num(r["ganancia_max_dbi"])) + " dBi")
    if num(r["potencia_max_dbm"]): add("Potencia máxima", f"{dec(num(r['potencia_max_dbm'])).replace(',0', '')} dBm")
    n1 = 0
    for it in kv:
        if it["span"]:
            if n1 % 2: kv[kv.index(it) - 1]["span"] = "grid-column: span 2"
            n1 = 0
        else: n1 += 1
    if n1 % 2: kv[-1]["span"] = "grid-column: span 2"
    EXD.append(dict(op=op, opName=OPN[op], kind=f"radiobase actual {r['codigo']}", title=nice(r["nombre"]),
                    sub=f"Parroquia {r['parroquia_zona']}", isRec=False, isEx=True, kv=kv, rose=rose(az), hasRose=bool(az),
                    roseTxt=f"{len(az)} direcciones de antena" if az else "", **ubic(float(r["lat"]), float(r["lon"]))))

LAY = [("Modelo", "Percentil de probabilidad"), ("Modelo", "Probabilidad de sitio"),
       ("Por operadora", "Claro candidata"), ("Por operadora", "Tigo candidata"), ("Por operadora", "CNT candidata"),
       ("Por operadora", "Sin 4G · Claro"), ("Por operadora", "Sin 4G · Tigo"), ("Por operadora", "Sin 4G · CNT"),
       ("Terreno y población", "Altitud"), ("Terreno y población", "Pendiente"), ("Terreno y población", "Población a 2 km"), ("Terreno y población", "Población visible")]
UNIT = ["percentil", "probabilidad", "percentil", "percentil", "percentil", "% de la celda", "% de la celda", "% de la celda", "m", "grados", "habitantes", "habitantes"]
def barra(grad):
    """Degradado de la leyenda como PNG de 128 x 1: la GPU tarda medio segundo en compilar un linear-gradient de 8 colores."""
    import base64, io, re
    from PIL import Image
    cs = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in re.findall(r"#([0-9a-fA-F]{6})", grad)]
    assert "deg" in grad and "%" not in grad and len(cs) > 1, grad
    im = Image.new("RGB", (128, 1))
    for x in range(128):
        q = x / 127 * (len(cs) - 1); i = min(int(q), len(cs) - 2)
        im.putpixel((x, 0), tuple(round(a + (b - a) * (q - i)) for a, b in zip(cs[i], cs[i + 1])))
    o = io.BytesIO(); im.save(o, "PNG", optimize=True)
    return "url(data:image/png;base64," + base64.b64encode(o.getvalue()).decode() + ") 0 0 / 100% 100%"


LAYERS = []
for i, (g, n) in enumerate(LAY):
    c = sat["capas"][i]
    LAYERS.append(dict(g=g, n=n, url=B["capas"][i], grad=barra(c["grad"]), mn=c["mn"].replace(".", ","), mx=c["mx"].replace(".", ","), u=UNIT[i]))
LABELS = sat["labels"]
COV = [dict(op="claro", n="Claro", url="/_blob/096ead124082f7e4a9f656f91632963f"), dict(op="tigo", n="Tigo", url="/_blob/4a853b73a06c5192a4d51e55e74a66ca"),
       dict(op="cnt", n="CNT", url="/_blob/ef238e18bc0f40924cc1d956c24629dd")]
SAT_WIDE = "/_blob/9b0e8147bf55243d09de07ddadbcc487"
CIF = json.load(open(os.path.join(R, "cifras.json"), encoding="utf-8"))
OVL = []  # capas de cobertura por operadora: hoy, propuesta y solo las estaciones nuevas (gan)
for kind in ("cov", "prop", "gan"):
    for o in ("claro", "tigo", "cnt", "todas"):
        OVL.append(dict(k=kind, o=o, url=B[kind][o]))

# ---------- tokens ----------
TL = dict(bg="#FAF8F5", surf="rgba(255,255,255,0.80)", solid="#FFFFFF", ink="#0A1B33", mute="#5C6678", line="rgba(10,27,51,0.09)",
          acc="#0A2D5E", accInk="#FFFFFF", halo="#53AAFF", win="#EEF3F6", seg="#FFFFFF", dock="rgba(10,27,51,0.78)", shadow="0 30px 80px -30px rgba(10,27,51,0.30)",
          claro="#DA291C", tigo="#00843D", cnt="#0062B8", chipInk="#FFFFFF", exRing="#FFFFFF", track="rgba(10,27,51,0.10)")
TD = dict(bg="#050E1C", surf="rgba(11,26,48,0.74)", solid="#0B1A30", ink="#E3ECF7", mute="#8DA2BD", line="rgba(140,190,255,0.13)",
          acc="#53AAFF", accInk="#04101F", halo="#9CD0FF", win="#071426", seg="rgba(83,170,255,0.18)", dock="rgba(11,26,48,0.82)", shadow="0 30px 80px -30px rgba(0,0,0,0.80)",
          claro="#FF5A4E", tigo="#34D27B", cnt="#4DA3FF", chipInk="#04101F", exRing="#071426", track="rgba(140,190,255,0.14)")
for t, logo, iso, d2 in ((TL, B["logo_l"], B["iso_l"], B["d2_l"]), (TD, B["logo_d"], B["iso_d"], B["d2_d"])):
    t["logo"] = logo
VARS = ["bg", "surf", "solid", "ink", "mute", "line", "acc", "accInk", "halo", "win", "seg", "dock", "shadow", "claro", "tigo", "cnt", "chipInk", "exRing", "track"]

EASE = "cubic-bezier(.22,1,.36,1)"
EXPO = "cubic-bezier(.19,1,.22,1)"
TOWER = "M10.4 8.6a1.6 1.6 0 1 0 3.2 0a1.6 1.6 0 1 0-3.2 0ZM8 4.6a5.6 5.6 0 0 0 0 8M16 4.6a5.6 5.6 0 0 1 0 8M12 10.4v10.6M12 10.4 8.6 21M12 10.4 15.4 21M9.6 17h4.8"
X = "M6 6l12 12M18 6 6 18"
def svg(d, size=20, sw=1.8, extra=""):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="currentColor" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{extra}><path d="{d}"></path></svg>'
MAPA2D = "M9 4 3 6.5v13.5l6-2.5 6 2.5 6-2.5V4l-6 2.5L9 4ZM9 4v13.5M15 6.5V20"
RELIEVE3D = "M3 17.5 9.5 6.5l3.6 6 2.4-3.6L21 17.5H3ZM8 11l1.5 1.2 1.6-1.4"
CENTRAR = "M12 3v4M12 17v4M3 12h4M17 12h4M8 12a4 4 0 1 0 8 0a4 4 0 1 0-8 0Z"
DOCK = [("Panel", "M4 5h16v14H4ZM9.5 5v14", "layers")]
SUN = "M12 3v1.5M12 19.5V21M3 12h1.5M19.5 12H21M5.6 5.6l1.1 1.1M17.3 17.3l1.1 1.1M5.6 18.4l1.1-1.1M17.3 6.7l1.1-1.1M8 12a4 4 0 1 0 8 0a4 4 0 1 0-8 0Z"
MOON = "M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"

ZMAX = 60  # acercamiento máximo: unos 0,5 m por píxel
ICONOS = [IC[k] for k in ("casa", "culto", "deporte", "educacion", "turismo", "comercio", "servicio", "salud", "transporte")]  # orden de prep_vias.py
W_ = 1312; H_ = 780; CX, CY = W_ / 2, H_ / 2
BOX = {"sat": [144, 30, 1025, 720]}
ZORB = 20   # acercamiento con que se rodea una antena
CAM3 = dict(z=1.12, px=0, py=0, az=-0.3, inc=0.96, rel=1)  # vista 3D de inicio: giro e inclinación en radianes
EXAG = 1.6  # igual que en mapa3d.js
EXT = [144 - 512, 30 - 360, 2050, 1440]  # satélite ampliado: el doble de la zona, centrado

css = f"""<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&amp;family=Inter:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
a{{color:#0A2D5E}}a:hover{{color:#53AAFF}}
.tc{{transition:background-color .5s {EASE},color .5s {EASE},border-color .5s {EASE},box-shadow .5s {EASE}}}
.w{{display:inline-block;animation:rise .9s {EASE} backwards}}
@keyframes rise{{from{{opacity:0;transform:translateY(.25em);filter:blur(6px)}}}}
.fx{{transition:opacity .5s {EASE},visibility .5s}}
.view{{transition:opacity .9s {EASE},transform .9s {EASE},visibility .9s}}
.mov .stage,.mov .puntos{{will-change:transform}}.sup{{cursor:grab}}.arr .sup{{cursor:grabbing}}
.rec{{position:absolute;inset:0;overflow:hidden;pointer-events:none}}
.pt{{position:absolute;left:0;top:0;width:0;height:0;contain:layout style}}.pt.on{{z-index:3}}
.mk{{left:0;top:0;translate:-50% -50%;transform:scale(var(--k,1));transition:opacity .3s,visibility .3s,transform .45s cubic-bezier(.2,.8,.2,1.15)}}
.tapa .mk{{opacity:0!important;visibility:hidden!important}}
.plbl:hover{{transform:scale(1.07)}}.plbl:focus-visible{{outline:2px solid #FFFFFF;outline-offset:2px}}
{css_antenas(dict(l=TL, d=TD))}
.mk.rc,.mk.ex{{background:none}}.pt.nom{{z-index:5000}}
.mk.rc::before,.mk.ex::before{{content:"";position:absolute;left:50%;bottom:50%;width:28px;height:38px;margin-left:-14px}}.mk.ex::before{{width:22px;height:29px;margin-left:-11px}}
.pt:has(>.sel):not(.v3 *){{z-index:6000!important}}
.mk>svg{{opacity:0;transition:opacity .3s}}.v3 .ant{{opacity:0}}.v3 .mk::before{{display:none}}
.mk.rc:hover{{transform:scale(calc(var(--k,1)*1.18))}}.mk.ex:hover{{transform:scale(calc(var(--k,1)*1.3))}}
.cut{{transition:none}}.knob2{{transition:transform .3s cubic-bezier(.2,.8,.2,1.15),box-shadow .3s}}.knob2:hover{{transform:scale(1.12);box-shadow:0 8px 22px rgba(0,0,0,.4)}}.knob2:active{{transform:scale(.96)}}
.bar span{{transition:width .6s {EASE}}}
.ck{{transition:background-color .25s,border-color .25s}}.ckrow{{background-color:transparent;transition:background-color .25s}}.ckrow:hover{{background-color:var(--line)}}
.card{{transition:opacity .55s {EXPO},transform .55s {EXPO},visibility .55s,background-color .5s,border-color .5s,color .5s}}
.card.off{{transition-duration:.4s}}
.chip,.seg,.lay,.tg,.xb{{transition:background-color .3s {EASE},color .3s {EASE},border-color .3s,transform .3s {EASE},box-shadow .3s}}
.chip:hover,.tg:hover{{transform:translateY(-2px)}}.chip:active,.seg:active,.btn:active,.xb:active,.tile:active{{transform:scale(.97);transition-duration:.12s}}
.lay{{background-color:transparent}}.lay:hover{{background-color:var(--line)}}.xb{{background-color:transparent}}.xb:hover{{background-color:var(--line);transform:rotate(90deg)}}
.poi{{transition:background-color .25s,transform .45s cubic-bezier(.2,.8,.2,1.15)}}.poi:hover{{background-color:var(--line);transform:translateX(3px)}}
.dk{{position:relative;background-color:rgba(255,255,255,0.08);width:44px;height:44px;transition:width .35s {EASE},height .35s {EASE},background-color .25s}}
.dk svg{{transition:transform .35s {EASE}}}
.dk:hover{{width:54px;height:54px;background-color:rgba(255,255,255,0.18)}}.dk:hover svg{{transform:scale(1.15)}}
.dk:hover+.dk,.dk:has(+.dk:hover){{width:48px;height:48px}}
.dk .lb{{position:absolute;left:50%;bottom:calc(100% + 10px);transform:translate(-50%,4px);opacity:0;white-space:nowrap;pointer-events:none;transition:opacity .25s,transform .35s {EASE}}}
.dk:hover .lb{{opacity:1;transform:translate(-50%,0)}}
.gm{{transition:transform .35s cubic-bezier(.2,.8,.2,1.15),box-shadow .3s}}.gm:hover{{transform:translateY(-2px);box-shadow:0 8px 16px -8px rgba(0,0,0,.4)}}.gm:active{{transform:scale(.96)}}
.dk.dk-on{{background-color:rgba(255,255,255,0.30);box-shadow:inset 0 0 0 1px rgba(255,255,255,0.35)}}
.leyenda{{transition:visibility .45s,opacity .45s {EASE},transform .45s {EASE},background-color .5s {EASE},border-color .5s {EASE}}}
.knob{{transition:transform .5s {EXPO},background-color .5s}}
.tile{{transition:transform .45s cubic-bezier(.2,.8,.2,1.15),box-shadow .35s}}.tile img{{transition:transform .7s cubic-bezier(.2,.75,.2,1),filter .35s}}
.tile:hover{{transform:translateY(-7px) rotate(-.7deg) scale(1.025);box-shadow:0 18px 28px -12px rgba(10,27,51,.45);z-index:2}}
.tile:nth-child(2n):hover{{transform:translateY(-7px) rotate(.7deg) scale(1.025)}}.tile:hover img{{transform:scale(1.13);filter:brightness(1.06)}}
.btn{{transition:transform .45s cubic-bezier(.2,.8,.2,1.15),box-shadow .35s,background-color .5s,color .5s}}.btn:hover{{transform:translateY(-3px);box-shadow:0 12px 24px -12px rgba(10,27,51,.5)}}
.rng{{width:100%;accent-color:var(--acc)}}
.scr{{scrollbar-width:thin;overscroll-behavior:contain}}.scr>*{{flex-shrink:0}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
</style>"""

def words(ws, d0):
    return "".join(f'<span class="w" style="animation-delay: {d0 + i*40}ms">{w}</span> ' for i, w in enumerate(ws))

tiles = "".join(
    f'<a href="#" class="tile tc" style="display: block; position: relative; flex: 1 1 0; height: 150px; border-radius: 18px; overflow: hidden; background: var(--solid); border: 1px solid var(--line)">'
    f'<img src="{{{{ d2img }}}}" alt="" style="position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: {pos}">'
    f'<span class="tc" style="position: absolute; left: 12px; bottom: 10px; padding: 4px 10px; border-radius: 99px; background: var(--surf); backdrop-filter: blur(12px); font-size: 13px; font-weight: 600; color: var(--ink)">{lab}</span></a>'
    for pos, lab in [("10% 20%", "Sayausí"), ("60% 30%", "Sinincay"), ("85% 40%", "Ricaurte"), ("40% 80%", "Baños"), ("75% 85%", "El Valle")])

def sw(c, n, r):
    return (f'<div class="tc" style="display: flex; flex-direction: column; border-radius: 14px; overflow: hidden; background: var(--solid); border: 1px solid var(--line)">'
            f'<div style="height: 52px; background: {c}; box-shadow: inset 0 0 0 1px rgba(127,127,127,0.18)"></div>'
            f'<div style="padding: 8px 10px; font-size: 12px; line-height: 1.35"><b style="display: block; font-size: 13px; font-weight: 600">{n}</b><span style="color: var(--mute)">{c} · {r}</span></div></div>')
SWL = [("#0A2D5E", "Azul UCuenca", "marca, sitios"), ("#53AAFF", "Celeste", "halo, acento"), ("#BFD8A8", "Valle", "relieve bajo"), ("#E6CFA0", "Ladera", "relieve medio"), ("#FAF8F5", "Páramo", "fondo"), ("#0A1B33", "Tinta", "texto")]
SWD = [("#050E1C", "Abismo", "fondo"), ("#0B1A30", "Marino", "tarjetas"), ("#1D4673", "Ladera", "relieve alto"), ("#53AAFF", "Celeste", "acento, curvas"), ("#9CD0FF", "Hielo", "halo"), ("#E3ECF7", "Bruma", "texto")]
swl = "".join(sw(*x) for x in SWL); swd = "".join(sw(*x) for x in SWD)

MOT = [("Entrada del título", "Las dos líneas entran igual: palabra por palabra, sube 0,25 em y se aclara un desenfoque de 6 px, 0,9 s, 40 ms entre palabras."),
       ("Ficha", "Aparece solo al tocar un sitio recomendado o una radiobase actual: llega 24 px desde la derecha con desenfoque en 0,55 s. La X la cierra con el mismo gesto al revés, en 0,4 s."),
       ("Cambio de vista", "Mapa 2D a Mapa 3D: el mismo mapa se inclina y el relieve sale del plano, 1,5 s. Al volver se aplana igual."),
       ("Modos y cortina", "Al cambiar de paso, las capas se funden en 0,5 s. La cortina sigue al cursor sin retraso; los sitios recomendados solo aparecen del lado de la propuesta."),
       ("Zoom y arrastre", "La rueda del mouse acerca o aleja alrededor del cursor, de 1× a 4×, con una transición corta de 0,18 s. Arrastrar mueve el mapa."),
       ("Claro y oscuro", "Fondo, texto y bordes cruzan en 0,5 s; el relieve claro y el oscuro se funden uno en otro, y el interruptor desliza su perilla."),
       ("Dock", "El icono bajo el cursor pasa de 44 a 54 px y sus vecinos a 48 px. El dock se ensancha con ellos, así que nada se encima ni se corta; el nombre aparece encima.")]
motl = "".join(f'<div class="tc" style="display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 16px; padding: 11px 0; border-top: 1px solid var(--line); font-size: 14px; line-height: 1.45"><b style="font-weight: 600">{a}</b><span style="color: var(--mute)">{b}</span></div>' for a, b in MOT)
icons = "".join(f'<div style="display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 12px; color: var(--mute); text-align: center"><span class="tc" style="display: grid; place-items: center; width: 40px; height: 40px; border-radius: 12px; background: var(--line); color: var(--acc)">{svg(IC[k], 20)}</span>{n}</div>'
                for n, k in [("Barrio", "casa"), ("Culto", "culto"), ("Deporte", "deporte"), ("Educación", "educacion"), ("Turismo", "turismo"), ("Comercio", "comercio"), ("Servicio público", "servicio"), ("Salud", "salud")])

dock = "".join(f'<button class="dk tc {{{{ {c} }}}}" aria-label="{n}" aria-pressed="{{{{ {pr} }}}}" onClick="{{{{ {h} }}}}" style="display: grid; place-items: center; flex: none; border: 0; padding: 0; cursor: pointer; border-radius: 13px; color: #FFFFFF">{svg(d, 22)}<span class="lb" style="padding: 4px 9px; border-radius: 8px; background: rgba(10,27,51,0.9); color: #FFFFFF; font: 600 12px Inter, sans-serif">{n}</span></button>' for n, d, h, c, pr in (("Mapa 2D", MAPA2D, "go2d", "dk2", "pr2"), ("Mapa 3D", RELIEVE3D, "go3d", "dk3", "pr3")))
dock += '<span aria-hidden="true" style="align-self: center; width: 1px; height: 26px; margin: 0 2px; background: rgba(255,255,255,0.22)"></span>'
dock += "".join(f'<button class="dk tc" aria-label="{n}" onClick="{{{{ {h} }}}}" style="display: grid; place-items: center; flex: none; border: 0; padding: 0; cursor: pointer; border-radius: 13px; color: #FFFFFF">{svg(d, 22)}<span class="lb" style="padding: 4px 9px; border-radius: 8px; background: rgba(10,27,51,0.9); color: #FFFFFF; font: 600 12px Inter, sans-serif">{n}</span></button>' for n, d, h in DOCK)
dock += f'<button class="dk tc" aria-label="Cambiar a {{{{ otherTheme }}}}" onClick="{{{{ toggleTheme }}}}" style="display: grid; place-items: center; flex: none; border: 0; padding: 0; cursor: pointer; border-radius: 13px; color: #FFFFFF"><svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{{{{ themeIcon }}}}"></path></svg><span class="lb" style="padding: 4px 9px; border-radius: 8px; background: rgba(10,27,51,0.9); color: #FFFFFF; font: 600 12px Inter, sans-serif">{{{{ otherThemeCap }}}}</span></button>'

ROOT_H = 2280

html = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Visor de radiobases: resultados en 3 pasos</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{css}
</helmet>
<div class="tc" style="width: 1440px; height: {ROOT_H}px; box-sizing: border-box; padding: 56px 64px; display: flex; flex-direction: column; gap: 40px; background: var(--bg); color: var(--ink); font-family: Inter, -apple-system, sans-serif; -webkit-font-smoothing: antialiased; {{{{ vars }}}}">
<div style="display: flex; align-items: center; gap: 20px; height: 44px">
<span style="position: relative; display: block; width: 104px; height: 31px">
<img class="fx" src="{TL['logo']}" alt="Universidad de Cuenca" style="position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; object-position: left center; opacity: {{{{ lightOp }}}}">
<img class="fx" src="{TD['logo']}" alt="" style="position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; object-position: left center; opacity: {{{{ darkOp }}}}">
</span>
<span class="tc" style="width: 1px; height: 24px; background: var(--line)"></span>
<span style="font-size: 15px; font-weight: 600">Resultados en 3 pasos · Visor de radiobases LTE</span>
<span style="flex: 1"></span>
<span style="font-size: 14px; color: var(--mute)">{{{{ themeName }}}}</span>
<button class="tc" role="switch" aria-checked="{{{{ isDark }}}}" aria-label="Modo oscuro" onClick="{{{{ toggleTheme }}}}" style="position: relative; width: 76px; height: 40px; flex: none; border: 1px solid var(--line); border-radius: 99px; padding: 0; cursor: pointer; background: var(--track)">
<span class="knob" style="position: absolute; left: 4px; top: 3px; width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; background: var(--solid); color: var(--acc); box-shadow: 0 2px 8px rgba(0,0,0,0.25); transform: {{{{ knobTf }}}}"><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="{{{{ themeIconNow }}}}"></path></svg></span>
</button>
</div>
<div style="display: flex; flex-direction: column; gap: 16px">
<h1 style="margin: 0; font-family: Outfit, sans-serif; font-size: 72px; line-height: 1.02; font-weight: 600; letter-spacing: -0.04em; max-width: 1000px"><span style="display: block">{words(["Sitios", "recomendados", "para", "LTE"], 200)}</span><span class="tc" style="display: block; color: var(--mute)">{words(["en", "las", "parroquias", "de", "Cuenca"], 360)}</span></h1>
<p style="margin: 0; max-width: 780px; font-size: 19px; line-height: 1.5; color: var(--mute)">Tres pasos cuentan el resultado: la cobertura de hoy, dónde sugiere el modelo y la propuesta frente a lo de hoy. Toca un sitio o una radiobase para ver su ficha; la rueda del mouse acerca y aleja.</p>
</div>
<div class="tc" ref="{{{{ winRef }}}}" style="position: relative; height: {H_}px; flex: none; border-radius: 32px; overflow: hidden; background: var(--win); border: 1px solid var(--line); box-shadow: var(--shadow)">
<div class="stage" style="position: absolute; inset: 0; transform-origin: {CX}px {CY}px">
<div class="view" style="position: absolute; left: {EXT[0]}px; top: {EXT[1]}px; width: {EXT[2]}px; height: {EXT[3]}px; opacity: {{{{ satOp }}}}; visibility: {{{{ satVis }}}}; transform: {{{{ satTf }}}}">
<img class="satimg" elementtiming="mapa" src="/_blob/sat-previa" alt="Mapa satelital de Cuenca y sus parroquias" style="position: absolute; inset: 0; width: 100%; height: 100%"><img class="fx" src="{{{{ satHi }}}}" alt="" decoding="async" onLoad="{{{{ satListo }}}}" style="position: absolute; inset: 0; width: 100%; height: 100%; opacity: {{{{ satHiOp }}}}">
</div>
</div>
<div class="teselas fx" aria-hidden="true" style="opacity: {{{{ satOp }}}}; visibility: {{{{ satVis }}}}"></div>
<div class="stage" style="position: absolute; inset: 0; transform-origin: {CX}px {CY}px">
<div class="view" style="position: absolute; left: {EXT[0]}px; top: {EXT[1]}px; width: {EXT[2]}px; height: {EXT[3]}px; opacity: {{{{ satOp }}}}; visibility: {{{{ satVis }}}}; transform: {{{{ satTf }}}}">
<sc-for list="{{{{ covers }}}}" as="c" hint-placeholder-count="12"><div class="rec" data-k="{{{{ c.k }}}}"><img class="fx" src="{{{{ c.url }}}}" alt="" style="position: absolute; inset: 0; width: 100%; height: 100%; opacity: {{{{ c.op }}}}; visibility: {{{{ c.vis }}}}"></div></sc-for>
<div style="position: absolute; left: 25%; top: 25%; width: 50%; height: 50%">
<sc-for list="{{{{ rasters }}}}" as="r" hint-placeholder-count="12"><img class="fx" src="{{{{ r.url }}}}" alt="" style="position: absolute; inset: 0; width: 100%; height: 100%; opacity: {{{{ r.op }}}}; visibility: {{{{ r.vis }}}}"></sc-for>
</div>
</div>
</div>
<div aria-hidden="true" onPointerDown="{{{{ pdown }}}}" onPointerMove="{{{{ pmove }}}}" onPointerUp="{{{{ pup }}}}" onPointerCancel="{{{{ pup }}}}" class="sup" style="position: absolute; inset: 0; touch-action: none"></div>
<canvas class="trazos fx" aria-hidden="true" style="opacity: {{{{ satOp }}}}; visibility: {{{{ satVis }}}}"></canvas>
<canvas class="ondas" aria-hidden="true"></canvas>
<div class="escena" aria-hidden="true"></div>
<span class="fuentes">{{{{ fuentes }}}}</span>
<div class="pista" role="status"></div>
<button class="centrar" onClick="{{{{ center }}}}">{svg(CENTRAR, 16, 2)}<span>Centrar</span></button>
<div class="puntos" style="position: absolute; left: 0; top: 0; width: 0; height: 0"><sc-for list="{{{{ labels }}}}" as="l" hint-placeholder-count="11"><div class="pt nom {{{{ l.cls }}}}"><button class="mk plbl" aria-pressed="{{{{ l.on }}}}" aria-label="{{{{ l.aria }}}}" onClick="{{{{ l.go }}}}" style="position: absolute; border: 0; cursor: pointer; padding: 3px 9px; border-radius: 99px; font: 600 12px Inter, sans-serif; white-space: nowrap; {{{{ l.style }}}}">{{{{ l.n }}}}</button></div></sc-for>
<sc-for list="{{{{ marks }}}}" as="p" hint-placeholder-count="40">
<sc-if value="{{{{ p.rc }}}}" hint-placeholder-val="{{{{ false }}}}"><div class="pt"><button class="mk rc {{{{ p.cls }}}}" aria-label="{{{{ p.label }}}}" onClick="{{{{ p.pick }}}}" style="position: absolute; display: grid; place-items: center; border: 0; padding: 0; border-radius: 50%; cursor: pointer; color: #FFFFFF; {{{{ p.style }}}}"><span class="ant {{{{ p.ant }}}}"></span><svg aria-hidden="true" viewBox="0 0 24 24" width="62%" height="62%" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="{TOWER}"></path></svg></button></div></sc-if>
<sc-if value="{{{{ p.ex }}}}" hint-placeholder-val="{{{{ true }}}}"><div class="pt"><button class="mk ex {{{{ p.cls }}}}" aria-label="{{{{ p.label }}}}" onClick="{{{{ p.pick }}}}" style="position: absolute; display: grid; place-items: center; border: 0; padding: 0; border-radius: 50%; cursor: pointer; {{{{ p.style }}}}"><span class="ant {{{{ p.ant }}}}"></span><svg aria-hidden="true" viewBox="0 0 24 24" width="70%" height="70%" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="{TOWER}"></path></svg></button></div></sc-if>
</sc-for></div>
<sc-if value="{{{{ cutOn }}}}" hint-placeholder-val="{{{{ false }}}}"><div style="position: absolute; top: 0; bottom: 0; left: 0; width: 0; pointer-events: none">
<div style="position: absolute; top: 0; bottom: 0; left: -1px; width: 2px; background: #FFFFFF; box-shadow: 0 0 0 1px rgba(5,14,28,0.25)"></div>
<span style="position: absolute; right: 14px; top: 124px; padding: 4px 10px; border-radius: 99px; background: rgba(5,14,28,0.74); color: #FFFFFF; font: 600 12px Inter, sans-serif; white-space: nowrap">Antes</span>
<span style="position: absolute; left: 14px; top: 124px; padding: 4px 10px; border-radius: 99px; background: rgba(5,14,28,0.74); color: #FFFFFF; font: 600 12px Inter, sans-serif; white-space: nowrap">Con la propuesta</span>
<button class="knob2" aria-label="Mover la cortina entre hoy y la propuesta" onPointerDown="{{{{ cdown }}}}" onPointerMove="{{{{ cmove }}}}" onPointerUp="{{{{ cup }}}}" onKeyDown="{{{{ ckey }}}}" style="pointer-events: auto; position: absolute; left: -21px; top: 50%; width: 42px; height: 42px; margin-top: -21px; border-radius: 50%; border: 0; padding: 0; cursor: ew-resize; touch-action: none; display: grid; place-items: center; background: #FFFFFF; color: #0A1B33; box-shadow: 0 4px 14px rgba(0,0,0,0.35)">{svg("M8.5 7.5 4 12l4.5 4.5M15.5 7.5 20 12l-4.5 4.5M4 12h16", 20, 2.1)}</button>
</div></sc-if>
<div class="tc" role="tablist" aria-label="Qué mostrar" style="position: absolute; left: 50%; top: 24px; transform: translateX(-50%); display: flex; padding: 4px; border-radius: 14px; background: var(--surf); backdrop-filter: blur(20px) saturate(180%); border: 1px solid var(--line)">
<sc-for list="{{{{ modes }}}}" as="m" hint-placeholder-count="3"><button class="seg" role="tab" aria-selected="{{{{ m.on }}}}" onClick="{{{{ m.go }}}}" style="display: flex; align-items: center; gap: 7px; border: 0; cursor: pointer; padding: 9px 16px; border-radius: 10px; font: 600 14px Inter, sans-serif; {{{{ m.style }}}}"><span style="display: grid; place-items: center; width: 18px; height: 18px; border-radius: 50%; font-size: 11px; {{{{ m.num }}}}">{{{{ m.i }}}}</span>{{{{ m.n }}}}</button></sc-for>
</div>
<div class="card tc scr {{{{ panelCls }}}}" style="position: absolute; left: 24px; top: 24px; bottom: 24px; width: 300px; display: flex; flex-direction: column; gap: 14px; padding: 18px; box-sizing: border-box; border-radius: 22px; background: var(--surf); backdrop-filter: blur(24px) saturate(180%); border: 1px solid var(--line); overflow-y: auto; {{{{ panelStyle }}}}">
<div style="display: flex; flex-direction: column; gap: 4px">
<span style="font-size: 12px; font-weight: 600; color: var(--mute)">{{{{ md.step }}}}</span>
<b style="font-family: Outfit, sans-serif; font-size: 22px; font-weight: 600; letter-spacing: -0.02em">{{{{ md.title }}}}</b>
<span style="font-size: 13px; line-height: 1.45; color: var(--mute)">{{{{ md.desc }}}}</span>
</div>
<div class="tc" style="display: flex; padding: 3px; border-radius: 12px; background: var(--line)">
<sc-for list="{{{{ opsSel }}}}" as="o" hint-placeholder-count="4"><button class="seg" aria-pressed="{{{{ o.on }}}}" onClick="{{{{ o.go }}}}" style="flex: 1 1 0; border: 0; cursor: pointer; padding: 7px 0; border-radius: 9px; font: 600 13px Inter, sans-serif; {{{{ o.style }}}}">{{{{ o.n }}}}</button></sc-for>
</div>
<sc-if value="{{{{ parOn }}}}" hint-placeholder-val="{{{{ false }}}}"><button class="seg" onClick="{{{{ parClear }}}}" aria-label="Volver a toda la zona" style="align-self: flex-start; display: inline-flex; align-items: center; gap: 6px; border: 0; cursor: pointer; padding: 5px 8px 5px 11px; border-radius: 99px; background: var(--ink); color: var(--solid); font: 600 12px Inter, sans-serif">Parroquia {{{{ parName }}}}<svg aria-hidden="true" viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"></path></svg></button></sc-if>
<sc-if value="{{{{ parHint }}}}" hint-placeholder-val="{{{{ true }}}}"><span style="font-size: 12px; color: var(--mute)">Toca el nombre de una parroquia para ver sus cifras.</span></sc-if>
<div style="display: flex; flex-direction: column; gap: 2px">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px"><b style="font-family: Outfit, sans-serif; font-size: 36px; line-height: 1.05; font-weight: 600; letter-spacing: -0.04em; white-space: nowrap; color: {{{{ big.col }}}}">{{{{ big.v }}}}</b></div>
<span style="font-size: 13px; line-height: 1.4; color: var(--mute)">{{{{ big.lab }}}}</span>
</div>
<div class="tc" style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1px; border-radius: 12px; overflow: hidden; background: var(--line); border: 1px solid var(--line)">
<sc-for list="{{{{ big.stats }}}}" as="k" hint-placeholder-count="2"><div class="tc" style="display: flex; flex-direction: column; gap: 1px; padding: 8px 11px; background: var(--solid)"><b style="font-size: 17px; font-weight: 600">{{{{ k.v }}}}</b><span style="font-size: 12px; color: var(--mute)">{{{{ k.k }}}}</span></div></sc-for>
</div>
<sc-if value="{{{{ cmpOn }}}}" hint-placeholder-val="{{{{ false }}}}"><div class="tc" style="display: flex; padding: 3px; border-radius: 12px; background: var(--line)">
<sc-for list="{{{{ cmpSel }}}}" as="c" hint-placeholder-count="2"><button class="seg" aria-pressed="{{{{ c.on }}}}" onClick="{{{{ c.go }}}}" style="flex: 1 1 0; border: 0; cursor: pointer; padding: 7px 0; border-radius: 9px; font: 600 13px Inter, sans-serif; {{{{ c.style }}}}">{{{{ c.n }}}}</button></sc-for>
</div></sc-if>
<sc-if value="{{{{ big.ej }}}}" hint-placeholder-val="{{{{ false }}}}"><span style="font-size: 12px; line-height: 1.45; color: var(--mute)">Cobertura de los sitios nuevos calculada con el modelo ITM sobre el relieve (30 m), con los ajustes calibrados con Claro. Cada sitio: 700 MHz, tres sectores y 43 dBm.</span></sc-if>
<div class="tc" style="display: flex; flex-direction: column; gap: 10px; padding-top: 12px; border-top: 1px solid var(--line)">
<button class="ckrow" aria-expanded="{{{{ moreOn }}}}" onClick="{{{{ toggleMore }}}}" style="display: flex; align-items: center; justify-content: space-between; width: 100%; border: 0; cursor: pointer; padding: 6px 8px; border-radius: 9px; font: 600 14px Inter, sans-serif; color: var(--ink)">Más capas<span style="font-size: 12px; font-weight: 500; color: var(--mute)">{{{{ moreTxt }}}}</span></button>
<sc-if value="{{{{ moreOn }}}}" hint-placeholder-val="{{{{ false }}}}"><div style="display: flex; flex-direction: column; gap: 2px">
<sc-for list="{{{{ layerList }}}}" as="g" hint-placeholder-count="12">
<sc-if value="{{{{ g.head }}}}" hint-placeholder-val="{{{{ false }}}}"><span style="display: block; margin: 8px 0 2px; font-size: 12px; font-weight: 600; color: var(--mute)">{{{{ g.g }}}}</span></sc-if>
<button class="ckrow" role="checkbox" aria-checked="{{{{ g.on }}}}" onClick="{{{{ g.go }}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; border: 0; cursor: pointer; padding: 5px 8px; border-radius: 9px; font: 500 14px Inter, sans-serif; color: var(--ink)"><span class="ck" style="display: grid; place-items: center; flex: none; width: 18px; height: 18px; border-radius: 5px; color: #FFFFFF; {{{{ g.box }}}}"><svg aria-hidden="true" viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" style="opacity: {{{{ g.tick }}}}"><path d="M5 12.5l4.5 4.5L19 7.5"></path></svg></span>{{{{ g.n }}}}</button>
</sc-for>
</div></sc-if>
<label style="display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--mute)">Opacidad de las capas · {{{{ opTxt }}}}<input class="rng" type="range" min="0" max="100" value="{{{{ opVal }}}}" onInput="{{{{ setOp }}}}"></label>
<label style="display: flex; align-items: center; gap: 8px; font-size: 13px"><input type="checkbox" checked="{{{{ limOn }}}}" onChange="{{{{ toggleLim }}}}" style="accent-color: var(--acc)">Límites parroquiales</label>
<label style="display: flex; align-items: center; gap: 8px; font-size: 13px"><input type="checkbox" checked="{{{{ viasOn }}}}" onChange="{{{{ toggleVias }}}}" style="accent-color: var(--acc)">Vías y lugares</label>
</div>
</div>
<div class="tc leyenda" style="position: absolute; right: 20px; bottom: 20px; width: 236px; display: flex; flex-direction: column; gap: 12px; padding: 14px 16px; box-sizing: border-box; border-radius: 18px; background: var(--surf); backdrop-filter: blur(24px) saturate(180%); border: 1px solid var(--line); box-shadow: 0 14px 34px -18px rgba(0,0,0,0.4); color: var(--ink); opacity: {{{{ legOp }}}}; visibility: {{{{ legVis }}}}; transform: {{{{ legTf }}}}; pointer-events: none">
<span style="font-size: 12px; font-weight: 600; color: var(--mute)">Leyenda</span>
<sc-if value="{{{{ estLeg }}}}" hint-placeholder-val="{{{{ false }}}}"><div class="est" style="display: flex; gap: 16px; font-size: 12px; color: var(--mute)"><span style="display: inline-flex; align-items: center; gap: 7px"><svg aria-hidden="true" viewBox="0 0 16 20" width="14" height="18" style="overflow: visible"><path d="M4 20 6.6 7M12 20 9.4 7M5 15.5 10 10.5M11 15.5 6 10.5" fill="none" stroke="#F29A0C" stroke-width="1.8" stroke-linecap="round"></path><rect x="0" y="0" width="4" height="9" rx=".6" fill="var(--ink)"></rect><rect x="6" y="0" width="4" height="9" rx=".6" fill="var(--ink)"></rect><rect x="12" y="0" width="4" height="9" rx=".6" fill="var(--ink)"></rect></svg>Nueva</span><span style="display: inline-flex; align-items: center; gap: 7px"><svg aria-hidden="true" viewBox="0 0 16 20" width="14" height="18" style="overflow: visible"><path d="M4 20 6.6 7M12 20 9.4 7M5 15.5 10 10.5M11 15.5 6 10.5" fill="none" stroke="var(--mute)" stroke-width="1.2" stroke-linecap="round"></path><rect x="1.5" y="2" width="3" height="3.5" rx=".6" fill="var(--ink)"></rect><rect x="1.5" y="5.5" width="3" height="3.5" rx=".6" fill="#A9B4C2"></rect><rect x="6.5" y="2" width="3" height="3.5" rx=".6" fill="var(--ink)"></rect><rect x="6.5" y="5.5" width="3" height="3.5" rx=".6" fill="#A9B4C2"></rect><rect x="11.5" y="2" width="3" height="3.5" rx=".6" fill="var(--ink)"></rect><rect x="11.5" y="5.5" width="3" height="3.5" rx=".6" fill="#A9B4C2"></rect></svg>Actual</span></div></sc-if>
<sc-if value="{{{{ covLeg }}}}" hint-placeholder-val="{{{{ true }}}}"><div style="display: flex; gap: 12px; font-size: 12px; color: var(--mute)"><span style="display: inline-flex; align-items: center; gap: 5px"><i style="width: 14px; height: 10px; border-radius: 3px; background: {{{{ nivA }}}}; box-shadow: inset 0 0 0 1px rgba(10,27,51,0.28)"></i>Alta</span><span style="display: inline-flex; align-items: center; gap: 5px"><i style="width: 14px; height: 10px; border-radius: 3px; background: {{{{ nivM }}}}; box-shadow: inset 0 0 0 1px rgba(10,27,51,0.28)"></i>Media</span><span style="display: inline-flex; align-items: center; gap: 5px"><i style="width: 14px; height: 10px; border-radius: 3px; background: {{{{ nivB }}}}; box-shadow: inset 0 0 0 1px rgba(10,27,51,0.28)"></i>Baja</span></div></sc-if>
<sc-if value="{{{{ modLeg }}}}" hint-placeholder-val="{{{{ false }}}}"><div style="display: flex; flex-direction: column; gap: 4px"><div style="height: 8px; border-radius: 4px; background: {{{{ mod.grad }}}}"></div><div style="display: flex; justify-content: space-between; font-size: 12px; color: var(--mute)"><span>Menos idóneo</span><span>Más idóneo</span></div></div></sc-if>
<sc-for list="{{{{ legends }}}}" as="l" hint-placeholder-count="1"><div style="display: flex; flex-direction: column; gap: 4px; margin-top: 0">
<span style="font-size: 13px; font-weight: 600">{{{{ l.n }}}}</span>
<div style="height: 8px; border-radius: 4px; background: {{{{ l.grad }}}}"></div>
<div style="display: flex; justify-content: space-between; font-size: 12px; color: var(--mute)"><span>{{{{ l.mn }}}}</span><span>{{{{ l.u }}}}</span><span>{{{{ l.mx }}}}</span></div>
</div></sc-for>
</div>
<div class="card tc {{{{ cardCls }}}}" style="position: absolute; right: 20px; top: 20px; bottom: 20px; width: 360px; display: flex; flex-direction: column; border-radius: 24px; background: var(--surf); backdrop-filter: blur(24px) saturate(180%); border: 1px solid var(--line); box-shadow: 0 20px 50px -20px rgba(0,0,0,0.35); overflow: hidden; color: var(--ink); {{{{ cardStyle }}}}">
<div class="tc" style="position: relative; padding: 18px 20px 14px; display: flex; flex-direction: column; gap: 4px; border-bottom: 1px solid var(--line)">
<span style="font-size: 13px; color: var(--mute)"><b style="color: {{{{ s.col }}}}; font-weight: 700">{{{{ s.opName }}}}</b> · {{{{ s.kind }}}}</span>
<b style="font-family: Outfit, sans-serif; font-size: 28px; font-weight: 600; letter-spacing: -0.02em; padding-right: 36px">{{{{ s.title }}}}</b>
<span style="font-size: 13px; color: var(--mute)">{{{{ s.sub }}}}</span>
<div class="tc ubic" style="display: flex; flex-direction: column; gap: 6px; margin-top: 8px; padding: 8px 10px 9px; border-radius: 12px; background: var(--line)">
<div style="display: flex; align-items: center; justify-content: space-between"><span style="font-size: 12px; font-weight: 600; color: var(--mute)">Ubicación</span><a class="gm" href="{{{{ s.gmaps }}}}" target="_blank" rel="noopener" aria-label="Abrir la ubicación en Google Maps" title="Abrir en Google Maps" style="flex: none; display: inline-flex; align-items: center; gap: 5px; padding: 5px 9px; border-radius: 10px; background: var(--solid); color: var(--ink); font: 600 12px Inter, sans-serif; text-decoration: none; box-shadow: 0 1px 4px rgba(0,0,0,0.12)"><svg aria-hidden="true" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11ZM9.8 10a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0-4.4 0Z"></path></svg>Maps</a></div>
<div style="display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 2px 12px; font-size: 12.5px; line-height: 1.35">
<span style="color: var(--mute)">Geográficas</span><b style="font-weight: 600; font-variant-numeric: tabular-nums">{{{{ s.geo }}}}</b>
<span style="color: var(--mute)">UTM 17 S</span><b style="font-weight: 600; font-variant-numeric: tabular-nums">{{{{ s.utm }}}}</b>
</div>
</div>
<button class="xb" aria-label="Cerrar ficha" onClick="{{{{ close }}}}" style="position: absolute; right: 14px; top: 14px; display: grid; place-items: center; width: 36px; height: 36px; border: 0; padding: 0; border-radius: 50%; cursor: pointer; color: var(--ink)">{svg(X, 18, 2)}</button>
</div>
<sc-if value="{{{{ s.isEx }}}}" hint-placeholder-val="{{{{ false }}}}"><div class="scr" style="flex: 1; min-height: 0; padding: 14px 20px 18px; display: flex; flex-direction: column; gap: 12px; overflow-y: auto">
<sc-if value="{{{{ s.hasRose }}}}" hint-placeholder-val="{{{{ true }}}}"><div style="display: flex; align-items: center; gap: 16px">
<svg role="img" aria-label="Direcciones de las antenas" viewBox="0 0 120 120" width="112" height="112" style="flex: none"><circle cx="60" cy="60" r="50" fill="none" stroke="var(--line)" stroke-width="1.5"></circle><circle cx="60" cy="60" r="25" fill="none" stroke="var(--line)" stroke-width="1"></circle><path d="{{{{ s.rose }}}}" fill="{{{{ s.col }}}}" fill-opacity="0.22" stroke="{{{{ s.col }}}}" stroke-width="1.4" stroke-linejoin="round"></path><circle cx="60" cy="60" r="3" fill="{{{{ s.col }}}}"></circle><text x="60" y="7" text-anchor="middle" font-size="9" font-weight="700" fill="var(--mute)" font-family="Inter, sans-serif">N</text></svg>
<span style="font-size: 13px; line-height: 1.4; color: var(--mute)"><b style="display: block; font-size: 15px; font-weight: 600; color: var(--ink)">{{{{ s.roseTxt }}}}</b>Hacia dónde apunta cada antena, medido desde el norte.</span>
</div></sc-if>
<div class="tc" style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1px; border-radius: 14px; overflow: hidden; background: var(--line); border: 1px solid var(--line)">
<sc-for list="{{{{ s.kv }}}}" as="k" hint-placeholder-count="8"><div class="tc" style="display: flex; flex-direction: column; gap: 2px; padding: 9px 12px; background: var(--solid); {{{{ k.span }}}}"><span style="font-size: 12px; color: var(--mute)">{{{{ k.k }}}}</span><b style="font-size: 15px; font-weight: 600">{{{{ k.v }}}}</b></div></sc-for>
</div>
</div></sc-if>
<sc-if value="{{{{ s.isRec }}}}" hint-placeholder-val="{{{{ true }}}}"><div class="scr" style="flex: 1; min-height: 0; padding: 14px 20px 18px; display: flex; flex-direction: column; gap: 12px; overflow-y: auto">
<div style="display: flex; align-items: flex-end; gap: 12px"><b style="flex: none; white-space: nowrap; font-family: Outfit, sans-serif; font-size: 46px; line-height: 1; font-weight: 600; letter-spacing: -0.04em; color: var(--acc)">{{{{ s.pctTxt }}}}</b><span style="font-size: 13px; line-height: 1.3; color: var(--mute); padding-bottom: 4px">idoneidad del sitio<br>{{{{ s.topTxt }}}}</span></div>
<div class="tc" style="height: 6px; border-radius: 99px; background: var(--line)"><div style="height: 100%; border-radius: 99px; background: var(--acc); width: {{{{ s.barW }}}}"></div></div>
<div class="tc" style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1px; border-radius: 14px; overflow: hidden; background: var(--line); border: 1px solid var(--line)">
<sc-for list="{{{{ s.kv }}}}" as="k" hint-placeholder-count="6"><div class="tc" style="display: flex; flex-direction: column; gap: 2px; padding: 9px 12px; background: var(--solid)"><span style="font-size: 12px; color: var(--mute)">{{{{ k.k }}}}</span><b style="font-size: 16px; font-weight: 600">{{{{ k.v }}}}</b></div></sc-for>
</div>
<b style="font-size: 14px; font-weight: 600; margin-top: 2px">Lugares cercanos</b>
<div style="display: flex; flex-direction: column; gap: 2px">
<sc-for list="{{{{ s.poi }}}}" as="q" hint-placeholder-count="4"><div class="poi" style="display: grid; grid-template-columns: 32px minmax(0, 1fr) auto; gap: 10px; align-items: center; padding: 6px 8px; border-radius: 12px; font-size: 14px"><span class="tc" style="display: grid; place-items: center; width: 32px; height: 32px; border-radius: 10px; background: var(--line); color: var(--acc)"><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{{{{ q.ic }}}}"></path></svg></span><span style="min-width: 0; line-height: 1.25"><span style="display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{{{ q.n }}}}</span><span style="font-size: 12px; color: var(--mute)">{{{{ q.c }}}}</span></span><span style="font-size: 13px; color: var(--mute)">{{{{ q.d }}}}</span></div></sc-for>
</div>
</div></sc-if>
</div>
<div style="position: absolute; left: 50%; bottom: 20px; transform: translateX(-50%); height: 64px; display: flex; align-items: flex-end">
<div class="tc" style="display: flex; align-items: flex-end; gap: 8px; padding: 8px; border-radius: 20px; background: var(--dock); backdrop-filter: blur(20px); border: 1px solid rgba(255,255,255,0.12)">{dock}</div>
</div>
</div>
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px">
<div class="tc" style="grid-column: span 2; display: flex; flex-direction: column; gap: 12px; padding: 24px; border-radius: 24px; background: var(--solid); border: 1px solid var(--line)">
<b style="font-size: 15px; font-weight: 600; color: var(--mute)">Colores · modo claro</b>
<div style="display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px">{swl}</div>
<b style="font-size: 15px; font-weight: 600; color: var(--mute); margin-top: 6px">Colores · modo oscuro, sacados del azul de la Universidad</b>
<div style="display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px">{swd}</div>
<span style="font-size: 14px; line-height: 1.5; color: var(--mute)">Operadoras: <b style="color: var(--claro)">Claro</b> rojo, <b style="color: var(--tigo)">Tigo</b> verde y <b style="color: var(--cnt)">CNT</b> azul, un tono más claro en modo oscuro. Los sitios recomendados son un ícono de torre sobre un círculo de su color; las radiobases actuales, la misma torre en pequeño.</span>
</div>
<div class="tc" style="display: flex; flex-direction: column; gap: 10px; padding: 24px; border-radius: 24px; background: var(--solid); border: 1px solid var(--line)">
<b style="font-size: 15px; font-weight: 600; color: var(--mute)">Tipografía · Outfit + Inter</b>
<span style="font-family: Outfit, sans-serif; font-size: 44px; line-height: 1.02; font-weight: 600; letter-spacing: -0.04em">Ricaurte</span>
<span style="font-family: Outfit, sans-serif; font-size: 20px; font-weight: 600; letter-spacing: -0.02em">82,5 % · 22 510 personas · 2589 m</span>
<span style="font-size: 15px; line-height: 1.5; color: var(--mute)">Títulos en Outfit con interletrado −4 %; textos y cifras en Inter a 13–17 px, con números tabulares para que las columnas no bailen.</span>
<span style="font-size: 15px; line-height: 1.5; color: var(--mute)">La idoneidad se muestra en porcentaje y con una frase corta: «Entre el 1 % más alto de la zona».</span>
</div>
</div>
<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px">
<div class="tc" style="display: flex; flex-direction: column; gap: 4px; padding: 24px; border-radius: 24px; background: var(--solid); border: 1px solid var(--line)">
<b style="font-size: 15px; font-weight: 600; color: var(--mute); margin-bottom: 6px">Movimiento</b>
{motl}
</div>
<div class="tc" style="display: flex; flex-direction: column; gap: 18px; padding: 24px; border-radius: 24px; background: var(--solid); border: 1px solid var(--line)">
<b style="font-size: 15px; font-weight: 600; color: var(--mute)">Hover</b>
<div style="display: flex; gap: 14px">{tiles}</div>
<div style="display: flex; gap: 12px; flex-wrap: wrap; align-items: center">
<a href="#" class="btn" style="display: inline-flex; align-items: center; padding: 12px 20px; border-radius: 99px; background: var(--acc); color: var(--accInk); font-size: 15px; font-weight: 600; text-decoration: none">Ver sitios recomendados</a>
<a href="#" class="btn" style="display: inline-flex; align-items: center; padding: 12px 20px; border-radius: 99px; background: var(--line); color: var(--ink); font-size: 15px; font-weight: 600; text-decoration: none">Comparar operadoras</a>
</div>
<b style="font-size: 15px; font-weight: 600; color: var(--mute); margin-top: 4px">Íconos de lugares cercanos</b>
<div style="display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); gap: 8px">{icons}</div>
</div>
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{ROOT_H}}}}}'>
class Component extends DCLogic {{
constructor(p) {{
  super(p);
  this.state = {{ th: "light", v: "sat", mode: "hoy", opSel: "todas", cmp: "todo", more: false, selT: "rc", sel: 0, open: false, lim: true, vias: true, par: "", lays: {{}}, op: 80, todo: false, nitido: false, panel: true, herr: "mover" }};
  this.en3 = false; this.paso3 = false; this.giro = false;   // en3: la escena 3D está a la vista; paso3: entrando o saliendo de ella
  // Cámara y cortina: se pintan directo sobre los nodos, un cuadro a la vez, sin volver a renderizar la interfaz
  this.cam = {{ z: 1, px: 0, py: 0, az: 0, inc: 0, rel: 0 }}; this.fin = Object.assign({{}}, this.cam);   // az, inc y rel solo se usan en 3D
  this.ir = (o, ms) => {{ this.fin = Object.assign({{}}, this.fin, o); this.tw = ms ? {{ a: Object.assign({{}}, this.cam), ms: ms }} : null; this.pedir(); }};
  this.cut = {CX}; this.cutM = {CX};  // cutM: dónde quedó la cortina sobre el mapa
  this.aX = (X) => {{
    if (!this.en3 || !this.m3.b) return {CX} + (X - {CX}) * this.cam.z + this.cam.px;
    const p = this.cutP = this.cutP || {{ X: X, Y: {CY} - this.cam.py / this.cam.z }}, q = this.m3.proy(this.m3.b, p.X, this.m3.alto(p.X, p.Y) * this.cam.rel, p.Y);
    return q.d > 0 ? Math.max(40, Math.min({W_ - 40}, q.x)) : this.cut;
  }};
  this.deX = (x) => {{   // en 3D la cortina queda sujeta al punto del terreno que tiene a media altura
    if (!this.en3) return {CX} + (x - {CX} - this.cam.px) / this.cam.z;
    this.cutP = this.m3.suelo(this.cam, x, {CY}) || this.cutP; return this.cutP ? this.cutP.X : {CX};
  }};
  this.dedos = new Map(); this.pz = null;
  this.zoom = (z) => Math.min({ZMAX}, Math.max(this.en3 ? 0.8 : 1, z));
  this.tw = null; this.twC = null; this._r = 0; this._ta = 0; this._zp = 0; this.pts = []; this.usadas = {{}};
  this.d = null; this.c = null; this._w = null; this._t = null;
  this.quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
  this.onWheel = (e) => {{
    if (e.target && e.target.closest && e.target.closest(".card")) return;
    e.preventDefault(); if (this.paso3 || (this.orb && this.tw)) return;
    const F = this.fin, r = this._w.getBoundingClientRect(), k = {W_} / r.width;
    const x = (e.clientX - r.left) * k, y = (e.clientY - r.top) * k;
    const z2 = this.zoom(F.z * Math.exp(-e.deltaY * 0.0022));
    if (z2 === F.z) return;
    this.ir(this.acercar(z2, x, y));
  }};
  // Acercar dejando quieto el punto bajo el cursor (en 3D, el punto del terreno)
  this.acercar = (z2, x, y) => {{
    if (this.orb) return this.centro(this.orb.X, this.orb.Y, z2);   // girando alrededor de una antena, ella no se mueve del centro
    const F = this.fin, f = z2 / F.z;
    if (!this.en3) return {{ z: z2, px: x - {CX} - (x - {CX} - F.px) * f, py: y - {CY} - (y - {CY} - F.py) * f }};
    const X = {CX} - F.px / F.z, Y = {CY} - F.py / F.z, g = this.m3.suelo(F, x, y), lejos = g && Math.hypot(g.X - X, g.Y - Y) > 1.6 * {H_} / F.z;
    const G = g && !lejos ? g : {{ X: X, Y: Y }};
    return this.centro(G.X + (X - G.X) / f, G.Y + (Y - G.Y) / f, z2);
  }};
  this.centro = (X, Y, z) => {{   // el centro no se sale del satélite
    X = Math.max({EXT[0]}, Math.min({EXT[0] + EXT[2]}, X)); Y = Math.max({EXT[1]}, Math.min({EXT[1] + EXT[3]}, Y));
    return {{ z: z, px: ({CX} - X) * z, py: ({CY} - Y) * z }};
  }};
  // ---------- Girar alrededor de una antena: la cámara vuela hasta ella y se queda dando vueltas ----------
  this.rodear = (X, Y, i) => {{
    if (!this.en3 || this.paso3) return;
    const z = Math.max({ZORB}, Math.min(40, this.fin.z)), az = this.cam.az + 0.45, v = this.m3.despejada(X, Y, z, az);
    this.orb = {{ X: X, Y: Y, i: i, k: 0, inc: v }}; this.d = null; this.emitir();
    this.ir(Object.assign(this.centro(X, Y, z), {{ az: az, inc: v, rel: 1 }}), 2400); if (this.tw) this.tw.vuelo = true;
    this.pista("Toca el mapa para detener el giro", 6000);
  }};
  this.soltar = () => {{ if (!this.orb) return; this.orb = null; this.emitir(); this.tw = null; this.fin = Object.assign({{}}, this.cam); this.pista(""); this.pedir(); }};
  // Vuelo: el acercamiento es parejo y, entre antenas lejanas, la cámara sube un poco antes de bajar
  this.volar = (a, b, e) => {{
    const C = (o) => [{CX} - o.px / o.z, {CY} - o.py / o.z], A = C(a), B = C(b), l = Math.log(b.z / a.z), alza = Math.max(0, Math.log(Math.hypot(B[0] - A[0], B[1] - A[1]) * Math.min(a.z, b.z) / 600));
    const z = Math.exp(Math.log(a.z) + l * e - alza * Math.sin(Math.PI * e) ** 2), f = Math.abs(l) > 0.3 && !alza ? (1 - a.z / z) / (1 - a.z / b.z) : e;
    return {{ z: z, px: ({CX} - A[0] - (B[0] - A[0]) * f) * z, py: ({CY} - A[1] - (B[1] - A[1]) * f) * z }};
  }};
  // Antena que está bajo el cursor: mientras el mapa gira sus botones no están
  this.tocada = (x, y) => {{
    const s = this.m3.s; let k = -1, d = 1e9;
    this.pts.forEach((p, i) => {{ const e = this.m3.tor[i]; if (!p.t || !p.vis || !e || !e.al || e.a < 0.5 || e.d >= d || e.d < 1) return;
      if (Math.abs(x - e.x) < Math.max(13, e.al * 0.2) / s && y > e.y - 24 / s && y < e.y + e.al / s) {{ k = i; d = e.d; }} }});
    return k;
  }};
  // ---------- La antena elegida irradia: ondas que salen de ella y se ven donde su operadora llega con cobertura alta ----------
  this.emitir = () => {{
    const i = this.orb ? this.orb.i : this.pts.findIndex((p) => p.sel), p = i < 0 ? null : this.pts[i], k = p && p.vis ? p.x + "," + p.y + "," + p.cob : "";
    if (k === (this._oi || "") || !this.mapa) return; this._oi = k;
    if (k) {{ const o = this.onda = {{ X: p.x, Y: p.y, f: 0 }}; this.mapa.senal(o, p.cob).then(() => this.latir()); }} else if (this.onda) this.onda.fin = true;
    this.latir();
  }};
  this.latir = () => {{
    if (this._l || !this.onda) return;
    this._l = requestAnimationFrame((t) => {{
      this._l = 0; const o = this.onda; if (!o) return;
      o.f = this.quieto ? (o.fin ? 0 : 1) : Math.max(0, Math.min(1, o.f + (o.fin ? -1 : o.cob ? 1 : 0) * Math.min(50, t - (o.t || t)) / 400)); o.t = t;
      if (o.cob && !o.t0) o.t0 = t;
      // Una onda cada 2 s; en la pausa entre una y otra no se dibuja nada
      const fa = o.fase; o.fase = this.quieto ? 0.55 : Math.min(1.15, (t - (o.t0 || t)) % 2000 / 1700 * 1.15); const ya = o.fin && o.f <= 0; if (ya) this.onda = null;
      if (fa === o.fase && !ya && !this.quieto) {{ if (o.cob || o.fin) this.latir(); return; }}
      if (this.en3) {{ this.m3.onda = this.onda; if (!this._r) this.m3.pulso(t, ya); }}
      else if (!this._r || ya) this.mapa.ondear(this.onda);
      if (!ya && !this.quieto && (o.cob || o.fin)) this.latir();
    }});
  }};
  this.girar = (az, inc) => {{ this.pista(""); this.ir({{ az: az, inc: Math.max(0, Math.min(1.46, inc)) }}); }};
  this.pedir = () => {{
    if (this._r) return;
    if (!this._ta && this._w) this._w.classList.add("mov");
    clearTimeout(this._t);
    this._r = requestAnimationFrame(this.cuadro);
  }};
  this.cuadro = (t) => {{
    this._r = 0;
    const EJES = ["z", "px", "py", "az", "inc", "rel"], c = this.cam, F = this.fin, dt = this._ta ? Math.min(50, t - this._ta) : 16; this._ta = t;
    const sale = (k) => 1 - Math.pow(1 - k, 4);
    let sigue = false;
    if (this.tw) {{
      const w = this.tw; w.t0 = w.t0 || t;
      const k = this.quieto ? 1 : Math.min(1, (t - w.t0) / (w.ms || 700)), e = w.ms > 700 ? (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(2 - 2 * k, 3) / 2) : sale(k);
      for (const n of EJES) c[n] = w.a[n] + (F[n] - w.a[n]) * e;
      if (w.vuelo) Object.assign(c, this.volar(w.a, F, e));
      if (k < 1 || (this.orb && !this.quieto)) sigue = true; if (k >= 1) this.tw = null;
    }} else {{
      if (this.orb && !this.d && !this.quieto) {{ const o = this.orb; o.k = Math.min(1, o.k + dt / 1200); F.az += o.k * dt * 0.00016; sigue = true;
        // A ras del suelo; sube con suavidad antes de llegar a una loma. Si la persona cambia la inclinación, se respeta la suya
        if (F.inc !== o.inc) o.suya = true; else if (!o.suya) o.inc = F.inc += (this.m3.despejada(o.X, o.Y, F.z, F.az + 0.2) - F.inc) * (1 - Math.exp(-dt / 700)); }}   // una vuelta cada 40 s
      const a = this.quieto || (this.d && !this.en3) ? 1 : 1 - Math.exp(-dt / (!this.en3 ? 60 : this.d && !!this.d.g ? 35 : 90));   // en 3D la cámara tiene una inercia corta
      for (const n of EJES) c[n] += (F[n] - c[n]) * a;
      if (Math.abs(F.z - c.z) > 0.0005 * c.z || Math.abs(F.px - c.px) + Math.abs(F.py - c.py) > 0.1 || Math.abs(F.az - c.az) + Math.abs(F.inc - c.inc) > 0.0005) sigue = true;
      else Object.assign(c, F);
    }}
    if (this.twC) {{
      const w = this.twC; w.t0 = w.t0 || t;
      const k = this.quieto ? 1 : Math.min(1, (t - w.t0) / 700);
      this.cut = w.a + ((w.b === null ? this.aX(this.cutM) : w.b) - w.a) * sale(k);
      if (k < 1) sigue = true; else this.twC = null;
    }} else if (this.cort && !this.c) this.cut = this.aX(this.cutM);   // la cortina viaja con el mapa
    if (!sigue && this.paso3) {{ this.paso3 = false; if (this.state.v === "sat") this.salir3(); }}
    this.pintar(!sigue && !this.d);
    if (sigue) this.pedir();
    else {{ this._ta = 0; this._t = setTimeout(() => this._w && this._w.classList.remove("mov"), 180); }}
  }};
  // Mueve el mapa (transform), los marcadores (translate; solo cambian si cambia el zoom) y la cortina
  this.pintar = (todo) => {{
    const n = this.nodos; if (!n) return;
    if (this.en3) {{ this.pintar3(todo); return; }}
    const c = this.cam, cort = this.cort, zNuevo = todo || c.z !== this._zp;
    // Los que están ocultos o fuera de la ventana se ponen al día cuando el mapa se detiene
    const fuera = (X, Y) => X < -500 || X > 1812 || Y < -120 || Y > 900;
    n.stage.forEach((e) => {{ e.style.transform = "translate(" + c.px.toFixed(2) + "px, " + c.py.toFixed(2) + "px) scale(" + c.z.toFixed(4) + ")"; }});
    if (this.mapa) {{ this.mapa.mover(c, todo); if (this.onda) this.mapa.ondear(this.onda); }}
    const F = this.fin; n.centrar.classList.toggle("ver", this.state.v === "sat" && (Math.abs(F.z - 1) > 0.01 || Math.abs(F.px) + Math.abs(F.py) > 4));
    n.puntos.style.transform = "translate(" + c.px.toFixed(2) + "px, " + c.py.toFixed(2) + "px)";
    for (let i = 0; i < n.mk.length; i++) {{
      const p = this.pts[i], X = {CX} + (p.x - {CX}) * c.z;
      if (zNuevo && (todo || p.vis)) {{
        const Y = {CY} + (p.y - {CY}) * c.z, f = fuera(X + c.px, Y + c.py);
        if (todo || !f || !p.f) n.mk[i].style.translate = X.toFixed(2) + "px " + Y.toFixed(2) + "px";
        p.f = f;
      }}
      if (p.rc) {{ const t = cort && X + c.px < this.cut; if (t !== n.mk[i]._t) {{ n.mk[i]._t = t; n.mk[i].classList.toggle("tapa", t); }} }}
    }}
    this._zp = c.z;
    if (n.cortina) n.cortina.style.transform = "translateX(" + Math.max(-3000, Math.min(4300, this.cut)).toFixed(2) + "px)";
    // Recorte de las capas: una caja que se corre y su imagen que se corre al revés (no repinta nada).
    // La de hoy llega hasta la cortina y la propuesta (que ya trae lo de hoy combinado) empieza ahí: nunca se suman
    const act = this.cort || this.twC, d = act ? Math.max(0, Math.min({EXT[2]}, (this.cut - {CX} - c.px) / c.z + {CX} - ({EXT[0]}))) : 0;
    const h = act ? d - {EXT[2]} : 0;
    if (d !== this._d || h !== this._h || todo) {{
      this._d = d; this._h = h;
      n.cov.forEach((r) => {{ r.style.transform = "translateX(" + h.toFixed(2) + "px)"; r.firstElementChild.style.transform = "translateX(" + (-h).toFixed(2) + "px)"; }});
      n.prop.forEach((r) => {{ r.style.transform = "translateX(" + d.toFixed(2) + "px)"; r.firstElementChild.style.transform = "translateX(" + (-d).toFixed(2) + "px)"; }});
    }}
  }};
  // ---------- Mapa 3D (static/visor/mapa3d.js): la misma cámara, con giro, inclinación y relieve ----------
  this.INI3 = {json.dumps(CAM3)};
  this.pista = (txt, ms) => {{ const p = this._w && this._w.querySelector(".pista"); if (!p) return; clearTimeout(this._p); if (txt) p.textContent = txt; p.classList.toggle("ver", !!txt); if (ms) this._p = setTimeout(() => this.pista(""), ms); }};
  this.traer3 = () => this._m3 = this._m3 || import("/_blob/mapa3d").then((m) => m.Mapa3D.crear(this._w.querySelector(".escena"), {{ mapa: this.mapa, limite: LIMITE, cerca: "/_blob/relieve-cerca", lejos: "/_blob/relieve-lejos", hiloUrl: "/_blob/hilo-3d", foto: "{SAT_WIDE}",
    ext: {json.dumps(EXT)}, quieto: this.quieto, alCambiar: () => {{ if (!this._r) this.pintar(!this.d); }}, alPerder: () => this.caer3() }})).then((m) => this.m3 = m);
  this.caer3 = () => {{   // sin WebGL 2 o sin red: se queda en 2D
    if (this.m3) this.m3.fin(); this.m3 = this._m3 = null; this.orb = null; this.en3 = this.paso3 = false; this.cam = {{ z: Math.max(1, this.cam.z), px: this.cam.px, py: this.cam.py, az: 0, inc: 0, rel: 0 }}; this.fin = Object.assign({{}}, this.cam); this.tw = null;
    this._w.classList.remove("v3"); this.vista("sat"); this.pista("No se pudo abrir el mapa 3D en este navegador.", 5000);
  }};
  // El 3D abre sin límites ni vías (se pueden activar ahí); al volver al 2D quedan como estaban
  this.vista = (v) => {{
    const S = this.state; if (v === S.v) return;
    if (v === "3d") {{ this.cap2 = {{ lim: S.lim, vias: S.vias }}; this.setState({{ v: v, lim: false, vias: false }}); }} else this.setState(Object.assign({{ v: v }}, this.cap2));
  }};
  // Si hay una antena elegida, entrar a 3D es ir hacia ella y quedarse girando a su alrededor
  this.orbitar = () => {{
    const i = this.pts.findIndex((p) => p.sel && p.vis), p = this.pts[i]; if (!p) return false;
    this.setState(matchMedia("(max-width: 760px)").matches ? {{ herr: "girar", open: false, panel: false }} : {{ herr: "girar" }}); this.paso3 = false; this.rodear(p.x, p.y, i); return true;
  }};
  this.entrar3 = async () => {{
    if (this.en3) {{ if (this.orbitar()) return; this.paso3 = true; this.ir(this.INI3 && {{ az: this.INI3.az, inc: this.INI3.inc, rel: 1 }}, 1200); return; }}
    try {{
      if (!this.m3) {{ this.pista("Preparando el relieve"); await this.traer3(); }}
      if (this.state.v !== "3d" || this.en3) return;
      // Primero se arma el mismo encuadre del 2D, plano; cuando está completo se cambia uno por otro y se inclina
      const m = this.m3; m.visible = true; m.deUna = true; this.cutP = null; this.fin = Object.assign({{}}, this.cam); this.tw = null;
      for (const t0 = performance.now(); performance.now() - t0 < 1500;) {{ this.pintar3(true); if (m.completo()) break; await new Promise((s) => setTimeout(s, 40)); }}
      m.deUna = false; if (this.state.v !== "3d") {{ m.visible = false; return; }}
      this.en3 = this.paso3 = true; this._w.classList.add("v3"); if (this.mapa) this.mapa.opciones({{ sat: false }});
      this.paso3 = false; if (this.orbitar()) return; this.paso3 = true;
      const c = this.cam, lejos = c.z < 1.05 && Math.abs(c.px) + Math.abs(c.py) < 4;
      this.ir(lejos ? this.INI3 : {{ az: this.INI3.az, inc: this.INI3.inc, rel: 1 }}, 1500);
      this.pista("Con Girar, toca una antena para dar vueltas a su alrededor", 7000);
    }} catch (e) {{ console.error(e); this.caer3(); }}
  }};
  this.volver2 = () => {{
    this.pista(""); this.orb = null; if (!this.en3) return;
    const v = Math.PI * 2; this.cam.az -= Math.round(this.cam.az / v) * v; this.fin.az = 0; this.paso3 = true;
    const F = this.fin, z = Math.max(1, F.z), r = z / F.z, ini = Math.abs(F.z - this.INI3.z) < 0.02 && Math.abs(F.px - this.INI3.px) + Math.abs(F.py - this.INI3.py) < 6;
    this.ir(Object.assign(ini ? {{ z: 1, px: 0, py: 0 }} : {{ z: z, px: F.px * r, py: F.py * r }}, {{ az: 0, inc: 0, rel: 0 }}), 1100);
  }};
  this.salir3 = () => {{
    if (this.cutP) this.cutM = this.cutP.X; this.en3 = false; this.cutP = null; this.m3.visible = false; this._w.classList.remove("v3"); if (this.nodos) this.nodos.mk.forEach((el) => {{ el.style.zIndex = ""; }});
    this.mapa.opciones({{ sat: true }}); this._zp = 0;
  }};
  this.pintar3 = (todo) => {{
    const m = this.m3, n = this.nodos, c = this.cam; if (!m || !n || !m.camara(c)) return;
    if (this.cort && !this.c && !this.twC) this.cut = this.aX(this.cutM);
    const act = !!(this.cort || this.twC); m.opciones({{ lim: this.state.lim, vias: this.state.vias }}); m.capas(this.caps3 || [], act); m.enfocar();
    const quieta = todo && !this.tw && !this.orb;
    m.paseo = this.orb; m.onda = this.onda; m.dibujar(this.pts, this.cut, quieta);
    if (!this.en3) return;                          // aún se ve el 2D
    const F = this.fin, I = this.INI3;
    n.centrar.classList.toggle("ver", !this.paso3 && (Math.abs(F.z - I.z) > 0.02 || Math.abs(F.px - I.px) + Math.abs(F.py - I.py) > 6 || Math.abs(F.az - I.az) + Math.abs(F.inc - I.inc) > 0.03));
    n.puntos.style.transform = "none";
    for (let i = 0; i < n.mk.length; i++) {{
      const p = this.pts[i], e = m.tor[i], el = n.mk[i], t = e.tapa || (p.rc && act && e.x < this.cut) || e.d < 1; if (!p.vis && !todo) continue;
      if (p.t && !quieta && !p.sel) continue;       // la torre y su insignia van en WebGL; el botón que se toca se acomoda al detenerse
      const f = e.x < -300 || e.x > 1612 || e.y < -120 || e.y > 1000; if (f && el._f && !todo) continue; el._f = f;
      el.style.translate = e.x.toFixed(2) + "px " + (e.y - (p.t ? (p.rc ? 9 : 6) * m.inv * c.rel : 0)).toFixed(2) + "px";
      if (t !== el._t) {{ el._t = t; el.classList.toggle("tapa", t); }}
      if (quieta) el.style.zIndex = p.t ? Math.max(1, Math.round(4000 - e.d)) : 5000;   // la antena más cercana queda encima
    }}
    if (n.cortina) n.cortina.style.transform = "translateX(" + Math.max(-3000, Math.min(4300, this.cut)).toFixed(2) + "px)";
  }};
  // Dos dedos: acercar y mover a la vez, alrededor del punto medio
  this.pellizco = (r) => {{
    const [a, b] = [...this.dedos.values()], k = {W_} / r.width, F = this.fin;
    const n = {{ x: ((a[0] + b[0]) / 2 - r.left) * k - {CX}, y: ((a[1] + b[1]) / 2 - r.top) * k - {CY}, l: Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])) }}, p = this.pz;
    n.a = Math.atan2(b[1] - a[1], b[0] - a[0]); this.pz = n; if (this.orb && this.tw) return; this.tw = null; if (!p || this.paso3) return;
    const z = this.zoom(F.z * n.l / p.l), f = z / F.z;
    if (this.en3) {{   // separar acerca, torcer gira y subir o bajar los dos dedos inclina
      let g = n.a - p.a; if (g > Math.PI) g -= 2 * Math.PI; else if (g < -Math.PI) g += 2 * Math.PI;
      this.ir(this.acercar(z, n.x + {CX}, n.y + {CY})); this.girar(this.fin.az + g, this.fin.inc - (n.y - p.y) * 0.004); return;
    }}
    this.ir({{ z: z, px: n.x - (p.x - F.px) * f, py: n.y - (p.y - F.py) * f }});
  }};
  this.winRef = (el) => {{
    if (el === this._w) return;
    if (this._w) this._w.removeEventListener("wheel", this.onWheel);
    this._w = el;
    if (el) el.addEventListener("wheel", this.onWheel, {{ passive: false }});
  }};
}}
componentWillUnmount() {{ if (this._w) this._w.removeEventListener("wheel", this.onWheel); clearTimeout(this._t); cancelAnimationFrame(this._r); cancelAnimationFrame(this._l); if (this.m3) this.m3.fin(); if (this.mapa) this.mapa.fin(); }}
componentDidMount() {{
  // Mapa que se redibuja al acercar (static/visor/mapa.js); en el lienzo de diseño no está y queda la foto
  if (typeof Mapa === "function") {{
    this.mapa = new Mapa(this._w, {{ marco: {json.dumps(sat["bounds"])}, caja: {json.dumps(BOX["sat"])}, foto: {json.dumps(EXT)}, cx: {CX}, cy: {CY}, iconos: {json.dumps(ICONOS)}, vias: "/_blob/vias", parroquias: "/_blob/parroquias", bordes: "{B['bordes']}" }});
    this.mapa.evitar = () => this.pts.filter((p) => p.vis);
  }}
  this._w.addEventListener("contextmenu", (e) => {{ if (this.en3) e.preventDefault(); }});
  this.componentDidUpdate();
  // Las capas que no se ven al abrir se bajan cuando el mapa ya está en pantalla
  const luego = () => setTimeout(() => document.getElementById("carga") ? luego() : (this.setState({{ todo: true }}), antes3()), 200);
  // Con el mapa quieto se dejan bajados los archivos del 3D, para que abra enseguida
  const antes3 = () => {{ const n = navigator.connection; if ((n && n.saveData) || !matchMedia("(hover: hover)").matches) return;
    setTimeout(() => (window.requestIdleCallback || setTimeout)(() => {{ import("/_blob/mapa3d").catch(() => {{}}); ["/_blob/relieve-cerca", "/_blob/relieve-lejos"].forEach((u) => fetch(u, {{ priority: "low" }}).catch(() => {{}})); }}), 2500); }};
  if (document.readyState === "complete") luego(); else window.addEventListener("load", luego, {{ once: true }});
}}
componentDidUpdate() {{
  const w = this._w; if (!w) return;
  this.nodos = {{ stage: w.querySelectorAll(".stage"), centrar: w.querySelector(".centrar"), puntos: w.querySelector(".puntos"), mk: w.querySelectorAll(".puntos .pt"),
    cortina: w.querySelector(".cortina"), cov: w.querySelectorAll('.rec[data-k="cov"]'), prop: w.querySelectorAll('.rec[data-k="prop"]') }};
  const S = this.state, cort = S.mode === "prop" && S.cmp === "cortina", antes = this._antes || {{ v: S.v, cort: cort, mode: S.mode, cmp: S.cmp }};
  // La cortina entra por la izquierda si ya se veía la propuesta y por la derecha si se veía lo de hoy; al salir hace lo contrario
  if (cort && !antes.cort) {{
    const x = this.aX(this.cutM); if (x < 60 || x > {W_ - 60}) this.cutM = this.deX({CX});
    this.twC = {{ a: antes.mode === "prop" ? -400 : 1712, b: null }}; this.cut = this.twC.a; this.pedir();
  }}
  if (!cort && antes.cort) {{ this.twC = {{ a: this.cut, b: S.mode === "prop" ? -400 : 1712 }}; this.pedir(); }}
  this.cort = cort;
  w.classList.toggle("hgirar", S.v === "3d" && S.herr === "girar"); if (S.herr !== "girar") this.soltar();
  if (antes.v !== S.v) {{ if (S.v === "3d") this.entrar3(); else this.volver2(); }}
  this._antes = {{ v: S.v, cort: cort, mode: S.mode, cmp: S.cmp }};
  if (this.mapa) {{ this.mapa.enfocar(S.par); this.mapa.opciones({{ sat: !this.en3, lim: S.lim, vias: S.vias }}); if (S.todo && S.vias) this.mapa.cargarVias(); }}
  this.emitir(); this.pintar(true);
}}
renderVals() {{
const S = this.state, dark = S.th === "dark";
const TL = {json.dumps(TL)};
const TD = {json.dumps(TD)};
const T = dark ? TD : TL;
const VARS = {json.dumps(VARS)};
const vars = VARS.map((k) => "--" + k + ": " + T[k]).join("; ");
const M = {json.dumps(M, separators=(",", ":"))};
const REC = {json.dumps(REC, ensure_ascii=False, separators=(",", ":"))};
const EXD = {json.dumps(EXD, ensure_ascii=False, separators=(",", ":"))};
const LAYERS = {json.dumps(LAYERS, ensure_ascii=False, separators=(",", ":"))};
const OVL = {json.dumps(OVL, separators=(",", ":"))};
const CIF = {json.dumps(CIF, ensure_ascii=False, separators=(",", ":"))};
const LABELS = {json.dumps(LABELS, ensure_ascii=False, separators=(",", ":"))};
const BOX = {json.dumps(BOX)};
const OPN = {json.dumps(OPN)};
const v = S.v, b = BOX.sat, k = 4;
const proj = (x, y) => ({{ x: b[0] + x / 100 * b[2], y: b[1] + y / 100 * b[3] }});
const pts = [];
const MODE = S.mode, OP = S.opSel, isCmp = MODE === "prop", cort = isCmp && S.cmp === "cortina", solo = isCmp && S.cmp === "ganancia";   // solo: las estaciones nuevas, sin la cobertura ni las antenas de hoy
const NIV = {json.dumps(NIVELES)};
const opCol = OP === "todas" ? "#53AAFF" : T[OP], bigCol = OP === "todas" ? T.acc : T[OP];
const dec = (x) => (Math.round(x * 10) / 10).toFixed(1).replace(".", ",");
const marks = M.map((m) => {{
  const rc = m[6] === 1, col = T[m[7]], q = proj(m[k], m[k + 1]);
  const vis = (OP === "todas" || m[7] === OP) && (rc ? MODE !== "hoy" : !solo);
  const selNow = S.open && S.selT === (rc ? "rc" : "ex") && m[9] === S.sel;
  const size = rc ? 30 : 20;
  // Con una parroquia elegida, las antenas de las demás se atenúan
  const lejos = S.par && !selNow && (rc ? REC[m[9]].title : EXD[m[9]].sub.replace("Parroquia ", "")) !== S.par;
  const ix = LABELS.length + pts.length, pick = () => {{
    const g = S.v === "3d" && S.herr === "girar" && this.en3, cel = g && matchMedia("(max-width: 760px)").matches;   // en el celular la ficha taparía la antena
    this.setState(cel ? {{ selT: rc ? "rc" : "ex", sel: m[9], open: false, panel: false }} : {{ selT: rc ? "rc" : "ex", sel: m[9], open: true }}); if (g) this.rodear(q.x, q.y, ix);
  }};
  pts.push({{ pick: pick, cob: OVL.find((o) => o.k === (rc ? "gan" : "cov") && o.o === m[7]).url, x: q.x, y: q.y, rc: rc, vis: vis, an: rc ? 34 : 24, t: true, col: col, lejos: !!lejos, sel: selNow, aro: T.exRing }});   // t: en 3D lleva torre
  const base = "--k: " + (selNow ? (rc ? 1.27 : 1.4) : 1) + "; opacity: " + (vis ? (lejos ? 0.2 : 1) : 0) + "; visibility: " + (vis ? "visible" : "hidden") + "; pointer-events: " + (vis ? "auto" : "none") + "; width: " + size + "px; height: " + size + "px; ";
  const style = base + (rc ? "--ins: " + col + "; --aro: 0 0 0 " + (selNow ? 2.4 : 2) + "px " + (selNow ? T.ink : T.exRing) + ", 0 6px 16px rgba(0,0,0,0.3)"
                           : "--ins: " + T.exRing + "; color: " + col + "; --aro: 0 0 0 " + (selNow ? 1.8 : 1.5) + "px " + (selNow ? T.ink : col));
  const label = rc ? OPN[m[7]] + ", sitio recomendado " + m[8] : OPN[m[7]] + ", radiobase actual " + EXD[m[9]].title;
  return {{ rc: rc, ex: !rc, cls: selNow ? "sel" : "", ant: "ant-" + (rc ? "rc-" : "ex-") + m[7] + (S.th === "dark" ? "-d" : "-l"), style: style, label: label, pick: pick }};
}});
const labVis = S.lim;
const lpts = [];
const labels = LABELS.map((l) => {{ const q = proj(l.x, l.y), on = S.par === l.n; lpts.push({{ x: q.x, y: q.y, rc: false, vis: labVis, an: 24 + l.n.length * 7 }});
  return {{ n: l.n, cls: on ? "on" : "", on: on ? "true" : "false", aria: "Ver las cifras de la parroquia " + l.n, go: () => this.setState({{ par: on ? "" : l.n }}),
    style: "opacity: " + (labVis ? (S.par && !on ? 0.4 : 1) : 0) + "; visibility: " + (labVis ? "visible" : "hidden") + "; pointer-events: " + (labVis ? "auto" : "none") + "; "
      + (on ? "background: #FFFFFF; color: #0A1B33; box-shadow: 0 0 0 2px " + bigCol + ", 0 6px 16px rgba(0,0,0,0.35)" : "background: rgba(5,14,28,0.70); color: #FFFFFF") }}; }});
this.pts = lpts.concat(pts);
const segOn = "background: " + T.seg + "; color: " + T.ink + "; box-shadow: 0 1px 4px rgba(0,0,0,0.12)", segOff = "background: transparent; color: " + T.mute;
const views = [["sat", "Mapa 2D"], ["3d", "Relieve 3D"]].map((x) => ({{ n: x[1], style: S.v === x[0] ? segOn : segOff, go: () => this.setState({{ v: x[0] }}) }}));
const MD = {{ hoy: ["Hoy", "Cobertura 4G de hoy", "La cobertura que reportan las operadoras y sus radiobases actuales."],
  modelo: ["Modelo", "Dónde sugiere el modelo", "Idoneidad de cada celda de 100 m y los sitios recomendados encima."],
  prop: ["Propuesta", "Cobertura con la propuesta", "Lo que habría con las radiobases de hoy más los sitios recomendados."] }};
const ORD = ["hoy", "modelo", "prop"];
const modes = ORD.map((x, i) => ({{ i: i + 1, n: MD[x][0], on: MODE === x ? "true" : "false", style: MODE === x ? segOn : segOff,
  num: MODE === x ? "background: " + T.acc + "; color: " + T.accInk : "background: " + T.line + "; color: " + T.mute, go: () => this.setState({{ mode: x }}) }}));
const md = {{ step: "Paso " + (ORD.indexOf(MODE) + 1) + " de 3", title: MD[MODE][1], desc: cort ? "A la izquierda, lo de hoy; a la derecha, lo de hoy más los sitios recomendados. Arrastra la cortina." : isCmp && S.cmp === "ganancia" ? "Toda la cobertura de los sitios recomendados por sí solos, sin contar la que ya existe hoy." : MD[MODE][2] }};
const opsSel = ["todas", "claro", "tigo", "cnt"].map((o) => ({{ n: o === "todas" ? "Todas" : OPN[o], on: OP === o ? "true" : "false",
  style: OP === o ? "background: " + T.solid + "; color: " + (o === "todas" ? T.ink : T[o]) + "; box-shadow: 0 1px 4px rgba(0,0,0,0.12)" : "background: transparent; color: " + T.mute,
  go: () => this.setState({{ opSel: o }}) }}));
const PP = S.par ? CIF.ops[OP].parr.find((p) => p.n === S.par) : null;
const C = PP ? {{ antes: PP.a, despues: PP.d, n: PP.ns, km_nuevos: PP.km_nuevos, solo: PP.solo, km_solo: PP.km_solo }} : CIF.ops[OP];
const nEx = PP ? PP.nex : M.filter((m) => m[6] === 0 && (OP === "todas" || m[7] === OP)).length;
const zTxt = PP ? "de la parroquia" : "de la zona", zKm = PP ? PP.km : CIF.zona_km2;
const BIG = {{
  hoy: {{ v: dec(C.antes) + " %", lab: (PP ? "de la parroquia" : "de la zona de estudio") + " tiene 4G útil (cobertura media o alta).", ej: false,
         stats: [{{ v: String(nEx), k: "radiobases actuales" }}, {{ v: dec(zKm) + " km²", k: PP ? "área en la zona de estudio" : "zona de estudio" }}] }},
  modelo: {{ v: String(C.n), lab: "sitios recomendados" + (PP ? " en " + S.par + (OP === "todas" ? "." : " para " + OPN[OP] + ".") : "") + (PP ? "" : OP === "todas" ? ": {NREC['claro']} de Claro, {NREC['tigo']} de Tigo y {NREC['cnt']} de CNT." : " para " + OPN[OP] + "."), ej: false,
         stats: [{{ v: String(nEx), k: "radiobases actuales" }}, {{ v: "100 m", k: "tamaño de celda" }}] }},
  prop: {{ v: dec(C.antes) + " → " + dec(C.despues) + " %", lab: zTxt + " con 4G útil: " + dec(C.despues - C.antes) + " puntos más que hoy.", ej: true,
         stats: [{{ v: "+" + C.n, k: "sitios nuevos" }}, {{ v: "+" + dec(C.km_nuevos) + " km²", k: "con 4G útil" }}] }} }};
if (solo) BIG.prop = {{ v: dec(C.solo) + " %", lab: zTxt + " tendría 4G útil solo con los sitios nuevos.", ej: true,
  stats: [{{ v: String(C.n), k: "sitios nuevos" }}, {{ v: dec(C.km_solo) + " km²", k: "con 4G útil" }}] }};
const big = Object.assign({{ col: bigCol }}, BIG[MODE]);
const cmpSel = [["todo", "Completa"], ["cortina", "Comparar"], ["ganancia", "Lo ganado"]].map((x) => ({{ n: x[1], on: S.cmp === x[0] ? "true" : "false",
  style: S.cmp === x[0] ? "background: " + T.solid + "; color: " + T.ink + "; box-shadow: 0 1px 4px rgba(0,0,0,0.12)" : "background: transparent; color: " + T.mute,
  go: () => this.setState({{ cmp: x[0] }}) }}));
let pr = CIF.ops[OP].parr.slice();
if (MODE === "hoy" || MODE === "modelo") pr.sort((a, b2) => a.a - b2.a);
const parr = pr.map((p) => {{
  const a = p.a, g = isCmp ? Math.max(0, p.d - p.a) : 0;
  return {{ n: p.n, v: isCmp ? "+" + dec(p.d - p.a) + " pts" : dec(a) + " %",
    b1: "display: block; height: 100%; width: " + a.toFixed(1) + "%; background: " + opCol, b2: "display: block; height: 100%; width: " + g.toFixed(1) + "%; background: " + opCol + "; opacity: 0.45" }};
}});
const parrTitle = isCmp ? "Ganancia por parroquia" : "Por parroquia, hoy";
const vis = (o) => o ? "visible" : "hidden", src1 = (url, on) => {{ if (on || S.todo) this.usadas[url] = 1; return this.usadas[url] ? url : null; }};
const covers = OVL.map((o) => {{
  let on = false;
  if (o.o === OP) on = o.k === "cov" ? (MODE === "hoy" || cort) : o.k === "prop" ? (isCmp && S.cmp !== "ganancia") : (isCmp && S.cmp === "ganancia");
  return {{ k: o.k, url: src1(o.url, on), op: on ? S.op / 100 : 0, vis: vis(on) }};
}});
const row = (on, color) => ({{ on: on ? "true" : "false", tick: on ? 1 : 0, box: on ? "background: " + color + "; border: 1.5px solid " + color : "background: transparent; border: 1.5px solid " + T.mute }});
let last = "";
const layerList = LAYERS.map((L, i) => {{ const head = L.g !== last; last = L.g;
  return Object.assign({{ head: head, g: L.g, n: L.n, go: () => this.setState({{ lays: Object.assign({{}}, S.lays, {{ [i]: !S.lays[i] }}) }}) }}, row(!!S.lays[i], T.acc)); }});
const rasters = LAYERS.map((L, i) => {{ const on = (S.lays[i] || (MODE === "modelo" && i === 0)); return {{ url: src1(L.url, on), op: on ? S.op / 100 : 0, vis: vis(on) }}; }});
// Las mismas capas, con la misma opacidad, para el mapa 3D
this.caps3 = covers.map((o) => ({{ url: o.url, op: o.op, k: o.k, caja: {json.dumps(EXT)} }})).concat(rasters.map((o) => ({{ url: o.url, op: o.op, k: "ras", caja: BOX.sat }})));
const legends = LAYERS.filter((L, i) => S.lays[i]);
const nMore = LAYERS.filter((L, i) => S.lays[i]).length;
const src = S.selT === "ex" ? EXD[S.sel] : REC[S.sel];
const s = Object.assign({{}}, src); s.col = T[s.op];
const panelOn = S.panel;
const hid = "opacity: 0; transform: translateX(24px) scale(0.98); visibility: hidden; pointer-events: none";
const hidL = "opacity: 0; transform: translateX(-24px) scale(0.98); visibility: hidden; pointer-events: none";
const shown = "opacity: 1; transform: none; visibility: visible";
return {{
  winRef: this.winRef,
  vars: vars, isDark: dark ? "true" : "false", lightOp: dark ? 0 : 1, darkOp: dark ? 1 : 0,
  themeName: dark ? "Modo oscuro" : "Modo claro", otherTheme: dark ? "modo claro" : "modo oscuro", otherThemeCap: dark ? "Modo claro" : "Modo oscuro",
  themeIcon: dark ? "{SUN}" : "{MOON}", themeIconNow: dark ? "{MOON}" : "{SUN}", knobTf: dark ? "translateX(36px)" : "none",
  toggleTheme: () => this.setState({{ th: dark ? "light" : "dark" }}),
  d2img: dark ? "{B['d2_d']}" : "{B['d2_l']}",
  satHi: S.todo ? "{SAT_WIDE}" : null, satHiOp: S.nitido ? 1 : 0, satListo: () => {{ if (!this.state.nitido) this.setState({{ nitido: true }}); }}, satVis: "visible", satOp: 1, satTf: "none",
  fuentes: "Imágenes: Esri · Vías y lugares: OpenStreetMap" + (v === "3d" ? " · Relieve ×{str(EXAG).replace(".", ",")}: Copernicus" : ""),
  go2d: () => this.vista("sat"), go3d: () => this.vista("3d"), dk2: S.v === "sat" ? "dk-on" : "", dk3: S.v === "3d" ? "dk-on" : "", pr2: S.v === "sat" ? "true" : "false", pr3: S.v === "3d" ? "true" : "false",
  estLeg: S.v === "3d" && MODE !== "hoy" && !solo,
  legOp: 1, legVis: "visible", legTf: "none",
  parOn: !!PP, parName: S.par, parHint: !PP && labVis, parClear: () => this.setState({{ par: "" }}),
  marks: marks, labels: labels, views: views, modes: modes, md: md, opsSel: opsSel, big: big, cmpSel: cmpSel, cmpOn: isCmp,
  covLeg: MODE === "hoy" || isCmp, modLeg: MODE === "modelo", mod: LAYERS[0], legCol: opCol, nivB: NIV[OP][0], nivM: NIV[OP][1], nivA: NIV[OP][2],
  parr: parr, parrTitle: parrTitle,
  cutOn: cort,
  cdown: (e) => {{ e.currentTarget.setPointerCapture(e.pointerId); const r = this._w.getBoundingClientRect(); this.c = {{ x: e.clientX, cut: this.cut, k: {W_} / r.width }}; }},
  cmove: (e) => {{ const c = this.c; if (!c) return; this.twC = null; this.cut = Math.max(40, Math.min({W_ - 40}, c.cut + (e.clientX - c.x) * c.k)); this.cutM = this.deX(this.cut); this.pedir(); }},
  cup: () => {{ this.c = null; }},
  ckey: (e) => {{ const d = e.key === "ArrowLeft" ? -30 : e.key === "ArrowRight" ? 30 : 0; if (!d) return; e.preventDefault(); this.twC = null; this.cut = Math.max(40, Math.min({W_ - 40}, this.cut + d)); this.cutM = this.deX(this.cut); this.pedir(); }},
  moreOn: S.more, moreTxt: S.more ? "Ocultar" : nMore ? nMore + " encendida" + (nMore > 1 ? "s" : "") : "12 capas", toggleMore: () => this.setState({{ more: !S.more }}),
  layerList: layerList, rasters: rasters, covers: covers, legends: legends,
  opVal: S.op, opTxt: S.op + " %",
  setOp: (e) => this.setState({{ op: Number(e.target.value) }}), limOn: S.lim, toggleLim: () => this.setState({{ lim: !S.lim }}), viasOn: S.vias, toggleVias: () => this.setState({{ vias: !S.vias }}),
  panelCls: panelOn ? "" : "off", panelStyle: panelOn ? shown : hidL,
  cardCls: S.open ? "" : "off", cardStyle: S.open ? shown : hid, s: s, close: () => this.setState({{ open: false }}),
  center: () => {{ if (this.paso3) return; this.orb = null; const v = Math.PI * 2; if (this.en3) this.cam.az -= Math.round((this.cam.az - this.INI3.az) / v) * v; this.ir(this.en3 ? this.INI3 : {{ z: 1, px: 0, py: 0 }}, this.en3 ? 900 : 700); }},
  hgir: () => {{ this.setState({{ herr: "girar" }}); if (!this.orb) this.pista("Arrastra para girar o toca una antena para rodearla", 6000); }}, hmov: () => {{ this.setState({{ herr: "mover" }}); this.pista("Arrastra para desplazarte por el mapa", 4000); }},
  hg: S.herr === "girar" ? "dk-on" : "", hm: S.herr !== "girar" ? "dk-on" : "", hgp: S.herr === "girar" ? "true" : "false", hmp: S.herr !== "girar" ? "true" : "false",
  herrCls: v === "3d" ? "ver" : "", herrTab: v === "3d" ? "0" : "-1",
  // Con las flechas del teclado, sobre Girar o Mover, el mapa gira y se inclina
  hkey: (e) => {{ const d = {{ ArrowLeft: [0.2, 0], ArrowRight: [-0.2, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }}[e.key]; if (!d || !this.en3 || this.paso3) return; e.preventDefault(); this.girar(this.fin.az + d[0], this.fin.inc + d[1]); }},
  layers: () => this.setState({{ panel: !S.panel }}),
  pdown: (e) => {{ const r = e.currentTarget.getBoundingClientRect(), c = this.cam; try {{ e.currentTarget.setPointerCapture(e.pointerId); }} catch (_) {{}}
    this.dedos.set(e.pointerId, [e.clientX, e.clientY]);
    if (this.dedos.size === 2) {{ this.d = null; this.pz = null; this.pellizco(r); return; }}
    if (this.paso3 || (this.orb && this.tw)) return;
    const otro = e.button === 2 || e.ctrlKey || e.shiftKey, g = this.en3 && (S.herr === "girar") !== otro;   // el clic derecho hace lo contrario de la herramienta elegida
    this.tw = null; this.fin = Object.assign({{}}, c); this.d = {{ g: g, az: c.az, inc: c.inc, x: e.clientX, y: e.clientY, px: c.px, py: c.py, k: {W_} / r.width, h: [] }}; this._w.classList.add("arr"); }},
  pmove: (e) => {{ if (this.dedos.has(e.pointerId)) this.dedos.set(e.pointerId, [e.clientX, e.clientY]);
    if (this.dedos.size === 2) {{ this.pellizco(e.currentTarget.getBoundingClientRect()); return; }}
    const d = this.d; if (!d) {{ if (this.orb && e.pointerType === "mouse") {{ const r = e.currentTarget.getBoundingClientRect(), k = {W_} / r.width; this._w.classList.toggle("sobre", this.tocada((e.clientX - r.left) * k, (e.clientY - r.top) * k) >= 0); }} return; }}
    if (!d.m && this.en3) {{ if (Math.hypot(e.clientX - d.x, e.clientY - d.y) < 5) return; d.m = true; if (!d.g) this.orb = null; }}   // desplazarse suelta la antena
    if (d.g) {{ this.girar(d.az - (e.clientX - d.x) * 0.006, d.inc - (e.clientY - d.y) * 0.005); return; }}
    if (this.en3) {{   // el punto del terreno que se agarró sigue al cursor
      const r = e.currentTarget.getBoundingClientRect(), x = (e.clientX - r.left) * d.k, y = (e.clientY - r.top) * d.k, F = this.fin, m = 0.4 * {H_} / F.z;
      if (!d.G) d.G = this.m3.suelo(F, (d.x - r.left) * d.k, (d.y - r.top) * d.k) || {{ no: true }};
      const P = d.G.no ? null : this.m3.enPlano(F, x, y, d.G.h); if (!P) return;
      const l = (v) => Math.max(-m, Math.min(m, v)); this.fin = Object.assign({{}}, F, this.centro({CX} - F.px / F.z + l(d.G.X - P.X), {CY} - F.py / F.z + l(d.G.Y - P.Y), F.z));
    }} else this.fin = Object.assign({{}}, this.fin, {{ z: this.cam.z, px: d.px + (e.clientX - d.x) * d.k, py: d.py + (e.clientY - d.y) * d.k }});
    d.h.push([e.timeStamp, this.fin.px, this.fin.py]); if (d.h.length > 6) d.h.shift(); this.pedir(); }},
  pup: (e) => {{ this.dedos.delete(e.pointerId); this.pz = null; const d = this.d; if (!d) return; this.d = null; this._w.classList.remove("arr");
    if (this.en3 && !d.m && e.type === "pointerup" && e.button !== 2) {{
      const r = e.currentTarget.getBoundingClientRect(), k = this.tocada((e.clientX - r.left) * d.k, (e.clientY - r.top) * d.k);
      if (k >= 0) {{ this.pts[k].pick(); return; }}
      if (this.orb) {{ this.soltar(); return; }}
    }}
    if (this.orb) {{ this.pedir(); return; }}         // sigue girando
    // Al soltar en movimiento, el mapa se desliza un poco y frena
    const h = d.h, a = h[0], b = h[h.length - 1]; if (this.quieto || !a || b[0] - a[0] < 8 || e.timeStamp - b[0] > 60) return;
    const f = 90 / (b[0] - a[0]), lim = (v) => Math.max(-160, Math.min(160, v));
    this.ir({{ px: b[1] + lim((b[1] - a[1]) * f), py: b[2] + lim((b[2] - a[2]) * f) }}); }}
}};
}}
}}
</script>
</body>
</html>"""
open(os.path.join(OUTP, "Pasos.dc.html"), "w", encoding="utf-8").write(html)
print(len(html), len(M), len(REC))
