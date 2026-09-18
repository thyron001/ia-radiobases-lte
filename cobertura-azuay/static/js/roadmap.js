/* ==========================================================================================
   Página /roadmap
   · Zoom del diagrama (SVG inline).
   · Popups explicativos: al hacer clic en un bloque que tiene contenido en
     templates/roadmap/_etapaN.html se abre su explicación. Las fórmulas se dibujan con KaTeX
     y el código con highlight.js (ambos cargados desde CDN; si fallan, el texto se ve igual).
   ========================================================================================== */
(function () {
  "use strict";

  /* ---------------------------------------------------------------------------------------
     1. Zoom
     --------------------------------------------------------------------------------------- */
  var lienzo = document.getElementById("lienzo");
  var hoja = document.getElementById("hoja");
  var txtZoom = document.getElementById("zoom-txt");
  var ANCHO_BASE = 0;          // ancho que equivale al 100 %: el del lienzo
  var zoom = 1;
  var MIN = 0.5, MAX = 8;

  function anchoDisponible() {
    var estilo = getComputedStyle(lienzo);
    var w = lienzo.clientWidth - parseFloat(estilo.paddingLeft) - parseFloat(estilo.paddingRight);
    return Math.max(280, w);
  }
  function aplicarZoom() {
    hoja.style.width = Math.round(ANCHO_BASE * zoom) + "px";
    txtZoom.textContent = Math.round(zoom * 100) + " %";
  }
  function ajustar() {
    ANCHO_BASE = anchoDisponible();
    zoom = 1;
    aplicarZoom();
  }
  function cambiarZoom(f) {
    var antes = zoom;
    zoom = Math.min(MAX, Math.max(MIN, zoom * f));
    var centro = (lienzo.scrollLeft + lienzo.clientWidth / 2) / antes;   // mantiene el foco
    aplicarZoom();
    lienzo.scrollLeft = centro * zoom - lienzo.clientWidth / 2;
  }

  document.getElementById("mas").onclick = function () { cambiarZoom(1.25); };
  document.getElementById("menos").onclick = function () { cambiarZoom(1 / 1.25); };
  document.getElementById("ajustar").onclick = ajustar;
  lienzo.addEventListener("wheel", function (e) {
    if (!e.ctrlKey) return;
    e.preventDefault();
    cambiarZoom(e.deltaY < 0 ? 1.1 : 1 / 1.1);
  }, { passive: false });
  window.addEventListener("resize", function () {
    if (Math.abs(zoom - 1) < 0.001) ajustar();
  });
  ajustar();
  window.addEventListener("load", ajustar);
  // Si la pestaña se abre oculta, el ancho puede leerse como 0: se reintenta un momento.
  var intentos = 0;
  var reintento = setInterval(function () {
    if (++intentos > 20) { clearInterval(reintento); return; }
    var w = anchoDisponible();
    if (w > 280 && Math.abs(zoom - 1) < 0.001 && Math.abs(ANCHO_BASE - w) > 1) ajustar();
  }, 300);

  /* ---------------------------------------------------------------------------------------
     2. Popups
     --------------------------------------------------------------------------------------- */
  var ETAPAS = {
    "1": { nombre: "Etapa 1 · Adquisición y estructuración de datos", color: "#2E75B6", tinte: "#EAF2FA" },
    "2": { nombre: "Etapa 2 · Diagnóstico y procesamiento de capas", color: "#278642", tinte: "#E9F5ED" },
    "3": { nombre: "Etapa 3 · Modelo predictivo Random Forest", color: "#7030A0", tinte: "#F2EBF7" },
    "4": { nombre: "Etapa 4 · Evaluación frente a planificación tradicional", color: "#CC6600", tinte: "#FCF0E3" },
    "5": { nombre: "Etapa 5 · Plataforma web interactiva", color: "#C0392B", tinte: "#FBECEA" }
  };

  var svg = document.getElementById("diagrama");
  var modal = document.getElementById("rm-modal");
  var cuerpo = document.getElementById("rm-cuerpo");
  var titulo = document.getElementById("rm-titulo");
  var chipEtapa = document.getElementById("rm-etapa");
  var chipTipo = document.getElementById("rm-tipo");
  var posicion = document.getElementById("rm-posicion");
  var btnAnterior = document.getElementById("rm-anterior");
  var btnSiguiente = document.getElementById("rm-siguiente");

  // El orden de los <template> es el orden de navegación.
  var plantillas = Array.prototype.slice.call(
    document.querySelectorAll("#rm-contenidos template[data-info]"));
  var orden = plantillas.map(function (t) { return t.getAttribute("data-info"); });
  var actual = -1;
  var focoPrevio = null;

  function etapaDe(id) {
    if (id.indexOf("etapa-") === 0) return id.slice(6);
    var g = document.getElementById(id);
    if (g && g.getAttribute("data-etapa")) return g.getAttribute("data-etapa");
    if (id === "con-a2") return "3";
    return "";
  }

  // Réplica del texto del bloque, respetando negritas, cursivas y monoespaciado del SVG.
  function escapar(t) {
    return t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function lineaHtml(textoSvg) {
    var html = "";
    textoSvg.childNodes.forEach(function (n) {
      if (n.nodeType === 3) { html += escapar(n.textContent); return; }
      var t = escapar(n.textContent);
      if (n.getAttribute("font-weight") === "bold") html += "<b>" + t + "</b>";
      else if (n.getAttribute("font-style") === "italic") html += "<i>" + t + "</i>";
      else if ((n.getAttribute("class") || "").indexOf("mono") >= 0) html += "<code>" + t + "</code>";
      else html += t;
    });
    return html;
  }
  function replicaBloque(id) {
    var g = document.getElementById(id);
    if (!g) return null;
    var clase = (g.getAttribute("class") || "").replace("bloque", "").trim().split(" ")[0] || "proc";
    var caja = document.createElement("div");
    caja.className = "rm-simbolo rm-simbolo-" + clase;
    var etiqueta = document.createElement("span");
    etiqueta.className = "rm-simbolo-etq";
    etiqueta.textContent = "Lo que dice el bloque";
    var contenido = document.createElement("div");
    contenido.className = "rm-simbolo-txt";
    contenido.innerHTML = Array.prototype.map.call(g.querySelectorAll("text"), lineaHtml).join("<br>");
    caja.appendChild(etiqueta);
    caja.appendChild(contenido);
    return caja;
  }

  function dibujarFormulasYCodigo() {
    if (window.renderMathInElement) {
      window.renderMathInElement(cuerpo, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "\\(", right: "\\)", display: false }
        ],
        throwOnError: false
      });
    }
    if (window.hljs) {
      cuerpo.querySelectorAll("pre code").forEach(function (b) { window.hljs.highlightElement(b); });
    }
  }

  function abrir(indice) {
    if (indice < 0 || indice >= plantillas.length) return;
    var tpl = plantillas[indice];
    var id = orden[indice];
    var etapa = ETAPAS[etapaDe(id)] || ETAPAS["3"];

    actual = indice;
    modal.style.setProperty("--etapa", etapa.color);
    modal.style.setProperty("--etapa-tinte", etapa.tinte);
    titulo.textContent = tpl.getAttribute("data-titulo");
    chipEtapa.textContent = etapa.nombre;
    chipTipo.textContent = tpl.getAttribute("data-tipo") || "";

    cuerpo.innerHTML = "";
    if (id.indexOf("etapa-") !== 0) {
      var replica = replicaBloque(id);
      if (replica) cuerpo.appendChild(replica);
    }
    cuerpo.appendChild(tpl.content.cloneNode(true));
    dibujarFormulasYCodigo();
    cuerpo.scrollTop = 0;

    posicion.textContent = (indice + 1) + " de " + plantillas.length;
    btnAnterior.disabled = indice === 0;
    btnSiguiente.disabled = indice === plantillas.length - 1;

    if (modal.hidden) {
      focoPrevio = document.activeElement;
      modal.hidden = false;
      document.body.classList.add("rm-sin-scroll");
      modal.querySelector(".rm-cerrar").focus();
    }
    if (history.replaceState) history.replaceState(null, "", "#" + id);
  }

  function cerrar() {
    modal.hidden = true;
    document.body.classList.remove("rm-sin-scroll");
    actual = -1;
    if (history.replaceState) history.replaceState(null, "", location.pathname);
    if (focoPrevio && focoPrevio.focus) focoPrevio.focus();
  }

  // Hace clicable (y accesible con teclado) un elemento del SVG.
  function volverClicable(el, indice, nombre) {
    if (!el) return;
    el.classList.add("rm-clicable");
    el.setAttribute("tabindex", "0");
    el.setAttribute("role", "button");
    el.setAttribute("aria-label", "Ver explicación: " + nombre);
    el.addEventListener("click", function () { abrir(indice); });
    el.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); abrir(indice); }
    });
  }

  orden.forEach(function (id, i) {
    var nombre = plantillas[i].getAttribute("data-titulo");
    if (id.indexOf("etapa-") === 0) {
      var n = id.slice(6);
      volverClicable(svg.querySelector('.banda[data-etapa="' + n + '"] .barra'), i, nombre);
      volverClicable(svg.querySelector('.rotulo[data-etapa="' + n + '"]'), i, nombre);
    } else {
      volverClicable(document.getElementById(id), i, nombre);
    }
  });

  modal.addEventListener("click", function (e) {
    if (e.target.closest("[data-cerrar]")) cerrar();
  });
  btnAnterior.addEventListener("click", function () { abrir(actual - 1); });
  btnSiguiente.addEventListener("click", function () { abrir(actual + 1); });
  document.addEventListener("keydown", function (e) {
    if (modal.hidden) return;
    if (e.key === "Escape") cerrar();
    else if (e.key === "ArrowRight" && !btnSiguiente.disabled) abrir(actual + 1);
    else if (e.key === "ArrowLeft" && !btnAnterior.disabled) abrir(actual - 1);
  });

  // Enlace directo: /roadmap#n-entrenamiento abre ese popup al cargar.
  window.addEventListener("load", function () {
    var id = decodeURIComponent(location.hash.slice(1));
    var i = orden.indexOf(id);
    if (i >= 0) abrir(i);
  });
})();
