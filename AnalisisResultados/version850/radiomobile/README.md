# Radio Mobile a 850 MHz: pasos para las cuatro coberturas

Las redes ya están generadas (`scripts/generar_redes_rm.py`), con la banda 5 (869–894 MHz), los tres sitios de
Claro en El Valle (S1394, S2680 y S3825) y, en cada B, los sitios recomendados. El mapa, la antena y el relieve
son los mismos de `Metodologia/RadioMobile` (no hay que volver a extraer el mapa).

| Carpeta | Red | Cobertura que hay que guardar |
|---|---|---|
| `escenario_A/` | `ElValle_A_850.net` | `cobertura_A` |
| `escenario_B_sesion2/` | `ElValle_B_sesion2_850.net` | `cobertura_B_sesion2` |
| `escenario_B_sesion3/` | `ElValle_B_sesion3_850.net` | `cobertura_B_sesion3` |
| `escenario_B_sesion4/` | `ElValle_B_sesion4_850.net` | `cobertura_B_sesion4` |

Para cada una de las cuatro redes:

1. *File → Open networks* y elige el `.net` de la carpeta. Si Radio Mobile no abre solo el mapa, abre
   `Metodologia\RadioMobile\mapa\ElValle.map`.
2. En *Network properties* revisa que la frecuencia sea **869–894 MHz**, que estén las unidades (9 en A, 12 en la
   sesión 2 y 18 en las sesiones 3 y 4, más `Movil`) y que los sistemas `eNB …` usen `sector65.ant`.
3. *Tools → Radio coverage → Combined cartesian*, igual que antes:
   - Unidades fijas: todos los sectores (todas menos `Movil`). Unidad móvil: `Movil`.
   - Rango de la señal en dBm, desde −140.
   - **Tamaño del dibujo: 5** (el mismo de antes, para que la grilla sea la misma).
   - Marca *Grabar datos raster en un archivo*.
4. Guarda la salida en la misma carpeta con el nombre de la tabla (`cobertura_A`, `cobertura_B_sesion2`, …).
   Lo que usa el análisis es el `.txt`; el `.bmp`, `.geo`, `.kml`, `.inf` y `.dat` pueden quedar al lado.

Con los cuatro `.txt` en su lugar, el análisis sigue con `scripts/comparacion_A.py` (ver el README de
`version850`).
