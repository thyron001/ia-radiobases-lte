# -*- coding: utf-8 -*-
"""
==========================================================================================
 FUENTE DEL CRONOGRAMA  (página /cronograma)
==========================================================================================
 Aquí vive el plan día a día del trabajo de titulación: del lunes 21 de septiembre al
 viernes 6 de noviembre de 2026, de lunes a sábado, 3.5 h efectivas por día.

 Este archivo es la ÚNICA fuente. `tools/gen_cronograma.py` lo lee, lo valida (que cada
 día sume sus horas, que no falte ningún día laborable, que todos los bloques citados
 existan en el diagrama) y escribe static/data/cronograma.json, que es lo que sirve la app.

 Para cambiar el plan: se edita aquí y se vuelve a ejecutar
     python tools/gen_cronograma.py
==========================================================================================
"""
from __future__ import annotations

# ------------------------------------------------------------------------------------
# [0] Parámetros del plan
# ------------------------------------------------------------------------------------
META = {
    "titulo": "Cronograma del trabajo de titulación",
    "subtitulo": "Del diagrama metodológico a fechas concretas",
    "inicio": "2026-09-21",
    "fin": "2026-11-06",
    "horas_dia": 3.5,
    "dias_laborables": "lunes a sábado (los feriados también se trabajan)",
    "entrega": "Borrador completo de la memoria entregado al director",
    "reunion": "Viernes 9:00-10:00 con el director (1 h, dentro del presupuesto del día)",
    "supuestos": [
        "Las 3.5 h diarias son del proyecto, no de cada persona. Tyrone ejecuta la línea "
        "principal; las tareas de Freddy corren en paralelo y NO descuentan de esas 3.5 h.",
        "Todos los datos de entrada del roadmap ya están descargados. Lo que falta es "
        "armar la base geoespacial, no conseguir información.",
        "El entrenamiento se hace en la PC Windows de 16 GB. El VPS (1 vCPU, 4 GB) solo "
        "sirve la web: nunca entrena ni genera teselas.",
        "El alcance es el completo: las 3 mallas de celdas con la regla única de "
        "etiquetado (3 modelos), 3 escenarios en Radio Mobile y los capítulos 4, 5 y 6 "
        "de la memoria.",
    ],
    "advertencia": (
        "El plan cabe, pero sin holgura. Son 41 días laborables x 3.5 h = 143.5 h, menos "
        "7 h de reuniones = 136.5 h de trabajo efectivo, y el alcance completo consume "
        "prácticamente todas. El colchón real son 4.5 h del jueves 5 y viernes 6 de "
        "noviembre. Si algo se atrasa más de dos días, no se alarga el plazo: se activa "
        "la lista de tareas sacrificables, en el orden en que está escrita. La señal de "
        "alarma más importante es el sábado 24 de octubre: si ese día no existe el "
        "Producto 4 (ubicaciones recomendadas), la Etapa 4 no cabe completa. "
        "El supuesto más optimista del plan son las 13 h de redacción para los capítulos "
        "4, 5 y 6: solo salen si cada tabla y cada figura ya existe cuando te sientas a "
        "escribir, que es justo para lo que el plan reparte la escritura semana a semana. "
        "Si aún así no alcanza, el plan B es el sacrificable número 7: entregar el "
        "capítulo 5 con sus tablas y texto esquemático, y pulirlo en las correcciones."
    ),
}

ETAPAS = {
    "1": {"nombre": "Recopilación y estructuración de datos", "color": "#2E75B6", "tinte": "#EAF2FA"},
    "2": {"nombre": "Diagnóstico 4G y construcción de variables", "color": "#278642", "tinte": "#E9F5ED"},
    "3": {"nombre": "Modelo predictivo Random Forest", "color": "#7030A0", "tinte": "#F2EBF7"},
    "4": {"nombre": "Evaluación frente a la planificación tradicional", "color": "#CC6600", "tinte": "#FCF0E3"},
    "5": {"nombre": "Plataforma web interactiva", "color": "#C0392B", "tinte": "#FBECEA"},
}

# Carriles que no son etapas del diagrama.
CARRILES = {
    "aprender": {"nombre": "Aprender Random Forest en la práctica", "color": "#0E7C86", "tinte": "#E6F4F5"},
    "memoria": {"nombre": "Redacción de la memoria", "color": "#5B6B7E", "tinte": "#EEF1F4"},
    "gestion": {"nombre": "Gestion y reuniones", "color": "#94A3B5", "tinte": "#F2F5F8"},
}


# ------------------------------------------------------------------------------------
# [1] Constructores
# ------------------------------------------------------------------------------------
def A(h, quien, carril, bloques, titulo, pasos, entregable, hecho, cmd=None, recurso=None):
    """Una actividad de un día. `bloques` son ids del diagrama (data-info) o []."""
    return {
        "h": h, "quien": quien, "carril": carril, "bloques": bloques, "titulo": titulo,
        "pasos": pasos, "entregable": entregable, "hecho": hecho,
        "cmd": cmd, "recurso": recurso,
    }


def D(fecha, foco, acts, nota=None):
    return {"fecha": fecha, "foco": foco, "actividades": acts, "nota": nota}


def F(titulo, horas, bloques, guia, entregable, hecho):
    """Tarea en paralelo de Freddy: guiada, mecanica y verificable."""
    return {"titulo": titulo, "horas": horas, "bloques": bloques,
            "guia": guia, "entregable": entregable, "hecho": hecho}


