# Desarrollo de un modelo predictivo basado en inteligencia artificial para recomendar ubicaciones de nuevas estaciones base en zonas con deficiencia de cobertura 4G (LTE)

**Universidad de Cuenca** — Facultad de Ingeniería
**Carrera de Ingeniería en Telecomunicaciones**

Trabajo de Integración Curricular previo a la obtención del título de **Ingeniero en Telecomunicaciones**.

🌐 **Resultados en línea:** [tesisucuenca.com](https://tesisucuenca.com)

## Autores

- **Freddy Eduardo López Padilla**
- **Tyrone Miguel Novillo Bravo**

**Director:** Santiago Renán González Martínez — Universidad de Cuenca
**Cotutor institucional:** Esteban Andrade — Agencia de Regulación y Control de las Telecomunicaciones (ARCOTEL)

Cuenca, Ecuador — 2026

## Descripción

Las parroquias periurbanas de Cuenca tienen zonas con deficiencia de cobertura 4G (LTE). Este
proyecto desarrolla un modelo de **Random Forest** que recomienda ubicaciones para nuevas
estaciones base, con la parroquia **El Valle** como caso de estudio.

En resumen:

1. **Datos.** Se integran en una base geoespacial (EPSG:32717) los mapas de cobertura y las
   radiobases que **Claro, Tigo y CNT** declaran a ARCOTEL, junto con la población, los puntos de
   interés, la hidrografía y el relieve de las 11 parroquias periurbanas.
2. **Modelo.** El territorio se divide en celdas de 100 m descritas con 21 variables, y un ensamble
   de Random Forest aprende de la ubicación de las radiobases existentes. Se evalúa con validación
   espacial por bloques.
3. **Recomendación.** Las celdas con mayor probabilidad y sin cobertura útil se convierten en sitios
   recomendados para cada operadora.
4. **Evaluación.** La cobertura de los sitios recomendados se simula con el modelo de
   **Longley-Rice (ITM)**, calibrado con la cobertura declarada.

### Resultados principales

- AUC de **0,776** en zonas no usadas para entrenar; el **40,7 %** de las radiobases ocultas cae
  en el 10 % del territorio con mayor probabilidad.
- En la parroquia El Valle, con los sitios recomendados la cobertura 4G pasa de
  **61,4 a 82,7 %** en Claro, de **64,9 a 83,4 %** en CNT y de **68,6 a 85,2 %** en Tigo.

## Aplicación web de resultados

La carpeta [`cobertura-azuay/`](cobertura-azuay/README.md) contiene el sitio
[tesisucuenca.com](https://tesisucuenca.com), que presenta los **resultados en 4 pasos**:

1. **Hoy:** radiobases LTE actuales y cobertura declarada de Claro, Tigo y CNT.
2. **Modelo:** probabilidad que asigna el Random Forest a cada celda.
3. **Propuesta:** los 77 sitios recomendados en las parroquias periurbanas.
4. **Comparación:** cobertura actual frente a la cobertura con la propuesta, con una cortina
   deslizable.

Cada paso se puede ver en **Mapa 2D** (satelital) o en **Relieve 3D**. Al tocar una radiobase o un
sitio recomendado se abre su ficha con coordenadas geográficas, UTM 17 S y un enlace a Google Maps.
Al tocar una parroquia se ve su cobertura 4G útil hoy y con la propuesta.

Está hecha con Flask + Gunicorn y se despliega con Docker en Dokploy cada vez que se hace push a
`main`.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `Metodologia/` | Datos de entrada (radiobases, cobertura, población, puntos de interés, topografía, zona de estudio) y el [`pipeline/`](Metodologia/pipeline/README.md) del modelo, organizado por sesiones de trabajo. |
| `Analisis_de_Resultados/` | Simulación de cobertura con ITM por operadora, calibración con la cobertura declarada y comparación antes/después de los sitios recomendados. |
| `AnalisisResultados/` | Versión anterior del análisis de cobertura (red completa y 850 MHz). |
| `cobertura-azuay/` | Aplicación web de resultados ([tesisucuenca.com](https://tesisucuenca.com)). |
| `Marco teorico/`, `Estado del arte/` | Material bibliográfico de referencia. |
| `Documentos/` | Documentación administrativa del trabajo (denuncia del tema y diagramas). |

Los datos geográficos pesados (shapefiles de cobertura, DEM y entornos virtuales de Python) **no
se versionan** (ver `.gitignore`).

## Reproducir el modelo

Requiere Python 3.11. Desde `Metodologia/pipeline/`:

```bash
python -m venv .venv
.venv/Scripts/activate        # en Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

El dataset se construye con `00_preparacion/scripts/construir_dataset_periurbano.py`. El modelo
final es el de `sesion_3_fuera_de_bloque/`; cada sesión tiene sus `scripts/` y sus `salidas/`.

---

*Repositorio académico — Universidad de Cuenca, Carrera de Ingeniería en Telecomunicaciones, en
colaboración con ARCOTEL.*
