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

Estas reglas las definió el autor y no son negociables. Las reglas 1 a 3 y los bloques
"Vocabulario y conectores del tutor" en adelante salen de las revisiones del tutor,
Ing. Santiago González (PDF `Memoria/Revision <fecha>.pdf`, junio a noviembre de 2026).
Si una regla de este skill choca con una observación nueva del tutor, manda el tutor:
aplícala y avisa al autor para actualizar el skill.

1. **Párrafo introductorio después de cada título.** Todo capítulo, sección y
   subsección empieza con texto antes del primer subtítulo, aunque sea una o dos
   oraciones ("En esta sección, se presenta el objetivo general…"). En capítulos y
   secciones con subsecciones, anuncia el contenido con referencias cruzadas, al estilo
   del tutor: "En este capítulo, se expone… En particular, la Sección~\ref{sec:x}
   describe… Por otra parte, en la Sección~\ref{sec:y} se…". Varía la redacción entre
   capítulos para que no suene a plantilla.
2. **Oraciones enlazadas, ni telegráficas ni encadenadas.** Cada oración desarrolla una
   idea completa (unas 15 a 35 palabras) y se une a la anterior con un conector formal
   (ver la tabla de conectores). No dejes fragmentos sueltos de cinco palabras: dos
   oraciones seguidas sobre lo mismo se unen con ", para lo cual", ", es decir," o un
   gerundio ("…se limpió el conjunto de datos, eliminando los puntos…"). Al revés, una
   enumeración en la que cada elemento lleva su explicación (componentes de una red,
   lista de aplicaciones) se parte con punto seguido, un elemento por oración.
3. **Registro técnico formal y objetivo.** Nada coloquial ni de habla oral (salen,
   saber, parecido, caían, pues, ese, de golpe, absolutamente todo); usa el
   vocabulario de la tabla del tutor. Formal no es rebuscado: un estudiante de
   ingeniería debe entender cada oración a la primera lectura. Prohibidas las frases de
   anuncio interno como "como se describe más adelante en esta sección" o "como se verá
   luego": conecta con una referencia cruzada concreta o no conectes.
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
13. **Referentes completos.** Nombra las cosas con su denominación completa, sin
    atajos: "la parroquia El Valle" (no "El Valle" a secas, salvo repetición inmediata),
    "el conjunto de datos" (no "el conjunto"), "tres fuentes de información", "la
    infraestructura" (no "las torres" en sentido general), nombres oficiales de las
    empresas ("Conecel", no "Porta"). Tras un complemento inicial va coma y la forma
    impersonal con "se": "En este capítulo, se presenta…", "En la
    Figura~\ref{fig:x}, se esquematiza…".