# ------------------------------------------------------------------------------------
# [2] El plan, semana por semana
# ------------------------------------------------------------------------------------
SEMANAS = [

# ==========================  SEMANA 1  ==============================================
{
 "n": 1, "desde": "2026-09-21", "hasta": "2026-09-26",
 "titulo": "Montar el taller: entorno, datos crudos y Random Forest con las manos",
 "objetivo": "Terminar el sábado sabiendo ejecutar un Random Forest completo sobre tus "
             "propios datos y con las seis fuentes del roadmap ya normalizadas a EPSG:32717.",
 "freddy": [
   F("Instalar Radio Mobile y cargar el terreno de El Valle", "3 h", ["n-radiomobile"],
     "Descargar Radio Mobile 11.6.x, instalar en Windows, bajar los mosaicos SRTM de 1 "
     "arcosegundo que cubren -3.05/-2.80 lat y -79.05/-78.85 lon, y configurar la carpeta "
     "de terreno en Options > Internet > SRTM. Centrar un mapa de 20x20 km en El Valle.",
     "Captura del mapa de El Valle con relieve visible + carpeta SRTM con los .hgt.",
     "Se abre un mapa de 20x20 km centrado en El Valle y el perfil de terreno entre dos "
     "puntos cualesquiera muestra altitudes entre 2400 y 3300 m."),
   F("Georreferenciar las comunidades del PDOT", "4 h", ["in-poblacion", "n-poblacion"],
     "Con la lista de comunidades que te pase Tyrone, buscar cada centro poblado en Google "
     "Maps / OSM, copiar lat-lon en grados decimales y pegarla en la columna correspondiente "
     "de la hoja. Si una comunidad no aparece, marcarla en rojo y seguir con la siguiente.",
     "Hoja `poblacion_comunidades.csv` con las columnas lat y lon llenas.",
     "Todas las filas tienen coordenadas o están marcadas en rojo; ninguna queda en blanco "
     "sin marcar, y todas las coordenadas caen dentro del rectángulo de El Valle."),
 ],
 "dias": [

  D("2026-09-21", "Montar el entorno de trabajo y ver correr el algoritmo", [
    A("1.0 h", "Tyrone", "1", ["n-inventario"],
      "Crear el esqueleto del pipeline y el entorno de Python",
      ["Crear `Metodologia/pipeline/` con las subcarpetas `datos/`, `datos/normalizado/`, "
       "`scripts/`, `salidas/`, `figuras/` y `qgis/`.",
       "Crear el entorno virtual e instalar geopandas, rasterio, rasterstats, scikit-learn, "
       "pandas, numpy, matplotlib, seaborn, scipy, joblib y openpyxl.",
       "Congelar las versiones en `requirements.txt` (la reproducibilidad es parte de la "
       "metodología y el tribunal la pregunta)."],
      "`Metodologia/pipeline/requirements.txt` y el árbol de carpetas creado.",
      "El comando de comprobación imprime las versiones de geopandas, rasterio y "
      "scikit-learn sin ningún error de importación.",
      "py -m venv .venv && .venv\\Scripts\\activate && pip install geopandas rasterio "
      "rasterstats scikit-learn pandas matplotlib seaborn scipy joblib openpyxl && "
      "pip freeze > requirements.txt"),
    A("1.5 h", "Tyrone", "aprender", [],
      "Sesión RF 1 - Ver el algoritmo correr de punta a punta",
      ["Ejecutar tal cual `Metodologia/Random Forest/ejemplo_random_forest.py` y comparar la "
       "salida con `salida_ejemplo.txt`: deben coincidir (semilla fija).",
       "Tocar tres cosas de una en una y anotar qué pasa: `N = 200` y `N = 5000`; "
       "`random_state = 7`; `n_estimators = 5`.",
       "Localizar en el código las cuatro líneas que importan: `train_test_split`, "
       "`RandomForestClassifier(...)`, `.fit(X_train, y_train)` y `.predict(X_test)`.",
       "Escribir cinco líneas en `bitacora_rf.md`: qué hace cada una de esas cuatro líneas."],
      "`Metodologia/pipeline/bitacora_rf.md` con la sesión 1 anotada.",
      "Puedes explicar de memoria, sin mirar el código, qué son `X`, `y`, `fit` y `predict`, "
      "y por qué el resultado no cambia entre dos ejecuciones seguidas.",
      "python \"Metodologia/Random Forest/ejemplo_random_forest.py\"",
      {"que": "README_Random_Forest.md, secciones 1 a 4", "donde": "Metodologia/Random Forest/"}),
    A("1.0 h", "Tyrone", "1", ["n-inventario", "in-mapas", "in-radiobases", "in-topografia",
                               "in-poblacion", "in-infraestructura", "in-suelo"],
      "1.1 Inventariar las seis fuentes de datos",
      ["Abrir una por una las seis fuentes que ya tienes en el repositorio y anotar en una "
       "tabla: nombre, ruta real, formato, CRS declarado, número de entidades, fecha del "
       "dato, institución y licencia.",
       "Comprobar el CRS de cada capa con geopandas (no confiar en el nombre del archivo).",
       "Marcar en la tabla cuáles están en EPSG:32717 y cuáles habrá que reproyectar."],
      "`pipeline/salidas/inventario_fuentes.csv` con ocho columnas y seis filas.",
      "Las seis fuentes del diagrama (mapas 4G, radiobases, topografía, población, "
      "infraestructura y suelo) tienen ruta real verificada y CRS comprobado con código.",
      "python -c \"import geopandas as gpd; g=gpd.read_file(r'ruta.shp'); "
      "print(g.crs, len(g), g.columns.tolist())\""),
  ]),

  D("2026-09-22", "Sacar la población del PDOT y entender por qué la exactitud engaña", [
    A("2.0 h", "Tyrone", "1", ["n-poblacion", "in-poblacion"],
      "1.2 Extraer las tablas de población del PDOT",
      ["Localizar en `Metodologia/Poblacion El Valle/PDOT-EL-Valle_completo.pdf` las tablas "
       "4-50 y 4-51 (población por comunidad) y anotar el número de página.",
       "Extraer el texto con `pdftotext -layout` acotado a esas páginas y limpiarlo a CSV.",
       "Verificar que la suma de las comunidades cuadra con el total parroquial que declara "
       "el propio PDOT; si no cuadra, anotar la diferencia y su causa.",
       "Dejar constancia del año del censo o proyección, porque esa fecha irá en la memoria."],
      "`pipeline/datos/poblacion_comunidades.csv` con columnas comunidad, población, anio, fuente.",
      "La suma de la columna población difiere menos del 1 % del total parroquial del PDOT, "
      "y el número de comunidades coincide con el de la tabla original.",
      "pdftotext -layout -f 120 -l 124 \"PDOT-EL-Valle_completo.pdf\" poblacion.txt"),
    A("1.5 h", "Tyrone", "aprender", [],
      "Sesión RF 2 - Métricas: por qué la exactitud engaña",
      ["En el ejemplo sintético, forzar que solo el 10 % de las celdas sean 'adecuadas' "
       "(así será tu caso real) y volver a entrenar.",
       "Imprimir la matriz de confusión y anotar los cuatro números: VP, FP, VN, FN.",
       "Calcular a mano, con calculadora, precisión, recall y F1 a partir de esos cuatro "
       "números, y comprobar que coinciden con los de `classification_report`.",
       "Responder por escrito: en esta tesis, ¿qué error duele más, un falso positivo "
       "(recomendar un sitio malo) o un falso negativo (no recomendar un sitio bueno)?"],
      "Bitácora RF sesión 2 con la matriz, el cálculo a mano y la respuesta escrita.",
      "Sabes señalar en la matriz cuál casilla es un falso negativo y explicar en una frase "
      "por qué la exactitud puede ser del 90 % con un modelo inservible.",
      "from sklearn.metrics import confusion_matrix, classification_report",
      {"que": "README_Random_Forest.md, sección de evaluación; popup 3.5 del roadmap",
       "donde": "/roadmap -> bloque 'Evaluar con el 30 % de prueba'"}),
  ]),

  D("2026-09-23", "Comunidades sobre el mapa y radiobases 4G reales", [
    A("1.0 h", "Tyrone", "1", ["n-poblacion"],
      "1.2 Convertir la población en capa de puntos",
      ["Unir el CSV del PDOT con las coordenadas que levanto Freddy.",
       "Revisar las comunidades que Freddy marcó en rojo y resolverlas con el mapa del PDOT.",
       "Exportar a `comunidades_el_valle.gpkg` en EPSG:32717."],
      "`pipeline/datos/comunidades_el_valle.gpkg` (puntos con población).",
      "Todos los puntos caen dentro del límite de El Valle y ninguna comunidad quedó sin "
      "coordenada.",
      "gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs=4326)"
      ".to_crs(32717).to_file('comunidades_el_valle.gpkg')"),
    A("1.0 h", "Tyrone", "1", ["n-radiobases", "in-radiobases"],
      "1.3 Extraer las radiobases 4G de las tres operadoras",
      ["Leer las carpetas `Ubicaciones de Radiobase/CONECEL`, `/OTECEL` y `/CNT`.",
       "Quedarse solo con los registros de tecnología 4G/LTE y armar una tabla única con "
       "operador, lat, lon, altura de antena, azimut y banda si existen.",
       "Recortar a El Valle más un buffer de 5 km (las radiobases de fuera también cubren "
       "dentro, y eso importa para `dist_rb4g_km`)."],
      "`pipeline/datos/radiobases_4g.gpkg` con el campo operador.",
      "El conteo por operador cuadra con el archivo original de ARCOTEL y todos los puntos "
      "caen dentro del bbox de El Valle ampliado 5 km.",
      None),
    A("1.5 h", "Tyrone", "aprender", [],
      "Sesión RF 3 - Las perillas del bosque",
      ["Sobre el ejemplo, barrer `n_estimators` en 5, 25, 100 y 500 y anotar el F1 de cada uno.",
       "Barrer `max_depth` en 2, 5, 10 y None, y `min_samples_leaf` en 1, 5 y 20.",
       "Graficar F1 frente a cada perilla y guardar la figura.",
       "Escribir la conclusión práctica: cuál perilla movió más el resultado y cuál casi nada."],
      "`pipeline/figuras/rf_hiperparámetros_demo.png` + conclusión en la bitácora.",
      "Puedes decir, sin dudar, cuál de las tres perillas controla el sobreajuste y cuál "
      "solo hace el cálculo más lento.",
      "for n in [5,25,100,500]: RandomForestClassifier(n_estimators=n, random_state=42)",
      {"que": "Popup 3.3 del roadmap, 'Ajustar los hiperparámetros'",
       "donde": "/roadmap -> Etapa 3"}),
  ]),

  D("2026-09-24", "Depurar las radiobases y entender el sobreajuste", [
    A("2.0 h", "Tyrone", "1", ["n-radiobases"],
      "1.3 Depurar duplicados y sectores",
      ["Detectar torres repetidas: varios registros a menos de 25 m son sectores de la misma "
       "estación, no estaciones distintas.",
       "Agrupar por cercanía y dejar una fila por emplazamiento con un campo `n_sectores`.",
       "Contar cuántos emplazamientos 4G quedan dentro de El Valle. Anotar el número: con "
       "esos emplazamientos se calibran los umbrales del etiquetado (riesgo R2)."],
      "`radiobases_4g.gpkg` depurado + conteo de emplazamientos dentro de la parroquia.",
      "No quedan dos puntos a menos de 25 m y el número de emplazamientos dentro de El Valle "
      "está escrito en la bitácora.",
      "gdf.geometry.buffer(25).unary_union  # o sklearn.cluster.DBSCAN(eps=25, min_samples=1)"),
    A("1.5 h", "Tyrone", "aprender", [],
      "Sesión RF 4 - Sobreajuste: verlo, no solo entenderlo",
      ["Entrenar el ejemplo con `max_depth=None` e imprimir el F1 en entrenamiento y en "
       "prueba. Anotar la diferencia.",
       "Repetir con `max_depth=3`. Anotar de nuevo.",
       "Hacer lo mismo con un solo árbol (`n_estimators=1`) y con 500.",
       "Escribir la regla práctica que acabas de comprobar: cuando train sube y test baja, "
       "el modelo esta memorizando."],
      "Tabla de 4 filas (train F1 / test F1) en la bitácora.",
      "Puedes mostrar con números propios por qué un árbol solo no sirve y el bosque sí.",
      "modelo.score(X_train, y_train) vs modelo.score(X_test, y_test)"),
  ]),

  D("2026-09-25", "Primera reunión y revisión visual en QGIS", [
    A("1.0 h", "Los dos", "gestion", [],
      "Reunión 1 con el director",
      ["Presentar este cronograma y pedir que valide el plazo del 6 de noviembre.",
       "Validar el alcance completo: las 3 mallas de celdas, un modelo por malla.",
       "Plantear la decisión pendiente: qué significa exactamente 'buen sitio' (criterio de "
       "etiquetado). Pedir que la respuesta llegue antes del 14 de octubre.",
       "Acordar que en cada reunión se enseña un producto, no un avance verbal."],
      "Acta de una página en `Documentos/actas/2026-09-25.md`.",
      "El acta tiene la lista de acuerdos y la fecha límite de la decisión de etiquetado.",
      None),
    A("2.5 h", "Tyrone", "1", ["n-qgis"],
      "1.4 Revisar las seis capas en QGIS",
      ["Crear el proyecto `pipeline/qgis/el_valle.qgz` con el CRS fijado a EPSG:32717.",
       "Cargar las seis capas y mirarlas superpuestas sobre el límite de la parroquia.",
       "Anotar los tres defectos clasicos: capas desplazadas (CRS mal declarado), geometrías "
       "inválidas y huecos de cobertura donde debería haber dato.",
       "Dejar la lista de defectos escrita; mañana se corrigen."],
      "`pipeline/qgis/el_valle.qgz` + `salidas/defectos_capas.md`.",
      "Las seis capas se ven alineadas sobre el límite y la lista de defectos está escrita "
      "con el nombre de la capa afectada.",
      None),
  ]),

  D("2026-09-26", "Corregir los defectos y empezar el script que lo rehace todo", [
    A("1.0 h", "Tyrone", "1", ["n-qgis"],
      "1.4 Corregir lo detectado",
      ["Reparar geometrías inválidas (Vectorial > Herramientas de geometría > Corregir).",
       "Recortar todas las capas al límite de El Valle más 2 km.",
       "Revisar el DEM: huecos, valores absurdos y unidades (metros)."],
      "Capas corregidas en `datos/normalizado/`.",
      "`gdf.is_valid.all()` devuelve True para todas las capas vectoriales y el DEM no tiene "
      "celdas con valores fuera del rango 2300-3400 m.",
      None),
    A("1.0 h", "Tyrone", "1", ["n-python"],
      "1.5 Escribir `01_normalizar.py`",
      ["Un script que lea cada fuente cruda, la reproyecte a EPSG:32717, valide la geometría "
       "y la guarde en `datos/normalizado/`.",
       "Nada de pasos manuales: si hubo un arreglo a mano en QGIS, se traduce a código.",
       "Que imprima un resumen por capa: entidades, CRS, extensión."],
      "`pipeline/scripts/01_normalizar.py`.",
      "Borrando `datos/normalizado/` y ejecutando el script, todo se regenera idéntico sin "
      "tocar QGIS.",
      "python scripts/01_normalizar.py"),
    A("1.5 h", "Tyrone", "aprender", [],
      "Sesión RF 5 - Guardar, cargar y no perder la reproducibilidad",
      ["Guardar el modelo del ejemplo con `joblib.dump` y volver a cargarlo en otro script.",
       "Comprobar que el modelo cargado predice exactamente lo mismo.",
       "Montar el mismo flujo dentro de un `Pipeline` de scikit-learn.",
       "Anotar la regla: toda semilla se fija y se escribe en la memoria."],
      "`pipeline/scripts/demo_joblib.py` + nota en la bitácora.",
      "Dos ejecuciones distintas del script dan exactamente la misma predicción para la "
      "misma celda.",
      "import joblib; joblib.dump(modelo, 'modelo.pkl'); joblib.load('modelo.pkl')"),
  ]),
 ],
},

# ==========================  SEMANA 2  ==============================================
{
 "n": 2, "desde": "2026-09-28", "hasta": "2026-10-03",
 "titulo": "Producto 1, diagnóstico del déficit 4G y las tres mallas",
 "objetivo": "Cerrar la Etapa 1 con la base de datos geoespacial y dejar delimitado, con "
             "números, donde falta 4G en El Valle.",
 "freddy": [
   F("Digitalizar la infraestructura clave", "5 h", ["in-infraestructura"],
     "Sobre el mapa de OSM y la lista del PDOT, marcar como puntos: escuelas, centros de "
     "salud y urbanizaciones o lotizaciones de El Valle. Una fila por sitio, con nombre y "
     "tipo. Si dudas si algo es escuela o colegio, ponlo como escuela y anotalo.",
     "`pipeline/datos/infraestructura_el_valle.csv` con columnas nombre, tipo, lat, lon.",
     "Cada escuela y centro de salud que aparece en el PDOT esta en la tabla, y ningún "
     "punto cae fuera del límite de la parroquia."),
   F("Cargar las radiobases existentes en Radio Mobile", "4 h", ["n-radiomobile"],
     "Con el archivo `radiobases_4g.gpkg` exportado a CSV, crear en Radio Mobile una unidad "
     "por radiobase con su latitud, longitud y altura de antena. Usar siempre las mismas "
     "unidades y el mismo sistema de coordenadas. Seguir la checklist paso a paso.",
     "Archivo .net de Radio Mobile con todas las radiobases cargadas.",
     "El número de unidades en Radio Mobile es igual al número de filas del CSV, y al "
     "hacer clic en una unidad su altitud coincide con la del terreno."),
 ],
 "dias": [

  D("2026-09-28", "Consolidar todo en un solo archivo", [
    A("2.0 h", "Tyrone", "1", ["n-python"],
      "1.5 Construir el GeoPackage único",
      ["Escribir `02_construir_geodb.py`: toma las capas normalizadas y las escribe como "
       "tablas de un único GeoPackage `el_valle.gpkg`.",
       "Una tabla por capa, con nombres homogeneos en minuscula y sin tildes.",
       "Añadir una tabla `metadatos` con fuente, fecha y CRS de cada capa."],
      "`pipeline/datos/el_valle.gpkg`.",
      "`gpd.list_layers('el_valle.gpkg')` lista las seis capas más `metadatos`, y todas "
      "declaran EPSG:32717.",
      "python scripts/02_construir_geodb.py"),
    A("1.5 h", "Tyrone", "1", ["n-python"],
      "1.5 Control de calidad automático",
      ["Añadir al script un bloque de QC: conteo por capa, CRS, extensión, porcentaje de "
       "nulos por columna y geometrías inválidas.",
       "Volcar el resultado a `salidas/qc_base.csv`.",
       "Revisar fila por fila: cualquier porcentaje de nulos superior al 5 % se investiga."],
      "`pipeline/salidas/qc_base.csv`.",
      "Ninguna capa tiene geometrías inválidas y todas las columnas criticas (población, "
      "operador, altura) tienen 0 % de nulos.",
      None),
  ]),

  D("2026-09-29", "Cerrar la Etapa 1", [
    A("1.5 h", "Tyrone", "1", ["d-capas"],
      "Decisión: ¿las capas son consistentes y completas?",
      ["Pasar la lista de verificación del diagrama: misma proyección, cubren todo el límite, "
       "sin duplicados, nombres de atributos homogeneos, sin huecos de dato.",
       "Si algo falla, se vuelve a 1.4 hoy mismo (hay margen).",
       "Escribir la respuesta con evidencia: cada punto de la lista con su número."],
      "`salidas/checklist_d-capas.md` con las cinco comprobaciones respondidas.",
      "Las cinco comprobaciones están en verde y firmadas con la fecha.",
      None),
    A("1.0 h", "Tyrone", "1", ["n-basedatos"],
      "PRODUCTO 1: base de datos geoespacial",
      ["Escribir el diccionario de datos: para cada tabla, cada campo con su tipo, unidad, "
       "rango y fuente.",
       "Etiquetar la versión (`el_valle_v1.gpkg`) y anotar la fecha de congelación.",
       "Hacer copia de respaldo fuera de la PC."],
      "`datos/el_valle.gpkg` + `datos/DICCIONARIO.md`. Primer producto del roadmap cerrado.",
      "Otra persona puede abrir el GeoPackage y entender qué es cada campo sin preguntarte.",
      None),
    A("1.0 h", "Tyrone", "memoria", [],
      "Memoria 4.1: recopilación y estructuración de datos",
      ["Redactar la sección con lo que realmente hiciste, no con lo que planeabas hacer.",
       "Incluir la tabla del inventario de fuentes y el diccionario resumido.",
       "Citar ARCOTEL y el PDOT con el formato de `referencias.bib`."],
      "Sección 4.1 en `Memoria/sections/04_Metodologia.tex`.",
      "El capítulo compila sin errores y la tabla de fuentes aparece referenciada en el texto.",
      "cd Memoria && pdflatex TFG.tex"),
  ]),

  D("2026-09-30", "Cuánta cobertura 4G hay hoy en El Valle", [
    A("2.0 h", "Tyrone", "2", ["n-diagnostico"],
      "2.1 Diagnosticar la cobertura 4G por área",
      ["Cruzar las bandas de cobertura 4G de Claro, Movistar y CNT con el límite parroquial.",
       "Calcular, por operador y por nivel de señal, el área en km2 y el porcentaje de la "
       "parroquia.",
       "Calcular el mapa de 'mejor nivel entre operadoras' (el que un usuario podría "
       "conseguir cambiando de operadora)."],
      "`salidas/diagnostico_area.csv` + capa `mejor_nivel_4g.gpkg`.",
      "Los porcentajes por operador suman coherentemente y el área total cruzada coincide "
      "con el área de la parroquia declarada por el límite oficial.",
      None),
    A("1.5 h", "Tyrone", "2", ["n-diagnostico"],
      "2.1 Diagnosticar la cobertura por población",
      ["Cruzar la capa de comunidades con el mapa de mejor nivel.",
       "Calcular cuánta gente vive bajo cada nivel de señal.",
       "Generar la figura de barras por comunidad que irá a la memoria."],
      "`salidas/diagnostico_poblacion.csv` + `figuras/cobertura_por_comunidad.png`.",
      "La suma de población de la tabla es igual al total parroquial, y la figura esta a "
      "300 dpi con la leyenda legible.",
      None),
  ]),

  D("2026-10-01", "Dibujar el déficit", [
    A("2.0 h", "Tyrone", "2", ["n-deficit"],
      "2.2 Definir el umbral y generar la capa de déficit",
      ["Fijar por escrito el criterio operativo de 'sin 4G útil': RSRP por debajo de "
       "-120 dBm o ausencia de banda 4G, en las tres operadoras a la vez.",
       "Generar `deficit_4g.gpkg` como la zona de El Valle que cumple ese criterio.",
       "Justificar el umbral con una cita del marco teórico (no inventarlo)."],
      "`datos/deficit_4g.gpkg` + párrafo de justificación del umbral.",
      "La capa cubre solo zonas donde ninguna de las tres operadoras alcanza el umbral, "
      "comprobado visualmente en tres puntos al azar.",
      None),
    A("1.5 h", "Tyrone", "2", ["n-deficit"],
      "2.2 Cuantificar el déficit",
      ["Medir el déficit en km2 y en habitantes.",
       "Comparar con lo que declara el PDOT sobre conectividad: ¿coincide o contradice?",
       "Preparar el mapa del déficit para enseñarlo mañana al director."],
      "`salidas/deficit_resumen.csv` + `figuras/mapa_deficit.png`.",
      "Tienes una frase del tipo 'X km2 (Y % de la parroquia) y Z habitantes sin 4G útil', "
      "con los números reales.",
      None),
  ]),

  D("2026-10-02", "Reunión y las tres mallas", [
    A("1.0 h", "Los dos", "gestion", [],
      "Reunión 2 con el director",
      ["Enseñar el Producto 1 y el mapa de déficit.",
       "Validar el umbral de -120 dBm: es la decisión metodológica más delicada de la "
       "Etapa 2 y conviene que quede respaldada por el director.",
       "Recordar la decisión pendiente de etiquetado (vence el 14 de octubre)."],
      "Acta en `Documentos/actas/2026-10-02.md`.",
      "El umbral queda aprobado por escrito o con una alternativa acordada.",
      None),
    A("2.5 h", "Tyrone", "2", ["n-mallas", "c-100", "c-250", "c-500"],
      "2.3 Crear las tres mallas de celdas",
      ["Generar mallas regulares de 100 m, 250 m y 500 m recortadas al límite de El Valle.",
       "Dar a cada celda un identificador estable (`id_celda`) y guardar su centroide.",
       "Anotar el número de celdas de cada malla. Orden de magnitud esperado: ~4200, ~680 "
       "y ~170 para una parroquia de unos 42 km2.",
       "ALERTA: si la malla de 500 m baja de 200 celdas, queda marcada como sacrificable "
       "(riesgo R1): con tan pocas filas el modelo no puede aprender nada sólido."],
      "`datos/malla_100.gpkg`, `malla_250.gpkg`, `malla_500.gpkg` + conteos.",
      "Las tres mallas cubren el límite completo, ningún `id_celda` se repite y los tres "
      "conteos están anotados en la bitácora.",
      None),
  ]),

  D("2026-10-03", "Las primeras cuatro variables", [
    A("3.5 h", "Tyrone", "2", ["n-variables", "g-cobertura"],
      "2.4 Grupo cobertura: las 4 variables de señal",
      ["`deficit_4g`: porcentaje del área de la celda con RSRP por debajo de -120 dBm.",
       "`clase_4g`: nivel de RSRP predominante dentro de la celda.",
       "`dist_rb4g_km`: distancia al emplazamiento 4G más cercano (incluidas las de fuera "
       "de la parroquia).",
       "`n_rb4g_2km`: cuántas radiobases 4G hay a menos de 2 km del centroide.",
       "Calcularlas para las tres mallas con el mismo script parametrizado por tamaño."],
      "`salidas/var_cobertura_{100,250,500}.csv` + `scripts/03_var_cobertura.py`.",
      "Ninguna celda tiene nulos en las cuatro columnas y el histograma de cada variable "
      "se reviso a ojo en busca de valores imposibles.",
      "python scripts/03_var_cobertura.py --malla 100"),
  ]),
 ],
},

# ==========================  SEMANA 3  ==============================================
{
 "n": 3, "desde": "2026-10-05", "hasta": "2026-10-10",
 "titulo": "Las 19 variables por celda",
 "objetivo": "Terminar el sábado con tres tablas (una por malla) de 19 columnas, revisadas "
             "y sin nulos. Es la semana con más riesgo de atasco técnico.",
 "freddy": [
   F("Digitalizar la red vial de El Valle", "5 h", ["in-infraestructura", "g-viabilidad"],
     "Descargar de OSM las vías de El Valle con el complemento QuickOSM de QGIS "
     "(key=highway). Revisar que no falte ninguna vía principal comparando con el mapa del "
     "PDOT. Exportar a GeoPackage en EPSG:32717. No editar geometrías: solo descargar, "
     "recortar al límite más 2 km y verificar.",
     "`pipeline/datos/vias_el_valle.gpkg`.",
     "Las vías cubren toda la parroquia, la capa está en EPSG:32717 y al superponerla sobre "
     "una imagen satelital las líneas caen sobre las carreteras."),
   F("Exportar los mapas de QGIS a figuras de la memoria", "3 h", [],
     "Con los proyectos QGIS ya armados, exportar cada mapa a PNG de 300 dpi usando el "
     "mismo Diseño de impresión: titulo, escala gráfica, flecha de norte y leyenda. Guardar "
     "en `Memoria/fig/` con nombres en minuscula y sin espacios.",
     "Figuras del diagnóstico y del déficit listas en `Memoria/fig/`.",
     "Cada PNG abre a 300 dpi, tiene escala y norte, y su nombre sigue la convención de "
     "`Memoria/ESTILO_FIGURAS.md`."),
 ],
 "dias": [

  D("2026-10-05", "Topografía: altura y pendiente", [
    A("2.0 h", "Tyrone", "2", ["g-topografia"],
      "2.4 Altitud media, altitud máxima y pendiente",
      ["Con `rasterstats` sobre `dem_el_valle_utm17s_30m.tif`, calcular por celda "
       "`alt_media_m` y `alt_max_m`.",
       "Generar el raster de pendiente y promediarlo por celda -> `pendiente_deg`.",
       "Comprobar tres celdas a mano en QGIS contra el valor del script."],
      "`salidas/var_topografia_a_{100,250,500}.csv`.",
      "Las tres celdas comprobadas a mano coinciden con el script, y ninguna pendiente sale "
      "fuera del rango 0-60 grados.",
      "from rasterstats import zonal_stats; zonal_stats(malla, dem, stats=['mean','max'])"),
    A("1.5 h", "Tyrone", "2", ["g-topografia"],
      "2.4 Posición topográfica (TPI)",
      ["Entender primero que mide el TPI: la diferencia entre la altura de la celda y la "
       "media de su vecindario. Positivo = loma, negativo = hondonada, cerca de 0 = ladera "
       "o llano.",
       "Calcularlo con una ventana móvil sobre el DEM y promediarlo por celda.",
       "Pintarlo en QGIS y comprobar que las lomas conocidas salen en positivo."],
      "`tpi_m` anadida a la tabla de topografía + figura de control.",
      "Al pintar el TPI sobre el relieve, las cimas aparecen claras y los cauces oscuros: "
      "si sale al reves, el signo esta invertido.",
      None),
  ]),

  D("2026-10-06", "La variable cara: visibilidad", [
    A("3.5 h", "Tyrone", "2", ["g-topografia"],
      "2.4 Visibilidad: cuánto terreno ve cada celda",
      ["Calcular el viewshed desde el centroide de cada celda (antena a 30 m) y medir el "
       "área visible en km2 -> `visibilidad_km2`.",
       "Empezar por la malla de 500 m (pocas celdas) para medir cuánto tarda una celda; "
       "multiplicar por 4200 antes de lanzar la de 100 m.",
       "Límite DE TIEMPO: si la proyección pasa de 3.5 h, parar y aplicar el plan B del "
       "riesgo R3 (calcular en 250 m e interpolar, o sustituir por TPI más altura relativa "
       "a 2 km). No se negocia: esta variable no vale un día de atraso."],
      "`visibilidad_km2` en las mallas que hayan cabido + decisión anotada.",
      "O bien las tres mallas tienen la variable, o está escrito en la bitácora que se "
      "aplicó el plan B y por qué.",
      "gdal_viewshed / GRASS r.viewshed sobre el DEM, por lotes"),
  ]),

  D("2026-10-07", "Beneficio social: repartir la población", [
    A("2.0 h", "Tyrone", "2", ["g-social"],
      "2.4 Población y densidad por celda",
      ["Repartir la población de cada comunidad sobre el territorio con el método del "
       "círculo de área equivalente que describe el roadmap.",
       "Ponderar por el área de solape entre el círculo y cada celda.",
       "Obtener `poblacion` y `densidad_hab_km2`.",
       "Comprobación obligatoria: la suma de `poblacion` sobre todas las celdas debe dar el "
       "total parroquial."],
      "`salidas/var_social_a_{100,250,500}.csv`.",
      "La suma de la columna población en cada malla difiere menos del 2 % del total del "
      "PDOT; si no, el reparto tiene un error de área.",
      None),
    A("1.5 h", "Tyrone", "2", ["g-social"],
      "2.4 Población sin cobertura 4G",
      ["`pob_sin_4g` = población de la celda x fracción del área de la celda en déficit.",
       "Sumar sobre toda la parroquia y contrastar con el número del día 1 de octubre: "
       "deben parecerse.",
       "Si difieren mucho, el error esta en el reparto de población o en la capa de déficit."],
      "`pob_sin_4g` anadida.",
      "El total de `pob_sin_4g` esta dentro del 10 % del valor calculado el 1 de octubre "
      "por otro camino.",
      None),
  ]),

  D("2026-10-08", "Equipamientos y validación cruzada espacial", [
    A("2.0 h", "Tyrone", "2", ["g-social"],
      "2.4 Escuelas, salud y urbanizaciones",
      ["Cruzar la capa de infraestructura de Freddy con cada malla.",
       "Contar por celda: `n_escuelas`, `n_salud`, `n_urbanizaciones`.",
       "Revisar que ninguna escuela quede fuera de todas las celdas (error de recorte)."],
      "`n_escuelas`, `n_salud` y `n_urbanizaciones` en la tabla social.",
      "La suma de `n_escuelas` sobre todas las celdas es igual al número de escuelas de la "
      "capa original. Lo mismo para salud y urbanizaciones.",
      None),
    A("1.5 h", "Tyrone", "aprender", [],
      "Sesión RF 6 - Validación cruzada espacial",
      ["Entender el problema con un ejemplo: si dos celdas vecinas caen una en "
       "entrenamiento y otra en prueba, el modelo 'ya vio' la respuesta y el F1 sale inflado.",
       "Implementar `GroupKFold` sobre el ejemplo sintético usando bloques de 1 km como "
       "grupos.",
       "Comparar el F1 con `KFold` normal frente a `GroupKFold`: anotar cuánto baja.",
       "Escribir la conclusión: cuál de los dos números iría a la memoria y por qué."],
      "Comparación KFold vs GroupKFold escrita en la bitácora.",
      "Puedes justificar en una frase, ante el tribunal, por qué no usaste un split "
      "aleatorio corriente.",
      "from sklearn.model_selection import GroupKFold, cross_val_score",
      {"que": "Popup 2.8 del roadmap, 'Balancear y dividir cada tabla'",
       "donde": "/roadmap -> Etapa 2"}),
  ]),

  D("2026-10-09", "Reunión y viabilidad de instalación", [
    A("1.0 h", "Los dos", "gestion", [],
      "Reunión 3 con el director",
      ["Enseñar las 19 variables calculadas y las tres mallas.",
       "CERRAR HOY la definición de 'buen sitio' (la decisión C5): sin ella no se puede "
       "etiquetar el miércoles 14.",
       "Enseñar el mapa de idoneidad de prueba si ya lo tienes."],
      "Acta con la definición de 'buen sitio' escrita y aprobada.",
      "La definición esta en el acta con sus umbrales, no como idea general.",
      None),
    A("2.5 h", "Tyrone", "2", ["g-viabilidad", "in-suelo"],
      "2.4 Grupo viabilidad: las 4 últimas variables",
      ["`dist_via_m`: distancia del centroide a la vía más cercana (capa de Freddy).",
       "`uso_suelo`: clase dominante dentro de la celda.",
       "`conductividad_S_m`: traducir la clase de uso de suelo a conductividad y "
       "permitividad con la tabla de SUPERTEL; dejar la tabla de conversión documentada.",
       "`exclusion`: marcar con 1 las celdas donde no se puede construir (cauces, "
       "pendientes extremas, áreas protegidas)."],
      "`salidas/var_viabilidad_{100,250,500}.csv` + tabla de conversión documentada.",
      "Ninguna celda tiene `uso_suelo` vacio y la tabla de conversión tiene una fila por "
      "clase de suelo presente en El Valle.",
      None),
  ]),

  D("2026-10-10", "Juntar las 19 columnas", [
    A("2.0 h", "Tyrone", "2", ["n-variables"],
      "2.4 Consolidar las tres tablas de variables",
      ["Unir los cuatro grupos por `id_celda` para cada malla.",
       "Resultado: `tabla_variables_{100,250,500}.csv` con `id_celda`, `x`, `y` y las 19 "
       "variables.",
       "Fijar el orden de columnas y los nombres definitivos: a partir de aquí no se "
       "renombra nada."],
      "`datos/tabla_variables_{100,250,500}.csv`.",
      "Las tres tablas tienen exactamente las mismas 22 columnas en el mismo orden, y el "
      "número de filas coincide con el de celdas de cada malla.",
      None),
    A("1.5 h", "Tyrone", "2", ["n-variables"],
      "2.4 Control de calidad de las variables",
      ["Buscar nulos, rangos imposibles y celdas de borde con área parcial.",
       "Decidir y documentar que se hace con las celdas de borde: descartarlas o "
       "normalizar sus variables por área.",
       "Guardar el informe de QC."],
      "`salidas/qc_variables.csv` + decisión sobre celdas de borde.",
      "Cero nulos en las 19 columnas de las tres tablas, y la regla de celdas de borde "
      "está escrita.",
      None),
  ]),
 ],
},

# ==========================  SEMANA 4  ==============================================
{
 "n": 4, "desde": "2026-10-12", "hasta": "2026-10-17",
 "titulo": "Explorar, etiquetar y construir las tres tablas de entrenamiento",
 "objetivo": "Llegar al sábado con el Producto 2 cerrado: tres tablas (una por malla) "
             "balanceadas y divididas, listas para entrenar.",
 "freddy": [
   F("Cargar los tres escenarios base en Radio Mobile", "5 h", ["n-radiomobile", "n-escenario0"],
     "En el archivo de Radio Mobile ya montado, configurar las propiedades de red: banda "
     "LTE (1900 MHz salvo que Tyrone indique otra), potencia, altura y ganancia según la "
     "tabla que te pase. Guardar tres copias del archivo, una por escenario, aún vacias.",
     "Tres archivos .net nombrados escenario0, escenario1 y escenario2.",
     "Los tres archivos abren sin error y las propiedades de red son idénticas en los tres "
     "(solo cambian las unidades que se añadirán después)."),
   F("Revisar la ortografía y las referencias cruzadas del capítulo 4", "3 h", [],
     "Leer el capítulo 4 de la memoria buscando solo tres cosas: faltas de ortografía, "
     "figuras citadas en el texto que no existen, y tablas sin título. Anotar cada hallazgo "
     "con el número de línea. No corregir el contenido técnico.",
     "Lista de hallazgos en `Documentos/revisiones/cap4_freddy.md`.",
     "Cada hallazgo tiene número de línea y cita textual; la lista está ordenada por línea."),
 ],
 "dias": [

  D("2026-10-12", "Mirar los datos antes de modelar", [
    A("2.0 h", "Tyrone", "2", ["n-exploratorio"],
      "2.5 Estadísticos descriptivos e histogramas",
      ["Para cada variable y cada malla: mínimo, máximo, media, mediana, desviación y "
       "percentiles 5 y 95.",
       "Un histograma por variable, en una rejilla de figuras.",
       "Marcar las variables con distribuciones muy sesgadas: son candidatas a "
       "transformación logarítmica."],
      "`salidas/exploratorio_descriptivos.csv` + `figuras/histogramas_{malla}.png`.",
      "Tienes una frase por variable describiendo su forma, y las sesgadas están marcadas.",
      "df.describe(percentiles=[.05,.25,.5,.75,.95])"),
    A("1.5 h", "Tyrone", "2", ["n-exploratorio"],
      "2.5 Matriz de correlación",
      ["Calcular la correlación de Spearman entre las 19 variables (Spearman y no Pearson: "
       "no supone relación lineal).",
       "Dibujar el mapa de calor y ordenarlo por agrupamiento.",
       "Listar todos los pares con |rho| mayor que 0.8 para revisarlos mañana."],
      "`figuras/correlacion_{malla}.png` + lista de pares correlacionados.",
      "La figura es legible con las 19 etiquetas y la lista de pares está escrita.",
      "df.corr(method='spearman')"),
  ]),

  D("2026-10-13", "Quitar lo que sobra", [
    A("1.5 h", "Tyrone", "2", ["d-redundantes"],
      "Decisión: ¿hay variables que dicen casi lo mismo?",
      ["Aplicar la regla del diagrama: |rho| mayor que 0.9 significa que una de las dos "
       "sobra.",
       "Para cada par, decidir cuál se queda con un criterio escrito: la más interpretable "
       "para un ingeniero de telecomunicaciones.",
       "Ejemplo típico: `alt_media_m` y `alt_max_m` suelen ir juntas."],
      "`salidas/decision_redundantes.md` con cada par y la variable elegida.",
      "Cada par correlacionado tiene una decisión con su justificación de una línea.",
      None),
    A("2.0 h", "Tyrone", "2", ["n-eliminar"],
      "2.6 Quitar redundancias y recalcular p",
      ["Eliminar las columnas descartadas de las tres tablas.",
       "Anotar el nuevo número de variables p y recalcular m = raíz(p), que es lo que usara "
       "el bosque en cada nodo.",
       "Guardar las tablas reducidas SIN borrar las completas: el 3.7 comparara ambas."],
      "`datos/tabla_variables_{malla}_reducida.csv` + valor de p y m anotados.",
      "Las tablas reducidas tienen p columnas de variables y el valor de m está escrito "
      "en la bitácora para citarlo en la memoria.",
      None),
  ]),

  D("2026-10-14", "Etiquetar con la regla calibrada", [
    A("1.0 h", "Tyrone", "2", ["n-etiquetas"],
      "2.7 Escribir la definición formal de 'buen sitio'",
      ["Pasar a texto, con umbrales numéricos, lo acordado con el director el 9 de octubre.",
       "Esta definición es la bisagra de toda la tesis: si cambia después, hay que "
       "reentrenar todo.",
       "Guardarla como sección de la memoria, no solo como nota."],
      "Sección 4.2.3 de la memoria con la definición y sus umbrales.",
      "La definición se puede programar sin ambigüedad: cada condición tiene variable, "
      "operador y número.",
      None),
    A("2.5 h", "Tyrone", "2", ["n-regla"],
      "2.7 Calibrar la regla con las radiobases existentes y etiquetar",
      ["Medir sobre cada emplazamiento 4G existente la pendiente, la distancia a la vía más "
       "cercana y la población de su entorno: ese conjunto de valores es el perfil de sitio "
       "viable que las operadoras ya validaron construyendo.",
       "Sacar los umbrales de esas distribuciones: percentil 90 para la pendiente y la "
       "distancia a la vía, percentil 10 para la población. Los fija la realidad, no tú.",
       "Etiquetar con 1 las celdas con déficit 4G alto que caen dentro del perfil, y con 0 "
       "el resto, en las tres mallas.",
       "CONTROL DE RIESGO R2: contar los positivos de cada malla. Si bajan del 5 % de las "
       "celdas, ampliar los percentiles (95 y 5) y documentar el cambio."],
      "`datos/etiquetas_{malla}.csv` + tabla de umbrales con el percentil que los origina.",
      "Cada malla tiene su conteo de 1 y 0 anotado, cada umbral dice de qué percentil salió "
      "y el porcentaje de positivos está entre el 5 % y el 30 %.",
      None),
  ]),

  D("2026-10-15", "Probar los umbrales y cerrar el Producto 2", [
    A("2.0 h", "Tyrone", "2", ["n-regla"],
      "2.7 Sensibilidad de los umbrales del etiquetado",
      ["Repetir el etiquetado con percentiles más anchos (95 y 5) y más estrechos (85 y 15).",
       "Anotar cuántas celdas cambian de etiqueta en cada caso: si el mapa de positivos "
       "aguanta, la regla es robusta, y eso se defiende en la memoria.",
       "Elegir el juego de percentiles definitivo y dejar escrito por qué.",
       "Esta prueba ocupa el lugar de la vieja comparación entre dos estrategias: ahora hay "
       "una sola regla, pero calibrada y con su análisis de sensibilidad."],
      "`salidas/sensibilidad_umbrales.csv` + un párrafo de conclusión en la bitácora.",
      "Para cada juego de percentiles está el número de positivos por malla y el porcentaje "
      "de celdas que cambian de etiqueta frente al caso base.",
      None),
    A("1.5 h", "Tyrone", "2", ["n-tablas"],
      "PRODUCTO 2: las tres tablas de entrenamiento",
      ["Unir variables y etiqueta en una tabla por malla: tres tablas en total.",
       "Nombrarlas con una convención fija: `entrenamiento_{malla}.csv`.",
       "Tabla resumen con filas, positivos, negativos y porcentaje de positivos de cada una."],
      "Las tres tablas + `salidas/resumen_tablas.csv`. Segundo producto cerrado.",
      "Existen exactamente tres archivos, todos con la columna `y` binaria y sin nulos.",
      None),
  ]),

  D("2026-10-16", "Reunión y preparar el examen del modelo", [
    A("1.0 h", "Los dos", "gestion", [],
      "Reunión 4 con el director",
      ["Enseñar el Producto 2 y el balance de clases de cada tabla.",
       "Discutir el riesgo R2 si alguna malla quedó con pocos positivos, y enseñar la "
       "prueba de sensibilidad de los umbrales.",
       "Avisar de que la semana que viene es la del modelo: si hace falta una consulta "
       "extra, pedirla ahora."],
      "Acta en `Documentos/actas/2026-10-16.md`.",
      "El acta recoge la postura del director sobre el balance de clases.",
      None),
    A("2.5 h", "Tyrone", "2", ["n-balanceo"],
      "2.8 Balancear y dividir las tres tablas",
      ["Compensar el desbalance con `class_weight='balanced'` (y dejar anotado por qué no "
       "se usa sobremuestreo).",
       "Apartar el 30 % de prueba de forma estratificada y con semilla fija.",
       "Construir los grupos espaciales: bloques de 1 km que serviran de `groups` en la "
       "validación cruzada.",
       "Guardar los índices del split en disco: el examen final debe ser el mismo para las "
       "tres mallas."],
      "`datos/splits/{malla}_train.csv` y `_test.csv` + bloques de 1 km.",
      "Las tres mallas usan el mismo procedimiento y la misma semilla, y ninguna "
      "celda aparece a la vez en train y en test.",
      "from sklearn.model_selection import train_test_split  # stratify=y, random_state=42"),
  ]),

  D("2026-10-17", "Escribir lo hecho y ver el primer mapa", [
    A("2.0 h", "Tyrone", "memoria", [],
      "Memoria 4.2: diagnóstico, mallas y variables",
      ["Redactar con las tablas y figuras que ya existen: nada de escribir primero y "
       "generar después.",
       "Incluir la tabla de las 19 variables con su definición, unidad y fuente.",
       "Incluir la justificación del umbral de déficit y de los umbrales de etiquetado."],
      "Sección 4.2 completa en `Memoria/sections/04_Metodologia.tex`.",
      "El capítulo compila, todas las figuras citadas existen y la tabla de variables tiene "
      "las 19 filas.",
      "cd Memoria && pdflatex TFG.tex && bibtex TFG && pdflatex TFG.tex"),
    A("1.5 h", "Tyrone", "aprender", [],
      "Sesión RF 7 - Del DataFrame al mapa",
      ["Entrenar un Random Forest rápido sobre `entrenamiento_250.csv` (sin ajustar nada).",
       "Usar `predict_proba` para sacar la probabilidad de clase 1 de cada celda.",
       "Unir esa probabilidad a la malla y pintarla en QGIS con una rampa de color.",
       "Mirar el mapa: ¿tiene sentido físico? ¿Las zonas altas del ranking coinciden con "
       "donde intuyes que falta cobertura?"],
      "`figuras/idoneidad_prueba.png` - tu primer mapa de idoneidad.",
      "El mapa existe y puedes explicar en voz alta por qué una zona concreta salio alta y "
      "otra baja.",
      "proba = modelo.predict_proba(X)[:, 1]"),
  ]),
 ],
},

# ==========================  SEMANA 5  ==============================================
{
 "n": 5, "desde": "2026-10-19", "hasta": "2026-10-24",
 "titulo": "Random Forest: las tres mallas y los Productos 3 y 4",
 "objetivo": "Cerrar la Etapa 3 completa: tres modelos entrenados y comparados, uno por "
             "malla, modelo ganador elegido, mapa de idoneidad y ubicaciones recomendadas.",
 "nota": "Los datos son pequenos (la malla más grande ronda las 4200 filas), así que el "
         "cuello de botella NO es el computo: es entender e interpretar. Todo se entrena en "
         "la PC de 16 GB, nunca en el VPS.",
 "freddy": [
   F("Simular el Escenario 0 en Radio Mobile", "6 h", ["n-escenario0"],
     "Con el archivo escenario0.net, ejecutar la cobertura combinada de todas las "
     "radiobases existentes y exportar el mapa de señal como imagen georreferenciada. "
     "Seguir la checklist: mismo umbral, misma resolución y mismo rango de colores en "
     "todas las corridas. Anotar cada parámetro usado en una hoja.",
     "Raster del Escenario 0 exportado + hoja de parámetros.",
     "El raster abre en QGIS encima de El Valle en la posición correcta y la hoja de "
     "parámetros tiene los valores de potencia, altura, ganancia y umbral."),
 ],
 "dias": [

  D("2026-10-19", "Montar el experimento y la línea de partida", [
    A("2.0 h", "Tyrone", "3", ["n-configuracion"],
      "3.1 Escribir el bucle de las tres mallas",
      ["`04_experimento.py`: un bucle sobre las tres mallas que para cada una entrena, "
       "evalua y añade una fila a un registro CSV.",
       "Que el script sea reanudable: si ya existe la fila de una malla, la salta.",
       "Que guarde el modelo de cada malla en `salidas/modelos/`.",
       "Con una sola regla de etiquetado el registro tiene tres filas, así que deja la "
       "cabecera lista para copiarla tal cual a la tabla de la memoria."],
      "`scripts/04_experimento.py` + `salidas/registro_mallas.csv` vacio con cabecera.",
      "El script corre de principio a fin sobre una sola malla de prueba sin errores.",
      "python scripts/04_experimento.py --solo 250"),
    A("1.5 h", "Tyrone", "3", ["n-modelo-base"],
      "3.2 Entrenar el modelo base de las tres mallas",
      ["Bosque con B = 100 árboles, m = raíz(p) y criterio de Gini. Sin tocar nada más.",
       "Evaluar con la misma validación espacial que usará el 3.3: esa es la 'ronda 0'.",
       "Anotar el F1 base de cada malla: es el número contra el que se mide todo lo "
       "que venga después."],
      "Tres filas de 'ronda 0' en `registro_mallas.csv`.",
      "Las tres mallas tienen su F1 base anotado, y ninguno es sospechosamente "
      "perfecto (un F1 de 0.99 casi siempre significa fuga de información).",
      "RandomForestClassifier(n_estimators=100, max_features='sqrt', "
      "class_weight='balanced', random_state=42)"),
  ]),

  D("2026-10-20", "Ajustar las perillas", [
    A("2.5 h", "Tyrone", "3", ["n-hiperparametros"],
      "3.3 Búsqueda de hiperparámetros con validación espacial",
      ["Rejilla: `n_estimators` (100, 300, 500), `max_depth` (5, 10, 20, None), "
       "`min_samples_leaf` (1, 5, 10) y `max_features` ('sqrt', 0.3, 0.5).",
       "Validación con `GroupKFold` usando los bloques de 1 km como grupos (lo que "
       "practicaste en la sesión RF 6).",
       "Métrica de selección: F1 de la clase 1. No exactitud.",
       "Mientras corre, ir escribiendo en la memoria la descripción del procedimiento: el "
       "tiempo de computo no es tiempo perdido."],
      "`salidas/mejores_hiperparámetros.csv` con una fila por malla.",
      "Las tres mallas tienen sus mejores hiperparámetros guardados, y para cada una "
      "está anotado cuánto subió el F1 frente a la ronda 0.",
      "GridSearchCV(rf, grid, cv=GroupKFold(5), scoring='f1', n_jobs=-1)"),
    A("1.0 h", "Tyrone", "memoria", [],
      "Memoria 4.3: el procedimiento de ajuste, escrito mientras corre la búsqueda",
      ["Describir la rejilla de hiperparámetros, la validación cruzada espacial y la "
       "métrica de selección.",
       "Dejar la tabla de hiperparámetros con su cabecera lista para rellenar.",
       "Es la hora que libera pasar de seis modelos a tres: se gasta en escribir."],
      "Subsección 4.3 del capítulo 4 con el procedimiento descrito.",
      "El texto explica la rejilla y por qué la validación es espacial, y compila.",
      None),
  ]),

  D("2026-10-21", "El examen final", [
    A("1.0 h", "Tyrone", "3", ["n-entrenamiento"],
      "3.4 Entrenar el bosque final de cada malla",
      ["Reentrenar con el 70 % completo usando los mejores hiperparámetros.",
       "Guardar cada modelo con `joblib` y su ficha: hiperparámetros, p, m, semilla, fecha.",
       "Comprobar que el modelo cargado de disco predice igual que el recien entrenado."],
      "Tres modelos en `salidas/modelos/` con su ficha.",
      "Cada modelo carga y reproduce la misma predicción, y su ficha esta completa.",
      None),
    A("2.0 h", "Tyrone", "3", ["n-evaluacion"],
      "3.5 Evaluar con el 30 % que el modelo nunca vio",
      ["Calcular exactitud, precisión, recall, F1 y AUC de cada malla.",
       "Dibujar la matriz de confusión de cada una.",
       "Interpretar, no solo reportar: ¿qué tipo de error comete cada modelo?",
       "Con tres modelos en vez de seis da tiempo a mirar los fallos uno a uno: anotar en "
       "qué zonas de El Valle se equivoca cada uno."],
      "`salidas/evaluacion_test.csv` + tres matrices de confusión.",
      "Cada malla tiene las cinco métricas y puedes explicar su matriz de confusión "
      "con las palabras de la sesión RF 2.",
      None),
    A("0.5 h", "Tyrone", "3", ["d-mejora"],
      "Decisión: ¿el F1 subió al menos 0.01?",
      ["Comparar el F1 ajustado con el de la ronda 0 de cada malla.",
       "Si subió más de 0.01, se puede intentar otra ronda de ajuste; si no, se cierra.",
       "Anotar la decisión por malla: el diagrama tiene ese bucle y hay que "
       "justificar cuántas vueltas se dieron."],
      "Columna `rondas` completada en el registro.",
      "Las tres filas dicen cuántas rondas se hicieron y por qué se paro.",
      None),
  ]),

  D("2026-10-22", "Que variables mandan de verdad", [
    A("2.0 h", "Tyrone", "3", ["n-importancia"],
      "3.6 Importancia de las variables por permutación",
      ["Calcular la importancia por permutación sobre el conjunto de prueba (no la de Gini: "
       "esa favorece a las variables con muchos valores distintos).",
       "Hacerlo en las tres mallas: al bajar de seis modelos a tres, la permutación cabe en "
       "el plan y deja de ser un recorte probable.",
       "Comparar las dos para el modelo ganador y comentar la diferencia: es un buen "
       "párrafo de discusión para la memoria.",
       "Graficar el ranking de variables."],
      "`figuras/importancia_{malla}.png` + tabla de importancias.",
      "El ranking está calculado por permutación y tienes escrita una frase explicando la "
      "diferencia con la importancia de Gini.",
      "from sklearn.inspection import permutation_importance"),
    A("1.5 h", "Tyrone", "3", ["n-reduccion"],
      "3.7 Simplificar el modelo y comparar",
      ["Reentrenar usando solo las k variables más importantes (probar k = 5 y k = 10).",
       "Comparar el F1 del modelo simplificado con el completo.",
       "Si el simplificado empata, gana el simplificado: es más fácil de defender y de "
       "explicar a una operadora.",
       "SACRIFICABLE: si vas justo de tiempo, hacer esto solo para la malla ganadora "
       "(ahorra 1 h)."],
      "`salidas/comparacion_reduccion.csv`.",
      "Para cada malla evaluada esta el F1 con todas las variables y con las k mejores.",
      None),
  ]),

  D("2026-10-23", "Elegir el ganador", [
    A("1.0 h", "Los dos", "gestion", [],
      "Reunión 5 con el director",
      ["Enseñar la tabla comparativa de las tres mallas.",
       "Discutir cuál gana y con qué criterio; que la elección quede respaldada.",
       "Avisar del calendario de la Etapa 4: la semana que viene se simula."],
      "Acta en `Documentos/actas/2026-10-23.md`.",
      "El criterio de elección del modelo queda por escrito ANTES de anunciar el ganador.",
      None),
    A("1.0 h", "Tyrone", "3", ["n-registro", "d-configuraciones"],
      "3.8 y decisión: ¿ya están las tres mallas?",
      ["Completar el registro: malla, p, hiperparámetros, F1 base, F1 final, "
       "AUC, variables más importantes.",
       "Comprobar que las tres filas están y ninguna quedó a medias.",
       "Esta tabla va integra a la memoria: es el corazon del capítulo de resultados."],
      "`salidas/registro_mallas.csv` completo, tres filas.",
      "Las tres filas tienen todas las columnas llenas.",
      None),
    A("1.5 h", "Tyrone", "3", ["n-mejor-modelo"],
      "3.9 Elegir el mejor modelo",
      ["Aplicar el criterio escrito: F1 en prueba, estabilidad entre pliegues de la "
       "validación cruzada e interpretabilidad.",
       "Desempatar con la desviación del F1 entre pliegues: un modelo estable vale más que "
       "uno brillante e errático.",
       "Congelar el modelo ganador como `modelo_final.pkl`."],
      "`salidas/modelos/modelo_final.pkl` + justificación de la elección.",
      "El modelo ganador esta congelado y la justificación cita los números de la tabla.",
      None),
  ]),

  D("2026-10-24", "Los productos 3 y 4: el día más importante del plan", [
    A("2.0 h", "Tyrone", "3", ["n-idoneidad"],
      "PRODUCTO 3: mapa de idoneidad",
      ["Aplicar el modelo ganador a TODAS las celdas de su malla con `predict_proba`.",
       "Guardar la nota de 0 a 1 por celda en `idoneidad.gpkg`.",
       "Preparar el mapa con una rampa de color defendible y su leyenda."],
      "`datos/idoneidad.gpkg` + `figuras/mapa_idoneidad.png`. Tercer producto.",
      "Toda celda de la malla tiene nota, y el mapa se lee sin explicaciones adicionales.",
      None),
    A("1.5 h", "Tyrone", "3", ["n-filtrado", "n-ranking", "n-ubicaciones"],
      "3.10 y 3.11: filtrar, rankear y PRODUCTO 4",
      ["Filtrar: fuera las celdas que ya tienen buena cobertura 4G y las de exclusión.",
       "Ordenar por nota y elegir las N mejores imponiendo una separación mínima entre "
       "sitios (1 km es un punto de partida razonable; justificarlo).",
       "Fijar N: entre 3 y 6 sitios es lo manejable para simular en Radio Mobile.",
       "Exportar las coordenadas en UTM y en grados, que es lo que necesita Radio Mobile."],
      "`datos/ubicaciones_recomendadas.gpkg` + CSV con lat-lon. Cuarto producto.",
      "HITO DE CONTROL DEL PLAN: si hoy no existe este archivo, la Etapa 4 no cabe completa "
      "y hay que activar la lista de sacrificables.",
      None),
  ]),
 ],
},

# ==========================  SEMANA 6  ==============================================
{
 "n": 6, "desde": "2026-10-26", "hasta": "2026-10-31",
 "titulo": "Radio Mobile: la prueba de fuego del modelo",
 "objetivo": "Demostrar con simulación que los sitios del modelo cubren más área y más "
             "gente que la planificación tradicional y que el azar.",
 "nota": "Esta semana Freddy trabaja a la par en Radio Mobile: él ya conoce el programa y "
         "es su aportación más útil del proyecto. Tyrone lleva las métricas y la comparación.",
 "freddy": [
   F("Ejecutar las simulaciones de los escenarios 1, 2 y 3", "8 h", ["n-escenarios"],
     "Con los tres juegos de coordenadas que te pase Tyrone, añadir las nuevas unidades a "
     "cada copia del archivo de Radio Mobile, ejecutar la cobertura combinada y exportar el "
     "raster con EXACTAMENTE los mismos parámetros del Escenario 0 calibrado. No cambiar "
     "ningún ajuste entre escenarios: si cambia algo, la comparación no vale.",
     "Tres rasters exportados y georreferenciados, uno por escenario.",
     "Los tres rasters tienen el mismo tamaño de pixel, el mismo umbral y el mismo rango de "
     "colores que el Escenario 0; abiertos en QGIS se superponen exactamente."),
 ],
 "dias": [

  D("2026-10-26", "La simulación del presente", [
    A("2.0 h", "Los dos", "4", ["n-escenario0", "n-radiomobile"],
      "4.2 Revisar y cerrar el Escenario 0",
      ["Revisar con Freddy la simulación de la cobertura actual: parámetros, unidades y "
       "umbral.",
       "Exportar el raster a EPSG:32717 y cargarlo en QGIS junto al mapa de ARCOTEL.",
       "Anotar los parámetros usados: van tal cual a la memoria."],
      "Raster del Escenario 0 en QGIS + tabla de parámetros de simulación.",
      "El raster esta georreferenciado correctamente: los bordes de la parroquia coinciden "
      "con el límite oficial.",
      None),
    A("1.5 h", "Tyrone", "4", ["d-concuerda"],
      "Decisión: ¿la simulación coincide con el mapa de la operadora?",
      ["Cruzar el raster simulado con la capa de cobertura de ARCOTEL y medir el porcentaje "
       "de área donde ambos coinciden.",
       "Fijar de antemano que porcentaje se considera aceptable (un 70-75 % de coincidencia "
       "es realista para Longley-Rice sin datos de antena exactos).",
       "Si no llega, mañana se calibra."],
      "`salidas/concordancia_escenario0.csv` con el porcentaje de coincidencia.",
      "Tienes el porcentaje calculado y el umbral de aceptación escrito de antemano.",
      None),
  ]),

  D("2026-10-27", "Calibrar hasta que se parezca", [
    A("3.5 h", "Los dos", "4", ["n-calibrar", "n-calibrada"],
      "4.3 Calibrar la simulación",
      ["Ajustar SOLO entradas con sentido físico: potencia de transmisión, altura de "
       "antena, ganancia, pérdidas de línea, y el porcentaje de tiempo y ubicaciones de "
       "Longley-Rice.",
       "Una variable a la vez, y cada iteración a una fila de la tabla de calibración.",
       "Nunca retocar el resultado: se corrigen las entradas y se vuelve a simular.",
       "Límite: máximo 8 iteraciones. Si a la octava no mejora, se aplica el plan B del "
       "riesgo R4 (documentar la discrepancia y comparar escenarios entre si, que es lo que "
       "de verdad responde la pregunta de investigación)."],
      "`salidas/calibracion.csv` con una fila por iteración + simulación calibrada congelada.",
      "La tabla de calibración tiene todas las iteraciones y está escrito con que "
      "parámetros se congeló la simulación.",
      None),
  ]),

  D("2026-10-28", "Los escenarios que compiten", [
    A("2.0 h", "Tyrone", "4", ["n-escenarios", "n-escenario1"],
      "4.4 Escenario 1: los sitios del modelo",
      ["Pasar a Freddy las N coordenadas del Producto 4 en el formato que traga Radio Mobile.",
       "Definir los parámetros de las nuevas radiobases: idénticos a los del Escenario 0 "
       "calibrado. Solo cambia la posición.",
       "Supervisar la corrida y revisar el raster."],
      "Raster del Escenario 1 + tabla de las N ubicaciones simuladas.",
      "Las N unidades nuevas están en las coordenadas exactas del Producto 4, comprobado "
      "una por una.",
      None),
    A("1.5 h", "Tyrone", "4", ["n-escenario2"],
      "4.4 Escenario 2: planificación tradicional",
      ["Elegir N sitios con el criterio clásico: los puntos más altos dentro de la zona de "
       "déficit, con la misma separación mínima que uso el ranking.",
       "Programarlo, no elegirlos a ojo: el criterio tiene que ser reproducible y "
       "defendible ante el tribunal.",
       "Pasar las coordenadas a Freddy."],
      "`datos/sitios_tradicional.gpkg` + script que los genera.",
      "Los N sitios salen de un script con criterio explicito y cumplen la separación "
      "mínima.",
      None),
  ]),

  D("2026-10-29", "El control y las métricas", [
    A("1.0 h", "Tyrone", "4", ["n-escenario3"],
      "4.4 Escenario 3: el control aleatorio",
      ["N sitios al azar dentro de la zona de déficit, con la misma separación mínima.",
       "Idealmente tres sorteos con semillas distintas y promediar; si el tiempo aprieta, "
       "uno solo (SACRIFICABLE, ahorra 1 h).",
       "Este escenario es el que demuestra que el modelo aporta algo más que 'poner "
       "antenas donde falta señal'."],
      "`datos/sitios_aleatorios.gpkg` + semilla anotada.",
      "Los sitios aleatorios están dentro del déficit y la semilla está escrita para que "
      "el resultado sea reproducible.",
      None),
    A("2.5 h", "Tyrone", "4", ["n-metricas"],
      "4.5 Medir los cuatro escenarios",
      ["Para cada escenario: km2 con RSRP por encima del umbral útil, población cubierta, "
       "escuelas y centros de salud con cobertura, y mejora media de señal por comunidad.",
       "Todo con el mismo script y el mismo umbral, para que la comparación sea limpia.",
       "Calcular también la mejora respecto al Escenario 0, que es lo que se comunica."],
      "`salidas/metricas_escenarios.csv` (4 escenarios x 5 métricas).",
      "Las cuatro filas están completas y el Escenario 0 sirve de línea base para los "
      "porcentajes de mejora.",
      None),
  ]),

  D("2026-10-30", "El veredicto", [
    A("1.0 h", "Los dos", "gestion", [],
      "Reunión 6 con el director",
      ["Enseñar los Productos 3 y 4 y la comparación de escenarios.",
       "Si el Escenario 1 no gana, discutir hoy mismo la interpretación: un resultado "
       "negativo bien explicado es una tesis válida, uno escondido no.",
       "Confirmar la fecha y el formato de la entrega del 6 de noviembre."],
      "Acta en `Documentos/actas/2026-10-30.md`.",
      "Queda decidido si se reajusta el modelo o si se documenta el resultado tal cual.",
      None),
    A("2.5 h", "Tyrone", "4", ["n-comparativo", "d-mejora-cobertura", "con-a1", "con-a2"],
      "4.6 Comparar y decidir",
      ["Tabla y figura comparativa de los cuatro escenarios.",
       "Aplicar el criterio: ¿el Escenario 1 cubre más área Y más población que el 2 y el 3?",
       "Si gana: se cierra la Etapa 4 y se escribe el resultado.",
       "Si no gana: el diagrama manda al conector A (volver al 3.3). Con el tiempo que "
       "queda, eso significa una sola pasada de reajuste, hoy mismo, tocando el etiquetado "
       "o la separación mínima del ranking. Si tampoco, se documenta como hallazgo y se "
       "discute por qué, que es perfectamente defendible."],
      "`figuras/comparacion_escenarios.png` + decisión escrita.",
      "La figura compara los cuatro escenarios en las mismas unidades y la decisión del "
      "rombo esta respondida con números.",
      None),
  ]),

  D("2026-10-31", "Escribir mientras esta fresco", [
    A("2.0 h", "Tyrone", "memoria", [],
      "Memoria 4.3 a 4.5 y arranque del capítulo 5",
      ["Redactar el modelo predictivo y la simulación comparativa en el capítulo 4.",
       "Volcar al capítulo 5 las tablas que ya existen: registro de las tres mallas, "
       "evaluación, métricas de escenarios.",
       "Dejar los huecos de discusión marcados con TODO para el miércoles."],
      "Capítulo 4 cerrado y esqueleto del capítulo 5 con sus tablas.",
      "El capítulo 4 esta completo de 4.1 a 4.5 y compila sin errores ni referencias rotas.",
      None),
    A("1.5 h", "Tyrone", "5", ["n-exportacion"],
      "5.1 Exportar los resultados a formatos web",
      ["Reproyectar a EPSG:4326 lo que va al navegador.",
       "Capas pequeñas (ubicaciones, comunidades) a GeoJSON; la malla de idoneidad, a "
       "PMTiles si pesa.",
       "OJO CON EL VPS: generar las teselas en la PC de 16 GB y subir el archivo ya hecho. "
       "El servidor de 1 vCPU no debe generar nada."],
      "`cobertura-azuay/data/processed/` con idoneidad, ubicaciones y escenarios.",
      "Los archivos cargan en QGIS en la posición correcta y ninguno pasa de lo que el "
      "disco del VPS puede servir con holgura.",
      None),
  ]),
 ],
},

# ==========================  SEMANA 7  ==============================================
{
 "n": 7, "desde": "2026-11-02", "hasta": "2026-11-06",
 "titulo": "Plataforma web, memoria y entrega",
 "objetivo": "Publicar los resultados en la web y entregar el borrador completo el viernes.",
 "nota": "El 2 y el 3 de noviembre son feriados (Difuntos e Independencia de Cuenca) y se "
         "trabajan por decisión propia. Esta semana tiene 5 días, no 6.",
 "freddy": [
   F("Probar la plataforma en móvil y en escritorio", "3 h", ["d-pruebas"],
     "Abrir la web publicada en al menos dos teléfonos distintos y en dos navegadores de "
     "escritorio. Probar cada boton, cada capa y cada popup. Anotar todo lo que se vea mal "
     "con una captura de pantalla y el modelo del dispositivo.",
     "`Documentos/revisiones/pruebas_web.md` con capturas.",
     "Cada fallo tiene captura, dispositivo y navegador; y esta comprobado que el mapa de "
     "idoneidad se ve en un teléfono sin desbordar la pantalla."),
   F("Revisión final de forma de la memoria", "4 h", [],
     "Leer el PDF completo buscando solo forma: numeración de figuras y tablas, citas rotas "
     "que aparezcan como signos de interrogación, acrónimos sin definir en su primera "
     "aparición, y páginas con espacios en blanco raros. Anotar por página.",
     "`Documentos/revisiones/memoria_forma.md`.",
     "La lista recorre el PDF de principio a fin y cada hallazgo tiene número de página."),
 ],
 "dias": [

  D("2026-11-02", "Publicar el modelo en la web", [
    A("1.5 h", "Tyrone", "5", ["n-servidor"],
      "5.2 Añadir el modelo al servidor",
      ["Nueva ruta en `app.py` para la vista de resultados del modelo.",
       "API que devuelva las ubicaciones recomendadas con su nota y sus variables.",
       "Reutilizar el patron que ya existe para `/api/punto` y `/api/ranking`."],
      "Ruta y API funcionando en local.",
      "`python smoke_test.py` pasa incluyendo las rutas nuevas.",
      "python smoke_test.py"),
    A("2.0 h", "Tyrone", "5", ["n-interfaz"],
      "5.3 Interfaz: mapa de idoneidad y sitios recomendados",
      ["Capa de idoneidad con rampa de color y leyenda.",
       "Marcadores de las N ubicaciones recomendadas con su popup: nota, población "
       "beneficiada y por qué la eligio el modelo.",
       "Respetar el lenguaje visual que ya tiene la app (mismos colores y tipografía)."],
      "Vista nueva funcionando en local.",
      "El mapa carga en menos de 3 segundos y la leyenda explica la escala sin ambigüedad.",
      None),
  ]),

  D("2026-11-03", "Terminar la plataforma y desplegarla", [
    A("2.0 h", "Tyrone", "5", ["n-interfaz"],
      "5.3 Comparador de escenarios",
      ["Selector para alternar entre Escenario 0, 1, 2 y 3 sobre el mismo mapa.",
       "Panel con la tabla de métricas de cada escenario.",
       "SACRIFICABLE: si el tiempo aprieta, dejar solo el mapa de idoneidad y las "
       "ubicaciones, y enseñar la comparación como figura estática (ahorra 2 h)."],
      "Comparador funcionando o figura estática publicada.",
      "Se puede pasar de un escenario a otro sin recargar la página, o está publicada la "
      "figura comparativa.",
      None),
    A("1.0 h", "Tyrone", "5", ["n-despliegue"],
      "5.4 Desplegar en el VPS",
      ["Construir la imagen y desplegar con Dokploy en el dominio de la tesis.",
       "Vigilar el disco: 50 GB en total, así que borrar imagenes viejas antes de construir.",
       "Comprobar `/health` después del despliegue."],
      "Plataforma publicada y accesible.",
      "`/health` responde 200 y el mapa de idoneidad carga desde internet, no solo en local.",
      "docker system prune -af  # antes de construir, el VPS tiene 50 GB"),
    A("0.5 h", "Tyrone", "5", ["d-pruebas"],
      "Decisión: ¿funciona en escritorio y móvil?",
      ["Revisar los hallazgos de Freddy.",
       "Arreglar solo lo que impide usar la página; lo cosmético se anota como trabajo "
       "futuro.",
       "Si algo no se puede arreglar hoy, se documenta."],
      "Lista de fallos con su estado.",
      "Ningún fallo que impida ver el mapa de idoneidad queda abierto.",
      None),
  ]),

  D("2026-11-04", "Capítulo 5: los resultados", [
    A("3.5 h", "Tyrone", "memoria", ["n-documentacion"],
      "Memoria capítulo 5 completo",
      ["Resultados del diagnóstico, de las tres mallas, del modelo ganador y de la "
       "comparación de escenarios.",
       "Discusión: por qué ganó esa malla, qué variables pesaron, cómo aguantó la regla de "
       "etiquetado la prueba de sensibilidad y que dice eso sobre la planificación de "
       "radiobases.",
       "Comparar con lo que reportan los articulos del estado del arte: es lo que "
       "convierte un informe técnico en una tesis."],
      "`Memoria/sections/05_Resultados.tex` completo.",
      "Todas las tablas y figuras están citadas en el texto y el capítulo compila limpio.",
      "cd Memoria && pdflatex TFG.tex && bibtex TFG && makeglossaries-lite TFG && "
      "pdflatex TFG.tex && pdflatex TFG.tex"),
  ]),

  D("2026-11-05", "Conclusiones, resumen y compilación limpia", [
    A("2.0 h", "Tyrone", "memoria", [],
      "Memoria capítulo 6 y limitaciones",
      ["Conclusiones atadas a los objetivos específicos, una por una.",
       "Limitaciones honestas: el tamaño de la muestra, la calidad de los mapas de ARCOTEL, "
       "la calibración de Radio Mobile.",
       "Trabajo futuro concreto, no genérico."],
      "`Memoria/sections/06_Conclusiones.tex`.",
      "Cada objetivo específico del capítulo 1 tiene su conclusión correspondiente.",
      None),
    A("1.5 h", "Tyrone", "memoria", [],
      "Resumen, abstract y compilación final",
      ["Redactar el resumen y traducirlo al abstract.",
       "Revisar que todos los acrónimos esten en el glosario y las referencias en el .bib.",
       "Compilación completa de cinco pasos y revisión del PDF de principio a fin."],
      "`Memoria/TFG.pdf` completo.",
      "El PDF no tiene ni una referencia rota ni un acronimo sin definir, y el índice "
      "refleja la estructura real.",
      None),
  ]),

  D("2026-11-06", "Entrega", [
    A("1.0 h", "Los dos", "gestion", [],
      "Reunión 7: entrega del borrador",
      ["Entregar el PDF completo al director.",
       "Enseñar la plataforma publicada.",
       "Acordar el calendario de correcciones."],
      "Borrador entregado + acta con el calendario de correcciones.",
      "El director tiene el PDF en la mano y la fecha de devolución acordada.",
      None),
    A("2.5 h", "Tyrone", "gestion", ["n-documentacion"],
      "Colchón: cerrar lo que quedó suelto",
      ["Estas 2.5 h son el único colchón real del plan. Uselas para lo que se haya atrasado.",
       "Si no se atraso nada: aplicar las correcciones de forma de Freddy, dejar el "
       "repositorio ordenado y escribir el README del pipeline.",
       "Etiquetar la versión entregada en git para poder volver a ella."],
      "Repositorio ordenado y versión etiquetada.",
      "`git tag borrador-2026-11-06` existe y el repositorio no tiene archivos sueltos sin "
      "explicar.",
      "git tag -a borrador-2026-11-06 -m 'Borrador entregado al director'"),
  ]),
 ],
},
]


