# Periurbanas: Paccha y Nulti

Simula la cobertura que darían, por sí solos, los sitios que el modelo final (sesión 3) recomienda en Paccha y en Nulti, antes y después de la compartición de infraestructura. Sirve para ver el modelo de recomendación funcionar en parroquias distintas de El Valle.

A diferencia de El Valle, **no se simula la red actual**: cada parroquia se toma como si no tuviera cobertura. Por eso no hay comparación con lo declarado ni recalibración, y los indicadores miden la cobertura propia de los sitios, no la mejora sobre la red existente.

## Método

- **Grilla:** una por parroquia, con el diseño de la de El Valle: 100 × 100 puntos cada 150 m, centrada en el centro del rectángulo que encierra la parroquia. Los indicadores usan solo los puntos dentro del límite.
- **Simulación:** la herramienta en Python (`herramienta_itm/`) con el relieve Copernicus GLO-30. Cada operadora usa la banda, la configuración de ITM, la pérdida fija y la antena típica que tiene en El Valle, las de `Comparticion/scripts/comparticion.py` (`OPS`). Los sitios llevan tres sectores a 0, 120 y 240°.
- **Sitios:** los recomendados a la operadora en la parroquia y los recomendados a otra operadora que pasan el filtro del modelo para ella (déficit propio en al menos la mitad de la celda y más de 1 km a sus radiobases). Un sitio a menos de 1,5 km de otro ya elegido se toma como el mismo.
- **Compartición:** las reglas de El Valle. Se consideran estructuras de otra operadora, sin radiobase de la operadora y a más de 1 km de todas las suyas, a menos de 1,5 km del sitio. La estructura lo sustituye si el área con cobertura de la parroquia no disminuye; si varias cumplen, gana la de mayor área. Sin red actual, el área con cobertura ocupa el lugar del área que sube de nivel.
- **Áreas:** 0,0225 km² por punto (150 × 150 m), el valor correcto. Las de El Valle usan 0,0222 km².

| Operadora | Banda (MHz simulados) | Configuración de ITM | Pérdida fija | Antena de los sitios |
|---|---|---|---|---|
| Claro | 850 MHz (881,5) | Como Radio Mobile, sin diagrama vertical | 46 dB | 16 dBi, 25 m, 43 dBm |
| CNT | 700 MHz (780,5) | Como Radio Mobile, sin diagrama vertical | 44 dB | 15,2 dBi, 30 m, 45,3 dBm |
| Movistar | 700 MHz (780,5) | Como Radio Mobile, en modo móvil | 30 dB | 15,3 dBi, 24 m, 44,8 dBm |

## Resultados

Cobertura con la compartición, dentro de cada parroquia.

| | Paccha: Claro | Paccha: CNT | Paccha: Movistar | Nulti: Claro | Nulti: CNT | Nulti: Movistar |
|---|---|---|---|---|---|---|
| Sitios | 2 (de CNT y Movistar) | 2 (1 propio y 1 de Movistar) | 2 propios | 0 | 1 propio | 1 propio |
| Con cobertura (%) | 39,6 | 41,8 | 47,3 | — | 27,8 | 34,2 |
| Con cobertura (km²) | 10,06 | 10,60 | 12,01 | — | 7,60 | 9,34 |
| Nivel medio o mejor (%) | 21,2 | 31,2 | 39,9 | — | 14,0 | 25,6 |
| Cobertura por sitio (km²) | 5,03 | 5,30 | 6,01 | — | 7,60 | 9,34 |

- **Paccha** (25,38 km² en la grilla): los sitios son La Playa (13743), Reina Del Cisne (13842) y Naranjos (12383).
  - Claro recibe La Playa, de CNT, y Reina Del Cisne, de Movistar. Naranjos también pasa su filtro, pero está a 1171 m de La Playa.
  - CNT recibe además Reina Del Cisne, de Movistar.
  - Ninguna estructura mantiene la cobertura. La única candidata, Baguanchi (S3017/S1913) para Claro, la bajaría de 10,06 a 9,04 km².
- **Nulti** (27,32 km² en la grilla):
  - CNT y Movistar tienen cada una un sitio propio en Allpayacu (8239 y 8461, a 100 m entre sí). Los dos pasan a la torre de Claro S3624 (Chaullabamba 2), con lo que la cobertura sube de 5,87 a 7,60 km² en CNT y de 7,58 a 9,34 km² en Movistar.
  - Claro no recibe sitios: Allpayacu no pasa su filtro (0 % de déficit y una radiobase propia a 320 m).

Los reportes completos son [Reporte_Paccha.pdf](Paccha/Reporte_Paccha.pdf) y [Reporte_Nulti.pdf](Nulti/Reporte_Nulti.pdf).

## Carpetas

```
Periurbanas/
├── scripts/
│   ├── periurbana.py           grilla, sitios, simulación, compartición e indicadores
│   └── reporte_periurbana.py   figuras y reporte en PDF
└── <Paccha | Nulti>/
    ├── grilla.csv              puntos de la grilla y si están dentro de la parroquia
    ├── resumen.csv             indicadores por operadora, antes y después de la compartición
    ├── Reporte_<parroquia>.pdf
    ├── reporte/figuras/        fig01_recomendados y, si hay compartición, fig02_comparticion
    └── <Claro | CNT | Movistar>/resultados/
        ├── sitios_de_otras.csv       sitios de otras operadoras: filtro y si se agregan
        ├── sitios_recomendados.csv   sitios simulados, antes de la compartición
        ├── candidatas.csv            estructuras a menos de 1,5 km y si sustituyen al sitio
        ├── sustituciones.csv         estructuras que se usan
        ├── sitios_final.csv          sitios con la compartición
        └── puntos.gpkg               RSRP y nivel en cada punto, antes y después
```

Claro en Nulti no tiene sitios, así que su carpeta solo trae `sitios_de_otras.csv`.

## Cómo repetirlo

Desde la raíz del repositorio. La simulación usa el entorno del pipeline. El reporte usa el Python del sistema, porque el entorno del pipeline no tiene reportlab.

```powershell
Metodologia\pipeline\.venv\Scripts\python.exe "Analisis de Resultados\Periurbanas\scripts\periurbana.py" Paccha
```

```powershell
python "Analisis de Resultados\Periurbanas\scripts\reporte_periurbana.py" Paccha
```

Con Nulti, lo mismo. Cada parroquia tarda unos segundos.

## Supuestos

- La red actual no se simula. El modelo eligió los sitios con el déficit de la cobertura declarada, que incluye las radiobases vecinas, así que la cobertura es la propia de los sitios y no la mejora real.
- La configuración de ITM y la pérdida fija son las calibradas en El Valle para cada operadora, y se suponen válidas aquí.
- Los sitios y las estructuras usan la antena típica de la operadora en El Valle, sin inclinación.
- No hay mediciones de campo.
