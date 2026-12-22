# Prueba de desplazamiento de los sitios recomendados

¿Cuánto se puede mover un sitio recomendado, si no se puede construir en el punto exacto, sin que cambie la cobertura simulada? Se suele decir que unos 60 m es lo normal, que 100 m es lo máximo y que más allá hay que volver a simular. Esta carpeta lo comprueba con los cinco sitios que la Sesión 3 recomienda para Claro en El Valle.

## Método

- **Sitios:** R19530 (San Isidro), R16476 (Primero de Enero – Castilla Cruz), R14157 (Reina del Cisne), R22149 (Victoria Alta) y R17999 (Corazón de Jesús), con su configuración genérica: tres sectores a 0, 120 y 240°, 16 dBi, 43 dBm y la antena a 25 m sobre el suelo.
- **Movimientos:** 12 direcciones (cada 30°, que incluyen los azimuts de los sectores) y 10 distancias: 30, 50, 60, 71, 100, 150, 200, 300, 500 y 1000 m. En total, 600 posiciones.
  - Se empieza en 30 m porque es la resolución del relieve (Copernicus GLO-30). Por debajo, el modelo apenas ve la diferencia.
  - 50 y 71 m son la distancia del centro de la celda de 100 m del modelo de sitios a su borde y a su esquina. Con pasos de 30°, el sitio sigue dentro de la celda en las 12 direcciones hasta 50 m y en ninguna desde 60 m (la esquina está a 45°).
- **Simulación:** la herramienta ITM, con la configuración elegida para Claro (sin diagrama vertical) y la pérdida fija de 46 dB. La cota del suelo se toma del relieve en cada punto nuevo, y nada más cambia. En el punto original, la simulación reproduce la de la Sesión 3 (diferencia máxima de 0.00001 dB, en `comprobacion.csv`).

### Qué se compara

1. **Huella del sitio:** el sitio solo, con sus tres sectores, en toda la grilla. Se mide la **coincidencia de nivel** (alta, media, baja o sin cobertura) en los puntos que tienen cobertura en el original o en el movido.
2. **Aporte a la red:** en la red de la Sesión 3 dentro de El Valle, los puntos donde el nivel es mejor con el sitio que sin él. Se mide la **intersección sobre la unión** del aporte original y del movido. Así, lo que cubren los otros sitios no diluye el cambio.

El kappa no se usa como criterio. La huella es casi toda de nivel bajo (en R17999, 376 de 489 puntos), y en ese caso el kappa sale bajo aunque coincida el 93 % del mapa (paradoja del kappa). Queda en los CSV solo como referencia.

### Umbral: ¿cuándo «no altera» la cobertura?

Se acepta un desplazamiento si cambia el mapa **menos que pasar de Radio Mobile a Python**, dos herramientas que simulan el mismo modelo (ITM) con la misma red de Claro:

| Medida | Umbral | De dónde sale |
|---|---|---|
| Coincidencia de nivel de la huella | 87.1 % | `Operadoras/Claro/resultados/comparacion_A/acuerdo_herramientas.csv` (El Valle, calibrado) |
| Intersección sobre la unión del aporte | 0.705 | `Operadoras/Claro/resultados/comparacion_B/acuerdo_mejora.csv` (zona que sube de nivel, Sesión 3) |

El **radio admisible** es la mayor distancia que cumple el umbral junto con todas las distancias menores. Se da con la mediana de las 12 direcciones (la dirección típica) y con la peor.

## Resultados

### Radio admisible (m)

| Sitio | Huella, mediana | Huella, peor dirección | Aporte, mediana | Aporte, peor dirección |
|---|---|---|---|---|
| R19530 | 60 | 30 | 100 | 71 |
| R16476 | 71 | 50 | 150 | 100 |
| R14157 | 71 | 30 | 200 | 71 |
| R22149 | 71 | 30 | 200 | 60 |
| R17999 | 30 | 30 | 150 | 100 |

### Mediana de los cinco sitios y las 12 direcciones

| Distancia (m) | 30 | 50 | 60 | 71 | 100 | 150 | 200 | 300 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|---|---|
| Coincidencia de nivel de la huella (%) | 93.9 | 90.4 | 89.0 | 87.7 | 83.1 | 77.2 | 70.3 | 58.3 | 45.2 | 30.3 |
| Intersección sobre la unión del aporte | 0.94 | 0.90 | 0.89 | 0.86 | 0.83 | 0.73 | 0.67 | 0.57 | 0.45 | 0.20 |
| Diferencia media de RSRP en la huella (dB) | 1.2 | 2.0 | 2.3 | 2.8 | 3.9 | 5.5 | 7.0 | 12.4 | 19.1 | 27.3 |

### Lectura