# ------------------------------------------------------------------------------------
# [3] Riesgos y plan B
# ------------------------------------------------------------------------------------
RIESGOS = [
 {"id": "R1", "titulo": "La malla de 500 m se queda sin datos suficientes",
  "cuando": "2026-10-02",
  "senal": "Menos de 200 celdas en total o menos de 20 celdas positivas al etiquetar.",
  "impacto": "Alto: uno de los tres modelos deja de ser entrenable.",
  "plan_b": "Reportar la malla de 500 m solo como comparación descriptiva, no como "
            "candidata a modelo final, y sustituirla por una malla de 150 m si hay tiempo. "
            "Documentarlo como hallazgo metodológico: el tamaño de celda tiene un límite "
            "inferior de información."},
 {"id": "R2", "titulo": "El perfil de sitio viable deja casi sin positivos alguna malla",
  "cuando": "2026-10-14",
  "senal": "Menos del 5 % de celdas positivas (o menos de 30) en alguna malla al aplicar la "
           "regla, o tan pocas radiobases 4G dentro de El Valle que el perfil no es fiable.",
  "impacto": "Alto: es el riesgo más probable de todo el plan. El Valle es una parroquia "
             "rural y puede tener muy pocas estaciones con las que calibrar.",
  "plan_b": "Primero ampliar los percentiles del perfil (95 y 5) y volver a contar. Si sigue "
            "sin haber positivos, calibrar el perfil con las radiobases 4G de todo el cantón "
            "Cuenca (cientos de sitios) y seguir etiquetando y prediciendo solo sobre El "
            "Valle. Es metodológicamente más sólido y además da un argumento de "
            "transferibilidad para la discusión. Coste: ~2 h de recálculo."},
 {"id": "R3", "titulo": "El cálculo de visibilidad no termina nunca",
  "cuando": "2026-10-06",
  "senal": "La proyección de tiempo para la malla de 100 m supera las 3.5 h.",
  "impacto": "Medio: una variable de 19.",
  "plan_b": "Calcular la visibilidad solo en las mallas de 250 y 500 m, e interpolar al "
            "centroide en la de 100 m. Si tampoco, sustituirla por la altura relativa al "
            "entorno de 2 km, que es barata y correlaciona."},
 {"id": "R4", "titulo": "Radio Mobile no logra parecerse al mapa de ARCOTEL",
  "cuando": "2026-10-27",
  "senal": "Ocho iteraciones de calibración sin superar el umbral de concordancia fijado.",
  "impacto": "Medio: no invalida la tesis, cambia cómo se presenta.",
  "plan_b": "Dejar de perseguir la concordancia absoluta y declararlo: la comparación entre "
            "escenarios es RELATIVA, y todos comparten los mismos parámetros, así que la "
            "conclusión sobre cuál escenario cubre más sigue siendo válida. Documentar la "
            "discrepancia como limitación en el capítulo 6."},
 {"id": "R5", "titulo": "El PDOT no suelta la tabla de población en formato recuperable",
  "cuando": "2026-09-22",
  "senal": "`pdftotext` devuelve texto desordenado o la tabla es una imagen escaneada.",
  "impacto": "Bajo, pero bloquea seis variables.",
  "plan_b": "Transcribir a mano (tarea ideal para Freddy, ~2 h) o usar una grilla de "
            "población global (WorldPop o GHSL de 100 m) y validar el total contra el PDOT."},
 {"id": "R6", "titulo": "El modelo NO gana a la planificación tradicional",
  "cuando": "2026-10-30",
  "senal": "El Escenario 1 cubre menos área o menos población que el 2.",
  "impacto": "Alto en lo narrativo, nulo en lo académico si se maneja bien.",
  "plan_b": "Primero revisar las dos causas probables: un etiquetado que premia lo que no "
            "toca (2.7) y una separación mínima mal elegida en el ranking (3.11). Una sola "
            "pasada de reajuste el viernes 30. Si sigue perdiendo, se publica el resultado "
            "y se discute por qué: un modelo que no supera al criterio de altura significa "
            "que la altura ya captura casi toda la información útil, y eso es una "
            "conclusión válida y publicable."},
 {"id": "R7", "titulo": "Se acaba el tiempo",
  "cuando": "2026-10-24",
  "senal": "El sábado 24 de octubre no existe `ubicaciones_recomendadas.gpkg`.",
  "impacto": "Crítico: la Etapa 4 completa ya no cabe.",
  "plan_b": "Activar la lista de sacrificables en orden y recortar la Etapa 4 a dos "
            "escenarios (1 y 2), dejando el control aleatorio fuera. Avisar al director el "
            "mismo día, no la semana siguiente."},
 {"id": "R8", "titulo": "El VPS no aguanta las capas nuevas",
  "cuando": "2026-11-03",
  "senal": "El build de Docker falla por disco o la página tarda más de 5 s en cargar.",
  "impacto": "Bajo.",
  "plan_b": "Generar las teselas solo hasta el nivel de zoom 14 y servir la idoneidad como "
            "GeoJSON simplificado con `gdf.simplify()`. Limpiar imagenes viejas de Docker "
            "antes de cada build."},
]

