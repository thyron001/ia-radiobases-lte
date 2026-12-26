# Visor de radiobases LTE · Cuenca (tesisucuenca.com)

Resultados del trabajo de titulación: radiobases LTE actuales y sitios recomendados por el modelo
(Random Forest) en las parroquias periurbanas de Cuenca.

- `/`: los resultados en 3 pasos (hoy, modelo y propuesta; Comparar se activa en el panel), en **Mapa 2D**
  o **Mapa 3D** (se cambia en el dock). La leyenda de las capas va en la esquina inferior derecha.
  Al tocar una radiobase actual o un sitio recomendado se abre su ficha, con sus coordenadas
  geográficas y UTM 17 S y un botón a Google Maps.
- `/resultados`: redirige a `/` (desde el 17-dic ya no hay página de visor aparte).
- `/health`: comprobación del despliegue.

La cobertura con la propuesta suma a los polígonos de ARCOTEL la cobertura de los 77 sitios
recomendados calculada con ITM (modelo calibrado de la sesión 6): `tools/cobertura_propuesta_itm.py`.
«Lo ganado» muestra solo la cobertura de esos sitios, sin la actual: `tools/visor/generadores/solo_nuevas.py`.

## Cómo se arma

La página sale del tablero `Pasos.dc.html` del lienzo de diseño:

```
python tools/visor/convertir_tableros.py <carpeta de tableros> <carpeta de imágenes>
```

Eso escribe `templates/resultados.html` y las imágenes de `static/visor/`.
La lógica de cada tablero corre en el navegador con `static/visor/dc.js` (Vue 3).
Los generadores de los tableros están en `tools/visor/generadores/`.
El mapa 2D se redibuja al acercar con `static/visor/mapa.js`: satélite de Esri, y encima límites, vías (OSM) y lugares
como vectores. `static/visor/vias.json` (principales, al abrir), `vias_detalle.json`
(calles, caminos y lugares, al acercar) y `parroquias.json` salen de `tools/visor/generadores/prep_vias.py`.
El mapa 3D (`static/visor/mapa3d.js`, three.js) pone las mismas capas sobre el relieve (exagerado 1,6 veces; las torres
no están a escala). Clic derecho o dos dedos giran e inclinan. Lo pesado (altitudes, sombras y líneas) lo hace
`mapa3d-hilo.js` en un hilo aparte; mientras el mapa se mueve casi no se suben imágenes a la GPU y las torres
se dibujan en WebGL. El relieve (`relieve.webp`, `relieve_lejos.webp`) sale de `tools/visor/generadores/prep_relieve.py`.
La antena elegida irradia ondas (2D y 3D) que solo se ven sobre la cobertura **alta** de su operadora: `emitir()` en `gen_pasos.py`,
`senal()` y `ondear()` en `mapa.js`, `ondas()` en `mapa3d.js`. Con la ficha cerrada no se anima nada.
Vue y three.js están guardados en `static/visor/lib/`: el visor abre sin depender de otra página (solo el satélite de cerca
y la letra se piden afuera).
El tono claro del satélite es uno solo y está en tres sitios que deben coincidir: `aclarar()` en `convertir_tableros.py` (foto
de inicio), `aclarar()` en `mapa.js` (acercamientos del 2D) y `tono()` en `mapa3d.js`.
Los colores de los niveles de cobertura están en `tools/visor/generadores/paleta.py`, que vuelve a pintar las imágenes.

Junto a los controles, **Girar** y **Mover** eligen qué hace el arrastre (el clic derecho hace lo contrario). Con Girar, tocar una
antena lleva la cámara hasta ella y se queda dando vueltas; un toque en el mapa, Mover o Centrar la detienen. Las torres son
blancas (ámbar las nuevas) con los paneles del color de la operadora y los iconos del 2D no se muestran. Las nuevas
son más grandes, con la estructura ámbar y los paneles enteros de color; las actuales, más pequeñas y con media cara gris, como en el 2D. El 3D abre sin límites ni vías (se activan en el panel); al volver, el 2D queda como estaba.

## Despliegue

Dokploy construye el `Dockerfile` (Flask + Gunicorn, puerto 5000). La versión anterior del sitio
(mapa de cobertura del Azuay, roadmap y cronograma) quedó en la etiqueta git
`respaldo-app-2026-12-17` y en `Sandboxes/Sandbox Tyrone/cobertura-azuay_respaldo_2026-12-17`.