- **Hasta 60 a 70 m, la cobertura se mantiene en la dirección típica.** En cuatro de los cinco sitios, la huella cumple el umbral hasta 60 o 71 m con la mediana de las direcciones, y el aporte lo cumple hasta 100 a 200 m. Esto coincide con la regla de los 60 m.
- **100 m es el límite incluso en la peor dirección, pero solo para el aporte.** El aporte cumple el umbral en todas las direcciones hasta 60 a 100 m según el sitio. Para la huella, la peor dirección ya falla entre 30 y 50 m: en terreno quebrado, mover el sitio hacia una ladera o detrás de un cerro cambia el mapa enseguida. Por eso la regla de los 100 m vale como máximo, siempre que el sitio no se mueva hacia un obstáculo.
- **Desde 150 a 200 m hay que volver a simular.** Desde 150 m, solo 1 de las 300 posiciones cumple el umbral de la huella (`resumen_radios.csv`, columna `direcciones_coincidencia_nivel_pct_ok`).
- **Hacia 1 km ya no se parece.** La coincidencia de la huella baja a ~30 % y el aporte compartido a 0.20; en la peor dirección, el aporte es casi nulo. En R14157, el aporte desaparece ya a 300 m hacia 0 y 330° (`fig04_mapas`).
- **La dirección importa tanto como la distancia.** A 300 m, la coincidencia va de 13 a 84 % según el sitio y la dirección (`fig03_direcciones`).
- **Un terreno plano no es más seguro.** R17999 tiene el menor desnivel (6 m), pero es el más sensible en la huella: está en un fondo de valle (TPI a 1 km de −47 m, área visible de 11 km²), y su cobertura depende de cómo asoma sobre las lomas de alrededor. Lo que cuenta es la posición relativa, no la pendiente sola.
- **El indicador de la Comparación B casi no cambia.** Hasta 100 m, el área de la parroquia que sube de nivel varía entre −11 y +4 %, y la mediana no se mueve. El cambio se nota en *dónde* cubre el sitio, no en *cuánto*.

### ¿A qué otros sitios se puede extender?

`descriptores.csv` da el percentil de cada sitio entre las 134 celdas distintas recomendadas por las sesiones 2 a 5 para las tres operadoras en las 11 parroquias.

| Variable | En el modelo final | Rango de percentiles de los cinco sitios |
|---|---|---|
| TPI a 1 km | Sí | 5 a 78 |
| Área visible | Sí | 10 a 96 |
| Desnivel en la celda | No | 3 a 59 |
| Pendiente media | No | 9 a 59 |
| Rugosidad | No | 5 a 63 |

Los cinco sitios cubren bien la posición relativa (loma, ladera o fondo) y la visibilidad, pero **ninguno está en el 41 % más empinado** de los sitios recomendados. Para un sitio con más desnivel o pendiente que el percentil 59, conviene correr esta misma prueba antes de extenderle el resultado.

### Dos sitios de Paccha fuera del rango

De las cinco celdas distintas que el modelo final recomienda en Nulti y Paccha, tres quedan dentro del rango probado. Las otras dos, ambas en Paccha, se probaron con `desplazamiento_paccha.py`. Se simularon con el sitio genérico de Claro, para que solo cambie el terreno, y se midió solo la huella, porque Paccha no tiene red actual simulada.

| Sitio | Terreno | Huella, típica | Huella, peor |
|---|---|---|---|
| R13842 Reina Del Cisne (Movistar; compartido con Claro y CNT) | Ladera más empinada que todas las probadas: desnivel 30.6 m (p66), pendiente media 14.9° (p64), máxima 23.5° (p74) | 50 | 0 |
| R12383 Naranjos (Movistar) | Fondo de valle más hundido que R17999: TPI a 1 km −51.7 m (p3), pendiente máxima 19.9° | 30 | 30 |

- **R13842:** ladera arriba o a lo largo de ella aguanta como los de El Valle. Ladera abajo (60 a 150°, entre 9 y 16 m menos de cota), a 50 m la coincidencia cae a 58 %. En su peor dirección no cumple ni a 30 m.
- **R12383:** se parece a R17999. Pierde por igual hacia todos los lados y solo aguanta 30 m.

En esos terrenos, 60 m ya es demasiado para la huella: conviene volver a simular, o mover el sitio solo ladera arriba.

## Limitaciones

- Son cinco sitios de una operadora y una banda (Claro, 850 MHz), con la configuración genérica.
- ITM no incluye edificios ni vegetación. En la realidad, un obstáculo cercano puede cambiar la cobertura con desplazamientos menores.
- La grilla tiene un punto cada 150 m, así que no ve cambios más finos.
- Los umbrales vienen del acuerdo entre herramientas medido en toda la parroquia, no en la huella de un sitio. Sirven de referencia de qué cambio es «del orden del error del modelo», no como norma.
- No se probó la diagonal de 45°, que es la única dirección donde 71 m sigue dentro de la celda.

## Archivos

- `Reporte_Desplazamiento.pdf`: el reporte completo (9 páginas), con el método, los resultados, la regla de los 60 y 100 m y la generalización.
- `scripts/desplazamiento.py`: simula y calcula las métricas. Con `--sin-simular`, recalcula las métricas desde `rsrp.npz` (la simulación tarda unos 9 minutos).
- `scripts/desplazamiento_paccha.py`: la prueba, solo de la huella, con los dos sitios de Paccha (unos 8 minutos). Guarda en `resultados/paccha/`.
- `scripts/figuras_radios.py`: las figuras.
- `scripts/reporte_radios.py`: el reporte. Genera antes las figuras. Necesita reportlab, que no está en el entorno del pipeline: se corre con el Python del sistema.
- `resultados/`: `desplazamientos.csv` (una fila por posición), `resumen_radios.csv` (por sitio y distancia), `radio_admisible.csv`, `descriptores.csv`, `posiciones.csv`, `comprobacion.csv`, `rsrp.npz` y `parametros.json`.
- `figuras/`: `fig01_huella`, `fig02_aporte`, `fig03_direcciones` `fig04_mapas` (el sitio más sensible a 100 m, movido en su peor dirección) y `fig05_paccha`.

Uso, desde `Analisis de Resultados`:

```powershell
..\Metodologia\pipeline\.venv\Scripts\python.exe radios\scripts\desplazamiento.py
```

```powershell
..\Metodologia\pipeline\.venv\Scripts\python.exe radios\scripts\desplazamiento_paccha.py
```

```powershell
..\Metodologia\pipeline\.venv\Scripts\python.exe radios\scripts\figuras_radios.py
```

```powershell
python radios\scripts\reporte_radios.py
```
