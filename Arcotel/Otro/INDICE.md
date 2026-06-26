# Índice de archivos ARCOTEL

Datos entregados por ARCOTEL para el TIC (recomendación de ubicaciones de nuevas radiobases LTE). Organizados **por operador**. Códigos de operador en Ecuador: **CONECEL S.A. = Claro**, **OTECEL S.A. = Movistar**, **CNT EP = CNT**.

> ⚠️ **Nota importante para la tesis:** el caso de estudio es **Movistar (OTECEL)**, pero casi todos estos datos son de **Claro** y **CNT**. La carpeta `OTECEL (Movistar)` está **vacía**: no llegó un dataset propio de radiobases de Movistar. Conviene gestionar esa información con ARCOTEL. El único archivo con datos relevantes de Movistar es el de estructuras multioperador (ver carpeta "Comun").

---

## Claro (CONECEL)

| Archivo | Qué es |
|---|---|
| `SMA-RT-008.2 - Radiobases en operacion (2G-3G-4G-5G) - T1 2026.xlsx` | **El archivo clave de radiobases.** Formulario SMA-RT-008.2: radiobases en operación, una hoja por tecnología (GSM/UMTS/**LTE**/NR). Incluye nombre de radiobase, banda, Cell ID, sector, portadoras y ubicación. 1er trimestre 2026. |
| `FO-CTDS-51 - Red de transporte (enlaces) - Enero 2026.xlsx` | Enlaces de la red de transporte (microondas/fibra). Enero 2026. |
| `SMA-IC-b-c - Sitios compartidos (comparticion de infraestructura) - 2S 2025.xlsx` | Reporte de infraestructura compartida (compartición de torres/sitios). II semestre 2025. |
| `Frecuencias esenciales y no esenciales (RFE-1A + RNE) - Enero 2026.zip` | Comprimido con formularios RFE-1A (radiobases), RNE-1A (estructuras), RNE-2A (antenas), RNE-3A (equipos), RNE-4A (enlaces). Enero 2026. |

## CNT EP

| Archivo | Qué es |
|---|---|
| `RFE-1A - Radiobases 4G (incrementos-modif-decrementos) - Mayo 2026.xlsx` | Reporte de radiobases 4G: hojas de incrementos, modificaciones y decrementos. Mayo 2026. |
| `Red de acceso (listado de elementos + diagramas RAN Ericsson-Huawei-Nokia).rar` | Listado de elementos de la red de acceso + diagramas RAN por fabricante (Ericsson, Huawei, Nokia). |
| `Diagramas de red (conmutacion + plataformas) - 2S 2025.rar` | Diagramas de conmutación y plataformas (archivos .vsd). II semestre 2025. |

## OTECEL (Movistar)

Vacía. **Falta el dataset de radiobases de Movistar**, que es el operador del caso de estudio.

## Comun (multioperador)

| Archivo | Qué es |
|---|---|
| `SMA-RT-008 - Estructuras y sitios (multioperador, incluye OTECEL-CNT-Claro) - Marzo 2026.xlsx` | Formulario SMA-RT-008 "Estructuras": sitios físicos (torres) con código de sitio, parroquia, provincia, cantón y coordenadas lat/long. **Es multioperador**: contiene muchas referencias a OTECEL (Movistar) y CNT, además de Claro. Marzo 2026. Útil como fuente de ubicaciones de estructuras existentes. |

## Por clasificar

| Archivo | Qué es |
|---|---|
| `Diagramas de red completos (...) - 1S 2025 (operador no identificado).zip` | Paquete completo de diagramas (red de acceso, transporte con KML, conmutación core IP/MPLS, plataformas). 1er semestre 2025. **No trae etiqueta de operador**; solo muestra interconexiones con CNT, Etapa, Setel, Linkotel. Probablemente Claro o Movistar — confirmar antes de moverlo. |

---

### Limpieza realizada
Se eliminaron por duplicados (mismo contenido, verificado por MD5):
- `RFE-1A 4G MAY2026.xlsx`, `RED DE ACCESO.rar`, `Diagramas de Red II Semestre 2025.rar` (estaban sueltos y dentro de CNT EP).
- `SMA_RT_008_2_..._V1 (1).xlsx` (copia con "(1)").
- `RFE-1A 4G MAY2026.xlsx.xml` (exportación XML sobrante).
- Carpeta `OTECEL` vacía y redundante (se conserva `OTECEL (Movistar)`).
