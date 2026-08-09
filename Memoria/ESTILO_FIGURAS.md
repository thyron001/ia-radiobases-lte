# Guía de estilo para las figuras de la memoria (TIC — Universidad de Cuenca)

Esta guía define el estilo visual **común a todas las figuras de elaboración propia** de la
memoria: diagramas de arquitectura de red, esquemas conceptuales, gráficos estadísticos,
líneas de tiempo, diagramas de bloques y mapas. Está derivada de las figuras propias ya
existentes (dibujadas en TikZ en el Capítulo 2), que sirven de referencia canónica.

Cuando se pida generar o regenerar una figura, respetar TODO lo que sigue, tanto las reglas
universales (secciones 1–5) como las reglas del tipo de figura correspondiente (sección 6).

---

## 1. Principios universales

- **Estilo plano, sobrio, técnico/académico.** Sin sombras, sin degradados, sin efectos 3D
  ni perspectiva, sin texturas, sin clip-art, sin iconos decorativos realistas. Si un objeto
  físico debe representarse (torre, teléfono, casa, montaña), se dibuja como **pictograma
  lineal simple** (trazo gris o negro, sin relleno o con relleno plano), no como ilustración.
- **Fondo blanco** (o transparente). Sin marco ni borde alrededor de la figura.
- **Espacio en blanco generoso**: los elementos respiran; no saturar la lámina.
- La figura **no lleva título dentro de la imagen** (el título va en el `\caption` de LaTeX),
  ni la palabra "Figura X", ni la fuente.
- Orientación **apaisada** (o aproximadamente cuadrada para donas/mapas); nunca vertical extrema.
  Pensada para ocupar entre 0.5 y 1.0 del ancho de texto de una página A4.
- **Todo el texto en español**, salvo términos técnicos en inglés (que van en cursiva) y siglas
  (GSM, MME, CNT…). Sin mayúsculas sostenidas fuera de siglas.
- El color **codifica significado** (actor, categoría, tecnología, nivel), nunca es decorativo.
  Una misma entidad usa el mismo color en TODAS las figuras del documento.

## 2. Paleta de colores

Colores planos de saturación media (carácter "ladrillo/bosque/acero"; nada neón ni pastel).

### 2.1 Colores semánticos fijos (operadoras)

Estas asignaciones son **obligatorias y permanentes** en todo el documento:

| Entidad | Color | HEX | RGB |
|---|---|---|---|
| CONECEL / Claro | Rojo ladrillo | `#C0392B` | 192, 57, 43 |
| OTECEL / Movistar / Tigo | Verde bosque | `#278642` | 39, 134, 66 |
| Estatal / CNT / Alegro | Azul acero | `#2E75B6` | 46, 117, 182 |

### 2.2 Colores de series genéricas

Cuando la figura no involucra operadoras, usar los mismos tres colores como serie 1, 2 y 3
(en ese orden), y extender si hace falta con colores del mismo carácter:
naranja `#D68910`, morado `#7D3C98`, cian oscuro `#148F77`.

### 2.3 Neutros

| Uso | Color | HEX |
|---|---|---|
| Ejes, guías, pictogramas neutros, contornos de paneles | Gris medio | `#8C8C8C` (≈ black!45–55) |
| Bordes suaves de paneles/contenedores | Gris claro | `#B3B3B3` (≈ black!30) |
| Texto secundario (ticks, unidades, notas) | Gris oscuro | `#666666` (≈ black!60) |
| Texto principal | Negro | `#000000` |
| Separadores entre segmentos de color, borde de marcadores | Blanco | `#FFFFFF` |
| Relleno de zonas/agrupaciones de fondo | Gris muy claro | `#F0F0F0`–`#E8E8E8` |

## 3. Tipografía

- **Familia: Helvetica / Arial (sans-serif)**, la misma del documento. Nunca serif ni monoespaciada.
- Jerarquía (referida a un cuerpo de documento de 12 pt):
  - **Encabezados internos / etiquetas de serie o de zona**: ~10 pt, **negrita**; en el color
    de su serie si identifican una serie, en negro si son estructurales.
  - **Texto general y de leyenda**: ~10 pt, peso normal, negro.
  - **Etiquetas de datos/hitos**: ~8 pt; el dato clave (año, cifra, porcentaje) en **negrita**
    y la descripción en peso normal, en líneas separadas y centradas.
  - **Ticks de ejes, unidades, anotaciones menores**: ~6–7 pt, gris `#666666`.
  - **Texto dentro de chips/cajas de color**: ~6 pt, **negrita**, blanco.
- Cursiva solo para extranjerismos y nombres de interfaces si así van en el texto.

## 4. Líneas, marcadores y flechas

