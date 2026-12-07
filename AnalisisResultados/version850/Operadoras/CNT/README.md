# CNT a 700 MHz en El Valle

Repite con la red de CNT el análisis hecho para Claro en `version850`, solo con la herramienta en Python (ITM). Primero busca los azimuts que faltan comparando con lo declarado (Comparación A) y, con ese mapa y esa configuración, mide la mejora de los sitios recomendados para CNT (Comparación B).

El reporte completo es [Reporte_Analisis_CNT.pdf](Reporte_Analisis_CNT.pdf).

## Resultados

**Red.** CNT tiene dos sitios LTE en El Valle, ambos a 700 MHz. S1913 tiene azimuts declarados (30/130/230°). Las celdas actuales de S1391 no, y sus azimuts se buscaron con un barrido de 16 872 ternas.

**Comparación A** (validación cruzada por bloques de 1 km):

| Azimuts de S1391 | Kappa de nivel | Coincidencia de nivel | Coincidencia de cobertura |
|---|---|---|---|
| Barrido: 100/195/315° | 0,53 | 66,4 % | 85,9 % |
| Declarados en 2020: 10/95/240° | 0,53 | 66,7 % | 86,0 % |
| Genéricos: 0/120/240° | 0,50 | 64,7 % | 85,8 % |

Los azimuts del barrido son un ajuste, **no los azimuts físicos de las antenas**. CNT declaró los de S1391 en febrero de 2020 con otros Cell ID, y el barrido se aleja de ellos 35° en promedio (una terna al azar, 37°). En la prueba a ciegas con S1913 tampoco los encuentra.

**Comparación B** (mapa y configuración del barrido):

| | Sesión 2 | Sesión 3 | Sesión 4 | Sesión 5 |
|---|---|---|---|---|
| Sitios nuevos | 2 | 3 | 3 | 2 |
| Con cobertura (A: 64,9 %) | 76,4 % | 77,4 % | 82,3 % | 66,5 % |
| Área que sube de nivel (km²) | 8,9 | 10,0 | 12,7 | 1,5 |
| Área que sube, por sitio (km²) | 4,5 | 3,3 | 4,2 | 0,8 |

El orden por área que sube es **4 > 3 > 2 > 5**, y por sitio nuevo, 2 > 4 > 3 > 5. Son los mismos con los tres juegos de azimuts.

## Contenido

| Carpeta | Qué tiene |
|---|---|
| `datos/` | `rfe1a_cnt.csv`: celdas LTE de los 86 formularios RFE-1A de CNT |
| `scripts/` | El análisis, en el orden de abajo. `comun_cnt.py` tiene rutas, constantes y funciones comunes |
| `resultados/red/` | Azimuts encontrados en los formularios y sectores de cada escenario |
| `resultados/perdidas/` | Pérdida ITM de cada sitio a cada punto, por configuración |
| `resultados/barrido/` | Kappa de cada terna, terna elegida y comprobaciones |
| `resultados/comparacion_A/`, `comparacion_B/` | Métricas, intervalos, cobertura y capas `.gpkg` |
| `resultados/estabilidad/`, `red_completa/` | Sensibilidad y extensión a los 55 sitios de CNT de la zona |
| `reporte/figuras/` | Figuras del reporte |

## Cómo repetirlo

Desde la raíz del repositorio. Los nueve primeros usan el entorno del pipeline:

```powershell
$py = "Metodologia\pipeline\.venv\Scripts\python.exe"
$s = "AnalisisResultados\version850\Operadoras\CNT\scripts"
& $py $s\extraer_rfe.py          # unos 10 min; se puede omitir si ya existe datos\rfe1a_cnt.csv
& $py $s\definir_escenarios.py
& $py $s\perdidas.py             # unos 4 min
& $py $s\barrido.py
& $py $s\lobulos.py
& $py $s\comparacion_A.py
& $py $s\comparacion_B.py
& $py $s\estabilidad_cnt.py
& $py $s\red_completa.py
python $s\reporte_cnt.py         # figuras y PDF; necesita geopandas, matplotlib y reportlab
```

Los scripts leen la grilla, el relieve, la herramienta ITM y las funciones de métricas de `version850`, sin modificar nada allí.

## Supuestos y límites

- Los sitios recomendados llevan la configuración de los dos sitios actuales: 15,2 dBi, 30 m, 45,3 dBm y azimuts 0/120/240°.
- La ganancia, la altura y la potencia de S1391 vienen del formulario de 2020.
- La cobertura declarada de CNT es de enero de 2025 y el catastro, de junio de 2026.
- El mapa simulado casi no tiene nivel alto (1,1 % de El Valle frente al 11,8 % declarado) y cubre menos (64,9 % frente al 76,4 %).
- 17 sitios AWS fuera de El Valle no tienen azimut en ningún formulario. No se barrieron porque, aun radiando al máximo en todas las direcciones, no cambian el nivel de ningún punto de la parroquia.
- El acuerdo entre Python y Radio Mobile se comprobó con Claro a 850 MHz, no con CNT a 700 MHz.
