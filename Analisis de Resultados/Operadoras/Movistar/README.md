# Movistar a 700 MHz en El Valle

Repite con la red de Movistar el análisis hecho para [Claro](../Claro/README.md) y [CNT](../CNT/README.md), solo con la herramienta en Python (ITM). La Comparación A simula la red actual y la compara con la cobertura que Movistar declara; los azimuts que Movistar no declara se buscan con un barrido, para que el mapa se parezca lo más posible a lo declarado. Con ese mapa y esa configuración, la Comparación B mide cuánto mejora la cobertura con los sitios recomendados para Movistar por las sesiones 2, 3, 4 y 5.

El reporte completo es [Reporte_Analisis_Movistar.pdf](Reporte_Analisis_Movistar.pdf).

## Resultados

**Red.** Movistar tiene tres sitios LTE en El Valle, los tres con 700 y 1900 MHz. Se usa 700 MHz, la única banda con una antena declarada en los tres. De cada sitio solo declara el azimut del sector A:

| Sitio | Sector A, declarado (RFE-1A de febrero de 2026) | Sectores B y C, del barrido |
|---|---|---|
| S2021 El Valle | 120° | 60° y 290° |
| S3017 Baguanchi | 60° | 260° y 340° |
| S3430 El Aguacate | 330° | 70° y 270° |

**Comparación A** (validación cruzada por bloques de 1 km, con intervalos del 95 %):

| | Movistar, 700 MHz | Claro, 850 MHz | CNT, 700 MHz |
|---|---|---|---|
| Kappa de nivel | 0,38 [0,31; 0,45] | 0,40 [0,31; 0,48] | 0,53 [0,44; 0,61] |
| Coincidencia de nivel | 58,9 % [53,4; 64,2] | 58,8 % [52,2; 65,0] | 66,7 % [60,0; 72,9] |
| Coincidencia de cobertura | 80,0 % [73,8; 85,3] | 78,1 % [72,7; 83,3] | 86,0 % [82,2; 89,3] |

La configuración de ITM elegida es la ajustada en modo móvil, con 30 dB de pérdida fija. Python cubre el 68,6 % de la parroquia y Movistar declara el 67,5 %.

**Comparación B:**

| | Sesión 2 | Sesión 3 | Sesión 4 | Sesión 5 |
|---|---|---|---|---|
| Sitios nuevos | 3 | 2 | 4 | 1 |
| Con cobertura (A: 68,6 %) | 87,8 % | 84,0 % | 89,7 % | 73,0 % |
| Área que sube de nivel (km²) | 14,7 | 10,9 | 15,3 | 5,9 |
| Área que sube, por sitio (km²) | 4,9 | 5,4 | 3,8 | 5,9 |

El orden por área que sube es **4 > 2 > 3 > 5**, con las sesiones 4 y 2 muy cerca. Es también el orden por número de sitios: las cuatro sesiones recomiendan casi los mismos lugares (Cochapamba, San Miguel, Pucacruz y Paredones), y la 4 usa los cuatro, la 2 tres, la 3 dos y la 5 uno. Por sitio nuevo el orden es 5 > 3 > 2 > 4.

## Los azimuts del barrido

Con el sector A fijo, se probaron los otros seis azimuts a la vez cada 10°: 6 859 000 combinaciones, cada una con las pérdidas de 0 a 100 dB y con las seis configuraciones de ITM.

Son un ajuste, **no los azimuts de las antenas**. Con CNT, que sí tiene azimuts declarados con qué comparar, un barrido como este se equivocó en 35° y 58° por sector, y unos azimuts al azar se equivocan en 37° y 38°. Los reales solo los puede dar Movistar.

El orden de las sesiones no depende de ellos: es el mismo con 20 000 combinaciones tomadas al azar. Los km² sí. Con las combinaciones que lo declarado no permite descartar, el área que sube iría de 11,2 a 15,8 km² en la sesión 2, de 8,0 a 11,8 en la 3, de 12,0 a 16,5 en la 4 y de 3,3 a 6,6 en la 5.