# ------------------------------------------------------------------------------------
# [4] Que se sacrifica, y en que orden
# ------------------------------------------------------------------------------------
SACRIFICABLES = [
 {"orden": 1, "que": "3.7 Simplificar y comparar en las tres mallas",
  "en_su_lugar": "Hacerlo solo para la malla ganadora.", "ahorro": "1.0 h",
  "cuesta": "Menos material para la discusión de variables."},
 {"orden": 2, "que": "Escenario 3 con tres sorteos aleatorios",
  "en_su_lugar": "Un solo sorteo con semilla anotada.", "ahorro": "1.0 h",
  "cuesta": "El control queda menos robusto; se menciona como limitación."},
 {"orden": 3, "que": "Importancia por permutación en las tres mallas",
  "en_su_lugar": "Solo en la ganadora; en las demás, importancia de Gini.", "ahorro": "1.0 h",
  "cuesta": "Poco: la de Gini basta para comparar entre si."},
 {"orden": 4, "que": "visibilidad_km2 en la malla de 100 m",
  "en_su_lugar": "Interpolar desde 250 m o sustituir por altura relativa.", "ahorro": "2.0 h",
  "cuesta": "Una variable menos precisa en la malla más fina."},
 {"orden": 5, "que": "Comparador de escenarios en la web",
  "en_su_lugar": "Mapa de idoneidad y ubicaciones, más una figura estática comparativa.",
  "ahorro": "2.0 h", "cuesta": "La web pierde interactividad, no contenido."},
 {"orden": 6, "que": "La malla de 500 m completa (1 de los 3 modelos)",
  "en_su_lugar": "Reportarla como nota descriptiva.", "ahorro": "1.5 h",
  "cuesta": "El barrido de tamaño de celda queda con dos puntos en vez de tres. Es el "
            "recorte que más duele en la defensa: dejarlo para el final."},
 {"orden": 7, "que": "Redacción fina del capítulo 5",
  "en_su_lugar": "Entregar el capítulo con tablas y texto esquemático, y completarlo en el "
                 "periodo de correcciones.", "ahorro": "2.0 h",
  "cuesta": "El director recibe un borrador más crudo, pero lo recibe a tiempo."},
]