- **Líneas de serie / conexiones principales**: trazo grueso (~1.2 pt), color pleno.
- **Flechas**: punta triangular rellena (estilo *stealth*); se usan solo cuando hay dirección
  real (flujo, tiempo, sentido); las conexiones sin dirección van sin punta.
- **Estados previos/inactivos o proyecciones**: misma línea pero **punteada**, ~0.8 pt.
- **Ejes y guías**: trazo fino (~0.4–0.5 pt), gris `#8C8C8C`, ticks cortos perpendiculares.
- **Marcadores de datos/hitos**: círculos pequeños (~5.5 pt), rellenos del color de la serie,
  con **borde blanco fino** (~0.6 pt) que los separa de la línea.
- **Contenedores** (paneles, chips, cajas de bloque): rectángulos de **esquinas ligeramente
  redondeadas** (radio 1.5–3 pt), borde fino; sin sombra.
- Segmentos de color adyacentes (dona, barras apiladas) se separan con **línea blanca** (~1.2 pt).
- Preferir **etiquetado directo** (texto "al aire" junto a su elemento, sin globos ni cajas),
  alternando arriba/abajo para evitar solapes. Leyenda separada solo cuando el etiquetado
  directo es imposible (p. ej. curvas superpuestas): caja blanca con borde gris fino,
  muestras de línea + texto ~10 pt.

## 5. Formato de salida

- Preferir **vectorial** (TikZ, SVG o PDF); en su defecto, PNG a **≥300 dpi**, fondo blanco.
- Márgenes internos mínimos: el lienzo se recorta al contenido (el espacio lo pone LaTeX).
- Para máxima consistencia tipográfica, la opción ideal es **código TikZ** insertado en el
  documento (hereda Helvetica automáticamente); SVG/PNG debe usar Arial/Helvetica explícita.

## 6. Reglas por tipo de figura

### 6.1 Diagramas de bloques y arquitecturas de red (GSM, UMTS, LTE, EPS…)

- Elementos de red como **rectángulos de esquinas redondeadas**, relleno blanco o del color
  de su dominio en versión muy clara, borde de 1 pt, sigla centrada en negrita (~8–10 pt).
- **Agrupaciones/dominios** (red de acceso, núcleo, subsistemas) como paneles de fondo gris
  muy claro `#F0F0F0` o borde discontinuo gris, con su nombre en negrita en una esquina.
  Si conviene distinguir dominios, usar rellenos muy claros derivados de la paleta
  (rojo/verde/azul al ~10 %).
- **Interfaces** (Um, Iu, S1, X2…): línea continua entre bloques con la etiqueta en cursiva
  junto a la línea, ~8 pt. Enlaces lógicos o de señalización: línea discontinua.
- Conexiones ortogonales o rectas limpias; evitar cruces innecesarios.
- Redes externas ("otras redes", Internet, PDN): forma de nube o rectángulo redondeado gris,
  trazo simple.
- Estrictamente 2D: nada de cajas con volumen ni sombras (a diferencia de las figuras de
  los libros que se reemplazan).

### 6.2 Esquemas conceptuales y de propagación (mecanismos, zonas de Fresnel, escenarios físicos)

- Escenario dibujado con **pictogramas lineales planos**: torres, casas, montañas, vehículos
  y árboles como siluetas de trazo simple gris `#8C8C8C` o relleno plano gris claro; sin
  ilustración realista ni color decorativo.
- **Rayos/trayectorias de señal**: líneas de 0.8–1.2 pt con flecha *stealth*; usar la paleta
  para distinguir tipos de trayecto o zonas (p. ej. rayo directo en rojo `#C0392B`, reflejado
  en verde `#278642`, difractado en azul `#2E75B6`), o gris cuando no hay distinción.
- Línea de vista (LOS) y referencias geométricas: línea **discontinua negra o gris**.
- Cada fenómeno o zona etiquetado directamente junto a su elemento (~8–10 pt), en español:
  "reflexión", "difracción", "dispersión", "primera zona de Fresnel"…
- Curvas matemáticas (elipses de Fresnel, envolventes): trazo de 1–1.2 pt en colores de la
  paleta, sin relleno o con relleno muy tenue (~10 % de opacidad).

### 6.3 Gráficos estadísticos (líneas, barras, dona)

- **Fondo blanco** (no gris), sin cuadrícula o con cuadrícula horizontal muy tenue
  (`#E0E0E0`, 0.4 pt).
- Ejes finos grises con ticks cortos; años/valores en ~6–7 pt gris `#666666`. Eje Y con
  título rotado o unidad indicada una sola vez.
