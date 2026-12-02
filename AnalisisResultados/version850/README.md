# Análisis de cobertura LTE de Claro a 850 MHz en El Valle

Un solo análisis, con un solo reporte ([`Reporte_Analisis_850MHz.pdf`](Reporte_Analisis_850MHz.pdf)):

- **Escenario A:** los tres sitios de Claro en El Valle (S1394, S2680 y S3825) con sus celdas de **850 MHz**, la
  banda que tienen los tres (la de 700 MHz falta en S3825).
- **Escenarios B:** A más los sitios recomendados por las sesiones 2, 3 y 4, a 850 MHz.
- **Dos herramientas:** Radio Mobile y Python (copia modificada de la herramienta ITM de la sesión 6).
- **Comparación A:** lo declarado por Claro frente a Radio Mobile, lo declarado frente a Python y las dos
  herramientas entre sí, calibradas con la misma regla **en El Valle** (con los tres sitios ya no hay zona de
  control), con validación cruzada espacial, intervalos del 95 % y una regla de decisión fijada de antemano.
- **Comparación B:** cada herramienta compara su B con su propio A; después se comparan las dos mejoras.
- **Estabilidad:** la Comparación B con cientos de mapas de A de calidad distinta.
- **Extensión a la red completa:** todas las celdas LTE de Claro (todas las bandas, 106 sitios), solo con
  Python, comparada con los tres sitios a 850 MHz.

De `Metodologia/` solo se leen datos (formularios de CONECEL, sitios recomendados, cobertura declarada, límites,
relieve y la plantilla `.net`); no se modifica nada.

```
version850/
├── herramienta_itm/scripts/      cobertura_itm.py (a 881,5 MHz) y lib/itm.dll
├── radiomobile/                  una carpeta por escenario: unidades, red .net y cobertura exportada (.txt)
│   └── README.md                 pasos en Radio Mobile
├── scripts/
│   ├── comun.py                  rutas, zonas, configuraciones de Python y métricas
│   ├── definir_escenarios.py     grilla, red completa y unidades de A y B
│   ├── generar_redes_rm.py       redes .net de Radio Mobile a 850 MHz
│   ├── simular_itm.py            A y B con cada configuración de Python
│   ├── elegir_configuracion.py   la configuración de Python que más se parece a lo declarado
│   ├── comparacion_A.py          calibración, intervalos, veredicto y acuerdo entre herramientas
│   ├── comparacion_B.py          mejora de cada sesión con cada herramienta
│   ├── estabilidad.py            mapas degradados y orden según la pérdida
│   ├── red_simular.py            red completa (todas las bandas)
│   ├── red_comparar.py           Comparación A y B con la red completa
│   ├── red_estabilidad.py        estabilidad con la red completa
│   ├── figuras.py                figuras (reporte/figuras/)
│   └── reporte_pdf.py            el PDF
├── resultados/                   grilla.csv, red/, simulaciones/, comparacion_A/, comparacion_B/,
│                                 estabilidad/, red_completa/
├── reporte/figuras/
└── Reporte_Analisis_850MHz.pdf
```

## Cómo repetirlo

Desde la raíz del repositorio, con el entorno del pipeline:

```
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\definir_escenarios.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\generar_redes_rm.py
```

Luego las cuatro coberturas en Radio Mobile (`radiomobile/README.md`), y:

```
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\simular_itm.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\elegir_configuracion.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\comparacion_A.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\comparacion_B.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\estabilidad.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\red_simular.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\red_comparar.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\version850\scripts\red_estabilidad.py
python AnalisisResultados\version850\scripts\reporte_pdf.py
```

`simular_itm.py`, `elegir_configuracion.py` y `red_simular.py` no necesitan Radio Mobile. El último usa el Python
del sistema (tiene reportlab) y genera primero las figuras.

## Resultados principales

| | Radio Mobile | Python (elegida: ajustada, sin diagrama vertical) |
|---|---|---|
| Pérdida calibrada en El Valle | 46 dB | 46 dB |
| Kappa frente a lo declarado (validación cruzada) | 0,43 [0,35; 0,51] | 0,40 [0,31; 0,48] |
| Coincidencia de cobertura (validación cruzada) | 79,6 % | 78,1 % |
| Área que sube de nivel: sesión 2 / 3 / 4 | 4,0 / 10,0 / 8,2 km² | 4,3 / 9,8 / 8,2 km² |
| Orden de las sesiones (área que sube) | 3 > 4 > 2 | 3 > 4 > 2 |

- **Comparación A:** veredicto con bloques de 1 km: Radio Mobile se parece más a lo declarado (4 de 5 métricas),
  con una diferencia pequeña; las dos herramientas dan casi el mismo mapa (correlación 0,94, kappa 0,80).
- **Comparación B:** mismo orden en todos los indicadores; las zonas que mejoran coinciden con kappa de 0,75 a 0,77.
- **Estabilidad (428 mapas):** la sesión 2 queda última en casi todos y el orden 3 > 4 > 2 aparece en el 91 %.
- **Red completa (106 sitios, 1325 celdas):** no se parece más a lo declarado (kappa 0,34); la mejora es menor
  (2,3 / 5,7 / 5,4 km²) pero con el mismo orden 3 > 4 > 2.
- En El Valle, según Python, S3825 sirve el 44 % de la parroquia: por eso se usa 850 MHz y no 700 MHz.

## Supuestos

- Frecuencia: banda 5, 869–894 MHz (centro 881,5 MHz). Potencia por subportadora 43 − 10·log₁₀ 600 = 15,2 dBm,
  0,5 dB de pérdida de línea, receptor de 1,5 m y 0 dBi, antena 3GPP de 65°, sin inclinación.
- Sitios recomendados: 3 sectores a 0/120/240°, 16 dBi, 25 m, 43 dBm, 850 MHz.
- Calibración: pérdida fija de 0 a 100 dB con el mayor kappa de nivel frente a lo declarado en El Valle.
- Red completa: centro del enlace de bajada de cada banda y 10 MHz en todas (el RFE-1A no informa el ancho).
