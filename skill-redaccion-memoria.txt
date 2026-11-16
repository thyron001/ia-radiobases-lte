---
name: redaccion-memoria
description: >-
  Reglas de estilo de redacción y convenciones LaTeX de la memoria del Trabajo de
  Integración Curricular (carpeta Memoria/, TFG.tex, Universidad de Cuenca). Usar
  SIEMPRE que se pida redactar, escribir, ampliar, corregir, revisar o traducir
  cualquier capítulo, sección, subsección o párrafo de la memoria o tesis (marco
  teórico, estado del arte, metodología, resultados, conclusiones, resumen), y
  también al insertar o ajustar figuras, tablas, ecuaciones, acrónimos o
  referencias bibliográficas en Memoria/, aunque el usuario no mencione las
  palabras "estilo" o "reglas". Si la tarea toca un archivo .tex de Memoria/ con
  texto destinado al documento final, este skill aplica.
---

# Redacción de la memoria del TIC

La memoria pertenece al TIC "Desarrollo de un modelo predictivo basado en inteligencia
artificial para recomendar ubicaciones de nuevas estaciones base en zonas con deficiencia
de cobertura 4G (LTE)" (Universidad de Cuenca, autores Tyrone Novillo y Freddy López).
El objetivo de este skill es que todo texto nuevo parezca escrito por la misma mano:
mismas reglas de estilo, mismas convenciones LaTeX y mismo flujo de verificación.

## Estructura del proyecto

- Raíz LaTeX: `Memoria/TFG.tex`. Clase `report` con `babel spanish` y `\spanishdecimal{.}`,
  así que los decimales van con punto (2.7, 32.45).
- Capítulos en `Memoria/sections/*.tex` (01_Introduccion … 06_Conclusiones).
- Acrónimos en `Memoria/etc/acro.tex` (paquete glossaries).
- Bibliografía en `Memoria/referencias.bib`, estilo `etc/IEEEtranEC` (citas numéricas [n]).
- Imágenes en `Memoria/fig/`.
- PDFs de las fuentes: `Bibliografía/<tema>/` y `Documentos/Denuncia/Bibliografia/`.
- La denuncia aprobada (alcance oficial del proyecto): `Documentos/Denuncia/Denuncia.pdf`.

Antes de editar, lee siempre el estado actual del archivo: el proyecto vive en OneDrive y
el autor edita en paralelo, así que el contenido puede haber cambiado desde la última vez.

## Reglas de redacción del autor

Estas reglas las definió el autor y no son negociables:

1. **Párrafo introductorio antes de cada capítulo y de cada sección con subsecciones.**
   Presenta el contexto y anuncia el contenido con referencias cruzadas, al estilo:
   "En este capítulo se presentan… En particular, la Sección~\ref{sec:x} describe…
   Finalmente, la Sección~\ref{sec:y} introduce…". Varía la redacción entre capítulos
   para que no suene a plantilla.
2. **Frases cortas.** Delimita las ideas con punto seguido o punto y aparte. Si una
   oración necesita dos comas subordinantes o más, casi seguro son dos oraciones.
3. **Lenguaje sencillo y objetivo.** Nada de palabras rebuscadas ni retórica. Un
   estudiante de ingeniería debe entender cada oración a la primera lectura. Prohibidas
   las frases de anuncio interno como "como se describe más adelante en esta sección" o
   "como se verá luego": conecta con una referencia cruzada concreta o no conectes.
4. **Sin guiones ni rayas como acotación** (nada de "—texto explicativo—" ni
   "- texto -"). Usa paréntesis o comas.
5. **Todo el inglés en cursiva, siempre.** Toda palabra o expresión en inglés va con
   `\textit{}`, sin excepción y en todas sus apariciones, no solo la primera:
   \textit{path loss}, \textit{shadowing}, \textit{ray tracing}, \textit{dataset},
   \textit{Random Forest}, \textit{machine learning}. En la primera aparición, da el
   término en español y el inglés entre paréntesis: "la dispersión
   (\textit{scattering})". Las siglas (LTE, RSRP, las de glossaries) van sin cursiva.
