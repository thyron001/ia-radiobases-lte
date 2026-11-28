# Red LTE completa de Claro

Repite la Comparación A, la Comparación B y la estabilidad de `AnalisisResultados`, pero con **todas las
celdas LTE de Claro** (todas las bandas y todos los sitios cuya señal puede llegar a la grilla común), y solo
con la herramienta en Python. El análisis con la red de 700 MHz (`AnalisisResultados/scripts`) no cambia.

La pregunta de la Comparación B pasa a ser cuánto mejora la **cobertura LTE total de Claro** en El Valle con
los sitios recomendados, no solo la de 700 MHz.

El reporte es [`Reporte_Red_Completa.pdf`](Reporte_Red_Completa.pdf).

## Red

- Fuentes oficiales de CONECEL (junio de 2026): `Formulario_RNE-1A_ESTRUCTURAS` (coordenadas),
  `SMA_RT_008_2` hoja LTE (celdas en operación) y `Formato_RFE-1A` (azimut, ganancia, altura y potencia
  de cada celda). Se leen con las funciones de `Metodologia/pipeline/00_preparacion/scripts/extraer_radiobases_lte.py`,
  sin modificarlo. Los datos de S1394, S2680 y S3825 coinciden con la página oficial de Notion.
- Sitios: los que están dentro de la grilla común o hasta 10 km fuera de ella.
- Escenarios B: la red completa más los sectores de los sitios recomendados, con la misma configuración que
  en Radio Mobile (700 MHz, 3 sectores, 16 dBi, 25 m, 43 dBm).

## Supuestos

- Frecuencia: el centro del enlace de bajada de cada banda: 700 → 780,5 MHz (banda 28), 850 → 881,5 MHz
  (banda 5), AWS → 2132,5 MHz (banda 4), 1900 → 1960 MHz (banda 2).
- Ancho de banda: 10 MHz (600 subportadoras) en todas las bandas, porque el RFE-1A no lo informa.
- Propagación: la configuración de Python elegida con 700 MHz (clima 2, modo móvil, 50/50/50 %, sin
  diagrama vertical), diagrama horizontal 3GPP de 65° en todas las antenas.
- Calibración: pérdida fija de 0 a 100 dB con el mayor kappa de nivel, ahora en El Valle (con la red completa
  ya no faltan sitios ahí).

## Estructura

```
red_completa/
├── scripts/
│   ├── red.py               rutas, frecuencias y supuestos
│   ├── definir_red.py       celdas de A y de cada B
│   ├── simular_red.py       RSRP del mejor servidor (todas las bandas) en la grilla común
│   ├── comparar_red.py      Comparación A (red completa frente a 700 MHz) y Comparación B
│   ├── estabilidad_red.py   mapas degradados y orden según la pérdida
│   ├── figuras_red.py       figuras
│   └── reporte_red.py       el PDF
├── resultados/{red,simulaciones,comparacion_A,comparacion_B,estabilidad}/
├── reporte/figuras/
└── Reporte_Red_Completa.pdf
```

## Cómo repetirlo

Desde la raíz del repositorio, después de haber corrido `AnalisisResultados/scripts` (usa sus resultados de
700 MHz para comparar):

```
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\red_completa\scripts\definir_red.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\red_completa\scripts\simular_red.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\red_completa\scripts\comparar_red.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\red_completa\scripts\estabilidad_red.py
python AnalisisResultados\red_completa\scripts\reporte_red.py
```

## Resultados principales

| | Red completa (Python) | 700 MHz, Python | 700 MHz, Radio Mobile |
|---|---|---|---|
| Sitios / celdas en A | 106 / 1325 | 2 / 6 | 2 / 6 |
| Pérdida calibrada en El Valle | 54 dB | 51 dB | 45 dB |
| Kappa en El Valle (validación cruzada) | 0,33 | 0,39 | 0,43 |
| Coincidencia de cobertura en El Valle | 80,5 % | 75,3 % | 76,5 % |
| Spearman en El Valle | 0,71 | 0,64 | 0,65 |
| Área que sube de nivel: sesión 2 / 3 / 4 | 2,4 / 6,4 / 5,8 km² | 7,5 / 12,4 / 11,8 km² | 7,2 / 12,7 / 11,7 km² |

- **La red completa no se parece más a lo declarado.** En El Valle no hay diferencia demostrable con los
  mapas de 700 MHz (Radio Mobile gana en kappa) y en la zona servida empeora. Los sitios altos y lejanos,
  como S340 en Turi, llenan de señal zonas que Claro declara débiles: la diferencia de señal entre lo
  declarado en alta y sin cobertura baja de 61 a 28 dB, y una pérdida fija ya no separa los niveles.
  Haría falta una calibración que dependa de la distancia o del entorno.
- **La mejora de la cobertura LTE total** es más o menos la mitad de la de 700 MHz, con el orden S3 > S4 > S2.
- **Estabilidad (210 mapas degradados):** la sesión 2 queda última en el 99 %; la 3 supera a la 4 solo en el
  71 %, así que con la red completa no hay un ganador seguro entre ellas.
- **Celdas excluidas:** 27 sin datos en el RFE-1A y 2 de S2884 con 0 m de altura (probablemente interiores).

## Por qué no con Radio Mobile

- Una red de Radio Mobile tiene un solo rango de frecuencias: las cuatro bandas son cuatro redes por escenario
  y el mejor servidor entre bandas habría que combinarlo fuera.
- El `.net` que guarda la versión usada reserva 50 unidades; con un sector por unidad serían unos 28 archivos
  por escenario y unas 112 coberturas manuales.
- El mapa de 15 km no alcanza: 42 de los 106 sitios están fuera.
- La estabilidad usa más de 200 mapas.
- Python ya reprodujo a Radio Mobile con la red de 700 MHz (correlación 0,97, mismo orden, kappa de 0,77 a
  0,78 en las zonas que mejoran).
