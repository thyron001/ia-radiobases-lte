"""Rama modelo-sin-distancias-urbanas: rehace el modelo de sitios sin dist_area_urbana_m ni dist_centro_cuenca_m.

Repite, en orden, todo lo que depende de las variables de contexto urbano (S01–S12 no las usan y no cambian):

  1. entrenar_modelo_sitios.py tanda3  → S13 (contexto sin distancias), permutación contra el control de
     ruido, variables_elegidas.json, S14 y S15.
  2. entrenar_modelo_sitios.py tanda4  → S16–S20 y estabilidad.csv con las variables nuevas.
  3. config_final.json                 → predictores = variables_elegidas.json; textos de los mapas.
  4. prueba_torres_ocultas.py
  5. finalizar_modelo_sitios.py        → modelo_final.joblib, prediccion_celdas.csv, sitios, mapas.
  6. reporte_modelo_sitios.py
  7. explicacion_entrenamiento_html.py → applet explicativo con el modelo nuevo.

Uso:  python reentrenar_sin_distancias.py [desde_paso] [hasta_paso]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PY = sys.executable
SALIDAS = AQUI.parent / "salidas"


def correr(*args):
    t0 = time.time()
    print(f"\n=== {' '.join(args)} · {time.strftime('%H:%M')} ===", flush=True)
    subprocess.run([PY, "-u", *args], cwd=AQUI, check=True)
    print(f"=== listo en {(time.time() - t0) / 60:.1f} min ===", flush=True)


def actualizar_config():
    cfg_p = SALIDAS / "config_final.json"
    cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
    elegidas = json.loads((SALIDAS / "variables_elegidas.json").read_text(encoding="utf-8"))
    assert not {"dist_area_urbana_m", "dist_centro_cuenca_m"} & set(elegidas)
    cfg["predictores"] = elegidas
    cfg["variables_excluidas"] = ["dist_area_urbana_m", "dist_centro_cuenca_m"]
    textos = {
        "S13_contexto": ("S13 · Con contexto urbano (sin distancias a la ciudad)",
                         "Se agregan la población a 5 km y los PoI a 2 km. Las distancias al borde urbano y al centro de "
                         "Cuenca no se usan: la cercanía a la ciudad no es un criterio para ubicar una radiobase."),
        "S16_seleccion_radio250": ("S16 · Configuración elegida",
                                   f"{len(elegidas)} variables elegidas por permutación (sin distancias a la ciudad), "
                                   "positivos a 250 m, ensamble de 10 bosques."),
    }
    cfg["mapas"] = [[n, *textos.get(n, (t, d))] for n, t, d in cfg["mapas"]]
    cfg_p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"config_final.json: {len(elegidas)} predictores → {elegidas}", flush=True)


PASOS = [
    lambda: correr("entrenar_modelo_sitios.py", "tanda3"),
    lambda: correr("entrenar_modelo_sitios.py", "tanda4"),
    actualizar_config,
    lambda: correr("prueba_torres_ocultas.py"),
    lambda: correr("finalizar_modelo_sitios.py"),
    lambda: correr("reporte_modelo_sitios.py"),
    lambda: correr("explicacion_entrenamiento_html.py"),
]

if __name__ == "__main__":
    desde = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    hasta = int(sys.argv[2]) if len(sys.argv) > 2 else len(PASOS)
    for i, paso in enumerate(PASOS, 1):
        if desde <= i <= hasta:
            print(f"\n##### paso {i}/{len(PASOS)}", flush=True)
            paso()
    print("\nTODO LISTO", time.strftime("%H:%M"), flush=True)