14. **Tiempo verbal.** Lo ya realizado en la metodología va en pretérito ("se realizó
    una proyección", "se distribuyó la población", "se reunieron los puntos"); los
    hechos históricos también ("el 3GPP abandonó…", "se publicó por fases"). Para lo
    que el proyecto propone o aún va a hacer, el tutor usa "a ser + participio" ("el
    modelo a ser desarrollado", "las variables a ser empleadas"); síguelo.

## Vocabulario y conectores del tutor

Sustituciones que el tutor marcó en sus revisiones. Úsalas siempre:

| Evitar | Usar |
|---|---|
| salen de | se obtienen / se determinan a partir de |
| saber | conocer |
| parecido | similar |
| caían, quedaban | se encontraban |
| se repartió | se distribuyó |
| pues | ya que |
| ese, esa (anafórico) | dicho, dicha |
| aporta (un dato) | tiene, cuenta con |
| comentan (los autores) | destacan |
| cierra (un capítulo, un proceso) | finaliza |
| con ellos se estima | a partir de ello, se estima |
| según si | dependiendo de si |
| se fue publicando | se publicó por fases |
| debe (el modelo) | se enfoca en |
| recibe (como entrada) | empleará como |
| suelen instalar torres donde la gente se concentra | usualmente instalan la infraestructura en los sitios con alta concentración de población |
| fallan por mucho más | presentan un mayor número de fallos |
| casi no mejora | no se obtienen mejoras apreciables |
| se queda en (un valor) | presenta un |
| da el mejor resultado | los resultados revelan que se obtiene un mejor desempeño con un R² de… |
| reemplazar de golpe, absolutamente todo | (eliminar el énfasis) |
| el ingeniero (genérico) | un ingeniero |

Conectores por función (el tutor los escribe él mismo en sus correcciones):

- **Orden:** En primer lugar, A continuación, Además, Finalmente.
- **Consecuencia:** En consecuencia, Por tanto, A partir de ello.
- **Contraste o nuevo frente:** Por otro lado, Por otra parte, Sin embargo.
- **Precisión:** En particular, Es decir, En el caso de…, En cuanto a…, En lo que
  respecta a….
- **Énfasis o aclaración:** Cabe destacar que…, Es importante indicar que…, Es
  necesario aclarar que….
- **Contexto:** En este ámbito, En tal contexto, A partir del problema descrito.
- **Adición dentro de la oración:** así como, para lo cual.

No los acumules: uno por oración como máximo y no el mismo en párrafos seguidos.

## Estado del arte

El tutor fijó la forma del Capítulo 3 (ver también la memoria del proyecto sobre sus
criterios: solo Random Forest, artículos de 5 años o menos, citar la extensión de un
trabajo y no el original).

- Abre agrupando: "Un primer grupo de trabajos se enfoca en la predicción de la señal.
  En particular, en [x], …". Cambia de grupo con "Por otra parte, en lo que respecta a
  la ubicación de infraestructura, en [y], …".
- Presenta cada artículo con la cita como complemento: "En [x], se describe una
  propuesta cuyo objetivo es…", "En [y], se describe un estudio enfocado en un entorno
  rural. Los autores…". No "El estudio de [x]" ni "El trabajo de…".
- Un párrafo por artículo (unas cinco líneas) con metodología, resultado cuantitativo y
  limitación: "Los resultados revelan que se obtiene un mejor desempeño de RF con un R²
  de 0.78. Es importante indicar que el estudio se limita a…".
- Omite detalles sin valor para la discusión (los meses de una campaña de medición; a
  lo sumo "a lo largo de tres meses"). Lugares con país: "Putrajaya (Malasia)".
- El capítulo termina con la tabla comparativa y su análisis propio, no con frases de
  plantilla.

## Marcas de redacción automática y cierre de capítulos

El tutor señala como "redacción artificial" o "traducción literal" estos rasgos.
Ninguno debe aparecer:

- Guiones o rayas como acotación y dos puntos en la prosa (reglas 4 y 10).
- Frases fórmula que anuncian una lista: "De la tabla comparativa se desprenden tres
  observaciones", "Cabe señalar tres aspectos clave". Haz el análisis directamente.
- Calcos del inglés y orden de palabras poco natural. Antes de entregar un párrafo,
  haz la "prueba de lectura" que pide el tutor: léelo en voz alta y reescribe lo que
  suene traducido.
- Comparaciones o cifras de adorno que no sustentan nada ("más de siete veces los
  ejemplos de…"). Si no sirve para una decisión, quítala.

**Cierre de capítulo.** El último párrafo no abre una discusión nueva (lo que es
estado del arte va en el Capítulo 3). Resume en una oración lo expuesto y anuncia el
siguiente capítulo, al estilo del tutor: "A partir de los conceptos fundamentales, así
como de los estudios relacionados descritos respectivamente en los Capítulos 2 y 3, a
continuación, en el Capítulo 4, se expone la metodología diseñada para…".

## Figuras y datos

- Las figuras son propias siempre que se pueda (TikZ o scripts), con un formato
  uniforme en todo el documento (fuente, colores, estilo). Una figura tomada de otra
  fuente debe leerse sin esfuerzo; si sus textos o leyendas no se leen, rehazla.
- Varias gráficas juntas llevan identificadores (a), (b), (c), y el caption los
  describe: "Comparación de… (a) Cobertura 2G. (b) Cobertura 3G.".
- No repitas dentro de la figura (títulos, rótulos explicativos) lo que ya dice el
  caption.
- Prefiere que una tabla quede al inicio de la página y el texto continúe después
  (`[!t]` cuando la tabla corte un párrafo).
- Toda fuente de datos se cita en el texto y, si hay tabla de fuentes, también en ella.
  Todo valor derivado (una tasa, un umbral, un total) dice de dónde sale: fuente,
  ecuación o procedimiento. El tutor pregunta "¿de dónde se obtiene?" cuando falta.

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

## Ejemplos de tono (correcciones reales del tutor)

**Metodología** (revisión del 16 de noviembre).
Antes: "Las operadoras suelen instalar torres cerca de donde la gente se concentra, por
ejemplo, en escuelas, centros de salud, iglesias o comercios. Por eso se reunieron los
puntos de interés de las 11 parroquias."
Después: "Es importante indicar que usualmente las operadoras instalan la
infraestructura en los sitios con alta concentración de población, por ejemplo,
escuelas, centros de salud, iglesias o comercios. En consecuencia, se reunieron los
puntos de interés de las 11 parroquias."

Antes: "El modelo necesita saber cuántas personas viven en cada punto del territorio.
No existe un dato oficial por celda, así que se construyó una tabla de población por
barrio o comunidad. Se combinaron tres fuentes."
Después: "El modelo necesita conocer cuántas personas viven en cada punto del
territorio. No existe un dato oficial por celda, así que se construyó una tabla de
población por barrio o comunidad, para lo cual se combinaron tres fuentes de
información."

**Estado del arte** (revisiones del 8 y 14 de septiembre).
Antes: "En cambio, indicar al modelo si el enlace tiene o no línea de vista casi no
mejora la predicción. Los modelos empíricos fallan por mucho más."
Después: "Por otra parte, los autores resaltan que, al especificar en el modelo si el
enlace cuenta o no con línea de vista, no se obtienen mejoras apreciables en la
predicción. En cambio, los modelos empíricos, al ser calibrados en escenarios
distintos, presentan un mayor número de fallos."

**Marco teórico** (revisión del 21 de julio; enumeración partida con punto seguido).
Antes: "La red central, llamada EPC, se compone del MME, que maneja la señalización…,
el S-GW, que actúa como ancla de movilidad…, el P-GW, que conecta con Internet…, el
HSS… y el PCRF…" (una sola oración de seis líneas).
El tutor anotó "separen las ideas con punto seguido". Una versión que lo cumple:
"La red central se denomina EPC. Su elemento de control es el MME, encargado
de la señalización, la movilidad y el registro de los usuarios. Por otra parte, el
S-GW actúa como ancla de movilidad en el plano de usuario…" (un componente por
oración, enlazados con conectores).