# ------------------------------------------------------------------------------------
# [5] Hitos: reuniones y productos
# ------------------------------------------------------------------------------------
HITOS = [
 {"fecha": "2026-09-25", "tipo": "reunion", "titulo": "Reunión 1",
  "que": "Cronograma, alcance de las 3 mallas y encargo de la definición de 'buen sitio'."},
 {"fecha": "2026-09-29", "tipo": "producto", "titulo": "Producto 1",
  "que": "Base de datos geoespacial (`el_valle.gpkg`) con su diccionario."},
 {"fecha": "2026-10-02", "tipo": "reunion", "titulo": "Reunión 2",
  "que": "Producto 1 y mapa de déficit. Se aprueba el umbral de -120 dBm."},
 {"fecha": "2026-10-09", "tipo": "reunion", "titulo": "Reunión 3",
  "que": "Las 19 variables. SE CIERRA la definición de 'buen sitio'."},
 {"fecha": "2026-10-10", "tipo": "producto", "titulo": "Tres tablas de variables",
  "que": "19 variables por celda en las mallas de 100, 250 y 500 m."},
 {"fecha": "2026-10-15", "tipo": "producto", "titulo": "Producto 2",
  "que": "Tres tablas de entrenamiento, una por malla."},
 {"fecha": "2026-10-16", "tipo": "reunion", "titulo": "Reunión 4",
  "que": "Producto 2 y balance de clases."},
 {"fecha": "2026-10-23", "tipo": "reunion", "titulo": "Reunión 5",
  "que": "Comparación de las tres mallas y elección del modelo."},
 {"fecha": "2026-10-24", "tipo": "producto", "titulo": "Productos 3 y 4",
  "que": "Mapa de idoneidad y ubicaciones recomendadas. HITO DE CONTROL del plan."},
 {"fecha": "2026-10-30", "tipo": "reunion", "titulo": "Reunión 6",
  "que": "Comparación de escenarios y decisión sobre el conector A."},
 {"fecha": "2026-11-03", "tipo": "producto", "titulo": "Plataforma publicada",
  "que": "Mapa de idoneidad y sitios recomendados en línea."},
 {"fecha": "2026-11-06", "tipo": "reunion", "titulo": "Reunión 7 - ENTREGA",
  "que": "Borrador completo de la memoria al director."},
]

