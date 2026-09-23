# -*- coding: utf-8 -*-
"""
Ejecuta todas las variantes generadas y arma la tabla comparativa.

Deja en `salidas/experimentos_rf/`:
  - <variante>.txt    la salida completa de cada corrida
  - comparativa.md    una tabla con exactitud y matriz de confusión de todas

Uso:  python scripts/ejecutar_variantes.py
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1]
VARIANTES = PIPELINE / "scripts" / "variantes"
SALIDAS = PIPELINE / "salidas" / "experimentos_rf"


def extraer(texto):
    """Saca los números clave de la salida de una corrida."""
    datos = {}

    m = re.search(r"Exactitud \(accuracy\): ([\d.]+)", texto)
    datos["exactitud"] = m.group(1) if m else "?"

    m = re.search(r"Real: no adecuada\s+(\d+)\s+(\d+)", texto)
    datos["no_adecuada"] = (m.group(1), m.group(2)) if m else ("?", "?")

    m = re.search(r"Real: adecuada\s+(\d+)\s+(\d+)", texto)
    datos["adecuada"] = (m.group(1), m.group(2)) if m else ("?", "?")

    m = re.search(r"Entrenamiento: (\d+) celdas \| Prueba: (\d+) celdas", texto)
    datos["division"] = f"{m.group(1)} / {m.group(2)}" if m else "?"

    return datos


def main():
    config = json.loads((VARIANTES / "variantes.json").read_text(encoding="utf-8"))
    SALIDAS.mkdir(parents=True, exist_ok=True)
    filas = []

    for nombre, cambios in config.items():
        script = VARIANTES / f"{nombre}.py"
        print(f"ejecutando {nombre} ...", end=" ", flush=True)

        # PYTHONIOENCODING evita el UnicodeEncodeError del hijo al escribir
        # las barras "█" en una tubería con la codificación de Windows.
        entorno = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        proceso = subprocess.run([sys.executable, str(script)], env=entorno,
                                 capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
        if proceso.returncode != 0:
            print("ERROR")
            print(proceso.stderr)
            continue

        datos = extraer(proceso.stdout)
        print(f"exactitud {datos['exactitud']}")

        cambio = ", ".join(f"`{k}={v}`" for k, v in cambios.items()) or "original"
        filas.append(
            f"| {nombre} | {cambio} | {datos['division']} | **{datos['exactitud']}** | "
            f"{datos['no_adecuada'][0]} / {datos['no_adecuada'][1]} | "
            f"{datos['adecuada'][0]} / {datos['adecuada'][1]} |"
        )

    md = [
        "# Comparativa de experimentos - Random Forest",
        "",
        "Generado por `ejecutar_variantes.py`. La salida completa de cada corrida",
        "está en el `.txt` del mismo nombre, en esta misma carpeta.",
        "",
        "| Variante | Cambio | Entren./Prueba | Exactitud | Real NO: pred no / pred sí | Real SÍ: pred no / pred sí |",
        "|---|---|---|---|---|---|",
        *filas,
        "",
        "Las dos últimas columnas son la matriz de confusión: en la penúltima, el",
        "segundo número son las falsas alarmas; en la última, el primer número son",
        "las celdas buenas que el modelo dejó escapar.",
        "",
    ]
    (SALIDAS / "comparativa.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\ntabla en {SALIDAS / 'comparativa.md'}")


if __name__ == "__main__":
    main()
