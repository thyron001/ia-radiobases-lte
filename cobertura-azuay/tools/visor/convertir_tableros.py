"""Convierte los tableros del lienzo de diseño (*.dc.html) en páginas del visor para la app Flask.

Cada tablero trae su plantilla (con {{ }}, <sc-for>, <sc-if> y onX="{{ fn }}") y su clase de lógica
(DCLogic con state, setState y renderVals). Aquí la plantilla se pasa a sintaxis de Vue 3 y la página
la ejecuta con static/visor/dc.js. Las imágenes /_blob/<id> se reemplazan por archivos de static/visor/.

Uso:  python tools/visor/convertir_tableros.py <carpeta con los .dc.html> <carpeta de imágenes>
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
TPL = APP / "templates"
EST = APP / "static" / "visor"
LOADER = Path(__file__).with_name("loader.html")   # pantalla de carga «Celdas»

# /_blob/<id> del lienzo -> nombre del archivo local
BLOBS = {
    "6720756a260d9be36d551646658f99ad": "satelite.jpg",
    "9b0e8147bf55243d09de07ddadbcc487": "satelite_amplio.jpg",
    "c20fc452ba33995978fdd0ba582a9474": "bordes.svg",
    "1036c4b166f98b1cfe4b0ada1240a105": "relieve_noche_2d.svg",
    "8b3a59125b4eba1ba252a0d727453d0e": "relieve_atlas_2d.svg",
    "6447a731cec368a9bc98cb6a6722e989": "logo_azul.png",
    "5ddd3c9e885cb84613c7cf5eb3c94633": "logo_blanco.png",
    "096ead124082f7e4a9f656f91632963f": "cobertura_claro.png",
    "4a853b73a06c5192a4d51e55e74a66ca": "cobertura_movistar.png",
    "ef238e18bc0f40924cc1d956c24629dd": "cobertura_cnt.png",
    "951b2e62d0374b19746c9fb8dabfa37b": "cobertura_todas.png",
    "4d77a02a0d7b477d9f4e97e1e6756f8b": "cobertura_prop_claro.png",
    "60830570cd6c785e08819b0732f2eeb5": "cobertura_prop_tigo.png",
    "9122f63e3c20a116de3e62662e4c41d3": "cobertura_prop_cnt.png",
    "f63ac5c9a37eed1c0012a093923e1f22": "cobertura_prop_todas.png",
    "90f7273a6a0d669882fdb9aae6a3e05c": "ganancia_claro.png",
    "6657ffe3221b7637a041df28707f7cc6": "ganancia_tigo.png",
    "c13426f9b3f699dd1afdad6242495776": "ganancia_cnt.png",
    "3dc8c52b54184f5d3d45d8ad47334d95": "ganancia_todas.png",
}
CAPAS = ["9847bd474304da9a11325fa5fb569ac6", "4a5e401235a2cce0a918e9d82490e7e4", "60816f746dbb845b670a543b56bf4466",
         "228c3bb42f06b41d6a233752aee4fd3c", "c0f960d85a340b5414d0c6ca12e6d6b4", "4e7857b0def2c283c8952bfa78394f72",
         "a7fa2267e7808816908aa503cf6c67a0", "d6aca19fc707b4a3d6ccb70b80c04549", "d3accab1f898ab3477583fa757d84a06",
         "f823fa915a1613e663015d7356995db0", "bf44a53a200c8f747858129e7753fcf0", "969a73e5faf65d0ac271cbb785870ace"]
BLOBS.update({b: f"capa_{i:02d}.png" for i, b in enumerate(CAPAS)})
PREVIA = "satelite_previa.webp"
VUE = "/static/visor/lib/vue-3.5.13.js?v=3.5.13"   # guardado en el sitio: no depende de otra página
TITULO = "Sitios recomendados para LTE"
REPO = "https://github.com/thyron001/ia-radiobases-lte"
AUTORES = [("Tyrone Novillo", "https://github.com/thyron001"), ("Freddy López", "https://github.com/fredloop")]
GITHUB = ("M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 "
          "5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 "
          "3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22")

# Herramientas del mapa 3D, junto a los controles
def herramienta(n, d, h, c, p):
    return (f'<button class="dk {{{{ {c} }}}}" tabindex="{{{{ herrTab }}}}" aria-label="{n}" aria-pressed="{{{{ {p} }}}}" onClick="{{{{ {h} }}}}" onKeyDown="{{{{ hkey }}}}"><svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" '
            f'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{d}"></path></svg><span class="lb">{n}</span></button>')


HERRAMIENTAS = ('<div class="pildora herr {{ herrCls }}" role="group" aria-label="Qué hace el arrastre en el mapa 3D"><span class="ind" aria-hidden="true"></span>'
                + herramienta("Girar", "M12 4v10M8 10.4c-3 .6-5 1.8-5 3.4C3 16.1 7 18 12 18s9-1.9 9-4.2c0-1.6-2-2.8-5-3.4", "hgir", "hg", "hgp")
                + herramienta("Mover", "M18 11V6a2 2 0 0 0-4 0M14 10V4a2 2 0 0 0-4 0v2M10 10.5V6a2 2 0 0 0-4 0v8M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15",
                              "hmov", "hm", "hmp") + '</div>')

HOLE = re.compile(r"\{\{\s*(.*?)\s*\}\}", re.S)


def web(f):
    """Nombre del archivo que se sirve: las imágenes van en WebP."""
    return re.sub(r"(\.png|(?<=_amplio)\.jpg)$", ".webp", f)


def aclarar(im):
    """Tono claro del satélite: primero lo empareja (menos saturación y brillo) y después lo aclara y le devuelve
    color. Los acercamientos usan el mismo: aclarar() en mapa.js y tono() en mapa3d.js."""
    import numpy as np
    from PIL import Image
    luz = np.array([0.213, 0.715, 0.072], np.float32)

    def satura(c, k):
        g = (c @ luz)[..., None]
        return g + (c - g) * k

    c = np.clip(satura(np.asarray(im, np.float32) / 255, 0.55) * 0.82, 0, 1) ** 0.62
    c = np.clip(satura(c, 1.9) * 1.2 * np.array([1.02, 1.04, 0.94], np.float32), 0, 1)
    return Image.fromarray((c * 255 + 0.5).astype(np.uint8))


def optimizar(f):
    """PNG -> WebP sin pérdida. Satélite -> WebP con el tono claro ya aplicado, para que el
    navegador no calcule un filtro CSS sobre todo el mapa en cada cuadro."""
    from PIL import Image
    if web(f) == f:
        return
    im = Image.open(EST / f)
    if f == "satelite_amplio.jpg":
        im = aclarar(im.convert("RGB"))
        im.save(EST / web(f), quality=74, method=6)
        # Versión ligera: abre el mapa; la nítida se baja después y se funde encima
        im.resize((1400, round(1400 * im.height / im.width)), Image.LANCZOS).save(EST / PREVIA, quality=60, method=6)
    elif f.endswith(".png"):
        im.save(EST / web(f), lossless=True, method=6, exact=False)


def url(f):
    """Dirección con la huella del archivo: el navegador la guarda un año y solo la vuelve a pedir si cambia."""
    return f"/static/visor/{web(f)}?v={ver(web(f))}"


def icono(f):
    """Ícono de la pestaña, con su huella para que el navegador no muestre el anterior."""
    return f"/static/{f}?v={hashlib.sha1((EST.parent / f).read_bytes()).hexdigest()[:8]}"


def attr_valor(nombre, valor):
    """Atributo con {{ }} -> enlace de Vue."""
    m = HOLE.fullmatch(valor.strip())
    if m:
        return f':{nombre}="{m.group(1)}"'
    partes, pos = [], 0
    for h in HOLE.finditer(valor):
        partes.append(valor[pos:h.start()].replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${"))
        partes.append("${" + h.group(1) + "}")
        pos = h.end()
    partes.append(valor[pos:].replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${"))
    return f':{nombre}="`{"".join(partes)}`"'


def a_vue(t):
    t = re.sub(r'<sc-for list="\{\{\s*(.*?)\s*\}\}" as="(\w+)"[^>]*>', r'<template v-for="\2 in (\1)">', t)
    t = t.replace("</sc-for>", "</template>")
    t = re.sub(r'<sc-if value="\{\{\s*(.*?)\s*\}\}"[^>]*>', r'<template v-if="\1">', t)
    t = t.replace("</sc-if>", "</template>")
    t = re.sub(r'\son([A-Z]\w*)="\{\{\s*(.*?)\s*\}\}"', lambda m: f' @{m.group(1).lower()}="{m.group(2)}"', t)

    def etiqueta(m):
        tag = m.group(0)
        return re.sub(r'(?<=\s)([\w:-]+)="([^"]*\{\{[^"]*)"', lambda a: attr_valor(a.group(1), a.group(2)), tag)
    t = re.sub(r"<[a-zA-Z][^<>]*>", etiqueta, t)
    for b, f in BLOBS.items():
        t = t.replace(f"/_blob/{b}", url(f))
    return t


def ver(f):
    return hashlib.sha1((EST / f).read_bytes()).hexdigest()[:8]


def unico(t, viejo, nuevo):
    assert t.count(viejo) == 1, (viejo, t.count(viejo))
    return t.replace(viejo, nuevo)


def externo(url_, clase, etiqueta, dentro):
    return f'<a class="{clase}" href="{url_}" target="_blank" rel="noopener noreferrer" aria-label="{etiqueta}">{dentro}</a>'


def encabezado():
    """Logo, título, los 3 pasos con su indicador y el modo claro u oscuro."""
    return ('<header class="cab"><div class="cab-izq"><img class="cab-logo" src="/_blob/5ddd3c9e885cb84613c7cf5eb3c94633" alt="Universidad de Cuenca">'
            f'<h1>{TITULO}</h1></div>'
            '<div class="pildora pasos" role="tablist" aria-label="Qué mostrar"><span class="ind" aria-hidden="true"></span>'
            '<sc-for list="{{ modes }}" as="m"><button class="paso" role="tab" aria-selected="{{ m.on }}" onClick="{{ m.go }}">{{ m.n }}</button></sc-for></div>'
            '<button class="tema" aria-label="Cambiar a {{ otherTheme }}" title="{{ otherThemeCap }}" onClick="{{ toggleTheme }}">'
            '<svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round"><path d="{{ themeIcon }}"></path></svg></button></header>\n')


def pie(botones, nav):
    """Datos del trabajo, los controles del mapa (el dock del tablero), los autores y el enlace al repositorio."""
    icono = (f'<svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" '
             f'stroke-linecap="round" stroke-linejoin="round"><path d="{GITHUB}"></path></svg><span class="lb">Ver el repositorio en GitHub</span>')
    repo = externo(REPO, "repo", "Ver el repositorio en GitHub (abre otra ventana)", icono)
    botones = [re.sub(r' style="[^"]*"', '', b) for b in botones if "toggleTheme" not in b]   # el tema va en el encabezado
    assert len(botones) == 3, len(botones)
    autores = " · ".join(externo(u, "autor", f"Perfil de {n} en GitHub (abre otra ventana)", n) for n, u in AUTORES)
    return ('<footer class="pie"><span class="pie-tes">Trabajo de titulación<span class="pie-car"> · <a class="autor" href="https://www.ucuenca.edu.ec/carreras/telecomunicaciones/" target="_blank" rel="noopener">Ingeniería en Telecomunicaciones</a></span></span>'
            '<div class="pildora dock" role="group" aria-label="Controles del mapa"><span class="ind" aria-hidden="true"></span>' + "".join(botones)
            + f'</div>{HERRAMIENTAS}<span class="pie-aut"><span>{autores}</span>{repo}</span>' + nav + '</footer>\n')


def adaptar(t, nav):
    """Marca las piezas del tablero con clases (visor.css las vuelve fluidas) y mete el mapa en cajas
    de 1312 x 780 que se escalan dentro de la ventana."""
    # Fuera el título grande con su texto y las notas de diseño del lienzo (solo eran referencia)
    a = t.index('<div style="display: flex; flex-direction: column; gap: 16px">')
    b = t.index('</p>', a)
    b = t.index('</div>', b) + len('</div>')
    t = t[:a] + t[b:]
    a = t.index('<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px">')
    b = t.rindex('</div>')          # cierre de la raíz del tablero
    t = t[:a] + t[b:]
    t = unico(t, '<div class="tc" ref="{{ winRef }}"', '<div class="tc ventana" ref="{{ winRef }}"')
    # Encabezado y pie fijos: forman el marco azul con la ventana del mapa
    a = t.index('<div style="display: flex; align-items: center; gap: 20px; height: 44px">')
    b = t.index('</button>\n</div>', a) + len('</button>\n</div>')
    t = t[:a] + encabezado() + pie(re.findall(r'<button class="dk .*?</button>', t, re.S), nav) + t[b:]
    t = unico(t, '<div class="tc" style="width: 1440px;', '<div class="tc raiz" data-oscuro="{{ isDark }}" style="width: 1440px;')
    t = t.replace('class="card tc scr {{ panelCls }}"', 'class="card tc scr pnl-izq {{ panelCls }}"')
    t = unico(t, 'class="card tc {{ cardCls }}"', 'class="card tc pnl-ficha {{ cardCls }}"')
    # El dock pasa al pie
    a = t.index('<div style="position: absolute; left: 50%; bottom: 20px; transform: translateX(-50%); height: 64px;')
    b = t.index('</div>\n</div>', a) + len('</div>\n</div>')
    t = t[:a] + t[b:]
    t = t.replace('<div style="position: absolute; left: 24px; top: 24px; right: 400px;',
                  '<div class="barra" style="position: absolute; left: 24px; top: 24px; right: 400px;')
    t = t.replace('<div class="tc" style="position: absolute; left: 24px; top: 24px; display: flex;',
                  '<div class="tc barra-vistas" style="position: absolute; left: 24px; top: 24px; display: flex;')
    t = t.replace('<div style="position: absolute; top: 0; bottom: 0; left: 0; width: 0; pointer-events: none">',
                  '<div class="cortina" style="position: absolute; top: 0; bottom: 0; left: 0; width: 0; pointer-events: none">')
    # caja 1: el mapa (stage); caja 2: etiquetas, marcadores y cortina
    a = t.index('<div class="stage')
    b = t.index('<div aria-hidden="true" onPointerDown')
    t = t[:a] + '<div class="mapbox">' + t[a:b] + '</div>' + t[b:]
    c = t.index('<div class="puntos"')
    d = t.index('role="tablist"', c)
    d = t.rindex('<div', c, d)
    e = t.index('</sc-for>\n</div>', d) + len('</sc-for>\n</div>')   # los pasos ya están en el encabezado
    t = t[:c] + '<div class="mapbox mapbox-top">' + t[c:d] + '</div>\n' + t[e:]
    return t


def convertir(src, nombre, titulo, nav):
    s = src.read_text(encoding="utf-8")
    hel = s[s.index("<helmet>") + 8:s.index("</helmet>")]
    cuerpo = s[s.index("</helmet>") + 9:s.index("</x-dc>")]
    logica = s[s.index("data-dc-script"):]
    logica = logica[logica.index(">") + 1:logica.rindex("</script>")]
    for b, f in BLOBS.items():
        logica = logica.replace(f"/_blob/{b}", url(f)).replace("/_blob/vias", url("vias.json")).replace("/_blob/parroquias", url("parroquias.json"))
        logica = logica.replace("/_blob/mapa3d", url("mapa3d.js")).replace("/_blob/hilo-3d", url("mapa3d-hilo.js")).replace("/_blob/relieve-cerca", url("relieve.webp")).replace("/_blob/relieve-lejos", url("relieve_lejos.webp"))
        hel = hel.replace(f"/_blob/{b}", url(f))
    # Las fuentes no frenan el primer dibujo
    hel = re.sub(r'<link href="(https://fonts\.googleapis\.com/[^"]+)" rel="stylesheet">',
                 r'<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                 r'<link href="\1" rel="stylesheet" media="print" onload="this.media=&quot;all&quot;">', hel)
    plantilla = a_vue(adaptar(cuerpo, nav))
    plantilla = plantilla.replace("/_blob/sat-previa", url(PREVIA))
    faltan = sorted(set(re.findall(r"/_blob/([0-9a-f]+)", plantilla + logica + hel)))
    if faltan:
        sys.exit(f"{src.name}: imágenes sin archivo local: {faltan}")
    html = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="Radiobases LTE actuales y sitios recomendados por el modelo en las parroquias periurbanas de Cuenca.">
<link rel="icon" href="{icono("favicon.ico")}" sizes="48x48">
<link rel="icon" href="{icono("favicon.svg")}" type="image/svg+xml" sizes="any">
<link rel="apple-touch-icon" href="{icono("apple-touch-icon.png")}">
<link rel="preload" as="image" href="{url(PREVIA)}" fetchpriority="high">
<link rel="preload" as="image" href="{url("cobertura_todas.png")}">
<link rel="preload" as="script" href="{VUE}">
<link rel="preconnect" href="https://server.arcgisonline.com">
{hel}
<style>
{(EST / "visor.css").read_text(encoding="utf-8")}</style>
</head>
<body>
{LOADER.read_text(encoding="utf-8")}<div id="app"></div>
<script type="text/x-template" id="tpl">{plantilla}</script>
<script src="{VUE}"></script>
<script src="/static/visor/mapa.js?v={ver("mapa.js")}"></script>
<script src="/static/visor/dc.js?v={ver("dc.js")}"></script>
<script>
{logica}
// Primero se pinta el loader y después se arma el mapa (el temporizador cubre las pestañas de fondo)
let armado = false;
const armar = () => {{ if (armado) return; armado = true; DCRun(Component, document.getElementById("tpl").innerHTML, document.getElementById("app")); }};
requestAnimationFrame(() => setTimeout(armar, 0)); setTimeout(armar, 800);
</script>
</body>
</html>
"""
    (TPL / nombre).write_text(html, encoding="utf-8")
    print(nombre, len(html))


def main():
    tableros, imagenes = Path(sys.argv[1]), Path(sys.argv[2])
    EST.mkdir(parents=True, exist_ok=True)
    for f in set(BLOBS.values()):
        origen = next((p for p in [imagenes / f, imagenes.parent / "estilo2" / f] if p.exists()), None)
        if origen is None and f == "cobertura_movistar.png":
            origen = imagenes / "cobertura_movistar.png"
        if origen is None:
            alias = {"relieve_noche_iso.svg": "relieve_nochea_iso.svg", "relieve_noche_2d.svg": "relieve_nochea_2d.svg"}
            origen = imagenes / alias.get(f, f)
        shutil.copy2(origen, EST / f)
        optimizar(f)
    # Desde el 17-dic el sitio solo tiene una página: los resultados en 3 pasos (sin enlaces en el pie)
    convertir(tableros / "Pasos.dc.html", "resultados.html", "Sitios recomendados para LTE · Parroquias de Cuenca", "")


if __name__ == "__main__":
    main()
