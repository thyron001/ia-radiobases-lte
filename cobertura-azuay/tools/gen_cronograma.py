# -*- coding: utf-8 -*-
"""
Genera static/data/cronograma.json a partir de tools/cronograma_datos.py.

Ademas de volcar el plan, hace de control de calidad:

  1. Comprueba que estan TODOS los dias laborables (lunes a sabado) entre la fecha de
     inicio y la de fin, sin huecos ni repetidos.
  2. Comprueba que las actividades de cada dia suman las horas del presupuesto diario.
  3. Lee los bloques reales del diagrama en templates/roadmap/_etapa*.html y verifica que
     todos los bloques citados existen y que ninguno del diagrama se quedo sin fecha.
  4. Calcula, para cada bloque, la ventana de fechas en la que se trabaja.

Uso (desde la carpeta cobertura-azuay):
    python tools/gen_cronograma.py
"""
from __future__ import annotations
import datetime as dt
import glob
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.normpath(os.path.join(AQUI, ".."))
sys.path.insert(0, AQUI)

import cronograma_datos as P  # noqa: E402

SALIDA = os.path.join(APP, "static", "data", "cronograma.json")
DIAS_ES = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"]
MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
            "septiembre", "octubre", "noviembre", "diciembre"]
FERIADOS = {"2026-11-02": "Dia de los Difuntos", "2026-11-03": "Independencia de Cuenca"}


def leer_bloques_del_diagrama():
    """Catalogo de bloques {id: {titulo, tipo, etapa}} leido de las explicaciones."""
    cat = {}
    for ruta in sorted(glob.glob(os.path.join(APP, "templates", "roadmap", "_etapa*.html"))):
        etapa = re.search(r"_etapa(\d)", os.path.basename(ruta)).group(1)
        html = open(ruta, encoding="utf-8").read()
        for m in re.finditer(
                r'<template\s+data-info="([^"]+)"\s+data-titulo="([^"]+)"\s+data-tipo="([^"]+)"',
                html):
            cat[m.group(1)] = {"titulo": m.group(2), "tipo": m.group(3), "etapa": etapa}
    return cat


def horas(txt):
    return float(str(txt).replace("h", "").strip())


def fmt_larga(f):
    d = dt.date.fromisoformat(f)
    return "%s %d de %s" % (DIAS_ES[d.weekday()], d.day, MESES_ES[d.month - 1])


