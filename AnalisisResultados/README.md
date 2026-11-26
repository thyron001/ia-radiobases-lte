# Análisis de resultados — Comparación A y B

Se compara la cobertura LTE de Claro a 700 MHz en El Valle calculada con dos herramientas:

- **Radio Mobile** (`Metodologia/RadioMobile`, sin cambios: aquí solo se leen sus redes, grillas y sectores).
- **Python con ITM** (`herramienta_itm/`): copia modificada de
  `Metodologia/pipeline/sesion_6_cobertura_itm`, que queda intacta.

**Comparación A (escenario actual):** lo declarado por Claro frente a Radio Mobile y frente a Python, y las
dos herramientas entre sí. Aquí se calibra cada herramienta con la misma regla: la pérdida fija (0–60 dB) que
da el mayor kappa de nivel en la zona servida.

**Comparación B (sitios recomendados):** cada herramienta compara su Escenario B con **su propio** Escenario A,
con su propia calibración. Después se comparan las dos mejoras (magnitud, orden de las sesiones y lugares que
mejoran). Lo declarado no entra en B, porque no existe para sitios que aún no se construyen.

El reporte completo, con tablas, figuras y mapas, es [`Reporte_Comparacion_A_B.pdf`](Reporte_Comparacion_A_B.pdf).

```
AnalisisResultados/
├── herramienta_itm/scripts/cobertura_itm.py   copia modificada de la herramienta en Python
├── herramienta_itm/scripts/lib/itm.dll        ITM de NTIA compilado
├── scripts/
│   ├── comun.py             rutas, lectura de grillas, zonas, kappa
│   ├── simular_itm.py       A y los tres B con Python, en la grilla de Radio Mobile
│   ├── comparacion_A.py     calibración de las dos herramientas y Comparación A
│   ├── comparacion_B.py     Comparación B
│   ├── sensibilidad.py      configuraciones de Python y orden de las sesiones según la pérdida
│   ├── reporte_figuras.py   figuras (reporte/figuras/)
│   └── reporte_pdf.py       el PDF
├── resultados/
│   ├── simulaciones/        cobertura_<A|S2|S3|S4>_itm.csv, parametros_itm.json
│   ├── comparacion_A/       calibracion, desplazamiento, resumen, niveles, acuerdo, matrices/, puntos_A.gpkg
│   ├── comparacion_B/       resumen, herramientas, acuerdo_mejora, ranking, niveles, transiciones/, puntos_B.gpkg
│   └── sensibilidad/        configuraciones.csv, orden_por_perdida.csv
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
Metodologia\pipeline\.venv\Scripts\python.exe AnalisisResultados\scripts\sensibilidad.py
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
   daba unos 7 dB menos de pérdida que la mediana.
8. Un sitio fuera del relieve da un error claro en vez de fallar.

Se dejaron fuera de la copia los scripts de la calibración anterior de la sesión 6 (sobre toda la zona de
estudio), que no se usan aquí y siguen en `Metodologia/pipeline/sesion_6_cobertura_itm`.

## Resultados principales

| | Radio Mobile | Python (ITM) |
|---|---|---|
| Pérdida calibrada | 33 dB | 32 dB |
| Kappa frente a lo declarado, zona servida | 0,39 | 0,33 |
| Kappa frente a lo declarado, El Valle | 0,32 | 0,32 |
| Área que sube de nivel: sesión 2 / 3 / 4 | 7,2 / 12,7 / 11,7 km² | 6,8 / 11,8 / 11,2 km² |
| Orden de las sesiones (área que sube) | 3 > 4 > 2 | 3 > 4 > 2 |

Sin calibrar, Python frente a Radio Mobile: correlación 0,97, diferencia mediana −3,3 dB, 78 % de los puntos a
menos de 6 dB. En la Comparación B las zonas que mejoran coinciden con kappa de 0,76 a 0,78.

## Prueba de sensibilidad

- El orden de las sesiones (3 > 4 > 2) se mantiene con seis configuraciones de Python y con cualquier pérdida
  calibrada de 0 a 60 dB, en las dos herramientas.
- Clima, modo de variabilidad y porcentaje de situaciones solo cambian el nivel promedio, que la calibración
  compensa.
- El diagrama vertical de la antena, que se copió de Radio Mobile, aleja a Python de lo declarado: sin él, el
  kappa sube de 0,33 a 0,40 en la zona servida (Radio Mobile: 0,39) y de 0,32 a 0,33 en El Valle. Se mantuvo
  para que las dos herramientas sean comparables.
