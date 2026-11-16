"""Extrae las tablas de celdas/antenas por estructura de la página de Notion «Ubicaciones de Estaciones Base».

Uso: python extraer_sectores_notion.py <archivo_json_de_la_pagina> <operadora: Claro|Movistar|CNT>
Escribe datos/<operadora>_sectores_rfe1a.csv
"""
import csv
import json
import re
import sys
from pathlib import Path

ruta, oper = sys.argv[1], sys.argv[2]
t = json.loads(Path(ruta).read_text(encoding="utf-8"))["text"]
heads = [(m.start(), m.group(0)) for m in re.finditer(r"^### Estructura .*$", t, re.M)]
ini = {o: t.find(f"# {o} - ") for o in ("Movistar", "Claro")}
ini_cnt = t.find("# CNT")
rows = []
for k, (pos, h) in enumerate(heads):
    end = heads[k + 1][0] if k + 1 < len(heads) else len(t)
    nxt = re.search(r"^# ", t[pos:], re.M)
    if nxt:
        end = min(end, pos + nxt.start())
    m = re.match(r"### Estructura (S\d+) (.*?)(?: \((Movistar|Claro|CNT)\))?$", h)
    cod, nom, op = m.group(1), m.group(2).replace("\\", ""), m.group(3)
    if op is None:   # sección de El Valle, sin sufijo
        op = "Movistar" if ini["Movistar"] < pos < ini["Claro"] else "Claro" if ini["Claro"] < pos < ini_cnt else "CNT"
    if op != oper:
        continue
    for ln in t[pos:end].splitlines():
        if not ln.startswith("|") or ln.startswith("| ---") or ln.startswith("| Cell"):
            continue
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) < 14:
            continue
        def f(x):
            try:
                return float(x)
            except ValueError:
                return None
        rows.append(dict(codigo=cod, nombre=nom, cell_id=c[0], banda=c[1], sector=c[2], mimo=c[4], antena=c[7],
                         azimut=f(c[8]), ganancia_dbi=f(c[9]), altura_m=f(c[10]), equipo=c[11],
                         potencia_dbm=f(c[12]), pire_w=f(c[13])))
out = Path(__file__).resolve().parents[1] / "datos" / f"{oper.lower()}_sectores_rfe1a.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(out.name, len(rows), "filas,", len({r['codigo'] for r in rows}), "estructuras")
