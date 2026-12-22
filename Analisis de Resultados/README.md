# Análisis de resultados

Compara la cobertura LTE de Claro, CNT y Movistar en El Valle. Con cada operadora se hacen dos comparaciones:

- **Comparación A:** la cobertura que declara la operadora frente a la que se simula con su red actual.
- **Comparación B:** cuánto mejora la cobertura simulada al agregar los sitios recomendados para esa operadora por las sesiones 2, 3, 4 y 5.

## Carpetas

```
Analisis de Resultados/
├── scripts/                    lo común a las tres operadoras
│   ├── comun.py                escenarios, configuraciones de ITM, métricas, calibración y bloques
│   ├── figuras_comun.py        estilo y piezas de mapa de las figuras
│   ├── reporte_comun.py        estilos y piezas de los PDF
│   └── crear_grilla.py         crea datos/grilla.csv
├── herramienta_itm/scripts/    cobertura_itm.py, la herramienta en Python, y lib/itm.dll
├── datos/grilla.csv            los 10 000 puntos en que se evalúan todos los mapas
├── Operadoras/
│   ├── Claro/                  850 MHz, con Radio Mobile y Python
│   ├── CNT/                    700 MHz, con Python
│   └── Movistar/               700 MHz, con Python
└── Periurbanas/
    ├── Nulti/                  cobertura de los sitios recomendados, sin red actual (README de Periurbanas)
    └── Paccha/                 lo mismo
```

Cada operadora tiene su README, su reporte en PDF, sus `scripts/`, sus `resultados/` y las figuras en `reporte/figuras/`. Claro tiene además `radiomobile/`, con las redes y las coberturas de Radio Mobile. CNT y Movistar tienen `datos/`, con lo extraído de sus formularios RFE-1A.

Las tres operadoras usan `scripts/`, `herramienta_itm/` y `datos/`: un cambio ahí afecta a todas.

## Resultados

| | [Claro](Operadoras/Claro/README.md), 850 MHz | [CNT](Operadoras/CNT/README.md), 700 MHz | [Movistar](Operadoras/Movistar/README.md), 700 MHz |
|---|---|---|---|
| Sitios simulados en El Valle | 3 | 2 | 3 |
| A: kappa de nivel | 0,40 [0,31; 0,48] | 0,53 [0,44; 0,61] | 0,38 [0,31; 0,45] |
| A: coincidencia de cobertura | 78,1 % | 86,0 % | 80,0 % |
| B: sitios nuevos, sesiones 2 / 3 / 4 / 5 | 3 / 5 / 4 / 3 | 2 / 3 / 3 / 2 | 3 / 2 / 4 / 1 |
| B: área que sube de nivel, sesiones 2 / 3 / 4 / 5 (km²) | 7,0 / 13,1 / 10,5 / 5,9 | 9,9 / 10,3 / 13,5 / 1,3 | 14,7 / 10,9 / 15,3 / 5,9 |
| B: orden de las sesiones por esa área | 3 > 4 > 2 > 5 | 4 > 3 > 2 > 5 | 4 > 2 > 3 > 5 |
| Reporte | [PDF](Operadoras/Claro/Reporte_Analisis_Claro.pdf) | [PDF](Operadoras/CNT/Reporte_Analisis_CNT.pdf) | [PDF](Operadoras/Movistar/Reporte_Analisis_Movistar.pdf) |

Son los resultados de la herramienta en Python, la única que se usó con las tres. Con Radio Mobile, en Claro, el kappa es 0,435, la coincidencia de cobertura es 79,6 % y el orden de las sesiones es el mismo.

## Cómo repetirlo

Los comandos están en el README de cada operadora y se ejecutan desde la raíz del repositorio. El orden es Claro, CNT y Movistar, porque el reporte de CNT se compara con los resultados de Claro, y el de Movistar, con los de las otras dos.

`datos/grilla.csv` ya está creado. Si se borra, hay que volver a crearlo antes de lo demás:

```powershell
Metodologia\pipeline\.venv\Scripts\python.exe "Analisis de Resultados\scripts\crear_grilla.py"
```

## Qué se usa de `Metodologia`

Los scripts leen de ahí y no modifican nada. Para repetir el análisis hacen falta estas carpetas:

| Carpeta de `Metodologia` | Qué se usa |
|---|---|
| `pipeline/00_preparacion` | Radiobases, cobertura declarada y las funciones que leen los formularios de Claro |
| `pipeline/sesion_2…` a `sesion_5…` | `salidas/sitios_recomendados_<operadora>.csv` |
| `Ubicaciones de Radiobase` | Formularios de las tres operadoras |
| `Topografia Periurbana` | Límites de las parroquias |
| `RadioMobile` | Relieve, mapa, antena, plantilla de las redes y la cobertura de la que sale la grilla |

## El análisis de Claro a 700 MHz

Ya no está en esta carpeta. Lo reemplaza el de 850 MHz, que incluye los tres sitios de Claro en El Valle: S3825 no tiene 700 MHz. Queda en el historial de git, en la carpeta `AnalisisResultados` del commit `49ddc50`.
