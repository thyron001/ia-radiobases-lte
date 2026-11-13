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
├── plantilla/plantilla.net         copia de Prueba1/default.net, base de los .net generados ← común
├── dem/                            teselas .hgt (Copernicus GLO-30)        ← común
├── antenas/sector65.ant            patrón sectorial                        ← común
├── mapa/ElValle.map                lo crea Radio Mobile (paso 2)           ← común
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
   - Centros: todas las unidades de la red.
   - Sistema del móvil: `Telefono 1.5 m`.
   - Umbrales de color: −100, −120 y −140 dBm (alta, media y baja).
   - Exporta la imagen con su georreferencia (`.bmp` + `.geo` + `.kml`) en la carpeta del escenario.
5. Repite 3 y 4 con `ElValle_B_sesion2.net`, `ElValle_B_sesion3.net` y `ElValle_B_sesion4.net`.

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
