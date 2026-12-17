# Visor de radiobases LTE · Cuenca (tesisucuenca.com)

Resultados del trabajo de titulación: radiobases LTE actuales y sitios recomendados por el modelo
(Random Forest) en las parroquias periurbanas de Cuenca.

- `/`: visor con dos vistas, **Mapa 2D** (satélite con las capas del modelo y la cobertura 4G por
  operadora) y **Relieve 3D**. Al tocar una radiobase actual o un sitio recomendado se abre su ficha.
- `/resultados`: los resultados en 4 pasos (hoy, modelo, propuesta y comparación con cortina).
- `/health`: comprobación del despliegue.

La cobertura con la propuesta suma a los polígonos de ARCOTEL la cobertura de los 45 sitios
recomendados calculada con ITM (modelo calibrado de la sesión 6): `tools/cobertura_propuesta_itm.py`.

## Cómo se arma

Las páginas salen de los tableros del lienzo de diseño (`Rediseno.dc.html` y `Pasos.dc.html`):

```
python tools/visor/convertir_tableros.py <carpeta de tableros> <carpeta de imágenes>
```

Eso escribe `templates/visor.html`, `templates/resultados.html` y las imágenes de `static/visor/`.
La lógica de cada tablero corre en el navegador con `static/visor/dc.js` (Vue 3).
Los generadores de los tableros están en `tools/visor/generadores/`.

## Despliegue

Dokploy construye el `Dockerfile` (Flask + Gunicorn, puerto 5000). La versión anterior del sitio
(mapa de cobertura del Azuay, roadmap y cronograma) quedó en la etiqueta git
`respaldo-app-2026-12-17` y en `Sandboxes/Sandbox Tyrone/cobertura-azuay_respaldo_2026-12-17`.
