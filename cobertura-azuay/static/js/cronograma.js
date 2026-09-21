/* ==========================================================================================
   Página /cronograma — interacción
   ------------------------------------------------------------------------------------------
   La página ya llega pintada desde el servidor. Aquí solo se añade:
     · las pestañas (día a día / bloques / hitos / riesgos),
     · el filtro por etapa o carril de trabajo,
     · plegar y desplegar semanas, y el botón "Hoy",
     · marcar actividades como hechas, con la barra de avance de cada semana.
   Lo marcado se guarda en localStorage: es del navegador de cada quien, no se comparte.
   ========================================================================================== */
(function () {
  "use strict";

  var CLAVE = "cronograma-hechas-v1";

  // ---------------------------------------------------------------------- almacenamiento
  function leerHechas() {
    try { return JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch (e) { return {}; }
  }
  function guardarHechas(h) {
    try { localStorage.setItem(CLAVE, JSON.stringify(h)); } catch (e) { /* sin persistencia */ }
  }

  // ---------------------------------------------------------------------------- pestañas
  var tabs = document.querySelectorAll(".cr-tab");
  tabs.forEach(function (t) {
    t.addEventListener("click", function () {
      tabs.forEach(function (o) { o.classList.remove("activo"); });
      t.classList.add("activo");
      document.querySelectorAll(".cr-vista").forEach(function (v) {
        v.hidden = v.id !== "vista-" + t.dataset.vista;
      });
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  // ----------------------------------------------------------------------------- filtros
  var chips = document.querySelectorAll(".cr-chip");
  chips.forEach(function (c) {
    c.addEventListener("click", function () {
      chips.forEach(function (o) { o.classList.remove("activo"); });
      c.classList.add("activo");
      var f = c.dataset.carril;
      document.querySelectorAll(".cr-act").forEach(function (a) {
        a.hidden = !!f && a.dataset.carril !== f;
      });
      // Un día sin ninguna actividad visible se atenúa; una semana entera, se pliega.
      document.querySelectorAll(".cr-dia").forEach(function (d) {
        var vis = d.querySelectorAll(".cr-act:not([hidden])").length;
        d.classList.toggle("cr-vacio", vis === 0);
      });
      document.querySelectorAll(".cr-semana").forEach(function (s) {
        var vis = s.querySelectorAll(".cr-act:not([hidden])").length;
        s.classList.toggle("cr-vacio", vis === 0);
      });
    });
  });

  // ------------------------------------------------------------------- plegar semanas
  function plegar(sem, plegada) {
    sem.classList.toggle("plegada", plegada);
    var b = sem.querySelector(".cr-sem-toggle");
    if (b) { b.setAttribute("aria-expanded", String(!plegada)); b.textContent = plegada ? "▸" : "▾"; }
  }
  document.querySelectorAll(".cr-sem-toggle").forEach(function (b) {
    b.addEventListener("click", function () {
      var sem = b.closest(".cr-semana");
      plegar(sem, !sem.classList.contains("plegada"));
    });
  });

  var btnTodo = document.getElementById("cr-todo");
  if (btnTodo) {
    btnTodo.addEventListener("click", function () {
      var hayAbierta = document.querySelector(".cr-semana:not(.plegada)");
      document.querySelectorAll(".cr-semana").forEach(function (s) { plegar(s, !!hayAbierta); });
      btnTodo.textContent = hayAbierta ? "Desplegar todo" : "Plegar todo";
    });
  }

  // ------------------------------------------------------------------------ avance
  function refrescarAvance() {
    var hechas = leerHechas();
    document.querySelectorAll(".cr-semana").forEach(function (sem) {
      var actos = sem.querySelectorAll(".cr-act");
      var n = 0;
      actos.forEach(function (a) { if (hechas[a.dataset.id]) n++; });
      var barra = sem.querySelector(".cr-sem-prog i");
      var txt = sem.querySelector(".cr-sem-prog span");
      var pct = actos.length ? Math.round((n / actos.length) * 100) : 0;
      if (barra) barra.style.setProperty("--p", pct + "%");
      if (txt) txt.textContent = n + " / " + actos.length;
      sem.classList.toggle("completa", actos.length > 0 && n === actos.length);
    });
  }

  var hechasIni = leerHechas();
  document.querySelectorAll(".cr-act").forEach(function (act) {
    var caja = act.querySelector(".cr-hecha");
    if (!caja) return;
    if (hechasIni[act.dataset.id]) { caja.checked = true; act.classList.add("hecha"); }
    caja.addEventListener("change", function () {
      var h = leerHechas();
      if (caja.checked) { h[act.dataset.id] = 1; } else { delete h[act.dataset.id]; }
      guardarHechas(h);
      act.classList.toggle("hecha", caja.checked);
      refrescarAvance();
    });
  });
  refrescarAvance();

  // --------------------------------------------------------------------------- hoy
  function hoyISO() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" +
           String(d.getDate()).padStart(2, "0");
  }
  var hoy = hoyISO();
  var dias = Array.prototype.map.call(document.querySelectorAll(".cr-dia"), function (d) {
    return d.dataset.fecha;
  });
  // El día de hoy, o el primero que venga después (si hoy es domingo o está fuera del plan).
  var objetivo = null;
  for (var i = 0; i < dias.length; i++) { if (dias[i] >= hoy) { objetivo = dias[i]; break; } }
  if (objetivo) {
    var el = document.getElementById("dia-" + objetivo);
    if (el) el.classList.add(objetivo === hoy ? "es-hoy" : "es-proximo");
  }
  var btnHoy = document.getElementById("cr-hoy");
  if (btnHoy) {
    btnHoy.addEventListener("click", function () {
      if (!objetivo) { return; }
      var el = document.getElementById("dia-" + objetivo);
      if (!el) return;
      var sem = el.closest(".cr-semana");
      if (sem) plegar(sem, false);
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    });
    if (!objetivo) btnHoy.disabled = true;
  }
})();