6. **Hilo conductor.** Cada párrafo debe conectar con el anterior y cada sección debe
   justificar por qué existe en la memoria (qué variable del modelo o decisión
   metodológica sustenta). Cierra las secciones enlazando con lo que viene.
7. **Toda figura y tabla se referencia y se explica.** Nunca insertes un flotante sin
   una frase que lo cite ("La Figura~\ref{fig:x} ilustra…") y explique brevemente qué
   muestra y para qué sirve.
8. **Puntuación normativa.** "por ejemplo" va entre comas. Cuida la concordancia de
   género (la figura fue "tomada" o "adaptada", no "tomado"/"adaptado").
9. **ARCOTEL y CNT sin artículo.** Escribe "ARCOTEL verifica", "de ARCOTEL", "CNT
   instaló", "de CNT"; nunca "la ARCOTEL" ni "la CNT". La única excepción es la primera
   aparición con `\gls{...}` de cada capítulo, donde el artículo acompaña a la expansión
   completa ("la Agencia de Regulación y Control de las Telecomunicaciones (ARCOTEL)",
   "la Corporación Nacional de Telecomunicaciones (CNT)").
10. **Sin dos puntos (:) en la prosa.** No uses dos puntos en el texto de la memoria.
    Reformula la oración. En vez de "se consideran tres factores: la distancia, la
    frecuencia y el terreno", escribe "Se consideran tres factores. Estos son la
    distancia, la frecuencia y el terreno" o "Los factores considerados son la
    distancia, la frecuencia y el terreno". Lo mismo antes de listas con `itemize` o
    `enumerate` y antes de ecuaciones (ver la convención de ecuaciones). La única
    excepción es el "Fuente:" de los captions, que es formato fijo del documento.
11. **Párrafos cortos.** Un párrafo desarrolla una sola idea en unas 3 a 5 oraciones.
    Si en el PDF un párrafo supera las 6 líneas, divídelo en dos. Preferible que una
    página tenga varios párrafos breves antes que un bloque denso.
12. **El trabajo se llama "Trabajo de Integración Curricular".** Cuando la memoria se
    refiera a sí misma o al proyecto, escribe "el presente Trabajo de Integración
    Curricular" o "este Trabajo de Integración Curricular", con mayúsculas iniciales y
    sin cursiva. No uses "tesis", "trabajo de titulación", "proyecto de grado", "este
    trabajo" a secas ni la sigla "TIC" (no está en `acro.tex` y se confunde con
    tecnologías de la información y la comunicación). Si al editar un pasaje encuentras
    una de esas formas refiriéndose al trabajo, corrígela y avisa al autor. Excepción:
    la portada y las cláusulas (`00_portada*`, `00_clausula*`), cuyo texto es formato
    fijo de la universidad.

## Convenciones LaTeX del proyecto

**Acrónimos (glossaries).** Cada capítulo empieza con `\glsresetall`. Usa `\gls{CLAVE}`
en la prosa (la primera aparición se expande sola) y `\acrshort{CLAVE}` en tablas o donde
la expansión estorbaría gramaticalmente. No uses `\gls` en títulos de sección ni en
captions (ahí van las siglas en texto plano). Si introduces una sigla nueva, agrégala a
`etc/acro.tex` siguiendo el formato existente (`\newacronym{RSRP}{RSRP}{...}`).

**Citas.** `\cite{clave}` con las claves de `referencias.bib`. Cita cada afirmación
técnica no trivial. Cita solo fuentes que el autor realmente posee (los PDFs de
`Bibliografía/`) o las 10 de la denuncia. Antes de crear una entrada nueva, verifica los
datos reales del PDF (portada y página de créditos): en este proyecto ya ocurrió que un
PDF traía portada de la 2.ª edición y contenido de la 1.ª (Rappaport, se cita como 1996),
y que el de Rábanos es la 1.ª edición de 1997, no la 3.ª.