## Con los sitios de fuera

La comparación principal usa solo los tres sitios de dentro, como con Claro y CNT. Como extensión se agregan S148 Turi, el de fuera que más llega (a 110 m del límite, alcanza el 52 % de la parroquia), y toda la red de la zona, sin repetir el barrido:

| Red | A: kappa de nivel | A: coincidencia de cobertura | B: área que sube, sesiones 2 / 3 / 4 / 5 (km²) |
|---|---|---|---|
| **Los tres sitios de El Valle** | 0,38 | 80,0 % | 14,7 / 10,9 / 15,3 / 5,9 |
| Los tres y S148 Turi | 0,40 | 81,8 % | 12,1 / 7,5 / 12,7 / 3,8 |
| Red completa (123 sitios) | 0,30 | 78,2 % | 8,5 / 4,7 / 9,0 / 3,1 |

La mejora es menor, porque los vecinos ya cubren una parte, pero el orden es el mismo.

## Contenido

| Carpeta | Qué tiene |
|---|---|
| `datos/` | `rfe1a_movistar.csv`: celdas de la zona en los 80 formularios RFE-1A de Movistar. `tres_sectores.csv`: sitios del país con los tres azimuts declarados |
| `scripts/` | El análisis, en el orden de abajo. `comun_movistar.py` tiene rutas, constantes y funciones comunes, y `figuras_movistar.py`, las figuras |
| `resultados/red/` | Azimuts encontrados en los formularios y sectores de cada escenario |
| `resultados/perdidas/` | Pérdida ITM de cada sitio a cada punto, por configuración |
| `resultados/barrido/` | Azimuts y pérdida que gana con cada configuración, la elegida, y las 20 000 combinaciones al azar |
| `resultados/comparacion_A/`, `comparacion_B/` | Métricas, intervalos, cobertura y capas `.gpkg` |
| `resultados/estabilidad/`, `red_completa/` | Sensibilidad y extensión a los sitios de fuera |
| `reporte/figuras/` | Figuras del reporte |

## Cómo repetirlo

Desde la raíz del repositorio. Los ocho primeros usan el entorno del pipeline:

```powershell
$py = "Metodologia\pipeline\.venv\Scripts\python.exe"
$s = "Analisis de Resultados\Operadoras\Movistar\scripts"
& $py $s\extraer_rfe.py              # se puede omitir si ya existe datos\rfe1a_movistar.csv
& $py $s\definir_escenarios.py
& $py $s\perdidas.py
& $py $s\barrido.py                  # unos 15 min
& $py $s\comparacion_A.py
& $py $s\comparacion_B.py
& $py $s\estabilidad_movistar.py     # unos 3 min
& $py $s\red_completa.py
python $s\reporte_movistar.py        # figuras y PDF; necesita geopandas, matplotlib y reportlab
```

La grilla, la herramienta ITM y las funciones comunes a las tres operadoras están en `Analisis de Resultados/` ([README](../../README.md)). El reporte lee también los resultados de Claro y CNT, para compararlos.

## Supuestos y límites

- En los sectores B y C se supusieron la ganancia, la altura y la potencia del A, el único declarado.
- Los sitios recomendados llevan la configuración típica de Movistar en El Valle: 15,3 dBi, 24 m, 44,8 dBm y azimuts 0/120/240°.
- En los tres sitios, uno de los azimuts del barrido queda a menos de 30° de la dirección de S148 Turi, que no está en la comparación principal. Es posible que así compense su señal.
- S148 Turi se simula con la cota del catastro (2832 m). Sus coordenadas caen en la ladera, 40 m más abajo, y desde ahí el cerro le taparía El Valle.
- En la red completa, los sectores de fuera sin azimut declarado llevan uno supuesto. El orden de las sesiones es el mismo si se quitan y si radian su máximo en todas las direcciones.
- El acuerdo entre Python y Radio Mobile se comprobó con Claro a 850 MHz, no con Movistar a 700 MHz.
- No hay mediciones de campo: lo declarado es también el resultado de un modelo, el de Movistar.
