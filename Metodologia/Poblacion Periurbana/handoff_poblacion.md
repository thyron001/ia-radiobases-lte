# Handoff — Población por barrios de las parroquias periurbanas de Cuenca

## Contexto

Tesis (Universidad de Cuenca): modelo Random Forest para ubicar radiobases LTE en
parroquias rurales. El modelo se pensó solo para El Valle, pero ahí hay apenas 5
radiobases y no alcanzan como ejemplos positivos. Por eso el dataset se amplía a
**todas las parroquias periurbanas del cantón Cuenca**. El Valle queda como
parroquia de prueba.

La población es una variable clave del modelo. En `pipeline/scripts/construir_dataset_prueba.py`
la población de cada comunidad se reparte en su polígono de Voronoi y de ahí pasa a
celdas de 100 m. Por eso **cada barrio o comunidad necesita un punto (lat/lon) y una
población**. Sin coordenadas el dato no le sirve al pipeline.

Referencia de lo que ya existe para El Valle (no se toca, solo se imita su formato):
- `Metodologia/Poblacion El Valle/PDOT-EL-Valle_completo.pdf`: fuente (Tabla 4-51).
- `Metodologia/Poblacion El Valle/poblacion_comunidades.csv`: `N,Nombre,Latitud,Longitud`.
- `Metodologia/pipeline/datos/normalizado/poblacion_comunidades_pdot.csv`:
  `N,Nombre,Latitud,Longitud,area_ha,poblacion,densidad_hab_ha`.

## Parroquias

Las 10 periurbanas que se agregan: **Baños, Turi, Paccha, Nulti, Llacao, Ricaurte,
Sidcay, Sinincay, Sayausí, San Joaquín**. A **El Valle** solo se le agregan el factor
de crecimiento y la proyección, igual que a las demás.

## Objetivo

Para cada parroquia, obtener la **población por barrio o comunidad**, con estas tres
condiciones:
1. Es obligatoria para todas las parroquias. Ninguna puede quedar sin población por barrio.
2. Debe ser **lo más actualizada posible**.
3. Debe venir con un **índice o tasa de crecimiento** que permita llevarla a 2026.

## Fuentes (en orden de preferencia)

1. **PDOT parroquial vigente** de cada GAD parroquial. Hay que buscar la actualización
   más reciente (las de 2023–2027, posteriores al Censo 2022, son las ideales). En el
   diagnóstico del componente sociocultural o de asentamientos humanos suele haber una
   tabla de población por comunidad. Lugares donde buscar: la web del GAD parroquial,
   el Sistema Nacional de Información (sni.gob.ec / SIGAD) y la web del GAD Municipal
   de Cuenca.
2. **Censo de Población y Vivienda 2022 (INEC)**: población total por parroquia y, si se
   puede, por sector censal o manzana (REDATAM o cartografía censal). Es la fuente
   oficial más reciente y sirve para **ajustar** las cifras de los PDOT.
3. **Censo 2010 (INEC)**: población por parroquia, solo para calcular la tasa de crecimiento.
4. Instrumentos del Municipio de Cuenca (PUGS, planes parciales) u otros estudios con
   datos por barrio. Antes de usarlos hay que comprobar el año y la metodología.

No inventar ni interpolar cifras sin dejarlo registrado. Cada número debe poder
rastrearse hasta un documento, una página y una tabla.

## Método

1. **Población base por barrio**: la tabla del PDOT, con el año al que corresponde el dato
   (que no siempre es el año de publicación).
2. **Ajuste al Censo 2022**: si el dato del PDOT es anterior a 2022, escalar los barrios
   para que sumen el total parroquial del Censo 2022:
   `pob_2022_barrio = pob_pdot_barrio × (total_censo_2022 / suma_pdot)`.
   El factor de escala se anota.
3. **Tasa de crecimiento**: la geométrica intercensal por parroquia,
   `r = (P2022 / P2010)^(1/12) − 1`.
   Si existen proyecciones oficiales del INEC posteriores a 2022 por parroquia o por
   cantón, se registran también y se dice cuál se usa. Hay que revisar si los límites
   parroquiales cambiaron entre censos.
4. **Proyección a 2026**: `pob_2026 = pob_2022 × (1 + r)^4`.
5. **Coordenadas**: en este orden de preferencia:
   - mapas del propio PDOT (georreferenciando el centro poblado),
   - nodos OSM `place=neighbourhood|hamlet|village|locality`,
   - Nominatim.

   Hay que anotar el método de cada una y comprobar que el punto cae dentro de su
   parroquia (límites de OSM, `admin_level=8`).
6. **Plan B si un PDOT no tiene población por barrio**: agregar los sectores censales
   2022 a cada barrio (por cercanía o Voronoi) y marcar el dato como `estimado`. Otra
   opción es repartir el total parroquial según viviendas o edificaciones de OSM por
   barrio. Una parroquia nunca se queda sin dato, pero siempre se distingue el dato
   oficial del estimado.

## Organización de carpetas

```
Metodologia/Poblacion Periurbana/
├── README.md                     fuentes, método, tabla de estado por parroquia
├── handoff_poblacion.md          este archivo
├── fuentes/                      documentos descargados, sin modificar
│   ├── censo/                    tablas INEC 2010 y 2022 por parroquia
│   └── <parroquia>/              PDOT u otros documentos de esa parroquia
├── <Parroquia>/                  una carpeta por parroquia (Banos, Turi, Paccha, …)
│   ├── poblacion_barrios.csv     tabla final de esa parroquia
│   └── notas.md                  página/tabla de origen, problemas, decisiones
└── consolidado/
    ├── poblacion_barrios_periurbanas.csv   todas las parroquias juntas (incluye El Valle)
    ├── crecimiento_parroquias.csv          P2010, P2022, r, fuente, por parroquia
    └── poblacion_barrios_periurbanas.gpkg  mismos puntos, EPSG:32717, para QGIS
```

Los scripts van en `Metodologia/pipeline/scripts/` (por ejemplo
`extraer_poblacion_periurbana.py`) y siguen el estilo de los existentes:
- docstring con las fuentes y las salidas,
- rutas relativas con `Path(__file__)`,
- CSV en `utf-8-sig`,
- entorno en `Metodologia/pipeline/.venv`.

Los nombres de carpeta van sin tildes ni espacios (`Banos`, `Sayausi`, `San_Joaquin`).
La carpeta `Poblacion El Valle/` existente no se mueve, porque otros scripts la usan.

## Columnas de `poblacion_barrios.csv`

`parroquia, N, barrio, lat, lon, metodo_coord, area_ha, poblacion_fuente,
anio_fuente, fuente, pagina_tabla, factor_ajuste_2022, poblacion_2022,
tasa_crec_anual, poblacion_2026, tipo_dato (oficial|ajustado|estimado), notas`

## Está hecho cuando

- Las 11 parroquias (las 10 nuevas más El Valle) tienen `poblacion_barrios.csv` con
  población y coordenadas en todas sus filas.
- `crecimiento_parroquias.csv` tiene P2010, P2022 y r de las 11 parroquias.
- La suma de `poblacion_2022` de cada parroquia coincide con el Censo 2022 (±1 %).
- Todos los puntos caen dentro de su parroquia (comprobado con script).
- `README.md` tiene una tabla de estado por parroquia (fuente, año del dato, número de
  barrios, tipo de dato) y una lista de pendientes o dudas.
- Nada inventado: cada cifra tiene fuente, página y tabla, o está marcada como `estimado`
  con el método explicado.