# ------------------------------------------------------------------------------------
# [6] Dependencias entre bloques del diagrama (cadena del roadmap)
# ------------------------------------------------------------------------------------
DEPENDE = {
 "n-inventario": ["in-mapas", "in-radiobases", "in-topografia", "in-poblacion",
                  "in-infraestructura", "in-suelo"],
 "n-poblacion": ["n-inventario"], "n-radiobases": ["n-inventario"],
 "n-qgis": ["n-poblacion", "n-radiobases"], "n-python": ["n-qgis"],
 "d-capas": ["n-python"], "n-basedatos": ["d-capas"],
 "n-diagnostico": ["n-basedatos"], "n-deficit": ["n-diagnostico"],
 "n-mallas": ["n-deficit"], "c-100": ["n-mallas"], "c-250": ["n-mallas"], "c-500": ["n-mallas"],
 "n-variables": ["c-100", "c-250", "c-500"],
 "g-cobertura": ["n-variables"], "g-topografia": ["n-variables"],
 "g-social": ["n-variables"], "g-viabilidad": ["n-variables"],
 "n-exploratorio": ["g-cobertura", "g-topografia", "g-social", "g-viabilidad"],
 "d-redundantes": ["n-exploratorio"], "n-eliminar": ["d-redundantes"],
 "n-etiquetas": ["n-eliminar"], "n-regla": ["n-etiquetas"],
 "n-tablas": ["n-regla"], "n-balanceo": ["n-tablas"],
 "n-configuracion": ["n-balanceo"], "n-modelo-base": ["n-configuracion"],
 "n-hiperparametros": ["n-modelo-base"], "n-entrenamiento": ["n-hiperparametros"],
 "n-evaluacion": ["n-entrenamiento"], "d-mejora": ["n-evaluacion"],
 "n-importancia": ["d-mejora"], "n-reduccion": ["n-importancia"],
 "n-registro": ["n-reduccion"], "d-configuraciones": ["n-registro"],
 "n-mejor-modelo": ["d-configuraciones"], "n-idoneidad": ["n-mejor-modelo"],
 "n-filtrado": ["n-idoneidad"], "n-ranking": ["n-filtrado"],
 "n-ubicaciones": ["n-ranking"],
 "n-radiomobile": ["n-ubicaciones"], "n-escenario0": ["n-radiomobile"],
 "d-concuerda": ["n-escenario0"], "n-calibrar": ["d-concuerda"],
 "n-calibrada": ["n-calibrar"], "n-escenarios": ["n-calibrada"],
 "n-escenario1": ["n-escenarios", "n-ubicaciones"], "n-escenario2": ["n-escenarios"],
 "n-escenario3": ["n-escenarios"],
 "n-metricas": ["n-escenario1", "n-escenario2", "n-escenario3"],
 "n-comparativo": ["n-metricas"], "d-mejora-cobertura": ["n-comparativo"],
 "con-a1": ["d-mejora-cobertura"], "con-a2": ["con-a1"],
 "n-exportacion": ["d-mejora-cobertura"], "n-servidor": ["n-exportacion"],
 "n-interfaz": ["n-servidor"], "n-despliegue": ["n-interfaz"],
 "d-pruebas": ["n-despliegue"], "n-documentacion": ["d-pruebas"],
}
