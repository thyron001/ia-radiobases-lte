# Desarrollo de un modelo predictivo basado en inteligencia artificial para recomendar ubicaciones de nuevas estaciones base en zonas con deficiencia de cobertura 4G (LTE)

**Universidad de Cuenca** — Facultad de Ingeniería
**Carrera de Ingeniería en Telecomunicaciones**

Trabajo de titulación previo a la obtención del título de **Ingeniero en Telecomunicaciones**.

## Autores

- **Freddy Eduardo López Padilla**
- **Tyrone Miguel Novillo Bravo**

**Director:** Santiago Renán González Martínez

Cuenca, Ecuador — 2026

## Descripción

Este repositorio contiene el trabajo de titulación (TIC) cuyo objetivo es desarrollar un
modelo predictivo basado en inteligencia artificial (Random Forest) que recomiende
ubicaciones óptimas para nuevas estaciones base LTE en zonas con deficiencia de
cobertura 4G, tomando como caso de estudio la parroquia El Valle (Cuenca, Azuay).

El proyecto se apoya en los shapefiles oficiales de cobertura de los operadores
**CONECEL (Claro)** y **OTECEL (Movistar)** publicados por ARCOTEL, e incluye además una
aplicación web interactiva para visualizar la cobertura móvil de la provincia del Azuay.

## Estructura del repositorio

| Carpeta / archivo | Contenido |
|---|---|
| `Memoria/` | Memoria del trabajo de titulación en LaTeX (`TFG.tex`, 6 capítulos, plantilla TTI-UCUE con bibliografía IEEEtran y glosario de acrónimos). |
| `cobertura-azuay/` | Aplicación web de cobertura móvil del Azuay (Flask + PMTiles + MapLibre, desplegable con Docker/Dokploy). Tiene su propio [README](cobertura-azuay/README.md). |
| `Documentos/` | Documentación administrativa: denuncia/propuesta del tema, oficios a ARCOTEL. |
| `Bibliografía/` | Material bibliográfico de referencia organizado por tema. |
| `Ejemplo de Memoria/` | Memoria de ejemplo usada como referencia de formato. |
| `Sandboxes/` | Espacios de trabajo personales de cada autor. |
| `Cobertura/`, `UIC/` | Datos geográficos pesados (shapefiles de cobertura, EPSG:32717). **No se versionan** (ver `.gitignore`). |

## Compilación de la memoria

La memoria se compila con una distribución LaTeX (probado con **MiKTeX**), desde la
carpeta `Memoria/`:

```bash
pdflatex TFG.tex
bibtex TFG
makeglossaries-lite TFG
pdflatex TFG.tex
pdflatex TFG.tex
```

El resultado es `Memoria/TFG.pdf` (no versionado).

## Aplicación de cobertura

La carpeta [`cobertura-azuay/`](cobertura-azuay/README.md) contiene una aplicación web que
muestra la cobertura 2G/3G/4G de Claro y Movistar sobre el Azuay: mapa interactivo por
operador y tecnología, comparador, ranking de cobertura por parroquia y recomendación del
mejor operador en un punto dado.

Además incluye dos páginas de planificación del propio trabajo de titulación:

- `/roadmap`: el diagrama metodológico con una explicación por bloque.
- `/cronograma`: ese mismo roadmap con fechas — plan día a día del 21 de septiembre al 6 de
  noviembre de 2026, con actividades, horas, entregables, hitos, riesgos y plan B.

---

*Repositorio académico — Universidad de Cuenca, Carrera de Ingeniería en Telecomunicaciones.*
