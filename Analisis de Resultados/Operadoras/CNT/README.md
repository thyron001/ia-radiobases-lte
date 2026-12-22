# CNT a 700 MHz en El Valle

Repite con la red de CNT el análisis hecho para [Claro](../Claro/README.md), solo con la herramienta en Python (ITM). La Comparación A simula la red actual y la compara con la cobertura que CNT declara. Con ese mapa y esa configuración, la Comparación B mide cuánto mejora la cobertura con los sitios recomendados para CNT por las sesiones 2, 3, 4 y 5.

El reporte completo es [Reporte_Analisis_CNT.pdf](Reporte_Analisis_CNT.pdf).

## Resultados

**Red.** CNT tiene dos sitios LTE en El Valle, los dos a 700 MHz. El análisis usa los azimuts que CNT declaró en sus formularios RFE-1A:

| Sitio | Azimuts | Formulario | Cell ID en el formulario |
|---|---|---|---|
| S1913 | 30/130/230° | Diciembre de 2020 | Los actuales |
| S1391 | 10/95/240° | Febrero de 2020 | Los anteriores |

**Comparación A** (validación cruzada por bloques de 1 km, con intervalos del 95 %):

| | CNT, 700 MHz | Claro, 850 MHz |
|---|---|---|
| Kappa de nivel | 0,53 [0,44; 0,61] | 0,40 [0,31; 0,48] |
| Coincidencia de nivel | 66,7 % [60,0; 72,9] | 58,8 % [52,2; 65,0] |
| Coincidencia de cobertura | 86,0 % [82,2; 89,3] | 78,1 % [72,7; 83,3] |

La configuración de ITM elegida es la misma que en Claro (ajustada, sin diagrama vertical), con 44 dB de pérdida fija en lugar de 46.

**Comparación B:**

| | Sesión 2 | Sesión 3 | Sesión 4 | Sesión 5 |
|---|---|---|---|---|
| Sitios nuevos | 2 | 3 | 3 | 2 |
| Con cobertura (A: 64,9 %) | 76,4 % | 77,4 % | 82,2 % | 66,5 % |
| Área que sube de nivel (km²) | 9,9 | 10,3 | 13,5 | 1,3 |
| Área que sube, por sitio (km²) | 4,9 | 3,4 | 4,5 | 0,7 |

El orden por área que sube es **4 > 3 > 2 > 5**, con las sesiones 3 y 2 muy cerca. Por sitio nuevo es 2 > 4 > 3 > 5.

## Los azimuts de S1391

Vienen de un formulario de 2020 con los Cell ID anteriores. Tres indicios apuntan a que siguen vigentes, aunque solo CNT puede confirmarlo:

- El cambio de Cell ID es una renumeración: las 58 celdas de la zona declaradas con el anterior cambiaron igual, +6.
- S1391 no aparece en ninguno de los 77 formularios posteriores (solo falta el de junio de 2026), y CNT sí declara ahí los cambios de azimut de otros sitios.
- La zona de nivel alto que CNT declara alrededor del sitio tiene tres lóbulos, y la terna que mejor los explica (0/95/240°) está a 3° en promedio de la declarada.

Como comprobación, las dos comparaciones se repitieron con los azimuts que encuentra un barrido de 16 872 ternas y con unos genéricos:

| Azimuts de S1391 | A: kappa de nivel | A: coincidencia de cobertura | B: área que sube, sesiones 2 / 3 / 4 / 5 (km²) |
|---|---|---|---|
| **Declarados: 10/95/240°** | 0,53 | 86,0 % | 9,9 / 10,3 / 13,5 / 1,3 |
| Barrido: 100/195/315° | 0,53 | 85,9 % | 8,9 / 10,0 / 12,7 / 1,5 |
| Genéricos: 0/120/240° | 0,50 | 85,8 % | 9,6 / 10,7 / 13,7 / 1,4 |

Los dos órdenes de las sesiones son iguales con los tres juegos, y el de área que sube se mantiene en el 99,4 % de las 16 872 ternas. La conclusión no depende de los azimuts de S1391.

Los azimuts del barrido son un ajuste, **no los de las antenas**: en S1913, el sitio de control, el barrido se equivoca en 58° por sector, más que una terna al azar (38°).

## Contenido

| Carpeta | Qué tiene |
|---|---|
| `datos/` | `rfe1a_cnt.csv`: celdas LTE de la zona en los 86 formularios RFE-1A de CNT |
| `scripts/` | El análisis, en el orden de abajo. `comun_cnt.py` tiene rutas, constantes y funciones comunes, y `figuras_cnt.py`, las figuras |
| `resultados/red/` | Azimuts encontrados en los formularios y sectores de cada escenario |
| `resultados/perdidas/` | Pérdida ITM de cada sitio a cada punto, por configuración |
| `resultados/configuracion/` | Las seis configuraciones de ITM y la elegida, con su pérdida fija |
| `resultados/comparacion_A/`, `comparacion_B/` | Métricas, intervalos, cobertura y capas `.gpkg`. `rfe2020` es el mapa del análisis; `barrido` y `generico`, las comprobaciones |
| `resultados/barrido/` | Comprobación de los azimuts de S1391: kappa de cada terna, prueba con S1913 y lóbulos |
| `resultados/estabilidad/`, `red_completa/` | Sensibilidad y extensión a los 55 sitios de CNT de la zona |
| `reporte/figuras/` | Figuras del reporte |

## Cómo repetirlo

Desde la raíz del repositorio. Los diez primeros usan el entorno del pipeline:

```powershell
$py = "Metodologia\pipeline\.venv\Scripts\python.exe"
$s = "Analisis de Resultados\Operadoras\CNT\scripts"
& $py $s\extraer_rfe.py          # unos 10 min; se puede omitir si ya existe datos\rfe1a_cnt.csv
& $py $s\definir_escenarios.py
& $py $s\perdidas.py             # unos 4 min
& $py $s\configuracion.py
& $py $s\barrido.py
& $py $s\lobulos.py
& $py $s\comparacion_A.py
& $py $s\comparacion_B.py
& $py $s\estabilidad_cnt.py
& $py $s\red_completa.py         # unos 5 min la primera vez
python $s\reporte_cnt.py         # figuras y PDF; necesita geopandas, matplotlib, openpyxl y reportlab
```

La grilla, la herramienta ITM y las funciones comunes a las tres operadoras están en `Analisis de Resultados/` ([README](../../README.md)). El reporte lee también los resultados de Claro, para compararlos.

## Supuestos y límites

- Los sitios recomendados llevan la configuración de los dos sitios actuales: 15,2 dBi, 30 m, 45,3 dBm y azimuts 0/120/240°.
- El mapa simulado casi no tiene nivel alto (1,2 % de El Valle frente al 11,8 % declarado) y cubre menos (64,9 % frente al 76,4 %).
- La cobertura declarada de CNT es de enero de 2025 y el catastro, de junio de 2026.
- 17 sitios AWS fuera de El Valle no tienen azimut en ningún formulario. No hizo falta buscarlos: aun radiando al máximo en todas las direcciones, no cambian el nivel de ningún punto de la parroquia.
- El acuerdo entre Python y Radio Mobile se comprobó con Claro a 850 MHz, no con CNT a 700 MHz.
- No hay mediciones de campo: lo declarado es también el resultado de un modelo, el de CNT.
