# Visor de radiobases LTE · Cuenca (tesisucuenca.com)

Resultados del trabajo de titulación: radiobases LTE actuales y sitios recomendados por el modelo
(Random Forest) en las parroquias periurbanas de Cuenca.

- `/`: los resultados en 3 pasos (hoy, modelo y propuesta; Comparar se activa en el panel), en **Mapa 2D**
  o **Relieve 3D** (se cambia en el dock). La leyenda de las capas va en la esquina inferior derecha.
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
Los colores de los niveles de cobertura están en `tools/visor/generadores/paleta.py`, que vuelve a pintar las imágenes.

## Despliegue

Dokploy construye el `Dockerfile` (Flask + Gunicorn, puerto 5000). La versión anterior del sitio
(mapa de cobertura del Azuay, roadmap y cronograma) quedó en la etiqueta git
`respaldo-app-2026-12-17` y en `Sandboxes/Sandbox Tyrone/cobertura-azuay_respaldo_2026-12-17`.
