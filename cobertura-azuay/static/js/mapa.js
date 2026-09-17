/* ==========================================================================================
   Cobertura Móvil del Azuay — Mapa interactivo (MapLibre GL + PMTiles)
   ------------------------------------------------------------------------------------------
   Funcionalidad:
     · Capas de cobertura por operador (Claro/Movistar) y tecnología (2G/3G/4G), con
       interruptores y opacidad. Geometría servida como teselas vectoriales (PMTiles).
     · Geolocalización + consulta "¿qué operador me conviene aquí?" (clic o GPS).
     · Mapa de "mejor red disponible" y zonas sin cobertura.
     · Comparador swipe (dos operadores lado a lado).
     · Ranking de cobertura por parroquia (tabla + choropleth).
   ========================================================================================== */
(function () {
  "use strict";
  const META = window.META;
  const DATA = window.DATA_URL;                 // "/data/"
  const OPACIDAD_DEF = 0.55;

  // --- Protocolo PMTiles -----------------------------------------------------------------
  const protocol = new pmtiles.Protocol();
  maplibregl.addProtocol("pmtiles", protocol.tile);
  const PMTILES_URL = "pmtiles://" + location.origin + DATA + "cobertura.pmtiles";

  // --- Estilo base (mapa claro tipo Positron) --------------------------------------------
  const estiloBase = {
    version: 8,
    glyphs: "https://basemaps.cartocdn.com/fonts/{fontstack}/{range}.pbf",
    sources: {
      base: {
        type: "raster",
        tiles: ["https://basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png"],
        tileSize: 256,
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · © <a href="https://carto.com/attributions">CARTO</a>',
      },
    },
    layers: [{ id: "base", type: "raster", source: "base" }],
  };

  const map = new maplibregl.Map({
    container: "mapa",
    style: estiloBase,
    bounds: META.bounds,
    fitBoundsOptions: { padding: 50 },
    minZoom: 7,
    maxZoom: 16,
    attributionControl: { compact: true },
  });
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
  map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-right");
  window.map = map;   // expuesto para depuración

  // Estado de la interfaz
  const estado = {};                 // layer_id -> bool (visible)
  const opacidad = { claro: OPACIDAD_DEF, movistar: OPACIDAD_DEF };
  let modoConsulta = false;
  let mejorActivo = false;
  let marcador = null;
  let comparador = null;             // instancia de swipe

  // ======================================================================================
  // Carga del mapa
  // ======================================================================================
  map.on("load", () => {
    map.addSource("cobertura", { type: "vector", url: PMTILES_URL });
    map.addSource("parroquias", { type: "geojson", data: DATA + "parroquias_azuay.geojson" });
    map.addSource("mejor", { type: "geojson", data: DATA + "mejor_tecnologia.geojson" });

    // Choropleth de parroquias (oculto; se usa desde el ranking)
    map.addLayer({
      id: "parroquias-relleno", type: "fill", source: "parroquias",
      layout: { visibility: "none" },
      paint: { "fill-color": "#cccccc", "fill-opacity": 0.7 },
    });
    // Contorno de parroquias (siempre visible, sutil)
    map.addLayer({
      id: "parroquias-linea", type: "line", source: "parroquias",
      paint: { "line-color": "#5B6B7E", "line-width": 0.7, "line-opacity": 0.45 },
    });

    // Capas de cobertura por operador/tecnología
    META.capas.forEach((capa) => {
      map.addLayer({
        id: "fill-" + capa.id, type: "fill", source: "cobertura", "source-layer": "cobertura",
        filter: ["==", ["get", "layer_id"], capa.id],
        layout: { visibility: "none" },
        paint: { "fill-color": ["get", "color"], "fill-opacity": opacidad[capa.op] },
      });
      map.addLayer({
        id: "line-" + capa.id, type: "line", source: "cobertura", "source-layer": "cobertura",
        filter: ["==", ["get", "layer_id"], capa.id],
        layout: { visibility: "none" },
        paint: { "line-color": ["get", "color"], "line-width": 0.4, "line-opacity": 0.5 },
      });
      estado[capa.id] = false;
    });

    // Mejor tecnología disponible (oculto)
    map.addLayer({
      id: "mejor-fill", type: "fill", source: "mejor",
      layout: { visibility: "none" },
      paint: { "fill-color": ["get", "color"], "fill-opacity": 0.62 },
    });
    map.addLayer({
      id: "mejor-linea", type: "line", source: "mejor",
      layout: { visibility: "none" },
      paint: { "line-color": "#ffffff", "line-width": 0.5, "line-opacity": 0.5 },
    });

    construirControles();
    construirLeyenda();

    // Capas visibles por defecto: 4G de ambos operadores
    activarCapa("claro_4g", true);
    activarCapa("movistar_4g", true);
  });

  // ======================================================================================
  // Panel de capas
  // ======================================================================================
  function construirControles() {
    const cont = document.getElementById("capas-cuerpo");
    const ops = [
      { id: "claro", label: "CLARO" },
      { id: "movistar", label: "MOVISTAR" },
    ];
    const techs = ["4G", "3G", "2G"];
    cont.innerHTML = "";
    ops.forEach((op) => {
      const g = document.createElement("div");
      g.className = "op-grupo";
      g.innerHTML =
        '<div class="op-titulo"><span class="op-punto ' + op.id + '"></span>' + op.label + "</div>";
      techs.forEach((t) => {
        const capa = META.capas.find((c) => c.op === op.id && c.tech === t);
        if (!capa) return;
        const fila = document.createElement("div");
        fila.className = "tech-fila";
        fila.innerHTML =
          '<span class="tech-nombre">' + capa.tech_label + "</span>" +
          '<span class="tech-badge">' + capa.area_total_km2 + " km²</span>" +
          '<label class="switch"><input type="checkbox" data-capa="' + capa.id +
          '"><span class="pista"></span></label>';
        g.appendChild(fila);
      });
      // Opacidad del grupo
      const op_row = document.createElement("div");
      op_row.className = "opacidad-row";
      op_row.innerHTML =
        '<label>Opacidad</label><input type="range" min="0.15" max="0.9" step="0.05" value="' +
        OPACIDAD_DEF + '" data-op="' + op.id + '">';
      g.appendChild(op_row);
      cont.appendChild(g);
    });

    cont.querySelectorAll("input[type=checkbox]").forEach((chk) => {
      chk.addEventListener("change", (e) => activarCapa(e.target.dataset.capa, e.target.checked));
    });
    cont.querySelectorAll("input[type=range]").forEach((sl) => {
      sl.addEventListener("input", (e) => setOpacidad(e.target.dataset.op, parseFloat(e.target.value)));
    });
  }

  function activarCapa(id, on) {
    estado[id] = on;
    const v = on ? "visible" : "none";
    if (map.getLayer("fill-" + id)) map.setLayoutProperty("fill-" + id, "visibility", v);
    if (map.getLayer("line-" + id)) map.setLayoutProperty("line-" + id, "visibility", v);
    const chk = document.querySelector('input[data-capa="' + id + '"]');
    if (chk) chk.checked = on;
    actualizarContador();
  }

  function setOpacidad(op, val) {
    opacidad[op] = val;
    META.capas.filter((c) => c.op === op).forEach((c) => {
      if (map.getLayer("fill-" + c.id)) map.setPaintProperty("fill-" + c.id, "fill-opacity", val);
    });
  }

  function actualizarContador() {
    const n = Object.values(estado).filter(Boolean).length;
    document.getElementById("contador-capas").textContent = n;
  }

  // ======================================================================================
  // Leyenda
  // ======================================================================================
  function construirLeyenda() {
    const cuerpo = document.getElementById("leyenda-cuerpo");
    const niveles = META.niveles;
    let html = "";
    ["alta", "media", "baja"].forEach((k) => {
      html +=
        '<div class="leyenda-item"><span class="leyenda-swatch" style="background:' +
        niveles[k].color + '"></span>' + niveles[k].label + "</div>";
    });
    html +=
      '<div class="nota-mini">Umbrales: 2G/3G ≥ −85 / −95 / −105 dBm · ' +
      "4G (RSRP) ≥ −100 / −120 / −140 dBm.</div>";
    cuerpo.innerHTML = html;
  }

  function leyendaMejorRed() {
    const cuerpo = document.getElementById("leyenda-cuerpo");
    const items = [
      ["#18A34B", "4G disponible (LTE)"],
      ["#E8B400", "Máx. 3G (UMTS)"],
      ["#E0492F", "Máx. 2G (GSM)"],
      ["#8A94A6", "Sin cobertura"],
    ];
    cuerpo.innerHTML =
      items
        .map(
          (i) =>
            '<div class="leyenda-item"><span class="leyenda-swatch" style="background:' +
            i[0] + '"></span>' + i[1] + "</div>"
        )
        .join("") +
      '<div class="nota-mini">Mejor tecnología disponible combinando ambos operadores.</div>';
  }

  // ======================================================================================
  // Consulta de punto: ¿qué operador me conviene?
  // ======================================================================================
  const btnUbic = document.getElementById("btn-ubicacion");
  const btnConsultar = document.getElementById("btn-consultar");

  btnUbic.addEventListener("click", () => {
    if (!navigator.geolocation) return alert("Tu navegador no permite geolocalización.");
    btnUbic.classList.add("activo");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        btnUbic.classList.remove("activo");
        const { latitude: lat, longitude: lon } = pos.coords;
        map.flyTo({ center: [lon, lat], zoom: 13 });
        consultarPunto(lat, lon);
      },
      () => {
        btnUbic.classList.remove("activo");
        alert("No se pudo obtener tu ubicación.");
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  });

  btnConsultar.addEventListener("click", () => {
    modoConsulta = !modoConsulta;
    btnConsultar.classList.toggle("activo", modoConsulta);
    map.getCanvas().style.cursor = modoConsulta ? "crosshair" : "";
  });

  map.on("click", (e) => {
    if (!modoConsulta) return;
    consultarPunto(e.lngLat.lat, e.lngLat.lng);
  });

  function ponerMarcador(lat, lon) {
    if (marcador) marcador.remove();
    marcador = new maplibregl.Marker({ color: "#1E54E0" }).setLngLat([lon, lat]).addTo(map);
  }

  function consultarPunto(lat, lon) {
    ponerMarcador(lat, lon);
    const panel = document.getElementById("panel-punto");
    const cuerpo = document.getElementById("punto-cuerpo");
    panel.classList.add("visible");
    cuerpo.innerHTML = '<div style="text-align:center;padding:14px"><span class="spinner"></span></div>';
    fetch("/api/punto?lat=" + lat + "&lon=" + lon)
      .then((r) => r.json())
      .then((d) => renderPunto(d))
      .catch(() => (cuerpo.innerHTML = '<p class="muted">Error consultando el punto.</p>'));
  }

  function pill(nivel) {
    if (!nivel) return '<span class="celda-no">—</span>';
    return (
      '<span class="celda-nivel" style="background:' + nivel.color + '" title="' +
      nivel.dbm + " dBm · " + nivel.metric + '">' + nivel.nivel_label + "</span>"
    );
  }

  function renderPunto(d) {
    const cuerpo = document.getElementById("punto-cuerpo");
    if (!d.dentro_azuay) {
      cuerpo.innerHTML =
        '<div class="reco sin"><div class="lbl">Fuera de cobertura del estudio</div>' +
        '<div class="op">El punto está fuera del Azuay</div></div>';
      return;
    }
    let html = "";
    if (d.cubierto) {
      html +=
        '<div class="reco"><div class="lbl">Operador recomendado aquí</div><div class="op">' +
        d.recomendado + "</div></div>";
    } else {
      html +=
        '<div class="reco sin"><div class="lbl">Resultado</div><div class="op">Sin cobertura aquí</div></div>';
    }
    html +=
      '<table class="tabla-punto"><thead><tr><th>Operador</th><th>2G</th><th>3G</th><th>4G</th></tr></thead><tbody>';
    d.operadores.forEach((o) => {
      html +=
        '<tr><td class="op-celda" style="color:' + o.op_color + '">' + o.op_label.split(" ")[0] +
        "</td><td>" + pill(o.tecnologias["2G"]) + "</td><td>" + pill(o.tecnologias["3G"]) +
        "</td><td>" + pill(o.tecnologias["4G"]) + "</td></tr>";
    });
    html += "</tbody></table>";
    html +=
      '<div class="nota-mini">Toca otro punto del mapa para volver a consultar. El nivel ' +
      "(Alta/Media/Baja) refleja la intensidad de señal estimada según la predicción del operador.</div>";
    cuerpo.innerHTML = html;
  }

  document.getElementById("cerrar-punto").addEventListener("click", () => {
    document.getElementById("panel-punto").classList.remove("visible");
    if (marcador) { marcador.remove(); marcador = null; }
  });

  // ======================================================================================
  // Mejor red / zonas sin cobertura
  // ======================================================================================
  document.getElementById("btn-mejor").addEventListener("click", (e) => {
    mejorActivo = !mejorActivo;
    e.currentTarget.classList.toggle("activo", mejorActivo);
    const v = mejorActivo ? "visible" : "none";
    map.setLayoutProperty("mejor-fill", "visibility", v);
    map.setLayoutProperty("mejor-linea", "visibility", v);
    // Atenuar capas de operador mientras se ve la mejor red
    Object.keys(estado).forEach((id) => {
      if (estado[id]) {
        map.setLayoutProperty("fill-" + id, "visibility", mejorActivo ? "none" : "visible");
        map.setLayoutProperty("line-" + id, "visibility", mejorActivo ? "none" : "visible");
      }
    });
    if (mejorActivo) leyendaMejorRed();
    else construirLeyenda();
  });

  // ======================================================================================
  // Ranking de cobertura por parroquia
  // ======================================================================================
  const modalRanking = document.getElementById("modal-ranking");
  document.getElementById("btn-ranking").addEventListener("click", abrirRanking);
  document.getElementById("cerrar-ranking").addEventListener("click", () => (modalRanking.style.display = "none"));
  modalRanking.querySelector(".modal-fondo").addEventListener("click", () => (modalRanking.style.display = "none"));

  let RANKING = null;
  function abrirRanking() {
    modalRanking.style.display = "flex";
    const body = document.getElementById("ranking-body");
    if (RANKING) return; // ya cargado
    body.innerHTML = '<div style="text-align:center;padding:30px"><span class="spinner"></span></div>';
    fetch("/api/ranking")
      .then((r) => r.json())
      .then((d) => { RANKING = d; renderRanking(d); })
      .catch(() => (body.innerHTML = '<p class="muted">Error cargando el ranking.</p>'));
  }

  function renderRanking(d) {
    const body = document.getElementById("ranking-body");
    let html =
      '<p class="muted" style="margin:0 0 14px">Porcentaje de la superficie de cada parroquia con cobertura ' +
      "(de cualquier operador/tecnología), y el detalle por red. Ordenado de mayor a menor cobertura total. " +
      '<a href="#" id="ver-mapa-rank">Ver en el mapa →</a></p>';
    html +=
      '<div class="tabla-wrap"><table class="datos"><thead><tr>' +
      "<th>#</th><th>Parroquia</th><th>Cantón</th><th>Área km²</th><th>Cobertura total</th>" +
      "<th>Claro 4G</th><th>Movistar 4G</th></tr></thead><tbody>";
    d.forEach((p, i) => {
      const tot = p.cobertura.cualquiera.pct;
      html +=
        "<tr><td>" + (i + 1) + '</td><td><b>' + p.parroquia + "</b></td><td>" + p.canton +
        '</td><td class="num">' + p.area_km2 + "</td><td>" + barra(tot) + '</td><td class="num">' +
        p.cobertura.claro_4g.pct + '%</td><td class="num">' + p.cobertura.movistar_4g.pct +
        "%</td></tr>";
    });
    html += "</tbody></table></div>";
    body.innerHTML = html;
    document.getElementById("ver-mapa-rank").addEventListener("click", (ev) => {
      ev.preventDefault();
      modalRanking.style.display = "none";
      choroplethRanking(d);
    });
  }

  function barra(pct) {
    return (
      '<div class="barra-pct"><span style="width:' + pct + '%"></span><em>' + pct + "%</em></div>"
    );
  }

  function choroplethRanking(d) {
    // Construir expresión match: parroquia -> color por % de cobertura total
    const exp = ["match", ["get", "parroquia"]];
    d.forEach((p) => {
      const pct = p.cobertura.cualquiera.pct;
      exp.push(p.parroquia, colorPct(pct));
    });
    exp.push("#dddddd");
    map.setPaintProperty("parroquias-relleno", "fill-color", exp);
    map.setLayoutProperty("parroquias-relleno", "visibility", "visible");
    leyendaChoropleth();
  }

  function colorPct(p) {
    if (p >= 90) return "#0F7A38";
    if (p >= 70) return "#18A34B";
    if (p >= 50) return "#E8B400";
    if (p >= 25) return "#E58A1A";
    return "#E0492F";
  }

  function leyendaChoropleth() {
    const cuerpo = document.getElementById("leyenda-cuerpo");
    const items = [
      ["#0F7A38", "≥ 90%"], ["#18A34B", "70–90%"], ["#E8B400", "50–70%"],
      ["#E58A1A", "25–50%"], ["#E0492F", "< 25%"],
    ];
    cuerpo.innerHTML =
      '<div style="font-size:11.5px;font-weight:800;color:var(--muted);margin-bottom:6px">% cobertura por parroquia</div>' +
      items
        .map((i) => '<div class="leyenda-item"><span class="leyenda-swatch" style="background:' + i[0] + '"></span>' + i[1] + "</div>")
        .join("") +
      '<div class="nota-mini"><a href="#" id="quitar-choro">Quitar choropleth</a></div>';
    const q = document.getElementById("quitar-choro");
    if (q) q.addEventListener("click", (ev) => {
      ev.preventDefault();
      map.setLayoutProperty("parroquias-relleno", "visibility", "none");
      construirLeyenda();
    });
  }

  // ======================================================================================
  // Comparador swipe (dos operadores lado a lado)
  // ======================================================================================
  document.getElementById("btn-comparar").addEventListener("click", toggleComparador);

  function estiloOperador(opId) {
    // Estilo independiente para cada lado del comparador: base + cobertura del operador.
    return {
      version: 8,
      glyphs: estiloBase.glyphs,
      sources: {
        base: estiloBase.sources.base,
        cobertura: { type: "vector", url: PMTILES_URL },
      },
      layers: [
        { id: "base", type: "raster", source: "base" },
        {
          id: "cob", type: "fill", source: "cobertura", "source-layer": "cobertura",
          filter: ["==", ["get", "op"], opId],
          paint: { "fill-color": ["get", "color"], "fill-opacity": 0.6 },
        },
        {
          id: "cob-l", type: "line", source: "cobertura", "source-layer": "cobertura",
          filter: ["==", ["get", "op"], opId],
          paint: { "line-color": ["get", "color"], "line-width": 0.4, "line-opacity": 0.5 },
        },
      ],
    };
  }

  function toggleComparador() {
    const btn = document.getElementById("btn-comparar");
    if (comparador) {
      if (comparador.cleanup) comparador.cleanup();
      comparador.izq.remove();
      comparador.der.remove();
      document.getElementById("cmp-contenedor").remove();
      comparador = null;
      btn.classList.remove("activo");
      document.getElementById("swipe-izq").classList.remove("visible");
      document.getElementById("swipe-der").classList.remove("visible");
      document.getElementById("mapa").style.visibility = "visible";
      return;
    }
    btn.classList.add("activo");
    document.getElementById("mapa").style.visibility = "hidden";
    const wrap = document.querySelector(".mapa-wrap");
    const cont = document.createElement("div");
    cont.id = "cmp-contenedor";
    cont.style.cssText = "position:absolute;inset:0;z-index:5;overflow:hidden;";
    cont.innerHTML =
      '<div id="cmp-izq" style="position:absolute;inset:0"></div>' +
      '<div id="cmp-der" style="position:absolute;inset:0"></div>' +
      '<div id="cmp-handle" style="position:absolute;top:0;bottom:0;left:50%;width:4px;margin-left:-2px;' +
        'background:#fff;box-shadow:0 0 0 1px rgba(10,37,64,.25);cursor:ew-resize;z-index:7;">' +
        '<div style="position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:36px;height:36px;' +
        'border-radius:50%;background:#fff;box-shadow:0 2px 10px rgba(10,37,64,.35);display:grid;place-items:center;' +
        'color:#1E54E0;font-weight:900;font-size:16px;">⇆</div></div>';
    wrap.appendChild(cont);

    const c = map.getCenter(), z = map.getZoom();
    const base = { center: c, zoom: z, minZoom: 7, maxZoom: 16, attributionControl: false };
    const izq = new maplibregl.Map(Object.assign({ container: "cmp-izq", style: estiloOperador("claro") }, base));
    const der = new maplibregl.Map(Object.assign({ container: "cmp-der", style: estiloOperador("movistar") }, base));
    comparador = { izq, der };

    // Sincronizar las dos vistas (mover/zoom de una replica en la otra).
    let sincronizando = false;
    function enlazar(a, b) {
      a.on("move", () => {
        if (sincronizando) return;
        sincronizando = true;
        b.jumpTo({ center: a.getCenter(), zoom: a.getZoom(), bearing: a.getBearing(), pitch: a.getPitch() });
        sincronizando = false;
      });
    }
    enlazar(izq, der);
    enlazar(der, izq);

    // Divisor arrastrable: el mapa derecho (Movistar) se recorta para revelar el izquierdo (Claro).
    const derDiv = document.getElementById("cmp-der");
    const handle = document.getElementById("cmp-handle");
    const setPos = (pct) => {
      pct = Math.max(4, Math.min(96, pct));
      derDiv.style.clipPath = "inset(0 0 0 " + pct + "%)";
      handle.style.left = pct + "%";
    };
    setPos(50);
    let arrastrando = false;
    handle.addEventListener("pointerdown", (e) => { arrastrando = true; e.preventDefault(); });
    const onMove = (e) => {
      if (!arrastrando) return;
      const r = cont.getBoundingClientRect();
      setPos(((e.clientX - r.left) / r.width) * 100);
    };
    const onUp = () => { arrastrando = false; };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    comparador.cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };

    document.getElementById("swipe-izq").classList.add("visible");
    document.getElementById("swipe-der").classList.add("visible");
  }
})();