- **Series por operadora**: SIEMPRE los colores semánticos de la sección 2.1.
- Gráfico de líneas: trazo 1.2 pt, marcadores circulares con borde blanco en cada dato;
  etiquetas de valor (~7 pt) junto a los puntos clave, no necesariamente todos.
- Barras apiladas o agrupadas: segmentos separados por línea blanca; valor dentro del
  segmento en blanco y negrita si cabe, fuera en negro si no.
- Dona / anillo: segmentos separados por línea blanca de 1.2 pt, grosor del anillo ≈ 40 %
  del radio; etiquetas fuera del anillo con nombre + **porcentaje en negrita**; opcionalmente
  un pictograma lineal gris al centro alusivo al tema.
- Leyenda: preferir etiquetado directo al final de cada línea; si no cabe, leyenda horizontal
  arriba con puntos de color + nombre.
- **Anotaciones de eventos** (asignación de espectro, hitos regulatorios): línea vertical
  punteada gris en la fecha + nota corta en ~7 pt gris; nunca cajas naranjas ni destacados
  de color ajeno a la paleta.

### 6.4 Líneas de tiempo y diagramas cronológicos

- **Carriles horizontales**, uno por actor, con la etiqueta del carril a la izquierda
  (~10 pt, negrita, color del actor), alineada a la derecha contra el inicio del carril.
- Línea de carril gruesa (1.2 pt) del color del actor, terminada en flecha *stealth* si el
  actor sigue vigente; tramo punteado antes de su creación o después de su cierre.
- Eje temporal común **abajo**, fino y gris, con ticks regulares y años en ~6 pt gris.
  Escala lineal proporcional (las distancias reflejan el tiempo real).
- Hitos como círculos rellenos con borde blanco sobre el carril; etiqueta centrada con
  **año en negrita** arriba y descripción debajo (~8 pt), alternando por encima/por debajo
  del carril para evitar solapes.

### 6.5 Paneles categóricos y matrices (bandas de frecuencia, comparativas)

- Una **tarjeta/panel por categoría**: rectángulo de esquinas redondeadas (radio ~3 pt),
  borde gris claro `#B3B3B3`, sin relleno; título del panel arriba, centrado, ~10 pt negrita.
- Membresías/actores dentro del panel como **chips**: rectángulos pequeños de esquinas
  redondeadas rellenos del color del actor, texto blanco en negrita ~6 pt, apilados
  verticalmente y centrados.
- Nota inferior del panel (tecnología, período) en ~8 pt gris `#666666`, centrada.
- Paneles del mismo tamaño, separación horizontal uniforme.

### 6.6 Mapas (cobertura, ubicación, resultados geoespaciales)

- Mapa base neutro y claro (OSM estándar o base gris claro), sin saturar de topónimos.
- **Límites administrativos** (parroquia, cantón): contorno negro o gris oscuro de 1.5–2 pt,
  sin relleno.
- Capas temáticas (niveles de cobertura, clases de predicción) en colores planos con
  transparencia moderada; escala ordinal tipo semáforo cuando representa niveles
  (verde = alto, amarillo = medio, rojo/rosa = bajo), consistente entre todos los mapas.
- **Leyenda obligatoria**: caja blanca con borde negro fino en una esquina, muestras
  cuadradas de color + texto en Arial ~10 pt; el título de la leyenda breve y en negrita.
  Incluir el umbral o unidad entre paréntesis (p. ej. "Cobertura alta (−100 dBm)").
- Cuando aplique, añadir con el mismo estilo sobrio: flecha de norte y barra de escala,
  en gris/negro, discretas.

## 7. Plantilla de prompt (para pedir una figura a un generador)

> Genera [tipo de figura: diagrama de bloques / esquema conceptual / gráfico de líneas / …]
> que muestre [contenido], siguiendo estrictamente esta guía: estilo plano académico, sin
> sombras ni 3D ni degradados; fondo blanco; tipografía sans-serif Arial/Helvetica; texto en
> español; paleta: rojo #C0392B, verde #278642, azul #2E75B6 (CONECEL, OTECEL y CNT
> respectivamente si aparecen operadoras), grises #8C8C8C y #666666 para ejes, pictogramas y
> texto secundario, extensiones #D68910 / #7D3C98 / #148F77 si hay más series; líneas de serie
> de ~1.2 pt con flechas triangulares rellenas solo si hay dirección; marcadores circulares con
> borde blanco; contenedores de esquinas ligeramente redondeadas sin sombra; etiquetado directo
> sin globos, con el dato clave en negrita; sin título ni fuente dentro de la imagen; salida
> vectorial (SVG/TikZ) o PNG a 300 dpi, apaisada.
>
> [Añadir aquí las reglas específicas de la sección 6 correspondientes al tipo de figura.]
