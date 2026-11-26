# Simulaciones en Radio Mobile — El Valle, Claro LTE 700 MHz

Se compara la cobertura simulada de Claro en El Valle en dos escenarios:

- **Escenario A – Actual:** las radiobases de Claro dentro de El Valle con LTE 700 MHz. Se valida
  contra la cobertura declarada por Claro (`pipeline/00_preparacion/datos/cobertura4g_periurbanas.gpkg`).
- **Escenario B – Actual + recomendadas:** A más los sitios recomendados en El Valle por la
  simulación S16 de cada sesión. Hay un Escenario B por sesión (2, 3 y 4) y cada uno se compara con A.

Lo común a las tres comparaciones está en esta carpeta. Lo que cambia por sesión está en `RM_sesion*/`.

```
RadioMobile/
├── Prueba1/                        prueba inicial (no se usa en la tesis)
├── referencia/referencia.net       Prueba1 con antena y azimut cambiados (para descifrar el .net)
├── plantilla/plantilla.net         red A guardada por Radio Mobile, base de los .net generados ← común
├── dem/                            teselas .hgt (Copernicus GLO-30)        ← común
├── antenas/sector65.ant            patrón sectorial                        ← común
├── mapa/ElValle.map (+ .bmp …)     lo crea Radio Mobile (paso 2)           ← común
├── scripts/                                                                 ← común
├── escenario_A_actual/             unidades_A.csv, ElValle_A.net, exportación ← común
├── RM_sesion2_modelo_final_S16/escenario_B/   unidades_B.csv, ElValle_B_sesion2.net, exportación
├── RM_sesion3_fuera_de_bloque/escenario_B/
└── RM_sesion4_sin_distancias/escenario_B/
```

## Scripts (en orden)

Desde la raíz del repositorio, con el entorno del pipeline:

```
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\RadioMobile\scripts\generar_dem_hgt.py
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\RadioMobile\scripts\generar_antena_sectorial.py
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\RadioMobile\scripts\definir_escenarios.py
Metodologia\pipeline\.venv\Scripts\python.exe Metodologia\RadioMobile\scripts\generar_redes_rm.py
```

| Script | Qué hace |
|---|---|
| `generar_dem_hgt.py` | Lee las 4 teselas Copernicus GLO-30 (S03/S04 × W079/W080, las mismas del DEM de la tesis) y las escribe en formato SRTM de 1" (`dem/*.hgt`, 3601×3601). Cada nodo es el promedio de los 4 píxeles que lo rodean. En las torres coincide con `Topografia Periurbana/dem_periurbanas_utm17s_30m.tif` con 1–6 m de diferencia |
| `generar_antena_sectorial.py` | `antenas/sector65.ant`: modelo 3GPP TR 36.814, 65° horizontal, 10° vertical, 25 dB de relación delante-atrás |
| `definir_escenarios.py` | Tablas de unidades (un sector = una unidad) de A y de cada B |
| `generar_redes_rm.py` | Escribe los `.net` de A y de cada B sobre `plantilla/plantilla.net`. Después de escribir, vuelve a leer cada archivo y verifica unidades y azimuts. El formato se descifró comparando la plantilla con `referencia/referencia.net` (detalle en el encabezado del script) |

## Pasos en Radio Mobile

1. **Antena.** Copia `antenas/sector65.ant` a la carpeta de Radio Mobile, junto a `omni.ant`.
2. **Mapa (una sola vez, común a todo).** *File → Map properties*:
   - Centro: latitud −2.946014, longitud −78.968315 (centro de El Valle).
   - Ancho y alto: 500 × 500 píxeles; tamaño: 15 km (unos 30 m por píxel, la resolución del DEM).
   - Fuente de elevación: SRTM, carpeta `Metodologia\RadioMobile\dem`. Desactiva las demás fuentes.
   - *Extract*, y guarda el mapa como `Metodologia\RadioMobile\mapa\ElValle.map`. Los `.net` ya
     apuntan a esa ruta.
3. **Red.** *File → Open networks*: `escenario_A_actual\ElValle_A.net`. Revisa en *Network
   properties* que estén las unidades, los sistemas `eNB …` con `sector65.ant` y los azimuts.
4. **Cobertura.** *Tools → Radio coverage → Combined cartesian*:
   - Unidades fijas: todos los sectores (todas menos `Movil`).
   - Unidad móvil: `Movil`. Es una unidad de la red con el sistema `Telefono 1.5 m`; su
     posición no influye en el cálculo.
   - Rango de la señal: dBm, desde −140, con *Arcoiris* para verla en el mapa.
   - Marca *Grabar datos raster en un archivo*: los niveles alta/media/baja (−100, −120,
     −140 dBm) se clasifican después en Python a partir de esos datos.
   - Guarda los datos y la imagen con su georreferencia (`.bmp` + `.geo` + `.kml`) en la
     carpeta del escenario.
5. Repite 3 y 4 con `ElValle_B_sesion2.net`, `ElValle_B_sesion3.net` y `ElValle_B_sesion4.net`,
   con el mismo *Tamaño del dibujo* que A (5), y guarda la salida como `cobertura_B` en la
   carpeta `escenario_B` de cada sesión. Luego corre `scripts/comparar_B_A.py`: aplica la misma
   pérdida calibrada a A y a B y compara los niveles dentro de El Valle (salida en
   `RM_sesion*/escenario_B/comparacion/` y el resumen en `comparacion_B_vs_A.csv`).

## Validación del Escenario A

