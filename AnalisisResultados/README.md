# Análisis de resultados — Comparación A y B

Se compara la cobertura LTE de Claro a 700 MHz en El Valle calculada con dos herramientas:

- **Radio Mobile** (`Metodologia/RadioMobile`, sin cambios: aquí solo se leen sus redes, grillas y sectores).
- **Python con ITM** (`herramienta_itm/`): copia modificada de
  `Metodologia/pipeline/sesion_6_cobertura_itm`, que queda intacta.

Cada herramienta entra con **su mejor versión**: Radio Mobile tal como está, y la configuración de Python
(de seis candidatas) con mayor kappa frente a lo declarado en la zona servida.

**Comparación A (escenario actual):** lo declarado por Claro frente a Radio Mobile y frente a Python, y las
dos herramientas entre sí. Cada una se calibra con la misma regla (la pérdida fija de 0–100 dB con mayor
kappa en la zona servida). Para decidir cuál se parece más a lo declarado se usan cinco métricas
(coincidencia de nivel, kappa, kappa ponderado, coincidencia de cobertura y Spearman) con validación cruzada
espacial en la zona servida e intervalos del 95 % por bootstrap de bloques, y una regla fijada de antemano.

**Comparación B (sitios recomendados):** cada herramienta compara su Escenario B con **su propio** Escenario A,
con su propia calibración. Después se comparan las dos mejoras (magnitud, orden de las sesiones y lugares que
mejoran). Lo declarado no entra en B, porque no existe para sitios que aún no se construyen.

**Estabilidad:** se repite la Comparación B con cientos de mapas de A de calidad distinta (las
configuraciones de Python, Radio Mobile y mapas degradados a propósito) para ver si el orden de las sesiones
se mantiene y si los resultados convergen a medida que el mapa se parece más a lo declarado.

El reporte completo, con tablas, figuras y mapas, es [`Reporte_Comparacion_A_B.pdf`](Reporte_Comparacion_A_B.pdf).

```
AnalisisResultados/
├── herramienta_itm/scripts/cobertura_itm.py   copia modificada de la herramienta en Python
├── herramienta_itm/scripts/lib/itm.dll        ITM de NTIA compilado
├── scripts/
│   ├── comun.py             rutas, zonas, configuraciones de Python y métricas
│   ├── simular_itm.py       A y los tres B con cada configuración de Python, en la grilla de Radio Mobile
│   ├── comparacion_A.py     elección de configuración, calibración, intervalos y Comparación A
│   ├── comparacion_B.py     Comparación B
│   ├── estabilidad.py       mapas degradados, curva de estabilidad y orden según la pérdida
│   ├── reporte_figuras.py   figuras (reporte/figuras/)
│   └── reporte_pdf.py       el PDF
├── resultados/
│   ├── simulaciones/itm_<configuración>/   cobertura_<A|S2|S3|S4>.csv, sectores_*.npz, parametros.json
│   ├── comparacion_A/       configuraciones_itm, calibracion, desplazamiento, resumen, niveles, intervalos,
│   │                        diferencias, veredicto, acuerdo, matrices/, puntos_A.gpkg
│   ├── comparacion_B/       resumen, herramientas, acuerdo_mejora, ranking, niveles, transiciones/, puntos_B.gpkg
│   └── estabilidad/         mapas.csv, tramos.csv, orden_por_perdida.csv
├── reporte/figuras/
└── Reporte_Comparacion_A_B.pdf
```

## Cómo repetirlo

Desde la raíz del repositorio. Los cuatro primeros con el entorno del pipeline y el último con un Python que
tenga reportlab (el del sistema):

```
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\scripts\simular_itm.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\scripts\comparacion_A.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\scripts\comparacion_B.py
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\scripts\estabilidad.py
python AnalisisResultados\scripts\reporte_pdf.py
```

## Cambios en la copia de la herramienta en Python

Para que calcule lo mismo que la red de Radio Mobile:

1. Receptores: los puntos de la grilla de Radio Mobile (`cobertura_A.txt`), no una malla propia.
2. Sectores: `unidades_A.csv` / `unidades_B.csv` de Radio Mobile.
3. Relieve: las mismas teselas `.hgt` de Radio Mobile (Copernicus GLO-30), bilineal, perfil cada 30 m.
4. Propagación: los parámetros del `.net` (780,5 MHz, polarización vertical, ε 15, σ 0,005, 301 N, clima 5,
   modo puntual con 50/50/70 %).
5. Potencia por subportadora (43 − 10·log₁₀ 600 dBm), 0,5 dB de pérdida de línea, receptor de 1,5 m y 0 dBi.
6. Diagrama 3GPP horizontal **y vertical** (el de `sector65.ant`).
7. **Corrección:** la DLL de NTIA recibe los porcentajes en 0–100; la original pasaba 0,5 (= 0,5 %), lo que
   daba menos pérdida que la mediana: unos 7 dB cerca de las torres y unos 49 dB en la mediana del Escenario A.
8. Configurable: clima, modo de variabilidad, porcentajes, diagrama vertical y el modo CR de la original, para
   simular varias configuraciones. La elegida es la parecida a la original, corregida: clima 2, modo móvil,
   mediana y sin diagrama vertical.
9. Un sitio fuera del relieve da un error claro en vez de fallar.

Se dejaron fuera de la copia los scripts de la calibración anterior de la sesión 6 (sobre toda la zona de
estudio), que no se usan aquí y siguen en `Metodologia/pipeline/sesion_6_cobertura_itm`.

## Resultados principales

| | Radio Mobile | Python (ITM), elegida |
|---|---|---|
| Pérdida calibrada | 33 dB | 40 dB |
| Kappa frente a lo declarado, zona servida (validación cruzada) | 0,36 [0,25; 0,46] | 0,40 [0,28; 0,51] |
| Coincidencia de cobertura (validación cruzada) | 89,8 % | 86,6 % |
| Área que sube de nivel: sesión 2 / 3 / 4 | 7,2 / 12,7 / 11,7 km² | 7,5 / 12,4 / 11,8 km² |
| Orden de las sesiones (área que sube) | 3 > 4 > 2 | 3 > 4 > 2 |

- **Comparación A:** Python acierta algo más el nivel y Radio Mobile acierta más dónde hay cobertura. Con la
  regla de decisión (bloques de 1 km), el veredicto es «sin diferencia demostrable».
- **Comparación B:** mismo orden en todos los indicadores; las zonas que mejoran coinciden con kappa de 0,77 a 0,78.
- **Estabilidad (428 mapas):** la sesión 2 queda última en todos. El orden 3 > 4 > 2 pasa del 84 % de los
  mapas con kappa ≤ 0,1 al 100 % con kappa > 0,35, y la dispersión del área que sube en la sesión 3 baja de
  2,3 a 0,6 km².
- **Zona de control:** El Valle fuera de la zona servida la cubren en lo declarado otros sitios de Claro (sobre
  todo S3825) que no están en el Escenario A, así que ahí se informa pero no se decide.
