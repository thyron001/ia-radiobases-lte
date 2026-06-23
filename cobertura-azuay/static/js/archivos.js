/* ==========================================================================================
   Cobertura Azuay — Explorador de datos (/archivos)
   Muestra, para cada capa, su tabla de atributos ORIGINAL (.dbf, tal cual la entregó el
   operador) o las BANDAS NORMALIZADAS que usa la app. Todo a partir de window.META.
   ========================================================================================== */
(function () {
  "use strict";
  const META = window.META;
  const selCapa = document.getElementById("sel-capa");
  const selVista = document.getElementById("sel-vista");
  const tabla = document.getElementById("tabla-explorador");
  const metaSpan = document.getElementById("explorador-meta");
  const nota = document.getElementById("explorador-nota");

  // Poblar selector de capas
  META.capas.forEach((c) => {
    const o = document.createElement("option");
    o.value = c.id;
    o.textContent = c.op_label.split(" ")[0] + " · " + c.tech_label;
    selCapa.appendChild(o);
  });

  function capaActual() {
    return META.capas.find((c) => c.id === selCapa.value) || META.capas[0];
  }

  function esColor(col) {
    return col.toUpperCase() === "COLOR";
  }

  function swatchRGB(valor) {
    // "255 0 0" -> swatch + texto
    const partes = String(valor).trim().split(/\s+/);
    if (partes.length === 3) {
      const rgb = "rgb(" + partes.join(",") + ")";
      return '<span class="swatch-rgb" style="background:' + rgb + '"></span>' + valor;
    }
    return valor;
  }

  function render() {
    const capa = capaActual();
    const vista = selVista.value;

    metaSpan.innerHTML =
      "Archivo: <code>" + capa.archivo_origen + "</code> · " +
      capa.n_features + " polígonos · métrica: " + capa.metric +
      " · área total: " + capa.area_total_km2 + " km²";

    if (vista === "cruda") {
      renderCruda(capa);
      nota.textContent =
        capa.op === "claro"
          ? "Claro entrega columnas mínimas: 'Float' es el umbral en dBm y 'String' va vacía."
          : "Movistar entrega columnas descriptivas: LEGEND (texto), THRESHOLD (dBm), COLOR (RGB) y Prediction (estudio de origen).";
    } else {
      renderNormalizada(capa);
      nota.textContent =
        "Bandas separadas calculadas por la app: una fila por nivel de señal, con su color, umbral y área en km².";
    }
  }

  function renderCruda(capa) {
    const cols = capa.columnas_originales;
    let html = "<thead><tr>";
    cols.forEach((c) => (html += "<th>" + c + "</th>"));
    html += "</tr></thead><tbody>";
    capa.filas_originales.forEach((fila) => {
      html += "<tr>";
      cols.forEach((c) => {
        let v = fila[c];
        if (v === null || v === undefined) v = '<span class="muted">—</span>';
        else if (esColor(c)) v = swatchRGB(v);
        const num = typeof fila[c] === "number" ? " num" : "";
        html += '<td class="' + num.trim() + '">' + v + "</td>";
      });
      html += "</tr>";
    });
    html += "</tbody>";
    tabla.innerHTML = html;
  }

  function renderNormalizada(capa) {
    let html =
      "<thead><tr><th>Nivel</th><th>Etiqueta</th><th>Umbral (dBm)</th><th>Color</th><th>Área (km²)</th></tr></thead><tbody>";
    (capa.bandas || []).forEach((b) => {
      html +=
        "<tr><td><b>" + b.nivel + "</b></td><td>" + b.nivel_label +
        '</td><td class="num">' + b.dbm +
        '</td><td><span class="swatch-rgb" style="background:' + b.color + '"></span>' + b.color +
        '</td><td class="num">' + b.area_km2 + "</td></tr>";
    });
    html += "</tbody>";
    tabla.innerHTML = html;
  }

  selCapa.addEventListener("change", render);
  selVista.addEventListener("change", render);
  render();
})();