`scripts/comparar_A_declarada.py` lee `escenario_A_actual/cobertura_A.txt` (RSRP = −140 + Rx(dB))
y clasifica cada punto en alta/media/baja/sin, igual que la capa `cobertura4g_claro` declarada.
Compara en la parroquia El Valle y en la **zona servida**: las celdas de Voronoi de S1394 y
S2680 entre todos los sitios LTE de Claro. Esta segunda es la comparación justa, porque lo
declarado incluye todas las torres y bandas de Claro. Resultados en `escenario_A_actual/validacion/`.

Primer resultado (sin calibrar, grilla de 150 m):

- **Patrón espacial: coincide.** La RSRP simulada baja de forma ordenada de alta a sin
  cobertura declarada (Spearman 0.75 en la zona servida).
- **Nivel absoluto: la simulación es unos 35 dB más optimista.** El 83 % sale en alta contra el
  16 % declarado. Longley-Rice no incluye pérdidas por edificios ni vegetación, y no hay tilt.

**Calibración con pérdida fija.** Se prueba restar 0–50 dB a toda la RSRP simulada y se
elige la pérdida con mayor kappa de nivel en la zona servida: **33 dB**. Se guarda en
`escenario_A_actual/calibracion.csv` y se aplica igual a A y a los tres B.

| Zona | Coincidencia de nivel | Kappa | Coincidencia de cobertura (≥ −140) |
|---|---|---|---|
| Zona servida (ajuste), sin calibrar → calibrado | 20 % → 59 % | 0.00 → 0.39 | 95 % → 90 % |
| El Valle (control), sin calibrar → calibrado | 17 % → 51 % | 0.00 → 0.32 | 76 % → 80 % |

Con la calibración, la simulación sigue dando media donde Claro declara baja (19 % de la zona
servida). Una pérdida fija no puede corregirlo sin empeorar la clase alta.

## Escenarios B frente a A

`scripts/comparar_B_A.py`, en El Valle (42.3 km²), con los 33 dB restados a A y a B:

| | A | B sesión 2 | B sesión 3 | B sesión 4 |
|---|---|---|---|---|
| Sitios nuevos | — | 24987 | 19900, 24973, 22463 | 24973, 23237, 16869 |
| Con cobertura (≥ −140 dBm) | 65.2 % | 77.8 % | 85.0 % | 84.0 % |
| Media o mejor (≥ −120 dBm) | 52.5 % | 63.4 % | 75.0 % | 72.1 % |
| Alta (≥ −100 dBm) | 6.6 % | 8.1 % | 12.7 % | 11.7 % |
| Área que sube de nivel | — | 7.2 km² | 12.7 km² | 11.7 km² |
| Área que sube, por sitio nuevo | — | 7.2 km² | 4.2 km² | 3.9 km² |
| RSRP mediana | −117.6 dBm | −113.8 dBm | −109.6 dBm | −111.1 dBm |

En ningún punto B empeora frente a A. En la sesión 3 Radio Mobile no escribió un punto de la
grilla (−2.95345, −78.98388), que queda fuera de la comparación.

## Reporte

`Reporte_RadioMobile_El_Valle.pdf` resume el proceso y los resultados, con mapas y gráficas.
Se genera con el Python del sistema, que tiene reportlab (el entorno del pipeline no lo tiene):

```
python Metodologia\RadioMobile\scripts\reporte_pdf.py
```

Ese script corre primero `reporte_figuras.py` (figuras en `reporte/figuras/`) y toma las cifras de
los CSV de validación y comparación.

La inclinación (tilt) de las antenas queda en 0°, porque el catastro no la trae. Es un
parámetro a ajustar si la validación del Escenario A contra lo declarado lo pide.

## Escenario A: datos de Claro

Del formulario RFE-1A de CONECEL (junio 2026), celdas LTE de 700 MHz:

| Sitio | Nombre | Azimuts | Ganancia | Altura antena | Potencia |
|---|---|---|---|---|---|
| S1394 | VALLEAZUAY | 50°, 130°, 230° | 16 / 16.4 / 16 dBi | 18 m | 43 dBm |
| S2680 | ELAGUACATE | 50°, 130°, 230° | 16 dBi | 25 m | 43 dBm |

S3825 (ELVALLE) está en El Valle pero no tiene 700 MHz (solo 850, AWS y 1900), así que no
entra en esta red.

## Sitios recomendados (Escenario B)

| Sesión | Sitios en El Valle (celda, rango) |
|---|---|
| 2 – modelo final S16 | 24987 (7) |
| 3 – fuera de bloque | 19900 (7), 24973 (9), 22463 (14) |
| 4 – sin distancias | 24973 (3), 23237 (10), 16869 (11) |

Configuración supuesta (la típica de Claro en El Valle a 700 MHz): 3 sectores a 0/120/240°,
16 dBi, 25 m, 43 dBm.

## Parámetros de la red en Radio Mobile

| Parámetro | Valor | Motivo |
|---|---|---|
| Frecuencia | 758–803 MHz | Banda 28 (APT 700) |
| Modo estadístico / clima | Continental templado | Sierra andina |
| Potencia del transmisor | 15.2 dBm (0.033 W) por sector | 43 dBm repartidos en 600 subportadoras (10 MHz): 43 − 10·log₁₀(600). Así la señal que calcula Radio Mobile es RSRP |
| Pérdida de línea | 0.5 dB | Radio remota junto a la antena |
| Umbral del receptor | −140 dBm | El nivel más bajo de los mapas declarados |
| Receptor | 1.5 m, 0 dBi, sin pérdidas | Teléfono a la altura de una persona |
| Colores de la cobertura | −100 / −120 / −140 dBm | Niveles alta / media / baja de los mapas declarados |