def main():
    cat = leer_bloques_del_diagrama()
    errores, avisos = [], []

    # --- Recorrer el plan y enriquecer cada dia ------------------------------------
    vistos, ventanas, por_carril = [], {}, {}
    for sem in P.SEMANAS:
        h_sem = 0.0
        for dia in sem["dias"]:
            f = dia["fecha"]
            d = dt.date.fromisoformat(f)
            if d.weekday() == 6:
                errores.append("%s es domingo y el plan no trabaja domingos" % f)
            vistos.append(f)
            dia["dow"] = DIAS_ES[d.weekday()]
            dia["larga"] = fmt_larga(f)
            dia["feriado"] = FERIADOS.get(f)
            dia["semana"] = sem["n"]
            suma = 0.0
            for act in dia["actividades"]:
                h = horas(act["h"])
                suma += h
                por_carril[act["carril"]] = por_carril.get(act["carril"], 0.0) + h
                for b in act["bloques"]:
                    if b not in cat:
                        errores.append("%s: el bloque '%s' no existe en el diagrama" % (f, b))
                    v = ventanas.setdefault(b, {"desde": f, "hasta": f, "dias": [], "cierre": ""})
                    v["desde"] = min(v["desde"], f)
                    v["hasta"] = max(v["hasta"], f)
                    v["dias"].append(f)
                    v["cierre"] = act["hecho"]
            dia["horas"] = round(suma, 2)
            h_sem += suma
            if abs(suma - P.META["horas_dia"]) > 0.01:
                errores.append("%s suma %.2f h (deberia sumar %.2f)"
                               % (f, suma, P.META["horas_dia"]))
        sem["horas"] = round(h_sem, 2)
        sem["larga"] = "%s a %s" % (fmt_larga(sem["desde"]), fmt_larga(sem["hasta"]))

    # --- Ningun dia laborable se queda fuera ---------------------------------------
    ini = dt.date.fromisoformat(P.META["inicio"])
    fin = dt.date.fromisoformat(P.META["fin"])
    esperados = []
    d = ini
    while d <= fin:
        if d.weekday() != 6:
            esperados.append(d.isoformat())
        d += dt.timedelta(days=1)
    faltan = sorted(set(esperados) - set(vistos))
    sobran = sorted(set(vistos) - set(esperados))
    if faltan:
        errores.append("faltan dias en el plan: %s" % ", ".join(faltan))
    if sobran:
        errores.append("dias fuera del rango: %s" % ", ".join(sobran))
    if len(vistos) != len(set(vistos)):
        errores.append("hay fechas repetidas en el plan")

    # --- Bloques del diagrama sin fecha --------------------------------------------
    for bid, info in cat.items():
        if bid.startswith("etapa-"):
            continue
        if bid not in ventanas:
            avisos.append("el bloque '%s' (%s) no tiene ninguna actividad asignada"
                          % (bid, info["titulo"]))

    # --- Catalogo final de bloques, con ventana y dependencias ---------------------
    bloques = []
    for bid, info in cat.items():
        v = ventanas.get(bid)
        if bid.startswith("etapa-"):           # la franja de etapa cubre toda la etapa
            fechas = [w["desde"] for b2, w in ventanas.items() if cat[b2]["etapa"] == info["etapa"]]
            fechas += [w["hasta"] for b2, w in ventanas.items() if cat[b2]["etapa"] == info["etapa"]]
            v = {"desde": min(fechas), "hasta": max(fechas), "dias": [],
                 "cierre": "Se cierra cuando todos sus bloques estan en verde."} if fechas else None
        bloques.append({
            "id": bid, "titulo": info["titulo"], "tipo": info["tipo"], "etapa": info["etapa"],
            "desde": v["desde"] if v else None, "hasta": v["hasta"] if v else None,
            "dias": sorted(set(v["dias"])) if v else [],
            "cierre": v["cierre"] if v else "",
            "depende": P.DEPENDE.get(bid, []),
        })
    bloques.sort(key=lambda b: (b["etapa"], b["desde"] or "9999"))

    total_h = round(sum(s["horas"] for s in P.SEMANAS), 2)
    meta = dict(P.META)
    meta.update({
        "n_dias": len(vistos), "horas_totales": total_h,
        "n_bloques": len([b for b in bloques if not b["id"].startswith("etapa-")]),
        "n_actividades": sum(len(d["actividades"]) for s in P.SEMANAS for d in s["dias"]),
        "horas_por_carril": {k: round(v, 2) for k, v in sorted(por_carril.items())},
        "generado": dt.date.today().isoformat(),
    })

    doc = {"meta": meta, "etapas": P.ETAPAS, "carriles": P.CARRILES, "semanas": P.SEMANAS,
           "bloques": bloques, "riesgos": P.RIESGOS, "sacrificables": P.SACRIFICABLES,
           "hitos": P.HITOS}

    print("== Cronograma ==")
    print("  dias: %d | actividades: %d | horas: %.1f" %
          (meta["n_dias"], meta["n_actividades"], total_h))
    print("  horas por carril: %s" % meta["horas_por_carril"])
    for a in avisos:
        print("  [aviso] %s" % a)
    for e in errores:
        print("  [ERROR] %s" % e)
    if errores:
        print("== NO se escribio nada: corrige los errores ==")
        return 1

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print("  -> %s (%.0f KB)" % (SALIDA, os.path.getsize(SALIDA) / 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