**Figuras.**
```latex
\begin{figure}[!htb]
    \centering
    \includegraphics[width=0.85\textwidth]{fig/nombre.png}
    \caption{Descripción breve. Fuente: tomada de \cite{clave}.}
    \label{fig:nombre}
\end{figure}
```
Colores de operadoras en toda figura propia (igual que las gráficas de ARCOTEL):
CONECEL rojo `RGB{192,57,43}`, OTECEL verde `RGB{39,134,66}`, CNT EP azul
`RGB{46,117,182}`.
En el caption, la fuente es "elaboración propia" (figuras TikZ o generadas con scripts),
"tomada de \cite{x}" (copia exacta) o "adaptada de \cite{x}" (traducida o modificada);
concordancia femenina porque figura y tabla son femeninos. Prefiere `[!htb]` para no
dejar huecos blancos; `[H]` solo si el autor lo pide. Las figuras propias en TikZ son
bienvenidas (tikz ya está cargado; cuidado con `sin()` de PGF: argumentos en grados
mayores a ~16000 desbordan con "Dimension too large").

**Tablas.** booktabs (`\toprule`, `\midrule`, `\bottomrule`), caption ARRIBA de la tabla,
label `tab:`. El documento renombra "Cuadro" a "Tabla"; en el texto se citan como
"la Tabla~\ref{tab:x}".

**Ecuaciones.** Entorno `equation` con `\label{eq:x}`, citadas como
"la Ecuación~\eqref{eq:x}". El texto introductorio termina sin dos puntos (regla 10) y
conecta gramaticalmente con la ecuación, por ejemplo "se expresa como", "está dada por"
o "se calcula mediante la Ecuación~\eqref{eq:x}". Sin línea en blanco entre ese texto,
la ecuación y la continuación "donde…" (es la misma oración, y con parskip una línea en
blanco crea un salto de párrafo feo en medio de la frase).

**Espacios duros (~).** Número y unidad siempre ligados: `10~dB`, `850~MHz`, `20~km`,
`60~\%`, `$-105$~dBm`. También `Figura~\ref{}`, `Tabla~\ref{}`, `Sección~\ref{}`,
`Ecuación~\eqref{}`.

**Labels.** Prefijos `cap:`, `sec:`, `subsec:`, `fig:`, `tab:`, `eq:`, en minúsculas y
con guiones bajos (`sec:fund_propagacion`).

## Flujo de trabajo al redactar

1. Lee el archivo actual y la denuncia si necesitas el alcance del proyecto.
2. Redacta siguiendo las reglas anteriores. Si el contenido debe salir de un libro en
   `Bibliografía/`, consúltalo (los PDFs escaneados se pueden renderizar con `pdftoppm`
   de MiKTeX y los que tienen OCR se pueden extraer con `pdftotext`).
3. Registra acrónimos nuevos en `acro.tex` y referencias nuevas en `referencias.bib`.
4. Compila la secuencia completa en `Memoria/`:
   `pdflatex -interaction=nonstopmode TFG.tex` → `bibtex TFG` →
   `makeglossaries-lite TFG` → `pdflatex` × 2.
5. Revisa `TFG.log`: no debe quedar ninguna "Citation … undefined" ni
   "Reference … undefined". Ignora los dos errores preexistentes
   `\c@lofdepth / \c@lotdepth already defined` (conflicto subfigure–tocloft de la
   plantilla; no impiden generar el PDF).
6. Verifica visualmente las páginas nuevas: localízalas con `pdftotext` y renderízalas
   con `pdftoppm -png -r 70 -f N -l M TFG.pdf salida`, y revisa que figuras, tablas y
   leyendas se vean bien (sin textos desbordados ni huecos grandes).
7. Informa al autor qué se escribió, con qué citas, dónde quedaron las figuras y el
   estado de la compilación. Nunca borres texto existente del autor sin avisar; si notas
   que desapareció contenido (por ejemplo, cae el número de páginas), repórtalo: puede
   ser un conflicto de sincronización de OneDrive.

## Ejemplo de tono

Mal (frase larga, sin cita, guiones, inglés sin cursiva): "El shadowing —que es un
fenómeno sumamente complejo— provoca que la señal fluctúe de manera impredecible y
aleatoria a lo largo del trayecto que recorre desde la estación base hasta el usuario".

Bien: "El ensombrecimiento (\textit{shadowing}) es una variación lenta del nivel de
señal. La causan los obstáculos grandes del entorno, como cerros o edificaciones. Este
efecto se modela con una distribución log-normal \cite{rappaport1996}."
